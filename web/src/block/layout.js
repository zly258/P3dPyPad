// -*- coding: utf-8 -*-
/**
 * 积木画布自动布局引擎（Sugiyama 分层 DAG + 重心法减交叉 + 多连通分量紧凑排布）
 * 特性：
 * - 精准估算节点卡片包围盒（支持传入真实 DOM 尺寸覆盖）
 * - 对有环图安全断环，永不死循环
 * - 同层节点严格左对齐、同列间距一致、跨列层次清晰
 * - 零重叠（任意两节点间至少保留 24px 净距，且坐标吸附 16px 网格）
 * - 100% 确定性（同输入多次运行输出完全一致）
 */

import { getNodeDef, getNodeInputs, getNodeOutputs } from './registry.js';

const START_X = 32;
const START_Y = 32;
const COL_GAP_X = 64;   // 列间距（56~72px）
const ROW_GAP_Y = 24;   // 行间距（24~32px）
const COMP_GAP = 48;    // 独立连通分量间距（40~60px）
const DEFAULT_CARD_W = 216; // 与 block.css .blk-node width: 214px 对齐并留 2px 余量

function snap16Ceil(v) {
  return Math.ceil(v / 16) * 16;
}

function snap16Round(v) {
  return Math.round(v / 16) * 16;
}

function lookupMeasuredSize(measuredSizes, nodeId) {
  if (!measuredSizes || !nodeId) return null;
  const entry = measuredSizes instanceof Map ? measuredSizes.get(nodeId) : measuredSizes[nodeId];
  if (entry && Number.isFinite(entry.width) && entry.width > 0 && Number.isFinite(entry.height) && entry.height > 0) {
    return { width: Math.ceil(entry.width), height: Math.ceil(entry.height) };
  }
  return null;
}

/**
 * 估算节点卡片在画布中的真实渲染包围盒尺寸（与 canvas.js & block.css 保持一致）
 * @param {object} node
 * @param {object|null} [def]
 * @param {Map|object|null} [measuredSizes] 可选的真实 DOM 测量尺寸表
 * @returns {{ width: number, height: number }}
 */
export function estimateNodeCardSize(node, def = null, measuredSizes = null) {
  const measured = lookupMeasuredSize(measuredSizes, node?.id);
  if (measured) return measured;

  const d = def || getNodeDef(node?.type);
  const width = DEFAULT_CARD_W;
  if (!d) return { width, height: 112 };

  const inputs = getNodeInputs(node, d);
  const outputs = getNodeOutputs(node, d);
  const portRows = Math.max(inputs.length, outputs.length, 0);

  const headH = 30;      // .blk-node-head 28px + border
  const bodyPad = 12;    // .blk-node-body padding 6px*2
  const portsH = portRows > 0 ? (portRows * 20 + Math.max(0, portRows - 1) * 5) : 0;
  const dynToolH = d.dynamicTools ? 28 : 0;

  if (node?.collapsed) {
    const h = headH + (portRows > 0 || d.dynamicTools ? bodyPad + portsH + dynToolH + (portRows > 0 && d.dynamicTools ? 5 : 0) : 6) + 6;
    return { width, height: Math.max(44, h) };
  }

  // 与 canvas.js 一致：仅在 def.axisWarn 时渲染 metaLine
  const hasMetaWarn = Boolean(d.axisWarn && (d.basePoint || d.axis));
  const metaH = hasMetaWarn ? 18 : 0;

  // 与 canvas.js 一致：卡片内联参数最多保留 3 个
  const inlineParams = (d.params || []).filter(p => {
    if (!p.inline) return false;
    if (p.showWhen && !Object.entries(p.showWhen).every(([k, v]) => node?.props?.[k] === v)) return false;
    return true;
  }).slice(0, 3);
  const inlineCount = inlineParams.length;
  const inlineH = inlineCount > 0 ? (8 + inlineCount * 26 + Math.max(0, inlineCount - 1) * 4) : 0;

  let sections = 0;
  if (hasMetaWarn) sections++;
  if (portRows > 0) sections++;
  if (d.dynamicTools) sections++;
  if (inlineCount > 0) sections++;
  const gapsH = Math.max(0, sections - 1) * 5;

  const totalH = headH + bodyPad + metaH + portsH + dynToolH + inlineH + gapsH + 10;
  return { width, height: Math.max(88, totalH) };
}

/**
 * 对单个连通分量执行 Sugiyama 分层 + 重心法减交叉 + 紧凑坐标分配
 */
function layoutComponent(compNodes, compEdges, indexMap, sizeMap) {
  const idSet = new Set(compNodes.map(n => n.id));
  const outRaw = new Map(compNodes.map(n => [n.id, []]));
  const inRaw = new Map(compNodes.map(n => [n.id, []]));

  for (const e of compEdges) {
    if (!idSet.has(e.from) || !idSet.has(e.to) || e.from === e.to) continue;
    outRaw.get(e.from).push(e.to);
    inRaw.get(e.to).push(e.from);
  }

  // 1) 确定性 DFS 断环，构建安全 DAG
  const color = new Map(); // 0=unvisited, 1=visiting, 2=done
  const dagOut = new Map(compNodes.map(n => [n.id, []]));
  const dagIn = new Map(compNodes.map(n => [n.id, []]));

  // 按原始入度升序、原索引升序遍历起点，保证根优先
  const sortedForDfs = [...compNodes].sort((a, b) => {
    const da = inRaw.get(a.id).length;
    const db = inRaw.get(b.id).length;
    if (da !== db) return da - db;
    return indexMap.get(a.id) - indexMap.get(b.id);
  });

  const dfsBreak = (u) => {
    color.set(u, 1);
    const nbrs = [...new Set(outRaw.get(u))].sort((a, b) => indexMap.get(a) - indexMap.get(b));
    for (const v of nbrs) {
      const st = color.get(v) || 0;
      if (st === 1) continue; // 回边，跳过以打破环
      dagOut.get(u).push(v);
      dagIn.get(v).push(u);
      if (st === 0) dfsBreak(v);
    }
    color.set(u, 2);
  };

  for (const n of sortedForDfs) {
    if (!color.get(n.id)) dfsBreak(n.id);
  }

  // 2) 最长路径拓扑分层
  const inDeg = new Map(compNodes.map(n => [n.id, dagIn.get(n.id).length]));
  const queue = compNodes
    .filter(n => inDeg.get(n.id) === 0)
    .sort((a, b) => indexMap.get(a.id) - indexMap.get(b.id))
    .map(n => n.id);

  const topo = [];
  const layer = new Map();
  for (const id of queue) layer.set(id, 0);

  let qHead = 0;
  while (qHead < queue.length) {
    const u = queue[qHead++];
    topo.push(u);
    const lu = layer.get(u) || 0;
    for (const v of dagOut.get(u)) {
      const nextL = Math.max(layer.get(v) || 0, lu + 1);
      layer.set(v, nextL);
      inDeg.set(v, inDeg.get(v) - 1);
      if (inDeg.get(v) === 0) queue.push(v);
    }
  }
  // 兜底：若仍有未入队节点，补到第 0 层
  for (const n of compNodes) {
    if (!layer.has(n.id)) layer.set(n.id, 0);
  }

  // 反向紧缩：若某上游节点（如直接接入第 2 层布尔节点的图元）距其所有后继跨越多层，将其拉近至 min(childLayer) - 1
  for (let i = topo.length - 1; i >= 0; i--) {
    const u = topo[i];
    const outs = dagOut.get(u);
    if (outs.length > 0) {
      const minChild = Math.min(...outs.map(v => layer.get(v)));
      if (minChild - 1 > layer.get(u)) {
        layer.set(u, minChild - 1);
      }
    }
  }

  // 归一化层号从 0 开始连续编号
  const rawLayers = Array.from(new Set(layer.values())).sort((a, b) => a - b);
  const layerRemap = new Map(rawLayers.map((lv, idx) => [lv, idx]));
  const cols = rawLayers.map(() => []);
  for (const n of compNodes) {
    const idx = layerRemap.get(layer.get(n.id));
    layer.set(n.id, idx);
    cols[idx].push(n);
  }
  for (const col of cols) {
    col.sort((a, b) => indexMap.get(a.id) - indexMap.get(b.id));
  }

  // 3) 重心法（Barycenter）3 轮前向 + 反向扫描减少连线交叉
  const orderInCol = new Map();
  const refreshOrder = () => {
    for (const col of cols) {
      col.forEach((n, idx) => orderInCol.set(n.id, idx));
    }
  };
  refreshOrder();

  const sortColByBarycenter = (col, neighborMap) => {
    const scores = new Map();
    for (const n of col) {
      const nbrs = neighborMap.get(n.id) || [];
      if (nbrs.length === 0) {
        scores.set(n.id, orderInCol.get(n.id));
      } else {
        const sum = nbrs.reduce((acc, id) => acc + (orderInCol.get(id) ?? 0), 0);
        scores.set(n.id, sum / nbrs.length);
      }
    }
    col.sort((a, b) => {
      const sa = scores.get(a.id);
      const sb = scores.get(b.id);
      if (Math.abs(sa - sb) > 1e-6) return sa - sb;
      return indexMap.get(a.id) - indexMap.get(b.id);
    });
  };

  for (let pass = 0; pass < 3; pass++) {
    for (let c = 1; c < cols.length; c++) {
      sortColByBarycenter(cols[c], dagIn);
      refreshOrder();
    }
    for (let c = cols.length - 2; c >= 0; c--) {
      sortColByBarycenter(cols[c], dagOut);
      refreshOrder();
    }
  }

  // 4) 分配相对坐标（同列严格左对齐、纵向上下跟随父节点重心且零重叠）
  const relPos = new Map();
  let curX = 0;

  for (let c = 0; c < cols.length; c++) {
    const col = cols[c];
    let colMaxW = DEFAULT_CARD_W;
    for (const n of col) {
      colMaxW = Math.max(colMaxW, sizeMap.get(n.id).width);
    }

    let prevBottom = null;
    for (const n of col) {
      const sz = sizeMap.get(n.id);
      let desiredY = 0;
      const preds = dagIn.get(n.id) || [];
      if (preds.length > 0) {
        let sumCenterY = 0;
        let validCount = 0;
        for (const p of preds) {
          const pp = relPos.get(p);
          if (pp) {
            sumCenterY += pp.y + pp.height / 2;
            validCount++;
          }
        }
        if (validCount > 0) {
          desiredY = Math.max(0, snap16Round(sumCenterY / validCount - sz.height / 2));
        }
      }
      const minY = prevBottom === null ? 0 : snap16Ceil(prevBottom + ROW_GAP_Y);
      const y = Math.max(minY, desiredY);
      relPos.set(n.id, { x: curX, y, width: sz.width, height: sz.height });
      prevBottom = y + sz.height;
    }

    curX = snap16Ceil(curX + colMaxW + COL_GAP_X);
  }

  // 归一化组件 minY 到 0（保证紧贴顶部），并计算组件包围盒
  let minY = Infinity;
  let maxX = 0;
  let maxY = 0;
  for (const box of relPos.values()) {
    minY = Math.min(minY, box.y);
  }
  if (!Number.isFinite(minY)) minY = 0;
  for (const box of relPos.values()) {
    box.y = snap16Round(box.y - minY);
    maxX = Math.max(maxX, box.x + box.width);
    maxY = Math.max(maxY, box.y + box.height);
  }

  return { positions: relPos, width: maxX, height: maxY };
}

/**
 * 将一组孤立的辅助节点（变量 / 端口 / 标注）排成紧凑竖列（超长自动换列）
 */
function layoutRailColumn(nodes, sizeMap, maxPerCol = 6) {
  const relPos = new Map();
  if (nodes.length === 0) return { positions: relPos, width: 0, height: 0 };

  let curX = 0;
  let maxX = 0;
  let maxY = 0;

  for (let start = 0; start < nodes.length; start += maxPerCol) {
    const slice = nodes.slice(start, start + maxPerCol);
    let colMaxW = DEFAULT_CARD_W;
    let curY = 0;
    for (const n of slice) {
      const sz = sizeMap.get(n.id);
      colMaxW = Math.max(colMaxW, sz.width);
      relPos.set(n.id, { x: curX, y: curY, width: sz.width, height: sz.height });
      maxX = Math.max(maxX, curX + sz.width);
      maxY = Math.max(maxY, curY + sz.height);
      curY = snap16Ceil(curY + sz.height + ROW_GAP_Y);
    }
    curX = snap16Ceil(curX + colMaxW + COL_GAP_X);
  }

  return { positions: relPos, width: maxX, height: maxY };
}

/**
 * 主入口：为整张积木图计算零重叠、分层对齐、紧凑且确定性的自动布局
 * @param {object} doc
 * @param {Map|object|null} [measuredSizes] 可选的真实 DOM 测量尺寸表
 * @returns {Map<string, { x: number, y: number, width: number, height: number }>}
 */
export function computeAutoLayout(doc, measuredSizes = null) {
  const nodes = doc?.nodes || [];
  const edges = doc?.edges || [];
  const positions = new Map();
  if (nodes.length === 0) return positions;

  const indexMap = new Map();
  const sizeMap = new Map();
  nodes.forEach((n, idx) => {
    indexMap.set(n.id, idx);
    sizeMap.set(n.id, estimateNodeCardSize(n, null, measuredSizes));
  });

  // 统计每个节点的连接度
  const degree = new Map(nodes.map(n => [n.id, 0]));
  const nodeMap = new Map(nodes.map(n => [n.id, n]));
  const validEdges = [];
  for (const e of edges) {
    if (nodeMap.has(e.from) && nodeMap.has(e.to) && e.from !== e.to) {
      validEdges.push(e);
      degree.set(e.from, (degree.get(e.from) || 0) + 1);
      degree.set(e.to, (degree.get(e.to) || 0) + 1);
    }
  }

  // 分离孤立变量节点（左侧列）、孤立端口/标注节点（右侧列）与主图节点
  const varRailNodes = [];
  const metaRailNodes = [];
  const graphNodes = [];

  for (const n of nodes) {
    const deg = degree.get(n.id) || 0;
    if (deg === 0 && n.type === 'logic.var') {
      varRailNodes.push(n);
    } else if (deg === 0 && (n.type === 'port.point' || n.type === 'dim.linear')) {
      metaRailNodes.push(n);
    } else {
      graphNodes.push(n);
    }
  }

  // 对右侧端口/标注排序：端口按 portIndex 升序，其次线性标注
  metaRailNodes.sort((a, b) => {
    const ta = a.type === 'port.point' ? 0 : 1;
    const tb = b.type === 'port.point' ? 0 : 1;
    if (ta !== tb) return ta - tb;
    if (ta === 0) {
      const pa = Number(a.props?.portIndex) || 999;
      const pb = Number(b.props?.portIndex) || 999;
      if (pa !== pb) return pa - pb;
    }
    return indexMap.get(a.id) - indexMap.get(b.id);
  });

  // 对主图节点划分无向连通分量
  const graphIdSet = new Set(graphNodes.map(n => n.id));
  const undirAdj = new Map(graphNodes.map(n => [n.id, []]));
  for (const e of validEdges) {
    if (graphIdSet.has(e.from) && graphIdSet.has(e.to)) {
      undirAdj.get(e.from).push(e.to);
      undirAdj.get(e.to).push(e.from);
    }
  }

  const visited = new Set();
  const components = [];
  for (const n of graphNodes) {
    if (visited.has(n.id)) continue;
    const comp = [];
    const stack = [n.id];
    visited.add(n.id);
    while (stack.length > 0) {
      const cur = stack.pop();
      comp.push(nodeMap.get(cur));
      for (const nb of undirAdj.get(cur)) {
        if (!visited.has(nb)) {
          visited.add(nb);
          stack.push(nb);
        }
      }
    }
    comp.sort((a, b) => indexMap.get(a.id) - indexMap.get(b.id));
    components.push(comp);
  }

  // 主连通分量优先（节点数降序，再按首节点原索引升序）
  components.sort((a, b) => {
    if (b.length !== a.length) return b.length - a.length;
    return indexMap.get(a[0].id) - indexMap.get(b[0].id);
  });

  let cursorX = START_X;

  // 1) 左侧独立变量列
  if (varRailNodes.length > 0) {
    const rail = layoutRailColumn(varRailNodes, sizeMap, 5);
    for (const [id, box] of rail.positions.entries()) {
      positions.set(id, {
        x: cursorX + box.x,
        y: START_Y + box.y,
        width: box.width,
        height: box.height
      });
    }
    cursorX = snap16Ceil(cursorX + rail.width + COL_GAP_X);
  }

  // 2) 主图各连通分量（纵向紧凑堆叠，短孤立分量自动并行排布防止拉得过长）
  let mainMaxX = cursorX;
  if (components.length > 0) {
    const laidComps = components.map(comp => layoutComponent(comp, validEdges, indexMap, sizeMap));
    const maxRowWidth = Math.max(960, laidComps[0].width);

    let shelfX = cursorX;
    let shelfY = START_Y;
    let shelfRowH = 0;

    for (const comp of laidComps) {
      const fitsOnCurrentShelf = shelfX > cursorX && (shelfX - cursorX + comp.width <= maxRowWidth);
      if (!fitsOnCurrentShelf && shelfX > cursorX) {
        shelfX = cursorX;
        shelfY = snap16Ceil(shelfY + shelfRowH + COMP_GAP);
        shelfRowH = 0;
      }

      for (const [id, box] of comp.positions.entries()) {
        const px = shelfX + box.x;
        const py = shelfY + box.y;
        positions.set(id, { x: px, y: py, width: box.width, height: box.height });
        mainMaxX = Math.max(mainMaxX, px + box.width);
      }

      shelfRowH = Math.max(shelfRowH, comp.height);
      shelfX = snap16Ceil(shelfX + comp.width + COMP_GAP);
    }

    cursorX = snap16Ceil(mainMaxX + COL_GAP_X);
  }

  // 3) 右侧独立端口与标注列
  if (metaRailNodes.length > 0) {
    const rail = layoutRailColumn(metaRailNodes, sizeMap, 6);
    for (const [id, box] of rail.positions.entries()) {
      positions.set(id, {
        x: cursorX + box.x,
        y: START_Y + box.y,
        width: box.width,
        height: box.height
      });
    }
  }

  return positions;
}

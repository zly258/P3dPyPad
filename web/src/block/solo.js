// -*- coding: utf-8 -*-
/**
 * 单节点单独预览（Solo Preview）纯函数模块
 * 计算目标几何节点的上游依赖闭包（含被引用的逻辑变量节点）并构造临时子图，不污染主图文档。
 */

import { getNodeDef } from './registry.js';
import { generatePython } from './codegen.js';

const NON_GEOM_TYPES = new Set([
  'port.point',
  'dim.linear',
  'logic.var',
  'logic.query_param',
  'ext.roundrect',
  'ext.ellipse'
]);

/**
 * 判断节点是否具备独立 3D 几何外形（可单独预览）
 */
export function isGeometryPreviewableNode(node) {
  if (!node || !node.type) return false;
  if (NON_GEOM_TYPES.has(node.type)) return false;
  const def = getNodeDef(node.type);
  if (!def) return false;
  const outs = def.outputs || [];
  return outs.some(o => { const dt = o.dataType || o.type; return dt === 'solid' || dt === 'any_geom'; });
}

function extractIdentifiersFromNode(node) {
  const ids = new Set();
  const props = node?.props || {};
  for (const val of Object.values(props)) {
    if (typeof val !== 'string' || !val.trim()) continue;
    const matches = val.match(/\b[A-Za-z_][A-Za-z0-9_]*\b/g);
    if (matches) {
      for (const m of matches) ids.add(m);
    }
  }
  return ids;
}

/**
 * 收集目标节点的所有上游依赖节点 ID（含连线上游与表达式间接引用的 logic.var / logic.query_param）
 * @param {object} doc
 * @param {string} targetNodeId
 * @returns {Set<string>}
 */
export function collectUpstreamClosure(doc, targetNodeId) {
  const nodes = doc?.nodes || [];
  const edges = doc?.edges || [];
  const nodeMap = new Map(nodes.map(n => [n.id, n]));
  const closure = new Set();
  if (!nodeMap.has(targetNodeId)) return closure;

  // 1. 沿边反向 BFS 收集全部上游拓扑节点
  const queue = [targetNodeId];
  closure.add(targetNodeId);
  while (queue.length > 0) {
    const cur = queue.shift();
    for (const e of edges) {
      if (e.to === cur && nodeMap.has(e.from) && !closure.has(e.from)) {
        closure.add(e.from);
        queue.push(e.from);
      }
    }
  }

  // 2. 收集所有逻辑变量节点，按标识符引用闭包传递纳入
  const varNodesByName = new Map();
  for (const n of nodes) {
    if (n.type === 'logic.var' || n.type === 'logic.query_param') {
      const vName = String(n.props?.name || n.varName || '').trim();
      if (vName) {
        if (!varNodesByName.has(vName)) varNodesByName.set(vName, []);
        varNodesByName.get(vName).push(n);
      }
    }
  }

  let changed = true;
  while (changed) {
    changed = false;
    for (const id of Array.from(closure)) {
      const n = nodeMap.get(id);
      if (!n) continue;
      const refs = extractIdentifiersFromNode(n);
      for (const ref of refs) {
        const providers = varNodesByName.get(ref);
        if (!providers) continue;
        for (const pv of providers) {
          if (!closure.has(pv.id)) {
            closure.add(pv.id);
            changed = true;
          }
        }
      }
    }
  }

  return closure;
}

/**
 * 为目标节点构建临时 Solo 预览子图（不修改原文档）
 * @param {object} doc
 * @param {string} targetNodeId
 * @returns {{ ok: boolean, reason?: string, targetNode?: object, closureIds?: string[], subDoc?: object }}
 */
export function buildSoloSubgraph(doc, targetNodeId) {
  const nodes = doc?.nodes || [];
  const edges = doc?.edges || [];
  const targetNode = nodes.find(n => n.id === targetNodeId);
  if (!targetNode) {
    return { ok: false, reason: '未找到指定节点' };
  }
  if (!isGeometryPreviewableNode(targetNode)) {
    return {
      ok: false,
      reason: '该节点无独立 3D 几何外形（端口/标注/变量/二维截面），请选择实体、布尔或变换节点进行单独预览'
    };
  }

  const closure = collectUpstreamClosure(doc, targetNodeId);
  const subNodes = nodes
    .filter(n => closure.has(n.id))
    .map(n => JSON.parse(JSON.stringify(n)));
  const subEdges = edges
    .filter(e => closure.has(e.from) && closure.has(e.to))
    .map(e => ({ ...e }));

  const subDoc = {
    schemaVersion: doc.schemaVersion || '1.0',
    meta: { ...(doc.meta || {}) },
    parameters: JSON.parse(JSON.stringify(doc.parameters || [])),
    nodes: subNodes,
    edges: subEdges,
    viewport: doc.viewport ? { ...doc.viewport } : { x: 0, y: 0, zoom: 1 }
  };

  return {
    ok: true,
    targetNode,
    closureIds: Array.from(closure),
    subDoc
  };
}

/**
 * 一步构建并编译单节点 Solo 预览 Python 代码
 */
export function compileSoloPreview(doc, targetNodeId) {
  const built = buildSoloSubgraph(doc, targetNodeId);
  if (!built.ok) return built;
  const gen = generatePython(built.subDoc, { allowErrors: false });
  if (!gen.ok) {
    const firstErr = (gen.diagnostics || []).find(d => d.severity === 'error');
    return {
      ok: false,
      reason: firstErr ? `上游节点存在错误：${firstErr.message}` : '上游依赖子图校验未通过',
      diagnostics: gen.diagnostics || []
    };
  }
  return {
    ok: true,
    targetNode: built.targetNode,
    closureIds: built.closureIds,
    subDoc: built.subDoc,
    code: gen.code,
    diagnostics: gen.diagnostics || []
  };
}

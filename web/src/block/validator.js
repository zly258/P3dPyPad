// -*- coding: utf-8 -*-
/**
 * 节点图静态校验器：
 * 1. 元信息与顶层参数标识符检查
 * 2. 局部变量依赖排序与求值环境构造
 * 3. DAG 环检测、端口类型与 solid/profile 单消费约束
 * 4. 全量 Plant 3D 体素 API 防坑约束（含自动修复建议）
 */

import { parseExpr, extractIdentifiers, evalExpr } from './expr.js';
import { getNodeDef, getNodeInputs, getNodeOutputs, isPortTypeCompatible } from './registry.js';
import { isValidAci } from './aci_color.js';

const PY_IDENT_RE = /^[A-Za-z_][A-Za-z0-9_]*$/;
const PY_KEYWORDS = new Set([
  'False', 'None', 'True', 'and', 'as', 'assert', 'break', 'class', 'continue',
  'def', 'del', 'elif', 'else', 'except', 'finally', 'for', 'from', 'global',
  'if', 'import', 'in', 'is', 'lambda', 'nonlocal', 'not', 'or', 'pass',
  'raise', 'return', 'try', 'while', 'with', 'yield', 's', 'ID', 'kw'
]);

export const FORBIDDEN_METHODS = ['.scaleXYZ', '.clone(', '.copy(', '.scale('];

export function isValidPyIdent(name) {
  return typeof name === 'string' && PY_IDENT_RE.test(name) && !PY_KEYWORDS.has(name);
}

/**
 * 推断节点输出的具体几何类型（为 transform 解析 any_geom -> solid | profile）
 */
export function resolveOutputType(nodeId, nodeMap, incomingByNode, memo = new Map(), visiting = new Set()) {
  if (memo.has(nodeId)) return memo.get(nodeId);
  if (visiting.has(nodeId)) return null;
  visiting.add(nodeId);

  const node = nodeMap.get(nodeId);
  if (!node) return null;
  const outputs = getNodeOutputs(node);
  if (outputs.length === 0) return null;
  let t = outputs[0].dataType;
  if (t === 'any_geom') {
    const inEdges = incomingByNode.get(nodeId) || [];
    const e = inEdges.find(x => x.toPort === 'in');
    if (e) {
      t = resolveOutputType(e.from, nodeMap, incomingByNode, memo, visiting) || 'any_geom';
    }
  }
  visiting.delete(nodeId);
  memo.set(nodeId, t);
  return t;
}

/**
 * 执行完整校验，返回 { ok, errors, warnings, diagnostics, env, evalCache, topoOrder, varOrder }
 */
export function validateGraph(doc) {
  const diagnostics = [];
  const addDiag = (severity, code, message, nodeId = null, fix = null) => {
    diagnostics.push({ severity, code, message, nodeId, fix });
  };

  // 1. 元信息校验
  const funcName = String(doc.meta?.funcName || '').trim();
  if (!isValidPyIdent(funcName)) {
    addDiag('error', 'META_FUNC_NAME', `构件函数名 "${funcName}" 不是合法的 Python 标识符`);
  }
  const hasXmlUnsafe = (str) => /[&<>]/.test(String(str ?? ''));
  if (doc.meta?.ports !== undefined && doc.meta?.ports !== null && String(doc.meta.ports).trim() !== '') {
    const pNum = Number(doc.meta.ports);
    if (!Number.isInteger(pNum) || pNum < 0 || pNum > 9) {
      addDiag('error', 'META_PORTS_INVALID', `元信息端口数 "${doc.meta.ports}" 必须是 0~9 的整数`);
    }
  }
  if (hasXmlUnsafe(doc.meta?.tooltipShort) || hasXmlUnsafe(doc.meta?.tooltipLong)) {
    addDiag('warning', 'META_TOOLTIP_XML', '元信息 Tooltip 含未转义 XML 特殊字符（< > &），可能导致 variants.xml 注册解析失败');
  }
  if (doc.meta?.group === 'Support' && String(doc.meta?.firstPortEndtypes || '').trim() === 'FL') {
    addDiag('warning', 'META_SUPPORT_ENDTYPE', '支吊架（Group="Support"）通常不应强制设置 FirstPortEndtypes="FL"，建议留空');
  }

  // 2. 顶层参数校验与初始求值环境
  const env = {};
  const paramNames = new Set();
  for (const p of doc.parameters || []) {
    if (!isValidPyIdent(p.name)) {
      addDiag('error', 'PARAM_NAME', `顶层参数名 "${p.name}" 不是合法的 Python 标识符`);
      continue;
    }
    if (hasXmlUnsafe(p.tooltipShort) || hasXmlUnsafe(p.tooltipLong) || hasXmlUnsafe(p.groupTooltip)) {
      addDiag('warning', 'PARAM_TOOLTIP_XML', `参数 "${p.name}" 的 Tooltip 含未转义 XML 特殊字符（< > &）`);
    }
    if (paramNames.has(p.name)) {
      addDiag('error', 'PARAM_DUP', `顶层参数名 "${p.name}" 重复`);
      continue;
    }
    paramNames.add(p.name);
    if (p.type !== 'STRING') {
      const num = Number(p.default);
      if (!Number.isFinite(num)) {
        addDiag('error', 'PARAM_DEFAULT', `数值参数 "${p.name}" 默认值无效: ${p.default}`);
      } else {
        env[p.name] = num;
      }
    }
  }

  const nodeMap = new Map();
  for (const n of doc.nodes || []) {
    nodeMap.set(n.id, n);
  }

  // 3. 局部变量 (logic.var / logic.query_param) 依赖排序与求值
  const varNodes = (doc.nodes || []).filter(n => n.type === 'logic.var');
  const queryNodes = (doc.nodes || []).filter(n => n.type === 'logic.query_param');
  const varNameToNode = new Map();

  for (const vn of varNodes) {
    const vname = String(vn.props?.name || '').trim();
    if (!isValidPyIdent(vname)) {
      addDiag('error', 'VAR_NAME', `局部变量名 "${vname}" 不合法`, vn.id);
    } else if (paramNames.has(vname) || varNameToNode.has(vname)) {
      addDiag('error', 'VAR_DUP', `局部变量名 "${vname}" 与已有参数或变量重名`, vn.id);
    } else {
      varNameToNode.set(vname, vn);
    }
  }
  for (const qn of queryNodes) {
    const vname = String(qn.props?.varName || '').trim();
    if (!isValidPyIdent(vname)) {
      addDiag('error', 'VAR_NAME', `查询变量名 "${vname}" 不合法`, qn.id);
    } else if (paramNames.has(vname) || varNameToNode.has(vname)) {
      addDiag('error', 'VAR_DUP', `查询变量名 "${vname}" 重名`, qn.id);
    } else {
      varNameToNode.set(vname, qn);
      // 给查询高度一个合理预览估算值，避免下游表达式报未定义
      env[vname] = 50.0;
    }
  }

  // 拓扑排序 logic.var
  const varDeps = new Map();
  for (const vn of varNodes) {
    const vname = String(vn.props?.name || '').trim();
    const deps = new Set();
    try {
      const ids = extractIdentifiers(vn.props?.expr ?? '');
      for (const id of ids) {
        if (varNameToNode.has(id) && varNameToNode.get(id).type === 'logic.var') {
          deps.add(id);
        }
      }
    } catch (err) {
      addDiag('error', 'EXPR_SYNTAX', `变量 ${vname || vn.id} 表达式语法错误: ${err.message}`, vn.id);
    }
    varDeps.set(vname, deps);
  }

  const varOrder = [];
  const varVisited = new Set();
  const varStack = new Set();
  function visitVar(vname) {
    if (varVisited.has(vname)) return;
    if (varStack.has(vname)) {
      const vn = varNameToNode.get(vname);
      addDiag('error', 'VAR_CYCLE', `局部变量 "${vname}" 存在循环引用`, vn?.id || null);
      return;
    }
    varStack.add(vname);
    for (const d of varDeps.get(vname) || []) visitVar(d);
    varStack.delete(vname);
    varVisited.add(vname);
    const vn = varNameToNode.get(vname);
    if (vn && vn.type === 'logic.var') varOrder.push(vn);
  }
  for (const vn of varNodes) {
    const vname = String(vn.props?.name || '').trim();
    if (vname && varNameToNode.has(vname)) visitVar(vname);
  }

  // 按拓扑序求值局部变量
  for (const vn of varOrder) {
    const vname = String(vn.props?.name || '').trim();
    const res = evalExpr(vn.props?.expr ?? '', env);
    if (res.ok) {
      env[vname] = res.value;
    } else {
      addDiag('error', 'EXPR_EVAL', `变量 ${vname} 求值失败: ${res.error}`, vn.id);
    }
  }

  // 4. 边校验与 DAG 拓扑排序 (Kahn)
  const incomingByNode = new Map();
  const outgoingByNode = new Map();
  for (const n of doc.nodes || []) {
    incomingByNode.set(n.id, []);
    outgoingByNode.set(n.id, []);
  }

  const consumingOutCount = new Map(); // key: `${nodeId}:${portId}` -> count
  const occupiedInPort = new Set();

  for (const e of doc.edges || []) {
    const fromNode = nodeMap.get(e.from);
    const toNode = nodeMap.get(e.to);
    if (!fromNode || !toNode) continue;
    incomingByNode.get(e.to).push(e);
    outgoingByNode.get(e.from).push(e);
  }

  const typeMemo = new Map();
  for (const e of doc.edges || []) {
    const fromNode = nodeMap.get(e.from);
    const toNode = nodeMap.get(e.to);
    if (!fromNode || !toNode) continue;

    const outPort = getNodeOutputs(fromNode).find(p => p.id === e.fromPort);
    const inPort = getNodeInputs(toNode).find(p => p.id === e.toPort);
    if (!outPort || !inPort) {
      addDiag('error', 'EDGE_PORT', `连线端口不存在: ${e.from}.${e.fromPort} -> ${e.to}.${e.toPort}`, e.to);
      continue;
    }

    const actualFromType = resolveOutputType(e.from, nodeMap, incomingByNode, typeMemo) || outPort.dataType;
    if (!isPortTypeCompatible(actualFromType, inPort.dataType)) {
      addDiag('error', 'PORT_TYPE', `端口类型不匹配：${actualFromType} 不能连接到 ${inPort.dataType}`, e.to);
    }

    const inKey = `${e.to}:${e.toPort}`;
    if (occupiedInPort.has(inKey)) {
      addDiag('error', 'IN_PORT_DUP', `输入端口 ${toNode.type}.${e.toPort} 存在多条连线`, e.to);
    }
    occupiedInPort.add(inKey);

    if ((actualFromType === 'solid' || actualFromType === 'profile') && !inPort.nonConsuming) {
      const outKey = `${e.from}:${e.fromPort}`;
      const c = (consumingOutCount.get(outKey) || 0) + 1;
      consumingOutCount.set(outKey, c);
      if (c > 1) {
        addDiag('error', 'SINGLE_CONSUMER', `实体/截面端口只能连接 1 个消费者（防止 erase 后悬空引用）`, e.from);
      }
    }
  }

  // Kahn 拓扑排序
  const inDegree = new Map();
  for (const n of doc.nodes || []) inDegree.set(n.id, 0);
  for (const e of doc.edges || []) {
    if (inDegree.has(e.to) && inDegree.has(e.from)) {
      inDegree.set(e.to, inDegree.get(e.to) + 1);
    }
  }
  const queue = [];
  for (const [id, deg] of inDegree.entries()) {
    if (deg === 0) queue.push(id);
  }
  const topoOrder = [];
  while (queue.length > 0) {
    const id = queue.shift();
    topoOrder.push(id);
    for (const e of outgoingByNode.get(id) || []) {
      const nextDeg = inDegree.get(e.to) - 1;
      inDegree.set(e.to, nextDeg);
      if (nextDeg === 0) queue.push(e.to);
    }
  }
  if (topoOrder.length < (doc.nodes || []).length) {
    for (const [id, deg] of inDegree.entries()) {
      if (deg > 0) {
        addDiag('error', 'GRAPH_CYCLE', `节点图存在循环依赖（环路）`, id);
      }
    }
  }

  // 5. 逐节点参数求值与全量体素 API 防坑约束
  const evalCache = new Map(); // nodeId -> { paramKey: { ok, value, error } }
  const usedVarNames = new Set();

  for (const n of doc.nodes || []) {
    const def = getNodeDef(n.type);
    if (!def) continue;
    // 可选颜色属性校验（ACI 1..255 整数）
    const rawColor = n.props?.color;
    if (rawColor !== undefined && rawColor !== null && String(rawColor).trim() !== '') {
      if (!isValidAci(rawColor)) {
        diagnostics.push({
          code: 'BLK-E-COLOR',
          severity: 'error',
          nodeId: n.id,
          field: 'color',
          message: `节点「${def.title}」颜色 ACI 必须为 1~255 的整数（当前：${rawColor}）`
        });
      }
    }

    if (n.varName && n.varName.trim()) {
      const vn = n.varName.trim();
      if (!isValidPyIdent(vn)) {
        addDiag('error', 'NODE_VAR_NAME', `节点变量名 "${vn}" 不是合法标识符`, n.id);
      } else if (usedVarNames.has(vn) || paramNames.has(vn)) {
        addDiag('error', 'NODE_VAR_DUP', `节点变量名 "${vn}" 重复或与顶层参数冲突`, n.id);
      } else {
        usedVarNames.add(vn);
      }
    }

    const nodeVals = {};
    evalCache.set(n.id, nodeVals);

    // 校验节点各参数
    for (const p of def.params || []) {
      if (p.kind === 'select' || p.kind === 'hidden' || p.kind === 'ident' || p.kind === 'text' || p.kind === 'param_ref') {
        continue;
      }
      if (p.showWhen) {
        const match = Object.entries(p.showWhen).every(([k, v]) => n.props?.[k] === v);
        if (!match) continue;
      }
      if (n.type === 'logic.var') continue;

      const rawVal = n.props?.[p.key];
      const res = evalExpr(rawVal ?? p.default, env);
      nodeVals[p.key] = res;
      if (!res.ok) {
        addDiag('error', 'PARAM_EXPR', `${def.title} 参数 ${p.key} 表达式错误: ${res.error}`, n.id);
      } else {
        if (p.positive && !(res.value > 0)) {
          addDiag('error', 'PARAM_POS', `${def.title} 参数 ${p.key} 必须大于 0（当前=${res.value}）`, n.id);
        } else if (p.nonNegative && res.value < 0) {
          addDiag('error', 'PARAM_NONNEG', `${def.title} 参数 ${p.key} 不能为负数（当前=${res.value}）`, n.id);
        }
      }
    }

    // 必填输入端口校验
    const inEdges = incomingByNode.get(n.id) || [];
    const hasIn = (portId) => inEdges.some(e => e.toPort === portId);
    if (n.type.startsWith('xform.') && !hasIn('in')) {
      addDiag('error', 'MISSING_INPUT', `${def.title} 缺少输入连线`, n.id);
    }
    if (n.type === 'ext.loft') {
      if (!hasIn('p1') || !hasIn('p2')) {
        addDiag('error', 'LOFT_INPUT', `LOFT 必须连接两个 profile 截面（p1 与 p2）`, n.id);
      }
    }
    if (n.type === 'bool.subtract' || n.type === 'bool.intersect') {
      if (!hasIn('base') || !hasIn('tool')) {
        addDiag('error', 'BOOL_INPUT', `${def.title} 必须同时连接 base 与 tool`, n.id);
      }
    }
    if (n.type === 'bool.unite') {
      if (!hasIn('base')) addDiag('error', 'BOOL_INPUT', `合并节点缺少主实体 base`, n.id);
      const count = Math.max(1, Number(n.props?.toolCount) || 1);
      let anyTool = false;
      for (let i = 1; i <= count; i++) if (hasIn(`tool_${i}`)) anyTool = true;
      if (!anyTool) addDiag('error', 'BOOL_INPUT', `合并节点至少需要连接一个 tool 实体`, n.id);
    }

    // 具体体素 API 防坑约束
    const val = (k) => (nodeVals[k]?.ok ? nodeVals[k].value : null);

    if (n.type === 'prim.cylinder') {
      const O = val('O');
      const H = val('H');
      const minR = n.props?.mode === 'ellipse'
        ? (val('R1') != null && val('R2') != null ? Math.min(val('R1'), val('R2')) : null)
        : val('R');
      if (O != null && minR != null && O >= minR) {
        addDiag('error', 'CYL_O_GE_R', `CYLINDER 内孔半径 O (${O}) 必须小于外半径 (${minR})`, n.id);
      }
      if (O != null && H != null && O > 0 && H <= 3.5) {
        addDiag('warning', 'CYL_THIN_HOLLOW', `薄空心圆柱 (O>0 且 H=${H}<=3.5) 在真机易退化，建议改用实心 CYLINDER + SUBTRACT`, n.id);
      }
    } else if (n.type === 'prim.cone') {
      const R1 = val('R1');
      const R2 = val('R2');
      if (R1 != null && R2 != null && Math.abs(R1 - R2) < 1e-6) {
        addDiag('warning', 'CONE_DEGEN', `CONE 上下半径相等 (R1=R2=${R1}) 易退化，建议改用 CYLINDER 或令 R2=0.99*R1`, n.id, {
          label: '设为 0.99*R1',
          patch: { R2: `0.99 * (${n.props.R1})` }
        });
      }
    } else if (n.type === 'prim.torus') {
      const R1 = val('R1');
      const R2 = val('R2');
      if (R1 != null && R2 != null && R1 <= R2) {
        addDiag('error', 'TORUS_R1_LE_R2', `TORUS 必须满足 R1 (${R1}) > R2 (${R2})`, n.id);
      }
    } else if (n.type === 'prim.pyramid') {
      const H = val('H');
      const HT = val('HT');
      if (H != null && HT != null && HT > 0 && HT <= H) {
        addDiag('error', 'PYR_HT_LE_H', `PYRAMID 平顶四棱台要求 HT (${HT}) > H (${H})，尖顶请填 0`, n.id);
      }
    } else if (n.type === 'ext.spheresegment') {
      const R = val('R');
      const P = val('P');
      const Q = val('Q');
      if (R != null && P != null && Q != null) {
        if (Q <= -R || Q >= R || Q + P > R + 1e-6) {
          addDiag('error', 'SPHSEG_RANGE', `SPHERESEGMENT 需满足 -R < Q < R 且 Q + P <= R`, n.id);
        }
      }
    } else if (n.type === 'ext.ellipsoidsegment') {
      const RX = val('RX');
      const RY = val('RY');
      if (RX != null && RY != null) {
        if (RX < RY) {
          addDiag('error', 'ELLSEG_RX_LT_RY', `ELLIPSOIDSEGMENT 严禁 RX (${RX}) < RY (${RY})（真机报 eInvalidInput）`, n.id);
        } else if (Math.abs(RX - RY) < 1e-6) {
          addDiag('warning', 'ELLSEG_EQ', `ELLIPSOIDSEGMENT 半轴相等 (RX=RY)，建议改用 SPHERE`, n.id);
        }
      }
    } else if (n.type === 'ext.arc3d' || n.type === 'ext.arc3d2' || n.type === 'ext.arc3ds') {
      const D = val('D');
      const D2 = n.type === 'ext.arc3d' ? 0 : (val('D2') ?? 0);
      const R = val('R');
      const A = val('A');
      if (A != null && (A <= 0 || A > 180)) {
        addDiag('error', 'ARC_ANGLE', `${def.apiName} 弯曲角度 A (${A}) 必须在 (0, 180] 内`, n.id);
      }
      const maxD = Math.max(D ?? 0, D2 ?? 0);
      if (D != null && R != null && R <= maxD) {
        const clampedExpr = n.type === 'ext.arc3d'
          ? `(${n.props.D}) + 0.01`
          : `max(${n.props.D}, ${n.props.D2}) + 0.01`;
        addDiag('warning', 'ARC_R_LE_D', `${def.apiName} 要求弯曲半径 R (${R}) > 管半径 (${maxD})`, n.id, {
          label: '钳制 R=max(D,D2)+0.01',
          patch: { R: clampedExpr }
        });
      }
      if (n.type === 'ext.arc3ds') {
        const S = val('S');
        if (S != null && (S < 2 || !Number.isInteger(S))) {
          addDiag('error', 'ARC3DS_S', `ARC3DS 节数 S 必须为 >= 2 的整数（当前=${S}）`, n.id);
        }
      }
    } else if (n.type === 'port.point') {
      const dx = val('dirX') ?? 0;
      const dy = val('dirY') ?? 0;
      const dz = val('dirZ') ?? 0;
      if (Math.hypot(dx, dy, dz) < 1e-6) {
        addDiag('warning', 'PORT_ZERO_DIR', `端口方向向量不能为零向量 (0, 0, 0)`, n.id);
      }
    } else if (n.type === 'dim.linear') {
      const pname = String(n.props?.paramName || '').trim();
      if (!pname || !paramNames.has(pname)) {
        addDiag('warning', 'DIM_PARAM_MISSING', `线性标注绑定的参数 "${pname}" 不在顶层参数表中`, n.id);
      }
    }
  }

  const errors = diagnostics.filter(d => d.severity === 'error');
  const warnings = diagnostics.filter(d => d.severity === 'warning');

  return {
    ok: errors.length === 0,
    errors,
    warnings,
    diagnostics,
    env,
    evalCache,
    topoOrder,
    varOrder
  };
}

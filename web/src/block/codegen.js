// -*- coding: utf-8 -*-
/**
 * Plant 3D Python 脚本代码生成器（六阶段管线）
 * - 严格兼容 Plant 3D Python 2.7 与 Python 3
 * - bool.subtract 生成 o_base.subtractFrom(o_tool) + o_tool.erase()
 * - LOFT 生成后强制 e1.erase() / e2.erase()
 * - 严禁输出 .scaleXYZ / .clone / .copy / .scale
 */

import { emitPythonExpr } from './expr.js';
import { getNodeDef, getNodeInputs } from './registry.js';
import { isValidAci, isColorableNodeDef } from './aci_color.js';
import { validateGraph, FORBIDDEN_METHODS } from './validator.js';

function pyUnicode(str) {
  const escaped = String(str ?? '')
    .replace(/\\/g, '\\\\')
    .replace(/"/g, '\\"')
    .replace(/\r?\n/g, '\\n');
  return `u"${escaped}"`;
}

function isZeroExpr(exprStr) {
  const s = String(exprStr ?? '').trim();
  return s === '' || s === '0' || s === '0.0' || s === '-0' || s === '-0.0';
}

function formatDefaultLiteral(p) {
  if (p.type === 'STRING') return pyUnicode(p.default ?? '');
  const n = Number(p.default);
  if (p.type === 'INT') return String(Math.round(n));
  if (Number.isInteger(n)) return `${n}.0`;
  return String(n);
}

/**
 * 构建单个变换节点的方法链后缀
 */
function buildTransformChain(node, emitFn) {
  const p = node.props || {};
  const parts = [];
  if (node.type === 'xform.transform') {
    if (!isZeroExpr(p.rotX)) parts.push(`.rotateX(${emitFn(p.rotX)})`);
    if (!isZeroExpr(p.rotY)) parts.push(`.rotateY(${emitFn(p.rotY)})`);
    if (!isZeroExpr(p.rotZ)) parts.push(`.rotateZ(${emitFn(p.rotZ)})`);
    if (!isZeroExpr(p.tx) || !isZeroExpr(p.ty) || !isZeroExpr(p.tz)) {
      parts.push(`.translate((${emitFn(p.tx || '0.0')}, ${emitFn(p.ty || '0.0')}, ${emitFn(p.tz || '0.0')}))`);
    }
  } else if (node.type === 'xform.translate') {
    parts.push(`.translate((${emitFn(p.tx || '0.0')}, ${emitFn(p.ty || '0.0')}, ${emitFn(p.tz || '0.0')}))`);
  } else if (node.type === 'xform.rotate_x') {
    parts.push(`.rotateX(${emitFn(p.angle || '0.0')})`);
  } else if (node.type === 'xform.rotate_y') {
    parts.push(`.rotateY(${emitFn(p.angle || '0.0')})`);
  } else if (node.type === 'xform.rotate_z') {
    parts.push(`.rotateZ(${emitFn(p.angle || '0.0')})`);
  }
  return parts.join('');
}

/**
 * 生成单节点代码片段（供属性面板实时预览）
 */
export function emitNodeSnippet(node) {
  const def = getNodeDef(node.type);
  if (!def) return '';
  const emit = (val) => {
    try { return emitPythonExpr(val ?? '0.0').code; } catch { return String(val ?? '0.0'); }
  };
  const v = node.varName || `${def.varPrefix || 'o_item'}_1`;
  if (node.type === 'logic.var') {
    return `${node.props?.name || 'v1'} = ${emit(node.props?.expr || '0.0')}`;
  }
  if (node.type === 'logic.query_param') {
    return `${node.props?.varName || 'h_head'} = <solid>.parameters()['${node.props?.key || 'H'}']`;
  }
  if (node.type === 'port.point') {
    const p = node.props || {};
    return `s.setPoint((${emit(p.posX)}, ${emit(p.posY)}, ${emit(p.posZ)}), (${emit(p.dirX)}, ${emit(p.dirY)}, ${emit(p.dirZ)}))`;
  }
  if (node.type === 'dim.linear') {
    const p = node.props || {};
    return `s.setLinearDimension('${p.paramName || 'D'}', (${emit(p.p1X)}, ${emit(p.p1Y)}, ${emit(p.p1Z)}), (${emit(p.p2X)}, ${emit(p.p2Y)}, ${emit(p.p2Z)}))`;
  }
  if (node.type.startsWith('xform.')) {
    return `<input>${buildTransformChain(node, emit) || '  # (无变换)'}`;
  }
  if (node.type === 'bool.unite') return `o_base.uniteWith(o_tool)\no_tool.erase()`;
  if (node.type === 'bool.subtract') return `o_base.subtractFrom(o_tool)\no_tool.erase()`;
  if (node.type === 'bool.intersect') return `o_base.intersectWith(o_tool)\no_tool.erase()`;
  if (node.type === 'ext.loft') return `${v} = LOFT(s, e1, e2)\ne1.erase()\ne2.erase()`;
  if (node.type === 'ext.loft_pair') {
    const p = node.props || {};
    return [
      `e_a = ELLIPSE(s, R1=${emit(p.R1a)}, R2=${emit(p.R2a)}, A1=0.0, A2=2.0 * pi)`,
      `e_b = ELLIPSE(s, R1=${emit(p.R1b)}, R2=${emit(p.R2b)}, A1=0.0, A2=2.0 * pi).translate((${emit(p.dx)}, ${emit(p.dy)}, ${emit(p.H)}))`,
      `${v} = LOFT(s, e_a, e_b)`,
      `e_a.erase()`,
      `e_b.erase()`
    ].join('\n');
  }
  if (typeof def.emitCode === 'function') {
    const emitted = {};
    for (const param of def.params || []) {
      if (param.kind === 'select' || param.kind === 'hidden') continue;
      if (param.showWhen && !Object.entries(param.showWhen).every(([k, val]) => node.props?.[k] === val)) continue;
      emitted[param.key] = emit(node.props?.[param.key] ?? param.default);
    }
    return `${v} = ${def.emitCode(emitted, node.props || {})}`;
  }
  return '';
}

/**
 * 完整代码生成主入口
 */
export function generatePython(doc, options = {}) {
  const validation = validateGraph(doc);
  if (!validation.ok && !options.allowErrors) {
    return {
      ok: false,
      code: '',
      diagnostics: validation.diagnostics,
      stats: { nodes: (doc.nodes || []).length, lines: 0 }
    };
  }

  let needsMathImport = false;
  let usesStructural = false;
  const emit = (val) => {
    const res = emitPythonExpr(val ?? '0.0');
    if (res.needsMathImport) needsMathImport = true;
    return res.code;
  };

  const nodeMap = new Map((doc.nodes || []).map(n => [n.id, n]));
  const incoming = new Map();
  const outgoing = new Map();
  for (const n of doc.nodes || []) {
    incoming.set(n.id, []);
    outgoing.set(n.id, []);
  }
  for (const e of doc.edges || []) {
    if (incoming.has(e.to) && outgoing.has(e.from)) {
      incoming.get(e.to).push(e);
      outgoing.get(e.from).push(e);
    }
  }

  // 检查是否使用了 structural 模块
  for (const n of doc.nodes || []) {
    const def = getNodeDef(n.type);
    if (def?.module === 'structural') usesStructural = true;
  }

  // 变量名分配器
  const prefixCounts = new Map();
  const usedNames = new Set((doc.parameters || []).map(p => p.name));
  for (const vn of validation.varOrder || []) {
    if (vn.props?.name) usedNames.add(vn.props.name);
  }
  const allocVarName = (node, fallbackPrefix = 'o_solid') => {
    if (node.varName && node.varName.trim()) {
      usedNames.add(node.varName.trim());
      return node.varName.trim();
    }
    const def = getNodeDef(node.type);
    const prefix = def?.varPrefix || fallbackPrefix;
    let idx = (prefixCounts.get(prefix) || 0) + 1;
    while (usedNames.has(`${prefix}_${idx}`)) idx++;
    prefixCounts.set(prefix, idx);
    const name = `${prefix}_${idx}`;
    usedNames.add(name);
    return name;
  };

  const bodyLines = [];

  // 阶段 A：局部变量区
  for (const vn of validation.varOrder || []) {
    const vname = String(vn.props?.name || '').trim();
    if (!vname) continue;
    bodyLines.push(`${vname} = ${emit(vn.props?.expr || '0.0')}`);
  }

  // 阶段 B：实体与截面求值（支持连续单链变换折叠）
  const emittedVar = new Map(); // nodeId -> python variable name
  const queryNodesBySource = new Map();
  for (const n of doc.nodes || []) {
    if (n.type === 'logic.query_param') {
      const e = (incoming.get(n.id) || []).find(x => x.toPort === 'in');
      if (e) {
        if (!queryNodesBySource.has(e.from)) queryNodesBySource.set(e.from, []);
        queryNodesBySource.get(e.from).push(n);
      }
    }
  }

  function emitQueryAfter(sourceId, varName) {
    const qns = queryNodesBySource.get(sourceId) || [];
    for (const qn of qns) {
      const qv = String(qn.props?.varName || 'h_head').trim();
      const qk = String(qn.props?.key || 'H').trim();
      bodyLines.push(`${qv} = ${varName}.parameters()['${qk}']`);
    }
  }
  function emitColorIfSet(node, varName) {
    if (!node || !varName) return;
    const c = node.props?.color;
    if (isValidAci(c)) {
      bodyLines.push(`${varName}.setColor(${Number(c)})`);
    }
  }


  // 识别被折叠进上游的纯变换链节点
  function isSingleConsumerTransform(nodeId) {
    const n = nodeMap.get(nodeId);
    return Boolean(n && n.type.startsWith('xform.'));
  }

  function emitGeomNode(nodeId) {
    if (emittedVar.has(nodeId)) return emittedVar.get(nodeId);
    const node = nodeMap.get(nodeId);
    if (!node) return null;
    const def = getNodeDef(node.type);

    // 情况 1：变换节点 → 追溯整条连续变换链直到源节点
    if (node.type.startsWith('xform.')) {
      const chain = [];
      let cur = node;
      while (cur && cur.type.startsWith('xform.')) {
        chain.unshift(cur);
        const inEdge = (incoming.get(cur.id) || []).find(e => e.toPort === 'in');
        cur = inEdge ? nodeMap.get(inEdge.from) : null;
      }
      if (!cur) return null;

      const suffix = chain.map(c => buildTransformChain(c, emit)).join('');

      // 如果源节点是直接图元且无 query 挂在源节点上，直接单行折叠发射
      const curDef = getNodeDef(cur.type);
      const curQueries = queryNodesBySource.get(cur.id) || [];
      if (typeof curDef?.emitCode === 'function' && curQueries.length === 0 && !emittedVar.has(cur.id)) {
        const emittedParams = {};
        for (const param of curDef.params || []) {
          if (param.kind === 'select' || param.kind === 'hidden') continue;
          if (param.showWhen && !Object.entries(param.showWhen).every(([k, val]) => cur.props?.[k] === val)) continue;
          emittedParams[param.key] = emit(cur.props?.[param.key] ?? param.default);
        }
        const varName = allocVarName(node.varName ? node : cur);
        bodyLines.push(`${varName} = ${curDef.emitCode(emittedParams, cur.props || {})}${suffix}`);
        emitColorIfSet(cur, varName);
        emittedVar.set(cur.id, varName);
        for (const c of chain) {
          emittedVar.set(c.id, varName);
          emitQueryAfter(c.id, varName);
        }
        return varName;
      }

      // 否则先发射源节点，再对变量追加变换
      const srcVar = emitGeomNode(cur.id);
      if (suffix) {
        bodyLines.push(`${srcVar}${suffix}`);
      }
      for (const c of chain) {
        emittedVar.set(c.id, srcVar);
        emitQueryAfter(c.id, srcVar);
      }
      return srcVar;
    }

    // 情况 2：双椭圆放样一体快捷块
    if (node.type === 'ext.loft_pair') {
      const p = node.props || {};
      const varName = allocVarName(node, 'o_loft');
      const ea = `${varName}_e1`;
      const eb = `${varName}_e2`;
      bodyLines.push(`${ea} = ELLIPSE(s, R1=${emit(p.R1a)}, R2=${emit(p.R2a)}, A1=0.0, A2=2.0 * pi)`);
      bodyLines.push(`${eb} = ELLIPSE(s, R1=${emit(p.R1b)}, R2=${emit(p.R2b)}, A1=0.0, A2=2.0 * pi).translate((${emit(p.dx || '0.0')}, ${emit(p.dy || '0.0')}, ${emit(p.H)}))`);
      bodyLines.push(`${varName} = LOFT(s, ${ea}, ${eb})`);
      bodyLines.push(`${ea}.erase()`);
      bodyLines.push(`${eb}.erase()`);
      emitColorIfSet(node, varName);
      emittedVar.set(node.id, varName);
      emitQueryAfter(node.id, varName);
      return varName;
    }

    // 情况 3：双截面放样 LOFT
    if (node.type === 'ext.loft') {
      const e1 = (incoming.get(node.id) || []).find(e => e.toPort === 'p1');
      const e2 = (incoming.get(node.id) || []).find(e => e.toPort === 'p2');
      if (!e1 || !e2) return null;
      const v1 = emitGeomNode(e1.from);
      const v2 = emitGeomNode(e2.from);
      const varName = allocVarName(node, 'o_loft');
      bodyLines.push(`${varName} = LOFT(s, ${v1}, ${v2})`);
      bodyLines.push(`${v1}.erase()`);
      bodyLines.push(`${v2}.erase()`);
      emitColorIfSet(node, varName);
      emittedVar.set(node.id, varName);
      emitQueryAfter(node.id, varName);
      return varName;
    }

    // 情况 4：布尔运算（UNITE / SUBTRACT / INTERSECT）
    if (node.type === 'bool.unite' || node.type === 'bool.subtract' || node.type === 'bool.intersect') {
      const inEdges = incoming.get(node.id) || [];
      const baseEdge = inEdges.find(e => e.toPort === 'base');
      if (!baseEdge) return null;
      const baseVar = emitGeomNode(baseEdge.from);

      if (node.type === 'bool.unite') {
        const count = Math.max(1, Number(node.props?.toolCount) || 1);
        for (let i = 1; i <= count; i++) {
          const te = inEdges.find(e => e.toPort === `tool_${i}`);
          if (!te) continue;
          const toolVar = emitGeomNode(te.from);
          bodyLines.push(`${baseVar}.uniteWith(${toolVar})`);
          bodyLines.push(`${toolVar}.erase()`);
        }
      } else if (node.type === 'bool.subtract') {
        const te = inEdges.find(e => e.toPort === 'tool');
        if (te) {
          const toolVar = emitGeomNode(te.from);
          // 已核实方向：main_obj.subtractFrom(cutter_obj) + cutter_obj.erase()
          bodyLines.push(`${baseVar}.subtractFrom(${toolVar})`);
          bodyLines.push(`${toolVar}.erase()`);
        }
      } else if (node.type === 'bool.intersect') {
        const te = inEdges.find(e => e.toPort === 'tool');
        if (te) {
          const toolVar = emitGeomNode(te.from);
          bodyLines.push(`${baseVar}.intersectWith(${toolVar})`);
          bodyLines.push(`${toolVar}.erase()`);
        }
      }

      emitColorIfSet(node, baseVar);
      emittedVar.set(node.id, baseVar);
      emitQueryAfter(node.id, baseVar);
      return baseVar;
    }

    // 情况 5：标准图元节点
    if (typeof def?.emitCode === 'function') {
      const emittedParams = {};
      for (const param of def.params || []) {
        if (param.kind === 'select' || param.kind === 'hidden') continue;
        if (param.showWhen && !Object.entries(param.showWhen).every(([k, val]) => node.props?.[k] === val)) continue;
        emittedParams[param.key] = emit(node.props?.[param.key] ?? param.default);
      }
      const varName = allocVarName(node);
      bodyLines.push(`${varName} = ${def.emitCode(emittedParams, node.props || {})}`);
      if (isColorableNodeDef(def)) emitColorIfSet(node, varName);
      emittedVar.set(node.id, varName);
      emitQueryAfter(node.id, varName);
      return varName;
    }

    return null;
  }

  // 从全部根实体节点出发后序生成
  const rootNodes = (doc.nodes || []).filter(n => {
    const def = getNodeDef(n.type);
    if (!def || (def.outputs || []).length === 0) return false;
    if (n.type === 'logic.var' || n.type === 'logic.query_param') return false;
    const consumingOuts = (outgoing.get(n.id) || []).filter(e => {
      const tgt = nodeMap.get(e.to);
      const inp = tgt ? getNodeInputs(tgt).find(p => p.id === e.toPort) : null;
      return !inp?.nonConsuming;
    });
    return consumingOuts.length === 0;
  });

  for (const rn of rootNodes) {
    emitGeomNode(rn.id);
  }

  // 阶段 C：端口区（按 portIndex 升序）
  const portNodes = (doc.nodes || [])
    .filter(n => n.type === 'port.point')
    .sort((a, b) => (Number(a.props?.portIndex) || 1) - (Number(b.props?.portIndex) || 1));

  for (const pn of portNodes) {
    const p = pn.props || {};
    bodyLines.push(
      `s.setPoint((${emit(p.posX || '0.0')}, ${emit(p.posY || '0.0')}, ${emit(p.posZ || '0.0')}), (${emit(p.dirX || '-1.0')}, ${emit(p.dirY || '0.0')}, ${emit(p.dirZ || '0.0')}))`
    );
  }

  // 阶段 D：线性标注区
  const dimNodes = (doc.nodes || []).filter(n => n.type === 'dim.linear');
  for (const dn of dimNodes) {
    const p = dn.props || {};
    const pname = String(p.paramName || 'D').replace(/'/g, '');
    bodyLines.push(
      `s.setLinearDimension('${pname}', (${emit(p.p1X || '0.0')}, ${emit(p.p1Y || '0.0')}, ${emit(p.p1Z || '0.0')}), (${emit(p.p2X || '100.0')}, ${emit(p.p2Y || '0.0')}, ${emit(p.p2Z || '0.0')}))`
    );
  }

  if (bodyLines.length === 0) {
    bodyLines.push('pass');
  }

  // 阶段 E：骨架装配
  const meta = doc.meta || {};
  const funcName = meta.funcName || 'CUSTOM_PART';
  const portsCount = portNodes.length > 0 ? String(portNodes.length) : String(meta.ports || 1);
  const firstPortEndtypes = (meta.firstPortEndtypes !== undefined && meta.firstPortEndtypes !== null && String(meta.firstPortEndtypes).trim() !== '')
    ? String(meta.firstPortEndtypes)
    : (meta.group === 'Support' ? '' : 'FL');

  const lines = [
    '# -*- coding: utf-8 -*-',
    'import sys',
    'try:',
    '    reload(sys)',
    "    sys.setdefaultencoding('utf-8')",
    'except (NameError, AttributeError):',
    '    pass',
    '',
    ...(needsMathImport ? ['import math'] : []),
    'from aqa.math import *',
    'from varmain.primitiv import *',
    'from varmain.var_basic import *',
    'from varmain.custom import *',
    ...(usesStructural ? ['from varmain.divsub.cste_001 import *'] : []),
    '',
    `@activate(Group="${meta.group || 'Custom'}", TooltipShort=${pyUnicode(meta.tooltipShort || funcName)}, TooltipLong=${pyUnicode(meta.tooltipLong || funcName)}, LengthUnit="${meta.lengthUnit || 'mm'}", Ports="${portsCount}", FirstPortEndtypes="${firstPortEndtypes}")`
  ];

  // 按 group 聚合并输出 @group + @param
  const paramsByGroup = new Map();
  for (const p of doc.parameters || []) {
    const g = p.group || 'MainDimensions';
    if (!paramsByGroup.has(g)) paramsByGroup.set(g, { tooltip: p.groupTooltip || g, list: [] });
    if (p.groupTooltip && !paramsByGroup.get(g).tooltip) paramsByGroup.get(g).tooltip = p.groupTooltip;
    paramsByGroup.get(g).list.push(p);
  }

  for (const [gName, gData] of paramsByGroup.entries()) {
    lines.push(`@group("${gName}", TooltipLong=${pyUnicode(gData.tooltip || gName)})`);
    for (const p of gData.list) {
      const parts = [
        `${p.name}=${p.type || 'LENGTH'}`,
        `TooltipShort=${pyUnicode(p.tooltipShort || p.name)}`,
        `TooltipLong=${pyUnicode(p.tooltipLong || p.tooltipShort || p.name)}`
      ];
      if (p.ask4Dist) parts.push('Ask4Dist=True');
      lines.push(`@param(${parts.join(', ')})`);
    }
  }

  const sigParams = ['s'];
  for (const p of doc.parameters || []) {
    sigParams.push(`${p.name}=${formatDefaultLiteral(p)}`);
  }
  sigParams.push(`ID=${pyUnicode(meta.defaultId || funcName)}`);
  sigParams.push('**kw');

  lines.push(`def ${funcName}(${sigParams.join(', ')}):`);
  for (const bl of bodyLines) {
    lines.push(`    ${bl}`);
  }
  lines.push('');

  const code = lines.join('\n');

  // 终检：严禁出现非法真机方法
  for (const bad of FORBIDDEN_METHODS) {
    if (code.includes(bad)) {
      throw new Error(`代码生成器安全拦截：输出包含禁止方法 ${bad}`);
    }
  }

  return {
    ok: validation.ok,
    code,
    diagnostics: validation.diagnostics,
    stats: {
      nodes: (doc.nodes || []).length,
      edges: (doc.edges || []).length,
      ports: portNodes.length,
      lines: lines.length
    }
  };
}

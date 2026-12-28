// -*- coding: utf-8 -*-
/**
 * 统一积木节点注册表与分组索引（单源真相）
 * 汇总原生（6）+ EXT（15含双椭圆一体）+ var_basic（6）+ structural（4）+ 变换（5）+ 布尔（3）+ 端口标注（2）+ 逻辑（2）
 * 提供：图元完整资料卡 getNodeInfo、统一搜索 searchNodes、画布快速定位 resolveProfileLocateAction
 */

import { NATIVE_NODES } from './catalog_native.js';
import { EXT_NODES } from './catalog_ext.js';
import { EXTRA_NODES } from './catalog_extra.js';
import { isColorableNodeDef } from './aci_color.js';

export const NODE_GROUPS = [
  { id: 'native', label: '原生图元 (Native)', labelEn: 'Native Primitives', defaultOpen: true, color: '#2563eb' },
  { id: 'ext_elbow', label: '弯头 (EXT)', labelEn: 'Elbows (EXT)', defaultOpen: true, color: '#0284c7' },
  { id: 'ext_head', label: '封头 (EXT)', labelEn: 'Heads (EXT)', defaultOpen: false, color: '#0284c7' },
  { id: 'ext_sphere', label: '球与椭球 (EXT)', labelEn: 'Spheres & Ellipsoids', defaultOpen: false, color: '#0284c7' },
  { id: 'ext_transition', label: '过渡与放样 (EXT)', labelEn: 'Transitions & Loft', defaultOpen: false, color: '#0284c7' },
  { id: 'var_basic', label: '派生与连接 (var_basic)', labelEn: 'Derived (var_basic)', defaultOpen: false, color: '#0d9488' },
  { id: 'structural', label: '型钢与过渡 (Structural)', labelEn: 'Structural & Fasteners', defaultOpen: false, color: '#4f46e5' },
  { id: 'transform', label: '几何变换', labelEn: 'Transforms', defaultOpen: true, color: '#0891b2' },
  { id: 'boolean', label: '布尔运算', labelEn: 'Booleans', defaultOpen: true, color: '#7c3aed' },
  { id: 'annotation', label: '端口与标注', labelEn: 'Ports & Dimensions', defaultOpen: true, color: '#d97706' },
  { id: 'logic', label: '变量与查询', labelEn: 'Variables & Queries', defaultOpen: true, color: '#475569' }
];

export const ALL_NODES = [...NATIVE_NODES, ...EXT_NODES, ...EXTRA_NODES];

export const NODE_REGISTRY = Object.freeze(
  ALL_NODES.reduce((acc, def) => {
    acc[def.type] = def;
    return acc;
  }, {})
);

export function getNodeDef(type) {
  return NODE_REGISTRY[type] || null;
}

export function getGroupInfo(groupId) {
  return NODE_GROUPS.find(x => x.id === groupId) || {
    id: groupId || 'other',
    label: groupId || '其他',
    labelEn: groupId || 'Other',
    color: '#2563eb'
  };
}

export function getGroupColor(groupId) {
  return getGroupInfo(groupId).color;
}

export function getDefaultProps(type) {
  const def = getNodeDef(type);
  if (!def) return {};
  const props = {};
  for (const p of def.params || []) {
    props[p.key] = p.default;
  }
  return props;
}

/**
 * 动态计算节点输入端口列表（支持 bool.unite 动态 tool_1..N）
 */
export function getNodeInputs(node) {
  const def = getNodeDef(node?.type);
  if (!def) return [];
  if (def.dynamicTools) {
    const count = Math.max(1, Math.min(8, Number(node?.props?.toolCount) || 1));
    const inputs = [{ id: 'base', label: '主实体 base', dataType: 'solid' }];
    for (let i = 1; i <= count; i++) {
      inputs.push({ id: `tool_${i}`, label: `合并体 ${i}`, dataType: 'solid' });
    }
    return inputs;
  }
  return def.inputs || [];
}

/**
 * 获取节点输出端口列表
 */
export function getNodeOutputs(node) {
  const def = getNodeDef(node?.type);
  return def ? (def.outputs || []) : [];
}

/**
 * 中英文 / API 名 / 拼音简拼搜索（积木库与属性面板共用）
 */
export function searchNodes(query) {
  const q = String(query || '').trim().toLowerCase();
  if (!q) return ALL_NODES;
  return ALL_NODES.filter(def => {
    if (def.title.toLowerCase().includes(q)) return true;
    if (def.apiName.toLowerCase().includes(q)) return true;
    if (def.type.toLowerCase().includes(q)) return true;
    if (def.summary && def.summary.toLowerCase().includes(q)) return true;
    if (Array.isArray(def.aliases) && def.aliases.some(a => a.toLowerCase().includes(q))) return true;
    return false;
  });
}

/**
 * 判断两个端口类型是否兼容
 */
export function isPortTypeCompatible(fromType, toType) {
  if (!fromType || !toType) return false;
  if (fromType === toType) return true;
  if (toType === 'any_geom' && (fromType === 'solid' || fromType === 'profile')) return true;
  if (fromType === 'any_geom' && (toType === 'solid' || toType === 'profile')) return true;
  return false;
}

// ============================================================================
// 图元完整元数据推导（单源真相：供属性面板「图元信息」卡片与帮助文档共用）
// ============================================================================

const SPECIAL_SIGNATURES = {
  'prim.cylinder': 'CYLINDER(s, R, H, O=0.0) | CYLINDER(s, R1, R2, H, O=0.0)',
  'prim.pyramid': 'PYRAMID(s, L, W, H, HT=0.0)',
  'ext.arc3ds': 'ARC3DS(s, D, R, A, S, D2=0.0)',
  'ext.loft': 'LOFT(s, p1, p2); p1.erase(); p2.erase()',
  'ext.loft_pair': 'e1 = ELLIPSE(s, R1a, R2a); e2 = ELLIPSE(s, R1b, R2b).translate((dx, dy, H)); LOFT(s, e1, e2)',
  'struct.cste': 'CSTE_<H|I|U|L|T|C|O|R|F|Z>(s, H, B, T1, T2, L)',
  'struct.fastener': 'CBOLT6_001(s, D, L) | CNUT6_001(s, D, L) | NUT_BOLT_HEAD_6_001(s, D, L)',
  'xform.transform': 'obj.rotateX(rotX).rotateY(rotY).rotateZ(rotZ).translate((tx, ty, tz))',
  'xform.translate': 'obj.translate((tx, ty, tz))',
  'xform.rotate_x': 'obj.rotateX(angle)',
  'xform.rotate_y': 'obj.rotateY(angle)',
  'xform.rotate_z': 'obj.rotateZ(angle)',
  'bool.unite': 'o_base.uniteWith(o_tool); o_tool.erase()',
  'bool.subtract': 'o_base.subtractFrom(o_tool); o_tool.erase()',
  'bool.intersect': 'o_base.intersectWith(o_tool); o_tool.erase()',
  'port.point': 's.setPoint((posX, posY, posZ), (dirX, dirY, dirZ))',
  'dim.linear': "s.setLinearDimension('paramName', (p1X, p1Y, p1Z), (p2X, p2Y, p2Z))",
  'logic.var': '<name> = <expr>',
  'logic.query_param': "<varName> = obj.parameters()['<key>']"
};

const EXTRA_RULES_BY_TYPE = {
  'prim.box': [
    'BOX 特殊轴向：H 沿 X 轴、L 沿 Y 轴、W 沿 Z 轴，质心位于原点 (0,0,0)。'
  ],
  'prim.cylinder': [
    '内孔半径需满足 O = 0（实心）或 0 < O < R（空心）。',
    '壁厚 (R - O) 过小或高度 H <= 3.5 mm 时将给出薄壁/过薄警告。'
  ],
  'prim.cone': [
    'R1 = R2 时建议改用 CYLINDER，避免退化圆台。',
    '偏心量 E 沿 +X 偏移顶圆心。'
  ],
  'prim.torus': [
    '必须满足大环半径 R1 > 管截半径 R2，否则产生自交几何。'
  ],
  'prim.pyramid': [
    'HT = 0 为尖顶四棱锥；平顶四棱台须满足 HT > H（可按 H * D1 / (D1 - D2) 计算）。'
  ],
  'ext.arc3d': [
    '注意：D 为管半径（非直径），且弯曲半径须满足 R > D。',
    '弯曲角度 A 为角度制（deg），范围 0 < A <= 360。'
  ],
  'ext.arc3d2': [
    '注意：D、D2 均为管半径（非直径），且须满足 R > max(D, D2)。'
  ],
  'ext.arc3ds': [
    '注意：D、D2 均为管半径，节数 S 须为 >= 2 的整数，且 R > max(D, D2)。'
  ],
  'ext.spheresegment': [
    '须满足下底距球心 Q 与高度 P 落在球体 [-R, R] 有效区间内。'
  ],
  'ext.ellipsoidsegment': [
    'Plant 3D 约束：禁止 RX < RY（X 半轴须 >= Y/Z 半轴）。'
  ],
  'ext.ellipse': [
    '输出 2D 截面 profile（非实体），须接入 LOFT 节点生成实体；A1/A2 使用弧度（rad）。'
  ],
  'ext.loft': [
    '必须同时连接两个 profile 截面（p1 与 p2），放样后自动调用 erase() 释放原截面。'
  ],
  'bool.unite': [
    '主实体 base 与各合并体 tool 均为单次消费，合并后自动对 tool 执行 erase()。'
  ],
  'bool.subtract': [
    '从主实体 base 中切除 tool（o_base.subtractFrom(o_tool)），切除后自动 erase(tool)。'
  ],
  'bool.intersect': [
    '取 base 与 tool 的公共交集，运算后自动 erase(tool)。'
  ],
  'port.point': [
    '朝向向量 (dirX, dirY, dirZ) 不可为零向量，建议使用单位方向向量指向管道外侧。'
  ],
  'dim.linear': [
    '绑定的顶层参数建议在 @param 中勾选「插入时询问尺寸 (Ask4Dist)」。'
  ],
  'logic.var': [
    '变量名须为合法 Python 标识符且不可与顶层 @param 或保留字重名；表达式不可循环引用。'
  ],
  'logic.query_param': [
    '非消费引用上游体素，可安全读取封头真实高度等只读参数（如 key="H"）。'
  ]
};

/**
 * 推导节点的标准 Python 函数/调用签名
 */
export function getNodeSignature(def) {
  if (!def) return '';
  if (def.signature) return def.signature;
  if (SPECIAL_SIGNATURES[def.type]) return SPECIAL_SIGNATURES[def.type];
  const visible = (def.params || []).filter(p => p.kind !== 'hidden' && p.kind !== 'select');
  const args = ['s', ...visible.map(p => (p.default !== undefined && p.default !== '' ? `${p.key}=${p.default}` : p.key))];
  return `${def.apiName}(${args.join(', ')})`;
}

/**
 * 推导单个参数的类型/单位说明
 */
function describeParam(p) {
  let type = '数值/表达式';
  let unit = 'mm';
  let exprSupported = true;

  if (p.kind === 'select') {
    type = '枚举';
    unit = '-';
    exprSupported = false;
  } else if (p.kind === 'param_ref') {
    type = '参数引用';
    unit = '-';
    exprSupported = false;
  } else if (p.kind === 'ident') {
    type = '标识符';
    unit = '-';
    exprSupported = false;
  } else if (p.kind === 'text') {
    type = '文本键';
    unit = '-';
    exprSupported = false;
  } else {
    const lbl = String(p.label || '');
    const key = String(p.key || '');
    if (lbl.includes('°') || lbl.includes('角度') || key.startsWith('rot') || key === 'angle' || key === 'A' || /^A[1-4]$/.test(key)) {
      if (lbl.includes('rad')) {
        type = '角度 (弧度)';
        unit = 'rad';
      } else {
        type = '角度';
        unit = 'deg';
      }
    } else if (key === 'S' || key === 'portIndex') {
      type = '正整数';
      unit = '-';
    } else if (key.startsWith('dir')) {
      type = '方向分量';
      unit = '无量纲';
    } else if (key === 'expr') {
      type = '数学表达式';
      unit = '任意';
    } else {
      type = '尺寸';
      unit = 'mm';
    }
  }

  const constraints = [];
  if (p.positive) constraints.push('> 0');
  if (p.nonNegative) constraints.push('>= 0');
  if (p.kind === 'select' && Array.isArray(p.options)) {
    constraints.push(`可选: ${p.options.map(o => o.value).join('/')}`);
  }

  return {
    key: p.key,
    label: p.label || p.key,
    type,
    unit,
    defaultVal: p.default !== undefined ? String(p.default) : '',
    desc: p.tooltip || p.label || p.key,
    constraint: constraints.join(' · '),
    exprSupported
  };
}

/**
 * 推导节点的校验规则与工程注意事项列表
 */
export function getNodeRules(def) {
  if (!def) return [];
  const rules = [];
  const visible = (def.params || []).filter(p => p.kind !== 'hidden');
  const posKeys = visible.filter(p => p.positive).map(p => p.key);
  const nonNegKeys = visible.filter(p => p.nonNegative).map(p => p.key);
  if (posKeys.length > 0) rules.push(`正数约束：${posKeys.join(', ')} 必须 > 0。`);
  if (nonNegKeys.length > 0) rules.push(`非负约束：${nonNegKeys.join(', ')} 必须 >= 0。`);
  if (Array.isArray(EXTRA_RULES_BY_TYPE[def.type])) {
    rules.push(...EXTRA_RULES_BY_TYPE[def.type]);
  }
  if (rules.length === 0) {
    rules.push('所有数值参数均支持引用顶层 @param、局部变量及 Plant 3D 数学函数表达式。');
  }
  return rules;
}

/**
 * 获取节点完整图元信息（用于属性面板「图元信息」区块与单元测试）
 * @param {string|object} typeOrNode 节点类型字符串、节点定义或节点实例
 */
export function getNodeInfo(typeOrNode) {
  const type = typeof typeOrNode === 'string' ? typeOrNode : typeOrNode?.type;
  const def = getNodeDef(type);
  if (!def) return null;

  const groupInfo = getGroupInfo(def.group);
  const nodeSample = typeof typeOrNode === 'object' && typeOrNode?.props ? typeOrNode : { type: def.type, props: {} };
  const inputs = getNodeInputs(nodeSample);
  const outputs = getNodeOutputs(nodeSample);
  const visibleParams = (def.params || []).filter(p => p.kind !== 'hidden');
  const colorable = isColorableNodeDef(def);

  return {
    type: def.type,
    title: def.title,
    apiName: def.apiName,
    displayTitle: `${def.title} (${def.apiName})`,
    signature: getNodeSignature(def),
    group: def.group,
    groupLabel: groupInfo.label,
    groupLabelEn: groupInfo.labelEn,
    groupColor: groupInfo.color,
    description: def.summary || `${def.title} (${def.apiName})`,
    basePoint: def.basePoint || '原点 (0,0,0)',
    axis: def.axis || '默认局部坐标系',
    axisWarn: Boolean(def.axisWarn),
    params: visibleParams.map(describeParam),
    ports: {
      inputs: inputs.map(i => ({ id: i.id, label: i.label, dataType: i.dataType })),
      outputs: outputs.map(o => ({ id: o.id, label: o.label, dataType: o.dataType })),
      dynamicTools: Boolean(def.dynamicTools)
    },
    rules: getNodeRules(def),
    colorable,
    colorHint: colorable
      ? '支持 AutoCAD ACI 实体着色（1~255），设置后自动生成 o_xxx.setColor(N)。'
      : '该节点不直接生成独立着色实体（无 setColor 属性）。'
  };
}

/**
 * 查找当前画布中指定图元类型的全部节点（按 x → y → id 确定性排序）
 */
export function findCanvasNodesByType(doc, nodeType) {
  const nodes = (doc?.nodes || []).filter(n => n.type === nodeType);
  return [...nodes].sort((a, b) => {
    const ax = Number(a.x) || 0;
    const bx = Number(b.x) || 0;
    if (ax !== bx) return ax - bx;
    const ay = Number(a.y) || 0;
    const by = Number(b.y) || 0;
    if (ay !== by) return ay - by;
    return String(a.id).localeCompare(String(b.id));
  });
}

/**
 * 解析属性面板「快速搜索定位」选中某图元类型时的行为：
 * - 画布已有该类型节点：返回 { action: 'focus', nodeId, index, total, nodes }（连续触发循环定位下一个）
 * - 画布无该类型节点：返回 { action: 'add', nodeType, total: 0, nodes: [] }
 */
export function resolveProfileLocateAction(doc, nodeType, lastFocusedId = null) {
  const matches = findCanvasNodesByType(doc, nodeType);
  if (matches.length === 0) {
    return { action: 'add', nodeType, total: 0, index: -1, nodeId: null, nodes: [] };
  }
  const prevIdx = lastFocusedId ? matches.findIndex(n => n.id === lastFocusedId) : -1;
  const nextIdx = prevIdx >= 0 ? (prevIdx + 1) % matches.length : 0;
  return {
    action: 'focus',
    nodeType,
    nodeId: matches[nextIdx].id,
    index: nextIdx,
    total: matches.length,
    nodes: matches
  };
}

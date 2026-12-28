// -*- coding: utf-8 -*-
/**
 * var_basic 派生组合（6）+ structural 型钢/过渡/紧固件（4）+ 变换（5）+ 布尔（3）+ 端口标注（2）+ 逻辑变量（2）
 * bool.subtract 已核实为 o_base.subtractFrom(o_tool) + o_tool.erase()
 */

export const EXTRA_NODES = [
  // ---- var_basic 派生与连接 (var_basic) ----
  {
    type: 'basic.pipe',
    group: 'var_basic',
    module: 'primitiv',
    title: '直管段',
    apiName: 'PIPE',
    summary: '沿 +X 生成直管段并自动附带两端点',
    basePoint: '起点 (0,0,0)',
    axis: '沿 +X [0, L]',
    aliases: ['pipe', 'zhiguan', 'zg', '直管', '管段'],
    varPrefix: 'o_pipe',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'D', label: 'D (外径)', default: '114.3', inline: true, positive: true },
      { key: 'L', label: 'L (长度)', default: '100.0', inline: true, positive: true }
    ],
    autoPorts: (props) => [
      { pos: ['0.0', '0.0', '0.0'], dir: ['-1.0', '0.0', '0.0'] },
      { pos: [String(props.L || '100.0'), '0.0', '0.0'], dir: ['1.0', '0.0', '0.0'] }
    ],
    emitCode: (p) => `PIPE(s, D=${p.D}, L=${p.L})`
  },
  {
    type: 'basic.cornerbox',
    group: 'var_basic',
    module: 'primitiv',
    title: '角点方盒',
    apiName: 'CORNERBOX',
    summary: '角点在原点，L→+X, W→+Y, H→+Z（无 BOX 轴错位）',
    basePoint: '角点 (0,0,0)',
    axis: 'L→+X, W→+Y, H→+Z',
    aliases: ['cornerbox', 'jiaodian', 'jd', '角点方盒', '方块'],
    varPrefix: 'o_cbox',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'L', label: 'L (+X)', default: '300.0', inline: true, positive: true },
      { key: 'W', label: 'W (+Y)', default: '200.0', inline: true, positive: true },
      { key: 'H', label: 'H (+Z)', default: '100.0', inline: true, positive: true }
    ],
    emitCode: (p) => `CORNERBOX(s, L=${p.L}, W=${p.W}, H=${p.H})`
  },
  ...['OF', 'OM', 'MJ', 'PL'].map(code => ({
    type: `basic.con_${code.toLowerCase()}`,
    group: 'var_basic',
    module: 'primitiv',
    title: `管端连接 CON_${code}`,
    apiName: `CON_${code}`,
    summary: `var_basic 成品管端尺寸组合 CON_${code}`,
    basePoint: '端面 (0,0,0)',
    axis: '沿 +X',
    aliases: [`con_${code.toLowerCase()}`, '连接', '管端'],
    varPrefix: `o_con_${code.toLowerCase()}`,
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'D1', label: 'D1 (外径)', default: '114.3', inline: true, positive: true },
      { key: 'D2', label: 'D2 (内径)', default: '0.0', inline: false, nonNegative: true },
      { key: 'L', label: 'L (长度)', default: '100.0', inline: true, positive: true },
      { key: 'OF', label: 'OF (偏移)', default: '0.0', inline: false }
    ],
    emitCode: (p) => `CON_${code}(s, D1=${p.D1}, D2=${p.D2}, L=${p.L}, OF=${p.OF})`
  })),

  // ---- 型钢与过渡 / 紧固件 (structural) ----
  {
    type: 'struct.cste',
    group: 'structural',
    module: 'structural',
    title: '型钢截面拉伸',
    apiName: 'CSTE_*',
    summary: 'H/I/U/L/T/C/O/R/F/Z 十种型钢截面拉伸',
    basePoint: '截面原点 (0,0,0)',
    axis: '沿拉伸长度 L',
    aliases: ['cste', 'xinggang', 'xg', '型钢', 'H型钢', '槽钢', '角钢', '工字钢'],
    varPrefix: 'o_steel',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      {
        key: 'profileType',
        label: '型钢类型',
        kind: 'select',
        options: ['H', 'I', 'U', 'L', 'T', 'C', 'O', 'R', 'F', 'Z'].map(k => ({ value: k, label: `CSTE_${k}` })),
        default: 'H',
        inline: true
      },
      { key: 'H', label: 'H (截面高)', default: '200.0', inline: true, positive: true },
      { key: 'B', label: 'B (翼缘宽)', default: '100.0', inline: false, positive: true },
      { key: 'T1', label: 'T1 (腹板厚)', default: '5.5', inline: false, positive: true },
      { key: 'T2', label: 'T2 (翼缘厚)', default: '8.0', inline: false, positive: true },
      { key: 'L', label: 'L (长度)', default: '500.0', inline: true, positive: true }
    ],
    emitCode: (p, raw) => `CSTE_${raw.profileType || 'H'}(s, H=${p.H}, B=${p.B}, T1=${p.T1}, T2=${p.T2}, L=${p.L})`
  },
  {
    type: 'struct.adapt_sq2ro',
    group: 'structural',
    module: 'structural',
    title: '方变圆接头',
    apiName: 'CADAPT_SQ2RO',
    summary: '下方口 L×W 到上圆口 D 过渡接头',
    basePoint: '底面 (0,0,0)',
    axis: '沿 +Z',
    aliases: ['cadapt_sq2ro', 'fangbianyuan', 'fby', '方变圆'],
    varPrefix: 'o_sq2ro',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'L', label: 'L (方长)', default: '200.0', inline: true, positive: true },
      { key: 'W', label: 'W (方宽)', default: '200.0', inline: false, positive: true },
      { key: 'D', label: 'D (圆径)', default: '150.0', inline: true, positive: true },
      { key: 'H', label: 'H (高度)', default: '180.0', inline: true, positive: true }
    ],
    emitCode: (p) => `CADAPT_SQ2RO(s, L=${p.L}, W=${p.W}, D=${p.D}, H=${p.H})`
  },
  {
    type: 'struct.adapt_sq2sq',
    group: 'structural',
    module: 'structural',
    title: '方变方接头',
    apiName: 'CADAPT_SQ2SQ',
    summary: '下方口 L1×W1 到上方口 L2×W2 过渡接头',
    basePoint: '底面 (0,0,0)',
    axis: '沿 +Z',
    aliases: ['cadapt_sq2sq', 'fangbianfang', 'fbf', '方变方'],
    varPrefix: 'o_sq2sq',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'L1', label: 'L1 (底长)', default: '240.0', inline: true, positive: true },
      { key: 'W1', label: 'W1 (底宽)', default: '200.0', inline: false, positive: true },
      { key: 'L2', label: 'L2 (顶长)', default: '160.0', inline: true, positive: true },
      { key: 'W2', label: 'W2 (顶宽)', default: '140.0', inline: false, positive: true },
      { key: 'H', label: 'H (高度)', default: '180.0', inline: true, positive: true }
    ],
    emitCode: (p) => `CADAPT_SQ2SQ(s, L1=${p.L1}, W1=${p.W1}, L2=${p.L2}, W2=${p.W2}, H=${p.H})`
  },
  {
    type: 'struct.fastener',
    group: 'structural',
    module: 'structural',
    title: '螺栓 / 螺母',
    apiName: 'CNUT / CBOLT',
    summary: '紧固件子组：六角螺母与螺栓',
    basePoint: '端面 (0,0,0)',
    axis: '沿 +Z',
    aliases: ['nut', 'bolt', 'luoshuan', 'luomu', 'ls', 'lm', '螺栓', '螺母', '紧固件'],
    varPrefix: 'o_fastener',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      {
        key: 'kind',
        label: '紧固件',
        kind: 'select',
        options: [
          { value: 'NUT_BOLT_HEAD_6_001', label: 'NUT_BOLT_HEAD_6_001' },
          { value: 'CNUT6_001', label: 'CNUT6_001' },
          { value: 'CBOLT6_001', label: 'CBOLT6_001' },
          { value: 'CBOLT_001', label: 'CBOLT_001' }
        ],
        default: 'CBOLT6_001',
        inline: true
      },
      { key: 'D', label: 'D (直径)', default: '20.0', inline: true, positive: true },
      { key: 'L', label: 'L/H (长/高)', default: '60.0', inline: true, positive: true }
    ],
    emitCode: (p, raw) => `${raw.kind || 'CBOLT6_001'}(s, D=${p.D}, L=${p.L})`
  },

  // ---- 变换 (transform) ----
  {
    type: 'xform.transform',
    group: 'transform',
    module: 'primitiv',
    title: '复合变换',
    apiName: 'TRANSFORM',
    summary: '一次配置旋转 + 平移，自动折叠为单行方法链',
    basePoint: '继承输入',
    axis: '先旋转 XYZ 后平移',
    aliases: ['transform', 'bianhuan', 'bh', '变换', '旋转', '平移', 'xform'],
    inputs: [{ id: 'in', label: '输入', dataType: 'any_geom' }],
    outputs: [{ id: 'out', label: '输出', dataType: 'any_geom' }],
    params: [
      { key: 'rotX', label: 'rotX (°)', default: '0.0', inline: false },
      { key: 'rotY', label: 'rotY (°)', default: '90.0', inline: true },
      { key: 'rotZ', label: 'rotZ (°)', default: '0.0', inline: false },
      { key: 'tx', label: 'tx', default: '0.0', inline: true },
      { key: 'ty', label: 'ty', default: '0.0', inline: false },
      { key: 'tz', label: 'tz', default: '0.0', inline: false }
    ]
  },
  {
    type: 'xform.translate',
    group: 'transform',
    module: 'primitiv',
    title: '平移',
    apiName: 'translate',
    summary: '沿 (tx, ty, tz) 平移几何体或截面',
    basePoint: '继承输入',
    axis: '平移',
    aliases: ['translate', 'pingyi', 'py', '移动', '平移'],
    inputs: [{ id: 'in', label: '输入', dataType: 'any_geom' }],
    outputs: [{ id: 'out', label: '输出', dataType: 'any_geom' }],
    params: [
      { key: 'tx', label: 'tx', default: '0.0', inline: true },
      { key: 'ty', label: 'ty', default: '0.0', inline: true },
      { key: 'tz', label: 'tz', default: '0.0', inline: true }
    ]
  },
  ...['X', 'Y', 'Z'].map(ax => ({
    type: `xform.rotate_${ax.toLowerCase()}`,
    group: 'transform',
    module: 'primitiv',
    title: `绕 ${ax} 轴旋转`,
    apiName: `rotate${ax}`,
    summary: `绕 ${ax} 轴旋转指定角度（度）`,
    basePoint: '继承输入',
    axis: `绕 ${ax} 轴`,
    aliases: [`rotate${ax.toLowerCase()}`, 'xuanzhuan', 'xz', '旋转'],
    inputs: [{ id: 'in', label: '输入', dataType: 'any_geom' }],
    outputs: [{ id: 'out', label: '输出', dataType: 'any_geom' }],
    params: [{ key: 'angle', label: '角度 (°)', default: '90.0', inline: true }]
  })),

  // ---- 布尔运算 (boolean) ----
  {
    type: 'bool.unite',
    group: 'boolean',
    module: 'primitiv',
    title: '合并 (多路)',
    apiName: 'uniteWith',
    summary: '将 tool 合并到 base 并自动 erase(tool)',
    basePoint: '继承 base',
    axis: '布尔并集',
    aliases: ['unite', 'unitewith', 'hebing', 'hb', '合并', '并集'],
    dynamicTools: true,
    inputs: [
      { id: 'base', label: '主实体 base', dataType: 'solid' },
      { id: 'tool_1', label: '合并体 1', dataType: 'solid' }
    ],
    outputs: [{ id: 'out', label: '合并结果', dataType: 'solid' }],
    params: [{ key: 'toolCount', label: '合并槽数', kind: 'hidden', default: 1 }]
  },
  {
    type: 'bool.subtract',
    group: 'boolean',
    module: 'primitiv',
    title: '相减 (挖孔)',
    apiName: 'subtractFrom',
    summary: '从 base 减去 tool：o_base.subtractFrom(o_tool) + erase',
    basePoint: '继承 base',
    axis: '布尔差集',
    aliases: ['subtract', 'subtractfrom', 'xiangjian', 'xj', 'wakong', 'wk', '相减', '挖孔', '差集'],
    inputs: [
      { id: 'base', label: '主实体 base', dataType: 'solid' },
      { id: 'tool', label: '切除体 tool', dataType: 'solid' }
    ],
    outputs: [{ id: 'out', label: '相减结果', dataType: 'solid' }],
    params: []
  },
  {
    type: 'bool.intersect',
    group: 'boolean',
    module: 'primitiv',
    title: '相交 (交集)',
    apiName: 'intersectWith',
    summary: '取 base 与 tool 交集并自动 erase(tool)',
    basePoint: '继承 base',
    axis: '布尔交集',
    aliases: ['intersect', 'intersectwith', 'xiangjiao', 'jiaoji', '相交', '交集'],
    inputs: [
      { id: 'base', label: '主实体 base', dataType: 'solid' },
      { id: 'tool', label: '交集对象', dataType: 'solid' }
    ],
    outputs: [{ id: 'out', label: '相交结果', dataType: 'solid' }],
    params: []
  },

  // ---- 端口、标注与变量 (annotation / logic) ----
  {
    type: 'port.point',
    group: 'annotation',
    module: 'primitiv',
    title: '连接端口',
    apiName: 'setPoint',
    summary: '定义 Plant 3D 管道连接端口坐标与朝向',
    basePoint: '自定义',
    axis: 'dir 朝向',
    aliases: ['port', 'setpoint', 'duankou', 'dk', '端口', '连接口'],
    inputs: [],
    outputs: [],
    params: [
      { key: 'portIndex', label: '端口序号', default: '1', inline: true, positive: true },
      { key: 'posX', label: 'pos X', default: '0.0', inline: false },
      { key: 'posY', label: 'pos Y', default: '0.0', inline: false },
      { key: 'posZ', label: 'pos Z', default: '0.0', inline: false },
      { key: 'dirX', label: 'dir X', default: '-1.0', inline: false },
      { key: 'dirY', label: 'dir Y', default: '0.0', inline: false },
      { key: 'dirZ', label: 'dir Z', default: '0.0', inline: false }
    ]
  },
  {
    type: 'dim.linear',
    group: 'annotation',
    module: 'primitiv',
    title: '线性标注',
    apiName: 'setLinearDimension',
    summary: '在两点之间绑定顶层尺寸参数标注',
    basePoint: 'p1 → p2',
    axis: '标注线',
    aliases: ['dim', 'dimension', 'setlineardimension', 'biaozhu', 'bz', '标注', '尺寸标注'],
    inputs: [],
    outputs: [],
    params: [
      { key: 'paramName', label: '绑定参数', kind: 'param_ref', default: 'D', inline: true },
      { key: 'p1X', label: 'p1 X', default: '0.0', inline: false },
      { key: 'p1Y', label: 'p1 Y', default: '0.0', inline: false },
      { key: 'p1Z', label: 'p1 Z', default: '0.0', inline: false },
      { key: 'p2X', label: 'p2 X', default: '100.0', inline: false },
      { key: 'p2Y', label: 'p2 Y', default: '0.0', inline: false },
      { key: 'p2Z', label: 'p2 Z', default: '0.0', inline: false }
    ]
  },
  {
    type: 'logic.var',
    group: 'logic',
    module: 'primitiv',
    title: '局部变量',
    apiName: 'VAR',
    summary: '定义中间计算变量（如 r_fl = D_FL / 2.0）',
    basePoint: '标量',
    axis: '表达式',
    aliases: ['var', 'bianliang', 'bl', '变量', '公式', '计算'],
    inputs: [],
    outputs: [{ id: 'out', label: '数值', dataType: 'number' }],
    params: [
      { key: 'name', label: '变量名', kind: 'ident', default: 'r_1', inline: true },
      { key: 'expr', label: '表达式', default: 'D / 2.0', inline: true }
    ]
  },
  {
    type: 'logic.query_param',
    group: 'logic',
    module: 'primitiv',
    title: '查询体素参数',
    apiName: "parameters()['H']",
    summary: '读取封头等体素的真实计算高度（如 H）',
    basePoint: '只读引用',
    axis: '标量输出',
    aliases: ['query', 'parameters', 'chaxun', '高度查询', '封头高度'],
    inputs: [{ id: 'in', label: '体素引用', dataType: 'solid', nonConsuming: true }],
    outputs: [{ id: 'out', label: '数值', dataType: 'number' }],
    params: [
      { key: 'varName', label: '变量名', kind: 'ident', default: 'h_head', inline: true },
      { key: 'key', label: '参数键', kind: 'text', default: 'H', inline: true }
    ]
  }
];

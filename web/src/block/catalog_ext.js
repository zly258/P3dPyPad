// -*- coding: utf-8 -*-
/**
 * EXT 扩展图元节点目录（14 个原子图元 + 1 个双椭圆放样快捷组合块）
 * 对齐 Plant 3D extended.py 与 manifold_kernel.js
 */

export const EXT_NODES = [
  // ---- 弯头 (ext_elbow) ----
  {
    type: 'ext.arc3d',
    group: 'ext_elbow',
    module: 'primitiv',
    title: '标准弯头',
    apiName: 'ARC3D',
    summary: 'XY 平面弯曲；D 为管半径（非直径），需 R > D',
    basePoint: '切线交点 (0,0,0)',
    axis: 'XY 平面弯曲',
    aliases: ['arc3d', 'wantou', 'wt', '弯头', '90度弯头', 'elbow'],
    varPrefix: 'o_elbow',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'D', label: 'D (管半径!)', default: '57.15', inline: true, positive: true },
      { key: 'R', label: 'R (弯曲半径)', default: '152.4', inline: true, positive: true },
      { key: 'A', label: 'A (角度°)', default: '90.0', inline: true, positive: true }
    ],
    autoPorts: (props) => {
      const r = String(props.R || '152.4');
      const a = Number(props.A);
      if (Math.abs(a - 180) < 1e-3) {
        return [
          { pos: [r, '0.0', '0.0'], dir: ['1.0', '0.0', '0.0'] },
          { pos: [r, `2.0 * (${r})`, '0.0'], dir: ['1.0', '0.0', '0.0'] }
        ];
      }
      return [
        { pos: [r, '0.0', '0.0'], dir: ['1.0', '0.0', '0.0'] },
        { pos: ['0.0', r, '0.0'], dir: ['0.0', '1.0', '0.0'] }
      ];
    },
    emitCode: (p) => `ARC3D(s, D=${p.D}, R=${p.R}, A=${p.A})`
  },
  {
    type: 'ext.arc3d2',
    group: 'ext_elbow',
    module: 'primitiv',
    title: '变径弯头',
    apiName: 'ARC3D2',
    summary: 'D 端1管半径，D2 端2管半径（D2=0按D），需 R > max(D,D2)',
    basePoint: '切线交点 (0,0,0)',
    axis: 'XY 平面弯曲',
    aliases: ['arc3d2', 'bianjingwantou', 'bjwt', '变径弯头', '异径弯头'],
    varPrefix: 'o_elbow2',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'D', label: 'D (端1半径!)', default: '57.15', inline: true, positive: true },
      { key: 'D2', label: 'D2 (端2半径)', default: '44.45', inline: true, nonNegative: true },
      { key: 'R', label: 'R (弯曲半径)', default: '152.4', inline: true, positive: true },
      { key: 'A', label: 'A (角度°)', default: '90.0', inline: false, positive: true }
    ],
    autoPorts: (props) => [
      { pos: [String(props.R || '152.4'), '0.0', '0.0'], dir: ['1.0', '0.0', '0.0'] },
      { pos: ['0.0', String(props.R || '152.4'), '0.0'], dir: ['0.0', '1.0', '0.0'] }
    ],
    emitCode: (p) => `ARC3D2(s, D=${p.D}, D2=${p.D2}, R=${p.R}, A=${p.A})`
  },
  {
    type: 'ext.arc3ds',
    group: 'ext_elbow',
    module: 'primitiv',
    title: '虾米腰弯头',
    apiName: 'ARC3DS',
    summary: '分段弯头，S 为节数，D/D2 为管半径，需 R > max(D,D2)',
    basePoint: '切线交点 (0,0,0)',
    axis: 'XY 平面分段',
    aliases: ['arc3ds', 'xiamaiyao', 'xmy', '虾米腰', '分段弯头', 'miter'],
    varPrefix: 'o_elbows',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'D', label: 'D (端1半径!)', default: '100.0', inline: true, positive: true },
      { key: 'D2', label: 'D2 (0=等径)', default: '0.0', inline: false, nonNegative: true },
      { key: 'R', label: 'R (弯曲半径)', default: '300.0', inline: true, positive: true },
      { key: 'A', label: 'A (角度°)', default: '90.0', inline: false, positive: true },
      { key: 'S', label: 'S (节数)', default: '4', inline: true, positive: true }
    ],
    autoPorts: (props) => [
      { pos: [String(props.R || '300.0'), '0.0', '0.0'], dir: ['1.0', '0.0', '0.0'] },
      { pos: ['0.0', String(props.R || '300.0'), '0.0'], dir: ['0.0', '1.0', '0.0'] }
    ],
    emitCode: (p, raw) => {
      const d2Zero = String(raw.D2 ?? '0').trim() === '0' || String(raw.D2 ?? '').trim() === '0.0';
      return d2Zero
        ? `ARC3DS(s, D=${p.D}, R=${p.R}, A=${p.A}, S=${p.S})`
        : `ARC3DS(s, D=${p.D}, D2=${p.D2}, R=${p.R}, A=${p.A}, S=${p.S})`;
    }
  },

  // ---- 封头 (ext_head) ----
  {
    type: 'ext.ellipsoidhead',
    group: 'ext_head',
    module: 'primitiv',
    title: '标准椭球封头',
    apiName: 'ELLIPSOIDHEAD',
    summary: '底面圆心在原点沿 +Z，真实总高约 R/2（可查 parameters()["H"]）',
    basePoint: '底圆心 (0,0,0)',
    axis: '沿 +Z',
    aliases: ['ellipsoidhead', 'fengtou', 'ft', '封头', '椭球封头'],
    varPrefix: 'o_ehead',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [{ key: 'R', label: 'R (底半径)', default: '100.0', inline: true, positive: true }],
    autoPorts: () => [{ pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] }],
    emitCode: (p) => `ELLIPSOIDHEAD(s, R=${p.R})`
  },
  {
    type: 'ext.ellipsoidhead2',
    group: 'ext_head',
    module: 'primitiv',
    title: '2:1 椭球封头',
    apiName: 'ELLIPSOIDHEAD2',
    summary: '2:1 标准椭球封头（短半轴 = 0.5R），沿 +Z 生长',
    basePoint: '底圆心 (0,0,0)',
    axis: '沿 +Z',
    aliases: ['ellipsoidhead2', '2:1封头', '椭球封头2', 'ft2'],
    varPrefix: 'o_ehead2',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [{ key: 'R', label: 'R (底半径)', default: '100.0', inline: true, positive: true }],
    autoPorts: () => [{ pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] }],
    emitCode: (p) => `ELLIPSOIDHEAD2(s, R=${p.R})`
  },
  {
    type: 'ext.torispherichead',
    group: 'ext_head',
    module: 'primitiv',
    title: '碟形封头',
    apiName: 'TORISPHERICHEAD',
    summary: '碟形封头，沿 +Z 高约 0.3872R（兼容旧拼写 TORISPERICHEAD）',
    basePoint: '底圆心 (0,0,0)',
    axis: '沿 +Z',
    aliases: ['torispherichead', 'torisperichead', 'diexingfengtou', 'dxft', '碟形封头', '封头'],
    varPrefix: 'o_thead',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [{ key: 'R', label: 'R (底半径)', default: '100.0', inline: true, positive: true }],
    autoPorts: () => [{ pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] }],
    emitCode: (p) => `TORISPHERICHEAD(s, R=${p.R})`
  },
  {
    type: 'ext.torispherichead2',
    group: 'ext_head',
    module: 'primitiv',
    title: '带直边碟形封头',
    apiName: 'TORISPHERICHEAD2',
    summary: '带固定过渡小圆直边 SF 的碟形封头，沿 +Z',
    basePoint: '底圆心 (0,0,0)',
    axis: '沿 +Z',
    aliases: ['torispherichead2', '碟形封头2', '带直边封头'],
    varPrefix: 'o_thead2',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'R', label: 'R (底半径)', default: '100.0', inline: true, positive: true },
      { key: 'SF', label: 'SF (直边高)', default: '25.4', inline: true, nonNegative: true }
    ],
    autoPorts: () => [{ pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] }],
    emitCode: (p) => `TORISPHERICHEAD2(s, R=${p.R}, SF=${p.SF})`
  },
  {
    type: 'ext.torisphericheadh',
    group: 'ext_head',
    module: 'primitiv',
    title: '指定高碟形封头',
    apiName: 'TORISPHERICHEADH',
    summary: '指定总高 H 的碟形封头，沿 +Z [0, H]',
    basePoint: '底圆心 (0,0,0)',
    axis: '沿 +Z [0, H]',
    aliases: ['torisphericheadh', '指定高度封头', '碟形封头H'],
    varPrefix: 'o_theadh',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'R', label: 'R (底半径)', default: '100.0', inline: true, positive: true },
      { key: 'H', label: 'H (总高)', default: '45.0', inline: true, positive: true }
    ],
    autoPorts: () => [{ pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] }],
    emitCode: (p) => `TORISPHERICHEADH(s, R=${p.R}, H=${p.H})`
  },

  // ---- 球与椭球 (ext_sphere) ----
  {
    type: 'ext.sphere',
    group: 'ext_sphere',
    module: 'primitiv',
    title: '球体',
    apiName: 'SPHERE',
    summary: '球心在原点 (0,0,0)，半径 R',
    basePoint: '球心 (0,0,0)',
    axis: '中心对称',
    aliases: ['sphere', 'qiuti', 'qt', '球', '球体'],
    varPrefix: 'o_sph',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [{ key: 'R', label: 'R (半径)', default: '50.0', inline: true, positive: true }],
    emitCode: (p) => `SPHERE(s, R=${p.R})`
  },
  {
    type: 'ext.spheresegment',
    group: 'ext_sphere',
    module: 'primitiv',
    title: '球台 / 球冠',
    apiName: 'SPHERESEGMENT',
    summary: '下底圆心 (0,0,0)，沿 +Z 高 P，Q 为下底距球心 Z 距',
    basePoint: '下底圆心 (0,0,0)',
    axis: '沿 +Z [0, P]',
    aliases: ['spheresegment', 'qiutai', 'qiuguan', '球台', '球冠'],
    varPrefix: 'o_sphseg',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'R', label: 'R (球半径)', default: '100.0', inline: true, positive: true },
      { key: 'P', label: 'P (高度)', default: '40.0', inline: true, positive: true },
      { key: 'Q', label: 'Q (底距球心)', default: '20.0', inline: true }
    ],
    emitCode: (p) => `SPHERESEGMENT(s, R=${p.R}, P=${p.P}, Q=${p.Q})`
  },
  {
    type: 'ext.ellipsoidsegment',
    group: 'ext_sphere',
    module: 'primitiv',
    title: '旋转椭球片段',
    apiName: 'ELLIPSOIDSEGMENT',
    summary: '质心 (0,0,0)，RX→X, RY→Y/Z；禁止 RX < RY',
    basePoint: '质心 (0,0,0)',
    axis: 'RX→X, RY→Y/Z',
    aliases: ['ellipsoidsegment', 'tuoqiu', 'tq', '椭球', '椭球片段'],
    varPrefix: 'o_elseg',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'RX', label: 'RX (X半轴)', default: '80.0', inline: true, positive: true },
      { key: 'RY', label: 'RY (Y/Z半轴)', default: '50.0', inline: true, positive: true },
      { key: 'A1', label: 'A1', default: '360.0', inline: false },
      { key: 'A2', label: 'A2', default: '0.0', inline: false },
      { key: 'A3', label: 'A3', default: '0.0', inline: false },
      { key: 'A4', label: 'A4', default: '180.0', inline: false }
    ],
    emitCode: (p) => `ELLIPSOIDSEGMENT(s, RX=${p.RX}, RY=${p.RY}, A1=${p.A1}, A2=${p.A2}, A3=${p.A3}, A4=${p.A4})`
  },

  // ---- 过渡与放样 (ext_transition) ----
  {
    type: 'ext.roundrect',
    group: 'ext_transition',
    module: 'primitiv',
    title: '天圆地方',
    apiName: 'ROUNDRECT',
    summary: '底 L×W 矩形在 Z=0，顶 R2 圆在 (E,0,H)，自带双端口',
    basePoint: '底心 (0,0,0)',
    axis: '沿 +Z [0, H]',
    aliases: ['roundrect', 'tianyuan', 'tydf', '天圆地方', '方变圆'],
    varPrefix: 'o_rr',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'L', label: 'L (底长)', default: '200.0', inline: true, positive: true },
      { key: 'W', label: 'W (底宽)', default: '150.0', inline: true, positive: true },
      { key: 'H', label: 'H (高度)', default: '180.0', inline: true, positive: true },
      { key: 'R2', label: 'R2 (顶圆半径)', default: '60.0', inline: false, positive: true },
      { key: 'E', label: 'E (X偏心)', default: '0.0', inline: false }
    ],
    autoPorts: (props) => [
      { pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] },
      { pos: [String(props.E || '0.0'), '0.0', String(props.H || '180.0')], dir: ['0.0', '0.0', '1.0'] }
    ],
    emitCode: (p) => `ROUNDRECT(s, L=${p.L}, W=${p.W}, H=${p.H}, R2=${p.R2}, E=${p.E})`
  },
  {
    type: 'ext.ellipse',
    group: 'ext_transition',
    module: 'primitiv',
    title: '椭圆截面',
    apiName: 'ELLIPSE',
    summary: 'XY 平面二维椭圆轮廓（输出 profile，用于 LOFT 放样）',
    basePoint: '圆心 (0,0,0)',
    axis: 'XY 平面 (2D)',
    aliases: ['ellipse', 'tuoyuan', 'ty', '椭圆', '截面'],
    varPrefix: 'e_ell',
    inputs: [],
    outputs: [{ id: 'out', label: '截面', dataType: 'profile' }],
    params: [
      { key: 'R1', label: 'R1 (X半轴)', default: '60.0', inline: true, positive: true },
      { key: 'R2', label: 'R2 (Y半轴)', default: '40.0', inline: true, positive: true },
      { key: 'A1', label: 'A1 (起角rad)', default: '0.0', inline: false },
      { key: 'A2', label: 'A2 (终角rad)', default: '2.0 * pi', inline: false }
    ],
    emitCode: (p) => `ELLIPSE(s, R1=${p.R1}, R2=${p.R2}, A1=${p.A1}, A2=${p.A2})`
  },
  {
    type: 'ext.loft',
    group: 'ext_transition',
    module: 'primitiv',
    title: '双截面放样',
    apiName: 'LOFT',
    summary: '连接两个 profile 截面生成实体，自动 erase 两个截面',
    basePoint: '由截面决定',
    axis: '截面连线方向',
    aliases: ['loft', 'fangyang', 'fy', '放样', '双截面放样'],
    varPrefix: 'o_loft',
    inputs: [
      { id: 'p1', label: '截面 1', dataType: 'profile' },
      { id: 'p2', label: '截面 2', dataType: 'profile' }
    ],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: []
  },
  {
    type: 'ext.loft_pair',
    group: 'ext_transition',
    module: 'primitiv',
    title: '双椭圆放样 (一体)',
    apiName: 'ELLIPSE+LOFT',
    summary: '一键生成上下两椭圆截面 + LOFT + erase，大幅简化放样',
    basePoint: '下截面 (0,0,0)',
    axis: '沿 +Z [0, H]',
    aliases: ['loft_pair', '双椭圆放样', '一体放样', 'fy2'],
    varPrefix: 'o_loft',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'R1a', label: '下 R1', default: '60.0', inline: true, positive: true },
      { key: 'R2a', label: '下 R2', default: '40.0', inline: false, positive: true },
      { key: 'R1b', label: '上 R1', default: '40.0', inline: true, positive: true },
      { key: 'R2b', label: '上 R2', default: '30.0', inline: false, positive: true },
      { key: 'H', label: 'H (高度)', default: '120.0', inline: true, positive: true },
      { key: 'dx', label: '上偏移 X', default: '0.0', inline: false },
      { key: 'dy', label: '上偏移 Y', default: '0.0', inline: false }
    ],
    autoPorts: (props) => [
      { pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] },
      { pos: [String(props.dx || '0.0'), String(props.dy || '0.0'), String(props.H || '120.0')], dir: ['0.0', '0.0', '1.0'] }
    ]
  }
];

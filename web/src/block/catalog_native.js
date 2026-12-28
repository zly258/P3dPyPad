// -*- coding: utf-8 -*-
/**
 * 原生体素节点目录（6 类）
 * 严格对齐 Plant 3D varmain.primitiv 签名与轴向规范
 */

export const NATIVE_NODES = [
  {
    type: 'prim.box',
    group: 'native',
    module: 'primitiv',
    title: '方盒',
    apiName: 'BOX',
    summary: '质心在原点，注意特殊轴向 H→X, L→Y, W→Z',
    basePoint: '质心 (0,0,0)',
    axis: 'H→X, L→Y, W→Z',
    axisWarn: true,
    aliases: ['box', 'fanghe', 'fh', '长方体', '方盒', '方块'],
    varPrefix: 'o_box',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'L', label: 'L (Y轴)', default: '100.0', inline: true, positive: true },
      { key: 'W', label: 'W (Z轴)', default: '100.0', inline: true, positive: true },
      { key: 'H', label: 'H (X轴)', default: '100.0', inline: true, positive: true }
    ],
    emitCode: (p) => `BOX(s, L=${p.L}, W=${p.W}, H=${p.H})`
  },
  {
    type: 'prim.cylinder',
    group: 'native',
    module: 'primitiv',
    title: '圆柱 / 空心管',
    apiName: 'CYLINDER',
    summary: '底面圆心在原点沿 +Z 生长，支持圆/椭圆与同心内孔 O',
    basePoint: '底圆心 (0,0,0)',
    axis: '沿 +Z [0, H]',
    aliases: ['cylinder', 'yuanzhu', 'yz', '管', '圆柱', '空心管', '椭圆柱'],
    varPrefix: 'o_cyl',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'mode', label: '截面模式', kind: 'select', options: [{ value: 'round', label: '圆形 (R)' }, { value: 'ellipse', label: '椭圆 (R1, R2)' }], default: 'round', inline: false },
      { key: 'R', label: 'R (半径)', default: '50.0', inline: true, positive: true, showWhen: { mode: 'round' } },
      { key: 'R1', label: 'R1 (X半轴)', default: '50.0', inline: true, positive: true, showWhen: { mode: 'ellipse' } },
      { key: 'R2', label: 'R2 (Y半轴)', default: '30.0', inline: true, positive: true, showWhen: { mode: 'ellipse' } },
      { key: 'H', label: 'H (高度)', default: '100.0', inline: true, positive: true },
      { key: 'O', label: 'O (内孔半径)', default: '0.0', inline: true, nonNegative: true }
    ],
    autoPorts: (props) => [
      { pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] },
      { pos: ['0.0', '0.0', String(props.H || '100.0')], dir: ['0.0', '0.0', '1.0'] }
    ],
    emitCode: (p, raw) => {
      if (raw.mode === 'ellipse') {
        return `CYLINDER(s, R1=${p.R1}, R2=${p.R2}, H=${p.H}, O=${p.O})`;
      }
      return `CYLINDER(s, R=${p.R}, H=${p.H}, O=${p.O})`;
    }
  },
  {
    type: 'prim.cone',
    group: 'native',
    module: 'primitiv',
    title: '圆锥 / 圆台',
    apiName: 'CONE',
    summary: '底半径 R1 在 Z=0、顶半径 R2 在 Z=H，支持偏心 E',
    basePoint: '底圆心 (0,0,0)',
    axis: '沿 +Z, E→+X',
    aliases: ['cone', 'yuanzhui', 'yt', '圆台', '圆锥', '异径管', '大小头'],
    varPrefix: 'o_cone',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'R1', label: 'R1 (底半径)', default: '60.0', inline: true, positive: true },
      { key: 'R2', label: 'R2 (顶半径)', default: '30.0', inline: true, nonNegative: true },
      { key: 'H', label: 'H (高度)', default: '100.0', inline: true, positive: true },
      { key: 'E', label: 'E (X偏心)', default: '0.0', inline: false }
    ],
    autoPorts: (props) => [
      { pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] },
      { pos: [String(props.E || '0.0'), '0.0', String(props.H || '100.0')], dir: ['0.0', '0.0', '1.0'] }
    ],
    emitCode: (p) => `CONE(s, R1=${p.R1}, R2=${p.R2}, H=${p.H}, E=${p.E})`
  },
  {
    type: 'prim.torus',
    group: 'native',
    module: 'primitiv',
    title: '圆环',
    apiName: 'TORUS',
    summary: '中心在原点位于 XY 平面，需满足 R1 > R2',
    basePoint: '中心 (0,0,0)',
    axis: 'XY 平面绕 Z',
    aliases: ['torus', 'yuanhuan', 'yh', '圆环', '环'],
    varPrefix: 'o_torus',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'R1', label: 'R1 (大环半径)', default: '100.0', inline: true, positive: true },
      { key: 'R2', label: 'R2 (管截半径)', default: '20.0', inline: true, positive: true }
    ],
    emitCode: (p) => `TORUS(s, R1=${p.R1}, R2=${p.R2})`
  },
  {
    type: 'prim.halfsphere',
    group: 'native',
    module: 'primitiv',
    title: '半球',
    apiName: 'HALFSPHERE',
    summary: '底面圆心在原点，极点朝 +Z，Z ∈ [0, R]',
    basePoint: '底圆心 (0,0,0)',
    axis: '极点 +Z',
    aliases: ['halfsphere', 'banqiu', 'bq', '半球', '球形封头'],
    varPrefix: 'o_hsph',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'R', label: 'R (半径)', default: '50.0', inline: true, positive: true }
    ],
    autoPorts: () => [
      { pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] }
    ],
    emitCode: (p) => `HALFSPHERE(s, R=${p.R})`
  },
  {
    type: 'prim.pyramid',
    group: 'native',
    module: 'primitiv',
    title: '四棱锥 / 棱台',
    apiName: 'PYRAMID',
    summary: '底面中心在原点沿 +Z；HT=0 尖顶，HT>H 平顶四棱台',
    basePoint: '底心 (0,0,0)',
    axis: '沿 +Z [0, H]',
    aliases: ['pyramid', 'lengzhui', 'lt', '棱锥', '棱台', '四棱锥', '四棱台'],
    varPrefix: 'o_pyr',
    inputs: [],
    outputs: [{ id: 'out', label: '实体', dataType: 'solid' }],
    params: [
      { key: 'L', label: 'L (底长)', default: '100.0', inline: true, positive: true },
      { key: 'W', label: 'W (底宽)', default: '100.0', inline: true, positive: true },
      { key: 'H', label: 'H (高度)', default: '80.0', inline: true, positive: true },
      { key: 'HT', label: 'HT (尖顶总高)', default: '0.0', inline: false, nonNegative: true }
    ],
    autoPorts: (props) => [
      { pos: ['0.0', '0.0', '0.0'], dir: ['0.0', '0.0', '-1.0'] },
      { pos: ['0.0', '0.0', String(props.H || '80.0')], dir: ['0.0', '0.0', '1.0'] }
    ],
    emitCode: (p, raw) => {
      const htZero = String(raw.HT ?? '0').trim() === '0' || String(raw.HT ?? '').trim() === '0.0';
      return htZero
        ? `PYRAMID(s, L=${p.L}, W=${p.W}, H=${p.H})`
        : `PYRAMID(s, L=${p.L}, W=${p.W}, H=${p.H}, HT=${p.HT})`;
    }
  }
];

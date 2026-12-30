// -*- coding: utf-8 -*-
/**
 * 32 个内置 Plant 3D 积木图模板 + 独立 .p3d.json 案例文件索引
 * 全部通过 validateGraph、generatePython、Python AST/模拟执行，并兼容 transpiler.js + manifold_kernel.js
 */

import { SCHEMA_VERSION, cloneDoc } from './model.js';

export const BLOCK_TEMPLATES = [
  {
    id: 'BLIND_B1647_AB',
    name: 'ASME B16.47 突面盲板',
    nameEn: 'ASME B16.47 RF Blind Flange',
    category: '盲板与法兰',
    jsonFile: 'BLIND_B1647_AB.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'BLIND_B1647_AB',
        group: 'Blind',
        tooltipShort: 'ASME B16.47 突面盲板',
        tooltipLong: 'ASME B16.47 Series A/B Raised Face Blind Flange',
        lengthUnit: 'mm',
        ports: 1,
        firstPortEndtypes: 'FL',
        defaultId: 'BLIND_B1647_AB'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 762.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '公称直径', tooltipLong: 'Nominal Diameter', ask4Dist: false },
        { name: 'D_FL', type: 'LENGTH', default: 985.0, group: 'MainDimensions', tooltipShort: '法兰外径', tooltipLong: 'Flange Outer Diameter', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 74.7, group: 'MainDimensions', tooltipShort: '盲板厚度', tooltipLong: 'Blind Thickness', ask4Dist: true },
        { name: 'D_RF', type: 'LENGTH', default: 857.2, group: 'MainDimensions', tooltipShort: '突面直径', tooltipLong: 'Raised Face Diameter', ask4Dist: false },
        { name: 'H_RF', type: 'LENGTH', default: 1.6, group: 'MainDimensions', tooltipShort: '突面高度', tooltipLong: 'Raised Face Height', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r_fl', expr: 'D_FL / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 144, props: { name: 'r_rf', expr: 'D_RF / 2.0' } },
        { id: 'c1', type: 'prim.cylinder', x: 272, y: 32, varName: 'o_main', props: { mode: 'round', R: 'r_rf', H: 'H_RF + 1.0', O: '0.0' } },
        { id: 't1', type: 'xform.transform', x: 528, y: 32, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c2', type: 'prim.cylinder', x: 272, y: 208, varName: 'o_disc', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't2', type: 'xform.transform', x: 528, y: 208, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'H_RF', ty: '0.0', tz: '0.0' } },
        { id: 'u1', type: 'bool.unite', x: 784, y: 112, props: { toolCount: 1 } },
        { id: 'p1', type: 'port.point', x: 784, y: 272, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 784, y: 384, props: { paramName: 'C_FL', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'C_FL + H_RF', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c1', fromPort: 'out', to: 't1', toPort: 'in' },
        { id: 'e2', from: 'c2', fromPort: 'out', to: 't2', toPort: 'in' },
        { id: 'e3', from: 't1', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e4', from: 't2', fromPort: 'out', to: 'u1', toPort: 'tool_1' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.85 }
    }
  },
  {
    id: 'FLANGE_RF_BORE',
    name: '突面带孔法兰 (SUBTRACT)',
    nameEn: 'RF Flange with Bore (SUBTRACT)',
    category: '盲板与法兰',
    jsonFile: 'FLANGE_RF_BORE.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'FLANGE_RF_BORE',
        group: 'Flange',
        tooltipShort: '突面带孔法兰',
        tooltipLong: 'Raised Face Flange with Center Bore',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'FLANGE_RF_BORE'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 114.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '公称外径', tooltipLong: 'Pipe OD', ask4Dist: false },
        { name: 'D_FL', type: 'LENGTH', default: 228.6, group: 'MainDimensions', tooltipShort: '法兰外径', tooltipLong: 'Flange OD', ask4Dist: false },
        { name: 'B_ID', type: 'LENGTH', default: 102.3, group: 'MainDimensions', tooltipShort: '内孔直径', tooltipLong: 'Bore ID', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 23.9, group: 'MainDimensions', tooltipShort: '法兰厚度', tooltipLong: 'Flange Thickness', ask4Dist: true }
      ],
      nodes: [
        { id: 'c1', type: 'prim.cylinder', x: 48, y: 48, varName: 'o_main', props: { mode: 'round', R: 'D_FL / 2.0', H: 'C_FL', O: '0.0' } },
        { id: 't1', type: 'xform.transform', x: 304, y: 48, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c2', type: 'prim.cylinder', x: 48, y: 224, varName: 'o_bore', props: { mode: 'round', R: 'B_ID / 2.0', H: 'C_FL + 4.0', O: '0.0' } },
        { id: 't2', type: 'xform.transform', x: 304, y: 224, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-2.0', ty: '0.0', tz: '0.0' } },
        { id: 's1', type: 'bool.subtract', x: 560, y: 128, props: { color: 140 } },
        { id: 'p1', type: 'port.point', x: 560, y: 272, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 560, y: 384, props: { portIndex: '2', posX: 'C_FL', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c1', fromPort: 'out', to: 't1', toPort: 'in' },
        { id: 'e2', from: 'c2', fromPort: 'out', to: 't2', toPort: 'in' },
        { id: 'e3', from: 't1', fromPort: 'out', to: 's1', toPort: 'base' },
        { id: 'e4', from: 't2', fromPort: 'out', to: 's1', toPort: 'tool' }
      ],
      viewport: { x: 24, y: 24, zoom: 0.9 }
    }
  },
  {
    id: 'SPOOL_DOUBLE_FLANGE',
    name: '双法兰短节 (UNITE×2)',
    nameEn: 'Double-Flanged Spool Piece',
    category: '盲板与法兰',
    jsonFile: 'SPOOL_DOUBLE_FLANGE.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'SPOOL_DOUBLE_FLANGE',
        group: 'Pipe',
        tooltipShort: '双法兰短节',
        tooltipLong: 'Double-Flanged Pipe Spool Piece',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'SPOOL_DOUBLE_FLANGE'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 114.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '管外径', tooltipLong: 'Pipe OD', ask4Dist: false },
        { name: 'D_FL', type: 'LENGTH', default: 228.6, group: 'MainDimensions', tooltipShort: '法兰外径', tooltipLong: 'Flange OD', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 24.0, group: 'MainDimensions', tooltipShort: '法兰厚度', tooltipLong: 'Flange Thickness', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 360.0, group: 'MainDimensions', tooltipShort: '短节总长', tooltipLong: 'Spool Overall Length', ask4Dist: true }
      ],
      nodes: [
        { id: 'c_pipe', type: 'prim.cylinder', x: 32, y: 32, varName: 'o_pipe', props: { mode: 'round', R: 'D / 2.0', H: 'L', O: '0.0' } },
        { id: 't_pipe', type: 'xform.transform', x: 288, y: 32, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl1', type: 'prim.cylinder', x: 32, y: 192, varName: 'o_fl1', props: { mode: 'round', R: 'D_FL / 2.0', H: 'C_FL', O: '0.0' } },
        { id: 't_fl1', type: 'xform.transform', x: 288, y: 192, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl2', type: 'prim.cylinder', x: 32, y: 352, varName: 'o_fl2', props: { mode: 'round', R: 'D_FL / 2.0', H: 'C_FL', O: '0.0' } },
        { id: 't_fl2', type: 'xform.transform', x: 288, y: 352, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'L - C_FL', ty: '0.0', tz: '0.0' } },
        { id: 'u1', type: 'bool.unite', x: 560, y: 160, props: { toolCount: 2, color: 94 } },
        { id: 'p1', type: 'port.point', x: 560, y: 320, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 560, y: 432, props: { portIndex: '2', posX: 'L', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 800, y: 160, props: { paramName: 'L', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c_pipe', fromPort: 'out', to: 't_pipe', toPort: 'in' },
        { id: 'e2', from: 'c_fl1', fromPort: 'out', to: 't_fl1', toPort: 'in' },
        { id: 'e3', from: 'c_fl2', fromPort: 'out', to: 't_fl2', toPort: 'in' },
        { id: 'e4', from: 't_pipe', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e5', from: 't_fl1', fromPort: 'out', to: 'u1', toPort: 'tool_1' },
        { id: 'e6', from: 't_fl2', fromPort: 'out', to: 'u1', toPort: 'tool_2' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.85 }
    }
  },
  {
    id: 'TORUS_RING_GASKET',
    name: '环形密封垫圈 (TORUS)',
    nameEn: 'O-Ring / Torus Seal Gasket',
    category: '盲板与法兰',
    jsonFile: 'TORUS_RING_GASKET.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'TORUS_RING_GASKET',
        group: 'Gasket',
        tooltipShort: '环形密封垫圈',
        tooltipLong: 'Torus Ring Joint Gasket',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'TORUS_RING_GASKET'
      },
      parameters: [
        { name: 'R_PITCH', type: 'LENGTH', default: 95.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '节圆半径', tooltipLong: 'Pitch Radius', ask4Dist: false },
        { name: 'R_TUBE', type: 'LENGTH', default: 8.0, group: 'MainDimensions', tooltipShort: '截面半径', tooltipLong: 'Cross-Section Radius', ask4Dist: true }
      ],
      nodes: [
        { id: 'tr1', type: 'prim.torus', x: 64, y: 64, varName: 'o_ring', props: { R1: 'R_PITCH', R2: 'R_TUBE' } },
        { id: 'p1', type: 'port.point', x: 352, y: 64, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '-R_TUBE', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } },
        { id: 'p2', type: 'port.point', x: 352, y: 176, props: { portIndex: '2', posX: '0.0', posY: '0.0', posZ: 'R_TUBE', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } }
      ],
      edges: [],
      viewport: { x: 24, y: 24, zoom: 1.0 }
    }
  },
  {
    id: 'ELBOW_90_ARC3D',
    name: '90° 标准弯头 (ARC3D)',
    nameEn: '90° Standard Elbow (ARC3D)',
    category: '弯头与三通',
    jsonFile: 'ELBOW_90_ARC3D.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'ELBOW_90_ARC3D',
        group: 'Elbow',
        tooltipShort: '90度标准弯头',
        tooltipLong: '90 Degree Long Radius Elbow',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'BV',
        defaultId: 'ELBOW_90_ARC3D'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 114.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '管外径', tooltipLong: 'Pipe OD', ask4Dist: false },
        { name: 'R', type: 'LENGTH', default: 152.4, group: 'MainDimensions', tooltipShort: '弯曲半径', tooltipLong: 'Bend Radius', ask4Dist: true }
      ],
      nodes: [
        { id: 'a1', type: 'ext.arc3d', x: 64, y: 64, varName: 'o_elbow', props: { D: 'D / 2.0', R: 'R', A: '90.0' } },
        { id: 'p1', type: 'port.point', x: 352, y: 64, props: { portIndex: '1', posX: 'R', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 352, y: 176, props: { portIndex: '2', posX: '0.0', posY: 'R', posZ: '0.0', dirX: '0.0', dirY: '1.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 352, y: 288, props: { paramName: 'R', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'R', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [],
      viewport: { x: 24, y: 24, zoom: 1.0 }
    }
  },
  {
    id: 'ELBOW_RED_ARC3D2',
    name: '90° 变径弯头 (ARC3D2)',
    nameEn: '90° Reducing Elbow (ARC3D2)',
    category: '弯头与三通',
    jsonFile: 'ELBOW_RED_ARC3D2.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'ELBOW_RED_ARC3D2',
        group: 'Elbow',
        tooltipShort: '90度变径弯头',
        tooltipLong: '90 Degree Reducing Elbow',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'BV',
        defaultId: 'ELBOW_RED_ARC3D2'
      },
      parameters: [
        { name: 'D1', type: 'LENGTH', default: 114.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '大端外径', tooltipLong: 'Large OD', ask4Dist: false },
        { name: 'D2', type: 'LENGTH', default: 88.9, group: 'MainDimensions', tooltipShort: '小端外径', tooltipLong: 'Small OD', ask4Dist: false },
        { name: 'R', type: 'LENGTH', default: 152.4, group: 'MainDimensions', tooltipShort: '弯曲半径', tooltipLong: 'Bend Radius', ask4Dist: true }
      ],
      nodes: [
        { id: 'a1', type: 'ext.arc3d2', x: 64, y: 64, varName: 'o_red_elbow', props: { D: 'D1 / 2.0', D2: 'D2 / 2.0', R: 'R', A: '90.0' } },
        { id: 'p1', type: 'port.point', x: 352, y: 64, props: { portIndex: '1', posX: 'R', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 352, y: 176, props: { portIndex: '2', posX: '0.0', posY: 'R', posZ: '0.0', dirX: '0.0', dirY: '1.0', dirZ: '0.0' } }
      ],
      edges: [],
      viewport: { x: 24, y: 24, zoom: 1.0 }
    }
  },
  {
    id: 'ELBOW_MITER_ARC3DS',
    name: '多节虾米弯头 (ARC3DS)',
    nameEn: 'Segmented Miter Elbow (ARC3DS)',
    category: '弯头与三通',
    jsonFile: 'ELBOW_MITER_ARC3DS.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'ELBOW_MITER_ARC3DS',
        group: 'Elbow',
        tooltipShort: '多节虾米弯头',
        tooltipLong: 'Segmented Mitered Pipe Elbow',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'BV',
        defaultId: 'ELBOW_MITER_ARC3DS'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 219.1, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '管外径', tooltipLong: 'Pipe OD', ask4Dist: false },
        { name: 'R', type: 'LENGTH', default: 304.8, group: 'MainDimensions', tooltipShort: '弯曲半径', tooltipLong: 'Bend Radius', ask4Dist: true },
        { name: 'SEG', type: 'INT', default: 4, group: 'MainDimensions', tooltipShort: '节数', tooltipLong: 'Segments', ask4Dist: false }
      ],
      nodes: [
        { id: 'a1', type: 'ext.arc3ds', x: 64, y: 64, varName: 'o_miter', props: { D: 'D / 2.0', D2: 'D / 2.0', R: 'R', A: '90.0', S: 'SEG' } },
        { id: 'p1', type: 'port.point', x: 352, y: 64, props: { portIndex: '1', posX: 'R', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 352, y: 176, props: { portIndex: '2', posX: '0.0', posY: 'R', posZ: '0.0', dirX: '0.0', dirY: '1.0', dirZ: '0.0' } }
      ],
      edges: [],
      viewport: { x: 24, y: 24, zoom: 1.0 }
    }
  },
  {
    id: 'TEE_EQUAL',
    name: '等径正三通 (CYLINDER+UNITE)',
    nameEn: 'Equal Straight Tee',
    category: '弯头与三通',
    jsonFile: 'TEE_EQUAL.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'TEE_EQUAL',
        group: 'Tee',
        tooltipShort: '等径正三通',
        tooltipLong: 'Equal Pipe Tee Fitting',
        lengthUnit: 'mm',
        ports: 3,
        firstPortEndtypes: 'BV',
        defaultId: 'TEE_EQUAL'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 114.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '主管外径', tooltipLong: 'Run Pipe OD', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 210.0, group: 'MainDimensions', tooltipShort: '主管总长', tooltipLong: 'Run Overall Length', ask4Dist: true },
        { name: 'H', type: 'LENGTH', default: 105.0, group: 'MainDimensions', tooltipShort: '支管中心高', tooltipLong: 'Branch Center-to-End', ask4Dist: false }
      ],
      nodes: [
        { id: 'c_run', type: 'prim.cylinder', x: 48, y: 48, varName: 'o_run', props: { mode: 'round', R: 'D / 2.0', H: 'L', O: '0.0' } },
        { id: 't_run', type: 'xform.transform', x: 304, y: 48, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-L / 2.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_br', type: 'prim.cylinder', x: 48, y: 224, varName: 'o_branch', props: { mode: 'round', R: 'D / 2.0', H: 'H', O: '0.0' } },
        { id: 'u1', type: 'bool.unite', x: 560, y: 128, props: { toolCount: 1 } },
        { id: 'p1', type: 'port.point', x: 560, y: 272, props: { portIndex: '1', posX: '-L / 2.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 560, y: 384, props: { portIndex: '2', posX: 'L / 2.0', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p3', type: 'port.point', x: 800, y: 272, props: { portIndex: '3', posX: '0.0', posY: '0.0', posZ: 'H', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } },
        { id: 'd1', type: 'dim.linear', x: 800, y: 128, props: { paramName: 'L', p1X: '-L / 2.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L / 2.0', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c_run', fromPort: 'out', to: 't_run', toPort: 'in' },
        { id: 'e2', from: 't_run', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e3', from: 'c_br', fromPort: 'out', to: 'u1', toPort: 'tool_1' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.85 }
    }
  },
  {
    id: 'REDUCER_CON',
    name: '同心异径管 (CONE)',
    nameEn: 'Concentric Reducer (CONE)',
    category: '异径与直管',
    jsonFile: 'REDUCER_CON.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'REDUCER_CON',
        group: 'Reducer',
        tooltipShort: '同心异径管',
        tooltipLong: 'Concentric Pipe Reducer',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'BV',
        defaultId: 'REDUCER_CON'
      },
      parameters: [
        { name: 'D1', type: 'LENGTH', default: 168.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '大端外径', tooltipLong: 'Large OD', ask4Dist: false },
        { name: 'D2', type: 'LENGTH', default: 114.3, group: 'MainDimensions', tooltipShort: '小端外径', tooltipLong: 'Small OD', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 140.0, group: 'MainDimensions', tooltipShort: '结构长度', tooltipLong: 'Length', ask4Dist: true }
      ],
      nodes: [
        { id: 'c1', type: 'prim.cone', x: 48, y: 64, varName: 'o_red', props: { R1: 'D1 / 2.0', R2: 'D2 / 2.0', H: 'L', E: '0.0' } },
        { id: 't1', type: 'xform.transform', x: 320, y: 64, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'p1', type: 'port.point', x: 592, y: 64, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 592, y: 176, props: { portIndex: '2', posX: 'L', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 592, y: 288, props: { paramName: 'L', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [{ id: 'e1', from: 'c1', fromPort: 'out', to: 't1', toPort: 'in' }],
      viewport: { x: 24, y: 24, zoom: 0.95 }
    }
  },
  {
    id: 'REDUCER_ECC',
    name: '偏心异径管 (CONE+E)',
    nameEn: 'Eccentric Reducer (CONE+E)',
    category: '异径与直管',
    jsonFile: 'REDUCER_ECC.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'REDUCER_ECC',
        group: 'Reducer',
        tooltipShort: '偏心异径管',
        tooltipLong: 'Flat-Bottom Eccentric Pipe Reducer',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'BV',
        defaultId: 'REDUCER_ECC'
      },
      parameters: [
        { name: 'D1', type: 'LENGTH', default: 168.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '大端外径', tooltipLong: 'Large OD', ask4Dist: false },
        { name: 'D2', type: 'LENGTH', default: 114.3, group: 'MainDimensions', tooltipShort: '小端外径', tooltipLong: 'Small OD', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 140.0, group: 'MainDimensions', tooltipShort: '结构长度', tooltipLong: 'Length', ask4Dist: true }
      ],
      nodes: [
        { id: 'v_ecc', type: 'logic.var', x: 32, y: 48, props: { name: 'ecc', expr: '(D1 - D2) / 2.0' } },
        { id: 'c1', type: 'prim.cone', x: 288, y: 48, varName: 'o_ecc', props: { R1: 'D1 / 2.0', R2: 'D2 / 2.0', H: 'L', E: 'ecc' } },
        { id: 't1', type: 'xform.transform', x: 544, y: 48, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'p1', type: 'port.point', x: 544, y: 208, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 544, y: 320, props: { portIndex: '2', posX: 'L', posY: '0.0', posZ: '-ecc', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 800, y: 48, props: { paramName: 'L', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [{ id: 'e1', from: 'c1', fromPort: 'out', to: 't1', toPort: 'in' }],
      viewport: { x: 16, y: 24, zoom: 0.9 }
    }
  },
  {
    id: 'PIPE_STRAIGHT_VAR',
    name: '标准直管段 (PIPE)',
    nameEn: 'Straight Pipe Segment (PIPE)',
    category: '异径与直管',
    jsonFile: 'PIPE_STRAIGHT_VAR.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'PIPE_STRAIGHT_VAR',
        group: 'Pipe',
        tooltipShort: '标准直管段',
        tooltipLong: 'Standard Straight Pipe Segment via var_basic.PIPE',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'BV',
        defaultId: 'PIPE_STRAIGHT_VAR'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 114.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '公称外径', tooltipLong: 'Pipe OD', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 300.0, group: 'MainDimensions', tooltipShort: '管段长度', tooltipLong: 'Pipe Length', ask4Dist: true }
      ],
      nodes: [
        { id: 'pp1', type: 'basic.pipe', x: 64, y: 64, varName: 'o_pipe', props: { D: 'D', L: 'L' } },
        { id: 'p1', type: 'port.point', x: 352, y: 64, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 352, y: 176, props: { portIndex: '2', posX: 'L', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 352, y: 288, props: { paramName: 'L', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [],
      viewport: { x: 24, y: 24, zoom: 1.0 }
    }
  },
  {
    id: 'HEAD_ELLIP_21',
    name: '2:1 椭球封头 (ELLIPSOIDHEAD2)',
    nameEn: '2:1 Ellipsoidal Head',
    category: '封头与容器',
    jsonFile: 'HEAD_ELLIP_21.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'HEAD_ELLIP_21',
        group: 'Cap',
        tooltipShort: '2:1 椭球封头',
        tooltipLong: '2:1 Ellipsoidal Vessel Head',
        lengthUnit: 'mm',
        ports: 1,
        firstPortEndtypes: 'BV',
        defaultId: 'HEAD_ELLIP_21'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 219.1, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '筒体外径', tooltipLong: 'Shell OD', ask4Dist: false },
        { name: 'SF', type: 'LENGTH', default: 25.0, group: 'MainDimensions', tooltipShort: '直边高度', tooltipLong: 'Straight Flange', ask4Dist: true }
      ],
      nodes: [
        { id: 'c1', type: 'prim.cylinder', x: 48, y: 48, varName: 'o_skirt', props: { mode: 'round', R: 'D / 2.0', H: 'SF', O: '0.0' } },
        { id: 'h1', type: 'ext.ellipsoidhead2', x: 48, y: 224, varName: 'o_head', props: { R: 'D / 2.0' } },
        { id: 't1', type: 'xform.translate', x: 304, y: 224, props: { tx: '0.0', ty: '0.0', tz: 'SF' } },
        { id: 'u1', type: 'bool.unite', x: 560, y: 128, props: { toolCount: 1 } },
        { id: 'p1', type: 'port.point', x: 560, y: 272, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } }
      ],
      edges: [
        { id: 'e1', from: 'h1', fromPort: 'out', to: 't1', toPort: 'in' },
        { id: 'e2', from: 'c1', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e3', from: 't1', fromPort: 'out', to: 'u1', toPort: 'tool_1' }
      ],
      viewport: { x: 24, y: 24, zoom: 0.9 }
    }
  },
  {
    id: 'VESSEL_TORISPHERIC',
    name: '碟形封头容器筒节 (TORISPHERICHEAD)',
    nameEn: 'Torispherical Vessel Shell Section',
    category: '封头与容器',
    jsonFile: 'VESSEL_TORISPHERIC.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'VESSEL_TORISPHERIC',
        group: 'Equipment',
        tooltipShort: '碟形封头容器筒节',
        tooltipLong: 'Vertical Vessel Shell with Torispherical Top Head',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'BV',
        defaultId: 'VESSEL_TORISPHERIC'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 323.9, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '筒体外径', tooltipLong: 'Shell OD', ask4Dist: false },
        { name: 'H_SHELL', type: 'LENGTH', default: 260.0, group: 'MainDimensions', tooltipShort: '筒节高度', tooltipLong: 'Shell Height', ask4Dist: true }
      ],
      nodes: [
        { id: 'c1', type: 'prim.cylinder', x: 48, y: 48, varName: 'o_shell', props: { mode: 'round', R: 'D / 2.0', H: 'H_SHELL', O: '0.0' } },
        { id: 'h1', type: 'ext.torispherichead', x: 48, y: 224, varName: 'o_top_head', props: { R: 'D / 2.0' } },
        { id: 't1', type: 'xform.translate', x: 304, y: 224, props: { tx: '0.0', ty: '0.0', tz: 'H_SHELL' } },
        { id: 'u1', type: 'bool.unite', x: 560, y: 128, props: { toolCount: 1 } },
        { id: 'p1', type: 'port.point', x: 560, y: 272, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } },
        { id: 'p2', type: 'port.point', x: 560, y: 384, props: { portIndex: '2', posX: 'D / 2.0', posY: '0.0', posZ: 'H_SHELL / 2.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'h1', fromPort: 'out', to: 't1', toPort: 'in' },
        { id: 'e2', from: 'c1', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e3', from: 't1', fromPort: 'out', to: 'u1', toPort: 'tool_1' }
      ],
      viewport: { x: 24, y: 24, zoom: 0.9 }
    }
  },
  {
    id: 'SPHERE_NOZZLE_CAP',
    name: '球形集箱封头组合 (SPHERE+CYLINDER)',
    nameEn: 'Spherical Header with Nozzle',
    category: '封头与容器',
    jsonFile: 'SPHERE_NOZZLE_CAP.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'SPHERE_NOZZLE_CAP',
        group: 'Equipment',
        tooltipShort: '球形集箱封头组合',
        tooltipLong: 'Spherical Header with Side Nozzle',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'BV',
        defaultId: 'SPHERE_NOZZLE_CAP'
      },
      parameters: [
        { name: 'R_SPH', type: 'LENGTH', default: 120.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '球体半径', tooltipLong: 'Sphere Radius', ask4Dist: false },
        { name: 'D_NOZ', type: 'LENGTH', default: 88.9, group: 'MainDimensions', tooltipShort: '接管外径', tooltipLong: 'Nozzle OD', ask4Dist: false },
        { name: 'L_NOZ', type: 'LENGTH', default: 180.0, group: 'MainDimensions', tooltipShort: '接管伸出总长', tooltipLong: 'Nozzle Center-to-Face', ask4Dist: true }
      ],
      nodes: [
        { id: 'sp1', type: 'ext.sphere', x: 48, y: 48, varName: 'o_sphere', props: { R: 'R_SPH' } },
        { id: 'c1', type: 'prim.cylinder', x: 48, y: 208, varName: 'o_nozzle', props: { mode: 'round', R: 'D_NOZ / 2.0', H: 'L_NOZ', O: '0.0' } },
        { id: 't1', type: 'xform.transform', x: 304, y: 208, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'u1', type: 'bool.unite', x: 560, y: 112, props: { toolCount: 1 } },
        { id: 'p1', type: 'port.point', x: 560, y: 256, props: { portIndex: '1', posX: 'L_NOZ', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 560, y: 368, props: { portIndex: '2', posX: '0.0', posY: '0.0', posZ: '-R_SPH', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c1', fromPort: 'out', to: 't1', toPort: 'in' },
        { id: 'e2', from: 'sp1', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e3', from: 't1', fromPort: 'out', to: 'u1', toPort: 'tool_1' }
      ],
      viewport: { x: 24, y: 24, zoom: 0.9 }
    }
  },
  {
    id: 'TRANS_ROUNDRECT',
    name: '天圆地方 (ROUNDRECT)',
    nameEn: 'Square-to-Round Transition',
    category: '过渡与放样',
    jsonFile: 'TRANS_ROUNDRECT.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'TRANS_ROUNDRECT',
        group: 'Transition',
        tooltipShort: '天圆地方过渡件',
        tooltipLong: 'Square to Round Transition',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'TRANS_ROUNDRECT'
      },
      parameters: [
        { name: 'L', type: 'LENGTH', default: 240.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '方口长度', tooltipLong: 'Rect Length', ask4Dist: false },
        { name: 'W', type: 'LENGTH', default: 180.0, group: 'MainDimensions', tooltipShort: '方口宽度', tooltipLong: 'Rect Width', ask4Dist: false },
        { name: 'D', type: 'LENGTH', default: 140.0, group: 'MainDimensions', tooltipShort: '圆口直径', tooltipLong: 'Round Diameter', ask4Dist: false },
        { name: 'H', type: 'LENGTH', default: 200.0, group: 'MainDimensions', tooltipShort: '过渡高度', tooltipLong: 'Height', ask4Dist: true }
      ],
      nodes: [
        { id: 'r1', type: 'ext.roundrect', x: 64, y: 64, varName: 'o_rr', props: { L: 'L', W: 'W', H: 'H', R2: 'D / 2.0', E: '0.0' } },
        { id: 'p1', type: 'port.point', x: 352, y: 64, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } },
        { id: 'p2', type: 'port.point', x: 352, y: 176, props: { portIndex: '2', posX: '0.0', posY: '0.0', posZ: 'H', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } }
      ],
      edges: [],
      viewport: { x: 24, y: 24, zoom: 1.0 }
    }
  },
  {
    id: 'LOFT_ELLIPSE_PAIR',
    name: '双椭圆放样 (ELLIPSE+LOFT)',
    nameEn: 'Dual Ellipse Loft',
    category: '过渡与放样',
    jsonFile: 'LOFT_ELLIPSE_PAIR.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'LOFT_ELLIPSE_PAIR',
        group: 'Transition',
        tooltipShort: '双椭圆放样过渡件',
        tooltipLong: 'Dual Ellipse Loft Transition',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'BV',
        defaultId: 'LOFT_ELLIPSE_PAIR'
      },
      parameters: [
        { name: 'R1', type: 'LENGTH', default: 80.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '下长半轴', tooltipLong: 'Bottom R1', ask4Dist: false },
        { name: 'R2', type: 'LENGTH', default: 50.0, group: 'MainDimensions', tooltipShort: '下短半轴', tooltipLong: 'Bottom R2', ask4Dist: false },
        { name: 'H', type: 'LENGTH', default: 140.0, group: 'MainDimensions', tooltipShort: '放样高度', tooltipLong: 'Loft Height', ask4Dist: true }
      ],
      nodes: [
        { id: 'el1', type: 'ext.ellipse', x: 48, y: 48, varName: 'e_bot', props: { R1: 'R1', R2: 'R2', A1: '0.0', A2: '2.0 * pi' } },
        { id: 'el2', type: 'ext.ellipse', x: 48, y: 208, varName: 'e_top', props: { R1: 'R1 * 0.6', R2: 'R2 * 0.6', A1: '0.0', A2: '2.0 * pi' } },
        { id: 'tr1', type: 'xform.translate', x: 304, y: 208, props: { tx: '0.0', ty: '0.0', tz: 'H' } },
        { id: 'lf1', type: 'ext.loft', x: 560, y: 112, varName: 'o_loft', props: {} },
        { id: 'p1', type: 'port.point', x: 560, y: 256, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } },
        { id: 'p2', type: 'port.point', x: 560, y: 368, props: { portIndex: '2', posX: '0.0', posY: '0.0', posZ: 'H', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } }
      ],
      edges: [
        { id: 'e1', from: 'el2', fromPort: 'out', to: 'tr1', toPort: 'in' },
        { id: 'e2', from: 'el1', fromPort: 'out', to: 'lf1', toPort: 'p1' },
        { id: 'e3', from: 'tr1', fromPort: 'out', to: 'lf1', toPort: 'p2' }
      ],
      viewport: { x: 24, y: 24, zoom: 0.9 }
    }
  },
  {
    id: 'PLATE_WITH_HOLE',
    name: '带孔安装底板 (BOX+SUBTRACT)',
    nameEn: 'Mounting Plate with Center Hole',
    category: '支吊架与结构',
    jsonFile: 'PLATE_WITH_HOLE.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'PLATE_WITH_HOLE',
        group: 'Support',
        tooltipShort: '带孔安装底板',
        tooltipLong: 'Rectangular Base Plate with Center Bore',
        lengthUnit: 'mm',
        ports: 1,
        firstPortEndtypes: 'PL',
        defaultId: 'PLATE_WITH_HOLE'
      },
      parameters: [
        { name: 'PX', type: 'LENGTH', default: 200.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '底板 X 长', tooltipLong: 'Plate Length X', ask4Dist: false },
        { name: 'PY', type: 'LENGTH', default: 160.0, group: 'MainDimensions', tooltipShort: '底板 Y 宽', tooltipLong: 'Plate Width Y', ask4Dist: false },
        { name: 'THK', type: 'LENGTH', default: 16.0, group: 'MainDimensions', tooltipShort: '底板厚度 Z', tooltipLong: 'Plate Thickness Z', ask4Dist: true },
        { name: 'D_HOLE', type: 'LENGTH', default: 60.0, group: 'MainDimensions', tooltipShort: '中心孔径', tooltipLong: 'Center Hole Diameter', ask4Dist: false }
      ],
      nodes: [
        { id: 'b1', type: 'prim.box', x: 48, y: 48, varName: 'o_plate', props: { L: 'PY', W: 'THK', H: 'PX' } },
        { id: 'c1', type: 'prim.cylinder', x: 48, y: 224, varName: 'o_hole', props: { mode: 'round', R: 'D_HOLE / 2.0', H: 'THK + 10.0', O: '0.0' } },
        { id: 't1', type: 'xform.translate', x: 304, y: 224, props: { tx: '0.0', ty: '0.0', tz: '-(THK + 10.0) / 2.0' } },
        { id: 's1', type: 'bool.subtract', x: 560, y: 128, props: {} },
        { id: 'p1', type: 'port.point', x: 560, y: 272, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: 'THK / 2.0', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c1', fromPort: 'out', to: 't1', toPort: 'in' },
        { id: 'e2', from: 'b1', fromPort: 'out', to: 's1', toPort: 'base' },
        { id: 'e3', from: 't1', fromPort: 'out', to: 's1', toPort: 'tool' }
      ],
      viewport: { x: 24, y: 24, zoom: 0.9 }
    }
  },
  {
    id: 'SUPPORT_CORNER_PEDESTAL',
    name: '方座棱台支座 (CORNERBOX+PYRAMID)',
    nameEn: 'Cornerbox Frustum Pedestal Support',
    category: '支吊架与结构',
    jsonFile: 'SUPPORT_CORNER_PEDESTAL.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'SUPPORT_CORNER_PEDESTAL',
        group: 'Support',
        tooltipShort: '方座棱台支座',
        tooltipLong: 'Base Block with Frustum Pyramid Pedestal',
        lengthUnit: 'mm',
        ports: 1,
        firstPortEndtypes: 'PL',
        defaultId: 'SUPPORT_CORNER_PEDESTAL'
      },
      parameters: [
        { name: 'BASE_L', type: 'LENGTH', default: 220.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '底座边长', tooltipLong: 'Base Width', ask4Dist: false },
        { name: 'BASE_H', type: 'LENGTH', default: 30.0, group: 'MainDimensions', tooltipShort: '底座厚度', tooltipLong: 'Base Height', ask4Dist: false },
        { name: 'PED_H', type: 'LENGTH', default: 120.0, group: 'MainDimensions', tooltipShort: '棱台高度', tooltipLong: 'Pedestal Height', ask4Dist: true }
      ],
      nodes: [
        { id: 'cb1', type: 'basic.cornerbox', x: 48, y: 48, varName: 'o_base', props: { L: 'BASE_L', W: 'BASE_L', H: 'BASE_H' } },
        { id: 't_cb', type: 'xform.translate', x: 304, y: 48, props: { tx: '-BASE_L / 2.0', ty: '-BASE_L / 2.0', tz: '0.0' } },
        { id: 'pyr1', type: 'prim.pyramid', x: 48, y: 224, varName: 'o_ped', props: { L: 'BASE_L * 0.75', W: 'BASE_L * 0.75', H: 'PED_H', HT: 'PED_H * 2.2' } },
        { id: 't_pyr', type: 'xform.translate', x: 304, y: 224, props: { tx: '0.0', ty: '0.0', tz: 'BASE_H' } },
        { id: 'u1', type: 'bool.unite', x: 560, y: 128, props: { toolCount: 1, color: 30 } },
        { id: 'p1', type: 'port.point', x: 560, y: 272, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: 'BASE_H + PED_H', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } },
        { id: 'd1', type: 'dim.linear', x: 560, y: 384, props: { paramName: 'PED_H', p1X: '0.0', p1Y: '0.0', p1Z: 'BASE_H', p2X: '0.0', p2Y: '0.0', p2Z: 'BASE_H + PED_H' } }
      ],
      edges: [
        { id: 'e1', from: 'cb1', fromPort: 'out', to: 't_cb', toPort: 'in' },
        { id: 'e2', from: 'pyr1', fromPort: 'out', to: 't_pyr', toPort: 'in' },
        { id: 'e3', from: 't_cb', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e4', from: 't_pyr', fromPort: 'out', to: 'u1', toPort: 'tool_1' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.85 }
    }
  },
  {
    id: 'SUPPORT_H_BEAM_BLOCK',
    name: '工字型钢支吊架段 (BOX×3)',
    nameEn: 'I-Beam Steel Support Segment',
    category: '支吊架与结构',
    jsonFile: 'SUPPORT_H_BEAM_BLOCK.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'SUPPORT_H_BEAM_BLOCK',
        group: 'Support',
        tooltipShort: '工字型钢支吊架段',
        tooltipLong: 'Parametric H/I-Beam Steel Support Segment',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'PL',
        defaultId: 'SUPPORT_H_BEAM_BLOCK'
      },
      parameters: [
        { name: 'BEAM_L', type: 'LENGTH', default: 400.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '型钢长度 X', tooltipLong: 'Beam Length', ask4Dist: true },
        { name: 'BEAM_H', type: 'LENGTH', default: 150.0, group: 'MainDimensions', tooltipShort: '截面高度 Z', tooltipLong: 'Section Depth', ask4Dist: false },
        { name: 'BEAM_B', type: 'LENGTH', default: 100.0, group: 'MainDimensions', tooltipShort: '翼缘宽度 Y', tooltipLong: 'Flange Width', ask4Dist: false },
        { name: 'TW', type: 'LENGTH', default: 10.0, group: 'MainDimensions', tooltipShort: '腹板/翼缘厚', tooltipLong: 'Web and Flange Thickness', ask4Dist: false }
      ],
      nodes: [
        { id: 'b_web', type: 'prim.box', x: 32, y: 32, varName: 'o_web', props: { L: 'TW', W: 'BEAM_H', H: 'BEAM_L' } },
        { id: 'b_top', type: 'prim.box', x: 32, y: 176, varName: 'o_top', props: { L: 'BEAM_B', W: 'TW', H: 'BEAM_L' } },
        { id: 't_top', type: 'xform.translate', x: 288, y: 176, props: { tx: '0.0', ty: '0.0', tz: '(BEAM_H - TW) / 2.0' } },
        { id: 'b_bot', type: 'prim.box', x: 32, y: 320, varName: 'o_bot', props: { L: 'BEAM_B', W: 'TW', H: 'BEAM_L' } },
        { id: 't_bot', type: 'xform.translate', x: 288, y: 320, props: { tx: '0.0', ty: '0.0', tz: '-(BEAM_H - TW) / 2.0' } },
        { id: 'u1', type: 'bool.unite', x: 560, y: 144, props: { toolCount: 2 } },
        { id: 'p1', type: 'port.point', x: 560, y: 304, props: { portIndex: '1', posX: '-BEAM_L / 2.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 560, y: 416, props: { portIndex: '2', posX: 'BEAM_L / 2.0', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'b_top', fromPort: 'out', to: 't_top', toPort: 'in' },
        { id: 'e2', from: 'b_bot', fromPort: 'out', to: 't_bot', toPort: 'in' },
        { id: 'e3', from: 'b_web', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e4', from: 't_top', fromPort: 'out', to: 'u1', toPort: 'tool_1' },
        { id: 'e5', from: 't_bot', fromPort: 'out', to: 'u1', toPort: 'tool_2' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.85 }
    }
  }
  ,
  {
    id: 'VALVE_BALL_FLANGED',
    name: '法兰球阀 (多色+内孔+手柄)',
    nameEn: 'Flanged Ball Valve Assembly',
    category: '复杂阀门',
    jsonFile: 'VALVE_BALL_FLANGED.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'VALVE_BALL_FLANGED',
        group: 'Valve',
        tooltipShort: '法兰球阀',
        tooltipLong: 'Flanged Ball Valve with Body, Sphere Housing, Bore, Stem and Lever Handle',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'VALVE_BALL_FLANGED'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 114.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '公称管径', tooltipLong: 'Pipe OD', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 229.0, group: 'MainDimensions', tooltipShort: '面面距 L', tooltipLong: 'Face-to-Face Length', ask4Dist: true },
        { name: 'D_FL', type: 'LENGTH', default: 228.6, group: 'MainDimensions', tooltipShort: '法兰外径', tooltipLong: 'Flange OD', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 23.9, group: 'MainDimensions', tooltipShort: '法兰厚度', tooltipLong: 'Flange Thickness', ask4Dist: false },
        { name: 'B_ID', type: 'LENGTH', default: 98.0, group: 'MainDimensions', tooltipShort: '流道内径', tooltipLong: 'Bore ID', ask4Dist: false },
        { name: 'H_STEM', type: 'LENGTH', default: 115.0, group: 'MainDimensions', tooltipShort: '阀杆高度', tooltipLong: 'Stem Height', ask4Dist: false },
        { name: 'L_HANDLE', type: 'LENGTH', default: 185.0, group: 'MainDimensions', tooltipShort: '手柄长度', tooltipLong: 'Lever Length', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r_fl', expr: 'D_FL / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 208, props: { name: 'r_body', expr: 'D * 0.62' } },
        { id: 'v3', type: 'logic.var', x: 32, y: 384, props: { name: 'r_bore', expr: 'B_ID / 2.0' } },
        { id: 'c_body', type: 'prim.cylinder', x: 320, y: 32, varName: 'o_body', props: { mode: 'round', R: 'r_body', H: 'L', O: '0.0' } },
        { id: 't_body', type: 'xform.transform', x: 608, y: 48, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'sp_ball', type: 'ext.sphere', x: 320, y: 240, varName: 'o_ball', props: { R: 'r_body * 1.25' } },
        { id: 't_ball', type: 'xform.translate', x: 608, y: 224, props: { tx: 'L / 2.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl1', type: 'prim.cylinder', x: 320, y: 384, varName: 'o_fl1', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl1', type: 'xform.transform', x: 608, y: 432, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl2', type: 'prim.cylinder', x: 320, y: 592, varName: 'o_fl2', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl2', type: 'xform.transform', x: 608, y: 608, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'L - C_FL', ty: '0.0', tz: '0.0' } },
        { id: 'u_body', type: 'bool.unite', x: 896, y: 320, props: { toolCount: 3 } },
        { id: 'c_bore', type: 'prim.cylinder', x: 608, y: 784, varName: 'o_bore', props: { mode: 'round', R: 'r_bore', H: 'L + 4.0', O: '0.0' } },
        { id: 't_bore', type: 'xform.transform', x: 896, y: 800, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-2.0', ty: '0.0', tz: '0.0' } },
        { id: 's_body', type: 'bool.subtract', x: 1184, y: 592, props: { color: 140 } },
        { id: 'c_stem', type: 'prim.cylinder', x: 320, y: 1008, varName: 'o_stem', props: { mode: 'round', R: 'r_body * 0.24', H: 'H_STEM', O: '0.0', color: 7 } },
        { id: 't_stem', type: 'xform.translate', x: 608, y: 1008, props: { tx: 'L / 2.0', ty: '0.0', tz: 'r_body * 0.85', color: 7 } },
        { id: 'b_hdl', type: 'prim.box', x: 880, y: 1008, varName: 'o_handle', props: { L: '24.0', W: '14.0', H: 'L_HANDLE', color: 10 } },
        { id: 't_hdl', type: 'xform.translate', x: 1168, y: 1024, props: { tx: 'L / 2.0 + L_HANDLE * 0.35', ty: '0.0', tz: 'r_body * 0.85 + H_STEM', color: 10 } },
        { id: 'p1', type: 'port.point', x: 1472, y: 32, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 1472, y: 144, props: { portIndex: '2', posX: 'L', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 1472, y: 256, props: { paramName: 'L', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c_body', fromPort: 'out', to: 't_body', toPort: 'in' },
        { id: 'e2', from: 'sp_ball', fromPort: 'out', to: 't_ball', toPort: 'in' },
        { id: 'e3', from: 'c_fl1', fromPort: 'out', to: 't_fl1', toPort: 'in' },
        { id: 'e4', from: 'c_fl2', fromPort: 'out', to: 't_fl2', toPort: 'in' },
        { id: 'e5', from: 't_body', fromPort: 'out', to: 'u_body', toPort: 'base' },
        { id: 'e6', from: 't_ball', fromPort: 'out', to: 'u_body', toPort: 'tool_1' },
        { id: 'e7', from: 't_fl1', fromPort: 'out', to: 'u_body', toPort: 'tool_2' },
        { id: 'e8', from: 't_fl2', fromPort: 'out', to: 'u_body', toPort: 'tool_3' },
        { id: 'e9', from: 'c_bore', fromPort: 'out', to: 't_bore', toPort: 'in' },
        { id: 'e10', from: 'u_body', fromPort: 'out', to: 's_body', toPort: 'base' },
        { id: 'e11', from: 't_bore', fromPort: 'out', to: 's_body', toPort: 'tool' },
        { id: 'e12', from: 'c_stem', fromPort: 'out', to: 't_stem', toPort: 'in' },
        { id: 'e13', from: 'b_hdl', fromPort: 'out', to: 't_hdl', toPort: 'in' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.75 }
    }
  },
  {
    id: 'VALVE_GATE_HANDWHEEL',
    name: '带手轮法兰闸阀 (TORUS+阀盖+内孔)',
    nameEn: 'Flanged Gate Valve with Handwheel',
    category: '复杂阀门',
    jsonFile: 'VALVE_GATE_HANDWHEEL.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'VALVE_GATE_HANDWHEEL',
        group: 'Valve',
        tooltipShort: '带手轮法兰闸阀',
        tooltipLong: 'Flanged Gate Valve with Bonnet, Rising Stem, Torus Handwheel and Spokes',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'VALVE_GATE_HANDWHEEL'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 168.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '公称管径', tooltipLong: 'Pipe OD', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 267.0, group: 'MainDimensions', tooltipShort: '面面距 L', tooltipLong: 'Face-to-Face Length', ask4Dist: true },
        { name: 'D_FL', type: 'LENGTH', default: 279.4, group: 'MainDimensions', tooltipShort: '法兰外径', tooltipLong: 'Flange OD', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 25.4, group: 'MainDimensions', tooltipShort: '法兰厚度', tooltipLong: 'Flange Thickness', ask4Dist: false },
        { name: 'B_ID', type: 'LENGTH', default: 146.0, group: 'MainDimensions', tooltipShort: '内孔直径', tooltipLong: 'Bore ID', ask4Dist: false },
        { name: 'H_BONNET', type: 'LENGTH', default: 220.0, group: 'MainDimensions', tooltipShort: '阀盖高度', tooltipLong: 'Bonnet Height', ask4Dist: false },
        { name: 'R_WHEEL', type: 'LENGTH', default: 115.0, group: 'MainDimensions', tooltipShort: '手轮半径', tooltipLong: 'Handwheel Radius', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r_fl', expr: 'D_FL / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 208, props: { name: 'r_body', expr: 'D * 0.56' } },
        { id: 'c_body', type: 'prim.cylinder', x: 320, y: 32, varName: 'o_body', props: { mode: 'round', R: 'r_body', H: 'L', O: '0.0' } },
        { id: 't_body', type: 'xform.transform', x: 608, y: 48, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl1', type: 'prim.cylinder', x: 320, y: 240, varName: 'o_fl1', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl1', type: 'xform.transform', x: 608, y: 256, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl2', type: 'prim.cylinder', x: 320, y: 448, varName: 'o_fl2', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl2', type: 'xform.transform', x: 608, y: 464, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'L - C_FL', ty: '0.0', tz: '0.0' } },
        { id: 'c_bon', type: 'prim.cylinder', x: 320, y: 656, varName: 'o_bonnet', props: { mode: 'round', R: 'r_body * 0.72', H: 'H_BONNET', O: '0.0' } },
        { id: 't_bon', type: 'xform.translate', x: 608, y: 656, props: { tx: 'L / 2.0', ty: '0.0', tz: '0.0' } },
        { id: 'u_body', type: 'bool.unite', x: 896, y: 336, props: { toolCount: 3 } },
        { id: 'c_bore', type: 'prim.cylinder', x: 608, y: 864, varName: 'o_bore', props: { mode: 'round', R: 'B_ID / 2.0', H: 'L + 4.0', O: '0.0' } },
        { id: 't_bore', type: 'xform.transform', x: 896, y: 880, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-2.0', ty: '0.0', tz: '0.0' } },
        { id: 's_body', type: 'bool.subtract', x: 1184, y: 640, props: { color: 140 } },
        { id: 'c_stem', type: 'prim.cylinder', x: 320, y: 1744, varName: 'o_stem', props: { mode: 'round', R: '16.0', H: '110.0', O: '0.0' } },
        { id: 't_stem', type: 'xform.translate', x: 608, y: 1744, props: { tx: 'L / 2.0', ty: '0.0', tz: 'H_BONNET - 10.0', color: 7 } },
        { id: 'tor_hw', type: 'prim.torus', x: 320, y: 1088, varName: 'o_wheel', props: { R1: 'R_WHEEL', R2: '11.0' } },
        { id: 't_hw', type: 'xform.translate', x: 608, y: 1088, props: { tx: 'L / 2.0', ty: '0.0', tz: 'H_BONNET + 95.0' } },
        { id: 'b_sp1', type: 'prim.box', x: 320, y: 1264, varName: 'o_spoke1', props: { L: '14.0', W: '12.0', H: 'R_WHEEL * 2.0' } },
        { id: 't_sp1', type: 'xform.translate', x: 608, y: 1296, props: { tx: 'L / 2.0', ty: '0.0', tz: 'H_BONNET + 95.0' } },
        { id: 'b_sp2', type: 'prim.box', x: 320, y: 1488, varName: 'o_spoke2', props: { L: '14.0', W: '12.0', H: 'R_WHEEL * 2.0' } },
        { id: 't_sp2', type: 'xform.transform', x: 608, y: 1520, props: { rotX: '0.0', rotY: '0.0', rotZ: '90.0', tx: 'L / 2.0', ty: '0.0', tz: 'H_BONNET + 95.0' } },
        { id: 'u_hw', type: 'bool.unite', x: 896, y: 1312, props: { toolCount: 2, color: 10 } },
        { id: 'p1', type: 'port.point', x: 1472, y: 32, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 1472, y: 144, props: { portIndex: '2', posX: 'L', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 1472, y: 256, props: { paramName: 'L', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L', p2Y: '0.0', p2Z: '0.0' } },
        { id: 'd2', type: 'dim.linear', x: 1472, y: 368, props: { paramName: 'H_BONNET', p1X: 'L / 2.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L / 2.0', p2Y: '0.0', p2Z: 'H_BONNET' } }
      ],
      edges: [
        { id: 'e1', from: 'c_body', fromPort: 'out', to: 't_body', toPort: 'in' },
        { id: 'e2', from: 'c_fl1', fromPort: 'out', to: 't_fl1', toPort: 'in' },
        { id: 'e3', from: 'c_fl2', fromPort: 'out', to: 't_fl2', toPort: 'in' },
        { id: 'e4', from: 'c_bon', fromPort: 'out', to: 't_bon', toPort: 'in' },
        { id: 'e5', from: 't_body', fromPort: 'out', to: 'u_body', toPort: 'base' },
        { id: 'e6', from: 't_fl1', fromPort: 'out', to: 'u_body', toPort: 'tool_1' },
        { id: 'e7', from: 't_fl2', fromPort: 'out', to: 'u_body', toPort: 'tool_2' },
        { id: 'e8', from: 't_bon', fromPort: 'out', to: 'u_body', toPort: 'tool_3' },
        { id: 'e9', from: 'c_bore', fromPort: 'out', to: 't_bore', toPort: 'in' },
        { id: 'e10', from: 'u_body', fromPort: 'out', to: 's_body', toPort: 'base' },
        { id: 'e11', from: 't_bore', fromPort: 'out', to: 's_body', toPort: 'tool' },
        { id: 'e12', from: 'c_stem', fromPort: 'out', to: 't_stem', toPort: 'in' },
        { id: 'e13', from: 'tor_hw', fromPort: 'out', to: 't_hw', toPort: 'in' },
        { id: 'e14', from: 'b_sp1', fromPort: 'out', to: 't_sp1', toPort: 'in' },
        { id: 'e15', from: 'b_sp2', fromPort: 'out', to: 't_sp2', toPort: 'in' },
        { id: 'e16', from: 't_hw', fromPort: 'out', to: 'u_hw', toPort: 'base' },
        { id: 'e17', from: 't_sp1', fromPort: 'out', to: 'u_hw', toPort: 'tool_1' },
        { id: 'e18', from: 't_sp2', fromPort: 'out', to: 'u_hw', toPort: 'tool_2' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.7 }
    }
  },
  {
    id: 'VALVE_Y_STRAINER',
    name: '法兰 Y 型过滤器 (斜支滤筒+端盖)',
    nameEn: 'Flanged Y-Type Strainer',
    category: '复杂阀门',
    jsonFile: 'VALVE_Y_STRAINER.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'VALVE_Y_STRAINER',
        group: 'Strainer',
        tooltipShort: '法兰 Y 型过滤器',
        tooltipLong: 'Flanged Y-Strainer with 45-deg Screen Chamber, Blind Cap and Drain Plug',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'VALVE_Y_STRAINER'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 114.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '公称管径', tooltipLong: 'Pipe OD', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 292.0, group: 'MainDimensions', tooltipShort: '面面距 L', tooltipLong: 'Face-to-Face Length', ask4Dist: true },
        { name: 'D_FL', type: 'LENGTH', default: 228.6, group: 'MainDimensions', tooltipShort: '法兰外径', tooltipLong: 'Flange OD', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 23.9, group: 'MainDimensions', tooltipShort: '法兰厚度', tooltipLong: 'Flange Thickness', ask4Dist: false },
        { name: 'B_ID', type: 'LENGTH', default: 98.0, group: 'MainDimensions', tooltipShort: '内孔直径', tooltipLong: 'Bore ID', ask4Dist: false },
        { name: 'L_LEG', type: 'LENGTH', default: 175.0, group: 'MainDimensions', tooltipShort: '滤筒长度', tooltipLong: 'Screen Leg Length', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r_fl', expr: 'D_FL / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 208, props: { name: 'r_body', expr: 'D * 0.58' } },
        { id: 'c_body', type: 'prim.cylinder', x: 320, y: 32, varName: 'o_body', props: { mode: 'round', R: 'r_body', H: 'L', O: '0.0' } },
        { id: 't_body', type: 'xform.transform', x: 608, y: 48, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl1', type: 'prim.cylinder', x: 320, y: 240, varName: 'o_fl1', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl1', type: 'xform.transform', x: 608, y: 256, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl2', type: 'prim.cylinder', x: 320, y: 448, varName: 'o_fl2', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl2', type: 'xform.transform', x: 608, y: 464, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'L - C_FL', ty: '0.0', tz: '0.0' } },
        { id: 'c_leg', type: 'prim.cylinder', x: 320, y: 656, varName: 'o_leg', props: { mode: 'round', R: 'r_body * 0.92', H: 'L_LEG', O: '0.0' } },
        { id: 't_leg', type: 'xform.transform', x: 608, y: 672, props: { rotX: '0.0', rotY: '135.0', rotZ: '0.0', tx: 'L * 0.45', ty: '0.0', tz: '0.0' } },
        { id: 'c_cap', type: 'prim.cylinder', x: 320, y: 864, varName: 'o_cap', props: { mode: 'round', R: 'r_body * 1.35', H: 'C_FL', O: '0.0' } },
        { id: 't_cap', type: 'xform.transform', x: 608, y: 880, props: { rotX: '0.0', rotY: '135.0', rotZ: '0.0', tx: 'L * 0.45 + L_LEG * 0.707', ty: '0.0', tz: '-L_LEG * 0.707' } },
        { id: 'u_body', type: 'bool.unite', x: 896, y: 432, props: { toolCount: 4 } },
        { id: 'c_bore', type: 'prim.cylinder', x: 608, y: 1056, varName: 'o_bore', props: { mode: 'round', R: 'B_ID / 2.0', H: 'L + 4.0', O: '0.0' } },
        { id: 't_bore', type: 'xform.transform', x: 896, y: 1072, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-2.0', ty: '0.0', tz: '0.0' } },
        { id: 's_body', type: 'bool.subtract', x: 1184, y: 784, props: { color: 90 } },
        { id: 'c_plug', type: 'prim.cylinder', x: 320, y: 1280, varName: 'o_plug', props: { mode: 'round', R: '16.0', H: '26.0', O: '0.0' } },
        { id: 't_plug', type: 'xform.transform', x: 608, y: 1296, props: { rotX: '0.0', rotY: '135.0', rotZ: '0.0', tx: 'L * 0.45 + (L_LEG + C_FL) * 0.707', ty: '0.0', tz: '-(L_LEG + C_FL) * 0.707', color: 30 } },
        { id: 'p1', type: 'port.point', x: 1472, y: 32, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 1472, y: 144, props: { portIndex: '2', posX: 'L', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 1472, y: 256, props: { paramName: 'L', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c_body', fromPort: 'out', to: 't_body', toPort: 'in' },
        { id: 'e2', from: 'c_fl1', fromPort: 'out', to: 't_fl1', toPort: 'in' },
        { id: 'e3', from: 'c_fl2', fromPort: 'out', to: 't_fl2', toPort: 'in' },
        { id: 'e4', from: 'c_leg', fromPort: 'out', to: 't_leg', toPort: 'in' },
        { id: 'e5', from: 'c_cap', fromPort: 'out', to: 't_cap', toPort: 'in' },
        { id: 'e6', from: 't_body', fromPort: 'out', to: 'u_body', toPort: 'base' },
        { id: 'e7', from: 't_fl1', fromPort: 'out', to: 'u_body', toPort: 'tool_1' },
        { id: 'e8', from: 't_fl2', fromPort: 'out', to: 'u_body', toPort: 'tool_2' },
        { id: 'e9', from: 't_leg', fromPort: 'out', to: 'u_body', toPort: 'tool_3' },
        { id: 'e10', from: 't_cap', fromPort: 'out', to: 'u_body', toPort: 'tool_4' },
        { id: 'e11', from: 'c_bore', fromPort: 'out', to: 't_bore', toPort: 'in' },
        { id: 'e12', from: 'u_body', fromPort: 'out', to: 's_body', toPort: 'base' },
        { id: 'e13', from: 't_bore', fromPort: 'out', to: 's_body', toPort: 'tool' },
        { id: 'e14', from: 'c_plug', fromPort: 'out', to: 't_plug', toPort: 'in' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.72 }
    }
  },
  {
    id: 'TEE_REDUCING_FLANGED',
    name: '三法兰异径三通 (主管+支管+3法兰)',
    nameEn: 'Flanged Reducing Tee (3 Ports)',
    category: '弯头与三通',
    jsonFile: 'TEE_REDUCING_FLANGED.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'TEE_REDUCING_FLANGED',
        group: 'Tee',
        tooltipShort: '三法兰异径三通',
        tooltipLong: 'Flanged Reducing Tee with Run, Branch, 3 End Flanges and Bore',
        lengthUnit: 'mm',
        ports: 3,
        firstPortEndtypes: 'FL',
        defaultId: 'TEE_REDUCING_FLANGED'
      },
      parameters: [
        { name: 'D1', type: 'LENGTH', default: 168.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '主管外径', tooltipLong: 'Run OD', ask4Dist: false },
        { name: 'D2', type: 'LENGTH', default: 114.3, group: 'MainDimensions', tooltipShort: '支管外径', tooltipLong: 'Branch OD', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 320.0, group: 'MainDimensions', tooltipShort: '主管总长', tooltipLong: 'Run Length', ask4Dist: true },
        { name: 'H_BR', type: 'LENGTH', default: 165.0, group: 'MainDimensions', tooltipShort: '支管高度', tooltipLong: 'Branch Center-to-Face', ask4Dist: false },
        { name: 'D_FL1', type: 'LENGTH', default: 279.4, group: 'MainDimensions', tooltipShort: '主管法兰外径', tooltipLong: 'Run Flange OD', ask4Dist: false },
        { name: 'D_FL2', type: 'LENGTH', default: 228.6, group: 'MainDimensions', tooltipShort: '支管法兰外径', tooltipLong: 'Branch Flange OD', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 24.0, group: 'MainDimensions', tooltipShort: '法兰厚度', tooltipLong: 'Flange Thickness', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r1', expr: 'D1 / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 208, props: { name: 'r2', expr: 'D2 / 2.0' } },
        { id: 'c_run', type: 'prim.cylinder', x: 320, y: 32, varName: 'o_run', props: { mode: 'round', R: 'r1', H: 'L', O: '0.0' } },
        { id: 't_run', type: 'xform.transform', x: 608, y: 48, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-L / 2.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_br', type: 'prim.cylinder', x: 608, y: 224, varName: 'o_branch', props: { mode: 'round', R: 'r2', H: 'H_BR', O: '0.0' } },
        { id: 'c_fl1', type: 'prim.cylinder', x: 320, y: 240, varName: 'o_fl1', props: { mode: 'round', R: 'D_FL1 / 2.0', H: 'C_FL', O: '0.0' } },
        { id: 't_fl1', type: 'xform.transform', x: 608, y: 432, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-L / 2.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl2', type: 'prim.cylinder', x: 320, y: 448, varName: 'o_fl2', props: { mode: 'round', R: 'D_FL1 / 2.0', H: 'C_FL', O: '0.0' } },
        { id: 't_fl2', type: 'xform.transform', x: 608, y: 608, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'L / 2.0 - C_FL', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl3', type: 'prim.cylinder', x: 320, y: 656, varName: 'o_fl3', props: { mode: 'round', R: 'D_FL2 / 2.0', H: 'C_FL', O: '0.0' } },
        { id: 't_fl3', type: 'xform.translate', x: 608, y: 784, props: { tx: '0.0', ty: '0.0', tz: 'H_BR - C_FL' } },
        { id: 'u1', type: 'bool.unite', x: 896, y: 400, props: { toolCount: 4 } },
        { id: 'c_bore', type: 'prim.cylinder', x: 608, y: 992, varName: 'o_bore', props: { mode: 'round', R: 'r1 - 12.0', H: 'L + 4.0', O: '0.0' } },
        { id: 't_bore', type: 'xform.transform', x: 896, y: 1008, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-L / 2.0 - 2.0', ty: '0.0', tz: '0.0' } },
        { id: 's1', type: 'bool.subtract', x: 1184, y: 736, props: { color: 5 } },
        { id: 'p1', type: 'port.point', x: 1472, y: 32, props: { portIndex: '1', posX: '-L / 2.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 1472, y: 144, props: { portIndex: '2', posX: 'L / 2.0', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p3', type: 'port.point', x: 1472, y: 256, props: { portIndex: '3', posX: '0.0', posY: '0.0', posZ: 'H_BR', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } },
        { id: 'd1', type: 'dim.linear', x: 1472, y: 368, props: { paramName: 'L', p1X: '-L / 2.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L / 2.0', p2Y: '0.0', p2Z: '0.0' } },
        { id: 'd2', type: 'dim.linear', x: 1472, y: 480, props: { paramName: 'H_BR', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: '0.0', p2Y: '0.0', p2Z: 'H_BR' } }
      ],
      edges: [
        { id: 'e1', from: 'c_run', fromPort: 'out', to: 't_run', toPort: 'in' },
        { id: 'e2', from: 'c_fl1', fromPort: 'out', to: 't_fl1', toPort: 'in' },
        { id: 'e3', from: 'c_fl2', fromPort: 'out', to: 't_fl2', toPort: 'in' },
        { id: 'e4', from: 'c_fl3', fromPort: 'out', to: 't_fl3', toPort: 'in' },
        { id: 'e5', from: 't_run', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e6', from: 'c_br', fromPort: 'out', to: 'u1', toPort: 'tool_1' },
        { id: 'e7', from: 't_fl1', fromPort: 'out', to: 'u1', toPort: 'tool_2' },
        { id: 'e8', from: 't_fl2', fromPort: 'out', to: 'u1', toPort: 'tool_3' },
        { id: 'e9', from: 't_fl3', fromPort: 'out', to: 'u1', toPort: 'tool_4' },
        { id: 'e10', from: 'c_bore', fromPort: 'out', to: 't_bore', toPort: 'in' },
        { id: 'e11', from: 'u1', fromPort: 'out', to: 's1', toPort: 'base' },
        { id: 'e12', from: 't_bore', fromPort: 'out', to: 's1', toPort: 'tool' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.72 }
    }
  },
  {
    id: 'ELBOW_90_FLANGED',
    name: '90° 双法兰弯头 (ARC3D+2法兰)',
    nameEn: '90° Double-Flanged Elbow',
    category: '弯头与三通',
    jsonFile: 'ELBOW_90_FLANGED.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'ELBOW_90_FLANGED',
        group: 'Elbow',
        tooltipShort: '90° 双法兰弯头',
        tooltipLong: '90 Degree Long Radius Elbow with Both End Flanges',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'ELBOW_90_FLANGED'
      },
      parameters: [
        { name: 'D', type: 'LENGTH', default: 114.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '管外径', tooltipLong: 'Pipe OD', ask4Dist: false },
        { name: 'R_BEND', type: 'LENGTH', default: 152.4, group: 'MainDimensions', tooltipShort: '弯曲半径', tooltipLong: 'Bend Radius', ask4Dist: true },
        { name: 'D_FL', type: 'LENGTH', default: 228.6, group: 'MainDimensions', tooltipShort: '法兰外径', tooltipLong: 'Flange OD', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 23.9, group: 'MainDimensions', tooltipShort: '法兰厚度', tooltipLong: 'Flange Thickness', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r_pipe', expr: 'D / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 208, props: { name: 'r_fl', expr: 'D_FL / 2.0' } },
        { id: 'a_elb', type: 'ext.arc3d', x: 608, y: 32, varName: 'o_elbow', props: { D: 'r_pipe', R: 'R_BEND', A: '90.0' } },
        { id: 'c_fl1', type: 'prim.cylinder', x: 320, y: 32, varName: 'o_fl1', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl1', type: 'xform.transform', x: 608, y: 240, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'R_BEND', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl2', type: 'prim.cylinder', x: 320, y: 240, varName: 'o_fl2', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl2', type: 'xform.transform', x: 608, y: 416, props: { rotX: '-90.0', rotY: '0.0', rotZ: '0.0', tx: '0.0', ty: 'R_BEND', tz: '0.0' } },
        { id: 'u1', type: 'bool.unite', x: 896, y: 224, props: { toolCount: 2, color: 5 } },
        { id: 'p1', type: 'port.point', x: 1184, y: 32, props: { portIndex: '1', posX: 'R_BEND + C_FL', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 1184, y: 144, props: { portIndex: '2', posX: '0.0', posY: 'R_BEND + C_FL', posZ: '0.0', dirX: '0.0', dirY: '1.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 1184, y: 256, props: { paramName: 'R_BEND', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'R_BEND', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c_fl1', fromPort: 'out', to: 't_fl1', toPort: 'in' },
        { id: 'e2', from: 'c_fl2', fromPort: 'out', to: 't_fl2', toPort: 'in' },
        { id: 'e3', from: 'a_elb', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e4', from: 't_fl1', fromPort: 'out', to: 'u1', toPort: 'tool_1' },
        { id: 'e5', from: 't_fl2', fromPort: 'out', to: 'u1', toPort: 'tool_2' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.8 }
    }
  },
  {
    id: 'REDUCER_ECC_FLANGED',
    name: '双法兰偏心异径管 (CONE+2法兰)',
    nameEn: 'Double-Flanged Eccentric Reducer',
    category: '异径与直管',
    jsonFile: 'REDUCER_ECC_FLANGED.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'REDUCER_ECC_FLANGED',
        group: 'Reducer',
        tooltipShort: '双法兰偏心异径管',
        tooltipLong: 'Eccentric Reducer Spool with Large and Small End Flanges',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'REDUCER_ECC_FLANGED'
      },
      parameters: [
        { name: 'D1', type: 'LENGTH', default: 168.3, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '大端外径', tooltipLong: 'Large End OD', ask4Dist: false },
        { name: 'D2', type: 'LENGTH', default: 114.3, group: 'MainDimensions', tooltipShort: '小端外径', tooltipLong: 'Small End OD', ask4Dist: false },
        { name: 'L', type: 'LENGTH', default: 220.0, group: 'MainDimensions', tooltipShort: '总长 L', tooltipLong: 'Overall Length', ask4Dist: true },
        { name: 'D_FL1', type: 'LENGTH', default: 279.4, group: 'MainDimensions', tooltipShort: '大端法兰外径', tooltipLong: 'Large Flange OD', ask4Dist: false },
        { name: 'D_FL2', type: 'LENGTH', default: 228.6, group: 'MainDimensions', tooltipShort: '小端法兰外径', tooltipLong: 'Small Flange OD', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 24.0, group: 'MainDimensions', tooltipShort: '法兰厚度', tooltipLong: 'Flange Thickness', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r1', expr: 'D1 / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 208, props: { name: 'r2', expr: 'D2 / 2.0' } },
        { id: 'v3', type: 'logic.var', x: 32, y: 384, props: { name: 'ecc', expr: '(D1 - D2) / 2.0' } },
        { id: 'cn_red', type: 'prim.cone', x: 320, y: 32, varName: 'o_red', props: { R1: 'r1', R2: 'r2', H: 'L - 2.0 * C_FL', E: 'ecc' } },
        { id: 't_red', type: 'xform.transform', x: 608, y: 48, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'C_FL', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl1', type: 'prim.cylinder', x: 320, y: 240, varName: 'o_fl1', props: { mode: 'round', R: 'D_FL1 / 2.0', H: 'C_FL', O: '0.0' } },
        { id: 't_fl1', type: 'xform.transform', x: 608, y: 256, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl2', type: 'prim.cylinder', x: 320, y: 448, varName: 'o_fl2', props: { mode: 'round', R: 'D_FL2 / 2.0', H: 'C_FL', O: '0.0' } },
        { id: 't_fl2', type: 'xform.transform', x: 608, y: 464, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'L - C_FL', ty: '0.0', tz: '-ecc' } },
        { id: 'u1', type: 'bool.unite', x: 896, y: 256, props: { toolCount: 2, color: 4 } },
        { id: 'p1', type: 'port.point', x: 1184, y: 32, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 1184, y: 144, props: { portIndex: '2', posX: 'L', posY: '0.0', posZ: '-ecc', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 1184, y: 256, props: { paramName: 'L', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'cn_red', fromPort: 'out', to: 't_red', toPort: 'in' },
        { id: 'e2', from: 'c_fl1', fromPort: 'out', to: 't_fl1', toPort: 'in' },
        { id: 'e3', from: 'c_fl2', fromPort: 'out', to: 't_fl2', toPort: 'in' },
        { id: 'e4', from: 't_red', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e5', from: 't_fl1', fromPort: 'out', to: 'u1', toPort: 'tool_1' },
        { id: 'e6', from: 't_fl2', fromPort: 'out', to: 'u1', toPort: 'tool_2' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.78 }
    }
  },
  {
    id: 'VESSEL_TORISPHERIC_NOZZLE',
    name: '卧式碟形封头带接管容器',
    nameEn: 'Horizontal Torispherical Vessel with Nozzle',
    category: '封头与容器',
    jsonFile: 'VESSEL_TORISPHERIC_NOZZLE.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'VESSEL_TORISPHERIC_NOZZLE',
        group: 'Equipment',
        tooltipShort: '卧式碟形封头带接管容器',
        tooltipLong: 'Horizontal Pressure Vessel with Twin Torispherical Heads, Top Nozzle and Flange',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'VESSEL_TORISPHERIC_NOZZLE'
      },
      parameters: [
        { name: 'D_SH', type: 'LENGTH', default: 700.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '筒体外径', tooltipLong: 'Shell OD', ask4Dist: false },
        { name: 'L_SH', type: 'LENGTH', default: 1100.0, group: 'MainDimensions', tooltipShort: '筒体长度', tooltipLong: 'Shell Tangent Length', ask4Dist: true },
        { name: 'D_NOZ', type: 'LENGTH', default: 168.3, group: 'MainDimensions', tooltipShort: '接管外径', tooltipLong: 'Nozzle OD', ask4Dist: false },
        { name: 'L_NOZ', type: 'LENGTH', default: 210.0, group: 'MainDimensions', tooltipShort: '接管伸出高', tooltipLong: 'Nozzle Projection', ask4Dist: false },
        { name: 'D_FL', type: 'LENGTH', default: 279.4, group: 'MainDimensions', tooltipShort: '接管法兰外径', tooltipLong: 'Nozzle Flange OD', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 25.0, group: 'MainDimensions', tooltipShort: '法兰厚度', tooltipLong: 'Flange Thickness', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r_sh', expr: 'D_SH / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 208, props: { name: 'r_noz', expr: 'D_NOZ / 2.0' } },
        { id: 'c_sh', type: 'prim.cylinder', x: 320, y: 32, varName: 'o_shell', props: { mode: 'round', R: 'r_sh', H: 'L_SH', O: '0.0' } },
        { id: 't_sh', type: 'xform.transform', x: 608, y: 48, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'h_l', type: 'ext.torispherichead', x: 320, y: 240, varName: 'o_head_l', props: { R: 'r_sh' } },
        { id: 't_hl', type: 'xform.transform', x: 608, y: 224, props: { rotX: '0.0', rotY: '-90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'h_r', type: 'ext.torispherichead', x: 320, y: 384, varName: 'o_head_r', props: { R: 'r_sh' } },
        { id: 't_hr', type: 'xform.transform', x: 608, y: 400, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'L_SH', ty: '0.0', tz: '0.0' } },
        { id: 'c_noz', type: 'prim.cylinder', x: 320, y: 528, varName: 'o_noz', props: { mode: 'round', R: 'r_noz', H: 'r_sh + L_NOZ', O: '0.0' } },
        { id: 't_noz', type: 'xform.translate', x: 608, y: 576, props: { tx: 'L_SH / 2.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl', type: 'prim.cylinder', x: 320, y: 736, varName: 'o_noz_fl', props: { mode: 'round', R: 'D_FL / 2.0', H: 'C_FL', O: '0.0' } },
        { id: 't_fl', type: 'xform.translate', x: 608, y: 784, props: { tx: 'L_SH / 2.0', ty: '0.0', tz: 'r_sh + L_NOZ - C_FL' } },
        { id: 'u_ves', type: 'bool.unite', x: 896, y: 384, props: { toolCount: 4 } },
        { id: 'c_nbore', type: 'prim.cylinder', x: 608, y: 992, varName: 'o_nbore', props: { mode: 'round', R: 'r_noz - 12.0', H: 'r_sh + L_NOZ + 10.0', O: '0.0' } },
        { id: 't_nbore', type: 'xform.translate', x: 896, y: 992, props: { tx: 'L_SH / 2.0', ty: '0.0', tz: 'r_sh * 0.3' } },
        { id: 's_ves', type: 'bool.subtract', x: 1184, y: 736, props: { color: 140 } },
        { id: 'p1', type: 'port.point', x: 1472, y: 32, props: { portIndex: '1', posX: 'L_SH / 2.0', posY: '0.0', posZ: 'r_sh + L_NOZ', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } },
        { id: 'p2', type: 'port.point', x: 1472, y: 144, props: { portIndex: '2', posX: 'L_SH / 2.0', posY: '0.0', posZ: '-r_sh', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } },
        { id: 'd1', type: 'dim.linear', x: 1472, y: 256, props: { paramName: 'L_SH', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: 'L_SH', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c_sh', fromPort: 'out', to: 't_sh', toPort: 'in' },
        { id: 'e2', from: 'h_l', fromPort: 'out', to: 't_hl', toPort: 'in' },
        { id: 'e3', from: 'h_r', fromPort: 'out', to: 't_hr', toPort: 'in' },
        { id: 'e4', from: 'c_noz', fromPort: 'out', to: 't_noz', toPort: 'in' },
        { id: 'e5', from: 'c_fl', fromPort: 'out', to: 't_fl', toPort: 'in' },
        { id: 'e6', from: 't_sh', fromPort: 'out', to: 'u_ves', toPort: 'base' },
        { id: 'e7', from: 't_hl', fromPort: 'out', to: 'u_ves', toPort: 'tool_1' },
        { id: 'e8', from: 't_hr', fromPort: 'out', to: 'u_ves', toPort: 'tool_2' },
        { id: 'e9', from: 't_noz', fromPort: 'out', to: 'u_ves', toPort: 'tool_3' },
        { id: 'e10', from: 't_fl', fromPort: 'out', to: 'u_ves', toPort: 'tool_4' },
        { id: 'e11', from: 'c_nbore', fromPort: 'out', to: 't_nbore', toPort: 'in' },
        { id: 'e12', from: 'u_ves', fromPort: 'out', to: 's_ves', toPort: 'base' },
        { id: 'e13', from: 't_nbore', fromPort: 'out', to: 's_ves', toPort: 'tool' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.72 }
    }
  },
  {
    id: 'VESSEL_SPHERE_HEAD_COMBO',
    name: '椭球底+球顶立式储罐 (双支腿)',
    nameEn: 'Vertical Tank with Ellipsoidal Bottom & Spherical Dome',
    category: '封头与容器',
    jsonFile: 'VESSEL_SPHERE_HEAD_COMBO.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'VESSEL_SPHERE_HEAD_COMBO',
        group: 'Equipment',
        tooltipShort: '椭球底+球顶立式储罐',
        tooltipLong: 'Vertical Tank Combining Ellipsoidal Bottom, Half-Sphere Top Dome, Top Nozzle and Support Legs',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'VESSEL_SPHERE_HEAD_COMBO'
      },
      parameters: [
        { name: 'D_TK', type: 'LENGTH', default: 660.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '罐体外径', tooltipLong: 'Tank OD', ask4Dist: false },
        { name: 'H_SH', type: 'LENGTH', default: 840.0, group: 'MainDimensions', tooltipShort: '筒体高度', tooltipLong: 'Shell Height', ask4Dist: true },
        { name: 'D_NOZ', type: 'LENGTH', default: 114.3, group: 'MainDimensions', tooltipShort: '顶接管外径', tooltipLong: 'Top Nozzle OD', ask4Dist: false },
        { name: 'H_NOZ', type: 'LENGTH', default: 160.0, group: 'MainDimensions', tooltipShort: '顶接管高度', tooltipLong: 'Top Nozzle Height', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r_tk', expr: 'D_TK / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 208, props: { name: 'r_noz', expr: 'D_NOZ / 2.0' } },
        { id: 'c_sh', type: 'prim.cylinder', x: 608, y: 32, varName: 'o_shell', props: { mode: 'round', R: 'r_tk', H: 'H_SH', O: '0.0' } },
        { id: 'h_bot', type: 'ext.ellipsoidhead2', x: 320, y: 32, varName: 'o_bot_head', props: { R: 'r_tk' } },
        { id: 't_bot', type: 'xform.rotate_x', x: 608, y: 240, props: { angle: '180.0' } },
        { id: 'h_top', type: 'prim.halfsphere', x: 320, y: 176, varName: 'o_top_dome', props: { R: 'r_tk' } },
        { id: 't_top', type: 'xform.translate', x: 608, y: 384, props: { tx: '0.0', ty: '0.0', tz: 'H_SH' } },
        { id: 'c_noz', type: 'prim.cylinder', x: 320, y: 320, varName: 'o_noz', props: { mode: 'round', R: 'r_noz', H: 'H_NOZ', O: '0.0' } },
        { id: 't_noz', type: 'xform.translate', x: 608, y: 592, props: { tx: '0.0', ty: '0.0', tz: 'H_SH + r_tk - 24.0' } },
        { id: 'c_fl', type: 'prim.cylinder', x: 320, y: 528, varName: 'o_fl', props: { mode: 'round', R: 'r_noz * 1.85', H: '22.0', O: '0.0' } },
        { id: 't_fl', type: 'xform.translate', x: 608, y: 800, props: { tx: '0.0', ty: '0.0', tz: 'H_SH + r_tk + H_NOZ - 46.0' } },
        { id: 'u_tk', type: 'bool.unite', x: 896, y: 384, props: { toolCount: 4, color: 3 } },
        { id: 'c_leg1', type: 'prim.cylinder', x: 320, y: 1024, varName: 'o_leg1', props: { mode: 'round', R: '36.0', H: '340.0', O: '0.0' } },
        { id: 't_leg1', type: 'xform.translate', x: 608, y: 1024, props: { tx: 'r_tk * 0.72', ty: '0.0', tz: '-300.0' } },
        { id: 'c_leg2', type: 'prim.cylinder', x: 320, y: 1232, varName: 'o_leg2', props: { mode: 'round', R: '36.0', H: '340.0', O: '0.0' } },
        { id: 't_leg2', type: 'xform.translate', x: 608, y: 1232, props: { tx: '-r_tk * 0.72', ty: '0.0', tz: '-300.0' } },
        { id: 'u_legs', type: 'bool.unite', x: 896, y: 1152, props: { toolCount: 1, color: 8 } },
        { id: 'p1', type: 'port.point', x: 1184, y: 32, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: 'H_SH + r_tk + H_NOZ - 24.0', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } },
        { id: 'p2', type: 'port.point', x: 1184, y: 144, props: { portIndex: '2', posX: '0.0', posY: '0.0', posZ: '-r_tk * 0.5', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } },
        { id: 'd1', type: 'dim.linear', x: 1184, y: 256, props: { paramName: 'H_SH', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: '0.0', p2Y: '0.0', p2Z: 'H_SH' } }
      ],
      edges: [
        { id: 'e1', from: 'h_bot', fromPort: 'out', to: 't_bot', toPort: 'in' },
        { id: 'e2', from: 'h_top', fromPort: 'out', to: 't_top', toPort: 'in' },
        { id: 'e3', from: 'c_noz', fromPort: 'out', to: 't_noz', toPort: 'in' },
        { id: 'e4', from: 'c_fl', fromPort: 'out', to: 't_fl', toPort: 'in' },
        { id: 'e5', from: 'c_sh', fromPort: 'out', to: 'u_tk', toPort: 'base' },
        { id: 'e6', from: 't_bot', fromPort: 'out', to: 'u_tk', toPort: 'tool_1' },
        { id: 'e7', from: 't_top', fromPort: 'out', to: 'u_tk', toPort: 'tool_2' },
        { id: 'e8', from: 't_noz', fromPort: 'out', to: 'u_tk', toPort: 'tool_3' },
        { id: 'e9', from: 't_fl', fromPort: 'out', to: 'u_tk', toPort: 'tool_4' },
        { id: 'e10', from: 'c_leg1', fromPort: 'out', to: 't_leg1', toPort: 'in' },
        { id: 'e11', from: 'c_leg2', fromPort: 'out', to: 't_leg2', toPort: 'in' },
        { id: 'e12', from: 't_leg1', fromPort: 'out', to: 'u_legs', toPort: 'base' },
        { id: 'e13', from: 't_leg2', fromPort: 'out', to: 'u_legs', toPort: 'tool_1' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.72 }
    }
  },
  {
    id: 'SUPPORT_BRACKET_RIBBED',
    name: '带双肋板悬臂支架 (CORNERBOX+PYRAMID)',
    nameEn: 'Ribbed Cantilever Pipe Bracket',
    category: '支吊架与结构',
    jsonFile: 'SUPPORT_BRACKET_RIBBED.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'SUPPORT_BRACKET_RIBBED',
        group: 'Support',
        tooltipShort: '带双肋板悬臂支架',
        tooltipLong: 'Wall-Mounted Cantilever Support Bracket with Back Plate, Top Shelf, Twin Gusset Ribs and Wear Pad',
        lengthUnit: 'mm',
        ports: 1,
        firstPortEndtypes: 'PL',
        defaultId: 'SUPPORT_BRACKET_RIBBED'
      },
      parameters: [
        { name: 'PLATE_W', type: 'LENGTH', default: 240.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '背板宽度 Y', tooltipLong: 'Back Plate Width', ask4Dist: false },
        { name: 'PLATE_H', type: 'LENGTH', default: 320.0, group: 'MainDimensions', tooltipShort: '背板高度 Z', tooltipLong: 'Back Plate Height', ask4Dist: false },
        { name: 'ARM_L', type: 'LENGTH', default: 360.0, group: 'MainDimensions', tooltipShort: '悬臂伸出 X', tooltipLong: 'Cantilever Length', ask4Dist: true },
        { name: 'T_PL', type: 'LENGTH', default: 16.0, group: 'MainDimensions', tooltipShort: '钢板厚度', tooltipLong: 'Plate Thickness', ask4Dist: false }
      ],
      nodes: [
        { id: 'cb_back', type: 'basic.cornerbox', x: 32, y: 32, varName: 'o_back', props: { L: 'T_PL', W: 'PLATE_W', H: 'PLATE_H' } },
        { id: 't_back', type: 'xform.translate', x: 320, y: 32, props: { tx: '0.0', ty: '-PLATE_W / 2.0', tz: '-PLATE_H / 2.0' } },
        { id: 'cb_arm', type: 'basic.cornerbox', x: 32, y: 240, varName: 'o_arm', props: { L: 'ARM_L', W: 'PLATE_W', H: 'T_PL' } },
        { id: 't_arm', type: 'xform.translate', x: 320, y: 240, props: { tx: 'T_PL', ty: '-PLATE_W / 2.0', tz: 'PLATE_H / 2.0 - T_PL' } },
        { id: 'p_rib1', type: 'prim.pyramid', x: 32, y: 448, varName: 'o_rib1', props: { L: 'ARM_L * 0.78', W: 'T_PL', H: 'PLATE_H - T_PL', HT: 'PLATE_H * 1.40' } },
        { id: 't_rib1', type: 'xform.translate', x: 320, y: 448, props: { tx: 'T_PL + ARM_L * 0.39', ty: '-PLATE_W * 0.30', tz: '-PLATE_H / 2.0' } },
        { id: 'p_rib2', type: 'prim.pyramid', x: 32, y: 656, varName: 'o_rib2', props: { L: 'ARM_L * 0.78', W: 'T_PL', H: 'PLATE_H - T_PL', HT: 'PLATE_H * 1.40' } },
        { id: 't_rib2', type: 'xform.translate', x: 320, y: 656, props: { tx: 'T_PL + ARM_L * 0.39', ty: 'PLATE_W * 0.30', tz: '-PLATE_H / 2.0' } },
        { id: 'u_brk', type: 'bool.unite', x: 608, y: 336, props: { toolCount: 3, color: 30 } },
        { id: 'b_pad', type: 'prim.box', x: 32, y: 880, varName: 'o_pad', props: { L: 'PLATE_W * 0.75', W: '12.0', H: '140.0' } },
        { id: 't_pad', type: 'xform.translate', x: 320, y: 896, props: { tx: 'T_PL + ARM_L * 0.65', ty: '0.0', tz: 'PLATE_H / 2.0 + 6.0', color: 40 } },
        { id: 'p1', type: 'port.point', x: 896, y: 32, props: { portIndex: '1', posX: 'T_PL + ARM_L * 0.65', posY: '0.0', posZ: 'PLATE_H / 2.0 + 12.0', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } },
        { id: 'd1', type: 'dim.linear', x: 896, y: 144, props: { paramName: 'ARM_L', p1X: 'T_PL', p1Y: '0.0', p1Z: 'PLATE_H / 2.0', p2X: 'T_PL + ARM_L', p2Y: '0.0', p2Z: 'PLATE_H / 2.0' } }
      ],
      edges: [
        { id: 'e1', from: 'cb_back', fromPort: 'out', to: 't_back', toPort: 'in' },
        { id: 'e2', from: 'cb_arm', fromPort: 'out', to: 't_arm', toPort: 'in' },
        { id: 'e3', from: 'p_rib1', fromPort: 'out', to: 't_rib1', toPort: 'in' },
        { id: 'e4', from: 'p_rib2', fromPort: 'out', to: 't_rib2', toPort: 'in' },
        { id: 'e5', from: 't_back', fromPort: 'out', to: 'u_brk', toPort: 'base' },
        { id: 'e6', from: 't_arm', fromPort: 'out', to: 'u_brk', toPort: 'tool_1' },
        { id: 'e7', from: 't_rib1', fromPort: 'out', to: 'u_brk', toPort: 'tool_2' },
        { id: 'e8', from: 't_rib2', fromPort: 'out', to: 'u_brk', toPort: 'tool_3' },
        { id: 'e9', from: 'b_pad', fromPort: 'out', to: 't_pad', toPort: 'in' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.78 }
    }
  },
  {
    id: 'SUPPORT_CSTE_H_BASE',
    name: 'H 型钢立柱带底板与地脚螺栓 (CSTE_H+CBOLT)',
    nameEn: 'H-Beam Column with Baseplate & Anchor Bolts',
    category: '支吊架与结构',
    jsonFile: 'SUPPORT_CSTE_H_BASE.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'SUPPORT_CSTE_H_BASE',
        group: 'Support',
        tooltipShort: 'H 型钢立柱带底板与地脚螺栓',
        tooltipLong: 'Structural H-Beam Column on Baseplate with 4 Corner Anchor Bolts',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'PL',
        defaultId: 'SUPPORT_CSTE_H_BASE'
      },
      parameters: [
        { name: 'COL_H', type: 'LENGTH', default: 560.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '立柱高度', tooltipLong: 'Column Height', ask4Dist: true },
        { name: 'SEC_H', type: 'LENGTH', default: 150.0, group: 'MainDimensions', tooltipShort: '型钢截面高', tooltipLong: 'Section Depth', ask4Dist: false },
        { name: 'SEC_B', type: 'LENGTH', default: 150.0, group: 'MainDimensions', tooltipShort: '翼缘宽度', tooltipLong: 'Flange Width', ask4Dist: false },
        { name: 'BASE_W', type: 'LENGTH', default: 280.0, group: 'MainDimensions', tooltipShort: '底板边长', tooltipLong: 'Baseplate Width', ask4Dist: false },
        { name: 'BASE_T', type: 'LENGTH', default: 20.0, group: 'MainDimensions', tooltipShort: '底板厚度', tooltipLong: 'Baseplate Thickness', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'bolt_off', expr: 'BASE_W * 0.36' } },
        { id: 'st_col', type: 'struct.cste', x: 320, y: 880, varName: 'o_col', props: { profileType: 'H', H: 'SEC_H', B: 'SEC_B', T1: '8.0', T2: '12.0', L: 'COL_H' } },
        { id: 't_col', type: 'xform.transform', x: 608, y: 880, props: { rotX: '0.0', rotY: '-90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: 'BASE_T' } },
        { id: 'b_base', type: 'prim.box', x: 320, y: 1088, varName: 'o_base', props: { L: 'BASE_W', W: 'BASE_T', H: 'BASE_W' } },
        { id: 't_base', type: 'xform.translate', x: 608, y: 1104, props: { tx: '0.0', ty: '0.0', tz: 'BASE_T / 2.0' } },
        { id: 'u_steel', type: 'bool.unite', x: 896, y: 1008, props: { toolCount: 1, color: 140 } },
        { id: 'f_b1', type: 'struct.fastener', x: 320, y: 32, varName: 'o_bolt1', props: { kind: 'CBOLT6_001', D: '20.0', L: '48.0' } },
        { id: 't_b1', type: 'xform.transform', x: 608, y: 32, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'bolt_off', ty: 'bolt_off', tz: 'BASE_T + 13.0' } },
        { id: 'f_b2', type: 'struct.fastener', x: 320, y: 240, varName: 'o_bolt2', props: { kind: 'CBOLT6_001', D: '20.0', L: '48.0' } },
        { id: 't_b2', type: 'xform.transform', x: 608, y: 240, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-bolt_off', ty: 'bolt_off', tz: 'BASE_T + 13.0' } },
        { id: 'f_b3', type: 'struct.fastener', x: 320, y: 448, varName: 'o_bolt3', props: { kind: 'CBOLT6_001', D: '20.0', L: '48.0' } },
        { id: 't_b3', type: 'xform.transform', x: 608, y: 448, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'bolt_off', ty: '-bolt_off', tz: 'BASE_T + 13.0' } },
        { id: 'f_b4', type: 'struct.fastener', x: 320, y: 656, varName: 'o_bolt4', props: { kind: 'CBOLT6_001', D: '20.0', L: '48.0' } },
        { id: 't_b4', type: 'xform.transform', x: 608, y: 656, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-bolt_off', ty: '-bolt_off', tz: 'BASE_T + 13.0' } },
        { id: 'u_bolts', type: 'bool.unite', x: 896, y: 336, props: { toolCount: 3, color: 40 } },
        { id: 'p1', type: 'port.point', x: 1184, y: 32, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } },
        { id: 'p2', type: 'port.point', x: 1184, y: 144, props: { portIndex: '2', posX: '0.0', posY: '0.0', posZ: 'BASE_T + COL_H', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } },
        { id: 'd1', type: 'dim.linear', x: 1184, y: 256, props: { paramName: 'COL_H', p1X: '0.0', p1Y: '0.0', p1Z: 'BASE_T', p2X: '0.0', p2Y: '0.0', p2Z: 'BASE_T + COL_H' } }
      ],
      edges: [
        { id: 'e1', from: 'st_col', fromPort: 'out', to: 't_col', toPort: 'in' },
        { id: 'e2', from: 'b_base', fromPort: 'out', to: 't_base', toPort: 'in' },
        { id: 'e3', from: 't_col', fromPort: 'out', to: 'u_steel', toPort: 'base' },
        { id: 'e4', from: 't_base', fromPort: 'out', to: 'u_steel', toPort: 'tool_1' },
        { id: 'e5', from: 'f_b1', fromPort: 'out', to: 't_b1', toPort: 'in' },
        { id: 'e6', from: 'f_b2', fromPort: 'out', to: 't_b2', toPort: 'in' },
        { id: 'e7', from: 'f_b3', fromPort: 'out', to: 't_b3', toPort: 'in' },
        { id: 'e8', from: 'f_b4', fromPort: 'out', to: 't_b4', toPort: 'in' },
        { id: 'e9', from: 't_b1', fromPort: 'out', to: 'u_bolts', toPort: 'base' },
        { id: 'e10', from: 't_b2', fromPort: 'out', to: 'u_bolts', toPort: 'tool_1' },
        { id: 'e11', from: 't_b3', fromPort: 'out', to: 'u_bolts', toPort: 'tool_2' },
        { id: 'e12', from: 't_b4', fromPort: 'out', to: 'u_bolts', toPort: 'tool_3' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.72 }
    }
  },
  {
    id: 'FLANGE_PAIR_BOLTED',
    name: '螺栓紧固法兰副 (双法兰+垫片+4螺栓)',
    nameEn: 'Bolted Flange Pair with Gasket & 4 Bolts',
    category: '组合装配',
    jsonFile: 'FLANGE_PAIR_BOLTED.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'FLANGE_PAIR_BOLTED',
        group: 'Flange',
        tooltipShort: '螺栓紧固法兰副',
        tooltipLong: 'Mating Flange Pair Assembly with Ring Gasket, Center Bore and 4 Bolts',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'FLANGE_PAIR_BOLTED'
      },
      parameters: [
        { name: 'D_FL', type: 'LENGTH', default: 228.6, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '法兰外径', tooltipLong: 'Flange OD', ask4Dist: false },
        { name: 'B_ID', type: 'LENGTH', default: 102.3, group: 'MainDimensions', tooltipShort: '内孔直径', tooltipLong: 'Bore ID', ask4Dist: false },
        { name: 'C_FL', type: 'LENGTH', default: 23.9, group: 'MainDimensions', tooltipShort: '单片法兰厚', tooltipLong: 'Flange Thickness', ask4Dist: true },
        { name: 'T_GSK', type: 'LENGTH', default: 4.0, group: 'MainDimensions', tooltipShort: '垫片厚度', tooltipLong: 'Gasket Thickness', ask4Dist: false },
        { name: 'BCD', type: 'LENGTH', default: 190.5, group: 'MainDimensions', tooltipShort: '螺栓节圆径', tooltipLong: 'Bolt Circle Diameter', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r_fl', expr: 'D_FL / 2.0' } },
        { id: 'v2', type: 'logic.var', x: 32, y: 208, props: { name: 'r_bcd', expr: 'BCD / 2.0' } },
        { id: 'v3', type: 'logic.var', x: 32, y: 384, props: { name: 'l_bolt', expr: '2.0 * C_FL + T_GSK + 22.0' } },
        { id: 'c_fl1', type: 'prim.cylinder', x: 320, y: 880, varName: 'o_fl1', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl1', type: 'xform.transform', x: 608, y: 896, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '0.0', ty: '0.0', tz: '0.0' } },
        { id: 'c_fl2', type: 'prim.cylinder', x: 320, y: 1088, varName: 'o_fl2', props: { mode: 'round', R: 'r_fl', H: 'C_FL', O: '0.0' } },
        { id: 't_fl2', type: 'xform.transform', x: 608, y: 1104, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'C_FL + T_GSK', ty: '0.0', tz: '0.0' } },
        { id: 'u_fl', type: 'bool.unite', x: 896, y: 1008, props: { toolCount: 1 } },
        { id: 'c_bore', type: 'prim.cylinder', x: 608, y: 1280, varName: 'o_bore', props: { mode: 'round', R: 'B_ID / 2.0', H: '2.0 * C_FL + T_GSK + 6.0', O: '0.0' } },
        { id: 't_bore', type: 'xform.transform', x: 896, y: 1296, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: '-3.0', ty: '0.0', tz: '0.0' } },
        { id: 's_fl', type: 'bool.subtract', x: 1184, y: 1168, props: { color: 140 } },
        { id: 'tor_gsk', type: 'prim.torus', x: 320, y: 1504, varName: 'o_gasket', props: { R1: '(B_ID + D_FL) / 4.2', R2: 'T_GSK * 0.65' } },
        { id: 't_gsk', type: 'xform.transform', x: 608, y: 1504, props: { rotX: '0.0', rotY: '90.0', rotZ: '0.0', tx: 'C_FL + T_GSK / 2.0', ty: '0.0', tz: '0.0', color: 3 } },
        { id: 'f_b1', type: 'struct.fastener', x: 320, y: 32, varName: 'o_b1', props: { kind: 'CBOLT6_001', D: '16.0', L: 'l_bolt' } },
        { id: 't_b1', type: 'xform.transform', x: 608, y: 48, props: { rotX: '0.0', rotY: '0.0', rotZ: '0.0', tx: '-10.4', ty: 'r_bcd', tz: '0.0' } },
        { id: 'f_b2', type: 'struct.fastener', x: 320, y: 240, varName: 'o_b2', props: { kind: 'CBOLT6_001', D: '16.0', L: 'l_bolt' } },
        { id: 't_b2', type: 'xform.transform', x: 608, y: 256, props: { rotX: '0.0', rotY: '0.0', rotZ: '0.0', tx: '-10.4', ty: '-r_bcd', tz: '0.0' } },
        { id: 'f_b3', type: 'struct.fastener', x: 320, y: 448, varName: 'o_b3', props: { kind: 'CBOLT6_001', D: '16.0', L: 'l_bolt' } },
        { id: 't_b3', type: 'xform.transform', x: 608, y: 464, props: { rotX: '0.0', rotY: '0.0', rotZ: '0.0', tx: '-10.4', ty: '0.0', tz: 'r_bcd' } },
        { id: 'f_b4', type: 'struct.fastener', x: 320, y: 656, varName: 'o_b4', props: { kind: 'CBOLT6_001', D: '16.0', L: 'l_bolt' } },
        { id: 't_b4', type: 'xform.transform', x: 608, y: 672, props: { rotX: '0.0', rotY: '0.0', rotZ: '0.0', tx: '-10.4', ty: '0.0', tz: '-r_bcd' } },
        { id: 'u_bolts', type: 'bool.unite', x: 896, y: 336, props: { toolCount: 3, color: 40 } },
        { id: 'p1', type: 'port.point', x: 1472, y: 32, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '-1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'p2', type: 'port.point', x: 1472, y: 144, props: { portIndex: '2', posX: '2.0 * C_FL + T_GSK', posY: '0.0', posZ: '0.0', dirX: '1.0', dirY: '0.0', dirZ: '0.0' } },
        { id: 'd1', type: 'dim.linear', x: 1472, y: 256, props: { paramName: 'C_FL', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: '2.0 * C_FL + T_GSK', p2Y: '0.0', p2Z: '0.0' } }
      ],
      edges: [
        { id: 'e1', from: 'c_fl1', fromPort: 'out', to: 't_fl1', toPort: 'in' },
        { id: 'e2', from: 'c_fl2', fromPort: 'out', to: 't_fl2', toPort: 'in' },
        { id: 'e3', from: 't_fl1', fromPort: 'out', to: 'u_fl', toPort: 'base' },
        { id: 'e4', from: 't_fl2', fromPort: 'out', to: 'u_fl', toPort: 'tool_1' },
        { id: 'e5', from: 'c_bore', fromPort: 'out', to: 't_bore', toPort: 'in' },
        { id: 'e6', from: 'u_fl', fromPort: 'out', to: 's_fl', toPort: 'base' },
        { id: 'e7', from: 't_bore', fromPort: 'out', to: 's_fl', toPort: 'tool' },
        { id: 'e8', from: 'tor_gsk', fromPort: 'out', to: 't_gsk', toPort: 'in' },
        { id: 'e9', from: 'f_b1', fromPort: 'out', to: 't_b1', toPort: 'in' },
        { id: 'e10', from: 'f_b2', fromPort: 'out', to: 't_b2', toPort: 'in' },
        { id: 'e11', from: 'f_b3', fromPort: 'out', to: 't_b3', toPort: 'in' },
        { id: 'e12', from: 'f_b4', fromPort: 'out', to: 't_b4', toPort: 'in' },
        { id: 'e13', from: 't_b1', fromPort: 'out', to: 'u_bolts', toPort: 'base' },
        { id: 'e14', from: 't_b2', fromPort: 'out', to: 'u_bolts', toPort: 'tool_1' },
        { id: 'e15', from: 't_b3', fromPort: 'out', to: 'u_bolts', toPort: 'tool_2' },
        { id: 'e16', from: 't_b4', fromPort: 'out', to: 'u_bolts', toPort: 'tool_3' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.7 }
    }
  },
  {
    id: 'TRANS_ROUNDRECT_SPOOLS',
    name: '天圆地方带上下短节法兰 (ROUNDRECT+法兰)',
    nameEn: 'Square-to-Round Transition with End Flanges',
    category: '过渡与放样',
    jsonFile: 'TRANS_ROUNDRECT_SPOOLS.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'TRANS_ROUNDRECT_SPOOLS',
        group: 'Transition',
        tooltipShort: '天圆地方带上下短节法兰',
        tooltipLong: 'Square-to-Round Transition Piece with Bottom Rectangular Collar and Top Round Spool Flange',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'TRANS_ROUNDRECT_SPOOLS'
      },
      parameters: [
        { name: 'L_SQ', type: 'LENGTH', default: 240.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '下口方长', tooltipLong: 'Bottom Rect Length', ask4Dist: false },
        { name: 'W_SQ', type: 'LENGTH', default: 200.0, group: 'MainDimensions', tooltipShort: '下口方宽', tooltipLong: 'Bottom Rect Width', ask4Dist: false },
        { name: 'D_RO', type: 'LENGTH', default: 168.3, group: 'MainDimensions', tooltipShort: '上口圆径', tooltipLong: 'Top Round OD', ask4Dist: false },
        { name: 'H_TR', type: 'LENGTH', default: 220.0, group: 'MainDimensions', tooltipShort: '过渡段高', tooltipLong: 'Transition Height', ask4Dist: true },
        { name: 'H_SP', type: 'LENGTH', default: 60.0, group: 'MainDimensions', tooltipShort: '上短节高', tooltipLong: 'Top Spool Height', ask4Dist: false }
      ],
      nodes: [
        { id: 'v1', type: 'logic.var', x: 32, y: 32, props: { name: 'r_ro', expr: 'D_RO / 2.0' } },
        { id: 'rr_main', type: 'ext.roundrect', x: 608, y: 32, varName: 'o_trans', props: { L: 'L_SQ', W: 'W_SQ', R2: 'r_ro', H: 'H_TR', E: '0.0' } },
        { id: 'b_bot', type: 'prim.box', x: 320, y: 32, varName: 'o_bot_fl', props: { L: 'W_SQ + 50.0', W: '20.0', H: 'L_SQ + 50.0' } },
        { id: 't_bot', type: 'xform.translate', x: 608, y: 240, props: { tx: '0.0', ty: '0.0', tz: '10.0' } },
        { id: 'c_sp', type: 'prim.cylinder', x: 320, y: 256, varName: 'o_spool', props: { mode: 'round', R: 'r_ro', H: 'H_SP', O: '0.0' } },
        { id: 't_sp', type: 'xform.translate', x: 608, y: 448, props: { tx: '0.0', ty: '0.0', tz: 'H_TR' } },
        { id: 'c_fl', type: 'prim.cylinder', x: 320, y: 464, varName: 'o_top_fl', props: { mode: 'round', R: 'r_ro + 48.0', H: '22.0', O: '0.0' } },
        { id: 't_fl', type: 'xform.translate', x: 608, y: 656, props: { tx: '0.0', ty: '0.0', tz: 'H_TR + H_SP - 22.0' } },
        { id: 'u1', type: 'bool.unite', x: 896, y: 336, props: { toolCount: 3, color: 6 } },
        { id: 'p1', type: 'port.point', x: 1184, y: 32, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } },
        { id: 'p2', type: 'port.point', x: 1184, y: 144, props: { portIndex: '2', posX: '0.0', posY: '0.0', posZ: 'H_TR + H_SP', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } },
        { id: 'd1', type: 'dim.linear', x: 1184, y: 256, props: { paramName: 'H_TR', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: '0.0', p2Y: '0.0', p2Z: 'H_TR + H_SP' } }
      ],
      edges: [
        { id: 'e1', from: 'b_bot', fromPort: 'out', to: 't_bot', toPort: 'in' },
        { id: 'e2', from: 'c_sp', fromPort: 'out', to: 't_sp', toPort: 'in' },
        { id: 'e3', from: 'c_fl', fromPort: 'out', to: 't_fl', toPort: 'in' },
        { id: 'e4', from: 'rr_main', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e5', from: 't_bot', fromPort: 'out', to: 'u1', toPort: 'tool_1' },
        { id: 'e6', from: 't_sp', fromPort: 'out', to: 'u1', toPort: 'tool_2' },
        { id: 'e7', from: 't_fl', fromPort: 'out', to: 'u1', toPort: 'tool_3' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.78 }
    }
  },
  {
    id: 'LOFT_ELLIPSE_FLANGED',
    name: '双椭圆放样带端法兰 (ELLIPSE+LOFT+法兰)',
    nameEn: 'Flanged Elliptical Loft Transition',
    category: '过渡与放样',
    jsonFile: 'LOFT_ELLIPSE_FLANGED.p3d.json',
    doc: {
      schemaVersion: SCHEMA_VERSION,
      meta: {
        funcName: 'LOFT_ELLIPSE_FLANGED',
        group: 'Transition',
        tooltipShort: '双椭圆放样带端法兰',
        tooltipLong: 'Elliptical Loft Transition with Bottom and Top End Flanges',
        lengthUnit: 'mm',
        ports: 2,
        firstPortEndtypes: 'FL',
        defaultId: 'LOFT_ELLIPSE_FLANGED'
      },
      parameters: [
        { name: 'RX1', type: 'LENGTH', default: 140.0, group: 'MainDimensions', groupTooltip: '主要尺寸', tooltipShort: '底椭圆长半轴', tooltipLong: 'Bottom Semi-Major', ask4Dist: false },
        { name: 'RY1', type: 'LENGTH', default: 95.0, group: 'MainDimensions', tooltipShort: '底椭圆短半轴', tooltipLong: 'Bottom Semi-Minor', ask4Dist: false },
        { name: 'RX2', type: 'LENGTH', default: 85.0, group: 'MainDimensions', tooltipShort: '顶椭圆长半轴', tooltipLong: 'Top Semi-Major', ask4Dist: false },
        { name: 'RY2', type: 'LENGTH', default: 85.0, group: 'MainDimensions', tooltipShort: '顶椭圆短半轴', tooltipLong: 'Top Semi-Minor', ask4Dist: false },
        { name: 'H_LOFT', type: 'LENGTH', default: 240.0, group: 'MainDimensions', tooltipShort: '放样高度', tooltipLong: 'Loft Height', ask4Dist: true }
      ],
      nodes: [
        { id: 'el1', type: 'ext.ellipse', x: 320, y: 32, varName: 'e_bot', props: { R1: 'RX1', R2: 'RY1' } },
        { id: 'el2', type: 'ext.ellipse', x: 32, y: 32, varName: 'e_top', props: { R1: 'RX2', R2: 'RY2' } },
        { id: 't_el2', type: 'xform.translate', x: 320, y: 208, props: { tx: '0.0', ty: '0.0', tz: 'H_LOFT' } },
        { id: 'lf1', type: 'ext.loft', x: 608, y: 144, varName: 'o_loft', props: {} },
        { id: 'b_fl1', type: 'prim.box', x: 320, y: 416, varName: 'o_fl1', props: { L: 'RY1 * 2.3', W: '20.0', H: 'RX1 * 2.3' } },
        { id: 't_fl1', type: 'xform.translate', x: 608, y: 432, props: { tx: '0.0', ty: '0.0', tz: '10.0' } },
        { id: 'c_fl2', type: 'prim.cylinder', x: 320, y: 640, varName: 'o_fl2', props: { mode: 'round', R: 'RX2 + 38.0', H: '20.0', O: '0.0' } },
        { id: 't_fl2', type: 'xform.translate', x: 608, y: 640, props: { tx: '0.0', ty: '0.0', tz: 'H_LOFT - 20.0' } },
        { id: 'u1', type: 'bool.unite', x: 896, y: 400, props: { toolCount: 2, color: 6 } },
        { id: 'p1', type: 'port.point', x: 1184, y: 32, props: { portIndex: '1', posX: '0.0', posY: '0.0', posZ: '0.0', dirX: '0.0', dirY: '0.0', dirZ: '-1.0' } },
        { id: 'p2', type: 'port.point', x: 1184, y: 144, props: { portIndex: '2', posX: '0.0', posY: '0.0', posZ: 'H_LOFT', dirX: '0.0', dirY: '0.0', dirZ: '1.0' } },
        { id: 'd1', type: 'dim.linear', x: 1184, y: 256, props: { paramName: 'H_LOFT', p1X: '0.0', p1Y: '0.0', p1Z: '0.0', p2X: '0.0', p2Y: '0.0', p2Z: 'H_LOFT' } }
      ],
      edges: [
        { id: 'e1', from: 'el2', fromPort: 'out', to: 't_el2', toPort: 'in' },
        { id: 'e2', from: 'el1', fromPort: 'out', to: 'lf1', toPort: 'p1' },
        { id: 'e3', from: 't_el2', fromPort: 'out', to: 'lf1', toPort: 'p2' },
        { id: 'e4', from: 'b_fl1', fromPort: 'out', to: 't_fl1', toPort: 'in' },
        { id: 'e5', from: 'c_fl2', fromPort: 'out', to: 't_fl2', toPort: 'in' },
        { id: 'e6', from: 'lf1', fromPort: 'out', to: 'u1', toPort: 'base' },
        { id: 'e7', from: 't_fl1', fromPort: 'out', to: 'u1', toPort: 'tool_1' },
        { id: 'e8', from: 't_fl2', fromPort: 'out', to: 'u1', toPort: 'tool_2' }
      ],
      viewport: { x: 16, y: 16, zoom: 0.78 }
    }
  }

];

export const BLOCK_TEMPLATE_FILES = BLOCK_TEMPLATES
  .filter(t => Boolean(t.jsonFile))
  .map(t => ({
    id: t.id,
    name: t.name,
    nameEn: t.nameEn,
    category: t.category,
    file: t.jsonFile,
    url: `./public/block_templates/${t.jsonFile}`
  }));

export function getTemplateById(id) {
  const tpl = BLOCK_TEMPLATES.find(t => t.id === id);
  return tpl ? cloneDoc(tpl.doc) : null;
}

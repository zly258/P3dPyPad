// -*- coding: utf-8 -*-
/**
 * 节点图文档数据模型（JSON Schema v1.2.0）
 * 支持创建、深拷贝、序列化、反序列化与旧版本迁移
 */

import { getNodeDef, getDefaultProps } from './registry.js';

export const SCHEMA_VERSION = '1.2.0';

let idSeq = 1;
export function nextId(prefix = 'n') {
  idSeq += 1;
  return `${prefix}_${Date.now().toString(36)}_${idSeq.toString(36)}`;
}

export function createEmptyDoc(funcName = 'CUSTOM_PART') {
  return {
    schemaVersion: SCHEMA_VERSION,
    meta: {
      funcName,
      group: 'Custom',
      tooltipShort: '自定义参数化构件',
      tooltipLong: 'Custom Parametric Component',
      lengthUnit: 'mm',
      ports: 1,
      firstPortEndtypes: 'FL',
      defaultId: funcName
    },
    parameters: [
      {
        name: 'D',
        type: 'LENGTH',
        default: 114.3,
        group: 'MainDimensions',
        groupTooltip: '主要尺寸',
        tooltipShort: '公称直径',
        tooltipLong: 'Nominal Diameter',
        ask4Dist: false
      }
    ],
    nodes: [],
    edges: [],
    viewport: { x: 40, y: 40, zoom: 1.0 }
  };
}

export function createNodeInstance(type, x = 120, y = 120, overrides = {}) {
  const def = getNodeDef(type);
  if (!def) {
    throw new Error(`未知节点类型: ${type}`);
  }
  const props = { ...getDefaultProps(type), ...(overrides.props || {}) };
  return {
    id: overrides.id || nextId('n'),
    type,
    x: Math.round(x / 16) * 16,
    y: Math.round(y / 16) * 16,
    collapsed: Boolean(overrides.collapsed),
    varName: overrides.varName || '',
    props
  };
}

export function cloneDoc(doc) {
  return JSON.parse(JSON.stringify(doc));
}

export function serializeDoc(doc) {
  const out = {
    schemaVersion: SCHEMA_VERSION,
    meta: { ...doc.meta },
    parameters: (doc.parameters || []).map(p => ({ ...p })),
    nodes: (doc.nodes || []).map(n => ({
      id: n.id,
      type: n.type,
      x: n.x,
      y: n.y,
      ...(n.collapsed ? { collapsed: true } : {}),
      ...(n.varName ? { varName: n.varName } : {}),
      props: { ...(n.props || {}) }
    })),
    edges: (doc.edges || []).map(e => ({
      id: e.id,
      from: e.from,
      fromPort: e.fromPort,
      to: e.to,
      toPort: e.toPort
    })),
    viewport: {
      x: Number(doc.viewport?.x) || 0,
      y: Number(doc.viewport?.y) || 0,
      zoom: Number(doc.viewport?.zoom) || 1.0
    }
  };
  return JSON.stringify(out, null, 2);
}

/**
 * 反序列化并自动兼容迁移 1.0.0 / 1.1.0 -> 1.2.0
 */
export function deserializeDoc(input) {
  const raw = typeof input === 'string' ? JSON.parse(input) : cloneDoc(input);
  if (!raw || typeof raw !== 'object') {
    throw new Error('JSON 格式无效：根节点必须是对象');
  }
  const base = createEmptyDoc(raw.meta?.funcName || 'CUSTOM_PART');
  const doc = {
    schemaVersion: SCHEMA_VERSION,
    meta: { ...base.meta, ...(raw.meta || {}) },
    parameters: Array.isArray(raw.parameters) ? raw.parameters.map(p => ({
      name: String(p.name || ''),
      type: String(p.type || 'LENGTH'),
      default: p.default !== undefined ? p.default : 0,
      group: String(p.group || 'MainDimensions'),
      groupTooltip: String(p.groupTooltip || ''),
      tooltipShort: String(p.tooltipShort || ''),
      tooltipLong: String(p.tooltipLong || ''),
      ask4Dist: Boolean(p.ask4Dist)
    })) : [],
    nodes: [],
    edges: [],
    viewport: {
      x: Number(raw.viewport?.x) || 0,
      y: Number(raw.viewport?.y) || 0,
      zoom: Math.max(0.25, Math.min(2.0, Number(raw.viewport?.zoom) || 1.0))
    }
  };

  const seenNodeIds = new Set();
  for (const n of Array.isArray(raw.nodes) ? raw.nodes : []) {
    if (!n || !n.id || !n.type) continue;
    if (seenNodeIds.has(n.id)) continue;
    if (!getNodeDef(n.type)) {
      throw new Error(`包含未注册的节点类型: ${n.type}`);
    }
    seenNodeIds.add(n.id);
    const props = { ...getDefaultProps(n.type), ...(n.props || {}) };

    // 兼容 1.0.0/1.1.0 中 port.point 的 pos/dir 数组格式与 dim.linear 的 p1/p2 数组格式
    if (n.type === 'port.point') {
      if (Array.isArray(n.props?.pos)) {
        props.posX = String(n.props.pos[0] ?? '0.0');
        props.posY = String(n.props.pos[1] ?? '0.0');
        props.posZ = String(n.props.pos[2] ?? '0.0');
        delete props.pos;
      }
      if (Array.isArray(n.props?.dir)) {
        props.dirX = String(n.props.dir[0] ?? '-1.0');
        props.dirY = String(n.props.dir[1] ?? '0.0');
        props.dirZ = String(n.props.dir[2] ?? '0.0');
        delete props.dir;
      }
    }
    if (n.type === 'dim.linear') {
      if (Array.isArray(n.props?.p1)) {
        props.p1X = String(n.props.p1[0] ?? '0.0');
        props.p1Y = String(n.props.p1[1] ?? '0.0');
        props.p1Z = String(n.props.p1[2] ?? '0.0');
        delete props.p1;
      }
      if (Array.isArray(n.props?.p2)) {
        props.p2X = String(n.props.p2[0] ?? '100.0');
        props.p2Y = String(n.props.p2[1] ?? '0.0');
        props.p2Z = String(n.props.p2[2] ?? '0.0');
        delete props.p2;
      }
    }

    doc.nodes.push({
      id: String(n.id),
      type: n.type,
      x: Number(n.x) || 0,
      y: Number(n.y) || 0,
      collapsed: Boolean(n.collapsed),
      varName: String(n.varName || ''),
      props
    });
  }

  for (const e of Array.isArray(raw.edges) ? raw.edges : []) {
    if (!e || !seenNodeIds.has(e.from) || !seenNodeIds.has(e.to)) continue;
    doc.edges.push({
      id: String(e.id || nextId('e')),
      from: String(e.from),
      fromPort: String(e.fromPort || 'out'),
      to: String(e.to),
      toPort: String(e.toPort || 'in')
    });
  }

  return doc;
}

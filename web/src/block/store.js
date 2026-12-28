// -*- coding: utf-8 -*-
/**
 * 积木编辑器状态管理：不可变快照 Undo/Redo（60 步）、选择集、剪贴板、自动分层布局与 localStorage 草稿
 */

import { cloneDoc, createEmptyDoc, createNodeInstance, nextId, serializeDoc, deserializeDoc } from './model.js';
import { getNodeDef, getNodeInputs, getNodeOutputs, isPortTypeCompatible } from './registry.js';
import { validateGraph, resolveOutputType, isValidPyIdent } from './validator.js';
import { computeAutoLayout, estimateNodeCardSize } from './layout.js';
import { extractIdentifiers } from './expr.js';
export { computeAutoLayout, estimateNodeCardSize };

// 不属于表达式的节点属性键（避免改名/扫描引用时误改元数据或下拉枚举）
const NON_EXPR_PROP_KEYS = new Set(['name', 'varName', 'key', 'mode', 'type', 'portIndex', 'color', 'sectionType', 'fastenerType', 'shape']);

function escapeRegExp(s) {
  return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function getParamNodeLabel(n) {
  if (n.varName) return n.varName;
  if (n.type === 'logic.var' && n.props?.name) return n.props.name;
  if (n.type === 'port.point') return `P${n.props?.portIndex || 1}`;
  if (n.type === 'dim.linear') return `标注(${n.props?.paramName || n.id})`;
  return n.id;
}

function exprContainsIdent(expr, ident) {
  if (typeof expr !== 'string' || !expr.trim() || !ident) return false;
  try {
    return extractIdentifiers(expr).has(ident);
  } catch {
    return new RegExp(`(?<![A-Za-z0-9_])${escapeRegExp(ident)}(?![A-Za-z0-9_])`).test(expr);
  }
}

/**
 * 扫描表达式字符串并精确替换独立标识符（跳过引号与子串，如 D 不会误改 D_FL / ID）
 */
export function replaceIdentifierInExpr(expr, oldName, newName) {
  if (typeof expr !== 'string' || !expr || !oldName || oldName === newName) {
    return { text: expr, changed: false };
  }
  let out = '';
  let i = 0;
  const n = expr.length;
  let changed = false;

  while (i < n) {
    const ch = expr[i];
    if (ch === "'" || ch === '"') {
      const q = ch;
      out += ch;
      i++;
      while (i < n && expr[i] !== q) {
        if (expr[i] === '\\' && i + 1 < n) {
          out += expr[i] + expr[i + 1];
          i += 2;
        } else {
          out += expr[i++];
        }
      }
      if (i < n) out += expr[i++];
      continue;
    }
    if (/[A-Za-z_]/.test(ch)) {
      const start = i;
      while (i < n && /[A-Za-z0-9_]/.test(expr[i])) i++;
      const ident = expr.slice(start, i);
      if (ident === oldName) {
        out += newName;
        changed = true;
      } else {
        out += ident;
      }
      continue;
    }
    out += ch;
    i++;
  }
  return { text: out, changed };
}

/**
 * 查找引用指定顶层参数的全部节点与字段位置
 */
export function findParameterReferences(doc, paramName) {
  const target = String(paramName || '').trim();
  if (!target || !doc) return [];
  const refs = [];
  for (const n of doc.nodes || []) {
    const props = n.props || {};
    if (n.type === 'dim.linear' && String(props.paramName || '').trim() === target) {
      refs.push({
        nodeId: n.id,
        nodeLabel: getParamNodeLabel(n),
        nodeType: n.type,
        propKey: 'paramName',
        value: props.paramName
      });
    }
    for (const [k, v] of Object.entries(props)) {
      if (NON_EXPR_PROP_KEYS.has(k) || k === 'paramName') continue;
      if (typeof v !== 'string') continue;
      if (exprContainsIdent(v, target)) {
        refs.push({
          nodeId: n.id,
          nodeLabel: getParamNodeLabel(n),
          nodeType: n.type,
          propKey: k,
          value: v
        });
      }
    }
  }
  return refs;
}

const DRAFT_KEY = 'p3d_block_draft_v1';
const RECENT_KEY = 'p3d_block_recent_v1';
const MAX_HISTORY = 60;


export class BlockStore {
  constructor(initialDoc = null) {
    this.doc = initialDoc ? cloneDoc(initialDoc) : createEmptyDoc('CUSTOM_PART');
    this.undoStack = [];
    this.redoStack = [];
    this.selectedNodeIds = new Set();
    this.selectedEdgeId = null;
    this.clipboard = null;
    this.listeners = new Set();
    this.recentTypes = this._loadRecent();
    this.validation = validateGraph(this.doc);
    this._saveTimer = null;
    this.revision = 1;
  }

  subscribe(fn) {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  _notify(reason = 'change') {
    this.validation = validateGraph(this.doc);
    this.revision += 1;
    for (const fn of this.listeners) {
      try { fn(this, reason); } catch (err) { console.error('[BlockStore listener]', err); }
    }
    this._scheduleDraftSave();
  }

  _pushHistory() {
    this.undoStack.push(cloneDoc(this.doc));
    if (this.undoStack.length > MAX_HISTORY) this.undoStack.shift();
    this.redoStack = [];
  }

  _loadRecent() {
    try {
      const raw = typeof localStorage !== 'undefined' ? localStorage.getItem(RECENT_KEY) : null;
      const arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr.slice(0, 5) : [];
    } catch { return []; }
  }

  _recordRecent(type) {
    this.recentTypes = [type, ...this.recentTypes.filter(x => x !== type)].slice(0, 5);
    try {
      if (typeof localStorage !== 'undefined') {
        localStorage.setItem(RECENT_KEY, JSON.stringify(this.recentTypes));
      }
    } catch { /* ignore */ }
  }

  _scheduleDraftSave() {
    if (typeof localStorage === 'undefined') return;
    clearTimeout(this._saveTimer);
    this._saveTimer = setTimeout(() => {
      try {
        localStorage.setItem(DRAFT_KEY, JSON.stringify({
          savedAt: new Date().toISOString(),
          doc: this.doc
        }));
      } catch { /* ignore */ }
    }, 800);
  }

  static readSavedDraft() {
    try {
      if (typeof localStorage === 'undefined') return null;
      const raw = localStorage.getItem(DRAFT_KEY);
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (!parsed || !parsed.doc || !Array.isArray(parsed.doc.nodes) || parsed.doc.nodes.length === 0) return null;
      return parsed;
    } catch { return null; }
  }

  static clearSavedDraft() {
    try {
      if (typeof localStorage !== 'undefined') localStorage.removeItem(DRAFT_KEY);
    } catch { /* ignore */ }
  }

  canUndo() { return this.undoStack.length > 0; }
  canRedo() { return this.redoStack.length > 0; }

  undo() {
    if (!this.canUndo()) return false;
    this.redoStack.push(cloneDoc(this.doc));
    this.doc = this.undoStack.pop();
    this.selectedNodeIds.clear();
    this.selectedEdgeId = null;
    this._notify('undo');
    return true;
  }

  redo() {
    if (!this.canRedo()) return false;
    this.undoStack.push(cloneDoc(this.doc));
    this.doc = this.redoStack.pop();
    this.selectedNodeIds.clear();
    this.selectedEdgeId = null;
    this._notify('redo');
    return true;
  }

  loadDoc(newDoc, recordHistory = true) {
    if (recordHistory) this._pushHistory();
    this.doc = deserializeDoc(newDoc);
    this.selectedNodeIds.clear();
    this.selectedEdgeId = null;
    this._notify('load');
  }

  selectNodes(ids, additive = false) {
    if (!additive) this.selectedNodeIds.clear();
    for (const id of ids) this.selectedNodeIds.add(id);
    this.selectedEdgeId = null;
    this._notify('select');
  }

  selectEdge(edgeId) {
    this.selectedNodeIds.clear();
    this.selectedEdgeId = edgeId;
    this._notify('select');
  }

  clearSelection() {
    if (this.selectedNodeIds.size === 0 && !this.selectedEdgeId) return;
    this.selectedNodeIds.clear();
    this.selectedEdgeId = null;
    this._notify('select');
  }

  addNode(type, x, y, overrides = {}) {
    this._pushHistory();
    const node = createNodeInstance(type, x, y, overrides);
    this.doc.nodes.push(node);
    this._recordRecent(type);
    this.selectedNodeIds = new Set([node.id]);
    this.selectedEdgeId = null;
    this._notify('node_add');
    return node;
  }

  moveNodes(positionsMap, commitHistory = true) {
    if (commitHistory) this._pushHistory();
    for (const n of this.doc.nodes) {
      if (positionsMap.has(n.id)) {
        const pos = positionsMap.get(n.id);
        n.x = pos.x;
        n.y = pos.y;
      }
    }
    this._notify('node_move');
  }

  updateNodeProps(nodeId, patch, recordHistory = true) {
    const node = this.doc.nodes.find(n => n.id === nodeId);
    if (!node) return;
    if (recordHistory) this._pushHistory();
    node.props = { ...(node.props || {}), ...patch };
    this._notify('node_prop');
  }

  updateNodeField(nodeId, field, value, recordHistory = true) {
    const node = this.doc.nodes.find(n => n.id === nodeId);
    if (!node) return;
    if (recordHistory) this._pushHistory();
    node[field] = value;
    this._notify('node_field');
  }

  updateMeta(patch) {
    this._pushHistory();
    this.doc.meta = { ...this.doc.meta, ...patch };
    this._notify('meta');
  }

  setParameters(params) {
    this._pushHistory();
    this.doc.parameters = params.map(p => ({ ...p }));
    this._notify('params');
  }

  /**
   * 查找引用指定顶层参数的全部节点位置
   */
  findParameterReferences(paramName) {
    return findParameterReferences(this.doc, paramName);
  }

  /**
   * 安全重命名顶层参数，并在同一撤销步内级联更新所有节点表达式与标注引用
   */
  renameParameter(idx, rawNewName) {
    const params = this.doc.parameters || [];
    const cur = params[idx];
    if (!cur) return { ok: false, reason: '参数不存在' };
    const oldName = String(cur.name || '').trim();
    const newName = String(rawNewName || '').trim();
    if (!newName) return { ok: false, reason: '参数名不能为空' };
    if (newName === oldName) return { ok: true, renamed: false, oldName, newName, updatedCount: 0 };
    if (!isValidPyIdent(newName)) {
      return { ok: false, reason: `参数名 "${newName}" 不是合法的 Python 标识符（或为保留字）` };
    }
    if (params.some((p, i) => i !== idx && p.name === newName)) {
      return { ok: false, reason: `参数名 "${newName}" 已存在` };
    }
    const localVarConflict = (this.doc.nodes || []).some(n =>
      (n.type === 'logic.var' && n.props?.name === newName) ||
      (n.type === 'logic.query_param' && n.props?.varName === newName)
    );
    if (localVarConflict) {
      return { ok: false, reason: `参数名 "${newName}" 与现有局部变量重名` };
    }

    this._pushHistory();
    this.doc.parameters[idx] = { ...cur, name: newName };

    let updatedCount = 0;
    if (oldName) {
      for (const n of this.doc.nodes || []) {
        const props = n.props || {};
        if (n.type === 'dim.linear' && String(props.paramName || '').trim() === oldName) {
          props.paramName = newName;
          updatedCount++;
        }
        for (const [k, v] of Object.entries(props)) {
          if (NON_EXPR_PROP_KEYS.has(k) || k === 'paramName') continue;
          if (typeof v !== 'string') continue;
          const res = replaceIdentifierInExpr(v, oldName, newName);
          if (res.changed) {
            props[k] = res.text;
            updatedCount++;
          }
        }
      }
    }

    this._notify('params');
    return { ok: true, renamed: true, oldName, newName, updatedCount };
  }

  /**
   * 删除顶层参数：若仍被节点引用则阻止删除并返回全部引用位置，供 UI 高亮与一键定位
   */
  deleteParameter(idx) {
    const params = this.doc.parameters || [];
    const cur = params[idx];
    if (!cur) return { ok: false, reason: '参数不存在' };
    const refs = findParameterReferences(this.doc, cur.name);
    if (refs.length > 0) {
      return { ok: false, blocked: true, name: cur.name, refs };
    }
    this._pushHistory();
    this.doc.parameters = params.filter((_, i) => i !== idx);
    this._notify('params');
    return { ok: true, name: cur.name };
  }

  /**
   * 校验两个端口是否允许连线，返回 { ok, reason, replaceEdgeId }
   */
  canConnect(fromId, fromPortId, toId, toPortId) {
    if (fromId === toId) return { ok: false, reason: '不能连接节点自身' };
    const fromNode = this.doc.nodes.find(n => n.id === fromId);
    const toNode = this.doc.nodes.find(n => n.id === toId);
    if (!fromNode || !toNode) return { ok: false, reason: '节点不存在' };

    const outPort = getNodeOutputs(fromNode).find(p => p.id === fromPortId);
    const inPort = getNodeInputs(toNode).find(p => p.id === toPortId);
    if (!outPort || !inPort) return { ok: false, reason: '端口不存在' };

    // 推断实际输出类型
    const nodeMap = new Map(this.doc.nodes.map(n => [n.id, n]));
    const incoming = new Map(this.doc.nodes.map(n => [n.id, []]));
    for (const e of this.doc.edges) incoming.get(e.to)?.push(e);
    const actualOut = resolveOutputType(fromId, nodeMap, incoming) || outPort.dataType;

    if (!isPortTypeCompatible(actualOut, inPort.dataType)) {
      return { ok: false, reason: `类型不匹配：需要 ${inPort.dataType}，当前为 ${actualOut}` };
    }

    // 环检测：若从 toId 可达 fromId，则成环
    const adj = new Map(this.doc.nodes.map(n => [n.id, []]));
    for (const e of this.doc.edges) adj.get(e.from)?.push(e.to);
    const stack = [toId];
    const seen = new Set();
    while (stack.length > 0) {
      const cur = stack.pop();
      if (cur === fromId) return { ok: false, reason: '会形成循环依赖（环路）' };
      if (seen.has(cur)) continue;
      seen.add(cur);
      for (const nxt of adj.get(cur) || []) stack.push(nxt);
    }

    // 检查是否需要替换已有单消费边
    let replaceEdgeId = null;
    if ((actualOut === 'solid' || actualOut === 'profile') && !inPort.nonConsuming) {
      const existing = this.doc.edges.find(e => {
        if (e.from !== fromId || e.fromPort !== fromPortId) return false;
        const tNode = nodeMap.get(e.to);
        const tIn = tNode ? getNodeInputs(tNode).find(p => p.id === e.toPort) : null;
        return !tIn?.nonConsuming;
      });
      if (existing) replaceEdgeId = existing.id;
    }

    return { ok: true, reason: null, replaceEdgeId };
  }

  connect(fromId, fromPortId, toId, toPortId) {
    const check = this.canConnect(fromId, fromPortId, toId, toPortId);
    if (!check.ok) return check;
    this._pushHistory();
    // 移除目标输入端已有连线 & 需替换的旧单消费连线
    this.doc.edges = this.doc.edges.filter(e => {
      if (e.to === toId && e.toPort === toPortId) return false;
      if (check.replaceEdgeId && e.id === check.replaceEdgeId) return false;
      return true;
    });
    this.doc.edges.push({
      id: nextId('e'),
      from: fromId,
      fromPort: fromPortId,
      to: toId,
      toPort: toPortId
    });
    this._notify('edge_add');
    return { ok: true };
  }

  deleteEdge(edgeId) {
    if (!edgeId || !this.doc.edges.some(e => e.id === edgeId)) return false;
    this._pushHistory();
    this.doc.edges = this.doc.edges.filter(e => e.id !== edgeId);
    if (this.selectedEdgeId === edgeId) this.selectedEdgeId = null;
    this._notify('edge_del');
    return true;
  }

  disconnectNode(nodeId) {
    this._pushHistory();
    this.doc.edges = this.doc.edges.filter(e => e.from !== nodeId && e.to !== nodeId);
    this._notify('edge_del');
  }

  deleteSelection() {
    if (this.selectedEdgeId) {
      this.deleteEdge(this.selectedEdgeId);
      return;
    }
    if (this.selectedNodeIds.size === 0) return;
    this._pushHistory();
    const delSet = new Set(this.selectedNodeIds);
    this.doc.nodes = this.doc.nodes.filter(n => !delSet.has(n.id));
    this.doc.edges = this.doc.edges.filter(e => !delSet.has(e.from) && !delSet.has(e.to));
    this.selectedNodeIds.clear();
    this._notify('node_del');
  }

  copySelection() {
    if (this.selectedNodeIds.size === 0) return false;
    const ids = new Set(this.selectedNodeIds);
    const nodes = this.doc.nodes.filter(n => ids.has(n.id)).map(n => cloneDoc(n));
    const edges = this.doc.edges.filter(e => ids.has(e.from) && ids.has(e.to)).map(e => cloneDoc(e));
    this.clipboard = { nodes, edges };
    return true;
  }

  pasteClipboard(offsetX = 32, offsetY = 32) {
    if (!this.clipboard || this.clipboard.nodes.length === 0) return [];
    this._pushHistory();
    const idMap = new Map();
    const newIds = [];
    for (const n of this.clipboard.nodes) {
      const nid = nextId('n');
      idMap.set(n.id, nid);
      const copy = cloneDoc(n);
      copy.id = nid;
      copy.x += offsetX;
      copy.y += offsetY;
      copy.varName = ''; // 避免变量名冲突
      this.doc.nodes.push(copy);
      newIds.push(nid);
    }
    for (const e of this.clipboard.edges) {
      const nf = idMap.get(e.from);
      const nt = idMap.get(e.to);
      if (nf && nt) {
        this.doc.edges.push({
          id: nextId('e'),
          from: nf,
          fromPort: e.fromPort,
          to: nt,
          toPort: e.toPort
        });
      }
    }
    this.selectedNodeIds = new Set(newIds);
    this._notify('paste');
    return newIds;
  }

  duplicateSelection() {
    if (this.copySelection()) {
      return this.pasteClipboard(32, 32);
    }
    return [];
  }

  toggleCollapseAll() {
    if (this.doc.nodes.length === 0) return;
    this._pushHistory();
    const anyExpanded = this.doc.nodes.some(n => !n.collapsed);
    for (const n of this.doc.nodes) n.collapsed = anyExpanded;
    this._notify('collapse');
  }

  /**
   * 按拓扑层级自动分层排列节点（Auto-Layout）
   */
  autoLayout(measuredSizes = null) {
    if (this.doc.nodes.length === 0) return;
    this._pushHistory();
    const layoutMap = computeAutoLayout(this.doc, measuredSizes);
    for (const n of this.doc.nodes) {
      const pos = layoutMap.get(n.id);
      if (pos) {
        n.x = pos.x;
        n.y = pos.y;
      }
    }
    this._notify('auto_layout');
  }

  /**
   * 从自带端口公式的节点一键推导 PORT 节点
   */
  derivePortsFromNode(nodeId) {
    const node = this.doc.nodes.find(n => n.id === nodeId);
    if (!node) return 0;
    const def = getNodeDef(node.type);
    if (!def || typeof def.autoPorts !== 'function') return 0;
    const ports = def.autoPorts(node.props || {});
    if (!Array.isArray(ports) || ports.length === 0) return 0;

    this._pushHistory();
    const existingPorts = this.doc.nodes.filter(n => n.type === 'port.point');
    let nextIdx = existingPorts.reduce((m, p) => Math.max(m, Number(p.props?.portIndex) || 0), 0) + 1;

    ports.forEach((pt, i) => {
      const pNode = createNodeInstance('port.point', node.x + 272, node.y + i * 128, {
        props: {
          portIndex: String(nextIdx++),
          posX: pt.pos[0], posY: pt.pos[1], posZ: pt.pos[2],
          dirX: pt.dir[0], dirY: pt.dir[1], dirZ: pt.dir[2]
        }
      });
      this.doc.nodes.push(pNode);
    });
    this._notify('derive_ports');
    return ports.length;
  }

  toJSON() {
    return serializeDoc(this.doc);
  }
}

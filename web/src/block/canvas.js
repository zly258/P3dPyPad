// -*- coding: utf-8 -*-
/**
 * DOM 节点卡片 + SVG 三次贝塞尔连线交互画布
 * 支持：缩放/平移/16px吸附/端口拖线防呆/框选多选/右键菜单/双击删线/rAF局部重绘
 */

import { getNodeDef, getGroupColor, getNodeInputs, getNodeOutputs } from './registry.js';
import { evalExpr } from './expr.js';
import { aciToHex, isValidAci, getAciLabel } from './aci_color.js';
import { estimateNodeCardSize } from './layout.js';

const PORT_COLORS = {
  solid: '#2563eb',
  profile: '#db2777',
  number: '#16a34a',
  any_geom: '#0891b2'
};

export class BlockCanvas {
  constructor(stageEl, store, callbacks = {}) {
    this.stageEl = stageEl;
    this.store = store;
    this.callbacks = callbacks; // { onNodeSelect, onRequestRun }

    this.worldEl = stageEl.querySelector('#blk-world');
    this.svgEl = stageEl.querySelector('#blk-edges-svg');
    this.nodesEl = stageEl.querySelector('#blk-nodes-layer');
    this.marqueeEl = stageEl.querySelector('#blk-marquee');
    this.emptyGuideEl = stageEl.querySelector('#blk-empty-guide');

    this.wireTipEl = document.createElement('div');
    this.wireTipEl.className = 'blk-wire-tip';
    document.body.appendChild(this.wireTipEl);

    this.ctxMenuEl = document.createElement('div');
    this.ctxMenuEl.className = 'blk-context-menu';
    document.body.appendChild(this.ctxMenuEl);

    this.pan = { x: store.doc.viewport?.x || 24, y: store.doc.viewport?.y || 24 };
    this.zoom = store.doc.viewport?.zoom || 1.0;

    this.spaceDown = false;
    this.dragState = null; // { kind: 'pan'|'nodes'|'wire'|'marquee', ... }
    this.hoveredEdgeId = null;
    this._rafEdges = null;
    this._nodeDomMap = new Map();
    this.soloTargetId = null;
    this.soloClosureIds = null;

    this._bindStageEvents();
    this._applyViewportTransform();
    this.render();
  }

  screenToWorld(clientX, clientY) {
    const rect = this.stageEl.getBoundingClientRect();
    return {
      x: (clientX - rect.left - this.pan.x) / this.zoom,
      y: (clientY - rect.top - this.pan.y) / this.zoom
    };
  }

  getViewportCenterWorld() {
    const rect = this.stageEl.getBoundingClientRect();
    return {
      x: (rect.width / 2 - this.pan.x) / this.zoom - 100,
      y: (rect.height / 2 - this.pan.y) / this.zoom - 60
    };
  }

  setZoom(nextZoom, pivotClientX = null, pivotClientY = null) {
    const clamped = Math.max(0.25, Math.min(2.0, nextZoom));
    const rect = this.stageEl.getBoundingClientRect();
    const px = pivotClientX !== null ? pivotClientX - rect.left : rect.width / 2;
    const py = pivotClientY !== null ? pivotClientY - rect.top : rect.height / 2;
    const wx = (px - this.pan.x) / this.zoom;
    const wy = (py - this.pan.y) / this.zoom;
    this.zoom = clamped;
    this.pan.x = px - wx * this.zoom;
    this.pan.y = py - wy * this.zoom;
    this._applyViewportTransform();
  }

  getMeasuredNodeSizes() {
    const map = new Map();
    for (const [id, el] of this._nodeDomMap.entries()) {
      if (el && el.offsetWidth > 0 && el.offsetHeight > 0) {
        map.set(id, { width: el.offsetWidth, height: el.offsetHeight });
      }
    }
    return map;
  }

  fitView() {
    const nodes = this.store.doc.nodes;
    const rect = this.stageEl.getBoundingClientRect();
    if (!nodes || nodes.length === 0 || rect.width === 0 || rect.height === 0) {
      this.pan = { x: 24, y: 24 };
      this.zoom = 1.0;
      this._applyViewportTransform();
      return;
    }
    const measured = this.getMeasuredNodeSizes();
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const n of nodes) {
      const sz = estimateNodeCardSize(n, null, measured);
      minX = Math.min(minX, n.x);
      minY = Math.min(minY, n.y);
      maxX = Math.max(maxX, n.x + sz.width);
      maxY = Math.max(maxY, n.y + sz.height);
    }
    const pad = 48;
    const w = Math.max(240, maxX - minX + pad * 2);
    const h = Math.max(180, maxY - minY + pad * 2);
    this.zoom = Math.max(0.25, Math.min(1.0, Math.min(rect.width / w, rect.height / h)));
    this.pan.x = (rect.width - (maxX - minX) * this.zoom) / 2 - minX * this.zoom;
    this.pan.y = (rect.height - (maxY - minY) * this.zoom) / 2 - minY * this.zoom;
    this._applyViewportTransform();
  }

  focusNode(nodeId) {
    const n = this.store.doc.nodes.find(x => x.id === nodeId);
    if (!n) return;
    const rect = this.stageEl.getBoundingClientRect();
    this.pan.x = rect.width / 2 - (n.x + 107) * this.zoom;
    this.pan.y = rect.height / 2 - (n.y + 50) * this.zoom;
    this._applyViewportTransform();
    this.store.selectNodes([nodeId], false);
    const el = this._nodeDomMap.get(nodeId);
    if (el) {
      el.classList.remove('flash');
      void el.offsetWidth;
      el.classList.add('flash');
    }
  }

  setSoloState(targetId, closureIds = null) {
    this.soloTargetId = targetId || null;
    this.soloClosureIds = closureIds ? new Set(closureIds) : null;
    for (const [nid, el] of this._nodeDomMap.entries()) {
      const isTarget = this.soloTargetId === nid;
      const isDimmed = Boolean(this.soloTargetId) && !(this.soloClosureIds && this.soloClosureIds.has(nid));
      el.classList.toggle('blk-node-solo-target', isTarget);
      el.classList.toggle('blk-node-dimmed', isDimmed);
    }
  }

  _applyViewportTransform() {
    if (this.worldEl) {
      this.worldEl.style.transform = `translate(${this.pan.x}px, ${this.pan.y}px) scale(${this.zoom})`;
    }
    this.stageEl.style.backgroundPosition = `${this.pan.x}px ${this.pan.y}px`;
    this.stageEl.style.backgroundSize = `${16 * this.zoom}px ${16 * this.zoom}px`;
    this.store.doc.viewport = { x: Math.round(this.pan.x), y: Math.round(this.pan.y), zoom: Number(this.zoom.toFixed(2)) };
    if (this.callbacks.onZoomChange) this.callbacks.onZoomChange(this.zoom);
  }

  _bindStageEvents() {
    // 滚轮以光标为中心缩放
    this.stageEl.addEventListener('wheel', (e) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.1 : 0.9;
      this.setZoom(this.zoom * factor, e.clientX, e.clientY);
    }, { passive: false });

    // 从左侧积木库拖放创建节点
    this.stageEl.addEventListener('dragover', (e) => {
      if (e.dataTransfer?.types?.includes('application/x-p3d-block')) {
        e.preventDefault();
        e.dataTransfer.dropEffect = 'copy';
      }
    });
    this.stageEl.addEventListener('drop', (e) => {
      const type = e.dataTransfer?.getData('application/x-p3d-block');
      if (!type) return;
      e.preventDefault();
      const pt = this.screenToWorld(e.clientX, e.clientY);
      this.store.addNode(type, pt.x - 100, pt.y - 20);
    });

    // 画布空白处按下：平移或框选
    this.stageEl.addEventListener('mousedown', (e) => {
      this._hideContextMenu();
      if (e.button === 1 || (e.button === 0 && this.spaceDown)) {
        e.preventDefault();
        this.stageEl.classList.add('panning');
        this.dragState = {
          kind: 'pan',
          startX: e.clientX,
          startY: e.clientY,
          origPanX: this.pan.x,
          origPanY: this.pan.y
        };
        return;
      }
      if (e.button === 0 && (e.target === this.stageEl || e.target === this.worldEl || e.target === this.nodesEl)) {
        if (!e.shiftKey) this.store.clearSelection();
        const rect = this.stageEl.getBoundingClientRect();
        this.dragState = {
          kind: 'marquee',
          startX: e.clientX - rect.left,
          startY: e.clientY - rect.top
        };
        this.marqueeEl.style.display = 'block';
        this.marqueeEl.style.left = `${this.dragState.startX}px`;
        this.marqueeEl.style.top = `${this.dragState.startY}px`;
        this.marqueeEl.style.width = '0px';
        this.marqueeEl.style.height = '0px';
      }
    });

    // 右键菜单
    this.stageEl.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      const edgeHit = e.target.closest('.blk-edge-hit');
      if (edgeHit && edgeHit.dataset.edgeId) {
        const eid = edgeHit.dataset.edgeId;
        this.store.selectEdge(eid);
        this._showContextMenu(e.clientX, e.clientY, [
          { label: '删除连线 (Delete)', danger: true, action: () => this.store.deleteEdge(eid) }
        ]);
        return;
      }
      const nodeEl = e.target.closest('.blk-node');
      if (nodeEl) {
        const nid = nodeEl.dataset.nodeId;
        if (!this.store.selectedNodeIds.has(nid)) this.store.selectNodes([nid], false);
        const isSolo = this.soloTargetId === nid;
        this._showContextMenu(e.clientX, e.clientY, [
          {
            label: isSolo ? '退出单独预览 (恢复整图)' : '👁 单独预览此节点 (Solo)',
            action: () => {
              if (isSolo) this.callbacks.onExitSolo?.();
              else this.callbacks.onSoloNode?.(nid);
            }
          },
          { label: '复制 (Ctrl+C)', action: () => this.store.copySelection() },
          { label: '原地克隆 (Ctrl+D)', action: () => this.store.duplicateSelection() },
          { label: '断开全部连线', action: () => this.store.disconnectNode(nid) },
          {
            label: '折叠 / 展开',
            action: () => {
              const n = this.store.doc.nodes.find(x => x.id === nid);
              if (n) this.store.updateNodeField(nid, 'collapsed', !n.collapsed);
            }
          },
          { label: '删除节点 (Delete)', danger: true, action: () => this.store.deleteSelection() }
        ]);
      } else {
        this._showContextMenu(e.clientX, e.clientY, [
          { label: '粘贴 (Ctrl+V)', action: () => this.store.pasteClipboard(24, 24) },
          { label: '一键整理布局 (Ctrl+L)', action: () => { this.store.autoLayout(this.getMeasuredNodeSizes()); this.fitView(); } },
          { label: '适应画布 (F)', action: () => this.fitView() }
        ]);
      }
    });

    // 全局鼠标移动/松开
    window.addEventListener('mousemove', (e) => this._onMouseMove(e));
    window.addEventListener('mouseup', (e) => this._onMouseUp(e));
    window.addEventListener('click', (e) => {
      if (!this.ctxMenuEl.contains(e.target)) this._hideContextMenu();
    });

    // Space 平移与 Esc 取消拖线
    window.addEventListener('keydown', (e) => {
      if (e.code === 'Space' && !this._isTyping(e.target)) {
        this.spaceDown = true;
      }
      if (e.key === 'Escape') {
        this._cancelDrag();
        this._hideContextMenu();
      }
    });
    window.addEventListener('keyup', (e) => {
      if (e.code === 'Space') this.spaceDown = false;
    });


  }

  _isTyping(target) {
    if (!target) return false;
    const tag = target.tagName;
    return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target.isContentEditable;
  }

  _showContextMenu(x, y, items) {
    this.ctxMenuEl.innerHTML = '';
    for (const it of items) {
      const btn = document.createElement('button');
      btn.className = `blk-ctx-item${it.danger ? ' danger' : ''}`;
      btn.textContent = it.label;
      btn.addEventListener('click', () => {
        this._hideContextMenu();
        it.action();
      });
      this.ctxMenuEl.appendChild(btn);
    }
    this.ctxMenuEl.style.left = `${x}px`;
    this.ctxMenuEl.style.top = `${y}px`;
    this.ctxMenuEl.style.display = 'flex';
  }

  _hideContextMenu() {
    this.ctxMenuEl.style.display = 'none';
  }

  _cancelDrag() {
    if (!this.dragState) return;
    if (this.dragState.kind === 'pan') this.stageEl.classList.remove('panning');
    if (this.dragState.kind === 'marquee') this.marqueeEl.style.display = 'none';
    if (this.dragState.kind === 'wire') {
      this._clearPortHighlights();
      this.wireTipEl.style.display = 'none';
      const temp = this.svgEl.querySelector('.blk-edge-temp');
      if (temp) temp.remove();
    }
    this._clearAlignGuides();
    this.dragState = null;
  }

  _clearAlignGuides() {
    if (!this.svgEl) return;
    this.svgEl.querySelectorAll('.blk-align-guide').forEach(el => el.remove());
  }

  _renderAlignGuides(nextPositions) {
    if (!this.svgEl || !nextPositions || nextPositions.size !== 1) {
      this._clearAlignGuides();
      return;
    }
    this._clearAlignGuides();
    const [[movingId, pos]] = [...nextPositions.entries()];
    const others = (this.store.doc.nodes || []).filter(n => n.id !== movingId);
    let snapX = null;
    let snapY = null;
    for (const o of others) {
      if (Math.abs(o.x - pos.x) <= 8) snapX = o.x;
      if (Math.abs(o.y - pos.y) <= 8) snapY = o.y;
    }
    if (snapX !== null) {
      pos.x = snapX;
      const el = this.nodesEl.querySelector(`.blk-node[data-node-id="${movingId}"]`);
      if (el) el.style.left = `${snapX}px`;
      const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
      line.setAttribute('class', 'blk-align-guide');
      line.setAttribute('x1', String(snapX));
      line.setAttribute('x2', String(snapX));
      line.setAttribute('y1', String(pos.y - 400));
      line.setAttribute('y2', String(pos.y + 600));
      this.svgEl.appendChild(line);
    }
    if (snapY !== null) {
      pos.y = snapY;
      const el = this.nodesEl.querySelector(`.blk-node[data-node-id="${movingId}"]`);
      if (el) el.style.top = `${snapY}px`;
      const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
      line.setAttribute('class', 'blk-align-guide');
      line.setAttribute('x1', String(pos.x - 400));
      line.setAttribute('x2', String(pos.x + 700));
      line.setAttribute('y1', String(snapY));
      line.setAttribute('y2', String(snapY));
      this.svgEl.appendChild(line);
    }
  }

  _onMouseMove(e) {
    if (!this.dragState) return;
    if (this.dragState.kind === 'pan') {
      this.pan.x = this.dragState.origPanX + (e.clientX - this.dragState.startX);
      this.pan.y = this.dragState.origPanY + (e.clientY - this.dragState.startY);
      this._applyViewportTransform();
      return;
    }
    if (this.dragState.kind === 'nodes') {
      const dx = (e.clientX - this.dragState.startX) / this.zoom;
      const dy = (e.clientY - this.dragState.startY) / this.zoom;
      const snap = !e.altKey;
      for (const [nid, orig] of this.dragState.origPositions.entries()) {
        const nx = snap ? Math.round((orig.x + dx) / 16) * 16 : Math.round(orig.x + dx);
        const ny = snap ? Math.round((orig.y + dy) / 16) * 16 : Math.round(orig.y + dy);
        this.dragState.nextPositions.set(nid, { x: nx, y: ny });
        const el = this._nodeDomMap.get(nid);
        if (el) {
          el.style.left = `${nx}px`;
          el.style.top = `${ny}px`;
        }
      }
      this._renderAlignGuides(this.dragState.nextPositions);
      this._scheduleEdgesRedraw();
      return;
    }
    if (this.dragState.kind === 'marquee') {
      const rect = this.stageEl.getBoundingClientRect();
      const cx = e.clientX - rect.left;
      const cy = e.clientY - rect.top;
      const x = Math.min(this.dragState.startX, cx);
      const y = Math.min(this.dragState.startY, cy);
      const w = Math.abs(cx - this.dragState.startX);
      const h = Math.abs(cy - this.dragState.startY);
      this.marqueeEl.style.left = `${x}px`;
      this.marqueeEl.style.top = `${y}px`;
      this.marqueeEl.style.width = `${w}px`;
      this.marqueeEl.style.height = `${h}px`;
      return;
    }
    if (this.dragState.kind === 'wire') {
      const pt = this.screenToWorld(e.clientX, e.clientY);
      const temp = this.svgEl.querySelector('.blk-edge-temp');
      if (temp) {
        temp.setAttribute('d', this._bezierPath(this.dragState.startWorld.x, this.dragState.startWorld.y, pt.x, pt.y));
      }
      // 悬停非法端口提示原因
      const dot = document.elementFromPoint(e.clientX, e.clientY)?.closest('.blk-port-dot[data-dir="in"]');
      if (dot) {
        const res = this.store.canConnect(this.dragState.fromId, this.dragState.fromPort, dot.dataset.nodeId, dot.dataset.portId);
        if (!res.ok) {
          this.wireTipEl.textContent = res.reason;
          this.wireTipEl.style.left = `${e.clientX + 12}px`;
          this.wireTipEl.style.top = `${e.clientY + 12}px`;
          this.wireTipEl.style.display = 'block';
        } else if (res.replaceEdgeId) {
          this.wireTipEl.textContent = '松开将替换该端口原有连线';
          this.wireTipEl.style.left = `${e.clientX + 12}px`;
          this.wireTipEl.style.top = `${e.clientY + 12}px`;
          this.wireTipEl.style.display = 'block';
        } else {
          this.wireTipEl.style.display = 'none';
        }
      } else {
        this.wireTipEl.style.display = 'none';
      }
    }
  }

  _onMouseUp(e) {
    if (!this.dragState) return;
    const st = this.dragState;

    if (st.kind === 'pan') {
      this.stageEl.classList.remove('panning');
    } else if (st.kind === 'nodes') {
      let moved = false;
      for (const [nid, orig] of st.origPositions.entries()) {
        const nxt = st.nextPositions.get(nid);
        if (nxt && (nxt.x !== orig.x || nxt.y !== orig.y)) moved = true;
      }
      if (moved) {
        this.store.moveNodes(st.nextPositions, true);
      }
    } else if (st.kind === 'marquee') {
      const mRect = this.marqueeEl.getBoundingClientRect();
      this.marqueeEl.style.display = 'none';
      if (mRect.width > 4 && mRect.height > 4) {
        const picked = [];
        for (const [nid, el] of this._nodeDomMap.entries()) {
          const r = el.getBoundingClientRect();
          if (r.right >= mRect.left && r.left <= mRect.right && r.bottom >= mRect.top && r.top <= mRect.bottom) {
            picked.push(nid);
          }
        }
        this.store.selectNodes(picked, e.shiftKey);
      }
    } else if (st.kind === 'wire') {
      const dot = document.elementFromPoint(e.clientX, e.clientY)?.closest('.blk-port-dot[data-dir="in"]');
      if (dot) {
        this.store.connect(st.fromId, st.fromPort, dot.dataset.nodeId, dot.dataset.portId);
      }
      this._clearPortHighlights();
      this.wireTipEl.style.display = 'none';
      const temp = this.svgEl.querySelector('.blk-edge-temp');
      if (temp) temp.remove();
    }

    this.dragState = null;
  }

  _highlightPortsForWire(fromId, fromPort) {
    const inDots = this.nodesEl.querySelectorAll('.blk-port-dot[data-dir="in"]');
    for (const dot of inDots) {
      const res = this.store.canConnect(fromId, fromPort, dot.dataset.nodeId, dot.dataset.portId);
      dot.classList.toggle('compatible', res.ok);
      dot.classList.toggle('incompatible', !res.ok);
    }
  }

  _clearPortHighlights() {
    this.nodesEl.querySelectorAll('.blk-port-dot').forEach(dot => {
      dot.classList.remove('compatible', 'incompatible');
    });
  }

  _getPortWorldPos(nodeId, portId, dir) {
    const nodeEl = this._nodeDomMap.get(nodeId);
    if (!nodeEl) return null;
    const dot = nodeEl.querySelector(`.blk-port-dot[data-port-id="${portId}"][data-dir="${dir}"]`);
    if (!dot) return null;
    const stageRect = this.stageEl.getBoundingClientRect();
    const dotRect = dot.getBoundingClientRect();
    const cx = dotRect.left + dotRect.width / 2;
    const cy = dotRect.top + dotRect.height / 2;
    return {
      x: (cx - stageRect.left - this.pan.x) / this.zoom,
      y: (cy - stageRect.top - this.pan.y) / this.zoom
    };
  }

  _bezierPath(x1, y1, x2, y2) {
    const dx = Math.max(40, Math.abs(x2 - x1) * 0.5);
    return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
  }

  _scheduleEdgesRedraw() {
    if (this._rafEdges) return;
    this._rafEdges = requestAnimationFrame(() => {
      this._rafEdges = null;
      this.renderEdges();
    });
  }

  render() {
    const nodes = this.store.doc.nodes || [];
    if (this.emptyGuideEl) {
      this.emptyGuideEl.classList.toggle('hidden', nodes.length > 0);
    }

    const diagByNode = new Map();
    for (const d of this.store.validation.diagnostics || []) {
      if (!d.nodeId) continue;
      const cur = diagByNode.get(d.nodeId) || { err: 0, warn: 0 };
      if (d.severity === 'error') cur.err++;
      else cur.warn++;
      diagByNode.set(d.nodeId, cur);
    }

    this.nodesEl.innerHTML = '';
    this._nodeDomMap.clear();

    for (const n of nodes) {
      const def = getNodeDef(n.type);
      if (!def) continue;
      const el = this._buildNodeCard(n, def, diagByNode.get(n.id));
      this.nodesEl.appendChild(el);
      this._nodeDomMap.set(n.id, el);
    }

    // 下一帧绘制连线，确保端口 DOM 位置已测量
    requestAnimationFrame(() => this.renderEdges());
  }

  _buildNodeCard(node, def, diag) {
    const card = document.createElement('div');
    card.className = 'blk-node';
    card.dataset.nodeId = node.id;
    card.dataset.testid = 'blk-node';
    card.style.left = `${node.x}px`;
    card.style.top = `${node.y}px`;
    if (this.store.selectedNodeIds.has(node.id)) card.classList.add('selected');
    if (this.soloTargetId) {
      if (this.soloTargetId === node.id) card.classList.add('blk-node-solo-target');
      else if (!this.soloClosureIds || !this.soloClosureIds.has(node.id)) card.classList.add('blk-node-dimmed');
    }
    if (node.collapsed) card.classList.add('collapsed');
    if (diag?.err > 0) card.classList.add('has-error');
    else if (diag?.warn > 0) card.classList.add('has-warning');

    // 标题栏
    const head = document.createElement('div');
    head.className = 'blk-node-head';
    head.style.borderLeftColor = getGroupColor(def.group);
    const tipParts = [`${def.title} (${def.apiName})`];
    if (def.summary) tipParts.push(def.summary);
    if (def.basePoint || def.axis) tipParts.push(`基准: ${def.basePoint || '原点'} | 轴向: ${def.axis || '默认'}`);
    head.title = tipParts.join('\n');

    const titleWrap = document.createElement('div');
    titleWrap.className = 'blk-node-title';
    titleWrap.textContent = def.title;
    const apiSpan = document.createElement('span');
    apiSpan.className = 'blk-node-api';
    apiSpan.textContent = def.apiName;
    titleWrap.appendChild(apiSpan);

    const btns = document.createElement('div');
    btns.className = 'blk-node-head-btns';
    if (isValidAci(node.props?.color)) {
      const swatch = document.createElement('span');
      swatch.className = 'blk-node-color-swatch';
      swatch.dataset.testid = 'blk-node-color';
      swatch.style.background = aciToHex(node.props.color);
      swatch.title = getAciLabel(node.props.color);
      btns.appendChild(swatch);
    }
    if (diag?.err > 0 || diag?.warn > 0) {
      const badge = document.createElement('span');
      badge.className = `blk-badge-count ${diag.err > 0 ? 'has-err' : 'has-warn'}`;
      badge.textContent = diag.err > 0 ? `!${diag.err}` : `⚠${diag.warn}`;
      btns.appendChild(badge);
    }
    const collapseBtn = document.createElement('button');
    collapseBtn.className = 'blk-node-icon-btn';
    collapseBtn.textContent = node.collapsed ? '▸' : '▾';
    collapseBtn.title = '折叠 / 展开';
    collapseBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      this.store.updateNodeField(node.id, 'collapsed', !node.collapsed);
    });
    btns.appendChild(collapseBtn);

    head.appendChild(titleWrap);
    head.appendChild(btns);
    card.appendChild(head);

    // 节点拖拽
    head.addEventListener('mousedown', (e) => {
      if (e.button !== 0 || e.target.closest('button')) return;
      e.stopPropagation();
      if (!this.store.selectedNodeIds.has(node.id)) {
        this.store.selectNodes([node.id], e.shiftKey);
      }
      const origPositions = new Map();
      const nextPositions = new Map();
      for (const sid of this.store.selectedNodeIds) {
        const sn = this.store.doc.nodes.find(x => x.id === sid);
        if (sn) {
          origPositions.set(sid, { x: sn.x, y: sn.y });
          nextPositions.set(sid, { x: sn.x, y: sn.y });
        }
      }
      this.dragState = {
        kind: 'nodes',
        startX: e.clientX,
        startY: e.clientY,
        origPositions,
        nextPositions
      };
    });

    card.addEventListener('mousedown', (e) => {
      if (e.button === 0 && !e.target.closest('.blk-port-dot')) {
        e.stopPropagation();
        if (!this.store.selectedNodeIds.has(node.id)) {
          this.store.selectNodes([node.id], e.shiftKey);
        }
      }
    });

    // 主体
    const body = document.createElement('div');
    body.className = 'blk-node-body';

    // 仅在存在轴向/基准注意事项时显示精简提示（其余完整说明放在标题 tooltip 与属性面板）
    if (def.axisWarn && (def.basePoint || def.axis)) {
      const metaLine = document.createElement('div');
      metaLine.className = 'blk-node-meta-line warn';
      metaLine.textContent = `${def.basePoint || ''} · ${def.axis || ''}`;
      body.appendChild(metaLine);
    }

    // 端口行
    const inputs = getNodeInputs(node);
    const outputs = getNodeOutputs(node);
    if (inputs.length > 0 || outputs.length > 0) {
      const row = document.createElement('div');
      row.className = 'blk-ports-row';

      const leftCol = document.createElement('div');
      leftCol.className = 'blk-ports-col';
      for (const inp of inputs) {
        const item = document.createElement('div');
        item.className = 'blk-port-item';
        const dot = document.createElement('span');
        dot.className = `blk-port-dot type-${inp.dataType}`;
        dot.dataset.nodeId = node.id;
        dot.dataset.portId = inp.id;
        dot.dataset.dir = 'in';
        dot.title = `${inp.label} (${inp.dataType})`;
        const lbl = document.createElement('span');
        lbl.textContent = inp.label;
        item.appendChild(dot);
        item.appendChild(lbl);
        leftCol.appendChild(item);
      }

      const rightCol = document.createElement('div');
      rightCol.className = 'blk-ports-col right';
      for (const out of outputs) {
        const item = document.createElement('div');
        item.className = 'blk-port-item';
        const lbl = document.createElement('span');
        lbl.textContent = out.label;
        const dot = document.createElement('span');
        dot.className = `blk-port-dot type-${out.dataType}`;
        dot.dataset.nodeId = node.id;
        dot.dataset.portId = out.id;
        dot.dataset.dir = 'out';
        dot.title = `${out.label} (${out.dataType}) - 拖拽连线`;

        dot.addEventListener('mousedown', (e) => {
          if (e.button !== 0) return;
          e.stopPropagation();
          const startWorld = this._getPortWorldPos(node.id, out.id, 'out');
          if (!startWorld) return;
          this.dragState = {
            kind: 'wire',
            fromId: node.id,
            fromPort: out.id,
            dataType: out.dataType,
            startWorld
          };
          const temp = document.createElementNS('http://www.w3.org/2000/svg', 'path');
          temp.setAttribute('class', 'blk-edge-temp');
          temp.setAttribute('stroke', PORT_COLORS[out.dataType] || '#2563eb');
          temp.setAttribute('d', this._bezierPath(startWorld.x, startWorld.y, startWorld.x, startWorld.y));
          this.svgEl.appendChild(temp);
          this._highlightPortsForWire(node.id, out.id);
        });

        item.appendChild(lbl);
        item.appendChild(dot);
        rightCol.appendChild(item);
      }

      row.appendChild(leftCol);
      row.appendChild(rightCol);
      body.appendChild(row);
    }

    // bool.unite 动态加槽按钮
    if (def.dynamicTools) {
      const addSlotBtn = document.createElement('button');
      addSlotBtn.className = 'blk-btn blk-btn-xs';
      addSlotBtn.textContent = '+ 添加合并输入';
      addSlotBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const next = Math.min(8, (Number(node.props?.toolCount) || 1) + 1);
        this.store.updateNodeProps(node.id, { toolCount: next });
      });
      body.appendChild(addSlotBtn);
    }

    // 内联关键参数（卡片最多保留 3 个，其余在属性面板编辑）
    const inlineParams = (def.params || []).filter(p => {
      if (!p.inline) return false;
      if (p.showWhen && !Object.entries(p.showWhen).every(([k, v]) => node.props?.[k] === v)) return false;
      return true;
    }).slice(0, 3);

    if (inlineParams.length > 0) {
      const wrap = document.createElement('div');
      wrap.className = 'blk-node-inline-params';
      const env = this.store.validation.env || {};

      for (const p of inlineParams) {
        const prow = document.createElement('div');
        prow.className = 'blk-inline-param';
        const lbl = document.createElement('label');
        lbl.textContent = p.label;
        lbl.title = p.label;
        prow.appendChild(lbl);

        if (p.kind === 'select') {
          const sel = document.createElement('select');
          for (const opt of p.options || []) {
            const o = document.createElement('option');
            o.value = opt.value;
            o.textContent = opt.label;
            if (String(node.props?.[p.key]) === String(opt.value)) o.selected = true;
            sel.appendChild(o);
          }
          sel.addEventListener('change', () => this.store.updateNodeProps(node.id, { [p.key]: sel.value }));
          prow.appendChild(sel);
          prow.appendChild(document.createElement('span'));
        } else {
          const inp = document.createElement('input');
          inp.type = 'text';
          inp.value = String(node.props?.[p.key] ?? p.default ?? '');
          inp.addEventListener('change', () => this.store.updateNodeProps(node.id, { [p.key]: inp.value }));
          prow.appendChild(inp);

          const ev = document.createElement('span');
          ev.className = 'blk-inline-eval';
          if (!p.kind) {
            const res = evalExpr(inp.value, env);
            if (res.ok) ev.textContent = `=${Number(res.value.toFixed(2))}`;
            else { ev.textContent = 'ERR'; ev.style.color = '#dc2626'; }
          }
          prow.appendChild(ev);
        }
        wrap.appendChild(prow);
      }
      body.appendChild(wrap);
    }

    card.appendChild(body);
    return card;
  }

  renderEdges() {
    if (!this.svgEl) return;
    // 保留临时拖拽线
    const temp = this.svgEl.querySelector('.blk-edge-temp');
    this.svgEl.innerHTML = '';
    if (temp) this.svgEl.appendChild(temp);

    for (const e of this.store.doc.edges || []) {
      const p1 = this._getPortWorldPos(e.from, e.fromPort, 'out');
      const p2 = this._getPortWorldPos(e.to, e.toPort, 'in');
      if (!p1 || !p2) continue;

      const fromNode = this.store.doc.nodes.find(n => n.id === e.from);
      const outPort = fromNode ? getNodeOutputs(fromNode).find(p => p.id === e.fromPort) : null;
      const color = PORT_COLORS[outPort?.dataType] || '#2563eb';
      const d = this._bezierPath(p1.x, p1.y, p2.x, p2.y);

      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('class', `blk-edge-path${this.store.selectedEdgeId === e.id ? ' selected' : ''}`);
      path.setAttribute('stroke', color);
      path.setAttribute('d', d);

      const hit = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      hit.setAttribute('class', 'blk-edge-hit');
      hit.setAttribute('d', d);
      hit.dataset.edgeId = e.id;
      hit.dataset.testid = 'blk-edge-hit';
      hit.addEventListener('click', (ev) => {
        ev.stopPropagation();
        this.store.selectEdge(e.id);
      });
      hit.addEventListener('dblclick', (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        this.store.deleteEdge(e.id);
      });

      this.svgEl.appendChild(path);
      this.svgEl.appendChild(hit);
    }
  }
}

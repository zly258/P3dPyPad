// -*- coding: utf-8 -*-
/**
 * 左侧 4 标签紧凑抽屉面板：积木库 | Python | 属性 | 诊断(N)
 */

import { NODE_GROUPS, ALL_NODES, getNodeDef, getGroupColor, getGroupInfo, getNodeInfo, searchNodes, findCanvasNodesByType, resolveProfileLocateAction } from './registry.js';
import { evalExpr, FUNCTION_DOCS } from './expr.js';
import { COMMON_ACI_SWATCHES, aciToHex, isValidAci, getAciLabel, isColorableNodeDef } from './aci_color.js';
import { emitNodeSnippet, generatePython } from './codegen.js';
import { isGeometryPreviewableNode } from './solo.js';
import { t } from '../i18n.js';

const PALETTE_GROUPS_STORAGE_KEY = 'p3d_blk_palette_groups';

export class BlockSidePanel {
  constructor(rootEl, store, callbacks = {}) {
    this.rootEl = rootEl;
    this.store = store;
    this.callbacks = callbacks; // { onInsertNode, onFocusNode, onSoloNode, onExitSolo, onPushCode, onLog, highlightPython }

    this.activeTab = 'palette'; // 'palette' | 'python' | 'inspector' | 'diagnostics'
    this.searchQuery = '';
    this.openGroups = this._loadOpenGroups();
    this.soloTargetId = null;
    this.infoCardCollapsed = false;
    this._expandedParams = new Set(); // 记录已展开详情的顶层参数键，重绘后保持状态
    this._blockedDeleteParam = null;  // 记录因被引用而被阻止删除的参数提示信息 { name, refs }
    this._profileSearchQuery = '';
    this._profileSearchResults = [];
    this._profileActiveIdx = 0;
    this._profileComposing = false;
    this._profileLocateState = null; // { nodeType, nodeId, index, total }

    this.tabBtns = {
      palette: rootEl.querySelector('#blk-tab-palette'),
      python: rootEl.querySelector('#blk-tab-python'),
      inspector: rootEl.querySelector('#blk-tab-inspector'),
      diagnostics: rootEl.querySelector('#blk-tab-diagnostics')
    };
    this.tabPanes = {
      palette: rootEl.querySelector('#blk-pane-palette'),
      python: rootEl.querySelector('#blk-pane-python'),
      inspector: rootEl.querySelector('#blk-pane-inspector'),
      diagnostics: rootEl.querySelector('#blk-pane-diagnostics')
    };

    // Python 浏览控件（实时反映当前积木图生成代码）
    this.pySourceBadge = rootEl.querySelector('#blk-py-source-badge');
    this.btnPyCopy = rootEl.querySelector('#blk-py-copy');
    this.btnPyEdit = rootEl.querySelector('#blk-py-edit');
    this.pyCodeEl = rootEl.querySelector('#blk-py-code');

    // 积木库 / 属性 / 诊断控件
    this.diagBadge = rootEl.querySelector('#blk-diag-badge');
    this.searchInput = rootEl.querySelector('#blk-palette-search-input');
    this.paletteList = rootEl.querySelector('#blk-palette-list');
    this.profileSearchInput = rootEl.querySelector('#blk-profile-search');
    this.profileSearchClear = rootEl.querySelector('#blk-profile-search-clear');
    this.profileLocateBar = rootEl.querySelector('#blk-profile-locate-bar');
    this.profileResultsEl = rootEl.querySelector('#blk-profile-results');
    this.inspectorBody = rootEl.querySelector('#blk-inspector-scroll');
    this.diagList = rootEl.querySelector('#blk-diag-list');

    this._bindEvents();
    this.switchTab(this.activeTab);
    this.renderAll();
  }

  _bindEvents() {
    for (const [key, btn] of Object.entries(this.tabBtns)) {
      if (!btn) continue;
      btn.addEventListener('click', () => this.switchTab(key));
    }

    if (this.searchInput) {
      this.searchInput.addEventListener('input', () => {
        this.searchQuery = this.searchInput.value;
        this.renderPalette();
      });
    }

    // Python 浏览工具栏
    this.btnPyCopy?.addEventListener('click', async () => {
      const text = this._getCurrentViewerPython().code;
      try {
        await navigator.clipboard.writeText(text);
        const orig = this.btnPyCopy.textContent;
        this.btnPyCopy.textContent = '已复制 ✓';
        setTimeout(() => { this.btnPyCopy.textContent = orig; }, 1200);
      } catch { /* ignore */ }
    });
    this.btnPyEdit?.addEventListener('click', () => {
      const { code, label, fromBlock } = this._getCurrentViewerPython();
      this.callbacks.onPushCode?.(code, label, fromBlock);
    });

    this._bindProfileSearchEvents();
  }

  switchTab(tab) {
    const target = this.tabBtns[tab] ? tab : 'palette';
    this.activeTab = target;
    for (const [key, btn] of Object.entries(this.tabBtns)) {
      btn?.classList.toggle('active', key === target);
    }
    for (const [key, pane] of Object.entries(this.tabPanes)) {
      pane?.classList.toggle('hidden', key !== target);
    }
    if (target !== 'inspector') {
      this.closeProfileSearch();
    }
    if (target === 'python') {
      this.renderPythonViewer();
    }
  }

  renderAll() {
    this.renderPythonViewer();
    this.renderPalette();
    this.renderInspector();
    this.renderDiagnostics();
  }

  _getCurrentViewerPython() {
    const gen = generatePython(this.store.doc, { allowErrors: true });
    return {
      code: gen.code || '',
      label: this.store.doc.meta?.funcName || 'BLOCK_PART',
      fromBlock: true
    };
  }

  renderPythonViewer() {
    if (!this.pyCodeEl) return;
    const { code, label } = this._getCurrentViewerPython();

    if (this.pySourceBadge) {
      this.pySourceBadge.textContent = `积木: ${label}`;
      this.pySourceBadge.title = this.pySourceBadge.textContent;
    }

    const lines = code.split('\n');
    const hl = typeof this.callbacks.highlightPython === 'function' ? this.callbacks.highlightPython : null;
    const frag = document.createDocumentFragment();
    lines.forEach((line, idx) => {
      const row = document.createElement('div');
      row.className = 'blk-py-line';
      const ln = document.createElement('span');
      ln.className = 'blk-py-ln';
      ln.textContent = String(idx + 1);
      const txt = document.createElement('span');
      txt.className = 'blk-py-text';
      if (hl) txt.innerHTML = hl(line) || ' ';
      else txt.textContent = line || ' ';
      row.appendChild(ln);
      row.appendChild(txt);
      frag.appendChild(row);
    });
    this.pyCodeEl.innerHTML = '';
    this.pyCodeEl.appendChild(frag);
  }

  _loadOpenGroups() {
    try {
      const raw = localStorage.getItem(PALETTE_GROUPS_STORAGE_KEY);
      if (raw) {
        const arr = JSON.parse(raw);
        if (Array.isArray(arr)) return new Set(arr);
      }
    } catch {
      // ignore storage error
    }
    return new Set(NODE_GROUPS.filter(g => g.defaultOpen).map(g => g.id));
  }

  _saveOpenGroups() {
    try {
      localStorage.setItem(PALETTE_GROUPS_STORAGE_KEY, JSON.stringify(Array.from(this.openGroups)));
    } catch {
      // ignore storage error
    }
  }

  setSoloTarget(nodeId) {
    this.soloTargetId = nodeId || null;
    this.renderInspector();
  }

  renderPalette() {
    if (!this.paletteList) return;
    this.paletteList.innerHTML = '';

    const q = this.searchQuery.trim();
    const matched = q ? searchNodes(q) : ALL_NODES;

    if (!q && this.store.recentTypes.length > 0) {
      const recentDefs = this.store.recentTypes.map(t => getNodeDef(t)).filter(Boolean);
      if (recentDefs.length > 0) {
        this.paletteList.appendChild(this._buildGroupEl('__recent', '★ 最近使用', recentDefs, true));
      }
    }

    for (const grp of NODE_GROUPS) {
      const items = matched.filter(d => d.group === grp.id);
      if (items.length === 0) continue;
      const isOpen = q.length > 0 || this.openGroups.has(grp.id);
      this.paletteList.appendChild(this._buildGroupEl(grp.id, grp.label, items, isOpen, q.length > 0));
    }
  }

  _buildGroupEl(groupId, title, defs, isOpen, isSearching = false) {
    const wrap = document.createElement('div');
    wrap.className = 'blk-palette-group';
    wrap.dataset.groupId = groupId;

    const head = document.createElement('button');
    head.type = 'button';
    head.className = `blk-group-head blk-palette-group-head${isOpen ? ' is-open' : ''}`;
    head.dataset.testid = 'blk-palette-group-head';
    head.dataset.groupId = groupId;
    head.setAttribute('aria-expanded', isOpen ? 'true' : 'false');

    const leftSpan = document.createElement('span');
    leftSpan.className = 'blk-group-head-left';
    const arrowSpan = document.createElement('span');
    arrowSpan.className = 'blk-group-arrow';
    arrowSpan.textContent = isOpen ? '▾' : '▸';
    const titleSpan = document.createElement('span');
    titleSpan.className = 'blk-group-title';
    titleSpan.textContent = title;
    leftSpan.appendChild(arrowSpan);
    leftSpan.appendChild(titleSpan);

    const countSpan = document.createElement('span');
    countSpan.className = 'blk-group-count';
    countSpan.textContent = String(defs.length);

    head.appendChild(leftSpan);
    head.appendChild(countSpan);

    const body = document.createElement('div');
    body.className = `blk-group-body blk-palette-group-body${isOpen ? ' open' : ''}`;

    head.addEventListener('click', () => {
      const nowOpen = body.classList.toggle('open');
      head.classList.toggle('is-open', nowOpen);
      head.setAttribute('aria-expanded', nowOpen ? 'true' : 'false');
      arrowSpan.textContent = nowOpen ? '▾' : '▸';
      if (groupId !== '__recent' && !isSearching) {
        if (nowOpen) this.openGroups.add(groupId);
        else this.openGroups.delete(groupId);
        this._saveOpenGroups();
      }
    });

    for (const def of defs) {
      const item = document.createElement('div');
      item.className = 'blk-palette-item';
      item.draggable = true;
      item.dataset.testid = 'blk-palette-item';
      item.dataset.nodeType = def.type;
      item.style.borderLeftColor = getGroupColor(def.group);
      item.title = `${def.summary}\n基准: ${def.basePoint} | 轴向: ${def.axis}\n(拖拽到画布或双击直接添加)`;

      const main = document.createElement('div');
      main.className = 'blk-palette-main';

      const tRow = document.createElement('div');
      tRow.className = 'blk-palette-title';
      tRow.textContent = def.title;
      const api = document.createElement('span');
      api.className = 'blk-palette-api';
      api.textContent = def.apiName;
      tRow.appendChild(api);

      const sub = document.createElement('div');
      sub.className = `blk-palette-sub${def.axisWarn ? ' warn' : ''}`;
      sub.textContent = `${def.basePoint} · ${def.axis}`;

      main.appendChild(tRow);
      main.appendChild(sub);
      item.appendChild(main);

      item.addEventListener('dragstart', (e) => {
        e.dataTransfer?.setData('application/x-p3d-block', def.type);
        e.dataTransfer.effectAllowed = 'copy';
      });
      item.addEventListener('dblclick', () => {
        if (this.callbacks.onInsertNode) this.callbacks.onInsertNode(def.type);
      });

      body.appendChild(item);
    }

    wrap.appendChild(head);
    wrap.appendChild(body);
    return wrap;
  }

  renderInspector() {
    if (!this.inspectorBody) return;
    this.inspectorBody.innerHTML = '';

    const selectedIds = Array.from(this.store.selectedNodeIds);
    const selectedNode = selectedIds.length === 1
      ? this.store.doc.nodes.find(n => n.id === selectedIds[0])
      : null;

    if (selectedNode) {
      this.inspectorBody.appendChild(this._buildNodeInfoSection(selectedNode));
      this.inspectorBody.appendChild(this._buildNodeSection(selectedNode));
    } else {
      this.inspectorBody.appendChild(this._buildNodeInfoSection(null));
    }
    this.inspectorBody.appendChild(this._buildParamsSection(!selectedNode));
    this.inspectorBody.appendChild(this._buildMetaSection(false));
    this._refreshProfileLocateBar();
  }

  _buildNodeSection(node) {
    const def = getNodeDef(node.type);
    const sec = document.createElement('div');
    sec.className = 'blk-section';

    const head = document.createElement('div');
    head.className = 'blk-section-head';
    head.textContent = `节点属性：${def.title} (${def.apiName})`;
    sec.appendChild(head);

    const body = document.createElement('div');
    body.className = 'blk-section-body';

    const info = document.createElement('div');
    info.className = `blk-palette-sub${def.axisWarn ? ' warn' : ''}`;
    info.textContent = `基准: ${def.basePoint} | 轴向: ${def.axis}`;
    body.appendChild(info);

    const nodeActions = document.createElement('div');
    nodeActions.className = 'blk-node-action-row';
    const canSolo = isGeometryPreviewableNode(node);
    const isSoloActive = this.soloTargetId === node.id;
    const soloBtn = document.createElement('button');
    soloBtn.type = 'button';
    soloBtn.className = `blk-btn blk-btn-xs${isSoloActive ? ' blk-btn-primary' : ''}`;
    soloBtn.dataset.testid = 'blk-btn-solo';
    soloBtn.disabled = !canSolo;
    soloBtn.textContent = isSoloActive ? t('blk_solo_exit') : t('blk_solo_btn');
    soloBtn.title = canSolo
      ? (isSoloActive ? '退出单节点预览，恢复完整构件' : '仅在 3D 视口预览此节点及其上游依赖')
      : '此节点无独立 3D 几何外形（端口/标注/变量/二维截面）';
    soloBtn.addEventListener('click', () => {
      if (isSoloActive) this.callbacks.onExitSolo?.();
      else this.callbacks.onSoloNode?.(node.id);
    });
    nodeActions.appendChild(soloBtn);

    const delNodeBtn = document.createElement('button');
    delNodeBtn.type = 'button';
    delNodeBtn.className = 'blk-btn blk-btn-xs blk-btn-danger';
    delNodeBtn.dataset.testid = 'blk-node-del';
    delNodeBtn.textContent = '删除节点';
    delNodeBtn.title = '删除当前选中节点 (Delete)';
    delNodeBtn.addEventListener('click', () => this.store.deleteSelection());
    nodeActions.appendChild(delNodeBtn);
    body.appendChild(nodeActions);

    if (def.varPrefix) {
      const row = document.createElement('div');
      row.className = 'blk-field-row';
      row.innerHTML = `<div class="blk-field-label"><span>Python 变量名 (可选)</span></div>`;
      const inp = document.createElement('input');
      inp.className = 'blk-input blk-input-mono';
      inp.placeholder = `自动 (${def.varPrefix}_1)`;
      inp.value = node.varName || '';
      inp.addEventListener('change', () => this.store.updateNodeField(node.id, 'varName', inp.value.trim()));
      row.appendChild(inp);
      body.appendChild(row);
    }

    const env = this.store.validation.env || {};
    const paramNames = (this.store.doc.parameters || []).map(p => p.name).filter(Boolean);

    for (const p of def.params || []) {
      if (p.kind === 'hidden') continue;
      if (p.showWhen && !Object.entries(p.showWhen).every(([k, v]) => node.props?.[k] === v)) continue;

      const row = document.createElement('div');
      row.className = 'blk-field-row';

      const lbl = document.createElement('div');
      lbl.className = 'blk-field-label';
      const titleSpan = document.createElement('span');
      titleSpan.textContent = p.label;
      lbl.appendChild(titleSpan);

      const valStr = String(node.props?.[p.key] ?? p.default ?? '');
      let evalRes = null;
      if (!p.kind) {
        evalRes = evalExpr(valStr, env);
        const tag = document.createElement('span');
        tag.className = `blk-eval-tag${evalRes.ok ? '' : ' err'}`;
        tag.textContent = evalRes.ok ? `= ${Number(evalRes.value.toFixed(3))}` : '求值失败';
        lbl.appendChild(tag);
      }
      row.appendChild(lbl);

      if (p.kind === 'select') {
        const sel = document.createElement('select');
        sel.className = 'blk-select';
        for (const opt of p.options || []) {
          const o = document.createElement('option');
          o.value = opt.value;
          o.textContent = opt.label;
          if (valStr === String(opt.value)) o.selected = true;
          sel.appendChild(o);
        }
        sel.addEventListener('change', () => this.store.updateNodeProps(node.id, { [p.key]: sel.value }));
        row.appendChild(sel);
      } else if (p.kind === 'param_ref') {
        const sel = document.createElement('select');
        sel.className = 'blk-select blk-input-mono';
        for (const pn of paramNames) {
          const o = document.createElement('option');
          o.value = pn;
          o.textContent = pn;
          if (valStr === pn) o.selected = true;
          sel.appendChild(o);
        }
        sel.addEventListener('change', () => this.store.updateNodeProps(node.id, { [p.key]: sel.value }));
        row.appendChild(sel);
      } else {
        const exprWrap = document.createElement('div');
        exprWrap.className = 'blk-expr-wrap';
        const inp = document.createElement('input');
        inp.className = `blk-input blk-input-mono${evalRes && !evalRes.ok ? ' is-error' : ''}`;
        inp.value = valStr;
        inp.title = valStr;
        inp.addEventListener('change', () => this.store.updateNodeProps(node.id, { [p.key]: inp.value }));
        exprWrap.appendChild(inp);

        if (!p.kind) {
          const fxBtn = document.createElement('button');
          fxBtn.type = 'button';
          fxBtn.className = 'blk-fx-btn';
          fxBtn.title = '插入参数 / 变量 / Plant 3D 函数';
          fxBtn.textContent = 'fx▾';
          exprWrap.appendChild(fxBtn);
          this._attachExprAutocomplete(exprWrap, inp, fxBtn, (nextVal) => {
            this.store.updateNodeProps(node.id, { [p.key]: nextVal });
          });
        }
        row.appendChild(exprWrap);
        if (evalRes && !evalRes.ok) {
          const errLine = document.createElement('div');
          errLine.className = 'blk-field-err';
          errLine.textContent = evalRes.error;
          row.appendChild(errLine);
        }
      }
      body.appendChild(row);
    }

    if (isColorableNodeDef(def)) {
      body.appendChild(this._buildColorPickerRow(node));
    }

    if (node.type === 'prim.pyramid') {
      const calcBtn = document.createElement('button');
      calcBtn.className = 'blk-btn blk-btn-xs';
      calcBtn.textContent = '按顶底尺寸计算平顶 HT (公式: H*D1/(D1-D2))';
      calcBtn.addEventListener('click', () => {
        const d2 = window.prompt('输入上顶边长 D2（须小于底边 L，留空取消）：', '50');
        if (!d2) return;
        const expr = `(${node.props.H}) * (${node.props.L}) / ((${node.props.L}) - (${d2}))`;
        this.store.updateNodeProps(node.id, { HT: expr });
      });
      body.appendChild(calcBtn);
    }


    const pre = document.createElement('pre');
    pre.className = 'blk-snippet';
    pre.textContent = emitNodeSnippet(node);
    body.appendChild(pre);

    sec.appendChild(body);
    return sec;
  }

  _buildParamsSection(defaultOpen) {
    const sec = document.createElement('div');
    sec.className = `blk-section${defaultOpen ? '' : ' collapsed'}`;

    const head = document.createElement('div');
    head.className = 'blk-section-head';
    const params = this.store.doc.parameters || [];
    head.innerHTML = `<span>顶层参数表 @param (${params.length})</span><span>▾</span>`;
    head.addEventListener('click', () => sec.classList.toggle('collapsed'));
    sec.appendChild(head);

    const body = document.createElement('div');
    body.className = 'blk-section-body blk-param-list';

    params.forEach((p, idx) => {
      const paramKey = p.name || `#${idx}`;
      const refs = this.store.findParameterReferences(p.name);
      const isBlocked = this._blockedDeleteParam?.name === p.name && refs.length > 0;
      const isExpanded = this._expandedParams.has(paramKey) || isBlocked;

      const card = document.createElement('div');
      card.className = `blk-param-card${isExpanded ? ' expanded' : ''}${isBlocked ? ' delete-blocked' : ''}`;

      const row1 = document.createElement('div');
      row1.className = 'blk-param-row';
      const metaSummary = [
        p.group || 'MainDimensions',
        p.tooltipShort || '',
        p.tooltipLong || '',
        p.ask4Dist ? 'Ask4Dist' : '',
        refs.length > 0 ? `引用 ${refs.length} 处` : ''
      ].filter(Boolean).join(' · ');
      row1.title = metaSummary;

      const toggleBtn = document.createElement('button');
      toggleBtn.type = 'button';
      toggleBtn.className = `blk-btn blk-btn-xs blk-param-toggle${isExpanded ? ' active' : ''}${p.ask4Dist ? ' has-ask' : ''}`;
      toggleBtn.dataset.testid = 'blk-param-toggle';
      toggleBtn.setAttribute('aria-expanded', String(isExpanded));
      toggleBtn.textContent = isExpanded ? '▾' : '▸';
      toggleBtn.title = isExpanded
        ? '收起参数详情（分组、说明、Ask4Dist、引用位置）'
        : `展开参数详情${metaSummary ? `：${metaSummary}` : ''}`;

      const nameInp = document.createElement('input');
      nameInp.className = 'blk-input blk-input-mono blk-param-name';
      nameInp.value = p.name;
      nameInp.placeholder = '参数名';
      nameInp.title = p.tooltipShort ? `${p.name} — ${p.tooltipShort}` : `参数名: ${p.name}`;
      nameInp.addEventListener('change', () => {
        const res = this.store.renameParameter(idx, nameInp.value);
        if (!res.ok) {
          nameInp.value = p.name;
          this.callbacks.onLog?.(res.reason || '参数改名失败', 'error');
          return;
        }
        if (res.renamed) {
          if (this._expandedParams.has(paramKey)) {
            this._expandedParams.delete(paramKey);
            this._expandedParams.add(res.newName);
          }
          if (this._blockedDeleteParam?.name === res.oldName) {
            this._blockedDeleteParam = null;
          }
          if (res.updatedCount > 0) {
            this.callbacks.onLog?.(`参数已改名: ${res.oldName} → ${res.newName}（已同步更新 ${res.updatedCount} 处引用）`, 'success');
          }
        }
      });

      const typeSel = document.createElement('select');
      typeSel.className = 'blk-select blk-param-type';
      typeSel.title = '参数类型';
      for (const typ of ['LENGTH', 'ANGLE', 'INT', 'STRING']) {
        const o = document.createElement('option');
        o.value = typ;
        o.textContent = typ;
        if (p.type === typ) o.selected = true;
        typeSel.appendChild(o);
      }
      typeSel.addEventListener('change', () => {
        const next = params.map((x, i) => i === idx ? { ...x, type: typeSel.value } : x);
        this.store.setParameters(next);
      });

      const defInp = document.createElement('input');
      defInp.className = 'blk-input blk-input-mono blk-param-def';
      defInp.value = String(p.default ?? '');
      defInp.placeholder = '默认值';
      defInp.title = `默认值: ${p.default ?? ''}`;
      defInp.addEventListener('change', () => {
        const val = p.type === 'STRING' ? defInp.value : Number(defInp.value);
        const next = params.map((x, i) => i === idx ? { ...x, default: val } : x);
        this.store.setParameters(next);
      });

      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'blk-btn blk-btn-xs blk-btn-danger blk-param-del';
      delBtn.dataset.testid = 'blk-param-del';
      delBtn.textContent = '×';
      delBtn.title = refs.length > 0 ? `被 ${refs.length} 处引用，点击查看位置（禁止直接删除）` : '删除此参数';
      delBtn.addEventListener('click', () => {
        const res = this.store.deleteParameter(idx);
        if (!res.ok && res.blocked) {
          this._expandedParams.add(paramKey);
          this._blockedDeleteParam = { name: p.name, refs: res.refs };
          this.callbacks.onLog?.(`参数 "${p.name}" 仍被 ${res.refs.length} 处引用，已阻止删除，请先清理引用`, 'warning');
          this.renderInspector();
          return;
        }
        this._expandedParams.delete(paramKey);
        if (this._blockedDeleteParam?.name === p.name) {
          this._blockedDeleteParam = null;
        }
      });

      // 折叠按钮放在最左侧，与最右侧删除按钮物理隔离，避免误点删除
      row1.appendChild(toggleBtn);
      row1.appendChild(nameInp);
      row1.appendChild(typeSel);
      row1.appendChild(defInp);
      row1.appendChild(delBtn);

      const details = document.createElement('div');
      details.className = 'blk-param-details';
      details.hidden = !isExpanded;

      const row2 = document.createElement('div');
      row2.className = 'blk-param-meta-row';

      const grpInp = document.createElement('input');
      grpInp.className = 'blk-input blk-input-xs';
      grpInp.value = p.group || 'MainDimensions';
      grpInp.placeholder = 'Group 分组';
      grpInp.title = `Group: ${p.group || 'MainDimensions'}`;
      grpInp.addEventListener('change', () => {
        const next = params.map((x, i) => i === idx ? { ...x, group: grpInp.value.trim() || 'MainDimensions' } : x);
        this.store.setParameters(next);
      });

      const shortInp = document.createElement('input');
      shortInp.className = 'blk-input blk-input-xs';
      shortInp.value = p.tooltipShort || '';
      shortInp.placeholder = 'TooltipShort 短说明';
      shortInp.title = `TooltipShort: ${p.tooltipShort || ''}`;
      shortInp.addEventListener('change', () => {
        const next = params.map((x, i) => i === idx ? { ...x, tooltipShort: shortInp.value } : x);
        this.store.setParameters(next);
      });

      row2.appendChild(grpInp);
      row2.appendChild(shortInp);

      const longInp = document.createElement('input');
      longInp.className = 'blk-input blk-input-xs blk-param-long';
      longInp.value = p.tooltipLong || '';
      longInp.placeholder = 'TooltipLong 完整说明';
      longInp.title = `TooltipLong: ${p.tooltipLong || ''}`;
      longInp.addEventListener('change', () => {
        const next = params.map((x, i) => i === idx ? { ...x, tooltipLong: longInp.value } : x);
        this.store.setParameters(next);
      });

      const askRow = document.createElement('div');
      askRow.className = 'blk-param-ask-row';
      const askLabel = document.createElement('label');
      askLabel.className = 'blk-param-ask';
      askLabel.title = t('blk_ask4dist_tip');
      const askChk = document.createElement('input');
      askChk.type = 'checkbox';
      askChk.dataset.testid = 'blk-param-ask4dist';
      askChk.checked = Boolean(p.ask4Dist);
      askChk.addEventListener('change', () => {
        const next = params.map((x, i) => i === idx ? { ...x, ask4Dist: askChk.checked } : x);
        this.store.setParameters(next);
      });
      const askTxt = document.createElement('span');
      askTxt.textContent = t('blk_ask4dist_label');
      askLabel.appendChild(askChk);
      askLabel.appendChild(askTxt);
      askRow.appendChild(askLabel);

      // 引用位置栏（点击任意引用胶囊即可定位并高亮画布对应节点）
      const refsBox = document.createElement('div');
      refsBox.className = `blk-param-refs${isBlocked ? ' blocked' : ''}`;
      const refsHead = document.createElement('div');
      refsHead.className = 'blk-param-refs-head';
      refsHead.textContent = isBlocked
        ? `已被 ${refs.length} 处引用，无法删除（点击定位）：`
        : (refs.length > 0 ? `引用位置 (${refs.length})：` : '当前未被节点引用');
      refsBox.appendChild(refsHead);

      if (refs.length > 0) {
        const refsList = document.createElement('div');
        refsList.className = 'blk-param-refs-list';
        for (const r of refs) {
          const pill = document.createElement('button');
          pill.type = 'button';
          pill.className = 'blk-param-ref-pill';
          pill.dataset.testid = 'blk-param-ref-pill';
          pill.textContent = `${r.nodeLabel}.${r.propKey}`;
          pill.title = `${r.nodeType} #${r.nodeId}\n${r.propKey} = ${r.value}\n点击在画布定位此节点`;
          pill.addEventListener('click', () => {
            this.callbacks.onFocusNode?.(r.nodeId);
          });
          refsList.appendChild(pill);
        }
        refsBox.appendChild(refsList);
      }

      toggleBtn.addEventListener('click', () => {
        const nextOpen = details.hidden;
        if (nextOpen) {
          this._expandedParams.add(paramKey);
        } else {
          this._expandedParams.delete(paramKey);
          if (this._blockedDeleteParam?.name === p.name) {
            this._blockedDeleteParam = null;
            card.classList.remove('delete-blocked');
            refsBox.classList.remove('blocked');
          }
        }
        card.classList.toggle('expanded', nextOpen);
        details.hidden = !nextOpen;
        toggleBtn.classList.toggle('active', nextOpen);
        toggleBtn.setAttribute('aria-expanded', String(nextOpen));
        toggleBtn.textContent = nextOpen ? '▾' : '▸';
      });

      details.appendChild(row2);
      details.appendChild(longInp);
      details.appendChild(askRow);
      details.appendChild(refsBox);

      card.appendChild(row1);
      card.appendChild(details);
      body.appendChild(card);
    });

    const addBtn = document.createElement('button');
    addBtn.className = 'blk-btn blk-btn-xs';
    addBtn.textContent = '+ 新增顶层参数';
    addBtn.addEventListener('click', () => {
      const idx = params.length + 1;
      const newName = `P${idx}`;
      this._expandedParams.add(newName);
      this.store.setParameters([
        ...params,
        { name: newName, type: 'LENGTH', default: 100.0, group: 'MainDimensions', tooltipShort: `参数 ${idx}`, tooltipLong: `Parameter ${idx}`, ask4Dist: false }
      ]);
    });
    body.appendChild(addBtn);

    sec.appendChild(body);
    return sec;
  }

  _buildMetaSection(defaultOpen) {
    const sec = document.createElement('div');
    sec.className = `blk-section${defaultOpen ? '' : ' collapsed'}`;

    const head = document.createElement('div');
    head.className = 'blk-section-head';
    head.innerHTML = '<span>脚本元信息 @activate</span><span>▾</span>';
    head.addEventListener('click', () => sec.classList.toggle('collapsed'));
    sec.appendChild(head);

    const body = document.createElement('div');
    body.className = 'blk-section-body';
    const meta = this.store.doc.meta || {};

    const fields = [
      { key: 'funcName', label: '函数/构件名', mono: true },
      { key: 'group', label: '分组 Group' },
      { key: 'tooltipShort', label: '短描述 TooltipShort' },
      { key: 'firstPortEndtypes', label: '首端类型 FirstPortEndtypes', mono: true },
      { key: 'lengthUnit', label: '单位 LengthUnit', mono: true }
    ];
    for (const f of fields) {
      const row = document.createElement('div');
      row.className = 'blk-field-row';
      row.innerHTML = `<div class="blk-field-label"><span>${f.label}</span></div>`;
      const inp = document.createElement('input');
      inp.className = `blk-input${f.mono ? ' blk-input-mono' : ''}`;
      inp.value = String(meta[f.key] ?? '');
      inp.addEventListener('change', () => this.store.updateMeta({ [f.key]: inp.value.trim() }));
      row.appendChild(inp);
      body.appendChild(row);
    }

    sec.appendChild(body);
    return sec;
  }

  renderDiagnostics() {
    const diags = this.store.validation.diagnostics || [];
    const errCount = this.store.validation.errors.length;
    const warnCount = this.store.validation.warnings.length;

    if (this.diagBadge) {
      this.diagBadge.textContent = String(diags.length);
      this.diagBadge.className = `blk-badge-count${errCount > 0 ? ' has-err' : (warnCount > 0 ? ' has-warn' : '')}`;
    }

    if (!this.diagList) return;
    this.diagList.innerHTML = '';

    if (diags.length === 0) {
      const ok = document.createElement('div');
      ok.className = 'blk-palette-sub';
      ok.style.padding = '16px';
      ok.style.textAlign = 'center';
      ok.textContent = '✓ 校验通过，无错误或警告';
      this.diagList.appendChild(ok);
      return;
    }

    for (const d of diags) {
      const item = document.createElement('div');
      item.className = `blk-diag-item ${d.severity}`;
      const msg = document.createElement('div');
      msg.className = 'blk-diag-msg';
      msg.textContent = `[${d.severity === 'error' ? '错误' : '警告'}] ${d.message}`;
      item.appendChild(msg);

      if (d.fix && d.nodeId) {
        const fixBtn = document.createElement('button');
        fixBtn.className = 'blk-btn blk-btn-xs blk-btn-primary';
        fixBtn.style.alignSelf = 'flex-start';
        fixBtn.textContent = d.fix.label || '一键修复';
        fixBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          this.store.updateNodeProps(d.nodeId, d.fix.patch);
        });
        item.appendChild(fixBtn);
      }

      if (d.nodeId) {
        item.addEventListener('click', () => {
          if (this.callbacks.onFocusNode) this.callbacks.onFocusNode(d.nodeId);
          this.switchTab('inspector');
        });
      }

      this.diagList.appendChild(item);
    }
  }

  _buildColorPickerRow(node) {
    const wrap = document.createElement('div');
    wrap.className = 'blk-field-row blk-color-picker';
    wrap.dataset.testid = 'blk-color-picker';

    const curColor = node.props?.color;
    const valid = isValidAci(curColor);

    const lbl = document.createElement('div');
    lbl.className = 'blk-field-label';
    const titleSpan = document.createElement('span');
    titleSpan.textContent = '实体颜色 (ACI 1~255)';
    const previewTag = document.createElement('span');
    previewTag.className = 'blk-color-preview-tag';
    if (valid) {
      const dot = document.createElement('span');
      dot.className = 'blk-color-dot';
      dot.style.background = aciToHex(curColor);
      previewTag.appendChild(dot);
      previewTag.appendChild(document.createTextNode(getAciLabel(curColor)));
    } else {
      previewTag.textContent = '默认（不生成 setColor）';
    }
    lbl.appendChild(titleSpan);
    lbl.appendChild(previewTag);
    wrap.appendChild(lbl);

    const palette = document.createElement('div');
    palette.className = 'blk-color-swatches';

    const defBtn = document.createElement('button');
    defBtn.type = 'button';
    defBtn.className = `blk-color-default-btn${!valid ? ' active' : ''}`;
    defBtn.textContent = '默认';
    defBtn.title = '清除颜色，使用默认材质';
    defBtn.addEventListener('click', () => {
      this.store.updateNodeProps(node.id, { color: null });
    });
    palette.appendChild(defBtn);

    for (const sw of COMMON_ACI_SWATCHES) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `blk-color-swatch-btn${valid && Number(curColor) === sw.aci ? ' active' : ''}`;
      btn.style.background = sw.hex;
      btn.title = `ACI ${sw.aci} · ${sw.nameZh} (${sw.nameEn})`;
      btn.dataset.aci = String(sw.aci);
      btn.addEventListener('click', () => {
        this.store.updateNodeProps(node.id, { color: sw.aci });
      });
      palette.appendChild(btn);
    }
    wrap.appendChild(palette);

    const numRow = document.createElement('div');
    numRow.className = 'blk-color-num-row';
    const numInp = document.createElement('input');
    numInp.type = 'number';
    numInp.min = '1';
    numInp.max = '255';
    numInp.step = '1';
    numInp.className = 'blk-input blk-input-mono';
    numInp.placeholder = '自定义 ACI 整数 (1~255，留空为默认)';
    numInp.value = curColor !== null && curColor !== undefined && curColor !== '' ? String(curColor) : '';
    numInp.addEventListener('change', () => {
      const raw = numInp.value.trim();
      if (!raw) {
        this.store.updateNodeProps(node.id, { color: null });
      } else {
        const n = Number(raw);
        this.store.updateNodeProps(node.id, { color: Number.isNaN(n) ? raw : n });
      }
    });
    numRow.appendChild(numInp);
    wrap.appendChild(numRow);
    return wrap;
  }

  _getAutocompleteSuggestions() {
    const items = [];
    for (const pr of this.store.doc.parameters || []) {
      if (!pr.name) continue;
      items.push({
        kind: 'param',
        insert: pr.name,
        label: pr.name,
        meta: `${pr.type || 'LENGTH'} = ${pr.default ?? ''}${pr.tooltipShort ? ` · ${pr.tooltipShort}` : ''}`
      });
    }
    for (const n of this.store.doc.nodes || []) {
      if (n.type === 'logic.var' && n.props?.name) {
        items.push({
          kind: 'var',
          insert: n.props.name,
          label: n.props.name,
          meta: `局部变量 = ${n.props.expr || ''}`
        });
      }
    }
    items.push({ kind: 'const', insert: 'pi', label: 'pi', meta: '圆周率 3.14159...' });
    for (const fn of FUNCTION_DOCS) {
      items.push({
        kind: 'fn',
        insert: `${fn.name}()`,
        label: fn.signature,
        meta: `${fn.descZh} [${fn.unit}]`
      });
    }
    return items;
  }

  _attachExprAutocomplete(wrap, inp, fxBtn, onCommit) {
    let menuEl = null;
    let activeIdx = 0;
    let currentItems = [];

    const closeMenu = () => {
      if (menuEl && menuEl.parentNode) menuEl.parentNode.removeChild(menuEl);
      menuEl = null;
      currentItems = [];
    };

    const insertItem = (item) => {
      const start = inp.selectionStart ?? inp.value.length;
      const end = inp.selectionEnd ?? inp.value.length;
      const before = inp.value.slice(0, start);
      const after = inp.value.slice(end);
      // 替换光标前的标识符前缀
      const m = before.match(/[A-Za-z_][A-Za-z0-9_]*$/);
      const prefixLen = m ? m[0].length : 0;
      const nextVal = before.slice(0, before.length - prefixLen) + item.insert + after;
      inp.value = nextVal;
      const cursor = before.length - prefixLen + item.insert.length - (item.insert.endsWith('()') ? 1 : 0);
      inp.focus();
      try { inp.setSelectionRange(cursor, cursor); } catch { /* ignore */ }
      closeMenu();
      onCommit(nextVal);
    };

    const renderMenu = (filterText = '', forceAll = false) => {
      const all = this._getAutocompleteSuggestions();
      const q = filterText.toLowerCase();
      currentItems = forceAll || !q
        ? all.slice(0, 18)
        : all.filter(it => it.label.toLowerCase().includes(q) || it.insert.toLowerCase().includes(q)).slice(0, 14);
      if (currentItems.length === 0) {
        closeMenu();
        return;
      }
      if (!menuEl) {
        menuEl = document.createElement('div');
        menuEl.className = 'blk-ac-menu';
        wrap.appendChild(menuEl);
      }
      activeIdx = Math.min(activeIdx, currentItems.length - 1);
      menuEl.innerHTML = '';
      currentItems.forEach((it, idx) => {
        const row = document.createElement('button');
        row.type = 'button';
        row.className = `blk-ac-item${idx === activeIdx ? ' active' : ''}`;
        row.innerHTML = `<span class="blk-ac-kind kind-${it.kind}">${it.kind}</span><span class="blk-ac-label"></span><span class="blk-ac-meta"></span>`;
        row.querySelector('.blk-ac-label').textContent = it.label;
        row.querySelector('.blk-ac-meta').textContent = it.meta;
        row.addEventListener('mousedown', (e) => {
          e.preventDefault();
          insertItem(it);
        });
        menuEl.appendChild(row);
      });
    };

    inp.addEventListener('input', () => {
      const pos = inp.selectionStart ?? inp.value.length;
      const before = inp.value.slice(0, pos);
      const m = before.match(/[A-Za-z_][A-Za-z0-9_]*$/);
      if (m && m[0].length >= 1) {
        activeIdx = 0;
        renderMenu(m[0], false);
      } else {
        closeMenu();
      }
    });

    inp.addEventListener('keydown', (e) => {
      if (!menuEl || currentItems.length === 0) return;
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        activeIdx = (activeIdx + 1) % currentItems.length;
        renderMenu('', true);
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        activeIdx = (activeIdx - 1 + currentItems.length) % currentItems.length;
        renderMenu('', true);
      } else if (e.key === 'Enter' || e.key === 'Tab') {
        e.preventDefault();
        insertItem(currentItems[activeIdx]);
      } else if (e.key === 'Escape') {
        e.preventDefault();
        closeMenu();
      }
    });

    inp.addEventListener('blur', () => {
      setTimeout(closeMenu, 140);
    });

    fxBtn.addEventListener('mousedown', (e) => {
      e.preventDefault();
      if (menuEl) {
        closeMenu();
      } else {
        activeIdx = 0;
        renderMenu('', true);
        inp.focus();
      }
    });
  }

  // ================= Round 12: 属性面板快速搜索定位 + 图元信息卡 =================

  closeProfileSearch() {
    if (this.profileResultsEl) {
      this.profileResultsEl.classList.add('hidden');
      this.profileResultsEl.innerHTML = '';
    }
    this._profileSearchResults = [];
    this._profileActiveIdx = 0;
  }

  _bindProfileSearchEvents() {
    const inp = this.profileSearchInput;
    if (!inp) return;

    inp.addEventListener('compositionstart', () => {
      this._profileComposing = true;
    });
    inp.addEventListener('compositionend', () => {
      this._profileComposing = false;
      this._profileSearchQuery = inp.value;
      this._profileActiveIdx = 0;
      this._renderProfileSearchResults(true);
    });

    inp.addEventListener('input', () => {
      if (this._profileComposing) return;
      this._profileSearchQuery = inp.value;
      this._profileActiveIdx = 0;
      this._renderProfileSearchResults(true);
    });

    inp.addEventListener('focus', () => {
      if (inp.value.trim().length > 0) {
        this._renderProfileSearchResults(true);
      }
    });

    inp.addEventListener('keydown', (e) => {
      if (this._profileComposing || e.isComposing) return;
      const open = this.profileResultsEl && !this.profileResultsEl.classList.contains('hidden');
      if (e.key === 'Escape') {
        e.preventDefault();
        this.closeProfileSearch();
        inp.blur();
        return;
      }
      if (!open || this._profileSearchResults.length === 0) return;
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        this._profileActiveIdx = (this._profileActiveIdx + 1) % this._profileSearchResults.length;
        this._renderProfileSearchResults(true);
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        this._profileActiveIdx = (this._profileActiveIdx - 1 + this._profileSearchResults.length) % this._profileSearchResults.length;
        this._renderProfileSearchResults(true);
      } else if (e.key === 'Enter') {
        e.preventDefault();
        const chosen = this._profileSearchResults[this._profileActiveIdx];
        if (chosen) this._handleProfileResultSelect(chosen.type);
      }
    });

    this.profileSearchClear?.addEventListener('click', () => {
      inp.value = '';
      this._profileSearchQuery = '';
      this._profileLocateState = null;
      this._refreshProfileLocateBar();
      this.closeProfileSearch();
      this._updateProfileClearBtn();
      inp.focus();
    });

    // 点击面板外关闭浮层，不阻塞滚动
    document.addEventListener('mousedown', (e) => {
      const bar = this.rootEl?.querySelector('.blk-profile-search-bar');
      if (bar && !bar.contains(e.target)) {
        this.closeProfileSearch();
      }
    });
  }

  _updateProfileClearBtn() {
    if (!this.profileSearchClear || !this.profileSearchInput) return;
    const hasVal = this.profileSearchInput.value.trim().length > 0;
    this.profileSearchClear.classList.toggle('hidden', !hasVal);
  }

  _renderProfileSearchResults(show = true) {
    this._updateProfileClearBtn();
    const el = this.profileResultsEl;
    if (!el) return;
    const q = String(this._profileSearchQuery || '').trim();
    if (!show || !q) {
      this.closeProfileSearch();
      return;
    }

    const matches = searchNodes(q).slice(0, 16);
    this._profileSearchResults = matches;
    el.innerHTML = '';
    el.classList.remove('hidden');

    if (matches.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'blk-profile-empty';
      empty.textContent = '未找到匹配图元';
      el.appendChild(empty);
      return;
    }

    this._profileActiveIdx = Math.max(0, Math.min(this._profileActiveIdx, matches.length - 1));
    matches.forEach((def, idx) => {
      const grp = getGroupInfo(def.group);
      const onCanvas = findCanvasNodesByType(this.store.doc, def.type);

      const row = document.createElement('div');
      row.className = `blk-profile-result-item${idx === this._profileActiveIdx ? ' active' : ''}`;
      row.dataset.testid = 'blk-profile-result-item';
      row.dataset.nodeType = def.type;
      row.style.borderLeftColor = grp.color;

      const main = document.createElement('div');
      main.className = 'blk-profile-result-main';

      const top = document.createElement('div');
      top.className = 'blk-profile-result-top';
      const nameSpan = document.createElement('span');
      nameSpan.className = 'blk-profile-result-title';
      nameSpan.textContent = def.title;
      const apiSpan = document.createElement('span');
      apiSpan.className = 'blk-profile-result-api';
      apiSpan.textContent = def.apiName;
      top.appendChild(nameSpan);
      top.appendChild(apiSpan);

      const meta = document.createElement('div');
      meta.className = 'blk-profile-result-meta';
      const grpTag = document.createElement('span');
      grpTag.className = 'blk-profile-group-tag';
      grpTag.textContent = grp.label;
      meta.appendChild(grpTag);

      main.appendChild(top);
      main.appendChild(meta);
      row.appendChild(main);

      const act = document.createElement('div');
      act.className = 'blk-profile-result-action';
      if (onCanvas.length > 0) {
        const badge = document.createElement('span');
        badge.className = 'blk-profile-count-badge';
        badge.textContent = `定位 (${onCanvas.length})`;
        act.appendChild(badge);
      } else {
        const addBtn = document.createElement('button');
        addBtn.type = 'button';
        addBtn.className = 'blk-btn blk-btn-xs blk-btn-primary';
        addBtn.dataset.testid = 'blk-profile-add-btn';
        addBtn.textContent = '+ 添加';
        addBtn.title = '画布暂无此图元，点击添加到画布中心';
        addBtn.addEventListener('mousedown', (e) => {
          e.preventDefault();
          e.stopPropagation();
          this._insertProfileNode(def.type);
        });
        act.appendChild(addBtn);
      }
      row.appendChild(act);

      row.addEventListener('mouseenter', () => {
        this._profileActiveIdx = idx;
        el.querySelectorAll('.blk-profile-result-item').forEach((n, i) => n.classList.toggle('active', i === idx));
      });
      row.addEventListener('mousedown', (e) => {
        if (e.target.closest('[data-testid="blk-profile-add-btn"]')) return;
        e.preventDefault();
        this._handleProfileResultSelect(def.type);
      });

      el.appendChild(row);
    });
  }

  _insertProfileNode(nodeType) {
    this._profileLocateState = null;
    this.closeProfileSearch();
    this.callbacks.onInsertNode?.(nodeType);
    this._refreshProfileLocateBar();
  }

  _handleProfileResultSelect(nodeType) {
    const prevFocused = this._profileLocateState?.nodeType === nodeType
      ? this._profileLocateState.nodeId
      : (this.store.selectedNodeIds.size === 1 ? Array.from(this.store.selectedNodeIds)[0] : null);
    const res = resolveProfileLocateAction(this.store.doc, nodeType, prevFocused);
    if (res.action === 'focus' && res.nodeId) {
      this._profileLocateState = {
        nodeType,
        nodeId: res.nodeId,
        index: res.index,
        total: res.total
      };
      this.closeProfileSearch();
      this.callbacks.onFocusNode?.(res.nodeId);
      this._refreshProfileLocateBar();
    } else {
      this._insertProfileNode(nodeType);
    }
  }

  _refreshProfileLocateBar() {
    const bar = this.profileLocateBar;
    if (!bar) return;
    const st = this._profileLocateState;
    if (!st) {
      bar.classList.add('hidden');
      bar.innerHTML = '';
      return;
    }
    const matches = findCanvasNodesByType(this.store.doc, st.nodeType);
    if (matches.length <= 1) {
      bar.classList.add('hidden');
      bar.innerHTML = '';
      if (matches.length === 0) this._profileLocateState = null;
      return;
    }
    const curIdx = Math.max(0, matches.findIndex(n => n.id === st.nodeId));
    const def = getNodeDef(st.nodeType);
    bar.classList.remove('hidden');
    bar.innerHTML = '';

    const txt = document.createElement('span');
    txt.className = 'blk-profile-locate-text';
    txt.textContent = `${def?.apiName || st.nodeType}：已定位 ${curIdx + 1}/${matches.length}`;

    const nextBtn = document.createElement('button');
    nextBtn.type = 'button';
    nextBtn.className = 'blk-btn blk-btn-xs';
    nextBtn.dataset.testid = 'blk-profile-next-btn';
    nextBtn.textContent = '下一个 ▸';
    nextBtn.addEventListener('click', () => this._handleProfileResultSelect(st.nodeType));

    bar.appendChild(txt);
    bar.appendChild(nextBtn);
  }

  _buildNodeInfoSection(node) {
    const sec = document.createElement('div');
    sec.className = `blk-section blk-info-card${node && this.infoCardCollapsed ? ' collapsed' : ''}`;
    sec.dataset.testid = 'blk-inspector-info';

    if (!node) {
      const hint = document.createElement('div');
      hint.className = 'blk-info-empty';
      hint.textContent = '点击画布中的节点查看图元信息，或在上方搜索图元快速定位。';
      sec.appendChild(hint);
      return sec;
    }

    const info = getNodeInfo(node);
    if (!info) return sec;

    const head = document.createElement('div');
    head.className = 'blk-section-head blk-info-head';
    head.style.borderLeftColor = info.groupColor;
    const headLeft = document.createElement('span');
    headLeft.className = 'blk-info-head-title';
    headLeft.textContent = `图元信息 · ${info.apiName}`;
    const headArrow = document.createElement('span');
    headArrow.className = 'blk-info-arrow';
    headArrow.textContent = this.infoCardCollapsed ? '▸' : '▾';
    head.appendChild(headLeft);
    head.appendChild(headArrow);
    head.addEventListener('click', () => {
      this.infoCardCollapsed = !this.infoCardCollapsed;
      sec.classList.toggle('collapsed', this.infoCardCollapsed);
      headArrow.textContent = this.infoCardCollapsed ? '▸' : '▾';
    });
    sec.appendChild(head);

    const body = document.createElement('div');
    body.className = 'blk-section-body blk-info-body';

    // 名称 + 分组标签
    const titleRow = document.createElement('div');
    titleRow.className = 'blk-info-title-row';
    const titleEl = document.createElement('span');
    titleEl.className = 'blk-info-name';
    titleEl.textContent = info.displayTitle;
    const grpTag = document.createElement('span');
    grpTag.className = 'blk-info-group-pill';
    grpTag.style.borderColor = info.groupColor;
    grpTag.style.color = info.groupColor;
    grpTag.textContent = info.groupLabel;
    titleRow.appendChild(titleEl);
    titleRow.appendChild(grpTag);
    body.appendChild(titleRow);

    // 简介
    const descEl = document.createElement('div');
    descEl.className = 'blk-info-desc';
    descEl.textContent = info.description;
    body.appendChild(descEl);

    // Python 签名
    const sigWrap = document.createElement('div');
    sigWrap.className = 'blk-info-block';
    const sigLbl = document.createElement('div');
    sigLbl.className = 'blk-info-sublabel';
    sigLbl.textContent = 'Python 签名';
    const sigCode = document.createElement('code');
    sigCode.className = 'blk-info-sig';
    sigCode.textContent = info.signature;
    sigWrap.appendChild(sigLbl);
    sigWrap.appendChild(sigCode);
    body.appendChild(sigWrap);

    // 基准点与初始轴向
    const axisEl = document.createElement('div');
    axisEl.className = `blk-info-kv${info.axisWarn ? ' is-warn' : ''}`;
    axisEl.innerHTML = `<span class="blk-info-k">基准 / 轴向</span><span class="blk-info-v"></span>`;
    axisEl.querySelector('.blk-info-v').textContent = `${info.basePoint} · ${info.axis}`;
    body.appendChild(axisEl);

    // 端口定义
    const portEl = document.createElement('div');
    portEl.className = 'blk-info-block';
    const portLbl = document.createElement('div');
    portLbl.className = 'blk-info-sublabel';
    portLbl.textContent = '端口定义';
    portEl.appendChild(portLbl);
    const portList = document.createElement('div');
    portList.className = 'blk-info-ports';
    const inText = info.ports.inputs.length > 0
      ? info.ports.inputs.map(p => `${p.id}(${p.dataType})`).join(', ') + (info.ports.dynamicTools ? ' [可增删]' : '')
      : '无输入端口';
    const outText = info.ports.outputs.length > 0
      ? info.ports.outputs.map(p => `${p.id}(${p.dataType})`).join(', ')
      : '无输出端口';
    const pIn = document.createElement('div');
    pIn.className = 'blk-info-port-line';
    pIn.textContent = `输入：${inText}`;
    const pOut = document.createElement('div');
    pOut.className = 'blk-info-port-line';
    pOut.textContent = `输出：${outText}`;
    portList.appendChild(pIn);
    portList.appendChild(pOut);
    portEl.appendChild(portList);
    body.appendChild(portEl);

    // 参数清单
    if (info.params.length > 0) {
      const pWrap = document.createElement('div');
      pWrap.className = 'blk-info-block';
      const pLbl = document.createElement('div');
      pLbl.className = 'blk-info-sublabel';
      pLbl.textContent = `参数清单 (${info.params.length}) · 数值支持表达式引用`;
      pWrap.appendChild(pLbl);

      const pList = document.createElement('div');
      pList.className = 'blk-info-param-list';
      for (const p of info.params) {
        const item = document.createElement('div');
        item.className = 'blk-info-param-item';
        const line1 = document.createElement('div');
        line1.className = 'blk-info-param-head';
        const kSpan = document.createElement('code');
        kSpan.className = 'blk-info-param-key';
        kSpan.textContent = p.key;
        const metaSpan = document.createElement('span');
        metaSpan.className = 'blk-info-param-meta';
        metaSpan.textContent = `${p.type}${p.unit && p.unit !== '-' ? ` (${p.unit})` : ''} · 默认 ${p.defaultVal}`;
        line1.appendChild(kSpan);
        line1.appendChild(metaSpan);

        const line2 = document.createElement('div');
        line2.className = 'blk-info-param-desc';
        line2.textContent = p.constraint ? `${p.desc}（${p.constraint}）` : p.desc;

        item.appendChild(line1);
        item.appendChild(line2);
        pList.appendChild(item);
      }
      pWrap.appendChild(pList);
      body.appendChild(pWrap);
    }

    // 校验规则与注意事项
    if (info.rules.length > 0) {
      const rWrap = document.createElement('div');
      rWrap.className = 'blk-info-block';
      const rLbl = document.createElement('div');
      rLbl.className = 'blk-info-sublabel';
      rLbl.textContent = '校验规则与注意事项';
      rWrap.appendChild(rLbl);
      const ul = document.createElement('ul');
      ul.className = 'blk-info-rules';
      for (const rule of info.rules) {
        const li = document.createElement('li');
        li.textContent = rule;
        ul.appendChild(li);
      }
      rWrap.appendChild(ul);
      body.appendChild(rWrap);
    }

    // 颜色说明
    if (info.colorable) {
      const cNote = document.createElement('div');
      cNote.className = 'blk-info-color-note';
      cNote.textContent = `🎨 ${info.colorHint}`;
      body.appendChild(cNote);
    }

    sec.appendChild(body);
    return sec;
  }

}

// -*- coding: utf-8 -*-
/**
 * 积木搭建模式顶层控制器（挂载于现有 web/src/app.js）
 * 负责编排 Store / Canvas / Panel / Python 浏览 / 工具栏 / 分屏拖拽 / 导出弹窗 / 快捷键 / 运行联动
 */

import { BlockStore } from './store.js';
import { BlockCanvas } from './canvas.js';
import { BlockSidePanel } from './panel.js';
import { BLOCK_TEMPLATES, BLOCK_TEMPLATE_FILES, getTemplateById } from './templates.js';
import { generatePython } from './codegen.js';
import { compileSoloPreview } from './solo.js';
import { getNodeDef, getGroupColor } from './registry.js';
import { t } from '../i18n.js';

export function createBlockEditor(options = {}) {
  const {
    workspaceEl,
    sidePanelEl,
    blockSideEl,
    canvasPaneEl,
    splitterEl,
    exportModalEl,
    onRunPython,        // (pyCode, compName) => Promise<void>
    onPushToCodeMode,   // (pyCode, compName, fromBlock) => void
    highlightPython,    // (line) => html
    onViewportResize,   // () => void
    onLog               // (msg, level) => void
  } = options;

  // 默认加载基准盲板模板（含第五轮修正的突面朝向）
  const initialDoc = getTemplateById('BLIND_B1647_AB');
  const store = new BlockStore(initialDoc);

  const stageEl = canvasPaneEl.querySelector('#blk-canvas-stage');
  const zoomLabel = canvasPaneEl.querySelector('#blk-zoom-label');

  const canvas = new BlockCanvas(stageEl, store, {
    onZoomChange: (z) => {
      if (zoomLabel) zoomLabel.textContent = `${Math.round(z * 100)}%`;
    },
    onSoloNode: (nodeId) => startSoloPreview(nodeId),
    onExitSolo: () => exitSoloPreview({ rerun: true })
  });

  const panel = new BlockSidePanel(blockSideEl, store, {
    onInsertNode: (type) => {
      const pt = canvas.getViewportCenterWorld();
      const jitter = (store.doc.nodes.length % 5) * 16;
      const created = store.addNode(type, pt.x + jitter, pt.y + jitter);
      if (created?.id) canvas.focusNode(created.id);
      return created;
    },
    onFocusNode: (nodeId) => canvas.focusNode(nodeId),
    onSoloNode: (nodeId) => startSoloPreview(nodeId),
    onExitSolo: () => exitSoloPreview({ rerun: true }),
    onPushCode: (code, label, fromBlock) => {
      if (fromBlock) lastPushedRevision = store.revision;
      if (onPushToCodeMode) onPushToCodeMode(code, label, fromBlock);
    },
    onLog,
    highlightPython
  });

  let active = false;
  let lastPushedRevision = 0;
  let soloTargetId = null;

  const soloBannerEl = canvasPaneEl.querySelector('#blk-solo-banner');
  const soloLabelEl = canvasPaneEl.querySelector('#blk-solo-label');
  const btnExitSolo = canvasPaneEl.querySelector('#blk-btn-exit-solo');

  // 订阅状态变更（实时刷新画布、面板与 Python 只读视图）
  store.subscribe((_, reason) => {
    if (soloTargetId && !store.doc.nodes.some(n => n.id === soloTargetId)) {
      exitSoloPreview({ rerun: false });
    }
    canvas.render();
    panel.renderAll();
    if (reason === 'select') {
      panel.closeProfileSearch();
      if (store.selectedNodeIds.size === 1) {
        panel.switchTab('inspector');
      }
    }
    updateToolbarState();
  });

  // ---- 工具栏控件绑定 ----
  const tplSelect = canvasPaneEl.querySelector('#blk-tpl-select');
  const btnUndo = canvasPaneEl.querySelector('#blk-btn-undo');
  const btnRedo = canvasPaneEl.querySelector('#blk-btn-redo');
  const btnLayout = canvasPaneEl.querySelector('#blk-btn-layout');
  const btnFindNode = canvasPaneEl.querySelector('#blk-btn-find-node');
  const findBarEl = canvasPaneEl.querySelector('#blk-node-find-bar');
  const findInputEl = canvasPaneEl.querySelector('#blk-node-find-input');
  const findCloseBtn = canvasPaneEl.querySelector('#blk-node-find-close');
  const findResultsEl = canvasPaneEl.querySelector('#blk-node-find-results');
  const btnImportJson = canvasPaneEl.querySelector('#blk-btn-import');
  const fileInput = canvasPaneEl.querySelector('#blk-file-input');
  const btnSaveJson = canvasPaneEl.querySelector('#blk-btn-save');
  const btnExportPy = canvasPaneEl.querySelector('#blk-btn-export');
  const btnRunBlock = canvasPaneEl.querySelector('#blk-btn-run');
  const btnToggle3d = canvasPaneEl.querySelector('#blk-btn-toggle-3d');
  const btnZoomIn = canvasPaneEl.querySelector('#blk-btn-zoom-in');
  const btnZoomOut = canvasPaneEl.querySelector('#blk-btn-zoom-out');
  const btnFitView = canvasPaneEl.querySelector('#blk-btn-fit');
  const btnCollapseAll = canvasPaneEl.querySelector('#blk-btn-collapse-all');
  const btnSideCollapse = blockSideEl.querySelector('#blk-btn-side-collapse');
  const btnSideExpand = blockSideEl.querySelector('#blk-btn-side-expand');

  // 填充模板下拉（按分类分组展示全部 19 套内置模板 + JSON 案例标记）
  if (tplSelect) {
    tplSelect.innerHTML = `<option value="">模板 (${BLOCK_TEMPLATES.length})...</option>`;
    const byCat = new Map();
    for (const tpl of BLOCK_TEMPLATES) {
      const cat = tpl.category || '其他';
      if (!byCat.has(cat)) byCat.set(cat, []);
      byCat.get(cat).push(tpl);
    }
    for (const [cat, list] of byCat.entries()) {
      const og = document.createElement('optgroup');
      og.label = `${cat} (${list.length})`;
      for (const tpl of list) {
        const opt = document.createElement('option');
        opt.value = tpl.id;
        opt.textContent = `${tpl.name} (${tpl.id})${tpl.jsonFile ? ' [JSON]' : ''}`;
        og.appendChild(opt);
      }
      tplSelect.appendChild(og);
    }

    tplSelect.addEventListener('change', async () => {
      if (!tplSelect.value) return;
      const chosenId = tplSelect.value;
      const jsonMeta = BLOCK_TEMPLATE_FILES.find(f => f.id === chosenId);
      let loaded = false;
      if (jsonMeta && typeof fetch === 'function') {
        try {
          const resp = await fetch(jsonMeta.url);
          if (resp.ok) {
            const text = await resp.text();
            store.loadDoc(text, true);
            loaded = true;
          }
        } catch {
          // 回退到内置模板对象
        }
      }
      if (!loaded) {
        const doc = getTemplateById(chosenId);
        if (doc) {
          store.loadDoc(doc, true);
          loaded = true;
        }
      }
      if (loaded) {
        setTimeout(() => canvas.fitView(), 30);
        if (onLog) onLog(`已加载积木模板: ${chosenId}`, 'info');
      }
      tplSelect.value = '';
    });
  }

  // 空状态引导按钮
  canvasPaneEl.querySelectorAll('[data-blk-load-tpl]').forEach(btn => {
    btn.addEventListener('click', () => {
      const doc = getTemplateById(btn.dataset.blkLoadTpl);
      if (doc) {
        store.loadDoc(doc, true);
        setTimeout(() => canvas.fitView(), 30);
      }
    });
  });

  // 自动草稿恢复提示条
  const draftBar = canvasPaneEl.querySelector('#blk-draft-bar');
  const savedDraft = BlockStore.readSavedDraft();
  if (draftBar && savedDraft) {
    draftBar.classList.remove('hidden');
    draftBar.querySelector('#blk-btn-restore-draft')?.addEventListener('click', () => {
      store.loadDoc(savedDraft.doc, true);
      draftBar.classList.add('hidden');
      setTimeout(() => canvas.fitView(), 30);
    });
    draftBar.querySelector('#blk-btn-discard-draft')?.addEventListener('click', () => {
      BlockStore.clearSavedDraft();
      draftBar.classList.add('hidden');
    });
  }

  function updateToolbarState() {
    if (btnUndo) btnUndo.disabled = !store.canUndo();
    if (btnRedo) btnRedo.disabled = !store.canRedo();
  }
  updateToolbarState();

  btnUndo?.addEventListener('click', () => store.undo());
  btnRedo?.addEventListener('click', () => store.redo());
  btnLayout?.addEventListener('click', () => { store.autoLayout(canvas.getMeasuredNodeSizes()); setTimeout(() => canvas.fitView(), 30); });
  btnZoomIn?.addEventListener('click', () => canvas.setZoom(canvas.zoom * 1.15));
  btnZoomOut?.addEventListener('click', () => canvas.setZoom(canvas.zoom / 1.15));
  btnFitView?.addEventListener('click', () => canvas.fitView());
  btnCollapseAll?.addEventListener('click', () => store.toggleCollapseAll());

  btnSideCollapse?.addEventListener('click', () => {
    sidePanelEl?.classList.add('blk-side-collapsed');
    if (onViewportResize) setTimeout(onViewportResize, 60);
  });
  btnSideExpand?.addEventListener('click', () => {
    sidePanelEl?.classList.remove('blk-side-collapsed');
    if (onViewportResize) setTimeout(onViewportResize, 60);
  });

  btnToggle3d?.addEventListener('click', () => {
    const collapsed = workspaceEl?.classList.toggle('blk-viewport-collapsed');
    btnToggle3d.textContent = collapsed ? '展开 3D' : '收起 3D';
    if (!collapsed && onViewportResize) setTimeout(onViewportResize, 60);
  });

  // 导入 / 保存 JSON
  btnImportJson?.addEventListener('click', () => fileInput?.click());
  fileInput?.addEventListener('change', async () => {
    const file = fileInput.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      store.loadDoc(text, true);
      setTimeout(() => canvas.fitView(), 30);
      if (onLog) onLog(`已导入积木图 JSON: ${file.name}`, 'info');
    } catch (err) {
      if (onLog) onLog(`导入 JSON 失败: ${err.message}`, 'error');
    }
    fileInput.value = '';
  });

  function downloadFile(filename, content, mime = 'text/plain;charset=utf-8') {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  btnSaveJson?.addEventListener('click', () => {
    const name = store.doc.meta?.funcName || 'CUSTOM_PART';
    downloadFile(`${name}.p3d.json`, store.toJSON(), 'application/json;charset=utf-8');
    if (onLog) onLog(`已保存积木图: ${name}.p3d.json`, 'success');
  });

  function _clearSoloVisuals() {
    soloTargetId = null;
    canvas.setSoloState(null, null);
    panel.setSoloTarget(null);
    if (soloBannerEl) soloBannerEl.classList.add('hidden');
  }

  async function startSoloPreview(nodeId) {
    const res = compileSoloPreview(store.doc, nodeId);
    if (!res.ok) {
      if (onLog) onLog(res.reason || '该节点无法单独预览', 'warn');
      return false;
    }
    soloTargetId = nodeId;
    canvas.setSoloState(nodeId, res.closureIds);
    panel.setSoloTarget(nodeId);
    const def = getNodeDef(res.targetNode.type);
    const label = def ? `${def.title} (${def.apiName})` : res.targetNode.id;
    if (soloLabelEl) soloLabelEl.textContent = `${t('blk_solo_banner_prefix')}${label}`;
    if (btnExitSolo) btnExitSolo.textContent = t('blk_solo_exit');
    if (soloBannerEl) soloBannerEl.classList.remove('hidden');

    if (workspaceEl?.classList.contains('blk-viewport-collapsed')) {
      workspaceEl.classList.remove('blk-viewport-collapsed');
      if (btnToggle3d) btnToggle3d.textContent = '收起 3D';
      if (onViewportResize) setTimeout(onViewportResize, 50);
    }
    if (onRunPython) {
      const baseName = store.doc.meta?.funcName || 'BLOCK_PART';
      await onRunPython(res.code, `${baseName} [Solo:${def?.apiName || nodeId}]`);
    }
    return true;
  }

  async function exitSoloPreview({ rerun = true } = {}) {
    if (!soloTargetId) return;
    _clearSoloVisuals();
    if (rerun) {
      await runCurrentGraph();
    }
  }

  btnExitSolo?.addEventListener('click', () => exitSoloPreview({ rerun: true }));

  // 运行当前积木图到 3D 视口
  async function runCurrentGraph() {
    if (soloTargetId) _clearSoloVisuals();
    const res = generatePython(store.doc);
    if (!res.ok) {
      panel.switchTab('diagnostics');
      const firstErr = res.diagnostics.find(d => d.severity === 'error');
      if (firstErr?.nodeId) canvas.focusNode(firstErr.nodeId);
      if (onLog) onLog(`积木图校验失败（${res.diagnostics.filter(d => d.severity === 'error').length} 个错误），请先修复诊断项`, 'error');
      return false;
    }
    if (workspaceEl?.classList.contains('blk-viewport-collapsed')) {
      workspaceEl.classList.remove('blk-viewport-collapsed');
      if (btnToggle3d) btnToggle3d.textContent = '收起 3D';
      if (onViewportResize) setTimeout(onViewportResize, 50);
    }
    if (onRunPython) {
      await onRunPython(res.code, store.doc.meta?.funcName || 'BLOCK_PART');
    }
    return true;
  }

  btnRunBlock?.addEventListener('click', () => runCurrentGraph());

  // 推送到代码测试模式
  function pushToCodeMode() {
    const res = generatePython(store.doc, { allowErrors: true });
    lastPushedRevision = store.revision;
    if (onPushToCodeMode) {
      onPushToCodeMode(res.code, store.doc.meta?.funcName || 'BLOCK_PART', true);
    }
  }

  // ---- 导出 Python 预览弹窗 ----
  const modalCodeEl = exportModalEl?.querySelector('#blk-export-code');
  const modalFilenameEl = exportModalEl?.querySelector('#blk-export-filename');
  const modalDiagEl = exportModalEl?.querySelector('#blk-export-diags');
  const modalDownloadBtn = exportModalEl?.querySelector('#blk-export-download');
  const modalCopyBtn = exportModalEl?.querySelector('#blk-export-copy');
  const modalPushBtn = exportModalEl?.querySelector('#blk-export-push');
  const modalCloseBtns = exportModalEl?.querySelectorAll('[data-blk-close-export]') || [];

  let latestExportRes = null;

  function openExportModal() {
    if (!exportModalEl) return;
    latestExportRes = generatePython(store.doc, { allowErrors: false });
    const previewRes = latestExportRes.ok ? latestExportRes : generatePython(store.doc, { allowErrors: true });

    if (modalCodeEl) modalCodeEl.textContent = previewRes.code;
    if (modalFilenameEl) modalFilenameEl.value = `${store.doc.meta?.funcName || 'CUSTOM_PART'}.py`;
    if (modalDownloadBtn) modalDownloadBtn.disabled = !latestExportRes.ok;

    if (modalDiagEl) {
      modalDiagEl.innerHTML = '';
      const diags = latestExportRes.diagnostics || [];
      if (diags.length === 0) {
        modalDiagEl.innerHTML = `<div class="blk-palette-sub">✓ 校验通过（${previewRes.stats.lines} 行 Python 代码）</div>`;
      } else {
        for (const d of diags) {
          const item = document.createElement('div');
          item.className = `blk-diag-item ${d.severity}`;
          item.textContent = `[${d.severity === 'error' ? '错误' : '警告'}] ${d.message}`;
          if (d.nodeId) {
            item.addEventListener('click', () => {
              exportModalEl.classList.add('hidden');
              canvas.focusNode(d.nodeId);
              panel.switchTab('inspector');
            });
          }
          modalDiagEl.appendChild(item);
        }
      }
    }
    exportModalEl.classList.remove('hidden');
  }

  btnExportPy?.addEventListener('click', () => openExportModal());
  modalCloseBtns.forEach(b => b.addEventListener('click', () => exportModalEl.classList.add('hidden')));
  modalDownloadBtn?.addEventListener('click', () => {
    if (!latestExportRes?.ok) return;
    const fname = (modalFilenameEl?.value || 'CUSTOM_PART.py').trim();
    downloadFile(fname.endsWith('.py') ? fname : `${fname}.py`, latestExportRes.code);
    exportModalEl.classList.add('hidden');
    if (onLog) onLog(`已导出 Python 脚本: ${fname}`, 'success');
  });
  modalCopyBtn?.addEventListener('click', async () => {
    if (!modalCodeEl) return;
    try {
      await navigator.clipboard.writeText(modalCodeEl.textContent || '');
      modalCopyBtn.textContent = '已复制 ✓';
      setTimeout(() => { modalCopyBtn.textContent = '复制代码'; }, 1200);
    } catch { /* ignore */ }
  });
  modalPushBtn?.addEventListener('click', () => {
    exportModalEl.classList.add('hidden');
    pushToCodeMode();
  });

  // ---- 分屏拖拽条（50ms 防抖触发 Three.js resize） ----
  if (splitterEl && workspaceEl && canvasPaneEl) {
    let splitting = false;
    let resizeTimer = null;
    splitterEl.addEventListener('mousedown', (e) => {
      e.preventDefault();
      splitting = true;
      splitterEl.classList.add('dragging');
    });
    window.addEventListener('mousemove', (e) => {
      if (!splitting) return;
      const sideWidth = sidePanelEl ? sidePanelEl.getBoundingClientRect().width : 300;
      const total = workspaceEl.getBoundingClientRect().width - sideWidth;
      const nextW = Math.max(320, Math.min(total - 260, e.clientX - sideWidth));
      canvasPaneEl.style.flex = `0 0 ${nextW}px`;
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => {
        if (onViewportResize) onViewportResize();
      }, 50);
    });
    window.addEventListener('mouseup', () => {
      if (!splitting) return;
      splitting = false;
      splitterEl.classList.remove('dragging');
      if (onViewportResize) onViewportResize();
    });
  }

  // ---- 画布节点快速搜索与定位（Ctrl+F） ----
  let findMatches = [];
  let findActiveIdx = 0;

  function queryCanvasNodes(rawQuery) {
    const q = String(rawQuery || '').trim().toLowerCase();
    const nodes = store.doc.nodes || [];
    if (!q) return nodes.slice(0, 20);
    const out = [];
    for (const n of nodes) {
      const def = getNodeDef(n.type);
      const propsText = Object.entries(n.props || {})
        .map(([k, v]) => `${k}=${v ?? ''}`)
        .join(' ');
      const hay = [
        n.id,
        n.varName || '',
        n.type,
        def?.title || '',
        def?.apiName || '',
        propsText
      ].join(' ').toLowerCase();
      if (hay.includes(q)) {
        out.push(n);
      }
    }
    return out.slice(0, 20);
  }

  function formatNodeSnippet(n) {
    const p = n.props || {};
    if (n.type === 'logic.var') return `${p.name || ''} = ${p.expr || ''}`.trim();
    if (n.type === 'port.point') return `P${p.portIndex || 1} (${p.posX || 0}, ${p.posY || 0}, ${p.posZ || 0})`;
    if (n.type === 'dim.linear') return `${p.paramName || ''}`.trim();
    const firstEntries = Object.entries(p)
      .filter(([, v]) => v !== '' && v !== null && v !== undefined)
      .slice(0, 2)
      .map(([k, v]) => `${k}=${v}`);
    return firstEntries.join(', ');
  }

  function closeNodeFinder() {
    findBarEl?.classList.add('hidden');
  }

  function renderNodeFinder() {
    if (!findResultsEl) return;
    findMatches = queryCanvasNodes(findInputEl?.value || '');
    findActiveIdx = Math.max(0, Math.min(findActiveIdx, Math.max(0, findMatches.length - 1)));
    findResultsEl.innerHTML = '';

    if (findMatches.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'blk-node-find-empty';
      empty.textContent = '画布中未找到匹配节点';
      findResultsEl.appendChild(empty);
      return;
    }

    findMatches.forEach((n, idx) => {
      const def = getNodeDef(n.type);
      const item = document.createElement('button');
      item.type = 'button';
      item.className = `blk-node-find-item${idx === findActiveIdx ? ' active' : ''}`;
      item.dataset.testid = 'blk-node-find-item';
      item.style.borderLeftColor = def ? getGroupColor(def.group) : '#94a3b8';

      const top = document.createElement('div');
      top.className = 'blk-node-find-top';
      const title = document.createElement('span');
      title.className = 'blk-node-find-title';
      title.textContent = n.varName || (n.type === 'logic.var' ? n.props?.name : '') || n.id;
      const api = document.createElement('span');
      api.className = 'blk-node-find-api';
      api.textContent = def ? `${def.title} · ${def.apiName}` : n.type;
      top.appendChild(title);
      top.appendChild(api);

      const sub = document.createElement('div');
      sub.className = 'blk-node-find-sub';
      const snippet = formatNodeSnippet(n);
      sub.textContent = snippet ? `#${n.id} · ${snippet}` : `#${n.id}`;

      item.appendChild(top);
      item.appendChild(sub);
      item.addEventListener('mouseenter', () => {
        findActiveIdx = idx;
        findResultsEl.querySelectorAll('.blk-node-find-item').forEach((el, i) => el.classList.toggle('active', i === idx));
      });
      item.addEventListener('click', () => {
        canvas.focusNode(n.id);
        closeNodeFinder();
      });
      findResultsEl.appendChild(item);
    });
  }

  function openNodeFinder() {
    if (!findBarEl || !findInputEl) return;
    findBarEl.classList.remove('hidden');
    findActiveIdx = 0;
    renderNodeFinder();
    findInputEl.focus();
    findInputEl.select();
  }

  btnFindNode?.addEventListener('click', () => {
    if (findBarEl && !findBarEl.classList.contains('hidden')) {
      closeNodeFinder();
    } else {
      openNodeFinder();
    }
  });
  findCloseBtn?.addEventListener('click', () => closeNodeFinder());
  findInputEl?.addEventListener('input', () => {
    findActiveIdx = 0;
    renderNodeFinder();
  });
  findInputEl?.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (findMatches.length > 0) {
        findActiveIdx = (findActiveIdx + 1) % findMatches.length;
        renderNodeFinder();
        findResultsEl?.querySelector('.blk-node-find-item.active')?.scrollIntoView({ block: 'nearest' });
      }
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (findMatches.length > 0) {
        findActiveIdx = (findActiveIdx - 1 + findMatches.length) % findMatches.length;
        renderNodeFinder();
        findResultsEl?.querySelector('.blk-node-find-item.active')?.scrollIntoView({ block: 'nearest' });
      }
    } else if (e.key === 'Enter') {
      e.preventDefault();
      const target = findMatches[findActiveIdx];
      if (target) {
        canvas.focusNode(target.id);
        closeNodeFinder();
      }
    } else if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      closeNodeFinder();
    }
  });
  document.addEventListener('mousedown', (e) => {
    if (!findBarEl || findBarEl.classList.contains('hidden')) return;
    if (!findBarEl.contains(e.target) && !btnFindNode?.contains(e.target)) {
      closeNodeFinder();
    }
  });

  // ---- 快捷键绑定（仅积木模式激活时生效） ----
  window.addEventListener('keydown', (e) => {
    if (!active) return;
    const tag = e.target?.tagName;
    const typing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';

    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f') {
      e.preventDefault();
      openNodeFinder();
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
      e.preventDefault();
      btnSaveJson?.click();
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'e') {
      e.preventDefault();
      openExportModal();
      return;
    }
    if (e.key === 'Escape' && findBarEl && !findBarEl.classList.contains('hidden')) {
      e.preventDefault();
      closeNodeFinder();
      return;
    }
    if (e.key === 'Escape' && soloTargetId) {
      e.preventDefault();
      exitSoloPreview({ rerun: true });
      return;
    }
    if (typing) return;

    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !e.shiftKey) {
      e.preventDefault(); store.undo();
    } else if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === 'y' || (e.shiftKey && e.key.toLowerCase() === 'z'))) {
      e.preventDefault(); store.redo();
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'c') {
      e.preventDefault(); store.copySelection();
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'v') {
      e.preventDefault(); store.pasteClipboard(32, 32);
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'd') {
      e.preventDefault(); store.duplicateSelection();
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'l') {
      e.preventDefault(); store.autoLayout(canvas.getMeasuredNodeSizes()); canvas.fitView();
    } else if (e.key === 'Delete' || e.key === 'Backspace') {
      e.preventDefault(); store.deleteSelection();
    } else if (e.key.toLowerCase() === 'f') {
      e.preventDefault(); canvas.fitView();
    }
  });

  return {
    store,
    canvas,
    panel,
    refreshLanguage() {
      panel.renderInspector();
      if (soloTargetId && soloLabelEl) {
        const n = store.doc.nodes.find(x => x.id === soloTargetId);
        const def = n ? getNodeDef(n.type) : null;
        const label = def ? `${def.title} (${def.apiName})` : soloTargetId;
        soloLabelEl.textContent = `${t('blk_solo_banner_prefix')}${label}`;
      }
      if (btnExitSolo) btnExitSolo.textContent = t('blk_solo_exit');
    },
    startSoloPreview,
    exitSoloPreview,
    getSoloTargetId() {
      return soloTargetId;
    },
    setActive(flag) {
      active = Boolean(flag);
      if (active) {
        setTimeout(() => {
          canvas.render();
          canvas.fitView();
        }, 40);
      }
    },
    runCurrentGraph,
    getGeneratedPython() {
      return generatePython(store.doc, { allowErrors: true });
    },
    hasUpdatesSincePush() {
      return store.revision !== lastPushedRevision;
    },
    markPushed() {
      lastPushedRevision = store.revision;
    }
  };
}

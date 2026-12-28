// -*- coding: utf-8 -*-
/**
 * P3dPyPad Web - 主应用程序控制器 (UI 交互、Three.js 视口管理与构件三维预览)
 * 采用极简 Material Design 风格，纯文本交互，无任何图标修饰，原生支持中英双语 (i18n)
 */

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/OrbitControls.js';
import * as kernel from './kernel.js';
import { extractScriptMetadata, runPlant3dScript } from './transpiler.js';
import { PRESET_SCRIPTS } from './presets.js';
import { drawAxisGizmoOnCanvas, projectAxisDirections } from './axis_gizmo.js';
import { createBlockEditor } from './block/index.js';
import { ViewportMeasureController } from './measure.js';
import { getHelpSections, searchHelpPrimitives, getFunctionReferenceList } from './block/help_data.js';

export { drawAxisGizmoOnCanvas, projectAxisDirections };
import {
  LANG_ZH,
  LANG_EN,
  initLanguage,
  getLanguage,
  setLanguage,
  onLanguageChange,
  t,
  CATEGORY_NAMES_EN
} from './i18n.js';

// 全局状态管理
let scene, camera, renderer, controls;
let axisGizmoCanvas = null;
let axisGizmoCtx = null;
let modelGroup = null;
let currentShape = null;
let currentMeshes = [];
let measureController = null;
let viewportResizeObserver = null;
let currentEdgesList = [];
let currentSession = null;
let currentMetadata = null;
let currentParams = {};
let isRendering = false;
let renderMode = 'shaded_edges'; // 'shaded_edges' | 'shaded' | 'wireframe'
let modelColor = '#64748b'; // 未显式 setColor 的实体默认工业灰（脚本颜色优先）
let allScriptCatalog = []; // 存储 pyscripts 全库构件索引 (已彻底排除系统脚本)
let currentScriptItem = null;
let currentMode = 'block'; // 'block' | 'preview' | 'editor'
let blockEditor = null;
let codeSyncState = 'manual'; // 'manual' | 'synced_from_block' | 'detached_code_draft'

const els = {};

/**
 * 显示/隐藏视口加载遮罩
 */
function setRunButtonsBusy(busy) {
  for (const btn of [els.btnRun, els.btnRunToolbar]) {
    if (!btn) continue;
    btn.classList.toggle('loading', busy);
    btn.disabled = busy;
  }
}

function showLoading(text) {
  if (els.loadingText) els.loadingText.textContent = text || t('loading_default');
  if (els.viewportLoading) els.viewportLoading.classList.remove('hidden');
  setRunButtonsBusy(true);
}

function hideLoading() {
  if (els.viewportLoading) els.viewportLoading.classList.add('hidden');
  setRunButtonsBusy(false);
}

/**
 * 页面加载完成初始化入口
 */
window.addEventListener('DOMContentLoaded', async () => {
  cacheDOMElements();
  initLanguage();
  initThreeViewport();
  initBlockModeController();
  bindUIEvents();
  applyLanguage(getLanguage());
  switchMode(currentMode);

  try {
    showLoading(t('loading_wasm'));
    updateStatus(t('loading_wasm'), 'info');
    await kernel.initOpenCascade(msg => {
      updateStatus(msg, 'info');
      if (els.loadingText) els.loadingText.textContent = msg;
    });
    updateStatus(t('loading_kernel_ok'), 'success');

    // 加载 pyscripts 构件库清单
    await initScriptCatalog();

    // 默认加载首个构件并建模
    await loadInitialScript();
  } catch (err) {
    console.error('内核初始化失败:', err);
    updateStatus(`内核加载失败: ${err.message}`, 'error');
  } finally {
    hideLoading();
  }
});

/**
 * 缓存常用 DOM 元素
 */
function cacheDOMElements() {
  els.brandTitle = document.getElementById('brand-title');
  els.btnLangZh = document.getElementById('btn-lang-zh');
  els.btnLangEn = document.getElementById('btn-lang-en');
  els.btnHelp = document.getElementById('btn-help');
  els.helpModal = document.getElementById('help-modal');
  els.btnHelpClose = document.getElementById('btn-help-close');
  els.helpTabs = document.getElementById('help-tabs');
  els.helpModalBody = document.getElementById('help-modal-body');
  els.sideSplitter = document.getElementById('side-splitter');
  els.sidePanel = document.querySelector('aside.md-side-panel');
  els.btnMeasure = document.getElementById('btn-measure');
  els.btnMeasureClear = document.getElementById('btn-measure-clear');
  els.measureHint = document.getElementById('measure-hint');
  els.measureOverlay = document.getElementById('measure-overlay');
  els.btnCopyLog = document.getElementById('btn-copy-log');
  els.btnAbout = document.getElementById('btn-about');
  els.aboutModal = document.getElementById('about-modal');
  els.btnAboutClose = document.getElementById('btn-about-close');
  els.btnAboutCloseX = document.getElementById('btn-about-close-x');
  els.aboutTitle = document.getElementById('about-title');
  els.aboutSubtitle = document.getElementById('about-subtitle');
  els.aboutVersion = document.getElementById('about-version');
  els.aboutDesc = document.getElementById('about-desc');
  els.aboutLblHome = document.getElementById('about-lbl-home');
  els.aboutLblGitee = document.getElementById('about-lbl-gitee');
  els.aboutLblLicense = document.getElementById('about-lbl-license');
  els.aboutLblFeedback = document.getElementById('about-lbl-feedback');
  els.aboutLblDownloads = document.getElementById('about-lbl-downloads');
  els.aboutDlGithub = document.getElementById('about-dl-github');
  els.aboutDlBaidu = document.getElementById('about-dl-baidu');
  els.aboutDlGitee = document.getElementById('about-dl-gitee');
  els.aboutSponsorTitle = document.getElementById('about-sponsor-title');
  els.aboutSponsorDesc = document.getElementById('about-sponsor-desc');
  els.aboutQrCap = document.getElementById('about-qr-cap');
  els.aboutAfdian = document.getElementById('about-afdian');
  els.aboutSponsorNote = document.getElementById('about-sponsor-note');
  els.aboutCopyright = document.getElementById('about-copyright');
  els.lblCode = document.getElementById('lbl-code');
  els.lblParams = document.getElementById('lbl-params');
  els.lblLogTitle = document.getElementById('lbl-log-title');

  // 双模式容器与切换按钮
  els.btnModePreview = document.getElementById('btn-mode-preview');
  els.btnModeEditor = document.getElementById('btn-mode-editor');
  els.previewModeView = document.getElementById('preview-mode-view');
  els.editorModeView = document.getElementById('editor-mode-view');
  els.workspaceEl = document.querySelector('.md-workspace');
  els.sidePanelEl = document.querySelector('.md-side-panel');
  els.btnModeBlock = document.getElementById('btn-mode-block');
  els.blockModeView = document.getElementById('block-mode-view');
  els.blockCanvasPane = document.getElementById('block-canvas-pane');
  els.blockSplitter = document.getElementById('block-splitter');
  els.blkExportModal = document.getElementById('blk-export-modal');
  els.blkSyncBanner = document.getElementById('blk-sync-banner');
  els.blkSyncMsg = document.getElementById('blk-sync-msg');
  els.btnSyncKeep = document.getElementById('blk-btn-sync-keep');
  els.btnSyncOverwrite = document.getElementById('blk-btn-sync-overwrite');
  els.btnSyncBackup = document.getElementById('blk-btn-sync-backup');

  // 案例树状视图元素
  els.treeSearch = document.getElementById('tree-search');
  els.btnTreeCollapse = document.getElementById('btn-tree-collapse');
  els.btnTreeExpand = document.getElementById('btn-tree-expand');
  els.scriptTreeContainer = document.getElementById('script-tree-container');
  els.previewCompTitle = document.getElementById('preview-comp-title');
  els.previewCompMeta = document.getElementById('preview-comp-meta');
  els.btnSwitchToEdit = document.getElementById('btn-switch-to-edit');

  // 视口与代码编辑器元素
  els.viewportContainer = document.getElementById('viewport-container');
  els.axisGizmoCanvas = document.getElementById('axis-gizmo-canvas');
  els.viewportLoading = document.getElementById('viewport-loading');
  els.loadingText = document.getElementById('loading-text');
  els.codeEditor = document.getElementById('code-editor');
  els.codeHighlight = document.getElementById('code-highlight');
  els.codeBackdrop = document.querySelector('.md-code-backdrop');
  els.presetSelect = document.getElementById('preset-select');
  els.btnRun = document.getElementById('btn-run');
  els.btnRunToolbar = document.getElementById('btn-run-toolbar');
  els.btnReset = document.getElementById('btn-reset');
  els.btnFit = document.getElementById('btn-fit');
  els.btnIso = document.getElementById('btn-iso');
  els.btnTop = document.getElementById('btn-top');
  els.btnFront = document.getElementById('btn-front');
  els.btnSide = document.getElementById('btn-side');
  els.renderModeSelect = document.getElementById('render-mode-select');
  els.paramContainer = document.getElementById('param-container');
  els.statusIndicator = document.getElementById('status-indicator');
  els.statusQuick = document.getElementById('status-quick');
  els.logPanel = document.getElementById('log-panel');
  els.logList = document.getElementById('log-list');
  els.logStatusBadge = document.getElementById('log-status-badge');
  els.btnClearLog = document.getElementById('btn-clear-log');
  els.btnToggleLog = document.getElementById('btn-toggle-log');
}

/**
/**
 * 极简、快速且无外部依赖的 Python 语法高亮着色器 (HTML Tokenizer)
 * 专为工业 CAD 脚本环境深度调优，高亮 Python 关键字、注释、字符串、数字、装饰器及 Plant 3D 几何原语
 */
function highlightPython(code) {
  if (!code) return '';
  const escapeHtml = str => str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

  // 词法正则
  const tokenRegex = /(#[^\n]*|"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|@[a-zA-Z_]\w*|\b(?:def|class|return|import|from|as|if|elif|else|for|while|try|except|finally|with|in|not|and|or|is|None|True|False|pass|break|continue|lambda|yield|global|nonlocal)\b|\b(?:BOX|CYLINDER|CONE|TORUS|SPHERE|DISK|PYRAMID|REVOLUTION|EXTRUSION|ARC3D|Point3d|Vector3d|activate|group|param|LENGTH|LENGTH0|STRING|setPoint|setLinearDimension|setColor|uniteWith|subtractFrom|intersectWith|erase|rotateX|rotateY|rotateZ|translate|float|int|str|len|range|print|abs|max|min|round)\b|\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b|[+\-*\/%=<>!&|^~]+)/g;

  let lastIndex = 0;
  let html = '';
  let match;

  while ((match = tokenRegex.exec(code)) !== null) {
    const text = match[0];
    const index = match.index;

    if (index > lastIndex) {
      html += escapeHtml(code.slice(lastIndex, index));
    }

    if (text.startsWith('#')) {
      html += `<span class="tok-comment">${escapeHtml(text)}</span>`;
    } else if (text.startsWith('"""') || text.startsWith("'''") || text.startsWith('"') || text.startsWith("'")) {
      html += `<span class="tok-string">${escapeHtml(text)}</span>`;
    } else if (text.startsWith('@')) {
      html += `<span class="tok-decorator">${escapeHtml(text)}</span>`;
    } else if (/^(def|class|return|import|from|as|if|elif|else|for|while|try|except|finally|with|in|not|and|or|is|None|True|False|pass|break|continue|lambda|yield|global|nonlocal)$/.test(text)) {
      html += `<span class="tok-keyword">${escapeHtml(text)}</span>`;
    } else if (/^(BOX|CYLINDER|CONE|TORUS|SPHERE|DISK|PYRAMID|REVOLUTION|EXTRUSION|ARC3D|Point3d|Vector3d|activate|group|param|LENGTH|LENGTH0|STRING|setPoint|setLinearDimension|setColor|uniteWith|subtractFrom|intersectWith|erase|rotateX|rotateY|rotateZ|translate|float|int|str|len|range|print|abs|max|min|round)$/.test(text)) {
      html += `<span class="tok-primitive">${escapeHtml(text)}</span>`;
    } else if (/^\d/.test(text)) {
      html += `<span class="tok-number">${escapeHtml(text)}</span>`;
    } else if (/^[+\-*\/%=<>!&|^~]+$/.test(text)) {
      html += `<span class="tok-operator">${escapeHtml(text)}</span>`;
    } else {
      html += escapeHtml(text);
    }

    lastIndex = tokenRegex.lastIndex;
  }

  if (lastIndex < code.length) {
    html += escapeHtml(code.slice(lastIndex));
  }

  // 若以换行结尾，补一个空格，防止末行光标脱位
  if (code.endsWith('\n')) {
    html += ' ';
  }

  return html;
}

/**
 * 更新代码编辑器的语法高亮内容与滚动偏移
 */
function updateCodeHighlight() {
  if (!els.codeHighlight || !els.codeEditor) return;
  els.codeHighlight.innerHTML = highlightPython(els.codeEditor.value);
  if (els.codeBackdrop) {
    els.codeBackdrop.scrollTop = els.codeEditor.scrollTop;
    els.codeBackdrop.scrollLeft = els.codeEditor.scrollLeft;
  }
}

/**
 * 切换工作台操作模式 (案例预览模式 vs 代码测试模式)
 */
function initBlockModeController() {
  if (!els.blockModeView || !els.blockCanvasPane) return;
  blockEditor = createBlockEditor({
    workspaceEl: els.workspaceEl,
    sidePanelEl: els.sidePanelEl,
    blockSideEl: els.blockModeView,
    canvasPaneEl: els.blockCanvasPane,
    splitterEl: els.blockSplitter,
    exportModalEl: els.blkExportModal,
    highlightPython,
    onRunPython: async (pyCode, compName) => {
      const isEn = getLanguage() === LANG_EN;
      await executeCurrentCode(
        isEn ? `Modeling ${compName}...` : `正在进行 Manifold-3D 实体造型 (${compName})...`,
        pyCode,
        compName
      );
    },
    onPushToCodeMode: (pyCode, compName, fromBlock = true) => {
      if (fromBlock && codeSyncState === 'detached_code_draft') {
        els.blkSyncBanner?.classList.remove('hidden');
        switchMode('editor');
        return;
      }
      els.codeEditor.value = pyCode;
      codeSyncState = fromBlock ? 'synced_from_block' : 'manual';
      els.blkSyncBanner?.classList.add('hidden');
      updateCodeHighlight();
      refreshParameterPanel();
      switchMode('editor');
      updateStatus(`已将积木生成脚本 (${compName}) 推送到代码测试模式`, 'info');
    },
    onViewportResize: () => onWindowResize(),
    onLog: (msg, level) => updateStatus(msg, level || 'info')
  });
}

function switchMode(mode) {
  const prevMode = currentMode;
  currentMode = mode;
  els.btnModePreview?.classList.toggle('active', mode === 'preview');
  els.btnModeEditor?.classList.toggle('active', mode === 'editor');
  els.btnModeBlock?.classList.toggle('active', mode === 'block');

  els.previewModeView?.classList.toggle('hidden', mode !== 'preview');
  els.editorModeView?.classList.toggle('hidden', mode !== 'editor');
  els.blockModeView?.classList.toggle('hidden', mode !== 'block');

  els.workspaceEl?.classList.toggle('is-block-mode', mode === 'block');
  if (mode !== 'block') {
    els.workspaceEl?.classList.remove('blk-viewport-collapsed');
    els.sidePanelEl?.classList.remove('blk-side-collapsed');
  }

  if (blockEditor) {
    blockEditor.setActive(mode === 'block');
  }

  if (mode === 'editor') {
    if (prevMode === 'block' && blockEditor && blockEditor.hasUpdatesSincePush()) {
      if (codeSyncState === 'synced_from_block') {
        const res = blockEditor.getGeneratedPython();
        if (res.code) {
          els.codeEditor.value = res.code;
          blockEditor.markPushed();
          refreshParameterPanel();
        }
      } else if (codeSyncState === 'detached_code_draft') {
        els.blkSyncBanner?.classList.remove('hidden');
      }
    }
    updateCodeHighlight();
  }

  setTimeout(() => onWindowResize(), 60);
}

/**
 * 提取构件纯中文短标题（优先 manifest.short_title，兼容旧 manifest.title）
 */
function getItemShortTitle(item) {
  if (!item) return '';
  if (typeof item.short_title === 'string' && item.short_title.trim()) {
    return item.short_title.trim();
  }
  const rawTitle = (item.title || '').trim();
  const name = (item.name || '').trim();
  if (!rawTitle || rawTitle === name) return '';
  if (name) {
    const suffix = ` (${name})`;
    if (rawTitle.endsWith(suffix)) {
      return rawTitle.slice(0, -suffix.length).trim();
    }
    const prefix = `${name} (`;
    if (rawTitle.startsWith(prefix) && rawTitle.endsWith(')')) {
      return rawTitle.slice(prefix.length, -1).trim();
    }
  }
  return rawTitle;
}

/**
 * 统一构件搜索匹配（支持中文名、英文脚本名、描述、分类、目录路径）
 */
function matchesScriptQuery(item, query) {
  if (!query) return true;
  const shortTitle = getItemShortTitle(item);
  const catEn = item.category ? (CATEGORY_NAMES_EN[item.category] || '') : '';
  return (
    (shortTitle && shortTitle.toLowerCase().includes(query)) ||
    (item.name && item.name.toLowerCase().includes(query)) ||
    (item.title && item.title.toLowerCase().includes(query)) ||
    (item.description && item.description.toLowerCase().includes(query)) ||
    (item.category && item.category.toLowerCase().includes(query)) ||
    (catEn && catEn.toLowerCase().includes(query)) ||
    (item.id && item.id.toLowerCase().includes(query))
  );
}

/**
 * 获取当前语言下的构件展示名（中文优先 short_title，英文优先脚本名）
 */
function getItemDisplayLabel(item, isEn = getLanguage() === LANG_EN) {
  if (!item) return '';
  const shortTitle = getItemShortTitle(item);
  if (isEn) return item.name || shortTitle || '';
  return shortTitle || item.title || item.name || '';
}

/**
 * 构造构件悬浮提示：中文名 / 脚本名 / 描述
 */
function buildItemTooltip(item) {
  if (!item) return '';
  const shortTitle = getItemShortTitle(item);
  const lines = [];
  if (shortTitle) lines.push(shortTitle);
  if (item.name && item.name !== shortTitle) lines.push(item.name);
  if (item.description && item.description !== shortTitle) lines.push(item.description);
  return lines.join('\n');
}

/**
 * 刷新预览模式底部构件信息卡
 */
function updatePreviewInfoCard(item) {
  if (!item) return;
  const isEn = getLanguage() === LANG_EN;
  const shortTitle = getItemShortTitle(item);
  if (els.previewCompTitle) {
    els.previewCompTitle.textContent = isEn ? (item.name || shortTitle) : (shortTitle || item.title || item.name);
    els.previewCompTitle.title = item.name || shortTitle || '';
  }
  if (els.previewCompMeta) {
    const displayCat = (isEn && CATEGORY_NAMES_EN[item.category]) ? CATEGORY_NAMES_EN[item.category] : (item.category || '');
    const desc = item.description || item.filename || item.name || '';
    const metaText = [displayCat, desc].filter(Boolean).join(' · ');
    els.previewCompMeta.textContent = metaText;
    els.previewCompMeta.title = metaText;
  }
}

/**
 * 异步加载 pyscripts 全库构件资产清单 (严格过滤原厂系统脚本)
 */
async function initScriptCatalog() {
  try {
    const resp = await fetch('./public/pyscripts_manifest.json?v=20261228_09');
    if (resp.ok) {
      const rawList = await resp.json();
      // 彻底排除原厂系统脚本 (system_defaults)
      allScriptCatalog = rawList.filter(item => {
        const p = (item.path || '').toLowerCase();
        const c = (item.category || '').toLowerCase();
        const id = (item.id || '').toLowerCase();
        return !p.includes('system_defaults') && !c.includes('原厂系统库') && !c.includes('system_defaults') && !id.startsWith('sys_');
      });
      updateStatus(t('status_catalog_loaded', { count: allScriptCatalog.length }), 'info');
    } else {
      throw new Error(`HTTP ${resp.status}`);
    }
  } catch (e) {
    console.warn('获取 pyscripts_manifest 失败，使用内置经典构件预设:', e);
    allScriptCatalog = PRESET_SCRIPTS.map(p => ({
      id: p.id,
      name: p.id,
      short_title: p.name,
      title: `${p.name} (${p.id})`,
      category: p.category,
      code: p.code,
      description: p.description
    }));
  }

  renderScriptDropdown();
  renderScriptTree();
}

/**
 * 渲染左侧构件树状目录 (按分类分组、折叠展开、搜索即时过滤、点击即看外形)
 */
function renderScriptTree(filterText = '') {
  if (!els.scriptTreeContainer) return;
  const query = filterText.trim().toLowerCase();
  els.scriptTreeContainer.innerHTML = '';
  const isEn = getLanguage() === LANG_EN;

  const filtered = allScriptCatalog.filter(item => matchesScriptQuery(item, query));

  if (filtered.length === 0) {
    const tip = document.createElement('div');
    tip.className = 'md-empty-tip';
    tip.textContent = t('preview_empty_tree');
    els.scriptTreeContainer.appendChild(tip);
    return;
  }

  // 按分类分组
  const groups = {};
  for (let item of filtered) {
    let cat = item.category || '99 其他构件 (Others)';
    if (!groups[cat]) groups[cat] = [];
    groups[cat].push(item);
  }

  const categoryKeys = Object.keys(groups).sort((a, b) => a.localeCompare(b, 'zh-Hans-CN', { numeric: true }));

  categoryKeys.forEach((cat, index) => {
    const items = groups[cat];
    let displayCat = cat;
    if (isEn && CATEGORY_NAMES_EN[cat]) {
      displayCat = CATEGORY_NAMES_EN[cat];
    }

    const groupEl = document.createElement('div');
    groupEl.className = 'tree-group';

    const headerEl = document.createElement('div');
    headerEl.className = 'tree-group-header';

    const leftEl = document.createElement('div');
    leftEl.className = 'tree-group-left';

    const arrowEl = document.createElement('span');
    arrowEl.className = 'tree-arrow';
    arrowEl.textContent = '▶';

    const titleEl = document.createElement('span');
    titleEl.className = 'tree-group-title';
    titleEl.textContent = displayCat;

    leftEl.appendChild(arrowEl);
    leftEl.appendChild(titleEl);

    const badgeEl = document.createElement('span');
    badgeEl.className = 'tree-badge';
    badgeEl.textContent = items.length;

    headerEl.appendChild(leftEl);
    headerEl.appendChild(badgeEl);

    const childrenEl = document.createElement('div');
    childrenEl.className = 'tree-group-children';

    // 默认展开首个分组，或者当处于搜索过滤状态时全部展开
    const shouldExpand = (query.length > 0) || (index === 0) || (currentScriptItem && items.some(i => i.id === currentScriptItem.id));
    if (shouldExpand) {
      arrowEl.classList.add('expanded');
      childrenEl.classList.add('expanded');
    }

    headerEl.addEventListener('click', () => {
      const isExpanded = childrenEl.classList.toggle('expanded');
      arrowEl.classList.toggle('expanded', isExpanded);
    });

    items.forEach(item => {
      const itemEl = document.createElement('div');
      itemEl.className = 'tree-item';
      itemEl.dataset.id = item.id;

      if (currentScriptItem && (currentScriptItem.id === item.id || currentScriptItem.name === item.name)) {
        itemEl.classList.add('selected');
      }

      const shortTitle = getItemShortTitle(item);
      const primaryEl = document.createElement('span');
      primaryEl.className = 'tree-item-title';
      primaryEl.textContent = isEn ? item.name : (shortTitle || item.name);

      const secondaryEl = document.createElement('span');
      secondaryEl.className = 'tree-item-name';
      secondaryEl.textContent = isEn ? (shortTitle || '') : item.name;

      itemEl.title = buildItemTooltip(item);
      itemEl.appendChild(primaryEl);
      if (secondaryEl.textContent) {
        itemEl.appendChild(secondaryEl);
      }

      // 单击叶子节点：立即加载该脚本并在视口中显示对应的外形！
      itemEl.addEventListener('click', async () => {
        if (isRendering) return; // 正在造型中时防重复触发
        // 清除其余节点的选中态
        document.querySelectorAll('.tree-item.selected').forEach(el => el.classList.remove('selected'));
        itemEl.classList.add('selected');

        await loadScriptById(item.id);
      });

      childrenEl.appendChild(itemEl);
    });

    groupEl.appendChild(headerEl);
    groupEl.appendChild(childrenEl);
    els.scriptTreeContainer.appendChild(groupEl);
  });
}

/**
 * 更新树视图中指定构件节点的选中高亮状态
 */
function updateTreeSelection(selectedId) {
  if (!els.scriptTreeContainer) return;
  const items = els.scriptTreeContainer.querySelectorAll('.tree-item');
  items.forEach(el => {
    if (el.dataset.id === selectedId) {
      el.classList.add('selected');
      // 展开父目录
      const parentGroup = el.closest('.tree-group');
      if (parentGroup) {
        parentGroup.querySelector('.tree-arrow')?.classList.add('expanded');
        parentGroup.querySelector('.tree-group-children')?.classList.add('expanded');
      }
    } else {
      el.classList.remove('selected');
    }
  });
}

/**
 * 渲染构件下拉菜单 (按分类 optgroup 分组，支持关键字过滤与中英双语标签)
 */
function renderScriptDropdown(filterText = '') {
  const query = filterText.trim().toLowerCase();
  els.presetSelect.innerHTML = '';
  const isEn = getLanguage() === LANG_EN;

  const filtered = allScriptCatalog.filter(item => matchesScriptQuery(item, query));

  if (filtered.length === 0) {
    const opt = document.createElement('option');
    opt.value = '';
    opt.textContent = t('select_no_match');
    els.presetSelect.appendChild(opt);
    return;
  }

  // 按类别分组
  const groups = {};
  for (let item of filtered) {
    let cat = item.category || '99 其他构件 (Others)';
    if (isEn && CATEGORY_NAMES_EN[cat]) {
      cat = CATEGORY_NAMES_EN[cat];
    }
    if (!groups[cat]) groups[cat] = [];
    groups[cat].push(item);
  }

  for (let cat of Object.keys(groups).sort((a, b) => a.localeCompare(b, 'zh-Hans-CN', { numeric: true }))) {
    const grp = document.createElement('optgroup');
    grp.label = `${cat} (${groups[cat].length})`;
    for (let item of groups[cat]) {
      const opt = document.createElement('option');
      opt.value = item.id;
      const shortTitle = getItemShortTitle(item);
      if (isEn) {
        opt.textContent = shortTitle && shortTitle !== item.name ? `${item.name} (${shortTitle})` : item.name;
      } else {
        opt.textContent = shortTitle ? `${shortTitle} (${item.name})` : (item.title || item.name);
      }
      grp.appendChild(opt);
    }
    els.presetSelect.appendChild(grp);
  }

  // 保持当前选中的构件处于选中状态
  if (currentScriptItem && filtered.some(i => i.id === currentScriptItem.id)) {
    els.presetSelect.value = currentScriptItem.id;
  } else if (filtered.length > 0) {
    els.presetSelect.value = filtered[0].id;
  }
}

/**
 * 加载初始构件 (默认加载经典 90度长半径无缝对焊弯头)
 */
async function loadInitialScript() {
  const defaultItem = allScriptCatalog.find(i => i.name === 'ELBOW_90' || i.id === 'ELBOW_90') || allScriptCatalog[0];
  if (defaultItem) {
    currentScriptItem = defaultItem;
    if (els.presetSelect) els.presetSelect.value = defaultItem.id;
    updatePreviewInfoCard(defaultItem);
    updateTreeSelection(defaultItem.id);
  }
  if (currentMode === 'block' && blockEditor) {
    const gen = blockEditor.getGeneratedPython();
    if (gen?.code && els.codeEditor && !els.codeEditor.value.trim()) {
      els.codeEditor.value = gen.code;
      codeSyncState = 'synced_from_block';
      blockEditor.markPushed();
      updateCodeHighlight();
      refreshParameterPanel();
    }
    await blockEditor.runCurrentGraph();
    return;
  }
  if (defaultItem) {
    await loadScriptById(defaultItem.id);
  }
}

/**
 * 根据 ID 加载指定构件脚本代码并执行建模
 */
async function loadScriptById(scriptId) {
  const item = allScriptCatalog.find(i => i.id === scriptId || i.name === scriptId) || allScriptCatalog[0];
  if (!item) return;

  currentScriptItem = item;
  currentParams = {}; // 重置参数表

  // 更新预览模式信息卡
  updatePreviewInfoCard(item);
  if (els.presetSelect) {
    els.presetSelect.value = item.id;
  }

  // 同步高亮树中对应选中项
  updateTreeSelection(item.id);

  // 立即显示加载遮罩 (点击即出 Loading)，留出微任务重绘时间让 Loading 动画优先渲染
  const isEn = getLanguage() === LANG_EN;
  const compLabel = getItemDisplayLabel(item, isEn);
  showLoading(isEn ? `Loading ${compLabel}...` : `正在载入构件 ${compLabel}...`);
  await new Promise(r => requestAnimationFrame(() => setTimeout(r, 20)));

  try {
    if (item.code) {
      els.codeEditor.value = item.code.trim();
    } else if (item.path) {
      updateStatus(t('status_reading_script', { name: compLabel }), 'info');
      const fetchPath = item.path.startsWith('./') ? item.path : `./${item.path}`;
      const resp = await fetch(fetchPath);
      if (!resp.ok) throw new Error(`加载脚本失败: HTTP ${resp.status}`);
      const code = await resp.text();
      els.codeEditor.value = code.trim();
    }
    updateCodeHighlight();
    refreshParameterPanel();
    await executeCurrentCode(isEn ? `Modeling ${compLabel}...` : `正在进行 Manifold-3D 实体造型 (${compLabel})...`);
  } catch (err) {
    console.error('加载构件脚本失败:', err);
    updateStatus(t('status_model_error', { msg: err.message }), 'error');
  } finally {
    hideLoading();
  }
}

/**
 * 初始化 Three.js 三维视口 (正交工程投影 Orthographic + 无惯性阻尼 No Damping + 无网格 No Grid)
 */
function initThreeViewport() {
  const width = els.viewportContainer.clientWidth || 800;
  const height = els.viewportContainer.clientHeight || 600;
  const aspect = width / height;

  scene = new THREE.Scene();
  scene.background = new THREE.Color(0xf8fafc); // CAD 纯净浅色工程背景底色 (Slate-50)

  // 正交相机 (OrthographicCamera)：保证真实工程 1:1 投影，平行线绝不汇聚，消除透视畸变
  const frustumSize = 400;
  camera = new THREE.OrthographicCamera(
    -frustumSize * aspect / 2,
    frustumSize * aspect / 2,
    frustumSize / 2,
    -frustumSize / 2,
    -50000,
    50000
  );
  camera.up.set(0, 0, 1); // CAD Z 轴朝上
  camera.position.set(400, -400, 400);

  renderer = new THREE.WebGLRenderer({
    antialias: true,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance'
  });
  renderer.setSize(width, height);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.1;

  els.viewportContainer.appendChild(renderer.domElement);

  // OrbitControls: 禁用惯性阻尼 (enableDamping = false)，停手即止，精准 CAD 工业手感
  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = false;
  controls.screenSpacePanning = true;
  controls.target.set(0, 0, 0);
  controls.update();

  const ambientLight = new THREE.AmbientLight(0xffffff, 0.8);
  scene.add(ambientLight);

  const hemiLight = new THREE.HemisphereLight(0xffffff, 0x94a3b8, 0.6);
  scene.add(hemiLight);

  const mainLight = new THREE.DirectionalLight(0xffffff, 0.7);
  mainLight.position.set(300, -200, 400);
  scene.add(mainLight);

  const fillLight = new THREE.DirectionalLight(0xe2e8f0, 0.45);
  fillLight.position.set(-300, 200, 200);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0xffffff, 0.25);
  rimLight.position.set(0, 0, -300);
  scene.add(rimLight);

  // 无网格 (No Grid)：严格遵循用户需求，不添加任何背景网格；原点不再叠加坐标轴，改由左下角屏幕固定 XYZ 坐标轴指示器常显
  modelGroup = new THREE.Group();
  scene.add(modelGroup);

  initAxisGizmoOverlay();
  measureController = new ViewportMeasureController({
    THREE,
    scene,
    camera,
    canvasEl: renderer.domElement,
    overlayEl: els.measureOverlay,
    hintEl: els.measureHint,
    onChange: (st) => {
      if (els.btnMeasure) els.btnMeasure.classList.toggle('active', st.active);
    }
  });
  controls.addEventListener('change', updateAxisGizmo);
  controls.addEventListener('change', () => {
    if (measureController) measureController.updateLabels();
  });

  if (typeof ResizeObserver !== 'undefined' && els.viewportContainer) {
    viewportResizeObserver = new ResizeObserver(() => {
      onWindowResize();
    });
    viewportResizeObserver.observe(els.viewportContainer);
  }
  window.addEventListener('resize', onWindowResize);
  animate();
}

/**
 * 初始化视口左下角实时 XYZ 坐标轴 2D 叠加画布
 */
function initAxisGizmoOverlay() {
  if (typeof document === 'undefined' || !els.viewportContainer) return;
  axisGizmoCanvas = els.axisGizmoCanvas || document.getElementById('axis-gizmo-canvas');
  if (!axisGizmoCanvas) {
    axisGizmoCanvas = document.createElement('canvas');
    axisGizmoCanvas.id = 'axis-gizmo-canvas';
    axisGizmoCanvas.className = 'md-axis-gizmo-canvas';
    axisGizmoCanvas.setAttribute('aria-hidden', 'true');
    els.viewportContainer.appendChild(axisGizmoCanvas);
    els.axisGizmoCanvas = axisGizmoCanvas;
  }
  axisGizmoCtx = axisGizmoCanvas.getContext('2d');
  resizeAxisGizmoCanvas();
  updateAxisGizmo();
  if (measureController) measureController.updateLabels();
}

function resizeAxisGizmoCanvas() {
  if (!axisGizmoCanvas || !axisGizmoCtx) return;
  const cssW = axisGizmoCanvas.clientWidth || 136;
  const cssH = axisGizmoCanvas.clientHeight || 136;
  const dpr = Math.min((typeof window !== 'undefined' && window.devicePixelRatio) || 1, 2);
  const targetW = Math.max(1, Math.round(cssW * dpr));
  const targetH = Math.max(1, Math.round(cssH * dpr));
  if (axisGizmoCanvas.width !== targetW || axisGizmoCanvas.height !== targetH) {
    axisGizmoCanvas.width = targetW;
    axisGizmoCanvas.height = targetH;
  }
  axisGizmoCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function updateAxisGizmo() {
  if (!axisGizmoCanvas || !axisGizmoCtx || !camera) return;
  const cssW = axisGizmoCanvas.clientWidth || 136;
  const cssH = axisGizmoCanvas.clientHeight || 136;
  axisGizmoCtx.clearRect(0, 0, cssW, cssH);
  drawAxisGizmoOnCanvas(axisGizmoCtx, { width: cssW, height: cssH }, camera, {
    marginFrac: 0.36,
    lenFrac: 0.62
  });
}

function onWindowResize() {
  if (!els.viewportContainer) return;
  const width = els.viewportContainer.clientWidth;
  const height = els.viewportContainer.clientHeight;
  if (width === 0 || height === 0) return;

  const aspect = width / height;
  const currentHeight = camera.top - camera.bottom;
  camera.left = -currentHeight * aspect / 2;
  camera.right = currentHeight * aspect / 2;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);
  resizeAxisGizmoCanvas();
  updateAxisGizmo();
}

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
  updateAxisGizmo();
}

/**
 * 绑定界面各类操作按钮与交互事件 (纯文本，无图标)
 */
function bindUIEvents() {
  // 双模式切换事件 (案例预览模式 vs 代码测试模式)
  if (els.btnModePreview) {
    els.btnModePreview.addEventListener('click', () => switchMode('preview'));
  }
  if (els.btnModeEditor) {
    els.btnModeEditor.addEventListener('click', () => switchMode('editor'));
  }
  if (els.btnModeBlock) {
    els.btnModeBlock.addEventListener('click', () => switchMode('block'));
  }
  if (els.btnSyncKeep) {
    els.btnSyncKeep.addEventListener('click', () => {
      els.blkSyncBanner?.classList.add('hidden');
      blockEditor?.markPushed();
    });
  }
  if (els.btnSyncOverwrite) {
    els.btnSyncOverwrite.addEventListener('click', () => {
      if (!blockEditor) return;
      const res = blockEditor.getGeneratedPython();
      els.codeEditor.value = res.code;
      codeSyncState = 'synced_from_block';
      blockEditor.markPushed();
      els.blkSyncBanner?.classList.add('hidden');
      updateCodeHighlight();
      refreshParameterPanel();
      updateStatus('已用当前积木代码覆盖代码编辑器', 'info');
    });
  }
  if (els.btnSyncBackup) {
    els.btnSyncBackup.addEventListener('click', () => {
      const blob = new Blob([els.codeEditor.value || ''], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'manual_draft_backup.py';
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    });
  }

  // 案例树状视图操作
  if (els.treeSearch) {
    let treeSearchTimer = null;
    els.treeSearch.addEventListener('input', e => {
      clearTimeout(treeSearchTimer);
      treeSearchTimer = setTimeout(() => {
        renderScriptTree(e.target.value);
      }, 200);
    });
  }
  if (els.btnTreeCollapse) {
    els.btnTreeCollapse.addEventListener('click', () => {
      if (!els.scriptTreeContainer) return;
      els.scriptTreeContainer.querySelectorAll('.tree-group-children').forEach(c => c.classList.remove('expanded'));
      els.scriptTreeContainer.querySelectorAll('.tree-arrow').forEach(a => a.classList.remove('expanded'));
    });
  }
  if (els.btnTreeExpand) {
    els.btnTreeExpand.addEventListener('click', () => {
      if (!els.scriptTreeContainer) return;
      els.scriptTreeContainer.querySelectorAll('.tree-group-children').forEach(c => c.classList.add('expanded'));
      els.scriptTreeContainer.querySelectorAll('.tree-arrow').forEach(a => a.classList.add('expanded'));
    });
  }
  if (els.btnSwitchToEdit) {
    els.btnSwitchToEdit.addEventListener('click', () => {
      switchMode('editor');
    });
  }

  els.presetSelect.addEventListener('change', () => {
    if (els.presetSelect.value) {
      loadScriptById(els.presetSelect.value);
    }
  });

  els.btnRun.addEventListener('click', () => {
    executeCurrentCode();
  });

  if (els.btnRunToolbar) {
    els.btnRunToolbar.addEventListener('click', () => {
      if (currentMode === 'block' && blockEditor) {
        blockEditor.runCurrentGraph();
      } else {
        executeCurrentCode();
      }
    });
  }

  els.btnReset.addEventListener('click', () => {
    if (currentScriptItem) {
      loadScriptById(currentScriptItem.id);
    } else if (els.presetSelect.value) {
      loadScriptById(els.presetSelect.value);
    }
  });

  window.addEventListener('keydown', e => {
    if (e.key === 'F5' || (e.ctrlKey && e.key === 'Enter')) {
      e.preventDefault();
      if (currentMode === 'block' && blockEditor) {
        blockEditor.runCurrentGraph();
      } else {
        executeCurrentCode();
      }
    }
  });

  // 代码编辑器输入与滚动同步，支持彩色语法高亮与 Tab 缩进
  if (els.codeEditor) {
    els.codeEditor.addEventListener('scroll', () => {
      if (els.codeBackdrop) {
        els.codeBackdrop.scrollTop = els.codeEditor.scrollTop;
        els.codeBackdrop.scrollLeft = els.codeEditor.scrollLeft;
      }
    });

    els.codeEditor.addEventListener('keydown', e => {
      if (e.key === 'Tab') {
        e.preventDefault();
        const start = els.codeEditor.selectionStart;
        const end = els.codeEditor.selectionEnd;
        const val = els.codeEditor.value;

        if (!e.shiftKey) {
          // 插入 4 个空格缩进
          els.codeEditor.value = val.substring(0, start) + '    ' + val.substring(end);
          els.codeEditor.selectionStart = els.codeEditor.selectionEnd = start + 4;
        } else {
          // Shift+Tab 反向减少 4 个空格缩进
          const lineStart = val.lastIndexOf('\n', start - 1) + 1;
          if (val.substr(lineStart, 4) === '    ') {
            els.codeEditor.value = val.substring(0, lineStart) + val.substring(lineStart + 4);
            els.codeEditor.selectionStart = els.codeEditor.selectionEnd = Math.max(lineStart, start - 4);
          }
        }
        updateCodeHighlight();
        refreshParameterPanel();
      }
    });

    let codeChangeTimer = null;
    els.codeEditor.addEventListener('input', () => {
      if (codeSyncState === 'synced_from_block') {
        codeSyncState = 'detached_code_draft';
      }
      updateCodeHighlight();
      clearTimeout(codeChangeTimer);
      codeChangeTimer = setTimeout(() => {
        refreshParameterPanel();
      }, 400);
    });
  }

  if (els.btnFit) {
    els.btnFit.addEventListener('click', () => fitViewToModel());
  }

  const viewBtns = [
    { btn: els.btnIso, preset: 'iso' },
    { btn: els.btnTop, preset: 'top' },
    { btn: els.btnFront, preset: 'front' },
    { btn: els.btnSide, preset: 'side' }
  ];

  viewBtns.forEach(({ btn, preset }) => {
    if (!btn) return;
    btn.addEventListener('click', () => {
      viewBtns.forEach(v => v.btn?.classList.remove('active'));
      btn.classList.add('active');
      setViewPreset(preset);
    });
  });

  // 当用户在画布上手动旋转视口时，如果偏离了预设正交方向，自动清除分段按钮选中态
  if (controls) {
    controls.addEventListener('start', () => {
      viewBtns.forEach(v => v.btn?.classList.remove('active'));
    });
  }

  els.renderModeSelect.addEventListener('change', () => {
    renderMode = els.renderModeSelect.value;
    updateModelRenderMode();
  });

  if (els.btnGridToggle) {
    els.btnGridToggle.addEventListener('click', () => {
      const grid = scene.getObjectByName('CAD_GRID');
      if (grid) grid.visible = !grid.visible;
    });
  }

  if (els.btnClearLog) {
    els.btnClearLog.addEventListener('click', () => {
      if (els.logList) els.logList.innerHTML = '';
      updateStatus(t('status_log_cleared'), 'info');
    });
  }

  if (els.btnToggleLog) {
    els.btnToggleLog.addEventListener('click', () => {
      if (els.logPanel) {
        const isCollapsed = els.logPanel.classList.toggle('collapsed');
        els.btnToggleLog.textContent = isCollapsed ? t('btn_toggle_expand') : t('btn_toggle_collapse');
        setTimeout(() => {
          onWindowResize();
        }, 160);
      }
    });
  }

  if (els.btnLangZh) {
    els.btnLangZh.addEventListener('click', () => setLanguage(LANG_ZH));
  }
  if (els.btnLangEn) {
    els.btnLangEn.addEventListener('click', () => setLanguage(LANG_EN));
  }

  // Round 7: 测量按钮、日志复制、左侧栏宽度拖拽、帮助弹窗
  if (els.btnMeasure) {
    els.btnMeasure.addEventListener('click', () => {
      if (measureController) measureController.toggle();
    });
  }
  if (els.btnMeasureClear) {
    els.btnMeasureClear.addEventListener('click', () => {
      if (measureController) measureController.clearMeasurements();
    });
  }
  if (els.btnCopyLog) {
    els.btnCopyLog.addEventListener('click', async () => {
      const text = (els.logList?.innerText || '').trim();
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
      } catch {
        const ta = document.createElement('textarea');
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
      }
      const orig = els.btnCopyLog.textContent;
      els.btnCopyLog.textContent = '已复制 ✓';
      setTimeout(() => { els.btnCopyLog.textContent = orig; }, 1400);
    });
  }
  initSideSplitter();
  initHelpModal();

  // 关于弹窗交互
  if (els.btnAbout && els.aboutModal) {
    els.btnAbout.addEventListener('click', () => openAboutModal());
    els.aboutModal.addEventListener('click', (ev) => {
      if (ev.target === els.aboutModal) closeAboutModal();
    });
    document.addEventListener('keydown', (ev) => {
      if (ev.key === 'Escape' && !els.aboutModal.classList.contains('hidden')) closeAboutModal();
    });
  }
  if (els.btnAboutClose) els.btnAboutClose.addEventListener('click', closeAboutModal);
  if (els.btnAboutCloseX) els.btnAboutCloseX.addEventListener('click', closeAboutModal);

  onLanguageChange(lang => {
    applyLanguage(lang);
  });

}

/**
 * 应用双语本地化翻译至全站界面元素
 */
function openAboutModal() {
  if (!els.aboutModal) return;
  els.aboutModal.classList.remove('hidden');
  if (els.btnAboutCloseX) els.btnAboutCloseX.focus();
}

function closeAboutModal() {
  if (!els.aboutModal) return;
  els.aboutModal.classList.add('hidden');
  if (els.btnAbout) els.btnAbout.focus();
}

function applyLanguage(lang) {
  // 切换语言按钮高亮
  if (lang === LANG_ZH) {
    els.btnLangZh?.classList.add('active');
    els.btnLangEn?.classList.remove('active');
  } else {
    els.btnLangZh?.classList.remove('active');
    els.btnLangEn?.classList.add('active');
  }

  // 顶部标题
  if (els.brandTitle) els.brandTitle.textContent = t('app_title');
  if (els.btnHelp) {
    els.btnHelp.textContent = t('btn_help');
    els.btnHelp.title = t('btn_help_tip');
  }
  if (els.btnMeasure) {
    els.btnMeasure.textContent = t('btn_measure');
    els.btnMeasure.title = t('btn_measure_tip');
  }
  if (els.btnMeasureClear) {
    els.btnMeasureClear.textContent = t('btn_measure_clear');
    els.btnMeasureClear.title = t('btn_measure_clear_tip');
  }
  if (els.btnCopyLog) {
    els.btnCopyLog.textContent = t('btn_copy_log');
    els.btnCopyLog.title = t('btn_copy_log_tip');
  }

  if (els.btnAbout) {
    els.btnAbout.textContent = t('about_btn');
    els.btnAbout.title = t('about_btn_tip');
  }
  if (els.aboutTitle) els.aboutTitle.textContent = t('about_title');
  if (els.aboutSubtitle) els.aboutSubtitle.textContent = t('about_subtitle');
  if (els.aboutVersion) els.aboutVersion.textContent = t('about_version');
  if (els.aboutDesc) els.aboutDesc.textContent = t('about_desc');
  if (els.aboutLblHome) els.aboutLblHome.textContent = t('about_lbl_home');
  if (els.aboutLblGitee) els.aboutLblGitee.textContent = t('about_lbl_gitee');
  if (els.aboutLblLicense) els.aboutLblLicense.textContent = t('about_lbl_license');
  if (els.aboutLblFeedback) els.aboutLblFeedback.textContent = t('about_lbl_feedback');
  if (els.aboutLblDownloads) els.aboutLblDownloads.textContent = t('about_lbl_downloads');
  if (els.aboutDlGithub) els.aboutDlGithub.textContent = t('about_dl_github');
  if (els.aboutDlBaidu) els.aboutDlBaidu.textContent = t('about_dl_baidu');
  if (els.aboutDlGitee) els.aboutDlGitee.textContent = t('about_dl_gitee');
  if (els.aboutSponsorTitle) els.aboutSponsorTitle.textContent = t('about_sponsor_title');
  if (els.aboutSponsorDesc) els.aboutSponsorDesc.textContent = t('about_sponsor_desc');
  if (els.aboutQrCap) els.aboutQrCap.textContent = t('about_qr_cap');
  if (els.aboutAfdian) els.aboutAfdian.textContent = t('about_afdian');
  if (els.aboutSponsorNote) els.aboutSponsorNote.textContent = t('about_sponsor_note');
  if (els.aboutCopyright) els.aboutCopyright.textContent = t('about_copyright');

  // 双模式切换分段按钮
  if (els.btnModePreview) {
    els.btnModePreview.textContent = t('mode_preview');
    els.btnModePreview.title = t('mode_preview_tip');
  }
  if (els.btnModeEditor) {
    els.btnModeEditor.textContent = t('mode_editor');
    els.btnModeEditor.title = t('mode_editor_tip');
  }
  if (els.btnModeBlock) {
    els.btnModeBlock.textContent = t('mode_block');
    els.btnModeBlock.title = t('mode_block_tip');
  }
  if (els.blkSyncMsg) els.blkSyncMsg.textContent = t('blk_sync_msg');
  if (els.btnSyncKeep) els.btnSyncKeep.textContent = t('blk_sync_keep');
  if (els.btnSyncOverwrite) els.btnSyncOverwrite.textContent = t('blk_sync_overwrite');
  if (els.btnSyncBackup) els.btnSyncBackup.textContent = t('blk_sync_backup');

  // 积木模式左栏 4 标签与 Python 浏览双语文案
  const setTxt = (id, key) => { const el = document.getElementById(id); if (el) el.textContent = t(key); };
  setTxt('blk-tab-palette', 'blk_tab_palette');
  setTxt('blk-tab-python', 'blk_tab_python');
  setTxt('blk-tab-inspector', 'blk_tab_inspector');
  const diagTab = document.getElementById('blk-tab-diagnostics');
  if (diagTab) {
    const badge = document.getElementById('blk-diag-badge');
    diagTab.textContent = `${t('blk_tab_diagnostics')} `;
    if (badge) diagTab.appendChild(badge);
  }
  setTxt('blk-py-copy', 'blk_py_copy');
  setTxt('blk-py-edit', 'blk_py_edit');
  blockEditor?.refreshLanguage?.();

  // 案例树状视图
  if (els.treeSearch) {
    els.treeSearch.placeholder = t('tree_search_placeholder');
    els.treeSearch.title = t('tree_search_title');
  }
  if (els.btnTreeCollapse) {
    els.btnTreeCollapse.textContent = t('btn_tree_collapse');
    els.btnTreeCollapse.title = t('btn_tree_collapse_tip');
  }
  if (els.btnTreeExpand) {
    els.btnTreeExpand.textContent = t('btn_tree_expand');
    els.btnTreeExpand.title = t('btn_tree_expand_tip');
  }
  if (els.btnSwitchToEdit) {
    els.btnSwitchToEdit.textContent = t('btn_switch_to_edit');
    els.btnSwitchToEdit.title = t('btn_switch_to_edit_tip');
  }

  // 代码编辑模式面板控件
  if (els.btnRun) {
    els.btnRun.textContent = t('btn_run');
    els.btnRun.title = t('btn_run_tip');
  }
  if (els.btnRunToolbar) {
    els.btnRunToolbar.textContent = t('btn_run');
    els.btnRunToolbar.title = t('btn_run_tip');
  }
  if (els.btnReset) {
    els.btnReset.textContent = t('btn_reset');
    els.btnReset.title = t('btn_reset_tip');
  }
  if (els.presetSelect) {
    els.presetSelect.title = t('select_preset_title');
  }
  if (els.lblCode) els.lblCode.textContent = t('section_code');
  if (els.codeEditor) els.codeEditor.placeholder = t('code_placeholder');
  if (els.lblParams) els.lblParams.textContent = t('section_params');

  // 刷新构件下拉、构件树与预览信息卡的多语言显示
  renderScriptDropdown();
  renderScriptTree(els.treeSearch ? els.treeSearch.value : '');
  if (currentScriptItem) updatePreviewInfoCard(currentScriptItem);

  // 视口工具栏分段按钮
  if (els.btnIso) { els.btnIso.textContent = t('view_iso'); els.btnIso.title = t('view_iso_tip'); }
  if (els.btnTop) { els.btnTop.textContent = t('view_top'); els.btnTop.title = t('view_top_tip'); }
  if (els.btnFront) { els.btnFront.textContent = t('view_front'); els.btnFront.title = t('view_front_tip'); }
  if (els.btnSide) { els.btnSide.textContent = t('view_side'); els.btnSide.title = t('view_side_tip'); }
  if (els.btnFit) { els.btnFit.textContent = t('view_fit'); els.btnFit.title = t('view_fit_tip'); }

  // 渲染模式下拉
  if (els.renderModeSelect) {
    els.renderModeSelect.title = t('render_mode_tip');
    const opts = els.renderModeSelect.options;
    if (opts.length >= 3) {
      opts[0].textContent = t('render_shaded_edges');
      opts[1].textContent = t('render_shaded');
      opts[2].textContent = t('render_wireframe');
    }
  }

  // 日志面板与状态
  if (els.lblLogTitle) els.lblLogTitle.textContent = t('log_title');
  if (els.btnClearLog) {
    els.btnClearLog.textContent = t('btn_clear_log');
    els.btnClearLog.title = t('btn_clear_log_tip');
  }
  if (els.btnToggleLog) {
    const isCollapsed = els.logPanel?.classList.contains('collapsed');
    els.btnToggleLog.textContent = isCollapsed ? t('btn_toggle_expand') : t('btn_toggle_collapse');
    els.btnToggleLog.title = t('btn_toggle_tip');
  }
  if (els.logStatusBadge) {
    els.logStatusBadge.textContent = t('badge_ready');
  }

  // 重新渲染当前参数面板 (若无参数显示对应语言的空提示)
  refreshParameterPanel();
}

/**
 * 刷新动态参数输入面板
 */
function refreshParameterPanel() {
  const code = els.codeEditor.value;
  const meta = extractScriptMetadata(code);
  currentMetadata = meta;

  els.paramContainer.innerHTML = '';
  if (!meta.params || meta.params.length === 0) {
    els.paramContainer.innerHTML = `<div class="md-empty-tip">${t('params_empty')}</div>`;
    return;
  }

  for (let p of meta.params) {
    const row = document.createElement('div');
    row.className = 'md-param-item';

    const label = document.createElement('label');
    label.className = 'md-param-name';
    label.textContent = p.name;
    label.title = p.description || p.label || p.name;

    const input = document.createElement('input');
    input.className = 'md-text-field';
    input.type = p.type === 'number' ? 'number' : 'text';
    if (p.type === 'number') input.step = 'any';

    const curVal = currentParams[p.name] !== undefined ? currentParams[p.name] : p.defaultValue;
    input.value = curVal !== null ? curVal : '';

    input.addEventListener('change', () => {
      currentParams[p.name] = p.type === 'number' ? Number(input.value) : input.value;
      executeCurrentCode();
    });

    row.appendChild(label);
    row.appendChild(input);
    els.paramContainer.appendChild(row);
  }
}

/**
 * 执行当前 Python 脚本并渲染三维实体 (展示高精度 CAD Loading 遮罩与状态指示)
 */
function resolveExecutionCompTitle({ isEn, overrideCode, overrideCompName, mode, scriptItem, meta }) {
  const metaFunc = (meta && typeof meta.functionName === 'string') ? meta.functionName.trim() : '';
  const metaTitle = (meta && typeof meta.title === 'string' && meta.title.trim())
    ? meta.title.trim()
    : ((meta && typeof meta.tooltipShort === 'string' && meta.tooltipShort.trim()) ? meta.tooltipShort.trim() : '');
  const matchesCatalogItem = Boolean(
    overrideCode === null &&
    mode !== 'block' &&
    scriptItem &&
    (!metaFunc || metaFunc === scriptItem.name)
  );
  if (matchesCatalogItem) {
    return (isEn ? (metaFunc || scriptItem.name) : (getItemShortTitle(scriptItem) || metaTitle || metaFunc)) || 'COMPONENT';
  }
  if (isEn) {
    return metaFunc || overrideCompName || metaTitle || 'COMPONENT';
  }
  return metaTitle || metaFunc || overrideCompName || 'COMPONENT';
}

async function executeCurrentCode(customLoadingMsg, overrideCode = null, overrideCompName = null) {
  if (isRendering) return { ok: false, error: 'BUSY' };
  isRendering = true;

  const isEn = getLanguage() === LANG_EN;
  const previewMeta = (!customLoadingMsg && overrideCode === null && currentMode === 'editor' && els.codeEditor)
    ? extractScriptMetadata(els.codeEditor.value)
    : null;
  const compName = customLoadingMsg
    ? ''
    : resolveExecutionCompTitle({
        isEn,
        overrideCode,
        overrideCompName,
        mode: currentMode,
        scriptItem: currentScriptItem,
        meta: previewMeta
      });
  const initialText = customLoadingMsg || (compName && compName !== 'COMPONENT' ? (isEn ? `Modeling ${compName}...` : `正在进行 Manifold-3D 实体造型 (${compName})...`) : t('loading_modeling'));

  showLoading(initialText);
  // 核心微任务延迟：留出微小间隙让浏览器优先将 Loading 遮罩与小菊花渲染到屏幕上，防止 WASM 运算抢占主线程导致白屏或无反馈
  await new Promise(r => requestAnimationFrame(() => setTimeout(r, 25)));

  updateStatus(t('loading_modeling'), 'info');

  try {
    const pyCode = overrideCode !== null ? overrideCode : els.codeEditor.value;
    let res;
    let meshData;
    let meshes = [];
    let workerFallbackErr;

    if (kernel.getActiveKernel && kernel.getActiveKernel() === 'manifold' && typeof Worker !== 'undefined') {
      try {
        res = await kernel.runScriptInWorker(pyCode, currentParams, msg => {
          if (els.loadingText) els.loadingText.textContent = msg;
        }, 0.5);
        meshData = res.meshData;
        meshes = (Array.isArray(res.meshes) && res.meshes.length > 0)
          ? res.meshes
          : (meshData ? [{ color: null, meshData }] : []);
        currentShape = null;
        currentSession = res.session;
        currentMetadata = res.meta;
      } catch (workerErr) {
        console.warn('Worker 建模回退主线程执行:', workerErr);
        res = null;
        // 浏览器里启动时只初始化了 Worker 端 WASM，主线程 wasmModule 仍为 null；
        // 回退前必须先初始化主线程内核，否则 runPlant3dScript 必抛「内核尚未初始化」
        // 并吞掉 workerErr 里的真实脚本报错。
        try { await kernel.initOpenCascade(null, { disableWorker: true }); } catch (e) { /* 保留 workerErr 语义 */ }
        workerFallbackErr = workerErr;
      }
    }

    if (!res) {
      try {
        res = await runPlant3dScript(pyCode, currentParams, kernel);
      } catch (mainErr) {
        // 主线程回退也失败时，优先抛 Worker 原始错误（更贴近脚本真实问题）。
        if (workerFallbackErr) throw workerFallbackErr;
        throw mainErr;
      }

      if (!res.success || !res.shape) {
        if (res.session && typeof res.session.dispose === 'function') res.session.dispose();
        throw new Error(isEn ? 'Script execution produced no valid 3D solid!' : '脚本执行后未产生有效的实体模型！');
      }

      currentShape = res.shape;
      currentSession = res.session;
      currentMetadata = res.meta;

      if (els.loadingText) {
        els.loadingText.textContent = isEn ? 'Meshing 3D solid...' : '正在提取三维网格与边界特征线...';
      }
      updateStatus(t('loading_meshing'), 'info');
      await new Promise(r => setTimeout(r, 10));

      // 按脚本 setColor 分组提取网格（不同颜色分别着色，未指定颜色回退默认材质色）
      const groups = (Array.isArray(res.coloredShapes) && res.coloredShapes.length > 0)
        ? res.coloredShapes
        : [{ color: null, shape: res.shape }];
      for (const g of groups) {
        if (!g.shape) continue;
        const md = kernel.meshShape(g.shape, 0.5);
        if (md) {
          meshes.push({ color: g.color || null, meshData: md });
          if (!meshData) meshData = md;
        }
      }
      if (res.session && typeof res.session.dispose === 'function') {
        res.session.dispose();
        // session 释放后 res.shape 的 WASM 句柄随之失效；currentShape 下游不再读取，
        // 置 null 避免悬空句柄（与 Worker 路径一致）。
        currentShape = null;
      }
    }

    if (!meshData) {
      throw new Error(isEn ? 'Mesh tessellation returned no valid triangles!' : '网格剖分未提取到有效三角面片！');
    }

    renderGeometryToScene(meshes.length > 0 ? meshes : meshData);

    fitViewToModel();

    const dimCount = currentSession && currentSession.dimensions ? currentSession.dimensions.length : 0;
    const portCount = currentSession && currentSession.ports ? currentSession.ports.length : 0;
    const bboxSize = `${Math.round(meshData.bbox.size[0])} × ${Math.round(meshData.bbox.size[1])} × ${Math.round(meshData.bbox.size[2])} mm`;
    const compTitle = resolveExecutionCompTitle({
      isEn,
      overrideCode,
      overrideCompName,
      mode: currentMode,
      scriptItem: currentScriptItem,
      meta: res.meta || currentMetadata
    });

    updateStatus(t('status_model_completed', {
      name: compTitle,
      time: res.executionTimeMs,
      faces: meshData.faceCount,
      triangles: meshData.triangleCount.toLocaleString(),
      bbox: bboxSize,
      ports: portCount,
      dims: dimCount
    }), 'success');
    return { ok: true };
  } catch (err) {
    console.error('建模执行异常:', err);
    updateStatus(t('status_model_error', { msg: err.message }), 'error');
    return { ok: false, error: err?.message || String(err) };
  } finally {
    isRendering = false;
    hideLoading();
  }
}

/**
 * 法线缺失时的位置哈希顶点焊接回退（容差 1e-4 mm），随后交由 computeVertexNormals 计算平滑法线。
 */
function weldMeshVertices(positions, indices, tolerance = 1e-4) {
  try {
    if (!positions || !indices || positions.length < 3 || indices.length < 3) {
      return { positions, indices };
    }
    const invTol = 1.0 / tolerance;
    const vertMap = new Map();
    const outPos = [];
    const oldToNew = new Uint32Array(positions.length / 3);
    let nextIdx = 0;
    for (let i = 0; i < positions.length; i += 3) {
      const x = positions[i];
      const y = positions[i + 1];
      const z = positions[i + 2];
      const key = `${Math.round(x * invTol)}_${Math.round(y * invTol)}_${Math.round(z * invTol)}`;
      let mapped = vertMap.get(key);
      if (mapped === undefined) {
        mapped = nextIdx++;
        vertMap.set(key, mapped);
        outPos.push(x, y, z);
      }
      oldToNew[i / 3] = mapped;
    }
    const outIdx = new Uint32Array(indices.length);
    for (let i = 0; i < indices.length; i++) {
      outIdx[i] = oldToNew[indices[i]];
    }
    return { positions: new Float32Array(outPos), indices: outIdx };
  } catch (_err) {
    return { positions, indices };
  }
}

/**
 * 将剖分网格数据加载至 Three.js 视口。
 * 支持单网格（旧调用方式）以及按颜色分组的网格列表 `[{ color, meshData }]`：
 * 脚本 setColor 指定的颜色逐实体着色，未指定颜色的实体使用默认工业灰。
 */
function renderGeometryToScene(meshInput) {
  while (modelGroup.children.length > 0) {
    const obj = modelGroup.children[0];
    if (obj.geometry) obj.geometry.dispose();
    if (obj.material) {
      if (Array.isArray(obj.material)) obj.material.forEach(m => m.dispose());
      else obj.material.dispose();
    }
    modelGroup.remove(obj);
  }

  const items = Array.isArray(meshInput)
    ? meshInput
    : (meshInput ? [{ color: null, meshData: meshInput }] : []);
  currentMeshes = [];
  currentEdgesList = [];

  for (const entry of items) {
    const meshData = entry && entry.meshData ? entry.meshData : entry;
    if (!meshData || !meshData.positions || !meshData.indices) continue;
    const scriptColor = (entry && entry.color) || null;

    const geometry = new THREE.BufferGeometry();
    const hasPrecomputedNormals = Boolean(
      meshData.normals &&
      meshData.positions &&
      meshData.normals.length === meshData.positions.length &&
      meshData.normals.length > 0
    );
    if (hasPrecomputedNormals) {
      geometry.setAttribute('position', new THREE.BufferAttribute(meshData.positions, 3));
      geometry.setAttribute('normal', new THREE.BufferAttribute(meshData.normals, 3));
      geometry.setIndex(new THREE.BufferAttribute(meshData.indices, 1));
    } else {
      const welded = weldMeshVertices(meshData.positions, meshData.indices, 1e-4);
      geometry.setAttribute('position', new THREE.BufferAttribute(welded.positions, 3));
      geometry.setIndex(new THREE.BufferAttribute(welded.indices, 1));
      geometry.computeVertexNormals();
    }

    const material = new THREE.MeshStandardMaterial({
      color: new THREE.Color(scriptColor || modelColor),
      metalness: 0.05,
      roughness: 0.55,
      side: THREE.DoubleSide
    });

    const mesh = new THREE.Mesh(geometry, material);
    mesh.userData.scriptColor = scriptColor;
    modelGroup.add(mesh);
    currentMeshes.push(mesh);

    // 阈值提高：仅在真实棱线（端口翻边、相贯线等尖锐转折）出墨线，避免在平滑曲面上
    // 把每个三角面边界都画成线格（旧值 24° 会让放样/回转面出现放射状扇形线）。
    const edgesGeometry = new THREE.EdgesGeometry(geometry, 34);
    const edgesMaterial = new THREE.LineBasicMaterial({
      color: 0x0f172a, // 浅色视口下使用高对比度深碳墨线 (Slate-900)，轮廓锐利晶莹
      linewidth: 1.5,
      transparent: true,
      opacity: 0.85
    });
    const edges = new THREE.LineSegments(edgesGeometry, edgesMaterial);
    modelGroup.add(edges);
    currentEdgesList.push(edges);
  }

  if (currentSession && currentSession.ports) {
    for (let p of currentSession.ports) {
      const origin = new THREE.Vector3(...p.point);
      const dir = new THREE.Vector3(...p.direction).normalize();
      const arrowHelper = new THREE.ArrowHelper(dir, origin, 22, 0xf43f5e, 6, 4);
      modelGroup.add(arrowHelper);
    }
  }

  updateModelRenderMode();
  if (measureController) {
    measureController.clearMeasurements();
    measureController.setTargets(currentMeshes, (currentSession && currentSession.ports) || []);
  }
}

function updateModelRenderMode() {
  if (currentMeshes.length === 0 && currentEdgesList.length === 0) return;
  const showMesh = renderMode === 'shaded_edges' || renderMode === 'shaded';
  const showEdges = renderMode === 'shaded_edges' || renderMode === 'wireframe';
  for (const mesh of currentMeshes) {
    mesh.visible = showMesh;
    if (mesh.material) mesh.material.wireframe = false;
  }
  for (const edges of currentEdgesList) {
    edges.visible = showEdges;
  }
}

/**
 * 正交相机自适应居中缩放
 */
function fitViewToModel() {
  if (!modelGroup || modelGroup.children.length === 0) return;

  const box = new THREE.Box3().setFromObject(modelGroup);
  if (box.isEmpty()) return;

  const center = new THREE.Vector3();
  box.getCenter(center);

  const size = new THREE.Vector3();
  box.getSize(size);

  const maxDim = Math.max(size.x, size.y, size.z, 20);
  const width = els.viewportContainer.clientWidth || 800;
  const height = els.viewportContainer.clientHeight || 600;
  const aspect = width / height;

  // 正交相机的视景体跨度：预留工程安全留白
  const viewHeight = maxDim * 1.25;
  camera.left = -viewHeight * aspect / 2;
  camera.right = viewHeight * aspect / 2;
  camera.top = viewHeight / 2;
  camera.bottom = -viewHeight / 2;
  camera.zoom = 1;
  camera.near = -50000;
  camera.far = 50000;
  camera.updateProjectionMatrix();

  controls.target.copy(center);

  // 沿当前视线方向将相机放置在固定距离
  const dir = new THREE.Vector3().subVectors(camera.position, controls.target);
  if (dir.lengthSq() < 0.001) {
    dir.set(1, -1, 1).normalize();
  } else {
    dir.normalize();
  }
  camera.position.copy(center).addScaledVector(dir, 1500);
  controls.update();
  updateAxisGizmo();
}

/**
 * 切换标准工程正交视角 (轴测 / 俯视 / 正视 / 侧视)
 */
function setViewPreset(preset) {
  if (!modelGroup) return;
  const box = new THREE.Box3().setFromObject(modelGroup);
  const center = new THREE.Vector3();
  box.getCenter(center);
  const dist = 1500;

  controls.target.copy(center);

  if (preset === 'iso') {
    // 经典 1:1 工程等轴测视角 (角度 45°, 仰角 35.264°)
    camera.up.set(0, 0, 1);
    camera.position.set(center.x + dist, center.y - dist, center.z + dist);
  } else if (preset === 'top') {
    // 俯视图 (XY 平面)：自顶向下观察，Y 轴在屏幕正上方 (AutoCAD 经典规范)
    camera.up.set(0, 1, 0);
    camera.position.set(center.x, center.y, center.z + dist);
  } else if (preset === 'front') {
    // 正视图 (XZ 平面)：从 -Y 往 +Y 观察，Z 轴在屏幕正上方
    camera.up.set(0, 0, 1);
    camera.position.set(center.x, center.y - dist, center.z);
  } else if (preset === 'side') {
    // 侧视图 (YZ 平面)：从 +X 往 -X 观察，Z 轴在屏幕正上方
    camera.up.set(0, 0, 1);
    camera.position.set(center.x + dist, center.y, center.z);
  }

  camera.updateProjectionMatrix();
  controls.update();
  updateAxisGizmo();

  // 同步分段按钮选中态
  const viewBtns = {
    iso: els.btnIso,
    top: els.btnTop,
    front: els.btnFront,
    side: els.btnSide
  };
  Object.values(viewBtns).forEach(b => b?.classList.remove('active'));
  if (viewBtns[preset]) {
    viewBtns[preset].classList.add('active');
  }
}

/**
 * 底部多行控制台日志输出与状态管理 (无图标无 emoji，规范时间戳)
 */
function updateStatus(msg, type = 'info') {
  const now = new Date();
  const timeStr = [
    String(now.getHours()).padStart(2, '0'),
    String(now.getMinutes()).padStart(2, '0'),
    String(now.getSeconds()).padStart(2, '0')
  ].join(':');

  if (els.logList) {
    const entry = document.createElement('div');
    entry.className = 'md-log-entry';

    const timeEl = document.createElement('span');
    timeEl.className = 'md-log-time';
    timeEl.textContent = `[${timeStr}]`;

    const isEn = getLanguage() === LANG_EN;
    const tagEl = document.createElement('span');
    tagEl.className = `md-log-tag ${type === 'error' ? 'err' : (type === 'success' ? 'ok' : (type === 'warn' ? 'warn' : 'info'))}`;
    tagEl.textContent = type === 'error' ? (isEn ? '[ERROR]' : '[错误]') : (type === 'success' ? (isEn ? '[OK]' : '[成功]') : (type === 'warn' ? (isEn ? '[WARN]' : '[警告]') : (isEn ? '[INFO]' : '[信息]')));

    const msgEl = document.createElement('span');
    msgEl.className = `md-log-msg ${type === 'success' || type === 'error' ? 'highlight' : ''}`;
    msgEl.textContent = msg;

    entry.appendChild(timeEl);
    entry.appendChild(tagEl);
    entry.appendChild(msgEl);

    els.logList.appendChild(entry);
    els.logList.scrollTop = els.logList.scrollHeight;
  }

  // 左下角任务栏极简展示，彻底避免冗长技术数据与大段文字堆叠
  if (els.statusQuick) {
    const isEn = getLanguage() === LANG_EN;
    let simpleText = '';
    if (type === 'error') {
      simpleText = isEn ? 'Modeling Failed' : '建模失败';
    } else if (type === 'success') {
      simpleText = isEn ? 'Ready' : '准备就绪';
    } else if (msg.includes('正在') || msg.includes('Loading') || msg.includes('Meshing') || msg.includes('Modeling')) {
      simpleText = isEn ? 'Modeling...' : '正在建模...';
    } else {
      simpleText = isEn ? 'Ready' : '准备就绪';
    }

    els.statusQuick.textContent = simpleText;
    els.statusQuick.className = `md-log-text ${type === 'error' ? 'error' : (type === 'success' ? 'success' : '')}`;

    if (els.statusIndicator) {
      els.statusIndicator.className = `md-status-dot ${type === 'error' ? 'error' : (type === 'success' ? 'ready' : 'busy')}`;
    }
  }

  if (els.logStatusBadge) {
    els.logStatusBadge.className = `md-badge md-badge-${type === 'error' ? 'error' : (type === 'success' ? 'success' : 'info')}`;
    els.logStatusBadge.textContent = type === 'error' ? t('badge_error') : (type === 'success' ? t('badge_ready') : t('badge_running'));
  }
}


function initSideSplitter() {
  if (!els.sideSplitter || !els.sidePanel) return;
  const KEY = 'p3d_side_panel_width';
  const saved = Number(localStorage.getItem(KEY));
  if (saved >= 240 && saved <= 620) {
    els.sidePanel.style.width = `${saved}px`;
    els.sidePanel.style.flexBasis = `${saved}px`;
  }
  let dragging = false;
  let pointerId = null;
  let startX = 0;
  let startW = 336;
  let pendingW = null;
  let rafId = 0;
  let resizeRaf = 0;

  const applyWidth = (w) => {
    els.sidePanel.style.width = `${w}px`;
    els.sidePanel.style.flexBasis = `${w}px`;
  };
  const scheduleResize = () => {
    if (resizeRaf) return;
    resizeRaf = requestAnimationFrame(() => {
      resizeRaf = 0;
      onWindowResize();
    });
  };
  const endDrag = () => {
    if (!dragging) return;
    dragging = false;
    if (pointerId !== null) {
      const pid = pointerId;
      pointerId = null;
      try { els.sideSplitter.releasePointerCapture(pid); } catch { /* ignore */ }
    }
    if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
    if (pendingW !== null) { applyWidth(pendingW); pendingW = null; }
    els.sideSplitter.classList.remove('dragging');
    document.body.classList.remove('blk-resizing');
    document.body.style.userSelect = '';
    const w = Math.round(els.sidePanel.getBoundingClientRect().width);
    try { localStorage.setItem(KEY, String(w)); } catch { /* ignore */ }
    onWindowResize();
  };

  els.sideSplitter.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    e.preventDefault();
    dragging = true;
    pointerId = e.pointerId;
    startX = e.clientX;
    startW = els.sidePanel.getBoundingClientRect().width;
    pendingW = Math.round(startW);
    try { els.sideSplitter.setPointerCapture(pointerId); } catch { /* ignore */ }
    els.sideSplitter.classList.add('dragging');
    document.body.classList.add('blk-resizing');
    document.body.style.userSelect = 'none';
  });
  els.sideSplitter.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const nextW = Math.max(240, Math.min(620, Math.round(startW + (e.clientX - startX))));
    pendingW = nextW;
    if (rafId) return;
    rafId = requestAnimationFrame(() => {
      rafId = 0;
      if (!dragging || pendingW === null) return;
      applyWidth(pendingW);
      scheduleResize();
    });
  });
  els.sideSplitter.addEventListener('pointerup', endDrag);
  els.sideSplitter.addEventListener('pointercancel', endDrag);
  els.sideSplitter.addEventListener('lostpointercapture', endDrag);
  window.addEventListener('blur', endDrag);
  els.sideSplitter.addEventListener('dblclick', () => {
    applyWidth(336);
    try { localStorage.setItem(KEY, '336'); } catch { /* ignore */ }
    onWindowResize();
  });
}
function initHelpModal() {
  if (!els.btnHelp || !els.helpModal || !els.helpTabs || !els.helpModalBody) return;
  let activeTab = 'quickstart';

  const renderTab = (tabId) => {
    activeTab = tabId;
    const lang = (typeof getLanguage === 'function' ? getLanguage() : 'zh') === LANG_EN ? 'en' : 'zh';
    const sections = getHelpSections(lang);
    const tabs = [
      ...sections.map(s => ({ id: s.id, title: s.title })),
      { id: 'primitives', title: lang === 'en' ? 'Primitive API Reference' : '图元 API 参考' },
      { id: 'functions', title: lang === 'en' ? 'Expression Functions' : '表达式函数白名单' }
    ];
    els.helpTabs.innerHTML = '';
    for (const t of tabs) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = `help-tab-btn${t.id === activeTab ? ' active' : ''}`;
      b.textContent = t.title;
      b.addEventListener('click', () => renderTab(t.id));
      els.helpTabs.appendChild(b);
    }

    els.helpModalBody.innerHTML = '';
    const sec = sections.find(s => s.id === activeTab);
    if (sec) {
      for (const it of sec.items) {
        const card = document.createElement('div');
        card.className = 'help-card-item';
        const h4 = document.createElement('h4');
        h4.textContent = it.heading;
        const p = document.createElement('p');
        p.textContent = it.body;
        card.appendChild(h4);
        card.appendChild(p);
        els.helpModalBody.appendChild(card);
      }
      return;
    }

    if (activeTab === 'primitives') {
      const search = document.createElement('input');
      search.type = 'search';
      search.className = 'help-search-input';
      search.placeholder = lang === 'en' ? 'Search primitive name, API, or category...' : '搜索图元名称、API（如 CYLINDER / LOFT / CSTE_H）或分类...';
      const tableWrap = document.createElement('div');
      const renderTable = (q = '') => {
        const rows = searchHelpPrimitives(q);
        tableWrap.innerHTML = `<table class="help-ref-table"><thead><tr><th>节点</th><th>API</th><th>分类</th><th>基准与轴向</th><th>主要参数</th></tr></thead><tbody>${
          rows.map(r => `<tr><td><strong>${r.title}</strong></td><td><code>${r.api}</code></td><td>${r.categoryLabel}</td><td>${r.basePoint} / ${r.axis}</td><td><code>${r.params.join(', ') || '—'}</code></td></tr>`).join('')
        }</tbody></table>`;
      };
      search.addEventListener('input', () => renderTable(search.value));
      els.helpModalBody.appendChild(search);
      els.helpModalBody.appendChild(tableWrap);
      renderTable('');
      return;
    }

    if (activeTab === 'functions') {
      const fns = getFunctionReferenceList();
      const note = document.createElement('div');
      note.className = 'help-card-item';
      note.innerHTML = '<h4>单位约定</h4><p>节点旋转/弧角使用 <strong>角度制（deg）</strong>；表达式三角函数 <code>sin/cos/tan/asin/acos/atan/atan2</code> 使用 <strong>弧度制（rad）</strong>，请通过 <code>asRadiants(deg)</code> 与 <code>asDegrees(rad)</code> 换算；长度单位为 <strong>mm</strong>。</p>';
      els.helpModalBody.appendChild(note);
      const wrap = document.createElement('div');
      wrap.innerHTML = `<table class="help-ref-table"><thead><tr><th>函数签名</th><th>单位</th><th>说明</th><th>示例</th></tr></thead><tbody>${
        fns.map(f => `<tr><td><code>${f.signature}</code></td><td>${f.unit}</td><td>${f.descZh}</td><td><code>${f.example}</code></td></tr>`).join('')
      }</tbody></table>`;
      els.helpModalBody.appendChild(wrap);
    }
  };

  els.btnHelp.addEventListener('click', () => {
    renderTab(activeTab);
    els.helpModal.classList.remove('hidden');
  });
  const closeHelp = () => els.helpModal.classList.add('hidden');
  if (els.btnHelpClose) els.btnHelpClose.addEventListener('click', closeHelp);
  els.helpModal.addEventListener('click', (e) => {
    if (e.target === els.helpModal) closeHelp();
  });
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !els.helpModal.classList.contains('hidden')) closeHelp();
  });
}

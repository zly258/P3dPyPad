// -*- coding: utf-8 -*-
/**
 * 积木模式「案例库」纯状态管理与单/批量调度引擎（无 DOM 依赖，便于单元测试）
 */

export function createCaseLibraryState() {
  return {
    mode: 'single', // 'single' | 'batch'
    query: '',
    selectedIds: new Set(),
    activeCaseId: null,
    running: false,
    stopRequested: false,
    progress: {
      done: 0,
      total: 0,
      ok: 0,
      fail: 0,
      currentId: null,
      stopped: false
    }
  };
}

export function setCaseMode(state, mode) {
  if (mode !== 'single' && mode !== 'batch') return state;
  state.mode = mode;
  return state;
}

export function toggleBatchSelection(state, id) {
  if (!id) return false;
  if (state.selectedIds.has(id)) {
    state.selectedIds.delete(id);
    return false;
  }
  state.selectedIds.add(id);
  return true;
}

export function selectAllCases(state, items) {
  for (const item of items || []) {
    if (item && item.id) state.selectedIds.add(item.id);
  }
  return state.selectedIds.size;
}

export function clearBatchSelection(state) {
  state.selectedIds.clear();
  return 0;
}

export function getShortCaseTitle(item) {
  if (!item) return '';
  if (typeof item.short_title === 'string' && item.short_title.trim()) {
    return item.short_title.trim();
  }
  const raw = String(item.title || '').trim();
  const name = String(item.name || '').trim();
  if (!raw || raw === name) return name;
  if (name && raw.endsWith(` (${name})`)) {
    return raw.slice(0, -(` (${name})`).length).trim();
  }
  return raw;
}

export function filterCases(catalog, query, categoryNamesEn = {}) {
  const q = String(query || '').trim().toLowerCase();
  if (!q) return Array.isArray(catalog) ? [...catalog] : [];
  return (catalog || []).filter(item => {
    if (!item) return false;
    const shortTitle = getShortCaseTitle(item).toLowerCase();
    const catEn = item.category ? String(categoryNamesEn[item.category] || '').toLowerCase() : '';
    return (
      shortTitle.includes(q) ||
      String(item.name || '').toLowerCase().includes(q) ||
      String(item.title || '').toLowerCase().includes(q) ||
      String(item.description || '').toLowerCase().includes(q) ||
      String(item.category || '').toLowerCase().includes(q) ||
      catEn.includes(q) ||
      String(item.id || '').toLowerCase().includes(q)
    );
  });
}

export function groupCasesByCategory(items) {
  const groups = new Map();
  for (const item of items || []) {
    const cat = item.category || '99 其他构件 (Others)';
    if (!groups.has(cat)) groups.set(cat, []);
    groups.get(cat).push(item);
  }
  return [...groups.entries()].sort((a, b) => a[0].localeCompare(b[0], 'zh-Hans-CN', { numeric: true }));
}

function defaultYieldFrame() {
  return new Promise(resolve => {
    if (typeof requestAnimationFrame === 'function') {
      requestAnimationFrame(() => setTimeout(resolve, 0));
    } else {
      setTimeout(resolve, 0);
    }
  });
}

/**
 * 顺序批量运行选中案例，每个案例间让出主线程，支持中途停止与进度回调
 */
export async function runBatchQueue({
  items,
  runOne,
  onProgress,
  shouldStop,
  yieldFrame = defaultYieldFrame
}) {
  const list = Array.isArray(items) ? items : [];
  const summary = {
    total: list.length,
    done: 0,
    ok: 0,
    fail: 0,
    stopped: false,
    currentId: null,
    results: []
  };

  if (onProgress) onProgress({ ...summary });

  for (const item of list) {
    if (shouldStop && shouldStop()) {
      summary.stopped = true;
      summary.currentId = null;
      if (onProgress) onProgress({ ...summary });
      break;
    }

    summary.currentId = item.id || item.name || null;
    if (onProgress) onProgress({ ...summary });

    try {
      const outcome = await runOne(item);
      if (outcome && outcome.ok === false) {
        summary.fail += 1;
        summary.results.push({ id: item.id, ok: false, error: outcome.error || 'failed' });
      } else {
        summary.ok += 1;
        summary.results.push({ id: item.id, ok: true });
      }
    } catch (err) {
      summary.fail += 1;
      summary.results.push({ id: item.id, ok: false, error: err?.message || String(err) });
    }

    summary.done += 1;
    if (onProgress) onProgress({ ...summary });
    await yieldFrame();
  }

  summary.currentId = null;
  if (onProgress) onProgress({ ...summary });
  return summary;
}

/**
 * 积木模式↔代码测试模式同步状态机纯转换函数（可独立单元测试）
 */
export function resolveCodeSyncTransition(currentState, action) {
  switch (action) {
    case 'push_from_block':
      if (currentState === 'detached_code_draft') {
        return { nextState: 'detached_code_draft', action: 'prompt_conflict' };
      }
      return { nextState: 'synced_from_block', action: 'overwrite_editor' };
    case 'editor_manual_edit':
      if (currentState === 'synced_from_block') {
        return { nextState: 'detached_code_draft', action: 'detach' };
      }
      return { nextState: currentState, action: 'noop' };
    case 'confirm_overwrite':
      return { nextState: 'synced_from_block', action: 'overwrite_editor' };
    case 'keep_manual':
      return { nextState: 'detached_code_draft', action: 'dismiss_banner' };
    case 'switch_to_editor_after_block_change':
      if (currentState === 'synced_from_block') {
        return { nextState: 'synced_from_block', action: 'auto_sync_editor' };
      }
      if (currentState === 'detached_code_draft') {
        return { nextState: 'detached_code_draft', action: 'show_banner' };
      }
      return { nextState: currentState, action: 'noop' };
    default:
      return { nextState: currentState, action: 'noop' };
  }
}

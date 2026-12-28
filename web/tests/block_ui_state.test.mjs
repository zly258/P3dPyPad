import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import assert from 'node:assert/strict';
import { BlockStore, findParameterReferences, replaceIdentifierInExpr } from '../src/block/store.js';
import { getTemplateById, BLOCK_TEMPLATES, BLOCK_TEMPLATE_FILES } from '../src/block/templates.js';
import {
  createCaseLibraryState,
  setCaseMode,
  toggleBatchSelection,
  selectAllCases,
  clearBatchSelection,
  getShortCaseTitle,
  filterCases,
  groupCasesByCategory,
  runBatchQueue,
  resolveCodeSyncTransition
} from '../src/block/cases.js';

const MOCK_CATALOG = [
  { id: 'c1', name: 'ELBOW_90', short_title: '90度长半径弯头', category: '02 弯头 (Elbows)', path: 'public/pyscripts/ELBOW_90.py' },
  { id: 'c2', name: 'BLIND_B1647_AB', short_title: '大口径盲板法兰', category: '01 法兰 (Flanges)', path: 'public/pyscripts/BLIND_B1647_AB.py' },
  { id: 'c3', name: 'TEE_EQUAL', short_title: '等径三通', category: '03 三通 (Tees)', path: 'public/pyscripts/TEE_EQUAL.py' },
  { id: 'c4', name: 'VALVE_GATE', title: '闸阀 (VALVE_GATE)', category: '05 阀门 (Valves)', path: 'public/pyscripts/VALVE_GATE.py' }
];

test('ui-state: BlockStore undo/redo, node mutation, and JSON roundtrip', () => {
  const store = new BlockStore(getTemplateById('BLIND_B1647_AB'));
  const initialCount = store.doc.nodes.length;
  assert.equal(store.canUndo(), false);
  assert.equal(store.canRedo(), false);

  const added = store.addNode('prim.box', 200, 120);
  assert.equal(store.doc.nodes.length, initialCount + 1);
  assert.equal(store.canUndo(), true);

  store.undo();
  assert.equal(store.doc.nodes.length, initialCount);
  assert.equal(store.canRedo(), true);

  store.redo();
  assert.equal(store.doc.nodes.length, initialCount + 1);
  assert.ok(store.doc.nodes.some(n => n.id === added.id));

  const json = store.toJSON();
  const store2 = new BlockStore();
  store2.loadDoc(json, true);
  assert.equal(store2.doc.nodes.length, initialCount + 1);
  assert.equal(store2.doc.meta.funcName, 'BLIND_B1647_AB');
});

test('ui-state: Case Library single/batch mode switching, filtering, and grouping', () => {
  const state = createCaseLibraryState();
  assert.equal(state.mode, 'single');
  assert.equal(state.selectedIds.size, 0);

  setCaseMode(state, 'batch');
  assert.equal(state.mode, 'batch');

  toggleBatchSelection(state, 'c1');
  toggleBatchSelection(state, 'c3');
  assert.equal(state.selectedIds.size, 2);
  toggleBatchSelection(state, 'c1');
  assert.equal(state.selectedIds.size, 1);

  selectAllCases(state, MOCK_CATALOG);
  assert.equal(state.selectedIds.size, 4);
  clearBatchSelection(state);
  assert.equal(state.selectedIds.size, 0);

  // 中文名提取与搜索过滤
  assert.equal(getShortCaseTitle(MOCK_CATALOG[3]), '闸阀');
  assert.equal(filterCases(MOCK_CATALOG, '弯头').length, 1);
  assert.equal(filterCases(MOCK_CATALOG, 'B1647').length, 1);
  assert.equal(filterCases(MOCK_CATALOG, '').length, 4);

  const grouped = groupCasesByCategory(MOCK_CATALOG);
  assert.equal(grouped.length, 4);
  assert.equal(grouped[0][0], '01 法兰 (Flanges)');
  assert.equal(grouped[0][1].length, 1);
});

test('ui-state: runBatchQueue executes sequentially, tracks ok/fail stats, and supports mid-run stop', async () => {
  const order = [];
  const progressLog = [];
  const summary = await runBatchQueue({
    items: MOCK_CATALOG,
    runOne: async (item) => {
      order.push(item.id);
      if (item.id === 'c2') return { ok: false, error: 'mock error' };
      return { ok: true };
    },
    onProgress: (p) => progressLog.push({ ...p })
  });

  assert.deepEqual(order, ['c1', 'c2', 'c3', 'c4']);
  assert.equal(summary.total, 4);
  assert.equal(summary.done, 4);
  assert.equal(summary.ok, 3);
  assert.equal(summary.fail, 1);
  assert.equal(summary.stopped, false);
  assert.ok(progressLog.length >= 4);

  // 中途停止测试
  let processed = 0;
  const stoppedOrder = [];
  const stopSummary = await runBatchQueue({
    items: MOCK_CATALOG,
    runOne: async (item) => {
      processed++;
      stoppedOrder.push(item.id);
      return { ok: true };
    },
    shouldStop: () => processed >= 2
  });

  assert.deepEqual(stoppedOrder, ['c1', 'c2']);
  assert.equal(stopSummary.done, 2);
  assert.equal(stopSummary.stopped, true);
});

test('ui-state: code sync state machine protects detached manual drafts from silent overwrite', () => {
  // 手改稿遇积木推送：必须弹出确认条，绝不静默覆盖
  const r1 = resolveCodeSyncTransition('detached_code_draft', 'push_from_block');
  assert.equal(r1.nextState, 'detached_code_draft');
  assert.equal(r1.action, 'prompt_conflict');

  // 已同步状态下再编辑代码 -> 脱离为手改稿
  const r2 = resolveCodeSyncTransition('synced_from_block', 'editor_manual_edit');
  assert.equal(r2.nextState, 'detached_code_draft');
  assert.equal(r2.action, 'detach');

  // 手改稿用户点击覆盖 -> 恢复同步
  const r3 = resolveCodeSyncTransition('detached_code_draft', 'confirm_overwrite');
  assert.equal(r3.nextState, 'synced_from_block');
  assert.equal(r3.action, 'overwrite_editor');

  // 切回代码编辑器时：同步态自动更新，手改稿弹窗提示
  const r4 = resolveCodeSyncTransition('synced_from_block', 'switch_to_editor_after_block_change');
  assert.equal(r4.action, 'auto_sync_editor');
  const r5 = resolveCodeSyncTransition('detached_code_draft', 'switch_to_editor_after_block_change');
  assert.equal(r5.action, 'show_banner');
});

test('ui-state: template catalog and JSON file index stay consistent', () => {
  assert.ok(BLOCK_TEMPLATES.length >= 28);
  assert.ok(BLOCK_TEMPLATE_FILES.length >= 25);
  for (const f of BLOCK_TEMPLATE_FILES) {
    assert.ok(f.file.endsWith('.p3d.json'), `Unexpected filename: ${f.file}`);
    assert.ok(getTemplateById(f.id), `Template file ${f.file} missing in BLOCK_TEMPLATES`);
  }
});

test('ui-state: node ACI color supports Undo/Redo and .p3d.json roundtrip', () => {
  const store = new BlockStore(getTemplateById('BLIND_B1647_AB'));
  const firstSolid = store.doc.nodes.find(n => n.type === 'prim.cylinder');
  assert.ok(firstSolid);
  assert.equal(firstSolid.props.color ?? null, null);

  store.updateNodeProps(firstSolid.id, { color: 30 });
  assert.equal(store.doc.nodes.find(n => n.id === firstSolid.id).props.color, 30);

  const json = store.toJSON();
  const store2 = new BlockStore();
  store2.loadDoc(json, true);
  assert.equal(store2.doc.nodes.find(n => n.id === firstSolid.id).props.color, 30);

  store.undo();
  assert.equal(store.doc.nodes.find(n => n.id === firstSolid.id).props.color ?? null, null);
  store.redo();
  assert.equal(store.doc.nodes.find(n => n.id === firstSolid.id).props.color, 30);
});

test('ui-state: Block mode sidebar has 4 tabs with Palette default and no project Case Library', () => {
  const __dirname = path.dirname(fileURLToPath(import.meta.url));
  const webRoot = path.resolve(__dirname, '..');
  const html = fs.readFileSync(path.join(webRoot, 'index.html'), 'utf8');
  const panelJs = fs.readFileSync(path.join(webRoot, 'src/block/panel.js'), 'utf8');

  // Block mode left sidebar removes Case Library tab and pane
  assert.equal(/blk-tab-cases/.test(html), false, 'index.html must not contain #blk-tab-cases');
  assert.equal(/blk-pane-cases/.test(html), false, 'index.html must not contain #blk-pane-cases');
  assert.equal(/blk-case-mode-/.test(html), false, 'index.html must not contain single/batch case switchers');

  // Palette tab is active by default, Python/Inspector/Diagnostics panes exist
  assert.match(html, /id="blk-tab-palette"[^>]*class="blk-tab-btn active"/);
  assert.match(html, /id="blk-pane-palette"[^>]*class="blk-tab-pane"/);
  assert.match(html, /id="blk-tab-python"/);
  assert.match(html, /id="blk-tab-inspector"/);
  assert.match(html, /id="blk-tab-diagnostics"/);
  assert.match(panelJs, /this\.activeTab\s*=\s*'palette'/);
  assert.equal(/renderCases/.test(panelJs), false, 'panel.js must not mount Case Library');

  // Preview mode & Editor mode preserve project pyscripts catalog
  assert.match(html, /id="preview-mode-view"/);
  assert.match(html, /id="script-tree-container"/);
  assert.match(html, /id="preset-select"/);
});

test('ui-state: dblclick edge deletion removes edge, supports Undo/Redo, and ignores missing edge', () => {
  const store = new BlockStore(getTemplateById('BLIND_B1647_AB'));
  assert.ok(store.doc.edges.length >= 1, 'BLIND_B1647_AB template must have at least one edge');
  const beforeCount = store.doc.edges.length;
  const targetEdge = store.doc.edges[0];

  assert.equal(store.deleteEdge('non_existent_edge'), false);
  assert.equal(store.canUndo(), false, 'Deleting non-existent edge must not push history');

  assert.equal(store.deleteEdge(targetEdge.id), true);
  assert.equal(store.doc.edges.length, beforeCount - 1);
  assert.equal(store.doc.edges.some(e => e.id === targetEdge.id), false);
  assert.equal(store.canUndo(), true);

  store.undo();
  assert.equal(store.doc.edges.length, beforeCount);
  assert.equal(store.doc.edges.some(e => e.id === targetEdge.id), true);

  store.redo();
  assert.equal(store.doc.edges.length, beforeCount - 1);
  assert.equal(store.doc.edges.some(e => e.id === targetEdge.id), false);
});

test('ui-state: Round 10 streamlined UI and canvas dblclick-delete-edge invariants', () => {
  const __dirname = path.dirname(fileURLToPath(import.meta.url));
  const webRoot = path.resolve(__dirname, '..');
  const html = fs.readFileSync(path.join(webRoot, 'index.html'), 'utf8');
  const css = fs.readFileSync(path.join(webRoot, 'src/block/block.css'), 'utf8');
  const canvasJs = fs.readFileSync(path.join(webRoot, 'src/block/canvas.js'), 'utf8');
  const helpJs = fs.readFileSync(path.join(webRoot, 'src/block/help_data.js'), 'utf8');

  // Edge double-click deletion wired cleanly without hover delete button
  assert.match(canvasJs, /hit\.addEventListener\('dblclick'[\s\S]*?preventDefault\(\)[\s\S]*?stopPropagation\(\)[\s\S]*?deleteEdge\(e\.id\)/);
  assert.equal(/blk-edge-del-btn/.test(css), false, 'block.css must not restore hover delete button');

  // Streamlined Python pane (single viewer, no case-source toggle)
  assert.equal(/blk-py-src-/.test(html), false, 'index.html must not have case-source toggle in Python tab');
  assert.match(html, /id="blk-py-source-badge"/);
  assert.match(html, /id="blk-py-copy"/);
  assert.match(html, /id="blk-py-edit"/);

  // Streamlined canvas toolbar & footer (no duplicate push-code button or vertical separators)
  assert.equal(/blk-toolbar-sep/.test(html), false, 'index.html toolbar must not have redundant separators');
  assert.equal(/blk-btn-push-code/.test(html), false, 'index.html canvas footer must not duplicate push-to-code button');
  assert.match(html, /id="blk-btn-undo"[^>]*>撤销<\/button>/);
  assert.match(html, /id="blk-btn-redo"[^>]*>重做<\/button>/);
  assert.match(html, /id="blk-btn-layout"[^>]*>整理<\/button>/);
  assert.match(html, /id="blk-btn-export"[^>]*>导出 \.py<\/button>/);
  assert.match(html, /id="blk-btn-run"[^>]*>运行 \(F5\)<\/button>/);

  // Node cards cap inline params to 3 and only show warn meta lines
  assert.match(canvasJs, /\.slice\(0,\s*3\)/);
  assert.match(canvasJs, /if\s*\(def\.axisWarn\s*&&/);

  // Help docs mention double-click edge deletion in both zh & en
  assert.match(helpJs, /双击任意连线可直接删除/);
  assert.match(helpJs, /double-click any edge to delete it directly/);
});

test('param-refs: exact rename cascade + undo, blocked delete with refs, left toggle layout', () => {
  const store = new BlockStore(getTemplateById('ELBOW_90_ARC3D'));

  // 1. 精确引用匹配：D 不应命中 D_FL / OD
  assert.equal(replaceIdentifierInExpr('D / 2.0 + D_FL + OD', 'D', 'PIPE_OD').text, 'PIPE_OD / 2.0 + D_FL + OD');
  const dRefs = findParameterReferences(store.doc, 'D');
  assert.ok(dRefs.length >= 1);
  assert.ok(dRefs.some(r => r.nodeId === 'a1' && r.propKey === 'D'));
  const rRefs = findParameterReferences(store.doc, 'R');
  assert.ok(rRefs.some(r => r.nodeType === 'dim.linear' && r.propKey === 'paramName'));

  // 2. 被引用的参数必须阻止删除并返回引用位置
  const idxR = store.doc.parameters.findIndex(p => p.name === 'R');
  const blocked = store.deleteParameter(idxR);
  assert.equal(blocked.ok, false);
  assert.equal(blocked.blocked, true);
  assert.ok(blocked.refs.length >= 3);
  assert.ok(store.doc.parameters.some(p => p.name === 'R'));

  // 3. 改名级联更新所有引用 + 单步撤销恢复 + 非法/重名校验
  assert.equal(store.renameParameter(idxR, '123bad').ok, false);
  assert.equal(store.renameParameter(idxR, 'D').ok, false);
  const renamed = store.renameParameter(idxR, 'R_BEND');
  assert.equal(renamed.ok, true);
  assert.ok(renamed.updatedCount >= 3);
  assert.equal(store.doc.parameters[idxR].name, 'R_BEND');
  assert.equal(store.doc.nodes.find(n => n.id === 'a1').props.R, 'R_BEND');
  assert.equal(store.doc.nodes.find(n => n.id === 'd1').props.paramName, 'R_BEND');

  // 单步撤销同时还原参数名与表达式
  assert.equal(store.undo(), true);
  assert.equal(store.doc.parameters[idxR].name, 'R');
  assert.equal(store.doc.nodes.find(n => n.id === 'a1').props.R, 'R');
  assert.equal(store.doc.nodes.find(n => n.id === 'd1').props.paramName, 'R');

  // 4. 未被引用参数允许直接删除
  store.setParameters([
    ...store.doc.parameters,
    { name: 'UNUSED_P', type: 'LENGTH', default: 10, group: 'MainDimensions', tooltipShort: '', tooltipLong: '', ask4Dist: false }
  ]);
  const delOk = store.deleteParameter(store.doc.parameters.length - 1);
  assert.equal(delOk.ok, true);
  assert.equal(store.doc.parameters.some(p => p.name === 'UNUSED_P'), false);

  // 5. UI 布局约束：折叠按钮在最左侧，删除按钮在最右侧
  const curWebRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
  const panelSrc = fs.readFileSync(path.join(curWebRoot, 'src/block/panel.js'), 'utf8');
  const iToggle = panelSrc.indexOf('row1.appendChild(toggleBtn);');
  const iName = panelSrc.indexOf('row1.appendChild(nameInp);');
  const iDel = panelSrc.indexOf('row1.appendChild(delBtn);');
  assert.ok(iToggle > 0 && iToggle < iName && iName < iDel, '折叠按钮必须位于参数名左侧，删除按钮位于最右侧');
});

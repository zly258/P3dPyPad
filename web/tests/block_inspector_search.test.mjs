// -*- coding: utf-8 -*-
/**
 * Round 12 专项单元测试：
 * 1) 全部内置图元节点 getNodeInfo 元数据完整性（签名、分组、基准点/轴向、参数、端口、规则、ACI 着色）
 * 2) 统一搜索 searchNodes（中文 / API 名 / 大小写 / 拼音别名 / 无结果）
 * 3) 快速定位 resolveProfileLocateAction（画布单节点定位、多节点循环定位 1/m..m/m、画布无节点时转添加）
 * 4) 属性面板图元信息卡与搜索控件稳定 id / data-testid 及帮助文档同步断言
 */

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  ALL_NODES,
  getNodeInfo,
  searchNodes,
  findCanvasNodesByType,
  resolveProfileLocateAction
} from '../src/block/registry.js';
import { getTemplateById } from '../src/block/templates.js';
import { getHelpSections } from '../src/block/help_data.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WEB_DIR = path.resolve(__dirname, '..');

test('inspector-info: every node in ALL_NODES has complete metadata via getNodeInfo', () => {
  assert.ok(ALL_NODES.length >= 40, `Expected full catalog, got ${ALL_NODES.length}`);
  for (const def of ALL_NODES) {
    const info = getNodeInfo(def.type);
    assert.ok(info, `getNodeInfo(${def.type}) returned null`);
    assert.ok(info.apiName && info.apiName.length > 0, `${def.type} missing apiName`);
    assert.ok(info.title && info.title.length > 0, `${def.type} missing title`);
    assert.ok(info.signature && info.signature.length > 0, `${def.type} missing signature`);
    assert.ok(info.description && info.description.length > 0, `${def.type} missing description`);
    assert.ok(info.basePoint && info.basePoint.length > 0, `${def.type} missing basePoint`);
    assert.ok(info.axis && info.axis.length > 0, `${def.type} missing axis`);
    assert.ok(info.groupLabel && info.groupLabel.length > 0, `${def.type} missing groupLabel`);
    assert.ok(Array.isArray(info.params), `${def.type} params must be array`);
    assert.ok(info.ports && Array.isArray(info.ports.inputs) && Array.isArray(info.ports.outputs), `${def.type} ports invalid`);
    assert.ok(Array.isArray(info.rules) && info.rules.length > 0, `${def.type} rules must be non-empty`);
    assert.equal(typeof info.colorable, 'boolean', `${def.type} colorable must be boolean`);
    assert.ok(info.colorHint && info.colorHint.length > 0, `${def.type} missing colorHint`);
  }

  // Spot-check key engineering cautions & signatures
  const cyl = getNodeInfo('prim.cylinder');
  assert.ok(cyl.signature.includes('CYLINDER(s, R, H, O=0.0)'));
  assert.equal(cyl.colorable, true);
  assert.ok(cyl.rules.some(r => r.includes('0 < O < R')));

  const box = getNodeInfo('prim.box');
  assert.equal(box.axisWarn, true);
  assert.ok(box.rules.some(r => r.includes('H 沿 X')));

  const arc = getNodeInfo('ext.arc3d');
  assert.ok(arc.rules.some(r => r.includes('管半径') && r.includes('R > D')));

  const port = getNodeInfo('port.point');
  assert.equal(port.colorable, false);
  assert.ok(port.signature.includes('s.setPoint'));
});

test('inspector-search: searchNodes matches Chinese, API name (case-insensitive), aliases/pinyin, and returns empty on miss', () => {
  const byZh = searchNodes('圆柱');
  assert.ok(byZh.some(d => d.type === 'prim.cylinder'));

  const byApiLower = searchNodes('arc3d');
  assert.ok(byApiLower.some(d => d.type === 'ext.arc3d'));

  const byApiUpper = searchNodes('TORISPHERICHEAD');
  assert.ok(byApiUpper.some(d => d.type === 'ext.torispherichead'));

  const byPinyin = searchNodes('wt'); // 弯头简拼
  assert.ok(byPinyin.some(d => d.type === 'ext.arc3d'));

  const byAlias = searchNodes('挖孔');
  assert.ok(byAlias.some(d => d.type === 'bool.subtract'));

  const noMatch = searchNodes('___NON_EXISTENT_PRIMITIVE_XYZ___');
  assert.equal(noMatch.length, 0);
});

test('inspector-locate: resolveProfileLocateAction focuses & cycles existing nodes and falls back to add when absent', () => {
  const doc = getTemplateById('VALVE_BALL_FLANGED');
  assert.ok(doc);

  // VALVE_BALL_FLANGED has multiple prim.cylinder nodes -> should focus & cycle cleanly
  const cyls = findCanvasNodesByType(doc, 'prim.cylinder');
  assert.ok(cyls.length >= 3, `Expected >= 3 cylinders in VALVE_BALL_FLANGED, got ${cyls.length}`);

  const r1 = resolveProfileLocateAction(doc, 'prim.cylinder', null);
  assert.equal(r1.action, 'focus');
  assert.equal(r1.index, 0);
  assert.equal(r1.total, cyls.length);
  assert.equal(r1.nodeId, cyls[0].id);

  const r2 = resolveProfileLocateAction(doc, 'prim.cylinder', r1.nodeId);
  assert.equal(r2.action, 'focus');
  assert.equal(r2.index, 1);
  assert.equal(r2.nodeId, cyls[1].id);

  // Cycling past last item wraps back to 0
  const rWrap = resolveProfileLocateAction(doc, 'prim.cylinder', cyls[cyls.length - 1].id);
  assert.equal(rWrap.action, 'focus');
  assert.equal(rWrap.index, 0);
  assert.equal(rWrap.nodeId, cyls[0].id);

  // Absent primitive type -> returns action: 'add'
  const rMissing = resolveProfileLocateAction(doc, 'ext.roundrect', null);
  assert.equal(rMissing.action, 'add');
  assert.equal(rMissing.nodeType, 'ext.roundrect');
  assert.equal(rMissing.total, 0);
  assert.equal(rMissing.nodeId, null);
});

test('inspector-ui: stable testids, IME guards, and help docs sync exist with zero wpf', () => {
  const html = fs.readFileSync(path.join(WEB_DIR, 'index.html'), 'utf8');
  const panelJs = fs.readFileSync(path.join(WEB_DIR, 'src/block/panel.js'), 'utf8');

  assert.ok(html.includes('id="blk-profile-search"'), 'index.html must include #blk-profile-search');
  assert.ok(html.includes('data-testid="blk-profile-results"'), 'index.html must include blk-profile-results');
  assert.ok(html.includes('data-testid="blk-profile-locate-bar"'), 'index.html must include blk-profile-locate-bar');

  assert.ok(panelJs.includes("dataset.testid = 'blk-inspector-info'"), 'panel.js must render blk-inspector-info');
  assert.ok(panelJs.includes("dataset.testid = 'blk-profile-result-item'"), 'panel.js must render blk-profile-result-item');
  assert.ok(panelJs.includes("dataset.testid = 'blk-profile-add-btn'"), 'panel.js must render blk-profile-add-btn');
  assert.ok(panelJs.includes("dataset.testid = 'blk-profile-next-btn'"), 'panel.js must render blk-profile-next-btn');
  assert.ok(panelJs.includes('compositionstart') && panelJs.includes('compositionend'), 'panel.js must guard IME composition');
  assert.ok(panelJs.includes('未找到匹配图元'), 'panel.js must show empty-match hint');

  for (const lang of ['zh', 'en']) {
    const sections = getHelpSections(lang);
    const allText = sections.flatMap(s => s.items.map(i => `${i.heading} ${i.body}`)).join('\n');
    if (lang === 'zh') {
      assert.ok(allText.includes('图元信息'), 'Help (zh) should document 图元信息');
      assert.ok(allText.includes('快速搜索定位'), 'Help (zh) should document 快速搜索定位');
    } else {
      assert.ok(allText.includes('Primitive Info'), 'Help (en) should document Primitive Info');
      assert.ok(allText.includes('Quick Locate'), 'Help (en) should document Quick Locate');
    }
  }
});

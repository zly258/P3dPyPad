// -*- coding: utf-8 -*-
/**
 * Round 8 专项单元测试：
 * 1) computeAutoLayout 全部 19 套内置模板零节点重叠校验
 * 2) Solo 单节点单独预览依赖闭包、子图编译、非几何节点拒绝与原图零污染
 * 3) Ask4Dist / Solo / setPoint 帮助说明与 UI 清理断言
 */

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { BLOCK_TEMPLATES, getTemplateById } from '../src/block/templates.js';
import { BlockStore, estimateNodeCardSize, computeAutoLayout } from '../src/block/store.js';
import {
  isGeometryPreviewableNode,
  collectUpstreamClosure,
  buildSoloSubgraph,
  compileSoloPreview
} from '../src/block/solo.js';
import { getHelpSections } from '../src/block/help_data.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WEB_DIR = path.resolve(__dirname, '..');

function boxesOverlap(a, b) {
  return !(
    a.x + a.width <= b.x ||
    b.x + b.width <= a.x ||
    a.y + a.height <= b.y ||
    b.y + b.height <= a.y
  );
}

test('computeAutoLayout produces zero bounding-box overlap across all 19 templates', () => {
  assert.ok(BLOCK_TEMPLATES.length >= 28, `expected >= 28 templates, got ${BLOCK_TEMPLATES.length}`);
  for (const tpl of BLOCK_TEMPLATES) {
    const doc = getTemplateById(tpl.id);
    assert.ok(doc, `template ${tpl.id} should exist`);
    const layoutMap = computeAutoLayout(doc);
    assert.equal(layoutMap.size, doc.nodes.length, `all nodes positioned for ${tpl.id}`);

    const entries = Array.from(layoutMap.entries());
    for (let i = 0; i < entries.length; i++) {
      const [idA, boxA] = entries[i];
      assert.equal(boxA.x % 16, 0, `${tpl.id}:${idA} x snapped to 16px`);
      assert.equal(boxA.y % 16, 0, `${tpl.id}:${idA} y snapped to 16px`);
      for (let j = i + 1; j < entries.length; j++) {
        const [idB, boxB] = entries[j];
        assert.equal(
          boxesOverlap(boxA, boxB),
          false,
          `Overlap in template ${tpl.id} between ${idA} ${JSON.stringify(boxA)} and ${idB} ${JSON.stringify(boxB)}`
        );
      }
    }
  }
});

test('estimateNodeCardSize reflects collapsed state and store.autoLayout updates coordinates', () => {
  const doc = getTemplateById('BLIND_B1647_AB');
  const firstGeom = doc.nodes.find(n => n.type === 'prim.cylinder');
  assert.ok(firstGeom);
  const expanded = estimateNodeCardSize({ ...firstGeom, collapsed: false });
  const collapsed = estimateNodeCardSize({ ...firstGeom, collapsed: true });
  assert.ok(expanded.height > collapsed.height, 'expanded card taller than collapsed card');

  const store = new BlockStore(doc);
  store.autoLayout();
  const layoutMap = computeAutoLayout(store.doc);
  for (const n of store.doc.nodes) {
    const pos = layoutMap.get(n.id);
    assert.equal(n.x, pos.x);
    assert.equal(n.y, pos.y);
  }
});

test('Solo preview collects upstream geometry + referenced logic.var nodes without mutating main doc', () => {
  const doc = getTemplateById('BLIND_B1647_AB');
  const snapshotBefore = JSON.stringify(doc);

  // 选取其中一个圆柱节点进行 Solo
  const cylNode = doc.nodes.find(n => n.type === 'prim.cylinder');
  assert.ok(cylNode, 'BLIND_B1647_AB should have a cylinder node');
  assert.equal(isGeometryPreviewableNode(cylNode), true);

  const closure = collectUpstreamClosure(doc, cylNode.id);
  assert.ok(closure.has(cylNode.id));
  // 盲板圆柱引用了 r_rf 或 r_fl 逻辑变量，应被自动纳入闭包
  const hasVarInClosure = doc.nodes.some(n => n.type === 'logic.var' && closure.has(n.id));
  assert.equal(hasVarInClosure, true, 'referenced logic.var node should be pulled into Solo closure');

  const compiled = compileSoloPreview(doc, cylNode.id);
  assert.equal(compiled.ok, true, compiled.reason || 'Solo compile should succeed');
  assert.ok(compiled.code.includes('CYLINDER('), 'Solo Python should emit CYLINDER');
  assert.ok(compiled.subDoc.nodes.length < doc.nodes.length, 'Solo subgraph should be smaller than full graph');

  // 原图绝不被修改
  assert.equal(JSON.stringify(doc), snapshotBefore, 'Original document must remain untouched');
});

test('Solo preview rejects non-geometry nodes with friendly Chinese reason', () => {
  const doc = getTemplateById('BLIND_B1647_AB');
  const portNode = doc.nodes.find(n => n.type === 'port.point');
  const varNode = doc.nodes.find(n => n.type === 'logic.var');
  assert.ok(portNode && varNode);

  assert.equal(isGeometryPreviewableNode(portNode), false);
  assert.equal(isGeometryPreviewableNode(varNode), false);

  const resPort = buildSoloSubgraph(doc, portNode.id);
  assert.equal(resPort.ok, false);
  assert.ok(resPort.reason.includes('无独立 3D 几何外形'));

  const resVar = buildSoloSubgraph(doc, varNode.id);
  assert.equal(resVar.ok, false);
});

test('Help docs cover Ask4Dist, Solo preview, and setPoint in both zh and en', () => {
  for (const lang of ['zh', 'en']) {
    const sections = getHelpSections(lang);
    const allText = sections.flatMap(s => s.items.map(i => `${i.heading} ${i.body}`)).join('\n');
    assert.ok(allText.includes('Ask4Dist'), `Help (${lang}) should document Ask4Dist`);
    assert.ok(allText.includes('Solo'), `Help (${lang}) should document Solo preview`);
    assert.ok(allText.includes('setPoint'), `Help (${lang}) should document setPoint`);
  }
});

test('Round 8 UI invariants: removed auto-port button, Solo banner & segmented-group in HTML', () => {
  const panelSrc = fs.readFileSync(path.join(WEB_DIR, 'src/block/panel.js'), 'utf8');
  assert.equal(panelSrc.includes('一键推导连接端口'), false, 'auto-port button should be removed from panel.js');
  assert.ok(panelSrc.includes('blk-btn-solo'), 'Inspector should render Solo button');
  assert.ok(panelSrc.includes('blk-param-del'), 'Param card should render dedicated delete button');
  assert.ok(panelSrc.includes('blk-palette-group-head'), 'Palette should render prominent collapsible group headers');

  const htmlSrc = fs.readFileSync(path.join(WEB_DIR, 'index.html'), 'utf8');
  assert.ok(htmlSrc.includes('id="blk-solo-banner"'), 'index.html should include #blk-solo-banner');
  assert.ok(htmlSrc.includes('id="blk-btn-exit-solo"'), 'index.html should include #blk-btn-exit-solo');
  assert.equal(htmlSrc.includes('md-segmented-control'), false, 'measure toolbar should use md-segmented-group');
});

function boxesOverlapWithMargin(a, b, margin = 12) {
  return !(
    a.x + a.width + margin <= b.x ||
    b.x + b.width + margin <= a.x ||
    a.y + a.height + margin <= b.y ||
    b.y + b.height + margin <= a.y
  );
}

test('Round 11 layout: >=12px clearance, left-to-right DAG order, compact density, and determinism across all >=28 templates', () => {
  assert.ok(BLOCK_TEMPLATES.length >= 28, `expected >= 28 templates, got ${BLOCK_TEMPLATES.length}`);
  for (const tpl of BLOCK_TEMPLATES) {
    const doc = getTemplateById(tpl.id);
    const map1 = computeAutoLayout(doc);
    const map2 = computeAutoLayout(doc);

    // 100% deterministic
    assert.deepEqual(Array.from(map1.entries()), Array.from(map2.entries()), `Non-deterministic layout for ${tpl.id}`);

    // >= 12px clearance between all node pairs + reasonable bounding-box density
    const entries = Array.from(map1.entries());
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (let i = 0; i < entries.length; i++) {
      const [idA, a] = entries[i];
      minX = Math.min(minX, a.x);
      minY = Math.min(minY, a.y);
      maxX = Math.max(maxX, a.x + a.width);
      maxY = Math.max(maxY, a.y + a.height);
      for (let j = i + 1; j < entries.length; j++) {
        const [idB, b] = entries[j];
        assert.equal(
          boxesOverlapWithMargin(a, b, 12),
          false,
          `Clearance <12px in ${tpl.id} between ${idA} and ${idB}`
        );
      }
    }

    // Left-to-right DAG ordering for all valid edges
    for (const e of doc.edges || []) {
      const fromBox = map1.get(e.from);
      const toBox = map1.get(e.to);
      if (fromBox && toBox) {
        assert.ok(
          fromBox.x < toBox.x,
          `Expected ${tpl.id} edge ${e.from} -> ${e.to} to flow left-to-right (${fromBox.x} < ${toBox.x})`
        );
      }
    }

    // Compactness check: bounding box should not explode wildly
    const spanW = maxX - minX;
    const spanH = maxY - minY;
    assert.ok(spanW < 3600, `${tpl.id} layout width too dispersed: ${spanW}`);
    assert.ok(spanH < 3600, `${tpl.id} layout height too dispersed: ${spanH}`);
  }
});

test('Round 11 layout: handles empty, single-node, cyclic graphs, and custom measuredSizes safely', () => {
  // Empty graph
  const emptyMap = computeAutoLayout({ nodes: [], edges: [] });
  assert.equal(emptyMap.size, 0);

  // Single-node graph
  const singleMap = computeAutoLayout({
    nodes: [{ id: 'n1', type: 'prim.box', x: 500, y: 500, props: {} }],
    edges: []
  });
  assert.equal(singleMap.size, 1);
  assert.equal(singleMap.get('n1').x, 32);
  assert.equal(singleMap.get('n1').y, 32);

  // Cyclic graph (A -> B -> C -> A) must not hang and must still have 0 overlap
  const cyclicDoc = {
    nodes: [
      { id: 'a', type: 'xform.translate', x: 0, y: 0, props: {} },
      { id: 'b', type: 'xform.translate', x: 0, y: 0, props: {} },
      { id: 'c', type: 'xform.translate', x: 0, y: 0, props: {} }
    ],
    edges: [
      { id: 'e1', from: 'a', fromPort: 'out', to: 'b', toPort: 'in' },
      { id: 'e2', from: 'b', fromPort: 'out', to: 'c', toPort: 'in' },
      { id: 'e3', from: 'c', fromPort: 'out', to: 'a', toPort: 'in' }
    ]
  };
  const cycMap = computeAutoLayout(cyclicDoc);
  assert.equal(cycMap.size, 3);
  const cycEntries = Array.from(cycMap.values());
  for (let i = 0; i < cycEntries.length; i++) {
    for (let j = i + 1; j < cycEntries.length; j++) {
      assert.equal(boxesOverlapWithMargin(cycEntries[i], cycEntries[j], 12), false);
    }
  }

  // Custom measuredSizes override
  const tallOverride = new Map([['a', { width: 260, height: 320 }]]);
  const measuredMap = computeAutoLayout(cyclicDoc, tallOverride);
  assert.equal(measuredMap.get('a').width, 260);
  assert.equal(measuredMap.get('a').height, 320);
});

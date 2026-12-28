// -*- coding: utf-8 -*-
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  computeDistance3D,
  formatMeasurementLabel,
  formatSnapStatus,
  findSnapPoint,
  formatBboxInfo,
  formatPortInfo
} from '../src/measure.js';
import {
  getHelpSections,
  getPrimitiveReferenceList,
  searchHelpPrimitives,
  getFunctionReferenceList
} from '../src/block/help_data.js';
import {
  aciToHex,
  isValidAci,
  normalizeAciInput,
  getAciLabel,
  COMMON_ACI_SWATCHES
} from '../src/block/aci_color.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WEB_ROOT = path.resolve(__dirname, '..');

test('measure: computeDistance3D and formatMeasurementLabel compute exact mm distance and deltas', () => {
  const m = computeDistance3D([0, 0, 0], [30, 40, 120]);
  assert.equal(m.distance, 130);
  assert.equal(m.dx, 30);
  assert.equal(m.dy, 40);
  assert.equal(m.dz, 120);
  assert.deepEqual(m.mid, [15, 20, 60]);

  const lbl = formatMeasurementLabel(m, 1);
  assert.equal(lbl, '130.0 mm (ΔX 30.0 · ΔY 40.0 · ΔZ 120.0)');
});

test('measure: findSnapPoint enforces strict port > vertex > surface priority and 10px default threshold', () => {
  const projectFn = (pt) => ({ x: pt[0], y: pt[1] });
  const candidates = [
    { point: [108, 50, 0], kind: 'port' },
    { point: [102, 50, 0], kind: 'vertex' }
  ];

  // Both port (8px away) and vertex (2px away) are within default 10px threshold -> port MUST win
  const portWins = findSnapPoint([100, 50, 0], candidates, projectFn);
  assert.equal(portWins.snapped, true);
  assert.equal(portWins.kind, 'port');
  assert.deepEqual(portWins.point, [108, 50, 0]);

  // With threshold 5px, port is outside (8px > 5px) while vertex is inside (2px <= 5px) -> vertex wins
  const vertexWins = findSnapPoint([100, 50, 0], candidates, projectFn, 5);
  assert.equal(vertexWins.snapped, true);
  assert.equal(vertexWins.kind, 'vertex');
  assert.deepEqual(vertexWins.point, [102, 50, 0]);

  // Exact boundary check (10px away with 10px threshold -> snaps)
  const boundaryHit = findSnapPoint([110, 50, 0], [{ point: [100, 50, 0], kind: 'vertex' }], projectFn, 10);
  assert.equal(boundaryHit.snapped, true);
  assert.equal(boundaryHit.kind, 'vertex');

  // Outside threshold -> surface fallback
  const hitFar = findSnapPoint([125, 50, 0], candidates, projectFn, 10);
  assert.equal(hitFar.snapped, false);
  assert.equal(hitFar.kind, 'surface');
  assert.deepEqual(hitFar.point, [125, 50, 0]);

  // Empty candidates -> surface fallback
  const noCand = findSnapPoint([12, 34, 56], [], projectFn);
  assert.equal(noCand.snapped, false);
  assert.equal(noCand.kind, 'surface');
  assert.deepEqual(noCand.point, [12, 34, 56]);
});

test('measure: formatSnapStatus returns clear bilingual snap labels', () => {
  assert.equal(formatSnapStatus('port', 'zh'), '已吸附: 端口');
  assert.equal(formatSnapStatus('vertex', 'zh'), '已吸附: 顶点');
  assert.equal(formatSnapStatus('surface', 'zh'), '表面');
  assert.equal(formatSnapStatus('port', 'en'), 'Snapped: Port');
  assert.equal(formatSnapStatus('vertex', 'en'), 'Snapped: Vertex');
  assert.equal(formatSnapStatus('surface', 'en'), 'Surface');
});

test('measure: normal pointer cursor, removed bottom-right info panel, and transparent axis gizmo', () => {
  const html = fs.readFileSync(path.join(WEB_ROOT, 'index.html'), 'utf8');
  const css = fs.readFileSync(path.join(WEB_ROOT, 'src/block/block.css'), 'utf8');
  const measureJs = fs.readFileSync(path.join(WEB_ROOT, 'src/measure.js'), 'utf8');
  const appJs = fs.readFileSync(path.join(WEB_ROOT, 'src/app.js'), 'utf8');

  // No crosshair / measure-cursor mutation
  assert.equal(/measure-cursor/.test(css), false, 'block.css must not define .measure-cursor');
  assert.equal(/measure-cursor/.test(measureJs), false, 'measure.js must not toggle measure-cursor');
  assert.equal(/crosshair/.test(measureJs), false, 'measure.js must not set crosshair cursor');
  assert.equal(/measure[^{]*\{[^}]*cursor\s*:\s*crosshair/i.test(css), false, 'block.css measure rules must not set cursor: crosshair');

  // Snap ring highlight exists in CSS & measure.js
  assert.ok(/\.measure-snap-ring/.test(css), 'block.css must style .measure-snap-ring');
  assert.ok(/measure-snap-ring/.test(measureJs), 'measure.js must render .measure-snap-ring');

  // Bottom-right model info panel completely removed
  assert.equal(/measure-info-panel/.test(html), false, 'index.html must not contain #measure-info-panel');
  assert.equal(/id="mip-/.test(html), false, 'index.html must not contain #mip-* elements');
  assert.equal(/measure-info-panel/.test(css), false, 'block.css must not style #measure-info-panel');
  assert.equal(/updateModelInfoPanel/.test(appJs), false, 'app.js must not keep updateModelInfoPanel');

  // Axis gizmo remains transparent with no circular backdrop
  const gizmoBlock = css.match(/#axis-gizmo-canvas\s*\{[\s\S]*?\}/);
  assert.ok(gizmoBlock, 'block.css must contain #axis-gizmo-canvas rule');
  assert.match(gizmoBlock[0], /background:\s*transparent\s*!important/);
  assert.match(gizmoBlock[0], /border:\s*none\s*!important/);
  assert.match(gizmoBlock[0], /box-shadow:\s*none\s*!important/);
});

test('measure: formatBboxInfo and formatPortInfo format model summary cleanly', () => {
  assert.equal(formatBboxInfo({ min: [0, -100, -50], max: [200, 100, 50] }), '200.0 × 200.0 × 100.0 mm');
  assert.equal(formatBboxInfo(null), '—');
  const ports = formatPortInfo([
    { point: [0, 0, 0], direction: [-1, 0, 0] },
    { point: [120, 0, 0], direction: [1, 0, 0] }
  ]);
  assert.equal(ports.length, 2);
  assert.match(ports[0], /^P1: \(0\.0, 0\.0, 0\.0\) → \(-1\.0, 0\.0, 0\.0\)$/);
  assert.match(ports[1], /^P2: \(120\.0, 0\.0, 0\.0\) → \(1\.0, 0\.0, 0\.0\)$/);
});

test('aci_color: validates ACI 1..255 and converts to #rrggbb hex', () => {
  assert.equal(isValidAci(1), true);
  assert.equal(isValidAci(140), true);
  assert.equal(isValidAci(255), true);
  assert.equal(isValidAci(0), false);
  assert.equal(isValidAci(256), false);
  assert.equal(isValidAci(12.5), false);
  assert.equal(isValidAci(''), false);
  assert.equal(isValidAci(null), false);

  assert.equal(normalizeAciInput(''), null);
  assert.equal(normalizeAciInput('30'), 30);
  assert.ok(Number.isNaN(normalizeAciInput('999')));

  assert.equal(aciToHex(1), '#ff0000');
  assert.equal(aciToHex(5), '#0000ff');
  assert.match(aciToHex(140), /^#[0-9a-f]{6}$/);
  assert.equal(aciToHex(0), null);
  assert.ok(COMMON_ACI_SWATCHES.length >= 12);
  assert.match(getAciLabel(1, 'zh'), /ACI 1/);
  assert.equal(getAciLabel(null, 'zh'), '默认');
});

test('help_data: generates complete primitive API & function reference with working search', () => {
  const sectionsZh = getHelpSections('zh');
  const sectionsEn = getHelpSections('en');
  assert.ok(sectionsZh.length >= 3);
  assert.ok(sectionsEn.length >= 3);

  const prims = getPrimitiveReferenceList();
  assert.ok(prims.length >= 30, `Expected >= 30 catalog nodes, got ${prims.length}`);
  const loftHits = searchHelpPrimitives('LOFT');
  assert.ok(loftHits.length >= 1);
  const csteHits = searchHelpPrimitives('CSTE');
  assert.ok(csteHits.length >= 1);

  const fns = getFunctionReferenceList();
  const fnNames = new Set(fns.map(f => f.name));
  for (const required of ['sin', 'cos', 'tan', 'asRadiants', 'asDegrees', 'hypot', 'areEqual', 'pow', 'exp', 'log', 'sqrt']) {
    assert.ok(fnNames.has(required), `Missing required Plant 3D function doc: ${required}`);
  }
});

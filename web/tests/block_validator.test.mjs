import test from 'node:test';
import assert from 'node:assert/strict';
import { createEmptyDoc, createNodeInstance } from '../src/block/model.js';
import { validateGraph } from '../src/block/validator.js';

function makeDoc(nodes, edges = [], params = []) {
  const doc = createEmptyDoc('TEST_PART');
  doc.parameters = params;
  doc.nodes = nodes;
  doc.edges = edges;
  return doc;
}

test('validator: detects DAG cycle', () => {
  const n1 = createNodeInstance('xform.translate', 0, 0, { id: 'n1' });
  const n2 = createNodeInstance('xform.transform', 200, 0, { id: 'n2' });
  const doc = makeDoc(
    [n1, n2],
    [
      { id: 'e1', from: 'n1', fromPort: 'out', to: 'n2', toPort: 'in' },
      { id: 'e2', from: 'n2', fromPort: 'out', to: 'n1', toPort: 'in' }
    ]
  );
  const res = validateGraph(doc);
  assert.equal(res.ok, false);
  assert.ok(res.errors.some(d => d.code === 'GRAPH_CYCLE'));
});

test('validator: enforces solid/profile single-consumer constraint', () => {
  const cyl = createNodeInstance('prim.cylinder', 0, 0, { id: 'c1' });
  const tr1 = createNodeInstance('xform.translate', 200, 0, { id: 't1' });
  const tr2 = createNodeInstance('xform.translate', 200, 140, { id: 't2' });
  const doc = makeDoc(
    [cyl, tr1, tr2],
    [
      { id: 'e1', from: 'c1', fromPort: 'out', to: 't1', toPort: 'in' },
      { id: 'e2', from: 'c1', fromPort: 'out', to: 't2', toPort: 'in' }
    ]
  );
  const res = validateGraph(doc);
  assert.equal(res.ok, false);
  assert.ok(res.errors.some(d => d.code === 'SINGLE_CONSUMER'));
});

test('validator: port type mismatch (solid into LOFT profile port)', () => {
  const cyl = createNodeInstance('prim.cylinder', 0, 0, { id: 'c1' });
  const el = createNodeInstance('ext.ellipse', 0, 120, { id: 'e1' });
  const loft = createNodeInstance('ext.loft', 220, 60, { id: 'l1' });
  const doc = makeDoc(
    [cyl, el, loft],
    [
      { id: 'ed1', from: 'c1', fromPort: 'out', to: 'l1', toPort: 'p1' },
      { id: 'ed2', from: 'e1', fromPort: 'out', to: 'l1', toPort: 'p2' }
    ]
  );
  const res = validateGraph(doc);
  assert.equal(res.ok, false);
  assert.ok(res.errors.some(d => d.code === 'PORT_TYPE'));
});

test('validator: CYLINDER O >= R error and thin hollow warning', () => {
  const badCyl = createNodeInstance('prim.cylinder', 0, 0, {
    id: 'c_bad',
    props: { mode: 'round', R: '50', H: '20', O: '50' }
  });
  const res1 = validateGraph(makeDoc([badCyl]));
  assert.equal(res1.ok, false);
  assert.ok(res1.errors.some(d => d.code === 'CYL_O_GE_R'));

  const thinCyl = createNodeInstance('prim.cylinder', 0, 0, {
    id: 'c_thin',
    props: { mode: 'round', R: '50', H: '3.0', O: '20' }
  });
  const res2 = validateGraph(makeDoc([thinCyl]));
  assert.equal(res2.ok, true);
  assert.ok(res2.warnings.some(d => d.code === 'CYL_THIN_HOLLOW'));
});

test('validator: CONE R1 == R2 warning with auto-fix patch', () => {
  const cone = createNodeInstance('prim.cone', 0, 0, {
    id: 'cn1',
    props: { R1: '50', R2: '50', H: '100', E: '0' }
  });
  const res = validateGraph(makeDoc([cone]));
  const diag = res.warnings.find(d => d.code === 'CONE_DEGEN');
  assert.ok(diag, 'Expected CONE_DEGEN warning');
  assert.ok(diag.fix && diag.fix.patch && diag.fix.patch.R2);
});

test('validator: TORUS R1 <= R2 error', () => {
  const torus = createNodeInstance('prim.torus', 0, 0, {
    id: 't1',
    props: { R1: '30', R2: '30' }
  });
  const res = validateGraph(makeDoc([torus]));
  assert.equal(res.ok, false);
  assert.ok(res.errors.some(d => d.code === 'TORUS_R1_LE_R2'));
});

test('validator: PYRAMID HT <= H error when HT > 0, valid when HT == 0 or HT > H', () => {
  const badPyr = createNodeInstance('prim.pyramid', 0, 0, {
    id: 'p_bad',
    props: { L: '100', W: '80', H: '60', HT: '50' }
  });
  assert.ok(validateGraph(makeDoc([badPyr])).errors.some(d => d.code === 'PYR_HT_LE_H'));

  const pointed = createNodeInstance('prim.pyramid', 0, 0, {
    id: 'p_ok1',
    props: { L: '100', W: '80', H: '60', HT: '0' }
  });
  assert.equal(validateGraph(makeDoc([pointed])).ok, true);

  const frustum = createNodeInstance('prim.pyramid', 0, 0, {
    id: 'p_ok2',
    props: { L: '100', W: '80', H: '60', HT: '120' }
  });
  assert.equal(validateGraph(makeDoc([frustum])).ok, true);
});

test('validator: SPHERESEGMENT and ELLIPSOIDSEGMENT constraints', () => {
  const badSph = createNodeInstance('ext.spheresegment', 0, 0, {
    id: 'ss1',
    props: { R: '50', P: '40', Q: '20' }
  });
  assert.ok(validateGraph(makeDoc([badSph])).errors.some(d => d.code === 'SPHSEG_RANGE'));

  const badEll = createNodeInstance('ext.ellipsoidsegment', 0, 0, {
    id: 'es1',
    props: { RX: '40', RY: '60', P: '20', Q: '0' }
  });
  assert.ok(validateGraph(makeDoc([badEll])).errors.some(d => d.code === 'ELLSEG_RX_LT_RY'));
});

test('validator: ARC3D / ARC3D2 / ARC3DS angle, R > D, and integer S >= 2', () => {
  const badAngle = createNodeInstance('ext.arc3d', 0, 0, {
    id: 'a1',
    props: { D: '50', R: '150', A: '190' }
  });
  assert.ok(validateGraph(makeDoc([badAngle])).errors.some(d => d.code === 'ARC_ANGLE'));

  const smallR = createNodeInstance('ext.arc3d2', 0, 0, {
    id: 'a2',
    props: { D: '60', D2: '40', R: '55', A: '90' }
  });
  const warn = validateGraph(makeDoc([smallR])).warnings.find(d => d.code === 'ARC_R_LE_D');
  assert.ok(warn && warn.fix && warn.fix.patch && warn.fix.patch.R);

  const badS = createNodeInstance('ext.arc3ds', 0, 0, {
    id: 'a3',
    props: { D: '50', D2: '50', R: '150', A: '90', S: '1' }
  });
  assert.ok(validateGraph(makeDoc([badS])).errors.some(d => d.code === 'ARC3DS_S'));
});

test('validator: local variable dependency ordering and cycle detection', () => {
  const v1 = createNodeInstance('logic.var', 0, 0, { id: 'v1', props: { name: 'A', expr: 'B + 1' } });
  const v2 = createNodeInstance('logic.var', 0, 100, { id: 'v2', props: { name: 'B', expr: 'A + 1' } });
  const res = validateGraph(makeDoc([v1, v2]));
  assert.equal(res.ok, false);
  assert.ok(res.errors.some(d => d.code === 'VAR_CYCLE'));
});

test('validator: meta ports, XML-unsafe tooltips, and Support endtype checks', () => {
  const docBadPorts = createEmptyDoc('META_BAD');
  docBadPorts.meta.ports = 'abc';
  assert.ok(validateGraph(docBadPorts).errors.some(d => d.code === 'META_PORTS_INVALID'));

  const docXml = createEmptyDoc('META_XML');
  docXml.meta.tooltipShort = 'A & B <test>';
  docXml.meta.group = 'Support';
  docXml.meta.firstPortEndtypes = 'FL';
  const r = validateGraph(docXml);
  assert.equal(r.ok, true);
  assert.ok(r.warnings.some(d => d.code === 'META_TOOLTIP_XML'));
  assert.ok(r.warnings.some(d => d.code === 'META_SUPPORT_ENDTYPE'));
});

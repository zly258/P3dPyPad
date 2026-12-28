import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { performance } from 'node:perf_hooks';
import { ALL_NODES } from '../src/block/registry.js';
import { createEmptyDoc, createNodeInstance, cloneDoc, serializeDoc, deserializeDoc } from '../src/block/model.js';
import { generatePython, emitNodeSnippet } from '../src/block/codegen.js';
import { BLOCK_TEMPLATES, BLOCK_TEMPLATE_FILES, getTemplateById } from '../src/block/templates.js';
import { FORBIDDEN_METHODS } from '../src/block/validator.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const WEB_ROOT = resolve(__dirname, '..');

function runPythonCheck(code) {
  const harness = `
import ast, sys, math, types

code = sys.stdin.read()
ast.parse(code)

class DummyObj:
    def __init__(self, name='obj'):
        self.name = name
        self.erased = False
    def translate(self, v): return self
    def rotateX(self, a): return self
    def rotateY(self, a): return self
    def rotateZ(self, a): return self
    def mirror(self, p): return self
    def uniteWith(self, other): return self
    def subtractFrom(self, other): return self
    def intersectWith(self, other): return self
    def erase(self): self.erased = True; return self
    def setColor(self, c): self.color = c; return self

class DummyS:
    def __init__(self):
        self.points = []
        self.dims = []
    def setPoint(self, p, d, offset=0):
        self.points.append((p, d, offset))
    def setLinearDimension(self, name, p1, p2):
        self.dims.append((name, p1, p2))

def make_prim(name):
    def fn(*args, **kwargs):
        return DummyObj(name)
    return fn

def make_decorator(*args, **kwargs):
    def dec(fn):
        return fn
    return dec

aqa_mod = types.ModuleType('aqa')
aqa_math = types.ModuleType('aqa.math')
for k in ['pi', 'sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'atan2', 'sqrt', 'radians', 'degrees']:
    setattr(aqa_math, k, getattr(math, k))
aqa_math.asRadiant = math.radians
aqa_math.asDegree = math.degrees
aqa_mod.math = aqa_math

varmain = types.ModuleType('varmain')
primitiv = types.ModuleType('varmain.primitiv')
for k in [
    'BOX', 'CYLINDER', 'CONE', 'TORUS', 'HALFSPHERE', 'PYRAMID',
    'ARC3D', 'ARC3D2', 'ARC3DS', 'ELLIPSOIDHEAD', 'ELLIPSOIDHEAD2',
    'TORISPHERICHEAD', 'TORISPHERICHEAD2', 'TORISPHERICHEADH',
    'SPHERE', 'SPHERESEGMENT', 'ELLIPSOIDSEGMENT', 'ROUNDRECT', 'ELLIPSE', 'LOFT'
]:
    setattr(primitiv, k, make_prim(k))

custom = types.ModuleType('varmain.custom')
custom.activate = make_decorator
custom.group = make_decorator
custom.param = make_decorator
custom.tooltip = make_decorator
custom.LENGTH = 'LENGTH'
custom.INT = 'INT'
custom.DOUBLE = 'DOUBLE'
custom.STRING = 'STRING'

var_basic = types.ModuleType('varmain.var_basic')
for k in ['PIPE', 'CORNERBOX', 'CON_OF', 'CON_OM', 'CON_MJ', 'CON_PL']:
    setattr(var_basic, k, make_prim(k))

for sub, fns in [
    ('varmain.primitiv.ext', [
        'ARC3D', 'ARC3D2', 'ARC3DS', 'ELLIPSOIDHEAD', 'ELLIPSOIDHEAD2',
        'TORISPHERICHEAD', 'TORISPHERICHEAD2', 'TORISPHERICHEADH',
        'SPHERE', 'SPHERESEGMENT', 'ELLIPSOIDSEGMENT', 'ROUNDRECT', 'ELLIPSE', 'LOFT'
    ]),
    ('varmain.primitiv.cste', ['CSTE_I', 'CSTE_C', 'CSTE_L', 'CSTE_T', 'CSTE_Z', 'CSTE_RECT', 'CSTE_CIRC']),
    ('varmain.primitiv.cadapt', ['CADAPT_SQ2RO', 'CADAPT_SQ2SQ']),
    ('varmain.primitiv.fasteners', ['NUT', 'BOLT']),
    ('varmain.divsub', []),
    ('varmain.divsub.cste_001', [
        'CSTE_H', 'CSTE_I', 'CSTE_U', 'CSTE_L', 'CSTE_T', 'CSTE_C', 'CSTE_O',
        'CSTE_R', 'CSTE_F', 'CSTE_Z', 'CSTE_RECT', 'CSTE_CIRC',
        'CADAPT_SQ2RO', 'CADAPT_SQ2SQ',
        'NUT_BOLT_HEAD_6_001', 'CNUT6_001', 'CBOLT6_001', 'CBOLT_001'
    ])
]:
    m = types.ModuleType(sub)
    for fn_name in fns:
        setattr(m, fn_name, make_prim(fn_name))
    sys.modules[sub] = m

sys.modules['aqa'] = aqa_mod
sys.modules['aqa.math'] = aqa_math
sys.modules['varmain'] = varmain
sys.modules['varmain.primitiv'] = primitiv
sys.modules['varmain.custom'] = custom
sys.modules['varmain.var_basic'] = var_basic

ns = {}
exec(code, ns)
fn_candidates = [v for k, v in ns.items() if callable(v) and not k.startswith('_') and getattr(v, '__module__', None) is None]
assert fn_candidates, 'No generated part function found'
s = DummyS()
fn_candidates[-1](s)
print('OK', len(s.points), len(s.dims))
`;
  const candidates = process.env.PYTHON ? [process.env.PYTHON] : (process.platform === 'win32' ? ['python', 'python3', 'py'] : ['python3', 'python']);
  let last = null;
  for (const exe of candidates) {
    last = spawnSync(exe, ['-c', harness], { input: code, encoding: 'utf-8' });
    if (last && last.error && last.error.code === 'ENOENT') continue;
    return last;
  }
  return last;
}

test('codegen: all >=28 built-in templates validate, generate valid Python, and pass Python AST + mock execution', () => {
  assert.ok(BLOCK_TEMPLATES.length >= 28, `Expected at least 28 templates, got ${BLOCK_TEMPLATES.length}`);
  const seenIds = new Set();
  for (const tpl of BLOCK_TEMPLATES) {
    assert.equal(seenIds.has(tpl.id), false, `Duplicate template id: ${tpl.id}`);
    seenIds.add(tpl.id);
    const doc = cloneDoc(tpl.doc);
    const res = generatePython(doc);
    assert.equal(res.ok, true, `Template ${tpl.id} failed validation: ${JSON.stringify(res.diagnostics)}`);
    assert.ok(res.code.includes('# -*- coding: utf-8 -*-'), `${tpl.id} missing utf-8 header`);
    assert.ok(res.code.includes('@activate('), `${tpl.id} missing @activate`);
    for (const bad of FORBIDDEN_METHODS) {
      assert.equal(res.code.includes(bad), false, `${tpl.id} contains forbidden method ${bad}`);
    }

    const py = runPythonCheck(res.code);
    assert.equal(py.status, 0, `Template ${tpl.id} python check failed:\n${py.stderr}\n---CODE---\n${res.code}`);
  }
});

test('codegen: all >=25 standalone .p3d.json template files exist, deserialize, and generate identical Python', () => {
  assert.ok(BLOCK_TEMPLATE_FILES.length >= 25, `Expected at least 25 standalone JSON templates, got ${BLOCK_TEMPLATE_FILES.length}`);
  for (const entry of BLOCK_TEMPLATE_FILES) {
    const filePath = resolve(WEB_ROOT, 'public', 'block_templates', entry.file);
    assert.equal(existsSync(filePath), true, `Missing standalone JSON file: ${filePath}`);
    const raw = readFileSync(filePath, 'utf-8');
    const parsed = deserializeDoc(raw);
    assert.equal(parsed.schemaVersion, '1.2.0', `${entry.file} schemaVersion mismatch`);
    const jsonRes = generatePython(parsed);
    assert.equal(jsonRes.ok, true, `${entry.file} failed validation: ${JSON.stringify(jsonRes.diagnostics)}`);

    const memDoc = getTemplateById(entry.id);
    assert.ok(memDoc, `Missing in-memory template for ${entry.id}`);
    const memRes = generatePython(memDoc);
    assert.equal(jsonRes.code, memRes.code, `${entry.file} generated code differs from built-in template ${entry.id}`);
  }
});

test('codegen: BLIND_B1647_AB raised face starts at X=0 (-X port) and flange disc translates by H_RF', () => {
  const blindTpl = BLOCK_TEMPLATES.find(t => t.id === 'BLIND_B1647_AB');
  assert.ok(blindTpl, 'Missing BLIND_B1647_AB template');
  const res = generatePython(cloneDoc(blindTpl.doc));
  assert.equal(res.ok, true, `BLIND_B1647_AB failed validation: ${JSON.stringify(res.diagnostics)}`);
  assert.ok(
    res.code.includes('o_main = CYLINDER(s, R=r_rf, H=H_RF + 1.0, O=0.0).rotateY(90.0)'),
    `Expected o_main raised face cylinder at origin, got:\n${res.code}`
  );
  assert.ok(
    res.code.includes('o_disc = CYLINDER(s, R=r_fl, H=C_FL, O=0.0).rotateY(90.0).translate((H_RF, 0.0, 0.0))'),
    `Expected o_disc flange body translated by H_RF, got:\n${res.code}`
  );
  assert.ok(res.code.includes('o_main.uniteWith(o_disc)'));
  assert.ok(res.code.includes('o_disc.erase()'));
  assert.ok(res.code.includes('s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))'));
  assert.ok(res.code.includes("s.setLinearDimension('C_FL', (0.0, 0.0, 0.0), (C_FL + H_RF, 0.0, 0.0))"));
});

test('codegen: bool.subtract emits o_base.subtractFrom(o_tool) + o_tool.erase()', () => {
  const flangeTpl = BLOCK_TEMPLATES.find(t => t.id === 'FLANGE_RF_BORE');
  assert.ok(flangeTpl, 'Missing FLANGE_RF_BORE template');
  const res = generatePython(cloneDoc(flangeTpl.doc));
  assert.equal(res.ok, true);
  assert.match(res.code, /\w+\.subtractFrom\(\w+\)/);
  assert.match(res.code, /\w+\.erase\(\)/);
});

test('codegen: LOFT emits e1.erase() and e2.erase()', () => {
  const loftTpl = BLOCK_TEMPLATES.find(t => t.id === 'LOFT_ELLIPSE_PAIR');
  assert.ok(loftTpl, 'Missing LOFT_ELLIPSE_PAIR template');
  const res = generatePython(cloneDoc(loftTpl.doc));
  assert.equal(res.ok, true);
  assert.ok(res.code.includes('LOFT('), 'Expected LOFT call');
  const eraseMatches = res.code.match(/\.erase\(\)/g) || [];
  assert.ok(eraseMatches.length >= 2, `Expected at least 2 .erase() calls for LOFT profiles, got ${eraseMatches.length}`);
});

test('codegen: every node in ALL_NODES produces non-empty snippet via emitNodeSnippet', () => {
  assert.ok(ALL_NODES.length >= 35, `Expected full catalog (>=35 nodes), got ${ALL_NODES.length}`);
  for (const def of ALL_NODES) {
    const inst = createNodeInstance(def.type, 100, 100);
    const snippet = emitNodeSnippet(inst);
    assert.equal(typeof snippet, 'string', `Snippet for ${def.type} must be string`);
    assert.ok(snippet.trim().length > 0, `Snippet for ${def.type} must not be empty`);
  }
});

test('codegen: .p3d.json serialize/deserialize roundtrip preserves codegen output identically', () => {
  const tpl = BLOCK_TEMPLATES[0];
  const doc1 = cloneDoc(tpl.doc);
  const json = serializeDoc(doc1);
  const parsed = deserializeDoc(json);
  assert.equal(parsed.schemaVersion, '1.2.0');
  const code1 = generatePython(doc1).code;
  const code2 = generatePython(parsed).code;
  assert.equal(code1, code2);
});

test('codegen: optional integration with web/src/transpiler.js when present in repo', async () => {
  let transpiler = null;
  try {
    transpiler = await import('../src/transpiler.js');
  } catch {
    return;
  }
  if (typeof transpiler.extractScriptMetadata === 'function') {
    for (const tpl of BLOCK_TEMPLATES) {
      const { code } = generatePython(cloneDoc(tpl.doc));
      const meta = transpiler.extractScriptMetadata(code);
      assert.ok(meta && meta.functionName, `transpiler failed to parse metadata for ${tpl.id}`);
    }
  }
});

test('codegen: 100-node / 180-edge performance stays well under 50ms', () => {
  const doc = createEmptyDoc('PERF_TEST');
  doc.parameters = [{ name: 'D', type: 'LENGTH', default: 100, tooltipShort: 'D' }];
  const cyls = [];
  for (let i = 0; i < 50; i++) {
    const c = createNodeInstance('prim.cylinder', i * 20, 0, {
      id: `c_${i}`,
      props: { mode: 'round', R: 'D / 2.0', H: '20', O: '0' }
    });
    cyls.push(c);
    doc.nodes.push(c);
  }
  let prevId = cyls[0].id;
  for (let i = 1; i < 50; i++) {
    const u = createNodeInstance('bool.unite', i * 20, 120, {
      id: `u_${i}`,
      props: { toolCount: 1 }
    });
    doc.nodes.push(u);
    doc.edges.push({ id: `eb_${i}`, from: prevId, fromPort: 'out', to: u.id, toPort: 'base' });
    doc.edges.push({ id: `et_${i}`, from: cyls[i].id, fromPort: 'out', to: u.id, toPort: 'tool_1' });
    prevId = u.id;
  }
  doc.nodes.push(createNodeInstance('port.point', 0, 240, { id: 'p_0' }));

  const t0 = performance.now();
  const res = generatePython(doc);
  const dt = performance.now() - t0;
  assert.equal(res.ok, true, `Perf graph validation failed: ${JSON.stringify(res.diagnostics)}`);
  assert.ok(dt < 50, `Expected 100-node codegen < 50ms, took ${dt.toFixed(2)}ms`);
});

test('codegen: ACI setColor emits on colored solid/bool nodes, omits when unset, and rejects invalid ACI', () => {
  const doc = {
    schemaVersion: '1.2.0',
    meta: { funcName: 'COLOR_TEST', group: 'Pipe', tooltipShort: '颜色测试', tooltipLong: 'Color Test', lengthUnit: 'mm', ports: 1, firstPortEndtypes: 'PL', defaultId: 'COLOR_TEST' },
    parameters: [{ name: 'D', type: 'LENGTH', default: 100.0, group: 'MainDimensions', tooltipShort: '外径', tooltipLong: 'OD', ask4Dist: false }],
    nodes: [
      { id: 'c1', type: 'prim.cylinder', x: 40, y: 40, varName: 'o_a', props: { mode: 'round', R: 'D / 2.0', H: '80.0', O: '0.0', color: 1 } },
      { id: 'c2', type: 'prim.cylinder', x: 40, y: 200, varName: 'o_b', props: { mode: 'round', R: 'D / 4.0', H: '40.0', O: '0.0' } },
      { id: 'u1', type: 'bool.unite', x: 300, y: 100, props: { toolCount: 1, color: 140 } }
    ],
    edges: [
      { id: 'e1', from: 'c1', fromPort: 'out', to: 'u1', toPort: 'base' },
      { id: 'e2', from: 'c2', fromPort: 'out', to: 'u1', toPort: 'tool_1' }
    ]
  };
  const res = generatePython(doc);
  assert.equal(res.ok, true);
  assert.match(res.code, /o_a\.setColor\(1\)/);
  assert.doesNotMatch(res.code, /o_b\.setColor/);
  assert.match(res.code, /o_a\.setColor\(140\)/);

  // 非法 ACI 触发校验错误
  doc.nodes[0].props.color = 300;
  const badRes = generatePython(doc);
  assert.ok(badRes.diagnostics.some(e => e.code === 'BLK-E-COLOR'));
});

test('codegen: 3 colored built-in templates emit setColor and all 19 templates execute via transpiler.js with zero is-not-defined errors', async () => {
  const { runPlant3dScript } = await import('../src/transpiler.js');
  const coloredIds = ['FLANGE_RF_BORE', 'SPOOL_DOUBLE_FLANGE', 'SUPPORT_CORNER_PEDESTAL'];
  for (const tid of coloredIds) {
    const tpl = BLOCK_TEMPLATES.find(t => t.id === tid);
    assert.ok(tpl, `Missing colored template ${tid}`);
    const { code } = generatePython(tpl.doc);
    assert.match(code, /\.setColor\(\d+\)/, `Expected .setColor(N) in ${tid}`);
  }

  // 构建覆盖全部 35+ Plant 3D 原语的轻量 Mock Kernel，验证 transpiler.js 无任何 X is not defined 报错
  class MockBody {
    constructor(s, params = {}) { this.s = s; this.params = params; this.erased = false; this.color = null; }
    rotateX() { return this; }
    rotateY() { return this; }
    rotateZ() { return this; }
    translate() { return this; }
    scale() { return this; }
    scaleXYZ() { return this; }
    uniteWith() { return this; }
    subtractFrom() { return this; }
    intersectWith() { return this; }
    erase() { this.erased = true; return this; }
    setColor(c) { this.color = c; return this; }
    parameters() { return { H: 50, R: 50, L: 100, W: 100, ...this.params }; }
    pointAt() { return [0, 0, 0]; }
    directionAt() { return [1, 0, 0]; }
  }
  class MockSession {
    constructor() { this.ports = []; this.dimensions = []; this.bodies = []; }
    setPoint(pt, dir) { this.ports.push({ point: pt, direction: dir }); }
    setLinearDimension(name, p1, p2) { this.dimensions.push({ name, p1, p2 }); }
    getCombinedShape() { return { IsNull: () => false }; }
    getColoredShapes() { return [{ color: null, shape: { IsNull: () => false } }]; }
    dispose() {}
  }
  const makePrim = () => (s, ...args) => {
    const b = new MockBody(s, typeof args[0] === 'object' ? args[0] : {});
    if (s && s.bodies) s.bodies.push(b);
    return b;
  };
  const primNames = [
    'BOX', 'CORNERBOX', 'CYLINDER', 'CONE', 'TORUS', 'ARC3D', 'ARC3D2', 'ARC3DS',
    'SPHERE', 'HALFSPHERE', 'ELLIPSOIDHEAD', 'ELLIPSOIDHEAD2',
    'TORISPHERICHEAD', 'TORISPHERICHEAD2', 'TORISPHERICHEADH',
    'SPHERESEGMENT', 'ELLIPSOIDSEGMENT', 'ROUNDRECT', 'ELLIPSE', 'LOFT',
    'PYRAMID', 'PIPE', 'CON_OF', 'CON_OM', 'CON_MJ', 'CON_PL',
    'CSTE_L', 'CSTE_U', 'CSTE_H', 'CSTE_I', 'CSTE_T', 'CSTE_C', 'CSTE_O', 'CSTE_R', 'CSTE_F', 'CSTE_Z', 'CSTE_RECT', 'CSTE_CIRC',
    'CADAPT_SQ2RO', 'CADAPT_SQ2SQ', 'NUT_BOLT_HEAD_6_001', 'CNUT6_001', 'CBOLT6_001', 'CBOLT_001', 'NUT', 'BOLT'
  ];
  const mockKernel = { ManifoldSession: MockSession, meshShape: () => ({ positions: new Float32Array(0), indices: new Uint32Array(0) }) };
  for (const name of primNames) mockKernel[name] = makePrim();

  for (const tpl of BLOCK_TEMPLATES) {
    const { code, ok, diagnostics } = generatePython(tpl.doc);
    assert.equal(ok, true, `${tpl.id} validation errors: ${JSON.stringify(diagnostics)}`);
    const runRes = await runPlant3dScript(code, {}, mockKernel);
    assert.ok(runRes, `transpiler failed on ${tpl.id}`);
  }
});

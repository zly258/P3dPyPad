// -*- coding: utf-8 -*-
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '../..');

const kernel = await import(pathToFileURL(path.join(repoRoot, 'web/src/kernel.js')).href);
const { transpilePythonToJs, runPlant3dScript } = await import(
  pathToFileURL(path.join(repoRoot, 'web/src/transpiler.js')).href
);

await kernel.initKernel();

const SEVEN_SCRIPTS = [
  'pyscripts/custom_scripts/03_valves/VALVE_SAFETY_HG20592_PN16_B.py',
  'pyscripts/custom_scripts/06_equipment/EQ_FIRED_HEATER.py',
  'pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_BES.py',
  'pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_BEU.py',
  'pyscripts/custom_scripts/06_equipment/EQ_STORAGE_TANK_ATM.py',
  'pyscripts/custom_scripts/07_specialty/SPEC_STEAM_HEADER.py',
  'pyscripts/custom_scripts/11_PE_pipe_rack/PE_RK_BACKING_FLANGE.py'
];

test('1. 列表方法转译：append / extend / insert / remove / pop / index / clear', async () => {
  const py = `
def TEST_LIST_METHODS(s, L=100.0):
    xs = []
    xs.append(10.0)
    xs.extend([20.0, 30.0])
    xs.insert(1, 15.0)
    xs.remove(20.0)
    idx = xs.index(15.0)
    last = xs.pop()
    total = sum(xs) + last + idx * 10.0
    xs.clear()
    if len(xs) != 0:
        raise ValueError("clear failed")
    o = BOX(s, L=total, W=40.0, H=20.0)
    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
`;
  const res = await runPlant3dScript(py, {}, kernel);
  assert.ok(res && res.success && res.shape && !res.shape.IsNull());
  const bb = res.shape.manifold.boundingBox();
  // xs = [10, 15], idx = 1, last = 30 => total = 25 + 30 + 10 = 65
  const dy = bb.max[1] - bb.min[1];
  assert.ok(Math.abs(dy - 65.0) < 1e-3, `expected L(Y)=65, got ${dy}`);
  res.session.dispose();
});

test('2. JS 保留字标识符安全重命名（do / default / switch / let / const / delete）', async () => {
  const py = `
def TEST_JS_RESERVED(s, DO=120.0, DI=60.0):
    do = float(DO)
    default = float(DI)
    switch = 20.0
    for let in range(2):
        const = let + 1
    if do > default:
        delete = (do - default) / 2.0
    else:
        delete = 10.0
    o = CYLINDER(s, R=do / 2.0, H=switch + delete + const, O=default / 2.0)
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
`;
  const { jsCode } = transpilePythonToJs(py);
  assert.doesNotMatch(jsCode, /\bvar\s+do\b/);
  assert.doesNotMatch(jsCode, /\bvar\s+default\b/);
  const res = await runPlant3dScript(py, {}, kernel);
  assert.ok(res && res.success && res.shape && !res.shape.IsNull());
  const bb = res.shape.manifold.boundingBox();
  // H = 20 + 30 + 2 = 52
  const dz = bb.max[2] - bb.min[2];
  assert.ok(Math.abs(dz - 52.0) < 1e-3, `expected H=52, got ${dz}`);
  res.session.dispose();
});

test('3. raise -> throw、try/except/finally、dict.items()/values()/keys() 与 % 字符串格式化', async () => {
  const py = `
import math as _m
TABLE = {15: 18.0, 20: 25.0, 25: 32.0}

def TEST_RAISE_DICT_FMT(s, DN=20.0):
    try:
        d = int(round(float(DN)))
    except (TypeError, ValueError):
        d = 0
    if d not in TABLE:
        raise ValueError(u"DN %s 不在表内，可选：%s (ratio=%.1f%%)" % (DN, sorted(TABLE.keys()), 100.0))
    best_od = 0.0
    for k, v in TABLE.items():
        if k == d:
            best_od = v
    vals = list(TABLE.values())
    rem = 7 % 4
    h = best_od + rem + _m.cos(_m.radians(0.0)) * 10.0
    o = CYLINDER(s, R=best_od / 2.0, H=h, O=0.0) \\
        .translate((0.0, 0.0, 0.0))
    s.setPoint((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))
`;
  // 正常路径
  const res = await runPlant3dScript(py, { DN: 20 }, kernel);
  assert.ok(res && res.success && res.shape && !res.shape.IsNull());
  const bb = res.shape.manifold.boundingBox();
  // best_od = 25, rem = 3, cos(0)*10 = 10 => h = 38
  const dz = bb.max[2] - bb.min[2];
  assert.ok(Math.abs(dz - 38.0) < 1e-3, `expected H=38, got ${dz}`);
  res.session.dispose();

  // 异常路径：raise ValueError + % 格式化输出正确消息而非 NaN
  await assert.rejects(
    () => runPlant3dScript(py, { DN: 999 }, kernel),
    err => {
      assert.equal(err.name, 'ValueError');
      assert.match(err.message, /DN 999 不在表内/);
      assert.match(err.message, /\[15, 20, 25\]/);
      assert.match(err.message, /100\.0%/);
      return true;
    }
  );
});

test('4. 7 个历史失败脚本全量回归（Manifold WASM 内核通过 + 有效包围盒 + 三角面 > 0）', async () => {
  for (const rel of SEVEN_SCRIPTS) {
    const absPath = path.join(repoRoot, rel);
    assert.ok(fs.existsSync(absPath), `缺少脚本文件: ${rel}`);
    const code = fs.readFileSync(absPath, 'utf-8');
    const res = await runPlant3dScript(code, {}, kernel);
    assert.ok(res && res.success && res.shape && !res.shape.IsNull(), `${rel} 未生成有效实体`);
    const bb = res.shape.manifold.boundingBox();
    assert.ok(
      bb && bb.min && bb.max &&
      [0, 1, 2].every(k => Number.isFinite(bb.min[k]) && Number.isFinite(bb.max[k]) && bb.max[k] >= bb.min[k]),
      `${rel} 包围盒无效`
    );
    const md = kernel.meshShape(res.shape, 0.5);
    assert.ok(md && md.triangleCount > 0, `${rel} 网格三角面数应 > 0`);
    res.session.dispose();
  }
});

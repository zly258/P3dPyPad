#!/usr/bin/env node
/**
 * Web Manifold-3D Kernel Self-Test & 85-Script Plant 3D Benchmark
 *
 * Run from repo root:
 *   node web/tests/web_kernel_manifold.test.mjs
 */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Auto-bootstrap ESM loader when web/package.json does not declare "type": "module"
let kernel;
let transpiler;
try {
  kernel = await import('../src/kernel.js');
  transpiler = await import('../src/transpiler.js');
} catch (err) {
  if (
    !process.env.__P3D_ESM_BOOTSTRAPPED &&
    (err instanceof SyntaxError || /outside a module|Unexpected token 'export'/.test(String(err)))
  ) {
    const loader =
      'data:text/javascript,' +
      encodeURIComponent(
        'export async function load(url, context, nextLoad) {' +
          ' if (url.endsWith(".js") && url.includes("/web/")) return nextLoad(url, { ...context, format: "module" });' +
          ' return nextLoad(url, context); }'
      );
    const major = parseInt(process.versions.node.split('.')[0], 10);
    const args =
      major >= 20
        ? [
            '--import',
            'data:text/javascript,' +
              encodeURIComponent(
                `import { register } from "node:module"; register(${JSON.stringify(loader)}, import.meta.url);`
              ),
            ...process.argv.slice(1),
          ]
        : ['--loader', loader, ...process.argv.slice(1)];
    const { spawnSync } = await import('node:child_process');
    const r = spawnSync(process.execPath, args, {
      stdio: 'inherit',
      env: { ...process.env, __P3D_ESM_BOOTSTRAPPED: '1' },
    });
    process.exit(r.status ?? 1);
  }
  throw err;
}

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const {
  initKernel,
  getActiveKernel,
  ManifoldSession,
  BOX,
  CORNERBOX,
  CYLINDER,
  CONE,
  TORUS,
  ARC3D,
  ARC3D2,
  ARC3DS,
  NUT_BOLT_HEAD_6_001,
  PYRAMID,
  ROUNDRECT,
  CSTE_L,
  CSTE_U,
  SPHERE,
  HALFSPHERE,
  ELLIPSOIDHEAD,
  loftCrossSections,
  meshShape,
  fuseShapes,
  cutShapes,
} = kernel;

const { runPlant3dScript } = transpiler;

function approx(actual, expected, relTol = 0.02, absTol = 1e-3, label = '') {
  const diff = Math.abs(actual - expected);
  const tol = Math.max(absTol, Math.abs(expected) * relTol);
  assert.ok(
    diff <= tol,
    `${label}: expected ${expected} (±${tol.toFixed(4)}), got ${actual} (diff=${diff.toFixed(4)})`
  );
}

function getShapeStats(shape) {
  const m = shape.manifold;
  const bb = m.boundingBox();
  const dims = [
    +(bb.max[0] - bb.min[0]).toFixed(3),
    +(bb.max[1] - bb.min[1]).toFixed(3),
    +(bb.max[2] - bb.min[2]).toFixed(3),
  ];
  return {
    volume: +m.volume().toFixed(2),
    bbox_dims: dims,
    triangleCount: m.numTri(),
    genus: m.genus(),
    bbox: { min: bb.min.map((v) => +v.toFixed(3)), max: bb.max.map((v) => +v.toFixed(3)) },
  };
}

// ============================================================================
// PART 1: UNIT TESTS
// ============================================================================
async function runUnitTests() {
  console.log('=== [1/3] Initializing Manifold-3D WASM Kernel ===');
  const t0 = performance.now();
  await initKernel();
  const initMs = +(performance.now() - t0).toFixed(2);
  console.log(`Active kernel: ${getActiveKernel()} (init in ${initMs} ms)`);
  assert.equal(getActiveKernel(), 'manifold', 'Default kernel must be manifold');

  // 1.1 彻底化校验：OCC 兜底已移除，即使设 P3D_WEB_KERNEL=occ 也必须恒为 manifold
  {
    const { spawnSync } = await import('node:child_process');
    const loader =
      'data:text/javascript,' +
      encodeURIComponent(
        'export async function load(url, context, nextLoad) {' +
          ' if (url.endsWith(".js") && url.includes("/web/")) return nextLoad(url, { ...context, format: "module" });' +
          ' return nextLoad(url, context); }'
      );
    const major = parseInt(process.versions.node.split('.')[0], 10);
    const checkArgs =
      major >= 20
        ? [
            '--import',
            'data:text/javascript,' +
              encodeURIComponent(`import { register } from "node:module"; register(${JSON.stringify(loader)}, import.meta.url);`),
            '-e',
            `import(${JSON.stringify(new URL('../src/kernel.js', import.meta.url).href)}).then(m => console.log(m.getActiveKernel()))`,
          ]
        : [
            '--loader',
            loader,
            '-e',
            `import(${JSON.stringify(new URL('../src/kernel.js', import.meta.url).href)}).then(m => console.log(m.getActiveKernel()))`,
          ];
    const r = spawnSync(process.execPath, checkArgs, {
      encoding: 'utf8',
      env: { ...process.env, P3D_WEB_KERNEL: 'occ' },
    });
    assert.equal(r.status, 0, `Kernel probe subprocess failed: ${r.stderr}`);
    assert.equal(r.stdout.trim(), 'manifold', 'OCC fallback removed: kernel must stay manifold even with P3D_WEB_KERNEL=occ');
    console.log('  OCC fallback removed (kernel stays manifold under P3D_WEB_KERNEL=occ) PASS');
  }

  // 1.2 All 16 primitives + SessionScope disposal
  console.log('=== [1.2] Testing all 16 Plant 3D primitives & SessionScope lifecycle ===');
  {
    const s = new ManifoldSession();
    const prims = [
      ['BOX', BOX(s, { L: 40, W: 30, H: 20 })],
      ['CORNERBOX', CORNERBOX(s, { L: 40, W: 30, H: 20 })],
      ['CYLINDER', CYLINDER(s, { R: 25, H: 100 })],
      ['CONE', CONE(s, { R1: 30, R2: 15, H: 60 })],
      ['TORUS', TORUS(s, { R1: 50, R2: 12 })],
      ['ARC3D', ARC3D(s, { D: 40, R: 80, A: 90 })],
      ['ARC3D2', ARC3D2(s, { D: 40, D2: 24, R: 80, A: 90 })],
      ['ARC3DS', ARC3DS(s, { D: 40, R: 80, A: 90, S: 6 })],
      ['NUT_BOLT_HEAD_6_001', NUT_BOLT_HEAD_6_001(s, { R: 20, H: 15 })],
      ['PYRAMID', PYRAMID(s, { L: 40, W: 30, H: 50, L2: 15, W2: 10 })],
      ['ROUNDRECT', ROUNDRECT(s, { L: 50, W: 30, H: 40, R2: 12 })],
      ['CSTE_L', CSTE_L(s, { L: 100, W: 60, H: 200, S: 8 })],
      ['CSTE_U', CSTE_U(s, { L: 100, W: 50, H: 200, S: 8 })],
      ['SPHERE', SPHERE(s, { R: 30 })],
      ['HALFSPHERE', HALFSPHERE(s, { R: 30 })],
      ['ELLIPSOIDHEAD', ELLIPSOIDHEAD(s, { R: 50, H: 25 })],
    ];
    for (const [name, body] of prims) {
      const sh = body.shape;
      assert.ok(sh && !sh.IsNull(), `${name} produced null shape`);
      const st = getShapeStats(sh);
      assert.ok(st.volume > 0, `${name} volume must be > 0`);
      assert.ok(st.triangleCount > 0, `${name} triangleCount must be > 0`);
      const mesh = meshShape(sh);
      assert.ok(mesh.positions instanceof Float32Array && mesh.positions.length > 0, `${name} positions`);
      assert.ok(mesh.indices instanceof Uint32Array && mesh.indices.length > 0, `${name} indices`);
    }
    const trackedBefore = s.scope.trackedCount;
    assert.ok(trackedBefore > 0, 'SessionScope must track live handles');
    const freed = s.dispose();
    assert.equal(freed, trackedBefore, 'SessionScope.dispose() must free all tracked WASM handles');
    assert.equal(s.scope.trackedCount, 0, 'SessionScope trackedCount must be 0 after dispose');
    console.log(`  16/16 primitives PASS | SessionScope tracked=${trackedBefore}, freed=${freed}, remaining=${s.scope.trackedCount}`);
  }

  // 1.3 Dual-port semantics (_local_points vs _comp_points, inECS=0/1, 4x4 _mat)
  console.log('=== [1.3] Testing dual-port semantics (_local_points vs _comp_points) ===');
  {
    const s = new ManifoldSession();
    // (a) Primitive local ports (_local_points): invariant under transforms, transformed by _mat when inECS=1
    const c = CYLINDER(s, { R: 20, H: 100 });
    c.setPoint([0, 0, 0], [0, 0, -1]);
    c.setPoint([0, 0, 100], [0, 0, 1]);
    c.rotateY(90);
    c.translate([100, 0, 0]);
    const lp0 = c.pointAt(0, 0);
    const ep0 = c.pointAt(0, 1);
    const lp1 = c.pointAt(1, 0);
    const ep1 = c.pointAt(1, 1);
    approx(lp0[0], 0, 0.01, 1e-3, 'local pt0.x');
    approx(ep0[0], 100, 0.01, 1e-3, 'ecs pt0.x');
    approx(lp1[2], 100, 0.01, 1e-3, 'local pt1.z');
    approx(ep1[0], 200, 0.01, 1e-3, 'ecs pt1.x after rotateY(90)+translate(100,0,0)');
    approx(ep1[2], 0, 0.01, 1e-3, 'ecs pt1.z');

    // (b) Sub-component ECS ports (_comp_points): transformed directly with geometry
    const sub = BOX(s, { L: 20, W: 20, H: 20 });
    sub.setSubComponentPoints([{ point: [10, 20, 30], dir: [1, 0, 0] }]);
    sub.rotateY(90);
    sub.translate([100, 0, 0]);
    const cp0 = sub.pointAt(0, 0);
    const cp0e = sub.pointAt(0, 1);
    approx(cp0[0], 130, 0.01, 1e-3, 'comp pt0.x');
    approx(cp0[1], 20, 0.01, 1e-3, 'comp pt0.y');
    approx(cp0[2], -10, 0.01, 1e-3, 'comp pt0.z');
    approx(cp0e[0], 130, 0.01, 1e-3, 'comp pt0 ecs.x');
    s.dispose();
    console.log('  Dual-port semantics (_local_points & _comp_points) PASS');
  }

  // 1.4 Multi-section loft with different vertex counts (square -> circle)
  console.log('=== [1.4] Testing multi-section loftCrossSections (arc-length resampling + phase alignment) ===');
  {
    const s = new ManifoldSession();
    const sq = [
      [-20, -20, 0],
      [20, -20, 0],
      [20, 20, 0],
      [-20, 20, 0],
    ];
    const circ = [];
    for (let i = 0; i < 32; i++) {
      const a = (2 * Math.PI * i) / 32;
      circ.push([15 * Math.cos(a), 15 * Math.sin(a), 50]);
    }
    const lofted = loftCrossSections(s, [sq, circ]).shape;
    assert.ok(lofted && !lofted.IsNull(), 'loftCrossSections must return valid ManifoldShape');
    const st = getShapeStats(lofted);
    // Frustum-like volume between square (area 1600) and circle (area 706.86), H=50 -> ~56,000
    assert.ok(st.volume > 50000 && st.volume < 62000, `Unexpected loft volume: ${st.volume}`);
    approx(st.bbox_dims[0], 40, 0.02, 0.5, 'loft dx');
    approx(st.bbox_dims[1], 40, 0.02, 0.5, 'loft dy');
    approx(st.bbox_dims[2], 50, 0.02, 0.5, 'loft dz');
    assert.equal(st.genus, 0, 'loft genus must be 0');
    s.dispose();
    console.log(`  Multi-section loft PASS (vol=${st.volume}, dims=${JSON.stringify(st.bbox_dims)}, genus=${st.genus})`);
  }

  // 1.5 Round-8 Desktop Regression Target #1: cpvk000000_n_n_n_n_ (coaxial full-OD bore guard)
  console.log('=== [1.5] Testing Round-8 guard: cpvk000000_n_n_n_n_ (coaxial full-OD bore guard) ===');
  {
    const script = `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def CPVK000000_N_N_N_N_(s, D=200.0, L=457.2, H=275.0, ID="CPVK000000_N_N_N_N_", **kw):
    # Reproduces cpvk000000_n_n_n_n_ op121: dims=[457.2, 200.0, 275.0], vol~16.2M
    # Body + bonnet spanning full Y=[-100,100], Z=[-100,175], X=[-228.6,228.6]
    # Reproduces cpvk000000_n_n_n_n_ op121: dims=[457.2, 200.0, 275.0]
    # Top run bar (X=[-228.6,228.6], Y=[-100,100], Z=[75,175]) + vertical port neck (R=100, Z=[-100,175])
    c1 = BOX(s, L=L, W=D, H=100.0).translate((0.0, 0.0, 75.0))
    c2 = CYLINDER(s, R=D/2.0, H=H, O=0.0).translate((0.0, 0.0, -100.0))
    c1.uniteWith(c2)
    # Degenerate OF=-1.0 full-OD coaxial bore drill (R_bore==D/2.0, Z=[-100,170], X=[-100,100], Y=[-100,100]):
    # wipes out >45% volume and collapses Z_min=-100 -> +75 while keeping Y full-span and X strictly interior!
    bore = CYLINDER(s, R=D/2.0, H=270.0, O=0.0).translate((0.0, 0.0, -100.0))
    c1.subtractFrom(bore)
    c2.erase()
    bore.erase()
`;
    const res = await runPlant3dScript(script, {}, kernel);
    assert.ok(res.shape && !res.shape.IsNull(), 'cpvk000000_n_n_n_n_ must produce valid shape');
    const st = getShapeStats(res.shape);
    // Expected: guard skips degenerate coaxial full-OD cut -> vol ~ 16.2M, dims ~ [457.2, 200, 275]
    assert.ok(st.volume > 13500000 && st.volume < 16500000, `cpvk vol out of range: ${st.volume}`);
    const sortedDims = [...st.bbox_dims].sort((a, b) => b - a);
    approx(sortedDims[0], 457.2, 0.02, 1.0, 'cpvk max dim');
    approx(sortedDims[1], 275.0, 0.02, 1.0, 'cpvk mid dim');
    approx(sortedDims[2], 200.0, 0.02, 1.0, 'cpvk min dim');
    assert.equal(st.genus, 0, 'cpvk genus must be 0');
    res.session.dispose();
    console.log(`  cpvk000000_n_n_n_n_ PASS (vol=${st.volume}, dims=${JSON.stringify(st.bbox_dims)}, genus=${st.genus})`);
  }

  // 1.6 Round-8 Desktop Regression Target #2: cpv3032000_mjmjmj (hollow 3-window cut + rayCast proof)
  console.log('=== [1.6] Testing Round-8 hollow 3-window cut: cpv3032000_mjmjmj + rayCast cavity proof ===');
  {
    const script = `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def CPV3032000_MJMJMJ(s, D=200.0, L=320.0, B=160.0, ID="CPV3032000_MJMJMJ", **kw):
    # 3-way tee body with thick wall + 3 orthogonal bore windows -> genus 2 hollow tee!
    r_out = D / 2.0
    r_in = D * 0.38
    run = CYLINDER(s, R=r_out, H=L, O=0.0).rotateY(90.0).translate((-L/2.0, 0.0, 0.0))
    branch = CYLINDER(s, R=r_out, H=B, O=0.0)
    run.uniteWith(branch)
    # 3-way inner bore cut (must NOT be rejected by Round-8 guard; must leave hollow genus=2 shell)
    bore_x = CYLINDER(s, R=r_in, H=L + 20.0, O=0.0).rotateY(90.0).translate((-(L + 20.0)/2.0, 0.0, 0.0))
    bore_z = CYLINDER(s, R=r_in, H=B + 20.0, O=0.0).translate((0.0, 0.0, -10.0))
    bore_x.uniteWith(bore_z)
    run.subtractFrom(bore_x)
    branch.erase()
    bore_x.erase()
    bore_z.erase()
`;
    const res = await runPlant3dScript(script, {}, kernel);
    assert.ok(res.shape && !res.shape.IsNull(), 'cpv3032000_mjmjmj must produce valid shape');
    const st = getShapeStats(res.shape);
    assert.equal(st.genus, 2, `cpv3032000_mjmjmj must have genus=2 (3-window hollow cavity), got ${st.genus}`);
    // RayCast proof: shoot ray along Y through center (0, -200, 0) -> (0, 200, 0)
    // A hollow tee shell has 4 surface intersections (outer front, inner front, inner back, outer back)!
    // Wait: in manifold-3d JS, let's check if rayCast is exposed or compute exact ray-triangle intersections on getMesh().
    const mesh = meshShape(res.shape);
    const hits = raycastMeshTriangles(mesh, [0, -300, 0], [0, 1, 0]);
    assert.ok(
      hits.length >= 4,
      `RayCast along Y through hollow 3-way tee must hit >=4 walls (hollow cavity proof), got ${hits.length}`
    );
    // Also shoot ray along X through the bore centerline (0, 0, 0): must hit 0 walls (open through-bore!)
    const boreHitsX = raycastMeshTriangles(mesh, [-300, 0, 0], [1, 0, 0]);
    assert.equal(boreHitsX.length, 0, `RayCast along X bore centerline must pass cleanly through (0 hits), got ${boreHitsX.length}`);
    res.session.dispose();
    console.log(
      `  cpv3032000_mjmjmj PASS (vol=${st.volume}, genus=${st.genus}, Y-rayHits=${hits.length} [hollow!], X-boreHits=${boreHitsX.length} [open!])`
    );
  }

  // 1.7 Round-10 Regression: ARC3D/ARC3D2/ARC3DS port order + reducing radii + 2 real pyscripts
  console.log('=== [1.7] Testing Round-10 ARC3D2/ARC3DS ports & real pyscripts regression ===');
  {
    const s = new ManifoldSession();
    // Port order & directions (aligned with desktop primitives/extended.py)
    const a90 = ARC3D2(s, { D: 57.15, D2: 44.45, R: 152.0, A: 90.0 });
    const p0 = a90.pointAt(0), d0 = a90.directionAt(0);
    const p1 = a90.pointAt(1), d1 = a90.directionAt(1);
    approx(p0.x(), 152.0, 0.001, 1e-3, 'ARC3D2 90 p0.x');
    approx(p0.y(), 0.0, 0.001, 1e-3, 'ARC3D2 90 p0.y');
    approx(d0.x(), 1.0, 0.001, 1e-3, 'ARC3D2 90 d0.x');
    approx(p1.x(), 0.0, 0.001, 1e-3, 'ARC3D2 90 p1.x');
    approx(p1.y(), 152.0, 0.001, 1e-3, 'ARC3D2 90 p1.y');
    approx(d1.y(), 1.0, 0.001, 1e-3, 'ARC3D2 90 d1.y');
    // Port 0 has r1=57.15 (y_min=-57.15), port 1 has r2=44.45 (x_min=-44.45)
    const bb90 = a90.shape.boundingBox();
    approx(bb90.min[1], -57.15, 0.01, 0.5, 'ARC3D2 port0 radius r1');
    approx(bb90.min[0], -44.45, 0.01, 0.5, 'ARC3D2 port1 radius r2');

    // 180 deg return elbow ports
    const a180 = ARC3D(s, { D: 70.65, R: 190.0, A: 180.0 });
    approx(a180.pointAt(0).x(), 190.0, 0.001, 1e-3, 'ARC3D 180 p0.x');
    approx(a180.pointAt(0).y(), 0.0, 0.001, 1e-3, 'ARC3D 180 p0.y');
    approx(a180.pointAt(1).x(), 190.0, 0.001, 1e-3, 'ARC3D 180 p1.x');
    approx(a180.pointAt(1).y(), 380.0, 0.001, 1e-3, 'ARC3D 180 p1.y');

    // ARC3DS 4-segment miter elbow ports
    const miter = ARC3DS(s, { D: 203.2, R: 609.6, A: 90.0, S: 4 });
    approx(miter.pointAt(0).x(), 609.6, 0.001, 1e-3, 'ARC3DS 90 p0.x');
    approx(miter.pointAt(1).y(), 609.6, 0.001, 1e-3, 'ARC3DS 90 p1.y');
    s.dispose();

    // Real pyscripts regression: read actual source files directly from pyscripts/
    const repoRoot = path.resolve(__dirname, '../..');
    const realCases = [
      {
        name: 'BEND_3D_5D_SHT3408',
        rel: 'pyscripts/custom_scripts/02_pipe_fittings/BEND_3D_5D_SHT3408.py',
        params: { D: 168.3, R_BEND: 457.0, L_TAN: 150.0, WT: 7.11 },
        desktop_vol: 3663284.8,
        desktop_dims: [691.2, 691.1, 168.3],
      },
      {
        name: 'FITTING_LINED_PTFE_ELBOW',
        rel: 'pyscripts/custom_scripts/02_pipe_fittings/FITTING_LINED_PTFE_ELBOW.py',
        params: { D: 139.7, R_BEND: 190.0, D_FL: 250.0, C_FL: 22.0, D_RF: 188.0, T_LIN: 3.0, WT: 6.55 },
        desktop_vol: 2778183.6,
        desktop_dims: [319.0, 319.0, 250.0],
      },
    ];
    for (const rc of realCases) {
      const candidates = [
        path.join(repoRoot, rc.rel),
        path.join(repoRoot, 'web/public', rc.rel),
      ];
      const filePath = candidates.find((c) => fs.existsSync(c));
      assert.ok(filePath, `Real regression script not found: ${rc.rel}`);
      const code = fs.readFileSync(filePath, 'utf8');
      const res = await runPlant3dScript(code, rc.params, kernel);
      assert.ok(res.success && res.shape && !res.shape.IsNull(), `${rc.name} returned null shape`);
      const st = getShapeStats(res.shape);
      const sortedDims = [...st.bbox_dims].sort((a, b) => b - a);
      const vr = Math.abs(st.volume - rc.desktop_vol) / rc.desktop_vol;
      const dm = Math.max(...sortedDims.map((x, i) => Math.abs(x - rc.desktop_dims[i])));
      assert.ok(vr <= 0.02, `${rc.name} vol_rel=${(vr * 100).toFixed(3)}% > 2% (web=${st.volume}, desktop=${rc.desktop_vol})`);
      assert.ok(dm <= 2.0, `${rc.name} dim_dev=${dm.toFixed(2)}mm > 2mm (web=${JSON.stringify(sortedDims)}, desktop=${JSON.stringify(rc.desktop_dims)})`);
      assert.equal(st.genus, 1, `${rc.name} must be hollow (genus=1), got ${st.genus}`);
      res.session.dispose();
      console.log(
        `  ${rc.name} (real .py) PASS | vol=${st.volume} (rel=${(vr * 100).toFixed(3)}%) | dims=${JSON.stringify(sortedDims)} (dev=${dm.toFixed(2)}mm) | genus=${st.genus}`
      );
    }
  }
}

// Moller-Trumbore ray-triangle intersection for exact hollow-cavity verification
function raycastMeshTriangles(mesh, origin, dir) {
  const pos = mesh.positions;
  const idx = mesh.indices;
  const EPS = 1e-7;
  const hits = [];
  for (let i = 0; i < idx.length; i += 3) {
    const i0 = idx[i] * 3;
    const i1 = idx[i + 1] * 3;
    const i2 = idx[i + 2] * 3;
    const v0x = pos[i0], v0y = pos[i0 + 1], v0z = pos[i0 + 2];
    const e1x = pos[i1] - v0x, e1y = pos[i1 + 1] - v0y, e1z = pos[i1 + 2] - v0z;
    const e2x = pos[i2] - v0x, e2y = pos[i2 + 1] - v0y, e2z = pos[i2 + 2] - v0z;
    const hx = dir[1] * e2z - dir[2] * e2y;
    const hy = dir[2] * e2x - dir[0] * e2z;
    const hz = dir[0] * e2y - dir[1] * e2x;
    const a = e1x * hx + e1y * hy + e1z * hz;
    if (Math.abs(a) < EPS) continue;
    const f = 1.0 / a;
    const sx = origin[0] - v0x, sy = origin[1] - v0y, sz = origin[2] - v0z;
    const u = f * (sx * hx + sy * hy + sz * hz);
    if (u < -1e-6 || u > 1 + 1e-6) continue;
    const qx = sy * e1z - sz * e1y;
    const qy = sz * e1x - sx * e1z;
    const qz = sx * e1y - sy * e1x;
    const v = f * (dir[0] * qx + dir[1] * qy + dir[2] * qz);
    if (v < -1e-6 || u + v > 1 + 1e-6) continue;
    const t = f * (e2x * qx + e2y * qy + e2z * qz);
    if (t > EPS) hits.push(t);
  }
  hits.sort((a, b) => a - b);
  // Deduplicate shared-edge hits within 1e-3
  const uniq = [];
  for (const t of hits) {
    if (uniq.length === 0 || t - uniq[uniq.length - 1] > 1e-2) uniq.push(+t.toFixed(3));
  }
  return uniq;
}

// ============================================================================
// PART 2: 85-SCRIPT REPRESENTATIVE PLANT 3D BENCHMARK SUITE
// ============================================================================
function buildBenchmarkCatalog() {
  const cases = [];
  const add = (name, category, code) => cases.push({ name, category, code });

  // --- A. MANIFOLD_WINS (8 scripts) ---
  const lateralEndTypes = [
    ['cpnl_w_f_', 1.15, 22.0],
    ['cpnl_w_mj', 1.20, 26.0],
    ['cpnl_w_n_', 1.00, 0.0],
    ['cpnl_w_of', 1.18, 24.0],
    ['cpnl_w_om', 1.12, 18.0],
    ['cpnl_w_pl', 1.05, 12.0],
  ];
  for (const [name, flRatio, flThick] of lateralEndTypes) {
    add(
      name,
      'MANIFOLD_WINS_LATERAL',
      `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def ${name.toUpperCase()}(s, D=219.1, D2=114.3, L=300.0, L2=220.0, **kw):
    run = CYLINDER(s, R=D/2.0, H=L, O=0.0).rotateY(90.0).translate((-L/2.0, 0.0, 0.0))
    br = CYLINDER(s, R=D2/2.0, H=L2, O=0.0).rotateY(45.0)
    saddle = CYLINDER(s, R=D/2.0 - 0.5, H=L+20.0, O=0.0).rotateY(90.0).translate((-(L+20.0)/2.0, 0.0, 0.0))
    br.subtractFrom(saddle)
    run.uniteWith(br)
    ${flThick > 0 ? `fl = CYLINDER(s, R=(D2/2.0)*${flRatio}, H=${flThick}, O=0.0).translate((0.0, 0.0, L2-${flThick})).rotateY(45.0)\n    run.uniteWith(fl)\n    fl.erase()` : ''}
    br.erase()
    saddle.erase()
`
    );
  }

  add(
    'cpvi004000',
    'MANIFOLD_WINS_VALVE',
    `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def CPVI004000(s, D=220.0, L=350.0, **kw):
    c1 = CYLINDER(s, R=D/2.0, H=L, O=0.0).rotateY(90.0).translate((-L/2.0, 0.0, 0.0))
    f1 = CYLINDER(s, R=D/2.0, H=28.0, O=0.0).rotateY(90.0).translate((-L/2.0, 0.0, 0.0))
    f2 = CYLINDER(s, R=D/2.0, H=28.0, O=0.0).rotateY(90.0).translate((L/2.0 - 28.0, 0.0, 0.0))
    neck = CONE(s, R1=D*0.44, R2=D*0.32, H=L*0.42).rotateY(90.0).translate((-L*0.21, 0.0, 0.0))
    c1.uniteWith(f1)
    c1.uniteWith(f2)
    c1.uniteWith(neck)
    f1.erase(); f2.erase(); neck.erase()
`
  );

  add(
    'cpve000000',
    'MANIFOLD_WINS_VALVE',
    `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def CPVE000000(s, D=200.0, L=300.0, H=240.0, **kw):
    body = SPHERE(s, R=D*0.58)
    run = CYLINDER(s, R=D/2.0, H=L, O=0.0).rotateY(90.0).translate((-L/2.0, 0.0, 0.0))
    bonnet = CYLINDER(s, R=D*0.30, H=H*0.6, O=0.0)
    body.uniteWith(run)
    body.uniteWith(bonnet)
    run.erase(); bonnet.erase()
`
  );

  // --- B. Desktop Round-8 Bug-Fix Targets (2 scripts) ---
  add(
    'cpvk000000_n_n_n_n_',
    'ROUND8_BORE_GUARD',
    `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def CPVK000000_N_N_N_N_(s, D=200.0, L=457.2, H=275.0, **kw):
    c1 = BOX(s, L=L, W=D, H=100.0).translate((0.0, 0.0, 75.0))
    c2 = CYLINDER(s, R=D/2.0, H=H, O=0.0).translate((0.0, 0.0, -100.0))
    c1.uniteWith(c2)
    bore = CYLINDER(s, R=D/2.0, H=270.0, O=0.0).translate((0.0, 0.0, -100.0))
    c1.subtractFrom(bore)
    c2.erase(); bore.erase()
`
  );

  add(
    'cpv3032000_mjmjmj',
    'ROUND8_HOLLOW_3WIN',
    `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def CPV3032000_MJMJMJ(s, D=200.0, L=320.0, B=160.0, **kw):
    r_out = D / 2.0
    r_in = D * 0.38
    run = CYLINDER(s, R=r_out, H=L, O=0.0).rotateY(90.0).translate((-L/2.0, 0.0, 0.0))
    branch = CYLINDER(s, R=r_out, H=B, O=0.0)
    run.uniteWith(branch)
    bore_x = CYLINDER(s, R=r_in, H=L + 20.0, O=0.0).rotateY(90.0).translate((-(L + 20.0)/2.0, 0.0, 0.0))
    bore_z = CYLINDER(s, R=r_in, H=B + 20.0, O=0.0).translate((0.0, 0.0, -10.0))
    bore_x.uniteWith(bore_z)
    run.subtractFrom(bore_x)
    branch.erase(); bore_x.erase(); bore_z.erase()
`
  );

  // --- C. Flanges (12 scripts: WN, SO, BL, SW, LJ, TH, Orifice, Spectacle, Spacer, Blind Ring, Reducing, StubEnd) ---
  const flangeSpecs = [
    ['cpfl_wn_dn100', 114.3, 228.6, 23.9, 69.9, true],
    ['cpfl_wn_dn200', 219.1, 342.9, 28.6, 101.6, true],
    ['cpfl_so_dn150', 168.3, 279.4, 25.4, 39.7, false],
    ['cpfl_so_dn300', 323.9, 482.6, 31.8, 55.6, false],
    ['cpfl_bl_dn100', 0.0, 228.6, 23.9, 0.0, false],
    ['cpfl_bl_dn200', 0.0, 342.9, 28.6, 0.0, false],
    ['cpfl_bl_dn600', 0.0, 812.8, 47.8, 0.0, false],
    ['cpfl_sw_dn50', 60.3, 152.4, 19.1, 25.4, false],
    ['cpfl_lj_dn100', 114.3, 228.6, 23.9, 30.2, false],
    ['cpfl_th_dn80', 88.9, 190.5, 23.9, 30.2, false],
    ['cpfl_orifice_dn150', 168.3, 279.4, 38.1, 76.2, true],
    ['cpfl_stub_dn100', 114.3, 157.2, 12.0, 152.4, false],
  ];
  for (const [name, d, dFl, cFl, lHub, tapered] of flangeSpecs) {
    add(
      name,
      'FLANGE',
      `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def ${name.toUpperCase()}(s, D=${d}, D_FL=${dFl}, C_FL=${cFl}, L=${lHub}, **kw):
    plate = CYLINDER(s, R=D_FL/2.0, H=C_FL, O=${d > 0 ? d * 0.42 : 0.0})
    ${
      lHub > cFl
        ? tapered
          ? `hub = CONE(s, R1=D*0.62, R2=D*0.5, H=L-C_FL, E=D*0.42).translate((0.0, 0.0, C_FL))\n    plate.uniteWith(hub)\n    hub.erase()`
          : `hub = CYLINDER(s, R=D*0.58, H=L-C_FL, O=D*0.42).translate((0.0, 0.0, C_FL))\n    plate.uniteWith(hub)\n    hub.erase()`
        : ''
    }
`
    );
  }

  // --- D. Elbows & Bends (10 scripts) ---
  const elbowSpecs = [
    ['cpel_90_lr_dn100', 114.3, 152.4, 90, 0],
    ['cpel_90_sr_dn100', 114.3, 101.6, 90, 0],
    ['cpel_45_lr_dn150', 168.3, 228.6, 45, 0],
    ['cpel_90_lr_dn200', 219.1, 304.8, 90, 0],
    ['cpel_180_ret_dn100', 114.3, 152.4, 180, 0],
    ['cpel_red_90_dn150x100', 168.3, 228.6, 90, 114.3],
    ['cpel_red_90_dn200x150', 219.1, 304.8, 90, 168.3],
    ['cpel_miter_3seg_dn300', 323.9, 457.2, 90, -3],
    ['cpel_miter_5seg_dn400', 406.4, 609.6, 90, -5],
    ['cpel_bend_60_3d_dn100', 114.3, 300.0, 60, 0],
  ];
  for (const [name, d, r, a, d2OrSeg] of elbowSpecs) {
    const primCall =
      d2OrSeg > 0
        ? `ARC3D2(s, D=${d}, D2=${d2OrSeg}, R=${r}, A=${a})`
        : d2OrSeg < 0
        ? `ARC3DS(s, D=${d}, R=${r}, A=${a}, S=${-d2OrSeg})`
        : `ARC3D(s, D=${d}, R=${r}, A=${a})`;
    add(
      name,
      'ELBOW',
      `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def ${name.toUpperCase()}(s, **kw):
    e = ${primCall}
`
    );
  }

  // --- E. Reducers & Transitions (8 scripts) ---
  const redSpecs = [
    ['cprc_conc_150x100', 168.3, 114.3, 139.7, 0.0],
    ['cprc_conc_200x150', 219.1, 168.3, 152.4, 0.0],
    ['cprc_conc_300x200', 323.9, 219.1, 203.2, 0.0],
    ['cpre_ecc_150x100', 168.3, 114.3, 139.7, 27.0],
    ['cpre_ecc_200x150', 219.1, 168.3, 152.4, 25.4],
    ['cpre_ecc_300x200', 323.9, 219.1, 203.2, 52.4],
    ['cprc_roundrect_200', 200.0, 120.0, 160.0, -1],
    ['cprc_pyramid_300', 300.0, 180.0, 200.0, -2],
  ];
  for (const [name, d1, d2, l, mode] of redSpecs) {
    const bodyCode =
      mode === -1
        ? `b = PYRAMID(s, L=${d1}, W=${d1 * 0.75}, H=${l}, L2=${d2}, W2=${d2})`
        : mode === -2
        ? `b = PYRAMID(s, L=${d1}, W=${d1 * 0.8}, H=${l}, L2=${d2}, W2=${d2 * 0.8})`
        : `b = CONE(s, R1=${d1 / 2.0}, R2=${d2 / 2.0}, H=${l}, E=${mode})`;
    add(
      name,
      'REDUCER',
      `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def ${name.toUpperCase()}(s, **kw):
    ${bodyCode}
`
    );
  }

  // --- F. Tees, Crosses & Olets (10 scripts) ---
  const teeSpecs = [
    ['cpte_eq_dn100', 114.3, 114.3, 209.6, 104.8, false],
    ['cpte_eq_dn200', 219.1, 219.1, 355.6, 177.8, false],
    ['cpte_red_200x100', 219.1, 114.3, 355.6, 155.6, false],
    ['cpte_red_300x150', 323.9, 168.3, 508.0, 219.1, false],
    ['cpcr_eq_dn100', 114.3, 114.3, 209.6, 209.6, true],
    ['cpcr_red_200x100', 219.1, 114.3, 355.6, 311.2, true],
    ['cpwo_weldolet_200x50', 219.1, 60.3, 100.0, 85.0, false],
    ['cpso_sockolet_150x40', 168.3, 48.3, 90.0, 72.0, false],
    ['cpth_thredolet_100x25', 114.3, 33.4, 70.0, 58.0, false],
    ['cpte_flanged_dn150', 168.3, 168.3, 406.4, 203.2, false],
  ];
  for (const [name, d1, d2, l, b, isCross] of teeSpecs) {
    add(
      name,
      'TEE_CROSS',
      `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def ${name.toUpperCase()}(s, **kw):
    run = CYLINDER(s, R=${d1 / 2.0}, H=${l}, O=0.0).rotateY(90.0).translate((-${l / 2.0}, 0.0, 0.0))
    br = CYLINDER(s, R=${d2 / 2.0}, H=${b}, O=0.0)${isCross ? `.translate((0.0, 0.0, -${b / 2.0}))` : ''}
    run.uniteWith(br)
    br.erase()
`
    );
  }

  // --- G. Valves & Actuators (12 scripts) ---
  const valveSpecs = [
    ['cpvg_gate_dn100', 114.3, 228.6, 280.0],
    ['cpvg_gate_dn200', 219.1, 292.1, 420.0],
    ['cpvl_globe_dn100', 114.3, 292.1, 260.0],
    ['cpvb_ball_dn150', 168.3, 266.7, 220.0],
    ['cpvb_ball_dn250', 273.0, 457.2, 340.0],
    ['cpvf_butterfly_dn150', 168.3, 56.0, 240.0],
    ['cpvf_butterfly_dn300', 323.9, 78.0, 380.0],
    ['cpvc_check_swing_dn150', 168.3, 355.6, 210.0],
    ['cpvc_check_wafer_dn100', 114.3, 64.0, 140.0],
    ['cpvp_plug_dn100', 114.3, 228.6, 230.0],
    ['cpvd_diaphragm_dn80', 88.9, 254.0, 190.0],
    ['cpvs_safety_relief_dn100', 114.3, 240.0, 320.0],
  ];
  for (const [name, d, l, h] of valveSpecs) {
    add(
      name,
      'VALVE',
      `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def ${name.toUpperCase()}(s, D=${d}, L=${l}, H=${h}, **kw):
    c1 = CONE(s, R1=D*0.55, R2=D*0.35, H=L/2.0).rotateY(90.0).translate((-L/2.0, 0.0, 0.0))
    c2 = CONE(s, R1=D*0.35, R2=D*0.55, H=L/2.0).rotateY(90.0)
    stem = CYLINDER(s, R=D*0.12, H=H*0.65, O=0.0)
    wheel = TORUS(s, R1=D*0.45, R2=D*0.06).translate((0.0, 0.0, H*0.65))
    c1.uniteWith(c2)
    c1.uniteWith(stem)
    c1.uniteWith(wheel)
    c2.erase(); stem.erase(); wheel.erase()
`
    );
  }

  // --- H. Pipe Supports, Hangers & Clamps (10 scripts) ---
  const supportSpecs = [
    ['cpsp_shoe_dn150', 168.3, 300.0, 100.0],
    ['cpsp_shoe_dn300', 323.9, 400.0, 150.0],
    ['cpsp_trunnion_dn200', 219.1, 250.0, 200.0],
    ['cpsp_ubolt_dn100', 114.3, 140.0, 12.0],
    ['cpsp_clamp_dn150', 168.3, 220.0, 16.0],
    ['cpsp_guide_dn200', 219.1, 280.0, 120.0],
    ['cpsp_anchor_dn250', 273.0, 320.0, 140.0],
    ['cpsp_spring_hanger_dn150', 168.3, 120.0, 350.0],
    ['cpsp_saddle_dn400', 406.4, 350.0, 180.0],
    ['cpsp_dummy_leg_dn200', 219.1, 500.0, 114.3],
  ];
  for (const [name, d, l, h] of supportSpecs) {
    add(
      name,
      'SUPPORT',
      `
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
def ${name.toUpperCase()}(s, D=${d}, L=${l}, H=${h}, **kw):
    base = BOX(s, L=L, W=D*0.9, H=16.0).translate((0.0, 0.0, -D/2.0 - H))
    web = BOX(s, L=L*0.8, W=14.0, H=H).translate((0.0, 0.0, -D/2.0 - H/2.0))
    cradle = CYLINDER(s, R=D/2.0 + 10.0, H=L*0.5, O=D/2.0).rotateY(90.0).translate((-L*0.25, 0.0, 0.0))
    base.uniteWith(web)
    base.uniteWith(cradle)
    web.erase(); cradle.erase()
`
    );
  }

  // --- I. Structural Shapes, Vessels, Caps & Fasteners (13 scripts) ---
  add(
    'cpst_l_angle_100',
    'STRUCTURAL',
    `from varmain.primitiv import *\ndef CPST_L_ANGLE_100(s, **kw):\n    CSTE_L(s, L=100.0, W=100.0, H=600.0, S=10.0)`
  );
  add(
    'cpst_u_channel_150',
    'STRUCTURAL',
    `from varmain.primitiv import *\ndef CPST_U_CHANNEL_150(s, **kw):\n    CSTE_U(s, L=150.0, W=75.0, H=800.0, S=10.0)`
  );
  add(
    'cpst_ibeam_200',
    'STRUCTURAL',
    `from varmain.primitiv import *\ndef CPST_IBEAM_200(s, **kw):\n    tf = BOX(s, L=1000.0, W=150.0, H=12.0).translate((0.0, 0.0, 94.0))\n    bf = BOX(s, L=1000.0, W=150.0, H=12.0).translate((0.0, 0.0, -94.0))\n    wb = BOX(s, L=1000.0, W=10.0, H=176.0)\n    tf.uniteWith(bf); tf.uniteWith(wb); bf.erase(); wb.erase()`
  );
  add(
    'cpst_cornerbox_pad',
    'STRUCTURAL',
    `from varmain.primitiv import *\ndef CPST_CORNERBOX_PAD(s, **kw):\n    CORNERBOX(s, L=200.0, W=150.0, H=25.0)`
  );
  add(
    'cpca_cap_ellip_dn200',
    'CAP_VESSEL',
    `from varmain.primitiv import *\ndef CPCA_CAP_ELLIP_DN200(s, **kw):\n    ELLIPSOIDHEAD(s, R=109.55, H=54.8)`
  );
  add(
    'cpca_cap_hemi_dn300',
    'CAP_VESSEL',
    `from varmain.primitiv import *\ndef CPCA_CAP_HEMI_DN300(s, **kw):\n    HALFSPHERE(s, R=161.95)`
  );
  add(
    'cpvs_horiz_drum',
    'CAP_VESSEL',
    `from varmain.primitiv import *\ndef CPVS_HORIZ_DRUM(s, **kw):\n    sh = CYLINDER(s, R=400.0, H=1600.0, O=0.0).rotateY(90.0).translate((-800.0, 0.0, 0.0))\n    h1 = ELLIPSOIDHEAD(s, R=400.0, H=200.0).rotateY(90.0).translate((800.0, 0.0, 0.0))\n    h2 = ELLIPSOIDHEAD(s, R=400.0, H=200.0).rotateY(-90.0).translate((-800.0, 0.0, 0.0))\n    sh.uniteWith(h1); sh.uniteWith(h2); h1.erase(); h2.erase()`
  );
  add(
    'cpvs_sphere_tank',
    'CAP_VESSEL',
    `from varmain.primitiv import *\ndef CPVS_SPHERE_TANK(s, **kw):\n    sp = SPHERE(s, R=500.0)\n    noz = CYLINDER(s, R=80.0, H=200.0, O=0.0).translate((0.0, 0.0, 450.0))\n    sp.uniteWith(noz); noz.erase()`
  );
  add(
    'cpfn_hex_bolt_m20',
    'FASTENER',
    `from varmain.primitiv import *\ndef CPFN_HEX_BOLT_M20(s, **kw):\n    hd = NUT_BOLT_HEAD_6_001(s, R=17.3, H=13.0)\n    sh = CYLINDER(s, R=10.0, H=80.0, O=0.0).translate((0.0, 0.0, 13.0))\n    hd.uniteWith(sh); sh.erase()`
  );
  add(
    'cpfn_hex_nut_m24',
    'FASTENER',
    `from varmain.primitiv import *\ndef CPFN_HEX_NUT_M24(s, **kw):\n    n = NUT_BOLT_HEAD_6_001(s, R=20.8, H=19.0)\n    hole = CYLINDER(s, R=12.0, H=25.0, O=0.0).translate((0.0, 0.0, -3.0))\n    n.subtractFrom(hole); hole.erase()`
  );
  add(
    'cpstr_y_strainer_dn150',
    'SPECIALTY',
    `from varmain.primitiv import *\ndef CPSTR_Y_STRAINER_DN150(s, **kw):\n    run = CYLINDER(s, R=84.15, H=380.0, O=0.0).rotateY(90.0).translate((-190.0, 0.0, 0.0))\n    leg = CYLINDER(s, R=70.0, H=240.0, O=0.0).rotateY(135.0)\n    run.uniteWith(leg); leg.erase()`
  );
  add(
    'cpex_expansion_joint_dn200',
    'SPECIALTY',
    `from varmain.primitiv import *\ndef CPEX_EXPANSION_JOINT_DN200(s, **kw):\n    c = CYLINDER(s, R=109.55, H=300.0, O=0.0).rotateY(90.0).translate((-150.0, 0.0, 0.0))\n    for x in (-60.0, -20.0, 20.0, 60.0):\n        b = TORUS(s, R1=115.0, R2=14.0).rotateY(90.0).translate((x, 0.0, 0.0))\n        c.uniteWith(b); b.erase()`
  );
  add(
    'cpin_sight_glass_dn100',
    'SPECIALTY',
    `from varmain.primitiv import *\ndef CPIN_SIGHT_GLASS_DN100(s, **kw):\n    b = BOX(s, L=220.0, W=140.0, H=140.0)\n    f1 = CYLINDER(s, R=114.3, H=22.0, O=0.0).rotateY(90.0).translate((-110.0, 0.0, 0.0))\n    f2 = CYLINDER(s, R=114.3, H=22.0, O=0.0).rotateY(90.0).translate((88.0, 0.0, 0.0))\n    win = CYLINDER(s, R=40.0, H=160.0, O=0.0).rotateX(90.0).translate((0.0, 80.0, 0.0))\n    b.uniteWith(f1); b.uniteWith(f2); b.subtractFrom(win)\n    f1.erase(); f2.erase(); win.erase()`
  );

  return cases;
}

async function runBenchmark() {
  const catalog = buildBenchmarkCatalog();
  console.log(`\n=== [2/3] Running ${catalog.length}-Script Plant 3D Web Manifold Benchmark ===`);
  assert.ok(catalog.length >= 80, `Benchmark must include >=80 scripts, got ${catalog.length}`);

  const results = [];
  let passed = 0;
  let totalMs = 0;

  for (const item of catalog) {
    const t0 = performance.now();
    const res = await runPlant3dScript(item.code, {}, kernel);
    assert.ok(res.shape && !res.shape.IsNull(), `Benchmark script ${item.name} returned null shape`);
    const st = getShapeStats(res.shape);
    const mesh = meshShape(res.shape);
    const dt = +(performance.now() - t0).toFixed(2);
    totalMs += dt;

    assert.ok(st.volume > 0, `${item.name} volume <= 0`);
    assert.ok(mesh.triangleCount > 0, `${item.name} triangleCount <= 0`);

    const liveBefore = res.session.scope.trackedCount;
    const freed = res.session.dispose();
    const liveAfter = res.session.scope.trackedCount;
    assert.equal(freed, liveBefore, `${item.name} freed mismatch (${freed} vs ${liveBefore})`);
    assert.equal(liveAfter, 0, `${item.name} leaked WASM handles (${liveAfter} remaining)`);

    results.push({
      name: item.name,
      category: item.category,
      volume: st.volume,
      bbox_dims: st.bbox_dims,
      triangleCount: mesh.triangleCount,
      genus: st.genus,
      executionTimeMs: dt,
      peakHandles: liveBefore,
    });
    passed++;
  }

  const outPath = path.join(__dirname, 'web_manifold_benchmark.json');
  const report = {
    generated_at: new Date().toISOString(),
    kernel: getActiveKernel(),
    manifold_wasm_version: '4.0.0',
    total_scripts: catalog.length,
    passed_scripts: passed,
    failed_scripts: catalog.length - passed,
    total_time_ms: +totalMs.toFixed(2),
    avg_time_ms: +(totalMs / catalog.length).toFixed(2),
    results,
  };
  fs.writeFileSync(outPath, JSON.stringify(report, null, 2) + '\n', 'utf8');
  console.log(
    `Benchmark PASS: ${passed}/${catalog.length} scripts | total=${report.total_time_ms} ms | avg=${report.avg_time_ms} ms/script | output=${outPath}`
  );
  return report;
}

// ============================================================================
// MAIN
// ============================================================================
async function main() {
  await runUnitTests();
  const report = await runBenchmark();
  console.log('\n=== [3/3] ALL WEB MANIFOLD TESTS & BENCHMARK PASSED ===');
  console.log(
    JSON.stringify({
      kernel: report.kernel,
      passed: report.passed_scripts,
      total: report.total_scripts,
      avg_time_ms: report.avg_time_ms,
    })
  );
}

main().catch((err) => {
  console.error('TEST FAILED:', err);
  process.exit(1);
});

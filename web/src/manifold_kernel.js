// -*- coding: utf-8 -*-
/**
 * AutoCAD Plant 3D 轻量化 Manifold-3D WASM 几何造型内核 (Web / Worker / Node 通用)
 * 对齐桌面端 plant3d_manifold/core/body.py 与 manifold_backend.py 语义：
 * - 双端口坐标分离 (_local_points 图元局部 vs _comp_points 构件 ECS) + 累计 4x4 矩阵
 * - 等弧长重采样 + 环相位对齐放样 (loftCrossSections / 偏心锥 / 变径弯头 / 方圆节)
 * - 零壁厚全径同轴钻孔保护 (Round-8 拓扑亏格 + 多连通分量不变量，保留 cpvk 兼顾 cpv3032000 空腔开窗)
 * - SessionScope 统一托管 WASM 句柄生命周期，脚本结束后集中释放，零堆泄漏
 */

import { normalizePlantColor } from './color.js';

let wasmModule = null;
let wasmPromise = null;

function resolveManifoldAssetUrl(file) {
  const url = new URL(`../public/libs/manifold/${file}`, import.meta.url);
  if (typeof process !== 'undefined' && process.versions?.node && url.protocol === 'file:') {
    const p = decodeURIComponent(url.pathname);
    return process.platform === 'win32' ? p.replace(/^\/([A-Za-z]:)/, '$1') : p;
  }
  return url.href;
}

/**
 * 异步初始化 Manifold-3D WASM 内核
 */
export async function initManifold(onProgress) {
  if (wasmModule) return wasmModule;
  if (!wasmPromise) {
    wasmPromise = (async () => {
      if (onProgress) onProgress('正在加载 Manifold-3D 轻量化几何内核 (WASM ~0.6MB)...');
      let modFactory;
      try {
        const mod = await import('../public/libs/manifold/manifold.js');
        modFactory = mod.default || mod;
      } catch (_err) {
        // Node 测试环境下若离线目录缺失则回退至已安装的 npm 包
        const mod = await import('manifold-3d');
        modFactory = mod.default || mod;
      }
      const instance = await modFactory({
        locateFile: (file, prefix = '') => {
          if (file.endsWith('.wasm')) {
            return resolveManifoldAssetUrl(file);
          }
          return `${prefix}${file}`;
        }
      });
      instance.setup();
      wasmModule = instance;
      return wasmModule;
    })();
  }
  return wasmPromise;
}

export function getManifoldWasm() {
  if (!wasmModule) throw new Error('Manifold-3D 内核尚未初始化完成，请先调用 initManifold()');
  return wasmModule;
}

// ============================================================================
// SessionScope：集中托管 WASM 对象生命周期，消除堆内存泄漏
// ============================================================================

export class SessionScope {
  constructor() {
    this._handles = new Set();
    this._disposed = false;
  }

  track(handle) {
    if (handle && typeof handle.delete === 'function') {
      this._handles.add(handle);
    }
    return handle;
  }

  untrack(handle) {
    if (handle) this._handles.delete(handle);
  }

  get trackedCount() {
    return this._handles.size;
  }

  dispose() {
    if (this._disposed) return 0;
    this._disposed = true;
    const arr = Array.from(this._handles);
    this._handles.clear();
    let freed = 0;
    for (let i = arr.length - 1; i >= 0; i--) {
      const h = arr[i];
      try {
        if (h && typeof h.delete === 'function') {
          h.delete();
          freed++;
        }
      } catch (_) {
        // 已释放句柄忽略
      }
    }
    return freed;
  }
}

// ============================================================================
// ManifoldShape：轻量包装，兼容 IsNull() / volume() / boundingBox() / genus()
// ============================================================================

export class ManifoldShape {
  constructor(manifoldObj, scope = null) {
    this.manifold = manifoldObj || null;
    this._scope = scope;
    if (this.manifold && scope) {
      scope.track(this.manifold);
    }
  }

  IsNull() {
    if (!this.manifold) return true;
    try {
      return this.manifold.isEmpty();
    } catch (_) {
      return true;
    }
  }

  numTri() {
    return this.IsNull() ? 0 : this.manifold.numTri();
  }

  volume() {
    return this.IsNull() ? 0.0 : Number(this.manifold.volume());
  }

  genus() {
    return this.IsNull() ? 0 : Number(this.manifold.genus());
  }

  boundingBox() {
    if (this.IsNull()) {
      return { min: [0, 0, 0], max: [0, 0, 0] };
    }
    const bb = this.manifold.boundingBox();
    return {
      min: [Number(bb.min[0]), Number(bb.min[1]), Number(bb.min[2])],
      max: [Number(bb.max[0]), Number(bb.max[1]), Number(bb.max[2])]
    };
  }

  decompose() {
    if (this.IsNull()) return [];
    const parts = this.manifold.decompose();
    return parts.map(p => new ManifoldShape(p, this._scope));
  }

  rayCast(origin, direction) {
    if (this.IsNull()) return [];
    return this.manifold.rayCast(origin, direction);
  }

  getMesh() {
    if (this.IsNull()) return null;
    return this.manifold.getMesh();
  }
}

// ============================================================================
// 4x4 刚体/仿射变换矩阵工具（行主序存储，传给 manifold-3d 时转列主序）
// ============================================================================

function mat4Identity() {
  return [
    1, 0, 0, 0,
    0, 1, 0, 0,
    0, 0, 1, 0,
    0, 0, 0, 1
  ];
}

function mat4Mul(a, b) {
  const out = new Array(16).fill(0);
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 4; c++) {
      out[r * 4 + c] =
        a[r * 4 + 0] * b[0 * 4 + c] +
        a[r * 4 + 1] * b[1 * 4 + c] +
        a[r * 4 + 2] * b[2 * 4 + c] +
        a[r * 4 + 3] * b[3 * 4 + c];
    }
  }
  return out;
}

function mat4Translate(dx, dy, dz) {
  return [
    1, 0, 0, dx,
    0, 1, 0, dy,
    0, 0, 1, dz,
    0, 0, 0, 1
  ];
}

function mat4RotateX(rad) {
  const c = Math.cos(rad), s = Math.sin(rad);
  return [
    1, 0, 0, 0,
    0, c, -s, 0,
    0, s, c, 0,
    0, 0, 0, 1
  ];
}

function mat4RotateY(rad) {
  const c = Math.cos(rad), s = Math.sin(rad);
  return [
    c, 0, s, 0,
    0, 1, 0, 0,
    -s, 0, c, 0,
    0, 0, 0, 1
  ];
}

function mat4RotateZ(rad) {
  const c = Math.cos(rad), s = Math.sin(rad);
  return [
    c, -s, 0, 0,
    s, c, 0, 0,
    0, 0, 1, 0,
    0, 0, 0, 1
  ];
}

function mat4Scale(sx, sy, sz) {
  return [
    sx, 0, 0, 0,
    0, sy, 0, 0,
    0, 0, sz, 0,
    0, 0, 0, 1
  ];
}

function mat4ToColMajor(m) {
  return [
    m[0], m[4], m[8], m[12],
    m[1], m[5], m[9], m[13],
    m[2], m[6], m[10], m[14],
    m[3], m[7], m[11], m[15]
  ];
}

function mat4TransformPoint(m, pt) {
  const x = Number(pt[0] || 0), y = Number(pt[1] || 0), z = Number(pt[2] || 0);
  return [
    m[0] * x + m[1] * y + m[2] * z + m[3],
    m[4] * x + m[5] * y + m[6] * z + m[7],
    m[8] * x + m[9] * y + m[10] * z + m[11]
  ];
}

function mat4TransformDir(m, dir) {
  const x = Number(dir[0] || 0), y = Number(dir[1] || 0), z = Number(dir[2] || 0);
  let ox = m[0] * x + m[1] * y + m[2] * z;
  let oy = m[4] * x + m[5] * y + m[6] * z;
  let oz = m[8] * x + m[9] * y + m[10] * z;
  const n = Math.hypot(ox, oy, oz);
  if (n > 1e-12) {
    ox /= n; oy /= n; oz /= n;
  }
  return [ox, oy, oz];
}

// ============================================================================
// 曲线细分与多截面放样算法（严格对齐桌面 manifold_backend.py）
// ============================================================================

function circleSegments(radius, minSeg = 64, maxSeg = 256) {
  const r = Math.max(0.1, Number(radius) || 1.0);
  const est = Math.ceil(Math.PI / Math.acos(Math.max(-1, Math.min(1, 1 - 0.12 / Math.max(r, 1.0)))));
  // 大半径回转面（法兰/弯头/容器）强制更高下限，消除肉眼可见的多边形刻面；与桌面 adaptive_segments 对齐（min 64 / ceil）。
  const floor = r > 100.0 ? Math.max(minSeg, 96) : minSeg;
  const seg = Math.max(floor, Math.min(Math.max(maxSeg, floor), est));
  return Math.max(16, Math.ceil(seg / 4) * 4);
}

/**
 * 闭合 3D 截面环按等弧长重采样为 n 个顶点
 */
export function resampleRingByArcLength(pts, n) {
  const m = pts.length;
  if (m === 0 || n < 3) return pts;
  const cum = new Array(m + 1).fill(0);
  for (let i = 0; i < m; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % m];
    cum[i + 1] = cum[i] + Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
  }
  const total = cum[m];
  if (total <= 1e-12) return Array.from({ length: n }, () => [...pts[0]]);
  const out = [];
  let segIdx = 0;
  for (let k = 0; k < n; k++) {
    const target = (k / n) * total;
    while (segIdx < m - 1 && cum[segIdx + 1] < target) segIdx++;
    const segLen = cum[segIdx + 1] - cum[segIdx];
    const t = segLen > 1e-12 ? (target - cum[segIdx]) / segLen : 0;
    const a = pts[segIdx];
    const b = pts[(segIdx + 1) % m];
    out.push([
      a[0] + t * (b[0] - a[0]),
      a[1] + t * (b[1] - a[1]),
      a[2] + t * (b[2] - a[2])
    ]);
  }
  return out;
}

/**
 * 环相位对齐：对相邻截面环做循环移位与方向检查，最小化对应点距离平方和，防止放样扭曲
 */
export function alignRingPhase(prevRing, currRing) {
  const n = prevRing.length;
  if (currRing.length !== n || n === 0) return currRing;

  const evalCost = (ring, shift) => {
    let cost = 0;
    for (let i = 0; i < n; i++) {
      const p = prevRing[i];
      const q = ring[(i + shift) % n];
      const dx = p[0] - q[0], dy = p[1] - q[1], dz = p[2] - q[2];
      cost += dx * dx + dy * dy + dz * dz;
    }
    return cost;
  };

  let bestCost = Infinity;
  let bestRing = currRing;
  let bestShift = 0;

  const revRing = [currRing[0], ...currRing.slice(1).reverse()];
  for (const cand of [currRing, revRing]) {
    for (let s = 0; s < n; s++) {
      const c = evalCost(cand, s);
      if (c < bestCost) {
        bestCost = c;
        bestRing = cand;
        bestShift = s;
      }
    }
  }
  if (bestShift === 0) return bestRing;
  return [...bestRing.slice(bestShift), ...bestRing.slice(0, bestShift)];
}

/**
 * 将一组 3D 闭合截面环放样并封盖为闭合水密 Manifold 实体
 */
export function loftRings(rawRings, scope = null) {
  const { Manifold, Mesh } = getManifoldWasm();
  if (!rawRings || rawRings.length < 2) {
    return new ManifoldShape(new Manifold(), scope);
  }
  const n = Math.max(...rawRings.map(r => r.length), 8);
  const rings = [];
  for (let i = 0; i < rawRings.length; i++) {
    let r = rawRings[i].length === n ? rawRings[i] : resampleRingByArcLength(rawRings[i], n);
    if (i > 0) r = alignRingPhase(rings[i - 1], r);
    rings.push(r);
  }

  const numRings = rings.length;
  const verts = [];
  for (let i = 0; i < numRings; i++) {
    for (let j = 0; j < n; j++) {
      verts.push(rings[i][j][0], rings[i][j][1], rings[i][j][2]);
    }
  }

  // 底面中心与顶面中心（用于扇形封盖）
  const centroid = ring => {
    let cx = 0, cy = 0, cz = 0;
    for (const p of ring) { cx += p[0]; cy += p[1]; cz += p[2]; }
    return [cx / ring.length, cy / ring.length, cz / ring.length];
  };
  const cBot = centroid(rings[0]);
  const cTop = centroid(rings[numRings - 1]);
  const botCenterIdx = numRings * n;
  const topCenterIdx = botCenterIdx + 1;
  verts.push(cBot[0], cBot[1], cBot[2], cTop[0], cTop[1], cTop[2]);

  const tris = [];
  // 侧面条带
  for (let i = 0; i < numRings - 1; i++) {
    const base0 = i * n;
    const base1 = (i + 1) * n;
    for (let j = 0; j < n; j++) {
      const jn = (j + 1) % n;
      const a = base0 + j;
      const b = base0 + jn;
      const c = base1 + jn;
      const d = base1 + j;
      tris.push(a, b, c, a, c, d);
    }
  }
  // 底面封盖 (朝外)
  for (let j = 0; j < n; j++) {
    const jn = (j + 1) % n;
    tris.push(botCenterIdx, jn, j);
  }
  // 顶面封盖 (朝外)
  const topBase = (numRings - 1) * n;
  for (let j = 0; j < n; j++) {
    const jn = (j + 1) % n;
    tris.push(topCenterIdx, topBase + j, topBase + jn);
  }

  // 计算有向体积确保法线朝外
  let signedVol6 = 0;
  for (let i = 0; i < tris.length; i += 3) {
    const ia = tris[i] * 3, ib = tris[i + 1] * 3, ic = tris[i + 2] * 3;
    const ax = verts[ia], ay = verts[ia + 1], az = verts[ia + 2];
    const bx = verts[ib], by = verts[ib + 1], bz = verts[ib + 2];
    const cx = verts[ic], cy = verts[ic + 1], cz = verts[ic + 2];
    signedVol6 += ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx);
  }
  if (signedVol6 < 0) {
    for (let i = 0; i < tris.length; i += 3) {
      const tmp = tris[i + 1];
      tris[i + 1] = tris[i + 2];
      tris[i + 2] = tmp;
    }
  }

  const mesh = new Mesh({
    numProp: 3,
    vertProperties: new Float32Array(verts),
    triVerts: new Uint32Array(tris)
  });
  mesh.merge();
  const mf = new Manifold(mesh);
  return new ManifoldShape(mf, scope);
}

// ============================================================================
// 布尔运算 + Round-8 拓扑亏格守卫（零壁厚全径同轴钻孔保护）
// ============================================================================

/**
 * 检测退化的零壁厚全径同轴内孔布尔减法（对齐桌面端 Round-8 校验通过的 6 项不变量）：
 * 仅在同时满足以下 6 条时返回 true（保护 cpvk000000_n_n_n_n_，绝不误伤 cpv3032000 / cpns / cpnl）：
 *  1. a / b / res 均非空；
 *  2. 拓扑亏格未增加（res.genus() <= a.genus()，排除一切真实通孔/相贯孔窗）；
 *  3. b 完全落入 a 包围盒内且 removed/b_vol >= 0.99、removed/a_vol >= 0.45；
 *  4. 恰好只有一个共面外边界向内坍缩 >= max(20mm, 15% span)；
 *  5. 另一个正交轴两端均与 a 齐平且减法后两端仍保持齐平；
 *  6. 第三轴两端均严格内缩于 a 内部（< 90% span）；
 *  7. 按连通分量检查：分量数不增且各分量亏格之和不增。
 */
export function isDegenerateFullOdBoreCut(aMf, bMf, resMf) {
  if (!aMf || !bMf || !resMf || aMf.isEmpty() || bMf.isEmpty() || resMf.isEmpty()) {
    return false;
  }
  if (resMf.genus() > aMf.genus()) {
    return false;
  }
  const aVol = Number(aMf.volume());
  const bVol = Number(bMf.volume());
  const rVol = Number(resMf.volume());
  if (aVol <= 1e-6 || bVol <= 1e-6) return false;
  const removed = aVol - rVol;
  if (removed / bVol < 0.99 || removed / aVol < 0.45) return false;

  const aBB = aMf.boundingBox();
  const bBB = bMf.boundingBox();
  const rBB = resMf.boundingBox();
  const aMin = aBB.min, aMax = aBB.max;
  const bMin = bBB.min, bMax = bBB.max;
  const rMin = rBB.min, rMax = rBB.max;

  // 退化镗孔刀具是梳形/回转体组合钻（fill≈0.79），整块长方体刀具（fill≈1.0）
  // 是刻意开窗/开槽，不得被守卫吞掉——与桌面 b_fill<=0.95 判据对齐。
  const bSpanVol = (bMax[0] - bMin[0]) * (bMax[1] - bMin[1]) * (bMax[2] - bMin[2]);
  if (bSpanVol <= 1e-9 || bVol / bSpanVol > 0.95) return false;
  const aSpans = [aMax[0] - aMin[0], aMax[1] - aMin[1], aMax[2] - aMin[2]];
  const bSpans = [bMax[0] - bMin[0], bMax[1] - bMin[1], bMax[2] - bMin[2]];
  const maxSpan = Math.max(aSpans[0], aSpans[1], aSpans[2]);
  if (maxSpan <= 1e-6) return false;
  const tol = Math.max(1e-3, 1e-4 * maxSpan);
  // 包含判据用独立宽松容差（与桌面 contain_tol 对齐）：加密网格后镗孔工具圆弧外缘
  // 会微超主体包围盒，窄 tol 会误判「不包含」漏拦退化镗孔；包含强度由上方
  // removed/bVol>=0.99 保证，这里只放宽 bbox 粗筛。
  const containTol = Math.max(0.5, 0.01 * maxSpan);

  // Condition 3: b_bb inside a_bb
  for (let i = 0; i < 3; i++) {
    if (bMin[i] < aMin[i] - containTol || bMax[i] > aMax[i] + containTol) return false;
  }

  // Condition 4: exactly one flush boundary face collapses（网格无关阈值，与桌面一致）
  const collapsedAxes = [];
  for (let i = 0; i < 3; i++) {
    const thresh = Math.max(1.0, 0.005 * aSpans[i]);
    if (Math.abs(bMin[i] - aMin[i]) <= tol && (rMin[i] - aMin[i]) >= thresh) {
      collapsedAxes.push(i);
    }
    if (Math.abs(bMax[i] - aMax[i]) <= tol && (aMax[i] - rMax[i]) >= thresh) {
      collapsedAxes.push(i);
    }
  }
  if (collapsedAxes.length !== 1) return false;
  const colAxis = collapsedAxes[0];

  // Condition 5 & 6: one preserved full-span axis + one strictly interior axis
  let hasPreservedFullSpan = false;
  let hasStrictInterior = false;
  for (let i = 0; i < 3; i++) {
    if (i === colAxis) continue;
    if (
      Math.abs(bMin[i] - aMin[i]) <= tol &&
      Math.abs(bMax[i] - aMax[i]) <= tol &&
      Math.abs(rMin[i] - aMin[i]) <= tol &&
      Math.abs(rMax[i] - aMax[i]) <= tol
    ) {
      hasPreservedFullSpan = true;
    } else if (
      aSpans[i] > tol &&
      bMin[i] > aMin[i] + tol &&
      bMax[i] < aMax[i] - tol &&
      bSpans[i] < 0.90 * aSpans[i]
    ) {
      hasStrictInterior = true;
    }
  }
  if (!(hasPreservedFullSpan && hasStrictInterior)) return false;

  // Condition 7: per-component topological check (handles disconnected flanges)
  // 与桌面 healthy_parts 判据对齐：按「健康实心片数」而非「全部片健康」放行合法
  // 切分（单颗数值碎屑不得否决），eps 用相对比例避免误伤微小构件。
  const aParts = aMf.decompose();
  const rParts = resMf.decompose();
  let blocked = true;
  try {
    const rVols = rParts.map((p) => Number(p.volume()));
    const degenerateEps = Math.max(1e-3, 1e-6 * aVol);
    const healthyParts = rVols.filter((v) => v > degenerateEps).length;
    if (healthyParts > aParts.length) {
      blocked = false;
    } else {
      const aGenusSum = aParts.reduce((acc, p) => acc + Number(p.genus()), 0);
      const rGenusSum = rParts.reduce((acc, p) => acc + Number(p.genus()), 0);
      if (rGenusSum > aGenusSum) blocked = false;
    }
  } finally {
    for (const p of aParts) p.delete();
    for (const p of rParts) p.delete();
  }
  return blocked;
}

export function fuseShapes(s1, s2, scope = null) {
  if (!s1 || s1.IsNull()) return s2;
  if (!s2 || s2.IsNull()) return s1;
  const sc = scope || s1._scope || s2._scope || null;
  return new ManifoldShape(s1.manifold.add(s2.manifold), sc);
}

export function fuseManyShapes(shapes, scope = null) {
  const { Manifold } = getManifoldWasm();
  const valid = (shapes || []).filter(sh => sh && !sh.IsNull());
  if (valid.length === 0) return new ManifoldShape(new Manifold(), scope);
  if (valid.length === 1) return valid[0];
  const sc = scope || valid[0]._scope || null;
  const res = Manifold.union(valid.map(sh => sh.manifold));
  return new ManifoldShape(res, sc);
}

export function cutShapes(s1, s2, scope = null) {
  if (!s1 || s1.IsNull()) return s1;
  if (!s2 || s2.IsNull()) return s1;
  const sc = scope || s1._scope || s2._scope || null;
  const resMf = s1.manifold.subtract(s2.manifold);
  if (isDegenerateFullOdBoreCut(s1.manifold, s2.manifold, resMf)) {
    resMf.delete();
    return s1;
  }
  return new ManifoldShape(resMf, sc);
}

export function commonShapes(s1, s2, scope = null) {
  if (!s1 || s1.IsNull() || !s2 || s2.IsNull()) {
    const { Manifold } = getManifoldWasm();
    return new ManifoldShape(new Manifold(), scope);
  }
  const sc = scope || s1._scope || s2._scope || null;
  return new ManifoldShape(s1.manifold.intersect(s2.manifold), sc);
}

/**
 * 清理退化占位种子（对角线 < 1mm）并合并连通分量
 */
export function finalizeShape(shape, scope = null) {
  if (!shape || shape.IsNull()) return shape;
  const { Manifold } = getManifoldWasm();
  const sc = scope || shape._scope || null;
  const rawParts = shape.manifold.decompose();
  if (rawParts.length <= 1) {
    for (const p of rawParts) p.delete();
    return shape;
  }
  const kept = [];
  const dropped = [];
  for (const p of rawParts) {
    if (p.isEmpty()) {
      dropped.push(p);
      continue;
    }
    const bb = p.boundingBox();
    const diag = Math.hypot(
      bb.max[0] - bb.min[0],
      bb.max[1] - bb.min[1],
      bb.max[2] - bb.min[2]
    );
    if (diag >= 1.0) kept.push(p);
    else dropped.push(p);
  }
  if (kept.length === 0) {
    for (const p of dropped) p.delete();
    return shape;
  }
  for (const p of dropped) p.delete();
  const merged = kept.length === 1 ? kept[0] : Manifold.union(kept);
  if (kept.length > 1) {
    for (const p of kept) p.delete();
  }
  return new ManifoldShape(merged, sc);
}

// ============================================================================
// Plant 3D 会话与实体封装（双端口语义 + 延迟批并集 + 统一释放）
// ============================================================================

function makePointVec(arr) {
  const v = [Number(arr[0] || 0), Number(arr[1] || 0), Number(arr[2] || 0)];
  v.x = () => v[0];
  v.y = () => v[1];
  v.z = () => v[2];
  return v;
}

export class ManifoldSession {
  constructor() {
    this.bodies = [];
    this.ports = [];
    this.dimensions = [];
    this.grips = this.dimensions;
    this.endpoints = null;
    this.scope = new SessionScope();
  }

  setPoint(pt, dir = [0, 0, 1]) {
    this.ports.push({
      point: [Number(pt[0]), Number(pt[1]), Number(pt[2])],
      direction: [Number(dir[0]), Number(dir[1]), Number(dir[2])]
    });
  }

  setLinearDimension(name, p1, p2, ext_dir = null, style = null) {
    this.dimensions.push({
      name: String(name),
      p1: [Number(p1[0]), Number(p1[1]), Number(p1[2])],
      p2: [Number(p2[0]), Number(p2[1]), Number(p2[2])],
      ext_dir: ext_dir ? [Number(ext_dir[0]), Number(ext_dir[1]), Number(ext_dir[2])] : null,
      style: style ? String(style) : 'linear'
    });
  }

  setEndpoints(pt1, pt2) {
    this.endpoints = {
      pt1: [Number(pt1[0]), Number(pt1[1]), Number(pt1[2])],
      pt2: [Number(pt2[0]), Number(pt2[1]), Number(pt2[2])]
    };
  }

  getActiveBodies() {
    return this.bodies.filter(b => !b.erased && b.shape && !b.shape.IsNull());
  }

  getMergedShape() {
    const active = this.getActiveBodies();
    if (active.length === 0) return null;
    const merged = active.length === 1
      ? active[0].shape
      : fuseManyShapes(active.map(b => b.shape), this.scope);
    return finalizeShape(merged, this.scope);
  }

  /**
   * 按颜色分组返回最终实体：同色实体布尔合并为一个形状，不同颜色保持独立，
   * 供 Web 渲染器按脚本 setColor 指定的颜色分别着色。
   * 返回 `[{ color: '#rrggbb'|null, shape }]`。
   */
  getColoredShapes() {
    const active = this.getActiveBodies();
    if (active.length === 0) return [];
    const groups = new Map();
    for (const b of active) {
      const color = b.color || null;
      const key = color || '__default__';
      if (!groups.has(key)) groups.set(key, { color, shapes: [] });
      groups.get(key).shapes.push(b.shape);
    }
    if (groups.size === 1) {
      const g = groups.values().next().value;
      return [{ color: g.color, shape: this.getMergedShape() }];
    }
    const out = [];
    for (const g of groups.values()) {
      const merged = g.shapes.length === 1
        ? g.shapes[0]
        : fuseManyShapes(g.shapes, this.scope);
      out.push({ color: g.color, shape: finalizeShape(merged, this.scope) });
    }
    return out;
  }

  dispose() {
    return this.scope ? this.scope.dispose() : 0;
  }
}

export class ManifoldBody {
  constructor(session, shape, params = {}) {
    this.session = session;
    this._shape = shape;
    this._pendingUnions = [];
    this._flushingUnions = false;
    this.params = { ...params };
    this.erased = false;
    // 脚本 setColor 显式指定的颜色（null 表示未指定，渲染时回退默认材质色）
    this.color = null;
    // 双端口分离（与桌面 core/body.py 严格一致）：
    // _local_points: 图元自身端口，保持局部坐标，不随几何变换修改；inECS=1 时经 _mat 变换
    // _comp_points:  构件 ECS 端口，随几何一起变换
    this._local_points = [];
    this._comp_points = [];
    this._mat = mat4Identity();
    if (session && session.bodies) {
      session.bodies.push(this);
    }
  }

  _scope() {
    return (this.session && this.session.scope) || (this._shape && this._shape._scope) || null;
  }

  get shape() {
    if (this._pendingUnions.length > 0 && !this._flushingUnions) {
      this._flushUnions();
    }
    return this._shape;
  }

  set shape(val) {
    this._pendingUnions = [];
    this._shape = val;
  }

  _flushUnions() {
    if (this._pendingUnions.length === 0) return;
    this._flushingUnions = true;
    try {
      const items = [];
      if (this._shape && !this._shape.IsNull()) items.push(this._shape);
      for (const sh of this._pendingUnions) {
        if (sh && !sh.IsNull()) items.push(sh);
      }
      this._pendingUnions = [];
      if (items.length > 0) {
        this._shape = fuseManyShapes(items, this._scope());
      }
    } finally {
      this._flushingUnions = false;
    }
  }

  _applyMat4(m4) {
    const cur = this.shape;
    if (cur && !cur.IsNull()) {
      const transformed = cur.manifold.transform(mat4ToColMajor(m4));
      this._shape = new ManifoldShape(transformed, this._scope());
    }
    this._mat = mat4Mul(m4, this._mat);
    if (this._comp_points.length > 0) {
      this._comp_points = this._comp_points.map(([pt, dir]) => [
        mat4TransformPoint(m4, pt),
        mat4TransformDir(m4, dir)
      ]);
    }
    return this;
  }

  _localPointsInEcs() {
    return this._local_points.map(([pt, dir]) => [
      mat4TransformPoint(this._mat, pt),
      mat4TransformDir(this._mat, dir)
    ]);
  }

  addPoint(pt, direction = [1, 0, 0]) {
    this._local_points.push([
      [Number(pt[0]), Number(pt[1]), Number(pt[2])],
      [Number(direction[0]), Number(direction[1]), Number(direction[2])]
    ]);
    return this;
  }

  setPoint(pt, direction = [1, 0, 0]) {
    return this.addPoint(pt, direction);
  }

  setSubComponentPoints(portsList) {
    this._local_points = [];
    this._comp_points = (portsList || []).map(p => [
      [Number(p.point[0]), Number(p.point[1]), Number(p.point[2])],
      [Number((p.dir || p.direction)[0]), Number((p.dir || p.direction)[1]), Number((p.dir || p.direction)[2])]
    ]);
    return this;
  }

  numberOfPoints() {
    if (this._local_points.length > 0) return this._local_points.length;
    if (this._comp_points.length > 0) return this._comp_points.length;
    if (this.session && this.session.ports) return this.session.ports.length;
    return 0;
  }

  pointAt(index = 0, inECS = 0) {
    const i = Number(index) || 0;
    const pts = this._local_points.length > 0
      ? (inECS ? this._localPointsInEcs() : this._local_points)
      : this._comp_points;
    if (i >= 0 && i < pts.length) {
      return makePointVec(pts[i][0]);
    }
    if (this.session && this.session.ports && i >= 0 && i < this.session.ports.length) {
      return makePointVec(this.session.ports[i].point);
    }
    return makePointVec([0, 0, 0]);
  }

  directionAt(index = 0, inECS = 0) {
    const i = Number(index) || 0;
    const pts = this._local_points.length > 0
      ? (inECS ? this._localPointsInEcs() : this._local_points)
      : this._comp_points;
    if (i >= 0 && i < pts.length) {
      return makePointVec(pts[i][1]);
    }
    if (this.session && this.session.ports && i >= 0 && i < this.session.ports.length) {
      return makePointVec(this.session.ports[i].direction);
    }
    return makePointVec([1, 0, 0]);
  }

  startPoint() {
    return this.pointAt(0, 0);
  }

  endPoint() {
    return this.numberOfPoints() > 1 ? this.pointAt(1, 0) : this.pointAt(0, 0);
  }

  transformationMatrix() {
    const m = this._mat;
    return [
      [m[0], m[1], m[2], m[3]],
      [m[4], m[5], m[6], m[7]],
      [m[8], m[9], m[10], m[11]],
      [0, 0, 0, 1]
    ];
  }

  rotateX(deg) {
    if (this.erased || (!this._shape && !this._profileRing) || Math.abs(deg) < 1e-6) return this;
    return this._applyMat4(mat4RotateX((Number(deg) * Math.PI) / 180.0));
  }

  rotateY(deg) {
    if (this.erased || (!this._shape && !this._profileRing) || Math.abs(deg) < 1e-6) return this;
    return this._applyMat4(mat4RotateY((Number(deg) * Math.PI) / 180.0));
  }

  rotateZ(deg) {
    if (this.erased || (!this._shape && !this._profileRing) || Math.abs(deg) < 1e-6) return this;
    return this._applyMat4(mat4RotateZ((Number(deg) * Math.PI) / 180.0));
  }

  translate(dx, dy = 0, dz = 0) {
    if (this.erased || (!this._shape && !this._profileRing)) return this;
    let x = 0, y = 0, z = 0;
    if (Array.isArray(dx) || (typeof dx === 'object' && dx !== null && 0 in dx)) {
      x = Number(dx[0] || 0);
      y = Number(dx[1] || 0);
      z = Number(dx[2] || 0);
    } else if (typeof dx === 'object' && dx !== null && typeof dx.x === 'function') {
      x = Number(dx.x());
      y = Number(dx.y());
      z = Number(dx.z());
    } else {
      x = Number(dx || 0);
      y = Number(dy || 0);
      z = Number(dz || 0);
    }
    if (Math.abs(x) < 1e-9 && Math.abs(y) < 1e-9 && Math.abs(z) < 1e-9) return this;
    return this._applyMat4(mat4Translate(x, y, z));
  }

  scale(factor) {
    const f = Number(factor);
    if (this.erased || (!this._shape && !this._profileRing) || Math.abs(f - 1.0) < 1e-6) return this;
    return this.scaleXYZ(f, f, f);
  }

  scaleXYZ(sx, sy, sz) {
    if (this.erased || (!this._shape && !this._profileRing)) return this;
    const x = Number(sx), y = Number(sy), z = Number(sz);
    const cur = this.shape;
    if (cur && !cur.IsNull()) {
      this._shape = new ManifoldShape(cur.manifold.scale([x, y, z]), this._scope());
    }
    const sm = mat4Scale(x, y, z);
    this._mat = mat4Mul(sm, this._mat);
    if (this._comp_points.length > 0) {
      this._comp_points = this._comp_points.map(([pt, dir]) => [
        [pt[0] * x, pt[1] * y, pt[2] * z],
        dir
      ]);
    }
    return this;
  }

  clone() {
    const cur = this.shape;
    const copied = cur && !cur.IsNull()
      ? new ManifoldShape(cur.manifold.translate([0, 0, 0]), this._scope())
      : null;
    const b = new ManifoldBody(null, copied, this.params);
    b._local_points = this._local_points.map(([p, d]) => [[...p], [...d]]);
    b._comp_points = this._comp_points.map(([p, d]) => [[...p], [...d]]);
    b._mat = [...this._mat];
    return b;
  }

  uniteWith(other) {
    if (this.erased || (!this._shape && !this._profileRing)) return this;
    const otherShape = other instanceof ManifoldBody ? other.shape : other;
    if (!otherShape || otherShape.IsNull()) return this;
    this._pendingUnions.push(otherShape);
    return this;
  }

  subtractFrom(other) {
    if (this.erased) return this;
    const cur = this.shape;
    if (!cur || cur.IsNull()) return this;
    const toolShape = other instanceof ManifoldBody ? other.shape : other;
    if (!toolShape || toolShape.IsNull()) return this;
    this._shape = cutShapes(cur, toolShape, this._scope());
    return this;
  }

  intersectWith(other) {
    if (this.erased) return this;
    const cur = this.shape;
    if (!cur || cur.IsNull()) return this;
    const otherShape = other instanceof ManifoldBody ? other.shape : other;
    if (!otherShape || otherShape.IsNull()) return this;
    this._shape = commonShapes(cur, otherShape, this._scope());
    return this;
  }

  erase() {
    this.erased = true;
    return this;
  }

  parameters() {
    return { ...(this.params || {}) };
  }

  setColor(...args) {
    const hex = normalizePlantColor(...args);
    this.color = hex;
    return this;
  }
}

// ============================================================================
// Plant 3D 原生几何原语（Manifold-3D WASM 实现）
// ============================================================================

export function BOX(s, L = 100.0, W = 100.0, H = 100.0, kw = {}) {
  if (typeof L === 'object' && L !== null) {
    kw = L; L = kw.L; W = kw.W; H = kw.H;
  }
  const lVal = Math.max(1e-3, Number(L ?? 100.0));
  const wVal = Math.max(1e-3, Number(W ?? 100.0));
  const hVal = Math.max(1e-3, Number(H ?? 100.0));
  const { Manifold } = getManifoldWasm();
  const scope = s ? s.scope : null;
  // Plant 3D BOX 坐标约定：X=H, Y=L, Z=W，居中于原点
  const mf = Manifold.cube([hVal, lVal, wVal], true);
  return new ManifoldBody(s, new ManifoldShape(mf, scope), { L: lVal, W: wVal, H: hVal });
}

export function CORNERBOX(s, ...args) {
  let L = 300.0, W = 200.0, H = 100.0;
  if (args.length > 0 && typeof args[0] === 'object' && !Array.isArray(args[0])) {
    const kw = args[0];
    if (kw.L !== undefined) L = Number(kw.L);
    if (kw.W !== undefined) W = Number(kw.W);
    if (kw.H !== undefined) H = Number(kw.H);
  } else {
    if (args[0] !== undefined) L = Number(args[0]);
    if (args[1] !== undefined) W = Number(args[1]);
    if (args[2] !== undefined) H = Number(args[2]);
  }
  const lVal = Math.max(1e-3, L);
  const wVal = Math.max(1e-3, W);
  const hVal = Math.max(1e-3, H);
  const { Manifold } = getManifoldWasm();
  const scope = s ? s.scope : null;
  const mf = Manifold.cube([lVal, wVal, hVal], false);
  return new ManifoldBody(s, new ManifoldShape(mf, scope), { L: lVal, W: wVal, H: hVal });
}

export function CYLINDER(s, ...args) {
  let R = 0, R1 = 0, R2 = 0, H = 0, O = 0;
  let kw = {};
  if (args.length > 0 && typeof args[args.length - 1] === 'object' && !Array.isArray(args[args.length - 1])) {
    kw = args.pop();
  }
  if (args.length === 2) {
    R = Number(args[0]); H = Number(args[1]);
  } else if (args.length === 3) {
    R = Number(args[0]); H = Number(args[1]); O = Number(args[2]);
  } else if (args.length >= 4) {
    R1 = Number(args[0]); R2 = Number(args[1]); H = Number(args[2]); O = Number(args[3]);
  }
  if (kw.R !== undefined) R = Number(kw.R);
  if (kw.R1 !== undefined) R1 = Number(kw.R1);
  if (kw.R2 !== undefined) R2 = Number(kw.R2);
  if (kw.H !== undefined) H = Number(kw.H);
  if (kw.O !== undefined) O = Number(kw.O);

  const isElliptical = R1 > 0 && R2 > 0 && Math.abs(R1 - R2) > 1e-4;
  if (R <= 0 && R1 > 0) R = R1;
  R = Math.max(1e-3, R);
  H = Math.max(1e-3, H);
  O = Math.max(0, O);

  const { Manifold } = getManifoldWasm();
  const scope = s ? s.scope : null;
  const seg = circleSegments(isElliptical ? Math.max(R1, R2) : R);
  let mf = Manifold.cylinder(H, R, R, seg, false);
  if (isElliptical) {
    const scaled = mf.scale([1.0, R2 / R1, 1.0]);
    mf.delete();
    mf = scaled;
  }
  let shape = new ManifoldShape(mf, scope);

  if (!isElliptical && O > 1e-4 && O < R - 1e-4) {
    const boreRaw = Manifold.cylinder(H + 2.0, O, O, seg, false);
    const boreTr = boreRaw.translate([0, 0, -1.0]);
    boreRaw.delete();
    const boreShape = new ManifoldShape(boreTr, scope);
    shape = cutShapes(shape, boreShape, scope);
  }

  return new ManifoldBody(s, shape, { R, H, O });
}

export function CONE(s, R1 = 50.0, R2 = 25.0, H = 100.0, E = 0.0, kw = {}) {
  if (typeof R1 === 'object' && R1 !== null) {
    kw = R1; R1 = kw.R1; R2 = kw.R2; H = kw.H; E = kw.E;
  }
  let r1Val = Math.max(0.0, Number(R1 ?? 50.0));
  let r2Val = Math.max(0.0, Number(R2 ?? 25.0));
  const hVal = Math.max(1e-3, Number(H ?? 100.0));
  const eVal = Number(E ?? 0.0);
  if (r1Val < 1e-4 && r2Val < 1e-4) r1Val = 1e-3;

  const { Manifold } = getManifoldWasm();
  const scope = s ? s.scope : null;
  const seg = circleSegments(Math.max(r1Val, r2Val, 1.0));
  let shape;

  if (Math.abs(eVal) > 1e-4) {
    const rb = Math.max(0.05, r1Val);
    const rt = Math.max(0.05, r2Val);
    const ringBot = [];
    const ringTop = [];
    for (let i = 0; i < seg; i++) {
      const a = (2 * Math.PI * i) / seg;
      const ca = Math.cos(a), sa = Math.sin(a);
      ringBot.push([rb * ca, rb * sa, 0.0]);
      ringTop.push([eVal + rt * ca, rt * sa, hVal]);
    }
    shape = loftRings([ringBot, ringTop], scope);
  } else {
    const mf = Manifold.cylinder(hVal, r1Val, r2Val, seg, false);
    shape = new ManifoldShape(mf, scope);
  }

  return new ManifoldBody(s, shape, { R1: r1Val, R2: r2Val, H: hVal, E: eVal });
}

export function TORUS(s, R1 = 100.0, R2 = 15.0, kw = {}) {
  if (typeof R1 === 'object' && R1 !== null) {
    kw = R1; R1 = kw.R1; R2 = kw.R2;
  }
  let r1Val = Math.max(1e-3, Number(R1 ?? 100.0));
  const r2Val = Math.max(1e-3, Number(R2 ?? 15.0));
  if (r1Val <= r2Val) r1Val = r2Val + 1e-3;

  const { CrossSection } = getManifoldWasm();
  const scope = s ? s.scope : null;
  const segMinor = circleSegments(r2Val);
  const segMajor = circleSegments(r1Val);
  const c0 = CrossSection.circle(r2Val, segMinor);
  const c1 = c0.translate([r1Val, 0]);
  c0.delete();
  const mf = c1.revolve(segMajor, 360);
  c1.delete();
  return new ManifoldBody(s, new ManifoldShape(mf, scope), { R1: r1Val, R2: r2Val });
}

function _arc3dPorts(rMajor, angleDeg, rad) {
  if (Math.abs(angleDeg - 180.0) < 1e-4) {
    return {
      mX: rMajor,
      cx: rMajor,
      cy: rMajor,
      p0: [rMajor, 0.0, 0.0],
      d0: [1.0, 0.0, 0.0],
      p1: [rMajor, 2.0 * rMajor, 0.0],
      d1: [1.0, 0.0, 0.0]
    };
  }
  const mX = rMajor * Math.tan(rad / 2.0);
  return {
    mX,
    cx: mX,
    cy: rMajor,
    p0: [mX, 0.0, 0.0],
    d0: [1.0, 0.0, 0.0],
    p1: [-mX * Math.cos(rad), mX * Math.sin(rad), 0.0],
    d1: [-Math.cos(rad), Math.sin(rad), 0.0]
  };
}

export function ARC3D2(s, D = 25.0, D2 = 0.0, R = 100.0, A = 90.0, kw = {}) {
  if (typeof D === 'object' && D !== null) {
    kw = D; D = kw.D; D2 = kw.D2; R = kw.R; A = kw.A;
  }
  const r1 = Math.max(1e-3, Number(D ?? 25.0));
  const r2 = D2 && Number(D2) > 1e-4 ? Number(D2) : r1;
  const rMajor = Math.max(Math.max(r1, r2) + 1e-3, Number(R ?? 100.0));
  const angleDeg = Math.max(1.0, Math.min(180.0, Number(A ?? 90.0)));
  const rad = (angleDeg * Math.PI) / 180.0;

  const { cx, cy, p0, d0, p1, d1 } = _arc3dPorts(rMajor, angleDeg, rad);
  const startAng = (-90.0 - angleDeg) * (Math.PI / 180.0);
  const scope = s ? s.scope : null;
  const segProfile = circleSegments(Math.max(r1, r2));
  const steps = Math.max(24, Math.ceil(circleSegments(rMajor + Math.max(r1, r2)) * rad / (2 * Math.PI)));

  // 对齐桌面 primitives/extended.py：startAng 对应端口 1（半径 r2），endAng=-90° 对应端口 0（半径 r1）
  const rings = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const ang = startAng + t * rad;
    const ru = r2 + t * (r1 - r2);
    const ca = Math.cos(ang), sa = Math.sin(ang);
    const px = cx + rMajor * ca;
    const py = cy + rMajor * sa;
    const ring = [];
    for (let j = 0; j < segProfile; j++) {
      const phi = (2 * Math.PI * j) / segProfile;
      const cp = Math.cos(phi), sp = Math.sin(phi);
      ring.push([
        px + ru * cp * ca,
        py + ru * cp * sa,
        ru * sp
      ]);
    }
    rings.push(ring);
  }

  const shape = loftRings(rings, scope);
  const body = new ManifoldBody(s, shape, { D: r1, D2: r2, R: rMajor, A: angleDeg });
  body.addPoint(p0, d0);
  body.addPoint(p1, d1);
  return body;
}

export function ARC3D(s, D = 25.0, R = 100.0, A = 90.0, kw = {}) {
  if (typeof D === 'object' && D !== null) {
    return ARC3D2(s, D.D, D.D, D.R, D.A);
  }
  return ARC3D2(s, D, D, R, A, kw);
}

export function ARC3DS(s, ...args) {
  let D = 25.0, D2 = 0.0, R = 100.0, A = 90.0, S = 3;
  let kw = {};
  if (args.length > 0 && typeof args[args.length - 1] === 'object' && args[args.length - 1] !== null && !Array.isArray(args[args.length - 1])) {
    kw = args.pop();
  }
  if (args.length >= 5) {
    [D, D2, R, A, S] = args;
  } else if (args.length === 4) {
    [D, R, A, S] = args;
  } else if (args.length === 3) {
    [D, R, A] = args;
  } else if (args.length === 2) {
    [D, R] = args;
  } else if (args.length === 1) {
    [D] = args;
  }
  if (kw.D !== undefined) D = kw.D;
  if (kw.D2 !== undefined) D2 = kw.D2;
  if (kw.R !== undefined) R = kw.R;
  if (kw.A !== undefined) A = kw.A;
  if (kw.S !== undefined) S = kw.S;

  const r1 = Math.max(1e-3, Number(D ?? 25.0));
  const r2 = D2 && Number(D2) > 1e-4 ? Number(D2) : r1;
  const rMajor = Math.max(Math.max(r1, r2) + 1e-3, Number(R ?? 100.0));
  const angleDeg = Math.max(1.0, Math.min(180.0, Number(A ?? 90.0)));
  const segCount = Math.max(1, Math.round(Number(S ?? 3)));
  const rad = (angleDeg * Math.PI) / 180.0;
  const { cx, cy, p0, d0, p1, d1 } = _arc3dPorts(rMajor, angleDeg, rad);
  const startAng = (-90.0 - angleDeg) * (Math.PI / 180.0);

  const scope = s ? s.scope : null;
  const segProfile = circleSegments(Math.max(r1, r2));
  const rings = [];
  for (let i = 0; i <= segCount; i++) {
    const t = i / segCount;
    const ang = startAng + t * rad;
    const ru = r2 + t * (r1 - r2);
    const ca = Math.cos(ang), sa = Math.sin(ang);
    const px = cx + rMajor * ca;
    const py = cy + rMajor * sa;
    const ring = [];
    for (let j = 0; j < segProfile; j++) {
      const phi = (2 * Math.PI * j) / segProfile;
      const cp = Math.cos(phi), sp = Math.sin(phi);
      ring.push([px + ru * cp * ca, py + ru * cp * sa, ru * sp]);
    }
    rings.push(ring);
  }
  const body = new ManifoldBody(s, loftRings(rings, scope), { D: r1, D2: r2, R: rMajor, A: angleDeg, S: segCount });
  body.addPoint(p0, d0);
  body.addPoint(p1, d1);
  return body;
}

export function NUT_BOLT_HEAD_6_001(s, W = 12.0, H = 6.0, kw = {}) {
  if (typeof W === 'object' && W !== null) { kw = W; W = kw.W; H = kw.H; }
  const wVal = Math.max(1.0, Number(W ?? 12.0));
  const hVal = Math.max(0.5, Number(H ?? 6.0));
  const kwVal = wVal / 1.7320508075688772;
  const o1 = BOX(s, kwVal, wVal, hVal).translate([hVal / 2.0, 0.0, 0.0]);
  const o2 = BOX(s, kwVal, wVal, hVal).rotateX(60.0).translate([hVal / 2.0, 0.0, 0.0]);
  const o3 = BOX(s, kwVal, wVal, hVal).rotateX(120.0).translate([hVal / 2.0, 0.0, 0.0]);
  o1.uniteWith(o2); o2.erase();
  o1.uniteWith(o3); o3.erase();
  return o1;
}

export function PYRAMID(s, L = 100.0, W = 100.0, H = 100.0, HT = 0.0, kw = {}) {
  if (typeof L === 'object' && L !== null) { kw = L; L = kw.L; W = kw.W; H = kw.H; HT = kw.HT; }
  const lVal = Math.max(1e-3, Number(L ?? 100.0));
  const wVal = Math.max(1e-3, Number(W ?? 100.0));
  const hVal = Math.max(1e-3, Number(H ?? 100.0));
  const htVal = Number(HT ?? 0.0);
  const ratio = htVal > hVal + 1e-3 ? Math.max(0.05, 1.0 - hVal / htVal) : 0.05;
  const lt = lVal * ratio;
  const wt = wVal * ratio;
  const rectRing = (lx, wy, z) => [
    [-lx / 2, -wy / 2, z],
    [lx / 2, -wy / 2, z],
    [lx / 2, wy / 2, z],
    [-lx / 2, wy / 2, z]
  ];
  const scope = s ? s.scope : null;
  return new ManifoldBody(s, loftRings([rectRing(lVal, wVal, 0.0), rectRing(lt, wt, hVal)], scope), { L: lVal, W: wVal, H: hVal });
}

export function ROUNDRECT(s, L = 200.0, W = 160.0, H = 150.0, R2 = 50.0, E = 0.0, kw = {}) {
  if (typeof L === 'object' && L !== null) { kw = L; L = kw.L; W = kw.W; H = kw.H; R2 = kw.R2; E = kw.E; }
  const lVal = Math.max(1e-3, Number(L ?? 200.0));
  const wVal = Math.max(1e-3, Number(W ?? 160.0));
  const hVal = Math.max(1e-3, Number(H ?? 150.0));
  const r2Val = Math.max(1e-3, Number(R2 ?? 50.0));
  const eVal = Number(E ?? 0.0);
  const seg = 48;
  const rectRaw = [
    [-lVal / 2, -wVal / 2, 0.0],
    [lVal / 2, -wVal / 2, 0.0],
    [lVal / 2, wVal / 2, 0.0],
    [-lVal / 2, wVal / 2, 0.0]
  ];
  const botRing = resampleRingByArcLength(rectRaw, seg);
  const topRing = [];
  for (let i = 0; i < seg; i++) {
    const a = (2 * Math.PI * i) / seg;
    topRing.push([eVal + r2Val * Math.cos(a), r2Val * Math.sin(a), hVal]);
  }
  const scope = s ? s.scope : null;
  return new ManifoldBody(s, loftRings([botRing, topRing], scope), { L: lVal, W: wVal, H: hVal, R2: r2Val, E: eVal });
}

export function CSTE_L(s, W = 50.0, H = 50.0, T = 5.0, L = 300.0, kw = {}) {
  if (typeof W === 'object' && W !== null) { kw = W; W = kw.W ?? kw.B; H = kw.H; T = kw.T ?? kw.T1; L = kw.L; }
  const wVal = Math.max(2.0, Number(W ?? 50.0));
  const hVal = Math.max(2.0, Number(H ?? wVal));
  const tVal = Math.max(1.0, Math.min(Math.min(wVal, hVal) * 0.45, Number(T ?? 5.0)));
  const lVal = Math.max(1.0, Number(L ?? 300.0));
  const leg1 = CORNERBOX(s, wVal, tVal, lVal);
  const leg2 = CORNERBOX(s, tVal, hVal, lVal);
  leg1.uniteWith(leg2); leg2.erase();
  return leg1;
}

export function CSTE_U(s, W = 100.0, H = 50.0, T = 6.0, L = 300.0, kw = {}) {
  if (typeof W === 'object' && W !== null) { kw = W; W = kw.W ?? kw.B; H = kw.H; T = kw.T ?? kw.T1; L = kw.L; }
  const wVal = Math.max(4.0, Number(W ?? 100.0));
  const hVal = Math.max(2.0, Number(H ?? 50.0));
  const tVal = Math.max(1.0, Math.min(Math.min(wVal, hVal) * 0.4, Number(T ?? 6.0)));
  const lVal = Math.max(1.0, Number(L ?? 300.0));
  const web = CORNERBOX(s, wVal, tVal, lVal);
  const fl1 = CORNERBOX(s, tVal, hVal, lVal);
  const fl2 = CORNERBOX(s, tVal, hVal, lVal).translate([wVal - tVal, 0.0, 0.0]);
  web.uniteWith(fl1); fl1.erase();
  web.uniteWith(fl2); fl2.erase();
  return web;
}

export function SPHERE(s, R = 50.0, kw = {}) {
  if (typeof R === 'object' && R !== null) { kw = R; R = kw.R; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const { Manifold } = getManifoldWasm();
  const scope = s ? s.scope : null;
  const seg = circleSegments(rVal);
  const mf = Manifold.sphere(rVal, seg);
  return new ManifoldBody(s, new ManifoldShape(mf, scope), { R: rVal, H: 2.0 * rVal });
}

export function HALFSPHERE(s, R = 50.0, kw = {}) {
  if (typeof R === 'object' && R !== null) { kw = R; R = kw.R; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const { Manifold } = getManifoldWasm();
  const scope = s ? s.scope : null;
  const seg = circleSegments(rVal);
  const sp = Manifold.sphere(rVal, seg);
  // trimByPlane([0, 0, 1], 0) 保留 z >= 0 半球
  const half = sp.trimByPlane([0, 0, 1], 0);
  sp.delete();
  return new ManifoldBody(s, new ManifoldShape(half, scope), { R: rVal, H: rVal });
}

export function ELLIPSOIDHEAD(s, R = 50.0, H = null, kw = {}) {
  if (typeof R === 'object' && R !== null) { kw = R; R = kw.R; H = kw.H; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const hReal = H !== null && Number(H) > 0 ? Number(H) : rVal * 0.5;
  const body = HALFSPHERE(s, rVal);
  const scaleZ = hReal / rVal;
  if (Math.abs(scaleZ - 1.0) > 1e-4) {
    body.scaleXYZ(1.0, 1.0, scaleZ);
  }
  body.params = { R: rVal, H: hReal };
  return body;
}

export function loftCrossSections(s, rings) {
  const scope = s ? s.scope : null;
  return new ManifoldBody(s, loftRings(rings, scope), { sections: rings ? rings.length : 0 });
}


export function ELLIPSE(s, R1 = 50.0, R2 = 30.0, A1 = 0.0, A2 = 360.0, kw = {}) {
  if (typeof R1 === 'object' && R1 !== null) {
    kw = R1; R1 = kw.R1; R2 = kw.R2; A1 = kw.A1; A2 = kw.A2;
  }
  const r1Val = Math.max(1e-3, Number(R1 ?? 50.0));
  const r2Val = Math.max(1e-3, Number(R2 ?? r1Val));
  const a1Raw = Number(A1 ?? 0.0);
  const a2Raw = Number(A2 ?? (2.0 * Math.PI));
  let span = a2Raw - a1Raw;
  if (Math.abs(span) < 1e-6) span = 2.0 * Math.PI;
  const isRad = Math.abs(a1Raw) <= 2.0 * Math.PI + 1e-2 && Math.abs(a2Raw) <= 2.0 * Math.PI + 1e-2 && Math.abs(span) <= 2.0 * Math.PI + 1e-2;
  const a1Rad = isRad ? a1Raw : (a1Raw * Math.PI) / 180.0;
  const sweepRad = isRad ? span : (span * Math.PI) / 180.0;
  const fullCircle = Math.abs(sweepRad) >= 2.0 * Math.PI - 1e-3;
  const seg = 48;
  const ring = [];
  for (let i = 0; i < seg; i++) {
    const t = fullCircle ? (i / seg) : (i / Math.max(1, seg - 1));
    const ang = a1Rad + sweepRad * t;
    ring.push([r1Val * Math.cos(ang), r2Val * Math.sin(ang), 0.0]);
  }
  const body = new ManifoldBody(s, null, { R1: r1Val, R2: r2Val, A1: a1Raw, A2: a2Raw });
  body._profileRing = ring;
  return body;
}

export function LOFT(s, e1, e2, kw = {}) {
  const scope = s ? s.scope : null;
  const extractRing = (obj) => {
    if (!obj) return null;
    if (Array.isArray(obj)) return obj;
    if (obj._profileRing && Array.isArray(obj._profileRing)) {
      const m = obj._mat || mat4Identity();
      return obj._profileRing.map(pt => mat4TransformPoint(m, pt));
    }
    return null;
  };
  const r1 = extractRing(e1);
  const r2 = extractRing(e2);
  if (!r1 || !r2 || r1.length < 3 || r2.length < 3) {
    return CYLINDER(s, 25.0, 50.0, 0.0);
  }
  return new ManifoldBody(s, loftRings([r1, r2], scope), { sections: 2 });
}

export function ELLIPSOIDHEAD2(s, R = 50.0, H = null, kw = {}) {
  if (typeof R === 'object' && R !== null) { kw = R; R = kw.R; H = kw.H; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const hReal = H !== null && H !== undefined && Number(H) > 0 ? Number(H) : rVal * 0.5;
  const body = ELLIPSOIDHEAD(s, rVal, hReal);
  body.params = { R: rVal, H: hReal };
  return body;
}

export function TORISPHERICHEAD(s, R = 50.0, H = null, kw = {}) {
  if (typeof R === 'object' && R !== null) { kw = R; R = kw.R; H = kw.H; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const hReal = H !== null && H !== undefined && Number(H) > 0 ? Number(H) : rVal * 0.387;
  const body = ELLIPSOIDHEAD(s, rVal, hReal);
  body.params = { R: rVal, H: hReal };
  return body;
}

export function TORISPHERICHEAD2(s, R = 50.0, SF = 0.0, kw = {}) {
  if (typeof R === 'object' && R !== null) { kw = R; R = kw.R; SF = kw.SF ?? kw.H; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const sfVal = Math.max(0.0, Number(SF ?? 0.0));
  const dishH = rVal * 0.387;
  const dish = ELLIPSOIDHEAD(s, rVal, dishH);
  if (sfVal > 1e-3) {
    dish.translate([0.0, 0.0, sfVal]);
    const skirt = CYLINDER(s, rVal, sfVal, 0.0);
    dish.uniteWith(skirt);
    skirt.erase();
  }
  dish.params = { R: rVal, SF: sfVal, H: dishH + sfVal };
  return dish;
}

export function TORISPHERICHEADH(s, R = 50.0, H = null, kw = {}) {
  if (typeof R === 'object' && R !== null) { kw = R; R = kw.R; H = kw.H; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const hReal = H !== null && H !== undefined && Number(H) > 0 ? Number(H) : rVal * 0.45;
  const body = ELLIPSOIDHEAD(s, rVal, hReal);
  body.params = { R: rVal, H: hReal };
  return body;
}

export function SPHERESEGMENT(s, R = 50.0, P = 0.0, Q = 90.0, kw = {}) {
  if (typeof R === 'object' && R !== null) { kw = R; R = kw.R; P = kw.P; Q = kw.Q; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const pDeg = Number(P ?? 0.0);
  const qDeg = Number(Q ?? 90.0);
  const lo = Math.max(-89.5, Math.min(pDeg, qDeg));
  const hi = Math.min(89.5, Math.max(pDeg, qDeg));
  const zMin = rVal * Math.sin((lo * Math.PI) / 180.0);
  const zMax = rVal * Math.sin((hi * Math.PI) / 180.0);
  const { Manifold } = getManifoldWasm();
  const scope = s ? s.scope : null;
  const seg = circleSegments(rVal);
  let mf = Manifold.sphere(rVal, seg);
  const t1 = mf.trimByPlane([0, 0, 1], zMin);
  mf.delete();
  const t2 = t1.trimByPlane([0, 0, -1], -zMax);
  t1.delete();
  return new ManifoldBody(s, new ManifoldShape(t2, scope), { R: rVal, P: pDeg, Q: qDeg, H: Math.max(0, zMax - zMin) });
}

export function ELLIPSOIDSEGMENT(s, RX = 60.0, RY = 40.0, A1 = 0.0, A2 = 180.0, A3 = 0.0, A4 = 90.0, kw = {}) {
  if (typeof RX === 'object' && RX !== null) {
    kw = RX; RX = kw.RX; RY = kw.RY; A1 = kw.A1; A2 = kw.A2; A3 = kw.A3; A4 = kw.A4;
  }
  const rxVal = Math.max(1e-3, Number(RX ?? 60.0));
  const ryVal = Math.max(1e-3, Number(RY ?? rxVal));
  const body = SPHERESEGMENT(s, rxVal, Number(A3 ?? 0.0), Number(A4 ?? 90.0));
  const scaleZ = ryVal / rxVal;
  if (Math.abs(scaleZ - 1.0) > 1e-4) {
    body.scaleXYZ(1.0, 1.0, scaleZ);
  }
  body.params = { RX: rxVal, RY: ryVal, A1: Number(A1 ?? 0.0), A2: Number(A2 ?? 180.0), A3: Number(A3 ?? 0.0), A4: Number(A4 ?? 90.0) };
  return body;
}

export function PIPE(s, D = 100.0, L = 300.0, O = 0.0, kw = {}) {
  if (typeof D === 'object' && D !== null) {
    kw = D;
    D = kw.D ?? (kw.R !== undefined ? Number(kw.R) * 2.0 : 100.0);
    L = kw.L ?? kw.H ?? 300.0;
    O = kw.O ?? kw.D2 ?? 0.0;
  }
  const rVal = Math.max(1e-3, Number(D ?? 100.0) / 2.0);
  const lVal = Math.max(1e-3, Number(L ?? 300.0));
  const oVal = Math.max(0.0, Number(O ?? 0.0));
  const body = CYLINDER(s, rVal, lVal, oVal > rVal ? oVal / 2.0 : oVal).rotateY(90.0);
  body.params = { D: rVal * 2.0, L: lVal, O: oVal };
  return body;
}

function _makeCon(s, D1 = 100.0, D2 = 60.0, L = 120.0, OF = 0.0) {
  if (typeof D1 === 'object' && D1 !== null) {
    const kw = D1; D1 = kw.D1; D2 = kw.D2; L = kw.L; OF = kw.OF ?? kw.E ?? 0.0;
  }
  const r1 = Math.max(1e-3, Number(D1 ?? 100.0) / 2.0);
  const r2 = Math.max(1e-3, Number(D2 ?? 60.0) / 2.0);
  const lVal = Math.max(1e-3, Number(L ?? 120.0));
  const ofVal = Number(OF ?? 0.0);
  const body = CONE(s, r1, r2, lVal, ofVal).rotateY(90.0);
  body.params = { D1: r1 * 2.0, D2: r2 * 2.0, L: lVal, OF: ofVal };
  return body;
}
export function CON_OF(s, D1 = 100.0, D2 = 60.0, L = 120.0, OF = 0.0) { return _makeCon(s, D1, D2, L, OF); }
export function CON_OM(s, D1 = 100.0, D2 = 60.0, L = 120.0, OF = 0.0) { return _makeCon(s, D1, D2, L, OF); }
export function CON_MJ(s, D1 = 100.0, D2 = 60.0, L = 120.0, OF = 0.0) { return _makeCon(s, D1, D2, L, OF); }
export function CON_PL(s, D1 = 100.0, D2 = 60.0, L = 120.0, OF = 0.0) { return _makeCon(s, D1, D2, L, OF); }

function _parseCsteArgs(a, b, c, d, e) {
  if (typeof a === 'object' && a !== null) {
    return {
      H: Math.max(4.0, Number(a.H ?? a.W ?? 100.0)),
      B: Math.max(4.0, Number(a.B ?? a.W ?? a.H ?? 100.0)),
      T1: Math.max(1.0, Number(a.T1 ?? a.T ?? 8.0)),
      T2: Math.max(1.0, Number(a.T2 ?? a.T ?? a.T1 ?? 10.0)),
      L: Math.max(1.0, Number(a.L ?? 300.0))
    };
  }
  return {
    H: Math.max(4.0, Number(a ?? 100.0)),
    B: Math.max(4.0, Number(b ?? 100.0)),
    T1: Math.max(1.0, Number(c ?? 8.0)),
    T2: Math.max(1.0, Number(d ?? c ?? 10.0)),
    L: Math.max(1.0, Number(e ?? 300.0))
  };
}

export function CSTE_H(s, H = 100.0, B = 100.0, T1 = 8.0, T2 = 10.0, L = 300.0) {
  const p = _parseCsteArgs(H, B, T1, T2, L);
  const t1 = Math.min(p.T1, p.B * 0.45);
  const t2 = Math.min(p.T2, p.H * 0.45);
  // BOX(L, W, H) 轴向为 L->Y、W->Z、H->X，截面高 H 沿 Z、翼缘宽 B 沿 Y、长度 L 沿 +X
  const web = BOX(s, t1, p.H - 2 * t2, p.L).translate([p.L / 2.0, 0.0, 0.0]);
  const top = BOX(s, p.B, t2, p.L).translate([p.L / 2.0, 0.0, (p.H - t2) / 2.0]);
  const bot = BOX(s, p.B, t2, p.L).translate([p.L / 2.0, 0.0, -(p.H - t2) / 2.0]);
  web.uniteWith(top); top.erase();
  web.uniteWith(bot); bot.erase();
  web.params = p;
  return web;
}
export function CSTE_I(s, H = 100.0, B = 80.0, T1 = 6.0, T2 = 10.0, L = 300.0) { return CSTE_H(s, H, B, T1, T2, L); }
export function CSTE_T(s, H = 100.0, B = 100.0, T1 = 8.0, T2 = 10.0, L = 300.0) {
  const p = _parseCsteArgs(H, B, T1, T2, L);
  const t1 = Math.min(p.T1, p.B * 0.45);
  const t2 = Math.min(p.T2, p.H * 0.45);
  const flange = BOX(s, p.B, t2, p.L).translate([p.L / 2.0, 0.0, (p.H - t2) / 2.0]);
  const web = BOX(s, t1, p.H - t2, p.L).translate([p.L / 2.0, 0.0, -t2 / 2.0]);
  flange.uniteWith(web); web.erase();
  flange.params = p;
  return flange;
}
export function CSTE_C(s, H = 100.0, B = 50.0, T1 = 6.0, T2 = 8.0, L = 300.0) {
  const p = _parseCsteArgs(H, B, T1, T2, L);
  return CSTE_U(s, p.H, p.B, p.T1, p.L);
}
export function CSTE_O(s, H = 100.0, B = 100.0, T1 = 6.0, T2 = 6.0, L = 300.0) {
  const p = _parseCsteArgs(H, B, T1, T2, L);
  const r = p.H / 2.0;
  const o = Math.max(0.0, r - p.T1);
  return CYLINDER(s, r, p.L, o).rotateY(90.0);
}
export function CSTE_CIRC(s, H = 100.0, B = 100.0, T1 = 6.0, T2 = 6.0, L = 300.0) {
  const p = _parseCsteArgs(H, B, T1, T2, L);
  return CYLINDER(s, p.H / 2.0, p.L, 0.0).rotateY(90.0);
}
export function CSTE_RECT(s, H = 100.0, B = 80.0, T1 = 6.0, T2 = 6.0, L = 300.0) {
  const p = _parseCsteArgs(H, B, T1, T2, L);
  const outer = BOX(s, p.B, p.H, p.L).translate([p.L / 2.0, 0.0, 0.0]);
  const ih = p.H - 2 * p.T1;
  const ib = p.B - 2 * p.T2;
  if (ih > 1.0 && ib > 1.0) {
    const inner = BOX(s, ib, ih, p.L + 2.0).translate([p.L / 2.0, 0.0, 0.0]);
    outer.subtractFrom(inner); inner.erase();
  }
  outer.params = p;
  return outer;
}
export function CSTE_R(s, H = 100.0, B = 80.0, T1 = 6.0, T2 = 6.0, L = 300.0) { return CSTE_RECT(s, H, B, T1, T2, L); }
export function CSTE_F(s, H = 100.0, B = 10.0, T1 = 10.0, T2 = 10.0, L = 300.0) {
  const p = _parseCsteArgs(H, B, T1, T2, L);
  return BOX(s, p.B, p.H, p.L).translate([p.L / 2.0, 0.0, 0.0]);
}
export function CSTE_Z(s, H = 100.0, B = 60.0, T1 = 6.0, T2 = 8.0, L = 300.0) {
  const p = _parseCsteArgs(H, B, T1, T2, L);
  const t1 = Math.min(p.T1, p.B * 0.45);
  const t2 = Math.min(p.T2, p.H * 0.45);
  const web = BOX(s, t1, p.H - 2 * t2, p.L).translate([p.L / 2.0, 0.0, 0.0]);
  const top = BOX(s, p.B, t2, p.L).translate([p.L / 2.0, (p.B - t1) / 2.0, (p.H - t2) / 2.0]);
  const bot = BOX(s, p.B, t2, p.L).translate([p.L / 2.0, -(p.B - t1) / 2.0, -(p.H - t2) / 2.0]);
  web.uniteWith(top); top.erase();
  web.uniteWith(bot); bot.erase();
  web.params = p;
  return web;
}

export function CADAPT_SQ2RO(s, L = 200.0, W = 160.0, D = 100.0, H = 150.0, kw = {}) {
  if (typeof L === 'object' && L !== null) {
    kw = L; L = kw.L; W = kw.W; D = kw.D; H = kw.H;
  }
  const r2 = Math.max(1e-3, Number(D ?? 100.0) / 2.0);
  return ROUNDRECT(s, Number(L ?? 200.0), Number(W ?? 160.0), Number(H ?? 150.0), r2, 0.0);
}

export function CADAPT_SQ2SQ(s, L1 = 200.0, W1 = 160.0, L2 = 120.0, W2 = 100.0, H = 150.0, kw = {}) {
  if (typeof L1 === 'object' && L1 !== null) {
    kw = L1; L1 = kw.L1; W1 = kw.W1; L2 = kw.L2; W2 = kw.W2; H = kw.H;
  }
  const l1 = Math.max(1e-3, Number(L1 ?? 200.0));
  const w1 = Math.max(1e-3, Number(W1 ?? 160.0));
  const l2 = Math.max(1e-3, Number(L2 ?? 120.0));
  const w2 = Math.max(1e-3, Number(W2 ?? 100.0));
  const hVal = Math.max(1e-3, Number(H ?? 150.0));
  const rectRing = (lx, wy, z) => [
    [-lx / 2, -wy / 2, z],
    [lx / 2, -wy / 2, z],
    [lx / 2, wy / 2, z],
    [-lx / 2, wy / 2, z]
  ];
  const scope = s ? s.scope : null;
  return new ManifoldBody(s, loftRings([rectRing(l1, w1, 0.0), rectRing(l2, w2, hVal)], scope), { L1: l1, W1: w1, L2: l2, W2: w2, H: hVal });
}

export function CNUT6_001(s, D = 20.0, L = 16.0, kw = {}) {
  if (typeof D === 'object' && D !== null) { kw = D; D = kw.D ?? kw.W ?? 20.0; L = kw.L ?? kw.H ?? 16.0; }
  const dVal = Math.max(2.0, Number(D ?? 20.0));
  const hVal = Math.max(1.0, Number(L ?? dVal * 0.8));
  const wHex = dVal * 1.5;
  const head = NUT_BOLT_HEAD_6_001(s, wHex, hVal);
  const hole = CYLINDER(s, dVal / 2.0, hVal + 2.0, 0.0).rotateY(90.0).translate([-1.0, 0.0, 0.0]);
  head.subtractFrom(hole); hole.erase();
  head.params = { D: dVal, L: hVal };
  return head;
}

export function CBOLT6_001(s, D = 20.0, L = 80.0, kw = {}) {
  if (typeof D === 'object' && D !== null) { kw = D; D = kw.D ?? 20.0; L = kw.L ?? 80.0; }
  const dVal = Math.max(2.0, Number(D ?? 20.0));
  const lVal = Math.max(2.0, Number(L ?? 80.0));
  const headH = Math.max(2.0, dVal * 0.65);
  const head = NUT_BOLT_HEAD_6_001(s, dVal * 1.5, headH);
  const shank = CYLINDER(s, dVal / 2.0, lVal, 0.0).rotateY(90.0).translate([headH, 0.0, 0.0]);
  head.uniteWith(shank); shank.erase();
  head.params = { D: dVal, L: lVal };
  return head;
}

export function CBOLT_001(s, D = 20.0, L = 80.0, kw = {}) { return CBOLT6_001(s, D, L, kw); }
export function NUT(s, D = 20.0, L = 16.0, kw = {}) { return CNUT6_001(s, D, L, kw); }
export function BOLT(s, D = 20.0, L = 80.0, kw = {}) { return CBOLT6_001(s, D, L, kw); }

// ============================================================================
// 网格提取（零拷贝 Float32Array / Uint32Array，供 Three.js 与 Worker Transferable 使用）
// ============================================================================

export function meshShape(shape, _deflection = 0.5) {
  if (!shape || shape.IsNull()) return null;
  let mesh = null;
  let normals = null;
  if (shape.manifold && typeof shape.manifold.calculateNormals === 'function') {
    let withNormals = null;
    try {
      withNormals = shape.manifold.calculateNormals();
      const nMesh = withNormals && typeof withNormals.getMesh === 'function' ? withNormals.getMesh() : null;
      if (nMesh && nMesh.numTri > 0 && nMesh.numVert > 0 && (nMesh.numProp || 3) >= 6 && nMesh.vertProperties) {
        mesh = nMesh;
      }
    } catch (_err) {
      // 回退至原始网格，由渲染层计算顶点法线
    } finally {
      if (withNormals && typeof withNormals.delete === 'function') {
        try { withNormals.delete(); } catch (_delErr) {}
      }
    }
  }
  if (!mesh) {
    mesh = shape.getMesh();
  }
  if (!mesh || mesh.numTri === 0 || mesh.numVert === 0) return null;

  const numProp = mesh.numProp || 3;
  const numVert = mesh.numVert;
  const vertProps = mesh.vertProperties;
  let positions;
  if (numProp === 3 && vertProps instanceof Float32Array) {
    positions = new Float32Array(vertProps);
  } else {
    positions = new Float32Array(numVert * 3);
    if (numProp >= 6) {
      normals = new Float32Array(numVert * 3);
    }
    for (let i = 0; i < numVert; i++) {
      const base = i * numProp;
      positions[i * 3 + 0] = vertProps[base + 0];
      positions[i * 3 + 1] = vertProps[base + 1];
      positions[i * 3 + 2] = vertProps[base + 2];
      if (normals) {
        const nx = vertProps[base + 3];
        const ny = vertProps[base + 4];
        const nz = vertProps[base + 5];
        if (Number.isFinite(nx) && Number.isFinite(ny) && Number.isFinite(nz)) {
          normals[i * 3 + 0] = nx;
          normals[i * 3 + 1] = ny;
          normals[i * 3 + 2] = nz;
        } else {
          normals = null;
        }
      }
    }
  }
  const indices = new Uint32Array(mesh.triVerts);
  const bb = shape.boundingBox();
  const minX = bb.min[0], minY = bb.min[1], minZ = bb.min[2];
  const maxX = bb.max[0], maxY = bb.max[1], maxZ = bb.max[2];

  return {
    positions,
    normals,
    indices,
    bbox: {
      min: [minX, minY, minZ],
      max: [maxX, maxY, maxZ],
      size: [maxX - minX, maxY - minY, maxZ - minZ],
      center: [(minX + maxX) / 2, (minY + maxY) / 2, (minZ + maxZ) / 2]
    },
    faceCount: mesh.numTri,
    triangleCount: mesh.numTri,
    volume: shape.volume(),
    genus: shape.genus()
  };
}

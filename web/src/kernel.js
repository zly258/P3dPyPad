// -*- coding: utf-8 -*-
/**
 * AutoCAD Plant 3D 核心几何造型内核统一入口
 * 默认使用轻量化 Manifold-3D WASM 内核 (~0.6MB) + Web Worker 离线建模；
 * 可通过 URL 参数 `?kernel=occ` 或环境变量 `P3D_WEB_KERNEL=occ` 切回 OCCT-WASM 兜底比对。
 */

import * as mf from './manifold_kernel.js';

let activeKernel = detectInitialKernel();
let oc = null;
let ocPromise = null;

// Web Worker 客户端管理（仅浏览器环境 + manifold 默认内核启用）
let workerInstance = null;
let workerReqId = 0;
const workerPending = new Map();

function detectInitialKernel() {
  try {
    if (typeof window !== 'undefined' && window.location && window.location.search) {
      const sp = new URLSearchParams(window.location.search);
      const q = (sp.get('kernel') || '').trim().toLowerCase();
      if (q === 'occ' || q === 'occt' || q === 'opencascade') return 'occ';
      if (q === 'manifold' || q === 'mf') return 'manifold';
    }
  } catch (_) {
    // 忽略非浏览器环境
  }
  try {
    if (typeof process !== 'undefined' && process.env && process.env.P3D_WEB_KERNEL) {
      const envK = String(process.env.P3D_WEB_KERNEL).trim().toLowerCase();
      if (envK === 'occ' || envK === 'occt') return 'occ';
      if (envK === 'manifold' || envK === 'mf') return 'manifold';
    }
  } catch (_) {
    // 忽略
  }
  return 'manifold';
}

export function getActiveKernel() {
  return activeKernel;
}

function getOrCreateWorker() {
  if (workerInstance) return workerInstance;
  if (typeof Worker === 'undefined') return null;
  const w = new Worker(new URL('./kernel.worker.js', import.meta.url), { type: 'module' });
  w.onmessage = ev => {
    const msg = ev.data || {};
    const entry = workerPending.get(msg.id);
    if (!entry) return;
    if (msg.type === 'progress') {
      if (entry.onProgress) entry.onProgress(msg.message);
      return;
    }
    workerPending.delete(msg.id);
    if (msg.type === 'error') {
      entry.reject(new Error(msg.error || 'Worker 建模异常'));
    } else {
      entry.resolve(msg);
    }
  };
  w.onerror = err => {
    const msg = err && err.message ? err.message : 'Worker 运行异常';
    for (const [, entry] of workerPending.entries()) {
      entry.reject(new Error(msg));
    }
    workerPending.clear();
    workerInstance = null;
  };
  workerInstance = w;
  return workerInstance;
}

function postWorkerRequest(payload, onProgress) {
  const w = getOrCreateWorker();
  if (!w) return Promise.reject(new Error('当前环境不支持 Web Worker'));
  const id = ++workerReqId;
  return new Promise((resolve, reject) => {
    workerPending.set(id, { resolve, reject, onProgress });
    w.postMessage({ ...payload, id });
  });
}

/**
 * 在 Web Worker 中异步执行 Plant 3D 脚本并返回零拷贝网格数据
 */
export async function runScriptInWorker(pyCode, params = {}, onProgress = null, deflection = 0.5) {
  const res = await postWorkerRequest(
    { type: 'run', pyCode, params, deflection },
    onProgress
  );
  return {
    success: Boolean(res.success),
    kernel: res.kernel || 'manifold',
    meshData: res.meshData,
    session: res.session,
    meta: res.meta,
    finalParams: res.finalParams,
    executionTimeMs: res.executionTimeMs,
    freedHandles: res.freedHandles || 0
  };
}

/**
 * 异步初始化几何内核（兼容既有 initOpenCascade 调用名）
 * - 默认加载 Manifold-3D WASM（浏览器中优先初始化 Web Worker，Node 中直接初始化主模块）
 * - 指定 ?kernel=occ 或 options.kernel='occ' 时动态加载 libcascade OCCT-WASM
 */
export async function initOpenCascade(onProgress, options = {}) {
  if (options && options.kernel) {
    const req = String(options.kernel).trim().toLowerCase();
    activeKernel = (req === 'occ' || req === 'occt') ? 'occ' : 'manifold';
  } else {
    activeKernel = detectInitialKernel();
  }

  if (activeKernel === 'manifold') {
    if (typeof Worker !== 'undefined' && !options.disableWorker) {
      try {
        await postWorkerRequest({ type: 'init' }, onProgress);
        return { kernel: 'manifold', worker: true };
      } catch (err) {
        console.warn('Web Worker 初始化失败，自动回退主线程 Manifold WASM:', err);
      }
    }
    return mf.initManifold(onProgress);
  }

  // 可选降级：动态按需加载 OCCT-WASM (40.8MB)，manifold 模式下绝不触发下载
  if (oc) return oc;
  if (!ocPromise) {
    ocPromise = (async () => {
      if (onProgress) onProgress('正在加载 OpenCASCADE 降级几何内核 (WASM)...');
      const { createInstance } = await import('../public/libcascade/init.single.js');
      const instance = await createInstance({
        locateFile: (file, prefix = '') => {
          if (file.endsWith('.wasm')) {
            const url = new URL('../public/libcascade/opencascade_single.wasm', import.meta.url);
            if (typeof process !== 'undefined' && process.versions?.node && url.protocol === 'file:') {
              const p = decodeURIComponent(url.pathname);
              return process.platform === 'win32' ? p.replace(/^\/([A-Za-z]:)/, '$1') : p;
            }
            return url.href;
          }
          return `${prefix}${file}`;
        }
      });
      oc = instance;
      return oc;
    })();
  }
  return ocPromise;
}

export const initKernel = initOpenCascade;

export function getOC() {
  if (activeKernel === 'manifold') {
    return mf.getManifoldWasm();
  }
  if (!oc) throw new Error('OpenCASCADE 内核尚未初始化完成，请稍候！');
  return oc;
}

// ============================================================================
// OCCT 降级路径辅助（仅 ?kernel=occ 使用）
// ============================================================================

function makePointVec(arr) {
  const v = [Number(arr[0] || 0), Number(arr[1] || 0), Number(arr[2] || 0)];
  v.x = () => v[0];
  v.y = () => v[1];
  v.z = () => v[2];
  return v;
}

class LegacyOccSession {
  constructor() {
    this.bodies = [];
    this.ports = [];
    this.dimensions = [];
    this.grips = this.dimensions;
    this.endpoints = null;
    this.color = null;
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
  setColor(color) { this.color = color; }
  getActiveBodies() { return this.bodies.filter(b => !b.erased && b.shape && !b.shape.IsNull()); }
  getMergedShape() {
    const active = this.getActiveBodies();
    if (active.length === 0) return null;
    if (active.length === 1) return active[0].shape;
    let res = active[0].shape;
    for (let i = 1; i < active.length; i++) res = fuseShapes(res, active[i].shape);
    return res;
  }
  dispose() { return 0; }
}

class LegacyOccBody {
  constructor(session, shape, params = {}) {
    this.session = session;
    this.shape = shape;
    this.params = { ...params };
    this.erased = false;
    this.color = '#388bfd';
    this._local_points = [];
    this._comp_points = [];
    if (session && session.bodies) session.bodies.push(this);
  }
  addPoint(pt, dir = [1, 0, 0]) {
    this._local_points.push([[Number(pt[0]), Number(pt[1]), Number(pt[2])], [Number(dir[0]), Number(dir[1]), Number(dir[2])]]);
    return this;
  }
  pointAt(index = 0) {
    const i = Number(index) || 0;
    const pts = this._local_points.length ? this._local_points : this._comp_points;
    return i >= 0 && i < pts.length ? makePointVec(pts[i][0]) : makePointVec([0, 0, 0]);
  }
  directionAt(index = 0) {
    const i = Number(index) || 0;
    const pts = this._local_points.length ? this._local_points : this._comp_points;
    return i >= 0 && i < pts.length ? makePointVec(pts[i][1]) : makePointVec([1, 0, 0]);
  }
  rotateX(deg) {
    if (this.erased || !this.shape || Math.abs(deg) < 1e-6) return this;
    const rad = (deg * Math.PI) / 180.0;
    const trsf = new oc.gp_Trsf();
    trsf.SetRotation(new oc.gp_Ax1(new oc.gp_Pnt(0, 0, 0), new oc.gp_Dir(1, 0, 0)), rad);
    this.shape = new oc.BRepBuilderAPI_Transform(this.shape, trsf, true).Shape();
    return this;
  }
  rotateY(deg) {
    if (this.erased || !this.shape || Math.abs(deg) < 1e-6) return this;
    const rad = (deg * Math.PI) / 180.0;
    const trsf = new oc.gp_Trsf();
    trsf.SetRotation(new oc.gp_Ax1(new oc.gp_Pnt(0, 0, 0), new oc.gp_Dir(0, 1, 0)), rad);
    this.shape = new oc.BRepBuilderAPI_Transform(this.shape, trsf, true).Shape();
    return this;
  }
  rotateZ(deg) {
    if (this.erased || !this.shape || Math.abs(deg) < 1e-6) return this;
    const rad = (deg * Math.PI) / 180.0;
    const trsf = new oc.gp_Trsf();
    trsf.SetRotation(new oc.gp_Ax1(new oc.gp_Pnt(0, 0, 0), new oc.gp_Dir(0, 0, 1)), rad);
    this.shape = new oc.BRepBuilderAPI_Transform(this.shape, trsf, true).Shape();
    return this;
  }
  translate(dx, dy = 0, dz = 0) {
    if (this.erased || !this.shape) return this;
    let x = 0, y = 0, z = 0;
    if (Array.isArray(dx) || (typeof dx === 'object' && dx !== null && 0 in dx)) {
      x = Number(dx[0] || 0); y = Number(dx[1] || 0); z = Number(dx[2] || 0);
    } else {
      x = Number(dx || 0); y = Number(dy || 0); z = Number(dz || 0);
    }
    if (Math.abs(x) < 1e-6 && Math.abs(y) < 1e-6 && Math.abs(z) < 1e-6) return this;
    const trsf = new oc.gp_Trsf();
    trsf.SetTranslation(new oc.gp_Vec(x, y, z));
    this.shape = new oc.BRepBuilderAPI_Transform(this.shape, trsf, true).Shape();
    return this;
  }
  scale(factor) {
    if (this.erased || !this.shape || Math.abs(factor - 1.0) < 1e-6) return this;
    const trsf = new oc.gp_Trsf();
    trsf.SetScale(new oc.gp_Pnt(0, 0, 0), Number(factor));
    this.shape = new oc.BRepBuilderAPI_Transform(this.shape, trsf, true).Shape();
    return this;
  }
  scaleXYZ(sx, sy, sz) {
    if (this.erased || !this.shape) return this;
    if (Math.abs(sx - sy) < 1e-6 && Math.abs(sy - sz) < 1e-6) return this.scale(sx);
    const g = new oc.gp_GTrsf();
    g.SetVectorialPart(new oc.gp_Mat(Number(sx), 0, 0, 0, Number(sy), 0, 0, 0, Number(sz)));
    this.shape = new oc.BRepBuilderAPI_GTransform(this.shape, g, true).Shape();
    return this;
  }
  uniteWith(other) {
    if (this.erased || !this.shape) return this;
    const o = other instanceof LegacyOccBody ? other.shape : other;
    if (!o || o.IsNull()) return this;
    this.shape = fuseShapes(this.shape, o);
    return this;
  }
  subtractFrom(other) {
    if (this.erased || !this.shape) return this;
    const o = other instanceof LegacyOccBody ? other.shape : other;
    if (!o || o.IsNull()) return this;
    this.shape = cutShapes(this.shape, o);
    return this;
  }
  intersectWith(other) {
    if (this.erased || !this.shape) return this;
    const o = other instanceof LegacyOccBody ? other.shape : other;
    if (!o || o.IsNull()) return this;
    this.shape = commonShapes(this.shape, o);
    return this;
  }
  erase() { this.erased = true; return this; }
  setColor(hex) { this.color = hex; return this; }
}

// ============================================================================
// 统一导出类与原语（默认 Manifold-3D，?kernel=occ 切回 OCCT）
// ============================================================================

export class OccSession extends mf.OccSession {
  constructor() {
    if (activeKernel === 'occ') {
      return new LegacyOccSession();
    }
    super();
  }
}

export class OccBody extends mf.OccBody {
  constructor(session, shape, params = {}) {
    if (activeKernel === 'occ') {
      return new LegacyOccBody(session, shape, params);
    }
    super(session, shape, params);
  }
}

export { SessionScope, ManifoldShape, loftCrossSections, ROUNDRECT, isDegenerateFullOdBoreCut } from './manifold_kernel.js';

export function fuseShapes(s1, s2) {
  if (activeKernel === 'manifold' || s1 instanceof mf.ManifoldShape) {
    return mf.fuseShapes(s1, s2);
  }
  const fuse = new oc.BRepAlgoAPI_Fuse(s1, s2);
  fuse.Build();
  return fuse.IsDone() ? fuse.Shape() : s1;
}

export function cutShapes(s1, s2) {
  if (activeKernel === 'manifold' || s1 instanceof mf.ManifoldShape) {
    return mf.cutShapes(s1, s2);
  }
  const cut = new oc.BRepAlgoAPI_Cut(s1, s2);
  cut.Build();
  return cut.IsDone() ? cut.Shape() : s1;
}

export function commonShapes(s1, s2) {
  if (activeKernel === 'manifold' || s1 instanceof mf.ManifoldShape) {
    return mf.commonShapes(s1, s2);
  }
  const common = new oc.BRepAlgoAPI_Common(s1, s2);
  common.Build();
  return common.IsDone() ? common.Shape() : s1;
}

export function BOX(s, L = 100.0, W = 100.0, H = 100.0, kw = {}) {
  if (activeKernel === 'manifold') return mf.BOX(s, L, W, H, kw);
  if (typeof L === 'object' && L !== null) { kw = L; L = kw.L; W = kw.W; H = kw.H; }
  const lVal = Math.max(1e-3, Number(L ?? 100.0));
  const wVal = Math.max(1e-3, Number(W ?? 100.0));
  const hVal = Math.max(1e-3, Number(H ?? 100.0));
  const shape = new oc.BRepPrimAPI_MakeBox(
    new oc.gp_Pnt(-hVal / 2.0, -lVal / 2.0, -wVal / 2.0),
    new oc.gp_Pnt(hVal / 2.0, lVal / 2.0, wVal / 2.0)
  ).Shape();
  return new LegacyOccBody(s, shape, { L: lVal, W: wVal, H: hVal });
}

export function CORNERBOX(s, ...args) {
  if (activeKernel === 'manifold') return mf.CORNERBOX(s, ...args);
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
  return BOX(s, L, W, H).rotateX(-90).rotateY(-90).translate([L / 2.0, W / 2.0, H / 2.0]);
}

export function CYLINDER(s, ...args) {
  if (activeKernel === 'manifold') return mf.CYLINDER(s, ...args);
  let R = 0, R1 = 0, R2 = 0, H = 0, O = 0, kw = {};
  if (args.length > 0 && typeof args[args.length - 1] === 'object' && !Array.isArray(args[args.length - 1])) kw = args.pop();
  if (args.length === 2) { R = Number(args[0]); H = Number(args[1]); }
  else if (args.length === 3) { R = Number(args[0]); H = Number(args[1]); O = Number(args[2]); }
  else if (args.length >= 4) { R1 = Number(args[0]); R2 = Number(args[1]); H = Number(args[2]); O = Number(args[3]); }
  if (kw.R !== undefined) R = Number(kw.R);
  if (kw.R1 !== undefined) R1 = Number(kw.R1);
  if (kw.H !== undefined) H = Number(kw.H);
  if (kw.O !== undefined) O = Number(kw.O);
  if (R <= 0 && R1 > 0) R = R1;
  R = Math.max(1e-3, R); H = Math.max(1e-3, H); O = Math.max(0, O);
  const ax = new oc.gp_Ax2(new oc.gp_Pnt(0, 0, 0), new oc.gp_Dir(0, 0, 1));
  let shape = new oc.BRepPrimAPI_MakeCylinder(ax, R, H).Shape();
  if (O > 1e-4 && O < R - 1e-4) {
    const bore = new oc.BRepPrimAPI_MakeCylinder(new oc.gp_Ax2(new oc.gp_Pnt(0, 0, -0.5), new oc.gp_Dir(0, 0, 1)), O, H + 1.0).Shape();
    shape = cutShapes(shape, bore);
  }
  return new LegacyOccBody(s, shape, { R, H, O });
}

export function CONE(s, R1 = 50.0, R2 = 25.0, H = 100.0, E = 0.0, kw = {}) {
  if (activeKernel === 'manifold') return mf.CONE(s, R1, R2, H, E, kw);
  if (typeof R1 === 'object') { kw = R1; R1 = kw.R1; R2 = kw.R2; H = kw.H; E = kw.E; }
  let r1Val = Math.max(0.0, Number(R1 ?? 50.0));
  const r2Val = Math.max(0.0, Number(R2 ?? 25.0));
  const hVal = Math.max(1e-3, Number(H ?? 100.0));
  const eVal = Number(E ?? 0.0);
  if (r1Val < 1e-4 && r2Val < 1e-4) r1Val = 1e-3;
  const ax = new oc.gp_Ax2(new oc.gp_Pnt(0, 0, 0), new oc.gp_Dir(0, 0, 1));
  let shape;
  if (Math.abs(eVal) > 1e-4) {
    const wb = new oc.BRepBuilderAPI_MakeWire(new oc.BRepBuilderAPI_MakeEdge(new oc.gp_Circ(ax, Math.max(0.05, r1Val))).Edge()).Wire();
    const wt = new oc.BRepBuilderAPI_MakeWire(new oc.BRepBuilderAPI_MakeEdge(new oc.gp_Circ(new oc.gp_Ax2(new oc.gp_Pnt(eVal, 0, hVal), new oc.gp_Dir(0, 0, 1)), Math.max(0.05, r2Val))).Edge()).Wire();
    const loft = new oc.BRepOffsetAPI_ThruSections(true, true);
    loft.AddWire(wb); loft.AddWire(wt); loft.Build();
    shape = loft.Shape();
  } else if (Math.abs(r1Val - r2Val) < 1e-4) {
    shape = new oc.BRepPrimAPI_MakeCylinder(ax, Math.max(r1Val, 1e-3), hVal).Shape();
  } else {
    shape = new oc.BRepPrimAPI_MakeCone(ax, r1Val, r2Val, hVal).Shape();
  }
  return new LegacyOccBody(s, shape, { R1: r1Val, R2: r2Val, H: hVal, E: eVal });
}

export function TORUS(s, R1 = 100.0, R2 = 15.0, kw = {}) {
  if (activeKernel === 'manifold') return mf.TORUS(s, R1, R2, kw);
  if (typeof R1 === 'object') { kw = R1; R1 = kw.R1; R2 = kw.R2; }
  let r1Val = Math.max(1e-3, Number(R1 ?? 100.0));
  const r2Val = Math.max(1e-3, Number(R2 ?? 15.0));
  if (r1Val <= r2Val) r1Val = r2Val + 1e-3;
  const shape = new oc.BRepPrimAPI_MakeTorus(new oc.gp_Ax2(new oc.gp_Pnt(0, 0, 0), new oc.gp_Dir(0, 0, 1)), r1Val, r2Val).Shape();
  return new LegacyOccBody(s, shape, { R1: r1Val, R2: r2Val });
}

export function ARC3D2(s, D = 25.0, D2 = 0.0, R = 100.0, A = 90.0, kw = {}) {
  if (activeKernel === 'manifold') return mf.ARC3D2(s, D, D2, R, A, kw);
  if (typeof D === 'object') { kw = D; D = kw.D; D2 = kw.D2; R = kw.R; A = kw.A; }
  const r1 = Math.max(1e-3, Number(D ?? 25.0));
  const r2 = D2 && Number(D2) > 1e-4 ? Number(D2) : r1;
  const rMajor = Math.max(Math.max(r1, r2) + 1e-3, Number(R ?? 100.0));
  const angleDeg = Math.max(1.0, Math.min(180.0, Number(A ?? 90.0)));
  const rad = (angleDeg * Math.PI) / 180.0;
  const cx = Math.abs(angleDeg - 180.0) < 1e-4 ? rMajor : rMajor * Math.tan(rad / 2.0);
  const cy = rMajor;
  const startAng = (-90.0 - angleDeg) * (Math.PI / 180.0);
  const vx = new oc.gp_Dir(Math.cos(startAng), Math.sin(startAng), 0.0);
  const ax = new oc.gp_Ax2(new oc.gp_Pnt(cx, cy, 0.0), new oc.gp_Dir(0.0, 0.0, 1.0), vx);
  const shape = new oc.BRepPrimAPI_MakeTorus(ax, rMajor, r1, rad).Shape();
  const body = new LegacyOccBody(s, shape, { D: r1, D2: r2, R: rMajor, A: angleDeg });
  const mX = Math.abs(angleDeg - 180.0) < 1e-4 ? rMajor : rMajor * Math.tan(rad / 2.0);
  body.addPoint([mX, 0.0, 0.0], [1.0, 0.0, 0.0]);
  if (Math.abs(angleDeg - 180.0) < 1e-4) {
    body.addPoint([rMajor, 2.0 * rMajor, 0.0], [1.0, 0.0, 0.0]);
  } else {
    body.addPoint([-mX * Math.cos(rad), mX * Math.sin(rad), 0.0], [-Math.cos(rad), Math.sin(rad), 0.0]);
  }
  return body;
}

export function ARC3D(s, ...args) {
  if (activeKernel === 'manifold') return mf.ARC3D(s, ...args);
  const [D = 25.0, R = 100.0, A = 90.0, kw = {}] = args;
  if (typeof D === 'object' && D !== null) return ARC3D2(s, D.D, D.D, D.R, D.A);
  return ARC3D2(s, D, D, R, A, kw);
}

export function ARC3DS(s, ...args) {
  if (activeKernel === 'manifold') return mf.ARC3DS(s, ...args);
  const [D = 25.0, R = 100.0, A = 90.0, _S = 3, kw = {}] = args;
  if (typeof D === 'object' && D !== null) return ARC3D2(s, D.D, D.D2 ?? D.D, D.R, D.A);
  return ARC3D2(s, D, D, R, A, kw);
}

export function NUT_BOLT_HEAD_6_001(s, W = 12.0, H = 6.0, kw = {}) {
  if (activeKernel === 'manifold') return mf.NUT_BOLT_HEAD_6_001(s, W, H, kw);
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
  if (activeKernel === 'manifold') return mf.PYRAMID(s, L, W, H, HT, kw);
  if (typeof L === 'object' && L !== null) { kw = L; L = kw.L; W = kw.W; H = kw.H; HT = kw.HT; }
  const lVal = Math.max(1e-3, Number(L ?? 100.0));
  const wVal = Math.max(1e-3, Number(W ?? 100.0));
  const hVal = Math.max(1e-3, Number(H ?? 100.0));
  const htVal = Number(HT ?? 0.0);
  const ratio = htVal > hVal + 1e-3 ? Math.max(0.05, 1.0 - hVal / htVal) : 0.05;
  const makeRectWire = (lx, wy, z) => {
    const poly = new oc.BRepBuilderAPI_MakePolygon();
    poly.Add(new oc.gp_Pnt(-lx / 2, -wy / 2, z));
    poly.Add(new oc.gp_Pnt(lx / 2, -wy / 2, z));
    poly.Add(new oc.gp_Pnt(lx / 2, wy / 2, z));
    poly.Add(new oc.gp_Pnt(-lx / 2, wy / 2, z));
    poly.Close();
    return poly.Wire();
  };
  const loft = new oc.BRepOffsetAPI_ThruSections(true, true);
  loft.AddWire(makeRectWire(lVal, wVal, 0.0));
  loft.AddWire(makeRectWire(lVal * ratio, wVal * ratio, hVal));
  loft.Build();
  return new LegacyOccBody(s, loft.Shape(), { L: lVal, W: wVal, H: hVal });
}

export function CSTE_L(s, W = 50.0, H = 50.0, T = 5.0, L = 300.0, kw = {}) {
  if (activeKernel === 'manifold') return mf.CSTE_L(s, W, H, T, L, kw);
  if (typeof W === 'object' && W !== null) { kw = W; W = kw.W; H = kw.H; T = kw.T; L = kw.L; }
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
  if (activeKernel === 'manifold') return mf.CSTE_U(s, W, H, T, L, kw);
  if (typeof W === 'object' && W !== null) { kw = W; W = kw.W; H = kw.H; T = kw.T; L = kw.L; }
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
  if (activeKernel === 'manifold') return mf.SPHERE(s, R, kw);
  if (typeof R === 'object') { kw = R; R = kw.R; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const shape = new oc.BRepPrimAPI_MakeSphere(new oc.gp_Pnt(0, 0, 0), rVal).Shape();
  return new LegacyOccBody(s, shape, { R: rVal, H: 2.0 * rVal });
}

export function HALFSPHERE(s, R = 50.0, kw = {}) {
  if (activeKernel === 'manifold') return mf.HALFSPHERE(s, R, kw);
  if (typeof R === 'object') { kw = R; R = kw.R; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const shape = new oc.BRepPrimAPI_MakeSphere(new oc.gp_Pnt(0, 0, 0), rVal, 0.0, Math.PI / 2.0).Shape();
  return new LegacyOccBody(s, shape, { R: rVal, H: rVal });
}

export function ELLIPSOIDHEAD(s, R = 50.0, H = null, kw = {}) {
  if (activeKernel === 'manifold') return mf.ELLIPSOIDHEAD(s, R, H, kw);
  if (typeof R === 'object') { kw = R; R = kw.R; H = kw.H; }
  const rVal = Math.max(1e-3, Number(R ?? 50.0));
  const hReal = H !== null && Number(H) > 0 ? Number(H) : rVal * 0.5;
  const body = HALFSPHERE(s, rVal);
  const scaleZ = hReal / rVal;
  if (Math.abs(scaleZ - 1.0) > 1e-4) body.scaleXYZ(1.0, 1.0, scaleZ);
  body.params = { R: rVal, H: hReal };
  return body;
}

export function meshShape(shape, deflection = 0.5) {
  if (!shape || shape.IsNull()) return null;
  if (activeKernel === 'manifold' || shape instanceof mf.ManifoldShape) {
    return mf.meshShape(shape, deflection);
  }
  new oc.BRepMesh_IncrementalMesh(shape, deflection, false, 0.5, false);
  const vertices = [];
  const indices = [];
  let faceCount = 0, triangleCount = 0;
  let minX = Infinity, minY = Infinity, minZ = Infinity;
  let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
  const exp = new oc.TopExp_Explorer(shape, oc.TopAbs_ShapeEnum.TopAbs_FACE, oc.TopAbs_ShapeEnum.TopAbs_SHAPE);
  while (exp.More()) {
    const face = oc.TopoDS.Face(exp.Current());
    const loc = new oc.TopLoc_Location();
    const tri = oc.BRep_Tool.Triangulation(face, loc, 0);
    if (tri) {
      faceCount++;
      const nbNodes = tri.NbNodes(), nbTriangles = tri.NbTriangles();
      const isReversed = face.Orientation() === 'TopAbs_REVERSED';
      const trsf = loc.Transformation(), hasTrsf = !loc.IsIdentity();
      const baseVertexIndex = vertices.length / 3;
      for (let i = 1; i <= nbNodes; i++) {
        let p = tri.Node(i);
        if (hasTrsf) p = p.Transformed(trsf);
        const px = p.X(), py = p.Y(), pz = p.Z();
        vertices.push(px, py, pz);
        if (px < minX) minX = px; if (py < minY) minY = py; if (pz < minZ) minZ = pz;
        if (px > maxX) maxX = px; if (py > maxY) maxY = py; if (pz > maxZ) maxZ = pz;
      }
      for (let i = 1; i <= nbTriangles; i++) {
        const t = tri.Triangle(i);
        const idx1 = baseVertexIndex + (t.Value(1) - 1);
        const idx2 = baseVertexIndex + (t.Value(2) - 1);
        const idx3 = baseVertexIndex + (t.Value(3) - 1);
        if (isReversed) indices.push(idx1, idx3, idx2);
        else indices.push(idx1, idx2, idx3);
        triangleCount++;
      }
    }
    exp.Next();
  }
  if (vertices.length === 0) return null;
  return {
    positions: new Float32Array(vertices),
    indices: new Uint32Array(indices),
    bbox: {
      min: [minX, minY, minZ], max: [maxX, maxY, maxZ],
      size: [maxX - minX, maxY - minY, maxZ - minZ],
      center: [(minX + maxX) / 2, (minY + maxY) / 2, (minZ + maxZ) / 2]
    },
    faceCount,
    triangleCount
  };
}

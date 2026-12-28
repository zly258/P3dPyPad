// -*- coding: utf-8 -*-
/**
 * AutoCAD Plant 3D 核心几何造型内核统一入口 —— Manifold-3D WASM 单内核。
 *
 * 彻底化改造：旧的 OCCT-WASM(libcascade, 40.8MB) 兜底路径与 `?kernel=occ` /
 * `P3D_WEB_KERNEL=occ` 切换已全部移除。几何造型统一由轻量 Manifold-3D WASM
 * (~0.6MB) + Web Worker 完成；跨内核几何对等性以数值包围盒(bbox)判定，
 * 不再产出/比对 iso 位图。
 *
 * 本文件是 manifold_kernel.js 的统一门面：保留既有导出名
 * (initOpenCascade / getActiveKernel / meshShape / runScriptInWorker / 各原语 /
 *  ManifoldSession / ManifoldBody / 布尔) 以兼容 app.js、transpiler.js 与既有测试。
 */

import * as mf from './manifold_kernel.js';

// Web Worker 客户端管理（浏览器环境启用；Node 无 Worker 时自动回退主线程）
let workerInstance = null;
let workerReqId = 0;
const workerPending = new Map();

function getOrCreateWorker() {
  if (workerInstance) return workerInstance;
  if (typeof Worker === 'undefined') return null;
  const w = new Worker(new URL('./kernel.worker.js?v=20261225_01', import.meta.url), { type: 'module' });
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
 * 在 Web Worker 中异步执行 Plant 3D 脚本并返回零拷贝网格数据。
 */
export async function runScriptInWorker(pyCode, params = {}, onProgress = null, deflection = 0.5) {
  const res = await postWorkerRequest(
    { type: 'run', pyCode, params, deflection },
    onProgress
  );
  return {
    success: Boolean(res.success),
    kernel: 'manifold',
    meshData: res.meshData,
    meshes: res.meshes || [],
    session: res.session,
    meta: res.meta,
    finalParams: res.finalParams,
    executionTimeMs: res.executionTimeMs,
    freedHandles: res.freedHandles || 0
  };
}

/** 内核恒为 manifold（OCC 兜底已移除）。 */
export function getActiveKernel() {
  return 'manifold';
}

/**
 * 初始化几何内核（保留 initOpenCascade 调用名以兼容既有调用方）。
 * 浏览器中优先初始化 Web Worker；Node 环境直接初始化主模块。
 */
export async function initOpenCascade(onProgress, options = {}) {
  if (typeof Worker !== 'undefined' && !(options && options.disableWorker)) {
    try {
      await postWorkerRequest({ type: 'init' }, onProgress);
      return { kernel: 'manifold', worker: true };
    } catch (err) {
      console.warn('Web Worker 初始化失败，自动回退主线程 Manifold WASM:', err);
    }
  }
  return mf.initManifold(onProgress);
}

export const initKernel = initOpenCascade;

/** 返回底层 Manifold WASM 实例（保留 getOC 名以兼容既有调用方）。 */
export function getOC() {
  return mf.getManifoldWasm();
}

// ============================================================================
// 统一导出类与原语（全部委托 Manifold-3D）
// ============================================================================

export const ManifoldSession = mf.ManifoldSession;
export const ManifoldBody = mf.ManifoldBody;

export {
  SessionScope,
  ManifoldShape,
  loftCrossSections,
  loftRings,
  ROUNDRECT,
  isDegenerateFullOdBoreCut
} from './manifold_kernel.js';

export const fuseShapes = mf.fuseShapes;
export const fuseManyShapes = mf.fuseManyShapes;
export const cutShapes = mf.cutShapes;
export const commonShapes = mf.commonShapes;
export const finalizeShape = mf.finalizeShape;

export const BOX = mf.BOX;
export const CORNERBOX = mf.CORNERBOX;
export const CYLINDER = mf.CYLINDER;
export const CONE = mf.CONE;
export const TORUS = mf.TORUS;
export const ARC3D = mf.ARC3D;
export const ARC3D2 = mf.ARC3D2;
export const ARC3DS = mf.ARC3DS;
export const NUT_BOLT_HEAD_6_001 = mf.NUT_BOLT_HEAD_6_001;
export const PYRAMID = mf.PYRAMID;
export const CSTE_L = mf.CSTE_L;
export const CSTE_U = mf.CSTE_U;
export const SPHERE = mf.SPHERE;
export const HALFSPHERE = mf.HALFSPHERE;
export const ELLIPSOIDHEAD = mf.ELLIPSOIDHEAD;
export const ELLIPSOIDHEAD2 = mf.ELLIPSOIDHEAD2;
export const TORISPHERICHEAD = mf.TORISPHERICHEAD;
export const TORISPHERICHEAD2 = mf.TORISPHERICHEAD2;
export const TORISPHERICHEADH = mf.TORISPHERICHEADH;
export const SPHERESEGMENT = mf.SPHERESEGMENT;
export const ELLIPSOIDSEGMENT = mf.ELLIPSOIDSEGMENT;
export const ELLIPSE = mf.ELLIPSE;
export const LOFT = mf.LOFT;
export const PIPE = mf.PIPE;
export const CON_OF = mf.CON_OF;
export const CON_OM = mf.CON_OM;
export const CON_MJ = mf.CON_MJ;
export const CON_PL = mf.CON_PL;
export const CSTE_H = mf.CSTE_H;
export const CSTE_I = mf.CSTE_I;
export const CSTE_T = mf.CSTE_T;
export const CSTE_C = mf.CSTE_C;
export const CSTE_O = mf.CSTE_O;
export const CSTE_CIRC = mf.CSTE_CIRC;
export const CSTE_RECT = mf.CSTE_RECT;
export const CSTE_R = mf.CSTE_R;
export const CSTE_F = mf.CSTE_F;
export const CSTE_Z = mf.CSTE_Z;
export const CADAPT_SQ2RO = mf.CADAPT_SQ2RO;
export const CADAPT_SQ2SQ = mf.CADAPT_SQ2SQ;
export const CNUT6_001 = mf.CNUT6_001;
export const CBOLT6_001 = mf.CBOLT6_001;
export const CBOLT_001 = mf.CBOLT_001;
export const NUT = mf.NUT;
export const BOLT = mf.BOLT;
export const meshShape = mf.meshShape;

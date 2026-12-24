// -*- coding: utf-8 -*-
/**
 * P3dPyPad Web — Manifold-3D 几何建模 Web Worker
 * 将脚本转译、Manifold WASM 实体布尔运算与网格提取全部移出主线程，
 * 通过 Transferable (Float32Array / Uint32Array) 零拷贝回传 Three.js 渲染数据，
 * 每次执行结束后通过 session.dispose() 集中释放 WASM 句柄。
 */

import * as manifoldKernel from './manifold_kernel.js';
import { runPlant3dScript } from './transpiler.js';

let initialized = false;

/** 多颜色实体分组时聚合统计信息（包围盒/面数/体积），供主线程状态栏使用。 */
function aggregateMeshData(meshes) {
  const valid = (meshes || []).map(m => m && m.meshData).filter(Boolean);
  if (valid.length === 0) return null;
  if (valid.length === 1) return valid[0];
  let faceCount = 0;
  let triangleCount = 0;
  let volume = 0;
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  for (const md of valid) {
    faceCount += md.faceCount || 0;
    triangleCount += md.triangleCount || 0;
    volume += md.volume || 0;
    if (md.bbox && md.bbox.min && md.bbox.max) {
      for (let i = 0; i < 3; i++) {
        min[i] = Math.min(min[i], md.bbox.min[i]);
        max[i] = Math.max(max[i], md.bbox.max[i]);
      }
    }
  }
  const size = [max[0] - min[0], max[1] - min[1], max[2] - min[2]];
  return {
    positions: null,
    normals: null,
    indices: null,
    bbox: {
      min, max, size,
      center: [(min[0] + max[0]) / 2, (min[1] + max[1]) / 2, (min[2] + max[2]) / 2]
    },
    faceCount,
    triangleCount,
    volume
  };
}

self.onmessage = async event => {
  const msg = event.data || {};
  const { id, type } = msg;

  try {
    if (type === 'init') {
      await manifoldKernel.initManifold(progress => {
        self.postMessage({ id, type: 'progress', message: progress });
      });
      initialized = true;
      self.postMessage({ id, type: 'ready', kernel: 'manifold' });
      return;
    }

    if (type === 'run') {
      if (!initialized) {
        await manifoldKernel.initManifold(progress => {
          self.postMessage({ id, type: 'progress', message: progress });
        });
        initialized = true;
      }

      const { pyCode, params, deflection = 0.5 } = msg;
      const res = await runPlant3dScript(pyCode, params || {}, manifoldKernel);
      let meshData = null;
      let meshes = [];
      let freedHandles = 0;

      try {
        if (res.success && res.shape) {
          const groups = Array.isArray(res.coloredShapes) && res.coloredShapes.length
            ? res.coloredShapes
            : [{ color: res.session ? res.session.color : null, shape: res.shape }];
          if (groups.length === 1) {
            const md = manifoldKernel.meshShape(groups[0].shape, deflection);
            meshData = md;
            if (md) meshes = [{ color: groups[0].color || null, meshData: md }];
          } else {
            for (const g of groups) {
              const md = manifoldKernel.meshShape(g.shape, deflection);
              if (md) meshes.push({ color: g.color || null, meshData: md });
            }
            meshData = aggregateMeshData(meshes);
          }
        }
      } finally {
        if (res.session && typeof res.session.dispose === 'function') {
          freedHandles = res.session.dispose();
        }
      }

      if (!res.success || !meshData) {
        self.postMessage({
          id,
          type: 'error',
          error: '脚本执行后未产生有效的实体模型！'
        });
        return;
      }

      const payload = {
        id,
        type: 'result',
        success: true,
        kernel: 'manifold',
        meshData,
        meshes,
        session: {
          ports: res.session ? res.session.ports : [],
          dimensions: res.session ? res.session.dimensions : [],
          endpoints: res.session ? res.session.endpoints : null,
          color: res.session ? res.session.color : null
        },
        meta: res.meta,
        finalParams: res.finalParams,
        executionTimeMs: res.executionTimeMs,
        freedHandles
      };

      const transferables = new Set();
      for (const item of meshes) {
        const md = item.meshData;
        if (md.positions?.buffer) transferables.add(md.positions.buffer);
        if (md.normals?.buffer) transferables.add(md.normals.buffer);
        if (md.indices?.buffer) transferables.add(md.indices.buffer);
      }
      if (meshData) {
        if (meshData.positions?.buffer) transferables.add(meshData.positions.buffer);
        if (meshData.normals?.buffer) transferables.add(meshData.normals.buffer);
        if (meshData.indices?.buffer) transferables.add(meshData.indices.buffer);
      }
      self.postMessage(payload, Array.from(transferables));
    }
  } catch (err) {
    self.postMessage({
      id,
      type: 'error',
      error: err && err.message ? err.message : String(err)
    });
  }
};

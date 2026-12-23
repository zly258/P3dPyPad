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
      let freedHandles = 0;

      try {
        if (res.success && res.shape) {
          meshData = manifoldKernel.meshShape(res.shape, deflection);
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

      const transferables = [];
      if (meshData.positions?.buffer) transferables.push(meshData.positions.buffer);
      if (meshData.normals?.buffer) transferables.push(meshData.normals.buffer);
      if (meshData.indices?.buffer) transferables.push(meshData.indices.buffer);
      self.postMessage(payload, transferables);
    }
  } catch (err) {
    self.postMessage({
      id,
      type: 'error',
      error: err && err.message ? err.message : String(err)
    });
  }
};

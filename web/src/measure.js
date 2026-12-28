// -*- coding: utf-8 -*-
/**
 * 3D 视口交互式测量工具（点到点距离、ΔX/ΔY/ΔZ 分量、端口优先/顶点吸附与实时预览）
 * 纯计算函数零 Three.js 依赖，可直接由 Node.js 单元测试覆盖。
 */

/**
 * 计算三维两点距离、各轴分量和中点
 * @param {number[]|{x:number,y:number,z:number}} p1
 * @param {number[]|{x:number,y:number,z:number}} p2
 */
export function computeDistance3D(p1, p2) {
  const a = Array.isArray(p1) ? p1 : [Number(p1?.x || 0), Number(p1?.y || 0), Number(p1?.z || 0)];
  const b = Array.isArray(p2) ? p2 : [Number(p2?.x || 0), Number(p2?.y || 0), Number(p2?.z || 0)];
  const dx = Number(b[0]) - Number(a[0]);
  const dy = Number(b[1]) - Number(a[1]);
  const dz = Number(b[2]) - Number(a[2]);
  const distance = Math.hypot(dx, dy, dz);
  const mid = [
    (Number(a[0]) + Number(b[0])) / 2,
    (Number(a[1]) + Number(b[1])) / 2,
    (Number(a[2]) + Number(b[2])) / 2
  ];
  return { distance, dx, dy, dz, mid };
}

/**
 * 格式化测量浮层标签文本
 */
export function formatMeasurementLabel(measurement, decimals = 1) {
  const d = Number(measurement?.distance || 0).toFixed(decimals);
  const dx = Math.abs(Number(measurement?.dx || 0)).toFixed(decimals);
  const dy = Math.abs(Number(measurement?.dy || 0)).toFixed(decimals);
  const dz = Math.abs(Number(measurement?.dz || 0)).toFixed(decimals);
  return `${d} mm (ΔX ${dx} · ΔY ${dy} · ΔZ ${dz})`;
}

/**
 * 格式化吸附命中类型提示
 */
export function formatSnapStatus(kind = 'surface', lang = 'zh') {
  const isEn = lang === 'en';
  if (kind === 'port') return isEn ? 'Snapped: Port' : '已吸附: 端口';
  if (kind === 'vertex') return isEn ? 'Snapped: Vertex' : '已吸附: 顶点';
  return isEn ? 'Surface' : '表面';
}

/**
 * 屏幕空间最近点吸附（严格优先级：端口 port > 顶点 vertex > 表面 surface）
 * @param {number[]} hitPoint 射线命中点 [x,y,z]
 * @param {Array<{point:number[], kind?:string}>} candidates 候选吸附点
 * @param {(pt:number[])=>{x:number,y:number}|null} projectFn 将 3D 点投影到屏幕像素坐标
 * @param {number} thresholdPx 像素阈值（默认 10px）
 */
export function findSnapPoint(hitPoint, candidates, projectFn, thresholdPx = 10) {
  if (!hitPoint || !Array.isArray(candidates) || candidates.length === 0 || typeof projectFn !== 'function') {
    return { point: hitPoint ? [...hitPoint] : hitPoint, snapped: false, kind: 'surface', distPx: Infinity };
  }
  const hitScreen = projectFn(hitPoint);
  if (!hitScreen) {
    return { point: [...hitPoint], snapped: false, kind: 'surface', distPx: Infinity };
  }

  let bestPort = null;
  let bestPortDist = thresholdPx;
  let bestVertex = null;
  let bestVertexDist = thresholdPx;

  for (const cand of candidates) {
    if (!cand || !Array.isArray(cand.point)) continue;
    const sc = projectFn(cand.point);
    if (!sc) continue;
    const dist = Math.hypot(sc.x - hitScreen.x, sc.y - hitScreen.y);
    if (dist > thresholdPx) continue;
    const kind = cand.kind || 'vertex';
    if (kind === 'port') {
      if (!bestPort || dist < bestPortDist) {
        bestPortDist = dist;
        bestPort = cand;
      }
    } else {
      if (!bestVertex || dist < bestVertexDist) {
        bestVertexDist = dist;
        bestVertex = cand;
      }
    }
  }

  if (bestPort) {
    return { point: [...bestPort.point], snapped: true, kind: 'port', distPx: bestPortDist };
  }
  if (bestVertex) {
    return { point: [...bestVertex.point], snapped: true, kind: bestVertex.kind || 'vertex', distPx: bestVertexDist };
  }
  return { point: [...hitPoint], snapped: false, kind: 'surface', distPx: Infinity };
}

/**
 * 格式化包围盒尺寸信息
 */
export function formatBboxInfo(bbox, decimals = 1) {
  if (!bbox || !Array.isArray(bbox.min) || !Array.isArray(bbox.max)) return '—';
  const sx = Math.abs(Number(bbox.max[0]) - Number(bbox.min[0])).toFixed(decimals);
  const sy = Math.abs(Number(bbox.max[1]) - Number(bbox.min[1])).toFixed(decimals);
  const sz = Math.abs(Number(bbox.max[2]) - Number(bbox.min[2])).toFixed(decimals);
  return `${sx} × ${sy} × ${sz} mm`;
}

/**
 * 格式化端口列表摘要
 */
export function formatPortInfo(ports, decimals = 1) {
  if (!Array.isArray(ports) || ports.length === 0) return [];
  return ports.map((p, i) => {
    const pt = p.point || [0, 0, 0];
    const dir = p.direction || p.dir || [1, 0, 0];
    const ptStr = `(${Number(pt[0]).toFixed(decimals)}, ${Number(pt[1]).toFixed(decimals)}, ${Number(pt[2]).toFixed(decimals)})`;
    const dirStr = `(${Number(dir[0]).toFixed(1)}, ${Number(dir[1]).toFixed(1)}, ${Number(dir[2]).toFixed(1)})`;
    return `P${i + 1}: ${ptStr} → ${dirStr}`;
  });
}

const DEFAULT_HINT_TEXT = '依次点击模型上两点测量距离（自动吸附端口/顶点）· Esc 退出';
const SNAP_THRESHOLD_PX = 10;

/**
 * 3D 视口测量控制器（保持普通指针光标，支持实时悬停吸附圈/预览虚线/类型提示）
 */
export class ViewportMeasureController {
  constructor({ THREE, scene, camera, canvasEl, overlayEl, hintEl, onChange }) {
    this.THREE = THREE;
    this.scene = scene;
    this.camera = camera;
    this.canvasEl = canvasEl;
    this.overlayEl = overlayEl;
    this.hintEl = hintEl;
    this.onChange = typeof onChange === 'function' ? onChange : () => {};

    this.active = false;
    this.targetMeshes = [];
    this.portCandidates = [];
    this.pendingPoint = null;
    this.pendingMarker = null;
    this.hoverSnap = null; // { point, snapped, kind }
    this.previewLine = null;
    this.snapRingEl = null;
    this.measurements = []; // [{ id, p1, p2, distance, dx, dy, dz, mid, group, labelEl }]
    this._seq = 0;

    this.rootGroup = new THREE.Group();
    this.rootGroup.name = 'viewport_measure_group';
    this.scene.add(this.rootGroup);

    this.raycaster = new THREE.Raycaster();
    this._downPos = null;

    this._onPointerDown = this._handlePointerDown.bind(this);
    this._onPointerUp = this._handlePointerUp.bind(this);
    this._onPointerMove = this._handlePointerMove.bind(this);
    this._onPointerLeave = this._handlePointerLeave.bind(this);
    this._onKeyDown = this._handleKeyDown.bind(this);

    if (this.canvasEl) {
      this.canvasEl.addEventListener('pointerdown', this._onPointerDown);
      this.canvasEl.addEventListener('pointerup', this._onPointerUp);
      this.canvasEl.addEventListener('pointermove', this._onPointerMove);
      this.canvasEl.addEventListener('pointerleave', this._onPointerLeave);
    }
    if (typeof window !== 'undefined') {
      window.addEventListener('keydown', this._onKeyDown);
    }
  }

  isActive() {
    return this.active;
  }

  setActive(flag) {
    this.active = Boolean(flag);
    if (!this.active) {
      this._clearPending();
      this._clearHoverPreview();
    }
    if (this.hintEl) {
      this.hintEl.classList.toggle('hidden', !this.active);
      if (this.active) this.hintEl.textContent = DEFAULT_HINT_TEXT;
    }
    this.onChange(this.getState());
  }

  toggle() {
    this.setActive(!this.active);
    return this.active;
  }

  setTargets(meshes = [], ports = []) {
    this.targetMeshes = Array.isArray(meshes) ? meshes : [];
    this.portCandidates = (Array.isArray(ports) ? ports : []).map(p => ({
      point: [Number(p.point?.[0] || 0), Number(p.point?.[1] || 0), Number(p.point?.[2] || 0)],
      kind: 'port'
    }));
  }

  getState() {
    return {
      active: this.active,
      hasPending: Boolean(this.pendingPoint),
      hoverKind: this.hoverSnap ? this.hoverSnap.kind : null,
      count: this.measurements.length,
      measurements: this.measurements.map(m => ({
        id: m.id,
        p1: m.p1,
        p2: m.p2,
        distance: m.distance,
        dx: m.dx,
        dy: m.dy,
        dz: m.dz,
        label: formatMeasurementLabel(m)
      }))
    };
  }

  _clearPending() {
    this.pendingPoint = null;
    if (this.pendingMarker) {
      this.rootGroup.remove(this.pendingMarker);
      this._disposeObject(this.pendingMarker);
      this.pendingMarker = null;
    }
    this._clearPreviewLine();
  }

  _clearPreviewLine() {
    if (this.previewLine) {
      this.rootGroup.remove(this.previewLine);
      this._disposeObject(this.previewLine);
      this.previewLine = null;
    }
  }

  _clearHoverPreview() {
    this.hoverSnap = null;
    this._clearPreviewLine();
    if (this.snapRingEl && this.snapRingEl.parentNode) {
      this.snapRingEl.parentNode.removeChild(this.snapRingEl);
    }
    this.snapRingEl = null;
    if (this.active && this.hintEl) {
      this.hintEl.textContent = DEFAULT_HINT_TEXT;
    }
  }

  clearMeasurements() {
    this._clearPending();
    this._clearHoverPreview();
    for (const m of this.measurements) {
      if (m.group) {
        this.rootGroup.remove(m.group);
        this._disposeObject(m.group);
      }
      if (m.labelEl && m.labelEl.parentNode) {
        m.labelEl.parentNode.removeChild(m.labelEl);
      }
    }
    this.measurements = [];
    this.onChange(this.getState());
  }

  removeMeasurement(id) {
    const idx = this.measurements.findIndex(m => m.id === id);
    if (idx === -1) return;
    const [m] = this.measurements.splice(idx, 1);
    if (m.group) {
      this.rootGroup.remove(m.group);
      this._disposeObject(m.group);
    }
    if (m.labelEl && m.labelEl.parentNode) {
      m.labelEl.parentNode.removeChild(m.labelEl);
    }
    this.onChange(this.getState());
  }

  _disposeObject(obj) {
    if (!obj) return;
    obj.traverse?.(child => {
      if (child.geometry) child.geometry.dispose();
      if (child.material) {
        if (Array.isArray(child.material)) child.material.forEach(m => m.dispose());
        else child.material.dispose();
      }
    });
  }

  _handleKeyDown(ev) {
    if (ev.key === 'Escape' && this.active) {
      this.setActive(false);
    }
  }

  _handlePointerDown(ev) {
    if (!this.active || ev.button !== 0) return;
    this._downPos = { x: ev.clientX, y: ev.clientY };
  }

  _handlePointerUp(ev) {
    if (!this.active || ev.button !== 0 || !this._downPos) return;
    const dist = Math.hypot(ev.clientX - this._downPos.x, ev.clientY - this._downPos.y);
    this._downPos = null;
    // 拖拽超过 4px 视为 OrbitControls 旋转/平移操作，不触发拾取
    if (dist > 4) return;
    this._pickAtClientPos(ev.clientX, ev.clientY);
  }

  _handlePointerLeave() {
    if (!this.active) return;
    this._clearHoverPreview();
  }

  _handlePointerMove(ev) {
    if (!this.active) return;
    // 拖拽视角时暂停悬停标记更新
    if (ev.buttons & 1) {
      this._clearHoverPreview();
      return;
    }
    const snapped = this._raycastSnapAtClientPos(ev.clientX, ev.clientY);
    if (!snapped) {
      this._clearHoverPreview();
      return;
    }
    this.hoverSnap = snapped;
    this._renderHoverPreview(snapped);
  }

  _projectToScreen(pt) {
    if (!this.canvasEl || !this.camera) return null;
    const rect = this.canvasEl.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    const v = new this.THREE.Vector3(pt[0], pt[1], pt[2]).project(this.camera);
    if (v.z < -1 || v.z > 1) return null;
    return {
      x: (v.x * 0.5 + 0.5) * rect.width,
      y: (-v.y * 0.5 + 0.5) * rect.height
    };
  }

  _markerRadius() {
    if (!this.camera) return 3;
    const dist = this.camera.position.length();
    return Math.max(1.5, Math.min(18, dist * 0.008));
  }

  _makeEndpointMarker(pt, color = 0xf97316) {
    const r = this._markerRadius();
    const geom = new this.THREE.SphereGeometry(r, 12, 12);
    const mat = new this.THREE.MeshBasicMaterial({ color, depthTest: false });
    const mesh = new this.THREE.Mesh(geom, mat);
    mesh.position.set(pt[0], pt[1], pt[2]);
    mesh.renderOrder = 999;
    return mesh;
  }

  _raycastSnapAtClientPos(clientX, clientY) {
    if (!this.canvasEl || !this.camera || this.targetMeshes.length === 0) return null;
    const rect = this.canvasEl.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    const ndc = new this.THREE.Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1
    );
    this.raycaster.setFromCamera(ndc, this.camera);
    const hits = this.raycaster.intersectObjects(this.targetMeshes, true);
    if (!hits || hits.length === 0) return null;

    const hit = hits[0];
    const rawPt = [hit.point.x, hit.point.y, hit.point.z];

    // 收集端口 + 命中三角形顶点作为吸附候选（端口优先于顶点）
    const candidates = [...this.portCandidates];
    if (hit.face && hit.object?.geometry?.attributes?.position) {
      const posAttr = hit.object.geometry.attributes.position;
      const matW = hit.object.matrixWorld;
      for (const vi of [hit.face.a, hit.face.b, hit.face.c]) {
        const v = new this.THREE.Vector3().fromBufferAttribute(posAttr, vi).applyMatrix4(matW);
        candidates.push({ point: [v.x, v.y, v.z], kind: 'vertex' });
      }
    }

    return findSnapPoint(rawPt, candidates, pt => this._projectToScreen(pt), SNAP_THRESHOLD_PX);
  }

  _renderHoverPreview(snapped) {
    const sc = this._projectToScreen(snapped.point);
    if (this.overlayEl && typeof document !== 'undefined' && sc) {
      if (!this.snapRingEl) {
        this.snapRingEl = document.createElement('div');
        this.snapRingEl.className = 'measure-snap-ring';
        this.snapRingEl.dataset.testid = 'measure-snap-ring';
        this.overlayEl.appendChild(this.snapRingEl);
      }
      this.snapRingEl.dataset.snapKind = snapped.kind;
      this.snapRingEl.style.left = `${sc.x.toFixed(1)}px`;
      this.snapRingEl.style.top = `${sc.y.toFixed(1)}px`;
    }

    if (this.pendingPoint) {
      this._clearPreviewLine();
      const geom = new this.THREE.BufferGeometry().setFromPoints([
        new this.THREE.Vector3(this.pendingPoint[0], this.pendingPoint[1], this.pendingPoint[2]),
        new this.THREE.Vector3(snapped.point[0], snapped.point[1], snapped.point[2])
      ]);
      const mat = new this.THREE.LineDashedMaterial({
        color: 0xf97316,
        dashSize: 6,
        gapSize: 4,
        depthTest: false
      });
      const line = new this.THREE.Line(geom, mat);
      if (typeof line.computeLineDistances === 'function') line.computeLineDistances();
      line.renderOrder = 997;
      this.previewLine = line;
      this.rootGroup.add(line);
    }

    if (this.hintEl) {
      const status = formatSnapStatus(snapped.kind, 'zh');
      if (this.pendingPoint) {
        const previewStats = computeDistance3D(this.pendingPoint, snapped.point);
        this.hintEl.textContent = `${status} · 预览 ${previewStats.distance.toFixed(1)} mm · 点击确认终点 · Esc 退出`;
      } else {
        this.hintEl.textContent = `${status} · 点击确认起点 · Esc 退出`;
      }
    }
  }

  _pickAtClientPos(clientX, clientY) {
    const snapped = this._raycastSnapAtClientPos(clientX, clientY);
    if (!snapped) return;
    const picked = snapped.point;

    if (!this.pendingPoint) {
      this.pendingPoint = picked;
      this.pendingMarker = this._makeEndpointMarker(picked, 0xf97316);
      this.rootGroup.add(this.pendingMarker);
      this.onChange(this.getState());
    } else {
      const p1 = this.pendingPoint;
      const p2 = picked;
      this._clearPending();
      this.addMeasurement(p1, p2);
    }
  }

  addMeasurement(p1, p2) {
    const stats = computeDistance3D(p1, p2);
    const id = `m_${++this._seq}`;
    const group = new this.THREE.Group();

    const lineGeom = new this.THREE.BufferGeometry().setFromPoints([
      new this.THREE.Vector3(p1[0], p1[1], p1[2]),
      new this.THREE.Vector3(p2[0], p2[1], p2[2])
    ]);
    const lineMat = new this.THREE.LineBasicMaterial({ color: 0xf97316, depthTest: false });
    const line = new this.THREE.Line(lineGeom, lineMat);
    line.renderOrder = 998;
    group.add(line);
    group.add(this._makeEndpointMarker(p1, 0xea580c));
    group.add(this._makeEndpointMarker(p2, 0xea580c));
    this.rootGroup.add(group);

    let labelEl = null;
    if (this.overlayEl && typeof document !== 'undefined') {
      labelEl = document.createElement('div');
      labelEl.className = 'measure-float-label';
      labelEl.dataset.testid = 'measure-label';
      labelEl.dataset.measureId = id;
      const textSpan = document.createElement('span');
      textSpan.textContent = formatMeasurementLabel(stats);
      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'measure-float-del';
      delBtn.title = '删除此条测量';
      delBtn.textContent = '×';
      delBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        this.removeMeasurement(id);
      });
      labelEl.appendChild(textSpan);
      labelEl.appendChild(delBtn);
      this.overlayEl.appendChild(labelEl);
    }

    const record = { id, p1, p2, ...stats, group, labelEl };
    this.measurements.push(record);
    this.updateLabels();
    this.onChange(this.getState());
    return record;
  }

  updateLabels() {
    if (!this.overlayEl) return;
    for (const m of this.measurements) {
      if (!m.labelEl) continue;
      const sc = this._projectToScreen(m.mid);
      if (!sc) {
        m.labelEl.style.display = 'none';
      } else {
        m.labelEl.style.display = 'inline-flex';
        m.labelEl.style.left = `${sc.x.toFixed(1)}px`;
        m.labelEl.style.top = `${(sc.y - 12).toFixed(1)}px`;
      }
    }
    if (this.hoverSnap && this.snapRingEl) {
      const sc = this._projectToScreen(this.hoverSnap.point);
      if (sc) {
        this.snapRingEl.style.left = `${sc.x.toFixed(1)}px`;
        this.snapRingEl.style.top = `${sc.y.toFixed(1)}px`;
      }
    }
  }

  dispose() {
    this.clearMeasurements();
    if (this.canvasEl) {
      this.canvasEl.removeEventListener('pointerdown', this._onPointerDown);
      this.canvasEl.removeEventListener('pointerup', this._onPointerUp);
      this.canvasEl.removeEventListener('pointermove', this._onPointerMove);
      this.canvasEl.removeEventListener('pointerleave', this._onPointerLeave);
    }
    if (typeof window !== 'undefined') {
      window.removeEventListener('keydown', this._onKeyDown);
    }
    this.scene.remove(this.rootGroup);
  }
}

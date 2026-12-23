// -*- coding: utf-8 -*-
/**
 * 2D Canvas 左下角三维 XYZ 坐标轴指示器（纯函数，无 Three.js/DOM 硬依赖，可在 Node 无头单测）
 */

export const AXIS_GIZMO_COLORS = Object.freeze({
  X: '#d64545',
  Y: '#3a9d3a',
  Z: '#3a6fd6'
});

const WORLD_AXES = [
  { label: 'X', vec: [1, 0, 0], color: AXIS_GIZMO_COLORS.X },
  { label: 'Y', vec: [0, 1, 0], color: AXIS_GIZMO_COLORS.Y },
  { label: 'Z', vec: [0, 0, 1], color: AXIS_GIZMO_COLORS.Z }
];

/**
 * 将世界坐标轴 (+X/+Y/+Z) 按相机视图矩阵投影为屏幕方向向量。
 * 等价于 `new THREE.Vector3(ax, ay, az).transformDirection(camera.matrixWorldInverse)`。
 * 返回数组元素包含 `{ label, color, sx, sy, dx, dy, depth }`，其中 `dy = -sy`（Canvas y 向下）。
 */
export function projectAxisDirections(camera) {
  if (camera && typeof camera.updateMatrixWorld === 'function') {
    try {
      camera.updateMatrixWorld();
    } catch (_) {
      // 忽略最小 mock 对象上的异常
    }
  }
  const m = camera && camera.matrixWorldInverse;
  const e = m && m.elements;
  if (!e || e.length < 11) {
    throw new Error('camera.matrixWorldInverse.elements is required');
  }

  return WORLD_AXES.map(({ label, vec: [ax, ay, az], color }) => {
    // Three.js Matrix4 为列主序，transformDirection 取左上 3x3 乘向量并归一化
    const tx = e[0] * ax + e[4] * ay + e[8] * az;
    const ty = e[1] * ax + e[5] * ay + e[9] * az;
    const tz = e[2] * ax + e[6] * ay + e[10] * az;
    const norm = Math.hypot(tx, ty, tz) || 1;
    const sx = tx / norm;
    const sy = ty / norm;
    const depth = tz / norm;
    return {
      label,
      color,
      sx,
      sy,
      dx: sx,
      dy: -sy,
      depth
    };
  });
}

/**
 * 在离屏 2D Canvas 左下角绘制固定比例的三维 XYZ 坐标轴指示器（带白色描边、实心三角箭头与轴字母）。
 *
 * @param {CanvasRenderingContext2D} ctx 2D 绘图上下文
 * @param {number|{width:number,height:number}} size 参考尺寸（像素）或画布宽高
 * @param {{matrixWorldInverse:{elements:ArrayLike<number>}}} camera Three.js 相机或兼容对象
 * @param {{marginFrac?:number,lenFrac?:number}} [options]
 */
export function drawAxisGizmoOnCanvas(ctx, size, camera, options = {}) {
  const marginFrac = options.marginFrac ?? 0.10;
  const lenFrac = options.lenFrac ?? 0.16;

  const canvasW = (size && typeof size === 'object')
    ? Number(size.width)
    : Number((ctx && ctx.canvas && ctx.canvas.width) || size || 640);
  const canvasH = (size && typeof size === 'object')
    ? Number(size.height)
    : Number((ctx && ctx.canvas && ctx.canvas.height) || size || 640);
  const refSize = (typeof size === 'number' && size > 0)
    ? size
    : Math.min(canvasW, canvasH);

  const showLabels = refSize >= 120;
  const armLen = showLabels
    ? Math.max(14, refSize * lenFrac * 0.44)
    : Math.max(5.5, refSize * lenFrac * 0.62);
  const headLen = showLabels ? Math.max(4.5, armLen * 0.28) : Math.max(2.6, armLen * 0.44);
  const headHw = Math.max(1.8, headLen * 0.42);
  const shaftW = showLabels ? Math.max(1.6, armLen * 0.072) : Math.max(1.0, refSize * 0.025);
  const haloW = showLabels ? Math.max(1.4, shaftW * 0.90) : 1.0;
  const fontSize = showLabels ? Math.max(10, Math.round(armLen * 0.30)) : 0;
  const labelGap = showLabels ? Math.max(5.0, fontSize * 0.65) : 0;

  const projected = projectAxisDirections(camera);
  let minXOff = 0;
  let maxXOff = 0;
  let minYOff = 0;
  let maxYOff = 0;
  const padTip = showLabels ? (labelGap + fontSize * 0.60) : (headHw + haloW + 1);

  const items = projected.map(it => {
    const dx = it.dx * armLen;
    const dy = it.dy * armLen;
    const segLen = Math.hypot(dx, dy);
    const ux = segLen > 1e-6 ? dx / segLen : 0;
    const uy = segLen > 1e-6 ? dy / segLen : 0;
    if (segLen > 1e-6) {
      const ex = dx + ux * padTip;
      const ey = dy + uy * padTip;
      minXOff = Math.min(minXOff, dx, ex);
      maxXOff = Math.max(maxXOff, dx, ex);
      minYOff = Math.min(minYOff, dy, ey);
      maxYOff = Math.max(maxYOff, dy, ey);
    }
    return { ...it, pxDx: dx, pxDy: dy, ux, uy, segLen };
  });

  let ox = refSize * marginFrac;
  let oy = canvasH - refSize * marginFrac;
  const edgePad = Math.max(4, refSize * 0.018);
  if (ox + minXOff < edgePad) ox = edgePad - minXOff;
  if (oy + maxYOff > canvasH - edgePad) oy = (canvasH - edgePad) - maxYOff;
  if (oy + minYOff < edgePad) oy = edgePad - minYOff;
  if (ox + maxXOff > canvasW - edgePad) ox = (canvasW - edgePad) - maxXOff;

  // 深度从远到近排序
  items.sort((a, b) => a.depth - b.depth);

  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';

  const drawArrowHead = (tx, ty, ux, uy, hl, hw, inflate = 0) => {
    const px = -uy;
    const py = ux;
    const bx = tx - ux * (hl + inflate * 0.5);
    const by = ty - uy * (hl + inflate * 0.5);
    ctx.beginPath();
    ctx.moveTo(tx + ux * inflate, ty + uy * inflate);
    ctx.lineTo(bx + px * (hw + inflate), by + py * (hw + inflate));
    ctx.lineTo(bx - px * (hw + inflate), by - py * (hw + inflate));
    ctx.closePath();
    ctx.fill();
  };

  // 1. 白色描边（halo）底层
  const haloStyle = 'rgba(255, 255, 255, 0.94)';
  ctx.strokeStyle = haloStyle;
  ctx.fillStyle = haloStyle;
  ctx.lineWidth = shaftW + 2 * haloW;
  ctx.beginPath();
  ctx.arc(ox, oy, shaftW * 0.75 + haloW, 0, Math.PI * 2);
  ctx.fill();

  for (const it of items) {
    if (it.segLen < 1.5) continue;
    const tx = ox + it.pxDx;
    const ty = oy + it.pxDy;
    const hl = Math.min(headLen, it.segLen * 0.65);
    ctx.beginPath();
    ctx.moveTo(ox, oy);
    ctx.lineTo(tx - it.ux * (hl * 0.60), ty - it.uy * (hl * 0.60));
    ctx.stroke();
    drawArrowHead(tx, ty, it.ux, it.uy, hl, headHw, haloW);
  }

  // 2. 彩色轴线与实心三角箭头
  ctx.lineWidth = shaftW;
  for (const it of items) {
    ctx.strokeStyle = it.color;
    ctx.fillStyle = it.color;
    if (it.segLen < 1.5) {
      ctx.beginPath();
      ctx.arc(ox, oy, Math.max(1.8, shaftW * 0.9), 0, Math.PI * 2);
      ctx.fill();
      continue;
    }
    const tx = ox + it.pxDx;
    const ty = oy + it.pxDy;
    const hl = Math.min(headLen, it.segLen * 0.65);
    ctx.beginPath();
    ctx.moveTo(ox, oy);
    ctx.lineTo(tx - it.ux * (hl * 0.65), ty - it.uy * (hl * 0.65));
    ctx.stroke();
    drawArrowHead(tx, ty, it.ux, it.uy, hl, headHw, 0);
  }

  // 公共原点圆点
  ctx.fillStyle = '#374151';
  ctx.beginPath();
  ctx.arc(ox, oy, Math.max(1.2, shaftW * 0.62), 0, Math.PI * 2);
  ctx.fill();

  // 3. 末端 X / Y / Z 字母标注
  if (showLabels) {
    ctx.font = `700 ${fontSize}px "Microsoft YaHei", "Segoe UI", Arial, sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.lineWidth = Math.max(2, haloW * 2);
    ctx.strokeStyle = haloStyle;
    for (const it of items) {
      if (it.segLen < 1.5) continue;
      const lx = ox + it.pxDx + it.ux * labelGap;
      const ly = oy + it.pxDy + it.uy * labelGap;
      if (typeof ctx.strokeText === 'function') ctx.strokeText(it.label, lx, ly);
      ctx.fillStyle = it.color;
      ctx.fillText(it.label, lx, ly);
    }
  }

  ctx.restore();
  return { origin: { x: ox, y: oy }, armLen, items };
}

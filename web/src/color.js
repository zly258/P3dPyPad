// -*- coding: utf-8 -*-
/**
 * Plant 3D Python 颜色语义解析（Web 端与桌面 plant3d_manifold/core/color.py 保持一致）。
 *
 * 真机 AutoCAD Plant 3D 2026 实测：`setColor` 只接受单个 ACI 整数索引
 * （1..255；0/256 = ByBlock/ByLayer 忽略）；字符串、元组、多参数均抛 TypeError，
 * `s.setColor` 不是 Plant 3D API。
 *
 * 返回 `#rrggbb` 字符串；ByBlock/ByLayer 返回 null。
 */

const ACI_BASIC = {
  1: [255, 0, 0],
  2: [255, 255, 0],
  3: [0, 255, 0],
  4: [0, 255, 255],
  5: [0, 0, 255],
  6: [255, 0, 255],
  7: [255, 255, 255],
  8: [128, 128, 128],
  9: [192, 192, 192]
};

const ACI_GRAY = {
  250: [51, 51, 51],
  251: [91, 91, 91],
  252: [132, 132, 132],
  253: [173, 173, 173],
  254: [214, 214, 214],
  255: [255, 255, 255]
};

// 24 色相 × 10 档位（值, 饱和度）
const SHADE_LEVELS = [
  [255, 1.0], [255, 0.5], [204, 1.0], [204, 0.5], [153, 1.0],
  [153, 0.5], [127, 1.0], [127, 0.5], [76, 1.0], [76, 0.5]
];

function hsvToRgb255(h, s, v) {
  const i = Math.floor(h * 6) % 6;
  const f = h * 6 - Math.floor(h * 6);
  const p = v * (1 - s);
  const q = v * (1 - f * s);
  const t = v * (1 - (1 - f) * s);
  let r, g, b;
  if (i === 0) { r = v; g = t; b = p; }
  else if (i === 1) { r = q; g = v; b = p; }
  else if (i === 2) { r = p; g = v; b = t; }
  else if (i === 3) { r = p; g = q; b = v; }
  else if (i === 4) { r = t; g = p; b = v; }
  else { r = v; g = p; b = q; }
  return [Math.round(r * 255), Math.round(g * 255), Math.round(b * 255)];
}

export function aciToRgb255(index) {
  const n = Math.trunc(Number(index));
  if (!Number.isFinite(n)) return null;
  if (ACI_BASIC[n]) return ACI_BASIC[n];
  if (ACI_GRAY[n]) return ACI_GRAY[n];
  if (n >= 10 && n <= 249) {
    const hueIdx = Math.floor((n - 10) / 10);
    const shadeIdx = (n - 10) % 10;
    const [val, sat] = SHADE_LEVELS[shadeIdx];
    return hsvToRgb255(hueIdx / 24.0, sat, val / 255.0);
  }
  return null;
}

function rgb255ToHex(rgb) {
  const toHex = v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0');
  return '#' + toHex(rgb[0]) + toHex(rgb[1]) + toHex(rgb[2]);
}

/**
 * 解析 Plant 3D `setColor` 调用。参数形式非法时抛出与 Plant 3D 一致的 TypeError。
 * @returns {string|null} `#rrggbb` 或 null（ByBlock/ByLayer）
 */
export function parsePlantColorCall(args) {
  const list = Array.isArray(args) ? args : [args];
  if (list.length !== 1) {
    throw new TypeError(`setColor() takes exactly 1 argument (${list.length} given)`);
  }
  const c = list[0];
  if (typeof c !== 'number' || !Number.isFinite(c) || !Number.isInteger(c)) {
    const typeName = Array.isArray(c) ? 'list' : (c === null ? 'NoneType' : typeof c);
    throw new TypeError(`'${typeName}' object cannot be interpreted as an integer`);
  }
  if (c <= 0 || c >= 256) return null;
  const rgb = aciToRgb255(c);
  return rgb ? rgb255ToHex(rgb) : null;
}

export function normalizePlantColor(...args) {
  return parsePlantColorCall(args);
}

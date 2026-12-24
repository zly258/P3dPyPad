// -*- coding: utf-8 -*-
/**
 * Plant 3D Python 颜色语义解析（Web 端与桌面 plant3d_manifold/core/color.py 保持一致）。
 *
 * 支持:
 *   setColor(aci)          单个整数 1..255 → AutoCAD 颜色索引（ACI）
 *   setColor(r, g, b)      三分量：任一分量 > 1 按 0..255，否则按 0..1
 *   setColor([r, g, b])    数组 / 三元组
 *   setColor('#rrggbb')    十六进制颜色字符串（支持 #rgb）
 *   setColor('red')        常用英文颜色名
 *
 * 返回 `#rrggbb` 字符串；无法识别或 ByLayer/ByBlock(0/256) 返回 null。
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

const NAMED_COLORS = {
  red: '#ff0000', green: '#00ff00', blue: '#0000ff',
  yellow: '#ffff00', cyan: '#00ffff', magenta: '#ff00ff',
  white: '#ffffff', black: '#000000', gray: '#808080',
  grey: '#808080', orange: '#ffa600', purple: '#800080'
};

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
  const n = Number(index);
  if (!Number.isFinite(n)) return null;
  const ni = Math.trunc(n);
  if (ACI_BASIC[ni]) return ACI_BASIC[ni];
  if (ACI_GRAY[ni]) return ACI_GRAY[ni];
  if (ni >= 10 && ni <= 249) {
    const hueIdx = Math.floor((ni - 10) / 10);
    const shadeIdx = (ni - 10) % 10;
    const [val, sat] = SHADE_LEVELS[shadeIdx];
    return hsvToRgb255(hueIdx / 24.0, sat, val / 255.0);
  }
  return null;
}

function clamp01(v) {
  return v < 0 ? 0 : (v > 1 ? 1 : v);
}

function rgb255ToHex(rgb) {
  const toHex = v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0');
  return '#' + toHex(rgb[0]) + toHex(rgb[1]) + toHex(rgb[2]);
}

function fromComponents(vals) {
  if (!vals || vals.length < 3) return null;
  let nums;
  try {
    nums = [Number(vals[0]), Number(vals[1]), Number(vals[2])];
  } catch (_e) {
    return null;
  }
  if (nums.some(v => !Number.isFinite(v))) return null;
  if (nums.some(v => v > 1)) {
    nums = nums.map(v => v / 255.0);
  }
  return rgb255ToHex(nums.map(v => clamp01(v) * 255.0));
}

export function normalizePlantColor(...args) {
  let vals = args;
  if (vals.length === 1 && vals[0] !== null && typeof vals[0] === 'object' && vals[0].color !== undefined) {
    vals = [vals[0].color];
  }
  if (!vals || vals.length === 0) return null;

  if (vals.length === 1) {
    const c = vals[0];
    if (c === null || c === undefined || typeof c === 'boolean') return null;
    if (typeof c === 'number') {
      if (!Number.isFinite(c)) return null;
      const n = Math.trunc(c);
      if (n <= 0 || n >= 256) return null;
      const rgb = aciToRgb255(n);
      return rgb ? rgb255ToHex(rgb) : null;
    }
    if (typeof c === 'string') {
      const s = c.trim().toLowerCase();
      if (NAMED_COLORS[s]) return NAMED_COLORS[s];
      if (s.startsWith('#')) {
        let hx = s.slice(1);
        if (hx.length === 3) hx = hx.split('').map(ch => ch + ch).join('');
        if (/^[0-9a-f]{6}([0-9a-f]{2})?$/.test(hx)) return '#' + hx.slice(0, 6);
        return null;
      }
      if (/^\d+$/.test(s)) return normalizePlantColor(Number(s));
      return null;
    }
    if (Array.isArray(c)) return fromComponents(c);
    if (typeof c === 'object') {
      if (Array.isArray(c.rgb)) return fromComponents(c.rgb);
      if (c.r !== undefined && c.g !== undefined && c.b !== undefined) {
        return fromComponents([c.r, c.g, c.b]);
      }
    }
    return null;
  }
  return fromComponents(vals);
}

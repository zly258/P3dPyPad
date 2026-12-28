// -*- coding: utf-8 -*-
/**
 * AutoCAD Color Index (ACI 1..255) 调色板与校验工具
 * 兼容浏览器与独立 Node.js 单元测试环境
 */

export const COMMON_ACI_SWATCHES = Object.freeze([
  { aci: 1, nameZh: '红', nameEn: 'Red', hex: '#ff0000' },
  { aci: 2, nameZh: '黄', nameEn: 'Yellow', hex: '#ffff00' },
  { aci: 3, nameZh: '绿', nameEn: 'Green', hex: '#00ff00' },
  { aci: 4, nameZh: '青', nameEn: 'Cyan', hex: '#00ffff' },
  { aci: 5, nameZh: '蓝', nameEn: 'Blue', hex: '#0000ff' },
  { aci: 6, nameZh: '洋红', nameEn: 'Magenta', hex: '#ff00ff' },
  { aci: 7, nameZh: '白/黑', nameEn: 'White', hex: '#e2e8f0' },
  { aci: 8, nameZh: '深灰', nameEn: 'Dark Gray', hex: '#808080' },
  { aci: 9, nameZh: '浅灰', nameEn: 'Light Gray', hex: '#c0c0c0' },
  { aci: 30, nameZh: '橙', nameEn: 'Orange', hex: '#ff7f00' },
  { aci: 40, nameZh: '金黄', nameEn: 'Gold', hex: '#ffbf00' },
  { aci: 94, nameZh: '翠绿', nameEn: 'Emerald', hex: '#00a854' },
  { aci: 140, nameZh: '天蓝', nameEn: 'Sky Blue', hex: '#007fff' },
  { aci: 170, nameZh: '靛蓝', nameEn: 'Indigo', hex: '#003f9e' },
  { aci: 210, nameZh: '紫', nameEn: 'Purple', hex: '#9933ff' },
  { aci: 251, nameZh: '炭灰', nameEn: 'Charcoal', hex: '#545454' },
  { aci: 253, nameZh: '银灰', nameEn: 'Silver', hex: '#a6a6a6' }
]);

const BASE_ACI_HEX = {
  1: '#ff0000',
  2: '#ffff00',
  3: '#00ff00',
  4: '#00ffff',
  5: '#0000ff',
  6: '#ff00ff',
  7: '#e2e8f0',
  8: '#808080',
  9: '#c0c0c0',
  250: '#333333',
  251: '#545454',
  252: '#787878',
  253: '#a6a6a6',
  254: '#d4d4d4',
  255: '#ffffff'
};

function hsvToHex(hDeg, s, v) {
  const h = ((hDeg % 360) + 360) % 360;
  const c = v * s;
  const x = c * (1 - Math.abs(((h / 60) % 2) - 1));
  const m = v - c;
  let r = 0, g = 0, b = 0;
  if (h < 60) { r = c; g = x; b = 0; }
  else if (h < 120) { r = x; g = c; b = 0; }
  else if (h < 180) { r = 0; g = c; b = x; }
  else if (h < 240) { r = 0; g = x; b = c; }
  else if (h < 300) { r = x; g = 0; b = c; }
  else { r = c; g = 0; b = x; }
  const toHex = n => Math.round(Math.max(0, Math.min(255, (n + m) * 255))).toString(16).padStart(2, '0');
  return `#${toHex(r)}${toHex(g)}${toHex(b)}`;
}

/**
 * 判断值是否为有效的 ACI 整数（1..255）
 */
export function isValidAci(val) {
  if (val === null || val === undefined || val === '') return false;
  if (typeof val === 'boolean') return false;
  const n = Number(val);
  return Number.isInteger(n) && n >= 1 && n <= 255;
}

/**
 * 规范化 ACI 输入：空值返回 null，合法整数返回 1..255，非法返回 NaN
 */
export function normalizeAciInput(val) {
  if (val === null || val === undefined || String(val).trim() === '') return null;
  const n = Number(val);
  if (Number.isInteger(n) && n >= 1 && n <= 255) return n;
  return NaN;
}

/**
 * 将 ACI 整数（1..255）转换为 #rrggbb 十六进制颜色
 */
export function aciToHex(aci) {
  if (!isValidAci(aci)) return null;
  const idx = Number(aci);
  if (BASE_ACI_HEX[idx]) return BASE_ACI_HEX[idx];
  // 10..249: 24 个色相组 × 10 个明度/饱和度档位
  const group = Math.floor((idx - 10) / 10); // 0..23
  const sub = (idx - 10) % 10;               // 0..9
  const hue = (group * 15) % 360;
  const valueLevels = [1.0, 1.0, 0.8, 0.8, 0.6, 0.6, 0.45, 0.45, 0.3, 0.3];
  const satLevels = [1.0, 0.5, 1.0, 0.5, 1.0, 0.5, 1.0, 0.5, 1.0, 0.5];
  return hsvToHex(hue, satLevels[sub], valueLevels[sub]);
}

/**
 * 返回可读的 ACI 标签文本
 */
export function getAciLabel(aci, lang = 'zh') {
  if (!isValidAci(aci)) return lang === 'en' ? 'Default' : '默认';
  const idx = Number(aci);
  const found = COMMON_ACI_SWATCHES.find(s => s.aci === idx);
  if (found) {
    return `ACI ${idx} (${lang === 'en' ? found.nameEn : found.nameZh})`;
  }
  return `ACI ${idx}`;
}

/**
 * 判断节点定义是否支持实体颜色设置（输出 solid 的图元、放样、布尔节点）
 */
export function isColorableNodeDef(def) {
  if (!def) return false;
  if (def.type && def.type.startsWith('xform.')) return false;
  const outs = def.outputs || [];
  return outs.some(o => (o.dataType || o.type) === 'solid');
}

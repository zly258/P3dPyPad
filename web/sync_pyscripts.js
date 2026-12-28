// -*- coding: utf-8 -*-
/**
 * AutoCAD Plant 3D 构件资产同步与目录索引生成器
 * 将 pyscripts/ 资产同步至 web/public/pyscripts/ 并构建分类索引 manifest.json
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const srcDir = path.resolve(__dirname, '../pyscripts');
const dstDir = path.resolve(__dirname, 'public/pyscripts');
const manifestPath = path.resolve(__dirname, 'public/pyscripts_manifest.json');

export const OTHER_CATEGORY = '99 其他构件 (Others)';

// 分类命名规范：两位序号 + 中文名 + (English Name)；序号与 pyscripts 目录对应，
// 支吊架标准库顺延编号，避免与 08~13 新增构件库重号。
export const CATEGORY_MAP = {
  'custom_scripts/01_flanges': '01 法兰与垫片 (Flanges & Gaskets)',
  'custom_scripts/02_pipe_fittings': '02 管道管件 (Pipe Fittings)',
  'custom_scripts/03_valves': '03 阀门与执行机构 (Valves & Actuators)',
  'custom_scripts/04_instruments': '04 仪表与取源 (Instruments)',
  'custom_scripts/05_supports': '05 定制支吊架 (Custom Supports)',
  'custom_scripts/06_equipment': '06 工艺设备 (Equipment)',
  'custom_scripts/07_specialty': '07 特种管件 (Specialty)',
  'custom_scripts/08_shxi_lok': '08 SHXI-LOK 卡套件 (SHXI-LOK Fittings & Valves)',
  'custom_scripts/09_cable_tray': '09 电缆桥架 (Cable Trays)',
  'custom_scripts/10_PE_socket_fusion': '10 PE 承插热熔管件 (PE Socket Fusion)',
  'custom_scripts/11_PE_pipe_rack': '11 管骨架 PE 管件 (PE Electrofusion)',
  'custom_scripts/12_FRP_HGT21633': '12 玻璃钢管件 HG/T 21633 (FRP Fittings)',
  'custom_scripts/13_YOULI_UPVC_CPVC': '13 佑利 UPVC/CPVC 管件 (YOULI UPVC/CPVC)',
  'supports/cd_zd2010': '14 电力标准 CD/ZD 2010 支吊架 (Power Supports)',
  'supports/hgt_21629': '15 化工标准 HG/T 21629 支吊架 (HG/T 21629 Supports)'
};

/**
 * 字符串感知的平衡括号提取器：完整截取 @activate(...) 内部参数体，
 * 避免 TooltipShort/TooltipLong 文本中的括号（如 (ASME B16.47 A/B)）触发非贪婪正则提前截断。
 */
export function extractActivateBlock(content) {
  if (!content) return null;
  const match = /@activate\s*\(/.exec(content);
  if (!match) return null;

  const openIdx = match.index + match[0].length - 1;
  const n = content.length;
  let i = openIdx + 1;
  let depth = 1;

  while (i < n && depth > 0) {
    const ch = content[i];

    // 跳过 Python 注释行
    if (ch === '#') {
      while (i < n && content[i] !== '\n') i++;
      continue;
    }

    // 跳过 Python 字符串字面量（单/双/三引号与转义符）
    if (ch === '"' || ch === "'") {
      const triple = content.slice(i, i + 3) === ch.repeat(3);
      const quote = triple ? ch.repeat(3) : ch;
      i += quote.length;
      while (i < n) {
        if (content[i] === '\\' && i + 1 < n) {
          i += 2;
          continue;
        }
        if (triple) {
          if (content.slice(i, i + 3) === quote) {
            i += 3;
            break;
          }
          i++;
        } else {
          if (content[i] === quote) {
            i++;
            break;
          }
          i++;
        }
      }
      continue;
    }

    if (ch === '(') {
      depth++;
    } else if (ch === ')') {
      depth--;
      if (depth === 0) {
        return content.slice(openIdx + 1, i);
      }
    }
    i++;
  }

  return null;
}

/**
 * 读取 Python 字符串字面量（支持 u/U/r/R 前缀、单/双/三引号、常见转义及相邻隐式拼接）
 */
function readPythonStringLiteral(src, startIdx) {
  const n = src.length;
  let i = startIdx;
  let result = '';
  let matchedAny = false;

  while (i < n) {
    while (i < n && /\s/.test(src[i])) i++;
    if (i >= n) break;

    let prefix = '';
    const pStart = i;
    while (i < n && /[uUrRbBfF]/.test(src[i]) && prefix.length < 2) {
      prefix += src[i++];
    }
    const ch = src[i];
    if (ch !== '"' && ch !== "'") {
      i = pStart;
      break;
    }

    const isRaw = /[rR]/.test(prefix);
    const triple = src.slice(i, i + 3) === ch.repeat(3);
    const quoteLen = triple ? 3 : 1;
    i += quoteLen;
    matchedAny = true;

    while (i < n) {
      if (!isRaw && src[i] === '\\' && i + 1 < n) {
        const next = src[i + 1];
        if (next === 'n') result += '\n';
        else if (next === 'r') result += '\r';
        else if (next === 't') result += '\t';
        else if (next === '\\' || next === '"' || next === "'") result += next;
        else result += '\\' + next;
        i += 2;
        continue;
      }
      if (triple) {
        if (src.slice(i, i + 3) === ch.repeat(3)) {
          i += 3;
          break;
        }
        result += src[i++];
      } else {
        if (src[i] === ch) {
          i++;
          break;
        }
        result += src[i++];
      }
    }
  }

  return matchedAny ? { value: result, nextIdx: i } : null;
}

/**
 * 在 @activate 参数体中按关键字提取字符串参数（跳过其它字符串字面量与注释）
 */
function extractActivateStringArg(block, argName) {
  if (!block) return '';
  const n = block.length;
  let i = 0;

  while (i < n) {
    const ch = block[i];
    if (ch === '#') {
      while (i < n && block[i] !== '\n') i++;
      continue;
    }
    if (ch === '"' || ch === "'") {
      const lit = readPythonStringLiteral(block, i);
      if (lit) {
        i = lit.nextIdx;
        continue;
      }
    }
    if (/[A-Za-z_]/.test(ch)) {
      const start = i;
      while (i < n && /[A-Za-z0-9_]/.test(block[i])) i++;
      const ident = block.slice(start, i);
      if (ident === argName) {
        let j = i;
        while (j < n && /\s/.test(block[j])) j++;
        if (block[j] === '=') {
          const lit = readPythonStringLiteral(block, j + 1);
          if (lit) return lit.value.trim();
        }
      }
      continue;
    }
    i++;
  }

  return '';
}

/**
 * 回退提取文件前部首条中文注释（与 Python GUI file_tree.py::_quick_sniff_title 保持同口径）
 */
function sniffChineseCommentTitle(content) {
  if (!content) return '';
  const lines = content.slice(0, 4096).split(/\r?\n/);
  for (const line of lines) {
    const s = line.trim();
    if (!s.startsWith('#') || s.includes('coding')) continue;
    let comment = s.replace(/^#+/, '').trim();
    if (/[\u4e00-\u9fff]/.test(comment)) {
      comment = comment.replace(/^[A-Za-z0-9_]+\s*[:：]\s*/, '').trim();
      if (comment) {
        return comment.length > 28 ? `${comment.slice(0, 28)}…` : comment;
      }
    }
  }
  return '';
}

/**
 * 从 Plant 3D 脚本源码中提取中文短标题 (shortTitle) 与长描述 (description)
 */
export function extractScriptTitleAndDesc(content) {
  const actBlock = extractActivateBlock(content);
  let shortTitle = '';
  let description = '';

  if (actBlock) {
    shortTitle = extractActivateStringArg(actBlock, 'TooltipShort');
    description = extractActivateStringArg(actBlock, 'TooltipLong');
  }

  if (!shortTitle) {
    shortTitle = sniffChineseCommentTitle(content);
  }

  return { shortTitle, description };
}

// 不纳入 Web 案例预览树的非构件目录（公共依赖库、测试展示脚本、内部缓存）
const EXCLUDED_DIRS = new Set(['system_defaults', 'p3d_cad_ext', 'test_scripts']);

function copyRecursive(src, dst) {
  if (!fs.existsSync(src)) return;
  const stat = fs.statSync(src);
  if (stat.isDirectory()) {
    const base = path.basename(src);
    // 排除系统缓存、公共依赖库、测试脚本与下划线内部目录（_libs/_benchmarks）
    if (EXCLUDED_DIRS.has(base) || base.startsWith('_') || base.startsWith('.')) return;
    if (!fs.existsSync(dst)) fs.mkdirSync(dst, { recursive: true });
    for (const child of fs.readdirSync(src)) {
      copyRecursive(path.join(src, child), path.join(dst, child));
    }
  } else {
    // 元件库/等级库二进制不入 Web 资产（Web 端只消费 .py 脚本）。
    const ext = path.extname(src).toLowerCase();
    if (ext === '.pcat' || ext === '.acat' || ext === '.pspc' || ext === '.pspx' || ext === '.peqx') return;
    fs.copyFileSync(src, dst);
  }
}

export function scanAndBuildManifest(dir, rel = '') {
  let list = [];
  if (!fs.existsSync(dir)) return list;

  const entries = fs.readdirSync(dir).sort();
  for (const item of entries) {
    // 排除系统脚本、公共库、测试脚本与隐藏/内部目录，不计入 manifest
    if (EXCLUDED_DIRS.has(item) || item.startsWith('_') || item.startsWith('.')) continue;
    const full = path.join(dir, item);
    const subRel = rel ? `${rel}/${item}` : item;
    const stat = fs.statSync(full);
    if (stat.isDirectory()) {
      list = list.concat(scanAndBuildManifest(full, subRel));
    } else if (item.endsWith('.py')) {
      const content = fs.readFileSync(full, 'utf-8');
      const filename = path.basename(item, '.py');
      const { shortTitle, description } = extractScriptTitleAndDesc(content);
      const hasCustomTitle = Boolean(shortTitle && shortTitle !== filename);

      const normRel = subRel.replace(/\\/g, '/');
      const dirKey = Object.keys(CATEGORY_MAP).find(k => normRel.startsWith(k));
      const catName = dirKey ? CATEGORY_MAP[dirKey] : OTHER_CATEGORY;

      list.push({
        id: normRel,
        filename: item,
        name: filename,
        short_title: shortTitle || '',
        title: hasCustomTitle ? `${shortTitle} (${filename})` : filename,
        category: catName,
        path: `public/pyscripts/${normRel}`,
        description: description || ''
      });
    }
  }
  return list;
}

export function syncPyScripts() {
  console.log('正在清空并重新同步 pyscripts/ 资产到 web/public/pyscripts/...');
  // 清理历史残留脚本，避免已删除/已迁移的文件仍留在 manifest 中
  if (fs.existsSync(dstDir)) {
    fs.rmSync(dstDir, { recursive: true, force: true });
  }
  copyRecursive(srcDir, dstDir);
  console.log('正在解析并生成 pyscripts_manifest.json 资产清单...');
  const allScripts = scanAndBuildManifest(dstDir);
  fs.writeFileSync(manifestPath, JSON.stringify(allScripts, null, 2), 'utf-8');
  console.log(`同步完成！共索引 ${allScripts.length} 个参数化构件脚本资产。`);
  return allScripts;
}

// 允许命令行直接执行
if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(__filename)) {
  syncPyScripts();
}

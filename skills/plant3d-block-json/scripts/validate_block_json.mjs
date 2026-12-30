#!/usr/bin/env node
// -*- coding: utf-8 -*-
/**
 * P3dPyPad 积木 JSON（.p3d.json）无头全链路校验脚本
 * 复用仓库真实模块：
 *   web/src/block/validator.js -> web/src/block/codegen.js -> web/src/transpiler.js -> web/src/kernel.js
 *
 * 用法：
 *   node skills/plant3d-block-json/scripts/validate_block_json.mjs --all-templates --sync-check
 *   node skills/plant3d-block-json/scripts/validate_block_json.mjs path/to/part.p3d.json --detail
 *   node skills/plant3d-block-json/scripts/validate_block_json.mjs path/to/dir --detail
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '../../..');

// 统一通过 file:// URL 动态加载仓库内 ESM 模块
const importRepo = (rel) => import(pathToFileURL(path.join(REPO_ROOT, rel)).href);

const { validateGraph, FORBIDDEN_METHODS } = await importRepo('web/src/block/validator.js');
const { generatePython } = await importRepo('web/src/block/codegen.js');
const { deserializeDoc } = await importRepo('web/src/block/model.js');
const { runPlant3dScript } = await importRepo('web/src/transpiler.js');
const kernel = await importRepo('web/src/kernel.js');
const { BLOCK_TEMPLATES, getTemplateById } = await importRepo('web/src/block/templates.js');

const TEMPLATE_DIR = path.join(REPO_ROOT, 'web/public/block_templates');

function parseArgs(argv) {
  const opts = { targets: [], allTemplates: false, syncCheck: false, detail: false };
  for (const arg of argv) {
    if (arg === '--all-templates') opts.allTemplates = true;
    else if (arg === '--sync-check') opts.syncCheck = true;
    else if (arg === '--detail') opts.detail = true;
    else if (arg === '-h' || arg === '--help') {
      console.log('用法: node validate_block_json.mjs [--all-templates] [--sync-check] [--detail] [文件或目录...]');
      process.exit(0);
    } else {
      opts.targets.push(arg);
    }
  }
  if (!opts.allTemplates && opts.targets.length === 0) {
    opts.allTemplates = true;
  }
  return opts;
}

function collectFiles(opts) {
  const files = [];
  if (opts.allTemplates) {
    for (const f of fs.readdirSync(TEMPLATE_DIR).filter(x => x.endsWith('.p3d.json')).sort()) {
      files.push(path.join(TEMPLATE_DIR, f));
    }
  }
  for (const t of opts.targets) {
    const abs = path.resolve(process.cwd(), t);
    if (!fs.existsSync(abs)) {
      throw new Error(`找不到目标路径: ${abs}`);
    }
    const stat = fs.statSync(abs);
    if (stat.isDirectory()) {
      for (const f of fs.readdirSync(abs).filter(x => x.endsWith('.p3d.json')).sort()) {
        files.push(path.join(abs, f));
      }
    } else {
      files.push(abs);
    }
  }
  return [...new Set(files)];
}

function fmtVec(v, digits = 1) {
  return `[${v.map(n => Number(n).toFixed(digits)).join(', ')}]`;
}

/**
 * 检查 web/public/block_templates/*.p3d.json 与 web/src/block/templates.js 是否完全一致
 */
function runSyncCheck() {
  const diskFiles = fs.readdirSync(TEMPLATE_DIR).filter(f => f.endsWith('.p3d.json')).sort();
  const diskIds = diskFiles.map(f => f.replace(/\.p3d\.json$/, ''));
  const memIds = BLOCK_TEMPLATES.map(t => t.id).sort();

  const missingInJs = diskIds.filter(id => !memIds.includes(id));
  const missingOnDisk = memIds.filter(id => !diskIds.includes(id));
  const codeDiffs = [];

  for (const id of diskIds) {
    if (!memIds.includes(id)) continue;
    const diskDoc = deserializeDoc(fs.readFileSync(path.join(TEMPLATE_DIR, `${id}.p3d.json`), 'utf8'));
    const memDoc = getTemplateById(id);
    const diskPy = generatePython(diskDoc).code;
    const memPy = generatePython(memDoc).code;
    if (diskPy !== memPy) {
      codeDiffs.push(id);
    }
  }

  if (missingInJs.length || missingOnDisk.length || codeDiffs.length) {
    console.error('SYNC_FAIL: block_templates 与 web/src/block/templates.js 不一致');
    if (missingInJs.length) console.error('  缺少于 templates.js:', missingInJs.join(', '));
    if (missingOnDisk.length) console.error('  缺少于 block_templates:', missingOnDisk.join(', '));
    if (codeDiffs.length) console.error('  生成代码不一致:', codeDiffs.join(', '));
    return false;
  }
  console.log(`SYNC_OK: ${diskIds.length} 个模板文件与 templates.js 完全一致`);
  return true;
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const files = collectFiles(opts);

  await kernel.initOpenCascade(null, { disableWorker: true });

  let errors = 0;
  let totalWarnings = 0;

  for (const file of files) {
    const label = path.basename(file);
    let doc;
    try {
      doc = deserializeDoc(fs.readFileSync(file, 'utf8'));
    } catch (err) {
      errors++;
      console.log(`ERR  ${label}: JSON 解析失败 - ${err.message}`);
      continue;
    }

    // 1. 静态图与参数规则校验
    const v = validateGraph(doc);
    const vErrs = v.errors || [];
    const vWarns = v.warnings || [];
    totalWarnings += vWarns.length;

    if (vErrs.length > 0) {
      errors++;
      console.log(`FAIL ${label}: validateGraph 错误=${vErrs.length}`);
      for (const d of vErrs) console.log(`  [ERROR] ${d.code}${d.nodeId ? ` (${d.nodeId})` : ''}: ${d.message}`);
      continue;
    }

    // 2. Python 代码生成与禁用方法 / 注册硬规则检查
    const gen = generatePython(doc);
    const py = typeof gen === 'string' ? gen : gen.code;
    const hitForbidden = FORBIDDEN_METHODS.filter(m => py.includes(m));
    if (hitForbidden.length > 0) {
      errors++;
      console.log(`FAIL ${label}: 生成代码含禁用方法 ${hitForbidden.join(', ')}`);
      continue;
    }
    const idxPrim = py.indexOf('from varmain.primitiv import *');
    const idxCustom = py.indexOf('from varmain.custom import *');
    if (py.includes('@activate(') && (idxCustom < 0 || (idxPrim >= 0 && idxCustom < idxPrim))) {
      errors++;
      console.log(`FAIL ${label}: 生成代码缺少或被遮蔽的 from varmain.custom import *`);
      continue;
    }
    if (/@activate\([^)]*\bPorts\s*=\s*\d+/.test(py)) {
      totalWarnings++;
      console.log(`WARN ${label}: 生成代码 @activate Ports 建议写成字符串（2019/2026 实测整数不阻断注册）`);
    }

    // 3. 真实 Web Manifold 内核执行与几何统计
    let out;
    try {
      out = await runPlant3dScript(py, {}, kernel);
    } catch (err) {
      errors++;
      console.log(`ERR  ${label}: 内核执行异常 - ${err.message}`);
      continue;
    }

    if (!out.success) {
      errors++;
      console.log(`FAIL ${label}: 内核执行返回空实体 (success=false)`);
      continue;
    }

    const shapes = (out.coloredShapes || []).map(c => ({
      color: c.color || 'default',
      shape: c.shape
    })).filter(c => c.shape && !c.shape.IsNull());

    const min = [Infinity, Infinity, Infinity];
    const max = [-Infinity, -Infinity, -Infinity];
    let totalShells = 0;
    const colorDetails = [];

    for (const cs of shapes) {
      const m = cs.shape.manifold;
      const shells = m.decompose();
      totalShells += shells.length;
      const bb = m.boundingBox();
      for (let i = 0; i < 3; i++) {
        min[i] = Math.min(min[i], bb.min[i]);
        max[i] = Math.max(max[i], bb.max[i]);
      }
      if (opts.detail) {
        colorDetails.push({
          color: cs.color,
          shells: shells.map(sh => {
            const sb = sh.boundingBox();
            return `${fmtVec(sb.min)}..${fmtVec(sb.max)} vol=${Math.round(sh.volume())}`;
          })
        });
      }
    }

    const ports = out.session?.ports || [];
    const size = [0, 1, 2].map(i => +(max[i] - min[i]).toFixed(1));
    console.log(
      `OK   ${label.padEnd(36)} n=${shapes.length} sh=${String(totalShells).padStart(2)} warn=${vWarns.length} size=${fmtVec(size)} ports=${ports.length}`
    );

    if (vWarns.length > 0 && opts.detail) {
      for (const w of vWarns) console.log(`  [WARN] ${w.code}${w.nodeId ? ` (${w.nodeId})` : ''}: ${w.message}`);
    }
    if (opts.detail) {
      for (const cd of colorDetails) {
        console.log(`  color=${cd.color} shells=${cd.shells.length}`);
        cd.shells.forEach((s, idx) => console.log(`    [${idx}] ${s}`));
      }
      if (ports.length > 0) {
        const pStr = ports.map((p, i) => `P${i}: ${fmtVec(p.point)} -> ${fmtVec(p.direction, 2)}`).join(' | ');
        console.log(`  ports: ${pStr}`);
      }
    }
  }

  let syncOk = true;
  if (opts.syncCheck) {
    syncOk = runSyncCheck();
  }

  console.log(`\nTOTAL=${files.length} ERRORS=${errors} WARNINGS=${totalWarnings} SYNC=${opts.syncCheck ? (syncOk ? 'OK' : 'FAIL') : 'SKIP'}`);
  if (errors > 0 || !syncOk) {
    process.exit(1);
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});

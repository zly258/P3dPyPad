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

const CATEGORY_MAP = {
  'custom_scripts/01_flanges': '01 法兰垫片 (Flanges & Gaskets)',
  'custom_scripts/02_pipe_fittings': '02 管道管件 (Pipe Fittings)',
  'custom_scripts/03_valves': '03 阀门类 (Valves)',
  'custom_scripts/04_instruments': '04 仪表构件 (Instruments)',
  'custom_scripts/05_supports': '05 定制支吊架 (Custom Supports)',
  'custom_scripts/06_equipment': '06 工艺设备 (Equipment)',
  'custom_scripts/07_specialty': '07 特种管件 (Specialty)',
  'supports/cd_zd2010': '08 电力标准 CD/ZD 2010 支吊架',
  'supports/hgt_21629': '09 化工标准 HG/T 21629 支架'
};

function copyRecursive(src, dst) {
  if (!fs.existsSync(src)) return;
  const stat = fs.statSync(src);
  if (stat.isDirectory()) {
    const base = path.basename(src);
    // 原厂构件缓存目录不入 Web 资产：它由 vendor_py311.zip 物化而来，
    // 数量大（2930 个）且 manifest 本来就排除 system_defaults。
    if (base === 'system_defaults') return;
    // 下划线开头的目录是内部目录（_libs 集中存放元件库/等级库二进制、_benchmarks 测试夹具），
    // 既不进构件树也不进 Web 资产（元件库是本地 Plant 3D 部署产物，Web 端只用 .py 脚本）。
    if (base.startsWith('_')) return;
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

function scanAndBuildManifest(dir, rel = '') {
  let list = [];
  if (!fs.existsSync(dir)) return list;

  for (const item of fs.readdirSync(dir)) {
    // 排除系统脚本目录，不计入 manifest
    if (item === 'system_defaults') continue;
    const full = path.join(dir, item);
    const subRel = rel ? `${rel}/${item}` : item;
    const stat = fs.statSync(full);
    if (stat.isDirectory()) {
      list = list.concat(scanAndBuildManifest(full, subRel));
    } else if (item.endsWith('.py')) {
      const content = fs.readFileSync(full, 'utf-8');
      const filename = path.basename(item, '.py');
      let title = filename;
      let desc = '';

      const actMatch = content.match(/@activate\s*\(([\s\S]*?)\)/);
      if (actMatch) {
        const sMatch = actMatch[1].match(/TooltipShort\s*=\s*[uU]?["']([^"']+)["']/);
        const lMatch = actMatch[1].match(/TooltipLong\s*=\s*[uU]?["']([^"']+)["']/);
        if (sMatch) title = sMatch[1];
        if (lMatch) desc = lMatch[1];
      }

      const normRel = subRel.replace(/\\/g, '/');
      const dirKey = Object.keys(CATEGORY_MAP).find(k => normRel.startsWith(k));
      const catName = dirKey ? CATEGORY_MAP[dirKey] : '其他构件';

      list.push({
        id: normRel,
        filename: item,
        name: filename,
        title: title !== filename ? `${filename} (${title})` : filename,
        category: catName,
        path: `public/pyscripts/${normRel}`,
        description: desc
      });
    }
  }
  return list;
}

export function syncPyScripts() {
  console.log('正在同步 pyscripts/ 资产到 web/public/pyscripts/...');
  copyRecursive(srcDir, dstDir);
  console.log('正在解析并生成 pyscripts_manifest.json 资产清单...');
  const allScripts = scanAndBuildManifest(dstDir);
  fs.writeFileSync(manifestPath, JSON.stringify(allScripts, null, 2), 'utf-8');
  console.log(`同步完成！共索引 ${allScripts.length} 个参数化构件脚本资产。`);
  return allScripts;
}

// 允许命令行直接执行
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  syncPyScripts();
}

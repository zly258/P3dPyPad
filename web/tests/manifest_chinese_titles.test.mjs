// -*- coding: utf-8 -*-
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  CATEGORY_MAP,
  OTHER_CATEGORY,
  extractActivateBlock,
  extractScriptTitleAndDesc,
  scanAndBuildManifest
} from '../sync_pyscripts.js';
import { extractScriptMetadata } from '../src/transpiler.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '../..');
const pyscriptsDir = path.join(repoRoot, 'pyscripts');
const appPath = path.resolve(__dirname, '../src/app.js');
const i18nPath = path.resolve(__dirname, '../src/i18n.js');

const ZH_RE = /[\u4e00-\u9fff]/;

test('1. extractScriptTitleAndDesc 正确解析 @activate 内含括号/引号/多行的 TooltipShort 与 TooltipLong', () => {
  const sample = `
# -*- coding: utf-8 -*-
@activate(
    Group="Blind",
    TooltipShort=u"大直径管道盲板法兰 (ASME B16.47 A/B)",
    # 注释里的 ) 不应截断
    TooltipLong=u"ASME B16.47 Series A / Series B 大直径钢制管法兰盖（盲法兰）(DN650~DN1500)",
    LengthUnit="mm",
    Ports="1"
)
def BLIND_B1647_AB(s, D=660.4):
    pass
`;
  const block = extractActivateBlock(sample);
  assert.ok(block && block.includes('Ports="1"'), '@activate 参数体应完整提取到最后一个闭合括号');

  const { shortTitle, description } = extractScriptTitleAndDesc(sample);
  assert.equal(shortTitle, '大直径管道盲板法兰 (ASME B16.47 A/B)');
  assert.equal(description, 'ASME B16.47 Series A / Series B 大直径钢制管法兰盖（盲法兰）(DN650~DN1500)');

  // 同时验证 transpiler.js::extractScriptMetadata 也不会被括号截断
  const meta = extractScriptMetadata(sample);
  assert.equal(meta.title, '大直径管道盲板法兰 (ASME B16.47 A/B)');
  assert.equal(meta.description, 'ASME B16.47 Series A / Series B 大直径钢制管法兰盖（盲法兰）(DN650~DN1500)');
  assert.equal(meta.functionName, 'BLIND_B1647_AB');
});

test('2. TooltipShort 缺失时按 Python GUI 口径回退至文件前部首条中文注释', () => {
  const sampleShort = `
# -*- coding: utf-8 -*-
# FLANGE_WN: 对焊钢制管法兰（GB/T 9115）
@activate(Group="Flange", Ports="2")
def FLANGE_WN(s, D=100.0):
    pass
`;
  const r1 = extractScriptTitleAndDesc(sampleShort);
  assert.equal(r1.shortTitle, '对焊钢制管法兰（GB/T 9115）');

  const sampleLong = `
# -*- coding: utf-8 -*-
# DEMO_LONG: 这是一个超过二十八个汉字长度的化工工艺管道专用参数化构件中文说明标题
def DEMO_LONG(s, D=100.0):
    pass
`;
  const r2 = extractScriptTitleAndDesc(sampleLong);
  assert.ok(r2.shortTitle.endsWith('…'), '超长注释应截断并附加省略号');
  assert.equal(r2.shortTitle.length, 29);
});

test('3. CATEGORY_MAP 包含 custom_scripts/13_YOULI_UPVC_CPVC 与全套支吊架分类且无编号冲突', () => {
  assert.ok(CATEGORY_MAP['custom_scripts/13_YOULI_UPVC_CPVC'], '应包含 custom_scripts/13_YOULI_UPVC_CPVC 中文分类');
  assert.match(CATEGORY_MAP['custom_scripts/13_YOULI_UPVC_CPVC'], /^13\s+.*YOULI/);
  assert.ok(CATEGORY_MAP['supports/cd_zd2010']);
  assert.ok(CATEGORY_MAP['supports/hgt_21629']);

  const prefixes = Object.values(CATEGORY_MAP).map(v => v.slice(0, 2));
  assert.equal(new Set(prefixes).size, prefixes.length, '分类序号不应重号');
});

test('4. 仓库真实脚本校验：BLIND_B1647_AB / YOULI_BUSHING_SW_GB / supports 全量中文覆盖', () => {
  assert.ok(fs.existsSync(pyscriptsDir), `未找到 pyscripts 目录: ${pyscriptsDir}`);
  const manifest = scanAndBuildManifest(pyscriptsDir);
  assert.ok(manifest.length >= 635, `应至少索引 635 个构件脚本，实得 ${manifest.length}`);

  const byName = new Map(manifest.map(item => [item.name, item]));

  // 含括号标题样本 1：BLIND_B1647_AB
  const blind = byName.get('BLIND_B1647_AB');
  assert.ok(blind, '应包含 BLIND_B1647_AB');
  assert.equal(blind.short_title, '大直径管道盲板法兰 (ASME B16.47 A/B)');
  assert.equal(blind.title, '大直径管道盲板法兰 (ASME B16.47 A/B) (BLIND_B1647_AB)');
  assert.ok(ZH_RE.test(blind.description), 'BLIND_B1647_AB 应有中文描述');

  // 样本 2：YOULI_BUSHING_SW_GB（13_YOULI_UPVC_CPVC 分类）
  const youli = byName.get('YOULI_BUSHING_SW_GB');
  assert.ok(youli, '应包含 YOULI_BUSHING_SW_GB');
  assert.equal(youli.short_title, '上海佑利承插补芯');
  assert.equal(youli.title, '上海佑利承插补芯 (YOULI_BUSHING_SW_GB)');
  assert.equal(youli.category, CATEGORY_MAP['custom_scripts/13_YOULI_UPVC_CPVC']);
  assert.ok(ZH_RE.test(youli.description), 'YOULI_BUSHING_SW_GB 应有中文描述');

  // supports 脚本样本：ZD_101
  const zd101 = byName.get('ZD_101');
  assert.ok(zd101, '应包含 supports 脚本 ZD_101');
  assert.equal(zd101.short_title, '101双孔管夹');
  assert.equal(zd101.title, '101双孔管夹 (ZD_101)');
  assert.equal(zd101.category, CATEGORY_MAP['supports/cd_zd2010']);
  assert.ok(ZH_RE.test(zd101.description), 'ZD_101 应有中文描述');

  // 清单应自动排除公共库 p3d_cad_ext 与测试脚本 test_scripts
  const leaked = manifest.filter(
    item => item.id.startsWith('custom_scripts/p3d_cad_ext/') || item.id.startsWith('test_scripts/')
  );
  assert.equal(leaked.length, 0, `不应索引公共库或测试脚本: ${leaked.map(i => i.id).join(', ')}`);

  // 全量检查：全部入树脚本必须有中文 short_title 且不落入 99 其他构件
  const missingZh = manifest.filter(item => !item.short_title || !ZH_RE.test(item.short_title));
  assert.equal(
    missingZh.length,
    0,
    `存在缺失中文 short_title 的脚本: ${missingZh.slice(0, 5).map(i => i.id).join(', ')}`
  );

  const otherCatItems = manifest.filter(item => item.category === OTHER_CATEGORY);
  assert.equal(
    otherCatItems.length,
    0,
    `存在未分类落入 99 其他构件的脚本: ${otherCatItems.slice(0, 5).map(i => i.id).join(', ')}`
  );
});

test('5. 静态检查 app.js 与 i18n.js：树/下拉/预览/搜索使用 short_title 且保留实时视口规范', () => {
  const appSrc = fs.readFileSync(appPath, 'utf-8');
  const i18nSrc = fs.readFileSync(i18nPath, 'utf-8');

  // 确认使用 short_title 辅助函数，并在树、下拉、预览卡与搜索中调用
  assert.match(appSrc, /item\.short_title/);
  assert.match(appSrc, /function getItemShortTitle\(/);
  assert.match(appSrc, /function matchesScriptQuery\(/);
  assert.match(appSrc, /function buildItemTooltip\(/);
  assert.match(appSrc, /function updatePreviewInfoCard\(/);

  // 左侧树主列为 tree-item-title（中文名优先），次列为 tree-item-name（英文脚本名）
  const treeBlockStart = appSrc.indexOf('function renderScriptTree(');
  const treeBlockEnd = appSrc.indexOf('function updateTreeSelection(');
  const treeBlock = appSrc.slice(treeBlockStart, treeBlockEnd);
  assert.ok(treeBlock.includes('getItemShortTitle(item)'), 'renderScriptTree 应读取 short_title');
  assert.ok(
    treeBlock.indexOf("primaryEl.className = 'tree-item-title'") <
      treeBlock.indexOf("secondaryEl.className = 'tree-item-name'"),
    '左侧树应以中文名 (tree-item-title) 为主列，英文脚本名 (tree-item-name) 为次列'
  );
  assert.ok(treeBlock.includes('itemEl.title = buildItemTooltip(item)'), '左侧树应设置多行中文 tooltip');

  // 下拉选择框使用 short_title 且格式为 中文名 (脚本名)
  const dropBlockStart = appSrc.indexOf('function renderScriptDropdown(');
  const dropBlockEnd = appSrc.indexOf('async function loadInitialScript(');
  const dropBlock = appSrc.slice(dropBlockStart, dropBlockEnd);
  assert.ok(dropBlock.includes('getItemShortTitle(item)'), 'renderScriptDropdown 应使用 short_title');
  assert.ok(dropBlock.includes('${shortTitle} (${item.name})'), '中文下拉项应为 中文名 (脚本名)');

  // i18n 英文分类对照表同步更新 13_YOULI_UPVC_CPVC 与顺延的 14/15 支吊架分类
  assert.ok(i18nSrc.includes('13 佑利 UPVC/CPVC 管件 (YOULI UPVC/CPVC)'), 'i18n.js 应包含 13 佑利 UPVC/CPVC 管件 英文映射');
  assert.ok(i18nSrc.includes('14 电力标准 CD/ZD 2010 支吊架 (Power Supports)'));
  assert.ok(i18nSrc.includes('15 化工标准 HG/T 21629 支吊架 (HG/T 21629 Supports)'));
});

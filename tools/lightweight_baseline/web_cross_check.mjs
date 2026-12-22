// 网页端 manifold 内核 × 桌面 manifold 同参数交叉比对（真 pyscripts，非合成脚本）
// 用法: node tools/lightweight_baseline/web_cross_check.mjs
// 判定: 体积相对差 <=2% 且 三边差 <=2mm 为 PASS
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(here, '../..');
const PARAMS = JSON.parse(fs.readFileSync(path.join(REPO, 'tools/lightweight_baseline/web_cross_params.json'), 'utf8'));

const kernel = await import(pathToFileURL(path.join(REPO, 'web/src/kernel.js')).href);
const transpiler = await import(pathToFileURL(path.join(REPO, 'web/src/transpiler.js')).href);
await kernel.initKernel();

function dimsOf(shape) {
  const m = shape.manifold || shape;
  const bb = m.boundingBox();
  return [bb.max[0] - bb.min[0], bb.max[1] - bb.min[1], bb.max[2] - bb.min[2]].sort((a, b) => b - a);
}

const results = [];
let pass = 0, fail = 0, err = 0;
for (const [stem, d] of Object.entries(PARAMS)) {
  let code;
  try { code = fs.readFileSync(d.abs_path, 'utf8'); } catch { err++; continue; }
  try {
    const res = await transpiler.runPlant3dScript(code, d.params, kernel);
    if (!res.success || !res.shape) { results.push({ stem, ok: false, why: 'null shape' }); fail++; continue; }
    const st = res.shape;
    const vol = st.volume ? st.volume() : st.manifold.volume();
    const wd = dimsOf(st).map((x) => +x.toFixed(1));
    const dd = d.desktop_dims;
    const vr = d.desktop_vol ? Math.abs(vol - d.desktop_vol) / Math.abs(d.desktop_vol) : 1;
    const dm = Math.max(...wd.map((x, i) => Math.abs(x - dd[i])));
    const ok = vr <= 0.02 && dm <= 2.0;
    if (ok) pass++; else fail++;
    results.push({ stem, ok, vol_rel: +vr.toFixed(4), dim_dev: +dm.toFixed(2), web_vol: Math.round(vol), desktop_vol: d.desktop_vol, web_dims: wd, desktop_dims: dd });
  } catch (e) {
    err++;
    results.push({ stem, ok: false, why: String(e.message || e).slice(0, 140) });
  }
}
const out = path.join(REPO, '.tmp/web_cross_check.json');
fs.writeFileSync(out, JSON.stringify({ pass, fail, err, total: Object.keys(PARAMS).length, results }, null, 1));
console.log('WEB CROSS-CHECK: pass=%d fail=%d err=%d / %d -> %s', pass, fail, err, Object.keys(PARAMS).length, out);
const bad = results.filter((r) => !r.ok).sort((a, b) => (b.vol_rel || 9) - (a.vol_rel || 9));
for (const r of bad.slice(0, 20)) console.log('  BAD %-28s %s', r.stem, r.why || ('vol_rel=' + r.vol_rel + ' dim_dev=' + r.dim_dev + 'mm'));
process.exit(fail + err > 0 ? 1 : 0);

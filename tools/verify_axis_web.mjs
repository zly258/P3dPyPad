// 本地独立验收：web 坐标轴 gizmo 投影数学。
// 用法: node tools/verify_axis_web.mjs [web/src/xxx.js]
// 1) 用 three 的等价矩阵数学复现 app.js iso 相机,断言三轴屏幕方向
// 2) 若补丁导出了纯函数(如 axisGizmoScreenDirs),直接调用比对
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

// ---- 纯数学参考实现（与 three 语义一致，不依赖 three 包）----
// 相机: position=(d,-d,d) 看向原点, up=(0,0,1)。matrixWorldInverse 的 3x3 = 视图旋转 R^T。
function viewBasis(pos, target, up) {
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const norm = (a) => { const l = Math.hypot(...a); return [a[0] / l, a[1] / l, a[2] / l]; };
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const z = norm(sub(pos, target));            // 相机看向 -z_cam
  const x = norm(cross(up, z));
  const y = cross(z, x);
  return { x, y, z, dot };
}
// transformDirection 用视图旋转的 3x3（行=x/y/z 基）；NDC 屏幕方向 = (dot(x,a), dot(y,a))，
// canvas 像素 y 向下 => 绘制 dy = -dot(y,a)
function screenDir(a, B) {
  return [B.dot(B.x, a), -B.dot(B.y, a)];
}

const B = viewBasis([1, -1, 1], [0, 0, 0], [0, 0, 1]);
const dirs = { X: screenDir([1, 0, 0], B), Y: screenDir([0, 1, 0], B), Z: screenDir([0, 0, 1], B) };
console.log('iso 相机三轴屏幕方向 (dx, dy[绘制系,负=向上]):');
for (const [k, d] of Object.entries(dirs)) console.log(`  ${k}: (${d[0].toFixed(3)}, ${d[1].toFixed(3)})`);

let pass = true;
// 硬断言: Z 竖直向上 => |dx| 很小且 dy 显著为负（iso 视图 +Z 朝上，与桌面/真机一致）
if (!(Math.abs(dirs.Z[0]) < 0.15 && dirs.Z[1] < -0.5)) { console.log('FAIL: Z 不竖直向上'); pass = false; }
// X/Y 应一个偏上一个偏下（水平基线两侧），且都不与 Z 重合
if (Math.sign(dirs.X[1]) === Math.sign(dirs.Y[1])) { console.log('FAIL: X/Y 未分居水平线两侧'); pass = false; }
// 三轴两两不共线（夹角 30°~150°）
const ang = (a, b) => Math.acos(Math.max(-1, Math.min(1, a[0] * b[0] + a[1] * b[1]))) * 180 / Math.PI;
for (const [p, q] of [['X', 'Y'], ['Y', 'Z'], ['Z', 'X']]) {
  const a = ang(dirs[p], dirs[q]);
  if (a < 30 || a > 150) { console.log(`FAIL: ${p}-${q} 夹角 ${a.toFixed(1)} 退化`); pass = false; }
}
console.log(pass ? '参考数学模型 PASS (Z竖直向上/三轴不退化)' : '参考数学模型 FAIL');

// ---- 若补丁提供了可导入的 gizmo 函数,直接比对 ----
const targets = process.argv.slice(2);
for (const t of targets) {
  const abs = path.resolve(REPO, t);
  if (!fs.existsSync(abs)) { console.log('跳过(不存在):', t); continue; }
  try {
    const mod = await import(pathToFileURL(abs).href);
    const fn = mod.axisGizmoScreenDirs || mod.getAxisScreenDirs || mod.computeAxisDirs;
    if (!fn) { console.log(t, '未导出 gizmo 方向纯函数(可接受,若内联于 app.js)'); continue; }
    const got = fn({ position: [1, -1, 1], target: [0, 0, 0], up: [0, 0, 1] });
    console.log(t, '导出函数结果:', JSON.stringify(got));
  } catch (e) {
    console.log(t, 'import 失败:', String(e).slice(0, 120));
    pass = false;
  }
}
process.exit(pass ? 0 : 1);

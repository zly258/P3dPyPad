// -*- coding: utf-8 -*-
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const gizmoPath = path.resolve(__dirname, '../src/axis_gizmo.js');
const appPath = path.resolve(__dirname, '../src/app.js');

async function loadAxisGizmoModule() {
  try {
    return await import('../src/axis_gizmo.js');
  } catch (_) {
    // 兼容未配置 "type": "module" 的 Node 环境
    const b64 = fs.readFileSync(gizmoPath).toString('base64');
    return await import(`data:text/javascript;base64,${b64}`);
  }
}

/**
 * 构造与 Three.js Camera.lookAt(0,0,0) 完全等价的 matrixWorldInverse（列主序 4x4）
 */
function makeLookAtViewMatrix(eye, up = [0, 0, 1]) {
  const norm = v => {
    const l = Math.hypot(v[0], v[1], v[2]) || 1;
    return [v[0] / l, v[1] / l, v[2] / l];
  };
  const cross = (a, b) => [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0]
  ];
  const zc = norm(eye);
  const xc = norm(cross(up, zc));
  const yc = norm(cross(zc, xc));
  return {
    elements: [
      xc[0], yc[0], zc[0], 0,
      xc[1], yc[1], zc[1], 0,
      xc[2], yc[2], zc[2], 0,
      0,     0,     0,     1
    ]
  };
}

function angleDeg2D(a, b) {
  const dot = a.dx * b.dx + a.dy * b.dy;
  const na = Math.hypot(a.dx, a.dy);
  const nb = Math.hypot(b.dx, b.dy);
  const cos = Math.max(-1, Math.min(1, dot / (na * nb)));
  return (Math.acos(cos) * 180) / Math.PI;
}

test('1. 无浏览器 DOM 环境下可安全加载 axis_gizmo 模块且配色符合规范', async () => {
  assert.equal(typeof document, 'undefined');
  assert.equal(typeof Image, 'undefined');
  const mod = await loadAxisGizmoModule();
  assert.equal(mod.AXIS_GIZMO_COLORS.X, '#d64545');
  assert.equal(mod.AXIS_GIZMO_COLORS.Y, '#3a9d3a');
  assert.equal(mod.AXIS_GIZMO_COLORS.Z, '#3a6fd6');
});

test('2. app.js SE 等轴测相机 (d,-d,d) + up=(0,0,1) 投影方向与等轴测 120° 几何特征', async () => {
  const { projectAxisDirections } = await loadAxisGizmoModule();
  const d = 400;
  const seIsoCam = { matrixWorldInverse: makeLookAtViewMatrix([d, -d, d], [0, 0, 1]) };
  const dirs = projectAxisDirections(seIsoCam);
  const by = Object.fromEntries(dirs.map(it => [it.label, it]));

  // +Z 竖直向上 (dx ≈ 0, dy ≈ -0.8165)
  assert.ok(Math.abs(by.Z.dx) < 1e-6, `Z.dx 应接近 0，实得 ${by.Z.dx}`);
  assert.ok(by.Z.dy < -0.81 && by.Z.dy > -0.82, `Z.dy 应约为 -0.8165，实得 ${by.Z.dy}`);

  // +X 指向右下 (+0.7071, +0.4082)
  assert.ok(by.X.dx > 0.70 && by.X.dy > 0.40, `SE iso 下 +X 应指向右下，实得 (${by.X.dx}, ${by.X.dy})`);

  // SE 象限 (+X, -Y, +Z) 中，-Y 指向左下，故 +Y 指向右上 (+0.7071, -0.4082)
  assert.ok(by.Y.dx > 0.70 && by.Y.dy < -0.40, `SE iso 下 +Y 应指向右上，实得 (${by.Y.dx}, ${by.Y.dy})`);

  // 三条朝向相机的正交象限棱 (+X, -Y, +Z) 两两屏幕夹角精确 120°
  const negY = { dx: -by.Y.dx, dy: -by.Y.dy };
  assert.ok(Math.abs(angleDeg2D(by.Z, by.X) - 120) < 1e-3);
  assert.ok(Math.abs(angleDeg2D(by.Z, negY) - 120) < 1e-3);
  assert.ok(Math.abs(angleDeg2D(by.X, negY) - 120) < 1e-3);
  // 同时验证 +X/+Y、+Y/+Z 夹角为 60°
  assert.ok(Math.abs(angleDeg2D(by.X, by.Y) - 60) < 1e-3);
  assert.ok(Math.abs(angleDeg2D(by.Y, by.Z) - 60) < 1e-3);
});

test('3. NE 等轴测相机 (+d,+d,+d) 三正轴 (+X,+Y,+Z) 两两屏幕夹角精确 120°', async () => {
  const { projectAxisDirections } = await loadAxisGizmoModule();
  const neIsoCam = { matrixWorldInverse: makeLookAtViewMatrix([400, 400, 400], [0, 0, 1]) };
  const by = Object.fromEntries(projectAxisDirections(neIsoCam).map(it => [it.label, it]));

  assert.ok(Math.abs(by.Z.dx) < 1e-6 && by.Z.dy < -0.81);
  assert.ok(Math.abs(angleDeg2D(by.X, by.Y) - 120) < 1e-3);
  assert.ok(Math.abs(angleDeg2D(by.Y, by.Z) - 120) < 1e-3);
  assert.ok(Math.abs(angleDeg2D(by.Z, by.X) - 120) < 1e-3);
});

test('4. drawAxisGizmoOnCanvas 在无浏览器 Mock 2D Context 下完整绘制三色箭头、白描边与标签', async () => {
  const { drawAxisGizmoOnCanvas } = await loadAxisGizmoModule();
  const isoCam = { matrixWorldInverse: makeLookAtViewMatrix([400, -400, 400], [0, 0, 1]) };

  const log = { strokes: 0, fills: 0, haloUsed: false, colors: new Set(), labels: [] };
  const makeCtx = (w, h) => ({
    canvas: { width: w, height: h },
    save() {},
    restore() {},
    beginPath() {},
    closePath() {},
    moveTo() {},
    lineTo() {},
    arc() {},
    stroke() {
      log.strokes++;
      log.colors.add(this.strokeStyle);
      if (String(this.strokeStyle).includes('255, 255, 255')) log.haloUsed = true;
    },
    fill() {
      log.fills++;
      log.colors.add(this.fillStyle);
    },
    strokeText() {},
    fillText(txt, x, y) {
      log.labels.push({ txt, x, y });
      log.colors.add(this.fillStyle);
    }
  });

  // 大图 1280x720：必须绘制 X/Y/Z 字母与三色箭头，且位于左下角区域
  const res = drawAxisGizmoOnCanvas(makeCtx(1280, 720), 720, isoCam);
  assert.ok(log.haloUsed, '必须绘制白色描边 (halo)');
  assert.ok(log.strokes >= 6 && log.fills >= 6);
  assert.deepEqual(log.labels.map(l => l.txt).sort(), ['X', 'Y', 'Z']);
  assert.ok(log.colors.has('#d64545') && log.colors.has('#3a9d3a') && log.colors.has('#3a6fd6'));
  assert.ok(res.origin.x < 720 * 0.25 && res.origin.y > 720 * 0.75, '原点应位于左下角');

  // 小图 64x64：省略字母仅保留三色箭头
  const smallLabels = [];
  const smallCtx = { ...makeCtx(64, 64), fillText(txt) { smallLabels.push(txt); } };
  drawAxisGizmoOnCanvas(smallCtx, 64, isoCam);
  assert.equal(smallLabels.length, 0);
});

test('5. 实时视口左下角坐标轴接入与快照功能移除静态回归', () => {
  const src = fs.readFileSync(appPath, 'utf-8');
  const html = fs.readFileSync(path.resolve(__dirname, '../index.html'), 'utf-8');
  const css = fs.readFileSync(path.resolve(__dirname, '../src/style.css'), 'utf-8');
  const i18n = fs.readFileSync(path.resolve(__dirname, '../src/i18n.js'), 'utf-8');

  // 实时视口左下角坐标轴已接入，且原点 THREE.AxesHelper 已移除
  assert.match(src, /import\s*\{\s*drawAxisGizmoOnCanvas,\s*projectAxisDirections\s*\}\s*from\s*'\.\/axis_gizmo\.js'/);
  assert.match(src, /initAxisGizmoOverlay\(/);
  assert.match(src, /updateAxisGizmo\(/);
  assert.match(src, /drawAxisGizmoOnCanvas\(axisGizmoCtx/);
  assert.match(src, /controls\.addEventListener\('change',\s*updateAxisGizmo\)/);
  assert.doesNotMatch(src, /AxesHelper|CAD_AXES/);
  assert.match(html, /id="axis-gizmo-canvas"/);
  assert.match(css, /\.md-axis-gizmo-canvas/);

  // 「生成轴测图/预览图」相关 DOM、JS、CSS、i18n 已彻底移除
  assert.doesNotMatch(html, /btn-snapshot|snapshot-modal|tab-preview-clean|tab-preview-annotated|btn-download-snapshot|btn-download-all/);
  assert.doesNotMatch(src, /generatePreviewSnapshot|composeSnapshotWithAxisGizmo|showSnapshotModal|switchPreviewTab|downloadFile|btnSnapshot|snapshotModal/);
  assert.doesNotMatch(css, /\.md-dialog-scrim|\.md-snapshot-img/);
  assert.doesNotMatch(i18n, /btn_snapshot|loading_snapshot|dialog_title|snapshot_meta_clean|snapshot_meta_annotated/);

  // 保留视角预设与渲染模式切换，以及 runScriptInWorker + initOpenCascade 回退逻辑
  assert.match(html, /id="btn-iso"/);
  assert.match(html, /id="btn-top"/);
  assert.match(html, /id="btn-front"/);
  assert.match(html, /id="btn-side"/);
  assert.match(html, /id="btn-fit"/);
  assert.match(html, /id="render-mode-select"/);
  assert.match(src, /kernel\.runScriptInWorker\(/);
  assert.match(src, /initOpenCascade\(null,\s*\{\s*disableWorker:\s*true\s*\}\)/);
});

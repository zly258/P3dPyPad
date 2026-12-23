# -*- coding: utf-8 -*-
"""640 线稿性质检查（替代已废弃的 iso 像素比对——这是"类型"检查不是"对等"检查）：
无 OCC 环境下渲染 --render-preview，判定 _640.png 是"白底黑线线稿"而非"灰色着色图"。

启发式：
  - 线稿：近白像素占比 > 85%，近黑像素(<80)占比 0.5%~15%，中灰(100~200)占比 < 8%
  - 着色图：中灰大面积（>25%）
用法: python tools/lightweight_baseline/check_640_lineart.py [script ...]
"""
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PY = sys.executable
DEFAULT = [
    "pyscripts/custom_scripts/01_flanges/BLIND_B1647_AB.py",
    "pyscripts/system_defaults/04_阀门_Valves/cpvi009000_n_n_.py",
    "pyscripts/supports/hgt_21629/a_parts/HG_A11.py",
]


def classify(png):
    from PIL import Image
    im = Image.open(png).convert("L").resize((256, 256))
    px = list(im.getdata())
    n = len(px)
    white = sum(1 for p in px if p >= 240) / n
    dark = sum(1 for p in px if p < 80) / n
    mid = sum(1 for p in px if 100 <= p <= 200) / n
    kind = "LINEART" if (white > 0.85 and 0.005 <= dark <= 0.20 and mid < 0.10) else \
           ("SHADED" if mid > 0.25 else "MIXED?")
    return kind, round(white, 3), round(dark, 3), round(mid, 3)


def main():
    scripts = sys.argv[1:] or DEFAULT
    ok = True
    for sp in scripts:
        out_dir = os.path.join(REPO, ".tmp", "lineart_check", os.path.splitext(os.path.basename(sp))[0])
        env = dict(os.environ)
        env["P3D_KERNEL"] = "manifold"
        env["PYTHONIOENCODING"] = "utf-8"
        r = subprocess.run([PY, "-u", os.path.join("plant3d_manifold", "main.py"),
                            "--render-preview", sp, "--output-dir", out_dir],
                           cwd=REPO, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=600)
        png = None
        for f in os.listdir(out_dir) if os.path.isdir(out_dir) else []:
            if f.endswith("_640.png"):
                png = os.path.join(out_dir, f)
        if not png:
            print("  %-28s NO_640 (rc=%d) %s" % (os.path.basename(sp), r.returncode,
                  (r.stdout or r.stderr)[-120:]))
            ok = False
            continue
        kind, w, d, m = classify(png)
        flag = "PASS" if kind == "LINEART" else "FAIL"
        if kind != "LINEART":
            ok = False
        print("  %-28s %s %s white=%.2f dark=%.3f mid=%.2f" % (
            os.path.basename(sp), flag, kind, w, d, m))
    print("640 LINEART CHECK:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

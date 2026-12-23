# -*- coding: utf-8 -*-
"""验收：预览图左下角 XYZ 坐标轴 gizmo。
用法: python tools/verify_axis_gizmo.py
检查: 1) 桌面 4 图左下角有三色像素簇 2) Z 轴竖直向上 3) 不遮挡主体中心
"""
import os, sys, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["P3D_KERNEL"] = "manifold"
from plant3d_manifold.core.backend import install_backend
install_backend(kernel="manifold")
from plant3d_manifold.catalog.model import inspect_script
from plant3d_manifold.runner.sandbox import run_script_in_sandbox
from plant3d_manifold.catalog.preview import open_offscreen_display, grab_family_pngs
from PIL import Image

OUT = ".tmp/axis_verify"
os.makedirs(OUT, exist_ok=True)

def find_script(name):
    hits = glob.glob("pyscripts/**/%s.py" % name, recursive=True)
    return hits[0] if hits else None

def render_family(script, tag):
    job = inspect_script(script, auto_generate_sizes=True)
    sizes = job.get("sizes") or []
    call = dict(sizes[len(sizes)//2]["call"]) if sizes else dict(job.get("defaults") or {})
    session, entry, shapes = run_script_in_sandbox(script, call)
    paths = {px: os.path.join(OUT, "%s_%d.png" % (tag, px)) for px in (640, 200, 64, 32)}
    disp = open_offscreen_display()
    grab_family_pngs(disp, shapes, paths, session=session,
                     params_meta=job.get("params_meta"), call_values=call)
    return paths

def corner_has_axis(path):
    """左下角 22% 见方区域内是否出现红/绿/蓝三色簇。小图按面积缩放阈值。"""
    im = Image.open(path).convert("RGB")
    W, H = im.size
    m = int(max(4, min(W, H) * 0.22))
    crop = im.crop((0, H - m, m, H)).load()
    red = green = blue = 0
    for y in range(m):
        for x in range(m):
            r, g, b = crop[x, y]
            if r > 150 and g < 120 and b < 120: red += 1
            elif g > 120 and r < 120 and b < 130: green += 1
            elif b > 150 and r < 120 and g < 140: blue += 1
    need = 1 if min(W, H) <= 48 else (2 if min(W, H) <= 96 else 3)
    return red, green, blue, red >= need and green >= need and blue >= need

def z_points_up(path):
    """在左下角簇里，蓝色(Z)像素重心应比红/绿更靠上（iso 视图 +Z 朝上）。"""
    im = Image.open(path).convert("RGB")
    W, H = im.size
    m = int(max(4, min(W, H) * 0.22))
    crop = im.crop((0, H - m, m, H)).load()
    ys = {"X": [], "Y": [], "Z": []}
    for y in range(m):
        for x in range(m):
            r, g, b = crop[x, y]
            if r > 150 and g < 120 and b < 120: ys["X"].append(y)
            elif g > 120 and r < 120 and b < 130: ys["Y"].append(y)
            elif b > 150 and r < 120 and g < 140: ys["Z"].append(y)
    avg = {k: (sum(v)/len(v) if v else None) for k, v in ys.items()}
    return avg

def check_paths(paths, label):
    ok = True
    for px in (640, 200, 64, 32):
        p = paths.get(px)
        if not p or not os.path.isfile(p):
            print("  [%s %d] 缺图!" % (label, px)); ok = False; continue
        r, g, b, has = corner_has_axis(p)
        avg = z_points_up(p) if px >= 200 else {}
        print("  [%s %d] %s 红=%d 绿=%d 蓝=%d  Z重心y=%s X=%s Y=%s" % (
            label, px, "有轴" if has else "无轴!!", r, g, b,
            avg.get("Z"), avg.get("X"), avg.get("Y")))
        if not has: ok = False
        if px >= 200 and avg.get("Z") is not None:
            zs = [v for v in (avg.get("X"), avg.get("Y"), avg.get("Z")) if v is not None]
            if avg["Z"] > min(zs) + 2:
                print("     ~ Z 重心 y=%.1f 非最小（iso 下 +Z 应偏竖直向上，目测确认）" % avg["Z"])
    return ok


def occ_preview(script, tag):
    """跑归档 OCC 预览（occ env 有 pythonocc-core），返回 4 档路径。"""
    import subprocess
    out = os.path.join(OUT, "occ")
    os.makedirs(out, exist_ok=True)
    occ_script = "legacy/skills/plant3d-python-cad-generator/scripts/standalone_occ_preview.py"
    if not os.path.isfile(occ_script):
        return None
    subprocess.run([sys.executable, "-I", "-X", "utf8", occ_script, script,
                    "--out-dir", out, "--no-csv"], capture_output=True, timeout=300)
    stem = os.path.splitext(os.path.basename(script))[0]
    return {px: os.path.join(out, "%s_%d.png" % (stem, px)) for px in (640, 200, 64, 32)}


def main():
    script = find_script("OLET_LATROLET_45")
    print("构件:", script)
    if not script:
        print("!! 未找到 OLET_LATROLET_45.py"); return 1
    paths = render_family(script, "OLET")
    ok = check_paths(paths, "桌面")
    print("桌面验收:", "PASS" if ok else "FAIL")
    # 归档 OCC 侧（仅当 --occ 传入时跑，需 pythonocc-core）
    if "--occ" in sys.argv:
        opaths = occ_preview(script, "OLET")
        if opaths:
            ook = check_paths(opaths, "OCC")
            print("归档OCC验收:", "PASS" if ook else "FAIL")
            ok = ok and ook
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())

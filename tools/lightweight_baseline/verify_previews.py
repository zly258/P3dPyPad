# -*- coding: utf-8 -*-
"""D1 复验：对代表性脚本分别用 OCC / Manifold 内核跑 --render-preview，
逐档 PNG 像素级比对（640 消隐线必须一致；200/64 着色图允许刻面级差异）。

用法: python tools/lightweight_baseline/verify_previews.py [script ...]
默认跑内置代表集（含此前缺陷样例）。输出 .tmp/preview_cmp/<stem>/{occ,mf}/
"""
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PY = sys.executable
OUTROOT = os.path.join(REPO, ".tmp", "preview_cmp")

DEFAULT_SCRIPTS = [
    "pyscripts/custom_scripts/01_flanges/BLIND_B1647_AB.py",
    "pyscripts/system_defaults/03_管件_PipeFittings/cpnl.py",
    "pyscripts/system_defaults/03_管件_PipeFittings/cpt2_n_n_n_.py",
    "pyscripts/system_defaults/04_阀门_Valves/cpvi009000_n_n_.py",
    "pyscripts/custom_scripts/02_pipe_fittings/ELBOW_180_GBT12459.py",
    "pyscripts/supports/hgt_21629/a_parts/HG_A11.py",
]


def render(kernel, script, out_dir):
    env = dict(os.environ)
    env["P3D_KERNEL"] = kernel
    env["PYTHONIOENCODING"] = "utf-8"
    os.makedirs(out_dir, exist_ok=True)
    r = subprocess.run(
        [PY, "-u", os.path.join("plant3d_occ", "main.py"), "--render-preview", script,
         "--output-dir", out_dir],
        cwd=REPO, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=600)
    line = ""
    for ln in (r.stdout or "").splitlines():
        if ln.strip().startswith("{"):
            line = ln.strip()
    try:
        return json.loads(line)
    except Exception:
        return {"ok": False, "stdout": (r.stdout or "")[-200:], "stderr": (r.stderr or "")[-200:]}


def compare(png_a, png_b):
    from PIL import Image, ImageChops
    ia = Image.open(png_a).convert("RGB")
    ib = Image.open(png_b).convert("RGB")
    if ia.size != ib.size:
        return {"size_match": False, "a": ia.size, "b": ib.size}
    d = ImageChops.difference(ia, ib).resize((128, 128))
    px = list(d.getdata())
    mean = sum(max(p) for p in px) / len(px)
    mx = max(max(p) for p in px)
    frac = sum(1 for p in px if max(p) > 40) / len(px)
    return {"size_match": True, "meanDiff": round(mean, 2), "maxDiff": mx,
            "fracStrongDiff": round(frac, 4), "identical": ia.tobytes() == ib.tobytes()}


def main():
    scripts = sys.argv[1:] or DEFAULT_SCRIPTS
    results = []
    for sp in scripts:
        stem = os.path.splitext(os.path.basename(sp))[0]
        d_occ = os.path.join(OUTROOT, stem, "occ")
        d_mf = os.path.join(OUTROOT, stem, "mf")
        ra = render("occ", sp, d_occ)
        rb = render("manifold", sp, d_mf)
        row = {"script": sp, "occ_ok": ra.get("ok"), "mf_ok": rb.get("ok"), "cmp": {}}
        if ra.get("ok") and rb.get("ok"):
            for sz in ("640", "200", "64", "32"):
                pa = ra["paths"].get(sz)
                pb = rb["paths"].get(sz)
                if pa and pb and os.path.isfile(pa) and os.path.isfile(pb):
                    row["cmp"][sz] = compare(pa, pb)
        results.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    out = os.path.join(OUTROOT, "verify_previews.json")
    with open(out, "w", encoding="utf-8") as fp:
        json.dump(results, fp, ensure_ascii=False, indent=1)
    print("saved ->", out)


if __name__ == "__main__":
    main()

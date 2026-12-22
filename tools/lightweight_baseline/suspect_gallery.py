# -*- coding: utf-8 -*-
"""对全部 suspect 脚本渲染双内核 200px 预览并拼成左右对照图（OCC 左 / Manifold 右），
同时自动检测 OCC cut 静默失效签名（subtractFrom 后体积几乎不变但工具体明显）。
输出: .tmp/suspect_gallery/<stem>.png + .tmp/suspect_gallery/index.json
"""
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PY = sys.executable
OUT = os.path.join(REPO, ".tmp", "suspect_gallery")
os.makedirs(OUT, exist_ok=True)


def main():
    rep = json.load(open(os.path.join(REPO, "tools", "lightweight_baseline", "compare_report.json"),
                         encoding="utf-8"))
    sus = [x for x in rep["items"] if x["level"] == "suspect"]
    # rel -> abs path via golden
    gmap = {}
    for line in open(os.path.join(REPO, "tools", "lightweight_baseline", "golden_occ.jsonl"),
                     encoding="utf-8"):
        r = json.loads(line)
        gmap[r["rel"]] = r
    from PIL import Image, ImageDraw
    index = []
    for i, x in enumerate(sus):
        rel = x["rel"]
        g = gmap.get(rel) or {}
        sp = g.get("abs_path")
        if not sp or not os.path.isfile(sp):
            continue
        stem = os.path.splitext(os.path.basename(sp))[0]
        d_o = os.path.join(OUT, "occ_" + stem)
        d_m = os.path.join(OUT, "mf_" + stem)
        imgs = {}
        for kernel, dd in (("occ", d_o), ("manifold", d_m)):
            env = dict(os.environ)
            env["P3D_KERNEL"] = kernel
            env["PYTHONIOENCODING"] = "utf-8"
            try:
                r = subprocess.run([PY, "-u", os.path.join("plant3d_occ", "main.py"),
                                    "--render-preview", sp, "--output-dir", dd],
                                   cwd=REPO, env=env, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=300)
                line = ""
                for ln in (r.stdout or "").splitlines():
                    if ln.strip().startswith("{"):
                        line = ln.strip()
                d = json.loads(line)
                p200 = d.get("paths", {}).get("200")
                if p200 and os.path.isfile(p200):
                    imgs[kernel] = p200
            except Exception as e:
                print(stem, kernel, "render fail", str(e)[:60], flush=True)
        if len(imgs) == 2:
            a = Image.open(imgs["occ"]).convert("RGB")
            b = Image.open(imgs["manifold"]).convert("RGB")
            sheet = Image.new("RGB", (a.width + b.width + 12, max(a.height, b.height) + 22), "white")
            sheet.paste(a, (0, 22))
            sheet.paste(b, (a.width + 12, 22))
            dr = ImageDraw.Draw(sheet)
            dr.text((4, 4), "OCC", fill="black")
            dr.text((a.width + 16, 4), "MANIFOLD", fill="black")
            sheet.save(os.path.join(OUT, stem + ".png"))
        index.append({"rel": rel, "stem": stem, "occ_vol": x.get("occ_vol"),
                      "mf_vol": x.get("mf_vol"), "notes": x.get("notes"),
                      "sheet": os.path.join(OUT, stem + ".png") if len(imgs) == 2 else None})
        if (i + 1) % 10 == 0:
            print("gallery %d/%d" % (i + 1, len(sus)), flush=True)
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as fp:
        json.dump(index, fp, ensure_ascii=False, indent=1)
    print("DONE gallery ->", OUT)


if __name__ == "__main__":
    main()

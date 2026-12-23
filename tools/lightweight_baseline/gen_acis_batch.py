# -*- coding: utf-8 -*-
"""为 suspect 脚本生成"中间尺寸"对齐 CSV + 复制脚本，供真机 Plant 3D 批量测试。

真机 BatchRunner 读同名 CSV 首行作为参数预设；我们的 OCC/Manifold 基线用
inspect_script(auto_generate_sizes=True) 的 sizes[len//2].call。本脚本把同一组
call 值写成单行 CSV，使三方（ACIS 真机 / OCC / Manifold）在同参数下可比。

输出: .tmp/p3d_batch_suspect/<stem>.py + <stem>.csv（平铺，stem 唯一）
"""
import csv
import io
import json
import os
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
os.chdir(REPO)

from plant3d_manifold.catalog.model import inspect_script  # noqa: E402

OUT = os.path.join(REPO, ".tmp", "p3d_batch_div")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT, exist_ok=True)

rep = json.load(open(os.path.join(REPO, "tools", "lightweight_baseline", "compare_report.json"),
                     encoding="utf-8"))
LEVELS = set((os.environ.get("ACIS_LEVELS") or "suspect,bad,warn").split(","))
sus = [x for x in rep["items"] if x["level"] in LEVELS]
gmap = {}
for line in open(os.path.join(REPO, "tools", "lightweight_baseline", "golden_occ.jsonl"),
                 encoding="utf-8"):
    r = json.loads(line)
    gmap[r["rel"]] = r

made = 0
skipped = []
for x in sus:
    g = gmap.get(x["rel"])
    if not g or not os.path.isfile(g["abs_path"]):
        skipped.append((x["rel"], "no golden/abs"))
        continue
    stem = g["stem"]
    job = inspect_script(g["abs_path"], auto_generate_sizes=True)
    sizes = job.get("sizes") or []
    if sizes:
        call = dict(sizes[len(sizes) // 2].get("call") or {})
    else:
        call = dict(job.get("defaults") or {})
    if not call:
        skipped.append((x["rel"], "no call values"))
        continue
    params = job.get("params_meta") or job.get("params") or []
    order = []
    for p in params:
        n = p.get("name") if isinstance(p, dict) else getattr(p, "name", None)
        if n and n not in order:
            order.append(n)
    # 未声明但 call 里有的键补在尾部
    for k in call:
        if k not in order:
            order.append(k)
    shutil.copy(g["abs_path"], os.path.join(OUT, stem + ".py"))
    with open(os.path.join(OUT, stem + ".csv"), "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["PartNumber"] + order)
        row = ["ACIS_ALIGN"]
        for n in order:
            v = call.get(n, "")
            row.append("" if v is None else v)
        w.writerow(row)
    made += 1

print("made=%d skipped=%d -> %s" % (made, len(skipped), OUT))
for s in skipped[:10]:
    print("  skip:", s)

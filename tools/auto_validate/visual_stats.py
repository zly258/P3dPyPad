# -*- coding: utf-8 -*-
"""对某个批测目录里的 *_iso.png 做"画面里到底有没有东西"的像素统计。

Plant 3D 端批测的 success 只代表实体创建成功；截图若白屏/空白，说明视图没有框住模型
（典型是 2019 的 zoom/extents 差异）。这里以画面主色（背景色）为基准，统计与主色明显不同
的像素比例，白底和深色底都能用。
"""

import json
import os
import sys
from collections import Counter

from PIL import Image


def analyze(path, threshold=0.002):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    top = 40 if h > 60 else 0  # 跳过标题条
    crop = img.crop((0, top, w, h))
    crop.thumbnail((320, 320))
    pixels = list(crop.getdata())
    if not pixels:
        return {"path": path, "width": w, "height": h, "coverage": 0.0}
    # 量化到 8 级，取众数作为背景色
    quant = [((r >> 5) << 5, (g >> 5) << 5, (b >> 5) << 5) for (r, g, b) in pixels]
    bg, _ = Counter(quant).most_common(1)[0]
    diff = 0
    for q in quant:
        if abs(q[0] - bg[0]) + abs(q[1] - bg[1]) + abs(q[2] - bg[2]) > 36:
            diff += 1
    return {
        "path": path,
        "width": w,
        "height": h,
        "bg": list(bg),
        "coverage": round(diff / float(len(pixels)), 5),
    }


def main(argv):
    root = argv[1] if len(argv) > 1 else "."
    threshold = float(argv[2]) if len(argv) > 2 else 0.002
    files = sorted(
        os.path.join(root, name) for name in os.listdir(root)
        if name.endswith("_iso.png")
    )
    items = [analyze(p, threshold) for p in files]
    items.sort(key=lambda x: x["coverage"])
    blank = [x for x in items if x["coverage"] < threshold]
    print("images: %d, blank(<%.4f): %d" % (len(items), threshold, len(blank)))
    for x in items[:10]:
        print("  %.5f %4dx%-4d %s" % (x["coverage"], x["width"], x["height"], os.path.basename(x["path"])))
    for x in blank[:20]:
        print("  BLANK %s" % x["path"])
    out = os.path.join(root, "visual_stats.json")
    with open(out, "w", encoding="utf-8") as fp:
        json.dump({"root": os.path.abspath(root), "threshold": threshold,
                   "total": len(items), "blank": len(blank), "items": items}, fp,
                  ensure_ascii=False, indent=2)
    print("-> %s" % out)


if __name__ == "__main__":
    main(sys.argv)

# -*- coding: utf-8 -*-
"""把 plant3d_manifold 渲染的结果与 Plant 3D 原厂缩略图逐个做外形比对。

比对方法：
  * 原厂 200 档 PNG 是着色缩略图（640 档是带标注的 HLR 线图，无法直接比对），
    与我们的离屏着色渲染同一风格，因此做轮廓比对。
  * 两侧都取"非白像素"作为轮廓掩膜，裁到包围盒、缩放到同一尺寸。
  * 相机方位不一定与原厂一致，所以把模型绕 Z 轴旋转 8 个方位各渲一张，
    再叠加 ±30° 的面内旋转搜索，取最大 IoU 作为外形相似度。
    这样"任何视角都对不上"才判定为外形异常。

输出：
  * reports/外形比对.csv     每个构件一行：IoU、覆盖率、两边图片路径
  * reports/外形比对报告.html  最差的若干个并排展示，方便人工判读
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import os
import sys
import time

import numpy as np
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

_DISPLAY = None


def _get_display():
    global _DISPLAY
    if _DISPLAY is None:
        from plant3d_manifold.catalog.preview import open_offscreen_display

        _DISPLAY = open_offscreen_display()
    return _DISPLAY


def silhouette(path, size=128, threshold=242):
    img = Image.open(path).convert("L")
    arr = np.asarray(img)
    mask = arr < threshold
    if not mask.any():
        return None
    rows = np.where(mask.any(axis=1))[0]
    cols = np.where(mask.any(axis=0))[0]
    mask = mask[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    img_mask = Image.fromarray((mask * 255).astype(np.uint8))
    img_mask = img_mask.resize((size, size), Image.BILINEAR)
    return np.asarray(img_mask) > 127


def silhouette_from_array(arr, size=128, threshold=242):
    mask = arr < threshold
    if not mask.any():
        return None
    rows = np.where(mask.any(axis=1))[0]
    cols = np.where(mask.any(axis=0))[0]
    mask = mask[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    img_mask = Image.fromarray((mask * 255).astype(np.uint8)).resize(
        (size, size), Image.BILINEAR
    )
    return np.asarray(img_mask) > 127


def _rotate_shapes(shapes, angle_deg):
    """把形状整体绕 Z 轴旋转，用于搜索最佳视角。"""
    from OCC.Core.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf
    from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_Transform

    trsf = gp_Trsf()
    axis = gp_Ax1(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0.0, 0.0, 1.0))
    trsf.SetRotation(axis, float(angle_deg))
    out = []
    for shape in shapes:
        builder = BRepBuilderAPI_Transform(shape, trsf, True)
        builder.Build()
        out.append(builder.Shape())
    return out


def compare_one(job):
    """跑脚本 → 多视角渲染 → 与原厂缩略图比 IoU。"""
    script, cat, vendor_path = job
    started = time.time()
    record = {
        "script": script, "cat": cat, "ok": False, "iou": 0.0, "view": 0,
        "error": "", "best_png": "", "vendor": vendor_path,
    }
    try:
        from plant3d_manifold.catalog.preview import _render_shaded_edges_viewport
        from plant3d_manifold.runner.sandbox import run_script_in_sandbox

        _session, _entry, shapes = run_script_in_sandbox(script)
        if not shapes:
            raise RuntimeError("no bodies")
        vendor_mask = silhouette(vendor_path)
        if vendor_mask is None:
            raise RuntimeError("vendor mask empty")
        display = _get_display()
        best = (0.0, 0, None)
        for view in range(0, 360, 45):
            rotated = _rotate_shapes(shapes, view)
            img = _render_shaded_edges_viewport(display, rotated, draw_edges=False)
            if img is None:
                continue
            arr = np.asarray(img.convert("L"))
            mask = silhouette_from_array(arr)
            if mask is None:
                continue
            iou, _angle = best_iou(mask, vendor_mask)
            if iou > best[0]:
                best = (iou, view, img)
        record["ok"] = True
        record["iou"] = round(best[0], 4)
        record["view"] = best[1]
        if best[2] is not None:
            record["image"] = best[2]
    except BaseException as exc:  # noqa: BLE001
        record["error"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        record["elapsed_ms"] = int((time.time() - started) * 1000)
    return record


def best_iou(a, b, max_angle=30, step=5):
    """在 ±max_angle 内旋转 a，取与 b 的最大 IoU。"""
    best = 0.0
    best_angle = 0
    for angle in range(-max_angle, max_angle + 1, step):
        rot = Image.fromarray((a * 255).astype(np.uint8)).rotate(
            angle, resample=Image.BILINEAR, expand=True
        )
        arr = np.asarray(rot) > 127
        # 旋转后尺寸会变，重新归一化到 b 的尺寸
        arr_img = Image.fromarray((arr * 255).astype(np.uint8)).resize(
            (b.shape[1], b.shape[0]), Image.BILINEAR
        )
        arr = np.asarray(arr_img) > 127
        inter = np.logical_and(arr, b).sum()
        union = np.logical_or(arr, b).sum()
        score = inter / union if union else 0.0
        if score > best:
            best = score
            best_angle = angle
    return best, best_angle


def main() -> int:
    ap = argparse.ArgumentParser(description="Compare rendered previews with vendor thumbnails")
    ap.add_argument("--root", required=True, help="extraction root directory")
    ap.add_argument("--previews", required=True, help="our rendered preview directory (for reference)")
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--out-html", required=True)
    ap.add_argument("--out-images", required=True, help="folder for best-view renders")
    ap.add_argument("--worst", type=int, default=120)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--isolate", action="store_true",
                    help="每个构件放到独立子进程比对：单个大件崩溃不会拖垮整个进程池")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--single", default="", help="内部使用：只比对这一个构件")
    args = ap.parse_args()

    if args.single:
        record = compare_one(tuple(args.single.split("|")))
        saved = ""
        image = record.get("image")
        if image is not None:
            stem = os.path.splitext(os.path.basename(record["script"]))[0]
            os.makedirs(args.out_images, exist_ok=True)
            saved = os.path.join(args.out_images, stem + "_best.png")
            image.save(saved)
        print(json.dumps({"ok": record["ok"], "iou": record["iou"], "view": record["view"],
                          "error": record["error"], "image": saved}, ensure_ascii=False), flush=True)
        return 0 if record["ok"] else 1

    reports = os.path.join(args.root, "reports")
    with open(os.path.join(reports, "原厂构件清单.csv"), "r", encoding="utf-8-sig", newline="") as fp:
        rows = list(csv.DictReader(fp))

    jobs = []
    meta = {}
    for row in rows:
        cat = row["分类"]
        script = os.path.join(args.root, row["脚本"].replace("\\", os.sep))
        stem = os.path.splitext(os.path.basename(script))[0]
        vendor640 = row.get("预览图640", "")
        vendor = (
            os.path.join(args.root, vendor640.replace("\\", os.sep)).replace("_640.png", "_200.png")
            if vendor640
            else ""
        )
        if not vendor or not os.path.isfile(vendor):
            continue
        jobs.append((script, cat, vendor))
        meta[script] = {
            "构件名称": stem,
            "分类": cat,
            "Plant3D分组": row["Plant3D分组"],
            "原厂图": os.path.relpath(vendor, args.root).replace("\\", "/"),
        }

    print("compare: %d scripts, workers %d" % (len(jobs), args.workers), flush=True)
    os.makedirs(args.out_images, exist_ok=True)

    from concurrent.futures import ProcessPoolExecutor, as_completed

    records = []
    if args.isolate:
        import subprocess
        from concurrent.futures import ThreadPoolExecutor

        def _run_isolated(job):
            payload = "|".join(job)
            cmd = [sys.executable, os.path.abspath(__file__), "--single", payload,
                   "--root", args.root, "--previews", args.previews,
                   "--out-csv", args.out_csv, "--out-html", args.out_html,
                   "--out-images", args.out_images]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True,
                                      timeout=args.timeout, encoding="utf-8",
                                      errors="replace")
                out = (proc.stdout or "").strip().splitlines()
                # 子进程 stdout 里混有 OCCT 初始化横幅，倒序找最后一行合法 JSON
                data = {}
                for line in reversed(out or []):
                    line = line.strip()
                    if not (line.startswith("{") and line.endswith("}")):
                        continue
                    try:
                        data = json.loads(line)
                        break
                    except ValueError:
                        continue
                return {"script": job[0], "cat": job[1], "ok": bool(data.get("ok")),
                        "iou": float(data.get("iou") or 0.0), "view": int(data.get("view") or 0),
                        "error": data.get("error", ""), "image_path": data.get("image", "")}
            except subprocess.TimeoutExpired:
                return {"script": job[0], "cat": job[1], "ok": False, "iou": 0.0,
                        "view": 0, "error": "timeout %ds" % args.timeout}
            except BaseException as exc:  # noqa: BLE001
                return {"script": job[0], "cat": job[1], "ok": False, "iou": 0.0,
                        "view": 0, "error": "%s: %s" % (type(exc).__name__, exc)}

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(_run_isolated, job) for job in jobs]
            for index, future in enumerate(as_completed(futures), 1):
                records.append(future.result())
                if index % 100 == 0:
                    print("  %d/%d" % (index, len(jobs)), flush=True)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(compare_one, job): job for job in jobs}
            for index, future in enumerate(as_completed(futures), 1):
                try:
                    record = future.result()
                except BaseException as exc:  # noqa: BLE001
                    script, cat, vendor = futures[future]
                    record = {"script": script, "cat": cat, "ok": False, "iou": 0.0,
                              "view": 0, "error": "%s: %s" % (type(exc).__name__, exc)}
                records.append(record)
                if index % 100 == 0:
                    print("  %d/%d" % (index, len(jobs)), flush=True)

    results = []
    for record in records:
        info = meta[record["script"]]
        ours_rel = ""
        image = record.get("image")
        if image is not None:
            name = info["构件名称"] + "_best.png"
            image.save(os.path.join(args.out_images, name))
            ours_rel = os.path.relpath(os.path.join(args.out_images, name),
                                       os.path.dirname(os.path.abspath(args.out_html)))
            ours_rel = ours_rel.replace("\\", "/")
        elif record.get("image_path"):
            ours_rel = os.path.relpath(record["image_path"],
                                       os.path.dirname(os.path.abspath(args.out_html)))
            ours_rel = ours_rel.replace("\\", "/")
        results.append({
            "构件名称": info["构件名称"],
            "分类": info["分类"],
            "Plant3D分组": info["Plant3D分组"],
            "IoU": record["iou"],
            "最佳视角": record["view"],
            "原厂图": info["原厂图"],
            "本地图": ours_rel,
            "状态": "可比" if record["ok"] else "失败:" + record["error"][:60],
        })

    os.makedirs(os.path.dirname(os.path.abspath(args.out_csv)), exist_ok=True)
    with open(args.out_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    comparable = [r for r in results if r["状态"] == "可比" and r["本地图"]]
    comparable.sort(key=lambda r: r["IoU"])
    buckets = {}
    for r in comparable:
        iou = r["IoU"]
        key = ("<0.50" if iou < 0.5 else
               "0.50-0.65" if iou < 0.65 else
               "0.65-0.80" if iou < 0.8 else
               "0.80-0.90" if iou < 0.9 else ">=0.90")
        buckets[key] = buckets.get(key, 0) + 1

    parts = [
        '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
        "<title>原厂外形比对报告</title>",
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<style>",
        "body{margin:0;background:#f4f6f8;color:#1f2933;font:14px/1.6 'Microsoft YaHei',sans-serif}",
        "header{background:#fff;border-bottom:1px solid #dfe4ea;padding:20px 28px}",
        "h1{margin:0 0 6px;font-size:20px}",
        ".sub{color:#6b7784;font-size:13px}",
        ".stats{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}",
        ".stat{background:#f4f6f8;border:1px solid #dfe4ea;border-radius:8px;padding:8px 14px}",
        ".stat b{display:block;font-size:18px}.stat span{color:#6b7784;font-size:12px}",
        "main{padding:18px 28px 60px}",
        ".grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}",
        ".card{background:#fff;border:1px solid #dfe4ea;border-radius:10px;padding:10px}",
        ".pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}",
        ".pair img{width:100%;background:#fff;border:1px solid #eef1f4;border-radius:6px}",
        ".cap{font-size:12px;color:#6b7784;margin:2px 0 6px}",
        ".name{font-weight:600;font-size:13px;word-break:break-all}",
        ".iou{color:#b3261e;font-weight:700}",
        "</style></head><body>",
        "<header><h1>原厂外形比对报告</h1>",
        "<div class=\"sub\">左：Plant 3D 原厂 200 档着色缩略图；右：plant3d_manifold 渲染结果。"
        "IoU 为轮廓（归一化 + 最佳旋转）相似度，越低说明外形差异越大。</div>",
        "<div class=\"stats\">",
        "<div class=\"stat\"><b>%d</b><span>可比构件</span></div>" % len(comparable),
        ]
    for key in ("<0.50", "0.50-0.65", "0.65-0.80", "0.80-0.90", ">=0.90"):
        parts.append(
            "<div class=\"stat\"><b>%d</b><span>IoU %s</span></div>" % (buckets.get(key, 0), key)
        )
    parts.append("</div></header><main><div class=\"grid\">")

    root = args.root
    html_dir = os.path.dirname(os.path.abspath(args.out_html))
    for r in comparable[: args.worst]:
        ours = os.path.join(html_dir, r["本地图"].replace("/", os.sep))
        vendor = os.path.join(root, r["原厂图"].replace("/", os.sep))
        parts.append(
            '<div class="card"><div class="name">%s <span class="iou">IoU %.3f</span></div>'
            '<div class="cap">%s · 最佳旋转 %s°</div>'
            '<div class="pair">'
            '<div><div class="cap">原厂</div><img src="%s" loading="lazy"></div>'
            '<div><div class="cap">本地渲染</div><img src="%s" loading="lazy"></div>'
            "</div></div>"
            % (
                html.escape(r["构件名称"]),
                r["IoU"],
                html.escape(r["Plant3D分组"] or r["分类"]),
                r["最佳视角"],
                html.escape(r["原厂图"]),
                html.escape(r["本地图"]),
            )
        )
    parts.append("</div></main></body></html>")
    with open(args.out_html, "w", encoding="utf-8") as fp:
        fp.write("\n".join(parts))

    print("compared: %d, worst IoU %.3f -> %s"
          % (len(comparable), comparable[0]["IoU"] if comparable else 0.0, args.out_csv))
    for key in ("<0.50", "0.50-0.65", "0.65-0.80", "0.80-0.90", ">=0.90"):
        print("  IoU %-9s : %d" % (key, buckets.get(key, 0)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

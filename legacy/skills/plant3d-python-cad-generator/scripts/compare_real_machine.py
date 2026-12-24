# -*- coding: utf-8 -*-
"""Plant 3D 真机批测报告与离线 OCP 包围盒自动比对分类工具。

支持两种输入方式：
1. 双报告比对（推荐流水线）：
   python compare_real_machine.py --p3d batch_report.json --ocp ocp_report.json [--tol 0.08] [--out report.json]
2. 直接分析已合并报告（如 flagged_2019.json / flagged_2026.json）：
   python compare_real_machine.py --merged flagged_2026.json [--tol 0.08] [--out report.json]

分类口径（基于 2019 + 2026 双版 650 脚本真机批测沉淀）：
- exact                : OCP 与真机三维尺寸逐轴（或排序三边）在容差内吻合
- origin-bounds        : 真机 Entity.Bounds 包含原点 (0,0,0)；将 OCP bbox 与 (0,0,0) 取并集后吻合（非几何错误）
- loose-rotated-bounds : Plant 3D 2026 对含非正交旋转宿主实体的松包围盒（局部坐标系 AABB 旋转回世界）；
                         真机 bbox 严格包住 OCP bbox、至少 1 个旋转轴尺寸精确吻合且其余两轴在旋转对角线包络内（非几何错误）
- dim-diff             : 超过容差的真实尺寸/端口差异（需人工排查）
- host-fail            : Plant 3D 真机执行失败
- ocp-fail             : 离线 OCP 执行失败

退出码：仅当 host-fail == 0 且 ocp-fail == 0 且 dim-diff == 0 时返回 0（origin-bounds 与 loose-rotated-bounds 单独计数不判失败）。
"""
from __future__ import print_function

import argparse
import json
import math
import os
import sys

for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def _dims_from_bbox(bb):
    if not bb or len(bb) != 6:
        return None
    return [float(bb[3]) - float(bb[0]), float(bb[4]) - float(bb[1]), float(bb[5]) - float(bb[2])]


def _union_origin(bb):
    return [
        min(float(bb[0]), 0.0),
        min(float(bb[1]), 0.0),
        min(float(bb[2]), 0.0),
        max(float(bb[3]), 0.0),
        max(float(bb[4]), 0.0),
        max(float(bb[5]), 0.0),
    ]


def _max_rel_diff(d1, d2, abs_floor=1.0):
    diffs = []
    for a, b in zip(d1, d2):
        err = abs(a - b)
        if err <= abs_floor:
            diffs.append(0.0)
        else:
            denom = max(abs(a), abs(b), 1e-6)
            diffs.append(err / denom)
    return max(diffs) if diffs else 0.0


def _is_loose_rotated_bounds(ocp_bb, p3d_bb, ocp_d, p3d_d):
    """判定是否符合 Plant 3D 2026 旋转宿主实体局部 AABB 外包特征：
    1) p3d_bbox 严格包住 ocp_bbox（允许 1.0 mm 离散误差）；
    2) 存在旋转轴 rot_axis，其两端坐标 min/max 与 OCP 精确吻合（<= 0.5 mm）；
    3) 其余两轴共 4 个边界至少有 3 个向外扩张，且跨度不超过旋转对角线包络（<= 1.15 * hypot(d_i, d_j)）。
    """
    if not ocp_bb or not p3d_bb:
        return False
    slack = 1.0
    for i in range(3):
        if float(p3d_bb[i]) > float(ocp_bb[i]) + slack:
            return False
        if float(p3d_bb[i + 3]) < float(ocp_bb[i + 3]) - slack:
            return False

    for rot_axis in (0, 1, 2):
        if abs(float(p3d_bb[rot_axis]) - float(ocp_bb[rot_axis])) > 0.5:
            continue
        if abs(float(p3d_bb[rot_axis + 3]) - float(ocp_bb[rot_axis + 3])) > 0.5:
            continue
        other = [i for i in (0, 1, 2) if i != rot_axis]
        i0, i1 = other[0], other[1]
        expanded_faces = 0
        for ax in (i0, i1):
            if float(p3d_bb[ax]) < float(ocp_bb[ax]) - 0.5:
                expanded_faces += 1
            if float(p3d_bb[ax + 3]) > float(ocp_bb[ax + 3]) + 0.5:
                expanded_faces += 1
        if expanded_faces < 3:
            continue
        diag = math.hypot(ocp_d[i0], ocp_d[i1])
        if p3d_d[i0] <= diag * 1.15 + slack and p3d_d[i1] <= diag * 1.15 + slack:
            return True
    return False


def _is_origin_bounds(ocp_bb, p3d_bb, tol=0.08):
    """判定是否为真机 Entity.Bounds 并入原点 (0,0,0) 所致差异：逐轴比对 (ocp_bbox U {0})。
    仅当 OCP 自身不包含原点（向原点扩展 >1mm）且真机 bbox 明显向 (0,0,0) 扩展时才判为 origin-bounds，
    以便在 exact 之前捕获被 8% 容差掩盖的子阈值原点并入样本。
    """
    if not ocp_bb or not p3d_bb:
        return False, None
    u_bb = _union_origin(ocp_bb)
    origin_shift = max(abs(float(a) - float(b)) for a, b in zip(ocp_bb, u_bb))
    if origin_shift <= 1.0:
        return False, None
    raw_coord_err = max(abs(float(a) - float(b)) for a, b in zip(ocp_bb, p3d_bb))
    u_coord_err = max(abs(float(a) - float(b)) for a, b in zip(u_bb, p3d_bb))
    if raw_coord_err <= 1.0 or u_coord_err >= raw_coord_err - 0.5:
        return False, None
    u_d = _dims_from_bbox(u_bb)
    p3d_d = _dims_from_bbox(p3d_bb)
    rel_u = _max_rel_diff(u_d, p3d_d)
    span = max(max(u_d), max(p3d_d), 1.0)
    if rel_u <= tol and u_coord_err <= max(2.0, tol * span):
        return True, rel_u
    return False, rel_u


def classify_pair(name, ocp_ok, p3d_ok, ocp_bb, p3d_bb, ocp_err="", p3d_err="", tol=0.08):
    rec = {
        "name": name,
        "category": "",
        "ocp_ok": bool(ocp_ok),
        "p3d_ok": bool(p3d_ok),
        "ocp_bbox": ocp_bb,
        "p3d_bbox": p3d_bb,
        "rel_diff": None,
        "origin_rel_diff": None,
        "ocp_error": ocp_err or "",
        "p3d_error": p3d_err or "",
    }
    if not p3d_ok:
        rec["category"] = "host-fail"
        return rec
    if not ocp_ok:
        rec["category"] = "ocp-fail"
        return rec

    ocp_d = _dims_from_bbox(ocp_bb)
    p3d_d = _dims_from_bbox(p3d_bb)
    if not ocp_d or not p3d_d:
        rec["category"] = "dim-diff"
        return rec

    rel_axis = _max_rel_diff(ocp_d, p3d_d)
    rec["rel_diff"] = round(rel_axis, 4)

    # 1. Check origin-inclusive bounds BEFORE exact to catch sub-threshold origin-union cases
    is_orig, rel_orig = _is_origin_bounds(ocp_bb, p3d_bb, tol=tol)
    rec["origin_rel_diff"] = round(rel_orig, 4) if rel_orig is not None else None
    if is_orig:
        rec["category"] = "origin-bounds"
        return rec

    # 2. Check Plant 3D 2026 rotated-host loose AABB
    if _is_loose_rotated_bounds(ocp_bb, p3d_bb, ocp_d, p3d_d):
        rec["category"] = "loose-rotated-bounds"
        return rec

    # 3. Exact match within tolerance
    if rel_axis <= tol:
        rec["category"] = "exact"
        return rec

    # 4. Real dimension / port difference
    rec["category"] = "dim-diff"
    return rec


def _norm_name(raw):
    base = os.path.basename(str(raw or "").replace("\\", "/"))
    return base[:-3] if base.lower().endswith(".py") else base


def _extract_entries(data):
    """从 batch_report.json 或 ocp_report.json 提取 {name: {ok, bbox, error}}。"""
    items = data.get("results") if isinstance(data, dict) else data
    if items is None and isinstance(data, dict):
        items = data.get("rows") or data.get("items") or []
    out = {}
    for row in items or []:
        raw_name = (row.get("name") or row.get("script_name") or row.get("script")
                    or row.get("stem") or "")
        key = _norm_name(raw_name)
        if not key:
            continue
        ok = row.get("ok")
        if ok is None:
            ok = row.get("success")
        if ok is None:
            ok = not bool(row.get("error"))
        bb = row.get("bbox") or row.get("bounds")
        if isinstance(bb, dict) and "min" in bb and "max" in bb:
            bb = list(bb["min"]) + list(bb["max"])
        out[key] = {
            "ok": bool(ok),
            "bbox": bb,
            "error": row.get("error") or "",
        }
    return out


def run_compare(p3d_path=None, ocp_path=None, merged_path=None, tol=0.08):
    records = []
    if merged_path:
        with open(merged_path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        for row in (data.get("rows") or data.get("records") or []):
            name = _norm_name(row.get("script") or row.get("name") or "")
            records.append(classify_pair(
                name=name,
                ocp_ok=row.get("ocp_ok", True),
                p3d_ok=row.get("p3d_ok", True),
                ocp_bb=row.get("ocp_bbox"),
                p3d_bb=row.get("p3d_bbox"),
                ocp_err=row.get("ocp_error", ""),
                p3d_err=row.get("p3d_error", ""),
                tol=tol,
            ))
    else:
        with open(p3d_path, "r", encoding="utf-8") as fp:
            p3d_map = _extract_entries(json.load(fp))
        with open(ocp_path, "r", encoding="utf-8") as fp:
            ocp_map = _extract_entries(json.load(fp))
        all_names = sorted(set(p3d_map.keys()) | set(ocp_map.keys()))
        for name in all_names:
            p_ent = p3d_map.get(name, {"ok": False, "bbox": None, "error": "missing in p3d report"})
            o_ent = ocp_map.get(name, {"ok": False, "bbox": None, "error": "missing in ocp report"})
            records.append(classify_pair(
                name=name,
                ocp_ok=o_ent["ok"],
                p3d_ok=p_ent["ok"],
                ocp_bb=o_ent["bbox"],
                p3d_bb=p_ent["bbox"],
                ocp_err=o_ent["error"],
                p3d_err=p_ent["error"],
                tol=tol,
            ))

    counts = {
        "exact": 0,
        "origin-bounds": 0,
        "loose-rotated-bounds": 0,
        "dim-diff": 0,
        "host-fail": 0,
        "ocp-fail": 0,
    }
    for r in records:
        counts[r["category"]] = counts.get(r["category"], 0) + 1

    real_issues = counts["dim-diff"] + counts["host-fail"] + counts["ocp-fail"]
    return {
        "total": len(records),
        "tol": tol,
        "ok": real_issues == 0,
        "counts": counts,
        "records": records,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plant 3D 真机与离线 OCP 包围盒自动比对工具")
    parser.add_argument("--p3d", help="Plant 3D 真机 batch_report.json 路径")
    parser.add_argument("--ocp", help="离线 OCP ocp_report.json 路径")
    parser.add_argument("--merged", help="已合并报告（如 flagged_2019.json / flagged_2026.json）路径")
    parser.add_argument("--tol", type=float, default=0.08, help="相对尺寸容差（默认 0.08 = 8%%）")
    parser.add_argument("--out", help="输出分类结果 JSON 文件路径")
    args = parser.parse_args(argv)

    if not args.merged and not (args.p3d and args.ocp):
        parser.error("请提供 --p3d 与 --ocp，或提供 --merged")

    report = run_compare(p3d_path=args.p3d, ocp_path=args.ocp, merged_path=args.merged, tol=args.tol)
    if args.out:
        out_dir = os.path.dirname(os.path.abspath(args.out))
        if out_dir and not os.path.isdir(out_dir):
            os.makedirs(out_dir, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fp:
            json.dump(report, fp, ensure_ascii=False, indent=2)

    c = report["counts"]
    print("Plant 3D vs OCP 比对汇总 (total=%d, tol=%.0f%%)" % (report["total"], report["tol"] * 100))
    print("  exact=%d  origin-bounds=%d  loose-rotated-bounds=%d  dim-diff=%d  host-fail=%d  ocp-fail=%d"
          % (c["exact"], c["origin-bounds"], c["loose-rotated-bounds"], c["dim-diff"], c["host-fail"], c["ocp-fail"]))
    for cat in ("host-fail", "ocp-fail", "dim-diff", "loose-rotated-bounds", "origin-bounds"):
        rows = [r for r in report["records"] if r["category"] == cat]
        if rows:
            print("[%s] (%d):" % (cat, len(rows)))
            for r in rows[:20]:
                extra = ("rel=%.3f" % r["rel_diff"]) if r["rel_diff"] is not None else (r["p3d_error"] or r["ocp_error"])[:80].replace("\n", " ")
                print("  - %s (%s)" % (r["name"], extra))
            if len(rows) > 20:
                print("  ... 其余 %d 项详见 --out 报告" % (len(rows) - 20))

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""Manifold 内核侧几何指纹采集：对 golden_occ.jsonl 覆盖的每个脚本，用
P3D_KERNEL=manifold 重跑代表变体，输出 comparable 字段，供 compare.py 判定。

用法（必须用 occ env 的 python，cwd=仓库根）：
  python tools/lightweight_baseline/capture_manifold.py [N]     # N=限制脚本数(调试)
输出：tools/lightweight_baseline/manifold_occ.jsonl + summary
"""
import io
import json
import os
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
os.environ["P3D_KERNEL"] = "manifold"

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

GOLDEN = os.path.join(_REPO, "tools", "lightweight_baseline", "golden_occ.jsonl")
OUT = os.path.join(_REPO, "tools", "lightweight_baseline", "manifold_occ.jsonl")


def _bbox_merge(a, b):
    if a is None:
        return list(b)
    if b is None:
        return list(a)
    return [min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]),
            max(a[3], b[3]), max(a[4], b[4]), max(a[5], b[5])]


def measure(shapes, session):
    import numpy as np
    from plant3d_manifold.core.geometry_backend import is_manifold_shape

    volume = 0.0
    area = 0.0
    bbox = None
    tris = 0
    n_shell = 0
    n_solid_like = 0
    wsum = np.zeros(3)
    ok_mesh = True
    for b in shapes:
        sh = b.shape if hasattr(b, "shape") else b
        if sh is None:
            continue
        if not is_manifold_shape(sh):
            raise RuntimeError("非 ManifoldShape: %r" % (type(sh),))
        if sh.IsNull():
            continue
        n_solid_like += 1
        volume += float(sh.volume())
        area += float(sh.surface_area())
        n_shell += int(sh.shell_count())
        bb = sh.bounding_box()
        bbox = _bbox_merge(bbox, bb)
        try:
            verts, tri = sh.to_mesh_arrays()
            tris += int(len(tri))
            v = np.asarray(verts, dtype=np.float64)
            t = np.asarray(tri, dtype=np.int64)
            if len(t):
                c = v[t].sum(axis=1).sum(axis=0)
                wsum += c
        except Exception:
            ok_mesh = False
    centroid = None
    if ok_mesh and tris:
        centroid = (wsum / (tris * 3.0)).tolist()
    return {
        "shape_count": len(shapes),
        "n_solids_like": n_solid_like,
        "n_shells": n_shell,
        "volume": volume,
        "surface_area": area,
        "bbox": bbox,
        "centroid": centroid,
        "triangle_count": tris,
        "mesh_ok": ok_mesh,
        "negative_volume": volume < -1e-6,
        "n_ports": len(getattr(session, "ports", []) or []),
    }


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    recs = []
    with open(GOLDEN, "r", encoding="utf-8") as fp:
        for line in fp:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    todo = [r for r in recs if r.get("status") == "ok" and r.get("abs_path")]
    if limit:
        todo = todo[:limit]

    done = set()
    if os.path.isfile(OUT):
        with open(OUT, "r", encoding="utf-8") as fp:
            for line in fp:
                try:
                    done.add(json.loads(line)["rel"])
                except Exception:
                    pass

    from plant3d_manifold.core.backend import install_backend
    ok = install_backend(kernel="manifold")
    assert ok, "manifold backend install failed"
    print("kernel active:", os.environ.get("P3D_KERNEL"), flush=True)

    from plant3d_manifold.catalog.model import inspect_script
    from plant3d_manifold.runner.sandbox import run_script_in_sandbox

    t_start = time.time()
    n_err = 0
    with open(OUT, "a", encoding="utf-8") as out_fp:
        for i, g in enumerate(todo):
            if g["rel"] in done:
                continue
            rec = {"rel": g["rel"], "stem": g["stem"], "category": g.get("category"),
                   "preset": g.get("preset"), "status": "ok"}
            t0 = time.time()
            try:
                job = inspect_script(g["abs_path"], auto_generate_sizes=True)
                sizes = job.get("sizes") or []
                call = None
                if sizes:
                    mid = sizes[len(sizes) // 2]
                    call = dict(mid.get("call") or {})
                elif job.get("defaults"):
                    call = dict(job["defaults"])
                if call is None:
                    rec["status"] = "skip"
                    rec["skip_reason"] = "no representative variant"
                else:
                    session, _entry, shapes = run_script_in_sandbox(g["abs_path"], call)
                    rec.update(measure(shapes, session))
            except Exception as exc:
                rec["status"] = "error"
                rec["error"] = repr(exc)[:300]
                n_err += 1
            rec["run_seconds"] = round(time.time() - t0, 3)
            out_fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if (i + 1) % 25 == 0:
                out_fp.flush()
                el = time.time() - t_start
                print("  [%d/%d] %s %.1fs err=%d (elapsed %.1fs)" % (
                    i + 1, len(todo), rec["rel"], rec["run_seconds"], n_err, el), flush=True)
    print("DONE total=%d err=%d elapsed=%.1fs -> %s" % (
        len(todo), n_err, time.time() - t_start, OUT), flush=True)


if __name__ == "__main__":
    main()

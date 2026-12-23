# -*- coding: utf-8 -*-
"""Deterministic geometric FINGERPRINT collector for the CURRENT (OCC-backed) pipeline.

This is a BASELINE / golden-reference harness for proving that a future
Manifold-kernel port produces the SAME geometry.  It reads (never modifies)
plant3d_manifold/ and pyscripts/, and writes ONLY under tools/lightweight_baseline/.

Run with the occ conda env:
    D:/tools/miniconda3/envs/occ/python.exe -u tools/lightweight_baseline/fingerprint.py --smoke
    D:/tools/miniconda3/envs/occ/python.exe -u tools/lightweight_baseline/fingerprint.py

Design notes
------------
* Enumeration reuses ``plant3d_manifold.catalog.model.iter_scripts`` -- the SAME
  routine the app uses for --publish / --render-preview / catalog validation.
  ``_benchmarks`` is excluded automatically (its directory starts with ``_``).
* Representative variant matches the app's own pick: ``sizes[len(sizes)//2].call``
  when a CSV/auto-size table exists, else ``defaults``
  (see plant3d_manifold/main.py:159 and catalog/preview_update.py::_pick_representative_size).
* Geometry is run through ``run_script_in_sandbox`` which returns
  ``(session, entry_name, shapes)`` where ``shapes`` is a list of raw OCC
  ``TopoDS_Shape`` objects (compound or solid) -- NOT ManifoldBody wrappers.
* The fingerprint is built from topology + GProp measures, NOT mesh triangulation,
  so it is independent of OCCT tessellation ordering.  Floats are rounded to a
  fixed precision so the same geometry compares equal across runs.
"""

import argparse
import json
import math
import os
import sys
import time

# --- environment bootstrap -------------------------------------------------
# Repo root = .../P3dPyPad  (this file is tools/lightweight_baseline/fingerprint.py)
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

# Force UTF-8 stdout on Windows.
for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

# Published component roots the app enumerates for catalog/preview.
# (pyscripts/_benchmarks is intentionally omitted; iter_scripts skips '_*' dirs.)
DEFAULT_ROOTS = ("custom_scripts", "supports", "system_defaults")

# --- OCC imports (top-level: everything here must run on the OCC backend) --
from OCC.Core.TopAbs import (            # noqa: E402
    TopAbs_SOLID, TopAbs_SHELL, TopAbs_FACE, TopAbs_EDGE, TopAbs_VERTEX,
)
from OCC.Core.TopExp import TopExp_Explorer          # noqa: E402
from OCC.Core.GProp import GProp_GProps              # noqa: E402
from OCC.Core.BRepGProp import brepgprop             # noqa: E402
from OCC.Core.Bnd import Bnd_Box                     # noqa: E402
from OCC.Core.BRepBndLib import brepbndlib           # noqa: E402


# ---------------------------------------------------------------------------
# Rounding helpers -- make fingerprints comparable / stable.
# ---------------------------------------------------------------------------
def r3(value):
    """Round a millimetre-scale length to 3 decimals."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v != v or v in (float("inf"), float("-inf")):
        return None
    return round(v, 3)


def rvol(value):
    """Round a mm^3 volume to 3 decimals (6 sig-figs typical is plenty here)."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v != v or v in (float("inf"), float("-inf")):
        return None
    return round(v, 3)


def _count(shape, toptype):
    """Number of unique sub-shapes of a given TopAbs type (order-independent)."""
    n = 0
    exp = TopExp_Explorer(shape, toptype)
    while exp.More():
        n += 1
        exp.Next()
    return n


# ---------------------------------------------------------------------------
# Fingerprint computation
# ---------------------------------------------------------------------------
def _add_bbox(box, shape):
    try:
        brepbndlib.AddOptimal(shape, box, False, False)
    except (AttributeError, TypeError):
        try:
            brepbndlib.Add(shape, box)
        except Exception:
            pass
    except Exception:
        pass


def _merge_box_into(accum, new):
    if new is None:
        return accum
    if accum is None:
        return list(new)
    return [min(accum[0], new[0]), min(accum[1], new[1]), min(accum[2], new[2]),
            max(accum[3], new[3]), max(accum[4], new[4]), max(accum[5], new[5])]


def geometric_fingerprint(shapes):
    """Return an order-independent geometric fingerprint dict for a list of TopoDS_Shape.

    ``shapes`` may be compounds holding several solids; we aggregate across all.
    No mesh triangulation is used, so tessellation ordering cannot affect it.
    """
    n_solids = n_shells = n_faces = n_edges = n_verts = 0
    solid_vols = []          # per-solid volumes (sorted for stability)
    total_volume = 0.0
    total_area = 0.0
    neg_volume = False
    accum_box = None
    # centroid: sum of (solid_center * solid_volume) / sum(volume)
    cx = cy = cz = 0.0

    for shape in shapes:
        if shape is None:
            continue
        try:
            if hasattr(shape, "IsNull") and shape.IsNull():
                continue
        except Exception:
            pass

        n_solids += _count(shape, TopAbs_SOLID)
        n_shells += _count(shape, TopAbs_SHELL)
        n_faces += _count(shape, TopAbs_FACE)
        n_edges += _count(shape, TopAbs_EDGE)
        n_verts += _count(shape, TopAbs_VERTEX)

        # Surface area of the whole shape (compound-safe).
        try:
            ap = GProp_GProps()
            brepgprop.SurfaceProperties(shape, ap)
            total_area += float(ap.Mass())
        except Exception:
            pass

        # Per-solid volume + center of mass (deterministic, exact centroid).
        exp = TopExp_Explorer(shape, TopAbs_SOLID)
        while exp.More():
            sol = exp.Current()
            try:
                vp = GProp_GProps()
                brepgprop.VolumeProperties(sol, vp)
                v = float(vp.Mass())
                solid_vols.append(v)
                total_volume += v
                if v < 0.0:
                    neg_volume = True
                c = vp.CentreOfMass()
                cx += c.X() * v
                cy += c.Y() * v
                cz += c.Z() * v
            except Exception:
                pass
            exp.Next()

        # Bounding box union.
        box = Bnd_Box()
        _add_bbox(box, shape)
        if not box.IsVoid():
            accum_box = _merge_box_into(accum_box, box.Get())

    bbox = [r3(v) for v in accum_box] if accum_box is not None else None
    diag = None
    if accum_box is not None:
        diag = r3(math.sqrt((accum_box[3] - accum_box[0]) ** 2
                            + (accum_box[4] - accum_box[1]) ** 2
                            + (accum_box[5] - accum_box[2]) ** 2))
    centroid = None
    if abs(total_volume) > 1e-9:
        centroid = [r3(cx / total_volume), r3(cy / total_volume), r3(cz / total_volume)]

    # Order-independent: sort solid volumes (rounded) ascending.
    sorted_solid_vols = sorted(rvol(v) for v in solid_vols)

    return {
        "shape_count": len(shapes),
        "n_solids": n_solids,
        "n_shells": n_shells,
        "n_faces": n_faces,
        "n_edges": n_edges,
        "n_vertices": n_verts,
        "volume": rvol(total_volume),
        "surface_area": r3(total_area),
        "bbox": bbox,                 # [xmin,ymin,zmin,xmax,ymax,zmax]
        "bbox_diag": diag,
        "centroid": centroid,         # volume-weighted centre of mass (mm)
        "solid_volumes": sorted_solid_vols,
        "negative_volume": neg_volume,
    }


def mesh_fingerprint(shapes, deflection=0.8):
    """Optional mesh-level fingerprint via the repo's own mesher. Never raises."""
    try:
        from plant3d_manifold.renderer.mesher import extract_mesh_and_bounds
    except Exception as exc:
        return {"mesh_ok": False, "mesh_error": "import failed: %s" % exc}
    try:
        tris, bounds = extract_mesh_and_bounds(shapes, deflection=deflection)
        return {
            "mesh_ok": True,
            "triangle_count": len(tris),
            "mesh_bounds": [r3(v) for v in bounds],
            "deflection": deflection,
        }
    except Exception as exc:
        return {"mesh_ok": False, "mesh_error": repr(exc)[:200]}


# ---------------------------------------------------------------------------
# Script enumeration (reuses the app's own iter_scripts)
# ---------------------------------------------------------------------------
def iter_component_scripts(roots, repo_root=_REPO_ROOT):
    """Yield (relpath, abspath) for every published component script.

    Uses plant3d_manifold.catalog.model.iter_scripts -- identical to what the app
    walks for --publish / --render-preview. ``_benchmarks`` is excluded by
    iter_scripts (dirs starting with '_' are skipped), plus any file starting
    with '_'.
    """
    from plant3d_manifold.catalog.model import iter_scripts
    seen = set()
    for sub in roots:
        base = os.path.join(repo_root, "pyscripts", sub)
        if not os.path.isdir(base):
            continue
        for path in sorted(iter_scripts(base)):
            ap = os.path.abspath(path)
            if ap in seen:
                continue
            seen.add(ap)
            rel = os.path.relpath(ap, os.path.join(repo_root, "pyscripts")).replace("\\", "/")
            yield rel, ap


def category_of(rel):
    """Coarse category = pyscripts-relative 'root/<top-dir>' used for --smoke."""
    parts = rel.split("/")
    if len(parts) >= 2:
        return parts[0] + "/" + parts[1]
    return parts[0]


def pick_smoke_targets(targets, per_category=1):
    """One (a few) representative script(s) per major category dir, deterministic."""
    by_cat = {}
    for rel, ap in targets:
        by_cat.setdefault(category_of(rel), []).append((rel, ap))
    out = []
    for cat in sorted(by_cat):
        lst = sorted(by_cat[cat])
        # pick the middle of the category's script list
        idxs = [len(lst) // 2] if per_category <= 1 else list(range(0, len(lst), max(1, len(lst) // per_category)))[:per_category]
        for i in idxs:
            out.append(lst[i])
    return out


# ---------------------------------------------------------------------------
# Representative variant selection + single-script fingerprint
# ---------------------------------------------------------------------------
def pick_representative(job):
    """Match the app: sizes[len//2].call if sizes, else defaults. Returns (preset, call|None)."""
    sizes = job.get("sizes") or []
    if sizes:
        mid = sizes[len(sizes) // 2]
        return str(mid.get("preset") or ""), dict(mid.get("call") or {})
    defaults = dict(job.get("defaults") or {})
    if defaults:
        return str(job.get("stem") or ""), defaults
    return "", None


def fingerprint_one(rel, abspath, do_mesh=True):
    """Run + fingerprint a single script's representative variant. Never raises."""
    rec = {
        "rel": rel,
        "stem": os.path.splitext(os.path.basename(abspath))[0],
        "category": category_of(rel),
        "abs_path": abspath,
        "status": "ok",
    }
    from plant3d_manifold.catalog.model import inspect_script
    t0 = time.time()
    try:
        job = inspect_script(abspath, auto_generate_sizes=True)
    except Exception as exc:
        rec["status"] = "error"
        rec["stage"] = "inspect"
        rec["error"] = repr(exc)[:300]
        rec["run_seconds"] = round(time.time() - t0, 3)
        return rec

    rec["group"] = job.get("group", "")
    rec["skip_reason"] = job.get("skip_reason") or None
    rec["n_sizes"] = len(job.get("sizes") or [])
    if rec["skip_reason"]:
        rec["status"] = "skip"
        rec["run_seconds"] = round(time.time() - t0, 3)
        return rec

    preset, call = pick_representative(job)
    rec["preset"] = preset
    if call is None:
        rec["status"] = "skip"
        rec["skip_reason"] = "no representative variant (no sizes, no defaults)"
        rec["run_seconds"] = round(time.time() - t0, 3)
        return rec

    from plant3d_manifold.runner.sandbox import run_script_in_sandbox
    try:
        session, entry, shapes = run_script_in_sandbox(abspath, call)
    except Exception as exc:
        rec["status"] = "error"
        rec["stage"] = "run"
        rec["error"] = repr(exc)[:300]
        rec["run_seconds"] = round(time.time() - t0, 3)
        return rec

    rec["entry"] = entry
    rec["n_ports"] = len(getattr(session, "ports", []) or [])
    if not shapes:
        rec["status"] = "empty"
        rec["run_seconds"] = round(time.time() - t0, 3)
        return rec

    fp = geometric_fingerprint(shapes)
    rec.update(fp)
    if fp["n_solids"] == 0:
        rec["status"] = "empty"
    elif fp["volume"] is not None and fp["volume"] < 0.0:
        rec["status"] = "negative_volume"
    elif fp["n_solids"] == 0 or fp["shape_count"] == 0:
        rec["status"] = "empty"

    # Optional mesh fingerprint (must never abort the record).
    if do_mesh:
        rec.update(mesh_fingerprint(shapes, deflection=0.8))
    else:
        rec["mesh_ok"] = False
        rec["mesh_error"] = "disabled"
    rec["run_seconds"] = round(time.time() - t0, 3)
    return rec


# ---------------------------------------------------------------------------
# Resumable JSONL writer
# ---------------------------------------------------------------------------
def load_done(jsonl_path):
    done = {}
    if os.path.isfile(jsonl_path):
        with open(jsonl_path, "r", encoding="utf-8") as fp:
            for line in fp:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    done[obj["rel"]] = obj
                except Exception:
                    continue
    return done


def summarize(records, total_seconds, attempted):
    counts = {"ok": 0, "error": 0, "empty": 0, "skip": 0, "negative_volume": 0}
    errs, empties, negs, skips, meshfail = [], [], [], [], []
    for r in records:
        st = r.get("status", "ok")
        counts[st] = counts.get(st, 0) + 1
        if st == "error":
            errs.append({"rel": r["rel"], "stage": r.get("stage"), "error": r.get("error")})
        elif st == "empty":
            empties.append({"rel": r["rel"], "group": r.get("group"), "n_solids": r.get("n_solids"),
                            "skip_reason": r.get("skip_reason")})
        elif st == "negative_volume":
            negs.append({"rel": r["rel"], "group": r.get("group"), "volume": r.get("volume")})
        elif st == "skip":
            skips.append({"rel": r["rel"], "reason": r.get("skip_reason")})
        if r.get("status") in ("ok", "negative_volume") and r.get("mesh_ok") is False:
            meshfail.append({"rel": r["rel"], "mesh_error": r.get("mesh_error")})
    return {
        "attempted": attempted,
        "written": len(records),
        "counts": counts,
        "total_run_seconds": round(total_seconds, 2),
        "errors": errs,
        "empty_geometry": empties,
        "negative_volume": negs,
        "skipped": skips,
        "mesh_failures": meshfail,
        "notes": "Records preserve CURRENT OCC behavior incl. quirks (skip/negative/mesh-fail).",
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="OCC geometric fingerprint baseline collector")
    ap.add_argument("--roots", nargs="*", default=list(DEFAULT_ROOTS),
                    help="pyscripts sub-roots to enumerate (default: %(default)s)")
    ap.add_argument("--limit", type=int, default=0, help="process at most N scripts (0 = all)")
    ap.add_argument("--include", default="", help="substring filter on rel path (case-insensitive)")
    ap.add_argument("--smoke", action="store_true", help="run ~15 representative scripts (one per category)")
    ap.add_argument("--mesh", action="store_true", default=True, help="also compute mesh fingerprint (default on)")
    ap.add_argument("--no-mesh", dest="mesh", action="store_false", help="skip mesh fingerprint")
    ap.add_argument("--out", default=os.path.join(_HERE, "golden_occ.jsonl"))
    ap.add_argument("--summary", default=os.path.join(_HERE, "golden_occ_summary.json"))
    ap.add_argument("--restart", action="store_true", help="ignore existing JSONL and rebuild it")
    args = ap.parse_args(argv)

    if args.restart and os.path.isfile(args.out):
        os.remove(args.out)

    all_targets = list(iter_component_scripts(args.roots))
    if args.include:
        needle = args.include.lower()
        all_targets = [(rel, p) for rel, p in all_targets if needle in rel.lower()]

    targets = all_targets
    if args.smoke:
        targets = pick_smoke_targets(all_targets, per_category=1)
    if args.limit and args.limit > 0:
        targets = targets[:args.limit]

    done = load_done(args.out)
    print("[fingerprint] enumerated scripts: %d ; selected this run: %d ; already-done in JSONL: %d"
          % (len(all_targets), len(targets), len(done)), flush=True)

    # Rebuild the file in target order each run: replay already-done records,
    # then append newly processed ones.  Keeping a single clean rewrite (rather
    # than blind append) means a crash mid-line can never leave a corrupt tail
    # in the golden file, while `done` still makes the pass resumable.
    fp_out = open(args.out, "w", encoding="utf-8")

    ordered_records = []
    if done:
        for rel, _ in targets:
            if rel in done:
                rec = done[rel]
                ordered_records.append(rec)
                fp_out.write(json.dumps(rec, ensure_ascii=False) + "\n")
        fp_out.flush()

    total_seconds = sum(float(r.get("run_seconds", 0) or 0) for r in ordered_records)
    processed = 0
    t_wall0 = time.time()
    try:
        for rel, abspath in targets:
            if rel in done:
                continue
            rec = fingerprint_one(rel, abspath, do_mesh=args.mesh)
            ordered_records.append(rec)
            fp_out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fp_out.flush()
            processed += 1
            total_seconds += float(rec.get("run_seconds", 0) or 0)
            if processed % 25 == 0 or args.smoke:
                el = time.time() - t_wall0
                print("  [%d/%d] %-46s %-14s solids=%s vol=%s diag=%s tri=%s (%.1fs elapsed)"
                      % (processed, len(targets), rec["stem"], rec["status"],
                         rec.get("n_solids"), rec.get("volume"), rec.get("bbox_diag"),
                         rec.get("triangle_count", "-"), el), flush=True)
    finally:
        fp_out.close()

    summary = summarize(ordered_records, total_seconds, len(targets))
    summary["elapsed_wall_seconds"] = round(time.time() - t_wall0, 2)
    summary["processed_this_run"] = processed
    summary["out_jsonl"] = os.path.abspath(args.out)
    with open(args.summary, "w", encoding="utf-8") as fp:
        json.dump(summary, fp, ensure_ascii=False, indent=2)
        fp.write("\n")

    print("[fingerprint] DONE. processed=%d (this run) written=%d counts=%s total_run_s=%.1f"
          % (processed, len(ordered_records), summary["counts"], total_seconds), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

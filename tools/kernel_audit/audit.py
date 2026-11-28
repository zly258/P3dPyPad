# -*- coding: utf-8 -*-
"""Offline audit for the pure-Python geometry kernel.

Forces the built-in kernel, then runs every Plant 3D script through the same
modeling, validation and preview pipeline used by the catalog publisher.
Outputs are written under ``build/kernel_audit`` so the repository's reference
images are never overwritten.
"""

from __future__ import annotations

import argparse
import importlib.abc
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

_FALLBACK_READY = False
_DISPLAY = None


class _BlockNativeOCC(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "OCC" or fullname.startswith("OCC."):
            raise ImportError("native OCC blocked by kernel_audit")
        return None


def _force_fallback():
    global _FALLBACK_READY
    if _FALLBACK_READY:
        return
    if REPO_ROOT not in sys.path:
        sys.path.insert(0, REPO_ROOT)
    sys.meta_path.insert(0, _BlockNativeOCC())
    import plant3d
    if not plant3d.USING_PYTHON_BACKEND:
        raise RuntimeError("fallback kernel was not activated")
    _FALLBACK_READY = True


def _get_display():
    global _DISPLAY
    if _DISPLAY is None:
        from plant3d.catalog.preview import open_offscreen_display
        _DISPLAY = open_offscreen_display()
    return _DISPLAY


def _iter_scripts(root):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".")]
        for name in sorted(files):
            if name.endswith(".py") and not name.startswith("_"):
                yield os.path.join(dirpath, name)


def _pick_params(job):
    sizes = job.get("sizes") or []
    if sizes:
        return dict(sizes[len(sizes) // 2].get("call") or {})
    return dict(job.get("defaults") or {})


def _shape_stats(shapes):
    verts = tris = solids = 0
    for item in shapes:
        shape = getattr(item, "shape", item)
        verts += len(getattr(shape, "verts", ()))
        tris += len(getattr(shape, "tris", ()))
        solids += len(getattr(shape, "solids", ()))
    return verts, tris, solids


def _run_one(job):
    path, out_root, do_validate, clean, draw_edges = job
    _force_fallback()

    started = time.time()
    record = {
        "script": os.path.abspath(path),
        "rel": os.path.relpath(path, REPO_ROOT),
        "ok": False,
        "skipped": False,
        "error": "",
        "traceback": "",
        "elapsed_ms": 0,
        "entry": "",
        "group": "",
        "annotate": False,
        "params": {},
        "verts": 0,
        "tris": 0,
        "solids": 0,
        "paths": {},
        "clean_path": "",
        "validate": None,
    }

    try:
        from plant3d.catalog.model import inspect_script, needs_dimension_annotation
        from plant3d.catalog.preview import render_custom_script_previews
        from plant3d.runner.sandbox import run_script_in_sandbox

        info = inspect_script(path, auto_generate_sizes=True)
        record["entry"] = info.get("stem") or ""
        record["group"] = info.get("group") or ""
        if info.get("skip_reason"):
            record["skipped"] = True
            record["error"] = "skipped: " + str(info["skip_reason"])
            record["elapsed_ms"] = int((time.time() - started) * 1000)
            return record

        params = _pick_params(info)
        record["params"] = params
        record["annotate"] = bool(needs_dimension_annotation(info))

        session, entry, shapes = run_script_in_sandbox(path, params)
        record["entry"] = entry or record["entry"]
        if not shapes:
            raise RuntimeError("script produced no bodies")

        verts, tris, solids = _shape_stats(shapes)
        record["verts"] = verts
        record["tris"] = tris
        record["solids"] = solids

        script_dir = os.path.dirname(path)
        rel_dir = os.path.relpath(script_dir, REPO_ROOT)
        out_dir = os.path.join(out_root, "previews", rel_dir)
        os.makedirs(out_dir, exist_ok=True)
        clean_path = os.path.join(out_dir, "%s_640_clean.png" % info["stem"]) if clean else ""

        display = _get_display()
        paths = render_custom_script_previews(
            display,
            shapes,
            out_dir,
            info["stem"],
            session=session,
            params_meta=info.get("params_meta") or info.get("params"),
            call_values=params,
            clean_path=clean_path or None,
            annotate=record["annotate"],
            draw_edges=draw_edges,
        )
        record["paths"] = {str(k): v for k, v in paths.items()}
        record["clean_path"] = clean_path

        if do_validate:
            from plant3d.catalog.validate import validate_script
            record["validate"] = validate_script(path, params=params)

        record["ok"] = True
    except BaseException as exc:  # noqa: BLE001
        record["error"] = "%s: %s" % (type(exc).__name__, exc)
        record["traceback"] = traceback.format_exc()
    finally:
        record["elapsed_ms"] = int((time.time() - started) * 1000)
    return record


def _collect_scripts(roots, pattern):
    paths = []
    for root in roots:
        root = os.path.abspath(root)
        if os.path.isfile(root):
            paths.append(root)
        elif os.path.isdir(root):
            paths.extend(_iter_scripts(root))
    if pattern:
        needle = pattern.lower()
        paths = [p for p in paths if needle in p.lower()]
    return sorted(set(paths))


def _write_json(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the Plant 3D catalog pipeline without native OCC")
    parser.add_argument("roots", nargs="*", help="script files or directories")
    parser.add_argument("--out", default=os.path.join(REPO_ROOT, "build", "kernel_audit"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--pattern", default="")
    parser.add_argument("--skip-validate", action="store_true")
    parser.add_argument("--no-clean", action="store_true")
    parser.add_argument("--no-edges", action="store_true", help="render shaded faces without model edge lines")
    args = parser.parse_args(argv)

    roots = args.roots or [
        os.path.join(REPO_ROOT, "pyscripts", "custom_scripts"),
        os.path.join(REPO_ROOT, "pyscripts", "supports"),
        os.path.join(REPO_ROOT, "pyscripts", "system_defaults"),
    ]
    scripts = _collect_scripts(roots, args.pattern)
    if args.limit:
        scripts = scripts[: args.limit]

    out_root = os.path.abspath(args.out)
    os.makedirs(out_root, exist_ok=True)
    results_path = os.path.join(out_root, "results.jsonl")
    summary_path = os.path.join(out_root, "summary.json")
    started = time.time()
    records = []

    print("scripts: %d" % len(scripts))
    print("output : %s" % out_root)
    print("workers: %d" % max(1, args.workers))
    sys.stdout.flush()

    jobs = [
        (path, out_root, not args.skip_validate, not args.no_clean, not args.no_edges)
        for path in scripts
    ]
    with open(results_path, "w", encoding="utf-8") as result_fp:
        with ProcessPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futures = {pool.submit(_run_one, job): job[0] for job in jobs}
            for index, future in enumerate(as_completed(futures), 1):
                path = futures[future]
                try:
                    record = future.result()
                except BaseException as exc:  # noqa: BLE001
                    record = {
                        "script": os.path.abspath(path),
                        "rel": os.path.relpath(path, REPO_ROOT),
                        "ok": False,
                        "error": "%s: %s" % (type(exc).__name__, exc),
                        "traceback": traceback.format_exc(),
                    }
                records.append(record)
                result_fp.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
                result_fp.flush()
                status = "SKIP" if record.get("skipped") else ("OK" if record.get("ok") else "FAIL")
                print("[%4d/%4d] %-4s %-55s %6dms" % (
                    index, len(scripts), status, record.get("rel", path), record.get("elapsed_ms", 0)
                ))
                if status == "FAIL":
                    print("       %s" % record.get("error", ""))
                sys.stdout.flush()

    elapsed = time.time() - started
    ok = [r for r in records if r.get("ok")]
    skipped = [r for r in records if r.get("skipped")]
    failed = [r for r in records if not r.get("ok") and not r.get("skipped")]
    annotated = [r for r in ok if r.get("annotate")]
    validation_failed = [
        r for r in ok if r.get("validate") and not r["validate"].get("ok")
    ]
    summary = {
        "scripts": len(scripts),
        "ok": len(ok),
        "skipped": len(skipped),
        "failed": len(failed),
        "annotated": len(annotated),
        "validation_failed": len(validation_failed),
        "elapsed_sec": round(elapsed, 2),
        "ok_ms_avg": round(sum(r.get("elapsed_ms", 0) for r in ok) / len(ok), 1) if ok else 0,
        "failed_scripts": [r.get("rel") for r in failed],
        "validation_failed_scripts": [r.get("rel") for r in validation_failed],
        "by_group": {},
    }
    groups = {}
    for record in records:
        key = record.get("group") or "(none)"
        bucket = groups.setdefault(key, {"total": 0, "ok": 0, "failed": 0, "skipped": 0})
        bucket["total"] += 1
        if record.get("skipped"):
            bucket["skipped"] += 1
        elif record.get("ok"):
            bucket["ok"] += 1
        else:
            bucket["failed"] += 1
    summary["by_group"] = dict(sorted(groups.items()))
    _write_json(summary_path, summary)
    print("")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("failed_scripts", "validation_failed_scripts")},
                     ensure_ascii=False, indent=2))
    if failed:
        print("failed scripts:")
        for record in failed:
            print("  - %s : %s" % (record.get("rel"), record.get("error")))
    if validation_failed:
        print("validation failures:")
        for record in validation_failed:
            print("  - %s : %s" % (record.get("rel"), record["validate"].get("issues")))
    print("results: %s" % results_path)
    print("summary: %s" % summary_path)
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())

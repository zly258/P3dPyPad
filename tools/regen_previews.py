# -*- coding: utf-8 -*-
"""Regenerate CustomScripts preview PNGs in place.

One offscreen display and one rasterizer JIT warmup are shared per worker
process, so regenerating a whole content folder does not pay the ~1.5s warmup
for every single script.  Each worker writes ``<stem>_640/200/64/32.png`` next
to its script, matching the catalog publisher's layout.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed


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


def _iter_scripts(root):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".")]
        for name in sorted(files):
            if not name.endswith(".py"):
                continue
            if (name.startswith("_") or name.startswith("dev_") or name.startswith("DEV_")
                    or name in ("setup.py", "sitecustomize.py")):
                continue
            yield os.path.join(dirpath, name)


def _pick_params(info):
    sizes = info.get("sizes") or []
    if sizes:
        return dict(sizes[len(sizes) // 2].get("call") or {})
    return dict(info.get("defaults") or {})


def _run_one(job):
    path, skip_existing = job
    started = time.time()
    result = {
        "script": path,
        "ok": False,
        "skipped": False,
        "annotate": False,
        "elapsed_ms": 0,
        "error": "",
        "traceback": "",
    }
    try:
        from plant3d_manifold.catalog.model import inspect_script, needs_dimension_annotation
        from plant3d_manifold.catalog.preview import render_custom_script_previews
        from plant3d_manifold.runner.sandbox import run_script_in_sandbox

        info = inspect_script(path, auto_generate_sizes=True)
        if info.get("skip_reason"):
            result["skipped"] = True
            result["error"] = "skipped: " + str(info["skip_reason"])
            return result

        out_dir = os.path.dirname(path)
        stem = info["stem"]
        expected = [os.path.join(out_dir, "%s_%d.png" % (stem, size)) for size in (640, 200, 64, 32)]
        if skip_existing and all(os.path.isfile(p) for p in expected):
            result.update(ok=True, skipped=True, error="skipped: up to date")
            return result

        params = _pick_params(info)
        result["annotate"] = bool(needs_dimension_annotation(info))
        session, _entry, shapes = run_script_in_sandbox(path, params)
        if not shapes:
            raise RuntimeError("script produced no bodies")

        display = _get_display()
        render_custom_script_previews(
            display,
            shapes,
            out_dir,
            stem,
            session=session,
            params_meta=info.get("params_meta") or info.get("params"),
            call_values=params,
            annotate=result["annotate"],
        )
        result["ok"] = True
    except BaseException as exc:  # noqa: BLE001
        result["error"] = "%s: %s" % (type(exc).__name__, exc)
        result["traceback"] = traceback.format_exc()
    finally:
        result["elapsed_ms"] = int((time.time() - started) * 1000)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Regenerate CustomScripts preview images in place")
    parser.add_argument("roots", nargs="+", help="content folders containing the .py scripts")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--pattern", default="")
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args(argv)

    scripts = []
    for root in args.roots:
        root = os.path.abspath(root)
        if os.path.isfile(root):
            scripts.append(root)
        elif os.path.isdir(root):
            scripts.extend(_iter_scripts(root))
        else:
            print("missing root:", root)
    if args.pattern:
        needle = args.pattern.lower()
        scripts = [p for p in scripts if needle in p.lower()]
    scripts = sorted(set(scripts))

    print("scripts: %d" % len(scripts))
    print("workers: %d" % max(1, args.workers))
    sys.stdout.flush()

    jobs = [(path, bool(args.skip_existing)) for path in scripts]
    results = []
    started = time.time()
    with ProcessPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = {pool.submit(_run_one, job): job[0] for job in jobs}
        for index, future in enumerate(as_completed(futures), 1):
            path = futures[future]
            try:
                result = future.result()
            except BaseException as exc:  # noqa: BLE001
                result = {
                    "script": path,
                    "ok": False,
                    "skipped": False,
                    "error": "%s: %s" % (type(exc).__name__, exc),
                    "traceback": traceback.format_exc(),
                    "elapsed_ms": 0,
                }
            results.append(result)
            status = "SKIP" if result.get("skipped") else ("OK" if result.get("ok") else "FAIL")
            print("[%4d/%4d] %-4s %6dms %s" % (
                index, len(scripts), status, result.get("elapsed_ms", 0), path))
            if status == "FAIL":
                print("       %s" % result.get("error", ""))
            sys.stdout.flush()

    ok = [r for r in results if r.get("ok") and not r.get("skipped")]
    skipped = [r for r in results if r.get("skipped")]
    failed = [r for r in results if not r.get("ok") and not r.get("skipped")]
    summary = {
        "scripts": len(scripts),
        "ok": len(ok),
        "skipped": len(skipped),
        "failed": len(failed),
        "elapsed_sec": round(time.time() - started, 1),
        "failed_scripts": [r.get("script") for r in failed],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())

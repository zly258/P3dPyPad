# -*- coding: utf-8 -*-
"""为原厂设备脚本补齐预览图。

Plant 3D 安装包里的 8 个设备脚本（CAPD1a 等泵设备）只带 XML 元数据，
不带 PNG 预览图——原厂预览图是在 Spec Editor 里运行时实时生成的。
这里用反编译出来的原厂脚本本身跑出实体并渲染四档预览图，
脚本来源仍是 Plant 3D 安装包，不是第三方重写。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render previews for vendor equipment scripts")
    ap.add_argument("--src", required=True, help="原厂设备脚本目录")
    ap.add_argument("--out", required=True, help="PNG 输出目录")
    args = ap.parse_args(argv)

    from plant3d_manifold.catalog.model import inspect_script
    from plant3d_manifold.catalog.preview import open_offscreen_display, render_custom_script_previews
    from plant3d_manifold.runner.sandbox import run_script_in_sandbox

    os.makedirs(args.out, exist_ok=True)
    display = open_offscreen_display()
    report = []
    for name in sorted(os.listdir(args.src)):
        if not name.endswith(".py"):
            continue
        path = os.path.join(args.src, name)
        stem = os.path.splitext(name)[0]
        entry = {"script": stem, "ok": False, "error": ""}
        try:
            info = inspect_script(path, auto_generate_sizes=True)
            sizes = info.get("sizes") or []
            params = dict(sizes[len(sizes) // 2].get("call") or {}) if sizes else dict(info.get("defaults") or {})
            session, _fn, shapes = run_script_in_sandbox(path, params)
            if not shapes:
                raise RuntimeError("脚本未产出实体")
            render_custom_script_previews(
                display,
                shapes,
                args.out,
                stem,
                session=session,
                params_meta=info.get("params_meta") or info.get("params"),
                call_values=params,
                annotate=False,
            )
            entry["ok"] = True
        except BaseException as exc:  # noqa: BLE001
            entry["error"] = "%s: %s" % (type(exc).__name__, exc)
            entry["traceback"] = traceback.format_exc()[-800:]
        report.append(entry)
        print(("OK   " if entry["ok"] else "FAIL ") + stem + " " + entry["error"], flush=True)

    with open(os.path.join(args.out, "_equipment_render_report.json"), "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

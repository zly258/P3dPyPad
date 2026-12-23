# -*- coding: utf-8 -*-
"""只更新脚本预览图：为每个所选脚本渲染一套 32/64/200/640 预览图到 CustomScripts。

严格约束：
- 每个脚本只取代表规格 `job["sizes"][len(job["sizes"]) // 2]`（与 `catalog/publish.py::_render` 一致），
  复用 `render_custom_script_previews` 输出 `<stem>_640.png`、`<stem>_200.png`、`<stem>_64.png`、`<stem>_32.png`
  到 `<content_dir>/CustomScripts/`。
- 绝不读写/修改任何 `.pcat`/`.acat`/`.pspc`/`.pspx`/`.peqx` 数据库，不复制 `.py`/`.csv`，
  不写 CustomScripts 的 `.xml` / `variants.map` 元数据，不改 CSV。
- 整个批次复用同一个离屏 display 视口；单脚本失败记录并继续。
"""

import argparse
import json
import os
import sys

from .model import inspect_script, iter_scripts
from .preview import (
    close_display,
    open_offscreen_display,
    render_custom_script_previews,
)
from .store import PLANT_CONTENT, script_target_dir

PREVIEW_SIZES = (640, 200, 64, 32)


class PreviewUpdateResult(object):
    """单个脚本的预览图更新结果。"""

    def __init__(
        self,
        script,
        stem="",
        status="updated",
        message="",
        preset="",
        written_files=None,
    ):
        self.script = script
        self.stem = stem or os.path.splitext(os.path.basename(script))[0]
        self.status = status
        self.message = message
        self.preset = preset or ""
        self.written_files = list(written_files or [])

    def to_dict(self):
        return {
            "script": self.script,
            "stem": self.stem,
            "status": self.status,
            "message": self.message,
            "preset": self.preset,
            "written_files": list(self.written_files),
        }


def custom_script_preview_paths(custom_scripts_dir, stem, sizes=PREVIEW_SIZES):
    """返回单个脚本的标准 4 档预览图路径映射 `{size: full_path}`。"""
    return {
        int(sz): os.path.join(custom_scripts_dir, "%s_%d.png" % (stem, int(sz)))
        for sz in sizes
    }


def _pick_representative_size(job):
    """按发布流程同等口径选取代表规格：优先 `sizes[len(sizes) // 2]`，无 sizes 时回退 defaults。"""
    sizes = job.get("sizes") or []
    if sizes:
        mid = sizes[len(sizes) // 2]
        return str(mid.get("preset") or ""), dict(mid.get("call") or {})
    defaults = dict(job.get("defaults") or {})
    if defaults:
        return str(job.get("stem") or ""), defaults
    return "", None


def _tell(callback, message):
    if callback is not None:
        callback(message)


def update_script_previews(
    paths,
    content_dir=None,
    plant_root=None,
    display=None,
    on_progress=None,
    auto_generate_sizes=False,
    runner=None,
    renderer=None,
    display_factory=None,
    display_closer=None,
):
    """为若干脚本各自更新一套 32/64/200/640 预览图到 `<content_dir>/CustomScripts`。

    - 每个脚本输出 `<stem>_640.png`、`<stem>_200.png`、`<stem>_64.png`、`<stem>_32.png`；
    - 不改动任何 `.pcat`/`.acat`/`.pspc`/`.pspx`/`.peqx` 元件库/等级库/设备包；
    - 不复制 `.py`/`.csv`，不写 CustomScripts 的 `.xml` / `variants.map` 元数据；
    - 整个批次复用同一个离屏 `display`；
    - 单个脚本失败记录后继续处理后续脚本。
    """
    plant_root = plant_root or PLANT_CONTENT
    if content_dir is None:
        content_dir = os.path.join(plant_root, "CPak Common")
    custom_scripts_dir = os.path.join(content_dir, "CustomScripts")
    os.makedirs(custom_scripts_dir, exist_ok=True)

    run_fn = runner
    if run_fn is None:
        from ..runner.sandbox import run_script_in_sandbox
        run_fn = run_script_in_sandbox
    render_fn = renderer if renderer is not None else render_custom_script_previews
    open_disp = display_factory if display_factory is not None else open_offscreen_display
    close_disp = display_closer if display_closer is not None else close_display

    script_paths = list(paths or [])
    total_scripts = len(script_paths)
    results = []

    preview_display = display
    owns_display = False
    if preview_display is None and total_scripts > 0:
        try:
            preview_display = open_disp()
            owns_display = True
        except Exception as exc:
            err_msg = "离屏预览视口创建失败：" + str(exc)
            _tell(on_progress, err_msg)
            for path in script_paths:
                results.append(PreviewUpdateResult(path, status="failed", message=err_msg))
            return results

    try:
        for idx, path in enumerate(script_paths, 1):
            job = inspect_script(path, auto_generate_sizes=auto_generate_sizes)
            stem = job.get("stem") or os.path.splitext(os.path.basename(path))[0]

            if job.get("skip_reason"):
                reason = str(job["skip_reason"])
                _tell(on_progress, "[%d/%d] 跳过 %s：%s" % (idx, total_scripts, stem, reason))
                results.append(PreviewUpdateResult(path, stem=stem, status="skipped", message=reason))
                continue

            preset, call_values = _pick_representative_size(job)
            if call_values is None:
                reason = "脚本没有可用规格或默认参数"
                _tell(on_progress, "[%d/%d] 跳过 %s：%s" % (idx, total_scripts, stem, reason))
                results.append(PreviewUpdateResult(path, stem=stem, status="skipped", message=reason))
                continue

            _tell(
                on_progress,
                "[%d/%d] 正在更新 %s 预览图（代表规格 %s）..."
                % (idx, total_scripts, stem, preset or "默认"),
            )
            try:
                target_dir = script_target_dir(custom_scripts_dir, job.get("path") or path)
                os.makedirs(target_dir, exist_ok=True)
                session, _entry, shapes = run_fn(job["path"], call_values)
                out_map = render_fn(
                    preview_display,
                    shapes,
                    target_dir,
                    stem,
                    session=session,
                    params_meta=job.get("params_meta") or job.get("params"),
                    call_values=call_values,
                )
                if isinstance(out_map, dict):
                    written_files = [out_map[sz] for sz in PREVIEW_SIZES if sz in out_map]
                else:
                    written_files = list(custom_script_preview_paths(target_dir, stem).values())
                msg = "已更新 %d 张预览图（代表规格 %s）" % (len(written_files), preset or "默认")
                _tell(on_progress, "完成 %s：%s" % (stem, msg))
                results.append(
                    PreviewUpdateResult(
                        path,
                        stem=stem,
                        status="updated",
                        message=msg,
                        preset=preset,
                        written_files=written_files,
                    )
                )
            except Exception as exc:
                err_msg = str(exc)
                _tell(on_progress, "失败 %s：%s" % (stem, err_msg))
                results.append(
                    PreviewUpdateResult(
                        path,
                        stem=stem,
                        status="failed",
                        message=err_msg,
                        preset=preset,
                    )
                )
    finally:
        if owns_display and preview_display is not None:
            close_disp(preview_display)

    return results


def _expand_script_inputs(inputs):
    out = []
    for raw in inputs or []:
        path = os.path.abspath(raw)
        if os.path.isdir(path):
            out.extend(iter_scripts(path))
        else:
            out.append(path)
    return out


def _main(argv=None):
    parser = argparse.ArgumentParser(
        description="只更新脚本预览图：为每个脚本生成一套 32/64/200/640 预览图到 CustomScripts（不改元件库）"
    )
    parser.add_argument("scripts", nargs="+", help="脚本文件或包含脚本的目录")
    parser.add_argument("--content", default=None, help="CPak Common 目录")
    parser.add_argument("--plant-root", default=PLANT_CONTENT, help="Plant 3D Content 根目录")
    parser.add_argument("--auto-sizes", action="store_true", help="缺少 CSV 时按函数默认值在内存中推导规格")
    parser.add_argument("--json", action="store_true", dest="as_json", help="以 JSON 输出结果")
    args = parser.parse_args(argv)

    scripts = _expand_script_inputs(args.scripts)
    results = update_script_previews(
        scripts,
        content_dir=args.content,
        plant_root=args.plant_root,
        auto_generate_sizes=args.auto_sizes,
        on_progress=None if args.as_json else (lambda text: sys.stdout.write(text + "\n")),
    )
    ok_cnt = sum(1 for r in results if r.status == "updated")
    skip_cnt = sum(1 for r in results if r.status == "skipped")
    fail_cnt = sum(1 for r in results if r.status == "failed")

    if args.as_json:
        payload = {
            "ok": fail_cnt == 0,
            "updated": ok_cnt,
            "skipped": skip_cnt,
            "failed": fail_cnt,
            "results": [r.to_dict() for r in results],
        }
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write("预览更新汇总：成功 %d / 跳过 %d / 失败 %d\n" % (ok_cnt, skip_cnt, fail_cnt))

    return 1 if fail_cnt > 0 else 0


if __name__ == "__main__":
    raise SystemExit(_main())

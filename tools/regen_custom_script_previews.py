# -*- coding: utf-8 -*-
"""批量重出 pyscripts/custom_scripts 全部脚本的四档预览图（32/64/200/640，带左下角 XYZ 坐标轴）。

用法:
    python tools/regen_custom_script_previews.py                 # 全量
    python tools/regen_custom_script_previews.py --limit 5        # 试跑
    python tools/regen_custom_script_previews.py --only REDUCER   # 按 stem 子串过滤

行为:
- 每个脚本在**其所在目录**就地生成 <stem>_32/_64/_200/_640.png（与既有布局一致），
  不写元件库/等级库/设备包，不改 .py/.csv/.xml；
- 复用同一个离屏 display（与 GUI 批量更新同路径），单个失败记录后继续；
- 结束时打印成功/失败清单与失败原因。
"""
import argparse
import glob
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
os.environ["P3D_KERNEL"] = "manifold"


def collect_scripts(root, only=None):
    pats = [
        os.path.join(root, "**", "*.py"),
        os.path.join(root, "*.py"),
    ]
    out = []
    seen = set()
    for pat in pats:
        for p in glob.glob(pat, recursive=True):
            rp = os.path.relpath(p, REPO).replace("\\", "/")
            if rp in seen:
                continue
            if os.path.basename(p).startswith("_"):
                continue
            stem = os.path.splitext(os.path.basename(p))[0]
            if only and only.lower() not in stem.lower():
                continue
            seen.add(rp)
            out.append(p)
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.join(REPO, "pyscripts", "custom_scripts"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    from plant3d_manifold.core.backend import install_backend
    if not install_backend(kernel="manifold"):
        print("!! manifold 后端安装失败"); return 2
    from plant3d_manifold.catalog.preview_update import update_script_previews

    scripts = collect_scripts(args.root, args.only)
    if args.limit:
        scripts = scripts[:args.limit]
    total = len(scripts)
    print(f"待重出脚本: {total} 个（每脚本 4 档 PNG）")

    t0 = time.time()
    done = {"ok": 0, "fail": 0}
    fails = []

    def on_progress(msg):
        print(f"  [{time.time()-t0:6.1f}s] {msg}", flush=True)

    # 逐脚本处理：每个脚本按其所在目录出图（保持与既有目录布局一致）
    results = []
    for i, sp in enumerate(scripts, 1):
        sdir = os.path.dirname(sp)
        stem = os.path.splitext(os.path.basename(sp))[0]
        try:
            from plant3d_manifold.catalog.model import inspect_script
            from plant3d_manifold.runner.sandbox import run_script_in_sandbox
            from plant3d_manifold.catalog.preview import (
                open_offscreen_display, close_display, render_custom_script_previews,
            )
            display = getattr(_STATE, "display", None)
            if display is None:
                display = open_offscreen_display()
                _STATE.display = display
            job = inspect_script(sp, auto_generate_sizes=True)
            sizes = job.get("sizes") or []
            params = dict(sizes[len(sizes) // 2].get("call") or {}) if sizes else dict(job.get("defaults") or {})
            session, _entry, shapes = run_script_in_sandbox(sp, params)
            paths = render_custom_script_previews(
                display, shapes, sdir, stem,
                session=session,
                params_meta=job.get("params_meta") or job.get("params"),
                call_values=params,
            )
            done["ok"] += 1
            if i % 25 == 0 or i == total:
                print(f"  进度 {i}/{total}  ok={done['ok']} fail={done['fail']}  {time.time()-t0:.1f}s", flush=True)
        except Exception as exc:
            done["fail"] += 1
            fails.append((os.path.relpath(sp, REPO).replace("\\", "/"), str(exc)[:160]))
            print(f"  !! {os.path.basename(sp)}: {str(exc)[:120]}", flush=True)

    try:
        from plant3d_manifold.catalog.preview import close_display
        d = getattr(_STATE, "display", None)
        if d is not None:
            close_display(d)
    except Exception:
        pass

    print(f"\n完成: ok={done['ok']} fail={done['fail']} 用时 {time.time()-t0:.1f}s")
    if fails:
        print("失败清单:")
        for r, e in fails:
            print(f"  {r} :: {e}")
    return 0 if done["fail"] == 0 else 1


class _STATE:
    display = None


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""Plant 3D 真机无人值守全量回归（2019 / 2026 均可）。

流程：确认版本与插件 DLL → 生成 .scr → 启动 acad.exe /product PLNT3D /b → 模态弹窗看门狗
→ 等待 unattended_done.flag → 解析 batch_report.json → 安全退出。

用法：
    python tools/auto_validate/plant3d_suite.py --year 2026 --output-dir test_output/plant3d_2026
    python tools/auto_validate/plant3d_suite.py --year 2019 --scripts-dir pyscripts/custom_scripts/06_equipment
    python tools/auto_validate/plant3d_suite.py --year 2026 --reviewed-scripts
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

CUR_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(CUR_DIR))
for _p in (CUR_DIR, REPO_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import (  # noqa: E402
    PYSCRIPTS_DIR,
    default_suite_output,
    find_acad_exe,
    plugin_bundle_dll,
)

from tools.autocad_runner.modal_watchdog import ModalWatchdog  # noqa: E402
from tools.autocad_runner.unattended_runner import _running_cad  # noqa: E402


def _write_scr(path, dll_path, src_dir, out_dir, command="PYBATCH_RUN", drawing=None, close_after=False):
    if command not in {"PYBATCH_RUN", "PYEQTEST", "PYPIPETEST"}:
        raise ValueError("Unsupported CAD test command")
    lines = []
    if drawing:
        if any(c in drawing for c in ('"', '\r', '\n')):
            raise ValueError("Invalid drawing path")
        lines.append('(command "_.OPEN" "%s")' % drawing.replace("\\", "/"))
    lines.append(command)  # use plugin normally installed/loaded by CAD
    if close_after:
        lines.append("_.QUIT")
    with open(path, "x", encoding="utf-8") as fp:
        fp.write("\n".join(lines) + "\n")


def run(year, src_dir, out_dir, timeout_seconds=3600, close_after=True,
        kill_existing=False, verbose=True, mode="scripts", drawing=None, spec_file=None, reviewed_scripts=False):
    if not reviewed_scripts:
        raise ValueError("Review all executable scripts and dependencies before running")
    if kill_existing:
        raise ValueError("Existing CAD processes are never terminated")
    if os.environ.get("CAD_EXE_%d" % year):
        raise ValueError("Use a normal Autodesk installation; explicit executable overrides require the hash-checked runner")
    exe = find_acad_exe(year)
    if not exe:
        raise RuntimeError("未找到 AutoCAD %d 的 acad.exe" % year)
    dll = plugin_bundle_dll(year)
    if not os.path.isfile(dll):
        raise RuntimeError("未找到 %d 对应插件 DLL：%s" % (year, dll))

    existing = _running_cad()
    if existing:
        raise RuntimeError("Existing CAD sessions must be saved and closed manually before isolated testing")

    equipment = (mode == "equipment")
    pipe = (mode == "pipe")
    if equipment:
        command, flag_name, report_name = "PYEQTEST", "equipment_done.flag", "equipment_report.json"
    elif pipe:
        command, flag_name, report_name = "PYPIPETEST", "pipetest_done.flag", "pipetest_report.json"
    else:
        command, flag_name, report_name = "PYBATCH_RUN", "unattended_done.flag", "batch_report.json"

    os.makedirs(out_dir, exist_ok=True)
    flag = os.path.join(out_dir, flag_name)
    report_json = os.path.join(out_dir, report_name)
    if any(os.path.lexists(p) for p in (flag, report_json)):
        raise FileExistsError("Choose a fresh output directory")
    scr = os.path.join(out_dir, "unattended_batch.scr")
    _write_scr(scr, dll, src_dir, out_dir, command, drawing, close_after)

    if verbose:
        print("=" * 66)
        label = "设备创建测试" if equipment else ("等级库/管件测试" if pipe else "批量测试")
        print("Plant 3D %d 无人值守%s" % (year, label))
        print("  acad.exe : %s" % exe)
        print("  plugin   : %s" % dll)
        print("  脚本目录 : %s" % src_dir)
        print("  输出目录 : %s" % out_dir)
        if drawing:
            print("  测试图纸 : %s" % drawing)
        print("  超时     : %d 秒" % timeout_seconds)
        print("-" * 66)

    env = os.environ.copy()
    env["P3D_BATCH_SRC"] = src_dir
    env["P3D_BATCH_OUT"] = out_dir
    env["PYTHONIOENCODING"] = "utf-8"
    if spec_file:
        env["P3D_SPEC_FILE"] = spec_file

    watchdog = ModalWatchdog(verbose=verbose)
    watchdog.start()
    proc = None
    completed = False
    try:
        args = [exe, "/product", "PLNT3D", "/b", scr]
        proc = subprocess.Popen(args, env=env,
                                stdout=open(os.path.join(out_dir, "acad_stdout.log"), "w"),
                                stderr=subprocess.STDOUT)
        watchdog.add_target_pid(proc.pid)

        t0 = time.time()
        while time.time() - t0 < timeout_seconds:
            if os.path.isfile(flag):
                completed = True
                break
            if proc.poll() is not None:
                # 进程自己退了：再等两秒看标志是否已落盘
                time.sleep(2.0)
                completed = os.path.isfile(flag)
                break
            time.sleep(1.0)
        elapsed = time.time() - t0

        if not completed:
            raise TimeoutError(
                "Plant 3D %d 批量测试超时（%.0f 秒）仍未收到完成标志 %s" % (year, elapsed, flag))

        # 完成后再给宿主几秒把报告刷盘
        time.sleep(1.5)
        data = {}
        if os.path.isfile(report_json):
            with open(report_json, "r", encoding="utf-8") as fp:
                data = json.load(fp)

        total = int(data.get("total") or 0)
        success = int(data.get("success") or 0)
        failed = int(data.get("failed") or total - success)
        if verbose:
            print("\nPlant 3D %d 结果：共 %d，成功 %d，失败 %d，耗时 %.1f 秒"
                  % (year, total, success, failed, data.get("duration_seconds") or elapsed))
            for item in (data.get("results") or []):
                if item.get("success"):
                    continue
                name = item.get("script_name") or item.get("name")
                print("  FAIL [%s] %s" % (name, (item.get("error") or "").splitlines()[:1]))
        return {
            "year": year,
            "mode": mode,
            "exe": exe,
            "dll": dll,
            "src_dir": src_dir,
            "out_dir": out_dir,
            "total": total,
            "success": success,
            "failed": failed,
            "duration_seconds": data.get("duration_seconds") or round(elapsed, 1),
            "report_json": report_json,
            "results": data.get("results") or [],
        }
    finally:
        watchdog.stop()
        if proc is not None and proc.poll() is None:
            print("CAD remains open if a normal save/quit prompt is awaiting the operator.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plant 3D 无人值守全量回归")
    parser.add_argument("--year", type=int, required=True, help="CAD 年份，如 2019 / 2026")
    parser.add_argument("--mode", choices=("scripts", "equipment", "pipe"), default="scripts",
                        help="scripts=构件脚本批测（PYBATCH_RUN）；equipment=设备创建（PYEQTEST）；"
                             "pipe=等级库/管件真机测试（PYPIPETEST）")
    parser.add_argument("--scripts-dir", default=PYSCRIPTS_DIR)
    parser.add_argument("--output-dir", default="")
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument("--kill-existing", action="store_true", help="Unsupported: existing CAD processes are never terminated")
    parser.add_argument("--reviewed-scripts", action="store_true", help="Operator reviewed all scripts and dependencies")
    parser.add_argument("--keep-open", action="store_true", help="测试完不退出 CAD（调试用）")
    parser.add_argument("--drawing", default="", help="先打开的测试图纸（建议使用已加入 Plant 项目的 DWG）")
    parser.add_argument("--spec", default="", help="PYPIPETEST 使用的等级库 .pspx 路径")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    out_dir = os.path.abspath(args.output_dir or default_suite_output(
        ("plant3d_%d" % args.year) if args.mode == "scripts" else
        (("p3deq_%d" % args.year) if args.mode == "equipment" else ("p3dpipe_%d" % args.year))))
    try:
        result = run(
            args.year,
            os.path.abspath(args.scripts_dir),
            out_dir,
            timeout_seconds=args.timeout,
            close_after=not args.keep_open,
            kill_existing=args.kill_existing,
            verbose=not args.quiet,
            mode=args.mode,
            drawing=args.drawing,
            spec_file=args.spec,
            reviewed_scripts=args.reviewed_scripts,
        )
    except Exception as exc:  # noqa: BLE001
        print("[错误] %s" % exc)
        return 2

    summary = {k: v for k, v in result.items() if k != "results"}
    with open(os.path.join(out_dir, "plant3d_summary.json"), "w", encoding="utf-8") as fp:
        json.dump(summary, fp, ensure_ascii=False, indent=2)
    print("\n汇总: %d/%d 通过, 失败 %d -> %s"
          % (result["success"], result["total"], result["failed"], out_dir))
    return 0 if result["failed"] == 0 and result["total"] > 0 else 1


if __name__ == "__main__":
    sys.exit(main())

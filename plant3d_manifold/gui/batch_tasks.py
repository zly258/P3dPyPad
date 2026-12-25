# -*- coding: utf-8 -*-
"""批量测试与批量生成四档预览图的后台线程池任务。"""

import os
import time
import traceback

from PySide6 import QtCore


PREVIEW_TIERS = (640, 200, 64, 32)


class BatchTaskSignals(QtCore.QObject):
    """批量任务信号转发器（QRunnable 不能直接携带 Qt 信号）。"""

    item_started = QtCore.Signal(int, int, int, str)
    item_finished = QtCore.Signal(int, int, int, str, bool, str, str)
    batch_finished = QtCore.Signal(int, int, int, bool)


class BatchTestTask(QtCore.QRunnable):
    """在线程池中顺序测试目录下的所有构件脚本，不阻塞 GUI 线程。"""

    def __init__(self, run_id, script_paths, cancel_event):
        super(BatchTestTask, self).__init__()
        self.setAutoDelete(True)
        self.run_id = run_id
        self.script_paths = list(script_paths)
        self.cancel_event = cancel_event
        self.signals = BatchTaskSignals()

    def run(self):
        from ..catalog.validate import _find_unsupported_primitive_calls
        from ..runner.sandbox import run_script_in_sandbox

        total = len(self.script_paths)
        passed = 0
        failed = 0
        stopped = False

        for idx, py_path in enumerate(self.script_paths, 1):
            if self.cancel_event.is_set():
                stopped = True
                break
            self.signals.item_started.emit(self.run_id, idx, total, py_path)
            t0 = time.perf_counter()
            try:
                api_issues = _find_unsupported_primitive_calls(py_path)
                if api_issues:
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    failed += 1
                    msg = "; ".join(api_issues)
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, False,
                        f"{elapsed_ms:.0f}ms | {msg}", msg,
                    )
                    continue

                session, entry_name, shapes = run_script_in_sandbox(py_path)
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                if not shapes:
                    failed += 1
                    msg = f"脚本 {entry_name} 未生成任何有效 3D 实体"
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, False,
                        f"{elapsed_ms:.0f}ms | {msg}", msg,
                    )
                else:
                    passed += 1
                    summary = f"{entry_name} | 实体:{len(shapes)} 端口:{len(session.ports)} | {elapsed_ms:.0f}ms"
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, True, summary, summary,
                    )
            except BaseException as exc:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                failed += 1
                tb = traceback.format_exc()
                brief = f"{type(exc).__name__}: {exc}"
                self.signals.item_finished.emit(
                    self.run_id, idx, total, py_path, False,
                    f"{elapsed_ms:.0f}ms | {brief}", tb,
                )

        self.signals.batch_finished.emit(self.run_id, passed, failed, stopped)


class BatchImageTask(QtCore.QRunnable):
    """在线程池中顺序为构件脚本生成四档规范预览图（按原相对路径保留子目录）。"""

    def __init__(self, run_id, script_paths, source_root, out_dir, cancel_event, skip_existing=False):
        super(BatchImageTask, self).__init__()
        self.setAutoDelete(True)
        self.run_id = run_id
        self.script_paths = list(script_paths)
        self.source_root = source_root or ""
        self.out_dir = out_dir
        self.cancel_event = cancel_event
        self.skip_existing = bool(skip_existing)
        self.signals = BatchTaskSignals()

    def _target_subdir(self, py_path):
        script_dir = os.path.dirname(os.path.abspath(py_path))
        if self.source_root:
            try:
                root_abs = os.path.abspath(self.source_root)
                rel = os.path.relpath(script_dir, root_abs)
                if rel and rel != "." and not rel.startswith(".."):
                    return os.path.normpath(os.path.join(self.out_dir, rel))
            except ValueError:
                pass
        return os.path.abspath(self.out_dir)

    @staticmethod
    def _all_tiers_exist(target_dir, stem):
        for sz in PREVIEW_TIERS:
            path = os.path.join(target_dir, f"{stem}_{sz}.png")
            if not (os.path.isfile(path) and os.path.getsize(path) > 0):
                return False
        return True

    def run(self):
        from ..catalog.model import inspect_script
        from ..catalog.preview import (
            close_display,
            open_offscreen_display,
            render_custom_script_previews,
        )
        from ..catalog.preview_update import _pick_representative_size
        from ..runner.sandbox import run_script_in_sandbox

        total = len(self.script_paths)
        passed = 0
        failed = 0
        stopped = False

        display = None
        try:
            os.makedirs(self.out_dir, exist_ok=True)
            display = open_offscreen_display()
        except BaseException as exc:
            err = f"离屏渲染视口创建失败: {exc}"
            for idx, py_path in enumerate(self.script_paths, 1):
                failed += 1
                self.signals.item_finished.emit(
                    self.run_id, idx, total, py_path, False, err, traceback.format_exc()
                )
            self.signals.batch_finished.emit(self.run_id, passed, failed, stopped)
            return

        try:
            for idx, py_path in enumerate(self.script_paths, 1):
                if self.cancel_event.is_set():
                    stopped = True
                    break
                self.signals.item_started.emit(self.run_id, idx, total, py_path)
                t0 = time.perf_counter()
                try:
                    job = inspect_script(py_path, auto_generate_sizes=True)
                    stem = job.get("stem") or os.path.splitext(os.path.basename(py_path))[0]
                    target_dir = self._target_subdir(py_path)

                    # 增量模式：4 档图片全部已存在且非空时直接跳过
                    if self.skip_existing and self._all_tiers_exist(target_dir, stem):
                        passed += 1
                        summary = f"{stem} | 已存在，跳过四档图生成"
                        self.signals.item_finished.emit(
                            self.run_id, idx, total, py_path, True, summary, f"输出目录: {target_dir}\n{summary}",
                        )
                        continue

                    preset, call_values = _pick_representative_size(job)
                    if call_values is None:
                        call_values = {}
                    os.makedirs(target_dir, exist_ok=True)

                    session, entry_name, shapes = run_script_in_sandbox(py_path, call_values)
                    if not shapes:
                        elapsed_ms = (time.perf_counter() - t0) * 1000.0
                        failed += 1
                        msg = f"脚本 {entry_name} 未生成任何有效 3D 实体"
                        self.signals.item_finished.emit(
                            self.run_id, idx, total, py_path, False,
                            f"{elapsed_ms:.0f}ms | {msg}", msg,
                        )
                        continue

                    out_map = render_custom_script_previews(
                        display,
                        shapes,
                        target_dir,
                        stem,
                        session=session,
                        params_meta=job.get("params_meta") or job.get("params"),
                        call_values=call_values,
                    )
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    passed += 1
                    names = ", ".join(os.path.basename(out_map[s]) for s in PREVIEW_TIERS if s in out_map)
                    summary = f"{stem} | {len(out_map)} 张图 ({names}) | 规格:{preset or '默认'} | {elapsed_ms:.0f}ms"
                    detail = f"输出目录: {target_dir}\n{summary}"
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, True, summary, detail,
                    )
                except BaseException as exc:
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    failed += 1
                    tb = traceback.format_exc()
                    brief = f"{type(exc).__name__}: {exc}"
                    self.signals.item_finished.emit(
                        self.run_id, idx, total, py_path, False,
                        f"{elapsed_ms:.0f}ms | {brief}", tb,
                    )
        finally:
            if display is not None:
                close_display(display)

        self.signals.batch_finished.emit(self.run_id, passed, failed, stopped)

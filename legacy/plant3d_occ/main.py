# -*- coding: utf-8 -*-
"""Plant 3D 独立交互式桌面开发视窗主入口 (脱离 AutoCAD 的轻量级 PyPad)。

用法：
    python plant3d_occ/main.py                          # 默认打开 pyscripts/ 根目录
    python plant3d_occ/main.py pyscripts/05_supports    # 打开指定构件目录，树形列出所有子脚本
    python plant3d_occ/main.py .../SUPPORT_PIPE_CLAMP.py # 打开指定单件脚本并渲染
"""

import argparse
import json
import os
import sys
import tempfile
import time

pkg_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if pkg_root not in sys.path:
    sys.path.insert(0, pkg_root)


def _run_cli(argv):
    parser = argparse.ArgumentParser(description="Plant 3D CLI & Desktop Workbench")
    parser.add_argument("--check-gui", action="store_true",
                        help="验证冻结环境能否正常导入 PySide6 QtCore/QtGui/QtWidgets")
    parser.add_argument("--check-native-viewer", action="store_true",
                        help="验证原生 OCP OpenGL 视口初始化、Triedron 坐标轴与离屏 Dump 出图")
    parser.add_argument("--render-preview", metavar="SCRIPT",
                        help="使用 OpenCASCADE 渲染指定脚本的轴测着色预览图")
    parser.add_argument("--vendor-component", metavar="STEM",
                        help="从原厂构件 zip（vendor_py311.zip）按需取用并渲染该构件")
    parser.add_argument("--output-dir", metavar="DIR", default="", help="预览图输出目录")
    parser.add_argument("--params-json", metavar="JSON", default="", help="参数 JSON 字符串")
    parser.add_argument("--publish", metavar="TARGET", help="发布单个脚本或目录到元件库/等级库/设备包")
    parser.add_argument("--publish-json", metavar="FILE", default="",
                        help="GUI 子进程发布任务 JSON（含 paths/content_dir/include_equipment 等）")
    parser.add_argument("--update-previews-json", metavar="FILE", default="",
                        help="GUI 子进程只更新脚本预览图任务 JSON（含 paths/content_dir 等）")
    parser.add_argument("--content-dir", metavar="DIR", default="", help="CPak Common 目录")
    parser.add_argument("--auto-sizes", action="store_true", default=True, help="缺失 CSV 时自动生成多规格尺寸")
    parser.add_argument("--add-to-spec", action="store_true", help="将元件库中的构件快速添加到等级库")
    parser.add_argument("--remove-from-spec", action="store_true", help="将构件从指定等级库中移除")
    parser.add_argument("--delete-published", action="store_true",
                        help="从元件库/等级库/设备包中真实删除指定构件")
    parser.add_argument("--remove-custom-script-files", action="store_true",
                        help="删除构件时同时清理 CustomScripts 下的脚本与预览图")
    parser.add_argument("--catalog", metavar="FILE", default="", help="源元件库 (.acat/.pcat) 路径")
    parser.add_argument("--spec", metavar="FILE", default="", help="目标等级库 (.pspc) 路径")
    parser.add_argument("--script-name", metavar="NAME", default="", help="构件脚本名 (ContentGeometryTemplate)")
    parser.add_argument("--equipment-type", metavar="PARTTYPE/PARTSUBTYPE", default="",
                        help="发布设备时显式指定设备类型，格式 PartType/PartSubType，"
                             "例如 Tank/VerticalVessel")

    args, unknown = parser.parse_known_args(argv)

    # 预览/发布都要等光栅器 JIT 预热；提前在后台启动，让预热与脚本执行重叠，
    # 单次轴测预览可省掉约 0.7s 的纯等待。
    if args.render_preview or args.publish or args.publish_json or args.update_previews_json or args.vendor_component:
        try:
            from plant3d_occ.core.backend import warmup_rasterizer_async
            warmup_rasterizer_async()
        except Exception:
            pass

    if args.check_gui:
        try:
            from PySide6 import QtCore, QtGui, QtWidgets
            qt_ver = getattr(QtCore, "__version__", "") or QtCore.qVersion()
            print(json.dumps({"ok": True, "qt": qt_ver}, ensure_ascii=False))
            return 0
        except Exception as exc:
            import traceback
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
            sys.stderr.write(traceback.format_exc())
            return 1

    if args.check_native_viewer:
        return _run_check_native_viewer(args.output_dir)

    if args.publish_json:
        return _run_publish_job(args.publish_json)

    if args.update_previews_json:
        return _run_preview_update_job(args.update_previews_json)

    if args.vendor_component:
        # 仿原厂 variants.zip：构件脚本在 zip 里按需取用，不落盘到工程目录。
        from plant3d_occ.catalog.preview import (
            close_display,
            open_offscreen_display,
            render_custom_script_previews,
        )
        from plant3d_occ.catalog.vendor_store import get_vendor_store

        store = get_vendor_store()
        source = store.source_for(args.vendor_component)
        if source is None:
            print("原厂构件 zip 中找不到: %s" % args.vendor_component)
            return 1
        item = store.find(args.vendor_component) or {}
        stem = item.get("stem") or args.vendor_component
        tmp_dir = tempfile.mkdtemp(prefix="p3d_vendor_")
        tmp_py = os.path.join(tmp_dir, stem + ".py")
        with open(tmp_py, "w", encoding="utf-8") as fp:
            fp.write(source)
        try:
            from plant3d_occ.catalog.model import inspect_script
            from plant3d_occ.runner.sandbox import run_script_in_sandbox

            job = inspect_script(tmp_py, auto_generate_sizes=True)
            params = {}
            if job.get("sizes"):
                params = dict(job["sizes"][len(job["sizes"]) // 2].get("call") or {})
            elif job.get("defaults"):
                params = dict(job["defaults"])
            if args.params_json:
                override = json.loads(args.params_json)
                if isinstance(override, dict):
                    params.update(override)
            session, _entry, shapes = run_script_in_sandbox(tmp_py, params)
            out_dir = args.output_dir or tmp_dir
            os.makedirs(out_dir, exist_ok=True)
            disp = open_offscreen_display()
            try:
                paths = render_custom_script_previews(
                    disp,
                    shapes,
                    out_dir,
                    stem,
                    session=session,
                    params_meta=job.get("params_meta") or job.get("params"),
                    call_values=params,
                )
            finally:
                close_display(disp)
            print(json.dumps({
                "ok": True,
                "stem": stem,
                "zh": item.get("zh", ""),
                "category": item.get("category", ""),
                "paths": {str(k): v for k, v in paths.items()},
            }, ensure_ascii=False))
        finally:
            try:
                import shutil as _shutil
                _shutil.rmtree(tmp_dir, ignore_errors=True)
            except Exception:
                pass
        return 0

    if args.render_preview:
        from plant3d_occ.catalog.model import inspect_script
        from plant3d_occ.catalog.preview import (
            close_display,
            open_offscreen_display,
            render_custom_script_previews,
        )
        from plant3d_occ.runner.sandbox import run_script_in_sandbox

        script_path = os.path.abspath(args.render_preview)
        job = inspect_script(script_path, auto_generate_sizes=True)
        params = {}
        if job.get("sizes"):
            params = dict(job["sizes"][len(job["sizes"]) // 2].get("call") or {})
        elif job.get("defaults"):
            params = dict(job["defaults"])
        if args.params_json:
            try:
                override = json.loads(args.params_json)
                if isinstance(override, dict):
                    for k, v in override.items():
                        try:
                            params[k] = float(v) if "." in str(v) else int(v)
                        except Exception:
                            params[k] = v
            except Exception:
                pass
        session, _entry, shapes = run_script_in_sandbox(script_path, params)
        out_dir = args.output_dir or os.path.dirname(script_path)
        hd_path = os.path.join(out_dir, f"{job['stem']}_hd.png")
        disp = open_offscreen_display()
        try:
            # 直接按 Plant 3D 官方四档命名输出：<STEM>_640.png (HLR 消隐线+参数名标注)
            # 以及 <STEM>_200.png / <STEM>_64.png / <STEM>_32.png (OCCT 着色+边线)
            paths = render_custom_script_previews(
                disp,
                shapes,
                out_dir,
                job["stem"],
                session=session,
                params_meta=job.get("params_meta") or job.get("params"),
                call_values=params,
                clean_path=hd_path,
            )
            payload = {
                "ok": True,
                "paths": {str(k): v for k, v in paths.items()},
                "hd": hd_path if os.path.isfile(hd_path) else paths.get(200, ""),
            }
            print(json.dumps(payload, ensure_ascii=False))
        finally:
            close_display(disp)
        return 0

    if args.publish:
        from plant3d_occ.catalog.manager import load_catalog_config
        from plant3d_occ.catalog.model import iter_scripts
        from plant3d_occ.catalog.publish import publish_scripts

        target = os.path.abspath(args.publish)
        scripts = list(iter_scripts(target)) if os.path.isdir(target) else [target]
        cfg = load_catalog_config()
        cdir = args.content_dir or cfg.get("content_dir")

        equipment_type = None
        if args.equipment_type:
            parts = args.equipment_type.split("/")
            if len(parts) == 2 and parts[0].strip() and parts[1].strip():
                equipment_type = (parts[0].strip(), parts[1].strip())

        results = publish_scripts(
            scripts,
            content_dir=cdir,
            write_preview=True,
            auto_generate_sizes=args.auto_sizes,
            validate=True,
            equipment_type=equipment_type,
        )
        out = [
            {"script": r.script, "status": r.status, "message": r.message, "catalog": r.catalog}
            for r in results
        ]
        print(json.dumps({"ok": True, "results": out}, ensure_ascii=False))
        return 0

    if args.add_to_spec:
        from plant3d_occ.catalog.manager import add_catalog_item_to_spec
        res = add_catalog_item_to_spec(args.catalog, args.spec, args.script_name)
        print(json.dumps(res, ensure_ascii=False))
        return 0

    if args.remove_from_spec:
        from plant3d_occ.catalog.manager import remove_item_from_spec
        res = remove_item_from_spec(args.spec, args.script_name)
        print(json.dumps(res, ensure_ascii=False))
        return 0

    if args.delete_published:
        from plant3d_occ.catalog.manager import delete_published_item, load_catalog_config
        cfg = load_catalog_config()
        cdir = args.content_dir or cfg.get("content_dir")
        res = delete_published_item(
            cdir,
            args.script_name,
            catalog_path=(args.catalog or None),
            remove_custom_script_files=bool(args.remove_custom_script_files),
        )
        print(json.dumps(res, ensure_ascii=False))
        return 0

    return None




def _run_check_native_viewer(output_dir: str = "") -> int:
    """自检原生 OCP OpenGL 视口：创建 OcpQtViewer3d、渲染真实 B-Rep 实体并 Dump PNG。"""
    import traceback
    import numpy as np
    from PIL import Image
    from PySide6 import QtCore, QtWidgets

    out_dir = os.path.abspath(output_dir) if output_dir else tempfile.mkdtemp(prefix="p3d_native_chk_")
    os.makedirs(out_dir, exist_ok=True)
    out_png = os.path.join(out_dir, "native_viewer.png")

    viewer_widget = None
    try:
        from plant3d_occ.gui.ocp_viewer import OcpQtViewer3d

        app = QtWidgets.QApplication.instance()
        if app is None:
            app = QtWidgets.QApplication(sys.argv[:1])

        viewer_widget = OcpQtViewer3d()
        viewer_widget.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        viewer_widget.setWindowFlags(
            QtCore.Qt.WindowType.Tool | QtCore.Qt.WindowType.FramelessWindowHint
        )
        viewer_widget.resize(640, 480)
        viewer_widget.show()
        app.processEvents()

        viewer_widget.InitDriver()
        disp = viewer_widget._display
        if disp is None or not getattr(viewer_widget, "_inited", False):
            raise RuntimeError("OcpQtViewer3d did not initialize")

        # 优先加载仓库盲板样例；若不在仓库根目录则用 OCP 原语构建带孔法兰实体
        shapes = []
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        sample_blind = os.path.join(repo_root, "pyscripts", "custom_scripts", "01_flanges", "BLIND_B1647_AB.py")
        if os.path.isfile(sample_blind):
            try:
                from plant3d_occ.catalog.model import inspect_script
                from plant3d_occ.runner.sandbox import run_script_in_sandbox

                job = inspect_script(sample_blind, auto_generate_sizes=True)
                params = dict(job["sizes"][len(job["sizes"]) // 2].get("call") or {}) if job.get("sizes") else dict(job.get("defaults") or {})
                _sess, _entry, shapes = run_script_in_sandbox(sample_blind, params)
            except Exception:
                shapes = []

        if not shapes:
            from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
            from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut
            from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir

            ax = gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0.0, 0.0, 1.0))
            flange = BRepPrimAPI_MakeCylinder(ax, 120.0, 28.0).Shape()
            neck = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, 28.0), gp_Dir(0.0, 0.0, 1.0)), 65.0, 80.0).Shape()
            bore = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, -1.0), gp_Dir(0.0, 0.0, 1.0)), 45.0, 110.0).Shape()
            solid = BRepAlgoAPI_Cut(BRepAlgoAPI_Fuse(flange, neck).Shape(), bore).Shape()
            shapes = [solid]

        for shp in shapes:
            disp.DisplayShape(shp, color=(0.55, 0.58, 0.62), update=False)

        viewer_widget.sync_size()
        disp.View_Iso()
        disp.FitAll()
        disp.Repaint()
        app.processEvents()

        ok_dump = bool(disp.View.Dump(out_png))
        if not ok_dump or not os.path.isfile(out_png) or os.path.getsize(out_png) < 200:
            raise RuntimeError("View.Dump failed or produced empty file")

        img = Image.open(out_png).convert("RGB")
        arr = np.asarray(img, dtype=np.float32)
        # 背景是冷灰渐变 (0.88..0.98)，统计明显低于背景或有色彩饱和度的像素（实体 + 坐标轴）
        non_bg = int(np.sum((arr.mean(axis=2) < 205.0) | (np.ptp(arr, axis=2) > 25.0)))
        if non_bg < 200:
            raise RuntimeError(f"Native viewer image appears blank (non_bg={non_bg})")

        payload = {
            "ok": True,
            "backend": "ocp-opengl",
            "image": out_png,
            "triedron": bool(getattr(disp, "_triedron_enabled", False)),
            "size": [int(img.width), int(img.height)],
            "non_bg_pixels": non_bg,
        }
        print(json.dumps(payload, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "backend": "ocp-opengl", "error": str(exc)}, ensure_ascii=False))
        sys.stderr.write(traceback.format_exc())
        return 1
    finally:
        if viewer_widget is not None:
            try:
                if viewer_widget._display is not None:
                    viewer_widget._display.EraseAll()
                viewer_widget.close()
            except Exception:
                pass


def _run_publish_job(job_file):
    """在独立进程中执行 GUI 发起的发布任务。

    GUI 通过 QProcess 调用这里，渲染与数据库写入都在子进程主线程完成，
    避免阻塞界面；即使渲染异常也只影响子进程。
    """
    # 强制子进程标准输出/错误流使用 UTF-8，避免 Windows 中文环境默认 GBK 导致管道乱码
    for _stream in (sys.stdout, sys.stderr):
        if _stream is not None and hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    from plant3d_occ.catalog.publish import publish_scripts

    with open(job_file, "r", encoding="utf-8") as fp:
        job = json.load(fp)

    def _tell(message):
        # 使用 ensure_ascii=True 以纯 ASCII 传输 JSON，父进程 json.loads 自动还原中文，彻底杜绝编码乱码
        line = "@P3D@PROGRESS " + json.dumps(str(message), ensure_ascii=True)
        sys.stdout.write(line + "\n")
        sys.stdout.flush()

    equipment_type = job.get("equipment_type")
    if equipment_type:
        equipment_type = (equipment_type[0], equipment_type[1])
    results = publish_scripts(
        job.get("paths") or [],
        content_dir=job.get("content_dir") or None,
        write_preview=bool(job.get("write_preview", True)),
        auto_generate_sizes=bool(job.get("auto_generate_sizes", True)),
        validate=bool(job.get("validate", True)),
        include_equipment=bool(job.get("include_equipment", True)),
        equipment_type=equipment_type,
        catalog_file=job.get("catalog_file") or None,
        catalog_name=job.get("catalog_name") or None,
        project_spec=job.get("project_spec") or None,
        project_spec_dir=job.get("project_spec_dir") or None,
        metadata_overrides=job.get("metadata_overrides") or None,
        on_progress=_tell,
    )
    payload = [
        {"script": r.script, "status": r.status, "message": r.message,
         "catalog": r.catalog}
        for r in results
    ]
    result_path = job.get("result_path") or ""
    if result_path:
        tmp_path = result_path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as fp:
            json.dump(payload, fp, ensure_ascii=False)
        os.replace(tmp_path, result_path)
    sys.stdout.write("@P3D@RESULT " + json.dumps(payload, ensure_ascii=True) + "\n")
    sys.stdout.flush()
    return 0


def _run_preview_update_job(job_file):
    """在独立进程中执行 GUI 发起的「只更新脚本预览图」任务。"""
    for _stream in (sys.stdout, sys.stderr):
        if _stream is not None and hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    from plant3d_occ.catalog.preview_update import update_script_previews

    with open(job_file, "r", encoding="utf-8") as fp:
        job = json.load(fp)

    def _tell(message):
        line = "@P3D@PROGRESS " + json.dumps(str(message), ensure_ascii=True)
        sys.stdout.write(line + "\n")
        sys.stdout.flush()

    results = update_script_previews(
        job.get("paths") or [],
        content_dir=job.get("content_dir") or None,
        auto_generate_sizes=bool(job.get("auto_generate_sizes", True)),
        on_progress=_tell,
    )
    payload = [r.to_dict() for r in results]
    result_path = job.get("result_path") or ""
    if result_path:
        tmp_path = result_path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as fp:
            json.dump(payload, fp, ensure_ascii=False)
        os.replace(tmp_path, result_path)
    sys.stdout.write("@P3D@RESULT " + json.dumps(payload, ensure_ascii=True) + "\n")
    sys.stdout.flush()
    return 0


def _log_exception(exc_type, exc_value, exc_tb):
    """把未捕获异常写入崩溃日志并打印到 stderr。"""
    import traceback
    text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    try:
        with open(os.path.join(tempfile.gettempdir(), "p3dpypad_crash.log"),
                  "a", encoding="utf-8") as fp:
            fp.write("\n[uncaught %s]\n%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), text))
    except Exception:
        pass
    try:
        sys.stderr.write(text)
    except Exception:
        pass


def _install_global_exception_hooks():
    """全局异常兜底。

    - sys.excepthook：主线程未捕获异常（main() 之外的顶层）。
    - threading.excepthook：工作线程未捕获异常。
    - QApplication.notify 的覆写在 `_safe_application_class()` 里通过子类完成：
      PySide6 的 `notify` 是 C++ 虚函数，直接给 `QApplication.notify` 赋值
      会让 Qt 在部分事件（如 QEvent::StyleChange）上报
      "QApplication.notify(...) is wrong (missing signature)"，
      必须用 Python 子类覆写才是合法签名。
    """
    sys.excepthook = _log_exception
    try:
        import threading
        threading.excepthook = lambda args: _log_exception(
            args.exc_type, args.exc_value, args.exc_traceback)
    except Exception:
        pass


_SAFE_APP_CLASS = None


def _safe_application_class():
    """返回带异常兜底的 QApplication 子类（只构建一次）。"""
    global _SAFE_APP_CLASS
    if _SAFE_APP_CLASS is not None:
        return _SAFE_APP_CLASS

    from PySide6 import QtCore, QtWidgets

    class _SafeApplication(QtWidgets.QApplication):
        """Qt 事件循环里槽函数抛出的异常默认会终止事件循环，这里统一拦截。"""

        _showing_error = False
        _last_error = ""

        def notify(self, receiver, event):  # noqa: N802 - Qt 虚函数命名
            # PySide6 会把布局项（QWidgetItem/QSpacerItem 等，非 QObject）当成
            # 事件接收者传进来；这些对象没有 QObject 指针，再交给
            # super().notify() 会抛 "called with wrong argument types"。
            # 它们本来就不接收 Qt 事件，直接按“未处理”返回即可。
            if not isinstance(receiver, QtCore.QObject):
                return False
            try:
                return super().notify(receiver, event)
            except SystemExit:
                raise
            except BaseException:
                _log_exception(*sys.exc_info())
                _SafeApplication._last_error = str(sys.exc_info()[1])[:500]
                if not _SafeApplication._showing_error:
                    _SafeApplication._showing_error = True
                    # 不能在 notify 里直接开模态框：QMessageBox 会再次进入事件
                    # 循环，一旦异常复现就会无限递归。延后到本轮事件结束再弹。
                    QtCore.QTimer.singleShot(0, _SafeApplication._show_error_dialog)
                return True  # 吞掉异常，保持事件循环存活

        @classmethod
        def _show_error_dialog(cls):
            try:
                QtWidgets.QMessageBox.critical(
                    None, "程序内部错误",
                    "发生未处理的异常，详情已记录到:\n%s\n\n%s" % (
                        os.path.join(tempfile.gettempdir(), "p3dpypad_crash.log"),
                        cls._last_error))
            except Exception:
                pass
            finally:
                cls._showing_error = False

    _SAFE_APP_CLASS = _SafeApplication
    return _SAFE_APP_CLASS


def main():
    # 原生崩溃 (0xc0000005) 时把 Python 调用栈写入日志，便于定位闪退
    try:
        import faulthandler
        _crash_log = os.path.join(tempfile.gettempdir(), "p3dpypad_crash.log")
        _crash_fp = open(_crash_log, "a", encoding="utf-8", buffering=1)
        faulthandler.enable(file=_crash_fp, all_threads=True)
    except Exception:
        pass

    cli_flags = ("--check-gui", "--check-native-viewer", "--render-preview", "--publish",
                 "--publish-json", "--update-previews-json", "--add-to-spec",
                 "--remove-from-spec", "--delete-published", "--vendor-component")
    if any(f in sys.argv[1:] for f in cli_flags):
        code = _run_cli(sys.argv[1:])
        if code is not None:
            sys.exit(code)

    # 注册 Windows 专属应用 UserModelID，确保任务栏精准显示原生大尺寸 CAD 构件图标而非缩小副图标
    if sys.platform == "win32":
        try:
            import ctypes
            myappid = "Autodesk.AutoCAD.Plant3D.PyPad.Workbench"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except Exception:
            pass

    from PySide6 import QtWidgets, QtCore
    from plant3d_occ.gui.app_window import Plant3dPadAppWindow
    from plant3d_occ.gui.theme import apply_theme, get_app_icon

    QtWidgets.QApplication.setHighDpiScaleFactorRoundingPolicy(
        QtCore.Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QtWidgets.QApplication.instance()
    if app is None:
        app = _safe_application_class()(sys.argv)

    # 全局异常兜底：未捕获异常记入崩溃日志并弹窗提示，避免直接闪退
    _install_global_exception_hooks()

    # 应用严格遵循 $wpf-ui-style 工业CAD规范的 QSS 样式与图标
    apply_theme(app)

    # 默认加载目录或脚本 (优先使用命令行参数，未指定时由窗口内部动态推导)
    default_target = None
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        default_target = os.path.abspath(sys.argv[1])

    win = Plant3dPadAppWindow(default_path=default_target)
    win.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()

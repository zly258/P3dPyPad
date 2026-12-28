# -*- coding: utf-8 -*-
"""发布入口：自动写入元件库 (.acat/.pcat) 与等级库 (.pspc/.pspx) 或设备包 (.peqx)，
自动复制脚本并生成 CustomScripts 注册元数据 (<Script>.xml, variants.map, ScriptGroup.xml)，
自动通过 Manifold-3D 离屏渲染轴测着色预览图 (640/200/64/32)。
"""
import os

from . import custom_xml, equipment
from .audit import auto_complete_job
from .model import apply_metadata_overrides, inspect_script
from .policies import (
    effective_domain,
    get_domain_policy,
    resolve_target_catalog,
    storage_domain,
)
from .preview import (
    close_display,
    grab_family_pngs,
    open_offscreen_display,
    render_custom_script_previews,
)
from .store import PLANT_CONTENT, LibrarySession, copy_script, preview_paths, script_target_dir

REGISTER_HINT = "请在 Plant 3D 中执行 PLANTREGISTERCUSTOMSCRIPTS，然后重新打开。"


class PublishResult(object):
    def __init__(self, script, status, message, catalog=""):
        self.script = script
        self.status = status
        self.message = message
        self.catalog = catalog


def _sync_published_spec(job, catalog_path, project_spec, project_spec_dir,
                         content_dir, state, on_progress):
    """选了项目等级就写入那一份，支吊架也同样。

    规格查看器能打开任意等级（例如 PipeSupports）。只有没选等级时，
    支吊架才回退到 PipeSupportsSpec，因为功能区「添加支吊架」默认找这个名字。
    """
    spec_path = project_spec or ""
    if not spec_path and job.get("domain") == "support" and project_spec_dir:
        if not state.get("support"):
            from .destinations import LOCKED_SUPPORT_SPEC_FILE
            from .manager import ensure_project_spec_copy
            state["support"] = ensure_project_spec_copy(
                project_spec_dir, content_dir, LOCKED_SUPPORT_SPEC_FILE)
        spec_path = state.get("support") or ""
        if not spec_path:
            return "。未选等级，且项目里没有 PipeSupportsSpec，支吊架只写进了 CPak Common"
    if not spec_path:
        return ""
    try:
        from .manager import add_catalog_item_to_spec
        add_catalog_item_to_spec(catalog_path, spec_path, job["stem"])
        return "。已加入项目等级 " + os.path.basename(spec_path)
    except Exception as exc:
        _tell(on_progress, "加入等级失败 %s：%s" % (job["stem"], exc))
        return "。加入等级失败: " + str(exc)


def _support_spec_override():
    """不再用配置项 support_spec 覆盖等级。界面选了哪一份就写哪一份；没选才回退 PipeSupportsSpec。"""
    return None


def publish_scripts(
    paths,
    content_dir=None,
    plant_root=None,
    display=None,
    write_preview=True,
    on_progress=None,
    validate=True,
    auto_generate_sizes=True,
    equipment_type=None,
    include_equipment=True,
    catalog_file=None,
    catalog_name=None,
    project_spec=None,
    project_spec_dir=None,
    metadata_overrides=None,
    auto_route_locked=False,
):
    """把若干脚本写入元件库和等级库（设备则生成 .peqx），并自动生成轴测着色预览图与注册元数据。

    equipment_type：可选 (PartType, PartSubType) 二元组，只对设备脚本生效，
    用于在设备发布时由用户显式指定设备类型；传 None 时按脚本 Group 自动推断。
    include_equipment：是否允许处理设备脚本（生成 .peqx）。发布构件页传 False
    ——设备与构件分链路发布，设备脚本一律在「发布设备」页处理，绝不写元件库。
    catalog_file：任意构件（配管、阀门、仪表、支吊架）写入这个元件库（须在 content_dir 下）。
    空则按该领域默认原厂库写入。指定后只写入该元件库，不自动额外写入其他库。
    project_spec：可选，发布成功后把零件加入这个项目等级（.pspc 全路径）。空则不写等级库。
    project_spec_dir：可选，项目等级表目录，供未选等级时支吊架回退复制 PipeSupportsSpec。
    """
    plant_root = plant_root or PLANT_CONTENT
    if content_dir is None:
        content_dir = os.path.join(plant_root, "CPak Common")
    if content_dir:
        try:
            os.makedirs(content_dir, exist_ok=True)
        except OSError as exc:
            _tell(on_progress, "无法创建内容目录 %s：%s" % (content_dir, exc))
    # 等级不读 support_spec / instrument_spec。选了项目等级就进那一份；
    # 支吊架没选等级时才回退到项目里的 PipeSupportsSpec。
    preview_display = display
    owns_preview_display = False
    if write_preview and preview_display is None:
        # 预览统一使用着色+边线离屏视口。离屏 OpenGL 上下文只能在进程主线程
        # 创建，因此 GUI 发布链路固定通过 QProcess 在独立子进程里执行这里；
        # 子进程崩溃也不会带走主程序。
        try:
            preview_display = open_offscreen_display()
            owns_preview_display = True
        except Exception as exc:
            _tell(on_progress, "离屏预览视口创建失败，本次跳过预览图：" + str(exc))

    results = []
    sessions = {}
    pending_sync = []
    try:
        for path in paths:
            job = inspect_script(path, auto_generate_sizes=auto_generate_sizes)
            # 没有同名 CSV 时自动生成一份默认预设表（按 def 签名默认值 + 标准管径
            # 系列推导），不再整体跳过——只有连参数都解析不出的脚本才真正不可发布。
            if job["skip_reason"] == "没有同名 CSV" and auto_generate_sizes:
                try:
                    from .model import ensure_script_csv
                    generated = ensure_script_csv(path)
                    if generated and os.path.isfile(generated):
                        _tell(on_progress, "已自动生成预设表 %s（按脚本默认值推导）"
                              % os.path.basename(generated))
                        job = inspect_script(path, auto_generate_sizes=auto_generate_sizes)
                except Exception as exc:
                    _tell(on_progress, "自动生成 %s.csv 失败：%s" % (job["stem"], exc))
            if metadata_overrides:
                apply_metadata_overrides(job, metadata_overrides)
            fill_info = auto_complete_job(job) if not job.get("skip_reason") else {}
            if fill_info.get("filled"):
                job.setdefault("warnings", [])
                for filled_item in fill_info["filled"]:
                    note = "已自动补全 %s" % filled_item.get("label", filled_item.get("key", ""))
                    if note not in job["warnings"]:
                        job["warnings"].append(note)
            if job["skip_reason"]:
                results.append(PublishResult(path, "skipped", job["skip_reason"]))
                _tell(on_progress, "跳过 %s：%s" % (job["stem"], job["skip_reason"]))
                continue
            # 防御性分流：设备脚本走 .peqx 专属分支；若 publish_scripts 被外部
            # 以 include_equipment=False 调用（发布构件页），设备脚本一律跳过，
            # 避免设备被误写进管道/仪表元件库。
            if job["domain"] == "equipment" and not include_equipment:
                results.append(PublishResult(path, "skipped", "设备脚本请在「发布设备」页发布 (.peqx)"))
                _tell(on_progress, "跳过 %s：设备脚本请在「发布设备」页发布" % job["stem"])
                continue
            if validate:
                from .validate import validate_script
                check = validate_script(path)
                if not check["ok"]:
                    detail = u"；".join(check["issues"])
                    results.append(PublishResult(path, "failed", u"校验不通过：" + detail))
                    _tell(on_progress, "校验不通过 %s：%s" % (job["stem"], detail))
                    continue

            custom_scripts_dir = os.path.join(content_dir, "CustomScripts")

            if job["domain"] == "equipment":
                try:
                    copied = copy_script(content_dir, job["path"])
                    custom_xml.write_custom_script_metadata(custom_scripts_dir, job)
                    peqx_path = os.path.join(content_dir, "equipment", job["stem"] + ".peqx")
                    preview = None
                    if write_preview:
                        try:
                            preview = _render_equipment_preview(preview_display, job, custom_scripts_dir)
                        except Exception as exc:
                            _tell(on_progress, "预览图生成失败：" + str(exc))
                    built = equipment.build_peqx(
                        job["path"], peqx_path, preview_png=preview,
                        display_name=job.get("tooltip_short"),
                        part_type=(equipment_type[0] if equipment_type else None),
                        part_sub_type=(equipment_type[1] if equipment_type else None),
                    )
                    note = "已生成设备模板 %s（%s/%s）。脚本已复制到 %s" % (
                        built["path"], built["part_type"], built["part_sub_type"], copied
                    )
                    if built.get("preview"):
                        note += "。预览图 " + built["preview"]
                    if not job["params"]:
                        note += "。注意：脚本没有 @param，设备对话框里将没有可调参数"
                    results.append(PublishResult(job["path"], "published", note, "equipment"))
                    _tell(on_progress, "完成 " + job["stem"] + "（设备模板）")
                except Exception as exc:
                    results.append(PublishResult(job["path"], "failed", str(exc)))
                    _tell(on_progress, "失败 %s：%s" % (job["stem"], exc))
                continue

            try:
                eff_dom = effective_domain(job)
                s_dom = storage_domain(eff_dom)
                policy = get_domain_policy(eff_dom) or {}
                use_custom = bool(catalog_file)
                target_file = ""
                target_name = ""
                if use_custom:
                    target_file, target_name, compat_err = resolve_target_catalog(
                        eff_dom,
                        requested_catalog_file=catalog_file,
                        content_dir=content_dir,
                        auto_route_locked=auto_route_locked,
                    )
                    if compat_err:
                        results.append(PublishResult(path, "skipped", compat_err))
                        _tell(on_progress, "跳过 %s：%s" % (job["stem"], compat_err))
                        continue
                    # 显式传入名字且未触发自动改道时保留原名
                    if target_file == os.path.basename(catalog_file) and catalog_name:
                        target_name = catalog_name
                    # 已通过兼容性校验后，按目标文件复用同一 SQLite 写会话，
                    # 防止 piping/instrumentation/support 共写同一自建 .pcat 时触发 database is locked。
                    session_key = ("__file__", os.path.normcase(target_file))
                else:
                    session_key = (s_dom, "")

                session = sessions.get(session_key)
                if session is None:
                    # 显式指定目标元件库，或域本身不写常规等级库，或有项目等级可写时，只更新元件库。
                    catalog_only_flag = (
                        use_custom
                        or (not policy.get("supports_spec", True))
                        or (s_dom == "support" and bool(project_spec or project_spec_dir))
                    )
                    session = LibrarySession(
                        content_dir, plant_root, s_dom,
                        catalog_file_override=(target_file if use_custom else None),
                        catalog_name_override=(target_name if use_custom else None),
                        catalog_only=True if catalog_only_flag else None,
                    )
                    session.open()
                    sessions[session_key] = session
                    if session.spec is None:
                        _tell(on_progress, "已准备元件库 " + session.info["catalog_name"])
                    else:
                        _tell(on_progress, "已准备 " + session.info["catalog_name"]
                              + " -> " + os.path.basename(session.spec_path))
                session.mark()
                try:
                    family = session.write_family(job)
                    session.release()
                except Exception:
                    session.undo()
                    raise
                copied = copy_script(content_dir, job["path"])
                custom_xml.write_custom_script_metadata(custom_scripts_dir, job)
                # 仅在未指定具体目标元件库（默认兼容模式）时才追加写入额外默认库
                extra = [] if use_custom else _publish_extra_catalogs(job, content_dir, plant_root, on_progress)
                note = "已写入 %s，%d 个尺寸。脚本已复制到 %s" % (
                    session.info["catalog_name"], len(job["sizes"]), copied,
                )
                if use_custom and auto_route_locked and target_file.lower() != os.path.basename(catalog_file).lower():
                    note += "（已按域规则自动分流至 %s）" % target_file
                if extra:
                    note += "；同时写入 " + "、".join(extra)
                if job["warnings"]:
                    note += "。" + "。".join(job["warnings"])
                if write_preview:
                    try:
                        _render(preview_display, job, content_dir, session.info["catalog_file"], family)
                        note += "。预览图已生成（轴测着色图）"
                    except Exception as exc:
                        note += "。预览图失败: " + str(exc)
                elif write_preview:
                    note += "。未生成预览图"
                result = PublishResult(path, "published", note, session.info["catalog_name"])
                results.append(result)
                if policy.get("supports_spec", True):
                    pending_sync.append((result, job, session.catalog_path))
                _tell(on_progress, "完成 %s" % job["stem"])
            except Exception as exc:
                results.append(PublishResult(path, "failed", str(exc)))
                _tell(on_progress, "失败 %s：%s" % (job["stem"], exc))
    finally:
        for session in sessions.values():
            session.close()
        if owns_preview_display and preview_display is not None:
            close_display(preview_display)
    # 等元件库事务提交后再读，否则加入等级会撞上未提交的写锁。
    sync_state = {}
    for result, job, catalog_path in pending_sync:
        extra = _sync_published_spec(
            job, catalog_path, project_spec, project_spec_dir,
            content_dir, sync_state, on_progress)
        if extra:
            result.message += extra
            _tell(on_progress, job["stem"] + extra)
    if any(item.status == "published" for item in results):
        _tell(on_progress, REGISTER_HINT)
    return results


def _publish_extra_catalogs(job, content_dir, plant_root, on_progress=None):
    """把同一个族再写进该域的额外元件库。"""
    try:
        from .store import domain_info
        info = domain_info(job["domain"])
    except Exception:  # noqa: BLE001
        return []

    written = []
    for extra in info.get("extra_catalogs") or []:
        target_name = extra.get("catalog_file")
        try:
            merged = dict(info)
            merged.update(extra)
            merged["catalog_only"] = True

            target = os.path.join(content_dir, target_name)
            candidates = [
                target,
                os.path.join(content_dir, target_name),
                os.path.join(plant_root, target_name),
                os.path.join(plant_root, "CPak Common", target_name),
                os.path.join(PLANT_CONTENT, target_name),
                os.path.join(PLANT_CONTENT, "CPak Common", target_name),
            ]
            donor = next((c for c in candidates if os.path.isfile(c)), None)
            if donor is None:
                raise RuntimeError("找不到用于追加的模板库：" + str(target_name))
            if not os.path.isfile(target):
                import shutil
                shutil.copy2(donor, target)

            session = LibrarySession(content_dir, plant_root, job["domain"])
            session.info = merged
            session.catalog_path = target
            session.catalog_donor = donor
            session.open()
            try:
                session.mark()
                try:
                    session.write_family(job)
                    session.release()
                except Exception:
                    session.undo()
                    raise
            finally:
                session.close()
            written.append(merged.get("catalog_name") or target_name)
            _tell(on_progress, "已同步写入 " + str(target_name))
        except Exception as exc:  # noqa: BLE001
            _tell(on_progress, "额外库写入失败 %s：%s" % (target_name, exc))
    return written


def _render_equipment_preview(display, job, custom_scripts_dir=None):
    """设备模板的主显示图（640×640 轴测 HLR 消隐线 + 参数名标注），打包进 peqx 的 preview/ 目录。

    Plant 3D 设备浏览器与「创建设备」对话框按原厂 Spec Editor 口径缩放显示预览图，
    640 的 HLR + 标注图缩小后仍有清晰棱线；此前发的是 200×200 着色图，缩小后糊成
    一团灰块，被误认为「发布后外形不对」——脚本建模本身一直是正确的（PYBATCH 实测
    与 Manifold 模型包围盒逐项 0% 偏差）。因此设备主显示图固定走消隐线 + 标注。
    """
    import tempfile
    from ..runner.sandbox import run_script_in_sandbox

    size = (job.get("sizes") or [None])[0]
    params = dict(size.get("call") or {}) if size else dict(job.get("defaults") or {})
    session, _name, shapes = run_script_in_sandbox(job["path"], params)
    handle, path = tempfile.mkstemp(suffix=".png")
    os.close(handle)
    # 640 档才会触发 render_plant3d_hlr_image（HLR 消隐线 + 纯参数名标注）。
    grab_family_pngs(
        display,
        shapes,
        {640: path},
        session=session,
        params_meta=job.get("params_meta") or job.get("params"),
        call_values=params,
        annotate=True,
    )
    if not (os.path.isfile(path) and os.path.getsize(path) > 0):
        try:
            os.remove(path)
        except OSError:
            pass
        return None
    if custom_scripts_dir:
        # CustomScripts 下的四档缩略图同步落入分类子目录，保持与 peqx 主图一致。
        target_dir = script_target_dir(custom_scripts_dir, job.get("path") or "")
        os.makedirs(target_dir, exist_ok=True)
        render_custom_script_previews(
            display,
            shapes,
            target_dir,
            job["stem"],
            session=session,
            params_meta=job.get("params_meta") or job.get("params"),
            call_values=params,
            annotate=True,
        )
    return path


def _render(display, job, content_dir, catalog_file, family):
    from ..runner.sandbox import run_script_in_sandbox
    size = job["sizes"][len(job["sizes"]) // 2]
    session, _name, shapes = run_script_in_sandbox(job["path"], size["call"])
    paths = preview_paths(content_dir, catalog_file, job["image"], family)
    grab_family_pngs(
        display,
        shapes,
        paths,
        session=session,
        params_meta=job.get("params_meta") or job.get("params"),
        call_values=size["call"],
    )
    custom_scripts_dir = os.path.join(content_dir, "CustomScripts")
    target_dir = script_target_dir(custom_scripts_dir, job.get("path") or "")
    os.makedirs(target_dir, exist_ok=True)
    render_custom_script_previews(
        display,
        shapes,
        target_dir,
        job["stem"],
        session=session,
        params_meta=job.get("params_meta") or job.get("params"),
        call_values=size["call"],
    )


def _tell(callback, message):
    if callback is not None:
        callback(message)


def _main():
    import argparse
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if root not in sys.path:
        sys.path.insert(0, root)
    parser = argparse.ArgumentParser(description="把构件脚本发布到 Plant 3D 元件库和等级库（自动生成轴测着色预览图）")
    parser.add_argument("scripts", nargs="+")
    parser.add_argument("--content", default=None, help="CPak Common 目录")
    parser.add_argument("--plant-root", default=PLANT_CONTENT)
    parser.add_argument("--no-preview", action="store_true")
    parser.add_argument("--auto-sizes", action="store_true", help="缺少 CSV 时自动按函数默认值生成尺寸表")
    args = parser.parse_args()
    results = publish_scripts(
        args.scripts,
        content_dir=args.content,
        plant_root=args.plant_root,
        write_preview=not args.no_preview,
        auto_generate_sizes=args.auto_sizes,
        on_progress=lambda text: sys.stdout.write(text + "\n"),
    )
    failed = 0
    for item in results:
        sys.stdout.write("%s  %s  %s\n" % (item.status, os.path.basename(item.script), item.message))
        if item.status == "failed":
            failed += 1
    if any(item.status == "published" for item in results):
        sys.stdout.write(REGISTER_HINT + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_main())

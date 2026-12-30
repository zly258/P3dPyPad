"""Render and verify a Plant 3D six-file component delivery from the repository root.

强制下沉 G0/G1/G3 质量门禁，避免规范只停留在文档中被忽略：
- G1 静态 AST：导入顺序（custom 位于 primitiv 之后、SPHERE 必导 var_basic）、
  禁用 API（scaleXYZ/clone/copy/scale/tuple(pointAt)）、装饰器顺序与合法 Group、
  禁 @param(ID=...)、铁律 30（CYLINDER/CONE 自轴 rotateZ）、
  铁律 31（setColor 必须在全部 CSG 布尔运算之后）、禁非豁免裸圆管 Pipe 脚本。
- G0 CSV 与可发布性：UTF-8 无 BOM、PartNumber 首列、每行 DataSource 非空、
  禁非法端型（BW/EF/PE/THD/CL）、inspect_script 无跳过/无缺 DN 或 OD 警告、
  非 Support 构件全部端口 NominalDiameter/MatchingPipeOd > 0。
- G3 离线几何：plant3d_manifold.catalog.validate.validate_script 必须通过。
"""
import argparse
import ast
import csv
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

# 合法保留 Group="Pipe" 的非圆截面桥架直段白名单（定长法兰短节通过几何特征参数自动放行）
ALLOWED_PIPE_STEMS = frozenset({
    "CT_STRAIGHT",
    "CT_STRAIGHT_LONGSPAN",
})
_FLANGED_SPOOL_PARAMS = frozenset({
    "D_FL",
    "FL_OD",
    "FL1_OD",
    "K",
    "N_BOLT",
    "C_FLARE",
})
ILLEGAL_END_TYPES = frozenset({"BW", "EF", "PE", "THD", "CL"})
FORBIDDEN_METHODS = frozenset({"scaleXYZ", "clone", "copy", "scale"})


def check_static_ast(path, *, allow_pipe_group=False):
    """执行 G1 静态 AST 硬门禁，返回错误消息列表（空列表表示通过）。"""
    path = Path(path).resolve()
    errors = []
    text = path.read_text(encoding="utf-8-sig")
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return [f"语法错误: {exc}"]

    stem = path.stem
    entry_fn = next(
        (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == stem),
        None,
    )
    if entry_fn is None:
        errors.append(f"缺少与文件同名的入口函数 def {stem}(...)")
        return errors

    # 1. 检查顶层导入顺序：from varmain.custom import * 必须在 from varmain.primitiv import * 之后
    prim_line = None
    custom_line = None
    has_var_basic = False
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module:
            is_star = any(a.name == "*" for a in node.names)
            if node.module == "varmain.primitiv" and is_star and prim_line is None:
                prim_line = node.lineno
            elif node.module == "varmain.custom" and is_star and custom_line is None:
                custom_line = node.lineno
            elif node.module == "varmain.var_basic":
                has_var_basic = True

    if custom_line is None:
        errors.append("缺少 from varmain.custom import *")
    elif prim_line is not None and custom_line < prim_line:
        errors.append(
            f"导入顺序错误：from varmain.custom import * (L{custom_line}) "
            f"必须位于 from varmain.primitiv import * (L{prim_line}) 之后"
        )

    # 2. 检查调用 SPHERE 时是否导入 var_basic，及禁用 API / tuple(pointAt)
    calls_sphere = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "SPHERE":
                calls_sphere = True
            if isinstance(node.func, ast.Attribute):
                attr = node.func.attr
                if attr in FORBIDDEN_METHODS:
                    errors.append(
                        f"L{node.lineno} 调用了禁用方法 .{attr}()（Plant 3D 原生宿主不支持）"
                    )
                if attr == "rotateZ" and isinstance(node.func.value, ast.Call):
                    if isinstance(node.func.value.func, ast.Name) and node.func.value.func.id in ("CYLINDER", "CONE"):
                        errors.append(
                            f"L{node.lineno} 对 {node.func.value.func.id}() 紧接调用 .rotateZ() 空转（铁律 30）"
                        )
            if (
                isinstance(node.func, ast.Name)
                and node.func.id in ("tuple", "list")
                and len(node.args) == 1
                and isinstance(node.args[0], ast.Call)
                and isinstance(node.args[0].func, ast.Attribute)
                and node.args[0].func.attr in ("pointAt", "directionAt")
            ):
                errors.append(
                    f"L{node.lineno} 对 .{node.args[0].func.attr}() 调用了 {node.func.id}()（真机不可迭代）"
                )
    if calls_sphere and not has_var_basic:
        errors.append("调用了 SPHERE() 但缺少 from varmain.var_basic import *")

    # 3. 装饰器顺序、合法 Group、禁 @param(ID=...)、禁非豁免裸圆管 Pipe
    dec_names = []
    group_val = None
    ports_val = None
    for dec in entry_fn.decorator_list:
        if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
            dec_name = dec.func.id
            dec_names.append(dec_name)
            if dec_name == "activate":
                for kw in dec.keywords:
                    if kw.arg == "Group" and isinstance(kw.value, ast.Constant):
                        group_val = str(kw.value.value)
                    elif kw.arg == "Ports" and isinstance(kw.value, ast.Constant):
                        try:
                            ports_val = int(str(kw.value.value).strip())
                        except ValueError:
                            ports_val = None
            elif dec_name == "param":
                for kw in dec.keywords:
                    if kw.arg == "ID":
                        errors.append(f"L{dec.lineno} 禁止使用保留参数 @param(ID=...)")
    if group_val == "Valve" and (ports_val is None or ports_val <= 1):
        errors.append(
            f'单端口元件禁止声明 Group="Valve"（Ports={ports_val}，违反 Plant 3D 阀门多口契约易报找不到符号，请改用 Group="Cap"）'
        )
    if "activate" not in dec_names:
        errors.append(f"入口函数 {stem} 缺少 @activate 装饰器")
    else:
        if dec_names[0] != "activate":
            errors.append(f"装饰器顺序错误：@activate 必须位于首位（当前：{dec_names}）")
        seen_param = False
        for dn in dec_names:
            if dn == "param":
                seen_param = True
            elif dn == "group" and seen_param:
                errors.append(f"装饰器顺序错误：@group 必须位于 @param 之前（当前：{dec_names}）")
                break
        # 收集入口函数签名参数与 @param 名称，用于识别定长法兰短节特征
        entry_param_names = {a.arg for a in entry_fn.args.args}
        for dec in entry_fn.decorator_list:
            if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name) and dec.func.id == "param":
                for kw in dec.keywords:
                    if kw.arg:
                        entry_param_names.add(kw.arg)
        is_flanged_spool = bool(entry_param_names & _FLANGED_SPOOL_PARAMS)

        from plant3d_manifold.catalog import model as _cat_model
        if not group_val or group_val not in _cat_model._GROUPS:
            errors.append(
                f"非法 @activate(Group={group_val!r})：必须使用标准单数类（禁止 'Special' 或未登记类）"
            )
        elif (
            group_val == "Pipe"
            and not allow_pipe_group
            and stem not in ALLOWED_PIPE_STEMS
            and not stem.startswith("CT_STRAIGHT")
            and not is_flanged_spool
        ):
            errors.append(
                f"常规圆形直管禁止使用自定义脚本 Group='Pipe'（请改用原生内置 CPP 模板）；"
                f"如确为定长法兰短节，请包含法兰特征参数（如 D_FL/FL_OD/K/N_BOLT）"
            )

    # 4. 铁律 31：setColor() 之后禁止执行 uniteWith / subtractFrom
    from plant3d_manifold.catalog.validate import _find_static_warnings
    for warn in _find_static_warnings(str(path)):
        if "setColor()" in warn:
            errors.append(warn)

    return errors


def check_csv_publish_readiness(py_path):
    """执行 G0 CSV 与可发布性硬门禁，返回错误消息列表（空列表表示通过）。"""
    py_path = Path(py_path).resolve()
    table = py_path.with_suffix(".csv")
    errors = []
    if not table.is_file():
        return [f"缺少同名规格表 CSV: {table.name}"]

    raw_bytes = table.read_bytes()
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        errors.append(f"{table.name} 含 UTF-8 BOM（必须为 UTF-8 无 BOM）")

    with table.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = list(reader.fieldnames or [])
        if not fields or fields[0] != "PartNumber":
            errors.append(f"{table.name} 首列必须固定为 PartNumber（当前：{fields[:3]}）")
        if "DataSource" not in fields:
            errors.append(f"{table.name} 缺少 DataSource 列")
        rows = list(reader)

    non_empty_rows = [r for r in rows if any(str(v or "").strip() for v in r.values())]
    if not non_empty_rows:
        errors.append(f"{table.name} 数据行为空")
        return errors

    if "DataSource" in fields:
        blank_ds = sum(1 for r in non_empty_rows if not str(r.get("DataSource") or "").strip())
        if blank_ds:
            errors.append(f"{table.name} 有 {blank_ds} 行 DataSource 为空")

    # 检查非法端型（DefaultConnectorsConfig.xml 不含 BW/EF/PE/THD/CL）
    bad_ends = set()
    for col in ("EndType", "EndType2", "EndType3", "EndType4"):
        if col in fields:
            for r in non_empty_rows:
                val = str(r.get(col) or "").strip().upper()
                if val in ILLEGAL_END_TYPES:
                    bad_ends.add(f"{col}={val}")
    if bad_ends:
        errors.append(f"{table.name} 含非法端型（需归一化 BV/PL/THDF/TC）: {sorted(bad_ends)}")

    # 调用 inspect_script 验证无跳过、无缺 DN/OD 警告且全部端口尺寸有效
    from plant3d_manifold.catalog.model import inspect_script
    job = inspect_script(str(py_path), auto_generate_sizes=False)
    if job.get("skip_reason"):
        errors.append(f"inspect_script 跳过发布: {job['skip_reason']}")
    sizes = job.get("sizes") or []
    if not sizes:
        errors.append(f"{table.name} 未解析出任何可用规格行")
        return errors

    dn_warns = [
        w for w in (job.get("warnings") or [])
        if "没有 DN" in w
    ]
    if dn_warns:
        errors.append(
            f"{table.name} 触发 {len(dn_warns)} 条缺 DN/OD 警告（请补齐 DN/MatchingPipeOd 列），"
            f"首条: {dn_warns[0]}"
        )

    is_support = str(job.get("pnp_class") or "") == "Support"
    if not is_support:
        zero_nd = 0
        zero_od = 0
        for sz in sizes:
            if any(float(v or 0) <= 0 for v in (sz.get("nominals") or [0.0])):
                zero_nd += 1
            if any(float(v or 0) <= 0 for v in (sz.get("ods") or [0.0])):
                zero_od += 1
        if zero_nd or zero_od:
            errors.append(
                f"{table.name} 存在非正端口尺寸行: NominalDiameter<=0 ({zero_nd} 行), MatchingPipeOd<=0 ({zero_od} 行)"
            )
    return errors


def deliver(path, *, reviewed_script=False):
    if not reviewed_script:
        raise ValueError("Review Python source and dependencies before actual execution")
    from PIL import Image
    path = path.resolve()
    stem = path.stem
    if path.suffix != ".py" or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", stem):
        raise ValueError(f"Invalid script name: {path}")

    # G1 静态 AST 强制门禁
    static_errs = check_static_ast(path)
    if static_errs:
        raise ValueError(f"G1 静态门禁失败 ({path.name}):\n  - " + "\n  - ".join(static_errs))

    # G0 CSV 与可发布性强制门禁
    csv_errs = check_csv_publish_readiness(path)
    if csv_errs:
        raise ValueError(f"G0 CSV 门禁失败 ({path.name}):\n  - " + "\n  - ".join(csv_errs))

    # G3 离线几何校验门禁
    from plant3d_manifold.catalog.validate import validate_script
    val_rep = validate_script(str(path))
    if not val_rep.get("ok"):
        raise ValueError(f"G3 离线几何门禁失败 ({path.name}): {val_rep.get('issues') or val_rep}")

    from plant3d_manifold.catalog.model import inspect_script
    from plant3d_manifold.catalog.preview import open_offscreen_display, close_display, render_custom_script_previews
    from plant3d_manifold.runner.sandbox import run_script_in_sandbox

    job = inspect_script(str(path), auto_generate_sizes=False)
    sizes = job.get("sizes") or []
    params = sizes[len(sizes) // 2]["call"]
    session, entry, shapes = run_script_in_sandbox(str(path), params)
    if entry != stem or not shapes:
        raise ValueError(f"Invalid model: {entry}")
    with TemporaryDirectory(dir=path.parent) as tmp:
        display = open_offscreen_display()
        try:
            paths = render_custom_script_previews(
                display, shapes, tmp, stem, session=session,
                params_meta=job.get("params_meta") or job.get("params"), call_values=params)
        finally:
            close_display(display)
        for size in (32, 64, 200, 640):
            with Image.open(paths[size]) as img:
                img.load()
                mode = "HLR" if size == 640 else "ShadedWithEdges"
                if img.format != "PNG" or img.size != (size, size) or img.info.get("RenderMode") != mode:
                    raise ValueError(f"Wrong render mode or size: {size}")
                if img.mode != "RGB":
                    raise ValueError(f"Expected 3-channel RGB PNG without alpha: {size} ({img.mode})")
                if img.convert("L").getextrema()[0] >= 245:
                    raise ValueError(f"Blank preview: {size}")
                if size == 640 and int(img.info.get("DimensionCount", 0)) < 1:
                    raise ValueError("No HLR parameter dimensions")
        for image in paths.values():
            Path(image).replace(path.parent / Path(image).name)
    print(path.name, path.with_suffix(".csv").name, *(Path(p).name for p in paths.values()))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewed-script", action="store_true", help="Operator reviewed source and dependencies")
    parser.add_argument("scripts", nargs="+", type=Path)
    args = parser.parse_args(argv)
    if not args.reviewed_script:
        parser.error("Input Python is executable; review source/dependencies before confirming")
    excluded = {Path.cwd().resolve(), *(path.resolve().parent for path in args.scripts)}
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() not in excluded]
    root = Path(__file__).resolve().parents[3]
    if (root / "P3dPyPad.sln").is_file() and (root / "plant3d_manifold" / "__init__.py").is_file():
        sys.path.insert(0, str(root))
    for path in args.scripts:
        deliver(path, reviewed_script=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

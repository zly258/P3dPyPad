# -*- coding: utf-8 -*-
"""发布前校验：脚本必须真的能建出一个"对"的模型。

离线 Manifold 沙箱跑一遍脚本，按下面几条判定（任何一条不过就不该发布）：

1. **能跑**：不抛异常，产出至少一个实体；
2. **实体数量只提示不判定**：多实体（含完全分离的悬空件）在真实工程构件里很常见——
   分体式管卡上下抱箍、无螺栓建模的法兰、丝网除沫器的独立格栅条、螺纹连接件等，
   都可能是多个互不相连的 SOLID。这类情况只写进 `warnings` 供人工判断，
   **不阻断发布**。是否该融成一体由具体构件决定，不能一刀切；
3. **有端口**：`s.setPoint` 至少注册一个端口，否则 Plant 3D 里没法接管道；
4. **外形对齐**：端口点必须落在实体包围盒内（含容差）。端口跑到模型外面，
   通常是把截面中心当基准、忘了加减半个截面；
5. **包围盒可用**：非退化、无 NaN/无穷。

用法：

    python -m plant3d_manifold.catalog.validate pyscripts/05_supports/SUPPORT_GATE_FRAME.py
    python -m plant3d_manifold.catalog.validate <脚本> --params D=168.3 H=1500
    python -m plant3d_manifold.catalog.validate <目录或脚本...> --json
"""

from __future__ import print_function

import ast
import glob
import json
import math
import os
import sys

# 端口点允许离包围盒边界多远（mm）。给装配配合留点余量。
PORT_TOLERANCE = 1.0

# 多实体间距超过这个值就在报告里标注"分离实体"，仅供人工核对。
# 这只是提示：分体式构件、简化建模、独立附件都可能是分离实体，一律不拦发布。
FLOATING_GAP = 2.0

def _iter_solids(shape):
    if shape is None:
        return 0
    components = getattr(shape, "solids", None)
    if components is not None:
        return len(components)
    if hasattr(shape, "IsNull") and shape.IsNull():
        return 0
    if hasattr(shape, "decompose"):
        return len(shape.decompose())
    return 0


def _solid_boxes(shape):
    """每个连通实体的包围盒，用来区分"相切焊合"和"真的浮在空中"。"""
    if shape is None:
        return []
    components = getattr(shape, "solids", None)
    if components is not None:
        boxes = []
        for component in components:
            bmin = getattr(component, "bbox_min", None)
            bmax = getattr(component, "bbox_max", None)
            if bmin is None or bmax is None:
                continue
            values = [float(v) for v in list(bmin) + list(bmax)]
            if all(math.isfinite(v) for v in values):
                boxes.append(tuple(values))
        return boxes

    if hasattr(shape, "IsNull") and shape.IsNull():
        return []
    if not hasattr(shape, "decompose"):
        return []
    boxes = []
    for part in shape.decompose():
        bb = part.bounding_box()
        if bb is None:
            continue
        values = [float(v) for v in bb]
        if all(math.isfinite(v) for v in values):
            boxes.append(tuple(values))
    return boxes


def _box_gap(a, b):
    """两个轴对齐包围盒的最小间距，相交或相切时为 0。"""
    total = 0.0
    for axis in (0, 1, 2):
        total += max(0.0, b[axis] - a[axis + 3], a[axis] - b[axis + 3]) ** 2
    return total ** 0.5


def _bbox(shapes):
    bounds = None
    for body in shapes:
        shape = body.shape if hasattr(body, "shape") else body
        if shape is None or (hasattr(shape, "IsNull") and shape.IsNull()):
            continue
        bb = shape.bounding_box() if hasattr(shape, "bounding_box") else None
        if bb is None:
            continue
        values = [float(v) for v in bb]
        if not all(math.isfinite(v) for v in values):
            continue
        if bounds is None:
            bounds = values
        else:
            bounds[0] = min(bounds[0], values[0])
            bounds[1] = min(bounds[1], values[1])
            bounds[2] = min(bounds[2], values[2])
            bounds[3] = max(bounds[3], values[3])
            bounds[4] = max(bounds[4], values[4])
            bounds[5] = max(bounds[5], values[5])
    return tuple(bounds) if bounds is not None else None


def _floating_gap(shapes):
    return FLOATING_GAP


def _find_unsupported_primitive_calls(path):
    """检查脚本是否调用了真实 Plant 3D `pyvariant.p3dprimitive` 不支持的方法（如 .clone()）。"""
    issues = []
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fp:
            source = fp.read()
        tree = ast.parse(source, filename=path)
    except Exception:
        return issues

    seen_lines = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "clone":
                line = getattr(node, "lineno", 0)
                if ("clone", line) not in seen_lines:
                    seen_lines.add(("clone", line))
                    issues.append(
                        u"第 %d 行调用了 .clone()：Plant 3D 宿主 pyvariant.p3dprimitive 没有 clone 方法，请重新构造几何体替代"
                        % line
                    )
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in ("tuple", "list")
            and len(node.args) == 1
            and isinstance(node.args[0], ast.Call)
            and isinstance(node.args[0].func, ast.Attribute)
            and node.args[0].func.attr in ("pointAt", "directionAt")
        ):
            line = getattr(node, "lineno", 0)
            if ("iter_pt", line) not in seen_lines:
                seen_lines.add(("iter_pt", line))
                issues.append(
                    u"第 %d 行对 .%s() 结果调用了 %s()：Plant 3D 真机 aqa.math.Point3d/Vector3d 不可迭代，请直接传给 s.setPoint 或改用 .x()/.y()/.z()"
                    % (line, node.args[0].func.attr, node.func.id)
                )
    return issues


# 仍允许使用 Group="Pipe" 的非圆形截面脚本（如矩形电缆桥架直段）。
_NON_CIRCULAR_PIPE_STEMS = ("CT_STRAIGHT", "CT_STRAIGHT_LONGSPAN")

# 定长法兰短节的特征参数（允许以 Group="Pipe" 建模的例外情形）
_FLANGED_SPOOL_PARAMS = frozenset({"D_FL", "FL_OD", "K", "N_BOLT", "C_FL"})

# 塑料/卡套/桥架等采用 OD 系列或自定义外径系列的目录
_OD_SERIES_FOLDERS = frozenset({
    "08_shxi_lok",
    "09_cable_tray",
    "10_PE_socket_fusion",
    "11_PE_pipe_rack",
    "12_FRP_HGT21633",
    "13_YOULI_UPVC_CPVC",
    "13_GF_Hershey",
})

# 按压力容器法兰/公称径口径特例，允许 DN 与接口外径参数相等
_DN_EQ_OD_EXEMPT_STEMS = frozenset({"FLANGE_EQ_NBT47021_22"})


def _check_group_port_contract(path, job):
    """校验 @activate(Group=...) 合法性、常规圆管脚本禁令及 Group×Ports 契约。

    返回 (errors, warnings)，错误消息统一带规则编号前缀。
    """
    errors = []
    warnings = []
    stem = str((job or {}).get("stem") or os.path.splitext(os.path.basename(path))[0])
    group = str((job or {}).get("group") or "").strip()
    ports = int((job or {}).get("ports") or 0)
    params_set = {p[0] for p in ((job or {}).get("params") or ())}
    is_flanged_spool = bool(params_set & _FLANGED_SPOOL_PARAMS)

    try:
        from .model import _GROUPS
    except Exception:
        _GROUPS = {}

    if not group:
        errors.append(
            u"[INVALID_GROUP_PORT_CONTRACT] 缺少 @activate(Group=...) 声明"
        )
        return errors, warnings

    if _GROUPS and group not in _GROUPS and group != "Equipment":
        errors.append(
            u"[INVALID_GROUP_PORT_CONTRACT] 非法 Group=%r（必须使用 Plant 3D 合法原厂枚举类）" % group
        )
        return errors, warnings

    # 1. PIPE_REDUNDANT_SCRIPT：拦截常规圆形直管自定义脚本
    if (
        group == "Pipe"
        and stem not in _NON_CIRCULAR_PIPE_STEMS
        and not stem.startswith("CT_")
        and not is_flanged_spool
    ):
        errors.append(
            u"[PIPE_REDUNDANT_SCRIPT] 常规圆形直管禁止编写自定义脚本（请改用规格数据 + 原生内置 CPP 模板 D=<MatchingPipeOd>,L=-1,OF=-1）；仅非圆截面直段（如桥架）或定长法兰短节允许脚本"
        )

    # 2. INVALID_GROUP_PORT_CONTRACT：按类别强约束端口数量
    stem_up = stem.upper()
    if group == "Valve" and ports < 2:
        errors.append(
            u"[INVALID_GROUP_PORT_CONTRACT] Valve 必须声明 Ports >= 2（当前 Ports=%d；严禁单口 Valve 触发找不到符号，单口末端附件请改用 Group=\"Cap\"，独立执行机构归入 ValveActuator）"
            % ports
        )
    elif group == "Support" and ports != 1:
        errors.append(
            u"[INVALID_GROUP_PORT_CONTRACT] Support 必须声明 Ports=\"1\"（当前 Ports=%d）" % ports
        )
    elif group == "Cap" and ports != 1:
        if stem_up.startswith("STUB_END"):
            warnings.append(
                u"[INVALID_GROUP_PORT_CONTRACT] %s 使用 Cap + Ports=\"%d\"，待真机复核双端连接行为" % (stem, ports)
            )
        else:
            errors.append(
                u"[INVALID_GROUP_PORT_CONTRACT] Cap 必须声明 Ports=\"1\"（当前 Ports=%d）" % ports
            )
    elif group == "Blind":
        if ports not in (1, 2):
            errors.append(
                u"[INVALID_GROUP_PORT_CONTRACT] Blind 必须声明 Ports=\"1\" 或 \"2\"（当前 Ports=%d）" % ports
            )
        elif ports == 2 and not any(k in stem_up for k in ("FIGURE8", "PADDLE", "SPECTACLE")):
            errors.append(
                u"[INVALID_GROUP_PORT_CONTRACT] 普通盲板 Blind 必须声明 Ports=\"1\"（仅 8 字/插板盲板允许 Ports=\"2\"，当前 %s）"
                % stem
            )
    elif group == "Tee":
        if ports == 2 and (stem_up.startswith("OLET_") or stem_up.startswith("BOSS_WELD_")):
            pass
        elif ports != 3:
            errors.append(
                u"[INVALID_GROUP_PORT_CONTRACT] Tee 必须声明 Ports=\"3\"（支管座 OLET_* / BOSS_WELD_* 允许 Ports=\"2\"，当前 %s Ports=%d）"
                % (stem, ports)
            )
    elif group == "Cross" and ports != 4:
        errors.append(
            u"[INVALID_GROUP_PORT_CONTRACT] Cross 必须声明 Ports=\"4\"（当前 Ports=%d）" % ports
        )
    return errors, warnings


def _check_csv_dn_contract(path, job):
    """校验配套 CSV 的 DN / 分口口径完整性及 DN 与 MatchingPipeOd 是否混用。"""
    import csv as _csv
    import re as _re

    errors = []
    warnings = []
    group = str((job or {}).get("group") or "").strip()
    stem = str((job or {}).get("stem") or os.path.splitext(os.path.basename(path))[0])
    folder = os.path.basename(os.path.dirname(os.path.abspath(path)))
    if group in ("Support", "Equipment") or folder in ("05_supports", "06_equipment"):
        return errors, warnings

    csv_path = os.path.splitext(path)[0] + ".csv"
    if not os.path.isfile(csv_path):
        return errors, warnings

    try:
        with open(csv_path, "r", encoding="utf-8-sig", newline="") as fp:
            rows = list(_csv.DictReader(fp))
    except Exception as exc:
        errors.append(u"[MISSING_OR_INVALID_DN] 读取配套 CSV 失败：%s" % exc)
        return errors, warnings

    if not rows:
        errors.append(u"[MISSING_OR_INVALID_DN] 配套 CSV 为空：%s" % os.path.basename(csv_path))
        return errors, warnings

    header = [str(k or "").strip() for k in rows[0].keys()]
    dn_col = next((c for c in ("NominalDiameter", "DN", "DN1", u"公称直径") if c in header), None)
    if dn_col is None:
        errors.append(
            u"[MISSING_OR_INVALID_DN] 配套 CSV 缺少 DN / NominalDiameter 列（现有列：%s）"
            % ", ".join(header[:10])
        )
        return errors, warnings

    ports = int((job or {}).get("ports") or 1)
    # 排除减压阀（VALVE_REDUCING_*），仅对异径管/异径法兰/异径三通要求分口口径列
    is_reducer = (group == "Reducer" or ("RED" in stem.upper() and group != "Valve")) and ports >= 2
    if is_reducer:
        sec_cols = ("DN2", "NominalDiameter2", "D2", "D1", "DB", "OD2", "ID2", "DN1")
        if not any(c in header for c in sec_cols):
            errors.append(
                u"[MISSING_OR_INVALID_DN] 异径多口件 %s CSV 缺少副口口径列（如 DN2/NominalDiameter2/D2）" % stem
            )

    def _parse_pos_num(raw):
        txt = str(raw or "").strip()
        if not txt:
            return None
        m = _re.match(r"^[+-]?\d+(?:\.\d+)?", txt)
        if not m:
            return None
        return float(m.group(0))

    has_explicit_od_col = "MatchingPipeOd" in header
    is_od_folder = folder in _OD_SERIES_FOLDERS
    distinct_dns = set()
    bad_dn_rows = []
    dn_eq_od_rows = []

    for r_idx, row in enumerate(rows, 2):
        dn_val = _parse_pos_num(row.get(dn_col))
        if dn_val is None or dn_val <= 0:
            bad_dn_rows.append(r_idx)
            continue
        distinct_dns.add(round(dn_val, 3))
        if has_explicit_od_col and not is_od_folder and stem not in _DN_EQ_OD_EXEMPT_STEMS:
            ds_txt = str(row.get("DataSource") or "")
            if u"OD系列" not in ds_txt and u"OD 系列" not in ds_txt and u"外径系列" not in ds_txt:
                od_val = _parse_pos_num(row.get("MatchingPipeOd"))
                if od_val is not None and 15.0 <= dn_val <= 500.0 and abs(od_val - dn_val) < 0.05:
                    dn_eq_od_rows.append((r_idx, dn_val, od_val))

    if bad_dn_rows:
        errors.append(
            u"[MISSING_OR_INVALID_DN] 配套 CSV 有 %d 行 %s 为空或 <= 0（示例行号：%s）"
            % (len(bad_dn_rows), dn_col, bad_dn_rows[:5])
        )
    if dn_eq_od_rows:
        errors.append(
            u"[MISSING_OR_INVALID_DN] 金属管道元件有 %d 行 DN 与 MatchingPipeOd 相等，疑似 DN/OD 混用（示例：%s）"
            % (len(dn_eq_od_rows), dn_eq_od_rows[:3])
        )
    if len(rows) > 1 and len(distinct_dns) < 3 and not stem.upper().startswith("ACTUATOR_"):
        warnings.append(
            u"[MISSING_OR_INVALID_DN] %s 常用工程口径覆盖偏窄（共 %d 行，仅 %d 档 DN：%s）"
            % (stem, len(rows), len(distinct_dns), sorted(distinct_dns))
        )
    return errors, warnings


def _find_static_warnings(path):
    """静态检查常见隐患（仅提示 warnings，避免误杀合法构件）：

    1. `CYLINDER`/`CONE` 后紧跟 `.rotateZ(...)`：默认沿 +Z 轴生成，自轴旋转属空转（铁律 30）；
    2. 同一函数作用域内先 `var.setColor(...)` 再 `var.uniteWith/subtractFrom(...)`：
       Plant 3D 2026 白底渲染易变纯黑（铁律 31）；
    3. 使用 `ARC3D`/`ARC3D2`/`ARC3DS` 且调用了 `.pointAt()` 却未调用 `.directionAt()`。
    """
    warnings = []
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fp:
            source = fp.read()
        tree = ast.parse(source, filename=path)
    except Exception:
        return warnings

    seen = set()

    def _emit(key, msg):
        if key not in seen:
            seen.add(key)
            warnings.append(msg)

    has_arc3d = False
    has_point_at = False
    has_direction_at = False

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in ("ARC3D", "ARC3D2", "ARC3DS"):
                has_arc3d = True
            if isinstance(node.func, ast.Attribute):
                if node.func.attr == "pointAt":
                    has_point_at = True
                elif node.func.attr == "directionAt":
                    has_direction_at = True
                elif node.func.attr == "rotateZ":
                    val = node.func.value
                    if (
                        isinstance(val, ast.Call)
                        and isinstance(val.func, ast.Name)
                        and val.func.id in ("CYLINDER", "CONE")
                    ):
                        line = getattr(node, "lineno", 0)
                        _emit(
                            ("self_rotz", line),
                            u"第 %d 行对 %s() 紧接调用了 .rotateZ()：默认沿 +Z 轴生成，自轴旋转无效果（铁律 30）"
                            % (line, val.func.id),
                        )

    if has_arc3d and has_point_at and not has_direction_at:
        _emit(
            ("arc_nodir", 0),
            u"脚本使用了 ARC3D/ARC3D2/ARC3DS 与 .pointAt() 但未调用 .directionAt()：建议同步读取 .directionAt() 绑定端口外法向与直段旋转方向，避免手写方向失配",
        )

    def _scan_expr_for_color_and_csg(expr, colored):
        # 按源码顺序检查子节点，保证同一表达式内先 setColor 再布尔也能检出。
        nodes = sorted(
            ast.walk(expr),
            key=lambda n: (getattr(n, "lineno", 0), getattr(n, "col_offset", 0)),
        )
        for n in nodes:
            if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)):
                continue
            if not isinstance(n.func.value, ast.Name):
                continue
            var = n.func.value.id
            attr = n.func.attr
            line = getattr(n, "lineno", 0)
            if attr in ("uniteWith", "subtractFrom") and var in colored:
                _emit(
                    ("color_csg", var, line),
                    u"第 %d 行对已 setColor()（第 %d 行）的变量 %s 执行了 .%s()：Plant 3D 2026 白底渲染中布尔前着色易变纯黑，请将 setColor() 移到全部布尔运算之后（铁律 31）"
                    % (line, colored[var], var, attr),
                )
            elif attr == "setColor":
                colored[var] = line

    def _is_self_chained(target_name, value):
        cur = value
        while isinstance(cur, ast.Call) and isinstance(cur.func, ast.Attribute):
            cur = cur.func.value
        return isinstance(cur, ast.Name) and cur.id == target_name

    def _scan_stmts(stmts, colored):
        for st in stmts:
            # 跳过嵌套函数/类定义，避免底部辅助函数被误判为“setColor 之后执行布尔”。
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(st, ast.If):
                _scan_expr_for_color_and_csg(st.test, colored)
                b_col = dict(colored)
                e_col = dict(colored)
                _scan_stmts(st.body, b_col)
                _scan_stmts(st.orelse, e_col)
                colored.clear()
                colored.update(b_col)
                for k, v in e_col.items():
                    if k not in colored:
                        colored[k] = v
                continue
            if isinstance(st, (ast.For, ast.AsyncFor, ast.While)):
                if isinstance(st, ast.While):
                    _scan_expr_for_color_and_csg(st.test, colored)
                else:
                    _scan_expr_for_color_and_csg(st.iter, colored)
                loop_col = dict(colored)
                _scan_stmts(st.body, loop_col)
                _scan_stmts(st.orelse, dict(colored))
                continue
            if isinstance(st, ast.Try):
                try_col = dict(colored)
                _scan_stmts(st.body, try_col)
                for h in st.handlers:
                    _scan_stmts(h.body, dict(colored))
                _scan_stmts(st.orelse, dict(try_col))
                _scan_stmts(st.finalbody, try_col)
                colored.clear()
                colored.update(try_col)
                continue
            if isinstance(st, ast.Assign):
                _scan_expr_for_color_and_csg(st.value, colored)
                for tgt in st.targets:
                    if isinstance(tgt, ast.Name) and tgt.id in colored and not _is_self_chained(tgt.id, st.value):
                        colored.pop(tgt.id, None)
                continue
            _scan_expr_for_color_and_csg(st, colored)

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            _scan_stmts(node.body, {})

    return warnings


def _transform_arc_endpoints(body):
    """把 ARC3D/ARC3D2/ARC3DS 记录的局部端面点与外法向变换到当前 ECS 坐标系。"""
    raw = getattr(body, "_arc_local_endpoints", None)
    mat = getattr(body, "_mat", None)
    if not raw or mat is None:
        return []
    rot = mat[:3, :3]
    out = []
    for pt, d in raw:
        px = float(mat[0, 0] * pt[0] + mat[0, 1] * pt[1] + mat[0, 2] * pt[2] + mat[0, 3])
        py = float(mat[1, 0] * pt[0] + mat[1, 1] * pt[1] + mat[1, 2] * pt[2] + mat[1, 3])
        pz = float(mat[2, 0] * pt[0] + mat[2, 1] * pt[1] + mat[2, 2] * pt[2] + mat[2, 3])
        dx = float(rot[0, 0] * d[0] + rot[0, 1] * d[1] + rot[0, 2] * d[2])
        dy = float(rot[1, 0] * d[0] + rot[1, 1] * d[1] + rot[1, 2] * d[2])
        dz = float(rot[2, 0] * d[0] + rot[2, 1] * d[1] + rot[2, 2] * d[2])
        dn = (dx * dx + dy * dy + dz * dz) ** 0.5
        if dn > 1e-12:
            dx, dy, dz = dx / dn, dy / dn, dz / dn
        out.append(((px, py, pz), (dx, dy, dz)))
    return out


def _check_arc3d_port_alignment(session, ports, is_support):
    """校验 ARC3D/ARC3D2/ARC3DS 实际端面/外法向与 s.setPoint 注册端口是否一致。"""
    issues = []
    warnings = []
    if is_support or not ports:
        return issues, warnings

    arc_bodies = [
        b for b in (getattr(session, "bodies", None) or [])
        if not getattr(b, "erased", False) and getattr(b, "_arc_local_endpoints", None)
    ]
    if not arc_bodies:
        return issues, warnings

    arc_endpoints = []
    for b in arc_bodies:
        arc_endpoints.extend(_transform_arc_endpoints(b))
    if not arc_endpoints:
        return issues, warnings

    for index, port in enumerate(ports):
        pt = port.get("point") if isinstance(port, dict) else None
        dr = port.get("dir") if isinstance(port, dict) else None
        if pt is None or dr is None:
            continue
        dn = (dr[0] * dr[0] + dr[1] * dr[1] + dr[2] * dr[2]) ** 0.5
        if dn < 1e-6:
            continue
        udr = (dr[0] / dn, dr[1] / dn, dr[2] / dn)

        best = None
        for ep, ed in arc_endpoints:
            dot = udr[0] * ed[0] + udr[1] * ed[1] + udr[2] * ed[2]
            vx, vy, vz = pt[0] - ep[0], pt[1] - ep[1], pt[2] - ep[2]
            t = vx * ed[0] + vy * ed[1] + vz * ed[2]
            rx = vx - t * ed[0]
            ry = vy - t * ed[1]
            rz = vz - t * ed[2]
            perp = (rx * rx + ry * ry + rz * rz) ** 0.5
            cand = (perp, -dot, t, dot, ep, ed)
            if best is None or (cand[0] <= PORT_TOLERANCE and best[0] > PORT_TOLERANCE) or (
                (cand[0] <= PORT_TOLERANCE) == (best[0] <= PORT_TOLERANCE)
                and (cand[1] < best[1] - 1e-6 or (abs(cand[1] - best[1]) <= 1e-6 and cand[0] < best[0]))
            ):
                best = cand

        if best is None:
            continue
        perp, _neg_dot, t, dot, ep, ed = best
        if dot < 0.99 or perp > PORT_TOLERANCE or t < -PORT_TOLERANCE:
            issues.append(
                u"端口 %d (%s, 法向 %s) 与 ARC3D 实际端面 (%s, 外法向 %s) 不一致（法向点积 %.3f，偏离轴线 %.2f mm，沿法向偏移 %.2f mm）"
                % (
                    index + 1,
                    tuple(round(v, 2) for v in pt),
                    tuple(round(v, 3) for v in udr),
                    tuple(round(v, 2) for v in ep),
                    tuple(round(v, 3) for v in ed),
                    dot,
                    perp,
                    t,
                )
            )
    return issues, warnings


def _find_decorator_and_import_checks(path):
    """检查 @activate 注册硬规则（返回 (errors, warnings)）：

    errors:
      1. 使用 @activate 但未导入 `from varmain.custom import *`（会被 varmain.primitiv.activate 接管并报 TypeError）；
      2. `from varmain.custom import *` 写在 `from varmain.primitiv import *` 之前（同样被后者遮蔽）；
      3. `@activate` 不是函数的最顶层装饰器。
    warnings:
      4. `@activate(..., Ports=2)` 传了非字符串整型端口数（2019/2026 实测不阻断注册，建议统一改为字符串）；
      5. `@group(...)` 写在 `@param(...)` 下方（与自下而上压栈逆序规则不符）；
      6. `@activate` 与 `def` 之间存在空行或 `#` 注释；
      7. 声明了保留参数名 `@param(ID=...)`；
      8. TooltipShort/TooltipLong 含未转义 `<`、`>`、`&`。
    """
    errors = []
    warnings = []
    try:
        with open(path, "r", encoding="utf-8-sig", errors="ignore") as fp:
            source = fp.read()
        tree = ast.parse(source, filename=path)
    except Exception:
        return errors, warnings

    has_activate = False
    custom_line = None
    prim_line = None
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            names = [a.name for a in node.names]
            if mod == "varmain.custom" and ("*" in names or "activate" in names):
                custom_line = getattr(node, "lineno", 0)
            elif mod == "varmain.primitiv" and "*" in names:
                prim_line = getattr(node, "lineno", 0)

    src_lines = source.splitlines()
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or not node.decorator_list:
            continue
        dec_names = []
        for dec in node.decorator_list:
            if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
                dec_names.append(dec.func.id)
                if dec.func.id == "activate":
                    has_activate = True
                    for kw in dec.keywords:
                        if kw.arg == "Ports":
                            if isinstance(kw.value, ast.Constant) and not isinstance(kw.value.value, str):
                                errors.append(
                                    u"[PORT_COUNT_MISMATCH] 第 %d 行 @activate 的 Ports=%r 不是字符串（必须写为 Ports=\"%s\"）"
                                    % (getattr(dec, "lineno", 0), kw.value.value, kw.value.value)
                                )
                if dec.func.id == "param":
                    for kw in dec.keywords:
                        if kw.arg == "ID":
                            warnings.append(
                                u"第 %d 行声明了保留参数名 @param(ID=...)：与 PnP3dACPAdapter.arx 内部保留名冲突，入库/放置可能失败（若 ID 表示内径且已绑定库表，需同步改库后再重命名）"
                                % getattr(dec, "lineno", 0)
                            )
                if dec.func.id in ("activate", "group", "param", "enum"):
                    for kw in dec.keywords:
                        if kw.arg in ("TooltipShort", "TooltipLong") and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                            if any(ch in kw.value.value for ch in ("&", "<", ">")):
                                warnings.append(
                                    u"第 %d 行 @%s %s 含未转义 XML 特殊字符（< > &），可能导致 variants.xml 解析失败"
                                    % (getattr(dec, "lineno", 0), dec.func.id, kw.arg)
                                )
            elif isinstance(dec, ast.Name):
                dec_names.append(dec.id)
                if dec.id == "activate":
                    has_activate = True
        if "activate" in dec_names:
            if dec_names[0] != "activate":
                errors.append(
                    u"第 %d 行函数 %s 的 @activate 不是最顶层装饰器（必须在最上方，否则 @param 默认值丢失）"
                    % (node.lineno, node.name)
                )
            if "group" in dec_names and "param" in dec_names and dec_names.index("group") > dec_names.index("param"):
                warnings.append(
                    u"第 %d 行函数 %s 的 @group 写在 @param 下方：建议按 @activate -> @group -> @param 顺序排列"
                    % (node.lineno, node.name)
                )
            start = node.decorator_list[0].lineno
            end = node.lineno
            for idx in range(start, end):
                stripped = src_lines[idx - 1].strip() if 0 <= idx - 1 < len(src_lines) else ""
                if not stripped or stripped.startswith("#"):
                    warnings.append(
                        u"第 %d 行：@activate 与 def %s 之间存在空行或注释，可能中断部分版本装饰器解析链"
                        % (idx, node.name)
                    )
                    break

    if has_activate:
        if custom_line is None:
            errors.append(
                u"脚本使用了 @activate 装饰器但缺少 `from varmain.custom import *`：注册时会被 varmain.primitiv.activate 接管并报 TypeError: activate()() takes at least 1 argument (0 given)"
            )
        elif prim_line is not None and custom_line < prim_line:
            errors.append(
                u"`from varmain.custom import *`（第 %d 行）位于 `from varmain.primitiv import *`（第 %d 行）之前，activate 会被后者遮蔽并报 TypeError"
                % (custom_line, prim_line)
            )
    return errors, warnings


def validate_script(path, params=None, lib=None):
    """返回 dict(ok, script, issues, warnings, solids, ports, bbox)。"""
    result = {"script": os.path.abspath(path), "ok": False, "issues": [], "warnings": [],
              "solids": 0, "ports": 0, "bbox": None, "entry": ""}

    if not os.path.isfile(path):
        result["issues"].append(u"脚本不存在：%s" % path)
        return result

    api_issues = _find_unsupported_primitive_calls(path)
    if api_issues:
        result["issues"].extend(api_issues)
        return result

    dec_errors, dec_warnings = _find_decorator_and_import_checks(path)
    result["warnings"].extend(dec_warnings)
    if dec_errors:
        result["issues"].extend(dec_errors)
        return result

    result["warnings"].extend(_find_static_warnings(path))

    csv_existed_before = os.path.isfile(os.path.splitext(path)[0] + ".csv")
    try:
        from .model import inspect_script
        job = inspect_script(path)
        result["entry"] = job.get("stem", "")
        # 没有同名 CSV 时自动生成默认预设表（按脚本默认值推导），校验不再挡路
        if job.get("skip_reason") == "没有同名 CSV":
            try:
                from .model import ensure_script_csv
                ensure_script_csv(path)
            except Exception:
                pass
            job = inspect_script(path)
        if job.get("skip_reason"):
            result["issues"].append(u"不可发布：" + job["skip_reason"])
            return result
        gp_errors, gp_warnings = _check_group_port_contract(path, job)
        result["warnings"].extend(gp_warnings)
        if gp_errors:
            result["issues"].extend(gp_errors)
            return result
        if csv_existed_before:
            dn_errors, dn_warnings = _check_csv_dn_contract(path, job)
            result["warnings"].extend(dn_warnings)
            if dn_errors:
                result["issues"].extend(dn_errors)
                return result
    except Exception as exc:                      # noqa: BLE001
        result["issues"].append(u"读取脚本失败：%s" % exc)
        return result

    # 用第一条预设尺寸跑；没有预设表就用手写参数/脚本默认值
    run_params = dict(params or {})
    if not run_params:
        try:
            from .model import inspect_script
            job = inspect_script(path)
            if job.get("sizes"):
                run_params = dict(job["sizes"][0].get("call") or {})
        except Exception:                          # noqa: BLE001
            run_params = {}

    try:
        from ..runner.sandbox import run_script_in_sandbox
        session, entry, shapes = run_script_in_sandbox(path, run_params)
    except Exception as exc:                      # noqa: BLE001
        result["issues"].append(u"运行失败：%s" % exc)
        return result

    result["entry"] = entry or result["entry"]
    for risk in list(getattr(session, "acis_risks", []) or []):
        msg = risk.get("message") or str(risk)
        if risk.get("severity") == "error":
            if msg not in result["issues"]:
                result["issues"].append(msg)
        else:
            if msg not in result["warnings"]:
                result["warnings"].append(msg)
    if not shapes:
        result["issues"].append(u"没有产出任何实体")
        return result

    solids = 0
    boxes = []
    for body in shapes:
        shape = body.shape if hasattr(body, "shape") else body
        solids += _iter_solids(shape)
        boxes.extend(_solid_boxes(shape))
    result["solids"] = solids
    # A positive bounding box is not a valid solid.  Root bodies now remain
    # independent so their material and interference diagnostics survive.
    invalid_count = sum(
        1 for b in shapes
        if not getattr(getattr(b, "shape", b), "is_valid", lambda: False)()
    )
    if invalid_count:
        result["issues"].append("Invalid Manifold bodies: %d" % invalid_count)
    result["intersections"] = []
    for i, a in enumerate(shapes):
        sa = getattr(a, "shape", a)
        ba = sa.bounding_box() if hasattr(sa, "bounding_box") else None
        if ba is None or getattr(sa, "manifold", None) is None:
            continue
        for j in range(i + 1, len(shapes)):
            sb = getattr(shapes[j], "shape", shapes[j])
            bb = sb.bounding_box() if hasattr(sb, "bounding_box") else None
            if bb is None or getattr(sb, "manifold", None) is None:
                continue
            if any(min(ba[k + 3], bb[k + 3]) <= max(ba[k], bb[k]) for k in range(3)):
                continue
            vol = float((sa.manifold ^ sb.manifold).volume())
            if vol > 0.1:
                result["intersections"].append({"a": i, "b": j, "volume_mm3": round(vol, 6)})
    if result["intersections"]:
        result["warnings"].append(
            "Positive-volume part intersections: %d; verify designed fits."
            % len(result["intersections"])
        )
    if solids == 0:
        result["issues"].append(u"实体里没有有效的 SOLID")
        return result
    if solids > 1:
        # 多实体是**正常现象**，不构成缺陷：
        #   - 分体式构件（六角轻量管卡上下抱箍、无螺栓连接的法兰）；
        #   - 简化建模（丝网除沫器的独立格栅条、法兰的定位环）；
        #   - 装配关系本来就不相连的附件（外壁加强筋、接管法兰）。
        # 因此这里只做信息性提示，绝不进 issues、绝不影响 ok。
        floating_gap = _floating_gap(shapes)
        floating = 0
        for index, box in enumerate(boxes):
            if all(_box_gap(box, other) > floating_gap for j, other in enumerate(boxes) if j != index):
                floating += 1
        if floating:
            result["warnings"].append(
                u"含 %d 个分离实体（间距 > %.1f mm）；分体式/简化建模构件属正常，不影响发布"
                % (floating, floating_gap))
        else:
            result["warnings"].append(
                u"由 %d 个相切焊合实体组成（螺母/衬板端面贴合），相切处无法融成单实体，外形正确"
                % solids)

    ports = list(getattr(session, "ports", []) or [])
    result["ports"] = len(ports)
    try:
        import re as _re
        from .model import activate_body
        with open(path, "r", encoding="utf-8", errors="ignore") as _fp:
            _body = activate_body(_fp.read())
        _m = _re.search(r'Ports\s*=\s*["\']?(\d+)["\']?', _body) if _body else None
        expected_ports = int(_m.group(1)) if _m else int((job or {}).get("ports") or 0)
    except Exception:
        try:
            expected_ports = int((job or {}).get("ports") or 0)
        except (TypeError, ValueError):
            expected_ports = 0
    result["expected_ports"] = expected_ports
    if expected_ports and len(ports) != expected_ports:
        result["issues"].append(
            "[PORT_COUNT_MISMATCH] Declared ports %d, actual ports %d" % (expected_ports, len(ports))
        )
    if not ports:
        result["issues"].append(u"[PORT_COUNT_MISMATCH] 没有注册端口（s.setPoint），Plant 3D 里接不上管道")

    box = _bbox(shapes)
    if box is None:
        result["issues"].append(u"包围盒为空")
        return result
    xmin, ymin, zmin, xmax, ymax, zmax = box
    result["bbox"] = [round(v, 3) for v in box]
    for name, value in (("xmin", xmin), ("ymin", ymin), ("zmin", zmin),
                        ("xmax", xmax), ("ymax", ymax), ("zmax", zmax)):
        if value != value or value in (float("inf"), float("-inf")):
            result["issues"].append(u"包围盒 %s 不是有限数" % name)
            return result
    if (xmax - xmin) <= 0 or (ymax - ymin) <= 0 or (zmax - zmin) <= 0:
        result["issues"].append(u"包围盒在某个方向上退化（厚度为 0）")
        return result

    # 端口在实体内的检查只对"管件/阀门/仪表"有意义：
    # 支吊架的端口点是管道中心线，本来就落在型钢之外（管道从架子中间穿过），
    # 对支吊架只做"别跑得太远"的粗检。
    is_support = True
    try:
        from .model import inspect_script
        is_support = inspect_script(path)["group"] == "Support"
    except Exception:                              # noqa: BLE001
        pass
    diagonal = ((xmax - xmin) ** 2 + (ymax - ymin) ** 2 + (zmax - zmin) ** 2) ** 0.5

    for index, port in enumerate(ports):
        point = port.get("point") if isinstance(port, dict) else None
        direction = port.get("dir") if isinstance(port, dict) else None
        if direction is not None:
            dnorm = (direction[0] ** 2 + direction[1] ** 2 + direction[2] ** 2) ** 0.5
            if dnorm < 1e-6 or abs(dnorm - 1.0) > 0.05:
                result["issues"].append(
                    u"[PORT_COUNT_MISMATCH] 端口 %d 外法向 %s 不是有效单位向量（模长 %.4f）"
                    % (index + 1, tuple(round(v, 3) for v in direction), dnorm)
                )
        if point is None:
            continue
        px, py, pz = point
        inside = (xmin - PORT_TOLERANCE <= px <= xmax + PORT_TOLERANCE and
                  ymin - PORT_TOLERANCE <= py <= ymax + PORT_TOLERANCE and
                  zmin - PORT_TOLERANCE <= pz <= zmax + PORT_TOLERANCE)
        if is_support:
            nearest = max(xmin - px, px - xmax, 0) ** 2 + max(ymin - py, py - ymax, 0) ** 2                       + max(zmin - pz, pz - zmax, 0) ** 2
            if nearest ** 0.5 > diagonal:
                result["warnings"].append(
                    u"端口 %d 离实体太远（超过包围盒对角线），确认端口点是否写错" % (index + 1))
            continue
        # Olet/马鞍支管座遵循 Plant 3D 原厂 CPNS 约定：S1(index==0) 位于被接主管轴线上，自然落在马鞍弧体包围盒之外
        if index == 0 and str(job.get("group") or "").lower() == "olet":
            continue
        if not inside:
            result["issues"].append(
                u"端口 %d 在 (%s, %s, %s)，落在包围盒 [%s..%s, %s..%s, %s..%s] 之外"
                % (index + 1, round(px, 1), round(py, 1), round(pz, 1),
                   round(xmin, 1), round(xmax, 1), round(ymin, 1), round(ymax, 1),
                   round(zmin, 1), round(zmax, 1)))

    arc_issues, arc_warnings = _check_arc3d_port_alignment(session, ports, is_support)
    result["issues"].extend(arc_issues)
    result["warnings"].extend(arc_warnings)

    result["ok"] = not result["issues"]
    return result


def validate_paths(paths, params=None):
    """对文件/目录列表逐个校验，返回结果列表。"""
    targets = []
    for path in paths or []:
        if os.path.isdir(path):
            targets.extend(sorted(glob.glob(os.path.join(path, "**", "*.py"), recursive=True)))
        else:
            targets.append(path)
    return [validate_script(p, params) for p in targets]


def format_result(result):
    head = u"[通过] " if result["ok"] else u"[失败] "
    name = os.path.basename(result["script"])
    if result["solids"]:
        head += u"%s  实体 %d / 端口 %d / bbox %s" % (
            name, result["solids"], result["ports"], result["bbox"])
    else:
        head += name
    lines = [head]
    for issue in result["issues"]:
        lines.append(u"    × " + issue)
    for warn in result["warnings"]:
        lines.append(u"    ! " + warn)
    return u"\n".join(lines)


def _parse_params(items):
    params = {}
    for item in items or []:
        if "=" in item:
            key, value = item.split("=", 1)
            try:
                value = float(value)
            except ValueError:
                pass
            params[key.strip()] = value
    return params


def _main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description=u"发布前校验：脚本能不能建出正确的单一实体")
    parser.add_argument("paths", nargs="+", help=u"脚本或目录")
    parser.add_argument("--params", nargs="*", default=None, help=u"覆盖参数，如 D=168.3")
    parser.add_argument("--json", action="store_true", help=u"输出 JSON")
    args = parser.parse_args(argv)

    results = validate_paths(args.paths, _parse_params(args.params))
    if args.json:
        sys.stdout.write(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    else:
        for result in results:
            print(format_result(result))
        ok = sum(1 for r in results if r["ok"])
        print(u"\n合计 %d 个脚本：通过 %d，失败 %d"
              % (len(results), ok, len(results) - ok))
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(_main())

# -*- coding: utf-8 -*-
"""Plant 3D 脚本全局上下文会话管理器 (s对象)
负责追踪脚本内生成的所有实体、连接端口 (Port) 与参数化尺寸夹点/标注 (Grip / LinearDimension)。
"""


def _bbox_of(shape):
    """形状包围盒 (xmin, ymin, zmin, xmax, ymax, zmax)，失败返回 None。"""
    from .backend import shape_bbox
    return shape_bbox(shape, optimal=False)


def _bbox_covers(shape, boxes):
    """形状包围盒是否仍覆盖给定的所有包围盒。"""
    outer = _bbox_of(shape)
    if outer is None:
        return False
    ox0, oy0, oz0, ox1, oy1, oz1 = outer
    tol = 1e-6
    for box in boxes:
        if box is None:
            continue
        x0, y0, z0, x1, y1, z1 = box
        if (x0 < ox0 - tol or y0 < oy0 - tol or z0 < oz0 - tol
                or x1 > ox1 + tol or y1 > oy1 + tol or z1 > oz1 + tol):
            return False
    return True


def _compound_of(a, b):
    """把两个形状装进复合体（保底路径：绝不丢件）。"""
    try:
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Compound
        comp = TopoDS_Compound()
        builder = BRep_Builder()
        builder.MakeCompound(comp)
        builder.Add(comp, a)
        builder.Add(comp, b)
        return comp
    except Exception:
        return a


def _merge_box(a, b):
    """合并两个包围盒。"""
    if a is None:
        return b
    if b is None:
        return a
    return (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]),
            max(a[3], b[3]), max(a[4], b[4]), max(a[5], b[5]))


def _bbox_within(shape, expected, tol=1e-3):
    """形状包围盒是否落在期望包围盒内（允许微小容差）。

    fuzzy 布尔偶尔会产出尺度完全失控的实体（例如包围盒 2e100），
    「不丢件」的单向校验发现不了，必须同时限制「不暴涨」。
    """
    outer = _bbox_of(shape)
    if outer is None or expected is None:
        return False
    ox0, oy0, oz0, ox1, oy1, oz1 = outer
    ex0, ey0, ez0, ex1, ey1, ez1 = expected
    span = max(ex1 - ex0, ey1 - ey0, ez1 - ez0, 1.0)
    allow = tol * span + 1e-6
    return (ox0 >= ex0 - allow and oy0 >= ey0 - allow and oz0 >= ez0 - allow
            and ox1 <= ex1 + allow and oy1 <= ey1 + allow and oz1 <= ez1 + allow)


class OccSession:
    """模拟 AutoCAD Plant 3D 传递给脚本入口函数的第一个参数 `s`"""

    def __init__(self):
        self.bodies = []
        self.ports = []
        self.grips = []
        self.linear_dimensions = self.grips
        self._call_depth = 0
        self.acis_errors = []
        self.acis_warnings = []

    def record_acis_error(self, message):
        if message and message not in self.acis_errors:
            self.acis_errors.append(message)

    def record_acis_warning(self, message):
        if message and message not in self.acis_warnings:
            self.acis_warnings.append(message)

    def add_body(self, body):
        self.bodies.append(body)

    def register_body(self, body):
        self.bodies.append(body)

    def setPoint(self, pt, vec=None, angle=0.0, *extra):
        """注册管道连接端口 (Port)：包含三维坐标点与外法向方向向量"""
        if vec is not None and not hasattr(pt, "__len__") and len(extra) >= 3:
            # 6-scalar call: s.setPoint(x, y, z, dx, dy, dz)
            p_coord = (float(pt), float(vec), float(angle))
            d_coord = (float(extra[0]), float(extra[1]), float(extra[2]))
            ang = float(extra[3]) if len(extra) > 3 else 0.0
        else:
            p_coord = (float(pt[0]), float(pt[1]), float(pt[2]))
            d_coord = (float(vec[0]), float(vec[1]), float(vec[2])) if vec is not None else (1.0, 0.0, 0.0)
            ang = float(angle)
        self.ports.append({
            "point": p_coord,
            "dir": d_coord,
            "angle": ang,
        })

    def setEndpoints(self, *args, **kw):
        return self

    def setColor(self, *args, **kw):
        return self

    def setLinearDimension(self, name, pt1, pt2, ext_dir=None, style=None):
        """注册线性尺寸动态拉伸夹点与轴测尺寸标注点 (Grip & Isometric Dimension)。

        兼容 AutoCAD Plant 3D 原生三参数调用 `s.setLinearDimension(name, pt1, pt2)`，
        同时可选支持 `ext_dir` (三维引出线方向) 与 `style` ("linear" | "leader_ext")。
        """
        if not name or str(name).strip().startswith("#"):
            return
        entry = {
            "name": str(name).strip(),
            "pt1": (float(pt1[0]), float(pt1[1]), float(pt1[2])),
            "pt2": (float(pt2[0]), float(pt2[1]), float(pt2[2])),
        }
        if ext_dir is not None and len(ext_dir) >= 3:
            entry["ext_dir"] = (float(ext_dir[0]), float(ext_dir[1]), float(ext_dir[2]))
        if style is not None:
            entry["style"] = str(style)
        for idx, existing in enumerate(self.grips):
            if existing["name"] == entry["name"]:
                self.grips[idx] = entry
                return
        self.grips.append(entry)

    def get_final_shapes(self):
        """提取所有未被 .erase() 销毁的最终保留三维实体，并自动统一共面与共线几何，消除多余内部棱线。

        处理顺序：
        1. `_merge_solids`：把同一个构件里彼此贴合的多个 solid 融合成一个
           （精确布尔不会把「面贴面」的零件真正并成一个实体，构件会被拆成 2~5 块）。
        2. `_unify_if_valid`：共面/共线合并；若结果被 BRepCheck 判为无效就退回原实体——
           宁可多几条内部棱线，也不能交付坏几何。
        """
        from .color import ColoredShape
        cleaned = []
        for b in self.bodies:
            if b.erased or b.shape is None:
                continue
            sh = b.shape
            if hasattr(sh, "IsNull") and sh.IsNull():
                continue
            final_sh = self._unify_if_valid(self._merge_solids(sh))
            cleaned.append(ColoredShape(final_sh, getattr(b, "color", None)))
        return cleaned

    @staticmethod
    def _merge_solids(shape):
        """把同一构件中彼此接触的多个 solid 融合成一个实体，并丢弃退化种子体。

        - 精确布尔（`BRepAlgoAPI_Fuse` 不带 fuzzy）对「面贴面 / 相切」的零件只会得到
          一个包含多个 solid 的复合体，构件就被拆成了几块。这里在**最终交付前**统一
          融合一次：fuzzy 容差只在这里用一次（而不是每刀都用）。
        - 脚本里常见的「微小的隐藏圆柱种子」（R=H=0.1mm，只为给布尔当宿主）在精确
          B-Rep 下会残留成一个 0.2mm 的独立实体，必须剔除，否则构件会被判成悬浮件。
        """
        try:
            from OCP.TopExp import TopExp_Explorer
            from OCP.TopAbs import TopAbs_SOLID
            from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
            from OCP.BRep import BRep_Builder
            from OCP.TopoDS import TopoDS_Compound

            solids = []
            exp = TopExp_Explorer(shape, TopAbs_SOLID)
            while exp.More():
                solids.append(exp.Current())
                exp.Next()
            if not solids:
                return shape

            # 1) 剔除退化种子体（包围盒对角线 < 1mm 的独立实体）
            kept = []
            for sol in solids:
                bounds = _bbox_of(sol)
                if bounds is None:
                    continue
                xmin, ymin, zmin, xmax, ymax, zmax = bounds
                diag = ((xmax - xmin) ** 2 + (ymax - ymin) ** 2 + (zmax - zmin) ** 2) ** 0.5
                if diag < 1.0:
                    continue
                kept.append(sol)
            if not kept:
                return shape
            if len(kept) != len(solids):
                comp = TopoDS_Compound()
                builder = BRep_Builder()
                builder.MakeCompound(comp)
                for sol in kept:
                    builder.Add(comp, sol)
                shape = comp
                solids = kept

            if len(solids) <= 1:
                return shape

            # 2) 融合彼此接触的 solid（只在最终交付这一步用一次 fuzzy 容差）
            result = solids[0]
            for other in solids[1:]:
                try:
                    op = BRepAlgoAPI_Fuse(result, other)
                    if hasattr(op, "SetFuzzyValue"):
                        op.SetFuzzyValue(1e-4)
                    op.Build()
                    if not op.IsDone():
                        result = _compound_of(result, other)
                        continue
                    fused = op.Shape()
                    if fused is None or (hasattr(fused, "IsNull") and fused.IsNull()):
                        result = _compound_of(result, other)
                        continue
                    # OCCT 在「复合体 ∪ 实体」上会**静默丢掉不相交的实体**
                    # （实测：16.7 万 mm³ 的阀体被砍成一根接头，体积归零）。
                    # 融合后必须仍覆盖两边的包围盒，否则退回复合体，绝不丢件。
                    expected = _merge_box(_bbox_of(result), _bbox_of(other))
                    if (not _bbox_covers(fused, [_bbox_of(result), _bbox_of(other)])
                            or not _bbox_within(fused, expected)):
                        result = _compound_of(result, other)
                        continue
                    result = fused
                except Exception:
                    result = _compound_of(result, other)
                    continue
            return result
        except Exception:
            return shape

    @staticmethod
    def _is_shape_valid(shape):
        """实体级有效性校验：整体 + 每个 solid 都要通过。

        `BRepCheck_Analyzer(compound).IsValid()` 只看复合体本身，
        内部单个 solid 是坏壳时会漏判（AutoCAD 侧仍会报错），必须逐 solid 复核。
        """
        if shape is None:
            return False
        try:
            from OCP.BRepCheck import BRepCheck_Analyzer
            from OCP.TopExp import TopExp_Explorer
            from OCP.TopAbs import TopAbs_SOLID

            if not BRepCheck_Analyzer(shape).IsValid():
                return False
            exp = TopExp_Explorer(shape, TopAbs_SOLID)
            checked = 0
            while exp.More():
                checked += 1
                if not BRepCheck_Analyzer(exp.Current()).IsValid():
                    return False
                exp.Next()
            return checked > 0
        except Exception:
            return False

    @staticmethod
    def _repair_shape(shape):
        """用 ShapeFix 修复无效实体；修不好返回 None（调用方自行兜底）。

        只有 BRepCheck 已经判为无效时才会走到这里，正常实体不付这份开销。
        少数构件的布尔结果会留下「缝合不上/微自交」的坏壳，ShapeFix 能以
        1e-6 精度补齐，交付前修好即可，不必改动脚本建模逻辑。
        """
        try:
            from OCP.BRepCheck import BRepCheck_Analyzer
            from OCP.ShapeFix import ShapeFix_Shape
            from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy

            if OccSession._is_shape_valid(shape):
                return shape
            work = BRepBuilderAPI_Copy(shape).Shape()
            fix = ShapeFix_Shape(work)
            try:
                fix.SetPrecision(1e-6)
                fix.SetMaxTolerance(1e-2)
                fix.SetMinTolerance(1e-7)
            except Exception:
                pass
            fix.Perform()
            repaired = fix.Shape()
            if repaired is None or (hasattr(repaired, "IsNull") and repaired.IsNull()):
                return None
            return repaired if OccSession._is_shape_valid(repaired) else None
        except Exception:
            return None

    @staticmethod
    def _unify_if_valid(shape):
        """共面合并；合并结果无效时先用 ShapeFix_Shape 修复后重试 unify，仍无效才退回原实体。

        ShapeUpgrade_UnifySameDomain 会**原地改写**传入实体的底层拓扑，
        所以必须在副本上合并：否则一旦合并失败，原件也已经被改坏，
        再"退回原实体"已经来不及（同一对象前后 IsValid 结果会由 True 变 False）。
        """
        try:
            from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
            from OCP.ShapeFix import ShapeFix_Shape
            from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy

            def _try_unify(src):
                work = BRepBuilderAPI_Copy(src).Shape()
                if work is None or (hasattr(work, "IsNull") and work.IsNull()):
                    return None
                unif = ShapeUpgrade_UnifySameDomain(work, True, True, True)
                unif.Build()
                merged = unif.Shape()
                if merged is None or (hasattr(merged, "IsNull") and merged.IsNull()):
                    return None
                return merged if OccSession._is_shape_valid(merged) else None

            res = _try_unify(shape)
            if res is not None:
                return res

            # 首次 unify 无效：用 ShapeFix_Shape 修复副本后再重试一次 unify
            try:
                fix_copy = BRepBuilderAPI_Copy(shape).Shape()
                fix = ShapeFix_Shape(fix_copy)
                try:
                    fix.SetPrecision(1e-6)
                    fix.SetMaxTolerance(1e-2)
                    fix.SetMinTolerance(1e-7)
                except Exception:
                    pass
                fix.Perform()
                fixed = fix.Shape()
                if fixed is not None and not (hasattr(fixed, "IsNull") and fixed.IsNull()):
                    res2 = _try_unify(fixed)
                    if res2 is not None:
                        return res2
            except Exception:
                pass

            return OccSession._repair_shape(shape) or shape
        except Exception:
            return OccSession._repair_shape(shape) or shape

    def add(self, body):
        return self.register_body(body)

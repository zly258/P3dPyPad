# -*- coding: utf-8 -*-
"""自包含几何预览：真实实体建模 + 白底灰面黑边等轴测出图。

优先级：`plant3d_manifold`（Manifold-3D，本仓库内核）→ 脱离仓库时可选 `pythonocc-core (OCC)` / `cadquery-ocp (OCP)` 兜底。
没有 `plant3d_manifold` 时，本脚本用内置迷你 Plant 3D 会话执行目标脚本的常用原语
（BOX / CYLINDER / CONE / TORUS / HALFSPHERE / ARC3D / ARC3D2 / PYRAMID），
仍然走真实实体布尔与网格，不会降级为手绘示意图。

用法：
    python standalone_manifold_preview.py <脚本.py> --out-dir out/
    python standalone_manifold_preview.py <脚本.py> --size 640 --no-csv --json
"""

import argparse
import csv
import inspect
import json
import math
import os
import sys


def _bootstrap_paths(script_path=None):
    """把当前目录、脚本所在目录及其祖先加入 sys.path，便于找到 plant3d_manifold。"""
    candidates = [os.getcwd()]
    if script_path:
        candidates.append(os.path.dirname(os.path.abspath(script_path)))
    current = os.path.abspath(os.path.dirname(__file__))
    for _ in range(6):
        candidates.append(current)
        current = os.path.dirname(current)
    for path in candidates:
        if path and path not in sys.path:
            sys.path.insert(0, path)


def _detect_backend():
    try:
        import plant3d_manifold  # noqa: F401
        return "plant3d_manifold"
    except Exception:
        pass
    try:
        import OCC.Core.BRepPrimAPI  # noqa: F401
        return "OCC"
    except Exception:
        pass
    try:
        import OCP.BRepPrimAPI  # noqa: F401
        return "OCP"
    except Exception:
        return None


def _occ_import(name, *symbols):
    """按 OCC.Core / OCP 两种命名导入模块或符号。"""
    candidates = ("OCC.Core.%s" % name, "OCC.%s" % name, "OCP.%s" % name)
    last_error = None
    for mod_name in candidates:
        try:
            module = __import__(mod_name, fromlist=list(symbols) or ["*"])
        except Exception as exc:
            last_error = exc
            continue
        if not symbols:
            return module
        try:
            return tuple(getattr(module, sym) for sym in symbols)
        except AttributeError as exc:
            last_error = exc
    raise ImportError("无法导入 %s（尝试 %s）: %s" % (name, candidates, last_error))


class _Body(object):
    def __init__(self, session, shape, params=None):
        self.session = session
        self.shape = shape
        self.params = params or {}
        self._erased = False

    def _transform(self, trsf):
        transform = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_Transform")[0]
        self.shape = transform(self.shape, trsf, True).Shape()
        return self

    def _rotate(self, axis, angle):
        trsf_class, ax1_class, pnt_class, dir_class = _occ_import(
            "gp", "gp_Trsf", "gp_Ax1", "gp_Pnt", "gp_Dir")
        trsf = trsf_class()
        trsf.SetRotation(ax1_class(pnt_class(0.0, 0.0, 0.0), dir_class(*axis)), math.radians(angle))
        return self._transform(trsf)

    def rotateX(self, angle):
        return self._rotate((1.0, 0.0, 0.0), angle)

    def rotateY(self, angle):
        return self._rotate((0.0, 1.0, 0.0), angle)

    def rotateZ(self, angle):
        return self._rotate((0.0, 0.0, 1.0), angle)

    def translate(self, vec):
        trsf_class, vec_class = _occ_import("gp", "gp_Trsf", "gp_Vec")
        trsf = trsf_class()
        trsf.SetTranslation(vec_class(float(vec[0]), float(vec[1]), float(vec[2])))
        return self._transform(trsf)

    def scale(self, factor):
        trsf_class, pnt_class = _occ_import("gp", "gp_Trsf", "gp_Pnt")
        trsf = trsf_class()
        trsf.SetScale(pnt_class(0.0, 0.0, 0.0), float(factor))
        return self._transform(trsf)

    def clone(self):
        copy_class = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_Copy")[0]
        return _Body(self.session, copy_class(self.shape).Shape(), dict(self.params))

    def _boolean(self, other, op_name):
        fuse, cut, common = _occ_import(
            "BRepAlgoAPI", "BRepAlgoAPI_Fuse", "BRepAlgoAPI_Cut", "BRepAlgoAPI_Common")
        op = {"fuse": fuse, "cut": cut, "common": common}[op_name](self.shape, other.shape)
        if hasattr(op, "Build"):
            op.Build()
        if not hasattr(op, "IsDone") or op.IsDone():
            self.shape = op.Shape()
        return self

    def uniteWith(self, other):
        return self._boolean(other, "fuse")

    def subtractFrom(self, other):
        return self._boolean(other, "cut")

    def intersectWith(self, other):
        return self._boolean(other, "common")

    def erase(self):
        self._erased = True

    def parameters(self):
        return dict(self.params)


class _MiniSession(object):
    """只实现离线出图需要的 Plant 3D 常用原语与端口/握点接口。"""

    def __init__(self):
        self.solids = []
        self.ports = []
        self.grips = []

    def addPoint(self, *args, **kwargs):
        if args:
            self.ports.append((args[0], args[1] if len(args) > 1 else None))

    def setPoint(self, point, normal=None):
        self.ports.append((point, normal))

    def setLinearDimension(self, name, p1, p2):
        self.grips.append({"name": name, "pt1": p1, "pt2": p2})

    def _keep(self, body):
        self.solids.append(body)
        return body

    def BOX(self, s=None, L=100.0, W=100.0, H=100.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_box = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeBox")[0]
        L = max(1e-3, float(L or 1e-3))
        W = max(1e-3, float(W or 1e-3))
        H = max(1e-3, float(H or 1e-3))
        p1 = pnt_class(-H / 2.0, -L / 2.0, -W / 2.0)
        p2 = pnt_class(H / 2.0, L / 2.0, W / 2.0)
        return self._keep(_Body(self, make_box(p1, p2).Shape(), {"L": L, "W": W, "H": H}))

    def CYLINDER(self, s=None, R=0.0, H=0.0, O=0.0, R1=0.0, R2=0.0, **kw):
        ax2, pnt, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        make_cyl, make_cone = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCylinder", "BRepPrimAPI_MakeCone")
        R = max(1e-3, float(R or R1 or 1e-3))
        H = max(1e-3, float(H or 1e-3))
        O = float(O or 0.0)
        axis = ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0))
        if R1 > 0.0 and R2 > 0.0 and abs(R1 - R2) > 1e-4:
            shape = make_cone(axis, float(R1), float(R2), H).Shape()
        else:
            shape = make_cyl(axis, R, H).Shape()
        if 1e-4 < O < R - 1e-4:
            inner_axis = ax2(pnt(0.0, 0.0, -0.5), direction(0.0, 0.0, 1.0))
            shape = self._cut(shape, make_cyl(inner_axis, O, H + 1.0).Shape())
        return self._keep(_Body(self, shape, {"R": R, "H": H, "O": O}))

    def CONE(self, s=None, R1=50.0, R2=25.0, H=100.0, E=0.0, **kw):
        ax2, pnt, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        make_cone, make_cyl = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCone", "BRepPrimAPI_MakeCylinder")
        R1 = max(1e-4, float(R1 or 1e-4))
        R2 = max(0.0, float(R2 or 0.0))
        H = max(1e-3, float(H or 1e-3))
        axis = ax2(pnt(0.0, 0.0, 0.0), direction(0.0, 0.0, 1.0))
        shape = make_cyl(axis, R1, H).Shape() if abs(R1 - R2) < 1e-4 else make_cone(axis, R1, R2, H).Shape()
        return self._keep(_Body(self, shape, {"R1": R1, "R2": R2, "H": H}))

    def TORUS(self, s=None, R1=100.0, R2=15.0, **kw):
        ax2, pnt, direction = _occ_import("gp", "gp_Ax2", "gp_Pnt", "gp_Dir")
        make_torus = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeTorus")[0]
        R1 = max(1e-3, float(R1 or 1e-3))
        R2 = max(1e-3, float(R2 or 1e-3))
        if R1 <= R2:
            R1 = R2 + 1e-3
        shape = make_torus(ax2(pnt(0, 0, 0), direction(0, 0, 1)), R1, R2).Shape()
        return self._keep(_Body(self, shape, {"R1": R1, "R2": R2}))

    def HALFSPHERE(self, s=None, R=50.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_sphere = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeSphere")[0]
        R = max(1e-3, float(R or 1e-3))
        shape = make_sphere(pnt_class(0, 0, 0), R, 0.0, math.pi / 2.0).Shape()
        return self._keep(_Body(self, shape, {"R": R}))

    def SPHERE(self, s=None, R=50.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_sphere = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeSphere")[0]
        R = max(1e-3, float(R or 1e-3))
        return self._keep(_Body(self, make_sphere(pnt_class(0, 0, 0), R).Shape(), {"R": R}))

    def ARC3D(self, s=None, D=25.0, R=100.0, A=90.0, **kw):
        return self._elbow(float(D), float(R), float(A))

    def ARC3D2(self, s=None, D=25.0, D2=0.0, R=100.0, A=90.0, **kw):
        return self._elbow(float(D), float(R), float(A))

    def PYRAMID(self, s=None, L=100.0, W=100.0, H=100.0, HT=0.0, **kw):
        pnt_class = _occ_import("gp", "gp_Pnt")[0]
        make_box = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeBox")[0]
        L, W, H = max(1e-3, float(L)), max(1e-3, float(W)), max(1e-3, float(H))
        shape = make_box(pnt_class(-L / 2, -W / 2, 0.0), pnt_class(L / 2, W / 2, H)).Shape()
        return self._keep(_Body(self, shape, {"L": L, "W": W, "H": H}))

    def _cut(self, outer, inner):
        cut_class = _occ_import("BRepAlgoAPI", "BRepAlgoAPI_Cut")[0]
        op = cut_class(outer, inner)
        op.Build()
        return op.Shape() if (not hasattr(op, "IsDone") or op.IsDone()) else outer

    def _elbow(self, radius, bend_radius, angle):
        ax2, pnt, direction, ax1, trsf_class = _occ_import(
            "gp", "gp_Ax2", "gp_Pnt", "gp_Dir", "gp_Ax1", "gp_Trsf")
        make_cyl = _occ_import("BRepPrimAPI", "BRepPrimAPI_MakeCylinder")[0]
        fuse = _occ_import("BRepAlgoAPI", "BRepAlgoAPI_Fuse")[0]
        transform = _occ_import("BRepBuilderAPI", "BRepBuilderAPI_Transform")[0]
        steps = max(2, int(abs(angle) / 6.0))
        seg_len = math.radians(abs(angle)) * bend_radius / steps * 1.6
        shape = None
        for index in range(steps):
            theta = math.radians(abs(angle)) * (index + 0.5) / steps
            axis = ax2(pnt(bend_radius, 0.0, 0.0), direction(0.0, 0.0, 1.0))
            seg = make_cyl(axis, radius, seg_len).Shape()
            trsf = trsf_class()
            trsf.SetRotation(ax1(pnt(0.0, 0.0, 0.0), direction(0.0, 1.0, 0.0)), -theta)
            seg = transform(seg, trsf, True).Shape()
            if shape is None:
                shape = seg
            else:
                op = fuse(shape, seg)
                op.Build()
                if not hasattr(op, "IsDone") or op.IsDone():
                    shape = op.Shape()
        return self._keep(_Body(self, shape, {"D": radius, "R": bend_radius})).rotateX(-90.0)


def _decorator(*_args, **_kwargs):
    def wrap(func):
        func._plant3d_entry = True
        return func
    return wrap


def _exec_script(script_path, session):
    with open(script_path, "r", encoding="utf-8", errors="ignore") as handle:
        source = handle.read()
    globals_dict = {
        "__name__": "__plant3d_standalone__",
        "__file__": script_path,
        "s": session,
        "BOX": session.BOX, "CYLINDER": session.CYLINDER, "CONE": session.CONE,
        "TORUS": session.TORUS, "HALFSPHERE": session.HALFSPHERE, "SPHERE": session.SPHERE,
        "ARC3D": session.ARC3D, "ARC3D2": session.ARC3D2, "PYRAMID": session.PYRAMID,
        "activate": _decorator, "group": _decorator, "param": _decorator, "enum": _decorator,
        "__builtins__": __builtins__,
    }
    exec(compile(source, script_path, "exec"), globals_dict)
    stem = os.path.splitext(os.path.basename(script_path))[0].lower()
    candidates = [obj for obj in globals_dict.values()
                  if inspect.isfunction(obj) and getattr(obj, "_plant3d_entry", False)]
    for func in candidates:
        if func.__name__.lower() == stem:
            return func, globals_dict
    return (candidates[0] if candidates else None), globals_dict


def _validate(shapes):
    analyzer = _occ_import("BRepCheck", "BRepCheck_Analyzer")[0]
    bnd_box = _occ_import("Bnd", "Bnd_Box")[0]
    bnd_lib = _occ_import("BRepBndLib")
    static_lib = getattr(bnd_lib, "brepbndlib", None)
    add_shape = getattr(static_lib, "AddOptimal", None) if static_lib is not None else None
    add_shape = add_shape or getattr(bnd_lib, "brepbndlib_Add", None)
    if add_shape is None:
        add_shape = getattr(bnd_lib, "BRepBndLib")().Add
    boxes = []
    all_valid = True
    for shape in shapes:
        if shape is None or (hasattr(shape, "IsNull") and shape.IsNull()):
            continue
        if not analyzer(shape).IsValid():
            all_valid = False
        box = bnd_box()
        try:
            add_shape(shape, box, False, False)
        except TypeError:
            add_shape(shape, box, False)
        boxes.append(box.Get())
    dangling = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            gap = max(a[0] - b[3], b[0] - a[3], a[1] - b[4], b[1] - a[4], a[2] - b[5], b[2] - a[5])
            if gap > 2.0:
                dangling.append([i, j, round(gap, 3)])
    return {"valid": all_valid, "solid_count": len(boxes), "dangling": dangling,
            "bbox": boxes[0] if boxes else None}


def _triangles(shape):
    mesh_class = _occ_import("BRepMesh", "BRepMesh_IncrementalMesh")[0]
    bnd_tool = _occ_import("BRep", "BRep_Tool")[0]
    explorer_class = _occ_import("TopExp", "TopExp_Explorer")[0]
    face_type, edge_type = _occ_import("TopAbs", "TopAbs_FACE", "TopAbs_EDGE")
    curve_class = _occ_import("BRepAdaptor", "BRepAdaptor_Curve")[0]
    location_class = _occ_import("TopLoc", "TopLoc_Location")[0]
    mesh_class(shape, 0.2, False, 0.35, True)
    tris = []
    edges = []
    explorer = explorer_class(shape, face_type)
    while explorer.More():
        face = explorer.Current()
        try:
            location = location_class()
            triangulation = bnd_tool.Triangulation(face, location)
            if triangulation is not None:
                transform = location.Transformation()
                nodes = []
                for k in range(1, triangulation.NbNodes() + 1):
                    node = triangulation.Node(k)
                    node = node.Transformed(transform) if hasattr(node, "Transformed") else node
                    nodes.append((node.X(), node.Y(), node.Z()))
                for k in range(1, triangulation.NbTriangles() + 1):
                    a, b, c = triangulation.Triangle(k).Get()
                    tris.append((nodes[a - 1], nodes[b - 1], nodes[c - 1]))
        except Exception:
            pass
        explorer.Next()
    explorer = explorer_class(shape, edge_type)
    while explorer.More():
        try:
            curve = curve_class(explorer.Current())
            first, last = curve.FirstParameter(), curve.LastParameter()
            points = []
            for k in range(9):
                point = curve.Value(first + (last - first) * k / 8.0)
                points.append((point.X(), point.Y(), point.Z()))
            edges.append(points)
        except Exception:
            pass
        explorer.Next()
    return tris, edges


def _render_png(shapes, path, size, edge_rgb=(20, 24, 30), face_rgb=(176, 184, 194)):
    from PIL import Image, ImageDraw
    tris, edges = [], []
    for shape in shapes:
        t, e = _triangles(shape)
        tris.extend(t)
        edges.extend(e)
    if not tris:
        raise RuntimeError("没有可渲染的三角网格")

    def project(point):
        x, y, z = point
        return ((x - y) * math.cos(math.radians(30.0)),
                (x + y) * math.sin(math.radians(30.0)) - z)

    projected = [project(point) for tri in tris for point in tri]
    xs = [p[0] for p in projected]
    ys = [p[1] for p in projected]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    span = max(max_x - min_x, max_y - min_y) or 1.0
    scale = size * 0.82 / span
    center_x, center_y = (min_x + max_x) / 2.0, (min_y + max_y) / 2.0

    def to_pixel(point):
        sx, sy = project(point)
        return (size / 2.0 + (sx - center_x) * scale,
                size / 2.0 - (sy - center_y) * scale)

    image = Image.new("RGB", (size, size), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    light = (-0.35, -0.45, 0.82)
    order = []
    for tri in tris:
        p0, p1, p2 = tri
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        norm = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        shade = abs((nx * light[0] + ny * light[1] + nz * light[2]) / norm)
        color = tuple(int(c * (0.55 + 0.45 * shade)) for c in face_rgb)
        depth = sum(point[0] + point[1] + point[2] for point in tri) / 3.0
        order.append((depth, [to_pixel(point) for point in tri], color))
    order.sort(key=lambda item: item[0])
    for _depth, polygon, color in order:
        draw.polygon(polygon, fill=color)
    for points in edges:
        draw.line([to_pixel(point) for point in points], fill=edge_rgb, width=1)
    image.save(path)


def _csv_rows(csv_path):
    with open(csv_path, "r", encoding="utf-8-sig", errors="ignore") as handle:
        return list(csv.DictReader(handle) or [])


def main(argv=None):
    parser = argparse.ArgumentParser(description="自包含 OCC 预览：真实 B-Rep + 等轴测着色带黑边")
    parser.add_argument("script")
    parser.add_argument("--out-dir", default=".")
    parser.add_argument("--size", type=int, default=640)
    parser.add_argument("--no-csv", action="store_true", help="跳过 CSV 全量规格回归")
    parser.add_argument("--json", action="store_true", help="只输出 JSON 报告")
    args = parser.parse_args(argv)

    script = os.path.abspath(args.script)
    _bootstrap_paths(script)
    backend = _detect_backend()
    if backend is None:
        print("错误：未找到 plant3d_manifold / pythonocc-core / cadquery-ocp，无法做真实 B-Rep 建模。",
              file=sys.stderr)
        return 2

    stem = os.path.splitext(os.path.basename(script))[0]
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)

    session = None
    if backend == "plant3d_manifold":
        from plant3d_manifold.runner.sandbox import run_script_in_sandbox
        session, _entry, shapes = run_script_in_sandbox(script)
    else:
        session = _MiniSession()
        entry, _globals = _exec_script(script, session)
        if entry is None:
            print("错误：脚本里没有找到入口函数。", file=sys.stderr)
            return 2
        entry(session)
        shapes = [body.shape for body in session.solids if not body._erased]

    report = {"backend": backend, "script": script, "shapes": len(shapes)}
    report.update(_validate(shapes))

    if not args.no_csv:
        csv_path = os.path.splitext(script)[0] + ".csv"
        if os.path.isfile(csv_path):
            rows = _csv_rows(csv_path)
            failed = []
            for index, row in enumerate(rows, start=2):
                try:
                    kwargs = {}
                    for key, value in row.items():
                        if key in (None, "", "预设名") or value in (None, ""):
                            continue
                        try:
                            kwargs[str(key)] = float(value)
                        except (TypeError, ValueError):
                            kwargs[str(key)] = value
                    if backend == "plant3d_manifold":
                        from plant3d_manifold.runner.sandbox import run_script_in_sandbox
                        _session, _entry_name, row_shapes = run_script_in_sandbox(script, kwargs=kwargs)
                    else:
                        row_session = _MiniSession()
                        entry, _globals = _exec_script(script, row_session)
                        entry(row_session, **kwargs)
                        row_shapes = [body.shape for body in row_session.solids if not body._erased]
                    if not row_shapes:
                        failed.append({"row": index, "error": "没有生成实体"})
                except Exception as exc:
                    failed.append({"row": index, "error": str(exc)})
            report["csv_rows"] = len(rows)
            report["csv_failed"] = failed

    sizes = [640, 200, 64, 32]
    generated = {}
    if backend == "plant3d_manifold":
        from plant3d_manifold.catalog.preview import open_offscreen_display, grab_family_pngs
        display = open_offscreen_display()
        paths = {px: os.path.join(out_dir, "%s_%d.png" % (stem, px)) for px in sizes}
        try:
            grab_family_pngs(display, shapes, paths, session=session)
        finally:
            try:
                display.EraseAll()
            except Exception:
                pass
        generated = paths
    else:
        for px in sizes:
            path = os.path.join(out_dir, "%s_%d.png" % (stem, px))
            _render_png(shapes, path, px)
            generated[px] = path
    report["images"] = generated

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("[standalone-occ] backend=%s shapes=%d valid=%s dangling=%d"
              % (backend, report.get("solid_count", 0), report.get("valid"),
                 len(report.get("dangling", []))))
        for px, path in generated.items():
            print("  %dpx -> %s" % (px, path))
        if report.get("csv_failed"):
            print("  CSV 失败行:", json.dumps(report["csv_failed"][:5], ensure_ascii=False))
    return 0 if report.get("valid") and not report.get("dangling") else 1


if __name__ == "__main__":
    sys.exit(main())

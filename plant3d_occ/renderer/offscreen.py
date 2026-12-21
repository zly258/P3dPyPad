# -*- coding: utf-8 -*-
import os
import tempfile
from PIL import Image, ImageDraw, ImageFont


def _make_steel_color():
    from OCC.Core.Quantity import Quantity_Color, Quantity_TOC_RGB
    from ..core.backend import MODEL_FACE_RGB

    try:
        return Quantity_Color(
            MODEL_FACE_RGB[0], MODEL_FACE_RGB[1], MODEL_FACE_RGB[2],
            Quantity_TOC_RGB,
        )
    except Exception:
        return Quantity_Color(MODEL_FACE_RGB)


def _disable_face_boundaries(display):
    """主色不带边线：关闭面边界线并提升曲面细化精度，禁止出现网格化棱线。"""
    try:
        ctx = getattr(display, "Context", None)
        if ctx is not None and hasattr(ctx, "DefaultDrawer"):
            drawer = ctx.DefaultDrawer()
            if hasattr(drawer, "SetFaceBoundaryDraw"):
                drawer.SetFaceBoundaryDraw(False)
            if hasattr(drawer, "SetDeviationCoefficient"):
                drawer.SetDeviationCoefficient(0.0008)
            if hasattr(drawer, "SetDeviationAngle"):
                drawer.SetDeviationAngle(0.12)
    except Exception:
        pass


def render_occt_viewer(shapes, output_png_path=None, show_gui=True, title="Plant 3D 3D Viewer", render_mode="shaded"):
    """优先使用原生 OCCT OpenGL 离屏视口渲染四视图高清 PNG，无 GL 环境时回退软件光栅器。"""
    valid_shapes = []
    for s in shapes:
        shape = s.shape if hasattr(s, "shape") else s
        if shape is not None and not shape.IsNull():
            valid_shapes.append(shape)

    if not valid_shapes:
        print("[Render] 警告: 未找到任何有效 3D 实体！")
        return False

    display = None
    is_native = False
    try:
        from OCC.Display.OCCViewer import Viewer3d as NativeViewer3d
        from OCC.Core.Graphic3d import (
            Graphic3d_CLight, Graphic3d_TypeOfLightSource_Directional, Graphic3d_NOM_PLASTIC,
        )
        from OCC.Core.gp import gp_Dir

        display = NativeViewer3d()
        display.Create()
        display.SetSize(1280, 960)
        display.SetModeShaded()
        display.set_bg_gradient_color([255, 255, 255], [255, 255, 255])
        try:
            rp = display.View.ChangeRenderingParams()
            rp.NbMsaaSamples = 8
            rp.IsAntialiasingEnabled = True
        except Exception:
            pass
        viewer = display.Viewer
        viewer.SetDefaultLights()
        light = Graphic3d_CLight(Graphic3d_TypeOfLightSource_Directional)
        light.SetDirection(gp_Dir(-1.0, -1.0, -1.6))
        light.SetIntensity(1.0)
        viewer.AddLight(light)
        viewer.SetLightOn()
        steel_color = _make_steel_color()
        # 必须在 DisplayShape 之前设置 Drawer，否则 AIS 已按默认精度网格化，后续偏差系数不生效。
        _disable_face_boundaries(display)
        for shape in valid_shapes:
            display.DisplayShape(shape, material=Graphic3d_NOM_PLASTIC, color=steel_color, transparency=0.0, update=False)
        is_native = True
    except Exception:
        display = None

    if display is None:
        from ..core.backend import Viewer3d, wait_for_rasterizer

        try:
            wait_for_rasterizer(5.0)
        except Exception:
            pass

        display = Viewer3d()
        display.Create()
        display.SetSize(1200, 900)
        display.SetModeShaded()
        display.set_bg_gradient_color([255, 255, 255], [255, 255, 255])

        steel_gray = (0.55, 0.58, 0.62)
        for shape in valid_shapes:
            display.DisplayShape(shape, color=steel_gray, transparency=0.0)

    display.View_Iso()
    display.FitAll()

    if output_png_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_png_path)), exist_ok=True)
        export_multiview_composite(display, output_png_path, title, render_mode)
        backend_tag = "OCCT OpenGL" if is_native else "软件光栅"
        print(f"[Render] 标准四视图合成检验大图已生成 ({backend_tag}): {output_png_path}")

    if show_gui:
        print("[Render] 当前为离屏渲染；交互式三维视口请使用桌面工作台。")

    return True


def export_multiview_composite(display, output_path, title, mode="shaded"):
    """抓取四个标准工程视角并拼接为无边线平滑着色四视图大图。"""
    temp_dir = tempfile.gettempdir()
    view_files = []

    views = [
        (display.View_Iso, "1. 东南等轴测视图 (SE Isometric)", "iso"),
        (display.View_Front, "2. 正视图 (Front View - XZ 向)", "front"),
        (display.View_Top, "3. 俯视图 (Top View - XY 向)", "top"),
        (display.View_Right, "4. 右侧视图 (Right View - YZ 向)", "right"),
    ]

    display.SetModeShaded()
    _disable_face_boundaries(display)
    for view_func, label, tag in views:
        view_func()
        display.FitAll()
        tmp_img = os.path.join(temp_dir, f"occt_tmp_{tag}.png")
        display.View.Dump(tmp_img)
        view_files.append((tmp_img, label))

    sub_imgs = [Image.open(f) for f, _ in view_files]
    sw, sh = sub_imgs[0].size
    target_sw = min(sw, 720)
    target_sh = int(sh * (target_sw / float(sw)))
    resized_imgs = [img.resize((target_sw, target_sh), Image.Resampling.LANCZOS) for img in sub_imgs]

    pad = 12
    header_h = 44
    label_h = 24

    total_w = target_sw * 2 + pad * 3
    total_h = header_h + (target_sh + label_h + pad) * 2 + pad

    canvas = Image.new("RGB", (total_w, total_h), color=(245, 247, 250))
    draw = ImageDraw.Draw(canvas)

    title_font = None
    label_font = None
    font_candidates = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for f_candidate in font_candidates:
        if os.path.exists(f_candidate):
            try:
                title_font = ImageFont.truetype(f_candidate, 16)
                label_font = ImageFont.truetype(f_candidate, 12)
                break
            except Exception:
                pass
    if title_font is None:
        title_font = ImageFont.load_default()
        label_font = ImageFont.load_default()

    draw.rectangle([0, 0, total_w, header_h], fill=(38, 50, 56))
    draw.text((pad + 4, 12), title + " [AutoCAD Plant 3D 多视图检验图板]", fill=(255, 255, 255), font=title_font)

    positions = [
        (pad, header_h + pad),
        (pad * 2 + target_sw, header_h + pad),
        (pad, header_h + pad * 2 + target_sh + label_h),
        (pad * 2 + target_sw, header_h + pad * 2 + target_sh + label_h),
    ]

    for idx, (img, (pos_x, pos_y)) in enumerate(zip(resized_imgs, positions)):
        label = view_files[idx][1]
        draw.rectangle([pos_x, pos_y, pos_x + target_sw, pos_y + label_h], fill=(225, 230, 235))
        draw.text((pos_x + 8, pos_y + 4), label, fill=(33, 43, 54), font=label_font)
        canvas.paste(img, (pos_x, pos_y + label_h))
        draw.rectangle([pos_x, pos_y, pos_x + target_sw, pos_y + label_h + target_sh], outline=(180, 190, 200), width=1)

    canvas.save(output_path, quality=95)

    for f, _ in view_files:
        try:
            if os.path.exists(f):
                os.remove(f)
        except Exception:
            pass

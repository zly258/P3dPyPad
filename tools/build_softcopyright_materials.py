# -*- coding: utf-8 -*-
"""生成软件著作权登记鉴别材料（源程序 + 文档）PDF。

用法：
    python tools/build_softcopyright_materials.py
产出目录：
    docs/software-copyright/
        P3dPyPad_V1.0_源程序鉴别材料.pdf
        P3dPyPad_V1.0_文档鉴别材料（用户手册）.pdf

说明：
  * 源程序只取仓库中的自研生产代码（C# 插件、Manifold 桌面端、Web 端），
    排除第三方库、node_modules、构建产物与测试夹具；
  * 源程序按每页不少于 50 行连续排版，总页数超过 60 页时提交前 30 页 + 后 30 页；
  * 页码为提交材料的连续页码（1~60）。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "software-copyright"

SOFT_NAME = "P3dPyPad三维参数化构件设计软件"
SOFT_VERSION = "V1.0"
HEADER_FULL = f"{SOFT_NAME} {SOFT_VERSION}"

# 中文字体
pdfmetrics.registerFont(TTFont("SimSun", "C:/Windows/Fonts/simsun.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("SimHei", "C:/Windows/Fonts/simhei.ttf"))

PAGE_W, PAGE_H = A4  # 595.27 x 841.89


def collect_source_files() -> list[Path]:
    """按 主程序(C#) -> 桌面工作台(Python) -> Web 前端(JS) 顺序收集自研源码。"""
    files: list[Path] = []

    cs_dir = ROOT / "src" / "P3dPyPad"
    files += sorted(
        p for p in cs_dir.rglob("*.cs")
        if not any(part in ("obj", "bin") for part in p.parts)
    )

    py_dir = ROOT / "plant3d_manifold"
    files += sorted(
        p for p in py_dir.rglob("*.py")
        if "__pycache__" not in p.parts and "vendor_libs" not in p.parts
    )

    js_dir = ROOT / "web" / "src"
    files += sorted(
        p for p in js_dir.rglob("*.js")
        if "node_modules" not in p.parts and "tests" not in p.parts
    )
    return files


def char_units(line: str) -> int:
    """以半角字符为 1 个单位估算显示宽度（全角/中文按 2）。"""
    return sum(2 if ord(ch) > 0x2E7F else 1 for ch in line)


def wrap_line(line: str, max_units: int = 120) -> list[str]:
    """按显示宽度折行，保证不超出页宽。"""
    line = line.replace("\t", "    ").rstrip("\r\n")
    if char_units(line) <= max_units:
        return [line]
    out: list[str] = []
    cur = ""
    cur_u = 0
    for ch in line:
        u = 2 if ord(ch) > 0x2E7F else 1
        if cur_u + u > max_units:
            out.append(cur)
            cur = ch
            cur_u = u
        else:
            cur += ch
            cur_u += u
    if cur:
        out.append(cur)
    return out


def read_source_lines(files: list[Path]) -> list[str]:
    lines: list[str] = []
    for f in files:
        try:
            text = f.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            text = f.read_text(encoding="gbk", errors="replace")
        lines.extend(text.splitlines())
        lines.append("")  # 文件之间保留一个空行分隔
    return lines


def paginate_source(lines: list[str]) -> list[list[str]]:
    """分页：每页至少 50 行非空源码行，同时限制显示行数以免溢出页面。"""
    pages: list[list[str]] = []
    cur: list[str] = []
    nonblank = 0
    display = 0
    MAX_DISPLAY = 82

    for raw in lines:
        wrapped = wrap_line(raw)
        add = len(wrapped)
        if cur and (nonblank >= 55 or display + add > MAX_DISPLAY):
            pages.append(cur)
            cur, nonblank, display = [], 0, 0
        cur.extend(wrapped)
        display += add
        if raw.strip():
            nonblank += 1
        if nonblank >= 55 and display >= 55:
            pages.append(cur)
            cur, nonblank, display = [], 0, 0
    if cur:
        pages.append(cur)
    return pages


def paginate_source_backward(lines: list[str]) -> list[list[str]]:
    """从源码末尾向前分页，确保最后一页同样满足不少于 50 行非空源码行。"""
    chunks: list[list[str]] = []
    cur_rev: list[str] = []
    nonblank = 0
    display = 0
    MAX_DISPLAY = 82

    for raw in reversed(lines):
        wrapped = list(reversed(wrap_line(raw)))
        add = len(wrapped)
        if cur_rev and (nonblank >= 55 or display + add > MAX_DISPLAY):
            chunks.append(list(reversed(cur_rev)))
            cur_rev, nonblank, display = [], 0, 0
        cur_rev.extend(wrapped)
        display += add
        if raw.strip():
            nonblank += 1
        if nonblank >= 55 and display >= 55:
            chunks.append(list(reversed(cur_rev)))
            cur_rev, nonblank, display = [], 0, 0
    if cur_rev:
        chunks.append(list(reversed(cur_rev)))
    chunks.reverse()
    return chunks


def draw_header(c: canvas.Canvas, page_no: int, total: int | None = None):
    c.setFont("SimHei", 8.5)
    c.setFillColor(colors.black)
    c.drawString(42, PAGE_H - 34, HEADER_FULL)
    label = f"第 {page_no} 页" if total is None else f"第 {page_no} 页 / 共 {total} 页"
    c.drawRightString(PAGE_W - 42, PAGE_H - 34, label)
    c.setLineWidth(0.6)
    c.line(42, PAGE_H - 41, PAGE_W - 42, PAGE_H - 41)


def build_source_pdf(out_path: Path, front: int = 30, back: int = 30):
    files = collect_source_files()
    all_lines = read_source_lines(files)
    all_pages = paginate_source(all_lines)
    total_pages = len(all_pages)
    if total_pages > front + back:
        # 前 30 页从文件头正向分页；后 30 页从文件尾反向分页，避免最后一页不足 50 行
        tail_pages = paginate_source_backward(all_lines)
        selected = all_pages[:front] + tail_pages[-back:]
        mode = f"总 {total_pages} 页 → 提交前 {front} 页 + 后 {back} 页"
    else:
        selected = all_pages
        mode = f"共 {total_pages} 页，全部提交"

    c = canvas.Canvas(str(out_path), pagesize=A4)
    c.setTitle(f"{HEADER_FULL} 源程序鉴别材料")
    c.setAuthor("P3dPyPad")

    top = PAGE_H - 50
    bottom = 40
    usable = top - bottom
    font_size = 7.6

    for idx, page_lines in enumerate(selected, start=1):
        draw_header(c, idx)
        n = max(len(page_lines), 1)
        leading = min(11.0, usable / n)
        leading = max(leading, 8.6)
        y = top
        c.setFont("SimSun", font_size)
        for line in page_lines:
            c.drawString(42, y - font_size, line)
            y -= leading
        c.showPage()

    c.save()
    print(f"[源程序] {mode}；文件数 {len(files)}，源码总行 {len(all_lines)}；输出 {out_path}")


# ---------------------------------------------------------------------------
# 文档鉴别材料：用户手册
# ---------------------------------------------------------------------------

def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class ManualDoc(BaseDocTemplate):
    def __init__(self, filename: str, **kw):
        super().__init__(filename, pagesize=A4,
                         leftMargin=52, rightMargin=52,
                         topMargin=58, bottomMargin=46, **kw)
        self.current_page = 0
        frame = Frame(self.leftMargin, self.bottomMargin,
                      self.width, self.height, id="normal",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="manual", frames=[frame], onPage=self._decorate)
        ])

    def _decorate(self, c: canvas.Canvas, doc):
        c.saveState()
        c.setFont("SimHei", 8.5)
        c.drawString(52, PAGE_H - 34, f"{HEADER_FULL} 用户手册")
        c.drawRightString(PAGE_W - 52, PAGE_H - 34, f"第 {doc.page} 页")
        c.setLineWidth(0.6)
        c.line(52, PAGE_H - 41, PAGE_W - 52, PAGE_H - 41)
        c.restoreState()


def para_style(name: str, size: float = 10.5, leading: float = 16.5,
               font: str = "SimSun", first_indent: float = 21,
               space_before: float = 2, space_after: float = 2,
               left_indent: float = 0) -> ParagraphStyle:
    return ParagraphStyle(
        name, fontName=font, fontSize=size, leading=leading,
        firstLineIndent=first_indent, spaceBefore=space_before,
        spaceAfter=space_after, leftIndent=left_indent,
        wordWrap="CJK", allowWidows=0, allowOrphans=0,
    )


BODY = para_style("Body")
BULLET = para_style("Bullet", first_indent=0, left_indent=21)
H1 = para_style("H1", size=15, leading=24, font="SimHei", first_indent=0,
                space_before=10, space_after=6)
H2 = para_style("H2", size=12.5, leading=20, font="SimHei", first_indent=0,
                space_before=8, space_after=4)
H3 = para_style("H3", size=11, leading=18, font="SimHei", first_indent=0,
                space_before=6, space_after=3)
CAPTION = para_style("Caption", size=9, leading=13, first_indent=0,
                     space_before=2, space_after=6)
CODE = para_style("Code", size=8.5, leading=12.5, font="SimSun",
                  first_indent=0, left_indent=12, space_before=2, space_after=4)


def make_table(rows: list[list[str]], col_widths: list[float],
               font_size: float = 9, header_bg: bool = True) -> Table:
    data = [[Paragraph(esc(cell) if isinstance(cell, str) else str(cell), ParagraphStyle(
        "cell", fontName="SimSun", fontSize=font_size, leading=font_size + 4.5,
        wordWrap="CJK")) for cell in row] for row in rows]
    t = Table(data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
    cmds = [
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]
    if header_bg:
        cmds += [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8ECEF")),
            ("FONTNAME", (0, 0), (-1, 0), "SimHei"),
        ]
    t.setStyle(TableStyle(cmds))
    return t


def manual_story() -> list:
    W = PAGE_W - 104  # 正文宽度约 491pt
    S: list = []

    def p(text, style=BODY):
        S.append(Paragraph(esc(text), style))

    def b(text):
        S.append(Paragraph("• " + esc(text), BULLET))

    def h1(text):
        S.append(Paragraph(esc(text), H1))

    def h2(text):
        S.append(Paragraph(esc(text), H2))

    def h3(text):
        S.append(Paragraph(esc(text), H3))

    def code(text):
        S.append(Paragraph(esc(text).replace("\n", "<br/>"), CODE))

    def spacer(h=6):
        S.append(Spacer(1, h))

    # ------------------------- 封面 / 文档信息 -------------------------
    S.append(Spacer(1, 30))
    S.append(Paragraph(esc(SOFT_NAME), ParagraphStyle(
        "CoverTitle", fontName="SimHei", fontSize=24, leading=36,
        alignment=1, wordWrap="CJK")))
    S.append(Paragraph(esc("用户手册"), ParagraphStyle(
        "CoverSub", fontName="SimHei", fontSize=20, leading=32,
        alignment=1)))
    S.append(Spacer(1, 16))
    S.append(Paragraph(esc(f"版本号：{SOFT_VERSION}"), ParagraphStyle(
        "CoverVer", fontName="SimSun", fontSize=12, leading=20, alignment=1)))
    S.append(Spacer(1, 24))

    S.append(make_table([
        ["项目", "内容"],
        ["文档名称", "P3dPyPad三维参数化构件设计软件 V1.0 用户手册"],
        ["文档编号", "P3DPYPAD-UM-1.0"],
        ["对应软件版本", "V1.0"],
        ["适用读者", "使用本软件进行 AutoCAD Plant 3D 参数化构件设计、调试、校验与发布的工程师、设计师及二次开发人员"],
        ["编写目的", "说明软件的安装部署、功能组成、操作方法、脚本与元件库规范及常见问题处理办法，作为软件著作权登记文档鉴别材料提交"],
        ["编制日期", "2026 年 12 月"],
        ["文档状态", "正式版"],
    ], [90, W - 90], font_size=9.5))
    spacer(18)

    S.append(Paragraph(esc("目  录"), ParagraphStyle(
        "TOCHead", fontName="SimHei", fontSize=15, leading=24, alignment=1,
        spaceBefore=12, spaceAfter=8)))
    toc_items = [
        "第 1 章  软件概述",
        "第 2 章  安装与部署",
        "第 3 章  AutoCAD Plant 3D 插件操作",
        "第 4 章  独立桌面工作台",
        "第 5 章  WebAssembly 三维工作台",
        "第 6 章  参数化构件脚本与资产库",
        "第 7 章  常见问题与排查",
        "第 8 章  版本演进记录",
        "附录 A  命令速查表",
        "附录 B  主要目录结构",
        "附录 C  部署与运行检查清单",
    ]
    for item in toc_items:
        S.append(Paragraph(esc(item), ParagraphStyle(
            "TOC", fontName="SimSun", fontSize=11, leading=21, leftIndent=120)))
    S.append(PageBreak())

    # ------------------------- 第 1 章 -------------------------
    h1("第 1 章  软件概述")
    h2("1.1 软件简介")
    p("P3dPyPad三维参数化构件设计软件（以下简称“本软件”）是一套面向 AutoCAD Plant 3D 2019 至 2027 版本参数化 Python 构件开发的工程工具集。本软件把 AutoCAD Plant 3D 进程内 C#/WPF 插件、基于 Python 3 与 Manifold-3D 内核的独立桌面工作台、零第三方依赖的 WebAssembly 浏览器三维仿真端，以及大规模工业参数化构件脚本资产库整合为一个统一的软件产品。")
    p("在管道与工业设备设计中，传统 Plant 3D 自定义构件开发需要反复修改脚本、重启 AutoCAD、重新注册脚本并人工核对三维几何与缩略图，效率低且容易因注册表、缓存、编码等问题导致构件显示异常。本软件围绕“写脚本—热更新看模型—批量验证—一键发布入库—离线出图”这一完整工作闭环设计，提供如下核心能力：")
    b("免重启热更新：通过动态内存代理与 PnP3dACPAdapter 适配器，在 Plant 3D 当前视口按 F5 即可重绘并替换三维实体，无需反复重启 AutoCAD。")
    b("批量自动验证：递归扫描目录下的 Python 脚本，批量生成轴测预览图并输出完整异常堆栈，支持命令行与 LISP 无人值守集成。")
    b("独立离线建模：桌面工作台使用 Manifold-3D 网格内核对齐 Plant 3D 原生几何原语，脱离 AutoCAD 完成参数化建模、正交视口预览与元件库发布。")
    b("浏览器三维工作台：基于 Manifold-3D WASM 与 Three.js，在浏览器中完成参数修改、三维预览、双模 PNG 出图与中英文界面切换。")
    b("大规模构件资产库：内置 594 套参数化构件脚本、434 份规格 CSV 参数表与 14,745 档规格参数，覆盖法兰、管件、阀门、仪表、设备、支吊架与电缆桥架等专业分类。")
    b("一键部署与无损还原：自动完成脚本拷贝注册、设备模板生成、元件库与项目等级库挂载，并在每次部署前建立快照，支持随时无损回滚。")

    h2("1.2 主要功能模块")
    S.append(make_table([
        ["功能模块", "主要功能描述"],
        ["插件主程序", "在 AutoCAD Plant 3D 内提供 Ribbon 面板、命令分发、脚本解析、脚本执行、热更新外壳、批量测试、部署与回滚、设备桥接、更新检查等功能。"],
        ["独立桌面工作台", "提供构件设计、发布与元件库、发布设备、等级库管理四大页面，支持脚本编辑、参数修改、三维视口预览、预览图批量刷新与库管理。"],
        ["WebAssembly 三维工作台", "在浏览器中加载构件脚本，解析参数并调用 WASM 几何内核生成三维实体，支持正交相机交互、双模 PNG 出图与双语界面。"],
        ["参数化构件脚本库", "以 Python 脚本描述构件尺寸、参数与几何构造，附带同名 CSV 规格参数表与四档预览缩略图。"],
        ["元件库与等级库", "生成并维护 .pcat/.acat 元件库与 .pspc/.pspx 等级库，支持标准管道、阀门、桥架、PVC 等库的构建与引用校验。"],
        ["离线索引与手册", "静态 HTML 索引页支持构件检索、图集预览、规格查看与测试命令复制；离线用户手册可在插件内一键打开。"],
    ], [120, W - 120], font_size=9))

    h2("1.3 系统架构")
    p("本软件采用“共享资产 + 三端前端”的分层架构。共享资产层由 pyscripts 参数化构件脚本目录、配套 CSV 规格表与预览图组成；三端前端分别面向不同的使用场景，并统一消费同一套脚本资产：")
    b("AutoCAD Plant 3D 插件端（C# / WPF）：以 .NET 类库形式随 P3dPyPad.bundle 自动加载到 AutoCAD，在进程内调用 Plant 3D 参数化脚本接口，实现热更新调试、批量校验、一键部署、体检修复、桥架转换与设备管理。")
    b("Manifold 独立桌面工作台（Python / PySide6）：采用三栏式界面（构件树、属性与代码、三维视口），抽象几何后端接口并适配 Manifold-3D 内核，支持 .acat/.pcat/.peqx 与 SQLite 的发布管理。")
    b("WebAssembly 三维工作台（JavaScript / WASM）：由零第三方依赖的 Node.js 静态服务器提供页面，前端通过转译器把构件脚本转换为可执行的参数化建模流程，调用 manifold-3d WASM 内核完成建模与渲染。")
    p("三端共享脚本解析规则、参数定义约定、CSV 字段规范与预览图命名规范，从而保证同一构件在 AutoCAD 内、桌面端与浏览器端的几何结果与规格信息一致。")

    h2("1.4 运行环境")
    S.append(make_table([
        ["运行形态", "操作系统", "运行环境要求"],
        ["AutoCAD 插件", "Windows 10/11 x64", "AutoCAD Plant 3D 2019–2027；.NET Framework 4.7.2（2019–2024）或 .NET 8.0 Windows（2025–2027）"],
        ["独立桌面工作台", "Windows 10/11 x64", "Python 3.10 及以上；manifold3d、numpy、PySide6、matplotlib、Pillow；可选 numba 加速"],
        ["WebAssembly 工作台", "跨平台", "Node.js 18 及以上；现代浏览器（支持 WebAssembly 与 WebGL）"],
        ["源码构建", "Windows / 跨平台", ".NET SDK（支持 net472 与 net8.0-windows）、Python 3、Node.js；Inno Setup 用于生成安装包"],
    ], [95, 95, W - 190], font_size=9))

    h2("1.5 术语与约定")
    S.append(make_table([
        ["术语", "说明"],
        ["参数化构件脚本", "描述构件几何与尺寸参数的 Python 脚本文件（.py），由脚本引擎解析执行。"],
        ["规格 CSV", "与脚本同名的逗号分隔参数表，定义各规格档位的尺寸取值与库属性字段。"],
        ["元件库", "Plant 3D 中存放构件定义与属性的 .pcat/.acat 文件，附带四档缩略图。"],
        ["等级库", "面向具体项目的 .pspc/.pspx 清单文件，引用元件库中的构件与规格。"],
        ["热更新", "通过 PYPAD 调试器修改脚本或参数后，按 F5 在当前 CAD 视口重建实体的机制。"],
        ["四档缩略图", "每个构件生成的 32、64、200、640 像素边长的标准预览图，其中 640 图带消隐线与尺寸标注。"],
        ["双拆库", "将通用元件库拆分为“管道管件库”与“阀门库”两套 .pcat 的组织方式。"],
    ], [105, W - 105], font_size=9))

    # ------------------------- 第 2 章 -------------------------
    h1("第 2 章  安装与部署")
    h2("2.1 发布包组成")
    p("本软件面向不同使用场景提供三类发布包，用户可按需选择：")
    S.append(make_table([
        ["序号", "文件名", "用途说明"],
        ["1", "P3dPyPad-Plugin-Setup-v1.0.exe", "插件一站式安装包：一次安装 AutoCAD 插件（含 PYDeploy、PYCHECK、PYROLLBACK、PYMANUAL 命令）、pyscripts 扩展脚本库、通用自定义双拆元件库与等级库、离线用户手册。"],
        ["2", "P3dPyPad-v1.0-Portable-x64.7z", "独立离线三维工作台便携包：无需启动 AutoCAD、无需安装 Python，脱机预览与调试三维构件。"],
        ["3", "P3dPyPad-Skills-v1.0.zip", "二次开发技能包：包含脚本开发规范、接口参考与构件模板资料。"],
    ], [34, 150, W - 184], font_size=9))

    h2("2.2 插件安装步骤")
    p("安装前请先保存当前图纸并关闭所有正在运行的 AutoCAD Plant 3D 与 Spec Editor 进程。双击运行插件安装包，安装程序默认勾选“安装插件”“部署 pyscripts 脚本库”“部署通用扩展元件库与等级库”等选项，按向导提示连续点击“下一步”即可完成安装。安装完成后，插件会以 .bundle 形式自动注册到 AutoCAD 应用程序插件目录，无需手工配置搜索路径。")
    p("若需要以开发者方式构建与部署，可在仓库根目录执行如下命令，编译后会自动部署插件包（追加 -p:SkipBundleDeploy=true 可跳过自动部署）：")
    code("dotnet build P3dPyPad.sln -c Release\npwsh -File installer/Publish-PluginExe.ps1\npwsh -File installer/Publish-PadExe.ps1\npwsh -File installer/Publish-AllRelease.ps1 -IncludeExtras")

    h2("2.3 一键部署（PYDEPLOY）")
    p("启动 AutoCAD Plant 3D 并打开工程项目后，在顶部 Ribbon 切换到“参数化构件”选项卡，点击“一键部署”按钮，或在命令行输入 PYDEPLOY。插件将自动完成以下五项工作并弹出汇总报告：")
    b("拷贝脚本：将 pyscripts 下的全部脚本、规格 CSV 与预览图拷贝至当前 Plant 3D 的 CPak Common\\CustomScripts 目录，统一放入纯英文的 p3d_* 分类子目录。")
    b("自动注册脚本：向命令行发送 PLANTREGISTERCUSTOMSCRIPTS 命令，完成脚本的编译注册与 variants 映射生成。")
    b("自动注册设备：为 06_equipment 下的设备脚本生成标准 .peqx 设备模板，并注册到 CPak Common\\equipment 目录。")
    b("拷贝元件库：将扩展元件库 .pcat/.acat 及其缩略图目录拷贝至 CPak Common。")
    b("导入项目等级库：将扩展等级库 .pspc/.pspx 自动拷贝至当前 Plant 3D 项目的 Spec Sheets（或等级库工作表）目录，并进行内存、XML 与项目配置文件三重去重。")
    p("部署完成后，请完全退出并重新启动 AutoCAD Plant 3D 与 Spec Editor。这是因为 Plant 3D 仅在启动阶段读取 variants.map 与脚本注册信息，仅关闭 Spec Editor 不能刷新缓存。重启后即可在项目等级库、工具选项板与设备库中调用全部扩展构件。")
    p("若点击“一键部署”时提示“未检测到打开的 Plant 3D 项目”，脚本、CustomScripts 与设备模板仍会正常部署到 CPak Common；如需自动导入等级库，请在项目管理器中打开任意项目图纸后再执行一次 PYDEPLOY。")

    h2("2.4 手动部署")
    p("在不便使用一键部署的环境中，可按以下步骤手动完成部署：")
    b("将安装目录 catalog 子目录中的 .pcat 文件及同名缩略图目录拷贝至“C:\\AutoCAD Plant 3D <版本> Content\\CPak Common\\”。")
    b("将 specs 子目录中的 .pspc/.pspx 拷贝至 CPak Common 以及当前项目的 Spec Sheets 目录。")
    b("将 pyscripts\\custom_scripts 中的脚本按纯英文 p3d_* 分类放入 CPak Common\\CustomScripts。")
    b("在 Plant 3D 中执行 PLANTREGISTERCUSTOMSCRIPTS，完成后完全退出并重启 Plant 3D。")

    h2("2.5 还原部署（PYROLLBACK）")
    p("每次执行一键部署前，插件会自动创建部署快照，记录原有文件状态、新增文件清单与配置变更。需要撤回部署时，在 Ribbon 点击“还原部署”或输入 PYROLLBACK，插件按快照恢复原文件，并清理本插件释放的脚本、设备模板与元件库文件，不触碰用户自建目录与图纸。")

    h2("2.6 清理缓存（PYCLEANCACHE）")
    p("当 Plant 3D 等级库下拉列表出现重复名称，或历史部署残留陈旧字节码时，可执行“清理缓存”（PYCLEANCACHE）。该命令先扫描并预览可再生缓存（ExternalDataCache、过期 .pyc 以及项目配置中重复的 .pspx/.pspc 记录），确认后将待清理内容备份至本地缓存备份目录，再执行保守清理；被引用的记录与全部图纸、库文件、脚本文件均不会被删除。清理后同样需要完全重启 Plant 3D。")

    h2("2.7 安装前体检与部署预演")
    p("为便于工程师在正式部署前确认环境状态，本软件提供安装前体检入口：运行体检工具后生成可直接转发给同事或技术支持的诊断报告，内容包括 AutoCAD Plant 3D 版本与安装路径、.NET 运行环境、插件包部署状态、CustomScripts 目录结构、用户自建脚本与已有元件库列表等。")
    p("部署脚本支持预演模式：在命令行追加 -DryRun 参数时，程序只输出将要执行的拷贝、注册与写回操作清单，不修改磁盘文件；确认无误后去掉 -DryRun 参数正式执行。部署默认使用当前用户权限（CurrentUser），无需管理员权限即可完成 CPak Common 与项目等级库的写入。")

    h2("2.8 更新检查")
    p("插件内置更新检查服务，在 AutoCAD 启动后的空闲阶段异步查询项目发布信息。发现新版本时弹出更新提示窗口，直接展示版本发布说明的富文本内容，并提供下载链接与“稍后提醒”选项；未联网或查询失败时静默忽略，不影响 AutoCAD 正常使用。")

    # ------------------------- 第 3 章 -------------------------
    h1("第 3 章  AutoCAD Plant 3D 插件操作")
    h2("3.1 Ribbon 面板与命令")
    p("插件加载后在 AutoCAD Plant 3D 顶部 Ribbon 增加“参数化构件”选项卡，提供一键部署、体检修复、清理缓存、还原部署、脚本测试、批量测试、创建设备、编辑设备、管转桥架、中英文切换、用户手册与关于等按钮。各按钮与命令行命令一一对应，常用命令如下表所示：")
    S.append(make_table([
        ["命令", "按钮", "功能说明"],
        ["PYDEPLOY", "一键部署", "拷贝脚本、注册脚本、注册设备模板、拷贝元件库与项目等级库，并自动记录部署快照。"],
        ["PYCHECK", "体检修复", "检查并修复脚本注册表与 variants.xml 合法性、variants.map 编码、重复或悬空条目、陈旧字节码，并无损迁移旧中文目录。"],
        ["PYCLEANCACHE", "清理缓存", "保守清理可再生的 ExternalDataCache、过期 .pyc 与项目配置中的重复等级库记录，清理前自动备份。"],
        ["PYROLLBACK", "还原部署", "按部署快照无损撤回一键部署，恢复原有文件并清理本插件释放的内容。"],
        ["PYTRAYCONV", "管转桥架", "选中圆管后从桥架库调用原生直段构件进行替换或交互插入。"],
        ["PYEQCREATE", "创建设备", "打开带高清预览与参数搜索的设备浏览器，浏览并放置已注册的扩展设备。"],
        ["PYEQEDIT", "编辑设备", "拾取图面设备并实时修改尺寸与位号。"],
        ["PYPAD", "脚本测试", "打开参数化构件单件测试器，支持在线修改参数与热更新三维实体。"],
        ["PYBATCH", "批量测试", "批量验证目录下脚本，生成预览图与测试报告。"],
        ["PYLANG", "中 / EN", "实时切换插件中英文界面。"],
        ["PYMANUAL", "用户手册", "在默认浏览器中打开离线用户手册。"],
        ["PYABOUT", "关于", "查看版本号与工程目录信息。"],
    ], [88, 78, W - 166], font_size=9))

    h2("3.2 脚本测试（PYPAD）")
    p("PYPAD 用于单个参数化构件的开发与调试。启动后打开脚本测试窗口，通过“打开脚本”加载目标 .py 文件（例如 03_valves\\VALVE_GATE_GBT12221.py），窗口解析脚本中的参数定义并在右侧属性区展示可编辑参数。修改参数或直接编辑脚本代码后，按 F5 或点击“生成 3D 模型”，插件通过 DEV_PROXY 热更新外壳在当前图纸中生成或替换三维实体，无需重启 AutoCAD。")
    p("调试窗口同时支持规格 CSV 的读取与切换、测试命令（TESTACPSCRIPT）生成与复制、运行日志和异常堆栈显示。若脚本执行失败，窗口底部日志区会给出完整的 Python 异常信息与出错行号，便于定位语法、参数或几何构造问题。")

    h2("3.3 批量测试（PYBATCH）")
    p("PYBATCH 打开交互式批量测试器，可指定目录或选择构件分类，递归扫描目录下全部 .py 脚本并逐一执行建模、生成轴测预览图并记录结果。测试完成后输出汇总报告，列出成功数量、失败数量以及每个失败脚本的异常堆栈，支持一键导出报告。")
    p("对于无人值守场景，可使用命令行入口 PYBATCH_RUN，或在 LISP 中调用批量测试命令，将结果输出至指定目录，便于接入持续集成或每日回归流程。")

    h2("3.4 体检修复（PYCHECK）")
    p("PYCHECK 面向 Plant 3D 脚本注册与显示异常提供一键体检与修复，检查项目包括：")
    b("部署目录：检查 CustomScripts 下是否存在旧中文分类目录，若有则无损迁移至纯英文 p3d_* 目录，不修改用户自建目录。")
    b("映射文件：检查 variants.map 是否含非 ASCII 路径，统一写为纯 ASCII，避免 Plant 3D 2026（Python 3）按 GBK 写出导致的中文路径乱码。")
    b("XML 合法性：校验并修复 variants.xml 的 XML 语法，处理脚本文案中未转义的尖括号与 & 字符。")
    b("注册表项：检查 ScriptGroup 重复、悬空条目、缺失的 xml 与缩略图、陈旧 .pyc 字节码并逐项修复。")
    p("体检完成后按提示完全退出并重新打开 Plant 3D 与 Spec Editor，使修复生效。")

    h2("3.5 设备创建与编辑（PYEQCREATE / PYEQEDIT）")
    p("“创建设备”打开设备浏览器，按类别或关键字搜索已注册的扩展设备，显示高清预览、规格与说明，选择后在图纸中放置设备。“编辑设备”用于拾取图面上已有的扩展设备，实时修改其尺寸参数、位号与接管方向，修改结果立即写回设备实体。设备脚本经一键部署后生成标准 OPC .peqx 模板并注册到设备目录，可在 Plant 3D 设备库中直接调用。")

    h2("3.6 管转桥架（PYTRAYCONV）")
    p("选中图纸中的圆管后执行“管转桥架”，插件调用桥架库中的原生 Nipple 直段构件（CT_STRAIGHT / CT_STRAIGHT_LONGSPAN）进行替换或交互插入，默认保留原管道。桥架库同时保留 Pipe 记录以填充公称直径下拉列表，并将 30 条直段镜像至工具选项板默认可见的 Coupling 分类，确保在工具选项板中可直接放置矩形直段。")
    p("弯头朝向方面，左转使用默认水平弯通 CT_ELBOW_H90；由于 Plant 3D 会对单一双口弯头自动翻转，右转时请点击弯头替换夹点切换为镜像右弯通 CT_ELBOW_H90_R，以保证槽口严格朝上。")

    h2("3.7 语言切换与关于")
    p("点击“中 / EN”或输入 PYLANG，可在中文与英文界面之间实时切换，包括 Ribbon 按钮提示、窗口标题、对话框与提示信息。点击“关于”或输入 PYABOUT，可查看软件名称、版本号、构建信息与工程目录位置。")

    h2("3.8 自动回归与验证")
    p("本软件提供三级自动回归流水线，用于验证大规模脚本库的几何正确性与跨版本一致性：第一级在离线桌面端批量建模并逐脚本出图，输出失败报告；第二级在真实 AutoCAD Plant 3D 2019 与 2026 环境中拉起宿主、批量建模出图并回传异常堆栈；第三级对离线端与两个 Plant 3D 版本的包围盒进行三方比对，自动发现退化构件与跨版本尺寸不一致。回归命令示例：")
    code("python -m unittest discover -s tests -p \"test_*.py\"\npython tools/auto_validate/manifold_suite.py --output-dir <DIR>\npython tools/auto_validate/plant3d_suite.py --year 2019|2026 --output-dir <DIR>\npython tools/auto_validate/compare_suites.py --manifold <DIR> --p2019 <DIR> --p2026 <DIR> --output-dir <DIR>")
    p("回归结果按脚本记录测试状态、耗时、包围盒尺寸与错误堆栈，既可用于版本发布前的质量门禁，也可用于新增构件脚本的批量验收。")

    # ------------------------- 第 4 章 -------------------------
    h1("第 4 章  独立桌面工作台")
    h2("4.1 启动与运行环境")
    p("独立桌面工作台用于脱离 AutoCAD 进行构件设计、预览、验证与入库。运行环境要求 Python 3.10 及以上，核心依赖为 manifold3d、numpy、PySide6、matplotlib 与 Pillow；视口软件光栅器会优先使用可选的 numba 进行 JIT 加速，未安装时自动回退到纯 NumPy 路径，功能与画质保持一致。安装依赖并在仓库根目录启动：")
    code("pip install -r requirements.txt\npython plant3d_manifold/main.py\npython plant3d_manifold/main.py pyscripts/custom_scripts/03_valves/VALVE_GATE_GBT12221.py")

    h2("4.2 界面布局")
    p("主窗口由顶部工具栏、左侧构件树、中间属性与代码区、右侧三维视口与底部日志区构成。顶部可切换四大功能页面：构件设计、发布与元件库、发布设备、等级库管理。左侧构件树支持按分类展开、搜索过滤与右键菜单；右侧三维视口采用正交投影、亮冷灰背景、深蓝灰轮廓线、HiDPI 与多重采样抗锯齿，左下角显示坐标轴指示器，并隐藏 ViewCube 以减少遮挡。")

    h2("4.3 构件设计页面")
    p("在构件设计页面左侧点选目标脚本，中间区域展示脚本源码与解析出的参数列表，可在参数表格中修改数值或切换预设规格；按 F5 后在右侧三维视口重新构建并显示模型。打开脚本时程序会自动体检同名 CSV 的列名，发现空白列、重复列、旧别名列或未知列时无损补齐 14 个真实 Plant 3D 字段，并保留原有列值。")
    p("页面底部日志区实时输出建模过程信息；若几何构造失败，会显示具体异常行与原因（如负半径、弯曲半径小于管径一半等），便于快速修正脚本。")

    h2("4.4 发布与元件库页面")
    p("该页面用于把构件发布到 Plant 3D 元件库。操作流程为：选择 CPak Common 与目标 .pcat/.acat 元件库，筛选或勾选待入库构件，必要时点击“打开 CSV”在电子表格软件中补齐材质、标准、制造商等属性并保存为 UTF-8 CSV，然后点击“发布并加入所选元件库”。发布过程会自动生成构件定义、属性记录与四档缩略图，并校验等级库与元件库的引用关系。")
    p("页面还支持：新建元件库；从所选库或全部库移除构件（保留脚本文件）；“只更新脚本预览图”，用于在修改几何后批量刷新 32/64/200/640 四档预览图而无需重新发布。右键任意构件行可查看规格明细、跳转构件设计页、打开脚本或 CSV 文件、在资源管理器中定位。")

    h2("4.5 发布设备页面")
    p("发布设备页面将 06_equipment 下的设备脚本打包为标准 OPC .peqx 模板并注册到 CPak Common\\equipment 目录。打包前自动校验设备接管端口定义与立式/卧式属性，生成对应的设备模板、缩略图与元数据，使设备可在 Plant 3D 设备库中被检索与放置。")

    h2("4.6 等级库管理页面")
    p("等级库管理页面用于创建与维护 .pspc 等级库：选择源元件库与规格范围，新建或更新等级库，自动补齐阀门与支吊架所需的 Valve_PNP、Support_PNP 视图以及螺栓组 BoltSet 记录，并校验等级库中每个条目所引用的元件库目录与构件族是否存在，避免 Plant 3D 中整类构件不显示的问题。")

    h2("4.7 规格 CSV 的 14 个字段")
    p("桌面端已逐列核对 Plant 3D 真实 EngineeringItems 表结构，统一使用下列 14 个标准字段；字段留空时按默认规则发布：")
    S.append(make_table([
        ["字段名", "含义", "示例与说明"],
        ["Manufacturer", "制造商", "如：纽威、Emerson、盛兴洛克"],
        ["Material", "材质", "如：CS、SS304、SS316L、WCB（兼容旧别名 MATL）"],
        ["MaterialCode", "材质代码", "如：ASTM A105、20#，留空时同 Material"],
        ["CompatibleStandard", "兼容标准", "如：HG/T 20592-2009、ASME B16.5（兼容旧别名 Standard）"],
        ["DesignStd", "设计标准", "留空时默认同 CompatibleStandard"],
        ["DesignPressureFactor", "设计压力系数", "数值，如 1.0"],
        ["WeightUnit", "重量单位", "kg、LB、g"],
        ["ShortDescription", "简短描述", "兼容旧别名 ShortDesc，留空时使用 TooltipShort"],
        ["FlangeStd", "法兰标准", "如：HG/T 20592、ASME B16.5"],
        ["GasketStd", "垫片标准", "如：HG/T 20606、ASME B16.20"],
        ["PressureClass", "压力等级", "如：PN16、PN40、CL150、CL300"],
        ["Facing", "密封面", "如：RF、FF、MFM、TG、RTJ"],
        ["Schedule", "壁厚等级", "如：SCH40、SCH80、STD、XS"],
        ["FlangeThickness", "法兰厚度", "单位 mm；留空时自动从几何参数推导"],
    ], [105, 68, W - 173], font_size=8.5))

    h2("4.8 命令行与离屏渲染")
    p("桌面工作台提供命令行入口用于自动化出图与预览刷新：使用 --render-preview 参数与 --output-dir 指定脚本与输出目录，可在无界面模式下完成轴测预览图渲染；预览刷新子命令用于批量重新生成指定构件或全库的四档缩略图。常用命令如下：")
    code("python plant3d_manifold/main.py --render-preview <SCRIPT> --output-dir <DIR>\npython -m unittest discover -s tests -p \"test_*.py\"\npython tools/auto_validate/manifold_suite.py --output-dir <DIR>")

    h2("4.9 典型操作流程")
    p("桌面工作台的标准使用流程可概括为五步：")
    b("第一步：在“构件设计”页面左侧点选目标脚本，程序自动体检同名 CSV 列名并无损补齐 14 个标准字段。")
    b("第二步：在中间区域修改尺寸参数或切换预设规格，按 F5 在右侧正交三维视口查看建模结果。")
    b("第三步：需要填写材质、标准、制造商等属性时，点击“打开 CSV”，在电子表格软件中直接填写并保存为 UTF-8 CSV。")
    b("第四步：切换到“发布与元件库”页面，选择目标库，勾选构件后点击“发布并加入所选元件库”。")
    b("第五步：在 AutoCAD Plant 3D 中执行注册或 PYCHECK，随后完全退出并重新打开 Plant 3D 与 Spec Editor。")

    h2("4.10 视图与显示设置")
    p("桌面端三维视口默认采用正交投影，保证工程制图观感与尺寸判读准确。视口背景为亮冷灰色，轮廓线为深蓝灰色 1.4 像素，关闭等参线显示，启用 HiDPI 与四倍多重采样抗锯齿，左下角显示坐标轴指示器，隐藏 ViewCube 以留出完整模型视野。对于大模型，视口软件光栅器可使用 numba 进行 JIT 加速，单帧渲染速度显著提升；未安装 numba 时自动切换至纯 NumPy 实现。")

    # ------------------------- 第 5 章 -------------------------
    h1("第 5 章  WebAssembly 三维工作台")
    h2("5.1 启动方式")
    p("WebAssembly 三维工作台无需安装任何第三方 npm 包，服务器仅依赖 Node.js 内置模块，环境要求 Node.js 18 及以上。在仓库根目录执行 npm start，然后在浏览器打开 http://127.0.0.1:3000/ 即可使用；若端口被占用，服务器会自动顺延端口并在终端输出实际地址。该工作台也可部署为静态站点，通过浏览器直接访问。")
    code("npm start\nnpm run sync --prefix web")

    h2("5.2 界面与操作")
    p("页面左侧为构件脚本目录树与搜索框，可按专业分类浏览或输入关键字过滤 594 套构件脚本；中间区域显示参数表与 Python 脚本编辑区；右侧为三维视口，支持正交相机旋转、平移与缩放，并在左下角绘制 XYZ 坐标轴指示器。修改 @param 参数或代码后按 F5，前端转译器解析脚本并调用 manifold-3d WASM 内核生成三维实体，视口即时刷新。")
    p("界面支持中英文双语切换。构件预览区显示当前构件的规格档位、尺寸参数与来源脚本信息，支持在多个规格之间快速切换。")

    h2("5.3 出图与资源同步")
    p("Web 端提供“纯实体”与“带标注”两种 PNG 出图模式，采用正交投影与自适应构图，并在左下角保留坐标轴指示器；带标注模式在实体轮廓基础上叠加主要尺寸线与参数文字。npm run sync 命令用于将仓库 pyscripts 目录同步至 Web 静态资源目录并重建构件清单索引，保证 Web 端与插件端、桌面端使用同一份脚本资产。")

    h2("5.4 出图规范")
    p("为保证三端预览图与出图风格一致，本软件统一了如下出图规范：")
    b("投影方式：采用等轴测正交投影，各渲染链路复用自身投影基，Z 轴竖直向上，与模型朝向保持自洽。")
    b("坐标轴指示器：在出图画面左下角绘制 XYZ 三轴指示器，X 轴为红色、Y 轴为绿色、Z 轴为蓝色，文字带白色描边；小尺寸图片按比例自动缩放，避免遮挡主体模型。")
    b("背景与线型：缩略图使用白色背景、无透明通道，轮廓线清晰可辨；640 规格图采用消隐线框并叠加参数标注。")
    b("四档尺寸：统一输出 32、64、200、640 四种像素规格，文件命名以脚本文件名主干加规格后缀，供 Plant 3D 工具选项板与 Spec Editor 分级加载。")

    # ------------------------- 第 6 章 -------------------------
    h1("第 6 章  参数化构件脚本与资产库")
    h2("6.1 脚本分类与规模")
    p("本软件随附 594 个参数化构件脚本与 434 份同名规格 CSV，累计 14,745 档规格参数，全部通过 Manifold-3D 离屏三维实体渲染与 Plant 3D 目录解析校验。主要分类统计如下：")
    S.append(make_table([
        ["专业分类", "脚本数", "规格档数", "覆盖内容"],
        ["01 法兰、盲板与垫片", "28", "381", "WN/SO/PL/SW/TH/LWN/LJ/夹套/绝缘/孔板法兰、8字盲板、插板、缠绕/齿形/PTFE 垫片"],
        ["02 管道管件与支管台", "30", "878", "长短半径弯头、3D/5D 煨弯、等径/异径三通四通、大小头、翻边短节、支管台"],
        ["03 工业阀门与执行机构", "30", "343", "闸/截止/球/蝶/止回/旋塞/隔膜/夹管/安全/减压/疏水/角式调节阀"],
        ["04 过程自动化仪表", "22", "90", "流量计、液位计、压力/差压变送器、热电偶套管"],
        ["05 管道支吊架", "19", "95", "弹簧吊架、保冷管托、门型架、导向滑动管鞋、悬臂托架"],
        ["06 化工静/动工艺设备", "39", "39", "立/卧式容器、塔器、换热器、管式炉、泵、压缩机、人孔封头"],
        ["07 管道特种元件", "24", "88", "膨胀节、呼吸阀、阻火器、爆破片、视镜、过滤器、消声器、鹤管"],
        ["电力支吊架标准库（CD/ZD 2010）", "83", "8,337", "第 1~8 册：管部、连接件、根部结构、弹簧、辅助型钢"],
        ["化工支吊架标准库（HG/T 21629）", "159", "4,494", "A~Y 全系列：刚性吊架、弹簧、预埋件、导向、耳轴、管鞋、支架"],
        ["Plant 3D 系统默认脚本", "160", "—", "系统默认构件脚本兼容资产"],
        ["合计", "594", "14,745", "覆盖 01~07 自定义构件与两类行业标准支吊架库"],
    ], [128, 42, 52, W - 222], font_size=8.5))
    p("此外，软件还内置 23 套去品牌规范命名的槽式电缆桥架脚本（CT_* 系列，317 档规格），部署于 CustomScripts\\p3d_cable_tray 分类目录，并配套独立的桥架元件库与等级库。")

    h2("6.2 脚本结构规范")
    p("参数化构件脚本同时兼容 AutoCAD Plant 3D 的双端 Python 环境（Python 2.7 与 Python 3.x），编写时需遵守以下规范：")
    b("文件首行声明编码（# -*- coding: utf-8 -*-），不得使用 from __future__ import 语法。")
    b("使用脚本元数据声明构件名称、分类、说明与 Tooltip 文本，文案中不得出现未转义的尖括号与 & 字符。")
    b("尺寸参数通过 @param 注解声明参数名、类型、默认值与可选值，脚本引擎据此生成参数表与规格映射。")
    b("几何构造调用统一的图元函数（如 CYLINDER、BOX、CONE、ARC3D 等）与布尔运算，所有尺寸单位为毫米。")
    b("CYLINDER 参数中的 O 表示内孔半径而非壁厚；ARC3D 的弯曲半径必须大于管径的一半，且不得出现负半径。")
    b("同一构件目录下可放置同名 CSV 文件，用于声明规格档位与属性字段，脚本与 CSV 按文件名主干自动关联。")

    h2("6.3 预览图与离线索引")
    p("每个构件生成四档标准预览图：_32、_64、_200 为着色带边线白底图，_640 为消隐线加参数标注图，统一命名并随脚本发布。仓库 pyscripts 目录下的 index.html 为离线索引页，使用浏览器双击即可打开，支持按大类筛选、关键词搜索、等轴测图片预览、CSV 规格表查看以及一键复制 TESTACPSCRIPT 测试命令。")

    h2("6.4 元件库与等级库")
    p("软件随包提供通用扩展库、槽式电缆桥架库与国标 PVC 库等多套资产。元件库文件位于 catalog 目录，等级库文件位于 specs 目录；部署后分别拷贝至 CPak Common 与当前项目的等级库工作表目录。各库内容如下：")
    S.append(make_table([
        ["库名称", "类型", "内容说明"],
        ["P3dPyPad Pipes and Fittings Catalog.pcat", "元件库", "通用管道、法兰、管件、仪表、支吊架、卡套构件主库"],
        ["P3dPyPad Valves Catalog.pcat", "元件库", "通用阀门双拆库，补齐 Valve 表结构与螺栓组记录"],
        ["P3dPyPadCustom.pspc/.pspx", "等级库", "通用扩展等级库，关联上述双拆库并完成引用校验"],
        ["P3dPyPadCableTray.pcat 及配套等级库", "元件库+等级库", "槽式电缆桥架 317 条，含 Pipe、Nipple、Coupling 及左右弯通"],
        ["P3dPyPadYLPVC.pcat", "元件库", "国标 PVC 管件、法兰、阀门、管卡，共 519 条"],
        ["P3dPyPadYLCPVC / YLUPVC", "等级库", "YOULI CPVC 与 UPVC 等级库，各 271 条"],
    ], [150, 72, W - 222], font_size=8.5))
    p("等级库在导入前执行完整性检查（SQLite 完整性校验与元件库引用检查），确保 CatalogId 与构件族标识能够一一对应，避免在 Plant 3D 中出现整类构件不显示或插入零件报“找不到符号”的问题。")

    h2("6.5 构件脚本示例")
    p("以下示例展示一个参数化盲板法兰脚本的核心结构：脚本以注释声明 UTF-8 编码，导入 Plant 3D 参数化建模接口，通过 activate、group、param 注解声明构件分组、端口与尺寸参数，再由函数体调用圆柱图元与布尔并集构造几何，最后设置端口坐标与线性尺寸标注。")
    code("# -*- coding: utf-8 -*-\n"
         "from aqa.math import *\n"
         "from varmain.primitiv import *\n"
         "from varmain.var_basic import *\n"
         "from varmain.custom import *\n\n"
         "@activate(Group=\"Blind\", TooltipShort=u\"大直径管道盲板法兰\", LengthUnit=\"mm\", Ports=\"1\", FirstPortEndtypes=\"FL\")\n"
         "@group(\"MainDimensions\", TooltipLong=u\"ASME B16.47 大口径盲法兰主要几何参数\")\n"
         "@param(D=LENGTH, TooltipShort=u\"公称直径\")\n"
         "@param(D_FL=LENGTH, TooltipShort=u\"法兰外径\")\n"
         "@param(C_FL=LENGTH, TooltipShort=u\"盲板厚度\", Ask4Dist=True)\n"
         "def BLIND_B1647_AB(s, D=762.0, D_FL=985.0, C_FL=74.7, **kw):\n"
         "    o_main = CYLINDER(s, R=D_FL / 2.0, H=C_FL, O=0.0).rotateY(90.0)\n"
         "    s.setPoint((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))\n"
         "    s.setLinearDimension('C_FL', (0.0, 0.0, 0.0), (C_FL, 0.0, 0.0))")
    p("上述脚本保存为 BLIND_B1647_AB.py，并可配合同名 BLIND_B1647_AB.csv 定义不同公称直径下的规格档位。脚本在 AutoCAD Plant 3D 插件、独立桌面工作台与 Web 工作台中均可直接执行，三端共用同一套脚本接口约束。")

    # ------------------------- 第 7 章 -------------------------
    h1("第 7 章  常见问题与排查")
    h2("7.1 脚本注册与构件显示")
    p("问题一：“创建新元件 → Plant 3D 参数化图形”看不到自定义脚本，或插入零件提示“找不到表示指定的零件的符号”。")
    p("原因：旧版部署使用中文分类子目录，Plant 3D 2026（Python 3）在中文 Windows 下执行 PLANTREGISTERCUSTOMSCRIPTS 时按 GBK 写出 variants.map，导致中文路径读取乱码；或脚本文案含裸尖括号、& 字符，导致 variants.xml 语法非法。解决办法：执行一次“体检修复”（PYCHECK）或“一键部署”（PYDEPLOY），新版已统一改用纯英文 p3d_* 目录并自动修复 XML 与编码问题，完成后完全退出并重开 Plant 3D 与 Spec Editor。")
    p("问题二：执行 PLANTREGISTERCUSTOMSCRIPTS 后新注册的构件在工具面板中看不到。")
    p("原因：Plant 3D 仅在启动时读取脚本映射信息。解决办法：完全退出 AutoCAD Plant 3D 后重新打开；只关闭 Spec Editor 不会刷新缓存。")
    p("问题三：Spec Editor 右侧 640 尺寸图空白、尺寸参数为空，或新增构件缺少缩略图。")
    p("解决办法：若尺寸参数为空，先运行 PYCHECK 后完全重启 Spec Editor；若仅新增构件缺少缩略图，执行 PYDEPLOY 切换至双拆库并补齐四档缩略图。")

    h2("7.2 PYPAD 调试与渲染")
    p("问题四：PYPAD 点击“生成 3D 模型”报错“DEV_PROXY 没有写日志：外壳未能执行”或提示没有 dev_reload.log。")
    p("原因：这不是当前测试脚本本身报错，而是热更新外壳 DEV_PROXY.py 未被 Plant 3D 执行。排查顺序为：首先完全退出并重新打开 Plant 3D（刚部署或注册后未重启最常见）；其次在命令行执行 PLANTREGISTERCUSTOMSCRIPTS 后再次完全重启；若仍失败，在命令行依次执行下列两行，并按 AutoCAD 原生提示检查脚本与映射配置：")
    code("(arxload \"PnP3dACPAdapter.arx\")\n(testacpscript \"DEV_PROXY\")")
    p("问题五：三维视口未显示模型或提示几何校验错误。")
    p("解决办法：查看底部日志中的具体报错行，常见原因包括负半径、ARC3D 弯曲半径小于等于管径一半、CYLINDER 的内孔半径参数含义混淆等；修正脚本参数后按 F5 重新生成。")

    h2("7.3 等级库、缓存与库管理")
    p("问题六：等级库下拉列表出现大量重复名称。")
    p("原因：早期版本的部署逻辑调用了不去重的等级库挂载接口，或 Plant 3D 本地 ExternalDataCache 重复加载。解决办法：执行“清理缓存”（PYCLEANCACHE），确认将重复记录备份后清理，再完全重启 Plant 3D。")
    p("问题七：升级是否会破坏原有库或用户自建脚本。")
    p("说明：无损迁移仅针对本插件旧版的中文分类目录，用户自建目录与已有 .pcat/.pspc 不会被修改；每次部署前自动创建快照，可随时使用 PYROLLBACK 撤回。")
    p("问题八：桥架库为何保留 Pipe 记录，工具选项板以前看不到 Nipple 直段。")
    p("说明：Plant 3D 的布管命令依赖 Pipe 记录填充公称直径下拉列表，删除会导致规格下拉为空；Plant 3D 默认动态工具选项板会过滤隐藏 Nipple 分类，因此已将直段同步镜像至默认可见的 Coupling 分类，同时保留 Nipple 供 Spec Editor 与管转桥架命令调用。")

    h2("7.4 日志与诊断信息")
    p("本软件在关键路径上设置了完善的日志记录：插件端记录命令执行、部署步骤、脚本注册与修复结果，并在发生未处理异常时写入崩溃日志文件，便于事后分析；桌面端日志区实时显示建模过程、几何校验结果与发布进度；Web 端在浏览器控制台输出脚本转译与建模日志。")
    p("当需要技术支持协助排查时，可先运行安装前体检生成诊断报告，并附上对应的脚本文件、规格 CSV 与日志片段。日志内容不包含用户图纸的完整数据，仅记录软件运行状态、文件路径与错误堆栈，便于安全地对外传递。")

    # ------------------------- 第 8 章 -------------------------
    h1("第 8 章  版本演进记录")
    p("本软件在持续迭代中针对稳定性、几何正确性、库兼容性与易用性进行了大量改进，主要版本演进如下：")
    S.append(make_table([
        ["版本", "主要改进内容"],
        ["V1.7.0", "新增卡套系列构件 14 套（358 档规格）；统一四档预览图命名与样式；新增体检修复命令 PYCHECK；注册流程改为同步执行并回读校验；补齐阀门执行机构字段。"],
        ["V1.7.1", "清理脚本中未转义的尖括号与 & 文案；PYCHECK 新增 XML 合法性与映射编码校验；补齐双拆库 640 尺寸图；统一等级库元件库引用。"],
        ["V1.7.2", "部署子目录统一为纯英文 p3d_*，从根本上避免 Plant 3D 2026 写出 GBK 映射乱码；增加自动无损迁移旧中文目录；插件内置离线用户手册。"],
        ["V1.7.3", "新增槽式电缆桥架库与国标 PVC 库；等级库挂载加入内存、XML 与项目配置三重去重；新增保守缓存清理命令；新增管转桥架命令；重写双端离线手册。"],
        ["V1.6.4–V1.6.7", "修复多个管件穿模与端口朝向问题；统一对夹阀门端型；补齐螺栓组与 Valve 表结构；新增部署快照与还原部署命令；缩略图改走 CPU 软件光栅避免白屏。"],
    ], [95, W - 95], font_size=9))

    # ------------------------- 附录 -------------------------
    h1("附录 A  命令速查表")
    S.append(make_table([
        ["类别", "命令 / 入口", "作用"],
        ["插件命令", "PYDEPLOY / PYCHECK / PYCLEANCACHE / PYROLLBACK", "部署、体检修复、清理缓存、还原部署"],
        ["插件命令", "PYPAD / PYBATCH / PYBATCH_RUN", "单件脚本调试、交互式批量测试、无人值守批量测试"],
        ["插件命令", "PYEQCREATE / PYEQEDIT / PYTRAYCONV", "创建设备、编辑设备、管转桥架"],
        ["插件命令", "PYLANG / PYMANUAL / PYABOUT", "语言切换、打开离线手册、查看关于信息"],
        ["桌面端", "python plant3d_manifold/main.py [SCRIPT_OR_DIR]", "启动独立桌面工作台并定位构件"],
        ["桌面端", "main.py --render-preview <SCRIPT> --output-dir <DIR>", "命令行离屏渲染轴测预览图"],
        ["Web 端", "npm start / npm run sync --prefix web", "启动 Web 工作台服务器 / 同步构件资产与清单"],
        ["测试与验证", "python -m unittest discover -s tests -p \"test_*.py\"", "运行单元测试与兼容性回归套件"],
        ["测试与验证", "python tools/auto_validate/manifold_suite.py --output-dir <DIR>", "全自动离线建模回归与出图"],
    ], [80, 230, W - 310], font_size=8.5))

    h1("附录 B  主要目录结构")
    code("P3dPyPad/\n"
         "  src/P3dPyPad/          AutoCAD 插件 C#/WPF 源码\n"
         "    App/                 PluginApplication、RibbonSetup\n"
         "    Core/                脚本解析执行、部署服务、设备桥接、脚本注册、快照等\n"
         "    Views/               脚本测试、批量测试、设备管理、更新提示窗口\n"
         "    Resources/           离线用户手册与界面资源\n"
         "  plant3d_manifold/      独立桌面工作台 Python 源码\n"
         "    core/                几何后端、数学与建模会话\n"
         "    primitives/          Plant 3D 原生图元对齐实现\n"
         "    catalog/             元件库、等级库、设备发布与预览管理\n"
         "    gui/                 PySide6 界面页面与三维视口\n"
         "    renderer/            B-Rep 网格化与离屏渲染\n"
         "    runner/              脚本沙箱执行与可视化检查\n"
         "  web/                   WebAssembly 三维工作台\n"
         "    src/                 脚本转译器、几何内核封装、界面与出图\n"
         "    public/              静态资源与构件资产副本\n"
         "  pyscripts/             594 套参数化构件脚本、CSV 与四档预览图\n"
         "  installer/             安装包与发布脚本\n"
         "  tools/                 构建、校验与回归工具\n"
         "  docs/                  用户手册、使用说明与发布记录\n")
    h1("附录 C  部署与运行检查清单")
    p("（以下为部署与运行检查清单，供实施与验收时逐项核对：）")
    checklist = [
        "已关闭 AutoCAD Plant 3D 与 Spec Editor，插件安装包安装完成且无报错。",
        "已确认 AutoCAD Plant 3D 版本在 2019–2027 支持范围内，运行环境满足 .NET 要求。",
        "插件安装后 Ribbon 中出现“参数化构件”选项卡及全部功能按钮。",
        "已在项目管理器中打开目标项目，并执行过一次 PYDEPLOY 一键部署。",
        "部署汇总报告显示脚本拷贝、脚本注册、设备注册、元件库拷贝与等级库导入均成功。",
        "已完全退出并重新打开 AutoCAD Plant 3D 与 Spec Editor。",
        "工具选项板与设备库中能够检索到扩展构件，且缩略图显示正常。",
        "Spec Editor 中打开构件时可看到 640 尺寸图与尺寸参数。",
        "PYPAD 单件脚本测试可按 F5 正常生成与热更新三维实体。",
        "PYBATCH 批量测试报告成功数量与预期一致，失败项均有明确异常堆栈。",
        "如遇显示异常，已依次尝试 PYCHECK、PYCLEANCACHE 并重启宿主程序。",
        "独立桌面工作台与 WebAssembly 工作台可正常打开并渲染示例构件。",
        "部署快照已生成，必要时可通过 PYROLLBACK 还原部署前状态。",
        "离线索引页 pyscripts/index.html 可在浏览器中正常检索构件与规格。",
    ]
    for idx, item in enumerate(checklist, start=1):
        p(f"{idx}. {item}", style=BODY)
    p("本用户手册中的命令、目录、字段与版本信息均与软件实际实现保持一致；软件后续升级时，将同步更新本手册并随安装包提供最新离线版本。")
    p("（全文完）")

    return S


def build_doc_pdf(out_path: Path):
    doc = ManualDoc(str(out_path))
    doc.title = f"{HEADER_FULL} 用户手册"
    doc.author = "P3dPyPad"
    doc.build(manual_story())
    print(f"[文档  ] 输出 {out_path}")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_source_pdf(OUT_DIR / f"P3dPyPad_V1.0_源程序鉴别材料.pdf")
    build_doc_pdf(OUT_DIR / f"P3dPyPad_V1.0_文档鉴别材料_用户手册.pdf")


if __name__ == "__main__":
    main()

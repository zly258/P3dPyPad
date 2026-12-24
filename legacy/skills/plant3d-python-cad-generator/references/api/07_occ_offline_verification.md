# 07 · `plant3d_occ` 离线核验链路（沙箱 / 判定 / 出图 / 打包）

本分册是**判定口径的唯一权威**。`skills/` 里的规范、模板、铁律都按这里的实现口径写；
文档与代码冲突时，以 `plant3d_occ/` 的源码为准。

适用范围：**不需要 AutoCAD**。装了 `cadquery-ocp-novtk==8.0.1.1.0`（`pip install cadquery-ocp-novtk`，无 VTK；完整 `cadquery-ocp` 亦可）+ `numpy` + `Pillow` 就能跑几何与校验；
装了 `PySide6` 才能跑 GUI（`main.py` 的界面）。

```
plant3d_occ/
├── primitives/      原生体素 + var_basic 子函数（与 Plant 3D 对齐的语义层）
├── core/            OccBody（链式 API）、OccSession（端口/握点/尺寸）、布尔与有效性判定
├── runner/sandbox.py 脱离 AutoCAD 执行脚本（py2.7 兼容垫片）
├── catalog/vendor_store.py 原厂构件 zip 仓库（唯一真源，按需取源码/执行 + 磁盘缓存物化）
├── catalog/model.py  脚本元数据解析（@activate/@group/@param、CSV、域分类）
├── catalog/validate.py 发布判定
├── catalog/preview.py  外形图 / 轴测标注图渲染
├── catalog/publish.py  .acat / .peqx 打包
└── renderer/        离屏查看器、HLR、多视图合成
```

> 原厂构件（2930 个 A 级）的源码真源是 `plant3d_occ/vendor_libs/vendor_py311.zip`
> （仿 Plant 3D 的 `variants.zip`），不在磁盘上铺开散文件。
> 取用方式见 `09_vendor_zip_store.md`。

---

## 一、沙箱执行

```python
from plant3d_occ.runner.sandbox import run_script_in_sandbox

session, entry_name, shapes = run_script_in_sandbox(path, kwargs=None)
#   kwargs：覆盖脚本默认值的参数字典，如 {"D": 168.3, "H": 1200.0}
```

- 返回的 `shapes` 是 `ColoredShape` 列表（`session.get_final_shapes()` 为每个裸 `TopoDS_Shape` 附加 `.color` 属性并代理其他属性访问；取裸形状用 `getattr(sh, "shape", sh)`）。
- 沙箱会做三件兼容处理，所以**同一份脚本能同时跑在 Plant 3D（Python 2.7）和这里的 Python 3**：
  1. `reload(sys)` / `sys.setdefaultencoding('utf-8')` 被安全改写为 no-op；
  2. `varmain.primitiv` / `varmain.custom` / `varmain.var_basic` / `varmain.divsub.*` / `aqa.math` / `pyvariant` 按真机口径严格拆分导出：
     - `varmain.primitiv` 与 `pyvariant` 按 `PnP3dACPUtilsRX.arx` 原生导出表导出 `BOX/CUBE/CYLINDER/CONE/TORUS/HALFSPHERE/ARC3D/ARC3D2/ARC3DS/ELLIPSE/LOFT/SPHERESEGMENT/ELLIPSOIDHEAD*/TORISPHERICHEAD*/PYRAMID/ROUNDRECT/ROUNDRECTA`（及 `PIPE`/常量），**不含** `SPHERE`/`CORNERBOX` 与 `EXTRUSION`/`ROTATIONBODY`/`HEXPRISM`；
     - `varmain.var_basic` 导出上述全部 + `SPHERE`/`CORNERBOX`（`LOFT` 已在 primitiv 原生表）+ `var_basic` 子函数 + `aqa.math`（离线专用 `HEXPRISM`/`EXTRUSION` 绝不注入沙箱）；
     - 独立预览脚本 `standalone_occ_preview.py` 同样遵循此拆分且不再向全局命名空间预注入体素，确保缺少 `from varmain.var_basic import *` 的脚本（如 `YOULI_VALVE_BALL_Q61F_16S.py`）在离线阶段就能提前暴露 `NameError`；
  3. `@activate` / `@group` / `@param` / `@enum` 的逆序栈语义被复刻，所以装饰器顺序与空行规则照旧生效。
- 脚本里出现未实现的系统模块时会抛 `ImportError`——这是**脚本依赖了本机没有的原厂子模块**的信号，不是几何错误。

`OccSession` 上可直接读的核验数据：

| 属性 | 内容 |
| :--- | :--- |
| `session.ports` | `[{"point": (x,y,z), "dir": (x,y,z)}, ...]`，来自 `s.setPoint` |
| `session.grips` | `[{"name", "pt1", "pt2", "ext_dir"?, "style"?}, ...]`，来自 `s.setLinearDimension` |
| `session.get_final_shapes()` | 合并共面后的最终实体（已做 `ShapeUpgrade_UnifySameDomain`，且**只在结果有效时**才采用） |

---

## 二、发布判定 `catalog/validate.py`

```bash
python -m plant3d_occ.catalog.validate <脚本或目录> [--params D=168.3 H=1200] [--json]
```

```python
from plant3d_occ.catalog import validate
result = validate.validate_script(path)      # dict
result["ok"]        # bool：issues 为空才为 True
result["issues"]    # 致命问题（必须修）
result["warnings"]  # 提示（允许通过）
result["solids"]    # 实体个数
result["ports"]     # 端口个数
result["bbox"]      # [xmin, ymin, zmin, xmax, ymax, zmax]
result["entry"]     # 入口函数名
```

判定顺序（任一条不过即 `ok=False`，后面的检查不再有意义）：

| # | 判定 | 口径 | 不合格文案 |
| :--- | :--- | :--- | :--- |
| 1 | 可发布 | `model.inspect_script` 不报错、没有 `skip_reason`（最常见原因：**缺同名 CSV**、缺 `@activate`、缺 `Group`） | `不可发布：没有同名 CSV` |
| 2 | 能跑 | 沙箱不抛异常 | `运行失败：…` |
| 3 | 有实体 | `shapes` 非空、实体里至少 1 个 `TopoDS_SOLID` | `没有产出任何实体` / `实体里没有有效的 SOLID` |
| 4 | **无悬空** | 多实体时按包围盒间距判定：任一实体与其余**全部**实体间距 `> FLOATING_GAP(2.0 mm)` → 悬空（issue）；全部 `≤ 2 mm` → 相切焊合（warning） | `有 N 个实体悬空（与其余实体间距 > 2.0 mm…）` |
| 5 | 有端口 | `s.setPoint` 至少 1 个。这是几何端口，**不是** `PartPort` 行数；S1 不进 `PartPort`，见 `06_ports_and_interactive_grips.md` §2.0 | `没有注册端口（s.setPoint），Plant 3D 里接不上管道` |
| 6 | 包围盒可用 | 非空、有限、三个方向厚度 `> 0` | `包围盒为空` / `包围盒…退化（厚度为 0）` |
| 7 | 端口位置 | 管件/阀门/仪表：端口点必须在包围盒内（容差 `PORT_TOLERANCE = 1.0 mm`）；支吊架：只校验"别超过包围盒对角线" | `端口 N 在 (…) 落在包围盒…之外` |

> **不要用"实体数 = 1"当判据**。OCC 在内核层面无法把相切面融成单实体（螺母端面贴钢板、
> 衬板与管壁相切都属此类），这类焊合件外形正确，只出 warning。真正的缺陷是**间距 > 2 mm 的悬空**。

---

## 三、外形与标注出图 `catalog/preview.py`

```bash
# 命令行
python -m plant3d_occ --render-preview <脚本> --output-dir out/
# stdout 输出 JSON：{"ok": true, "paths": {"640": "...", "200": "...", ...}}
```

```python
from plant3d_occ.catalog import preview
from plant3d_occ.catalog.model import inspect_script, needs_dimension_annotation

display = preview.open_offscreen_display()                  # 离屏软件光栅器（OCP + core.backend.Viewer3d）
job = inspect_script(script_path)
paths = preview.render_custom_script_previews(               # 4 档: 640 HLR 标注 + 32/64/200 着色带边线
    display, shapes, out_dir, stem,
    session=session, params_meta=params_meta, call_values=call_values,
    annotate=True)
preview.render_exact_hlr_family_pngs(                        # 精确消隐线（HLRBRep_Algo）
    shapes, {1200: os.path.join(out_dir, stem + "_dim.png")},
    session=session, params_meta=params_meta, call_values=call_values)
preview.close_display(display)
```

| 输出 | 内容 | 用途 |
| :--- | :--- | :--- |
| `<stem>_640.png` | **640×640 HLR 消隐线 + 参数名标注**（白底黑线，2× 超采样） | 发布主图 / 尺寸核对 |
| `<stem>_200.png` | 200×200 **着色带边线**（白底、默认灰面或按 `setColor(ACI)` 逐体着色、黑边、RGB 无 alpha） | 元件库缩略图 |
| `<stem>_64.png` / `<stem>_32.png` | 64 / 32 着色带边线缩略图 | 发布缩略图 |

**四档命名是硬规范**：与脚本同目录、后缀就是尺寸（`_32/_64/_200/_640`），固定 4 张；
`_640` 是 HLR 标注图，`_32/_64/_200` 是着色带边线；**禁止**旧命名 `_iso.png` / `_hd.png`，**禁止** `previews/` 子目录；
全部 RGB（无透明）、2× 超采样 + LANCZOS（无锯齿）。批量/单张出图都走 `render_custom_script_previews(..., annotate=True)`。

**标注来源**（决定"标注完不完整"）：

1. 脚本自己注册的 `s.setLinearDimension(name, pt1, pt2)` —— 优先级最高，标签就是参数名；
2. 若没有注册 `D`/`D_VESSEL`/`D_CASE`，自动在 0 号端口处补一个管径尺寸；
3. 不再按包围盒合成 `总长`/`总宽`/`总高` 等概括尺寸；没有真实参数注册时不补标注。

`params_meta` / `call_values` 传 `model.inspect_script(path)` 的 `params_meta` 与 `sizes[0]["call"]`；
标注标签只显示真实参数名，不显示具体数值。**文字字体中文优先**（微软雅黑/黑体/宋体），
Arial 没有中文字形会把中文标签渲染成方框。

### 离屏渲染白屏防御（源自 `adb3ff4` / `efd4d7f`）

- **错误症状**：独立 GUI 无窗口子进程批量发布多个构件时，`_32` / `_64` / `_200` 缩略图输出纯白或仅带 1px 窗口黑边（单件发布正常、批量失败、`_640` 正常）。
- **根因**：无窗口子进程复用原生 OCCT OpenGL `Viewer3d` 时 FBO 未激活导致抓图全白；原空白检测未裁掉外圈边框，1px 窗口黑边导致误判为“非空白”而逃逸回退。
- **正确做法**：
  1. **原生 OCP OpenGL 视口 + 软件光栅器双路径**：
     - 桌面 GUI（`gui/ocp_viewer.py`）使用普通 `QWidget`（禁止 `QOpenGLWidget`）+ `Aspect_NeutralWindow` + `PyCapsule(int(winId()))`（Linux X11 自动回退 `int`）+ `OpenGl_GraphicDriver`，默认启用正交投影、MSAA、左下角 `TriedronDisplay(..., V3d_ZBUFFER)`（无 ViewCube）与 `QTimer(0)` 合帧调度，解决软件光栅拖动卡顿；OpenGL 不可用或设 `P3DPYPAD_FORCE_SOFTWARE_VIEWER=1` 时自动切回带左下角 XYZ 指示器的 `FallbackQtViewer3d`。可用 `PYTHONPATH=legacy python -m plant3d_occ --check-native-viewer --output-dir out/` 自检原生视口出图。
     - 批量离屏出图 `open_offscreen_display(prefer_native=False)` 默认保持纯 CPU 软件光栅器（`core.backend.Viewer3d`）与 `OCP.HLRBRep` 消隐线以保无窗口子进程稳定；传入 `prefer_native=True` 或设 `P3DPYPAD_NATIVE_OFFSCREEN=1` 时优先走原生 OCP OpenGL 离屏视口，失败自动回退；
  2. **空白检测裁掉外圈 6px 边框**：`_is_blank_preview_image()` 在 `h >= 24 and w >= 24` 时先裁掉 `margin = min(6, h // 8, w // 8)` 边框，再以非白像素占比 `< 0.002` 或标准差 `< 1.5` 判空；若原生视口抓出空白图，自动由 `_open_software_offscreen_display()` 回退软件光栅器重绘；
  3. **单张与批量同管线**：单张出图与批量发布统一走 `open_offscreen_display` + `grab_family_pngs`，避免两套渲染路径行为漂移。

### 实体着色 `setColor(ACI)` 语义与渲染口径

- **API 语义（`core/color.py` + `core/body.py`）**：严格对齐 Plant 3D 真机——`body.setColor(aci)` / `SetColor(aci)` 仅接受单个整数 ACI 索引（`1..255` 转换为归一化 `(r, g, b)`；`0`/`256` 或越界表示 ByBlock/ByLayer，返回 `None` 不着色）；传入 `float`/`str`/`tuple`/`bool`、多参数或 0 参数一律抛 `TypeError`。`clone()` 保留颜色；`uniteWith(other)` 在自身无色时继承 `other.color`。
- **多色构件建议**：每个独立实体独立着色；若需多色外观（如阀体 + 执行机构），请保留各色部件为独立实体（两两间距 `≤ 2 mm` 满足焊合口径），避免 `uniteWith` 吞并颜色。
- **渲染一致性**：
  - GUI 原生 OpenGL 视口（`gui/ocp_viewer.py`）、软件回退视口（`core/backend.py`）、预览 `_32/_64/_200.png`（`catalog/preview.py`）、四视图离屏渲染（`renderer/offscreen.py`）与独立脚本 `standalone_occ_preview.py` 均按实体 `color` 逐体着色，未设色实体保持默认钢灰；
  - `_640.png` 为 HLR 工程消隐线 + 参数标注图，始终保持白底黑线，不填充实体颜色。

### 渲染去共面拼缝与离线零布尔拉伸原语（Round 7）

- **渲染去共面拼缝**：`core/backend.py::_mesh_from_shape` 与 `catalog/preview.py`（HLR 与着色路径）在取边/投射前均在副本上执行 `ShapeUpgrade_UnifySameDomain`，并按相邻面二面角（`≤ ~1.5°` 视为共面内部边）过滤拼缝边；`core/session.py::_unify_if_valid` 在首次 unify 无效时自动以 `ShapeFix_Shape` 修复后再重试 unify。即使直接渲染未合并的 32 面 union 六棱柱，也不会出现对角三角线。
- **离线零布尔拉伸原语**：`plant3d_occ.primitives` 提供 `HEXPRISM(s, AF=30.0, H=20.0)` 与 `EXTRUSION(s, points, H=20.0)`（OCP `MakePolygon -> MakeFace -> MakePrism`，零布尔 8 面 36 边，耗时 ~0.33 ms vs 布尔 ~27.6 ms），**仅限 legacy 离线 Python API 使用，绝不注入沙箱**；真机脚本请用 3×`BOX` `intersectWith`（见 `00_templates_index.md`）。

---

## 四、CSV 尺寸表与元数据解析 `catalog/model.py`

```python
from plant3d_occ.catalog.model import inspect_script
job = inspect_script(path)
```

关键字段：

| 字段 | 说明 |
| :--- | :--- |
| `stem` / `group` / `domain` | 脚本名、`@activate(Group=)`、域（`piping` / `support` / `instrumentation` / `equipment`） |
| `tooltip_short` / `tooltip_long` | `@activate` 里的短名与长描述（**peqx 的 DisplayName 取这里**） |
| `ports` / `length_unit` / `first_port_endtypes` | 端口数、单位、首端口端部类型 |
| `params` / `params_meta` | 参数表与带 `tooltip`/`tooltip_long`/`ask4dist`/`group` 的元数据，供属性面板与 `s.setLinearDimension` 对齐 |
| `sizes` | CSV 规格行：`[{"name": "DN100_…", "call": {...}}, ...]` |
| `csv_path` / `skip_reason` | 同名 CSV 路径；缺 CSV 时 `skip_reason` 为 `没有同名 CSV` |

**同名 CSV 规范**：`<脚本名>.csv`，UTF-8（无 BOM），首行表头，**首列固定 `预设名`**，
其余列名与脚本参数名逐一对应；额外列（如 `DN`）会被当作透传参数，脚本用 `**kw` 吞掉即可。

### IsoSymbol / SKEY 白名单与端型后缀（源自 `88d54c5` & `model.py::normalize_iso_symbol`）

- **操作顺序**：**先查 Plant 3D 2026 官方 `IsoSkeyAcadBlockMap.xml`**（本仓库同步维护在 `model.py` 的 `_OFFICIAL_EXACT_SKEYS` 与 `_OFFICIAL_PREFIX2_SKEYS`）→ 确定合法 `TYPE` 与类别前缀 → 按端型拼两字母后缀 → 交由 `normalize_iso_symbol(pnp_class, iso, skey, stem, end_type)` 归一化。不在白名单中的 SKEY 在 ISO 轴测图中一律渲染为通用方块。
- **端型后缀映射（`_END_TO_SKEY_SUFFIX`）**：`BV / BW / PL → BW`、`SW → SW`、`TH / THDM / THDF / SC → SC`、`FL / WF → FL`、`CL / GR → CL`（未命中默认 `BW`）。
- **白名单构成**：
  - **精确 SKEY（无通配）**：`KABW/KASC/KASW/KAGL/KAPF/KACL/KAGF`、`WTBW/SKSW`、`FLWN/FLSO/FLSW/FLBL/FLSE/FLSC/FLCL/FLFL/FLGM`、`GASK`、`COSC`、`OP/PR/PL/SB`、`IDFL/ITFL`、`SUPP/01HG/ANCH/GUID/SPRG/CLVT/CLMP/DUCK/HANG/SKID/PSIG` 等；
  - **两字母前缀通配（4 字符 `XX??`）**：`EL/EB/ER/PB/BE/MI/EU/BU`、`TE/TY/BT/CR`、`RC/RE/CS/RB`、`CO/UN/LA/NI/TH`、`FI/FA/TI/EX`、`V3/V4/AV/VB/VY/CK/VC/VD/VT/VV/CV/VS/VG/VN/VP/VR/RV`、`ID/II` 等；
  - **历史错误与杜撰黑名单（必出通用方块）**：`TYPE=BEND,SKEY=BEBW`（用于弯头，应为 `TYPE=ELBOW,SKEY=ELBW`）、`TYPE=REDUCER-CONCENTRIC,SKEY=REBW`（应为 `SKEY=RCBW`）、`TYPE=CAP,SKEY=CPBW`（应为 `SKEY=KABW`）、`TYPE=INSTRUMENT,SKEY=INST`（应为 `SKEY=IIFL` 等），以及杜撰 SKEY `INST/SPCL/WOBW/CPSW/FLLJ/FLTH/PLTH/ACTU`。

| 构件类别 | 合法 `TYPE` | 合法 `SKEY`（`<端>` 取上表后缀） | 关键归一化规则与易错点 |
| :--- | :--- | :--- | :--- |
| 弯头 / 弯管 | `ELBOW` / `BEND` | `EL<端>`、`ER<端>`（变径）、`EU<端>`（180°）、`MI<端>`（虾米腰）；仅 `BEND_*` 用 `TYPE=BEND,SKEY=BE<端>` | 弯头不得误写 `TYPE=BEND,SKEY=BEBW` |
| 三通 / 四通 | `TEE` / `CROSS` | `TE<端>` / `CR<端>` | 随端型自动补 `BW/SW/SC/FL` |
| 大小头 / 异径短节 | `REDUCER-CONCENTRIC` / `REDUCER-ECCENTRIC` | 同心 `RC<端>`、偏心 `RE<端>`、异径短节 `CS<端>` | 同心大小头禁止写 `REBW` |
| 管帽 / 丝堵 / 翻边 | `CAP` / `PLUG` / `FLANGE` | 管帽 `KABW/KASW/KASC/KACL`；丝堵 `TYPE=PLUG,SKEY=PL`；翻边短节 `TYPE=FLANGE,SKEY=FLSE` | 管帽禁止写 `CPBW`；丝堵禁止写 `PLTH` |
| 法兰 | `FLANGE` | `FLWN`（对焊）、`FLSO`（平焊）、`FLSW`（承插）、`FLSE`（松套/翻边）、`FLSC`（螺纹）、`FLCL`（卡箍） | 禁止杜撰 `FLLJ` / `FLTH` |
| 盲板 | `FLANGE-BLIND` | `FLBL`；8 字盲板（`SPECTACLE`/`FIG8`）用 `SB` | `TYPE` 必须为 `FLANGE-BLIND` |
| 支管座（Olet） | `OLET` | `WTBW`、`SKSW`、`THSC`；斜支管座 `LA<端>`、短节支管座 `NI<端>` | 禁止杜撰 `WOBW/EOBW/NOBW/SWBW/BOST` |
| 管箍 / 活接头 / 沟槽卡箍 | `COUPLING` / `CLAMP` | 管箍 `CO<端>`（螺纹 `COSC`）、活接头 `UN<端>`；沟槽卡箍 `TYPE=CLAMP,SKEY=CLMP` | 禁止杜撰 `CPSW` |
| 垫片 | `GASKET` | `GASK` | 严禁挂在 `TYPE=FLANGE` 下 |
| 螺栓组 | `BOLT` | **无 `SKEY`**（仅 `TYPE=BOLT`） | 不可误把含 `BOLT` 的支吊架归入此类 |
| 支吊架 | `SUPPORT` | `SPRG`（弹簧）、`HANG`（吊架）、`GUID`（导向）、`ANCH`（固定/限位/`UBOLT`/`CLAMP`）、`DUCK`（耳轴/假管腿）、`SKID`（默认滑动管托） | **必须优先独立分类**：防止 `UBOLT` 因含 `BOLT` 字样被误判成紧固件 |
| 仪表 / 在线特殊件 / 阀门 | `INSTRUMENT` / `INSTRUMENT-DIAL` / `FILTER` / `TRAP` / `MISC-COMPONENT` / `VALVE` | 在线仪表 `II<端>`、表盘/变送器 `IDFL`/`IDSC`；过滤器 `FI<端>`、疏水阀 `TI<端>`、膨胀节 `EX<端>`、孔板 `OP`、爆破片 `PR`；阀门 `VY/VC/VB/VD/VN/VG/VT/V3/V4/RV/VV` + `<端>` | 禁止写 `INST`/`SPCL`/`ACTU`；执行机构归 `TYPE=VALVE,SKEY=VVFL` |

### CSV 与等级库数据完整性体检（源自 `6d03db4` / `1675977` / `e98c65b` / `72fb1ff` / `88d54c5`）

发布前逐项核对以下 6 项，避免“脚本能跑但入库/出图数据残缺”：

| # | 检查项 | 判定标准 / 执行口径 | 缺失后果 |
| :--- | :--- | :--- | :--- |
| 1 | **列名对齐脚本参数** | 首列固定 `预设名`；所有必填 `@param`（`LENGTH/LENGTH0/ANGLE/INT/BOOL/ENUM`）均在表头存在；额外元数据列靠脚本 `**kw` 透传 | `inspect_script` 拒发（`CSV 缺少参数: ...`），或执行报 `unexpected keyword argument` |
| 2 | **逐列非空率与首行默认** | 每个必填参数列非空率 100%（禁止整列空白）；首行默认预设与脚本 `def` 默认值一致 | 单行空值被 `_build_size` 抛 `参数 X 为空` 跳过；整列空白或退化使所有规格行落回同一硬编码默认 |
| 3 | **表头合法与尺寸单调** | 通过 `_validate_csv_table`：无空列名、无重复列、`DN` 递增、`D > 0` 且无 `D_FL < D` 尺寸倒挂 | 写盘校验报错，或生成法兰/管体尺寸倒挂穿模 |
| 4 | **边界行与基准端口回归** | 首行、末行、最小与最大边界行均能生成有效实体；设备脚本不可 `Ports="0"` 且至少注册 1 个 `s.setPoint`（`72fb1ff` 补齐 5 个设备基准端口） | 极端管径退化崩溃，或设备因 0 端口在发布/接管时失败 |
| 5 | **`varmain` / `math` 导入完整** | 调用六角螺母/型钢/数学函数时显式导入 `from varmain.divsub.cnut6_001 import *`、`cste_l`、`cste_u`、`import math`（`e98c65b` 修复 7 个脚本） | `PLANTREGISTERCUSTOMSCRIPTS` 注册或沙箱执行直接报 `NameError` |
| 6 | **donor 表与 `_PNP` 视图存在性** | 新建 `.pspc` 优先从公制标准模板构建；建/改 `Valve`/`Support` 等子类表后必须调 `_ensure_pnp_view` 补 `<表名>_PNP` 视图，并用 `validate_spec_catalog_links()` 核对 `CatalogId`/`CatalogPartFamilyId` | donor 为纯管道等级时整类阀门/支吊架在工具选项板消失（只剩 Pipe），或 Spec Editor 报 `no such table` / 重复挂载 |

---

## 五、打包：`.acat`（构件）与 `.peqx`（设备）

```python
from plant3d_occ.catalog.publish import publish_scripts
publish_scripts(paths, content_dir=…, validate=True, auto_generate_sizes=True,
                equipment_type=("Pump", "HorizontalCentrifugalPump"))   # 仅对设备生效
```

### 构件（`Group` 非 `Equipment`）→ `CustomScripts/`
| 产物 | 作用 |
| :--- | :--- |
| `<stem>.py`（+ `.pyc`） | 脚本本体，Plant 3D 编译后加载 |
| `<stem>.xml` | `ArrayOfScript` 参数声明（`LDesId`/`SDesId` 是**本地化键**，取值范围就是脚本名，显示文本来自脚本 `@activate`） |
| `<stem>_200/640.png` 等 | 缩略图与标注示意图 |
| `variants.map` | 脚本名 → `\CustomScripts\<stem>.py` 的注册表 |
| `ScriptGroup.xml` | 分组菜单归属 |

### 设备 `Group="Equipment"` → `CPak Common\equipment\<stem>.peqx`
`.peqx` 是 zip，内部固定结构：

```
[Content_Types].xml
_rels/.rels                          EquipmentType 关系 + 预览图关系
content/EquipmentType.xml            Name / Type=C / PartType / PartSubType / GUID
preview/<name>.png                   200×200 参数示意图（可缺）
```

硬约束（漏了 Plant 3D 设备菜单里就看不到）：

- `EquipmentType/@Name` **必须等于脚本名**（不含 `.py`）；
- `@Type="C"`（完全脚本定义）；
- `@GUID` 按脚本名做 `uuid5`，同脚本可重复生成且不变；
- `@PartType` / `@PartSubType` 必须取自自带模板出现过的组合。

`PartType / PartSubType` 合法组合（`catalog/equipment.py` 的 `EQUIPMENT_TYPES` / `EQUIPMENT_TYPE_CHOICES`）：

| 设备 | PartType | PartSubType |
| :--- | :--- | :--- |
| 通用设备 | `GlobalEquipment` | `GeneralVessel` |
| 容器 | `Vessel` | `GeneralVessel` |
| 储罐（立式/卧式） | `Tank` | `VerticalVessel` / `GeneralVessel` |
| 离心泵 | `Pump` | `HorizontalCentrifugalPump` |
| 立式管道泵 | `Pump` | `VerticalInlinePump` |
| 潜污泵 | `Pump` | `CentrifugalSumpPump` |
| 管壳式换热器 | `HeatExchanger` | `ShellTubeHeatExchanger` |
| 板式换热器 | `HeatExchanger` | `PlateAndFrameExchanger` |
| 加热炉 | `Heater` | `FiredHeater` |
| 过滤器 | `StrainerEquipment` | `General` |

参数类型映射：`LENGTH→d`、`LENGTH0→d0`、`ANGLE→a`、`INT→r`、`BOOL→b`、`STRING→跳过`（脚本内仍生效）。

### 元数据解析、设备包与等级库发布的八个防错坑（已修，勿回退）

1. **`@activate` 括号**：`TooltipShort="… (GB/T 151 BEM)"` 里的 `)` 曾让 `[^)]*` 正则提前截断，
   导致脚本发布名退化成脚本名。现行实现 `model.activate_body()` 按**引号状态**扫描括号，
   文本里带括号是合法的，不要删。
2. **`TooltipShort` / `TooltipLong` 缺一**：属性面板参数名旁会空白，`.peqx` 描述会退化成脚本名。
   两者都要写。
3. **Unicode `u"..."` 前缀解析**：Python 2.7 脚本中中文字符串通常带有 `u` 前缀（`TooltipShort=u"..."`）。
   元数据解析正则必须显式包含 `[uU]?["\']`，严禁只写 `["\']`，否则会导致整段中文短描述提取失败。
4. **设备包 `.peqx` 的 SubType 与 Nozzles 约束**：
   - 根节点必须包含 `SubType="H"` 或 `SubType="V"`，否则 `_PLANTEQUIPMENTMODIFY` 报“选择无效”；
   - `Type="C"` 的 `<Nozzles>` 必须**非空且无 LOC**：带 `Name="LOC"`（Type="List"）会因脚本设备没有基本体列表而抛 `NullReferenceException`；完全空的 `<Nozzles/>`（仅 Type=F 模板合法）会让 MODIFY 选择校验失败报“选择无效”。正确做法是按脚本 `Ports` 数量生成官方 SumpPump 风格的 `NozzleInfo`（`PortName="SN"` + `PortIndex="N"` + 引用脚本直径参数的 `.` 前缀只读参数 + `.SizeRecordId`），严禁 LOC；
   - `EquipmentType/@Name` 保持纯 ASCII，而 `<DisplayName>` 与 `<Tooltip>` 全面支持 UTF-8 中文显示。
5. **`STRING` 参数严禁写入 `ContentGeometryParamDefinition`（源自 `1260845`）**：
   - **错误症状**：自建元件库发布后，在 Spec Editor 中点击含 `@param(ID=STRING)` 的阀门族即崩溃，且零件特性/尺寸特性全空。
   - **根因**：`ContentGeometryParamDefinition` 只接受数值/布尔/枚举；若把 `STRING` 参数写成未加引号的裸标识符（如 `ID=BUTTERFLY_VALVE_HANDLE`），Spec Editor 解析即失败。
   - **正确写法**：`plant3d_occ/catalog/model.py::_build_size` 跳过 `typ == "STRING"`，不写入参数串，仅保留脚本函数签名里的默认值生效。
6. **新建等级库必须补 `<表名>_PNP` 视图并校验 `CatalogId`（源自 `1675977` & `6d03db4`）**：
   - **错误症状**：新建 `.pspc` 等级库加入阀门后，Plant 3D 工具选项板与 Spec Editor 仅显示 Pipe，整类阀门消失。
   - **根因**：`create_project_spec` 所抄 donor 可能是无 `Valve` 表的纯管道等级（如 `100HC01.pspc`）；只建 `Valve` 物理表而不建 `Valve_PNP` 视图，PnPDataAccess 查询 `<PnPClassName>_PNP` 会报 `no such table`。
   - **正确写法**：`add_catalog_item_to_spec` 建表或加列后必须调用 `_ensure_pnp_view(spec_con, tbl_name, force_recreate=created_tbl)`；从公制标准等级库模板构建 `.pspc` 并在打包前跑 `validate_spec_catalog_links()` 确认 `CatalogId`/`CatalogPartFamilyId` 与同包 `.pcat` 一致。
7. **`.pcat`（17 列）与 `.pspc`（23 列）的 `Valve` 表列数差异（源自 `adb3ff4`）**：
   - **错误症状**：在 Plant 3D 2026 Spec Editor 中打开自建 `.pcat` 元件库时，全部 Valve 族被隐藏（仅能看到少量仪表调节阀）。
   - **根因**：原厂 `.pcat` 的 `Valve` 表只有 **17 列**（`_VALVE_CATALOG_SQL`），而 `.pspc` 有 **23 列**（`_VALVE_SQL`，多出 `ValveCode/Normally/Failure/EndConnections/Number/Code` 6 个等级专有列）；若按 23 列在 `.pcat` 建表，物理表列与该库 `PnPProperties` 不一致，Spec Editor 会静默过滤。
   - **正确写法**：`store.py::_ensure_chain` 建表/加列前先查 `_pnp_properties(con, "Valve")`，按当前库是否声明 `"ValveCode"` 选择 `_VALVE_SQL` 或 `_VALVE_CATALOG_SQL`；且 `RepositoryDescriptor` 的 `ContentType` 设为 `"Standard"`、清理 `ComponentDesignation='Custom'`。
8. **`CatalogId` 链接门禁与拆库一致性（源自 `1260845`）**：
   - **错误症状**：Spec Editor 打开等级库时整类阀门消失，或点击零件后零件特性/尺寸特性全空。
   - **根因**：除 `STRING` 参数写入 `ContentGeometryParamDefinition` 外，拆库（如拆分为管道管件库 + 阀门库）后等级库的 `CatalogId` 仍指向旧单库或缺失 `.pcat`，导致 `CatalogPartFamilyId` 链接断裂。
   - **正确写法**：打包前强制执行 `validate_spec_catalog_links()` 门禁，校验 `.pspc` 中每个 `CatalogId` 在同包 `CPak Common` 均存在同名 `.pcat` 且每个 `CatalogPartFamilyId` 能在对应 `.pcat` 的 `PartFamilyId` 中命中，不通过则中止打包。

---

## 六、核验工具（仓库内，可直接对任意脚本库跑）

```bash
python legacy/skills/plant3d-python-cad-generator/scripts/verify_primitives.py            # 19 条原语契约自检
python legacy/skills/plant3d-python-cad-generator/scripts/verify_shapes.py --root <脚本目录> --json   # 全库外形体检
python legacy/skills/plant3d-python-cad-generator/scripts/check_scripts.py <脚本目录> --json          # 离线静态预检（导入/大小写冲突/薄空心环/tuple(mPoint)）
python legacy/skills/plant3d-python-cad-generator/scripts/compare_real_machine.py --p3d batch_report.json --ocp ocp_report.json --out diff.json
```

`verify_primitives.py` 覆盖的契约（全部应 PASS，任何一条 FAIL 说明语义层被改坏）：
`BOX` 轴向映射（H→X, L→Y, W→Z）、`CYLINDER` 的 `O` 内孔、椭圆重载、`CONE` 偏心 `E`、
`TORUS`、`HALFSPHERE`、`ELLIPSOIDHEAD/SEGMENT`、`PYRAMID/ROUNDRECT/SPHERESEGMENT` 生长方向、
`ARC3D` 的 `D` 是**半径**、`translate/rotateX/rotateY` 顺序、`subtractFrom/uniteWith` 结果有效性。

### 几何核验高频陷阱（真实修复沉淀）

1. **`ELLIPSOIDHEAD` 真机矩阵实测：只认关键字 `R=`，高度恒为 `0.5089454 × R`**
   - **实测证据（Plant 3D 2026 `PYBATCH_RUN` 矩阵）**：
     - 位置参数（如 `ELLIPSOIDHEAD(s, 800, 400)`）全部报 `TypeError: p3dprimitive() takes exactly 1 argument`；
     - 传 `H=`（0/100/400/1200）、`A=`（0.25/0.5）、`R2=`、`BOGUS=` 均被**静默忽略**；
     - 真实高度恒为 **`0.5089454 × R`**（R=800→`407.156`、R=1200→`610.735`、R=100000→`50894.546`、R=1234.567→`628.327`），非 `0.5 × R`。
   - **错误症状**：`EQ_TANK_CRYO_DOUBLE_WALL.py`（真机 Z_max=`18560.509`）与 `EQ_HEAD_LIBRARY.py`（真机 Z_max=`445.156`）曾因旧版 OCP 错误采纳 `H=` / `0.5*R` 而与真机产生 1.6%–4.9% 偏差；`legacy/plant3d_occ` 现已完全对齐真机。
   - **正确写法**：
     ```python
     # ❌ 错误写法：H= / A= 在真机与新版 legacy 中均被静默忽略；位置参数会直接报 TypeError
     o_dome = ELLIPSOIDHEAD(s, R=r_v, H=H_DOME).translate((0.0, 0.0, H_WALL - 20.0))

     # ✅ 正确写法：只传关键字 R=，用 parameters()['H'] 读取真实高度定位顶置接管
     o_dome = ELLIPSOIDHEAD(s, R=r_v)
     h_dome_real = float(o_dome.parameters()['H'])  # ≈ 0.5089454 * r_v
     o_dome.translate((0.0, 0.0, H_WALL - 20.0))
     ```
   - 如需自定义封头高度，请换用可参数化体素（如 `ELLIPSOIDSEGMENT` / `HALFSPHERE` / `TORISPHERICHEAD`；注：`ELLIPSOIDHEAD2` 与 `TORISPHERICHEAD*` 尚未做真机矩阵验证）。`check_scripts.py` 已内置 `ELLIPSOIDHEAD_EXTRA_KW`（告警）与 `ELLIPSOIDHEAD_POS_ARGS`（报错）。

2. **端面切刀冗余检查（`ARC3D` 禁止重复端面切割；源自 `ff2993f`）**
   - **错误症状**：对焊弯头端口倒角处被啃掉一圈材料，或端口外侧多出残留实体（穿模），体积偏离解析值。
   - **根因**：`ARC3D` 两端面本身已是垂直于轴线的平面；再额外在 `p0`/`p1` 并入延伸圆柱切刀（`o_ext0`/`o_ext1`）做差集属于多余布尔，一旦切刀轴向与端口法向不一致就会啃坏端面。
   - **正确写法**（摘自 `ELBOW_90_LR_GBT12459.py`）：
     ```python
     # ❌ 错误写法：在 ARC3D 两端额外拼接延伸切刀 o_ext0 / o_ext1
     o_out = ARC3D(s, D=r_out, R=R_BEND, A=90.0)
     o_in = ARC3D(s, D=r_in, R=R_BEND, A=90.0)
     o_ext0 = CYLINDER(s, R=r_in, H=8.0, O=0.0).rotateY(90.0).translate((p0.x() - 3.0, p0.y(), p0.z()))
     o_ext1 = CYLINDER(s, R=r_in, H=8.0, O=0.0).rotateX(-90.0).translate((p1.x(), p1.y() - 3.0, p1.z()))
     o_in.uniteWith(o_ext0); o_ext0.erase()
     o_in.uniteWith(o_ext1); o_ext1.erase()
     o_out.subtractFrom(o_in); o_in.erase()

     # ✅ 正确写法：外壳 ARC3D 直接减去内腔 ARC3D，不加任何端部切刀
     o_out = ARC3D(s, D=r_out, R=R_BEND, A=90.0)
     o_in = ARC3D(s, D=r_in, R=R_BEND, A=90.0)
     o_out.subtractFrom(o_in); o_in.erase()
     ```

---


3. **独立预览脚本 `standalone_occ_preview.py` 纯 OCP 迷你会话防错清单（Round 2 实测沉淀）**
   - **`CYLINDER` 椭圆重载与圆锥的区别**：Plant 3D 的 `CYLINDER(s, R1, R2, H, O)` 是**椭圆截面柱体**（`gp_Elips` + `BRepPrimAPI_MakePrism`），**不是**圆锥；圆锥由 `CONE(s, R1, R2, H, E)` 生成。
   - **`CONE` 偏心参数 `E`**：`abs(E) > 1e-4` 时必须使用 `BRepOffsetAPI_ThruSections(True, True)` 在 `(0,0,0)` 与 `(E,0,H)` 两圆间放样，不可忽略 `E`。
   - **`ARC3D` / `ARC3D2` / `ARC3DS` 与端口 `pointAt()`**：必须按 `mX = R * tan(A/2)`、圆心 `(mX, R, 0)` 放样，且 `pointAt(idx)` / `directionAt(idx)` 需返回同时支持 `.x()/.y()/.z()` 与元组下标的对象（如 `BEND_3D_5D_SHT3408` 会直接调用 `pointAt(0).x()`）。
   - **未支持原语禁止静默降级**：迷你会话对未实现的原语或 `varmain.*` 子函数（如 `EXTRUSION`、`ROTATIONBODY`、`CAM` 等）统一抛出 `NotImplementedError("本独立预览不支持 ...")`，绝不静默产出错形；遇到此类构件请改用完整 `plant3d_occ` 内核或真机 Plant 3D。

4. **原语导入归属：仅 `SPHERE`/`CORNERBOX` 属于 `varmain.var_basic`（2026-12-24 真机 dir(pyvariant) 实测；`ARC3DS`/`ELLIPSE`/`LOFT` 为原生）**
   - **错误症状**：脚本仅写 `from varmain.primitiv import *` 却调用 `SPHERE(s, R=...)`（如 `custom_scripts/03_valves/YOULI_VALVE_BALL_Q61F_16S.py`），在 Plant 3D 2019 真机直接报 `NameError: global name 'SPHERE' is not defined`。
   - **根因**：Plant 3D 的 `varmain.primitiv` 仅导出 15 个原生体素，`SPHERE` / `CORNERBOX` 仅导出在 `varmain.var_basic`；`ARC3DS` / `ELLIPSE` / `LOFT` 是 pyvariant 原生（`varmain.primitiv` 也有）。
   - **正确写法**：凡用到 `SPHERE`/`CORNERBOX` 或 `var_basic` 子函数的脚本，文件头必须显式包含 `from varmain.var_basic import *`。

5. **非正半径与极薄空心圆柱 `CYLINDER` 在 Plant 3D 2019/2026 双版本 ACIS 报 `eInvalidInput`（2026-12-24 真机批测 A2）**
   - **错误症状**：`custom_scripts/13_GF_Hershey/GF_StubEnd_BackingFlange.py` 在 Plant 3D 2019 与 2026 真机均抛 `RuntimeError: eInvalidInput`。
   - **根因**：CSV 首行小规格（`GF-8007: D=16, PCD=16, DB=15`）下脚本计算 `r_collar = min(r_pipe*1.44, PCD/2 - DB*0.58) = -0.7 < 0`，向第 45 行传入 `CYLINDER(s, R=-0.672, H=2.5, O=6.8)`（负半径 + 极薄空心环）。旧版 OCP 静默用 `abs(R)` 兜底而漏报。
   - **离线拦截与正确写法**：`plant3d_occ/primitives/native.py` 现对 `CYLINDER` 非正 `R`/`H` 记录 `acis_error`（`validate.py` 直接判失败），对大径极薄空心环（`1e-4 < O < R`, `H < 3.0`, `R/H >= 25`）记录 `acis_warning`；`check_scripts.py` 同时对字面量 `CYLINDER(O>0, H<3.0)` 静态报 `THIN_HOLLOW_CYLINDER`。脚本中所有派生半径必须加正下限保护，薄环改用实心 `O=0` + 布尔挖孔或加厚 `H`。

6. **严禁同脚本声明仅大小写不同的 `@param` 参数名（2026-12-24 真机批测 B，2019 60 个支吊架命中 / 2026 插件已修）**
   - **错误症状**：`HG_A5.py` 等 60 个 `supports` 脚本在 2019 真机包围盒完全失真（如 `HG_A5` `d` 拿到了 `D=114.3` 的值，`2.8 * 114.3 = 320.04`）。
   - **根因**：旧版 C# `PresetReader` 使用 `StringComparer.OrdinalIgnoreCase` 建参数字典，导致 `D/d`、`H/h`、`L/l`、`B/b`、`T/t`、`R/r`、`A/a`、`ID/id` 串值；Plant 3D 2026 插件修复后这 60 个脚本全部归零（其中 5 个支吊架转入 `origin-bounds` 口径）。
   - **正确写法**：为兼容 2019/2026 双版本，仍严禁同脚本声明仅大小写不同的参数名，一律改用语义后缀（`d_rod`/`d_bolt`/`H_total`）。交付前直接运行静态预检脚本清零：
     ```bash
     python legacy/skills/plant3d-python-cad-generator/scripts/check_scripts.py <脚本目录>
     ```

7. **2019 + 2026 双版本真机批测结论与自动对比流程（650 脚本全量）**
   - **三步标准流水线**：
     ```bash
     # ① 真机批测（生成 batch_report.json，支持 --year 2019 / 2026）
     python tools/auto_validate/plant3d_suite.py --year 2026 --scripts-dir <dir> --output-dir <out>
     # ② 离线 OCP 批测（同首行 CSV 预设生成 ocp_report.json）
     python legacy/skills/plant3d-python-cad-generator/scripts/verify_shapes.py --root <dir> --json > ocp_report.json
     # ③ 自动归类对比（判定顺序：host-fail/ocp-fail → origin-bounds → loose-rotated-bounds → exact → dim-diff）
     #    --tol 0.08 仅用于全量初筛；严格对齐验收必须使用 --tol 0.01（可抓出封头 1.6%~4.9% 级偏差）
     python legacy/skills/plant3d-python-cad-generator/scripts/compare_real_machine.py --p3d <out>/batch_report.json --ocp ocp_report.json --tol 0.01 --out diff_report.json
     # 也支持直接分析已合并报告（含 rows 或 records）：compare_real_machine.py --merged compare_tool_2026.json --tol 0.01
     ```
   - **双版本 650 脚本实测结果**：2019 与 2026 均通过 **648/650**（仅 2 个真机硬失败：`YOULI_VALVE_BALL_Q61F_16S` 缺 `var_basic` 导入、`GF_StubEnd_BackingFlange` 负半径+极薄空心环）。2026 标出 41 个差异中：
     - **`origin-bounds`（43 个，含 9 个此前被 `--tol 0.08` 掩盖的子阈值原点并入样本，如 `HG_N6`）**：Plant 3D `Entity.Bounds` 自动并入原点 `(0,0,0)`；`compare_real_machine.py` 现将 `origin-bounds` 置于 `exact` 之前判定，按 `bbox ∪ {(0,0,0)}` 精准归类放行。
     - **`loose-rotated-bounds`（4 个，仅 2026 出现：`HG_F19` / `INST_FLAME_DETECTOR` / `OLET_LATROLET_45` / `YOULI_ELBOW_45_SW_GB`）**：2019 与 OCP 精确到 `0.0000 mm`；2026 中当首个旋转后的宿主实体继续接收布尔并/差集时，`Entity.Bounds` 返回的是**宿主未旋转局部系 AABB 的 8 个角点再旋转回世界系后的松包络**（已用 OCP 实体逐项复算，6 坐标最大偏差 `0.0000~0.0010 mm`，证明 `plant3d_occ` 几何完全精确）。
     - **`dim-diff`（1 个：`ELBOW_REDUCING_GBT12459.py`）**：2019 与 2026 完全一致地膨胀到 `[-76.0, -30.225, -30.187, 76.001, 152.0, 30.19]`。实测根因是脚本第 76~79 行在 `try...except Exception: pass` 内调用了 `tuple(o_main.pointAt(1))`；真机 `aqa.math.mPoint` **不可迭代**抛 `TypeError` 被吞掉，Port 2 退回错误公式 `(-76, 152, 0)` 并被 `Entity.Bounds` 并入包围盒！改用 `o_main.pointAt(1)` 直接传给 `s.setPoint(...)` 或 `(p.x(), p.y(), p.z())` 即可消除（`check_scripts.py` 已内置 `MPOINT_TUPLE` 告警）。
     - **严格模式验收口径（`--tol 0.01`）**：`--tol 0.08` 仅作真机全量初筛（修正前 2026 报告下为 `origin-bounds=43, loose-rotated-bounds=4, exact=600, dim-diff=1, host-fail=2`）；**严格对齐验收必须使用 `--tol 0.01` + `origin-bounds`/`loose-rotated-bounds` 规则 + `check_scripts.py`**（修正前 `--tol 0.01` 可直接暴露 `EQ_TANK_CRYO_DOUBLE_WALL` 4.91% 与 `EQ_HEAD_LIBRARY` 1.61% 两例封头偏差，修正 `ELLIPSOIDHEAD` 后归零）。

---

## 七、已知内核限制（不是脚本 bug，不要"修"）

| 现象 | 原因 | 处理 |
| :--- | :--- | :--- |
| 相切面并集后仍是 2 个 SOLID | OCC 无法在相切（零厚度接触）处融成单实体 | 允许；`validate` 只给 warning |
| 某些装配体布尔返回空几何 | OCCT 在退化拓扑上返回"有效但为空"的复合体 | 引擎已加包围盒非空判定并保留上一步结果；不要去改脚本凑几何 |
| `SetFuzzyValue(1e-4)` 反而产出无效壳 | 容差把相邻面糊在一起 | 引擎按"精确→校验→fuzzy 重试→取最后有效"三态处理 |
| `ShapeUpgrade_UnifySameDomain` 把输入改坏 | 该 API **原地改写**拓扑 | 引擎在副本上合并，且只在结果有效时采用 |
| 支吊架真机 `Entity.Bounds` 比 OCP 大出 `|z_min|` | Plant 3D `ScriptRunner.CalculateBounds` 会包含原点 `(0,0,0)` | 对比口径统一用 `bbox ∪ {(0,0,0)}` 或三边排序尺寸（8% 容差）+ 端口核对 |
| Plant 3D 2026 旋转宿主实体布尔后 `Entity.Bounds` 变宽（`HG_F19`/`INST_FLAME_DETECTOR`/`OLET_LATROLET_45`/`YOULI_ELBOW_45_SW_GB`） | 2026 `Entity.Bounds` 返回宿主旋转局部系 AABB 再旋转后的松包络（2019 与 OCP `0.0000 mm` 吻合） | `compare_real_machine.py` 自动归类为 `loose-rotated-bounds`，非几何错误 |
| `ELBOW_REDUCING_GBT12459` 真机 bbox 膨胀至 `[-76, -30.225, -30.187, 76.001, 152, 30.19]` | 脚本 `tuple(o_main.pointAt(1))` 在真机对不可迭代的 `mPoint` 抛 `TypeError` 被 `except` 吞掉，Port 2 退回错误坐标 `(-76, 152, 0)` 并计入 `Entity.Bounds` | 严禁 `tuple(o.pointAt(i))`，改直接传 `o.pointAt(i)` 或 `(p.x(), p.y(), p.z())`（`check_scripts.py` 已告警） |

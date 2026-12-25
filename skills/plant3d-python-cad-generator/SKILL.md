---
name: plant3d-python-cad-generator
description: AutoCAD Plant 3D 参数化自定义构件（支吊架、管件、阀门、执行机构、非标设备组件）Python 脚本生成与逆向分析专家技能。当用户需要根据 DXF 图纸、标准图集截图、尺寸表、CSV 规格表或自然语言需求编写 AutoCAD Plant 3D 自定义脚本（基于 PnP3dACPAdapter.arx / varmain.primitiv / varmain.var_basic / aqa.math）、规范交付同名脚本/CSV/四档图片（以及在用户明确要求时一并交付规范命名的元件库 .pcat/.acat 与等级库 .pspc/.pspx）、调试 PLANTREGISTERCUSTOMSCRIPTS / TESTACPSCRIPT 报错、排查 DEV_PROXY 热重载注入导致的 SyntaxError、或查询原厂 variants.zip 组件库时使用。
---

# AutoCAD Plant 3D 参数化 Python 脚本开发与架构师指南

本技能基于 **AutoCAD Plant 3D 官方技术白皮书（PD4214-L & PD1746）** 与 **原厂 `variants.zip` 全量 40,763 个反编译参数化脚本源码** 蒸馏构建，覆盖 `PnP3dACPAdapter.arx` 的 ACIS 建模绑定、原厂公共造型函数库、装饰器/端口/握点规范，以及 6 大工程类别的典范源码母版。

> **原厂脚本的唯一真源是 zip**：本仓库把原厂 `varmain.*` / `aqa.*` 的反编译源码
> 打包进 `plant3d_manifold/vendor_libs/vendor_py311.zip`（仿 Plant 3D 的 `variants.zip`），
> 当前随包提供 3,101 个 Python 模块，包含精选构件及其依赖。引用前先查包内路径和清单，不能假定所有反编译脚本都可导入。取用方式与保真度判据见
> `references/api/09_vendor_zip_store.md`。

## 新建或修改构件时的交付要求

### 1. 默认必交产物（每件 6 件套，严格规范命名）

除非用户另有明确要求，每个构件必须在**同一目录**实际交付以下六个文件。主名 `NAME` 与入口函数 `def NAME(...)` **完全一致**，仅使用 ASCII 字母、数字和下划线且首字符为字母（`^[A-Za-z][A-Za-z0-9_]*$`），禁止中文、空格、连字符、子目录 `previews/` 或 `_iso.png`/`_hd.png`/`_preview.png` 等旧命名或自造命名。不得只给代码、出图命令或效果描述。

| 文件 | 必须满足 |
|---|---|
| `NAME.py` | 可运行脚本，入口函数名与文件主名一致，参数名与默认规格和 CSV 一致；**阀门脚本必须直写标准型号**（见下方铁律 28，禁止泛化功能名如 `VALVE_BALL_3WAY`） |
| `NAME.csv` | UTF-8 无 BOM 非空规格表；首列固定 `PartNumber`，必须含 `DataSource` 列，其余列名与 `@param` 一致 |
| `NAME_32.png`、`NAME_64.png`、`NAME_200.png` | 对应像素正方形、RGB 无 alpha、白底、同一轴测方向、着色实体带轮廓线，按脚本 ACI `setColor` 着色（未设色用默认灰） |
| `NAME_640.png` | 640×640、RGB 无 alpha、白底黑线 HLR 消隐图，含尺寸线、箭头和真实参数名，禁止用具体数值替代参数名 |

先读 `references/api/07_manifold_offline_verification.md`。在项目根目录执行 `python skills/plant3d-python-cad-generator/scripts/deliver.py 路径/NAME.py`。只用项目渲染器，禁止手绘、AI 代画、同图缩放冒充 HLR、漏图或用批测截图充数。打开 `NAME_200.png` 和 `NAME_640.png` 核对颜色、朝向、标注与遮挡。

### 2. 按需必交产物（仅当用户明确要求交付元件库或等级库时）

用户**未明确要求**时，不擅自生成或改动 `.pcat/.acat/.pspc/.pspx` 二进制库；一旦用户**明确要求**交付元件库（Catalog）或等级库（Spec），除随库每个构件完整的 6 件套外，还**必须**同时实际交付以下规范命名产物并通过对应门禁，不得只交付散脚本。细节与字段字典见 `references/api/10_catalog_and_spec_generation.md` 与 `references/api/12_deployment_checks.md`。

| 交付类型 | 必须交付的文件与规范命名 | 必须满足 |
|---|---|---|
| 元件库（Catalog） | `<LibName>.pcat`（明确指定时可用 `.acat`）、同名四档缩略图目录 `<LibName>/{32,64,200,640}/<image_prefix>_<family_guid>_<size>.png`、`<LibName>.manifest.json` | 仓库内统一置于 `pyscripts/_libs/`；`LibName` 规范命名（ASCII、禁止旧名 `ChemicalPlant170`/`P3dPyPadCustom`）；缩略图覆盖全部 `PartFamilyId` 且零孤立图；`RepositoryDescriptor.Type` 为标准 `PipePartCatalog`、`ContentType='Standard'` |
| 等级库（Spec） | `<LibName>.pspc`、标准 OPC ZIP `<LibName>.pspx`、`<LibName>.manifest.json`（及所引用的配套 `<CatalogName>.pcat` 与脚本 6 件套） | `.pspc` 为 `SQLite format 3\0`、`.pspx` 为 `PK\x03\x04` ZIP 且 `_rels/.rels` 中 `PlantSpecContent` 指向同名 `<LibName>.pspc`；`CatalogId` 严格等于对应 `.pcat` 的 `RepositoryDescriptor.Name` 且 `CatalogPartFamilyId` 全量命中；`PnPBase` 全部类具备 `<Class>_PNP` 视图 |

通用验收与汇报：库产物交付前须通过 `PRAGMA integrity_check = ok`、`validate_spec_catalog_links()`、`python tools/audit_libraries.py --repo .` 与 `python tools/verify_catalog.py --strict --strict-defaults`（仓库内新增脚本同步登记 `CATALOG_INDEX.csv`）。最终回复逐一列出实际交付的六个文件（以及用户明确要求的元件库/等级库全部文件）或提供完整压缩包。缺少依赖、参数资料、任何一件文件或任一门禁未通过时明确报告缺项，不能宣称完成。

## 工作流程

1. 从图纸和规格表确定坐标、尺寸、端口及单位。查下方对应分册和模板，按 `references/api/11_modeling_rules.md` 检查造型及装饰器。不得编造厂家规格。
2. 保留异色零件为独立实体，分别调用 `body.setColor(ACI整数)`。不要跨颜色做 `uniteWith`，不要吞掉上色异常。未设色的实体使用默认灰色。HLR 保持线稿。
3. 弯头先验算 `ARC3D(s, D=外径/2, R=中心线半径, A=角度)`，常规圆弯要求 R > D 参数。原点是切线交点。核对两个切点与端口外法线，禁止以圆心为原点重复平移。桥架还要核对开口方向和端面宽高。
   - **导入与 ACIS 避坑**：`SPHERE` 等扩展函数位于 `varmain.var_basic` 而非 `varmain.primitiv`，用到时必须 `from varmain.var_basic import *`；禁止 `CYLINDER` 出现 `R<=0`、`O>=R` 或极薄空心圆柱（`O>0` 且 `H<=3.5`，应改用实心 `O=0.0` + `subtractFrom`）；禁止 `tuple(o.pointAt(...))`（真机 `Point3d`/`Vector3d` 不可迭代）；多体 `uniteWith` 优先以轴对齐实体为根体，避免 Plant 3D 2026 外包围盒膨胀（详见 `11_modeling_rules.md` 铁律 27）。
4. 运行 `python -m plant3d_manifold.catalog.validate 路径/NAME.py` 并回归 CSV 规格，核查实体、连通、端口及握点，完成上面的六件交付。
5. 仅在用户明确要求交付元件库/等级库或发布部署时读 `references/api/10_catalog_and_spec_generation.md` 和 `references/api/12_deployment_checks.md`，并按上文第 2 节完整交付及验收。真机批测参见第 08 分册，批测目录中的 `_iso.png` 是诊断截图，不能替代任何交付图。

## 一、知识库按需加载路由表

**不要一次性读完所有文件**，按当前子任务只读对应分册。

### 1. 底层 API 与语法（`references/api/`）

| 分册 | 查询内容 |
| :--- | :--- |
| `01_primitives_and_transforms.md` | 15 个原生体素与扩展体素（`BOX/CYLINDER/CONE/ARC3D/ARC3D2/TORUS/HALFSPHERE/SPHERESEGMENT/ELLIPSOIDHEAD/ELLIPSOIDSEGMENT/TORISPHERICHEAD/PYRAMID/ROUNDRECT/EXTRUSION/ROTATIONBODY`）的签名、基准点、生长轴向 |
| `02_csg_memory_and_introspection.md` | `.translate/.rotateX/Y/Z`、`.uniteWith/.subtractFrom/.intersectWith`、`.erase()` 释放铁律、种子体 `oTMP` 模式、`.parameters()/.pointAt()/.directionAt()`（**禁止 `.clone()` / `.scale()`**） |
| `03_var_basic_and_math_api.md` | `varmain/var_basic.py` 的 33 个公共造型与马鞍口迭代裁切函数、型钢/紧固件子函数（`CSTE_*`、`CNUT6_001`、`CBOLT_001`）、`aqa.math` 与 Inline 改写源码 |
| `04_reusable_components_catalog.md` | `variants.zip` 22 个子包 680+ 原厂可复用组件的功能、参数与物理含义（`CSG*/CPB*/CPT*/CPJR*/CPF*/CPV*/EQ*`） |
| `05_decorators_and_metadata.md` | `@activate/@group/@param/@enum` 语法、`varmain/custom.py` 逆序栈机理、合法 `Group` 枚举、参数类型映射、解析器死线规则 |
| `06_ports_and_interactive_grips.md` | `s.setPoint` 单/双/三端口与外法向、`Ask4Dist=True` + `s.setLinearDimension` 握点规范；**等级库没有 S0，S1 在 `EngineeringItems` 上，`PartPort` 从 S2 起，单口零件没有 `PartPort` 行** |
| `07_manifold_offline_verification.md` | `plant3d_manifold` 离线沙箱（`run_script_in_sandbox`）、`validate.validate_script` 五条判定与"悬空/焊合"口径、预览与 HLR 渲染、CSV 与 `.acat/.peqx` 元数据、`.peqx` 设备包细则 |
| `08_unattended_cad_runner.md` | 真机 AutoCAD 无人值守验收：注册表绕行（`SECURELOAD=0`/`TRUSTEDPATHS`）、模态看门狗、`PYBATCH_RUN`、异常堆栈回传 |
| `09_vendor_zip_store.md` | 原厂构件 zip 仓库（唯一真源）：`vendor_store` 按需取源码/执行、磁盘缓存物化、三条取用路径等价性；**反编译保真度对拍原厂字节码**（99.1% 逐指令一致）与批量验收命令 |
| `10_catalog_and_spec_generation.md` | **元件库 `.pcat` / 等级库 `.pspc/.pspx` 完整生成规范**：文件角色、SQLite 表与字段字典（`RepositoryDescriptor/PnPBase/EngineeringItems/Port/PartPort/PnPRowRelations`）、全员 `<Class>_PNP` 视图检查、CSV Schema（`PartNumber`+`DataSource`）、发布门禁与 2026-12-24 新增踩坑（`Nipple_PNP` 缺失、`setColor`、桥架 UP/DOWN 方向） |

### 2. 20 个原厂典范母版（`references/templates/`）

| 分册 | 类别与母版 |
| :--- | :--- |
| `00_templates_index.md` | 总目录与几何特征选型矩阵 |
| `01_structural_frames_and_guides.md` | 型钢支吊架框架与多向导向架（`CSGE001/CSGE002/CSGT001/CSGB012`） |
| `02_shoes_clamps_and_rollers.md` | 滑动管托、鞍座、管卡与滚轮架（`CSGB001/CSGB004/CSGC000/CSGC004/CSGR005`） |
| `03_spring_hangers_and_trunnions.md` | 弹簧吊架与假管耳轴支座（`CSGH001/CSGH002/CSGF001`） |
| `04_fittings_elbows_tees_reducers_olets.md` | 复杂管件（`CPBD/CPTS/CPTY/CPJREL/CPNO`） |
| `05_valves_and_actuators.md` | 阀门与执行机构总成（`CPVA003513+CPVX513/CPVI013000`） |
| `06_equipment_lugs_and_transitions.md` | 非标设备组件与天圆地方（`EQLUG/CSGP/CADAPT_SQ2RO`） |

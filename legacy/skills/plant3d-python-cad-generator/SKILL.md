---
name: plant3d-python-cad-generator
description: AutoCAD Plant 3D 参数化自定义构件（支吊架、管件、阀门、执行机构、非标设备组件）Python 脚本生成与逆向分析专家技能。当用户需要根据 DXF 图纸、标准图集截图、尺寸表、CSV 规格表或自然语言需求编写 AutoCAD Plant 3D 自定义脚本（基于 PnP3dACPAdapter.arx / varmain.primitiv / varmain.var_basic / aqa.math）、同时产出规格 CSV 与等轴测着色预览图、调试 PLANTREGISTERCUSTOMSCRIPTS / TESTACPSCRIPT 报错、排查 DEV_PROXY 热重载注入导致的 SyntaxError、或查询原厂 variants.zip 组件库时使用。
---

# AutoCAD Plant 3D 参数化 Python 脚本开发与架构师指南

本技能基于 **AutoCAD Plant 3D 官方技术白皮书（PD4214-L & PD1746）** 与 **原厂 `variants.zip` 全量 40,763 个反编译参数化脚本源码** 蒸馏构建，覆盖 `PnP3dACPAdapter.arx` 的 ACIS 建模绑定、原厂公共造型函数库、装饰器/端口/握点规范，以及 6 大工程类别的典范源码母版。

> **原厂脚本的唯一真源是 zip**：本仓库把原厂 `varmain.*` / `aqa.*` 的反编译源码
> 打包进 `plant3d_occ/vendor_libs/vendor_py311.zip`（仿 Plant 3D 的 `variants.zip`），
> 运行时按需取用，不在磁盘上铺开 4 万个散文件。取用方式与保真度判据见
> `references/api/09_vendor_zip_store.md`。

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
| `07_occ_offline_verification.md` | `plant3d_occ` 离线沙箱（`run_script_in_sandbox`）、`validate.validate_script` 五条判定与"悬空/焊合"口径、预览与 HLR 渲染、CSV 与 `.acat/.peqx` 元数据、`.peqx` 设备包细则 |
| `08_unattended_cad_runner.md` | 真机 AutoCAD 无人值守验收：注册表绕行（`SECURELOAD=0`/`TRUSTEDPATHS`）、模态看门狗、`PYBATCH_RUN`、异常堆栈回传 |
| `09_vendor_zip_store.md` | 原厂构件 zip 仓库（唯一真源）：`vendor_store` 按需取源码/执行、磁盘缓存物化、三条取用路径等价性；**反编译保真度对拍原厂字节码**（99.1% 逐指令一致）与批量验收命令 |
| `10_catalog_and_spec_generation.md` | 元件库（`.pcat`）与等级库（`.pspc/.pspx`）生成规范、SQLite 表与字段字典、`<Class>_PNP` 视图、CSV Schema 与真机发布踩坑 |
| `11_modeling_rules.md` | 建模与元数据 31 条防错铁律汇总（含真机批测导入归属、大小写冲突参数、非正半径/极薄空心环、`tuple(mPoint)` 与 `setColor(ACI)` 着色规范）（`BOX`/`CYLINDER`/`ARC3D`、CSG 内存释放、`.peqx`、XML 非法字符与 `IsoSymbol/SKEY` 白名单） |
| `12_deployment_checks.md` | 部署目录结构（`p3d_*` 纯 ASCII）、`variants.map`/`variants.xml` 注册表核对、四档缩略图完整性与离线/真机验收清单 |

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

## 二、标准主控工作流

接收 DXF / 尺寸表 / 图集截图 / 自然语言需求后，严格按四步执行，**禁止不经坐标系规划直接堆砌代码**。

### 步骤 1：参数提取与默认值防御
1. 识别构件类别（`Support/Elbow/Tee/Reducer/Valve/Flange/Olet/Equipment`），按需加载对应模板分册。
2. 命名遵循原厂惯例：管道外径 `D`（多端口 `D1,D2,D3`）；总高/主体长度 `L/H/SH`（配 `Ask4Dist=True`）；型钢 `W/H/T/TF`；底板 `SL/SW/ST`；壁厚参数 `OF=-1.0` 或 `OF=0.0`。
3. 每个派生/可选尺寸都要有防御回退（如 `if SW <= 0.0: SW = SL`），保证可选参数为 `0.0` 时不产生零体积退化体。

### 步骤 2：输出三维局部坐标系与 CSG 规划表

| 序号 | 子件 | 体素/子函数 | 基准点与生长轴 | 变换链（先旋转后平移） | 布尔与释放 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `o0` | 种子体/主体 | `BOX`/`CORNERBOX`/`CYLINDER` | 明确 `L,W,H` 范围 | `.rotate*(...).translate((dx,dy,dz))` | 宿主实体（保留） |
| `o1` | 底板/横梁 | `BOX`/`CSTE_U`/`CSTE_I` | 截面起点与拉伸方向 | 同上 | `o0.uniteWith(o1); o1.erase()` |
| `o2` | 鞍口/内流道 | `CYLINDER`/`ARC3D2` | 切割体贯穿裕量 | 同上 | `o0.subtractFrom(o2); o2.erase()` |

**支吊架坐标系约定**：**先判定被支撑件的轴线走向，再定原点、端口法向与立柱方向**——原点 `(0,0,0)` 必须落在被支撑管道中心轴线上（耳轴/偏置立管如 `HG_L13`/`HG_T5` 拼装完成后须整件平移 `o1.translate((0.0, -y_main, 0.0))` 让母管轴线回到原点），端口法向必须与被支撑件轴线一致：①**水平管沿 `X`** → `s.setPoint((0,0,0), (-1,0,0))`，立柱沿 `-Z` 至生根面 `Z=-L`（或先在 `+X/+Y` 拼装，末尾整体 `.rotateY(90)`）；②**立管/竖直小支管沿 `Z`** → 法向按受力方向取 `(0,0,-1)` 或 `(0,0,1)`；③**斜管沿轴向量** → 法向取斜管轴线单位向量（如倾角 20° 取 `(-0.9397, 0.0, -0.3420)`）；④**弯头支座** → 端口落在弯头真实端面而非肘部空处。

### 步骤 3：按 AST 规范生成 `.py`
遵循第三节全部铁律，输出可直接注册运行的完整脚本。

### 步骤 4：给出注册与测试命令
1. `PLANTREGISTERCUSTOMSCRIPTS` 编译并刷新注册表；
2. `(arxload "PnP3dACPAdapter.arx")` 后执行 `TESTACPSCRIPT` 做三维预览与握点检验。

### 交付前 5 项硬自检（缺一不可）
1. **编码与语法**：UTF-8 无 BOM；无 `from __future__ import ...`；中文全带 `u""`；装饰器到 `def` 零空行/零注释；函数名与文件名一致。
2. **全量规格回归**：CSV 首行、末行、最小与最大边界行都能生成有效实体；脚本默认值与 CSV 首行严格一致。
3. **几何质量**：`BRepCheck_Analyzer` 通过；无 `> 2 mm` 悬空浮件；内孔/流道贯通；无负壁厚。
4. **渲染达标**：真实等轴测、白底、灰面着色带黑边（ShadedWithEdges）；支吊架/设备只标注真实参数名，不含数值。
5. **端口与握点**：至少 1 个 `s.setPoint`；每个 `s.setLinearDimension` 严格 3 个位置参数，且两点距离等于参数值。

> 图集只给主尺寸（`OD/H/B/d`）时，板厚 `T`、耳片边距、双耳间隙 `G` 按螺栓规格推经验值；最小规格（如 `OD=17`）必须先验算 `G` 不得大于管径。经验映射见 `references/templates/02_shoes_clamps_and_rollers.md`。

## 三、防错铁律

### 铁律 1：`BOX` 轴向映射与 `CORNERBOX` 优先
- 原生 `BOX(s,L,W,H)` 中心在原点，未旋转时 `H→X`、`L→Y`、`W→Z`（各 `[-/2,+/2]`）。
- 要 `L→X, W→Y, H→+Z`：优先 `CORNERBOX(s, L=dx, W=dy, H=dz)`（角点在原点，内部已 `.rotateX(-90).rotateY(-90).translate((L/2,W/2,H/2))`）；或对原生 `BOX` 显式 `.rotateX(-90).rotateY(-90)`（中心仍在原点）。

### 铁律 2：布尔后紧跟 `.erase()`
`uniteWith/subtractFrom/intersectWith` 的下一行必须 `sub.erase()` / `cutter.erase()` / `bound.erase()`。漏写会残留切刀堵孔并泄漏 ACIS 内存。

### 铁律 3：装饰器与 `def` 之间零空行、零注释，`@activate` 置顶
`@activate` 必须最顶层（自下而上执行，最后 `reverse()` 翻正参数顺序并绑定默认值）。所有业务参数必须有默认值；函数名与文件名（去扩展名）大小写一致；文件 UTF-8 无 BOM。

### 铁律 4：禁止 `from __future__ import ...`，一律显式浮点
- 本项目 `DEV_PROXY.py` 热重载会在 `dev_core.pyinc` 顶部拼接代码，`__future__` 不在首行会直接 `SyntaxError`。**禁止**在脚本里写 `from __future__ import division/print_function/...`。
- 统一在每个函数入口对数值参数执行 `float(...)`，常数一律写浮点字面量（`/ 2.0`、`0.0`、`90.0`）。
- 壁厚减法、净高、圆锥/弯头半径必须加下限保护（`if R <= 0.0: R = 0.1`），防止 ACIS 崩溃。

### 铁律 5：空心圆管用 `CYLINDER(s, R, H, O=r_inner)`
`O` 是内孔半径（不是壁厚、不是内径），`0 < O < R-1e-4` 才挖孔，`O<=0` 或 `O>=R` 为实心；原厂 `O=-1` 就是实心写法。不要再用 `O=0` + 内圆柱差集重复布尔。

### 铁律 6：`ARC3D/ARC3D2` 的 `D` 是半径
`ARC3D(s, D=D/2.0, ...)`、`ARC3D2(s, D=D1/2.0, D2=D2/2.0, ...)`。弯曲半径必须 `R > D/2.0`，否则内侧自交：
```python
if R <= (D / 2.0):
    R = (D / 2.0) + 0.0001
```

### 铁律 7：多通件"先并外壳、再并内芯、最后一次差集"
三通/四通/带支座弯头/带接管容器：①全部外表面实心体并成 `outer_body`；②全部流道内芯并成 `inner_core`（两端外延 `0.1 mm` 避免共面奇异）；③`outer_body.subtractFrom(inner_core); inner_core.erase()`。禁止用空心管直接并外壳，主管壁会封住支管口。

### 铁律 8：子脚本装配用种子体 `oTMP` 绑定根句柄
第一步就是调用封装子脚本（`CSGC000/CSTE_I/CPVA003000` 等）时，先建极小隐藏种子体 `oTMP = CYLINDER(s, R=0.01, H=0.01, O=0.0)`（置于实体内部），再 `oTMP.uniteWith(part); part.erase()`。

### 铁律 9：端口外法向朝外，握点距离等于参数值
`s.setPoint((px,py,pz),(vx,vy,vz))` 的向量是指向构件外部的单位法向（左端 `(-1,0,0)`、右端 `(1,0,0)`）。`s.setLinearDimension` 的参数必须 `Ask4Dist=True`，且 `|pt2-pt1|` 等于参数当前值。

### 铁律 10：先在原点自转，再平移就位
`.rotate*()` 绕**全局原点**而非物体质心。定位顺序必须 `Primitive(...) -> .rotate*(...) -> .translate(...)`；整体翻转只允许在总成拼装完成后做一次。

### 铁律 11：`CYLINDER` 的 `O` 在 Plant 3D 与离线 OCC 沙箱语义一致
两套内核都把 `O` 当内孔半径。仅当 `0 < O < R-1e-4` 挖孔；`O>=R` 或 `O<=0` 为实心。壁厚 `t` 用 `O = R - t` 反算。只有喂给**非本仓库**的其他解析器时，才退回 `O=0.0` + 内圆柱差集。

### 铁律 12：同形构件去重 + CSV 预设驱动与数据完整性防御
图集中外形一致、只因材质/温度/附件差异而多代号的构件，合并为 1 个 `.py` + 1 个同名 `.csv`（首列 `预设名` 含代号，如 `ZD_80030_10`），并附 `DEDUP_INDEX.csv` 映射。
- **数据完整性防御**（体检清单见 `references/api/07_occ_offline_verification.md`）：
  - **错误症状**：发布后多规格行退化为同一尺寸、部分规格行被静默跳过、缺少必填列被 `inspect_script` 拒发，或脚本在注册/运行时因缺 `varmain.divsub.*`/`math` 导入报 `NameError`。
  - **根因**：CSV 列名与 `@param` 参数名不一致、参数列整列空白、首行预设与脚本签名默认值脱节、额外列未靠 `**kw` 透传，或遗漏 `varmain.divsub.*`/`import math` 导入（见 `e98c65b`）。
  - **正确写法**：首列固定 `预设名`，首行作为默认预设与脚本默认值严格一致；所有必填参数（`LENGTH/LENGTH0/ANGLE/INT/BOOL/ENUM`）列名与参数名逐一对应且**禁止整列空白**（空值会被 `_build_size` 抛 `参数 X 为空` 跳过或退化为硬编码默认）；额外元数据列靠脚本 `**kw` 透传；`EndType` 必须使用官方枚举（`PL/SW/TH/THDM/THDF/WF/FL/BV/BW/CL/GR` 等），严禁写未定义的 `WAF`/`WAFER`（如对夹阀 `VALVE_BUTTERFLY_WAFER`/`VALVE_BUTTERFLY_PNEU`/`VALVE_CHECK_WAFER` 已由 `WAF` 修正为 `WF`，并在 `model.py::_end_type` 通过 `_END_TYPE_ALIASES = {"WAF": "WF", "WAFER": "WF"}` 兜底归一化）；DN 递增且无 `D_FL < D` 尺寸倒挂；发布前必跑首行/末行/最小/最大边界行全量规格回归。

### 铁律 13：图集与 B-Rep 1:1 对照核验
提交前输出 `<ID>_atlas.png` 与真实 OCC 渲染 `<ID>_render.png`，拼成 `<ID>_compare.png` 同屏对照。
- **允许**多实体但两两包围盒间距 `≤ 2 mm`（螺母贴板、衬板相切的焊合件；OCC 相切融不成单实体是内核限制）。
- **禁止**任一实体与其余实体间距 `> 2 mm`（悬空浮件）。判定依据是实体间距，不是"实体数必须为 1"。

### 铁律 14：Python 2.7 / Python 3 双版本兼容
- **Plant 3D 2019–2024** 内嵌 Python 2.7（默认 `ascii`）；**Plant 3D 2025–2026** 升级为 Python 3。脚本必须两端都能跑。
- 所有中文（装饰器、默认值、提示、格式化串）**强制 `u"..."`**；第 1 行 `# -*- coding: utf-8 -*-`；文件 UTF-8 无 BOM。
- 统一注入兼容头（Python 3 下静默跳过）：
  ```python
  # -*- coding: utf-8 -*-
  import sys
  try:
      reload(sys)
      sys.setdefaultencoding('utf-8')
  except (NameError, AttributeError):
      pass
  ```
- 英文结构标识符（`Group/LengthUnit/Ports/D=LENGTH`）保持纯 ASCII。`u"..."` 与 `try: reload(sys)` 在 2.7/3.x 都安全。

### 铁律 15：`s.setLinearDimension` 只用 3 个位置参数
`s.setLinearDimension('ParamName', pt1, pt2)`。严禁关键字参数（宿主 `METH_VARARGS` 会抛 `TypeError: takes no keyword arguments`）。`pt1/pt2` 为三维元组，几何距离等于参数值。

### 铁律 16：发布元数据五件套完整

| 项 | 要求 | 缺失后果 |
| :--- | :--- | :--- |
| `@activate` | 含 `Group/TooltipShort/TooltipLong/LengthUnit="mm"/Ports` | 没有 `Group` 会被 GUI 过滤，不进发布列表 |
| `@group` | `@group("MainDimensions", TooltipLong="…")`，`TooltipLong` 不可省 | 参数分组说明为空 |
| `@param` | 每个参数都有 `TooltipShort` **和** `TooltipLong` | 属性面板空白，`.peqx` 描述退化为脚本名 |
| 同名 CSV | `<脚本名>.csv`（UTF-8 无 BOM），首列 `预设名`，其余列与参数名逐一对应 | 校验拒绝：`不可发布：没有同名 CSV` |
| 端口 | 至少 1 个 `s.setPoint(...)` | 校验拒绝：`没有注册端口` |

`TooltipShort/TooltipLong` 允许括号（按引号状态扫描，不会截断）。设备另有 `PartType/PartSubType` 与 `.peqx` 约束，见 `07_occ_offline_verification.md`。参数默认值应与 CSV 首行一致；`STRING` 参数（如 `@param(ID=STRING)`）在 `.peqx` 中无对应类型会被跳过，**且严禁写入元件库/等级库的 `ContentGeometryParamDefinition`**（写成未加引号的裸标识符如 `ID=BUTTERFLY_VALVE_HANDLE` 会导致 Spec Editor 解析失败、零件/尺寸特性全空并点击崩溃），只保留在脚本参数默认值里生效（`model.py::_build_size` 已跳过 `STRING`）。

### 铁律 17：设备 `.peqx` 三条红线（细则见 `07_occ_offline_verification.md`）
- `EquipmentType/@Name` 必须纯 ASCII 且等于脚本名；中文只写进 `<DisplayName>`/`<Tooltip>`。根节点必须 `SubType="H"`（卧式）或 `"V"`（立式），否则 `_PLANTEQUIPMENTMODIFY` 报"选择无效"。
- `Type="C"` 的 `<Nozzles>` 必须非空且**禁止 `Name="LOC"`**；空容器同样会报"选择无效"或抛 `NullReferenceException`。按官方 SumpPump 风格生成 `NozzleInfo`。
- `PartType/PartSubType` 只能取官方已注册组合；`variants.map` 不带 `.py`；根目录脚本写 `STEM=STEM`，放在分类子目录的脚本按官方 `dumpAll` 格式写相对路径 `STEM=分类\STEM`（见铁律 25），修复时不要把子目录脚本改写成 `STEM=STEM`。

### 铁律 18：等级库没有 S0，S1 不写进 `PartPort`（细则见 `06_ports_and_interactive_grips.md`）
- `EngineeringItems` 承载 S1（`PortName='S1'`）；`PartPort` 从 `S2` 起，行数 = `ConnectionPortCount - 1`；单口零件（支吊架/管帽/盲板）没有 `PartPort` 行。
- 禁止把 S1 补进 `PartPort`，否则双口弯头会被 Plant 当成 3 口。支吊架 `EndType='Undefined_ET'`、`PartCategory='Default'` 是原厂行为，不是符号丢失。
- 新建等级库（`.pspc`）若从无 `Valve` 表的纯管道 donor 抄来，加阀门或其他子类表后必须同步创建/重建 `<表名>_PNP` 视图（如 `Valve_PNP`、`Support_PNP`，见 `catalog/manager.py` 调用 `_ensure_pnp_view`），否则 Spec Editor / 工具选项板查 `<PnPClassName>_PNP` 报 `no such table`、整类零件不显示（只剩 Pipe）；且 `.pspc` 应从公制标准等级库模板构建并保持 `CatalogId`/`CatalogPartFamilyId` 与同包 `.pcat` 一致。
- **`.pcat` 与 `.pspc` 的 `Valve` 物理表列数不同**：原厂 `.pcat`（元件库）的 `Valve` 表为 **17 列**（`_VALVE_CATALOG_SQL`），`.pspc`（等级库）为 **23 列**（`_VALVE_SQL`，多出 `ValveCode/Normally/Failure/EndConnections/Number/Code` 6 个等级专有列）。物理表列必须与当前库 `PnPProperties` 完全对齐（`_ensure_chain` 通过 `_pnp_properties` 判定），在 `.pcat` 中建 23 列 `Valve` 表会导致 Spec Editor 隐藏全部 Valve 族（细则见 `references/api/07_occ_offline_verification.md`）。

### 铁律 19：端口方向必须与被支撑件轴线及真实端面一致（对照见 `references/api/06_ports_and_interactive_grips.md` §2.3）
- **错误症状**：立管/耳轴/斜管支架在 Plant 3D 插入后相对母管转 90° 或歪斜 20°；弯头支座端口悬在肘部空处；设备接管端口埋入端面 5~30 mm、悬在罐外或被鞍座吞掉；管件实体超出端口 2 mm 导致接管过盈。
- **根因**：所有支架套用水平管默认 `(-1,0,0)` 未随被支撑件走向调整；耳轴类母管偏移未归零；设备端口坐标手算与接管拉伸终点不一致或与鞍座同位。
- **正确写法**（写 `s.setPoint` 前逐条核对「先问走向再定法向」检查清单）：
  1. 水平直管支架：原点在母管轴线，法向 `(-1.0, 0.0, 0.0)`；
  2. 竖直立管 / 竖直小支管支架（如 `HG_A20`、`HG_Q9`、`ZD_105` 等）：法向按受力方向取 `(0.0, 0.0, -1.0)` 或 `(0.0, 0.0, 1.0)`；耳轴类（`HG_L13`、`HG_T5`）须先整件平移 `o1.translate((0.0, -y_main, 0.0))` 让竖直母管轴线回到原点；
  3. 斜管支架（如 `HG_F19` 母管绕 Y 轴倾斜 20°）：法向取斜管轴线单位向量 `(-0.9397, 0.0, -0.3420)`；
  4. 弯头支座（如 `ZD_213`）：端口落在弯头真实端面 `(-R_bend, 0.0, 0.0)`、法向 `(-1.0, 0.0, 0.0)`，禁止留在肘部空处 `(0,0,0)`；
  5. 设备接管与管件端口：端口坐标严格等于接管/管段外端面坐标（起点 + 伸出长度），并避开鞍座等结构件（见 `0f9a9f3`、`1bddecf`）。

### 铁律 20：几何接合等径、偏心锥旋转核对与内外同构（对照见 `references/templates/04_fittings_elbows_tees_reducers_olets.md`）
- **错误症状**：锻钢螺纹弯头两臂交界处出现一圈缩颈台阶（渲染呈穿模）；偏心异径短节小端直段与锥段错开 `2*ecc` 形成断开/穿模；偏心大小头小端内孔中心偏移 0.4~0.8 mm、壁厚一边薄一边厚。
- **根因**：中央过渡球半径小于直肩半径（`r_hub * 0.96`）；`CONE` 偏心 `E` 经 `.rotateY(90.0)` 换轴后传了反号 `-ecc`；内腔用单根贯穿全长的偏心锥去减，偏心量按总长 `H+4` 均摊而非与外形分段对齐。
- **正确写法**：
  1. **等径过渡**：过渡球半径不得小于两端直肩半径，写 `o_body = SPHERE(s, R=r_hub)`（见 `ELBOW_45_TH_GBT14383` / `ELBOW_90_TH_GBT14383`）；
  2. **偏心锥旋转后轴向核对口诀**：
     - `CONE` 原生偏心 `E` 沿 `+X`，绕 Y 转 `+90°` 后 `+Z→+X`、**`+X→-Z`**；
     - 小端直段在 `-Z`（底平）传 **`E=+ecc`**，在 `+Z`（顶平）才传 `E=-ecc`，内外锥符号必须一致（见 `SWAGE_NIPPLE_ECC`）；
  3. **内外同构**：含直段的偏心大小头，内腔必须与外形同构拆成「左直段 + 偏心锥段 + 右直段」并集后再一次性差集，禁止单根贯穿锥均摊偏心（见 `REDUCER_ECC_GBT12459`）。

### 铁律 21：禁止对 `ARC3D` 端面重复加端部切刀（细则见 `references/api/07_occ_offline_verification.md`）
- **错误症状**：对焊弯头端口倒角处被啃掉一圈材料，或端口外侧残留多余实体（穿模），实体体积偏离解析值。
- **根因**：`ARC3D` 两端面本身就是垂直于轴线的平面；额外在 `p0`/`p1` 拼接延伸圆柱切刀（如 `o_ext0`/`o_ext1`）再做差集属于过度布尔，切刀轴向与端口法向微偏即会啃坏端面。
- **正确写法**：外壳 `ARC3D(s, D=r_out, R=R_BEND, A=90.0)` 直接减去内腔 `ARC3D(s, D=r_in, R=R_BEND, A=90.0)` 后 `o_in.erase()`，**严禁**附加端部延伸切刀（见 `ELBOW_90_LR_GBT12459`）。

### 铁律 22：`ELLIPSOIDHEAD` 只认关键字 `R=`，高度恒为 `0.5089454 × R`（2026 真机矩阵实测）
- **错误症状**：脚本传 `ELLIPSOIDHEAD(s, R=r_v, H=H_DOME)` 或 `A=...` 试图自定义封头高，在真机完全无效（如 `EQ_TANK_CRYO_DOUBLE_WALL` 真机顶高恒为 `18560.509`、`EQ_HEAD_LIBRARY` 恒为 `445.156`）；传位置参数（如 `ELLIPSOIDHEAD(s, 800, 400)`）更直接报 `TypeError: p3dprimitive() takes exactly 1 argument`。
- **根因**：Plant 3D 真机 `ELLIPSOIDHEAD` **只认关键字 `R=`**，所有额外关键字（`H=`/`A=`/`R2=` 等）均被静默忽略，真实高度恒为 **`0.5089454 × R`**（非 `0.5 × R`）；`legacy/plant3d_occ` 已完全对齐此语义。
- **正确写法**：一律写 `o_head = ELLIPSOIDHEAD(s, R=r)` 后通过 `float(o_head.parameters()['H'])` 读取真实高度做接管/顶盖定位；如需自定义封头高度，请改用可参数化体素（如 `ELLIPSOIDSEGMENT` / `HALFSPHERE` / `TORISPHERICHEAD`，注：`ELLIPSOIDHEAD2` 与 `TORISPHERICHEAD*` 尚未做真机矩阵验证），并用 `check_scripts.py` 排查 `ELLIPSOIDHEAD_EXTRA_KW` 告警。

### 铁律 23：`IsoSymbol` / `SKEY` 必须命中官方白名单并与 `TYPE`、端型匹配（对照表见 `references/api/07_occ_offline_verification.md`）
- **错误症状**：Plant 3D 出 ISO 轴测图时，构件被渲染成**通用方块**，或类别符号错乱（如 U 型螺栓被误判为紧固件、垫片挂在法兰下）。
- **根因**：`SKEY` 不在 Plant 3D 2026 官方 `IsoSkeyAcadBlockMap.xml` 精确白名单或 `XX??` 两字母前缀通配内；`TYPE` 与 `SKEY` 错配（如 `TYPE=BEND,SKEY=BEBW` 用于弯头、`TYPE=REDUCER-CONCENTRIC,SKEY=REBW`、`TYPE=CAP,SKEY=CPBW`、`TYPE=INSTRUMENT,SKEY=INST`）；或杜撰无效 SKEY（`INST/SPCL/WOBW/CPSW/FLLJ/FLTH/PLTH/ACTU`）。
- **正确写法**（权威实现见 `plant3d_occ/catalog/model.py::normalize_iso_symbol()`）：
  1. **白名单准入**：只用官方精确 SKEY（如 `KABW/FLBL/FLWN/FLSO/FLSE/FLSC/WTBW/SKSW/GASK/SPRG/HANG/GUID/ANCH/DUCK/SKID`）或 4 字符 `XX??` 前缀（如 `EL/RC/RE/TE/CR/CO/UN/VB/VT/VG/VC/VY/RV/II/ID`）；
  2. **端型决定后缀**（`_END_TO_SKEY_SUFFIX`）：`BV/BW/PL → BW`、`SW → SW`、`TH/THDM/THDF/SC → SC`、`FL/WF → FL`、`CL/GR → CL`（默认 `BW`）；
  3. **类别归一化口诀**：支吊架优先独立分类（`SPRG/HANG/GUID/ANCH/DUCK/SKID`，`UBOLT/CLAMP` 归 `ANCH`，防止含 `BOLT` 字样误判为紧固件）；垫片用 `TYPE=GASKET,SKEY=GASK`，螺栓组用 `TYPE=BOLT`（无 SKEY）；弯头用 `TYPE=ELBOW,SKEY=EL<端型>`，同心大小头用 `RC<端型>`，管帽用 `KA<端型>`，盲板用 `TYPE=FLANGE-BLIND,SKEY=FLBL`，支管座用 `TYPE=OLET` 配 `WTBW/SKSW/THSC`。

### 铁律 24：等级库 `BoltSet` 必须同步且 `IsLugSet` 与连接方式一致（源自 `adb3ff4` / `efd4d7f`）
- **错误症状**：在 Plant 3D 中布管连接法兰或对夹阀门时报错找不到 `BoltSet`（螺栓组），或在 Spec Editor 中螺栓组挂错类别/被过滤隐藏。
- **根因**：`BoltSet` 的 `ContentGeometryTemplate` 为空，按模板同步等级库时会漏抄；源库 `BoltSet.IsLugSet` 为 `NULL` 或缺少 `IsLugSet=1` 的对夹/双头螺柱组；`NumberInSet` 带 `.0` 或残留 `ComponentDesignation='Custom'`。
- **正确写法**：构建 `.pspc` 时须同步源元件库全部 `BoltSet`，并将 `IsLugSet` 显式规范为整数——**法兰连接（`FL`）用 `IsLugSet=0`，对夹/对焊耳阀门（`WF`/`LUG`）配对补齐 `IsLugSet=1`**；同时设 `PartCategory='Fasteners'`、`ComponentDesignation=NULL`、`NumberInSet` 为纯整数字符串（去 `.0`）。

### 铁律 25：脚本副本、注册表与库数据必须一致，修复必须进源码和发布包（2026-12-20 反复出错复盘）

**反复出错的原因**：同一批脚本和库存在多份副本；各版本部署布局不同；修复只落在某一个部署目录；目录库重建、一键部署、GUI 发布、Repair() 互相覆盖；阀门库字段漏写；体检只看根目录。结果是“修好了，重新部署或换版本又错”。

1. **多副本同步（脚本）**
   - 副本至少有：仓库 pyscripts、%LOCALAPPDATA%\P3dPyPad\pyscripts、每个已安装版本的 C:\AutoCAD Plant 3D <年份> Content\CPak Common\CustomScripts，以及当前发布目录 dist\P3dPyPad-CustomCatalog-Plant3D2026-v<当前版本>\CPak Common\CustomScripts。
   - 修完任何一个脚本、CSV、缩略图后，必须同步到以上全部副本，并**逐文件比对 SHA256**。只比数量不算通过。
   - 新增脚本必须同时进入仓库 pyscripts、CATALOG_INDEX.csv 和各部署目录。例：VALVE_SAFETY_HG20592_PN16_B 曾只存在于 2026 的 CustomScripts，仓库和 2019 都没有，库里 38 行引用它却找不到脚本。
   - sitecustomize.py、DEV_PROXY.py 不是构件脚本：体检和几何批跑要把它们排除或单独说明，不能算构件失败；DEV_PROXY.py 存在时，variants.map 必须保留 DEV_PROXY=DEV_PROXY，否则插件热更新测试找不到它。

2. **部署布局一致**
   - 2019、2026 以及发布目录的 CustomScripts 必须是同一布局：8 个纯英文 ASCII 分类子目录（`p3d_flanges`/`p3d_fittings`/`p3d_valves`/`p3d_instruments`/`p3d_supports`/`p3d_equipment`/`p3d_specials`/`p3d_shxi_lok`），每个脚本旁边放 `<stem>.xml` 和 `_32/_64/_200/_640.png`。禁止中文子目录名（Plant 3D 2026 Python 3 `dumpAll()` 在中文 Windows 下以 GBK 写 `variants.map` 会导致乱码）。
   - 根目录必须有 ScriptGroup.xml、variants.map、variants.xml，三者都要覆盖**全部分类**里的可注册脚本，包括支吊架（supports 来源）和新增脚本。
   - 不允许留下根目录平铺副本或旧的 custom_scripts、supports 嵌套目录，否则同名脚本重复注册。清理前先备份，移出而不是直接删除。
   - variants.map 的官方格式由 PLANTREGISTERCUSTOMSCRIPTS（varmain.custom.dumpAll，用 os.walk 递归子目录）生成：根目录脚本写 STEM=STEM，子目录脚本写 STEM=分类\STEM。Repair() 补写时必须用同一格式。
   - variants.xml 中每个脚本都要有 <stem>_L 文案 id，文案取脚本 @activate 的 TooltipLong/TooltipShort，不要只写脚本名。
   - 官方注册命令在 2019 出现过执行后三个注册表都没生成的情况。部署流程在注册后必须回读校验，失败时按磁盘脚本补齐注册表，再复查。
   - 注册表改动后必须**完全退出并重开 Plant 3D**，只关 Spec Editor 无效。__pycache__ 里早于 .py 的陈旧 .pyc 要清掉。

3. **修复必须进源码和发布包**
   - 只改部署目录不算修复：下次一键部署、重建目录库或重新安装会把旧逻辑带回来。
   - 修复要同时落到：源码（生成库、部署、发布、注册表修复的代码）、仓库 pyscripts、installer\output 的库、dist\<当前版本> 的库和脚本。旧版本发布目录（v1.5/v1.6.x）不动。
   - 已发布的 zip/exe/便携包不会自动更新，必须重新打包后才包含修复；汇报时要说明哪些发布包仍是旧数据。
   - 修改任何 Plant 内容目录、库文件或 skill 之前，先做带时间戳的备份。

4. **多条写入路径不能互相覆盖**
   - 目录库重建（build_custom_catalog_bundle.py）、一键部署（OneClickDeployService）、GUI 发布（publish.py）、静默 Repair() 都会写脚本、缩略图和注册表。任何一条路径的落盘规则（分类目录、四档缩略图、<stem>.xml 位置、注册表格式）改了，其余路径必须同步改。
   - 部署会先删除三个注册表再调用官方注册命令；回退修复只能在校验失败后补齐，不能在注册前写一份又被删掉。
   - 改完后至少跑一次“重建/回填”流程到临时副本，确认结果与部署目录一致。

5. **体检规则**
   - 缩略图、<stem>.xml 要在**分类子目录**里找，不能只看根目录，否则会误报大量缺失。
   - 体检只报告，不因为警告自动修复并写回。需要修复时先备份，再显式执行，并复查。
   - 注册表 XML 里可能有未转义的 &（如 “Double Block & Bleed”），用 XML 解析器校验前先转义，或用正则提取 id。

6. **阀门库和等级库的执行机构字段**
   - Valve 表每一行都必须写 ActuatorHeight、ActuatorWidth、ActuatorType，并且 Valve.Length 不能为空或 0。为空或 ≤0 时命令行报 Missing ActuatorWidht or ActuatorHeight. Calculated the two values.，放置后外形异常。
   - 生成代码（store.py 新建行、manager.py 同步到等级库、--fix-valves 回填）都必须写这些值；只回填现有库、不改生成代码，重建后会再次变空。
   - 尺寸来源：优先取脚本参数中的实际操作机构尺寸（手轮 D_HW、手柄 L_LEVER、气动 L_ACT/D_ACT、顶部高度 H_OPEN/H_TOP/H_LEVER/H_TOTAL），没有独立操作机构时取阀体/法兰包络。不要凭空编数，并在汇报中写明依据。
   - ValveActuator / ValveActuatorMap 是 ASME 库用来关联**独立执行机构零件**的表。P3dPyPad 阀门脚本自带手轮/手柄/气动头几何，Plant 放置时读取的是 Valve 行上的 ActuatorHeight/ActuatorWidth，因此不需要补这两张表；但 Valve 行上的值必须齐全。
   - 角式阀（ISO 符号 TYPE=VALVE-ANGLE：角式截止阀、安全阀）的 ValveAlignment 应为 Angle。
   - 项目里的等级库也要更新，例如 D:\zTEMP\TestProject2026\等级库工作表\P3dPyPadCustom.pspc 和单独的安全阀等级库。

7. **模板引用完整性**
   - 每个 .pcat/.pspc 的每个 EngineeringItems.ContentGeometryTemplate 都必须能在部署的 CustomScripts（含子目录）里找到同名 .py。
   - Plant 内置模板要单独识别，不算缺失：垫片 CPMGP（PLNT3D\ContentScripts\metadata\varmain\gasketsub\cpmgp.xml）、管子 CPP。BoltSet 的模板为空是正常的。
   - ContentGeometryParamDefinition 里的参数名必须是脚本 @param 声明过的参数。

8. **缩略图完整**
   - 每个分类的每个脚本都要有 _32/_64/_200/_640.png，支吊架也不能例外。部署时四档都要复制到分类目录。

9. **验收清单**
   - 离线可验证：全部 .py 执行 py_compile；离线 OCC 跑全部部署脚本；按库参数逐行跑库中引用的脚本；tools/check_script_registry.py <CustomScripts> 和注册表逐分类核对（map / ScriptGroup / _L / xml / _200.png）；逐库 pragma integrity_check、阀门字段空值计数、模板引用与参数核对；各副本 SHA256 比对；tools/verify_catalog.py --strict；dotnet build；pytest。
   - 只能在 Plant 3D 界面验证：「创建新元件 → Plant 3D 参数化图形」是否列出全部自定义脚本及缩略图、放置到管线后的外形、Spec Editor 能否编辑、等级库插入、2019 的注册命令。离线通过不能写成这些项已通过。

### 铁律 26：装饰器文案（`TooltipShort`/`TooltipLong`）严禁出现 XML 非法字符 `<`、`>`、`&`（2026-12-21 复盘）

- **错误症状**：执行 `PLANTREGISTERCUSTOMSCRIPTS` 后，Spec Editor「创建新元件 → Plant 3D 参数化图形」**看不到任何自定义脚本**，Plant 3D 2026 插入自定义零件**全部报「找不到表示指定的零件的符号。」**；用 `xml.etree.ElementTree.parse` 校验 `variants.xml` 报 `not well-formed (invalid token): line 2268, column 62`。
- **根因**：Plant 3D 自带的 `PLANTREGISTERCUSTOMSCRIPTS`（`varmain.custom.dumpAll()`）往 `variants.xml` 写 `<Data id="...">...</Data>` 时**不做 XML 转义**，脚本 `@activate` / `@group` / `@param` 的 `TooltipShort`/`TooltipLong` 里的 `<`、`>`、`&` 会原样写进 XML，导致整份 `variants.xml` 解析失败；同时 Plant 3D 2026（Python 3）在中文 Windows 下默认以 `cp936`（GBK）写 `variants.map`，其中文子目录路径（`仪表\`、`管件\` 等）按 UTF-8 读取时会乱码。
  - **2026-12-21 实测命中的 10 处非法字符**：`<=0为FF`、`<=0表示仅垫片`、`<=0 表示无筋直凸台`、`<=0 表示按管径推导标准内径`（4 处 `<`），`>0=支耳式 LUG`（1 处 `>`），`Double Block & Bleed`、`OS&Y`（3 处）、`F&T`（共 5 处 `&`）。
- **正确写法（新建/修改脚本强制遵守）**：
  1. `@activate`、`@group`、`@param`、`@enum` 的 `TooltipShort`/`TooltipLong` **严禁**出现裸 `<`、`>`、`&`（以及控制字符）；
  2. 比较与连接词一律改写为安全中文或英文：`<=0` → `小于等于0` / `不大于0`、`>0` → `大于0`、`&` → `与` / `及` / `and`（如 `OS and Y` 或 `明杆支架式`、`Double Block and Bleed`、`浮球热静力式(F/T)`）；
  3. **部署子目录强制纯 ASCII（`p3d_*`）**：从 `v1.7.2` 起，部署目录统一改为纯英文 `p3d_flanges`/`p3d_fittings`/`p3d_valves`/`p3d_instruments`/`p3d_supports`/`p3d_equipment`/`p3d_specials`/`p3d_shxi_lok`，使 `variants.map` 全文件纯 ASCII（GBK 与 UTF-8 字节完全一致），即使客户手动执行 `PLANTREGISTERCUSTOMSCRIPTS` 也不会再写坏。`OneClickDeployService` 与 `CustomScriptRegistry.Repair()` 会自动无损迁移旧中文目录，绝不触碰用户自建目录与已有元件库/等级库。

### 铁律 27：原语导入归属区分 `varmain.primitiv` 与 `varmain.var_basic`（2026-12-24 `pyvariant` 实证）
- `varmain.primitiv`（及 `pyvariant`）原生导出 `BOX/CUBE/CYLINDER/CONE/TORUS/HALFSPHERE/ARC3D/ARC3D2/ARC3DS/ELLIPSE/LOFT/SPHERESEGMENT/ELLIPSOIDHEAD*/TORISPHERICHEAD*/PYRAMID/ROUNDRECT/ROUNDRECTA`（及 `PIPE`/常量），**真机无 `EXTRUSION`/`ROTATIONBODY`/`HEXPRISM`**；**`SPHERE`、`CORNERBOX` 仅属于 `varmain.var_basic`**（`LOFT` 为 pyvariant 原生，primitiv 与 var_basic 均可用）。
- 只写 `from varmain.primitiv import *` 却调 `SPHERE`（如 `YOULI_VALVE_BALL_Q61F_16S.py`）会在真机与离线沙箱均抛 `NameError`；凡使用 `SPHERE`/`CORNERBOX` 必须显式 `from varmain.var_basic import *`；`legacy` 的 `HEXPRISM`/`EXTRUSION` 仅离线可用，禁止写入真机脚本。

### 铁律 28：严禁同脚本声明仅大小写不同的 `@param` 参数名（2026-12-24 真机批测 B）
- C# `PresetReader` 使用 `StringComparer.OrdinalIgnoreCase` 建字典，同脚本出现 `D/d`、`H/h`、`L/l`、`B/b`、`T/t`、`R/r`、`A/a`、`ID/id` 会导致真机串值（60 个支吊架如 `HG_A5.py` 命中）。
- 必须改用语义后缀（如 `d_rod`/`d_bolt`/`H_total`），交付前用 `07_occ_offline_verification.md` §六.6 的扫描脚本清零。

### 铁律 29：禁止向 `CYLINDER` 传入非正半径或极薄空心环 `CYLINDER(O>0, H<3~5mm)`（2026-12-24 双版本真机批测 A2）
- `GF_StubEnd_BackingFlange.py` 首行小规格派生出负半径 `R=-0.672, H=2.5, O=6.8`，在 Plant 3D 2019/2026 均抛 `RuntimeError: eInvalidInput`；大径极薄空心环（`H < 3mm, R/H >= 25`）亦易触发 ACIS 退化。
- 规避：派生半径加正下限保护，薄环改用实心 `O=0` + 贯穿内孔布尔挖孔（并 `.erase()`）；`plant3d_occ`/`validate.py` 与 `check_scripts.py` 已在离线阶段拦截。

### 铁律 30：严禁对 `pointAt()` / `directionAt()` 返回的 `mPoint` 调用 `tuple(...)`（2026-12-24 双版本真机实证）
- 真机 `aqa.math.mPoint` **不可迭代**，`ELBOW_REDUCING_GBT12459.py` 中 `try: tuple(o_main.pointAt(1)) ... except: pass` 静默触发 `TypeError` 导致 Port 2 飞到 `(-76, 152, 0)` 并污染 `Entity.Bounds`。
- 规避：直接把 `o.pointAt(i)` 传给 `s.setPoint(...)` 或显式取 `(p.x(), p.y(), p.z())`，并用 `check_scripts.py` 清零 `MPOINT_TUPLE` 告警。

### 铁律 31：`setColor(ACI)` 只接受单个整数索引 `1..255`，多色构件须保留独立实体
- Plant 3D 真机 `body.setColor(aci)` **仅接受单个整数 ACI 索引**（`1..255` 转 RGB；`0`/`256` 为 ByBlock/ByLayer 忽略；传 `(255,0,0)` / `"red"` / `setColor(255,0,0)` / `setColor()` 均抛 `TypeError`；会话对象 `s.setColor(...)` 非合法 API）。
- 需要多色区分部件（如阀门本体与电动执行机构）时，各色部件应保留为**独立实体**（不要 `uniteWith` 合并成单实体，合并后整体沿用宿主颜色，宿主无色时才继承 `other.color`）。
- 离线 GUI（原生 OpenGL 与软件回退）、预览 `_32/_64/_200.png`、离屏四视图及 `standalone_occ_preview.py` 均自动按实体 ACI 着色（未设色保持默认灰），`_640.png` HLR 标注图始终保持白底黑线。

### 铁律 32：正六棱柱真机写法须用 3×`BOX` `intersectWith`，严禁 `uniteWith` 拼六角与调用 `EXTRUSION`/`HEXPRISM`
- Plant 3D 真机无 `EXTRUSION`/`ROTATIONBODY`，正六棱柱最少用 3 个 `BOX` 做 **2 次 `intersectWith`**（原始 **8 面 / 36 边**、干净无共面缝，模板见 `references/templates/00_templates_index.md`）。
- 严禁用 3×`BOX` + `rotateZ(±60/±120)` + `uniteWith` 拼六角（原始 32 面共面分片，易出对角三角缝且慢）；`check_scripts.py` 已内置 `HEX_UNION_PATTERN` 与 `NON_HOST_PRIMITIVE` 检查。`plant3d_occ.primitives` 中的 `HEXPRISM`/`EXTRUSION`（~0.33ms，快 ~84 倍）仅限 legacy 离线分析/预览使用，绝不注入沙箱。

## 四、用 OCC 离线引擎做建模与外形核验

> **依赖声明**：几何核验统一使用 `plant3d_occ`（基于 `OCP` 的 OpenCASCADE B-Rep 绑定；**推荐安装 `pip install cadquery-ocp-novtk==8.0.1.1.0`**——与 `cadquery-ocp` 同源同版本且保留 `OpenGl/AIS/V3d/HLRBRep`，但不依赖 VTK；完整包 `cadquery-ocp` 会强制带入 `vtk==9.6.2`，`import OCP` 即加载约 129MB 的 VTK DLL，打包会误入增大体积），**没有纯 Python 兜底内核**；缺少 OCP 会直接抛 `ImportError`（旧版 `pythonocc-core` 依赖已归档替代）。
> - `skills/` 提供规范与判定口径；
> - `plant3d_occ/` 提供可执行语义：`primitives/`（与 Plant 3D 对齐的 15 个体素与 `varmain.var_basic` 子函数）、`runner/sandbox.py`、`catalog/validate.py`、`catalog/preview.py`、`catalog/publish.py`。
> - 文档与代码冲突时以 `plant3d_occ/` 源码为准（`CYLINDER` 的 `O`、`ARC3D` 的 `D`、`BOX` 轴向都在 `primitives/native.py` 有唯一权威定义）。

### 1. 四条标准命令
```bash
# ① 出图：四档预览（32/64/200 着色带边线 + 640 HLR 标注，JSON 报告到 stdout）
PYTHONPATH=legacy python -m plant3d_occ --render-preview pyscripts/custom_scripts/03_valves/VALVE_BALL.py --output-dir out/

# ② 发布判定：几何有效性 + 悬空/焊合 + 端口 + 包围盒 + 同名 CSV（退出码 0/1）
PYTHONPATH=legacy python -m plant3d_occ.catalog.validate pyscripts/custom_scripts/03_valves/VALVE_BALL.py
PYTHONPATH=legacy python -m plant3d_occ.catalog.validate <目录> --json

# ③ 原语契约校验（19 项）、静态预检与全库外形体检
python legacy/skills/plant3d-python-cad-generator/scripts/verify_primitives.py
python legacy/skills/plant3d-python-cad-generator/scripts/check_scripts.py pyscripts/custom_scripts --json
python legacy/skills/plant3d-python-cad-generator/scripts/verify_shapes.py --root pyscripts/custom_scripts --json

# ④ 直接取用原厂构件（从 vendor_py311.zip 读源码，无需磁盘散文件）
PYTHONPATH=legacy python -m plant3d_occ --vendor-component cpbd --output-dir out/
```

### 1.1 原厂构件按需取用（不落盘）

原厂脚本的真源是 `plant3d_occ/vendor_libs/vendor_py311.zip`（仿 Plant 3D 的
`variants.zip`）。要查原厂构件的源码、参数或中文名，走 `vendor_store`：

```python
from plant3d_occ.catalog.vendor_store import get_vendor_store

store = get_vendor_store()
store.count()                    # 2930 个 A 级可摆放构件
store.categories()               # 5 大分类
store.source_for("cpbd")         # 源码文本
store.find("cpbd")               # 中文名 / 原厂分组 / 原厂模块路径
session, entry, shapes = store.run("cpbd")   # 直接执行
```

`pyscripts/system_defaults/` 是**可再生缓存**（不入 git），GUI 需要物理路径时
自动从 zip 物化；删掉会自动重建。详见 `09_vendor_zip_store.md`。

### 2. 出图硬约束
- 必须**执行真实脚本**、由真实 B-Rep 生成等轴测着色带黑边图，**严禁**用手写近似网格或纯线框示意替代。
- 输出固定 4 张、与脚本同目录、**文件后缀就是尺寸**：`<stem>_32.png` / `<stem>_64.png` / `<stem>_200.png` / `<stem>_640.png`。
  - `_640.png` = **HLR 消隐线 + 参数名标注**（白底黑线，2× 超采样抗锯齿，发布主图）；
  - `_32 / _64 / _200` = **着色带边线**轴测图（白底、默认灰面或按 `setColor(ACI)` 逐体着色、黑边、**RGB 无 alpha 透明**、2× 超采样抗锯齿）；
  - 禁止 `_iso.png` / `_hd.png` 旧命名，禁止把图放 `previews/` 子目录。
  桌面交互视口（`gui/ocp_viewer.py`）默认走原生 OCP OpenGL（普通 `QWidget` + `Aspect_NeutralWindow` + 左下角 `TriedronDisplay` + `QTimer(0)` 合帧防卡顿；可用 `PYTHONPATH=legacy python -m plant3d_occ --check-native-viewer --output-dir out/` 自检），OpenGL 不可用时自动切回带左下角 XYZ 坐标轴的软件回退视口。批量离屏预览默认走**纯 CPU 软件光栅器**（`open_offscreen_display(prefer_native=False)`，设 `P3DPYPAD_NATIVE_OFFSCREEN=1` 时启用原生 OpenGL），避免无窗口子进程批量发布时 FBO 抓图白屏/黑边（细则见 `references/api/07_occ_offline_verification.md`）。
- 脱离本仓库（只装了 skill）时，用自包含脚本 `scripts/standalone_occ_preview.py`：
  ```bash
  python <skill_dir>/scripts/standalone_occ_preview.py <脚本.py> --out-dir out/
  ```
  它依次探测 `plant3d_occ` → `cadquery-ocp (OCP)`，纯 OCP 迷你会话原语语义与 Plant 3D 真机严格对齐（含椭圆 `CYLINDER`、偏心 `CONE`、放样 `ARC3D/PYRAMID/ROUNDRECT`、`CORNERBOX`、`ELLIPSOIDHEAD/SEGMENT`、`pointAt().x()` 及 `var_basic`/`divsub` 常用件；未支持原语直接抛 `NotImplementedError` 绝不静默产出错形），并跑真实布尔、`BRepCheck_Analyzer`、`>2 mm` 悬空判定与 CSV 全量规格回归。

### 3. 核验指标（顺序不可颠倒）
1. **能跑通**：沙箱不抛异常且 `shapes` 非空；
2. **几何非空**：包围盒三个方向厚度均 `> 0`；
3. **B-Rep 有效**：`BRepCheck_Analyzer(...).IsValid()`；
4. **无悬空**：实体两两间距 `≤ 2 mm`；
5. **内孔贯通**：流道打通、壁厚非负；
6. **消隐干净**：外轮廓光滑、遮挡区无杂乱虚线。

### 4. Python API
```python
from plant3d_occ.runner.sandbox import run_script_in_sandbox
from plant3d_occ.renderer.offscreen import render_occt_viewer

session, entry_name, shapes = run_script_in_sandbox(
    "pyscripts/custom_scripts/01_pipe_fittings/ELBOW_90.py")
render_occt_viewer(shapes, output_png_path="cad_renders/ELBOW_90_views.png",
                   show_gui=False, render_mode="hlr")
```

## 五、无人值守真机验收

检测到 `acad.exe` 时，用 `scripts/unattended_runner.py`（或项目内 `tools/autocad_runner/unattended_runner.py`）拉起真机流水线：

```bash
python <skill_dir>/scripts/unattended_runner.py --scripts-dir pyscripts/custom_scripts --output-dir pyscripts/cad_renders --close-after
# 双版本（2019/2026）真机批测后与离线 OCP 自动归类对拍（初筛 --tol 0.08，严格验收 --tol 0.01）：
python <skill_dir>/scripts/compare_real_machine.py --p3d batch_report.json --ocp ocp_report.json --tol 0.01 --out diff_report.json
```

> ⚠️ 安全提示：该脚本会修改当前用户的 AutoCAD 注册表（`SECURELOAD=0`、向 `TRUSTEDPATHS` 注入工程目录），仅用于本地无人值守测试；共享机器请先确认。

机制与故障排查见 `references/api/08_unattended_cad_runner.md`。

真机批量建模与离线 OCP 包围盒对拍：

```bash
python tools/auto_validate/plant3d_suite.py --year 2019 --scripts-dir <dir> --output-dir <out>
```

- 产物 `batch_report.json` 记录真机 `Entity.Bounds`（含脚本原点 `(0,0,0)`）；与离线 OCP 对比时须取 **`bbox ∪ {(0,0,0)}`**（或比较三边排序尺寸，容差 **8%**）并核对端口，切勿把含原点的支吊架跨度差（如 `HG_P1`/`HG_Y1`）误判为几何错误。
- 变径弯头 `ARC3D2(D != D2)` 若与 `OF=-1` 共面内腔差集组合（如 `ELBOW_REDUCING_GBT12459.py`），Plant 3D 2019 ACIS 可能出现包围盒膨胀；默认用 `OF=0`（实心）或外延切刀避开共面（细则见 `references/api/07_occ_offline_verification.md` §六.7）。

## 六、判断"反编译源码是否真的对齐原厂"

**不要靠肉眼判断**。本仓库用 Python 3.11 把反编译源码重新编译，再与原厂
`variants.zip` 的 `.pyc` **逐指令对拍**：

```powershell
# --py311 要指向真正的 Python 3.11（3.12 的 dis 指令表不同，会误报差异）
python tools\verify_vendor_bytecode.py --root "D:\植物3D原厂提取" `
  --py311 "C:\Python311\python.exe" --tiers A,C
```

当前基线：7248 个模块中 **7186（99.1%）函数体与原厂逐指令一致**，61 个仅等价
写法差异，1 个含 class 定义无法还原。

若某个构件跑不通，**先确认是不是反编译问题**：

```powershell
# 只测 A 级：zip 按需取用 vs 磁盘散文件，逐个比对实体数/端口数/成败
python tools\verify_vendor_zip_components.py --workers 8
```

- 两条路径结果**不一致** → 是反编译问题，回去改 `plant3d_occ/decompiler_py311.py`；
- 两条路径结果**一致但都失败** → 是原厂脚本自身缺陷（例如默认参数为 `None`），
  不要继续在反编译器上找原因。

方法与命令详见 `references/api/09_vendor_zip_store.md`。

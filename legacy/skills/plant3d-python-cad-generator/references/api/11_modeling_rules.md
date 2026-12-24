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

### 铁律 11：`CYLINDER` 的 `O` 在 Plant 3D 与离线 OCC (cadquery-ocp / OCP) 沙箱语义一致
两套内核都把 `O` 当内孔半径。仅当 `0 < O < R-1e-4` 挖孔；`O>=R` 或 `O<=0` 为实心。壁厚 `t` 用 `O = R - t` 反算。只有喂给**非本仓库**的其他解析器时，才退回 `O=0.0` + 内圆柱差集。

### 铁律 12：同形构件去重 + CSV 预设驱动与数据完整性防御
图集中外形一致、只因材质/温度/附件差异而多代号的构件，合并为 1 个 `.py` + 1 个同名 `.csv`（首列 **`PartNumber`** 含代号，如 `ZD_80030_10`；必须含 **`DataSource`** 列，UTF-8 无 BOM），并附 `DEDUP_INDEX.csv` 映射。旧文件里的 `预设名` 列读取端仍兼容，但新/改 CSV 与 `verify_catalog.py --strict` 一律按 `PartNumber` 口径。
- **数据完整性防御**（体检清单见 `references/api/07_occ_offline_verification.md`）：
  - **错误症状**：发布后多规格行退化为同一尺寸、部分规格行被静默跳过、缺少必填列被 `inspect_script` 拒发，或脚本在注册/运行时因缺 `varmain.divsub.*`/`math` 导入报 `NameError`。
  - **根因**：CSV 列名与 `@param` 参数名不一致、参数列整列空白、首行预设与脚本签名默认值脱节、额外列未靠 `**kw` 透传，或遗漏 `varmain.divsub.*`/`import math` 导入（见 `e98c65b`）。
  - **正确写法**：首列固定 `PartNumber`，并保留/补充 `DataSource` 列（可追溯标准/样册来源，单行白名单表须含 `工程参考（单规格）`）；首行作为默认预设与脚本默认值严格一致；所有必填参数（`LENGTH/LENGTH0/ANGLE/INT/BOOL/ENUM`）列名与参数名逐一对应且**禁止整列空白**（空值会被 `_build_size` 抛 `参数 X 为空` 跳过或退化为硬编码默认）；额外元数据列靠脚本 `**kw` 透传；`EndType` 必须使用官方枚举（`PL/SW/TH/THDM/THDF/WF/FL/BV/BW/CL/GR/EF` 等），严禁写未定义的 `WAF`/`WAFER`（如对夹阀 `VALVE_BUTTERFLY_WAFER`/`VALVE_BUTTERFLY_PNEU`/`VALVE_CHECK_WAFER` 已由 `WAF` 修正为 `WF`，并在 `model.py::_end_type` 通过 `_END_TYPE_ALIASES = {"WAF": "WF", "WAFER": "WF"}` 兜底归一化）；DN 递增且无 `D_FL < D` 尺寸倒挂；发布前必跑首行/末行/最小/最大边界行全量规格回归与 `python tools/verify_catalog.py --strict --strict-defaults`。

### 铁律 13：图集与 OCC (OCP) 实体 1:1 对照核验
图集诊断时在临时目录输出 `<ID>_atlas.png` 与真实 OCC (OCP) 渲染 `<ID>_render.png`，拼成 `<ID>_compare.png` 同屏对照。
- **允许**多实体但两两包围盒间距 `≤ 2 mm`（螺母贴板、衬板相切的焊合件；OCC 在相切处可能保留多壳，间距 ≤ 2 mm 属正常焊合件）。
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

### 铁律 15：`s.setLinearDimension` 只用 3 个位置参数 + 必须声明 `Ask4Dist=True`
`s.setLinearDimension('ParamName', pt1, pt2)`。严禁关键字参数（宿主 `METH_VARARGS` 会抛 `TypeError: takes no keyword arguments`）。`pt1/pt2` 为三维元组，几何距离等于参数值。
- **凡调用 `s.setLinearDimension` 的脚本，其对应尺寸参数的 `@param(...)` 必须写 `Ask4Dist=True`**（如 `@param(L=LENGTH, ..., Ask4Dist=True)`）；`verify_catalog.py` 缺少时会报 `[7-Ask4Dist]` 阻断。PE/FRP 34 个脚本曾因漏写被门禁拦下。

### 铁律 16：发布元数据五件套完整

| 项 | 要求 | 缺失后果 |
| :--- | :--- | :--- |
| `@activate` | 含 `Group/TooltipShort/TooltipLong/LengthUnit="mm"/Ports` | 没有 `Group` 会被 GUI 过滤，不进发布列表 |
| `@group` | `@group("MainDimensions", TooltipLong="…")`，`TooltipLong` 不可省 | 参数分组说明为空 |
| `@param` | 每个参数都有 `TooltipShort` **和** `TooltipLong` | 属性面板空白，`.peqx` 描述退化为脚本名 |
| 同名 CSV | `<脚本名>.csv`（UTF-8 无 BOM），首列 **`PartNumber`**、含 **`DataSource`** 列，其余列与参数名逐一对应 | 校验拒绝：`不可发布：没有同名 CSV`；`verify_catalog` 报 `[2-Schema]` / `[2-BOM]` |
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
- **`_PNP` 视图必须覆盖全部 `PnPBase.PnPClassName`，不只 Valve/Support**：`Nipple_PNP`、`Coupling_PNP`、`Elbow_PNP`、`Tee_PNP`、`Cross_PNP`、`Reducer_PNP`、`Pipe_PNP` 等缺任意一个，`PartRepository.SelectParts("<Class>")` 会**静默返回空**（不抛异常）——桥架库 `P3dPyPadCableTray` 就是因缺 `Nipple_PNP`/`Coupling_PNP` 导致 `PYTRAYCONV` 反复误报"未找到 Nipple 类别零件"（表里实际有 30 行）。发布前跑 `10_catalog_and_spec_generation.md §2.5` 的检查 SQL，用 `_ensure_pnp_view(con, cls, force_recreate=True)` 补齐。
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
- **错误症状**：给 `ELLIPSOIDHEAD` 传 `H=` 或 `A=` 试图控高在真机完全无效（如 `EQ_TANK_CRYO_DOUBLE_WALL` 真机顶高恒为 `18560.509`、`EQ_HEAD_LIBRARY` 恒为 `445.156`）；传位置参数（如 `ELLIPSOIDHEAD(s, 800, 400)`）更会直接抛 `TypeError: p3dprimitive() takes exactly 1 argument`。
- **根因**：Plant 3D 真机 `ELLIPSOIDHEAD` 只接受关键字 `R=`，所有额外关键字（`H=`/`A=`/`R2=` 等）均被静默忽略，实际高度恒为 **`0.5089454 × R`**（非 `0.5 × R`）；`legacy/plant3d_occ` 已同步对齐。
- **正确写法**：只写 `o_dome = ELLIPSOIDHEAD(s, R=r_v)`，再通过 `float(o_dome.parameters()['H'])` 读取真实高度做顶置接管定位；需要自定义高度的封头请改用可参数化体素（`ELLIPSOIDSEGMENT` / `HALFSPHERE` / `TORISPHERICHEAD`，注：`ELLIPSOIDHEAD2` 与 `TORISPHERICHEAD*` 尚未做真机矩阵验证），并用 `check_scripts.py` 检查 `ELLIPSOIDHEAD_EXTRA_KW` 告警。

### 铁律 23：`IsoSymbol` / `SKEY` 必须命中官方白名单并与 `TYPE`、端型匹配（对照表见 `references/api/07_occ_offline_verification.md`）
- **错误症状**：Plant 3D 出 ISO 轴测图时，构件被渲染成**通用方块**，或类别符号错乱（如 U 型螺栓被误判为紧固件、垫片挂在法兰下）。
- **根因**：`SKEY` 不在 Plant 3D 2026 官方 `IsoSkeyAcadBlockMap.xml` 精确白名单或 `XX??` 两字母前缀通配内；`TYPE` 与 `SKEY` 错配（如 `TYPE=BEND,SKEY=BEBW` 用于弯头、`TYPE=REDUCER-CONCENTRIC,SKEY=REBW`、`TYPE=CAP,SKEY=CPBW`、`TYPE=INSTRUMENT,SKEY=INST`）；或杜撰无效 SKEY（`INST/SPCL/WOBW/CPSW/FLLJ/FLTH/PLTH/ACTU`）。
- **正确写法**（权威实现见 `plant3d_occ/catalog/model.py::normalize_iso_symbol()`）：
  1. **白名单准入**：只用官方精确 SKEY（如 `KABW/FLBL/FLWN/FLSO/FLSE/FLSC/WTBW/SKSW/GASK/SPRG/HANG/GUID/ANCH/DUCK/SKID`）或 4 字符 `XX??` 前缀（如 `EL/RC/RE/TE/CR/CO/UN/VB/VT/VG/VC/VY/RV/II/ID`）；
  2. **端型决定后缀**（`_END_TO_SKEY_SUFFIX`）：`BV/BW/PL → BW`、`SW → SW`、`TH/THDM/THDF/SC → SC`、`FL/WF → FL`、`CL/GR → CL`（默认 `BW`）；
  3. **类别归一化口诀**：支吊架优先独立分类（`SPRG/HANG/GUID/ANCH/DUCK/SKID`，`UBOLT/CLAMP` 归 `ANCH`，防止含 `BOLT` 字样误判为紧固件）；垫片用 `TYPE=GASKET,SKEY=GASK`，螺栓组用 `TYPE=BOLT`（无 SKEY）；弯头用 `TYPE=ELBOW,SKEY=EL<端型>`，同心大小头用 `RC<端型>`，管帽用 `KA<端型>`，盲板用 `TYPE=FLANGE-BLIND,SKEY=FLBL`，支管座用 `TYPE=OLET` 配 `WTBW/SKSW/THSC`。

### 铁律 26：装饰器文案（`TooltipShort`/`TooltipLong`）严禁出现 XML 非法字符 `<`、`>`、`&`（2026-12-21 复盘）

- **错误症状**：执行 `PLANTREGISTERCUSTOMSCRIPTS` 后，Spec Editor「创建新元件 → Plant 3D 参数化图形」**看不到任何自定义脚本**，Plant 3D 2026 插入自定义零件**全部报「找不到表示指定的零件的符号。」**；用 `xml.etree.ElementTree.parse` 校验 `variants.xml` 报 `not well-formed (invalid token): line 2268, column 62`。
- **根因**：Plant 3D 自带的 `PLANTREGISTERCUSTOMSCRIPTS`（`varmain.custom.dumpAll()`）往 `variants.xml` 写 `<Data id="...">...</Data>` 时**不做 XML 转义**，脚本 `@activate` / `@group` / `@param` 的 `TooltipShort`/`TooltipLong` 里的 `<`、`>`、`&` 会原样写进 XML，导致整份 `variants.xml` 解析失败；同时 Plant 3D 2026（Python 3）在中文 Windows 下默认以 `cp936`（GBK）写 `variants.map`，其中文子目录路径（`仪表\`、`管件\` 等）按 UTF-8 读取时会乱码。
  - **2026-12-21 实测命中的 10 处非法字符**：`<=0为FF`、`<=0表示仅垫片`、`<=0 表示无筋直凸台`、`<=0 表示按管径推导标准内径`（4 处 `<`），`>0=支耳式 LUG`（1 处 `>`），`Double Block & Bleed`、`OS&Y`（3 处）、`F&T`（共 5 处 `&`）。
- **正确写法（新建/修改脚本强制遵守）**：
  1. `@activate`、`@group`、`@param`、`@enum` 的 `TooltipShort`/`TooltipLong` **严禁**出现裸 `<`、`>`、`&`（以及控制字符）；
  2. 比较与连接词一律改写为安全中文或英文：`<=0` → `小于等于0` / `不大于0`、`>0` → `大于0`、`&` → `与` / `及` / `and`（如 `OS and Y` 或 `明杆支架式`、`Double Block and Bleed`、`浮球热静力式(F/T)`）；
  3. **部署子目录强制纯 ASCII（`p3d_*`）**：从 `v1.7.2` 起，部署目录统一改为纯英文 `p3d_flanges`/`p3d_fittings`/`p3d_valves`/`p3d_instruments`/`p3d_supports`/`p3d_equipment`/`p3d_specials`/`p3d_shxi_lok`，使 `variants.map` 全文件纯 ASCII（GBK 与 UTF-8 字节完全一致），即使客户手动执行 `PLANTREGISTERCUSTOMSCRIPTS` 也不会再写坏。`OneClickDeployService` 与 `CustomScriptRegistry.Repair()` 会自动无损迁移旧中文目录，绝不触碰用户自建目录与已有元件库/等级库。
### 铁律 27：原语导入归属严格区分 `varmain.primitiv` 与 `varmain.var_basic`（2026-12-24 `pyvariant` 实证）
- **错误症状**：脚本仅写 `from varmain.primitiv import *` 却调用 `SPHERE(s, R=...)`（如 `YOULI_VALVE_BALL_Q61F_16S.py`），在 Plant 3D 2019/2026 真机直接抛 `NameError: global name 'SPHERE' is not defined`。
- **根因**：依据 `PnP3dACPUtilsRX.arx` `PyInit_pyvariant` 实测导出表，`varmain.primitiv` 原生包含 `BOX/CUBE/CYLINDER/CONE/TORUS/HALFSPHERE/ARC3D/ARC3D2/ARC3DS/ELLIPSE/LOFT/SPHERESEGMENT/ELLIPSOIDHEAD*/TORISPHERICHEAD*/PYRAMID/ROUNDRECT/ROUNDRECTA` 及 `PIPE`/常量，**不包含 `EXTRUSION`/`ROTATIONBODY`/`HEXPRISM`**；**`SPHERE`、`CORNERBOX` 仅属于 `varmain.var_basic`**（`LOFT` 为 pyvariant 原生）。
- **正确写法**：凡使用 `SPHERE`/`CORNERBOX` 或 `var_basic` 子函数的脚本，必须显式写 `from varmain.var_basic import *`；离线沙箱与 `standalone_occ_preview.py` 已按真机口径拆分导出，`legacy` 的 `HEXPRISM`/`EXTRUSION` 仅离线可用、绝不注入沙箱。

### 铁律 28：严禁同一脚本声明仅大小写不同的 `@param` 参数名（2026-12-24 真机批测 B，60 个支吊架命中）
- **错误症状**：`HG_A5.py` 等 60 个 `supports` 脚本在离线 OCP 正常，但真机加载 CSV 预设时尺寸严重错乱（如 `d` 被赋了 `D=114.3` 的值，导致 X 跨度从 `33.6 mm` 涨到 `320.04 mm`）。
- **根因**：P3dPyPad 的 C# `PresetReader` 使用 `StringComparer.OrdinalIgnoreCase` 构造参数表，忽略大小写重名时保留先出现的列，导致 `D/d`、`H/h`、`L/l`、`B/b`、`T/t`、`R/r`、`A/a`、`ID/id` 串值。
- **正确写法**：同一脚本与同名 CSV 严禁出现仅大小写不同的参数名，一律改用语义后缀（如 `d_rod`、`d_bolt`、`H_total`、`h_plate`、`l_arm`、`t_wall`），并在交付前执行大小写冲突扫描（见 `07_occ_offline_verification.md` §六.6）。

### 铁律 29：禁止向 `CYLINDER` 传入非正半径或极薄空心环 `CYLINDER(O>0, H<3~5mm)`（2026-12-24 双版本真机批测 A2）
- **错误症状**：`GF_StubEnd_BackingFlange.py` 在 Plant 3D 2019 与 2026 真机均抛 `RuntimeError: eInvalidInput`。
- **根因**：① 小规格 CSV 首行（`GF-8007: D=16, PCD=16, DB=15`）下派生半径 `r_collar = min(r_pipe*1.44, PCD/2 - DB*0.58) = -0.7`，传入 `CYLINDER(s, R=-0.672, H=2.5, O=6.8)` 必崩；② 大径极薄空心环（`O > 0` 且 `H < 3~5 mm`、`R/H >= 25`）在 ACIS 下易退化。
- **正确写法**：所有派生半径/高度必须加正下限保护（`max(r_min, ...)`）；薄环/垫片改用实心圆柱 `O=0` + 贯穿内孔圆柱布尔 `subtractFrom` + `.erase()`，或加厚 `H` / 改 `BOX` 拼接。`plant3d_occ` + `validate.py` 与 `check_scripts.py` 已在离线阶段自动拦截。

### 铁律 30：严禁对 `pointAt()` / `directionAt()` 返回的 `mPoint` 调用 `tuple(...)`（2026-12-24 双版本真机实证）
- **错误症状**：`ELBOW_REDUCING_GBT12459.py` 在 Plant 3D 2019 与 2026 真机包围盒均异常膨胀到 `Y_max = 152`、`X_min = -76`，端口 2 飞到 `(-76, 152, 0)`，但离线 OCP 未报错。
- **根因**：真机 `aqa.math.mPoint` C++ 对象**不可迭代**，脚本中 `try: p2 = tuple(o_main.pointAt(1)) ... except Exception: pass` 在真机触发 `TypeError` 并被静默吞掉，端口退回错误兜底坐标并被 `Entity.Bounds` 计入包围盒。
- **正确写法**：直接将 `o.pointAt(i)` / `o.directionAt(i)` 传给 `s.setPoint(...)`，或显式取属性 `(p.x(), p.y(), p.z())`；不要用 `except Exception: pass` 吞掉端口提取异常，并在提交前用 `check_scripts.py` 清除 `MPOINT_TUPLE` 告警。
### 铁律 31：`setColor(ACI)` 仅接受单个整数索引 `1..255`，多色构件须保留独立实体
- **错误症状**：脚本调用 `b.setColor(255, 0, 0)`、`b.setColor((255, 0, 0))` 或 `b.setColor("red")` 在 Plant 3D 真机直接抛 `TypeError`；或把不同颜色的子件 `uniteWith` 合并后整件变成单一颜色。
- **根因**：Plant 3D 真机 `setColor` 仅接受单个整数 ACI（AutoCAD Color Index，`1..255` 有效，`0`/`256` 为 ByBlock/ByLayer 忽略），不支持 RGB 元组/字符串/多参，会话对象 `s` 也不支持 `setColor`；布尔并集后只剩单一实体，无法保留多色分区。
- **正确写法**：
  1. 仅传单个整数 ACI（如 `o_body.setColor(1)` 红、`o_act.setColor(5)` 蓝、`o_cap.setColor(8)` 深灰）；
  2. 多色构件保持各色部件为独立实体（互不 `uniteWith`，且两两贴合间距 `≤ 2 mm` 以通过无悬空校验）；若合并，`uniteWith(other)` 保留宿主色（仅宿主未设色时继承 `other.color`）；
  3. 离线 GUI（原生 OpenGL 与软件回退）、四档预览的 `_32/_64/_200.png`、离屏四视图与 `standalone_occ_preview.py` 均按实体 ACI 着色，未设色实体保持默认钢灰；`_640.png` HLR 标注图保持白底黑线。
### 铁律 32：正六棱柱真机写法须用 3×`BOX` `intersectWith`，严禁 `uniteWith` 拼六角与调用 `EXTRUSION`/`HEXPRISM`
- **错误症状**：用 3 个 `BOX` + `rotateZ(±60/±120)` + `uniteWith` 拼六角螺母时，B-Rep 产生 32 面 / 108 边共面分片，未合并或合并失败时在视口/预览中显示对角三角拼缝，且布尔开销高；在真机脚本中调用 `EXTRUSION`/`HEXPRISM` 会直接报 `NameError`（Plant 3D 真机 `pyvariant` 无拉伸原语）。
- **正确写法**：
  1. 真机兼容脚本统一使用 3×`BOX` + 2 次 `intersectWith`（`b1=BOX(s,L=af,W=h,H=af*1.35)` 与 `rotateZ(60)`/`rotateZ(120)` 求交，原始即 8 面 / 36 边干净无拼缝，体积与解析值一致，见 `references/templates/00_templates_index.md`）；
  2. 离线批量分析/预览需要极致效率时（~0.33 ms/个 vs 布尔 ~27.6 ms/个），可在非真机离线 Python 代码中直接从 `plant3d_occ.primitives` 导入 `HEXPRISM`/`EXTRUSION`；
  3. 提交前运行 `check_scripts.py` 清除 `HEX_UNION_PATTERN` 与 `NON_HOST_PRIMITIVE` 提示。

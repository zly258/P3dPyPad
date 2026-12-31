# 14 · Plant 3D Catalog Contract 分类契约、数据库规则与验收矩阵

> **核心原则**：**脚本正确 → 几何测试通过 → 元件库可用 → 等级库可用 → 实际管道连接成功** 是五个独立验收阶段，严禁相互替代。
> 创建或修复元件库/等级库时，**必须以目标 Plant 3D 版本中同类、同端口类型、已在真机验证可用的原厂库元件为参考模板**，禁止只复制几何数据或凭经验猜测数据库字段。

---

## 1. 通用硬规则（所有构件）

1. **命名与唯一性**：脚本文件名、注册函数名、`ContentGeometryTemplate` 必须一致且唯一；严禁重名覆盖原厂脚本；不擅自修改已入库脚本的参数名。
2. **装饰器与端口字符串**：`@activate`/`@group`/`@param`/`@enum` 必须准确声明；`Group`、`Ports`、`FirstPortEndtypes`（适用时）、`LengthUnit` 与真实类别一致；`Ports` 统一写为**字符串**（如 `Ports="1"`、`Ports="2"`），防止整数型在部分注册/解析链路异常。
3. **端口与坐标约定**：`Ports` 数量须与脚本 `s.setPoint()` 及库端口记录数量/顺序一致，方向向量非零且位于合理连接面；常规通流与管嘴脚本沿 `+X` 轴建模（`S1` 在 `(0,0,0)` 指向 `(-1,0,0)`），其余类别遵从对应原厂脚本约定。
4. **公称径 vs 实际外径**：`NominalDiameter` 与 `MatchingPipeOd` 严禁混用（DN100 不等于 OD100）；对于明确按外径系列命名的塑料/卡套管系（如 SHXI/PE/FRP），需标注 `OD 系列` 依据而非默认混用；多端口构件的每个端口分别校验。
5. **连接属性一致性**：单位、`EndType`、`PressureClass`、`Facing`、壁厚、材料、设计标准必须与真实规格及项目连接规则一致。
6. **特殊值语义**：禁止把所有缺失参数强制补 `0`，禁止为未公开数据伪造尺寸；保留 `R=0`、`L=-9`、`OF=-1` 等原厂哨兵值语义。
7. **禁止保留参数名**：`@param(ID=STRING, ...)` 等会与 `PnP3dACPAdapter.arx` 内部保留名冲突（曾导致 `ZD_561` 等 242 个支吊架测试正常但进等级库失败），严禁写入 `@param` 与 `ContentGeometryParamDefinition`。
8. **XML 安全转义**：`TooltipShort`/`TooltipLong` 等字符串中不得出现未转义 `<`、`>`、`&` 或非法引号，确保注册 XML（`variants.xml`/`ScriptGroup.xml`/`<stem>.xml`）合法。
9. **缩略图与 ISO 符号语义**：`_32/_64/_200.png`（及本仓库要求的 `_640.png` HLR 尺寸图）只是预览，不代表三维符号可生成；`Iso Symbol Type`/`SKEY` 是等轴测语义，不能替代 `ContentGeometryTemplate`。
10. **版本与缓存隔离**：运行 `PLANTREGISTERCUSTOMSCRIPTS` 后核对 `variants.map`、`variants.xml`、`ScriptGroup.xml`、`<stem>.xml` 与 `.pyc`；更新后必须**重启 Plant 3D 与 Spec Editor**；禁止跨版本随意复用 `.pyc` 或覆盖原厂索引。

---

## 2. 七大类别专属契约

### 2.1 直管、短管、弯头、弯管、异径管、接头
- **常规圆形直管（`Pipe`）一般不需要编写自定义 Python `.py` 脚本**，只需在元件库/等级库中录入真实规格数据（`NominalDiameter`、`MatchingPipeOd`、`WallThickness`、`LinearWeight`、`Material`、`EndType`、`Schedule` 等），并绑定 Plant 3D 原生内置 `CPP` 模板：
  - `ContentGeometryTemplate = 'CPP'`
  - `ContentGeometryParamDefinition = 'D=<MatchingPipeOd>,L=-1,OF=-1'`（`D` 为真实外径 mm，`-1` 表示自动长度/偏移哨兵值）
  - `ContentIsoSymbolDefinition = 'TYPE=PIPE'`（**严禁写 `SKEY=PL`**，那是丝堵符号）
  - `Pipe.Length = 0.0`、`Pipe.UseFixedLength = 0`（变长直管，**严禁填 `4000`/`6000` 或 `NULL`**）
  - **`EndType` 严格遵循 `DefaultConnectorsConfig.xml`**：承插/热熔/溶剂粘接/卡套管（如 PP-R/PE/UPVC/导管）直管必须用 **`PL`**（`Socketweld: PL <-> SW`），**严禁把直管标为 `SW`**；对焊直管用 `BV`；沟槽直管与管件统一用 **`GRV`**（**严禁 `GR`**）
  - **禁止多余 `(Native CPP)` 标记**：`PartFamilyLongDesc`/`PartSizeLongDesc`/`ShortDescription` 不得写入 `(Native CPP)` 文本
  - **多壁厚/多系列分族**：如 `S2.5/S3.2/S4/S5` 或 `S1/S2` 必须拆分为独立 `PartFamilyId` 并填 `Schedule` 与 `WallThickness`，严禁同一 `Pipe` 族内出现重复 `(NominalDiameter, PressureClass, Schedule)`
  - 仅**非圆形特殊截面**（如槽式电缆桥架矩形直段 `CT_STRAIGHT`）才需要自定义直段脚本。
- 常规通流为双端口；区分 `DN`、`OD`、壁厚与长度（不同原厂脚本中 `D` 含义可能不同）。
- 弯头核对角度、弯曲半径、端部直段与壁厚（部分原厂 `R=0` 表示自动计算）。
- 同/偏心异径管分别验证大小端口 `NominalDiameter` / `NominalDiameter2`、`MatchingPipeOd` / `MatchingPipeOd2` 及偏心距，避免 `L1+L2` 耗尽过渡长度。
- 螺纹/承插/对焊/卡箍/BV 等端型须与几何与连接规则同步。
- **桥架多高同宽特殊约定（P3dPyPadCableTray）**：采用 `NominalDiameter = W + H/1000`（如 `400×150 → 400.15`、`400×200 → 400.2`），`MatchingPipeOd` 保留真实高度 `H`，消除同宽不同高尺寸冲突。

### 2.2 三通、四通、支管座及多通构件
- 三通 3 端口、四通 4 端口；主管与支管顺序按原厂类别模板确认。
- 异径规格必须显式记录各端口独立 `DN`/`OD`/`EndType`/壁厚（如 `NominalDiameter2`）。
- 支管座遵循原厂 Olet 约定，禁止用普通三通冒充。
- 等级库 `.pspx` 的 `content/branchtable.xml` 必须维护主管×支管分支映射与优先级。

### 2.3 法兰、盲板、垫片、螺栓组件
- 法兰核对管外径、法兰外径、厚度、密封面、节圆、孔径/孔数；盲板不得虚构第二通流端口。
- 垫片/螺栓组须与法兰满足 `(ND, PressureClass, Facing)` 连接规则。
- `BoltSet` 无须独立三维脚本，但须核对数量、直径、长度与 `IsLugSet`：**法兰连接 `IsLugSet=0`，对夹/凸耳阀门配对 `IsLugSet=1`**；`NumberInSet` 为纯整数字符串、`PartCategory='Fasteners'`、`ComponentDesignation=NULL`。
- 严禁脚本实体已画螺栓而 Plant 3D 又自动叠加 `BoltSet` 导致重复算量。

### 2.4 阀门、控制阀、执行机构
- 手动、蜗轮、气动、电动等不得混用同一型号记录；独立执行机构应与整体建模阀门区分，防止重复生成或符号缺失。
- **`Valve` 表专用字段**：必须填全 `ActuatorHeight`、`ActuatorWidth`（注意非脚本参数 `H`/`W`，亦非拼写错误的 `ActuatorWidht`）、`ActuatorType`、`ValveBodyType`、`OperatorType` 及 `Length`（2026 起 Spec Editor 中覆写执行机构高/宽行为有变化，详见官方说明）。
- 二/三/四通阀门分别验证端口数量、方向与顺序；角式阀 `ValveAlignment='Angle'`；**严禁单端口元件声明 `Group="Valve", Ports="1"`**（会写成单口 `Inline` 阀门触发找不到符号，单口附件须改用 `Group="Cap", Ports="1"`）。

### 2.5 设备管嘴（Nozzle）
- **直管嘴（`StraightNozzle`）**：官方示例 `Group="StraightNozzle,Nozzle"`、`Ports="2"`；
- **人孔/手孔（`ManHandWay`）**：对照官方 `CMANHOLE`，使用 `Group="Nozzle"`、`Ports="1"`、`PartSubType='ManHandWay'`、`s.setPoint((0,0,0),(-1,0,0))`（主轴沿 `+X`）。
- **长度参数 `L` vs `L1`**：使用 `L` 支持设备界面覆写管嘴长度；使用 `L1` 由元件库锁定长度（来源：Autodesk 官方博文，**版本相关需实测**）。**实测铁律（2026）**：① 光在 `.py` 中加 `@param(L=...)` 不生效，**必须在 `NOZZLE Catalog.acat` / `.pcat` 的 `ContentGeometryParamDefinition` 中显式包含 `L=`** 才会把设备界面的 `L` 传给脚本；② **严禁将 `L` 挪作非颈长尺寸**（如铰链间距、横梁长、椭圆长轴等应改名为 `HL`），否则设备界面改 `L` 不会驱动筒节伸缩。
- **保留与建议避开的单字母参数**：`@param(ID=...)` 绝对禁用；`Nozzle` 脚本建议避开管嘴位置/姿态面板原生单字母 `R / A / P / I / N / T / W`（改用语义化命名如 `R_FL`、`W_LUG`、`ANG_D`），防止与 UI 混淆或触发潜在覆写。
- **`I / N / T` 实机语义（2026 俯视实测 + Autodesk 官方定义）**：`I`（Inclination）为斜度；`N`（Rotation）为方位旋转（顶装模式下输入 `N=45` 会使管嘴整段倾斜 45°）；**`T`（Twist）才是绕管嘴自身中心轴线的自转**（用于调整人孔吊臂/铰链/螺栓孔周向朝向）。
- **入库位置**：管嘴必须注册并写入目标共享内容目录 **`NOZZLE Catalog.acat`**（`ContentType='Equipment'`），普通 `.pcat` 不能替代设备管嘴。
- **人孔开启方向（HG/T 21515–21535）**：立式筒体回转盖人孔默认向右开启（面向人孔铰链位于 `+Y`），建议提供默认 `ROT=0` 绕 `+X` 管轴旋转参数以便切换左开（`ROT=180`）避让疏散通道或管线。
- `ComponentDesignation=Custom` 对特殊管嘴编辑行为的影响属**版本相关**，不得硬编码通吃。

### 2.6 管道支吊架（Support）
- 官方硬规则：`Group="Support"`、**`Ports="1"`**，单端口对应被支承管道安装基准与轴向。
- 必须使用原生支吊架母本（`SUPPORTS Catalog metric.acat` / `PipeSupportsSpec.pspc/.pspx`），库 `ContentType` 为 **`Pipe Supports`**（元件库） / **`Supports`**（等级库）；**原生母本无 `Port` 表**（单端口）。
- **支吊架等级库本身不含也不需要 `Pipe` 数据**（实测 Plant 3D 2019 与 2026 原厂 `PipeSupportsSpec.pspc` 均仅有 `RepositoryDescriptor` + `Support`，`has_Pipe=False`；**需要 `Pipe` 表的是用于 `PLANTPIPEADD` 起管的常规管道等级库 `ContentType='Standard'`**）。但在 Plant 3D **绘图中放置支吊架时**，必须先有一段已绘好的管道供支吊架吸附（且需公称直径匹配）。
- 区分管卡类（有真实 `DN`/`MatchingPipeOd`，可按管径吸附）与非管卡弹簧/连接件/钢结构类（原厂 `SUPPORTS Catalog metric.acat` **0 行**为 `NominalDiameter=0`；若保留无管径 `NominalDiameter=0.0`，将无法按常规管道 `DN` 自动筛选吸附，需在真机重点实测）。
- 保温/保冷/特殊外径管道不得假设脚本能自动读到宿主属性，须由规格行显式传入夹持直径/保温层厚度；禁止额外创建裸管占位。

### 2.7 仪表、过滤器、视镜、膨胀节、特殊元件
- 按真实安装方式确定类别与端口数（在线仪表 2 端口，插入/支管附件按原厂对应类别）；
- 流向相关构件必须核对流向属性与正反端口；特殊零件从可放置的同类原厂样本推导必填字段。

---

## 3. 数据库规则（PCAT / ACAT / PSPC / PSPX）

- **结构以目标版本原厂母本为准**：每次建库前读取目标版本同类原厂库的 `CREATE TABLE`、`PnPProperties`、默认值、可空性、索引与关系，**禁止跨版本硬编码列数**（例如 Plant 3D 2026 `CustomParts Metric Catalog.pcat` 的 `Valve` 表实测为 **23 列**，与早期 17 列假设不同）。
- **`RepositoryDescriptor.ContentType` 实测值**：
  - 管道/阀门/管件/桥架/塑料库：`Standard`（`.pcat`/`.pspc`）
  - 支吊架库：`Pipe Supports`（`.pcat`/`.acat`）、`Supports`（`.pspc`）
  - 设备管嘴库：`Equipment`（`NOZZLE Catalog.acat`）
- **关联、零冲突 GUID 与优先级**：`PartFamilyId`、`CatalogPartFamilyId`、`CatalogId`（**含 `Fasteners` 在内全量非空**）、`SizeRecordId`、`PartPort`、`PnPRowRelations` 完整唯一；**同包 `.pspc` 与关联 `.pcat` 的 `PnPBase.PnPGuid` 及 `PartPort.PnPGuid` 必须零重叠**（否则 Spec Editor 同时打开等级库与元件库会假死）；`.pspx` 内 `content/PartUsePriorities.xml` 应为同口径多族组合写入 `IsResolved="true"`；不残留原厂模板失效 ID，不可随意丢弃 UI 不可见但数据库存在的字段。
- **配对同步**：`.pspc` 与 `.pspx` 须成对同步并在 Spec Editor 打开保存复核。

---

## 4. 六步完整验证流程与故障排查

1. **静态脚本与注册 XML 检查**（命名、装饰器、保留参数、XML 字符、端口计数）。
2. **Manifold 几何/端口/尺寸/干涉检查**（覆盖全量去重规格）。
3. **Plant 3D `TESTACPSCRIPT`**（默认参数）。
4. **`TESTACPSCRIPT1`**（从真实库提取每条规格参数原样测试，不只测默认行）。
5. **真实元件库 + 等级库真机插入**（覆盖每类最小、最大与特殊规格，尽可能批测全量）。
6. **端到端联动**：连接、改参、保存重开、重新生成、等轴测图、BOM。

**出现 `Can't find symbol for specified part` 时的 8 因排查矩阵**（禁止直接归咎缺 PNG，括号内为对应自动门禁编号）：
1. 脚本注册/查找失败（`variants.map` / `variants.xml` / `ScriptGroup.xml` / `<stem>.xml` / `CustomScripts` 路径；历史案例：非商店版 `OneClickDeployService` 优先读取旧版 `%LOCALAPPDATA%` 导致脚本与库错配）
2. 实际规格参数无效（类型不符、保留参数 `ID`、零/负值非法、缺 `DN` 或 `DN/OD` 混用 → `MISSING_OR_INVALID_DN`）
3. 类别契约不符（如 `Support` 误用双端口、`Nozzle` 放进普通 `.pcat`、**Plant 3D 2025 实测：`SPEC_TRAP_AIR_ELIMINATOR` 等 5 个单口末端附件与 2 个 `ACTUATOR_*` 误写 `Group="Valve", Ports="1"` 入库成无 `S2` 的 `Inline` 阀门** → `INVALID_GROUP_PORT_CONTRACT`）
4. 端口数量/方向/顺序不一致（`Ports` 非字符串、与 `s.setPoint()` 不一致、零法向向量、4 端口截断导致 `PartPort != ConnectionPortCount - 1` → `PORT_COUNT_MISMATCH`）
5. 关联缺失与冗余直管脚本（`CatalogId` / `CatalogPartFamilyId` / `<Class>_PNP` 视图缺失；常规圆管误写自定义脚本而非原生 `CPP` → `PIPE_REDUNDANT_SCRIPT`）
6. 内容目录错误（版本混用或部署多副本不一致；2025/2026 共存时默认命中最高年份）
7. 缓存过旧（未重启 Plant 3D / 旧 `.pyc`）
8. 项目连接规则不匹配（`EndType`、`PressureClass`、`Facing`、`BoltSet.IsLugSet`；沟槽必须用 `GRV` 禁 `GR`，承插直管用 `PL` 禁 `SW`）

---

## 5. Plant 3D Catalog Contract 记录模板

后续新增/维护每类规则时，按以下字段登记；**仅官方文档、原厂库实测或真机验证通过者可标「已确认」**，其余一律标「待验证」：

| 字段名 | 所属表/层级 | 数据类型 | 必填 | 默认值 | 特殊值含义 | 关联字段 | 脚本参数来源 | 原厂样本证据 | 状态（2026） |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ContentType` | `RepositoryDescriptor` | TEXT | 是 | 按域 | `Standard` / `Pipe Supports` / `Supports` / `Equipment` | `Type` | — | `SUPPORTS Catalog metric.acat` / `NOZZLE Catalog.acat` | **已确认** |
| `Ports` | `@activate` | STRING | 是 | 按类 | `Support`/`Cap`/`ManHandWay` 为 `"1"`；`Valve >= "2"`（禁单口 `Valve`）；`Tee="3"`（`Olet="2"`）；`Cross="4"`；`Blind="1"`（8 字/插板 `"2"`） | `ConnectionPortCount` / `PartPort` | `s.setPoint` | `CMANHOLE` / `SUPPORTS` / `audit_libraries.py` | **已确认(2026)** |
| `NominalDiameter` / `MatchingPipeOd` | `EngineeringItems` / `Port` | double | 是(非支架) | `> 0` | 金属件严禁 `DN == MatchingPipeOd` 混用；塑料/卡套 OD 系列须显式标注；异径件须含 `DN2`/`NominalDiameter2` 等分口列 | `EndType` | CSV 规格表 | `validate.py` (`MISSING_OR_INVALID_DN`) / `audit_libraries.py` | **已确认(2026)** |
| `Valve` 列集 | `Valve` 表 | SQLite | 是 | 23 列(2026) | 按目标版本 `PnPProperties` 读取，禁写死 17 列 | `ActuatorHeight`/`ActuatorWidth` | 独立/整体执行机构 | `CustomParts Metric Catalog.pcat` (2026) | **已确认(2026)** |
| `ActuatorHeight`/`Width` | `Valve` 表 | double | 是(阀) | 依包络 | 2026 起 Spec Editor 覆写行为变化 | `ActuatorType` | `D_HW`/`L_LEVER`/`H_TOP` 等 | Autodesk 2026 KB | **已确认(2026)** |
| `L` vs `L1` | `@param` (Nozzle) | LENGTH | 视类 | — | `L` 可在设备 UI 覆写长度；`L1` 由元件库锁定 | `Nozzle.Length` | 脚本参数 | Autodesk 官方博文 | **待按版本实测** |
| `ComponentDesignation` | `EngineeringItems` | TEXT | 否 | `NULL` | `Custom` 影响部分管嘴/管件编辑与 `PLANTPIPEADD` 过滤 | — | — | 旧版示例 / `Pipe` 禁 `Custom` | **版本相关/待验证** |
| `IsLugSet` | `BoltSet` 表 | bit/int | 是(螺栓) | `0`/`1` | `FL=0`，`WF`/`LUG=1` | `EndType`/`Facing` | — | `P3dPyPadCustom.pspc` 实测 | **已确认** |
| 常规直管 `CPP` | `EngineeringItems` (`Pipe`) | TEXT | 是(圆管) | `CPP` | `D=<MatchingPipeOd>,L=-1,OF=-1`；`EndType` 必为 `PL`/`BV`/`GRV`/`FL`（**禁 `SW`/`GR`**）；`TYPE=PIPE`（**禁 `SKEY=PL`**）；`Length=0, UseFixedLength=0`；禁 `(Native CPP)` 文本；多系列拆族 | `MatchingPipeOd` / `Schedule` | 原生内置 | `10HC01.pspc` / `DefaultConnectorsConfig.xml` | **已确认(2026)** |
| 跨库 `PnPGuid` | `PnPBase` / `PartPort` | BLOB(16) | 是 | 命名空间派生 | 同包 `.pspc` 与 `.pcat` 必须 **零重叠**，防 Spec Editor 同时打开假死 | `CatalogId` | `store.py` | `audit_libraries.py` + `10HC01.pspc` | **已确认(2026)** |
| 支吊架库 `Pipe` 类别 | `PnPBase` | — | **否(支吊架)** | 无 `Pipe` | 支吊架库不含 `Pipe`（仅常规管道库需 `Pipe` 供 `PLANTPIPEADD`）；绘图放置时仍需先画管道吸附 | `NominalDiameter` | — | 2019 & 2026 原厂 `PipeSupportsSpec.pspc` 实测 | **已确认** |

---

## 6. 参考官方资料
- [Python 脚本开发手册](https://www.autodesk.com/akn-aknsite-article-attachments/4cb75564-398f-4dfb-a87a-783a9f378c25.pdf)
- [管嘴脚本示例（Autodesk Blog）](https://blog.autodesk.io/custom-python-scripts-for-autocad-plant-3d-part-5/comment-page-1/)
- [支架规则（Plant 3D 2026 Help）](https://help.autodesk.com/view/PLNT3D/2026/ENU/?guid=GUID-0E6EA0FF-400E-40BB-9768-8A04E58B4F9D)
- [元件规格及端口规则（Plant 3D 2026 Help）](https://help.autodesk.com/view/PLNT3D/2026/ENU/?guid=sc_piping_components_modify_to)
- [外部库类别及几何映射（Plant 3D 2025 Help）](https://help.autodesk.com/view/PLNT3D/2025/ENU/?guid=GUID-3BE19FD4-4860-48CB-A299-D4953C01A380)
- [2026 执行机构高宽字段说明（Autodesk KB）](https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/The-Override-Actuator-Height-Width-option-is-missing-in-AutoCAD-Plant-3D-Spec-Editor-2026-and-newer-versions.html)

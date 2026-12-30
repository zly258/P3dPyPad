# 已知问题与回归基线（Plant 3D 2025 / 2026）

本文档记录一线真机使用与全库审计暴露出的四类高频缺陷（及关联的部署/Spec Editor 缺陷），沉淀根因定位、受影响的公共脚本/库清单、修复规则与防回归门禁编号。

> **状态说明**：本仓库已完成离线修复与全量门禁校验（`OFFLINE_PASS`）；涉及 AutoCAD Plant 3D 真机放置、Spec Editor 联合打开及等轴测出图的最终验收仍须在目标版本真机中完成。

---

## 一、四类高频缺陷汇总

### 1. `PIPE_REDUNDANT_SCRIPT`：常规圆形直管误写自定义脚本 / 原生 `CPP` 直管数据错误

- **复现现象**：
  - 使用 `PLANTPIPEADD` 自动布管时无法起管、无法与管件自动连接，或在弯头处残留多余短管；
  - 部分直管 `ContentIsoSymbolDefinition` 误带 `SKEY=PL`，ISO 出图识别为丝堵而非管道；
  - 描述文本中残留 `(Native CPP)` 冗余标记；
  - 多壁厚/多系列直管混在同一个 `PartFamilyId` 且缺少 `Schedule`/`WallThickness`。
- **根因定位**：
  - 将普通圆形直管误建成自定义 `.py` 脚本，或生成原生 `CPP` 直管时：① 承插/热熔直管误标 `EndType='SW'`（Plant 3D `DefaultConnectorsConfig.xml` 中 `Socketweld` 匹配为 `PL <-> SW`）；② `Pipe.Length` 误写 `4000/6000` 或 `UseFixedLength=NULL`（而非变长 `0/0`）；③ 独立库 `tools/rebuild_libraries.py` 缺少 `CPP` 直管注入逻辑，重建时丢失直管与依赖它的 `AutoFlange` 记录。
- **受影响的公共库/脚本**：
  - `pyscripts/_libs/P3dPyPadCustom.pspc` 与 `P3dPyPad Pipes and Fittings Catalog.pcat`（`CPP` 19 行 `GB/T 8163-2018` 无缝钢管）
  - `pyscripts/_libs/P3dPyPadFRP.{pcat,pspc}`（`CPP` 36 行，`Length=6000, UseFixedLength=NULL` → 已改为 `0/0`）
  - `pyscripts/_libs/P3dPyPadPERK.{pcat,pspc}`（`CPP` 21 行，`Length=6000, UseFixedLength=NULL` → 已改为 `0/0`）
  - `pyscripts/_libs/P3dPyPadPESF.{pcat,pspc}`（`CPP` 9 行，`Length=4000, UseFixedLength=NULL` → 已改为 `0/0`；配套 7 个 `10_PE_socket_fusion/*.csv` 补齐 `EndType=SW` 及 `PE_SF_FLANGE` `EndType=FL, EndType2=SW`）
  - `pyscripts/_libs/P3dPyPadSHXI.{pcat,pspc}`（`CPP` 23 行，`Length=6000, UseFixedLength=NULL` → 已改为 `0/0`）
  - 仅非圆截面直段（如 `09_cable_tray/CT_STRAIGHT`、`CT_STRAIGHT_LONGSPAN`）与定长法兰短节允许保留自定义直段脚本。
- **修复规则与防回归门禁**：
  - 规则编号：`PIPE_REDUNDANT_SCRIPT`
  - 常规圆形直管统一使用原生内置 `CPP` 模板，`ContentGeometryParamDefinition='D=<MatchingPipeOd>,L=-1,OF=-1'`、`ContentIsoSymbolDefinition='TYPE=PIPE'`、`Pipe.Length=0.0`、`Pipe.UseFixedLength=0`、`EndType` 按连接方式选 `PL`（承插/热熔/卡套）/ `BV`（对焊）/ `GRV`（沟槽，禁 `GR`）/ `FL`（定长法兰短节）；描述中禁止包含 `(Native CPP)`。
  - 门禁落点：`plant3d_manifold/catalog/validate.py`、`tools/verify_catalog.py`（`[7-Pipe冗余脚本]`）、`tools/audit_libraries.py`（非 `CPP`/非 `CT_STRAIGHT*` 拦截 + `SW`/`SKEY=PL`/定长/同族重复规格阻断）、`skills/plant3d-python-cad-generator/scripts/deliver.py`（G1）。

---

### 2. `INVALID_GROUP_PORT_CONTRACT`：`@activate(Group=...)` 类别契约错误

- **复现现象**：
  - 在 **AutoCAD Plant 3D 2025** 中点击工具选项板 `自动排气阀 / 空气消除器,FL,RF,PN16`，命令行**仅**输出 `找不到表示指定元件的符号。`（英文原版 `Can't find symbol for specified part.`），**无**「使用给定参数无法生成几何图形」伴随提示。
- **根因定位**：
  - 脚本声明了 `Group="Valve", Ports="1"` 且仅调用 1 次 `s.setPoint(...)`。入库后在 `.pcat`/`.pspc` 中被写成 `PnPClassName='Valve'`、`ConnectionPortCount=1`、`ValveAlignment='Inline'`、`0` 条 `PartPort` 记录，违反 Plant 3D 在线阀门多口契约，选项板点放时在调用几何脚本前即解析符号失败。
  - 叠加部署链路缺陷：非商店版 `src/P3dPyPad/Core/OneClickDeployService.cs` 的 `ResolveSourceScriptsDirSilent()` 曾优先读取旧版 `%LOCALAPPDATA%\P3dPyPad\pyscripts`，且 `ResolveTargetCpakDir()` 在 2025/2026 多版本共存时默认命中最高年份目录，易造成脚本源与库/等级库错配。
- **受影响的公共脚本/代码**：
  - `07_specialty/SPEC_TRAP_AIR_ELIMINATOR.py`（3 行，`Valve` → `Cap`）
  - `07_specialty/SPEC_BREATHER_ARRESTER_API2000.py`（6 行，`Valve` → `Cap`）
  - `07_specialty/SPEC_BREATHER_MANHOLE.py`（4 行，`Valve` → `Cap`）
  - `07_specialty/SPEC_BREATHER_VALVE.py`（4 行，`Valve` → `Cap`）
  - `07_specialty/SPEC_VACUUM_BREAKER.py`（4 行，`Valve` → `Cap`）
  - `03_valves/ACTUATOR_ELECTRIC_MULTI.py`（4 行，`Valve` → `Cap`；独立执行机构标准域为 `ValveActuator` / `Actuator Catalog.acat`，暂存标准等级库时禁写成单口 `Valve`）
  - `03_valves/ACTUATOR_GEAR_PNEU_MANUAL.py`（5 行，`Valve` → `Cap`）
  - `pyscripts/custom_scripts/CATALOG_INDEX.csv`（同步更新上述 7 行 `Plant3DGroup` 为 `Cap`）
  - `src/P3dPyPad/Core/OneClickDeployService.cs`（统一为同包优先，回退年份优先匹配宿主进程 `BaseDirectory` 所在年份）
- **修复规则与防回归门禁**：
  - 规则编号：`INVALID_GROUP_PORT_CONTRACT`
  - 强制按类别限制：`Valve` 必须 `Ports >= 2`、`Support` 必须 `Ports == 1`、`Cap` 必须 `Ports == 1`（`STUB_END*` 待真机复核期间仅告警）、`Blind` 仅允许 `1`（盲板）或 `2`（8 字/插板盲板）、`Tee` 必须 `Ports == 3`（`OLET_*` / `BOSS_WELD_*` 允许 `2`）、`Cross` 必须 `Ports == 4`。
  - 门禁落点：`plant3d_manifold/catalog/validate.py`、`tools/verify_catalog.py`（`[7-类别契约]`）、`tools/audit_libraries.py`（`Valve` 且 `ConnectionPortCount <= 1` 阻断）、`skills/plant3d-python-cad-generator/scripts/deliver.py`（G1）。

---

### 3. `PORT_COUNT_MISMATCH`：`Ports` 数量/方向/数据库端口行错误（含 Spec Editor 联合打开假死）

- **复现现象**：
  - 多支管分配站/集管（5~13 口）在库中仅保留 4 个端口（`ConnectionPortCount=4`、`PartPort` 仅有 `S2..S4`），支管连接失败；
  - 在 Spec Editor 中同时打开 `.pspx` 等级库与关联 `.pcat` 元件库时假死；
  - 个别脚本或库行存在 `Ports` 为整型而非字符串、端口方向向量为零向量或 `PartPort` 行数不等于 `ConnectionPortCount - 1`。
- **根因定位**：
  - `plant3d_manifold/catalog/model.py:_parse_activate()` 曾硬编码 `if count > 4: count = 4`，截断了全部 5~13 口构件，且未读取 `D_HDR` / `BR_DN` / `BR_D` 支管口径字段；
  - `plant3d_manifold/catalog/store.py` 派生 `Port.PnPGuid` / `PartPort.PnPGuid` 未包含库命名空间（`cat:` / `spec:`），导致同包 `.pspc` 与 `.pcat` 出现 100% 重复 `PnPGuid`；`seed_flange_fasteners()` 写入的 `Gasket`/`BoltSet` 缺少 `CatalogId`（`NULL`）；`.pspx` 内 `content/PartUsePriorities.xml` 为空。
- **受影响的公共脚本/代码**：
  - `07_specialty/SPEC_STEAM_HEADER.py`（5 口）、`SPEC_STEAM_HEADER_6BR.py`（7 口）、`SPEC_STEAM_HEADER_8BR.py`（9 口）
  - `07_specialty/SPEC_TRACING_MANIFOLD.py`（5 口）、`SPEC_TRACING_MANIFOLD_6BR.py`（7 口）、`SPEC_TRACING_MANIFOLD_8BR.py`（9 口）、`SPEC_TRACING_MANIFOLD_10BR.py`（11 口）、`SPEC_TRACING_MANIFOLD_12BR.py`（13 口）
  - `plant3d_manifold/catalog/model.py`（端口上限放宽至 `32`，新增 `_od_for_dn()` 与 `D_HDR`/`BR_DN`/`BR_D` 解析）
  - `plant3d_manifold/catalog/store.py`（`PnPGuid` 按 `size_uuid`/`port_uuid` 派生，保证跨库零冲突；`Fasteners` 自动回填主 `CatalogId`）
  - `plant3d_manifold/catalog/branchtable.py`（新增 `build_part_priorities_xml()` / `update_pspx_part_priorities()`，同步生成 `IsResolved="true"` 的 `PartUsePriorities.xml`）
- **修复规则与防回归门禁**：
  - 规则编号：`PORT_COUNT_MISMATCH`
  - `@activate(Ports="...")` 必须为字符串且严格等于脚本实际 `s.setPoint()` 注册次数，端口外法向必须为有效单位向量；非紧固件多端口记录的 `PartPort` 行数必须严格等于 `ConnectionPortCount - 1`（`S1` 存主表，`S2..SN` 存 `PartPort`）；同包 `.pspc` 与 `.pcat` 的 `PnPBase.PnPGuid` / `PartPort.PnPGuid` 必须零重叠。
  - 门禁落点：`plant3d_manifold/catalog/validate.py`、`tools/verify_catalog.py`（`[7-端口数]` / `[7-Ports类型]`）、`tools/audit_libraries.py`（`PartPort` 数量一致性、跨库 `PnPGuid` 零重叠、全量非空 `CatalogId`）。

---

### 4. `MISSING_OR_INVALID_DN`：CSV 或库记录缺少 `DN`、口径不全或 `DN`/`OD` 混用

- **复现现象**：
  - 发布元件或重建库时弹出「没有 DN 也没有外径 D」告警，或异径管/法兰副口口径丢失、金属管 `DN` 与 `MatchingPipeOd` 混用；
  - 沟槽管件使用非官方端型 `GR`，导致无法与直管匹配（Plant 3D 2019–2026 `DefaultConnectorsConfig.xml` 仅定义 `GRV`）；
  - Spec Editor 尺寸列表中公制塑料管外径 `63mm`/`75mm`/`160mm` 显示带单位（系 Plant 3D UI 对内置金属 DN 映射表外数值的正常显示行为，数据库仍为纯浮点 `NominalDiameter` + `NominalUnit='mm'`，**必须保留真实外径，严禁改成金属 DN**）。
- **根因定位**：
  - 部分早期 CSV 仅含几何参数列（如 `D_BASE`/`DO`/`ID1`/`D`/`D1`），缺少显式 `NominalDiameter`/`DN` 列（异径件缺 `NominalDiameter2`）；部分端型未归一化（`GR` → `GRV`）。
- **受影响的公共 CSV**：
  - `03_valves/ACTUATOR_GEAR_PNEU_MANUAL.csv`（补齐 `NominalDiameter`）
  - `11_PE_pipe_rack/PE_RK_BACKING_FLANGE.csv`（补齐 `NominalDiameter`、`MatchingPipeOd`）
  - `11_PE_pipe_rack/PE_RK_EF_FLANGE.csv`（补齐 `NominalDiameter`、`MatchingPipeOd`）
  - `11_PE_pipe_rack/PE_RK_EF_RED_COUPLING.csv`（补齐 `NominalDiameter`、`NominalDiameter2`）
  - `12_FRP_HGT21633/FRP_GRE_REDUCER.csv`（补齐 `NominalDiameter`、`NominalDiameter2`）
  - `12_FRP_HGT21633/FRP_GRUP_CONC_REDUCER.csv`（补齐 `NominalDiameter`、`NominalDiameter2`）
  - `12_FRP_HGT21633/FRP_GRUP_ECC_REDUCER.csv`（补齐 `NominalDiameter`、`NominalDiameter2`）
- **修复规则与防回归门禁**：
  - 规则编号：`MISSING_OR_INVALID_DN`
  - 非 `Support`/`Equipment` 配套 CSV 必须包含显式 `DN` / `NominalDiameter` / `DN1` 列且每行 `> 0`；异径多口件必须包含分口口径列；非 OD 系列金属管道元件禁止 `DN == MatchingPipeOd` 混用；`.pcat`/`.pspc` 中非 `Support`/非紧固件行的 `EngineeringItems.NominalDiameter`、`MatchingPipeOd` 及 `Port` 各端口口径均必须非空且 `> 0`。
  - 门禁落点：`plant3d_manifold/catalog/validate.py`、`tools/verify_catalog.py`（`[3-缺失DN]`）、`tools/audit_libraries.py`（`NominalDiameter`/`MatchingPipeOd` 正值与 `GR` 非法端型拦截）。

---

## 二、防回归门禁编号总表

| 门禁编号 | 阻断范围 | 校验脚本 | 对应等级 |
| :--- | :--- | :--- | :--- |
| `PIPE_REDUNDANT_SCRIPT` | 拦截常规圆形直管自定义 `.py` 脚本与库中非 `CPP` 圆形直管 | `validate.py` / `verify_catalog.py` / `audit_libraries.py` / `deliver.py` | G1 `STATIC_FAIL` / G7 |
| `INVALID_GROUP_PORT_CONTRACT` | 拦截单口 `Valve`、非法 `Group` 及 `Support/Cap/Blind/Tee/Cross` 端口数违约 | `validate.py` / `verify_catalog.py` / `audit_libraries.py` / `deliver.py` | G1 `STATIC_FAIL` / G7 |
| `PORT_COUNT_MISMATCH` | 拦截整型 `Ports`、`Ports` 与 `setPoint` 不一致、零法向向量、`PartPort != CPC - 1` 及跨库 `PnPGuid` 冲突 | `validate.py` / `verify_catalog.py` / `audit_libraries.py` | G1 `STATIC_FAIL` / G7 |
| `MISSING_OR_INVALID_DN` | 拦截缺 `DN` 列、`DN <= 0`、异径缺副口列、金属件 `DN==OD` 混用及库中 `MatchingPipeOd <= 0/NULL` | `validate.py` / `verify_catalog.py` / `audit_libraries.py` | G0 `DATA_FAIL` / G7 |

统一复验命令：

```bash
python tools/audit_libraries.py --repo .
python tools/verify_catalog.py --strict --strict-defaults
python -m pytest tests/test_catalog_validate.py tests/test_libraries_audit_rebuild.py tests/test_manifold_r1_fixes.py tests/test_skill_execution_safety.py -q
```

---

## 三、待真机复测项

1. **AutoCAD Plant 3D 2025**：重新部署插件/脚本并执行 `PLANTREGISTERCUSTOMSCRIPTS`、完全重启后，从工具选项板插入 `SPEC_TRAP_AIR_ELIMINATOR`、`SPEC_BREATHER_VALVE`、`SPEC_VACUUM_BREAKER`、`SPEC_BREATHER_ARRESTER_API2000`、`SPEC_BREATHER_MANHOLE`，确认不再报「找不到表示指定元件的符号」。
2. **AutoCAD Plant 3D 2026**：
   - 验证 `02_pipe_fittings/STUB_END_GBT12459.py`（当前 `Group="Cap", Ports="2"`，暂保留告警待实测）；
   - 验证 `P3dPyPadPESF`（`PL` 直管 ↔ `SW` 承插管件 / `FL+SW` 法兰）与 `P3dPyPadCustom`（`CPP` 直管 + `SPEC_STEAM_HEADER*` / `SPEC_TRACING_MANIFOLD*` 多支管）自动连接；
   - 验证在 Spec Editor 中同时打开 `.pspx` 等级库与关联 `.pcat` 元件库不再假死。

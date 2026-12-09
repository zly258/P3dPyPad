# 设备创建外形错误（脚本正确）根因与修复

## 现象

- 在 Plant 3D 里用 `PYBATCH` / `PYPAD` 直接跑设备脚本，外形与尺寸完全正确；
- 用「创建设备」走 `.peqx` 模板创建，外形错误（尺寸偏小、比例失真、个别直接创建失败）。

2019 与 2026 均复现，因此与宿主版本无关，是插件侧逻辑问题。

## 两条路不是同一个执行引擎

| | 脚本测试（PYBATCH） | 创建设备（PYEQCREATE / PYE QTEST） |
| :--- | :--- | :--- |
| 入口 | `ScriptRunner.Run` → `TESTACPSCRIPT` | `EquipmentHelper.CreateEquipmentEntity` |
| 参数载体 | `ScriptParser.BuildExecutable` 生成的 **Python 字面量** | 原生 `EquipmentType.Parameters` 的**字符串 + 类型** |
| 参数来源 | 同名 CSV 首行预设 / 脚本 def 默认值 | 原生 `EquipmentType` 对象 |
| 解析环节 | 无，直接作为数字传入 | 由 Plant 3D 按 `Type="d"` 重新解析 |

脚本测试不经过任何"参数 → 原生对象"的回写环节，所以**它永远无法暴露回写错误**。
这也是该 bug 长期未发现的原因。

## 根因：回写条件自我抵消（v1.4.0 引入，提交 `724b796`）

`CreateSessionFromTemplate` 新增的 `ApplyTemplateDefaultParameters` 把会话参数的
`Value` 与 `DefaultValue` **同时**设为 `.peqx` 声明值：

```csharp
target.DefaultValue = def.DefaultValue;
target.Value = def.DefaultValue;
```

而 `WriteSessionBackToNativeEquipment` 的回写条件被改成「只写 `Value != DefaultValue` 的参数」：

```csharp
&& !string.Equals(item.Value, item.DefaultValue, StringComparison.Ordinal)
```

两者叠加后，`Value == DefaultValue` **恒成立** → 回写分支一条都不执行 →
原生 `EquipmentType` 保持 Plant 3D 模板自带的占位尺寸 →
`CreateEquipmentEntity` 按错误尺寸建模 → 外形错误。

v1.3.1 的同一方法是**无条件回写**，所以 1.3 正常、1.4 出错。

## 修复

1. **`ApplyTemplateDefaultParameters` 只改 `Value`**，不再覆盖 `DefaultValue`；
   并把原生默认值记入新增字段 `NativeDefaultValue`，供"是否被改过"比较。
2. **回写条件改为 `ShouldWriteBackParam`**：
   - 来自模板声明值（`FromTemplate`）→ **必须写回**；
   - 用户确实改过（相对 `NativeDefaultValue`）→ 写回；
   - 其余保持原生对象原样。
3. **数字参数用 `InvariantCulture` 规范化**（`NormalizeParamValue`），
   避免区域设置的小数逗号导致 `8000 → 800` 这类尺寸缩水。
4. **`GetSnapshotBlockName` 不再无条件传 null**：参数化设备只在当前图形文件
   真实存在时才传 DWG 名，否则传 null，避免改变宿主创建路径的调用约定。

## 验证方式

必须做**交叉断言**：同一设备在两条路上的包围盒必须一致。

```powershell
# 1. 脚本路（Plant 3D 内）
PYBATCH_RUN      # 产出 batch_report.json（含 bbox）

# 2. 原生创建路（Plant 3D 内）
PYEQTEST         # 产出 equipment_report.json（含 bbox）

# 3. 交叉比对
python tools/auto_validate/compare_equipment.py <occ_report.json> <equipment_report.json>
# 期望：mismatch: 0
```

修复前 30 台设备中有 13 台偏差 >8%（最大 −73%），修复后应全部归零。

## 追加修复（2026-12-09）：管嘴误引用数量/长度 + 内置英制模板被单位覆盖

复测「批量测试脚本正确、创建设备仍有问题」时又定位到两处：

### 1. `.peqx` 管嘴口径误选了“数量/长度”参数

`_pick_nozzle_size_param` 原先只要参数名以 `NOZ_` / `N_` / `NOZZLE` 开头就拿来当
管嘴口径，于是出现：

- `EQ_FILTER_PRESS_PLATE` → `.N_PLATES`（滤板数量 14）
- `EQ_PUMP_MULTISTAGE` → `.N_STAGES`（级数 6）
- `EQ_FILTER_BAG_VESSEL` → `.NOZ_EXT`（接管伸出长度 240）

Plant 3D 创建设备时会把管嘴 `<Parameters>` 的 `.XXX` 值写回同名脚本参数，
这些“数量/长度”被当成口径回写后会让设备的板数/级数/伸出长度发生变化。
现已改为只接受真正的口径参数：

- `NOZ_*` / `NOZZLE*`（排除 `_EXT`/`LEN`/`GAP` 等长度词）；
- `DN*`（如 `DN_FEED`、`DN_SUC`、`DN_CHW`）；
- `N_<端口>`（仅当名字含 TOP/REF/FEED/REB/BOT/SIDE/IN/OUT/VENT… 等端口语义，
  并排除 PLATE/STAGE/BLADE/TRAY/TUBE/LEG/PASS/BOLT 等数量词）；
- 找不到合法口径时回退安全非零口径 `100mm`。

### 2. 内置英制模板的参数被 `.peqx` 默认值覆盖

`SumpPump.peqx` 的内部 `Name="CAPD1a"`，`LengthUnit="in"`。旧逻辑对所有模板都执行
`ApplyTemplateDefaultParameters`，把 peqx 里的英寸原始值（25/8/19/20）写回原生对象；
而 `GetFromPackage` + `MakeEquipmentForProject` 已按宿主单位换算过，二次覆盖会让
参数非法，`CAPD1a` 因此创建失败（“批量创建 49 成功 1 失败”中的那 1 台）。

现改为：**只有自定义模板（`template.IsCustom`，脚本以 mm 手写）才用 peqx 默认值覆盖**；
内置模板一律保留原生参数，仅在用户确实改过参数时才回写。

### 复测结果（Plant 3D 2026，工程上下文）

| 设备 | 修复前 | 修复后 |
| :--- | :--- | :--- |
| `CAPD1a`（SumpPump） | 创建失败 | ✅ 成功，实体外形正常 |
| `EQ_FILTER_PRESS_PLATE` | — | ✅ 成功，与脚本批测图一致 |
| `EQ_PUMP_MULTISTAGE` | — | ✅ 成功 |
| `EQ_PUMP_METERING` | — | ✅ 成功，与脚本批测图逐像素级一致 |

> 注意：以“包围盒完全一致”作闸门时要允许 Plant 为管嘴端口生成的接管/法兰带来的
> 外扩（约 10–20%），否则会把外形一致但端口略长的设备误判为 MISMATCH。

### 部署与验证状态

- 全部 39 个 `.peqx` 已按上述口径规则重新发布到 Plant 3D 2026 / 2019 content；
- 对应 `.py` 与 `.csv` 已同步复制到两套 `CustomScripts`；
- `dotnet build src/P3dPyPad/P3dPyPad.csproj -c Release` 通过，Bundle 内两套 DLL 已自动部署；
- `equipment_peqx_check.py`：39/39 通过；
- `tests/test_catalog_publish.py`：15 passed, 4 skipped；
- 真机复测报告见 `test_output/capd1a_test_20261209`、
  `test_output/eq_fix_verify_20261209`、`test_output/eq_fix_verify2_20261209`。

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

# 第 2 阶段数据质量与标准来源说明（Phase 2 Data Sources）

本文件记录第 2 阶段（A5 收尾与 C 数据质量）中所有新增/扩展/迁移的 CSV 规格表数据来源，以及需按厂家样本进一步核实的非标外形参数（标注"待核实"）。

## 一、8 份单行标准件 CSV 扩展来源

| 脚本 / CSV | 扩展行数 | 标准查表参数（已核实） | 工程外形参考参数（待核实） |
|---|---:|---|---|
| `01_flanges/GASKET_CAMPROFILE_20611.csv` | 7 (DN50~250) | `D_IN`, `D_OUT` 源自 HG/T 20611-2009 / EN 1514-1 PN16 RF (IBC) | `T_G=3.5`, `H_TOOTH=0.9`, `N_TOOTH=4`（常规骨架厚与齿形，待按压力等级核实） |
| `01_flanges/GASKET_GRAPHITE_20609.csv` | 7 (DN50~250) | `D_IN`, `D_OUT` 源自 HG/T 20609-2009 / EN 1514-1 PN16 RF (IBC) | `T_G=3.0`, `T_CLAD=0.5`（常规包覆层厚） |
| `01_flanges/GASKET_NONMETAL_HGT20606.csv` | 7 (DN50~250) | `D_IN`, `D_OUT`, `T_G=3.0` 源自 HG/T 20606-2009 PN16 RF (IBC) | 无 |
| `01_flanges/GASKET_PTFE_ENVELOPE_20607.csv` | 7 (DN50~250) | `D_IN`, `D_OUT` 源自 HG/T 20607-2009 PN16 RF (IBC) | `T_G=3.0`, `T_PTFE=0.5`（常规 PTFE 包覆层厚） |
| `02_pipe_fittings/ELBOW_REDUCING_GBT12459.csv` | 7 (DN50x40~250x200) | `D1`, `D2`, `R`（1.5D 长半径中心距 76~381 mm）源自 GB/T 12459-2017 / ASME B16.9 | 无 |
| `03_valves/VALVE_PLUG.csv` | 7 (DN50~250) | `L_FACE` 源自 ASME B16.10 Class 150 / GB/T 12221 短系列；`D_FL`, `C_FL` 源自 HG/T 20592-2009 PN16 RF | `D_BODY`, `H_STEM`, `L_HANDLE`（厂家外形包络，待核实） |
| `03_valves/VALVE_REDUCING_GBT12244.csv` | 7 (DN50~250) | `D` 源自 GB/T 17395 / HG/T 20592 系列 A；`L_FACE` 源自 GB/T 12221 系列 1 PN16；`D_FL`, `C_FL` 源自 HG/T 20592 PN16 RF | `D_BODY`, `H_DOME`, `D_DOME`, `H_ADJ`（先导活塞式减压阀厂家包络，待核实） |
| `07_specialty/FLAME_ARRESTER_TANK.csv` | 7 (DN50~250) | `D_FL` 源自 HG/T 20592-2009 PN16 RF | `H_BODY`, `D_BODY`, `N_ELEM`（SY/T 0512 / GZW-1 储罐阻火器工程包络，待核实） |

## 二、4 份已有系列但原为 `预设名` 首列的 CSV 迁移

- `01_flanges/FLANGE_JACKET.csv`（6 行，DN50~250）：首列迁移为 `PartNumber`，补齐 `DataSource`；`D/D_FL/C_FL` 按 HG/T 20592 PN16，夹套外径 `D_JK` 为工程常用系列（待按项目夹套管径核实）。
- `01_flanges/FLANGE_LOOSE_PL_GBT9121.csv`（6 行，DN50~250）：首列迁移为 `PartNumber`，补齐 `DataSource`；按 GB/T 9121 / HG/T 20592 PN16。
- `02_pipe_fittings/STUB_END_GBT12459.csv`（6 行，DN50~250）：首列迁移为 `PartNumber`，按 DN 严格递增重排并补齐 DN250 与 `DataSource`；按 GB/T 12459-2017 / ASME B16.9 长翻边（Type A）。
- `03_valves/VALVE_BALL_WELDED_GBT30818.csv`（6 行，DN50~300）：首列迁移为 `PartNumber`，按 DN 严格递增重排并补齐 `DataSource`；`D/L_FACE` 按 GB/T 30818 / API 6D，`D_BODY/H_STEM/L_END` 为厂家外形包络（待核实）。

## 三、39 份非标设备单行 CSV 白名单

`06_equipment/` 下 39 份非标工艺设备（含 `EQUIPMENT_VERTICAL_VESSEL.csv`）确无通用国标/美标 DN 规格系列，保留 1 行代表外形，统一将 `DataSource` 标注为 `工程参考（单规格）`，并在 `tools/verify_catalog.py` 的 `SINGLE_ROW_WHITELIST` 中显式登记与强制核验。

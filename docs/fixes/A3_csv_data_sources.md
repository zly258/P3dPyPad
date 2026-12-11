# A3 受损 CSV 规格表修复与数据来源说明

1. **`02_pipe_fittings/STUB_END_GBT12459.csv`**
   - 修复内容：修正 DN150（`D=168.3`）与 DN200（`D=219.1`）原合成数据中 `D_FL=162.0 < D` 的尺寸倒挂，并将首行对齐脚本默认 DN100。
   - 数据来源：`GB/T 12459-2017` / `ASME B16.9` 长型翻边短节（Long Pattern Lap Joint Stub End）：DN50 `D_FL=92/L=152`、DN80 `D_FL=127/L=152`、DN100 `D_FL=162/L=152`（PN16 RF 配套翻边）、DN150 `D_FL=216/L=203`、DN200 `D_FL=270/L=203`；`T_FL` 为 Sch40S 工程参考壁厚。

2. **`03_valves/VALVE_BALL_WELDED_GBT30818.csv`**
   - 修复内容：替换原表全部 DN50~DN200 冻结为 DN300（`L_FACE=700, D_BODY=480`）的失真数据；首行保留脚本默认 DN300，补充 DN50~DN200 阶梯。
   - 数据来源：`L_FACE` 参照 `API Spec 6D` / `ASME B16.10` Class 150 焊接端球阀标准结构长度（DN50=216、DN80=283、DN100=305、DN150=457、DN200=521 mm）；`GB/T 30818` 细分压力等级（PN16/PN25/PN40 长/短系列）具体值**待核实**，`D_BODY`/`H_STEM`/`L_END` 为按口径比例推算的工程参考包络。

3. **`07_specialty/FLAME_ARRESTER_TANK.csv`**
   - 修复内容：移除由 `model.py` 生成的重复 `DN` 列与 UTF-8 BOM。

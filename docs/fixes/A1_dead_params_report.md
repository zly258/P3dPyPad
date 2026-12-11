# A1 批量注入死参数与装饰器断链清理报告

- **清理总数**：**44 个脚本**（20 个 `02_pipe_fittings/*.py` + 24 个 `03_valves/*.py`）
- **判定方法**：先剥离 `tools/add_fitting_sch_params.py` 与 `tools/add_valve_end_types.py` 注入的参数归一化样板块，再对入口函数体运行 Python `ast.walk()` 统计 `Name(ctx=Load)` 引用次数；**仅当几何与端口代码中读取次数严格为 `0` 时才删除**，所有原有真实参数（如 `WT`、原有 `OF`）均原样保留。
- **装饰器连续性**：同步清除全部 `@activate`/`@group`/`@param`/`@enum` 与 `def` 之间的空行（违反 `SKILL.md` 铁律 3）。

| 脚本路径 | 注入来源 | 删除参数 | 保留注入参数 | 样板块外 AST 读取计数证据 | CSV 同步清理列 |
| --- | --- | --- | --- | --- | --- |
| `pyscripts/custom_scripts/02_pipe_fittings/BEND_3D_5D_SHT3408.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/CAP_BW_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/CAP_SW_GBT14383.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/CROSS_BW_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/CROSS_RED_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/ELBOW_180_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/ELBOW_45_LR_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/ELBOW_90_LR_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/ELBOW_90_SR_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/ELBOW_MITER_SEG.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/ELBOW_RED_90_BW.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/OLET_GBT19326.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/OLET_LATROLET_45.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/REDUCER_CON_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/REDUCER_ECC_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/SWAGE_NIPPLE_CON.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/TEE_EQ_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/TEE_LATERAL_45.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/TEE_RED_GBT12459.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/02_pipe_fittings/TEE_WYE_45_RED.py` | 管件批注入 | `OF,END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | OF,END_TYPE |
| `pyscripts/custom_scripts/03_valves/ACTUATOR_ELECTRIC_MULTI.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_ANGLE_GLOBE.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_BALL_3WAY.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_BALL_CRYO_EXT.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_BALL_GBT12237.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_BALL_JACKETED.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_BALL_PNEU_SDV.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_BUTTERFLY_FLANGED.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_CHECK_LIFT.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_CHECK_SWING.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_DBB_DOUBLE_BLOCK.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_DIAPHRAGM_PLUG.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_GATE_CRYO_EXT.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_GATE_GBT12221.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_GLOBE_BELLOWS.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_GLOBE_GBT12235.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_GLOBE_Y_TYPE.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_PINCH_FLANGED.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_PLUG.py` | 阀门批注入 | `END_TYPE` | - | `OF=4, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_PRV_PILOT.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_REDUCING_GBT12244.py` | 阀门批注入 | `END_TYPE` | - | `OF=3, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_SAFETY_PILOT.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_SAFETY_PSV.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |
| `pyscripts/custom_scripts/03_valves/VALVE_STEAM_TRAP.py` | 阀门批注入 | `END_TYPE` | - | `OF=0, END_TYPE=0, _END_DIA=0, _END_LEN=0` | END_TYPE |

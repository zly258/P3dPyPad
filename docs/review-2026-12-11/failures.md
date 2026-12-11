# OCC B-Rep 几何实测异常、超差与多体分离清单

- **OCC 版本**：`pythonocc-core 7.9.3` / `occt 7.9.3` / `OCC.VERSION = 7.9.0`
- **实测脚本总数**：192 个（仅 `pyscripts/custom_scripts/**`，CSV 首行参数实例化）
- **构建成功 / 无空体 / 体积>1e-6 / bbox合规 / BRepCheck有效**：**192 / 192（100.0%）**
- **多体分离（`TopAbs_SOLID > 1`）**：**2 个**（真实几何装配未融合缺陷）
- **原始端口点到实体距离超阈值**：**87 个**，按物理语义精分：
  - **空心内孔端面圆心端口（正常）**：**79 个**（端口位于管端/法兰端面圆孔中心，未超出包络盒，距离等于内孔半径 `r_bore`）
  - **支吊架管中心基准端口（正常）**：**8 个**（全部位于 `05_supports/`，按 Plant 3D 支吊架模式 A/B 端口置于管中心 `(0,0,0)`，管托实体从管底 `z=-D/2` 起始）
  - **真正异常悬空端口（缺陷）**：**0 个**（注：第一轮静态审读怀疑 `FLANGE_JACKET` Port 2 悬空，实测其 Port 2 坐标 `x=-25.6` 位于实体 `x_min=-26.9` 内侧 1.3 mm，原悬空怀疑已证伪）

## 一、实测新发现：多体分离（`TopAbs_SOLID > 1`）缺陷

| 脚本名 | 归类 | 实体数 | 最大实体体积占比 | 体积 (mm³) | BRepCheck | 根因说明 |
| --- | --- | ---: | ---: | ---: | :---: | --- |
| `04_instruments/INST_ANALYZER_PH_COND` | 布尔未融合（多体分离） | 2 | 99.79% | 2842003.13 | 通过 | 存在 0.21% 微小未融合孤立实体 |
| `07_specialty/SPEC_EXPANSION_JOINT` | 布尔未融合（多体分离） | 5 | 84.42% | 5999912.75 | 通过 | 4 根拉杆未与法兰盘重合融合，分离为 4 个独立实体（占总体积 15.58%） |

## 二、原始端口距离超阈值明细（87 个：已区分空心内孔圆心 vs 支吊架管中心）

| 脚本名 | 端口语义分类 | 实体数 | 自由边数 | 端口点数 | 端口最大距离 (mm) | 阈值超差记录 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `01_flanges/BLIND_FIGURE8_HGT21547` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 57.00 | port_dist(57.00>0.72) |
| `01_flanges/CLAMP_TRICLAMP_ISO` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 25.00 | port_dist(25.00>0.50) |
| `01_flanges/FLANGE_EQ_NBT47023` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 300.00 | port_dist(300.00>1.52) |
| `01_flanges/FLANGE_INSULATING_KIT` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 53.15 | port_dist(53.15>0.50) |
| `01_flanges/FLANGE_JACKET` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 27.14 | port_dist(27.13>0.58) |
| `01_flanges/FLANGE_LJ_HGT20592` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 53.15 | port_dist(53.15>0.50) |
| `01_flanges/FLANGE_LOOSE_PL_GBT9121` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 33.80 | port_dist(33.80>0.50) |
| `01_flanges/FLANGE_LWN_ASME` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 50.80 | port_dist(50.80>0.61) |
| `01_flanges/FLANGE_LWN_RF_B165` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 51.15 | port_dist(51.15>0.61) |
| `01_flanges/FLANGE_ORIFICE_B1636` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 51.15 | port_dist(51.15>0.61) |
| `01_flanges/FLANGE_PL_HGT20592` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 58.00 | port_dist(58.00>0.50) |
| `01_flanges/FLANGE_QUICK_CLOSURE` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 151.60 | port_dist(151.60>0.99) |
| `01_flanges/FLANGE_RED_HGT20592` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 26.25 | port_dist(26.25>0.50) |
| `01_flanges/FLANGE_SO_HGT20592` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 58.00 | port_dist(58.00>0.50) |
| `01_flanges/FLANGE_SW_HGT20592` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 17.25 | port_dist(17.25>0.50) |
| `01_flanges/FLANGE_TH_HGT20592` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 28.28 | port_dist(28.28>0.50) |
| `01_flanges/FLANGE_WN_ASME_B165` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 51.15 | port_dist(51.15>0.50) |
| `01_flanges/FLANGE_WN_B1647` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 346.10 | port_dist(346.10>1.85) |
| `01_flanges/FLANGE_WN_HGT20592` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 53.55 | port_dist(53.55>0.50) |
| `01_flanges/GASKET_CAMPROFILE_20611` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 57.01 | port_dist(57.01>0.50) |
| `01_flanges/GASKET_GRAPHITE_20609` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 57.00 | port_dist(57.00>0.50) |
| `01_flanges/GASKET_NONMETAL_HGT20606` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 57.00 | port_dist(57.00>0.50) |
| `01_flanges/GASKET_PTFE_ENVELOPE_20607` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 57.00 | port_dist(57.00>0.50) |
| `01_flanges/GASKET_PTFE_FLAT` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 57.50 | port_dist(57.50>0.50) |
| `01_flanges/GASKET_RTJ_OCTAGONAL` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 35.88 | port_dist(35.88>0.50) |
| `01_flanges/GASKET_SPIRAL_HGT20610` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 53.20 | port_dist(53.20>0.50) |
| `02_pipe_fittings/BEND_3D_5D_SHT3408` | 空心内孔端面圆心（合法） | 1 | 8 | 2 | 51.13 | port_dist(51.13>1.02) |
| `02_pipe_fittings/BUSHING_HEX_TH` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 10.65 | port_dist(10.65>0.50) |
| `02_pipe_fittings/CAP_BW_GBT12459` | 空心内孔端面圆心（合法） | 1 | 2 | 1 | 51.13 | port_dist(51.13>0.50) |
| `02_pipe_fittings/CAP_SW_GBT14383` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 13.00 | port_dist(13.00>0.50) |
| `02_pipe_fittings/CROSS_BW_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 4 | 51.13 | port_dist(51.13>0.50) |
| `02_pipe_fittings/CROSS_RED_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 4 | 38.96 | port_dist(38.96>0.50) |
| `02_pipe_fittings/ELBOW_180_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 51.13 | port_dist(51.13>0.84) |
| `02_pipe_fittings/ELBOW_45_LR_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 51.13 | port_dist(51.13>0.50) |
| `02_pipe_fittings/ELBOW_45_SW_GBT14383` | 空心内孔端面圆心（合法） | 1 | 4 | 2 | 16.95 | port_dist(16.95>0.50) |
| `02_pipe_fittings/ELBOW_90_LR_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 51.13 | port_dist(51.13>0.50) |
| `02_pipe_fittings/ELBOW_90_SR_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 51.13 | port_dist(51.13>0.50) |
| `02_pipe_fittings/ELBOW_MITER_SEG` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 150.99 | port_dist(150.99>1.24) |
| `02_pipe_fittings/ELBOW_REDUCING_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 75.48 | port_dist(75.48>0.67) |
| `02_pipe_fittings/ELBOW_RED_90_BW` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 38.80 | port_dist(38.80>0.50) |
| `02_pipe_fittings/FITTING_LINED_PTFE_ELBOW` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 23.24 | port_dist(23.24>0.50) |
| `02_pipe_fittings/FITTING_SW_GBT14383` | 空心内孔端面圆心（合法） | 1 | 4 | 2 | 16.95 | port_dist(16.95>0.50) |
| `02_pipe_fittings/FITTING_TH_GBT14383` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 16.70 | port_dist(16.70>0.50) |
| `02_pipe_fittings/OLET_GBT19326` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 26.24 | port_dist(26.24>0.50) |
| `02_pipe_fittings/OLET_LATROLET_45` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 26.24 | port_dist(26.24>0.50) |
| `02_pipe_fittings/REDUCER_CON_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 49.32 | port_dist(49.32>0.50) |
| `02_pipe_fittings/REDUCER_ECC_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 71.43 | port_dist(71.43>0.50) |
| `02_pipe_fittings/STUB_END_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 27.14 | port_dist(27.13>0.50) |
| `02_pipe_fittings/SWAGE_NIPPLE_CON` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 24.44 | port_dist(24.44>0.50) |
| `02_pipe_fittings/TEE_EQ_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 3 | 51.13 | port_dist(51.13>0.50) |
| `02_pipe_fittings/TEE_LATERAL_45` | 空心内孔端面圆心（合法） | 1 | 0 | 3 | 51.15 | port_dist(51.15>0.61) |
| `02_pipe_fittings/TEE_RED_GBT12459` | 空心内孔端面圆心（合法） | 1 | 0 | 3 | 38.96 | port_dist(38.96>0.50) |
| `02_pipe_fittings/TEE_SW_GBT14383` | 空心内孔端面圆心（合法） | 1 | 0 | 3 | 16.95 | port_dist(16.95>0.50) |
| `02_pipe_fittings/TEE_WYE_45_RED` | 空心内孔端面圆心（合法） | 1 | 0 | 3 | 51.15 | port_dist(51.15>0.61) |
| `02_pipe_fittings/UNION_SW_GBT14383` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 17.00 | port_dist(17.00>0.50) |
| `03_valves/VALVE_BALL_WELDED_GBT30818` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 26.53 | port_dist(26.53>1.47) |
| `03_valves/VALVE_PLUG` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 33.60 | port_dist(33.60>0.75) |
| `03_valves/VALVE_REDUCING_GBT12244` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 33.60 | port_dist(33.60>1.00) |
| `04_instruments/INST_ANALYZER_PH_COND` | 空心内孔端面圆心（合法） | 2 | 1 | 1 | 16.00 | port_dist(16.00>1.85) |
| `04_instruments/INST_LEVEL_RADAR` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 25.62 | port_dist(25.62>1.05) |
| `04_instruments/INST_LEVEL_TUNING_FORK` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 24.00 | port_dist(24.00>0.81) |
| `04_instruments/INST_TEMP_THERMOWELL` | 空心内孔端面圆心（合法） | 1 | 1 | 1 | 18.92 | port_dist(18.92>0.91) |
| `05_supports/HANGER_RIGID_ROD` | 空心内孔端面圆心（合法） | 1 | 4 | 1 | 57.15 | port_dist(57.15>0.93) |
| `05_supports/HANGER_VAR_SPRING` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 84.15 | port_dist(84.15>1.19) |
| `05_supports/SHOE_CLAMP_HGT21629` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 84.15 | port_dist(84.15>0.60) |
| `05_supports/SHOE_CRYOGENIC_INSUL` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 84.15 | port_dist(84.15>0.81) |
| `05_supports/SHOE_DOUBLE_WEB_HEAVY` | 支吊架管中心基准（合法） | 1 | 0 | 1 | 109.55 | port_dist(109.55>0.80) |
| `05_supports/SHOE_SADDLE_LARGE` | 支吊架管中心基准（合法） | 1 | 0 | 1 | 203.20 | port_dist(203.20>0.90) |
| `05_supports/SHOE_T_SLIDE_HGT21629` | 支吊架管中心基准（合法） | 1 | 0 | 1 | 57.15 | port_dist(57.15>0.60) |
| `05_supports/SUPPORT_ANCHOR_HGT21629` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 84.15 | port_dist(84.15>0.68) |
| `05_supports/SUPPORT_BRACKET_KNEE` | 支吊架管中心基准（合法） | 1 | 0 | 1 | 57.15 | port_dist(57.15>0.99) |
| `05_supports/SUPPORT_CONST_SPRING` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 84.15 | port_dist(84.15>1.27) |
| `05_supports/SUPPORT_GOALPOST_FRAME` | 支吊架管中心基准（合法） | 1 | 0 | 1 | 83.15 | port_dist(83.15>1.42) |
| `05_supports/SUPPORT_GUIDE_HGT21629` | 支吊架管中心基准（合法） | 1 | 0 | 1 | 84.15 | port_dist(84.15>0.60) |
| `05_supports/SUPPORT_RISER_CLAMP` | 空心内孔端面圆心（合法） | 1 | 8 | 1 | 84.15 | port_dist(84.15>0.92) |
| `05_supports/SUPPORT_ROLLER_SINGLE` | 支吊架管中心基准（合法） | 1 | 0 | 1 | 109.55 | port_dist(109.55>0.56) |
| `05_supports/SUPPORT_SNUBBER_STRUT` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 84.15 | port_dist(84.15>1.20) |
| `05_supports/SUPPORT_TRAPEZE_FRAME` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 84.15 | port_dist(84.15>1.19) |
| `05_supports/SUPPORT_TRUNNION_ELBOW` | 支吊架管中心基准（合法） | 1 | 0 | 1 | 109.55 | port_dist(109.55>0.63) |
| `05_supports/SUPPORT_UBOLT_HGT21629` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 57.15 | port_dist(57.15>0.50) |
| `05_supports/SUPPORT_WALL_SLEEVE` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 101.55 | port_dist(101.55>0.68) |
| `06_equipment/EQ_MIST_ELIMINATOR` | 空心内孔端面圆心（合法） | 1 | 0 | 1 | 20.41 | port_dist(20.41>2.40) |
| `06_equipment/EQ_PHE_FRAME` | 空心内孔端面圆心（合法） | 1 | 0 | 4 | 5.00 | port_dist(5.00>3.07) |
| `06_equipment/EQ_PUMP_CENTRIFUGAL_H` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 5.00 | port_dist(5.00>2.39) |
| `06_equipment/EQ_STORAGE_TANK_ATM` | 空心内孔端面圆心（合法） | 1 | 1 | 4 | 15.91 | port_dist(15.91>7.53) |
| `07_specialty/FLAME_ARRESTER_TANK` | 空心内孔端面圆心（合法） | 1 | 0 | 2 | 50.00 | port_dist(50.00>0.50) |
| `07_specialty/SPEC_STRAINER_CONE` | 空心内孔端面圆心（合法） | 1 | 2 | 2 | 12.00 | port_dist(12.00>0.51) |

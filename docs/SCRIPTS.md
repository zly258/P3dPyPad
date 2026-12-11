# Open-Source Parametric Script Catalog (624 Scripts)

[English](./SCRIPTS.md) | [简体中文](./SCRIPTS.zh-CN.md) | [Back to README](../README.en.md)

P3dPyPad ships **624** open-source AutoCAD Plant 3D parametric Python component scripts (with **464** co-located `.csv` specification tables) under [`pyscripts/`](../pyscripts/). Every script is verified with OpenCASCADE offscreen solid rendering and runs across the AutoCAD Plant 3D plugin (Python 2.7/3.x), the OCC offline desktop workbench (Python 3), and the WebAssembly 3D browser studio.

![P3dPyPad Open-Source Parametric Script Library Showcase](./images/scripts_showcase.png)

## Summary by Library

| Library | Directory | Scripts | CSV Spec Tables | Jump to Section |
|---|---|---:|---:|---|
| Chemical Industry Custom Components | `pyscripts/custom_scripts/` | 222 | 222 | [1. Chemical Industry Custom Components](#1-chemical-industry-custom-components-222-scripts) |
| Power Industry Pipe Supports (CD/ZD 2010) | `pyscripts/supports/cd_zd2010/` | 83 | 83 | [2. Power Industry Pipe Supports - CD/ZD 2010](#2-power-industry-pipe-supports---cdzd-2010-83-scripts) |
| Chemical Industry Pipe Supports (HG/T 22229) | `pyscripts/supports/hgt_22229/` | 159 | 159 | [3. Chemical Industry Pipe Supports - HG/T 22229](#3-chemical-industry-pipe-supports---hgt-22229-159-scripts) |
| AutoCAD Plant 3D System Defaults | `pyscripts/system_defaults/` | 160 | 0 | [4. AutoCAD Plant 3D System Defaults](#4-autocad-plant-3d-system-defaults-160-scripts) |
| **Total** | **`pyscripts/`** | **624** | **464** | All 624 scripts illustrated below |

## 1. Chemical Industry Custom Components (222 scripts)

Directory: `pyscripts/custom_scripts/`

### 1.1 Flanges, Blinds & Gaskets (`01_flanges`, 28)

![Flanges, Blinds & Gaskets](./images/scripts/custom_01_flanges.png)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`BLIND_FIGURE8_HGT21547`](../pyscripts/custom_scripts/01_flanges/BLIND_FIGURE8_HGT21547.py) | `Blind` | [`BLIND_FIGURE8_HGT21547.csv`](../pyscripts/custom_scripts/01_flanges/BLIND_FIGURE8_HGT21547.csv) (40 sizes) | HG/T 21547-2016 管道用 8 字盲板，由通孔环、实心盲板盘与加厚连接柄组成，含中心定位吊装孔 |
| 2 | [`BLIND_PADDLE_B1648`](../pyscripts/custom_scripts/01_flanges/BLIND_PADDLE_B1648.py) | `Blind` | [`BLIND_PADDLE_B1648.csv`](../pyscripts/custom_scripts/01_flanges/BLIND_PADDLE_B1648.csv) (40 sizes) | ASME B16.48 插板盲板(Paddle Blind)，由实心盲板盘、长操作手柄与端部圆头挂孔特征组成 |
| 3 | [`CLAMP_TRICLAMP_ISO`](../pyscripts/custom_scripts/01_flanges/CLAMP_TRICLAMP_ISO.py) | `Flange` | [`CLAMP_TRICLAMP_ISO.csv`](../pyscripts/custom_scripts/01_flanges/CLAMP_TRICLAMP_ISO.csv) (5 sizes) | 医药/精细化工卫生级 Tri-Clamp 快装卡箍接头(ISO 2852 / DIN 32676)，含双卡箍法兰盘、中间密封垫片、快装卡箍环与蝶形螺母 |
| 4 | [`FLANGE_BL_HGT20592`](../pyscripts/custom_scripts/01_flanges/FLANGE_BL_HGT20592.py) | `Blind` | [`FLANGE_BL_HGT20592.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_BL_HGT20592.csv) (38 sizes) | HG/T 20592-2009 PN16 RF 突面法兰盖(盲法兰 BL)，实心封堵结构，含清晰 RF 突面台阶与加厚盲板盘 |
| 5 | [`FLANGE_EQ_NBT47023`](../pyscripts/custom_scripts/01_flanges/FLANGE_EQ_NBT47023.py) | `Flange` | [`FLANGE_EQ_NBT47023.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_EQ_NBT47023.csv) (5 sizes) | NB/T 47023-2012 长颈对焊压力容器主法兰 (DN400~DN1200)，含厚重法兰盘、RF/FM 密封台阶与加长锥形容器焊颈 |
| 6 | [`FLANGE_INSULATING_KIT`](../pyscripts/custom_scripts/01_flanges/FLANGE_INSULATING_KIT.py) | `Flange` | [`FLANGE_INSULATING_KIT.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_INSULATING_KIT.csv) (4 sizes) | 管道阴极保护绝缘法兰总成，由对称双带颈对焊法兰、中间突出绝缘密封垫盘与双侧绝缘套管视觉台阶组成 |
| 7 | [`FLANGE_JACKET`](../pyscripts/custom_scripts/01_flanges/FLANGE_JACKET.py) | `Flange` | [`FLANGE_JACKET.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_JACKET.csv) (5 sizes) | 带蒸汽/热媒夹套的管法兰，内管法兰外再加一层同心夹套腔与夹套接管，用于易凝、高粘或需伴热的介质管线 |
| 8 | [`FLANGE_LJ_HGT20592`](../pyscripts/custom_scripts/01_flanges/FLANGE_LJ_HGT20592.py) | `Flange` | [`FLANGE_LJ_HGT20592.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_LJ_HGT20592.csv) (5 sizes) | HG/T 20592-2009 PN16 对焊环松套法兰(PJ/SE)，由翻边对焊短节、翻边密封环与活套法兰盘组成，台阶层次清晰 |
| 9 | [`FLANGE_LOOSE_PL_GBT9121`](../pyscripts/custom_scripts/01_flanges/FLANGE_LOOSE_PL_GBT9121.py) | `Flange` | [`FLANGE_LOOSE_PL_GBT9121.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_LOOSE_PL_GBT9121.csv) (5 sizes) | GB/T 9121-2010 平焊环板式松套钢制管法兰，法兰环可自由旋转便于对孔，常与翻边短节或平焊环配套用于腐蚀介质管道 |
| 10 | [`FLANGE_LWN_ASME`](../pyscripts/custom_scripts/01_flanges/FLANGE_LWN_ASME.py) | `Flange` | [`FLANGE_LWN_ASME.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_LWN_ASME.csv) (5 sizes) | ASME B16.5 设备接管专用长焊颈法兰(LWN)，加长厚壁直筒颈部、颈根过渡台阶与 RF 突面密封面 |
| 11 | [`FLANGE_LWN_RF_B165`](../pyscripts/custom_scripts/01_flanges/FLANGE_LWN_RF_B165.py) | `Flange` | [`FLANGE_LWN_RF_B165.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_LWN_RF_B165.csv) (6 sizes) | ASME B16.5 Class150/300/600 长颈对焊设备接管法兰(LWN RF)，加长厚壁直颈、颈根加强过渡锥与 RF 突面密封面 |
| 12 | [`FLANGE_ORIFICE_B1636`](../pyscripts/custom_scripts/01_flanges/FLANGE_ORIFICE_B1636.py) | `Flange` | [`FLANGE_ORIFICE_B1636.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_ORIFICE_B1636.csv) (4 sizes) | ASME B16.36 孔板法兰单件，采用加厚法兰盘、标准锥形焊颈、RF 突面与侧向对称双取压短节(含取压通孔) |
| 13 | [`FLANGE_PL_HGT20592`](../pyscripts/custom_scripts/01_flanges/FLANGE_PL_HGT20592.py) | `Flange` | [`FLANGE_PL_HGT20592.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_PL_HGT20592.csv) (5 sizes) | HG/T 20592-2009 PN16 RF 板式平焊法兰(PL)，清晰突面密封台阶、平板法兰盘与贯通平焊内孔 |
| 14 | [`FLANGE_QUICK_CLOSURE`](../pyscripts/custom_scripts/01_flanges/FLANGE_QUICK_CLOSURE.py) | `Blind` | [`FLANGE_QUICK_CLOSURE.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_QUICK_CLOSURE.csv) (4 sizes) | 清管器收发筒/过滤器快开盲板总成，含对焊筒节、锁紧卡箍环、弧形快开盲盖与侧向单臂铰链开启机构 |
| 15 | [`FLANGE_RED_HGT20592`](../pyscripts/custom_scripts/01_flanges/FLANGE_RED_HGT20592.py) | `Flange` | [`FLANGE_RED_HGT20592.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_RED_HGT20592.csv) (5 sizes) | 异径带颈法兰(Reducing Flange)，大规格法兰盘配小口径通孔与小锥颈，直接实现法兰端变径连接 |
| 16 | [`FLANGE_SO_HGT20592`](../pyscripts/custom_scripts/01_flanges/FLANGE_SO_HGT20592.py) | `Flange` | [`FLANGE_SO_HGT20592.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_SO_HGT20592.csv) (38 sizes) | HG/T 20592-2009 PN16 RF 带颈平焊法兰(SO)，含清晰 RF 突面、法兰盘外廓与短锥形加强颈 |
| 17 | [`FLANGE_SW_HGT20592`](../pyscripts/custom_scripts/01_flanges/FLANGE_SW_HGT20592.py) | `Flange` | [`FLANGE_SW_HGT20592.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_SW_HGT20592.csv) (5 sizes) | HG/T 20592-2009 PN40 RF 承插焊法兰(SW)，含清晰 RF 突面、承插加强颈与内部阶梯承插孔台阶 |
| 18 | [`FLANGE_TH_HGT20592`](../pyscripts/custom_scripts/01_flanges/FLANGE_TH_HGT20592.py) | `Flange` | [`FLANGE_TH_HGT20592.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_TH_HGT20592.csv) (5 sizes) | HG/T 20592-2009 PN16 RF 螺纹法兰(Th)，含 RF 突面、法兰盘、加厚螺纹颈及后端螺纹导向沉口台阶 |
| 19 | [`FLANGE_WN_ASME_B165`](../pyscripts/custom_scripts/01_flanges/FLANGE_WN_ASME_B165.py) | `Flange` | [`FLANGE_WN_ASME_B165.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_WN_ASME_B165.csv) (48 sizes) | ASME B16.5-2075 Class150/300/600 突面带颈对焊法兰(WN)，区分 1.6mm(含于厚度)与 6.4mm(另计)突面台阶，LOD300 工业美学标准 |
| 20 | [`FLANGE_WN_B1647`](../pyscripts/custom_scripts/01_flanges/FLANGE_WN_B1647.py) | `Flange` | [`FLANGE_WN_B1647.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_WN_B1647.csv) (5 sizes) | ASME B16.47 Series A/B 大口径带颈对焊法兰 (DN700~DN1200 Class150/300)，厚重法兰盘、大锥颈与清晰突面台阶 |
| 21 | [`FLANGE_WN_HGT20592`](../pyscripts/custom_scripts/01_flanges/FLANGE_WN_HGT20592.py) | `Flange` | [`FLANGE_WN_HGT20592.csv`](../pyscripts/custom_scripts/01_flanges/FLANGE_WN_HGT20592.csv) (38 sizes) | HG/T 20592-2009 PN16 RF 突面带颈对焊法兰(WN)，LOD300 工业美学标准（清晰突面台阶、法兰盘外廓、锥形焊颈与贯通内孔） |
| 22 | [`GASKET_CAMPROFILE_20611`](../pyscripts/custom_scripts/01_flanges/GASKET_CAMPROFILE_20611.py) | `Flange` | [`GASKET_CAMPROFILE_20611.csv`](../pyscripts/custom_scripts/01_flanges/GASKET_CAMPROFILE_20611.csv) (1 sizes) | HG/T 20611-2009 具有覆盖层的齿形组合垫，金属齿形骨架外覆石墨或 PTFE 层，适用于高温高压及临氢工况 |
| 23 | [`GASKET_GRAPHITE_20609`](../pyscripts/custom_scripts/01_flanges/GASKET_GRAPHITE_20609.py) | `Flange` | [`GASKET_GRAPHITE_20609.csv`](../pyscripts/custom_scripts/01_flanges/GASKET_GRAPHITE_20609.csv) (1 sizes) | HG/T 20609-2009 金属包覆垫片，石棉/石墨/PTFE 非金属芯外全包金属薄板，适用于中高压及高温法兰密封 |
| 24 | [`GASKET_NONMETAL_HGT20606`](../pyscripts/custom_scripts/01_flanges/GASKET_NONMETAL_HGT20606.py) | `Flange` | [`GASKET_NONMETAL_HGT20606.csv`](../pyscripts/custom_scripts/01_flanges/GASKET_NONMETAL_HGT20606.csv) (1 sizes) | HG/T 20606-2009 非金属平垫片，用于突面法兰的低压常温密封，可调内径外径与厚度 |
| 25 | [`GASKET_PTFE_ENVELOPE_20607`](../pyscripts/custom_scripts/01_flanges/GASKET_PTFE_ENVELOPE_20607.py) | `Flange` | [`GASKET_PTFE_ENVELOPE_20607.csv`](../pyscripts/custom_scripts/01_flanges/GASKET_PTFE_ENVELOPE_20607.csv) (1 sizes) | HG/T 20607-2009 聚四氟乙烯包覆垫片，金属或石棉芯外包 PTFE 薄层，适用于强腐蚀介质密封 |
| 26 | [`GASKET_PTFE_FLAT`](../pyscripts/custom_scripts/01_flanges/GASKET_PTFE_FLAT.py) | `Flange` | [`GASKET_PTFE_FLAT.csv`](../pyscripts/custom_scripts/01_flanges/GASKET_PTFE_FLAT.csv) (5 sizes) | HG/T 20606-2009 非金属 PTFE/非石棉突面(RF)与全平面(FF)平垫片，结构平整清晰，适配各类中低压法兰 |
| 27 | [`GASKET_RTJ_OCTAGONAL`](../pyscripts/custom_scripts/01_flanges/GASKET_RTJ_OCTAGONAL.py) | `Flange` | [`GASKET_RTJ_OCTAGONAL.csv`](../pyscripts/custom_scripts/01_flanges/GASKET_RTJ_OCTAGONAL.csv) (19 sizes) | ASME B16.20 高压法兰金属八角形环垫(RTJ)，精准还原上下双倒角八角截面环体 |
| 28 | [`GASKET_SPIRAL_HGT20610`](../pyscripts/custom_scripts/01_flanges/GASKET_SPIRAL_HGT20610.py) | `Flange` | [`GASKET_SPIRAL_HGT20610.csv`](../pyscripts/custom_scripts/01_flanges/GASKET_SPIRAL_HGT20610.csv) (38 sizes) | HG/T 20610-2009 带内外环金属缠绕垫片(D型)，内外金属定位环与凸出缠绕密封带三层清晰台阶 |

### 1.2 Pipe Fittings & Olets (`02_pipe_fittings`, 30)

![Pipe Fittings & Olets](./images/scripts/custom_02_pipe_fittings.png)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`BEND_3D_5D_SHT3408`](../pyscripts/custom_scripts/02_pipe_fittings/BEND_3D_5D_SHT3408.py) | `Elbow` | [`BEND_3D_5D_SHT3408.csv`](../pyscripts/custom_scripts/02_pipe_fittings/BEND_3D_5D_SHT3408.csv) (20 sizes) | SH/T 3408 石油化工3D/5D大半径中频感应煨制弯管 90度，含两端直管段与贯通内流道 |
| 2 | [`BUSHING_HEX_TH`](../pyscripts/custom_scripts/02_pipe_fittings/BUSHING_HEX_TH.py) | `Reducer` | [`BUSHING_HEX_TH.csv`](../pyscripts/custom_scripts/02_pipe_fittings/BUSHING_HEX_TH.csv) (16 sizes) | GB/T 14383 / ASME B16.11 锻钢六角内外螺纹补芯，含外螺纹柱体、六角扳手头台阶与贯通内螺纹孔 |
| 3 | [`CAP_BW_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/CAP_BW_GBT12459.py) | `Cap` | [`CAP_BW_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/CAP_BW_GBT12459.csv) (42 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 钢制对焊标准2:1椭圆形管帽，含直边段与中空内腔 |
| 4 | [`CAP_SW_GBT14383`](../pyscripts/custom_scripts/02_pipe_fittings/CAP_SW_GBT14383.py) | `Cap` | [`CAP_SW_GBT14383.csv`](../pyscripts/custom_scripts/02_pipe_fittings/CAP_SW_GBT14383.csv) (15 sizes) | GB/T 14383-2071 锻钢承插焊管帽 (Class 3000)，加厚圆筒本体+平顶倒角+内部承插盲孔 |
| 5 | [`CROSS_BW_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/CROSS_BW_GBT12459.py) | `Cross` | [`CROSS_BW_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/CROSS_BW_GBT12459.csv) (42 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 钢制对焊等径四通 (系列I)，四端对称中心距与十字贯通内流道 |
| 6 | [`CROSS_RED_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/CROSS_RED_GBT12459.py) | `Cross` | [`CROSS_RED_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/CROSS_RED_GBT12459.csv) (86 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 钢制对焊异径四通 (系列I)，主管大径、两侧支管缩径，先并外壳再并内芯一次差集 |
| 7 | [`ELBOW_180_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_180_GBT12459.py) | `Elbow` | [`ELBOW_180_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_180_GBT12459.csv) (42 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 180度长半径对焊回弯头 (1.5D, 系列I)，精准中心距 2R 与贯通内流道 |
| 8 | [`ELBOW_45_LR_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_45_LR_GBT12459.py) | `Elbow` | [`ELBOW_45_LR_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_45_LR_GBT12459.csv) (42 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 45度长半径对焊弯头 (1.5D, 系列I)，精准中心距与贯通内流道 |
| 9 | [`ELBOW_45_SW_GBT14383`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_45_SW_GBT14383.py) | `Elbow` | [`ELBOW_45_SW_GBT14383.csv`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_45_SW_GBT14383.csv) (15 sizes) | GB/T 14383-2071/ASME B16.11(已核实) 锻钢承插焊45度弯头 (Class 3000)，含双端加厚承插肩与承插台阶孔 |
| 10 | [`ELBOW_90_LR_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_90_LR_GBT12459.py) | `Elbow` | [`ELBOW_90_LR_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_90_LR_GBT12459.csv) (42 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 90度长半径对焊弯头 (1.5D, 系列I)，精准弯曲半径与贯通内流道 |
| 11 | [`ELBOW_90_SR_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_90_SR_GBT12459.py) | `Elbow` | [`ELBOW_90_SR_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_90_SR_GBT12459.csv) (38 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 90度短半径对焊弯头 (1.0D, 系列I)，紧凑弯曲半径与贯通内流道 |
| 12 | [`ELBOW_MITER_SEG`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_MITER_SEG.py) | `Elbow` | [`ELBOW_MITER_SEG.csv`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_MITER_SEG.csv) (5 sizes) | 大口径90度多节焊接虾米腰弯头 (3~5节)，清晰表达斜切焊缝节段与贯通内流道 |
| 13 | [`ELBOW_REDUCING_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_REDUCING_GBT12459.py) | `Reducer` | [`ELBOW_REDUCING_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_REDUCING_GBT12459.csv) (1 sizes) | GB/T 12459-2017 异径弯头，两端通径不同，用于既转弯又缩径的管段，可减少一个异径管与一个弯头的焊接点 |
| 14 | [`ELBOW_RED_90_BW`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_RED_90_BW.py) | `Elbow` | [`ELBOW_RED_90_BW.csv`](../pyscripts/custom_scripts/02_pipe_fittings/ELBOW_RED_90_BW.csv) (5 sizes) | 90度长半径变径对焊弯头，基于 ARC3D2 实现大端进小端出平滑渐缩与贯通内流道 |
| 15 | [`FITTING_LINED_PTFE_ELBOW`](../pyscripts/custom_scripts/02_pipe_fittings/FITTING_LINED_PTFE_ELBOW.py) | `Elbow` | [`FITTING_LINED_PTFE_ELBOW.csv`](../pyscripts/custom_scripts/02_pipe_fittings/FITTING_LINED_PTFE_ELBOW.csv) (19 sizes) | HG/T 20592 PN16 衬氟(PTFE)/衬胶防腐 90度法兰弯头，含双端法兰、加厚衬里法兰翻边与贯通防腐内流道 |
| 16 | [`FITTING_SW_GBT14383`](../pyscripts/custom_scripts/02_pipe_fittings/FITTING_SW_GBT14383.py) | `Elbow` | [`FITTING_SW_GBT14383.csv`](../pyscripts/custom_scripts/02_pipe_fittings/FITTING_SW_GBT14383.csv) (15 sizes) | GB/T 14383-2071/ASME B16.11(已核实) 锻钢承插焊90度弯头 (Class 3000)，含加厚承插端肩、承插台阶孔与贯通内流道 |
| 17 | [`FITTING_TH_GBT14383`](../pyscripts/custom_scripts/02_pipe_fittings/FITTING_TH_GBT14383.py) | `Coupling` | [`FITTING_TH_GBT14383.csv`](../pyscripts/custom_scripts/02_pipe_fittings/FITTING_TH_GBT14383.csv) (18 sizes) | GB/T 14383-2071 锻钢全管箍内螺纹接头 (Class 3000)，含加厚锻钢筒体、两端倒角与阶梯内孔 |
| 18 | [`OLET_GBT19326`](../pyscripts/custom_scripts/02_pipe_fittings/OLET_GBT19326.py) | `Tee` | [`OLET_GBT19326.csv`](../pyscripts/custom_scripts/02_pipe_fittings/OLET_GBT19326.csv) (30 sizes) | GB/T 19326-2072/MSS SP-97(已核实) 锻制对焊支管台 Weldolet，含主管马鞍裁切、锥形补强肩与贯通支管内孔 |
| 19 | [`OLET_LATROLET_45`](../pyscripts/custom_scripts/02_pipe_fittings/OLET_LATROLET_45.py) | `Tee` | [`OLET_LATROLET_45.csv`](../pyscripts/custom_scripts/02_pipe_fittings/OLET_LATROLET_45.csv) (9 sizes) | GB/T 19326 / MSS SP-97 锻制45度斜支管台 Latrolet，含主管马鞍裁切、倾斜45度锥形补强肩与支管对焊端 |
| 20 | [`PLUG_HEX_TH`](../pyscripts/custom_scripts/02_pipe_fittings/PLUG_HEX_TH.py) | `Cap` | [`PLUG_HEX_TH.csv`](../pyscripts/custom_scripts/02_pipe_fittings/PLUG_HEX_TH.csv) (9 sizes) | GB/T 14383 / ASME B16.11 锻钢六角头管塞丝堵，含外螺纹柱体与六角扳手头 |
| 21 | [`REDUCER_CON_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/REDUCER_CON_GBT12459.py) | `Reducer` | [`REDUCER_CON_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/REDUCER_CON_GBT12459.csv) (98 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 钢制对焊同心异径管 (系列I)，含两端直边与平滑锥段贯通内腔 |
| 22 | [`REDUCER_ECC_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/REDUCER_ECC_GBT12459.py) | `Reducer` | [`REDUCER_ECC_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/REDUCER_ECC_GBT12459.csv) (98 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 钢制对焊偏心异径管 (底平, 系列I)，含两端直边与贯通偏心内腔 |
| 23 | [`STUB_END_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/STUB_END_GBT12459.py) | `Cap` | [`STUB_END_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/STUB_END_GBT12459.csv) (5 sizes) | GB/T 12459-2017 翻边短节，与松套法兰配套使用，直管端对焊、翻边端作密封面，省去焊死法兰便于对孔拆装 |
| 24 | [`SWAGE_NIPPLE_CON`](../pyscripts/custom_scripts/02_pipe_fittings/SWAGE_NIPPLE_CON.py) | `Reducer` | [`SWAGE_NIPPLE_CON.csv`](../pyscripts/custom_scripts/02_pipe_fittings/SWAGE_NIPPLE_CON.csv) (5 sizes) | MSS SP-95 锻钢同心异径短节 Swage Nipple，含加长两端直管段、平滑锥段与贯通内流道 |
| 25 | [`TEE_EQ_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_EQ_GBT12459.py) | `Tee` | [`TEE_EQ_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_EQ_GBT12459.csv) (42 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 钢制对焊等径三通 (系列I)，精准中心距与三端贯通内流道 |
| 26 | [`TEE_LATERAL_45`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_LATERAL_45.py) | `Tee` | [`TEE_LATERAL_45.csv`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_LATERAL_45.csv) (5 sizes) | 钢制对焊45度斜三通 (Y型斜支管)，精准交点偏距与三端贯通内流道 |
| 27 | [`TEE_RED_GBT12459`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_RED_GBT12459.py) | `Tee` | [`TEE_RED_GBT12459.csv`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_RED_GBT12459.csv) (86 sizes) | GB/T 12459-2017/ASME B16.9(已核实) 钢制对焊异径三通 (系列I)，含主管与减径支管贯通内流道 |
| 28 | [`TEE_SW_GBT14383`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_SW_GBT14383.py) | `Tee` | [`TEE_SW_GBT14383.csv`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_SW_GBT14383.csv) (15 sizes) | GB/T 14383-2071/ASME B16.11(已核实) 锻钢承插焊等径三通 (Class 3000)，含三端加厚承插肩与承插台阶孔 |
| 29 | [`TEE_WYE_45_RED`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_WYE_45_RED.py) | `Tee` | [`TEE_WYE_45_RED.csv`](../pyscripts/custom_scripts/02_pipe_fittings/TEE_WYE_45_RED.csv) (5 sizes) | 钢制对焊45度异径斜三通，主管大径与45度斜支管缩径，含精准交点偏距与三端贯通内流道 |
| 30 | [`UNION_SW_GBT14383`](../pyscripts/custom_scripts/02_pipe_fittings/UNION_SW_GBT14383.py) | `Coupling` | [`UNION_SW_GBT14383.csv`](../pyscripts/custom_scripts/02_pipe_fittings/UNION_SW_GBT14383.csv) (8 sizes) | GB/T 14383-2071 锻钢承插焊活接头 (Class 3000)，含两端承插体、中间大直径六角锁紧螺母环与贯通流道 |

### 1.3 Industrial Valves (`03_valves`, 36)

![Industrial Valves](./images/scripts/custom_03_valves.png)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`ACTUATOR_ELECTRIC_MULTI`](../pyscripts/custom_scripts/03_valves/ACTUATOR_ELECTRIC_MULTI.py) | `Valve` | [`ACTUATOR_ELECTRIC_MULTI.csv`](../pyscripts/custom_scripts/03_valves/ACTUATOR_ELECTRIC_MULTI.csv) (4 sizes) | ISO 5210 智能多回转电动执行机构 (如 AUMA/Rotork 型)，含标准底座法兰、蜗轮箱体、散热筋水平驱动电机、防爆电气控制箱、就地操作面板、手动离合辐条手轮与明杆保护套管 |
| 2 | [`VALVE_ANGLE_GLOBE`](../pyscripts/custom_scripts/03_valves/VALVE_ANGLE_GLOBE.py) | `Valve` | [`VALVE_ANGLE_GLOBE.csv`](../pyscripts/custom_scripts/03_valves/VALVE_ANGLE_GLOBE.csv) (4 sizes) | 90度法兰角式截止阀(放料阀)。两个口都在水平面内成直角，手轮朝上；请连接在管端(端点)或设备管嘴转弯接管，不可直接插入连续直管中间 |
| 3 | [`VALVE_BALL_3WAY`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_3WAY.py) | `Valve` | [`VALVE_BALL_3WAY.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_3WAY.csv) (4 sizes) | T型三通法兰钢制球阀，含三端突面法兰(X- / X+ / Y-)、中心球腔、ISO 5211 顶台与长扳手柄 |
| 4 | [`VALVE_BALL_CRYO_EXT`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_CRYO_EXT.py) | `Valve` | [`VALVE_BALL_CRYO_EXT.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_CRYO_EXT.csv) (4 sizes) | 低温深冷长颈法兰球阀，含突面端法兰、球形阀腔、中法兰、加长保冷长颈、环形保冷滴水盘、防静电杆与长扳手柄 |
| 5 | [`VALVE_BALL_GBT12237`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_GBT12237.py) | `Valve` | [`VALVE_BALL_GBT12237.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_GBT12237.csv) (48 sizes) | 两片式法兰钢制浮动球阀，含突面端法兰、球形阀腔与中分合箱法兰、ISO 5211 顶台及长扳手柄 |
| 6 | [`VALVE_BALL_JACKETED`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_JACKETED.py) | `Valve` | [`VALVE_BALL_JACKETED.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_JACKETED.csv) (4 sizes) | 夹套保温法兰球阀，含缩径加宽突面端法兰、外包加粗圆柱保温夹套壳体、上下双伴热介质小法兰口、ISO顶台与长手柄 |
| 7 | [`VALVE_BALL_PNEU_SDV`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_PNEU_SDV.py) | `Valve` | [`VALVE_BALL_PNEU_SDV.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_PNEU_SDV.csv) (32 sizes) | 气动紧急切断法兰球阀 (XV/SDV)，含突面端法兰球阀主体、ISO 5211 支架、水平双缸气缸执行器、顶部回讯器与侧挂电磁阀 |
| 8 | [`VALVE_BALL_TRUNNION_API6D`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_TRUNNION_API6D.py) | `Valve` | [`VALVE_BALL_TRUNNION_API6D.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_TRUNNION_API6D.csv) (8 sizes) | API 6D 三片式法兰固定轴球阀，含突面端法兰、双侧合箱法兰环、底部耳轴支承盖与排污凸台、顶部安装台及蜗轮蜗杆减速箱手轮 |
| 9 | [`VALVE_BALL_WELDED_GBT30818`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_WELDED_GBT30818.py) | `Valve` | [`VALVE_BALL_WELDED_GBT30818.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BALL_WELDED_GBT30818.csv) (5 sizes) | GB/T 30818-2014 全焊接球阀，阀体为整体焊接结构、无外漏点，用于长输管线与罐区埋地敷设，含放空与排污短节 |
| 10 | [`VALVE_BUTTERFLY_FLANGED`](../pyscripts/custom_scripts/03_valves/VALVE_BUTTERFLY_FLANGED.py) | `Valve` | [`VALVE_BUTTERFLY_FLANGED.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BUTTERFLY_FLANGED.csv) (4 sizes) | 双法兰三偏心金属密封蝶阀，含左右突面端法兰、短圆环偏心阀体、长阀杆颈、顶置蜗轮箱与侧装辐条手轮 |
| 11 | [`VALVE_BUTTERFLY_LUG_API609`](../pyscripts/custom_scripts/03_valves/VALVE_BUTTERFLY_LUG_API609.py) | `Valve` | [`VALVE_BUTTERFLY_LUG_API609.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BUTTERFLY_LUG_API609.csv) (10 sizes) | API 609 Category B 支耳式高性能偏心蝶阀，含圆周全支耳阀体、突面密封面、底部轴端封盖、加长阀颈、ISO 5211 安装台及蜗轮箱手轮操作机构 |
| 12 | [`VALVE_BUTTERFLY_PNEU`](../pyscripts/custom_scripts/03_valves/VALVE_BUTTERFLY_PNEU.py) | `Valve` | [`VALVE_BUTTERFLY_PNEU.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BUTTERFLY_PNEU.csv) (14 sizes) | 气动对夹式蝶阀，含短圆环对夹阀体与定位耳、长阀杆颈、ISO支架、双作用水平气缸执行器、顶部回讯器与侧挂电磁阀 |
| 13 | [`VALVE_BUTTERFLY_WAFER`](../pyscripts/custom_scripts/03_valves/VALVE_BUTTERFLY_WAFER.py) | `Valve` | [`VALVE_BUTTERFLY_WAFER.csv`](../pyscripts/custom_scripts/03_valves/VALVE_BUTTERFLY_WAFER.csv) (14 sizes) | 手柄对夹式软密封蝶阀，含短圆环阀体、4耳对中定位耳、长阀杆保温颈、ISO顶台、扇形限位齿板与长手柄 |
| 14 | [`VALVE_CHECK_DUAL_PLATE_API594`](../pyscripts/custom_scripts/03_valves/VALVE_CHECK_DUAL_PLATE_API594.py) | `Valve` | [`VALVE_CHECK_DUAL_PLATE_API594.csv`](../pyscripts/custom_scripts/03_valves/VALVE_CHECK_DUAL_PLATE_API594.csv) (10 sizes) | API 594 双瓣止回阀（支持对夹 WF 与全支耳 LUG 型式），含紧凑圆环阀体、双侧突面密封面、上下双销轴止动螺塞、顶部起吊耳及可选圆周支耳 |
| 15 | [`VALVE_CHECK_LIFT`](../pyscripts/custom_scripts/03_valves/VALVE_CHECK_LIFT.py) | `Valve` | [`VALVE_CHECK_LIFT.csv`](../pyscripts/custom_scripts/03_valves/VALVE_CHECK_LIFT.csv) (4 sizes) | 法兰钢制升降式止回阀，含突面端法兰、球形阀体、圆形螺栓中法兰与加高圆柱导向阀盖 |
| 16 | [`VALVE_CHECK_SWING`](../pyscripts/custom_scripts/03_valves/VALVE_CHECK_SWING.py) | `Valve` | [`VALVE_CHECK_SWING.csv`](../pyscripts/custom_scripts/03_valves/VALVE_CHECK_SWING.csv) (46 sizes) | 法兰钢制旋启式止回阀，含突面端法兰、大容腔旋启阀体、圆形螺栓顶盖法兰、穹顶封盖、侧摇杆销轴凸台与顶部吊耳 |
| 17 | [`VALVE_CHECK_WAFER`](../pyscripts/custom_scripts/03_valves/VALVE_CHECK_WAFER.py) | `Valve` | [`VALVE_CHECK_WAFER.csv`](../pyscripts/custom_scripts/03_valves/VALVE_CHECK_WAFER.csv) (4 sizes) | 对夹式双瓣蝶形止回阀，含紧凑厚圆环阀体、双侧突面密封台阶、双销轴定位螺塞与顶部吊耳 |
| 18 | [`VALVE_DBB_DOUBLE_BLOCK`](../pyscripts/custom_scripts/03_valves/VALVE_DBB_DOUBLE_BLOCK.py) | `Valve` | [`VALVE_DBB_DOUBLE_BLOCK.csv`](../pyscripts/custom_scripts/03_valves/VALVE_DBB_DOUBLE_BLOCK.csv) (4 sizes) | 单阀体整体式双阻塞与泄放阀(Double Block & Bleed)，含突面端法兰、整体式锻钢阀体、顶部双球阀操纵杆及侧向针型泄放阀 |
| 19 | [`VALVE_DIAPHRAGM_PLUG`](../pyscripts/custom_scripts/03_valves/VALVE_DIAPHRAGM_PLUG.py) | `Valve` | [`VALVE_DIAPHRAGM_PLUG.csv`](../pyscripts/custom_scripts/03_valves/VALVE_DIAPHRAGM_PLUG.csv) (4 sizes) | 法兰堰式衬氟隔膜阀，含突面端法兰、堰式流道阀体、宽扁椭圆形隔膜压紧中法兰、钟形阀盖、阀杆与手轮 |
| 20 | [`VALVE_GATE_CAST_API600`](../pyscripts/custom_scripts/03_valves/VALVE_GATE_CAST_API600.py) | `Valve` | [`VALVE_GATE_CAST_API600.csv`](../pyscripts/custom_scripts/03_valves/VALVE_GATE_CAST_API600.csv) (8 sizes) | API 600 法兰螺栓阀盖明杆支架式(OS&Y)铸钢楔式闸阀，含突面端法兰、重型闸板中腔、螺栓中法兰、锥形阀盖、填料压盖、双柱支架、明杆与辐条手轮 |
| 21 | [`VALVE_GATE_CRYO_EXT`](../pyscripts/custom_scripts/03_valves/VALVE_GATE_CRYO_EXT.py) | `Valve` | [`VALVE_GATE_CRYO_EXT.csv`](../pyscripts/custom_scripts/03_valves/VALVE_GATE_CRYO_EXT.csv) (4 sizes) | 低温深冷长颈法兰明杆闸阀，含突面端法兰、中法兰、加长保冷长颈、环形保冷滴水盘、梯形支架、明杆与手轮 |
| 22 | [`VALVE_GATE_FORGED_API602`](../pyscripts/custom_scripts/03_valves/VALVE_GATE_FORGED_API602.py) | `Valve` | [`VALVE_GATE_FORGED_API602.csv`](../pyscripts/custom_scripts/03_valves/VALVE_GATE_FORGED_API602.csv) (5 sizes) | API 602 高压锻钢承插焊(SW)小口径闸阀，含锻造六角/阶梯承插端、螺栓压盖中法兰、紧凑支架、明杆与小手轮 |
| 23 | [`VALVE_GATE_GBT12221`](../pyscripts/custom_scripts/03_valves/VALVE_GATE_GBT12221.py) | `Valve` | [`VALVE_GATE_GBT12221.csv`](../pyscripts/custom_scripts/03_valves/VALVE_GATE_GBT12221.csv) (48 sizes) | 法兰连接明杆楔式弹性闸阀，含突面端法兰、扁圆中腔、中法兰阀盖、梯形支架、明杆与辐条手轮 |
| 24 | [`VALVE_GLOBE_BELLOWS`](../pyscripts/custom_scripts/03_valves/VALVE_GLOBE_BELLOWS.py) | `Valve` | [`VALVE_GLOBE_BELLOWS.csv`](../pyscripts/custom_scripts/03_valves/VALVE_GLOBE_BELLOWS.csv) (22 sizes) | 防有毒/易燃介质零泄漏波纹管密封法兰截止阀，含突面端法兰、球形流道阀体、加高波纹管密封长阀盖、副填料函、支架与辐条手轮 |
| 25 | [`VALVE_GLOBE_GBT12235`](../pyscripts/custom_scripts/03_valves/VALVE_GLOBE_GBT12235.py) | `Valve` | [`VALVE_GLOBE_GBT12235.csv`](../pyscripts/custom_scripts/03_valves/VALVE_GLOBE_GBT12235.csv) (35 sizes) | 法兰钢制直流式截止阀，含突面端法兰、标志性球形流道阀体、圆形中法兰阀盖、上支架、阀杆与辐条手轮 |
| 26 | [`VALVE_GLOBE_Y_TYPE`](../pyscripts/custom_scripts/03_valves/VALVE_GLOBE_Y_TYPE.py) | `Valve` | [`VALVE_GLOBE_Y_TYPE.csv`](../pyscripts/custom_scripts/03_valves/VALVE_GLOBE_Y_TYPE.csv) (4 sizes) | Y型直流斜杆法兰截止阀，含突面端法兰、直通低阻流道、45度倾斜阀盖与支架、斜置明杆与手轮 |
| 27 | [`VALVE_KNIFE_GATE`](../pyscripts/custom_scripts/03_valves/VALVE_KNIFE_GATE.py) | `Valve` | [`VALVE_KNIFE_GATE.csv`](../pyscripts/custom_scripts/03_valves/VALVE_KNIFE_GATE.csv) (4 sizes) | 对夹式明杆刀闸阀(料浆阀)，含超薄平板对夹阀体、压料填料函、顶部双柱龙门架、明杆与辐条手轮 |
| 28 | [`VALVE_PINCH_FLANGED`](../pyscripts/custom_scripts/03_valves/VALVE_PINCH_FLANGED.py) | `Valve` | [`VALVE_PINCH_FLANGED.csv`](../pyscripts/custom_scripts/03_valves/VALVE_PINCH_FLANGED.csv) (4 sizes) | 法兰封闭式夹管阀，含左右突面端法兰、鼓形双半拼合弹性护壳、加强肋环、顶部压杆支架与操作手轮 |
| 29 | [`VALVE_PLUG`](../pyscripts/custom_scripts/03_valves/VALVE_PLUG.py) | `Valve` | [`VALVE_PLUG.csv`](../pyscripts/custom_scripts/03_valves/VALVE_PLUG.csv) (1 sizes) | 直通式旋塞阀，锥形塞体 90° 旋转启闭，流道短、阻力小、启闭迅速，适用于含颗粒或高粘度介质的快速切断 |
| 30 | [`VALVE_PRV_PILOT`](../pyscripts/custom_scripts/03_valves/VALVE_PRV_PILOT.py) | `Valve` | [`VALVE_PRV_PILOT.csv`](../pyscripts/custom_scripts/03_valves/VALVE_PRV_PILOT.csv) (4 sizes) | 先导活塞式蒸汽减压阀，含双突面端法兰、球形主活塞阀体、上置大直径蝶形先导膜片室、顶部调压弹簧帽与侧导压管 |
| 31 | [`VALVE_PSV_BELLOWS_API526`](../pyscripts/custom_scripts/03_valves/VALVE_PSV_BELLOWS_API526.py) | `Valve` | [`VALVE_PSV_BELLOWS_API526.csv`](../pyscripts/custom_scripts/03_valves/VALVE_PSV_BELLOWS_API526.csv) (8 sizes) | API 526 平衡波纹管式弹簧全启安全阀（1D2~8T10 系列），含90度底进(-Z)侧出(+X)异径法兰、加粗波纹管导向腔、带侧向排气口的封闭弹簧罩与顶帽 |
| 32 | [`VALVE_REDUCING_GBT12244`](../pyscripts/custom_scripts/03_valves/VALVE_REDUCING_GBT12244.py) | `Valve` | [`VALVE_REDUCING_GBT12244.csv`](../pyscripts/custom_scripts/03_valves/VALVE_REDUCING_GBT12244.csv) (1 sizes) | GB/T 12244-2075 先导活塞式减压阀，含主阀体、先导阀、膜片室与顶部调节螺杆，用于蒸汽/气体的高压降减稳压 |
| 33 | [`VALVE_SAFETY_PILOT`](../pyscripts/custom_scripts/03_valves/VALVE_SAFETY_PILOT.py) | `Valve` | [`VALVE_SAFETY_PILOT.csv`](../pyscripts/custom_scripts/03_valves/VALVE_SAFETY_PILOT.csv) (4 sizes) | 先导式安全阀，含90度异径底进侧出突面法兰主阀体、低矮厚重主阀穹顶盖、侧挂先导阀体组件及外部导压取压管；两口成90度，请连接在立管管端(端点)或设备管嘴，不可直接插入连续直管中间 |
| 34 | [`VALVE_SAFETY_PSV`](../pyscripts/custom_scripts/03_valves/VALVE_SAFETY_PSV.py) | `Valve` | [`VALVE_SAFETY_PSV.csv`](../pyscripts/custom_scripts/03_valves/VALVE_SAFETY_PSV.csv) (4 sizes) | API 526 弹簧全启式安全阀 (PSV)，含90度水平面异径角式突面法兰、铸钢阀体、细高锥形弹簧罩与顶部封闭顶帽；两口成90度，请连接在管端(端点)或设备管嘴，不可直接插入连续直管中间 |
| 35 | [`VALVE_STEAM_TRAP`](../pyscripts/custom_scripts/03_valves/VALVE_STEAM_TRAP.py) | `Valve` | [`VALVE_STEAM_TRAP.csv`](../pyscripts/custom_scripts/03_valves/VALVE_STEAM_TRAP.csv) (4 sizes) | 法兰连接机械式蒸汽疏水阀，含左右突面端法兰、顶部连接阀头、下沉式圆柱疏水储水桶、螺栓封盖法兰与底部排污螺塞 |
| 36 | [`VALVE_STEAM_TRAP_BUCKET`](../pyscripts/custom_scripts/03_valves/VALVE_STEAM_TRAP_BUCKET.py) | `Valve` | [`VALVE_STEAM_TRAP_BUCKET.csv`](../pyscripts/custom_scripts/03_valves/VALVE_STEAM_TRAP_BUCKET.csv) (6 sizes) | 法兰连接倒吊桶式蒸汽疏水阀，含水平进出突面法兰、下沉式重型倒吊桶筒体、顶部螺栓检修盖法兰与底部排污螺塞（依据 GB/T 22654 / GB/T 12247 与公开样本包络） |

### 1.4 Process Instruments (`04_instruments`, 27)

![Process Instruments](./images/scripts/custom_04_instruments.png)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`INST_ANALYZER_PH_COND`](../pyscripts/custom_scripts/04_instruments/INST_ANALYZER_PH_COND.py) | `Instrument` | [`INST_ANALYZER_PH_COND.csv`](../pyscripts/custom_scripts/04_instruments/INST_ANALYZER_PH_COND.csv) (4 sizes) | 化工在线水质/过程分析仪 pH/电导率传感器总成，含过程法兰、浸入式长探杆、底部电极保护罩、上部延长颈管及防爆变送接线表头 |
| 2 | [`INST_CONTROL_3WAY`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_3WAY.py) | `Instrument` | [`INST_CONTROL_3WAY.csv`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_3WAY.csv) (4 sizes) | 化工气动薄膜三通分流/合流调节阀，含T型三端法兰阀体、双柱支架、侧装定位器及气动薄膜执行机构 |
| 3 | [`INST_CONTROL_CAGE_HANDWHEEL`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_CAGE_HANDWHEEL.py) | `Instrument` | [`INST_CONTROL_CAGE_HANDWHEEL.csv`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_CAGE_HANDWHEEL.csv) (8 sizes) | 气动薄膜笼式导向调节阀（带侧装手轮机构），含直通球形笼式阀体、双端配对法兰、下底法兰、螺栓上阀盖、双柱支架、侧装手轮离合机构、智能定位器及多弹簧气动膜头 |
| 4 | [`INST_CONTROL_ELECTRIC`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_ELECTRIC.py) | `Instrument` | [`INST_CONTROL_ELECTRIC.csv`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_ELECTRIC.csv) (4 sizes) | 化工电动单座调节阀，含双端法兰球形阀体、双柱支架、顶部电动执行机构箱体、侧装伺服电机、液晶控制盒及应急手轮 |
| 5 | [`INST_CONTROL_ROTARY`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_ROTARY.py) | `Instrument` | [`INST_CONTROL_ROTARY.csv`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_ROTARY.csv) (4 sizes) | 化工气动V型球阀/偏心旋转调节阀，含双端法兰紧凑旋转阀体、气动双活塞齿轮齿条执行器及顶装智能定位器/回讯器 |
| 6 | [`INST_CONTROL_VALVE`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_VALVE.py) | `Instrument` | [`INST_CONTROL_VALVE.csv`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_VALVE.csv) (4 sizes) | 化工气动薄膜单座调节阀，含双端法兰直通球形阀体、双柱支架、侧装智能定位器及顶部多弹簧气动膜头 |
| 7 | [`INST_CONTROL_VALVE_ACC`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_VALVE_ACC.py) | `Instrument` | [`INST_CONTROL_VALVE_ACC.csv`](../pyscripts/custom_scripts/04_instruments/INST_CONTROL_VALVE_ACC.csv) (6 sizes) | 气动调节阀侧挂附件集成包，含 NAMUR NE 14 公共安装支架、智能阀门定位器、空气过滤减压阀(AFR)、防爆电磁阀及顶部阀位限位开关盒（0 端口中心基准） |
| 8 | [`INST_FLAME_DETECTOR`](../pyscripts/custom_scripts/04_instruments/INST_FLAME_DETECTOR.py) | `Instrument` | [`INST_FLAME_DETECTOR.csv`](../pyscripts/custom_scripts/04_instruments/INST_FLAME_DETECTOR.csv) (4 sizes) | 化工防爆 UV/IR 火焰探测器，含重型安装背板、万向节调节支架、倾斜式防爆圆柱主壳、双侧电缆格兰及斜切光学视窗遮阳罩 |
| 9 | [`INST_FLOW_AVERAGING_PITOT`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_AVERAGING_PITOT.py) | `Instrument` | [`INST_FLOW_AVERAGING_PITOT.csv`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_AVERAGING_PITOT.csv) (6 sizes) | 均速管(阿牛巴)差压流量计，含法兰测量管段、对侧支撑座、插入颈、三阀组与一体化差压变送器表头，参考 ISO 3966 与工程样本包络 |
| 10 | [`INST_FLOW_CORIOLIS`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_CORIOLIS.py) | `Instrument` | [`INST_FLOW_CORIOLIS.csv`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_CORIOLIS.csv) (4 sizes) | 化工高精度科里奥利质量流量计，含双端法兰分流器、饱满下垂梯形/U形双测量管保护壳及顶装一体化双腔变送器表头 |
| 11 | [`INST_FLOW_MAG`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_MAG.py) | `Instrument` | [`INST_FLOW_MAG.csv`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_MAG.csv) (5 sizes) | 化工法兰式一体型电磁流量计，含双端法兰、饱满励磁线圈鼓形外壳、加粗过渡颈及顶装方形液晶转换器表头 |
| 12 | [`INST_FLOW_ORIFICE`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_ORIFICE.py) | `Instrument` | [`INST_FLOW_ORIFICE.csv`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_ORIFICE.csv) (5 sizes) | 化工对焊孔板流量计法兰组，含一对重型带取压嘴孔板法兰、夹持节流孔板及顶出位号标识手柄 |
| 13 | [`INST_FLOW_ROTAMETER`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_ROTAMETER.py) | `Instrument` | [`INST_FLOW_ROTAMETER.csv`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_ROTAMETER.csv) (4 sizes) | 化工竖直安装金属管浮子/转子流量计，含上下双法兰、金属锥形测量管及侧装磁耦合方形指示表头 |
| 14 | [`INST_FLOW_VENTURI`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_VENTURI.py) | `Instrument` | [`INST_FLOW_VENTURI.csv`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_VENTURI.csv) (4 sizes) | 化工经典文丘里管流量计，含双端法兰、入口圆筒段、收缩锥、喉管段、长扩散恢复锥及上下游环形取压室与取压嘴 |
| 15 | [`INST_FLOW_VORTEX`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_VORTEX.py) | `Instrument` | [`INST_FLOW_VORTEX.csv`](../pyscripts/custom_scripts/04_instruments/INST_FLOW_VORTEX.csv) (4 sizes) | 化工法兰式涡街流量计，含双端法兰测量管、旋涡发生体加强座、带散热片隔离颈及顶部防爆双腔圆筒表头 |
| 16 | [`INST_GAS_DETECTOR`](../pyscripts/custom_scripts/04_instruments/INST_GAS_DETECTOR.py) | `Instrument` | [`INST_GAS_DETECTOR.csv`](../pyscripts/custom_scripts/04_instruments/INST_GAS_DETECTOR.csv) (4 sizes) | 化工防爆固定式可燃/有毒气体探测器，含背部安装板、防爆圆形显示表壳、底部防雨传感器探头罩及顶部声光报警灯 |
| 17 | [`INST_LEVEL_DISPLACER`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_DISPLACER.py) | `Instrument` | [`INST_LEVEL_DISPLACER.csv`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_DISPLACER.csv) (4 sizes) | 化工侧装外浮筒液位/界位变送器，含加粗外浮筒承压腔、上下侧向双法兰、顶法兰、特征水平扭力管臂及智能变送器表头 |
| 18 | [`INST_LEVEL_GLASS_GAUGE`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_GLASS_GAUGE.py) | `Instrument` | [`INST_LEVEL_GLASS_GAUGE.csv`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_GLASS_GAUGE.csv) (4 sizes) | 化工重型铠装反射/透射式玻璃板液位计，含矩形重型视窗表体、上下角型针形根部截止阀与侧向双法兰 |
| 19 | [`INST_LEVEL_MAGNETIC`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_MAGNETIC.py) | `Instrument` | [`INST_LEVEL_MAGNETIC.csv`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_MAGNETIC.csv) (4 sizes) | 化工侧装双法兰磁翻板液位计，含比例饱满的主浮筒、前侧磁翻柱指示面板、上下侧向连接法兰及顶部放空/底部排污口 |
| 20 | [`INST_LEVEL_RADAR`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_RADAR.py) | `Instrument` | [`INST_LEVEL_RADAR.csv`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_RADAR.csv) (4 sizes) | 化工顶装法兰式高频脉冲/调频连续波雷达液位计，含过程法兰、饱满喇叭口天线、加粗散热连接颈及防爆双腔表头 |
| 21 | [`INST_LEVEL_TUNING_FORK`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_TUNING_FORK.py) | `Instrument` | [`INST_LEVEL_TUNING_FORK.csv`](../pyscripts/custom_scripts/04_instruments/INST_LEVEL_TUNING_FORK.csv) (4 sizes) | 化工侧装法兰式音叉液位开关，含过程连接法兰、特征双叉齿振动探头及外部防爆圆柱接线表头 |
| 22 | [`INST_PRESSURE_GAUGE`](../pyscripts/custom_scripts/04_instruments/INST_PRESSURE_GAUGE.py) | `Instrument` | [`INST_PRESSURE_GAUGE.csv`](../pyscripts/custom_scripts/04_instruments/INST_PRESSURE_GAUGE.csv) (4 sizes) | 化工管线法兰式压力表总成，含连接法兰、重型根部针形截止阀、加粗散热连接颈及大表盘圆筒表壳 |
| 23 | [`INST_PRESSURE_SYPHON`](../pyscripts/custom_scripts/04_instruments/INST_PRESSURE_SYPHON.py) | `Instrument` | [`INST_PRESSURE_SYPHON.csv`](../pyscripts/custom_scripts/04_instruments/INST_PRESSURE_SYPHON.csv) (6 sizes) | HG/T 20514 / DIN 16282 压力表环形冷凝弯管(Pigtail Syphon)，含底部过程螺纹六角接头、下立管、360度环形冷凝盘管、上立管及顶部内螺纹活接螺母座 |
| 24 | [`INST_PT_DPT_TRANSMITTER`](../pyscripts/custom_scripts/04_instruments/INST_PT_DPT_TRANSMITTER.py) | `Instrument` | [`INST_PT_DPT_TRANSMITTER.csv`](../pyscripts/custom_scripts/04_instruments/INST_PT_DPT_TRANSMITTER.csv) (4 sizes) | 化工智能压力/差压变送器总成，含底部连接法兰、三阀组阀块及手轮、双法兰膜盒传感器与防爆双腔液晶表头 |
| 25 | [`INST_SELF_REGULATOR`](../pyscripts/custom_scripts/04_instruments/INST_SELF_REGULATOR.py) | `Instrument` | [`INST_SELF_REGULATOR.csv`](../pyscripts/custom_scripts/04_instruments/INST_SELF_REGULATOR.csv) (4 sizes) | 化工自力式微压/氮封压力调节阀，含双端法兰阀体、顶部弹簧设定筒、底部大直径执行膜室及外置取压导压管 |
| 26 | [`INST_TEMP_THERMOWELL`](../pyscripts/custom_scripts/04_instruments/INST_TEMP_THERMOWELL.py) | `Instrument` | [`INST_TEMP_THERMOWELL.csv`](../pyscripts/custom_scripts/04_instruments/INST_TEMP_THERMOWELL.csv) (4 sizes) | 化工法兰式双金属/热电偶温度计总成，含比例饱满的锥形重型保护套管、过程法兰、加长散热颈及防爆圆盒接线表头 |
| 27 | [`INST_VALVE_MANIFOLD`](../pyscripts/custom_scripts/04_instruments/INST_VALVE_MANIFOLD.py) | `Instrument` | [`INST_VALVE_MANIFOLD.csv`](../pyscripts/custom_scripts/04_instruments/INST_VALVE_MANIFOLD.csv) (6 sizes) | IEC 61518 标准 54mm 中心距差压变送器三阀组/五阀组，含锻钢阀块、顶部腰形仪表安装法兰台、底部双过程六角接头、左右隔离针阀、前侧平衡针阀及后侧排污堵头 |

### 1.5 Pipe Supports (`05_supports`, 19)

![Pipe Supports](./images/scripts/custom_05_supports.png)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HANGER_RIGID_ROD`](../pyscripts/custom_scripts/05_supports/HANGER_RIGID_ROD.py) | `Support` | [`HANGER_RIGID_ROD.csv`](../pyscripts/custom_scripts/05_supports/HANGER_RIGID_ROD.csv) (5 sizes) | 刚性单吊杆吊架，含三螺栓双耳管夹、适中高度拉杆、开窗式花篮螺母与顶部生根耳板 |
| 2 | [`HANGER_VAR_SPRING`](../pyscripts/custom_scripts/05_supports/HANGER_VAR_SPRING.py) | `Support` | [`HANGER_VAR_SPRING.csv`](../pyscripts/custom_scripts/05_supports/HANGER_VAR_SPRING.csv) (5 sizes) | 可变弹簧吊架，含下部重型管夹、下吊杆、带载荷标尺槽圆柱弹簧筒、上拉杆与顶部生根耳板 |
| 3 | [`SHOE_CLAMP_HGT21629`](../pyscripts/custom_scripts/05_supports/SHOE_CLAMP_HGT21629.py) | `Support` | [`SHOE_CLAMP_HGT21629.csv`](../pyscripts/custom_scripts/05_supports/SHOE_CLAMP_HGT21629.csv) (5 sizes) | HG/T 21629-2071 A4 管夹式滑动管托，含双抱箍管夹、紧固双耳螺栓、双纵向立板与滑动底板 |
| 4 | [`SHOE_CRYOGENIC_INSUL`](../pyscripts/custom_scripts/05_supports/SHOE_CRYOGENIC_INSUL.py) | `Support` | [`SHOE_CRYOGENIC_INSUL.csv`](../pyscripts/custom_scripts/05_supports/SHOE_CRYOGENIC_INSUL.csv) (5 sizes) | 低温保冷管托，含高密度聚氨酯绝热瓦块、下半圆U形钢护壳、双道紧固抱箍、双立板与滑动底板 |
| 5 | [`SHOE_DOUBLE_WEB_HEAVY`](../pyscripts/custom_scripts/05_supports/SHOE_DOUBLE_WEB_HEAVY.py) | `Support` | [`SHOE_DOUBLE_WEB_HEAVY.csv`](../pyscripts/custom_scripts/05_supports/SHOE_DOUBLE_WEB_HEAVY.csv) (5 sizes) | 双立板重型焊接滑动管托，含双平行马鞍弧口立板、三道横向加强筋、外侧加劲肋与重型底板 |
| 6 | [`SHOE_SADDLE_LARGE`](../pyscripts/custom_scripts/05_supports/SHOE_SADDLE_LARGE.py) | `Support` | [`SHOE_SADDLE_LARGE.csv`](../pyscripts/custom_scripts/05_supports/SHOE_SADDLE_LARGE.csv) (5 sizes) | 大管径弧形鞍式管托，含120°弧形贴管护板、双横向鞍形肋板、中央纵肋与重型底板 |
| 7 | [`SHOE_T_SLIDE_HGT21629`](../pyscripts/custom_scripts/05_supports/SHOE_T_SLIDE_HGT21629.py) | `Support` | [`SHOE_T_SLIDE_HGT21629.csv`](../pyscripts/custom_scripts/05_supports/SHOE_T_SLIDE_HGT21629.csv) (5 sizes) | HG/T 21629-2071 A1 T型焊接滑动管托，含弧口纵向立板、两侧三角加强筋与滑动底板 |
| 8 | [`SUPPORT_ANCHOR_HGT21629`](../pyscripts/custom_scripts/05_supports/SUPPORT_ANCHOR_HGT21629.py) | `Support` | [`SUPPORT_ANCHOR_HGT21629.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_ANCHOR_HGT21629.csv) (5 sizes) | HG/T 21629-2071 D1 四向固定管架，含重型双抱箍、双立板焊鞍、扩展锚固底板与四向止推挡块 |
| 9 | [`SUPPORT_BRACKET_KNEE`](../pyscripts/custom_scripts/05_supports/SUPPORT_BRACKET_KNEE.py) | `Support` | [`SUPPORT_BRACKET_KNEE.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_BRACKET_KNEE.csv) (5 sizes) | 角钢三角形牛腿支架，含立墙背板、水平角钢横臂、斜撑角钢、节点板与管底垫块 |
| 10 | [`SUPPORT_CONST_SPRING`](../pyscripts/custom_scripts/05_supports/SUPPORT_CONST_SPRING.py) | `Support` | [`SUPPORT_CONST_SPRING.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_CONST_SPRING.csv) (5 sizes) | 恒力弹簧支吊架，含矩形主弹簧箱体、侧置偏心凸轮罩壳与主轴boss、下吊杆双耳管夹与顶部生根吊耳 |
| 11 | [`SUPPORT_GOALPOST_FRAME`](../pyscripts/custom_scripts/05_supports/SUPPORT_GOALPOST_FRAME.py) | `Support` | [`SUPPORT_GOALPOST_FRAME.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_GOALPOST_FRAME.csv) (5 sizes) | 槽钢落地门式管架，含左右槽钢立柱、顶部槽钢横梁、梁柱加劲板、管底垫块与底部锚固板 |
| 12 | [`SUPPORT_GUIDE_HGT21629`](../pyscripts/custom_scripts/05_supports/SUPPORT_GUIDE_HGT21629.py) | `Support` | [`SUPPORT_GUIDE_HGT21629.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_GUIDE_HGT21629.csv) (5 sizes) | HG/T 21629-2071 B1 导向管托，含双立板滑动管托、公用底座垫板与两侧L型限位导向挡块 |
| 13 | [`SUPPORT_RISER_CLAMP`](../pyscripts/custom_scripts/05_supports/SUPPORT_RISER_CLAMP.py) | `Support` | [`SUPPORT_RISER_CLAMP.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_RISER_CLAMP.csv) (5 sizes) | 立管承重双耳抱箍支架，管道沿Z轴竖直穿过，含双半圆重型抱箍、双侧长承重耳板、紧固螺栓与端部承压垫板 |
| 14 | [`SUPPORT_ROLLER_SINGLE`](../pyscripts/custom_scripts/05_supports/SUPPORT_ROLLER_SINGLE.py) | `Support` | [`SUPPORT_ROLLER_SINGLE.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_ROLLER_SINGLE.csv) (5 sizes) | 单滚轮滑动支座，含重型底板、两侧阶梯轴承座与加强筋、通长钢芯轴及中间双锥腰形钢滚轮 |
| 15 | [`SUPPORT_SNUBBER_STRUT`](../pyscripts/custom_scripts/05_supports/SUPPORT_SNUBBER_STRUT.py) | `Support` | [`SUPPORT_SNUBBER_STRUT.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_SNUBBER_STRUT.csv) (5 sizes) | 刚性拉撑杆/液压阻尼器，含重型管夹、两端球铰耳环与销轴、加粗液压阻尼缸筒、储油筒凸台与结构锚固座 |
| 16 | [`SUPPORT_TRAPEZE_FRAME`](../pyscripts/custom_scripts/05_supports/SUPPORT_TRAPEZE_FRAME.py) | `Support` | [`SUPPORT_TRAPEZE_FRAME.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_TRAPEZE_FRAME.csv) (5 sizes) | 门式双吊杆横担架，含底部槽钢横梁、管道托垫、左右双拉杆、锁紧螺母与顶部生根板 |
| 17 | [`SUPPORT_TRUNNION_ELBOW`](../pyscripts/custom_scripts/05_supports/SUPPORT_TRUNNION_ELBOW.py) | `Support` | [`SUPPORT_TRUNNION_ELBOW.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_TRUNNION_ELBOW.csv) (5 sizes) | 弯头假管支腿/耳轴支座，含顶部管弧口假管、补强马鞍颈圈、底部四向加劲肋与重型锚固底板 |
| 18 | [`SUPPORT_UBOLT_HGT21629`](../pyscripts/custom_scripts/05_supports/SUPPORT_UBOLT_HGT21629.py) | `Support` | [`SUPPORT_UBOLT_HGT21629.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_UBOLT_HGT21629.csv) (5 sizes) | HG/T 21629-2071 J1 U型螺栓管卡，含半圆弧弯杆、双竖直螺杆、双螺母垫圈与底部垫板 |
| 19 | [`SUPPORT_WALL_SLEEVE`](../pyscripts/custom_scripts/05_supports/SUPPORT_WALL_SLEEVE.py) | `Support` | [`SUPPORT_WALL_SLEEVE.csv`](../pyscripts/custom_scripts/05_supports/SUPPORT_WALL_SLEEVE.csv) (5 sizes) | 02S404 柔性/刚性穿墙防水套管，含同心钢套管、中央止水翼环法兰、端部密封压盘法兰与四向压紧螺栓耳 |

### 1.6 Process Equipment (`06_equipment`, 53)

![Process Equipment](./images/scripts/custom_06_equipment.png)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`EQUIPMENT_VERTICAL_VESSEL`](../pyscripts/custom_scripts/06_equipment/EQUIPMENT_VERTICAL_VESSEL.py) | `Equipment` | [`EQUIPMENT_VERTICAL_VESSEL.csv`](../pyscripts/custom_scripts/06_equipment/EQUIPMENT_VERTICAL_VESSEL.csv) (1 sizes) | 化工装置立式裙座支承气液分离罐/回流罐/缓冲容器 (符合 NB/T 47041，含带地脚螺栓座的圆筒裙座、裙座检查孔、上下椭球封头、侧向带旋臂吊杆人孔、液位计上下法兰口与工艺进出料口) |
| 2 | [`EQ_AGITATOR`](../pyscripts/custom_scripts/06_equipment/EQ_AGITATOR.py) | `Equipment` | [`EQ_AGITATOR.csv`](../pyscripts/custom_scripts/06_equipment/EQ_AGITATOR.csv) (1 sizes) | HG/T 3796 系列搅拌器桨型总成：桨式/推进式/涡轮式/锚式/螺带式，含搅拌轴与桨叶，按 P_TYPE 选择桨型 |
| 3 | [`EQ_AIR_COOLER_FIN`](../pyscripts/custom_scripts/06_equipment/EQ_AIR_COOLER_FIN.py) | `Equipment` | [`EQ_AIR_COOLER_FIN.csv`](../pyscripts/custom_scripts/06_equipment/EQ_AIR_COOLER_FIN.csv) (1 sizes) | API 661 / NB/T 47007 干式鼓风翅片管空气冷却器参数化模型，含顶部翅片管束箱、两端丝堵式管箱、下部风箱、双风机筒与风机毂、4根钢构支柱及进出口法兰 |
| 4 | [`EQ_CENTRIFUGE_DECANTER`](../pyscripts/custom_scripts/06_equipment/EQ_CENTRIFUGE_DECANTER.py) | `Equipment` | [`EQ_CENTRIFUGE_DECANTER.csv`](../pyscripts/custom_scripts/06_equipment/EQ_CENTRIFUGE_DECANTER.csv) (1 sizes) | 卧式螺旋卸料沉降离心机，含重型减振机座、圆柱+圆锥转鼓分箱保护罩、主副双驱动电机、差速器端壳体及进料/液相/固相 3 个工艺接口 |
| 5 | [`EQ_CENTRIFUGE_PEELER`](../pyscripts/custom_scripts/06_equipment/EQ_CENTRIFUGE_PEELER.py) | `Equipment` | [`EQ_CENTRIFUGE_PEELER.csv`](../pyscripts/custom_scripts/06_equipment/EQ_CENTRIFUGE_PEELER.csv) (6 sizes) | 卧式全自动刮刀卸料过滤离心机工程包络模型，含减振公共底座、卧式转鼓机壳、前开门盖与进料口、侧向滤液出口、前下斜槽滤饼排料口、后轴承箱及驱动电机（3 × FL 端口） |
| 6 | [`EQ_CHILLER_SCREW_SKID`](../pyscripts/custom_scripts/06_equipment/EQ_CHILLER_SCREW_SKID.py) | `Equipment` | [`EQ_CHILLER_SCREW_SKID.csv`](../pyscripts/custom_scripts/06_equipment/EQ_CHILLER_SCREW_SKID.csv) (1 sizes) | 工业水冷螺杆式冷冻机组撬块，含公共底座、双螺杆压缩机、卧式蒸发器、卧式冷凝器、电控柜及 4 个冷媒/冷却水接管法兰 |
| 7 | [`EQ_COMPRESSOR_RECIP`](../pyscripts/custom_scripts/06_equipment/EQ_COMPRESSOR_RECIP.py) | `Equipment` | [`EQ_COMPRESSOR_RECIP.csv`](../pyscripts/custom_scripts/06_equipment/EQ_COMPRESSOR_RECIP.csv) (1 sizes) | 往复式活塞压缩机撬装机组，含公共槽钢底座、中央曲轴箱、驱动电机、水平对称双气缸、顶部吸气与侧部排气缓冲罐及 2 个工艺接管法兰 |
| 8 | [`EQ_COMPRESSOR_SKID`](../pyscripts/custom_scripts/06_equipment/EQ_COMPRESSOR_SKID.py) | `Equipment` | [`EQ_COMPRESSOR_SKID.csv`](../pyscripts/custom_scripts/06_equipment/EQ_COMPRESSOR_SKID.csv) (1 sizes) | API 617 离心压缩机/鼓风机撬块参数化模型，含重型公共钢结构撬座、主驱动电机与散热轮廓、增速齿轮箱、联轴器护罩、离心压缩机蜗壳及轴向进口/顶部出口法兰 |
| 9 | [`EQ_CYCLONE_SEPARATOR`](../pyscripts/custom_scripts/06_equipment/EQ_CYCLONE_SEPARATOR.py) | `Equipment` | [`EQ_CYCLONE_SEPARATOR.csv`](../pyscripts/custom_scripts/06_equipment/EQ_CYCLONE_SEPARATOR.csv) (1 sizes) | 工业气固旋风分离器参数化模型，含主圆柱段、长锥体、切向矩形入口风道与矩形法兰、顶部溢流排气筒、底部卸料法兰及4个耳式支座 |
| 10 | [`EQ_DOUBLE_PIPE_HX`](../pyscripts/custom_scripts/06_equipment/EQ_DOUBLE_PIPE_HX.py) | `Equipment` | [`EQ_DOUBLE_PIPE_HX.csv`](../pyscripts/custom_scripts/06_equipment/EQ_DOUBLE_PIPE_HX.csv) (1 sizes) | 上下双层U形套管式换热器参数化模型，含双层平行外套管、后端180度回弯盒、上下层联通短管、双组钢结构支架及4个法兰工艺口 |
| 11 | [`EQ_DRYER_ROTARY`](../pyscripts/custom_scripts/06_equipment/EQ_DRYER_ROTARY.py) | `Equipment` | [`EQ_DRYER_ROTARY.csv`](../pyscripts/custom_scripts/06_equipment/EQ_DRYER_ROTARY.csv) (6 sizes) | 回转圆筒干燥机参数化模型，含主滚筒、前后双滚圈与托轮底座、大齿圈及驱动撬座、进出料端罩及4个工艺接口（湿料进/干料出/热风进/尾气出） |
| 12 | [`EQ_DUST_COLLECTOR_BAGHOUSE`](../pyscripts/custom_scripts/06_equipment/EQ_DUST_COLLECTOR_BAGHOUSE.py) | `Equipment` | [`EQ_DUST_COLLECTOR_BAGHOUSE.csv`](../pyscripts/custom_scripts/06_equipment/EQ_DUST_COLLECTOR_BAGHOUSE.csv) (6 sizes) | GB/T 6719 / HJ 2020 脉冲喷吹袋式除尘器，含四立柱支腿、锥形灰斗、加强筋滤袋箱体、顶部净气室与喷吹气包，及进气/净气/压缩空气/灰斗出口四法兰接管 |
| 13 | [`EQ_FILTER_BAG_VESSEL`](../pyscripts/custom_scripts/06_equipment/EQ_FILTER_BAG_VESSEL.py) | `Equipment` | [`EQ_FILTER_BAG_VESSEL.csv`](../pyscripts/custom_scripts/06_equipment/EQ_FILTER_BAG_VESSEL.csv) (1 sizes) | 多袋式精密过滤压力容器，含立式圆筒体、下椭圆封头、上部快开螺栓主法兰盖（含摇臂吊柱与手轮）、3 根均布支腿及侧进底出 2 个标准接管法兰 |
| 14 | [`EQ_FILTER_PRESS_PLATE`](../pyscripts/custom_scripts/06_equipment/EQ_FILTER_PRESS_PLATE.py) | `Equipment` | [`EQ_FILTER_PRESS_PLATE.csv`](../pyscripts/custom_scripts/06_equipment/EQ_FILTER_PRESS_PLATE.csv) (1 sizes) | 自动液压厢式/板框压滤机，含前后立柱支架、双侧水平主梁、液压压紧油缸及油缸座、多片厢式滤板组、活动压紧板、止推板及进料/滤液 2 个标准法兰 |
| 15 | [`EQ_FILTER_ROTARY_DRUM`](../pyscripts/custom_scripts/06_equipment/EQ_FILTER_ROTARY_DRUM.py) | `Equipment` | [`EQ_FILTER_ROTARY_DRUM.csv`](../pyscripts/custom_scripts/06_equipment/EQ_FILTER_ROTARY_DRUM.csv) (6 sizes) | 卧式转鼓真空过滤机工程包络模型，含四支腿机架、下部浆料槽与进料口、水平旋转过滤转鼓、端面分配阀头与真空滤液口、刮刀卸料滑槽滤饼口及驱动减速箱（3 × FL 端口） |
| 16 | [`EQ_FIRED_HEATER`](../pyscripts/custom_scripts/06_equipment/EQ_FIRED_HEATER.py) | `Equipment` | [`EQ_FIRED_HEATER.csv`](../pyscripts/custom_scripts/06_equipment/EQ_FIRED_HEATER.csv) (1 sizes) | HG/T 20525 立式圆筒管式炉，含炉体、内衬、底部燃烧器、水平管程进出口与顶部烟囱，用于工艺介质加热 |
| 17 | [`EQ_HEAD_LIBRARY`](../pyscripts/custom_scripts/06_equipment/EQ_HEAD_LIBRARY.py) | `Equipment` | [`EQ_HEAD_LIBRARY.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HEAD_LIBRARY.csv) (1 sizes) | GB/T 25198-2073 压力容器封头，按 H_TYPE 选择椭圆形(EHA)/碟形(DHA)/半球形/锥形/平盖封头，含直边段 |
| 18 | [`EQ_HEAT_EXCHANGER_AEL`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_AEL.py) | `Equipment` | [`EQ_HEAT_EXCHANGER_AEL.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_AEL.csv) (7 sizes) | TEMA / GB/T 151 AEL 型卧式固定管板换热器，含 A 型可拆平盖前管箱、E 型单程壳体、L 型可拆平盖后管箱、双鞍座与四法兰接管 |
| 19 | [`EQ_HEAT_EXCHANGER_AEP`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_AEP.py) | `Equipment` | [`EQ_HEAT_EXCHANGER_AEP.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_AEP.csv) (7 sizes) | TEMA / GB/T 151 AEP 型卧式外填料函浮头换热器，含 A 型可拆平盖前管箱、E 型单程壳体、P 型后端外填料函压盖与伸出式浮头筒盖、双鞍座与四法兰接管 |
| 20 | [`EQ_HEAT_EXCHANGER_AES`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_AES.py) | `Equipment` | [`EQ_HEAT_EXCHANGER_AES.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_AES.csv) (1 sizes) | GB/T 151 AES 型卧式浮头式管壳换热器，前端带可拆螺栓平盖A型管箱与吊盖旋臂，后端带显著加大直径S型浮头外头盖与对夹主法兰 |
| 21 | [`EQ_HEAT_EXCHANGER_AEU`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_AEU.py) | `Equipment` | [`EQ_HEAT_EXCHANGER_AEU.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_AEU.csv) (6 sizes) | TEMA / GB/T 151 AEU 型卧式 U 形管换热器，含前端带可拆螺栓平盖的 A 型管箱、单程 E 型壳体、后端椭圆封头、双鞍式支座及 4 个管壳程法兰口 |
| 22 | [`EQ_HEAT_EXCHANGER_BEM`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_BEM.py) | `Equipment` | [`EQ_HEAT_EXCHANGER_BEM.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_BEM.csv) (1 sizes) | GB/T 151 BEM 型卧式固定管板热交换器，含两端等径整体B/M型封头管箱、轴向端头管程接管、壳体中部波纹膨胀节、双鞍座及壳程上下接管 |
| 23 | [`EQ_HEAT_EXCHANGER_BES`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_BES.py) | `Equipment` | [`EQ_HEAT_EXCHANGER_BES.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_BES.csv) (1 sizes) | GB/T 151 BES 型卧式浮头式换热器，后端浮头可自由膨胀并带外导流筒，壳程进口配防冲板，管束可从后端整体抽出清洗 |
| 24 | [`EQ_HEAT_EXCHANGER_BEU`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_BEU.py) | `Equipment` | [`EQ_HEAT_EXCHANGER_BEU.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_BEU.csv) (1 sizes) | GB/T 151 BEU 型卧式 U 形管式热交换器，一端固定管板、U 形管束可自由膨胀并从后端整体抽出，适用于管壳温差大的工况 |
| 25 | [`EQ_HEAT_EXCHANGER_NEN`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_NEN.py) | `Equipment` | [`EQ_HEAT_EXCHANGER_NEN.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HEAT_EXCHANGER_NEN.csv) (7 sizes) | TEMA / GB/T 151 NEN 型卧式固定管板换热器，含前/后端与壳体焊为一体的 N 型整体管箱及可拆平盖、E 型单程壳体、双鞍座与四法兰接管 |
| 26 | [`EQ_HORIZONTAL_VESSEL`](../pyscripts/custom_scripts/06_equipment/EQ_HORIZONTAL_VESSEL.py) | `Equipment` | [`EQ_HORIZONTAL_VESSEL.csv`](../pyscripts/custom_scripts/06_equipment/EQ_HORIZONTAL_VESSEL.csv) (1 sizes) | NB/T 47042 卧式压力容器与气液分离器参数化模型，含卧式筒体、双 EHA 2:1 椭圆形封头、双鞍式支座、顶部人孔及 4 个工艺接管 |
| 27 | [`EQ_KETTLE_REBOILER_BKU`](../pyscripts/custom_scripts/06_equipment/EQ_KETTLE_REBOILER_BKU.py) | `Equipment` | [`EQ_KETTLE_REBOILER_BKU.csv`](../pyscripts/custom_scripts/06_equipment/EQ_KETTLE_REBOILER_BKU.csv) (1 sizes) | GB/T 151 BKU 型卧式釜式重沸器参数化模型，含前端B型封头管箱、偏心锥形扩大段、大直径蒸发壳体、后端椭圆封头、双鞍式支座及4个工艺接管 |
| 28 | [`EQ_MANHOLE_HGT21515`](../pyscripts/custom_scripts/06_equipment/EQ_MANHOLE_HGT21515.py) | `Equipment` | [`EQ_MANHOLE_HGT21515.csv`](../pyscripts/custom_scripts/06_equipment/EQ_MANHOLE_HGT21515.csv) (1 sizes) | HG/T 21515 常压/带颈平焊回转盖人孔组件参数化模型，含人孔筒节、法兰、回转盲盖、侧铰链轴支耳及盖顶吊耳 |
| 29 | [`EQ_MIST_ELIMINATOR`](../pyscripts/custom_scripts/06_equipment/EQ_MIST_ELIMINATOR.py) | `Equipment` | [`EQ_MIST_ELIMINATOR.csv`](../pyscripts/custom_scripts/06_equipment/EQ_MIST_ELIMINATOR.csv) (1 sizes) | HG/T 21586 抽屉式丝网除沫器，含丝网块、上下格栅与支撑圈，安装于塔器顶部或容器气相出口以分离雾滴 |
| 30 | [`EQ_MIXING_TANK_OPEN`](../pyscripts/custom_scripts/06_equipment/EQ_MIXING_TANK_OPEN.py) | `Equipment` | [`EQ_MIXING_TANK_OPEN.csv`](../pyscripts/custom_scripts/06_equipment/EQ_MIXING_TANK_OPEN.csv) (1 sizes) | 常压平盖搅拌配料槽参数化模型，含立式筒体、锥形排净底、顶部法兰平盖与半开检查口、顶部机架与搅拌电机减速机、4支腿底板及3个工艺接管 |
| 31 | [`EQ_PHE_FRAME`](../pyscripts/custom_scripts/06_equipment/EQ_PHE_FRAME.py) | `Equipment` | [`EQ_PHE_FRAME.csv`](../pyscripts/custom_scripts/06_equipment/EQ_PHE_FRAME.csv) (1 sizes) | NB/T 47004 可拆式板式热交换器参数化模型，含固定压紧板、传热板片束、活动压紧板、上下导杆、夹紧螺栓、后端支柱及前端 4 个法兰口 |
| 32 | [`EQ_PIG_LAUNCHER_RECEIVER`](../pyscripts/custom_scripts/06_equipment/EQ_PIG_LAUNCHER_RECEIVER.py) | `Equipment` | [`EQ_PIG_LAUNCHER_RECEIVER.csv`](../pyscripts/custom_scripts/06_equipment/EQ_PIG_LAUNCHER_RECEIVER.csv) (6 sizes) | 长输管道清管器发/收球筒工程包络模型，含主管接管与大小头变径段、扩径大筒体、快开盲板及铰链臂、双鞍座，以及主管/旁通驱动/放空/排污四法兰接管 |
| 33 | [`EQ_PUMP_CENTRIFUGAL_H`](../pyscripts/custom_scripts/06_equipment/EQ_PUMP_CENTRIFUGAL_H.py) | `Equipment` | [`EQ_PUMP_CENTRIFUGAL_H.csv`](../pyscripts/custom_scripts/06_equipment/EQ_PUMP_CENTRIFUGAL_H.csv) (1 sizes) | GB/T 5662 / ISO 2858 卧式单级单吸离心泵总成，含公共槽钢底座、蜗壳、轴向吸入/顶部排出法兰、联轴器护罩及卧式电机 |
| 34 | [`EQ_PUMP_INLINE_V`](../pyscripts/custom_scripts/06_equipment/EQ_PUMP_INLINE_V.py) | `Equipment` | [`EQ_PUMP_INLINE_V.csv`](../pyscripts/custom_scripts/06_equipment/EQ_PUMP_INLINE_V.csv) (1 sizes) | 立式管道离心泵参数化模型，含水平同轴进出口双法兰、立式泵体与底脚、联轴支架及顶置立式电机 |
| 35 | [`EQ_PUMP_METERING`](../pyscripts/custom_scripts/06_equipment/EQ_PUMP_METERING.py) | `Equipment` | [`EQ_PUMP_METERING.csv`](../pyscripts/custom_scripts/06_equipment/EQ_PUMP_METERING.csv) (1 sizes) | 机械/液压隔膜计量泵总成参数化模型，含底板、蜗轮蜗杆传动箱、冲程调节手轮、立式驱动电机、竖直隔膜泵头及上下进出口法兰 |
| 36 | [`EQ_PUMP_MULTISTAGE`](../pyscripts/custom_scripts/06_equipment/EQ_PUMP_MULTISTAGE.py) | `Equipment` | [`EQ_PUMP_MULTISTAGE.csv`](../pyscripts/custom_scripts/06_equipment/EQ_PUMP_MULTISTAGE.csv) (1 sizes) | 卧式节段式多级高压离心泵总成，含公共底座、吸入段、多级节段式泵体与拉紧凸缘环、吐出段、两端独立轴承箱、联轴器护罩、大功率电机及 2 个标准接管法兰 |
| 37 | [`EQ_REACTOR_AGITATED`](../pyscripts/custom_scripts/06_equipment/EQ_REACTOR_AGITATED.py) | `Equipment` | [`EQ_REACTOR_AGITATED.csv`](../pyscripts/custom_scripts/06_equipment/EQ_REACTOR_AGITATED.csv) (1 sizes) | GB/T 150 夹套搅拌反应釜参数化模型，含釜体、外部 U 形夹套、4×管式支腿、顶部机架/减速机/立式电机及 6 个工艺接管 |
| 38 | [`EQ_SPHERICAL_TANK`](../pyscripts/custom_scripts/06_equipment/EQ_SPHERICAL_TANK.py) | `Equipment` | [`EQ_SPHERICAL_TANK.csv`](../pyscripts/custom_scripts/06_equipment/EQ_SPHERICAL_TANK.csv) (1 sizes) | GB/T 12337 钢制球形储罐参数化模型，含大直径球壳、6根赤道支柱与基础环底板、中部拉杆环、顶部人孔及3个工艺进出口法兰 |
| 39 | [`EQ_SPIRAL_PLATE_HX`](../pyscripts/custom_scripts/06_equipment/EQ_SPIRAL_PLATE_HX.py) | `Equipment` | [`EQ_SPIRAL_PLATE_HX.csv`](../pyscripts/custom_scripts/06_equipment/EQ_SPIRAL_PLATE_HX.csv) (1 sizes) | GB/T 28712 卧式可拆型螺旋板换热器参数化模型，含扁圆柱螺旋主体、双端重型法兰端盖、双支腿底板及4个轴向/切向工艺接管 |
| 40 | [`EQ_STORAGE_TANK_ATM`](../pyscripts/custom_scripts/06_equipment/EQ_STORAGE_TANK_ATM.py) | `Equipment` | [`EQ_STORAGE_TANK_ATM.csv`](../pyscripts/custom_scripts/06_equipment/EQ_STORAGE_TANK_ATM.csv) (1 sizes) | NB/T 47003.1 立式圆筒形钢制焊接常压容器，含平底、筒体、碟形顶与顶部人孔，适用于常压储液罐、中间槽与缓冲罐 |
| 41 | [`EQ_STORAGE_TANK_CONE`](../pyscripts/custom_scripts/06_equipment/EQ_STORAGE_TANK_CONE.py) | `Equipment` | [`EQ_STORAGE_TANK_CONE.csv`](../pyscripts/custom_scripts/06_equipment/EQ_STORAGE_TANK_CONE.csv) (1 sizes) | NB/T 47003.1 常压固定锥顶立式储罐参数化模型，含平底边缘环、大筒体、锥顶、侧人孔、顶呼吸阀口及进出口接管 |
| 42 | [`EQ_STORAGE_TANK_FLOATING`](../pyscripts/custom_scripts/06_equipment/EQ_STORAGE_TANK_FLOATING.py) | `Equipment` | [`EQ_STORAGE_TANK_FLOATING.csv`](../pyscripts/custom_scripts/06_equipment/EQ_STORAGE_TANK_FLOATING.csv) (6 sizes) | API 650 / GB 50341 大型外浮顶立式钢制储罐工程包络模型，含平底边缘环、敞口罐壁、顶部抗风圈与加强圈、浮船式外浮顶、罐底人孔及顶部量油平台（0 端口中心基准） |
| 43 | [`EQ_SUPPORT_LEG`](../pyscripts/custom_scripts/06_equipment/EQ_SUPPORT_LEG.py) | `Equipment` | [`EQ_SUPPORT_LEG.csv`](../pyscripts/custom_scripts/06_equipment/EQ_SUPPORT_LEG.csv) (1 sizes) | NB/T 47065.2-2018 腿式支座，钢管支腿与垫板、底板组成，用于立式容器（D ≤ 4000 mm）支撑于地面或楼板 |
| 44 | [`EQ_SUPPORT_SADDLE_LUG`](../pyscripts/custom_scripts/06_equipment/EQ_SUPPORT_SADDLE_LUG.py) | `Equipment` | [`EQ_SUPPORT_SADDLE_LUG.csv`](../pyscripts/custom_scripts/06_equipment/EQ_SUPPORT_SADDLE_LUG.csv) (1 sizes) | NB/T 47065.1 卧式容器标准重型/轻型 120°包角鞍式支座参数化模型，含 120°弧形包角垫板、主腹板、5道立筋板及底板 |
| 45 | [`EQ_TANK_NOZZLE_ACCESSORIES`](../pyscripts/custom_scripts/06_equipment/EQ_TANK_NOZZLE_ACCESSORIES.py) | `Equipment` | [`EQ_TANK_NOZZLE_ACCESSORIES.csv`](../pyscripts/custom_scripts/06_equipment/EQ_TANK_NOZZLE_ACCESSORIES.csv) (6 sizes) | 储罐顶接管附件集成包单实体总成，含公共圆形加强底座、罐顶人孔、阻火呼吸阀立管罩、量油孔与泡沫/紧急泄压口（0 端口中心基准） |
| 46 | [`EQ_TANK_STAIR_PLATFORM`](../pyscripts/custom_scripts/06_equipment/EQ_TANK_STAIR_PLATFORM.py) | `Equipment` | [`EQ_TANK_STAIR_PLATFORM.csv`](../pyscripts/custom_scripts/06_equipment/EQ_TANK_STAIR_PLATFORM.csv) (1 sizes) | 立式储罐与塔器配套螺旋盘梯及顶部检修平台模块，含落地起步底板、内外双螺旋钢梯梁、防滑踏步、连续外侧双道安全护栏及无缝衔接顶部扇形平台 |
| 47 | [`EQ_TOWER_COLLECTOR_REDISTRIBUTOR`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_COLLECTOR_REDISTRIBUTOR.py) | `Equipment` | [`EQ_TOWER_COLLECTOR_REDISTRIBUTOR.csv`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_COLLECTOR_REDISTRIBUTOR.csv) (6 sizes) | 填料塔液体收集再分布器内件总成，含外围集液支承裙圈、上部斜叶片集液盘与升气管防液帽、中央集液混合槽及下部二次布液槽盘（中心基准 0 端口） |
| 48 | [`EQ_TOWER_COLUMN`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_COLUMN.py) | `Equipment` | [`EQ_TOWER_COLUMN.csv`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_COLUMN.csv) (1 sizes) | NB/T 47041 塔式容器参数化模型，含圆筒/锥形裙座、基础环与地脚螺栓座、塔体、上下封头、双人孔及 6 个工艺接管 |
| 49 | [`EQ_TOWER_DISTRIBUTOR`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_DISTRIBUTOR.py) | `Equipment` | [`EQ_TOWER_DISTRIBUTOR.csv`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_DISTRIBUTOR.csv) (6 sizes) | 填料塔槽盘式液体分布器内件总成，含外支承托圈、主分液槽、多排二级布液槽、升气管防液帽及顶部进液防冲挡箱（中心基准 0 端口） |
| 50 | [`EQ_TOWER_PACKING_BED`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_PACKING_BED.py) | `Equipment` | [`EQ_TOWER_PACKING_BED.csv`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_PACKING_BED.csv) (6 sizes) | 化工塔内件规整/散堆填料床层组件，含主填料床层、防壁流圈、底部支撑圈与支撑栅板及顶部压紧栅板（参考 HG/T 21518 系列待核实） |
| 51 | [`EQ_TOWER_TRAY`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_TRAY.py) | `Equipment` | [`EQ_TOWER_TRAY.csv`](../pyscripts/custom_scripts/06_equipment/EQ_TOWER_TRAY.csv) (1 sizes) | 塔内件塔板总成：塔盘板、降液管、溢流堰与支撑圈，按 T_TYPE 选择筛板/浮阀/泡罩型式，用于板式塔气液传质 |
| 52 | [`EQ_VERT_EXCHANGER`](../pyscripts/custom_scripts/06_equipment/EQ_VERT_EXCHANGER.py) | `Equipment` | [`EQ_VERT_EXCHANGER.csv`](../pyscripts/custom_scripts/06_equipment/EQ_VERT_EXCHANGER.csv) (1 sizes) | GB/T 151 立式管壳热交换器/热虹吸再沸器参数化模型，含立式壳体、上下管箱封头、4×耳式支座及 4 个工艺接管 |
| 53 | [`EQ_VESSEL_JACKETED_V`](../pyscripts/custom_scripts/06_equipment/EQ_VESSEL_JACKETED_V.py) | `Equipment` | [`EQ_VESSEL_JACKETED_V.csv`](../pyscripts/custom_scripts/06_equipment/EQ_VESSEL_JACKETED_V.csv) (1 sizes) | 立式带外部传热夹套压力容器，含上下 2:1 椭圆封头、4 根管式支腿、外部夹套、顶部人孔及 5 个工艺/夹套接管法兰 |

### 1.7 Specialty Components (`07_specialty`, 29)

![Specialty Components](./images/scripts/custom_07_specialty.png)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`FLAME_ARRESTER_TANK`](../pyscripts/custom_scripts/07_specialty/FLAME_ARRESTER_TANK.py) | `Cap` | [`FLAME_ARRESTER_TANK.csv`](../pyscripts/custom_scripts/07_specialty/FLAME_ARRESTER_TANK.csv) (1 sizes) | SY/T 0512 储罐阻火器，安装于罐顶呼吸阀下部，内含多层波纹阻火芯，阻止外部火焰经呼吸口窜入罐内 |
| 2 | [`SPEC_BREATHER_ARRESTER_API2000`](../pyscripts/custom_scripts/07_specialty/SPEC_BREATHER_ARRESTER_API2000.py) | `Valve` | [`SPEC_BREATHER_ARRESTER_API2000.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_BREATHER_ARRESTER_API2000.csv) (6 sizes) | API 2000 / API 2210 储罐顶部组合式阻火呼吸阀总成，含底部法兰(朝+Z)、带拉杆螺栓的阻火芯组件、分流三通及双侧正负压呼吸阀罩壳（外形按厂商样本包络） |
| 3 | [`SPEC_BREATHER_MANHOLE`](../pyscripts/custom_scripts/07_specialty/SPEC_BREATHER_MANHOLE.py) | `Valve` | [`SPEC_BREATHER_MANHOLE.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_BREATHER_MANHOLE.csv) (4 sizes) | SY/T 0511 储罐顶紧急泄压呼吸人孔，含大直径筒节、安装底法兰、密封法兰与加厚铰接配重盖 |
| 4 | [`SPEC_BREATHER_VALVE`](../pyscripts/custom_scripts/07_specialty/SPEC_BREATHER_VALVE.py) | `Valve` | [`SPEC_BREATHER_VALVE.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_BREATHER_VALVE.csv) (4 sizes) | SY/T 0511 储罐顶用阻火呼吸阀，含底部单法兰、阻火盘与双侧正负压呼吸阀罩壳 |
| 5 | [`SPEC_EXPANSION_JOINT`](../pyscripts/custom_scripts/07_specialty/SPEC_EXPANSION_JOINT.py) | `Instrument` | [`SPEC_EXPANSION_JOINT.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_EXPANSION_JOINT.csv) (4 sizes) | GB/T 12777 PN16 法兰连接轴向型金属波纹膨胀节，含双端法兰、多道环状波纹管与外置双限位拉杆耳板 |
| 6 | [`SPEC_FLAME_ARRESTER`](../pyscripts/custom_scripts/07_specialty/SPEC_FLAME_ARRESTER.py) | `Valve` | [`SPEC_FLAME_ARRESTER.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_FLAME_ARRESTER.csv) (4 sizes) | GB/T 13347 PN16 法兰连接管道阻火器，含双端法兰、对称锥形扩径段与中间加大阻火芯法兰壳体 |
| 7 | [`SPEC_FLEX_HOSE`](../pyscripts/custom_scripts/07_specialty/SPEC_FLEX_HOSE.py) | `Instrument` | [`SPEC_FLEX_HOSE.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_FLEX_HOSE.csv) (4 sizes) | GB/T 14525 PN16 法兰连接不锈钢金属软管总成，含双端法兰、扣压护套环与波纹网套直管段 |
| 8 | [`SPEC_FLOOR_DRAIN`](../pyscripts/custom_scripts/07_specialty/SPEC_FLOOR_DRAIN.py) | `Cap` | [`SPEC_FLOOR_DRAIN.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_FLOOR_DRAIN.csv) (3 sizes) | 化工防爆工业水封地漏，含方形带格栅顶盘、锥形集水漏斗腔、圆柱防爆水封筒及底部直出排水管 |
| 9 | [`SPEC_GOOSENECK_VENT`](../pyscripts/custom_scripts/07_specialty/SPEC_GOOSENECK_VENT.py) | `Cap` | [`SPEC_GOOSENECK_VENT.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_GOOSENECK_VENT.csv) (4 sizes) | 带底法兰与防雨防虫网口的 180 度回弯鹅颈放空管，含安装底法兰、竖直立管、180 度回弯段及喇叭防雨网口 |
| 10 | [`SPEC_LOADING_ARM`](../pyscripts/custom_scripts/07_specialty/SPEC_LOADING_ARM.py) | `Instrument` | [`SPEC_LOADING_ARM.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_LOADING_ARM.csv) (3 sizes) | 顶部装车用化工鹤管装车臂，含底立柱安装法兰、旋转接头组、弹簧平衡缸、水平外臂、外端旋转弯头及带密闭锥的竖直垂管 |
| 11 | [`SPEC_MIXER_DYNAMIC_LINE`](../pyscripts/custom_scripts/07_specialty/SPEC_MIXER_DYNAMIC_LINE.py) | `Instrument` | [`SPEC_MIXER_DYNAMIC_LINE.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_MIXER_DYNAMIC_LINE.csv) (4 sizes) | 化工管道在线动态混合器，含双端HG/T 20592 PN16法兰、扩径混料腔、排净口与径向驱动电机减速机 |
| 12 | [`SPEC_RESTRICTION_ORIFICE`](../pyscripts/custom_scripts/07_specialty/SPEC_RESTRICTION_ORIFICE.py) | `Valve` | [`SPEC_RESTRICTION_ORIFICE.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_RESTRICTION_ORIFICE.csv) (7 sizes) | HG/T 20570.15 对夹式管道限流孔板，含对中夹持外环、双侧密封凸台、孔板阶梯颈环与带标识铭牌的径向手柄 |
| 13 | [`SPEC_RUPTURE_DISC`](../pyscripts/custom_scripts/07_specialty/SPEC_RUPTURE_DISC.py) | `Valve` | [`SPEC_RUPTURE_DISC.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_RUPTURE_DISC.csv) (4 sizes) | GB/T 567 对夹式爆破片安全装置，含进口/出口夹持器双环与侧向标牌手柄 |
| 14 | [`SPEC_SAFETY_SHOWER`](../pyscripts/custom_scripts/07_specialty/SPEC_SAFETY_SHOWER.py) | `Instrument` | [`SPEC_SAFETY_SHOWER.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_SAFETY_SHOWER.csv) (3 sizes) | 复合式紧急冲淋洗眼器，含圆形落地底板、主立管、顶部冲淋横臂与莲蓬头、拉杆开关、中部洗眼盆与手推阀板及侧向进水法兰口 |
| 15 | [`SPEC_SAMPLE_COOLER`](../pyscripts/custom_scripts/07_specialty/SPEC_SAMPLE_COOLER.py) | `Valve` | [`SPEC_SAMPLE_COOLER.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_SAMPLE_COOLER.csv) (4 sizes) | 立式蛇管高压取样冷却器，含圆柱冷却壳体、上下端法兰盖、上下样液进出口、双侧冷却水接口与后置安装背板 |
| 16 | [`SPEC_SIGHT_GLASS`](../pyscripts/custom_scripts/07_specialty/SPEC_SIGHT_GLASS.py) | `Instrument` | [`SPEC_SIGHT_GLASS.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_SIGHT_GLASS.csv) (4 sizes) | HG/T 21619 PN16 直通法兰连接管道视镜，含双端法兰、方形/圆筒观察窗体与双侧玻璃压盖环 |
| 17 | [`SPEC_SILENCER_VENT`](../pyscripts/custom_scripts/07_specialty/SPEC_SILENCER_VENT.py) | `Cap` | [`SPEC_SILENCER_VENT.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_SILENCER_VENT.csv) (4 sizes) | 化工安全阀/放空管用立式放空消声器，含底部单法兰、锥形扩口、大直径消声筒体与顶部防雨帽 |
| 18 | [`SPEC_STATIC_MIXER`](../pyscripts/custom_scripts/07_specialty/SPEC_STATIC_MIXER.py) | `Instrument` | [`SPEC_STATIC_MIXER.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_STATIC_MIXER.csv) (4 sizes) | SV/SX 型化工管式法兰静态混合器，含双端法兰、直管主体、外表面混合节段标识环与上部加药支口 |
| 19 | [`SPEC_STEAM_EJECTOR`](../pyscripts/custom_scripts/07_specialty/SPEC_STEAM_EJECTOR.py) | `Instrument` | [`SPEC_STEAM_EJECTOR.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_STEAM_EJECTOR.csv) (4 sizes) | 拉瓦尔喷嘴型蒸汽喷射器/混合器，含动力蒸汽入口法兰、吸气室与顶部吸气法兰、收缩混合喉管、扩散管与出口法兰 |
| 20 | [`SPEC_STEAM_HEADER`](../pyscripts/custom_scripts/07_specialty/SPEC_STEAM_HEADER.py) | `Valve` | [`SPEC_STEAM_HEADER.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_STEAM_HEADER.csv) (6 sizes) | 工业蒸汽分配集管（分汽缸），含主入口法兰、筒体与椭球封头、双鞍座支座、底部疏水排凝口及 4/6/8 路带法兰蒸汽支路 |
| 21 | [`SPEC_STEAM_TRAP_STATION`](../pyscripts/custom_scripts/07_specialty/SPEC_STEAM_TRAP_STATION.py) | `Valve` | [`SPEC_STEAM_TRAP_STATION.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_STEAM_TRAP_STATION.csv) (7 sizes) | 一体化蒸汽疏水阀站总成，含进出口法兰、上下游隔离阀、Y型过滤器、中心疏水阀模块、止回阀及上方带阀旁路与排空检测接口（3 端口 FL） |
| 22 | [`SPEC_STRAINER_BASKET`](../pyscripts/custom_scripts/07_specialty/SPEC_STRAINER_BASKET.py) | `Valve` | [`SPEC_STRAINER_BASKET.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_STRAINER_BASKET.csv) (4 sizes) | HG/T 21637 PN16 法兰连接立式篮式过滤器，含双端法兰、立式加大滤筒、顶部快开盲法兰盖与底部支腿 |
| 23 | [`SPEC_STRAINER_CONE`](../pyscripts/custom_scripts/07_specialty/SPEC_STRAINER_CONE.py) | `Valve` | [`SPEC_STRAINER_CONE.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_STRAINER_CONE.csv) (4 sizes) | HG/T 21637 法兰夹持式锥形临时过滤器，含夹持环、加长锥形滤网壳体、加强环与侧向标识提柄 |
| 24 | [`SPEC_STRAINER_T_TYPE`](../pyscripts/custom_scripts/07_specialty/SPEC_STRAINER_T_TYPE.py) | `Valve` | [`SPEC_STRAINER_T_TYPE.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_STRAINER_T_TYPE.csv) (4 sizes) | HG/T 21637 法兰连接 T 型管道过滤器，含水平直通法兰管体、垂直下伸滤筒与快开盲法兰排污盖 |
| 25 | [`SPEC_STRAINER_Y`](../pyscripts/custom_scripts/07_specialty/SPEC_STRAINER_Y.py) | `Valve` | [`SPEC_STRAINER_Y.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_STRAINER_Y.csv) (4 sizes) | HG/T 21637 PN16 法兰连接 Y 型管道过滤器，含双端法兰、直管体、45度向下斜滤筒与盲法兰排污盖 |
| 26 | [`SPEC_TRACING_MANIFOLD`](../pyscripts/custom_scripts/07_specialty/SPEC_TRACING_MANIFOLD.py) | `Valve` | [`SPEC_TRACING_MANIFOLD.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_TRACING_MANIFOLD.csv) (6 sizes) | 蒸汽/热水伴热分配站（集管），含主进气法兰、排凝底堵、挂墙支架与4~12路带隔离阀伴热支路，参考伴热设计规定与SH/T 3040（待核实） |
| 27 | [`SPEC_TRAP_AIR_ELIMINATOR`](../pyscripts/custom_scripts/07_specialty/SPEC_TRAP_AIR_ELIMINATOR.py) | `Valve` | [`SPEC_TRAP_AIR_ELIMINATOR.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_TRAP_AIR_ELIMINATOR.csv) (3 sizes) | 化工管道自动排气阀（空气消除器），含底部HG/T 20592 PN16法兰、立式浮筒腔体、螺栓顶盖与顶部排气帽 |
| 28 | [`SPEC_UTILITY_STATION`](../pyscripts/custom_scripts/07_specialty/SPEC_UTILITY_STATION.py) | `Instrument` | [`SPEC_UTILITY_STATION.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_UTILITY_STATION.csv) (3 sizes) | 落地立柱式公用工程四路软管站，含底座立柱支架、软管挂架、水/汽/氮/风 4 路分配管汇、球阀与快装接头 |
| 29 | [`SPEC_VACUUM_BREAKER`](../pyscripts/custom_scripts/07_specialty/SPEC_VACUUM_BREAKER.py) | `Valve` | [`SPEC_VACUUM_BREAKER.csv`](../pyscripts/custom_scripts/07_specialty/SPEC_VACUUM_BREAKER.csv) (4 sizes) | 化工储罐顶用真空破坏阀，含底部HG/T 20592 PN16法兰、阀座、四柱导向罩与配重阀盖 |

## 2. Power Industry Pipe Supports - CD/ZD 2010 (83 scripts)

Directory: `pyscripts/supports/cd_zd2010/`

![Power Industry Pipe Supports CD/ZD 2010](./images/scripts/05_supports_cd_zd2010.png)

### Vol.1 Non-Integral Pipe Attachments (`vol1_non_integral_pipes`, 15)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`ZD_101`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_101.py) | `Support` | [`ZD_101.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_101.csv) (54 sizes) | CD-ZD2010 101 双孔管夹（水平管无保温双孔抱箍） |
| 2 | [`ZD_102`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_102.py) | `Support` | [`ZD_102.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_102.csv) (164 sizes) | CD-ZD2010 102 三孔管夹（水平管三孔承重抱箍） |
| 3 | [`ZD_103`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_103.py) | `Support` | [`ZD_103.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_103.csv) (11 sizes) | CD-ZD2010 103 C形螺杆管夹 |
| 4 | [`ZD_104`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_104.py) | `Support` | [`ZD_104.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_104.csv) (108 sizes) | CD-ZD2010 104 C形钢带管夹 |
| 5 | [`ZD_105`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_105.py) | `Support` | [`ZD_105.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_105.csv) (121 sizes) | CD-ZD2010 105 立管管夹（垂直管承重抱箍） |
| 6 | [`ZD_106`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_106.py) | `Support` | [`ZD_106.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_106.csv) (83 sizes) | CD-ZD2010 106 立管管担 |
| 7 | [`ZD_109`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_109.py) | `Support` | [`ZD_109.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_109.csv) (276 sizes) | CD-ZD2010 109 夹式管座 |
| 8 | [`ZD_111`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_111.py) | `Support` | [`ZD_111.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_111.csv) (288 sizes) | CD-ZD2010 111 夹式滑动支座 |
| 9 | [`ZD_113`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_113.py) | `Support` | [`ZD_113.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_113.csv) (161 sizes) | CD-ZD2010 113 夹式导向支座 |
| 10 | [`ZD_114`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_114.py) | `Support` | [`ZD_114.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_114.csv) (358 sizes) | CD-ZD2010 114 单径向限位支座 |
| 11 | [`ZD_115`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_115.py) | `Support` | [`ZD_115.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_115.csv) (166 sizes) | CD-ZD2010 115 双径向限位支座 |
| 12 | [`ZD_117`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_117.py) | `Support` | [`ZD_117.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_117.csv) (43 sizes) | CD-ZD2010 117 导向支架套筒 |
| 13 | [`ZD_118`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_118.py) | `Support` | [`ZD_118.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_118.csv) (100 sizes) | CD-ZD2010 118/119 U形圆钢螺栓管卡（配双螺母与垫圈） |
| 14 | [`ZD_130`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_130.py) | `Support` | [`ZD_130.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_130.csv) (143 sizes) | CD-ZD2010 130 管夹横担 |
| 15 | [`ZD_131`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_131.py) | `Support` | [`ZD_131.csv`](../pyscripts/supports/cd_zd2010/vol1_non_integral_pipes/ZD_131.csv) (26 sizes) | CD-ZD2010 131 管卡横担 |

### Vol.2 Integral Pipe Attachments (`vol2_integral_pipes`, 12)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`ZD_201`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_201.py) | `Support` | [`ZD_201.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_201.csv) (17 sizes) | CD-ZD2010 201 焊接吊板 |
| 2 | [`ZD_207`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_207.py) | `Support` | [`ZD_207.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_207.csv) (17 sizes) | CD-ZD2010 207 加强焊接吊板（带弧形马鞍补强垫板） |
| 3 | [`ZD_207`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_207.py) | `Support` | [`ZD_207.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_207.csv) (15 sizes) | CD-ZD2010 207 立管焊接吊板 |
| 4 | [`ZD_208`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_208.py) | `Support` | [`ZD_208.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_208.csv) (81 sizes) | CD-ZD2010 208 焊接管座 |
| 5 | [`ZD_209`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_209.py) | `Support` | [`ZD_209.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_209.csv) (54 sizes) | CD-ZD2010 209 加强焊接管座（U形双腹板箱式管座） |
| 6 | [`ZD_210`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_210.py) | `Support` | [`ZD_210.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_210.csv) (111 sizes) | CD-ZD2010 210 焊接固定支座 |
| 7 | [`ZD_211`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_211.py) | `Support` | [`ZD_211.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_211.csv) (22 sizes) | CD-ZD2010 211 垂直管道支架翼板 |
| 8 | [`ZD_212`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_212.py) | `Support` | [`ZD_212.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_212.csv) (18 sizes) | CD-ZD2010 212 循环水管道支座 |
| 9 | [`ZD_213`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_213.py) | `Support` | [`ZD_213.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_213.csv) (41 sizes) | CD-ZD2010 213/216 弯头支座（90°弯头+竖直圆管支腿+底板加劲肋） |
| 10 | [`ZD_223`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_223.py) | `Support` | [`ZD_223.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_223.csv) (11 sizes) | CD-ZD2010 223 立管焊接支座 |
| 11 | [`ZD_224`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_224.py) | `Support` | [`ZD_224.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_224.csv) (30 sizes) | CD-ZD2010 224 立管焊接吊（支）座 |
| 12 | [`ZD_225`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_225.py) | `Support` | [`ZD_225.csv`](../pyscripts/supports/cd_zd2010/vol2_integral_pipes/ZD_225.csv) (89 sizes) | CD-ZD2010 225 加强立管焊接吊（支）座 |

### Vol.3 Intermediate Connectors (`vol3_intermediate_connectors`, 4)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`ZD_305`](../pyscripts/supports/cd_zd2010/vol3_intermediate_connectors/ZD_305.py) | `Support` | [`ZD_305.csv`](../pyscripts/supports/cd_zd2010/vol3_intermediate_connectors/ZD_305.csv) (56 sizes) | CD-ZD2010 305~308 螺纹拉杆 |
| 2 | [`ZD_313`](../pyscripts/supports/cd_zd2010/vol3_intermediate_connectors/ZD_313.py) | `Support` | [`ZD_313.csv`](../pyscripts/supports/cd_zd2010/vol3_intermediate_connectors/ZD_313.csv) (15 sizes) | CD-ZD2010 313 双孔连接板 |
| 3 | [`ZD_314`](../pyscripts/supports/cd_zd2010/vol3_intermediate_connectors/ZD_314.py) | `Support` | [`ZD_314.csv`](../pyscripts/supports/cd_zd2010/vol3_intermediate_connectors/ZD_314.csv) (24 sizes) | CD-ZD2010 314 三孔连接板（圆角三角形三孔板） |
| 4 | [`ZD_315`](../pyscripts/supports/cd_zd2010/vol3_intermediate_connectors/ZD_315.py) | `Support` | [`ZD_315.csv`](../pyscripts/supports/cd_zd2010/vol3_intermediate_connectors/ZD_315.csv) (15 sizes) | CD-ZD2010 315 恒吊用三孔连接板（顶部U形双耳夹板+销轴） |

### Vol.4 Structural Attachments (`vol4_structural_connectors`, 14)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`ZD_401`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_401.py) | `Support` | [`ZD_401.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_401.csv) (16 sizes) | CD-ZD2010 401 单槽钢吊杆座 |
| 2 | [`ZD_402`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_402.py) | `Support` | [`ZD_402.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_402.csv) (9 sizes) | CD-ZD2010 402 焊缝加强板 |
| 3 | [`ZD_403`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_403.py) | `Support` | [`ZD_403.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_403.csv) (40 sizes) | CD-ZD2010 403/405 H型钢及工字钢补强板 |
| 4 | [`ZD_404`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_404.py) | `Support` | [`ZD_404.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_404.csv) (14 sizes) | CD-ZD2010 404 槽钢补强板 |
| 5 | [`ZD_407`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_407.py) | `Support` | [`ZD_407.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_407.csv) (22 sizes) | CD-ZD2010 407 单孔垫板 |
| 6 | [`ZD_408`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_408.py) | `Support` | [`ZD_408.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_408.csv) (17 sizes) | CD-ZD2010 408 单耳吊板 |
| 7 | [`ZD_409`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_409.py) | `Support` | [`ZD_409.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_409.csv) (17 sizes) | CD-ZD2010 409 双耳吊板 |
| 8 | [`ZD_413`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_413.py) | `Support` | [`ZD_413.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_413.csv) (9 sizes) | CD-ZD2010 413 槽钢加强板（双槽钢顶跨接加强板） |
| 9 | [`ZD_414`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_414.py) | `Support` | [`ZD_414.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_414.csv) (15 sizes) | CD-ZD2010 414 自调平座（方形顶板+圆柱凸台球铰座） |
| 10 | [`ZD_415`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_415.py) | `Support` | [`ZD_415.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_415.csv) (22 sizes) | CD-ZD2010 415 滑动底板 |
| 11 | [`ZD_416`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_416.py) | `Support` | [`ZD_416.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_416.csv) (24 sizes) | CD-ZD2010 416 导向底板（Ⅰ型） |
| 12 | [`ZD_417`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_417.py) | `Support` | [`ZD_417.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_417.csv) (18 sizes) | CD-ZD2010 417 导向底板（Ⅱ型，带外侧三角形加劲肋） |
| 13 | [`ZD_421`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_421.py) | `Support` | [`ZD_421.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_421.csv) (60 sizes) | CD-ZD2010 421 单向滚动轴承吊板 |
| 14 | [`ZD_422`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_422.py) | `Support` | [`ZD_422.csv`](../pyscripts/supports/cd_zd2010/vol4_structural_connectors/ZD_422.csv) (88 sizes) | CD-ZD2010 422 双向滚动轴承吊板 |

### Vol.5 Variable Spring Hangers (`vol5_variable_springs`, 5)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`ZD_511`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_511.py) | `Support` | [`ZD_511.csv`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_511.csv) (41 sizes) | CD-ZD2010 511 吊杆连接变力弹簧组件 |
| 2 | [`ZD_521`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_521.py) | `Support` | [`ZD_521.csv`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_521.csv) (41 sizes) | CD-ZD2010 521 单吊板连接变力弹簧组件 |
| 3 | [`ZD_531`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_531.py) | `Support` | [`ZD_531.csv`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_531.csv) (41 sizes) | CD-ZD2010 531 双吊板连接变力弹簧组件 |
| 4 | [`ZD_541`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_541.py) | `Support` | [`ZD_541.csv`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_541.csv) (41 sizes) | CD-ZD2010 541 吊杆调节支撑式变力弹簧组件 |
| 5 | [`ZD_561`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_561.py) | `Support` | [`ZD_561.csv`](../pyscripts/supports/cd_zd2010/vol5_variable_springs/ZD_561.csv) (41 sizes) | CD-ZD2010 561 支架式变力弹簧组件 |

### Vol.6 Constant Spring Hangers (`vol6_constant_springs`, 11)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`ZD_6A`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6A.py) | `Support` | [`ZD_6A.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6A.csv) (12 sizes) | CD-ZD2010 6A 平卧双拉杆连接恒力弹簧组件 |
| 2 | [`ZD_6B`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6B.py) | `Support` | [`ZD_6B.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6B.csv) (12 sizes) | CD-ZD2010 6B 平卧单吊板连接恒力弹簧组件 |
| 3 | [`ZD_6C`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6C.py) | `Support` | [`ZD_6C.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6C.csv) (12 sizes) | CD-ZD2010 6C 平卧双吊板连接恒力弹簧组件 |
| 4 | [`ZD_6D`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6D.py) | `Support` | [`ZD_6D.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6D.csv) (12 sizes) | CD-ZD2010 6D 平卧顶面连接恒力弹簧组件 |
| 5 | [`ZD_6E`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6E.py) | `Support` | [`ZD_6E.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6E.csv) (12 sizes) | CD-ZD2010 6E 平卧底座连接恒力弹簧组件 |
| 6 | [`ZD_6P`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6P.py) | `Support` | [`ZD_6P.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6P.csv) (10 sizes) | CD-ZD2010 6P 直立双拉杆连接恒力弹簧组件 |
| 7 | [`ZD_6Q`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6Q.py) | `Support` | [`ZD_6Q.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6Q.csv) (10 sizes) | CD-ZD2010 6Q 直立单吊板连接恒力弹簧组件 |
| 8 | [`ZD_6R`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6R.py) | `Support` | [`ZD_6R.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6R.csv) (10 sizes) | CD-ZD2010 6R 直立双吊板连接恒力弹簧组件 |
| 9 | [`ZD_6S`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6S.py) | `Support` | [`ZD_6S.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6S.csv) (11 sizes) | CD-ZD2010 6S 直立底座连接恒力弹簧组件 |
| 10 | [`ZD_6T`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6T.py) | `Support` | [`ZD_6T.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6T.csv) (11 sizes) | CD-ZD2010 6T 直立并联连接恒力弹簧组件 |
| 11 | [`ZD_6V`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6V.py) | `Support` | [`ZD_6V.csv`](../pyscripts/supports/cd_zd2010/vol6_constant_springs/ZD_6V.csv) (11 sizes) | CD-ZD2010 6V 下支式恒力弹簧组件（顶撑式恒吊） |

### Vol.7 Dynamic Load Restraints (`vol7_dynamic_load`, 9)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`ZD_700`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_700.py) | `Support` | [`ZD_700.csv`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_700.csv) (15 sizes) | CD-ZD2010 700~702 液压阻尼器 |
| 2 | [`ZD_711`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_711.py) | `Support` | [`ZD_711.csv`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_711.csv) (10 sizes) | CD-ZD2010 711 液压阻尼器辅助加长件 |
| 3 | [`ZD_720`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_720.py) | `Support` | [`ZD_720.csv`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_720.csv) (12 sizes) | CD-ZD2010 720~721 弹簧减振器 |
| 4 | [`ZD_740`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_740.py) | `Support` | [`ZD_740.csv`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_740.csv) (10 sizes) | CD-ZD2010 740 拉撑杆（刚性防晃撑杆） |
| 5 | [`ZD_750`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_750.py) | `Support` | [`ZD_750.csv`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_750.csv) (7 sizes) | CD-ZD2010 750 销座（动载铰接座） |
| 6 | [`ZD_790`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_790.py) | `Support` | [`ZD_790.csv`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_790.csv) (12 sizes) | CD-ZD2010 790 C形螺杆动载管夹 |
| 7 | [`ZD_791`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_791.py) | `Support` | [`ZD_791.csv`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_791.csv) (12 sizes) | CD-ZD2010 791 C形钢带动载管夹 |
| 8 | [`ZD_792`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_792.py) | `Support` | [`ZD_792.csv`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_792.csv) (10 sizes) | CD-ZD2010 792 横担式动载管夹 |
| 9 | [`ZD_795`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_795.py) | `Support` | [`ZD_795.csv`](../pyscripts/supports/cd_zd2010/vol7_dynamic_load/ZD_795.csv) (10 sizes) | CD-ZD2010 795 轴向动载管夹（防轴向水击冲击） |

### Vol.8 Auxiliary Structural Steel (`vol8_structural_steel`, 13)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`ZD_80000`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_80000.py) | `Support` | [`ZD_80000.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_80000.csv) (393 sizes) | CD-ZD2010 80000 混凝土梁端悬臂梁（单槽钢） |
| 2 | [`ZD_80001`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_80001.py) | `Support` | [`ZD_80001.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_80001.csv) (451 sizes) | CD-ZD2010 80001 混凝土梁端悬臂梁（双槽钢） |
| 3 | [`ZD_80002`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_80002.py) | `Support` | [`ZD_80002.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_80002.csv) (649 sizes) | CD-ZD2010 80002 混凝土梁端悬臂梁（工字钢） |
| 4 | [`ZD_80631`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_80631.py) | `Support` | [`ZD_80631.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_80631.csv) (91 sizes) | CD-ZD2010 80631 包箍梁底悬臂吊（双槽钢） |
| 5 | [`ZD_81003`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_81003.py) | `Support` | [`ZD_81003.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_81003.csv) (113 sizes) | CD-ZD2010 81003 混凝土梁端悬臂支架（无斜撑） |
| 6 | [`ZD_81004`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_81004.py) | `Support` | [`ZD_81004.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_81004.csv) (113 sizes) | CD-ZD2010 81004 混凝土梁端悬臂支架（带斜撑） |
| 7 | [`ZD_81723`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_81723.py) | `Support` | [`ZD_81723.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_81723.csv) (57 sizes) | CD-ZD2010 81723 包箍柱侧悬臂支架（无斜撑） |
| 8 | [`ZD_82340`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_82340.py) | `Support` | [`ZD_82340.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_82340.csv) (417 sizes) | CD-ZD2010 82340 双混凝土梁端—端简支梁（单槽钢） |
| 9 | [`ZD_82341`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_82341.py) | `Support` | [`ZD_82341.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_82341.csv) (781 sizes) | CD-ZD2010 82341 双混凝土梁端—端简支梁（双槽钢） |
| 10 | [`ZD_82342`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_82342.py) | `Support` | [`ZD_82342.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_82342.csv) (937 sizes) | CD-ZD2010 82342 双混凝土梁端—端简支梁（工字钢） |
| 11 | [`ZD_83041`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_83041.py) | `Support` | [`ZD_83041.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_83041.csv) (211 sizes) | CD-ZD2010 83041 混凝土梁端—端正三角架（双槽钢） |
| 12 | [`ZD_84041`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_84041.py) | `Support` | [`ZD_84041.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_84041.csv) (211 sizes) | CD-ZD2010 84041 混凝土梁端—端倒三角架（双槽钢） |
| 13 | [`ZD_84042`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_84042.py) | `Support` | [`ZD_84042.csv`](../pyscripts/supports/cd_zd2010/vol8_structural_steel/ZD_84042.csv) (337 sizes) | CD-ZD2010 84042 混凝土梁端—端倒三角架（工字钢） |

## 3. Chemical Industry Pipe Supports - HG/T 21629 (159 scripts)

Directory: `pyscripts/supports/hgt_21629/`

![Chemical Industry Pipe Supports HG/T 21629 Part 1](./images/scripts/06_supports_hgt_21629_part1.png)

![Chemical Industry Pipe Supports HG/T 21629 Part 2](./images/scripts/07_supports_hgt_21629_part2.png)

### `a_parts` (17)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_A11`](../pyscripts/supports/hgt_21629/a_parts/HG_A11.py) | `Support` | [`HG_A11.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A11.csv) (16 sizes) | HG/T 21629-2071 A11 单孔吊板 图C.1-11 |
| 2 | [`HG_A12`](../pyscripts/supports/hgt_21629/a_parts/HG_A12.py) | `Support` | [`HG_A12.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A12.csv) (14 sizes) | HG/T 21629-2071 A12 直管用吊板 图C.1-12 |
| 3 | [`HG_A13`](../pyscripts/supports/hgt_21629/a_parts/HG_A13.py) | `Support` | [`HG_A13.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A13.csv) (14 sizes) | HG/T 21629-2071 A13 90°弯头用吊板 图C.1-13 |
| 4 | [`HG_A14`](../pyscripts/supports/hgt_21629/a_parts/HG_A14.py) | `Support` | [`HG_A14.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A14.csv) (16 sizes) | HG/T 21629-2071 A14 U形吊耳 图C.1-14 |
| 5 | [`HG_A17`](../pyscripts/supports/hgt_21629/a_parts/HG_A17.py) | `Support` | [`HG_A17.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A17.csv) (13 sizes) | HG/T 21629-2071 A17 单孔吊板 图C.1-17 |
| 6 | [`HG_A18`](../pyscripts/supports/hgt_21629/a_parts/HG_A18.py) | `Support` | [`HG_A18.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A18.csv) (13 sizes) | HG/T 21629-2071 A18 横担 图C.1-18 |
| 7 | [`HG_A2`](../pyscripts/supports/hgt_21629/a_parts/HG_A2.py) | `Support` | [`HG_A2.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A2.csv) (70 sizes) | HG/T 21629-2071 A2 标准型2螺栓管夹 图C.1-2 |
| 8 | [`HG_A20`](../pyscripts/supports/hgt_21629/a_parts/HG_A20.py) | `Support` | [`HG_A20.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A20.csv) (16 sizes) | HG/T 21629-2071 A20 不保温立管用3螺栓管夹 图C.1-20 |
| 9 | [`HG_A21`](../pyscripts/supports/hgt_21629/a_parts/HG_A21.py) | `Support` | [`HG_A21.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A21.csv) (46 sizes) | HG/T 21629-2071 A21 防振型4螺栓管夹 图C.1-21 |
| 10 | [`HG_A25`](../pyscripts/supports/hgt_21629/a_parts/HG_A25.py) | `Support` | [`HG_A25.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A25.csv) (40 sizes) | HG/T 21629-2071 A25 保冷管用重载型管夹 图C.1-25 |
| 11 | [`HG_A26`](../pyscripts/supports/hgt_21629/a_parts/HG_A26.py) | `Support` | [`HG_A26.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A26.csv) (26 sizes) | HG/T 21629-2071 A26 不锈钢隔离层 图C.1-26 |
| 12 | [`HG_A30`](../pyscripts/supports/hgt_21629/a_parts/HG_A30.py) | `Support` | [`HG_A30.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A30.csv) (7 sizes) | HG/T 21629-2071 A30 单孔U形吊耳 图C.1-30 |
| 13 | [`HG_A31`](../pyscripts/supports/hgt_21629/a_parts/HG_A31.py) | `Support` | [`HG_A31.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A31.csv) (18 sizes) | HG/T 21629-2071 A31 单孔长吊板 图C.1-31 |
| 14 | [`HG_A4`](../pyscripts/supports/hgt_21629/a_parts/HG_A4.py) | `Support` | [`HG_A4.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A4.csv) (6 sizes) | HG/T 21629-2071 A4 法兰用U形管夹（1/2~2） 图C.1-4 |
| 15 | [`HG_A5`](../pyscripts/supports/hgt_21629/a_parts/HG_A5.py) | `Support` | [`HG_A5.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A5.csv) (20 sizes) | HG/T 21629-2071 A5 减振用U形管夹 图C.1-5 |
| 16 | [`HG_A6`](../pyscripts/supports/hgt_21629/a_parts/HG_A6.py) | `Support` | [`HG_A6.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A6.csv) (24 sizes) | HG/T 21629-2071 A6 可调节的U形管夹 图C.1-6 |
| 17 | [`HG_A7`](../pyscripts/supports/hgt_21629/a_parts/HG_A7.py) | `Support` | [`HG_A7.csv`](../pyscripts/supports/hgt_21629/a_parts/HG_A7.csv) (120 sizes) | HG/T 21629-2071 A7 标准型3螺栓管夹 图C.1-7 |

### `b_rigid_hangers` (3)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_B1`](../pyscripts/supports/hgt_21629/b_rigid_hangers/HG_B1.py) | `Support` | [`HG_B1.csv`](../pyscripts/supports/hgt_21629/b_rigid_hangers/HG_B1.csv) (27 sizes) | HG/T 21629-2071 B1~B4 管夹式刚性吊架（1/2~36） 图C.2-1 |
| 2 | [`HG_B5`](../pyscripts/supports/hgt_21629/b_rigid_hangers/HG_B5.py) | `Support` | [`HG_B5.csv`](../pyscripts/supports/hgt_21629/b_rigid_hangers/HG_B5.csv) (19 sizes) | HG/T 21629-2071 B5~B8 吊杆式刚性吊架 图C.2-2 |
| 3 | [`HG_B9`](../pyscripts/supports/hgt_21629/b_rigid_hangers/HG_B9.py) | `Support` | [`HG_B9.csv`](../pyscripts/supports/hgt_21629/b_rigid_hangers/HG_B9.csv) (13 sizes) | HG/T 21629-2071 B9~B12 秋千式刚性吊架 图C.2-3 |

### `c_springs` (11)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_C1`](../pyscripts/supports/hgt_21629/c_springs/HG_C1.py) | `Support` | [`HG_C1.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C1.csv) (15 sizes) | HG/T 21629-2071 C1 上螺纹连接式可变弹簧吊架 图C.3-1 |
| 2 | [`HG_C12`](../pyscripts/supports/hgt_21629/c_springs/HG_C12.py) | `Support` | [`HG_C12.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C12.csv) (15 sizes) | HG/T 21629-2071 C12~C13 主辅弹簧式恒力吊架 图C.3-6 |
| 3 | [`HG_C14`](../pyscripts/supports/hgt_21629/c_springs/HG_C14.py) | `Support` | [`HG_C14.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C14.csv) (15 sizes) | HG/T 21629-2071 C14~C15 主辅弹簧式多簧并联恒力吊架 图C.3-7 |
| 4 | [`HG_C16`](../pyscripts/supports/hgt_21629/c_springs/HG_C16.py) | `Support` | [`HG_C16.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C16.csv) (15 sizes) | HG/T 21629-2071 C16 主辅弹簧式恒力支架 图C.3-8 |
| 5 | [`HG_C17`](../pyscripts/supports/hgt_21629/c_springs/HG_C17.py) | `Support` | [`HG_C17.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C17.csv) (15 sizes) | HG/T 21629-2071 C17 主辅弹簧式双簧并联恒力吊架 图C.3-9 |
| 6 | [`HG_C18`](../pyscripts/supports/hgt_21629/c_springs/HG_C18.py) | `Support` | [`HG_C18.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C18.csv) (15 sizes) | HG/T 21629-2071 C18 双簧对称式恒力吊架 图C.3-10 |
| 7 | [`HG_C19`](../pyscripts/supports/hgt_21629/c_springs/HG_C19.py) | `Support` | [`HG_C19.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C19.csv) (15 sizes) | HG/T 21629-2071 C19 双簧对称式恒力支架 图C.3-11 |
| 8 | [`HG_C2`](../pyscripts/supports/hgt_21629/c_springs/HG_C2.py) | `Support` | [`HG_C2.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C2.csv) (15 sizes) | HG/T 21629-2071 C2~C5 单吊耳/双吊耳/上调节/下调节式可变弹簧吊架 图C.3-2 |
| 9 | [`HG_C6`](../pyscripts/supports/hgt_21629/c_springs/HG_C6.py) | `Support` | [`HG_C6.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C6.csv) (15 sizes) | HG/T 21629-2071 C6 可变弹簧支架 图C.3-3 |
| 10 | [`HG_C7`](../pyscripts/supports/hgt_21629/c_springs/HG_C7.py) | `Support` | [`HG_C7.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C7.csv) (15 sizes) | HG/T 21629-2071 C7 秋千式可变弹簧吊架 图C.3-4 |
| 11 | [`HG_C8`](../pyscripts/supports/hgt_21629/c_springs/HG_C8.py) | `Support` | [`HG_C8.csv`](../pyscripts/supports/hgt_21629/c_springs/HG_C8.csv) (15 sizes) | HG/T 21629-2071 C8~C11 力矩平衡式恒力吊架 图C.3-5 |

### `d_steel_embed` (14)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_D1`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D1.py) | `Support` | [`HG_D1.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D1.csv) (15 sizes) | HG/T 21629-2071 D1 筋板和垫板 图C.4-1 |
| 2 | [`HG_D10`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D10.py) | `Support` | [`HG_D10.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D10.csv) (15 sizes) | HG/T 21629-2071 D10 辅助梁 图C.4-10 |
| 3 | [`HG_D11`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D11.py) | `Support` | [`HG_D11.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D11.csv) (15 sizes) | HG/T 21629-2071 D11 辅助柱 图C.4-11 |
| 4 | [`HG_D12`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D12.py) | `Support` | [`HG_D12.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D12.csv) (15 sizes) | HG/T 21629-2071 D12 T形/倒T形架 图C.4-12 |
| 5 | [`HG_D15`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D15.py) | `Support` | [`HG_D15.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D15.csv) (15 sizes) | HG/T 21629-2071 D15 水平T形架 图C.4-15 |
| 6 | [`HG_D16`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D16.py) | `Support` | [`HG_D16.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D16.csv) (15 sizes) | HG/T 21629-2071 D16 水平门形/井形架 图C.4-16 |
| 7 | [`HG_D17`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D17.py) | `Support` | [`HG_D17.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D17.csv) (15 sizes) | HG/T 21629-2071 D17 并排双三角架 图C.4-17 |
| 8 | [`HG_D18`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D18.py) | `Support` | [`HG_D18.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D18.csv) (15 sizes) | HG/T 21629-2071 D18 双角钢/槽钢悬臂架 图C.4-18 |
| 9 | [`HG_D19`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D19.py) | `Support` | [`HG_D19.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D19.csv) (15 sizes) | HG/T 21629-2071 D19 双槽钢三角架 图C.4-19 |
| 10 | [`HG_D2`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D2.py) | `Support` | [`HG_D2.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D2.csv) (45 sizes) | HG/T 21629-2071 D2 端焊悬臂架 图C.4-2 |
| 11 | [`HG_D5`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D5.py) | `Support` | [`HG_D5.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D5.csv) (30 sizes) | HG/T 21629-2071 D5 端焊三角架 图C.4-5 |
| 12 | [`HG_D7`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D7.py) | `Support` | [`HG_D7.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D7.csv) (15 sizes) | HG/T 21629-2071 D7 L形/倒L形架 图C.4-7 |
| 13 | [`HG_D8`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D8.py) | `Support` | [`HG_D8.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D8.csv) (45 sizes) | HG/T 21629-2071 D8 门形/倒门形架（角钢和槽钢） 图C.4-8 |
| 14 | [`HG_D9`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D9.py) | `Support` | [`HG_D9.csv`](../pyscripts/supports/hgt_21629/d_steel_embed/HG_D9.csv) (30 sizes) | HG/T 21629-2071 D9 半门形/倒半门形架（角钢和槽钢） 图C.4-9 |

### `e_guides` (11)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_E1`](../pyscripts/supports/hgt_21629/e_guides/HG_E1.py) | `Support` | [`HG_E1.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E1.csv) (26 sizes) | HG/T 21629-2071 E1 不保温管的导向架（1/2~36) 图C.5-1 |
| 2 | [`HG_E10`](../pyscripts/supports/hgt_21629/e_guides/HG_E10.py) | `Support` | [`HG_E10.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E10.csv) (12 sizes) | HG/T 21629-2071 E10 保温/保冷立管的承重/导向架（1/2~6) 图C.5-10 |
| 3 | [`HG_E11`](../pyscripts/supports/hgt_21629/e_guides/HG_E11.py) | `Support` | [`HG_E11.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E11.csv) (15 sizes) | HG/T 21629-2071 E11 立管的两方向导向架 图C.5-11 |
| 4 | [`HG_E12`](../pyscripts/supports/hgt_21629/e_guides/HG_E12.py) | `Support` | [`HG_E12.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E12.csv) (15 sizes) | HG/T 21629-2071 E12 立管的四方向导向架 图C.5-12 |
| 5 | [`HG_E2`](../pyscripts/supports/hgt_21629/e_guides/HG_E2.py) | `Support` | [`HG_E2.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E2.csv) (15 sizes) | HG/T 21629-2071 E2 管托的导向架 图C.5-2 |
| 6 | [`HG_E3`](../pyscripts/supports/hgt_21629/e_guides/HG_E3.py) | `Support` | [`HG_E3.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E3.csv) (18 sizes) | HG/T 21629-2071 E3 管托的压扣型导向架 图C.5-3 |
| 7 | [`HG_E4`](../pyscripts/supports/hgt_21629/e_guides/HG_E4.py) | `Support` | [`HG_E4.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E4.csv) (15 sizes) | HG/T 21629-2071 E4 结构型导向/限位架 图C.5-4 |
| 8 | [`HG_E5`](../pyscripts/supports/hgt_21629/e_guides/HG_E5.py) | `Support` | [`HG_E5.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E5.csv) (15 sizes) | HG/T 21629-2071 E5 弹簧支架或可调支架的导向/限位架 图C.5-5 |
| 9 | [`HG_E6`](../pyscripts/supports/hgt_21629/e_guides/HG_E6.py) | `Support` | [`HG_E6.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E6.csv) (30 sizes) | HG/T 21629-2071 E6 竖管耳轴的导向/限位架 图C.5-6 |
| 10 | [`HG_E8`](../pyscripts/supports/hgt_21629/e_guides/HG_E8.py) | `Support` | [`HG_E8.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E8.csv) (15 sizes) | HG/T 21629-2071 E8 水平双耳轴的导向架 图C.5-8 |
| 11 | [`HG_E9`](../pyscripts/supports/hgt_21629/e_guides/HG_E9.py) | `Support` | [`HG_E9.csv`](../pyscripts/supports/hgt_21629/e_guides/HG_E9.csv) (10 sizes) | HG/T 21629-2071 E9 不保温管的管夹型导向架（6~24) 图C.5-9 |

### `f_trunnions` (12)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_F1`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F1.py) | `Support` | [`HG_F1.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F1.csv) (15 sizes) | HG/T 21629-2071 F1 耳轴的补强板 图C.6-1 |
| 2 | [`HG_F10`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F10.py) | `Support` | [`HG_F10.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F10.csv) (6 sizes) | HG/T 21629-2071 F10 小管径立管的耳板（1/2～2) 图C.6-8 |
| 3 | [`HG_F11`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F11.py) | `Support` | [`HG_F11.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F11.csv) (37 sizes) | HG/T 21629-2071 F11~F12 立管的L形耳轴 图C.6-9 |
| 4 | [`HG_F15`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F15.py) | `Support` | [`HG_F15.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F15.csv) (15 sizes) | HG/T 21629-2071 F15~F16 16及以上立管用导向耳轴 图C.6-11 |
| 5 | [`HG_F17`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F17.py) | `Support` | [`HG_F17.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F17.csv) (15 sizes) | HG/T 21629-2071 F17 立管用耳座 图C.6-12 |
| 6 | [`HG_F18`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F18.py) | `Support` | [`HG_F18.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F18.csv) (24 sizes) | HG/T 21629-2071 F18 虾米弯支座 图C.6-13 |
| 7 | [`HG_F19`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F19.py) | `Support` | [`HG_F19.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F19.csv) (17 sizes) | HG/T 21629-2071 F19 斜管的竖直耳轴 图C.6-14 |
| 8 | [`HG_F2`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F2.py) | `Support` | [`HG_F2.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F2.csv) (17 sizes) | HG/T 21629-2071 F2 弯头的竖直耳轴 图C.6-2 |
| 9 | [`HG_F20`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F20.py) | `Support` | [`HG_F20.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F20.csv) (6 sizes) | HG/T 21629-2071 F20 小管径三通和弯头用支架(1/2~2) 图C.6-15 |
| 10 | [`HG_F3`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F3.py) | `Support` | [`HG_F3.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F3.csv) (17 sizes) | HG/T 21629-2071 F3 水平管的竖直耳轴 图C.6-3 |
| 11 | [`HG_F4`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F4.py) | `Support` | [`HG_F4.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F4.csv) (38 sizes) | HG/T 21629-2071 F4 竖直弯头的水平耳轴 图C.6-4 |
| 12 | [`HG_F6`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F6.py) | `Support` | [`HG_F6.csv`](../pyscripts/supports/hgt_21629/f_trunnions/HG_F6.csv) (36 sizes) | HG/T 21629-2071 F6~F7 立管的耳轴 图C.6-6 |

### `g_steel_grade` (11)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_G1`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G1.py) | `Support` | [`HG_G1.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G1.csv) (15 sizes) | HG/T 21629-2071 G1 地面锚板 图C.7-1 |
| 2 | [`HG_G10`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G10.py) | `Support` | [`HG_G10.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G10.csv) (15 sizes) | HG/T 21629-2071 G10 软管站用支架 图C.7-10 |
| 3 | [`HG_G11`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G11.py) | `Support` | [`HG_G11.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G11.csv) (15 sizes) | HG/T 21629-2071 G11 混凝土上生根的悬臂架 图C.7-11 |
| 4 | [`HG_G12`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G12.py) | `Support` | [`HG_G12.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G12.csv) (15 sizes) | HG/T 21629-2071 G12 混凝土上生根的三角架 图C.7-12 |
| 5 | [`HG_G13`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G13.py) | `Support` | [`HG_G13.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G13.csv) (75 sizes) | HG/T 21629-2071 G13 混凝土上生根的L形/倒L形架 图C.7-13 |
| 6 | [`HG_G2`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G2.py) | `Support` | [`HG_G2.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G2.csv) (30 sizes) | HG/T 21629-2071 G2 混凝土锚板（膨胀螺栓） 图C.7-2 |
| 7 | [`HG_G4`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G4.py) | `Support` | [`HG_G4.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G4.csv) (15 sizes) | HG/T 21629-2071 G4 地面上生根的T形架 图C.7-4 |
| 8 | [`HG_G5`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G5.py) | `Support` | [`HG_G5.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G5.csv) (30 sizes) | HG/T 21629-2071 G5 地面上生根的门形架 图C.7-5 |
| 9 | [`HG_G7`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G7.py) | `Support` | [`HG_G7.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G7.csv) (12 sizes) | HG/T 21629-2071 G7 连接板型管道支腿（1/2~6) 图C.7-7 |
| 10 | [`HG_G8`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G8.py) | `Support` | [`HG_G8.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G8.csv) (12 sizes) | HG/T 21629-2071 G8 U形螺栓/管卡型管道支腿(1/2~6) 图C.7-8 |
| 11 | [`HG_G9`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G9.py) | `Support` | [`HG_G9.csv`](../pyscripts/supports/hgt_21629/g_steel_grade/HG_G9.csv) (15 sizes) | HG/T 21629-2071 G9 罐的支腿（-20℃~300℃） 图C.7-9 |

### `h_adjustable` (3)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_H1`](../pyscripts/supports/hgt_21629/h_adjustable/HG_H1.py) | `Support` | [`HG_H1.csv`](../pyscripts/supports/hgt_21629/h_adjustable/HG_H1.csv) (16 sizes) | HG/T 21629-2071 H1 可调支架（2~24) 图C.8-1 |
| 2 | [`HG_H2`](../pyscripts/supports/hgt_21629/h_adjustable/HG_H2.py) | `Support` | [`HG_H2.csv`](../pyscripts/supports/hgt_21629/h_adjustable/HG_H2.csv) (15 sizes) | HG/T 21629-2071 H2 短可调支架（2～24) 图C.8-2 |
| 3 | [`HG_H3`](../pyscripts/supports/hgt_21629/h_adjustable/HG_H3.py) | `Support` | [`HG_H3.csv`](../pyscripts/supports/hgt_21629/h_adjustable/HG_H3.csv) (13 sizes) | HG/T 21629-2071 H3 大管用可调支架 图C.8-3 |

### `j_shoes` (6)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_J1`](../pyscripts/supports/hgt_21629/j_shoes/HG_J1.py) | `Support` | [`HG_J1.csv`](../pyscripts/supports/hgt_21629/j_shoes/HG_J1.csv) (30 sizes) | HG/T 21629-2071 J1 焊接式管托（1/2~24) 图C.9-1 |
| 2 | [`HG_J15`](../pyscripts/supports/hgt_21629/j_shoes/HG_J15.py) | `Support` | [`HG_J15.csv`](../pyscripts/supports/hgt_21629/j_shoes/HG_J15.csv) (13 sizes) | HG/T 21629-2071 J15~J16 8及以上立管用焊接式管托 图C.9-9 |
| 3 | [`HG_J2`](../pyscripts/supports/hgt_21629/j_shoes/HG_J2.py) | `Support` | [`HG_J2.csv`](../pyscripts/supports/hgt_21629/j_shoes/HG_J2.csv) (22 sizes) | HG/T 21629-2071 J2 管夹式管托（1/2~24) 图C.9-2 |
| 4 | [`HG_J3`](../pyscripts/supports/hgt_21629/j_shoes/HG_J3.py) | `Support` | [`HG_J3.csv`](../pyscripts/supports/hgt_21629/j_shoes/HG_J3.csv) (12 sizes) | HG/T 21629-2071 J3 大管焊接式管托（26~160） 图C.9-3 |
| 5 | [`HG_J4`](../pyscripts/supports/hgt_21629/j_shoes/HG_J4.py) | `Support` | [`HG_J4.csv`](../pyscripts/supports/hgt_21629/j_shoes/HG_J4.csv) (12 sizes) | HG/T 21629-2071 J4 大管管夹式管托（26~72) 图C.9-4 |
| 6 | [`HG_J5`](../pyscripts/supports/hgt_21629/j_shoes/HG_J5.py) | `Support` | [`HG_J5.csv`](../pyscripts/supports/hgt_21629/j_shoes/HG_J5.csv) (28 sizes) | HG/T 21629-2071 J5~J8 多向管夹式管托（1/2~24） 图C.9-5 |

### `k_limits` (4)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_K1`](../pyscripts/supports/hgt_21629/k_limits/HG_K1.py) | `Support` | [`HG_K1.csv`](../pyscripts/supports/hgt_21629/k_limits/HG_K1.csv) (26 sizes) | HG/T 21629-2071 K1 不保温管的限位架（1/2~36） 图C.10-1 |
| 2 | [`HG_K2`](../pyscripts/supports/hgt_21629/k_limits/HG_K2.py) | `Support` | [`HG_K2.csv`](../pyscripts/supports/hgt_21629/k_limits/HG_K2.csv) (15 sizes) | HG/T 21629-2071 K2 绝热管的限位架（1/2~24) 图C.10-2 |
| 3 | [`HG_K3`](../pyscripts/supports/hgt_21629/k_limits/HG_K3.py) | `Support` | [`HG_K3.csv`](../pyscripts/supports/hgt_21629/k_limits/HG_K3.csv) (13 sizes) | HG/T 21629-2071 K3 大管的限位架 图C.10-3 |
| 4 | [`HG_K4`](../pyscripts/supports/hgt_21629/k_limits/HG_K4.py) | `Support` | [`HG_K4.csv`](../pyscripts/supports/hgt_21629/k_limits/HG_K4.csv) (15 sizes) | HG/T 21629-2071 K4 焊接型固定架 图C.10-4 |

### `l_cold` (12)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_L1`](../pyscripts/supports/hgt_21629/l_cold/HG_L1.py) | `Support` | [`HG_L1.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L1.csv) (94 sizes) | HG/T 21629-2071 L1 标准长度的保冷管托(1/2~72) 图C.11-1 |
| 2 | [`HG_L10`](../pyscripts/supports/hgt_21629/l_cold/HG_L10.py) | `Support` | [`HG_L10.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L10.csv) (26 sizes) | HG/T 21629-2071 L10 地面上生根的保冷管架（1/2~36） 图C.11-10 |
| 3 | [`HG_L11`](../pyscripts/supports/hgt_21629/l_cold/HG_L11.py) | `Support` | [`HG_L11.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L11.csv) (24 sizes) | HG/T 21629-2071 L11 温度低于-40℃的不保冷管管夹式管托(3~40) 图C.11-11 |
| 4 | [`HG_L13`](../pyscripts/supports/hgt_21629/l_cold/HG_L13.py) | `Support` | [`HG_L13.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L13.csv) (17 sizes) | HG/T 21629-2071 L13 耳轴管的保冷管托 图C.11-13 |
| 5 | [`HG_L14`](../pyscripts/supports/hgt_21629/l_cold/HG_L14.py) | `Support` | [`HG_L14.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L14.csv) (19 sizes) | HG/T 21629-2071 L14 耳轴管的保冷块（1/2~72） 图C.11-14 |
| 6 | [`HG_L15`](../pyscripts/supports/hgt_21629/l_cold/HG_L15.py) | `Support` | [`HG_L15.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L15.csv) (42 sizes) | HG/T 21629-2071 L15 标准型保冷管的吊架组件（1/2~36） 图C.11-15 |
| 7 | [`HG_L17`](../pyscripts/supports/hgt_21629/l_cold/HG_L17.py) | `Support` | [`HG_L17.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L17.csv) (60 sizes) | HG/T 21629-2071 L17~L20 多向保冷管托（1/2~72） 图C.11-17 |
| 8 | [`HG_L24`](../pyscripts/supports/hgt_21629/l_cold/HG_L24.py) | `Support` | [`HG_L24.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L24.csv) (45 sizes) | HG/T 21629-2071 L24 设备预焊件的保冷块 图C.11-20 |
| 9 | [`HG_L4`](../pyscripts/supports/hgt_21629/l_cold/HG_L4.py) | `Support` | [`HG_L4.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L4.csv) (36 sizes) | HG/T 21629-2071 L4 保冷立管的导向管托（1/2～6) 图C.11-4 |
| 10 | [`HG_L5`](../pyscripts/supports/hgt_21629/l_cold/HG_L5.py) | `Support` | [`HG_L5.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L5.csv) (25 sizes) | HG/T 21629-2071 L5 保冷管道的管托型限位架（1/2～72） 图C.11-5 |
| 11 | [`HG_L6`](../pyscripts/supports/hgt_21629/l_cold/HG_L6.py) | `Support` | [`HG_L6.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L6.csv) (18 sizes) | HG/T 21629-2071 L6 保冷管道的耳轴型限位架（3～72，大荷载，非首选） 图C.11-6 |
| 12 | [`HG_L9`](../pyscripts/supports/hgt_21629/l_cold/HG_L9.py) | `Support` | [`HG_L9.csv`](../pyscripts/supports/hgt_21629/l_cold/HG_L9.csv) (6 sizes) | HG/T 21629-2071 L9 地面上生根的保冷管固定架（1/2~2) 图C.11-9 |

### `m_nonmetal` (8)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_MA4`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MA4.py) | `Support` | [`HG_MA4.csv`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MA4.csv) (25 sizes) | HG/T 21629-2071 MA4 管夹用橡胶套（非金属管） 图C.12-4 |
| 2 | [`HG_MA5`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MA5.py) | `Support` | [`HG_MA5.csv`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MA5.csv) (12 sizes) | HG/T 21629-2071 MA5 法兰用U形管夹（1/2~2，-20°℃~120℃，非金属管） 图C.12-5 |
| 3 | [`HG_MB1`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MB1.py) | `Support` | [`HG_MB1.csv`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MB1.csv) (27 sizes) | HG/T 21629-2071 MB1~MB4 管夹式刚性吊架（1/2~36，-20℃～120℃，非金属管） 图C.12-6 |
| 4 | [`HG_MD1`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MD1.py) | `Support` | [`HG_MD1.csv`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MD1.csv) (15 sizes) | HG/T 21629-2071 MD1 连续梁（非金属管） 图C.12-7 |
| 5 | [`HG_ME1`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_ME1.py) | `Support` | [`HG_ME1.csv`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_ME1.csv) (15 sizes) | HG/T 21629-2071 ME1 立管用导向承重架（1/2~24，非金属管） 图C.12-8 |
| 6 | [`HG_MF1`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MF1.py) | `Support` | [`HG_MF1.csv`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MF1.csv) (90 sizes) | HG/T 21629-2071 MF1 弯头的竖直耳轴（非金属管） 图C.12-9 |
| 7 | [`HG_MJ1`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MJ1.py) | `Support` | [`HG_MJ1.csv`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MJ1.csv) (92 sizes) | HG/T 21629-2071 MJ1 管夹式管托(1/2~24，-20℃~120℃，非金属管） 图C.12-14 |
| 8 | [`HG_MY1`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MY1.py) | `Support` | [`HG_MY1.csv`](../pyscripts/supports/hgt_21629/m_nonmetal/HG_MY1.csv) (71 sizes) | HG/T 21629-2071 MY1 弧形垫板（1/2~36，非金属管） 图C.12-26 |

### `n_equipment_steel` (5)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_N1`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N1.py) | `Support` | [`HG_N1.csv`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N1.csv) (30 sizes) | HG/T 21629-2071 N1 设备上生根的单悬臂架 图C.13-1 |
| 2 | [`HG_N3`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N3.py) | `Support` | [`HG_N3.csv`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N3.csv) (30 sizes) | HG/T 21629-2071 N3 设备上生根的单三角架 图C.13-3 |
| 3 | [`HG_N5`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N5.py) | `Support` | [`HG_N5.csv`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N5.csv) (15 sizes) | HG/T 21629-2071 N5 设备上生根的T形架 图C.13-5 |
| 4 | [`HG_N6`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N6.py) | `Support` | [`HG_N6.csv`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N6.csv) (30 sizes) | HG/T 21629-2071 N6 设备上生根的等高门形架 图C.13-6 |
| 5 | [`HG_N8`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N8.py) | `Support` | [`HG_N8.csv`](../pyscripts/supports/hgt_21629/n_equipment_steel/HG_N8.csv) (15 sizes) | HG/T 21629-2071 N8 设备预焊件用连接板和螺栓 图C.13-8 |

### `p_ptfe` (2)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_P1`](../pyscripts/supports/hgt_21629/p_ptfe/HG_P1.py) | `Support` | [`HG_P1.csv`](../pyscripts/supports/hgt_21629/p_ptfe/HG_P1.csv) (9 sizes) | HG/T 21629-2071 P1 尺寸固定的PTFE滑板 图C.14-1 |
| 2 | [`HG_P2`](../pyscripts/supports/hgt_21629/p_ptfe/HG_P2.py) | `Support` | [`HG_P2.csv`](../pyscripts/supports/hgt_21629/p_ptfe/HG_P2.csv) (9 sizes) | HG/T 21629-2071 P2 尺寸可变的PTFE滑板 图C.14-2 |

### `q_branch` (5)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_Q1`](../pyscripts/supports/hgt_21629/q_branch/HG_Q1.py) | `Support` | [`HG_Q1.csv`](../pyscripts/supports/hgt_21629/q_branch/HG_Q1.csv) (30 sizes) | HG/T 21629-2071 Q1 大管用角钢支撑小管(1/2~4 不保温管） 图C.15-1 |
| 2 | [`HG_Q12`](../pyscripts/supports/hgt_21629/q_branch/HG_Q12.py) | `Support` | [`HG_Q12.csv`](../pyscripts/supports/hgt_21629/q_branch/HG_Q12.csv) (18 sizes) | HG/T 21629-2071 Q12 小支管加强架（排净、放空和仪表，1/2~2) 图C.15-12 |
| 3 | [`HG_Q15`](../pyscripts/supports/hgt_21629/q_branch/HG_Q15.py) | `Support` | [`HG_Q15.csv`](../pyscripts/supports/hgt_21629/q_branch/HG_Q15.csv) (12 sizes) | HG/T 21629-2071 Q15 小支管加强架（钢管撑，1/2~2) 图C.15-15 |
| 4 | [`HG_Q5`](../pyscripts/supports/hgt_21629/q_branch/HG_Q5.py) | `Support` | [`HG_Q5.csv`](../pyscripts/supports/hgt_21629/q_branch/HG_Q5.csv) (51 sizes) | HG/T 21629-2071 Q5 在大管的管托或耳轴上支撑小管（1/2~6) 图C.15-5 |
| 5 | [`HG_Q9`](../pyscripts/supports/hgt_21629/q_branch/HG_Q9.py) | `Support` | [`HG_Q9.csv`](../pyscripts/supports/hgt_21629/q_branch/HG_Q9.csv) (18 sizes) | HG/T 21629-2071 Q9 小支管加强架（安全阀，1/2~2) 图C.15-9 |

### `r_struts` (5)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_R1`](../pyscripts/supports/hgt_21629/r_struts/HG_R1.py) | `Support` | [`HG_R1.csv`](../pyscripts/supports/hgt_21629/r_struts/HG_R1.csv) (15 sizes) | HG/T 21629-2071 R1 管夹型刚性拉撑杆 图C.16-1 |
| 2 | [`HG_R2`](../pyscripts/supports/hgt_21629/r_struts/HG_R2.py) | `Support` | [`HG_R2.csv`](../pyscripts/supports/hgt_21629/r_struts/HG_R2.csv) (60 sizes) | HG/T 21629-2071 R2 管夹型刚性拉撑杆（直管耳轴） 图C.16-2 |
| 3 | [`HG_R4`](../pyscripts/supports/hgt_21629/r_struts/HG_R4.py) | `Support` | [`HG_R4.csv`](../pyscripts/supports/hgt_21629/r_struts/HG_R4.csv) (30 sizes) | HG/T 21629-2071 R4 管夹型刚性拉撑杆（双耳轴） 图C.16-4 |
| 4 | [`HG_R8`](../pyscripts/supports/hgt_21629/r_struts/HG_R8.py) | `Support` | [`HG_R8.csv`](../pyscripts/supports/hgt_21629/r_struts/HG_R8.csv) (30 sizes) | HG/T 21629-2071 R8 夹角可变的等长双刚性拉撑杆组合架 图C.16-8 |
| 5 | [`HG_R9`](../pyscripts/supports/hgt_21629/r_struts/HG_R9.py) | `Support` | [`HG_R9.csv`](../pyscripts/supports/hgt_21629/r_struts/HG_R9.csv) (30 sizes) | HG/T 21629-2071 R9 夹角为90°的等长或不等长双刚性拉撑杆组合架 图C.16-9 |

### `s_snubbers` (5)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_S1`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S1.py) | `Support` | [`HG_S1.csv`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S1.csv) (15 sizes) | HG/T 21629-2071 S1 管夹型液压阻尼器 图C.17-1 |
| 2 | [`HG_S2`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S2.py) | `Support` | [`HG_S2.csv`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S2.csv) (60 sizes) | HG/T 21629-2071 S2 管夹型液压阻尼器（直管耳轴） 图C.17-2 |
| 3 | [`HG_S4`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S4.py) | `Support` | [`HG_S4.csv`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S4.csv) (30 sizes) | HG/T 21629-2071 S4 管夹型液压阻尼器（双耳轴） 图C.17-4 |
| 4 | [`HG_S8`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S8.py) | `Support` | [`HG_S8.csv`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S8.csv) (30 sizes) | HG/T 21629-2071 S8 夹角可变的等长双液压阻尼器组合架 图C.17-8 |
| 5 | [`HG_S9`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S9.py) | `Support` | [`HG_S9.csv`](../pyscripts/supports/hgt_21629/s_snubbers/HG_S9.csv) (30 sizes) | HG/T 21629-2071 S9 夹角为90°的等长或不等长双液压阻尼器组合架 图C.17-9 |

### `t_hot` (7)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_T1`](../pyscripts/supports/hgt_21629/t_hot/HG_T1.py) | `Support` | [`HG_T1.csv`](../pyscripts/supports/hgt_21629/t_hot/HG_T1.csv) (65 sizes) | HG/T 21629-2071 T1 双管夹式高温隔热管托（1/2～48) 图C.18-1 |
| 2 | [`HG_T17`](../pyscripts/supports/hgt_21629/t_hot/HG_T17.py) | `Support` | [`HG_T17.csv`](../pyscripts/supports/hgt_21629/t_hot/HG_T17.csv) (28 sizes) | HG/T 21629-2071 T17~T18 8及以上立管用焊接式高温隔热管托 图C.18-11 |
| 3 | [`HG_T3`](../pyscripts/supports/hgt_21629/t_hot/HG_T3.py) | `Support` | [`HG_T3.csv`](../pyscripts/supports/hgt_21629/t_hot/HG_T3.csv) (14 sizes) | HG/T 21629-2071 T3 大管焊接式高温隔热管托（26~160） 图C.18-3 |
| 4 | [`HG_T4`](../pyscripts/supports/hgt_21629/t_hot/HG_T4.py) | `Support` | [`HG_T4.csv`](../pyscripts/supports/hgt_21629/t_hot/HG_T4.csv) (20 sizes) | HG/T 21629-2071 T4 高温隔热限位管托（1/2～48） 图C.18-4 |
| 5 | [`HG_T5`](../pyscripts/supports/hgt_21629/t_hot/HG_T5.py) | `Support` | [`HG_T5.csv`](../pyscripts/supports/hgt_21629/t_hot/HG_T5.csv) (34 sizes) | HG/T 21629-2071 T5 耳轴管的高温隔热管托 图C.18-5 |
| 6 | [`HG_T7`](../pyscripts/supports/hgt_21629/t_hot/HG_T7.py) | `Support` | [`HG_T7.csv`](../pyscripts/supports/hgt_21629/t_hot/HG_T7.csv) (42 sizes) | HG/T 21629-2071 T7 标准型高温隔热吊架组件（1/2～36) 图C.18-7 |
| 7 | [`HG_T9`](../pyscripts/supports/hgt_21629/t_hot/HG_T9.py) | `Support` | [`HG_T9.csv`](../pyscripts/supports/hgt_21629/t_hot/HG_T9.csv) (53 sizes) | HG/T 21629-2071 T9~T12 双管夹式多向高温隔热管托（1/2～48） 图C.18-9 |

### `u_ubolts` (3)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_U3`](../pyscripts/supports/hgt_21629/u_ubolts/HG_U3.py) | `Support` | [`HG_U3.csv`](../pyscripts/supports/hgt_21629/u_ubolts/HG_U3.csv) (12 sizes) | HG/T 21629-2071 U3 带承重块的U形螺栓(1/2~6) 图C.19-3 |
| 2 | [`HG_U4`](../pyscripts/supports/hgt_21629/u_ubolts/HG_U4.py) | `Support` | [`HG_U4.csv`](../pyscripts/supports/hgt_21629/u_ubolts/HG_U4.csv) (30 sizes) | HG/T 21629-2071 U4 角钢和U形螺栓/管卡组成的托吊架（1/2~10） 图C.19-4 |
| 3 | [`HG_U6`](../pyscripts/supports/hgt_21629/u_ubolts/HG_U6.py) | `Support` | [`HG_U6.csv`](../pyscripts/supports/hgt_21629/u_ubolts/HG_U6.csv) (6 sizes) | HG/T 21629-2071 U6 法兰用U形管夹（1/2~2，-20℃~300℃） 图C.19-6 |

### `v_viscous` (4)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_V1`](../pyscripts/supports/hgt_21629/v_viscous/HG_V1.py) | `Support` | [`HG_V1.csv`](../pyscripts/supports/hgt_21629/v_viscous/HG_V1.csv) (15 sizes) | HG/T 21629-2071 V1 水平管用单粘滞阻尼器 图C.20-1 |
| 2 | [`HG_V2`](../pyscripts/supports/hgt_21629/v_viscous/HG_V2.py) | `Support` | [`HG_V2.csv`](../pyscripts/supports/hgt_21629/v_viscous/HG_V2.csv) (15 sizes) | HG/T 21629-2071 V2 水平管用双粘滞阻尼器 图C.20-2 |
| 3 | [`HG_V3`](../pyscripts/supports/hgt_21629/v_viscous/HG_V3.py) | `Support` | [`HG_V3.csv`](../pyscripts/supports/hgt_21629/v_viscous/HG_V3.csv) (15 sizes) | HG/T 21629-2071 V3 立管用单粘滞阻尼器 图C.20-3 |
| 4 | [`HG_V4`](../pyscripts/supports/hgt_21629/v_viscous/HG_V4.py) | `Support` | [`HG_V4.csv`](../pyscripts/supports/hgt_21629/v_viscous/HG_V4.csv) (15 sizes) | HG/T 21629-2071 V4 立管用双粘滞阻尼器 图C.20-4 |

### `w_disc_springs` (2)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_W1`](../pyscripts/supports/hgt_21629/w_disc_springs/HG_W1.py) | `Support` | [`HG_W1.csv`](../pyscripts/supports/hgt_21629/w_disc_springs/HG_W1.csv) (30 sizes) | HG/T 21629-2071 W1 不保温管的碟簧减振架（1/2~24，无横向位移） 图C.21-1 |
| 2 | [`HG_W3`](../pyscripts/supports/hgt_21629/w_disc_springs/HG_W3.py) | `Support` | [`HG_W3.csv`](../pyscripts/supports/hgt_21629/w_disc_springs/HG_W3.csv) (30 sizes) | HG/T 21629-2071 W3 保温/保冷管的碟簧减振架（1/2~24，无横向位移） 图C.21-3 |

### `x_spring_dampers` (5)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_X1`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X1.py) | `Support` | [`HG_X1.csv`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X1.csv) (15 sizes) | HG/T 21629-2071 X1 管夹型弹簧减振器 图C.22-1 |
| 2 | [`HG_X2`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X2.py) | `Support` | [`HG_X2.csv`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X2.csv) (60 sizes) | HG/T 21629-2071 X2 管夹型弹簧减振器（直管耳轴） 图C.22-2 |
| 3 | [`HG_X4`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X4.py) | `Support` | [`HG_X4.csv`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X4.csv) (30 sizes) | HG/T 21629-2071 X4 管夹型弹簧减振器（双耳轴） 图C.22-4 |
| 4 | [`HG_X8`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X8.py) | `Support` | [`HG_X8.csv`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X8.csv) (30 sizes) | HG/T 21629-2071 X8 夹角可变的等长双弹簧减振器组合架 图C.22-8 |
| 5 | [`HG_X9`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X9.py) | `Support` | [`HG_X9.csv`](../pyscripts/supports/hgt_21629/x_spring_dampers/HG_X9.csv) (30 sizes) | HG/T 21629-2071 X9 夹角为90°的等长或不等长双弹簧减振器组合架 图C.22-9 |

### `y_misc` (4)

| # | Script | Group | CSV Spec | Description |
|---:|---|---|---|---|
| 1 | [`HG_Y1`](../pyscripts/supports/hgt_21629/y_misc/HG_Y1.py) | `Support` | [`HG_Y1.csv`](../pyscripts/supports/hgt_21629/y_misc/HG_Y1.csv) (26 sizes) | HG/T 21629-2071 Y1 用于不锈钢裸管的垫板 图C.23-1 |
| 2 | [`HG_Y2`](../pyscripts/supports/hgt_21629/y_misc/HG_Y2.py) | `Support` | [`HG_Y2.csv`](../pyscripts/supports/hgt_21629/y_misc/HG_Y2.csv) (26 sizes) | HG/T 21629-2071 Y2 弧形垫板（1/2~36) 图C.23-2 |
| 3 | [`HG_Y3`](../pyscripts/supports/hgt_21629/y_misc/HG_Y3.py) | `Support` | [`HG_Y3.csv`](../pyscripts/supports/hgt_21629/y_misc/HG_Y3.csv) (13 sizes) | HG/T 21629-2071 Y3 法兰支架（3~24) 图C.23-3 |
| 4 | [`HG_Y4`](../pyscripts/supports/hgt_21629/y_misc/HG_Y4.py) | `Support` | [`HG_Y4.csv`](../pyscripts/supports/hgt_21629/y_misc/HG_Y4.csv) (8 sizes) | HG/T 21629-2071 Y4 格栅板夹板 图C.23-4 |

## 4. AutoCAD Plant 3D System Defaults (160 scripts)

Directory: `pyscripts/system_defaults/`

![AutoCAD Plant 3D System Defaults Part 1](./images/scripts/08_system_defaults_part1.png)

![AutoCAD Plant 3D System Defaults Part 2](./images/scripts/09_system_defaults_part2.png)

### Supports (`01_supports`, 49)

| # | Script | Group | Description |
|---:|---|---|---|
| 1 | [`CCLAMP`](../pyscripts/system_defaults/01_supports/CCLAMP.py) | `Support` | 管夹（AutoCAD Plant 3D 系统内置脚本 CCLAMP） |
| 2 | [`CCLAMPD`](../pyscripts/system_defaults/01_supports/CCLAMPD.py) | `Support` | 双孔管夹（AutoCAD Plant 3D 系统内置脚本 CCLAMPD） |
| 3 | [`CSGB000`](../pyscripts/system_defaults/01_supports/CSGB000.py) | `Support` | U 型螺栓管卡组件（AutoCAD Plant 3D 系统内置脚本 CSGB000） |
| 4 | [`CSGB001`](../pyscripts/system_defaults/01_supports/CSGB001.py) | `Support` | T 型滑动管托（双抱箍）（AutoCAD Plant 3D 系统内置脚本 CSGB001） |
| 5 | [`CSGB002`](../pyscripts/system_defaults/01_supports/CSGB002.py) | `Support` | 滑动管托（CSGB002）（AutoCAD Plant 3D 系统内置脚本 CSGB002） |
| 6 | [`CSGB003`](../pyscripts/system_defaults/01_supports/CSGB003.py) | `Support` | 滑动管托（CSGB003）（AutoCAD Plant 3D 系统内置脚本 CSGB003） |
| 7 | [`CSGB004`](../pyscripts/system_defaults/01_supports/CSGB004.py) | `Support` | 焊接鞍式管托（AutoCAD Plant 3D 系统内置脚本 CSGB004） |
| 8 | [`CSGB005`](../pyscripts/system_defaults/01_supports/CSGB005.py) | `Support` | 滑动管托（CSGB005）（AutoCAD Plant 3D 系统内置脚本 CSGB005） |
| 9 | [`CSGB006`](../pyscripts/system_defaults/01_supports/CSGB006.py) | `Support` | 滑动管托（CSGB006）（AutoCAD Plant 3D 系统内置脚本 CSGB006） |
| 10 | [`CSGB007`](../pyscripts/system_defaults/01_supports/CSGB007.py) | `Support` | 滑动管托（CSGB007）（AutoCAD Plant 3D 系统内置脚本 CSGB007） |
| 11 | [`CSGB008`](../pyscripts/system_defaults/01_supports/CSGB008.py) | `Support` | 滑动管托（CSGB008）（AutoCAD Plant 3D 系统内置脚本 CSGB008） |
| 12 | [`CSGB009`](../pyscripts/system_defaults/01_supports/CSGB009.py) | `Support` | 滑动管托（CSGB009）（AutoCAD Plant 3D 系统内置脚本 CSGB009） |
| 13 | [`CSGB010`](../pyscripts/system_defaults/01_supports/CSGB010.py) | `Support` | 滑动管托（CSGB010）（AutoCAD Plant 3D 系统内置脚本 CSGB010） |
| 14 | [`CSGB011`](../pyscripts/system_defaults/01_supports/CSGB011.py) | `Support` | 滑动管托（CSGB011）（AutoCAD Plant 3D 系统内置脚本 CSGB011） |
| 15 | [`CSGB012`](../pyscripts/system_defaults/01_supports/CSGB012.py) | `Support` | 四向抗剪导向滑托（AutoCAD Plant 3D 系统内置脚本 CSGB012） |
| 16 | [`CSGB013`](../pyscripts/system_defaults/01_supports/CSGB013.py) | `Support` | 滑动管托（CSGB013）（AutoCAD Plant 3D 系统内置脚本 CSGB013） |
| 17 | [`CSGC000`](../pyscripts/system_defaults/01_supports/CSGC000.py) | `Support` | U 型螺栓与鞍座垫块管卡（AutoCAD Plant 3D 系统内置脚本 CSGC000） |
| 18 | [`CSGC001`](../pyscripts/system_defaults/01_supports/CSGC001.py) | `Support` | 管卡（CSGC001）（AutoCAD Plant 3D 系统内置脚本 CSGC001） |
| 19 | [`CSGC002`](../pyscripts/system_defaults/01_supports/CSGC002.py) | `Support` | 管卡（CSGC002）（AutoCAD Plant 3D 系统内置脚本 CSGC002） |
| 20 | [`CSGC003`](../pyscripts/system_defaults/01_supports/CSGC003.py) | `Support` | 管卡（CSGC003）（AutoCAD Plant 3D 系统内置脚本 CSGC003） |
| 21 | [`CSGC004`](../pyscripts/system_defaults/01_supports/CSGC004.py) | `Support` | 六角轻量化管卡（AutoCAD Plant 3D 系统内置脚本 CSGC004） |
| 22 | [`CSGC005`](../pyscripts/system_defaults/01_supports/CSGC005.py) | `Support` | 管卡（CSGC005）（AutoCAD Plant 3D 系统内置脚本 CSGC005） |
| 23 | [`CSGD001`](../pyscripts/system_defaults/01_supports/CSGD001.py) | `Support` | 导向支座（AutoCAD Plant 3D 系统内置脚本 CSGD001） |
| 24 | [`CSGE001`](../pyscripts/system_defaults/01_supports/CSGE001.py) | `Support` | 角钢横梁与 T 型钢立柱悬臂支架（AutoCAD Plant 3D 系统内置脚本 CSGE001） |
| 25 | [`CSGE002`](../pyscripts/system_defaults/01_supports/CSGE002.py) | `Support` | T 型钢立柱角钢支架（AutoCAD Plant 3D 系统内置脚本 CSGE002） |
| 26 | [`CSGE003`](../pyscripts/system_defaults/01_supports/CSGE003.py) | `Support` | 型钢支架（CSGE003）（AutoCAD Plant 3D 系统内置脚本 CSGE003） |
| 27 | [`CSGE004`](../pyscripts/system_defaults/01_supports/CSGE004.py) | `Support` | 型钢支架（CSGE004）（AutoCAD Plant 3D 系统内置脚本 CSGE004） |
| 28 | [`CSGF001`](../pyscripts/system_defaults/01_supports/CSGF001.py) | `Support` | 耳轴支腿（AutoCAD Plant 3D 系统内置脚本 CSGF001） |
| 29 | [`CSGF002`](../pyscripts/system_defaults/01_supports/CSGF002.py) | `Support` | 耳轴支腿（CSGF002）（AutoCAD Plant 3D 系统内置脚本 CSGF002） |
| 30 | [`CSGF003`](../pyscripts/system_defaults/01_supports/CSGF003.py) | `Support` | 耳轴支腿（CSGF003）（AutoCAD Plant 3D 系统内置脚本 CSGF003） |
| 31 | [`CSGH001`](../pyscripts/system_defaults/01_supports/CSGH001.py) | `Support` | 恒力/可变弹簧吊架（AutoCAD Plant 3D 系统内置脚本 CSGH001） |
| 32 | [`CSGH002`](../pyscripts/system_defaults/01_supports/CSGH002.py) | `Support` | 带管孔切除弹簧吊架（AutoCAD Plant 3D 系统内置脚本 CSGH002） |
| 33 | [`CSGH003`](../pyscripts/system_defaults/01_supports/CSGH003.py) | `Support` | 弹簧吊架（CSGH003）（AutoCAD Plant 3D 系统内置脚本 CSGH003） |
| 34 | [`CSGH004`](../pyscripts/system_defaults/01_supports/CSGH004.py) | `Support` | 弹簧吊架（CSGH004）（AutoCAD Plant 3D 系统内置脚本 CSGH004） |
| 35 | [`CSGH005`](../pyscripts/system_defaults/01_supports/CSGH005.py) | `Support` | 弹簧吊架（CSGH005）（AutoCAD Plant 3D 系统内置脚本 CSGH005） |
| 36 | [`CSGH006`](../pyscripts/system_defaults/01_supports/CSGH006.py) | `Support` | 弹簧吊架（CSGH006）（AutoCAD Plant 3D 系统内置脚本 CSGH006） |
| 37 | [`CSGH007`](../pyscripts/system_defaults/01_supports/CSGH007.py) | `Support` | 弹簧吊架（CSGH007）（AutoCAD Plant 3D 系统内置脚本 CSGH007） |
| 38 | [`CSGH008`](../pyscripts/system_defaults/01_supports/CSGH008.py) | `Support` | 弹簧吊架（CSGH008）（AutoCAD Plant 3D 系统内置脚本 CSGH008） |
| 39 | [`CSGH009`](../pyscripts/system_defaults/01_supports/CSGH009.py) | `Support` | 弹簧吊架（CSGH009）（AutoCAD Plant 3D 系统内置脚本 CSGH009） |
| 40 | [`CSGPRIM`](../pyscripts/system_defaults/01_supports/CSGPRIM.py) | `Support` | 基础支吊架构件（AutoCAD Plant 3D 系统内置脚本 CSGPRIM） |
| 41 | [`CSGR001`](../pyscripts/system_defaults/01_supports/CSGR001.py) | `Support` | 滚轮支座（CSGR001）（AutoCAD Plant 3D 系统内置脚本 CSGR001） |
| 42 | [`CSGR002`](../pyscripts/system_defaults/01_supports/CSGR002.py) | `Support` | 滚轮支座（CSGR002）（AutoCAD Plant 3D 系统内置脚本 CSGR002） |
| 43 | [`CSGR004`](../pyscripts/system_defaults/01_supports/CSGR004.py) | `Support` | 滚轮支座（CSGR004）（AutoCAD Plant 3D 系统内置脚本 CSGR004） |
| 44 | [`CSGR005`](../pyscripts/system_defaults/01_supports/CSGR005.py) | `Support` | 可调双螺杆滚轮架（AutoCAD Plant 3D 系统内置脚本 CSGR005） |
| 45 | [`CSGR006`](../pyscripts/system_defaults/01_supports/CSGR006.py) | `Support` | 滚轮支座（CSGR006）（AutoCAD Plant 3D 系统内置脚本 CSGR006） |
| 46 | [`CSGR007`](../pyscripts/system_defaults/01_supports/CSGR007.py) | `Support` | 滚轮支座（CSGR007）（AutoCAD Plant 3D 系统内置脚本 CSGR007） |
| 47 | [`CSGR008`](../pyscripts/system_defaults/01_supports/CSGR008.py) | `Support` | 滚轮支座（CSGR008）（AutoCAD Plant 3D 系统内置脚本 CSGR008） |
| 48 | [`CSGT001`](../pyscripts/system_defaults/01_supports/CSGT001.py) | `Support` | 门式横担吊架（AutoCAD Plant 3D 系统内置脚本 CSGT001） |
| 49 | [`CSGT002`](../pyscripts/system_defaults/01_supports/CSGT002.py) | `Support` | 门式吊架（CSGT002）（AutoCAD Plant 3D 系统内置脚本 CSGT002） |

### Fittings (`02_fittings`, 36)

| # | Script | Group | Description |
|---:|---|---|---|
| 1 | [`CCOUPLING`](../pyscripts/system_defaults/02_fittings/CCOUPLING.py) | `Coupling` | 公制联轴节（AutoCAD Plant 3D 系统内置脚本 CCOUPLING） |
| 2 | [`CDBBEND`](../pyscripts/system_defaults/02_fittings/CDBBEND.py) | `Elbow` | 内置变径弯头（AutoCAD Plant 3D 系统内置脚本 CDBBEND） |
| 3 | [`CDBCROSS`](../pyscripts/system_defaults/02_fittings/CDBCROSS.py) | `Cross` | 内置变径四通（AutoCAD Plant 3D 系统内置脚本 CDBCROSS） |
| 4 | [`CDBOX`](../pyscripts/system_defaults/02_fittings/CDBOX.py) | `Support` | 内置方箱接头（AutoCAD Plant 3D 系统内置脚本 CDBOX） |
| 5 | [`CDBTEE`](../pyscripts/system_defaults/02_fittings/CDBTEE.py) | `Tee` | 内置变径三通（AutoCAD Plant 3D 系统内置脚本 CDBTEE） |
| 6 | [`CDCBEND`](../pyscripts/system_defaults/02_fittings/CDCBEND.py) | `Elbow` | 内置承插弯头（AutoCAD Plant 3D 系统内置脚本 CDCBEND） |
| 7 | [`CDCCROSS`](../pyscripts/system_defaults/02_fittings/CDCCROSS.py) | `Cross` | 内置承插四通（AutoCAD Plant 3D 系统内置脚本 CDCCROSS） |
| 8 | [`CDCTEE`](../pyscripts/system_defaults/02_fittings/CDCTEE.py) | `Tee` | 内置承插三通（AutoCAD Plant 3D 系统内置脚本 CDCTEE） |
| 9 | [`CDCYLINDER`](../pyscripts/system_defaults/02_fittings/CDCYLINDER.py) | `Support` | 内置放空环（AutoCAD Plant 3D 系统内置脚本 CDCYLINDER） |
| 10 | [`CPB`](../pyscripts/system_defaults/02_fittings/CPB.py) | `Elbow` | 公制 90° 弯头（AutoCAD Plant 3D 系统内置脚本 CPB） |
| 11 | [`CPBD`](../pyscripts/system_defaults/02_fittings/CPBD.py) | `Elbow` | 带支座变径弯头（AutoCAD Plant 3D 系统内置脚本 CPBD） |
| 12 | [`CPBE`](../pyscripts/system_defaults/02_fittings/CPBE.py) | `Elbow` | 内置弯头（CPBE）（AutoCAD Plant 3D 系统内置脚本 CPBE） |
| 13 | [`CPBN`](../pyscripts/system_defaults/02_fittings/CPBN.py) | `Elbow` | 内置弯头（CPBN）（AutoCAD Plant 3D 系统内置脚本 CPBN） |
| 14 | [`CPBS`](../pyscripts/system_defaults/02_fittings/CPBS.py) | `Elbow` | 内置弯头（CPBS）（AutoCAD Plant 3D 系统内置脚本 CPBS） |
| 15 | [`CPBT`](../pyscripts/system_defaults/02_fittings/CPBT.py) | `Elbow` | 内置弯头（CPBT）（AutoCAD Plant 3D 系统内置脚本 CPBT） |
| 16 | [`CPB_F_F_`](../pyscripts/system_defaults/02_fittings/CPB_F_F_.py) | `Elbow` | 45° 对焊法兰弯头（ASME B16.9）（AutoCAD Plant 3D 系统内置脚本 CPB_F_F_） |
| 17 | [`CPC`](../pyscripts/system_defaults/02_fittings/CPC.py) | `Endcap` | 公制管帽（AutoCAD Plant 3D 系统内置脚本 CPC） |
| 18 | [`CPJB`](../pyscripts/system_defaults/02_fittings/CPJB.py) | `Coupling` | 内置管接头（CPJB）（AutoCAD Plant 3D 系统内置脚本 CPJB） |
| 19 | [`CPJC`](../pyscripts/system_defaults/02_fittings/CPJC.py) | `Crossover` | 内置跨越管（CPJC）（AutoCAD Plant 3D 系统内置脚本 CPJC） |
| 20 | [`CPJO`](../pyscripts/system_defaults/02_fittings/CPJO.py) | `Adapter` | 内置偏置接头（CPJO）（AutoCAD Plant 3D 系统内置脚本 CPJO） |
| 21 | [`CPJRC`](../pyscripts/system_defaults/02_fittings/CPJRC.py) | `Reducer` | 公制同心异径管（AutoCAD Plant 3D 系统内置脚本 CPJRC） |
| 22 | [`CPJRCL`](../pyscripts/system_defaults/02_fittings/CPJRCL.py) | `Reducer` | 内置同心异径管（AutoCAD Plant 3D 系统内置脚本 CPJRCL） |
| 23 | [`CPJRE`](../pyscripts/system_defaults/02_fittings/CPJRE.py) | `Reducer` | 公制偏心异径管（AutoCAD Plant 3D 系统内置脚本 CPJRE） |
| 24 | [`CPJREL`](../pyscripts/system_defaults/02_fittings/CPJREL.py) | `Reducer` | 内置偏心异径管（AutoCAD Plant 3D 系统内置脚本 CPJREL） |
| 25 | [`CPR5V`](../pyscripts/system_defaults/02_fittings/CPR5V.py) | `MultiPort` | 内置五通接头（AutoCAD Plant 3D 系统内置脚本 CPR5V） |
| 26 | [`CPT2`](../pyscripts/system_defaults/02_fittings/CPT2.py) | `Tee` | 内置三通（CPT2）（AutoCAD Plant 3D 系统内置脚本 CPT2） |
| 27 | [`CPTC`](../pyscripts/system_defaults/02_fittings/CPTC.py) | `Tee` | 内置三通（CPTC）（AutoCAD Plant 3D 系统内置脚本 CPTC） |
| 28 | [`CPTE`](../pyscripts/system_defaults/02_fittings/CPTE.py) | `Tee` | 内置三通（CPTE）（AutoCAD Plant 3D 系统内置脚本 CPTE） |
| 29 | [`CPTS`](../pyscripts/system_defaults/02_fittings/CPTS.py) | `Tee` | 公制斜三通（AutoCAD Plant 3D 系统内置脚本 CPTS） |
| 30 | [`CPTW`](../pyscripts/system_defaults/02_fittings/CPTW.py) | `Tee` | 公制侧出弯头三通（AutoCAD Plant 3D 系统内置脚本 CPTW） |
| 31 | [`CPTY`](../pyscripts/system_defaults/02_fittings/CPTY.py) | `Wye` | 公制 Y 型三通（AutoCAD Plant 3D 系统内置脚本 CPTY） |
| 32 | [`CPXL`](../pyscripts/system_defaults/02_fittings/CPXL.py) | `Cross` | 内置四通（CPXL）（AutoCAD Plant 3D 系统内置脚本 CPXL） |
| 33 | [`CPXT`](../pyscripts/system_defaults/02_fittings/CPXT.py) | `Cross` | 公制侧出四通（AutoCAD Plant 3D 系统内置脚本 CPXT） |
| 34 | [`CPXX`](../pyscripts/system_defaults/02_fittings/CPXX.py) | `Cross` | 公制四通（AutoCAD Plant 3D 系统内置脚本 CPXX） |
| 35 | [`CYLSTACK002`](../pyscripts/system_defaults/02_fittings/CYLSTACK002.py) | `Coupling` | 内置圆柱叠接接头（002）（AutoCAD Plant 3D 系统内置脚本 CYLSTACK002） |
| 36 | [`CYLSTACK003`](../pyscripts/system_defaults/02_fittings/CYLSTACK003.py) | `Coupling` | 内置圆柱叠接接头（003）（AutoCAD Plant 3D 系统内置脚本 CYLSTACK003） |

### Flanges, Gaskets & Blinds (`03_flanges_gaskets_blinds`, 15)

| # | Script | Group | Description |
|---:|---|---|---|
| 1 | [`CGLAND`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CGLAND.py) | `Gland` | 内置填料压盖（AutoCAD Plant 3D 系统内置脚本 CGLAND） |
| 2 | [`CPFBO`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPFBO.py) | `Flange` | 内置对焊法兰（AutoCAD Plant 3D 系统内置脚本 CPFBO） |
| 3 | [`CPFBR`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPFBR.py) | `Flange` | 公制法兰盖（AutoCAD Plant 3D 系统内置脚本 CPFBR） |
| 4 | [`CPFLO`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPFLO.py) | `Flange` | 内置松套法兰（AutoCAD Plant 3D 系统内置脚本 CPFLO） |
| 5 | [`CPFLR`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPFLR.py) | `Flange` | 内置法兰（CPFLR）（AutoCAD Plant 3D 系统内置脚本 CPFLR） |
| 6 | [`CPFWO`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPFWO.py) | `Flange` | 内置对焊法兰（CPFWO）（AutoCAD Plant 3D 系统内置脚本 CPFWO） |
| 7 | [`CPFWR`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPFWR.py) | `Flange` | 公制对焊法兰（AutoCAD Plant 3D 系统内置脚本 CPFWR） |
| 8 | [`CPFWRI`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPFWRI.py) | `Flange` | 内置整体法兰（AutoCAD Plant 3D 系统内置脚本 CPFWRI） |
| 9 | [`CPIBL`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPIBL.py) | `BlindDisk` | 内置盲板（AutoCAD Plant 3D 系统内置脚本 CPIBL） |
| 10 | [`CPIBP`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPIBP.py) | `BlindDisk` | 公制八字盲板（AutoCAD Plant 3D 系统内置脚本 CPIBP） |
| 11 | [`CPMB`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPMB.py) | `StubEnd` | 内置翻边短节（AutoCAD Plant 3D 系统内置脚本 CPMB） |
| 12 | [`CPMGO`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPMGO.py) | `Gasket` | 内置垫片（CPMGO）（AutoCAD Plant 3D 系统内置脚本 CPMGO） |
| 13 | [`CPMGP`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPMGP.py) | `Gasket` | 公制垫片（AutoCAD Plant 3D 系统内置脚本 CPMGP） |
| 14 | [`CPMGR`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPMGR.py) | `Gasket` | 内置垫片（CPMGR）（AutoCAD Plant 3D 系统内置脚本 CPMGR） |
| 15 | [`CPMU_`](../pyscripts/system_defaults/03_flanges_gaskets_blinds/CPMU_.py) | `Collar` | 公制管箍（AutoCAD Plant 3D 系统内置脚本 CPMU_） |

### Pipes, Nozzles & Olets (`04_pipes_nozzles_olets`, 10)

| # | Script | Group | Description |
|---:|---|---|---|
| 1 | [`CMANHOLE`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CMANHOLE.py) | `ManHandWay` | 手孔/人孔管嘴（AutoCAD Plant 3D 系统内置脚本 CMANHOLE） |
| 2 | [`CPBP`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CPBP.py) | `Elbow` | 放空管嘴（ASME B16.9）（AutoCAD Plant 3D 系统内置脚本 CPBP） |
| 3 | [`CPMH`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CPMH.py) | `BleedRing` | 内置放空环（AutoCAD Plant 3D 系统内置脚本 CPMH） |
| 4 | [`CPMV`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CPMV.py) | `ReinforcementRing` | 内置补强圈（AutoCAD Plant 3D 系统内置脚本 CPMV） |
| 5 | [`CPMW`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CPMW.py) | `ReinforcementRing` | 内置焊缝环（AutoCAD Plant 3D 系统内置脚本 CPMW） |
| 6 | [`CPNS`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CPNS.py) | `Olet` | 公制支管台（AutoCAD Plant 3D 系统内置脚本 CPNS） |
| 7 | [`CPP`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CPP.py) | `Pipe` | 公制直管（AutoCAD Plant 3D 系统内置脚本 CPP） |
| 8 | [`CPP_F_F_`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CPP_F_F_.py) | `Pipe` | 法兰管嘴（DIN 2630）（AutoCAD Plant 3D 系统内置脚本 CPP_F_F_） |
| 9 | [`CPP_OFOF`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CPP_OFOF.py) | `Pipe` | 螺纹管嘴（ASME B16.11）（AutoCAD Plant 3D 系统内置脚本 CPP_OFOF） |
| 10 | [`CPP_OMOM`](../pyscripts/system_defaults/04_pipes_nozzles_olets/CPP_OMOM.py) | `Pipe` | 外螺纹管嘴（ASME 英制）（AutoCAD Plant 3D 系统内置脚本 CPP_OMOM） |

### Valves & Actuators (`05_valves_actuators`, 33)

| # | Script | Group | Description |
|---:|---|---|---|
| 1 | [`CPMDB`](../pyscripts/system_defaults/05_valves_actuators/CPMDB.py) | `Trap` | 内置疏水阀（AutoCAD Plant 3D 系统内置脚本 CPMDB） |
| 2 | [`CPSA001`](../pyscripts/system_defaults/05_valves_actuators/CPSA001.py) | `Strainer` | 内置过滤器（CPSA001）（AutoCAD Plant 3D 系统内置脚本 CPSA001） |
| 3 | [`CPSI001`](../pyscripts/system_defaults/05_valves_actuators/CPSI001.py) | `Strainer` | 内置过滤器（CPSI001）（AutoCAD Plant 3D 系统内置脚本 CPSI001） |
| 4 | [`CPSY001`](../pyscripts/system_defaults/05_valves_actuators/CPSY001.py) | `Strainer` | 公制过滤器（AutoCAD Plant 3D 系统内置脚本 CPSY001） |
| 5 | [`CPV3000000`](../pyscripts/system_defaults/05_valves_actuators/CPV3000000.py) | `Valve` | 内置阀门（CPV3000000）（AutoCAD Plant 3D 系统内置脚本 CPV3000000） |
| 6 | [`CPVA001000`](../pyscripts/system_defaults/05_valves_actuators/CPVA001000.py) | `Valve` | 内置阀门（CPVA001000）（AutoCAD Plant 3D 系统内置脚本 CPVA001000） |
| 7 | [`CPVI001000`](../pyscripts/system_defaults/05_valves_actuators/CPVI001000.py) | `Valve` | 公制在线仪表阀（AutoCAD Plant 3D 系统内置脚本 CPVI001000） |
| 8 | [`CPVI064000`](../pyscripts/system_defaults/05_valves_actuators/CPVI064000.py) | `Valve` | 电磁流量计（CL150 RF）（AutoCAD Plant 3D 系统内置脚本 CPVI064000） |
| 9 | [`CPVR001000`](../pyscripts/system_defaults/05_valves_actuators/CPVR001000.py) | `Valve` | 内置阀门（CPVR001000）（AutoCAD Plant 3D 系统内置脚本 CPVR001000） |
| 10 | [`CPVX001`](../pyscripts/system_defaults/05_valves_actuators/CPVX001.py) | `ValveActuator` | T 型曲柄（AutoCAD Plant 3D 系统内置脚本 CPVX001） |
| 11 | [`CPVX002`](../pyscripts/system_defaults/05_valves_actuators/CPVX002.py) | `ValveActuator` | 手轮（AutoCAD Plant 3D 系统内置脚本 CPVX002） |
| 12 | [`CPVX003`](../pyscripts/system_defaults/05_valves_actuators/CPVX003.py) | `ValveActuator` | 执行机构箱体（AutoCAD Plant 3D 系统内置脚本 CPVX003） |
| 13 | [`CPVX004`](../pyscripts/system_defaults/05_valves_actuators/CPVX004.py) | `ValveActuator` | T 型手柄（AutoCAD Plant 3D 系统内置脚本 CPVX004） |
| 14 | [`CPVX005`](../pyscripts/system_defaults/05_valves_actuators/CPVX005.py) | `ValveActuator` | 带曲柄执行机构箱体（AutoCAD Plant 3D 系统内置脚本 CPVX005） |
| 15 | [`CPVX006`](../pyscripts/system_defaults/05_valves_actuators/CPVX006.py) | `ValveActuator` | 带手轮精细执行机构箱体（AutoCAD Plant 3D 系统内置脚本 CPVX006） |
| 16 | [`CPVX007`](../pyscripts/system_defaults/05_valves_actuators/CPVX007.py) | `ValveActuator` | 带手轮执行机构箱体（AutoCAD Plant 3D 系统内置脚本 CPVX007） |
| 17 | [`CPVX008`](../pyscripts/system_defaults/05_valves_actuators/CPVX008.py) | `ValveActuator` | L 型手柄（AutoCAD Plant 3D 系统内置脚本 CPVX008） |
| 18 | [`CPVX016`](../pyscripts/system_defaults/05_valves_actuators/CPVX016.py) | `ValveActuator` | 立式气缸执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX016） |
| 19 | [`CPVX017`](../pyscripts/system_defaults/05_valves_actuators/CPVX017.py) | `ValveActuator` | 带延伸立式气缸执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX017） |
| 20 | [`CPVX018`](../pyscripts/system_defaults/05_valves_actuators/CPVX018.py) | `ValveActuator` | 带延伸及副缸立式气缸执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX018） |
| 21 | [`CPVX019`](../pyscripts/system_defaults/05_valves_actuators/CPVX019.py) | `ValveActuator` | 带手轮立式气缸执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX019） |
| 22 | [`CPVX020`](../pyscripts/system_defaults/05_valves_actuators/CPVX020.py) | `ValveActuator` | 带延伸及手轮立式气缸执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX020） |
| 23 | [`CPVX021`](../pyscripts/system_defaults/05_valves_actuators/CPVX021.py) | `ValveActuator` | 带延伸及副手轮立式气缸执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX021） |
| 24 | [`CPVX032`](../pyscripts/system_defaults/05_valves_actuators/CPVX032.py) | `ValveActuator` | 卧式气缸执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX032） |
| 25 | [`CPVX033`](../pyscripts/system_defaults/05_valves_actuators/CPVX033.py) | `ValveActuator` | 带手轮卧式气缸执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX033） |
| 26 | [`CPVX064`](../pyscripts/system_defaults/05_valves_actuators/CPVX064.py) | `ValveActuator` | 箱式执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX064） |
| 27 | [`CPVX065`](../pyscripts/system_defaults/05_valves_actuators/CPVX065.py) | `ValveActuator` | 带手轮箱式执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX065） |
| 28 | [`CPVX128`](../pyscripts/system_defaults/05_valves_actuators/CPVX128.py) | `ValveActuator` | 锥式执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX128） |
| 29 | [`CPVX129`](../pyscripts/system_defaults/05_valves_actuators/CPVX129.py) | `ValveActuator` | 带手轮锥式执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX129） |
| 30 | [`CPVX256`](../pyscripts/system_defaults/05_valves_actuators/CPVX256.py) | `ValveActuator` | 棱锥式执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX256） |
| 31 | [`CPVX257`](../pyscripts/system_defaults/05_valves_actuators/CPVX257.py) | `ValveActuator` | 带手轮棱锥式执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX257） |
| 32 | [`CPVX512`](../pyscripts/system_defaults/05_valves_actuators/CPVX512.py) | `ValveActuator` | 冰锥式执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX512） |
| 33 | [`CPVX513`](../pyscripts/system_defaults/05_valves_actuators/CPVX513.py) | `ValveActuator` | 带手轮隔膜执行机构（AutoCAD Plant 3D 系统内置脚本 CPVX513） |

### Instruments (`06_instruments`, 9)

| # | Script | Group | Description |
|---:|---|---|---|
| 1 | [`CPI001`](../pyscripts/system_defaults/06_instruments/CPI001.py) | `Instrument` | 内置压力表（AutoCAD Plant 3D 系统内置脚本 CPI001） |
| 2 | [`CPI001_F_`](../pyscripts/system_defaults/06_instruments/CPI001_F_.py) | `Instrument` | 法兰压力表（CL150 RF）（AutoCAD Plant 3D 系统内置脚本 CPI001_F_） |
| 3 | [`CPI001_OF`](../pyscripts/system_defaults/06_instruments/CPI001_OF.py) | `Instrument` | 内螺纹压力表（FPT）（AutoCAD Plant 3D 系统内置脚本 CPI001_OF） |
| 4 | [`CPI001_OM`](../pyscripts/system_defaults/06_instruments/CPI001_OM.py) | `Instrument` | 外螺纹压力表（MPT）（AutoCAD Plant 3D 系统内置脚本 CPI001_OM） |
| 5 | [`CPI002`](../pyscripts/system_defaults/06_instruments/CPI002.py) | `Instrument` | 内置温度变送器（AutoCAD Plant 3D 系统内置脚本 CPI002） |
| 6 | [`CPI002_F_`](../pyscripts/system_defaults/06_instruments/CPI002_F_.py) | `Instrument` | 法兰温度变送器（CL150 RF）（AutoCAD Plant 3D 系统内置脚本 CPI002_F_） |
| 7 | [`CPI002_OF`](../pyscripts/system_defaults/06_instruments/CPI002_OF.py) | `Instrument` | 内螺纹温度变送器（FPT）（AutoCAD Plant 3D 系统内置脚本 CPI002_OF） |
| 8 | [`CPI002_OM`](../pyscripts/system_defaults/06_instruments/CPI002_OM.py) | `Instrument` | 外螺纹温度变送器（MPT）（AutoCAD Plant 3D 系统内置脚本 CPI002_OM） |
| 9 | [`CPI003`](../pyscripts/system_defaults/06_instruments/CPI003.py) | `Instrument` | 内置仪表（CPI003）（AutoCAD Plant 3D 系统内置脚本 CPI003） |

### Equipment & Pumps (`07_equipment_pumps`, 8)

| # | Script | Group | Description |
|---:|---|---|---|
| 1 | [`CAPD1a`](../pyscripts/system_defaults/07_equipment_pumps/CAPD1a.py) | `Equipment` | 内置泵设备（CAPD1a）（AutoCAD Plant 3D 系统内置脚本 CAPD1a） |
| 2 | [`CAPH1a`](../pyscripts/system_defaults/07_equipment_pumps/CAPH1a.py) | `Equipment` | 内置泵设备（CAPH1a）（AutoCAD Plant 3D 系统内置脚本 CAPH1a） |
| 3 | [`CAPH3a`](../pyscripts/system_defaults/07_equipment_pumps/CAPH3a.py) | `Equipment` | 内置泵设备（CAPH3a）（AutoCAD Plant 3D 系统内置脚本 CAPH3a） |
| 4 | [`CAPH4a`](../pyscripts/system_defaults/07_equipment_pumps/CAPH4a.py) | `Equipment` | 内置泵设备（CAPH4a）（AutoCAD Plant 3D 系统内置脚本 CAPH4a） |
| 5 | [`CAPI1a`](../pyscripts/system_defaults/07_equipment_pumps/CAPI1a.py) | `Equipment` | 内置泵设备（CAPI1a）（AutoCAD Plant 3D 系统内置脚本 CAPI1a） |
| 6 | [`CAPI2a`](../pyscripts/system_defaults/07_equipment_pumps/CAPI2a.py) | `Equipment` | 内置泵设备（CAPI2a）（AutoCAD Plant 3D 系统内置脚本 CAPI2a） |
| 7 | [`CAPS1a`](../pyscripts/system_defaults/07_equipment_pumps/CAPS1a.py) | `Equipment` | 内置泵设备（CAPS1a）（AutoCAD Plant 3D 系统内置脚本 CAPS1a） |
| 8 | [`CAPS2a`](../pyscripts/system_defaults/07_equipment_pumps/CAPS2a.py) | `Equipment` | 内置泵设备（CAPS2a）（AutoCAD Plant 3D 系统内置脚本 CAPS2a） |

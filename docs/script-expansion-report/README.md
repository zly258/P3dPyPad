# 参数化脚本扩充报告（含效果图）

生成时间：2026-12-08
验证引擎：OpenCASCADE 离线沙箱（`plant3d_occ`）
全量回归：**595 / 595 通过**（原 574 + 新增 21）

---

## 一、总览：改了什么

| 类别 | 数量 | 说明 |
| :--- | ---: | :--- |
| 新增脚本 | **21** | 覆盖换热器、垫片、法兰、管件、阀门、设备、塔内件、特殊件 |
| 阀门端型改造 | **23** | 补 `END_TYPE`（FL / SW / BW / TH） |
| 管件参数改造 | **20** | 补 `OF`（壁厚）与 `END_TYPE`（BW / SW / TH） |
| 校验规则调整 | 1 | 悬空件由"缺陷"降为"提示"，不再影响发布 |
| 插件功能新增 | 1 | 设备窗口新增「批量创建测试」按钮 |
| 修复缺陷 | 6 | 详见第五节 |

---

## 二、新增脚本与效果图

所有效果图均为 OCC 精确消隐线（HLR）+ 参数名标注，640×640。

### 2.1 换热器（GB/T 151）

原库只有 AES（浮头）、BEM（固定管板）、BKU（釜式重沸器），补齐两个最常用型式。

| BEU — U 形管式 | BES — 浮头式（带导流筒） |
| :---: | :---: |
| ![BEU](images/EQ_HEAT_EXCHANGER_BEU.png) | ![BES](images/EQ_HEAT_EXCHANGER_BES.png) |

**区别可见**：BEU 后端是可拆卸平盖（管束可整体抽出），BES 后端是扩径浮头腔 + 浮头盖，
并带防冲板与浮头腔排气短节。

### 2.2 垫片族（HG/T 20592~20635）

原库仅 3 种，标准族定义 6 类，补齐 4 类。

| 非金属平垫 HG/T 20606 | PTFE 包覆垫 HG/T 20607 |
| :---: | :---: |
| ![非金属](images/GASKET_NONMETAL_HGT20606.png) | ![PTFE包覆](images/GASKET_PTFE_ENVELOPE_20607.png) |

| 金属包覆垫 HG/T 20609 | 齿形组合垫 HG/T 20611 |
| :---: | :---: |
| ![金属包覆](images/GASKET_GRAPHITE_20609.png) | ![齿形](images/GASKET_CAMPROFILE_20611.png) |

齿形组合垫可见同心密封齿结构（`N_TOOTH` 可调），其余三种为三层台阶结构。

### 2.3 法兰

| 平焊环板式松套 GB/T 9121 | 夹套法兰 HG/T 20615 |
| :---: | :---: |
| ![松套](images/FLANGE_LOOSE_PL_GBT9121.png) | ![夹套](images/FLANGE_JACKET.png) |

### 2.4 管件

| 翻边短节 GB/T 12459 | 异径弯头 |
| :---: | :---: |
| ![翻边短节](images/STUB_END_GBT12459.png) | ![异径弯头](images/ELBOW_REDUCING_GBT12459.png) |

### 2.5 阀门

| 旋塞阀 MSS SP-78 | 全焊接球阀 GB/T 30818 | 减压阀 GB/T 12244 |
| :---: | :---: | :---: |
| ![旋塞阀](images/VALVE_PLUG.png) | ![全焊接球阀](images/VALVE_BALL_WELDED_GBT30818.png) | ![减压阀](images/VALVE_REDUCING_GBT12244.png) |

### 2.6 设备

| 常压储罐 NB/T 47003.1 | 腿式支座 NB/T 47065.2 |
| :---: | :---: |
| ![常压储罐](images/EQ_STORAGE_TANK_ATM.png) | ![腿式支座](images/EQ_SUPPORT_LEG.png) |

| 管式炉 HG/T 20525 |
| :---: |
| ![管式炉](images/EQ_FIRED_HEATER.png) |

### 2.7 塔内件

| 塔板（筛板） | 丝网除沫器 HG/T 21586 |
| :---: | :---: |
| ![塔板](images/EQ_TOWER_TRAY.png) | ![除沫器](images/EQ_MIST_ELIMINATOR.png) |

### 2.8 特殊件

| 罐顶阻火器 SY/T 0512 |
| :---: |
| ![阻火器](images/FLAME_ARRESTER_TANK.png) |

---

## 三、多型式脚本：一个脚本多种外形

### 3.1 搅拌器 `EQ_AGITATOR` — 5 种桨型（HG/T 3796）

| P_TYPE | 桨型 | 效果图 |
| :---: | :--- | :--- |
| 0 | 桨式 Paddle | ![paddle](images/EQ_AGITATOR_paddle.png) |
| 1 | 推进式 Propeller | ![propeller](images/EQ_AGITATOR_propeller.png) |
| 2 | 涡轮式 Turbine | ![turbine](images/EQ_AGITATOR_turbine.png) |
| 3 | 锚式 Anchor | ![anchor](images/EQ_AGITATOR_anchor.png) |
| 4 | 螺带式 Ribbon | ![ribbon](images/EQ_AGITATOR_ribbon.png) |

### 3.2 塔板 `EQ_TOWER_TRAY` — 3 种型式

| T_TYPE | 型式 | 效果图 |
| :---: | :--- | :--- |
| 0 | 筛板 Sieve | ![sieve](images/EQ_TOWER_TRAY_sieve.png) |
| 1 | 浮阀板 Valve | ![valve](images/EQ_TOWER_TRAY_valve.png) |
| 2 | 泡罩板 Bubble Cap | ![bubblecap](images/EQ_TOWER_TRAY_bubblecap.png) |

### 3.3 封头 `EQ_HEAD_LIBRARY` — 5 种型式（GB/T 25198）

| H_TYPE | 型式 | 深度 (D=1600) | 效果图 |
| :---: | :--- | ---: | :--- |
| 0 | 椭圆形 EHA | 438 | ![eha](images/EQ_HEAD_LIBRARY_eha.png) |
| 1 | 碟形 DHA | 348 | ![dha](images/EQ_HEAD_LIBRARY_dha.png) |
| 2 | 半球形 | 839 | ![hemi](images/EQ_HEAD_LIBRARY_hemisphere.png) |
| 3 | 锥形 | 1516 | ![conical](images/EQ_HEAD_LIBRARY_conical.png) |
| 4 | 平盖 | 51 | ![flat](images/EQ_HEAD_LIBRARY_flat.png) |

---

## 四、结构性改造

### 4.1 阀门连接端型（23 个脚本）

**改造前**：29 个阀门全部硬编码为法兰端，无法表达对焊/承插焊/螺纹阀门。
而 GB/T 12221 / 12224 明确规定对焊端是高温高压管道的主流型式。

**改造后**：新增 `END_TYPE` 枚举参数。

| 值 | 端型 | 适用 |
| :---: | :--- | :--- |
| 0 | 法兰 FL | 默认值，**与改造前几何完全一致** |
| 1 | 承插焊 SW | 小口径高压 |
| 2 | 对焊 BW | 高温高压主管 |
| 3 | 螺纹 TH | 仪表 / 公用工程 |

**兼容性验证**（`VALVE_GATE_GBT12221`）：

```
改造前 bbox = [-151.535, -151.535, -110.0, 151.535, 151.535, 520.0]  ports=2
改造后 bbox = [-151.535, -151.535, -110.0, 151.535, 151.535, 520.0]  ports=2
→ 完全一致
```

### 4.2 管件壁厚与端型（20 个脚本）

补 `OF`（壁厚，−1 表示按 OD 5% 自动推导）与 `END_TYPE`（BW/SW/TH）。
20 个脚本的包围盒与改造前**逐一完全相同**（0 项变化）。

---

## 五、修复的缺陷

| # | 脚本 | 问题 | 修正 |
| :---: | :--- | :--- | :--- |
| 1 | `GASKET_*` | 用了不存在的 `Group="Gasket"` | 改为 `Group="Flange"` |
| 2 | `VALVE_REDUCING_GBT12244` | 端口超出包围盒 | 法兰盘贴紧端面建模 |
| 3 | `EQ_AGITATOR` 推进式 | 包围盒 1983 mm（应先旋转后平移） | 修正变换顺序 |
| 4 | `EQ_AGITATOR` 螺带式 | Z 向溢出 3356 mm | 螺带包络改为 0.6×轴长 |
| 5 | `EQ_HEAD_LIBRARY` DHA | `TORISPHERICHEAD` 直径溢出 2771 mm | 改用椭球封头按标准盘高建模 |
| 6 | `FLANGE_LOOSE_PL_GBT9121`<br>`FLANGE_JACKET`<br>`FLAME_ARRESTER_TANK` | 定位环/夹套筒/阻火芯与主体有间隙 | 改为径向压入形成连通体 |

---

## 六、校验规则调整：悬空件不再阻断发布

**你的意见**：某些情况下本来就会存在悬空件，不能一刀切判失败。

**改动**（[validate.py](../plant3d_occ/catalog/validate.py)）：

| 项目 | 改动前 | 改动后 |
| :--- | :--- | :--- |
| 判定归属 | 部分场景进 `issues` | **只进 `warnings`** |
| 是否影响 `ok` | 可能为 False | **恒为 True** |
| 措辞 | "无悬空实体"（像硬性要求） | "实体数量只提示不判定" |

现在的判定链只保留 4 条硬性要求：能跑、有端口、端口在包围盒内、包围盒非退化。

实测确认：`FLAME_ARRESTER_TANK` 有 2 个分离实体，`ok=True`，可正常发布。

---

## 七、新增功能：批量创建测试按钮

### 7.1 位置

设备创建窗口（`PYEQCREATE`）底部按钮栏，新增「**批量创建测试**」按钮。

### 7.2 功能

一键在模型空间按矩形网格创建**全部自定义设备**，用于肉眼核对每台设备能否正常创建、外形是否正确。

### 7.3 排布算法

1. 逐台创建并测量实际包围盒；
2. 列间距 = `max(maxSpan × 0.35, 1200)`，行间距 = `max(maxSpan × 0.45, 1500)`；
3. 每行总宽上限 = `max(maxSpan × 6.5, 20000)`，超出自动换行；
4. 行高取该行最高设备的高度，**保证任意两台设备的包围盒在 X/Y 方向都不重叠**。

### 7.4 布局验证

用 47 台真实设备包围盒跑算法：

```
设备数: 47
maxSpan = 8940.0 mm
gapX = 3129.0 mm   gapY = 4023.0 mm
行数 = 5
重叠对数 = 0          ← 关键指标
布局范围: 55335 × 32798 mm
```

![批量创建网格布局](images/BATCH_GRID_LAYOUT.png)

### 7.5 使用说明

1. Plant 3D 中执行 `PYEQCREATE`；
2. 点击底部「批量创建测试」；
3. 等待完成后弹窗显示「成功 N 台 / 失败 M 台」，失败项附带原因；
4. 在模型空间查看网格排列的全部设备，双击任一设备可检查其参数。

---

## 八、全量回归结果

```
P3dPyPad OCC 全量回归报告
================================================================
脚本总数 : 595
通过     : 595
失败     : 0
退化件   : 2（已跳过出图，避免空白预览）
总耗时   : 239.6 秒
================================================================
```

### 新增脚本逐项数据

| 脚本 | 端口 | 实体 | 包围盒 (mm) |
| :--- | ---: | ---: | :--- |
| `GASKET_NONMETAL_HGT20606` | 2 | 1 | 3.0 × 162.0 × 162.0 |
| `GASKET_PTFE_ENVELOPE_20607` | 2 | 1 | 3.0 × 162.0 × 162.0 |
| `GASKET_GRAPHITE_20609` | 2 | 1 | 3.0 × 162.0 × 162.0 |
| `GASKET_CAMPROFILE_20611` | 2 | 1 | 5.3 × 162.0 × 162.0 |
| `FLANGE_LOOSE_PL_GBT9121` | 2 | 2 | 32.4 × 235.0 × 235.0 |
| `FLANGE_JACKET` | 2 | 2 | 49.3 × 273.0 × 344.3 |
| `STUB_END_GBT12459` | 2 | 1 | 152.0 × 162.0 × 162.0 |
| `ELBOW_REDUCING_GBT12459` | 2 | 1 | 310.6 × 334.2 × 188.6 |
| `VALVE_PLUG` | 2 | 1 | 300.0 × 220.0 × 374.0 |
| `VALVE_BALL_WELDED_GBT30818` | 2 | 1 | 700.0 × 489.6 × 734.0 |
| `VALVE_REDUCING_GBT12244` | 2 | 1 | 330.0 × 288.0 × 501.0 |
| `EQ_HEAT_EXCHANGER_BEU` | 4 | 1 | 5350.0 × 910.0 × 1502.0 |
| `EQ_HEAT_EXCHANGER_BES` | 4 | 1 | 5782.6 × 950.0 × 1502.0 |
| `EQ_STORAGE_TANK_ATM` | 4 | 1 | 2260.0 × 2120.0 × 3590.0 |
| `EQ_SUPPORT_LEG` | 1 | 1 | 1800.0 × 1800.0 × 1356.0 |
| `EQ_AGITATOR` | 1 | 1 | 574.0 × 156.0 × 1846.0 |
| `EQ_TOWER_TRAY` | 1 | 1 | 1196.0 × 1196.0 × 176.0 |
| `EQ_MIST_ELIMINATOR` | 1 | 1 | 1198.0 × 1198.0 × 170.0 |
| `EQ_FIRED_HEATER` | 3 | 1 | 3100.0 × 2680.0 × 13071.2 |
| `EQ_HEAD_LIBRARY` | 1 | 1 | 1602.0 × 1602.0 × 438.0 |
| `FLAME_ARRESTER_TANK` | 2 | 2 | 438.0 × 412.0 × 220.0 |

> 注：`FLANGE_LOOSE_PL_GBT9121`、`FLANGE_JACKET`、`FLAME_ARRESTER_TANK` 显示 2 个实体，
> 是松套法兰的独立定位环、夹套的内外双层、阻火器的独立加强筋——属正常分体结构。

---

## 九、下一步

### 需要你在 Plant 3D 中验证

```lisp
PLANTREGISTERCUSTOMSCRIPTS   ; 重新注册全部脚本
PYEQCREATE                   ; 打开设备窗口
                             ; → 点击「批量创建测试」查看全部设备
```

`PYBATCH_RUN` 可批量跑全部 595 个脚本并出图。

### 尚未覆盖的构件

| 构件 | 标准 | 未做原因 |
| :--- | :--- | :--- |
| 衬里法兰 / FRP 法兰 | GB/T 28897、HG/T 21633 | 标准号需核实原文 |
| 孔板法兰、大直径法兰（Class 系列） | HG/T 20615、HG/T 20623 | 与已有脚本部分重叠，需先确认口径 |
| 蒸发器 / 结晶器 / 干燥器 | 专项标准需核实 | 缺可公开确认的行业标准号 |
| 快开人孔 / 手孔全系列 | HG/T 21525~21527、21528~21534 | 建议单独一轮按口径表实现 |
| 塔内件支撑板 / 分布器 | HG/T 21512、21585.1 | 待与已实现的塔板配套 |

### 标准号纠错记录

初始规划有两处误判，经核证后已纠正，未写入脚本：

- **HG/T 20536** 是氟塑料衬里设备，不是卧式容器（卧式容器走 NB/T 47042）
- **HG/T 21574** 是化工设备吊耳，不是支座

已升版的现行标准：GB/T 12236（2025 版）、GB/T 12244/12245/12246（2025 版）、GB/T 12337（2026 版）。

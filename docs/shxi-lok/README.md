# 盛兴洛克 SHXI-LOK AutoCAD Plant 3D 参数化自定义构件库（第一轮交付）

本构件库依据 **《盛兴洛克 SHXI-LOK 样本册》**（苏州百世盛兴五金机电有限公司，66 页，材质 SUS316L 等）生成，严格遵循 AutoCAD Plant 3D Python 自定义脚本规范，支持 **Plant 3D 2019–2026（Python 2.7 / Python 3.x 双版本）**。

- **交付构件总数**：14 个参数化 `.py` 脚本 + 14 个同名型号预设 `.csv` 文件
- **覆盖真实样本型号**：**358 个**（全部取自样本册实测尺寸表）
- **同形不同材质去重索引**：`DEDUP_INDEX.csv`（针阀、球阀、止回阀、过滤器及全系列管接头按材质后缀合并至单脚本+多行 CSV）
- **三维预览图**：`previews/*_640.png`（全部由 OpenCASCADE `OCP` 真实 B-Rep 布尔内核离线生成）

## 1. 构件清单与样本册页码映射

| 目录 | 脚本名 | 中文名称 | Plant 3D Group | 端口数 | 型号行数 | 样本册页码（PDF / 印刷） | 参数列表 |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| `08_shxi_lok` | `SHXI_BU` | BU型卡套式穿板直通接头 (Bulkhead Union) | `Coupling` | 2 | 19 | p16 / p13 | `T`, `A`, `B`, `D`, `E`, `F`, `G`, `H`, `PANEL_HOLE`, `MAX_PANEL` |
| `08_shxi_lok` | `SHXI_C` | C型卡套式管帽 (Cap) | `Cap` | 1 | 18 | p37 / p34 | `T`, `A`, `D`, `F`, `G`, `H` |
| `08_shxi_lok` | `SHXI_FC` | FC型卡套式内螺纹直通接头 (Female Connector PT/NPT) | `Coupling` | 2 | 65 | p24 / p21 | `T`, `P_OD`, `A`, `B`, `D`, `E`, `F`, `G`, `H` |
| `08_shxi_lok` | `SHXI_MC` | MC型卡套式外螺纹直通接头 (Male Connector PT/NPT) | `Coupling` | 2 | 70 | p17–18 / p14–15 | `T`, `P_OD`, `A`, `B`, `D`, `E`, `F`, `G`, `H` |
| `08_shxi_lok` | `SHXI_RU` | RU型卡套式异径直通接头 (Reducing Union) | `Reducer` | 2 | 38 | p12–13 / p9–10 | `T1`, `T2`, `A`, `D1`, `D2`, `E`, `G1`, `G2`, `F`, `H` |
| `08_shxi_lok` | `SHXI_U` | U型卡套式直通接头 (Union) | `Coupling` | 2 | 20 | p13 / p10 | `T`, `A`, `D`, `E`, `F`, `G`, `H` |
| `08_shxi_lok` | `SHXI_UCR` | UCR型卡套式四通接头 (Union Cross) | `Cross` | 4 | 16 | p16 / p13 | `T`, `A`, `D`, `E`, `F`, `G`, `H`, `J`, `K` |
| `08_shxi_lok` | `SHXI_UE` | UE型卡套式90°弯头 (Union Elbow) | `Elbow` | 2 | 20 | p14 / p11 | `T`, `A`, `D`, `E`, `F`, `G`, `H` |
| `08_shxi_lok` | `SHXI_UT` | UT型卡套式三通接头 (Union Tee) | `Tee` | 3 | 20 | p14 / p11 | `T`, `A`, `D`, `E`, `F`, `G`, `H`, `J`, `K` |
| `08_shxi_lok` | `SHXI_BV` | BV型精小型仪表高压直通卡套球阀 (Ball Valve) | `Valve` | 2 | 18 | p55–56 / p52–53 | `T`, `A`, `B`, `D1`, `C`, `D`, `E`, `F` |
| `08_shxi_lok` | `SHXI_CV` | CV型精小型直通卡套止回阀 (Check Valve) | `Valve` | 2 | 18 | p59–60 / p56–57 | `T`, `D_BORE`, `L`, `L_BODY`, `H`, `H1` |
| `08_shxi_lok` | `SHXI_NVF` | NVF型卡套连接方体针阀 (Needle Valve) | `Valve` | 2 | 15 | p50–51 / p47–48 | `T`, `D`, `D1`, `L`, `H`, `S`, `W` |
| `08_shxi_lok` | `SHXI_FL` | FL型同轴直通过滤器 (In-Line Filter) | `Filter` | 2 | 11 | p61–62 / p58–59 | `T`, `L_BODY`, `L`, `L1`, `H1`, `H2` |
| `08_shxi_lok` | `SHXI_FLT` | FLT型三通T型过滤器 (Tee-Type Filter) | `Filter` | 2 | 10 | p61–62 / p58–59 | `T`, `L_BODY`, `L`, `H`, `H1`, `F` |

## 2. 型号 → 脚本 → 样本册页码完整映射

以下列出全部 14 个系列对应的真实样本册型号范围、首末示例型号与页码（完整逐行尺寸见各同名 `.csv` 文件首列 `预设名`）：

| 脚本路径 | 型号数 | 样本册页码（PDF / 印刷） | 全部真实型号清单 |
| :--- | :---: | :--- | :--- |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_BU.py` | 19 | p16 / p13 | `BU-3-0`、`BU-4-0`、`BU-6-0`、`BU-8-0`、`BU-10-0`、`BU-12-0`、`BU-14-0`、`BU-15-0`、`BU-16-0`、`BU-18-0`、`BU-20-0`、`BU-25-0`、`BU-01-0`、`BU-02-0`、`BU-03-0`、`BU-04-0`、`BU-05-0`、`BU-06-0`、`BU-08-0` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_C.py` | 18 | p37 / p34 | `C-3`、`C-4`、`C-6`、`C-8`、`C-10`、`C-12`、`C-14`、`C-16`、`C-18`、`C-20`、`C-22`、`C-25`、`C-01`、`C-02`、`C-03`、`C-04`、`C-06`、`C-08` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_FC.py` | 65 | p24 / p21 | `FC-4-1`、`FC-4-2`、`FC-6-1`、`FC-6-2`、`FC-6-3`、`FC-6-4`、`FC-8-1`、`FC-8-2`、`FC-8-3`、`FC-8-4`、`FC-10-1`、`FC-10-2`、`FC-10-3`、`FC-10-4`、`FC-12-1`、`FC-12-2`、`FC-12-3`、`FC-12-4`、`FC-12-6`、`FC-12-8`、`FC-14-3`、`FC-14-4`、`FC-14-6`、`FC-15-3`、`FC-15-4`、`FC-15-6`、`FC-16-3`、`FC-16-4`、`FC-16-6`、`FC-18-3`、`FC-18-4`、`FC-18-6`、`FC-20-4`、`FC-20-6`、`FC-22-4`、`FC-22-6`、`FC-22-8`、`FC-25-6`、`FC-25-8`、`FC-01-1`、`FC-01-2`、`FC-02-1`、`FC-02-2`、`FC-02-3`、`FC-02-4`、`FC-03-1`、`FC-03-2`、`FC-03-3`、`FC-03-4`、`FC-03-6`、`FC-04-1`、`FC-04-2`、`FC-04-3`、`FC-04-4`、`FC-04-6`、`FC-04-8`、`FC-05-3`、`FC-05-4`、`FC-05-6`、`FC-06-4`、`FC-06-6`、`FC-06-8`、`FC-08-4`、`FC-08-6`、`FC-08-8` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_MC.py` | 70 | p17–18 / p14–15 | `MC-3-1`、`MC-3-2`、`MC-4-1`、`MC-4-2`、`MC-6-1`、`MC-6-2`、`MC-6-3`、`MC-6-4`、`MC-8-1`、`MC-8-2`、`MC-8-3`、`MC-8-4`、`MC-10-1`、`MC-10-2`、`MC-10-3`、`MC-10-4`、`MC-10-6`、`MC-12-1`、`MC-12-2`、`MC-12-3`、`MC-12-4`、`MC-12-6`、`MC-12-8`、`MC-14-3`、`MC-14-4`、`MC-14-6`、`MC-16-3`、`MC-16-4`、`MC-16-6`、`MC-18-3`、`MC-18-4`、`MC-18-6`、`MC-18-8`、`MC-20-4`、`MC-20-6`、`MC-22-4`、`MC-22-6`、`MC-22-8`、`MC-25-4`、`MC-25-6`、`MC-25-8`、`MC-01-1`、`MC-01-2`、`MC-01-3`、`MC-01-4`、`MC-02-1`、`MC-02-2`、`MC-02-3`、`MC-02-4`、`MC-02-6`、`MC-03-1`、`MC-03-2`、`MC-03-3`、`MC-03-4`、`MC-03-6`、`MC-04-1`、`MC-04-2`、`MC-04-3`、`MC-04-4`、`MC-04-6`、`MC-04-8`、`MC-05-3`、`MC-05-4`、`MC-05-6`、`MC-06-4`、`MC-06-6`、`MC-06-8`、`MC-08-4`、`MC-08-6`、`MC-08-8` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_RU.py` | 38 | p12–13 / p9–10 | `RU-3-6`、`RU-4-6`、`RU-6-8`、`RU-6-10`、`RU-6-12`、`RU-8-10`、`RU-8-12`、`RU-10-12`、`RU-12-16`、`RU-12-18`、`RU-18-25`、`RU-20-25`、`RU-3-01`、`RU-4-01`、`RU-4-02`、`RU-6-01`、`RU-6-02`、`RU-8-02`、`RU-10-01`、`RU-10-02`、`RU-10-03`、`RU-12-03`、`RU-12-04`、`RU-18-06`、`RU-20-06`、`RU-20-08`、`RU-22-08`、`RU-02-01`、`RU-03-01`、`RU-03-02`、`RU-04-01`、`RU-04-02`、`RU-04-03`、`RU-06-02`、`RU-06-03`、`RU-06-04`、`RU-08-04`、`RU-08-06` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_U.py` | 20 | p13 / p10 | `U-3-0`、`U-4-0`、`U-6-0`、`U-8-0`、`U-10-0`、`U-12-0`、`U-14-0`、`U-15-0`、`U-16-0`、`U-18-0`、`U-20-0`、`U-22-0`、`U-25-0`、`U-01-0`、`U-02-0`、`U-03-0`、`U-04-0`、`U-05-0`、`U-06-0`、`U-08-0` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_UCR.py` | 16 | p16 / p13 | `UCR-3-0`、`UCR-4-0`、`UCR-6-0`、`UCR-8-0`、`UCR-10-0`、`UCR-12-0`、`UCR-16-0`、`UCR-18-0`、`UCR-20-0`、`UCR-25-0`、`UCR-01-0`、`UCR-02-0`、`UCR-03-0`、`UCR-04-0`、`UCR-06-0`、`UCR-08-0` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_UE.py` | 20 | p14 / p11 | `UE-3-0`、`UE-4-0`、`UE-6-0`、`UE-8-0`、`UE-10-0`、`UE-12-0`、`UE-14-0`、`UE-15-0`、`UE-16-0`、`UE-18-0`、`UE-20-0`、`UE-22-0`、`UE-25-0`、`UE-01-0`、`UE-02-0`、`UE-03-0`、`UE-04-0`、`UE-05-0`、`UE-06-0`、`UE-08-0` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_UT.py` | 20 | p14 / p11 | `UT-3-0`、`UT-4-0`、`UT-6-0`、`UT-8-0`、`UT-10-0`、`UT-12-0`、`UT-14-0`、`UT-15-0`、`UT-16-0`、`UT-18-0`、`UT-20-0`、`UT-22-0`、`UT-25-0`、`UT-01-0`、`UT-02-0`、`UT-03-0`、`UT-04-0`、`UT-05-0`、`UT-06-0`、`UT-08-0` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_BV.py` | 18 | p55–56 / p52–53 | `BV-01OD`、`BV-02OD`、`BV-03OD`、`BV-04OD`、`BV-06OD小体`、`BV-08OD`、`BV-3OD`、`BV-4OD`、`BV-6OD`、`BV-8OD`、`BV-10OD`、`BV-12OD`、`BV-14OD`、`BV-16OD`、`BV-18OD`、`BV-20OD`、`BV-22OD`、`BV-25OD` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_CV.py` | 18 | p59–60 / p56–57 | `CV-01OD`、`CV-02OD`、`CV-03OD`、`CV-04OD`、`CV-06OD`、`CV-08OD`、`CV-3OD`、`CV-4OD`、`CV-6OD`、`CV-8OD`、`CV-10OD`、`CV-12OD`、`CV-14OD`、`CV-16OD`、`CV-18OD`、`CV-20OD`、`CV-22OD`、`CV-25OD` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_NVF.py` | 15 | p50–51 / p47–48 | `NVF-02OD`、`NVF-03OD`、`NVF-04OD`、`NVF-06OD`、`NVF-08OD`、`NVF-6OD`、`NVF-8OD`、`NVF-10OD`、`NVF-12OD`、`NVF-14OD`、`NVF-16OD`、`NVF-18OD`、`NVF-20OD`、`NVF-22OD`、`NVF-25OD` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_FL.py` | 11 | p61–62 / p58–59 | `FL-6OD`、`FL-8OD`、`FL-10OD`、`FL-12OD`、`FL-01OD`、`FL-02OD`、`FL-03OD`、`FL-04OD`、`FL-02F`、`FL-03F`、`FL-04F` |
| `pyscripts/custom_scripts/08_shxi_lok/SHXI_FLT.py` | 10 | p61–62 / p58–59 | `FLT-6OD`、`FLT-8OD`、`FLT-10OD`、`FLT-12OD`、`FLT-16OD`、`FLT-02OD`、`FLT-03OD`、`FLT-04OD`、`FLT-02F`、`FLT-03F` |

## 3. 同形不同材质合并说明（`DEDUP_INDEX.csv`）

样本册中多个系列提供不同阀体/接头材质（如 SUS316L、SUS304、碳钢、蒙乃尔合金 400、黄铜等）及不同开启压力（止回阀 1–100 PSI）或滤网精度（过滤器 0.5–90 μm），其外形安装尺寸完全相同。按 Plant 3D 构件去重规范，已将同形不同材质/工况的变体合并为同一个 `.py` 脚本与配套 `.csv`（材质与压力等级在 Plant 3D Spec Editor 等级库属性中区分），详细合并台账见根目录 `DEDUP_INDEX.csv`。

## 4. 经验补全次要尺寸与已知限制（透明披露）

所有主安装尺寸（总长 `A`/`L`、中心距、六角对边 `F`/`G`/`H1`/`H2`、导管外径 `T`、通径 `E`/`D1`/`D_BORE`、阀体宽/厚 `S`/`B`、手柄尺寸 `C`/`D`/`W`/`H`、穿板孔径与板厚等）均严格摘自样本册规格表。样本册未标注的次要造型参数按以下工程经验映射，并在脚本入口加有下限防退化保护：

1. 次要造型尺寸经验映射（非样本册直接标注）：六角螺母长度 l_nut、本体中部六角厚度 l_hex_body、卡套颈部过渡外径 r_neck、管帽端部闭合壁厚及倒角比例均按样本册外轮廓与工程比例经验映射，严格受制于样本册主尺寸（A/H/F/G/L/B/S/D 等）并加有下限保护，不改变样本册任何主安装尺寸与端口位置。
2. 外螺纹/内螺纹端口外径映射（SHXI_MC / SHXI_FC）：样本册螺纹列标注公称管螺纹代号（PT/NPT 1/8"~1"），参数 P_OD 按 ASME B1.20.1 / ISO 7-1 标准管外径换算（1/8"=10.29mm、1/4"=13.72mm、3/8"=17.15mm、1/2"=21.34mm、3/4"=26.67mm、1"=33.40mm）。
3. 英制导管外径换算：样本册英制规格（1/8"~1"）在 CSV 中统一按毫米录入（1/8"=3.18、3/16"=4.76、1/4"=6.35、3/8"=9.52、1/2"=12.70、5/8"=15.88、3/4"=19.05、1"=25.40 mm）。
4. 阀门与过滤器非标注细节（SHXI_NVF / SHXI_BV / SHXI_CV / SHXI_FL / SHXI_FLT）：阀盖阶梯六角高度分配、T 型手轮/直柄厚度与宽度、BV 阀体宽度 w_body（由 B 与 F 推导）、止回阀内部阀芯及过滤器滤网微孔未逐一建模（按 Plant 3D 管道工程外包络与流道标准简化），主安装总长、手柄高/宽、面板安装孔与六角对边严格遵循样本册。
5. FL/FLT 内螺纹型号（FL-02F/03F/04F、FLT-02F/03F）无卡套螺母，样本册对应 L1/H2 或 H1 列为空（'-'），CSV 中以 0.0 占位，脚本采用 LENGTH0 与防御性回退逻辑自动跳过卡套螺母造型，确保无零体积退化体。
6. 云端验证环境限制：云端 Linux 沙箱无 AutoCAD Plant 3D 宿主进程，所有 14 个构件均已通过真实 OpenCASCADE (OCP) B-Rep 布尔内核校验（BRepCheck_Analyzer、正体积、无悬空子体、端口位于包围盒内、握点距离与参数一致）及 640px 等轴测渲染，但尚未在本地 AutoCAD Plant 3D 中实机执行 PLANTREGISTERCUSTOMSCRIPTS 与 TESTACPSCRIPT。

## 5. AutoCAD Plant 3D 注册、测试与等级库集成步骤

1. **拷贝脚本**：将 `pyscripts/custom_scripts/08_shxi_lok/` 整个目录（14 个 `.py` + 14 个同名 `.csv`）复制到 Plant 3D 自定义脚本目录（默认路径：`C:\AutoCAD Plant 3D <版本> Content\CPak Common\CustomScripts\`）。
2. **注册自定义脚本**：以管理员身份打开 AutoCAD Plant 3D，在命令行执行：
   ```
   PLANTREGISTERCUSTOMSCRIPTS
   ```
3. **命令行实机测试**：在 Plant 3D 命令行执行示例（以 U 型直通接头和 NVF 针阀为例）：
   ```
   (arxload "PnP3dACPAdapter.arx")
   (testacpscript "SHXI_U")
   (testacpscript "SHXI_NVF")
   ```
4. **等级库（Spec / Catalog Editor）建库注意**：
   - 在 Catalog Editor 中新建元件时选择 `Python Script`，输入对应函数名（如 `SHXI_U`），并将同名 `.csv` 中的尺寸逐规格导入；
   - **端口映射规则**：端口 `S1` 属性写在 `EngineeringItems` 表中，多端口零件的 `PartPort` 表从 `S2` 开始登记；单口零件 `SHXI_C`（管帽）仅登记 1 个端口（`PartPort` 为 0 行）。
5. **本地静态验收**：在解压后的根目录直接运行：
   ```bash
   python validate_local.py
   ```

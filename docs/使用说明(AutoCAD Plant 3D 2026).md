# 元件库与等级库目录说明及使用指南（AutoCAD Plant 3D 2019–2027）

本文档说明 **P3dPyPad** 项目中所有元件库（`.pcat`）、等级库（`.pspc` / `.pspx`）与参数化脚本（`pyscripts`）的存放位置、内容构成及部署方式。

> 完整上手流程、命令速查与常见问题排查请参阅 [工程师使用手册.md](工程师使用手册.md)。
>
> **v1.9.4 风险提示与项目定位**：公开库已重构为 11 个元件库 / 17 套等级库（部分旧库拆分/合并/改名）。升级与部署前请务必自行备份现有项目、`Piping.dcf`、`Spec Sheets\` 及自定义脚本；如需清理旧库，可在 `PYDEPLOY` 中主动勾选默认不勾选的「归档废弃旧库到备份目录（默认不删）」（被占用文件将在下次启动 Plant 3D 时安全移入 `%LOCALAPPDATA%\P3dPyPad\deploy_backup\obsolete_libs\`）。本项目初衷是降低参数化难度而非维护库，后续不再增加新库，继续维护插件本身功能。

---

## 一、仓库内目录位置（源头）

| 类型 | 仓库相对路径 | 包含文件 | 说明 |
| :--- | :--- | :--- | :--- |
| **元件库与等级库（唯一源头）** | `pyscripts/_libs/` | 全部 `.pcat/.acat`、`.pspc/.pspx`、同名缩略图子目录（`32 / 64 / 200 / 640`）、`*.manifest.json` | **所有库文件只放在这一处**（`.gitignore` 忽略）；v1.9.4 起重构为下表所列的 11 个元件库与 17 套等级库（旧 `P3dPyPadCustom`、`HGT21629`、`PESF/PERK`、`SHXI` 等级库及旧合集元件库已废弃）；打包/部署时临时暂存到 `installer/output/catalog` 与 `installer/output/specs`（构建产物，不是源头） |
| **参数化脚本库** | `pyscripts/custom_scripts/` | `01_flanges` ~ `13_YOULI_UPVC_CPVC` | 含 `.py`、规格 `.csv` 与四档缩略图 `_32/_64/_200/_640.png` |
| **支吊架脚本库** | `pyscripts/supports/` | `cd_zd2010`、`hgt_21629` | 标准支吊架图集脚本 |
| **离线索引页** | `pyscripts/index.html` | 静态检索页 | 浏览器双击即可检索全部构件、预览图与 CSV |

---

## 二、安装/部署后的运行时位置

| 目标位置 | 路径 | 写入内容 |
| :--- | :--- | :--- |
| **插件 Bundle 内置** | `C:\Program Files\Autodesk\ApplicationPlugins\P3dPyPad.bundle\Contents\` | `2019-2024/`、`2025-2027/`（DLL）、`catalog/`、`specs/`、`pyscripts/`、`Resources/` |
| **Plant 3D 公共库** | `C:\AutoCAD Plant 3D <版本> Content\CPak Common\` | `.pcat`、缩略图目录、`.pspc/.pspx`、`equipment\*.peqx` |
| **Plant 3D 自定义脚本** | `C:\AutoCAD Plant 3D <版本> Content\CPak Common\CustomScripts\p3d_*` | 纯 ASCII 分类目录：`p3d_flanges`、`p3d_fittings`、`p3d_valves`、`p3d_instruments`、`p3d_supports`、`p3d_equipment`、`p3d_specials`、`p3d_shxi_lok`、`p3d_cable_tray` |
| **当前工程项目等级库** | `<项目目录>\等级库工作表\`（或 `Spec Sheets\`） | `PYDEPLOY` 自动拷贝并挂载所选 `.pspc/.pspx`（最多 17 套，已三重去重，避免 `Piping.dcf` 重复） |

---

## 三、各套库内容说明

| 库名 | 类型 | 数据规模与要点 |
| :--- | :--- | :--- |
| `P3dPyPadGB.pcat` | 元件库 | 国标工业管道与阀门元件库（GB/T 12459 + HG/T 20592，74 族） |
| `P3dPyPadGB_PN16.pspc/.pspx` | 等级库 | 国标 PN16 等级库（内置 BV 无缝钢管 `SCH40`、法兰/盲板/阀门/垫片/支管台） |
| `P3dPyPadGB_PN40.pspc/.pspx` | 等级库 | 国标 PN40+ 中高压等级库（PN25~PN420 法兰、透镜垫、高压阀门） |
| `P3dPyPadASME.pcat` | 元件库 | 美标与锻钢工业管道阀门元件库（ASME/API/B16.11） |
| `P3dPyPadASME_CL150.pspc/.pspx` | 等级库 | 美标 CL150 等级库（ASME B16.5/B16.9/API，内置 BV 直管） |
| `P3dPyPadASME_CL300.pspc/.pspx` | 等级库 | 美标 CL300+ 中高压等级库（CL300~CL2500，含 RTJ 环垫与 BV 直管） |
| `P3dPyPadForged_CL3000.pspc/.pspx` | 等级库 | 锻钢承插/螺纹高压小管件等级库（GB/T 14383 / ASME B16.11，内置 PL 平端直管） |
| `P3dPyPadSpecialty.pcat` | 元件库 | 仪表与特种工艺管道元件库（已剔除 8 个多口分配器） |
| `P3dPyPadInstrument.pspc/.pspx` | 等级库 | 在线工业仪表等级库（04_instruments，配 BV/PL 直管） |
| `P3dPyPadSpecial.pspc/.pspx` | 等级库 | 特种工艺、衬氟、夹套、卫生级 TC 与沟槽 GRV 等级库 |
| `P3dPyPadActuators.acat` | 执行机构库 | 独立阀门执行机构元件库（`ValveActuator` 域） |
| `P3dPyPadPE.pcat` | 元件库 | PE 聚乙烯管道元件库（合并原 PESF + PERK） |
| `P3dPyPadPE_SW.pspc/.pspx` | 等级库 | PE 承插热熔等级库（PN16，PL 直管 + SW 管件 + FF 法兰） |
| `P3dPyPadPE_EF.pspc/.pspx` | 等级库 | PE 钢骨架/电熔复合等级库（PN16，标准公制 DN，FF 法兰） |
| `P3dPyPadSHXI.pcat` | 元件库 | SHXI-LOK 双卡套仪表管件元件库（公制 + 英制） |
| `P3dPyPadSHXI_Metric.pspc/.pspx` | 等级库 | SHXI-LOK 公制等级库（mm，Ø3~25，PN40，SW + PL 直管） |
| `P3dPyPadSHXI_Inch.pspc/.pspx` | 等级库 | SHXI-LOK 英制等级库（in，1/8"~1"，PN40，SW + PL 直管） |
| `P3dPyPadCableTray.pcat` / `.pspc/.pspx` | 元件库+等级库 | 槽式电缆桥架（T/CECS 31-2017，23 个脚本 / 24 族） |
| `P3dPyPadFRP.pcat` / `.pspc/.pspx` | 元件库+等级库 | FRP 玻璃钢管件独立库（HG/T 21633，统一 PN10 + 法兰 FF） |
| `P3dPyPadYLPVC.pcat` | 元件库 | 上海佑利工业用 CPVC/UPVC 共享元件库 |
| `P3dPyPadYLCPVC.pspc/.pspx` | 等级库 | 上海佑利 CPVC 等级库（GB/T 18998，FL/WF 均带 FF 密封面） |
| `P3dPyPadYLUPVC.pspc/.pspx` | 等级库 | 上海佑利 UPVC 等级库（GB/T 4219，FL/WF 均带 FF 密封面） |
| `P3dPyPadSupports.pcat` / `.pspc/.pspx` | 元件库+等级库 | 通用与化工支吊架库（合并 `05_supports` + HG/T 21629，178 族，标准公制 DN） |
| `P3dPyPadZD2010.pcat` / `.pspc/.pspx` | 元件库+等级库 | CD-ZD2010 电力支吊架库（83 族，全量消除零 DN 并映射标准公制 DN） |

---

## 四、部署方式

### 推荐：插件【一键部署】
1. 安装 `P3dPyPad-Plugin-Setup-v<ver>.exe`。
2. 打开 AutoCAD Plant 3D 及您的工程项目，点击顶部 **参数化构件 → 一键部署**（命令 `PYDEPLOY`）。
3. 重启一次 Plant 3D 即可在当前项目中使用全部重构后的扩展元件库、独立执行机构库、支吊架库与全部 `P3dPyPad*` 等级库及设备模板。

### 手动部署
1. 将 `pyscripts/_libs/` 中的 `.pcat`/`.acat` 及同名缩略图目录拷贝至 `C:\AutoCAD Plant 3D <版本> Content\CPak Common\`。
2. 将 `pyscripts/_libs/` 中的 `.pspc/.pspx` 拷贝至 `CPak Common\` 及当前项目的 `等级库工作表\`（或 `Spec Sheets\`）。
3. 将 `pyscripts/custom_scripts/` 中的脚本按纯 ASCII `p3d_*` 分类放入 `CPak Common\CustomScripts\`。
4. 在 Plant 3D 中执行 `PLANTREGISTERCUSTOMSCRIPTS`，完成后重启 Plant 3D。

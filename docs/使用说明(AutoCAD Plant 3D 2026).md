# 元件库与等级库目录说明及使用指南（AutoCAD Plant 3D 2019–2027）

本文档说明 **P3dPyPad** 项目中所有元件库（`.pcat`）、等级库（`.pspc` / `.pspx`）与参数化脚本（`pyscripts`）的存放位置、内容构成及部署方式。

> 完整上手流程、命令速查与常见问题排查请参阅 [工程师使用手册.md](工程师使用手册.md)。

---

## 一、仓库内目录位置（源头）

| 类型 | 仓库相对路径 | 包含文件 | 说明 |
| :--- | :--- | :--- | :--- |
| **元件库 (Catalog)** | `installer/output/catalog/` | `P3dPyPad Pipes and Fittings Catalog.pcat`<br>`P3dPyPad Valves Catalog.pcat`<br>`P3dPyPadSHXI.pcat`<br>`P3dPyPadCableTray.pcat`<br>`YOULI_GB_PVC.pcat` | 另含同名缩略图子目录（`32 / 64 / 200 / 640`） |
| **等级库 (Spec)** | `installer/output/specs/` | `P3dPyPadCustom.pspc/.pspx`<br>`P3dPyPadSHXI.pspc/.pspx`<br>`P3dPyPadCableTray.pspc/.pspx`<br>`YOULI_CPVC_PN16.pspc/.pspx`<br>`YOULI_UPVC_PN16.pspc/.pspx` | 与元件库配套，均已通过 `PRAGMA integrity_check = ok` |
| **参数化脚本库** | `pyscripts/custom_scripts/` | `01_flanges` ~ `09_cable_tray` | 含 `.py`、规格 `.csv` 与四档缩略图 `_32/_64/_200/_640.png` |
| **支吊架脚本库** | `pyscripts/supports/` | `cd_zd2010`、`hgt_21629` | 标准支吊架图集脚本 |
| **离线索引页** | `pyscripts/index.html` | 静态检索页 | 浏览器双击即可检索全部构件、预览图与 CSV |

---

## 二、安装/部署后的运行时位置

| 目标位置 | 路径 | 写入内容 |
| :--- | :--- | :--- |
| **插件 Bundle 内置** | `C:\Program Files\Autodesk\ApplicationPlugins\P3dPyPad.bundle\Contents\` | `2019-2024/`、`2025-2027/`（DLL）、`catalog/`、`specs/`、`pyscripts/`、`Resources/` |
| **Plant 3D 公共库** | `C:\AutoCAD Plant 3D <版本> Content\CPak Common\` | `.pcat`、缩略图目录、`.pspc/.pspx`、`equipment\*.peqx` |
| **Plant 3D 自定义脚本** | `C:\AutoCAD Plant 3D <版本> Content\CPak Common\CustomScripts\p3d_*` | 纯 ASCII 分类目录：`p3d_flanges`、`p3d_fittings`、`p3d_valves`、`p3d_instruments`、`p3d_supports`、`p3d_equipment`、`p3d_specials`、`p3d_shxi_lok`、`p3d_cable_tray` |
| **当前工程项目等级库** | `<项目目录>\等级库工作表\`（或 `Spec Sheets\`） | `PYDEPLOY` 自动拷贝并挂载 4 套 `.pspc/.pspx`（已三重去重，避免 `Piping.dcf` 重复） |

---

## 三、各套库内容说明

| 库名 | 类型 | 数据规模与要点 |
| :--- | :--- | :--- |
| `P3dPyPad Pipes and Fittings Catalog.pcat` | 元件库 | 通用管道、法兰、管件、仪表、支吊架双拆库主库 |
| `P3dPyPad Valves Catalog.pcat` | 元件库 | 通用阀门双拆库 |
| `P3dPyPadCustom.pspc/.pspx` | 等级库 | 通用扩展等级库，关联上述双拆库 |
| `P3dPyPadSHXI.pcat` / `.pspc/.pspx` | 元件库+等级库 | SHXI-LOK 卡套式管件/阀门/过滤器独立库（14 个脚本 / **358 条**，脚本仍位于 `pyscripts/custom_scripts/08_shxi_lok/`，已从 P3dPyPadCustom 与双拆库中拆分出来） |
| `P3dPyPadCableTray.pcat` / `.pspc/.pspx` | 元件库+等级库 | 槽式电缆桥架（T/CECS 31-2017，共 **362 条**）：含 `Pipe`（15 条，保证布管 ND 下拉正常）、`Nipple`（30 条直段，含 `SKEY=NIBW`）、`Coupling`（30 条工具面板直段，含 `SKEY=COBW`）、左/右弯通区分命名（`CT_ELBOW_H90`/`CT_ELBOW_H90_R`） |
| `YOULI_GB_PVC.pcat` | 元件库 | 国标 PVC 管件/法兰/阀门/管卡元件库（**540 条**，对应 22 个 `YOULI_*` 脚本） |
| `YOULI_CPVC_PN16.pspc/.pspx` | 等级库 | YOULI CPVC PN16 等级库（**292 条**） |
| `YOULI_UPVC_PN16.pspc/.pspx` | 等级库 | YOULI UPVC PN16 等级库（**292 条**） |

---

## 四、部署方式

### 推荐：插件【一键部署】
1. 安装 `P3dPyPad-Plugin-Setup-v<ver>.exe`。
2. 打开 AutoCAD Plant 3D 及您的工程项目，点击顶部 **参数化构件 → 一键部署**（命令 `PYDEPLOY`）。
3. 重启一次 Plant 3D 即可在当前项目中使用全部扩展元件库、等级库（含 `P3dPyPadCustom`、`P3dPyPadCableTray`、`YOULI_CPVC_PN16`、`YOULI_UPVC_PN16`）与设备模板。

### 手动部署
1. 将 `installer/output/catalog/` 中的 `.pcat` 及同名缩略图目录拷贝至 `C:\AutoCAD Plant 3D <版本> Content\CPak Common\`。
2. 将 `installer/output/specs/` 中的 `.pspc/.pspx` 拷贝至 `CPak Common\` 及当前项目的 `等级库工作表\`（或 `Spec Sheets\`）。
3. 将 `pyscripts/custom_scripts/` 中的脚本按纯 ASCII `p3d_*` 分类放入 `CPak Common\CustomScripts\`。
4. 在 Plant 3D 中执行 `PLANTREGISTERCUSTOMSCRIPTS`，完成后重启 Plant 3D。

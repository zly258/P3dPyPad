# 元件库与等级库目录说明及使用指南（AutoCAD Plant 3D 2019–2027）

本文档说明 **P3dPyPad** 项目中所有元件库（`.pcat`）、等级库（`.pspc` / `.pspx`）与参数化脚本（`pyscripts`）的存放位置、内容构成及部署方式。

> 完整上手流程、命令速查与常见问题排查请参阅 [工程师使用手册.md](工程师使用手册.md)。

---

## 一、仓库内目录位置（源头）

| 类型 | 仓库相对路径 | 包含文件 | 说明 |
| :--- | :--- | :--- | :--- |
| **元件库与等级库（唯一源头）** | `pyscripts/_libs/` | 全部 `.pcat/.acat`、`.pspc/.pspx`、同名缩略图子目录（`32 / 64 / 200 / 640`）、`*.manifest.json` | **所有库文件只放在这一处**（`.gitignore` 忽略）；含 `P3dPyPad Pipes and Fittings Catalog.pcat`、`P3dPyPad Valves Catalog.pcat`、`P3dPyPadCustom.pspc/.pspx`、`P3dPyPadSHXI.*`、`P3dPyPadPESF/PERK/FRP.*`、`P3dPyPadCableTray.*`、`YOULI_*`；打包/部署时临时暂存到 `installer/output/catalog` 与 `installer/output/specs`（构建产物，不是源头） |
| **参数化脚本库** | `pyscripts/custom_scripts/` | `01_flanges` ~ `12_FRP_HGT21633` | 含 `.py`、规格 `.csv` 与四档缩略图 `_32/_64/_200/_640.png` |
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
| `P3dPyPadSHXI.pcat` / `.pspc/.pspx` | 元件库+等级库 | SHXI-LOK 卡套式管件/阀门/过滤器独立库（14 个脚本 / **358 条**，脚本位于 `pyscripts/custom_scripts/08_shxi_lok/`） |
| `P3dPyPadCableTray.pcat` / `.pspc/.pspx` | 元件库+等级库 | 槽式电缆桥架（T/CECS 31-2017，23 个脚本 / **317 条**） |
| `P3dPyPadPESF.pcat` / `.pspc/.pspx` | 元件库+等级库 | PE 承插热熔管件独立库（7 个脚本 / **95 条**） |
| `P3dPyPadPERK.pcat` / `.pspc/.pspx` | 元件库+等级库 | PE 管骨架/电熔管件独立库（13 个脚本 / **177 条**） |
| `P3dPyPadFRP.pcat` / `.pspc/.pspx` | 元件库+等级库 | FRP 玻璃钢管件独立库（14 个脚本 / **401 条**） |
| `P3dPyPadYLPVC.pcat` | 元件库 | 国标 PVC 管件/法兰/阀门/管卡共享元件库（**519 条**，对应 22 个 `YOULI_*` 脚本） |
| `P3dPyPadYLCPVC.pspc/.pspx` | 等级库 | YOULI CPVC 等级库（**271 条**） |
| `P3dPyPadYLUPVC.pspc/.pspx` | 等级库 | YOULI UPVC 等级库（**271 条**） |
| `P3dPyPadGF.pcat` | 元件库 | GF PROGEF/ecoFIT 共享元件库（**9754 条** / 23 模板） |
| `P3dPyPadGF*.pspc/.pspx` | 等级库 | GF 10 套等级库（`PE100P10BW/16BW/10EF/16EF`、`PE80P10SW`、`PPNP10WNF`、`PPPP10IR`、`PPHP10BW/10SW/6BW`） |
| `P3dPyPadHSCPVC.pcat` | 元件库 | 环琪 CPVC 共享元件库（**298 条** / 12 模板） |
| `P3dPyPadHSCPVCCTS/S40/S80.pspc/.pspx` | 等级库 | 环琪 CPVC 3 套等级库（CTS / SCH40 / SCH80） |

---

## 四、部署方式

### 推荐：插件【一键部署】
1. 安装 `P3dPyPad-Plugin-Setup-v<ver>.exe`。
2. 打开 AutoCAD Plant 3D 及您的工程项目，点击顶部 **参数化构件 → 一键部署**（命令 `PYDEPLOY`）。
3. 重启一次 Plant 3D 即可在当前项目中使用全部扩展元件库与 21 套 `P3dPyPad*` 等级库及设备模板。

### 手动部署
1. 将 `pyscripts/_libs/` 中的 `.pcat`/`.acat` 及同名缩略图目录拷贝至 `C:\AutoCAD Plant 3D <版本> Content\CPak Common\`。
2. 将 `pyscripts/_libs/` 中的 `.pspc/.pspx` 拷贝至 `CPak Common\` 及当前项目的 `等级库工作表\`（或 `Spec Sheets\`）。
3. 将 `pyscripts/custom_scripts/` 中的脚本按纯 ASCII `p3d_*` 分类放入 `CPak Common\CustomScripts\`。
4. 在 Plant 3D 中执行 `PLANTREGISTERCUSTOMSCRIPTS`，完成后重启 Plant 3D。

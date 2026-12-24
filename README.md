<p align="center">
  <img src="./docs/images/app_icon.png" width="96" alt="P3dPyPad 应用图标">
</p>

<h1 align="center">P3dPyPad</h1>

<p align="center">面向 AutoCAD Plant 3D 2019-2027 的参数化构件设计、热更新调试、Manifold-3D 离线建模与 WebAssembly 三维工作台。</p>

<p align="center">
  <a href="./README.md">简体中文</a> | <a href="./README.en.md">English</a>
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-22C55E?style=flat-square" alt="许可证: GPL-3.0"></a> <img src="https://img.shields.io/badge/AutoCAD%20Plant%203D-2019--2026-4B5563?style=flat-square" alt="AutoCAD Plant 3D 2019-2027"> <img src="https://img.shields.io/badge/.NET-4.7.2%20%7C%208.0-3776AB?style=flat-square" alt=".NET 4.7.2 与 8.0"> <img src="https://img.shields.io/badge/Python-3.10%2B%20%7C%20Manifold--3D-3776AB?style=flat-square" alt="Python 3.10+ Manifold-3D"> <a href="https://github.com/zly258/P3dPyPad"><img src="https://img.shields.io/badge/GitHub-P3dPyPad-181717?style=flat-square&logo=github" alt="GitHub 仓库"></a> <a href="https://gitee.com/zhangly258/P3dPyPad"><img src="https://img.shields.io/badge/Gitee-P3dPyPad-C71D23?style=flat-square&logo=gitee" alt="Gitee 仓库"></a> <a href="https://zly258.github.io/P3dPyPad/"><img src="https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-0891B2?style=flat-square" alt="GitHub Pages 在线演示"></a>
</p>

P3dPyPad 是一套面向 AutoCAD Plant 3D 参数化 Python 构件开发的工程工具集，整合了 AutoCAD Plant 3D 进程内 C#/WPF 插件、基于 Python 3 与 Manifold-3D 内核的独立桌面工作台、零第三方依赖的 WebAssembly 浏览器三维仿真端，以及 594 个工业参数化构件脚本资产库。

## 核心亮点

| 特性 | 解决的问题与技术依据 |
|---|---|
| 免重启热更新 (`PYPAD`) | 通过动态内存代理 (`DEV_PROXY.py`) 与 `PnP3dACPAdapter.arx` 适配器，按 `F5` 即可在当前 CAD 视口重绘并替换三维实体，无需反复重启 AutoCAD。 |
| 批量自动验证 (`PYBATCH` / `PYBATCH_RUN`) | 递归扫描目录下的 `.py` 脚本，批量生成轴测预览图并输出完整 Python 异常堆栈，支持命令行与 LISP 无人值守集成。 |
| Manifold 独立离线工作台 (`plant3d_manifold/`) | 基于 Python 3 + Manifold-3D 内核与 PySide6 对齐 Plant 3D 原生几何原语，支持脱离 AutoCAD 建模、45 度建筑斜短划线轴测标注，以及 `.acat`/`.pcat`/`.peqx`/SQLite 发布管理。 |
| WebAssembly 离线三维工作台 (`web/`) | 基于 Manifold-3D WASM 与 Three.js，使用零外部依赖的 Node.js 静态服务器，提供正交相机交互、中英双语界面以及纯实体/带标注双模 PNG 轴测出图。 |
| 594 个参数化构件脚本 (`pyscripts/`) | 覆盖管道管件、法兰、阀门、仪表、工艺设备、系统默认脚本及支吊架标准库（电力 CD/ZD 2010、化工 HG/T 21629），支持同目录 `.csv` 规格表自动发现。 |
| 双框架插件多版本兼容 | 单一项目同时面向 `net472`（AutoCAD Plant 3D 2019-2024）与 `net8.0-windows`（AutoCAD Plant 3D 2025-2027）编译，通过 `P3dPyPad.bundle` 自动加载。 |

## 架构概览

项目将共享的参数化构件脚本与三套运行前端解耦，三端统一消费 `pyscripts/` 资产目录：

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                 Shared Assets & Agent Skills (pyscripts/ , skills/)          │
│  ┌───────────────────────────────────┐   ┌────────────────────────────────┐  │
│  │ 594 Parametric Scripts            │   │ plant3d-python-cad-generator   │  │
│  │ custom_scripts / supports /       │   │ Dual-end Python 2.7 / 3.x      │  │
│  │ system_defaults + co-located CSV  │   │ modeling rules & templates     │  │
│  └─────────────────┬─────────────────┘   └───────────────┬────────────────┘  │
└────────────────────┼─────────────────────────────────────┼───────────────────┘
                     │                                     │
        ┌────────────┴──────────────────┬──────────────────┴────────────┐
        │                               │                               │
        ▼                               ▼                               ▼
┌───────────────────────────┐  ┌────────────────────────────┐  ┌──────────────────────────┐
│AutoCAD Plant 3D Plugin    │  │Manifold Desktop Workbench  │  │WebAssembly 3D Studio     │
│src/P3dPyPad/ (C# / WPF)   │  │plant3d_manifold (Py/Qt)    │  │web/ (Node.js / WASM)     │
├───────────────────────────┤  ├────────────────────────────┤  ├──────────────────────────┤
│Ribbon: PYPAD, PYBATCH,    │  │3-Column PySide6 Studio     │  │Zero-dep server.js &      │
│PYLANG, PYABOUT            │  │(Tree + Props + 3D View)    │  │sync_pyscripts.js mirror  │
│           │               │  │           │                │  │           │              │
│           ▼               │  │           ▼                │  │           ▼              │
│DEV_PROXY.py ─▶            │  │1:1 Primitives & CSG        │  │transpiler.js ─▶          │
│PnP3dACPAdapter.arx        │  │manifold3d (Mesh Kernel)    │  │manifold-3d (WASM)+Three  │
│           │               │  │           │                │  │           │              │
│           ▼               │  │           ▼                │  │           ▼              │
│Single Pad & Batch Runner  │  │Offscreen Render & Catalog  │  │Clean & Annotated PNG     │
│(AvalonEdit + CSV)         │  │(.acat/.pcat/.peqx/SQLite)  │  │Export + GitHub Pages     │
└───────────────────────────┘  └────────────────────────────┘  └──────────────────────────┘
```

## 开源构件脚本库与三维模型图鉴（594 套脚本 · 14,745 档规格）

P3dPyPad 在 [`pyscripts/`](./pyscripts/) 目录下共开源 **594** 个参数化构件脚本与 **434** 份同名 `.csv` 规格参数表（累计 **14,745** 档规格参数），全部通过 Manifold-3D 离屏三维实体渲染与 Plant 3D 目录解析校验。完整清单与全部分类图集见 [开源 594 个脚本全量图文清单（SCRIPTS.zh-CN.md）](./docs/SCRIPTS.zh-CN.md)。

| 全库脚本总数 | 同名 CSV 规格表 | 累计参数规格档数 | 化工自定义元件库 | 电力支吊架 CD/ZD 2010 | 化工支吊架 HG/T 21629 | Plant 3D 系统默认脚本 |
|---:|---:|---:|---:|---:|---:|---:|
| **594** | **434** | **14,745** | **192** 套 / 1,914 档 | **83** 套 / 8,337 档 | **159** 套 / 4,494 档 | **160** 套 |

![P3dPyPad 开源参数化构件脚本库总览](docs/images/scripts_showcase.png)

### 分类模型图集与量化清单

| 专业分类 | 脚本数 | 规格档数 | 代表覆盖内容 | 图文清单 |
|---|---:|---:|---|---|
| **01 法兰、盲板与垫片** (`01_flanges/`) | **28** | **381** | WN/SO/PL/SW/TH/LWN/LJ/夹套/绝缘/孔板法兰、8字盲板、插板、缠绕/齿形/PTFE 垫片 | [查看全部 28 套](./docs/SCRIPTS.zh-CN.md#11-法兰盲板与垫片-01_flanges-28) |
| **02 管道管件与支管台** (`02_pipe_fittings/`) | **30** | **878** | 长短半径弯头、3D/5D 煨弯、等径/异径三通四通、同心/偏心大小头、翻边短节、支管台 | [查看全部 30 套](./docs/SCRIPTS.zh-CN.md#12-管道管件与支管台-02_pipe_fittings-30) |
| **03 工业阀门与执行机构** (`03_valves/`) | **30** | **343** | 闸/截止/球/蝶/止回/旋塞/隔膜/夹管/安全/减压/疏水/角式调节阀（含 FL/SW/BW/TH 端型） | [查看全部 30 套](./docs/SCRIPTS.zh-CN.md#13-工业阀门-03_valves-30) |
| **04 过程自动化仪表** (`04_instruments/`) | **22** | **90** | 质量/电磁/涡街/孔板/文丘里流量计、雷达/磁翻板/浮筒液位计、压力/差压变送器、热电偶套管 | [查看全部 22 套](./docs/SCRIPTS.zh-CN.md#14-过程仪表-04_instruments-22) |
| **05 管道支吊架** (`05_supports/`) | **19** | **95** | 恒力/可变弹簧吊架、低温保冷管托、双柱门型架、导向滑动管鞋、U 型螺栓、膝形悬臂托架 | [查看全部 19 套](./docs/SCRIPTS.zh-CN.md#15-管道支吊架-05_supports-19) |
| **06 化工静/动工艺设备** (`06_equipment/`) | **39** | **39** | 立/卧式容器、塔盘塔器、AES/BEM/BES/BEU/BKU 换热器、管式炉、离心/计量泵、压缩机、人孔封头 | [查看全部 39 套](./docs/SCRIPTS.zh-CN.md#16-化工工艺设备-06_equipment-39) |
| **07 管道特种元件** (`07_specialty/`) | **24** | **88** | 膨胀节、呼吸阀、阻火器、爆破片、视镜、过滤器、消声器、喷射器、混合器、鹤管、取样器 | [查看全部 24 套](./docs/SCRIPTS.zh-CN.md#17-管道特种件-07_specialty-24) |
| **电力支吊架标准库** (`cd_zd2010/`) | **83** | **8,337** | 第 1~8 册：管部、中间连接件、根部结构、可变/恒力弹簧、动力荷载与辅助型钢 | [查看全部 83 套](./docs/SCRIPTS.zh-CN.md#2-电力行业支吊架标准库-cdzd-201083-个脚本) |
| **化工支吊架标准库** (`hgt_21629/`) | **159** | **4,494** | A~Y 全系列：刚性吊架、弹簧、预埋件、导向、耳轴、管鞋、保冷/高温支架、阻尼器 | [查看全部 159 套](./docs/SCRIPTS.zh-CN.md#3-化工行业支吊架标准库-hgt-21629159-个脚本) |
| **Plant 3D 原厂构件** (`vendor_py311.zip`) | **2,930** | **0** | 支吊架（56）、设备（8）、管件（1414）、阀门（1431）、仪表（21）——**以 zip 为唯一真源**，按需取用（见下节） | [保真度与校验](./skills/plant3d-python-cad-generator/references/api/09_vendor_zip_store.md) |

| 01 法兰、盲板与垫片 (28 套 / 381 档) | 02 管道管件与支管台 (30 套 / 878 档) |
|---|---|
| ![法兰、盲板与垫片 28 套模型图集](docs/images/scripts/custom_01_flanges.png) | ![管道管件与支管台 30 套模型图集](docs/images/scripts/custom_02_pipe_fittings.png) |

| 03 工业阀门 (30 套 / 343 档) | 04 过程仪表 (22 套 / 90 档) |
|---|---|
| ![工业阀门 30 套模型图集](docs/images/scripts/custom_03_valves.png) | ![过程仪表 22 套模型图集](docs/images/scripts/custom_04_instruments.png) |

| 05 管道支吊架 (19 套 / 95 档) | 06 化工工艺设备 (39 套 / 39 档) |
|---|---|
| ![管道支吊架 19 套模型图集](docs/images/scripts/custom_05_supports.png) | ![化工工艺设备 39 套模型图集](docs/images/scripts/custom_06_equipment.png) |

| 07 管道特种件 (24 套 / 88 档) | 电力支吊架标准库 CD/ZD 2010 (83 套 / 8,337 档) |
|---|---|
| ![管道特种件 24 套模型图集](docs/images/scripts/custom_07_specialty.png) | ![电力支吊架 CD/ZD 2010 模型图集](docs/images/scripts/05_supports_cd_zd2010.png) |

> 查看其余 242 套支吊架（HG/T 21629）与 160 套系统默认脚本合集大图，请打开 [开源 594 个脚本全量图文清单（SCRIPTS.zh-CN.md）](./docs/SCRIPTS.zh-CN.md)、[AutoCAD Plant 3D 2026 成品库安装使用说明](./docs/%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E(AutoCAD%20Plant%203D%202026).md) 或直接访问 [在线三维工作台](https://zly258.github.io/P3dPyPad/)。

## 使用示例

### AutoCAD Plant 3D 热更新 (`PYPAD`) 与 Manifold 离线工作台

在 AutoCAD Plant 3D 中按 `F5` 即时重绘三维实体，或在脱离 AutoCAD 的 Manifold 独立工作台中预览建模、输出带 45 度建筑斜短划线标注的轴测工程预览图：

| AutoCAD Plant 3D 热更新编辑器 (`PYPAD`) | Manifold 独立三维工作台 |
|---|---|
| ![AutoCAD Plant 3D 单件构件脚本测试器界面](docs/images/01_csharp_script_pad.png) | ![Manifold 独立桌面工作台与三维视口](docs/images/04_python_workbench.png) |

![Manifold 着色与边线轮廓轴测预览图](docs/images/05_exact_hlr_preview.png)

## 新人从这里开始（工程师 / 设计师）

> 不确定该用哪个入口？先看这一节，再往下读「快速安装」。

| 你是谁 | 想做什么 | 直接打开 |
|---|---|---|
| **工程师**（第一次用 / 日常） | 装一个插件安装包 → 打开 Plant 3D 点【一键部署】→ 选等级库、放设备 | [工程师使用手册](./docs/工程师使用手册.md) |
| **通用自定义扩展元件库 / 等级库** | `P3dPyPadCustom` 元件库与等级库的安装与使用（Plant 3D 2019–2027） | [使用说明（AutoCAD Plant 3D 2026）](./docs/%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E(AutoCAD%20Plant%203D%202026).md) |
| **找构件 / 查规格** | 594 个参数化构件脚本的分类图集、文件索引与 CSV 规格表 | [SCRIPTS.zh-CN.md](./docs/SCRIPTS.zh-CN.md) |
| **查版本改动** | 每个版本的发布说明与用户反馈修复记录 | [release-notes](./docs/release-notes/README.md) |
| **开发 / 回归** | Manifold → Plant 3D 2019 / 2026 三级自动回归流水线 | [自动回归测试](./docs/自动回归测试.md) |

新增两个面向使用者的工具脚本（**Windows PowerShell 5.1 即可运行**，无需 PowerShell 7，与下方仅用于打包的 `Publish-*.ps1` 不同）：

```powershell
# 1) 安装前先体检：输出可直接转发给同事/技术支持的诊断报告
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Doctor-P3dPyPad.ps1

# 2) 一键部署：先预演，确认无误后去掉 -DryRun 正式执行（CurrentUser 免管理员权限）
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-P3dPyPad.ps1 -DryRun
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-P3dPyPad.ps1 -Scope CurrentUser

# 3) 一条命令构建全部发布包（插件 + 桌面端 + 绿色便携 ZIP，含 SHA256 清单）
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer\Build-P3dPyPad.ps1
```

## 快速安装

首先克隆仓库：

```bash
# GitHub
git clone https://github.com/zly258/P3dPyPad.git
# Gitee（国内镜像）
git clone https://gitee.com/zhangly258/P3dPyPad.git
cd P3dPyPad
```

- GitHub 仓库：[https://github.com/zly258/P3dPyPad](https://github.com/zly258/P3dPyPad)
- Gitee 仓库：[https://gitee.com/zhangly258/P3dPyPad](https://gitee.com/zhangly258/P3dPyPad)

按需选择对应的运行环境：

### 1. WebAssembly 三维工作台（浏览器 / Node.js）

无需安装任何第三方 npm 包（`web/server.js` 仅依赖 Node.js 内置模块）。环境要求：Node.js 18+。

- 在线体验（免本地部署）：[https://zly258.github.io/P3dPyPad/](https://zly258.github.io/P3dPyPad/)

### 2. Manifold 离线桌面工作台（Python 3）

环境要求：Python 3.10+，需安装 `manifold3d`（纯 Python 轮子，`pip` 直接安装，无需 conda）。

```bash
pip install -r requirements.txt
```

[requirements.txt](./requirements.txt) 中的核心依赖为 `manifold3d>=3.0`、`numpy>=1.24.0`、`PySide6>=6.5.0`、`matplotlib>=3.7.0` 与 `Pillow>=9.5.0`。`manifold3d` 直接 `pip install manifold3d` 即可（约 1.2MB，无需 conda / OpenCASCADE）。
视口软件光栅器会优先使用可选的 `numba` 做 JIT 加速（大模型单帧约快 20~60 倍）；未安装时自动回退到纯 NumPy 路径，功能与画质完全一致。

### 3. AutoCAD Plant 3D 插件（Windows / .NET）

环境要求：Windows x64、AutoCAD Plant 3D 2019-2027 以及支持 `net472` / `net8.0-windows` 的 .NET SDK。

```powershell
dotnet build P3dPyPad.sln -c Release
```

编译 `src/P3dPyPad/P3dPyPad.csproj` 后会自动部署 `P3dPyPad.bundle` 至 `C:\Program Files\Autodesk\ApplicationPlugins\P3dPyPad.bundle`（如需跳过自动部署，可追加 `-p:SkipBundleDeploy=true`）。

如需通过 Inno Setup 构建 Windows 安装包：

```powershell
# 打包 AutoCAD 插件独立安装包
pwsh -File installer/Publish-PluginExe.ps1

# 打包 Manifold 独立工作台（绿色版 ZIP + 安装程序 EXE）
pwsh -File installer/Publish-PadExe.ps1

# 一键打包全量发布包（插件 + 工作台 + 7z/ZIP + Skills 与 CustomCatalog 扩展）
pwsh -File installer/Publish-AllRelease.ps1 -IncludeExtras
```

## 快速开始

### 启动 WebAssembly 三维工作台

在仓库根目录执行：

```bash
npm start
```

在浏览器打开 `http://127.0.0.1:3000/`，从 594 个构件脚本中选择任意构件（或通过关键字搜索过滤），修改 `@param` 参数或 Python 代码后按 `F5` 即可渲染三维 B-Rep 实体。

### 启动 Manifold 离线桌面工作台

```bash
# 打开完整的 pyscripts/ 构件目录树
python plant3d_manifold/main.py

# 或直接打开指定构件脚本
python plant3d_manifold/main.py pyscripts/custom_scripts/03_valves/VALVE_GATE_GBT12221.py
```

### 在 AutoCAD Plant 3D 中运行

部署 `P3dPyPad.bundle` 并启动 AutoCAD Plant 3D 后：

1. 在命令行输入 `PYPAD`（或点击 P3dPyPad Ribbon 面板按钮）。
2. 加载脚本（例如 `pyscripts/custom_scripts/03_valves/VALVE_GATE_GBT12221.py`）。
3. 按 `F5` 在当前图纸中即时生成或热更新三维构件实体。

## 命令参考

### AutoCAD Plant 3D 命令

| 命令 | 用途 |
|---|---|
| `PYPAD` | 打开单件构件脚本编辑器与热更新调试窗口。 |
| `PYBATCH` | 打开交互式批量测试器，递归校验目录下全部脚本。 |
| `PYBATCH_RUN` | 命令行与 LISP 无人值守批量测试入口。 |
| `PYLANG` | 切换插件界面语言（中文 / 英文）。 |
| `PYTRAYCONV` / `PYTRAYFLIP` | 桥架圆管一键转 `Sleeve(Custom)` 直段并重连端口 / 对称桥架弯通原地翻转 180°。 |
| `PYDUCTCONV` / `PYDUCTFLIP` | 通风风管库（`14_hvac` / `HVAC`）：圆管路径一键转矩形风管直段与管件 / 矩形弯头与偏心件原地翻转重连。 |
| `PYABOUT` | 查看插件版本与运行环境信息。 |

### 命令行、Web 与测试命令

| 命令 | 用途 |
|---|---|
| `npm start` | 启动本地 WebAssembly 三维工作台服务器（默认端口 `3000`，被占用时自动顺延）。 |
| `npm run sync --prefix web` | 将 `pyscripts/` 同步至 `web/public/pyscripts/` 并重建 `pyscripts_manifest.json`。 |
| `python plant3d_manifold/main.py [SCRIPT_OR_DIR]` | 启动 Manifold 桌面工作台并定位到默认目录或指定路径。 |
| `python plant3d_manifold/main.py --render-preview <SCRIPT> --output-dir <DIR>` | 通过 CLI 离屏渲染轴测预览图。 |
| `python -m unittest discover -s tests -p "test_*.py"` | 运行 Python 单元测试与沙箱兼容性回归套件。 |
| `python tests/test_all_supports.py` | 校验全量支吊架脚本的单连通 B-Rep 几何拓扑。 |
| `python tools/auto_validate/manifold_suite.py --output-dir <DIR>` | 全自动 Manifold 回归：真实建模、几何校验、逐脚本出图与失败报告。 |
| `python tools/auto_validate/plant3d_suite.py --year 2019\|2026 --output-dir <DIR>` | 全自动 Plant 3D 真机回归：拉起宿主、批量建模出图、异常堆栈回传、自动退出。 |
| `python tools/auto_validate/compare_suites.py --manifold <DIR> --p2019 <DIR> --p2026 <DIR> --output-dir <DIR>` | 三端（Manifold / Plant 3D 2019 / 2026）包围盒比对，抓退化件与跨版本尺寸不一致。 |

> 三级回归流水线的完整用法、产物与排障见 [自动回归测试](./docs/自动回归测试.md)。

## 配置与脚本规范

### 构建与运行环境变量

| 变量名 | 作用域 | 说明 |
|---|---|---|
| `CAD_LIB_2019` | MSBuild (`Directory.Build.props`) | 指定 AutoCAD 2019-2024 托管库目录（`accoremgd`、`acdbmgd`、`acmgd`、`AdWindows`）。 |
| `CAD_LIB_2026` | MSBuild (`Directory.Build.props`) | 指定 AutoCAD 2025-2027 (.NET 8.0) 托管库目录。 |
| `PLANT3D_LIB_2019` | MSBuild (`Directory.Build.props`) | 指定 Plant 3D 库目录（`PLNT3D`）。 |
| `PORT` | Web 工作台 (`web/server.js`) | 覆盖默认本地 HTTP 监听端口（默认 `3000`）。 |
| `PLANT3D_MANIFOLD_VENDOR_LIB` | Manifold 离线工作台 | 指定「原厂构件脚本源码包」`vendor_py311.zip` 的路径；默认使用内置 `plant3d_manifold/vendor_libs/vendor_py311.zip`（旧名 `PLANT3D_OCC_VENDOR_LIB` 仍兼容）。 |

### 原厂构件脚本的按需加载（与 Plant 3D 同构）

AutoCAD Plant 3D 把全部构件脚本放在 `ContentScripts/variants.zip` 里，运行时按
`import` 需求取用。Manifold 离线工作台采用同样的做法：

1. `plant3d_manifold/vendor_libs/vendor_py311.zip` —— 原厂 `varmain.*` / `aqa.*` 的
   **反编译源码**（保留完整包层级，按**原厂模块路径**存放），沙箱按需解压执行，
   不再每次现场反编译 `.pyc`；
2. 找不到源码包时自动回落到 `variants.zip` 现场反编译，行为不变；
3. 反编译失败（stub）的模块不进源码包，仍由回落路径用备用包补齐。

源码包里除公共库外，还收录了**全部 2930 个 A 级构件本体**（如
`varmain/arcsub/cpbdsub/cpbd.py`），并附 `components_manifest.json` 记录
stem → 模块路径 / 中文名 / 分类 / 原厂分组。`plant3d_manifold.catalog.vendor_store`
按需取用：

```python
from plant3d_manifold.catalog.vendor_store import get_vendor_store

store = get_vendor_store()
store.count()                      # 2930
store.categories()                 # [('01_支吊架_Supports', 56), ...]
store.source_for("cpbd")           # 取源码（内存，不落盘）
session, entry, shapes = store.run("cpbd")   # 直接从 zip 执行
```

> **`pyscripts/system_defaults/` 不再纳入版本库** —— 它只是 GUI 目录树用的
> **可再生缓存**，启动时从 zip 自动物化，删掉会自动重建。仓库里不再铺开
> 2930 个散文件。

```powershell
# 从 zip 取用并渲染某个原厂构件
python -m plant3d_manifold --vendor-component cpbd --output-dir out/

# 重建磁盘缓存（GUI 启动时也会自动做）
python tools\sync_system_defaults.py
```

重新生成源码包：

```powershell
# 从已提取的原厂脚本目录重建：2930 个 A 级构件本体 + 运行时依赖闭包
# （会重写 plant3d_manifold/vendor_libs/vendor_py311.zip）
python tools\build_vendor_component_zip.py --src "D:\植物3D原厂提取"

# 校验「源码包加载」与「现场反编译加载」几何一致
python tools\verify_vendor_zip_equivalence.py --root "D:\植物3D原厂提取\scripts" --limit 40

# 只测 A 级：逐个对比「从 zip 执行」与「从磁盘散文件执行」的结果
python tools\verify_vendor_zip_components.py --workers 8
```

### 反编译保真度：对拍原厂字节码

反编译源码能不能"完全对齐原厂"，不能靠肉眼判断。本仓库提供一条可量化的
校验链：把反编译出来的 `.py` 用 **Python 3.11** 重新编译，再与原厂 `variants.zip`
里的 `.pyc` 逐指令比对（跳转目标按指令序号归一，忽略 `EXTENDED_ARG`/`CACHE`）。

```powershell
# 需要一个 Python 3.11 解释器（官方安装或便携版均可，不要用 3.12，`dis` 指令表不同）
python tools\verify_vendor_bytecode.py --root "D:\植物3D原厂提取" `
  --py311 "C:\Python311\python.exe" --tiers A,C
```

当前结果（A 级 2930 + 依赖库 4319，共 7248 个模块）：

| 指标 | 数值 |
|------|------|
| 函数体与原厂字节码完全一致 | **7186 / 7248（99.1%）** |
| 存在差异（等价写法，语义相同） | 61 |
| 无法还原（模块内含 class 定义） | 1（`aqa/varmap/varindex.py`） |

为达成这个保真度，`plant3d_manifold/decompiler_py311.py` 做了这些引擎级修复：

1. **模块级 import 还原**：按原厂字节码生成 `from varmain.xxx import *`，不再
   注入 `import sys` / `reload` 兼容前导，模块级与原厂一致；
2. **关键字实参**：`f(a, D=1)` 还原成 `D=1` 而不是 `**{...}`；
3. **链式赋值**：`a = b = x` 还原成一条链式赋值；
4. **if/else 结构**：短路链（`if A or B:` / `if A and B:` / 混合）按 CFG 路径
   枚举还原成完整布尔表达式，并区分"嵌套 if"与"短路链"，避免分支被拍平；
5. **try/except、默认值元组、模块级 import 绑定**等早期修复。

运行时需要的兼容垫片（`activate()` / `group()` / `param()` 等宿主隐式名字）
改由 `plant3d_manifold/runner/sandbox.py` 在装载时注入，源码本身保持原厂原样。

A 级构件的回归（只跑 A 级，2930 个脚本）：

```powershell
python tools\batch_run_vendor_scripts.py --root "D:\植物3D原厂提取\scripts"
python tools\audit_vendor_geometry.py --root "D:\植物3D原厂提取" --workers 12
```

结果：**PASS 2928 / 2930（99.93%）**，几何体检异常 **0** 个。
剩余 2 个失败（`cpr5v_pofofofofof.py`、`cpr5y_pofofofofof.py`）经字节码对拍确认
其反编译源码与原厂**逐指令一致**，是原厂脚本自身默认参数为 `None` 所致。

同一批 A 级构件从 `vendor_py311.zip` 按需取用执行，结果与磁盘散文件**完全一致**
（2930 / 2930 逐个比对实体数、端口数与成败，100% 相同，PASS 2928 / 2930）：

```powershell
python tools\verify_vendor_zip_components.py --workers 8
```

### 双端脚本兼容规范

为保证脚本同时在 AutoCAD Plant 3D (Python 2.7/3.x) 与 Manifold 离线环境 (Python 3.x) 中稳定运行，请遵守以下约定：

1. 在每个脚本前 7 行声明 UTF-8 编码头：

```python
# -*- coding: utf-8 -*-
#coding=utf-8
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
```

2. `setLinearDimension` 严格传入 3 个位置参数 `(code, start_point, end_point)`，禁止使用关键字参数：

```python
s.setLinearDimension("L", (0.0, 0.0, -r_flange), (L, 0.0, -r_flange))
```

### GitHub Pages 自动部署

当推送到 `main` 分支并涉及 `web/**` 或 `.github/workflows/pages.yml` 变更时，[.github/workflows/pages.yml](./.github/workflows/pages.yml) 会自动将 `web/` 目录发布至 GitHub Pages。

## 相关文档与目录

| 主题 | 内容说明 | 链接 |
|---|---|---|
| 开源 594 个脚本全量图文清单 | 全部 594 个参数化构件脚本的分类合集大图、文件索引与 CSV 规格表清单 | [查看 SCRIPTS.zh-CN.md](./docs/SCRIPTS.zh-CN.md) |
| 参数化脚本生成技能 | 双端 Python 2.7/3.x 建模规则、API 参考与脚本模板 | [查看 SKILL.md](./skills/plant3d-python-cad-generator/SKILL.md) |
| C# 插件构建配置 | 多目标 .NET 编译路径、`CAD_LIB_*` 变量覆盖与输出目录定义 | [查看 Directory.Build.props](./Directory.Build.props) |
| AutoCAD 自动加载清单 | AutoCAD Plant 3D 2019-2027 Bundle 注册配置 | [查看 PackageContents.xml](./installer/PackageContents.xml) |
| WPF 视图离屏渲染工具 | 插件 WPF 界面检查与渲染辅助工具说明 | [查看 wpf_render README](./tools/wpf_render/README.md) |
| GitHub Pages 工作流 | WebAssembly 三维工作台静态站点 CI/CD 配置 | [查看 pages.yml](./.github/workflows/pages.yml) |

## 用户反馈与修复记录

以下整理自一线工程使用中的真实反馈与对应修复进展（按版本倒序）：

| 版本 | 反馈内容 | 修复与处理结果 | 状态 |
|---|---|---|---|
| **v1.7.0** | 需要按厂商样本新增卡套系列构件；独立 GUI 无法只刷预览图；预览图命名混乱（`_iso`/`_hd`/`_640` 混用）、存在半透明与锯齿 | 新增 SHXI-LOK 14 个构件（358 规格）；新增「只更新脚本预览图」按钮与 `preview_update` CLI；全库统一为 `<stem>_32/64/200/640.png` 四张（32/64/200 着色带边线、白底 RGB 无透明、超采样抗锯齿；640 为 HLR 消隐线+参数标注），删除 290 张 `_iso.png` 与 `_hd.png` 及 `previews/` 子目录；`CATALOG_INDEX.csv` 引用改 `_640.png`；SHXI CSV 统一 `PartNumber`+`DataSource` 并登记索引；`verify_catalog --strict` 0 错误；修复「创建新元件 → Plant 3D 参数化图形」看不到自定义脚本：不再手写 ScriptGroup/variants.map，注册改为 Editor.Command 同步执行 + 回读 variants.xml 验证，新增 `PYCHECK` 体检修复命令；SHXI 14 个 CSV 补齐 Material=SUS316L / SKEY / EndType=PL 等，重建元件库与等级库（SHXI 358 行）；Filter 组映射官方 Strainer 类；skills 预览规范同步四档 | 已实现 |
| **v1.6.7** | 4 个管件穿模（45°/90° 锻钢螺纹弯头、对焊偏心大小头、偏心异径短节）；立管类支吊架与母管方向垂直；部分设备接管端口偏移/被吞 | 修复 `SWAGE_NIPPLE_ECC` CONE 偏心 E 符号、螺纹弯头等径过渡球、偏心大小头内腔分段、删除 `ELBOW_90_LR` 多余端部切刀；15+2 个立管支架端口法向改 `(0,0,-1)`、`HG_F19` 斜管端口随轴、`ZD_213` 弯头支座端口落到端面；7 个设备接管端口回到端面（含 `ELLIPSOIDHEAD` 的 `A=` 参数误用修复）；新建等级库加阀门自动补 `Valve_PNP` 视图（工具选项板不再只剩 Pipe） | 已修复 |
| **v1.6.6** | 自建阀门元件库发布后：6 个阀门在 Spec Editor 点击即崩溃、零件特性/尺寸特性全空（仅气动法兰隔膜阀正常） | 修复 `model.py::_build_size`：`@param(ID=STRING)` 等 STRING 参数不再写入 `ContentGeometryParamDefinition`（此前写成未加引号的 `ID=...`，Spec Editor 解析失败）；新增 STRING 参数回归测试 | 已修复 |
| **v1.6.6** | 拆库后若等级库 `CatalogId` 指向不存在/旧单库，Spec Editor 整类阀门不显示 | 打包前新增 `validate_spec_catalog_links()` 门禁：校验等级库每个 CatalogId/CatalogPartFamilyId 在同包 CPak Common 中能对上 `.pcat`，否则中止打包 | 已修复 |
| **v1.6.5** | 一键部署后项目管理器中所有等级库（含用户自有等级库）被重复复制多次 | 彻底移除不自动去重的 `CreateSpecItemsFromSpecFolder()` 调用，挂载前双重检查 `PipingProject` 与 `PipingPart.xml / Project.xml` 并在挂载前自动备份 | 已修复 |
| **v1.6.5** | Spec Editor 打开等级表上部空白、元件库阀门缺失、右下角“缺少缩略图” | 补齐缺失的 `Valve_PNP` / `Support_PNP` 视图，清理 `BlindFlange_b'` 异常目录，补齐全部 290 个脚本的 640 HLR 标注图；经 Plant 3D 2026 原生 `PnP3dPartsRepository.dll` 实测全量正常加载 | 已修复 |
| **v1.6.5** | Spec Editor「新建元件 → Plant 3D 参数化图形」找不到自定义 Python 脚本元件 | 一键部署新增 `RegisterCustomScriptsMetadata()`，自动生成 `<ScriptName>.xml`、`ScriptGroup.xml`、`variants.map` 与缩略图（合并保留用户自有脚本） | 已修复 |
| **v1.6.5** | 覆盖安装旧版后点击 `PYROLLBACK` 还原回旧版文件而非清理干净 | 区分 P3dPyPad 自有资产与共享配置文件，覆盖升级后还原/卸载彻底清理自有目录与旧版残留，仅还原共享文件 | 已修复 |
| **v1.6.5** | 建议按原厂结构将元件库拆分为「管道管件库 + 阀门库」，PyGUI 补全入库关键字段并支持点击图标查看大图 | 拆分为 `P3dPyPad Pipes and Fittings Catalog.pcat` 与 `P3dPyPad Valves Catalog.pcat`（统一等级库分别引用）；PyGUI 补全 `FlangeThickness / FlangeStd / DesignStd / MaterialCode / PartCategory='Flanges'`；发布页支持点击图标弹出 640 大图预览 | 已实现 |
| **v1.6.4** | 对夹阀门端点类型填写为 `WAF`，Plant 3D 2026 默认连接配置未定义 `WAF` 导致无法连接 | 将对夹蝶阀/气动对夹蝶阀/对夹止回阀 CSV 与库数据统一改为标准 `WF`，并在解析器增加 `WAF/WAFER -> WF` 自动归一化 | 已修复 |
| **v1.6.4** | 使用 Plant 3D 2026 Spec Editor 打开 `P3dPyPadCustom.pcat` 时，阀门显示不完整（仅显示 7 个仪表调节阀） | 对齐 `.pcat` 的 17 列 `Valve` 物理表与 `PnPProperties`（`.pspc` 保持 23 列），并补齐全部 417 行 `ValveAlignment / ValveDetail / ValveBodyType` | 已修复 |
| **v1.6.4** | Plant 3D 2026 布管连接法兰/阀门仍提示找不到 `BoltSet` 螺栓组 | 将 `BoltSet.IsLugSet` 由 `NULL` 修正为 `0` 并补齐对夹/双头螺柱组 `IsLugSet=1`（共 546 行），同时补齐 `PartCategory='Fasteners'` 与整型 `NumberInSet` | 已修复 |
| **v1.6.4** | 独立 GUI 批量发布多个元件时 `_32 / _64 / _200` 缩略图全白（单个正常、多个失败、仅 `_640` 正常） | 离屏缩略图渲染默认改用纯 CPU 软件光栅器，消除无窗口子进程 OpenGL FBO 复用白屏；白屏检测增加外圈 6px 裁边防止 1px 黑边漏检 | 已修复 |
| **v1.6.4** | 希望卸载后能恢复到安装之前的状态，试用新版本时不影响原有工作环境 | 新增部署快照机制（`deploy_backup\manifest.tsv`）：卸载时自动还原被覆盖文件（含 `variants.map`）并清理新增脚本/设备/元件库；插件内新增 `PYROLLBACK`（还原部署）一键撤回 | 已实现 |
| **v1.6.3** | 工具选项板与 Spec Editor 中自定义元件缩略图不显示 | 随包附带并由一键部署自动拷贝 `P3dPyPadCustom\32\|64\|200\|640` 全套缩略图 | 已修复 |
| **v1.6.3** | 法兰与阀门连接提示缺少 `BoltSet`、Spec Editor 看不到自定义元件或残留旧库名 `ChemicalPlant170` | 等级库构建流程自动复制 `BoltSet`，清理 `ComponentDesignation='Custom'` 标记与旧库名残留，GUI 发布页默认优先选中 `.pcat` | 已修复 |
| **v1.6.2** | 一键部署后项目管理器出现两个相同的等级库 | 修正一键部署等级库重复挂载检测，避免重复添加 | 已修复 |
| **v1.6.2** | 独立 GUI 批量发布设备时 5 个脚本失败且日志中文乱码 | 为缺失基准端口的设备脚本补齐 `Ports="1"` 与 `setPoint`，并修正 `--publish-json` 子进程 UTF-8 日志编码 | 已修复 |
| **v1.6.2** | 大量自定义元件出 ISO 轴测图显示为通用方块 | 对照 Plant 3D 2026 `IsoSkeyAcadBlockMap.xml` 全量规范化 `ContentIsoSymbolDefinition`，全库方块归零 | 已修复 |
| **v1.6.1** | 一键部署注册设备报错（尽管模型外形正确）；新增设备缺少 640 标注图且部分 HLR 标注偏移过远 | 按标准 OPC 规范生成 `.peqx` 设备包；优化 HLR 标注距离与消隐逻辑并补全全部 75 台设备 `*_640.png` | 已修复 |

## 参与贡献

欢迎提交 Issue 与 Pull Request。提交前请完成以下检查：

1. 运行回归测试：`python -m unittest discover -s tests -p "test_*.py"`。
2. 如新增或修改了 `pyscripts/` 中的构件脚本，请运行 `npm run sync --prefix web` 同步 Web 端镜像与索引清单。
3. 遵循上述 Python 2.7 / 3.x 双端兼容规范，确保脚本在 AutoCAD Plant 3D 与 Manifold 离线环境下均能正常执行。

## 社区与支持

- GitHub Issues 与 Pull Requests：[https://github.com/zly258/P3dPyPad/issues](https://github.com/zly258/P3dPyPad/issues)
- Gitee Issues 与 Pull Requests：[https://gitee.com/zhangly258/P3dPyPad/issues](https://gitee.com/zhangly258/P3dPyPad/issues)
- GitHub 仓库：[https://github.com/zly258/P3dPyPad](https://github.com/zly258/P3dPyPad)
- Gitee 仓库：[https://gitee.com/zhangly258/P3dPyPad](https://gitee.com/zhangly258/P3dPyPad)
- 在线演示：[https://zly258.github.io/P3dPyPad/](https://zly258.github.io/P3dPyPad/)
- 作者：[zly258](https://github.com/zly258) / [Gitee](https://gitee.com/zhangly258)
- 赞助支持：[爱发电 (Afdian)](https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377)

## 启动提示、更新与赞助

- **下载渠道**：[GitHub Releases](https://github.com/zly258/P3dPyPad/releases)（主）｜ [Gitee 镜像](https://gitee.com/zhangly1403/P3dPyPad) ｜ [百度网盘（提取码 dnwm）](https://pan.baidu.com/s/{1iJSH0z4QNAA484NPdoNZqA}?pwd=dnwm)
- **问题反馈**：[zhangly1403@qq.com](mailto:zhangly1403@qq.com)
- **赞助支持**：支付宝扫码赞助（程序内「关于」窗口展示二维码）｜ [爱发电](https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377)
- **启动提示规则**：首次启动显示赞助提示，之后每 7 天最多一次；勾选「不再显示赞助提示」仅关闭赞助提示，更新提示仍会正常显示；可在「关于」窗口中重新开启自动提示，或点击「立即检查更新」手动检查；断网/超时静默跳过，仅请求 GitHub Release API，无遥测。

## 许可证

本项目基于 [GNU General Public License v3.0 (GPL-3.0)](./LICENSE) 开源发布。

<p align="center">
  <img src="./docs/images/app_icon.png" width="88" alt="P3dPyPad 应用图标">
</p>

<h1 align="center">P3dPyPad</h1>

<p align="center">面向 AutoCAD Plant 3D 2019-2027 的参数化构件设计、热更新调试、Manifold-3D 离线建模与 WebAssembly 三维工作台。</p>

<p align="center">
  <a href="./README.md">简体中文</a> | <a href="./README.en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/zly258/P3dPyPad/releases/latest"><img src="https://img.shields.io/github/v/release/zly258/P3dPyPad?style=flat-square&color=F59E0B&label=Release" alt="Latest Release"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-22C55E?style=flat-square" alt="License: GPL-3.0"></a>
  <img src="https://img.shields.io/badge/AutoCAD%20Plant%203D-2019--2027-4B5563?style=flat-square" alt="AutoCAD Plant 3D 2019-2027">
  <img src="https://img.shields.io/badge/.NET-4.7.2%20%7C%208.0-3776AB?style=flat-square" alt=".NET 4.7.2 / 8.0">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <a href="https://zly258.github.io/P3dPyPad/"><img src="https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-0891B2?style=flat-square" alt="Live Demo"></a>
</p>

P3dPyPad 是一套面向 AutoCAD Plant 3D 参数化 Python 构件开发的工程工具集：**594 个参数化构件脚本** + **C#/WPF 进程内插件** + **PySide6 离线三维工作台** + **WebAssembly 浏览器三维工作台**，三端共享同一套 `pyscripts/` 资产库。

## 核心亮点

| 特性 | 解决的问题 |
|---|---|
| 免重启热更新 (`PYPAD`) | 通过 `DEV_PROXY.py` 与 `PnP3dACPAdapter.arx`，按 `F5` 在当前 CAD 视口重绘并替换三维实体，无需重启 AutoCAD。 |
| 批量自动验证 (`PYBATCH` / `PYBATCH_RUN`) | 递归扫描目录批量生成轴测预览图，输出完整 Python 异常堆栈，支持命令行与 LISP 无人值守。 |
| Manifold 离线工作台 (`plant3d_manifold/`) | PySide6 + Manifold-3D，脱离 AutoCAD 建模，支持 45° 轴测标注与 `.acat` / `.pcat` / `.peqx` / SQLite 发布管理。 |
| WebAssembly 三维工作台 (`web/`) | Three.js + Manifold-3D WASM，零外部依赖 Node 静态服务器，中英双语、纯实体/带标注双模 PNG 出图。 |
| 594 个参数化构件脚本 (`pyscripts/`) | 覆盖管件、法兰、阀门、仪表、设备与支吊架标准库（CD/ZD 2010、HG/T 21629），同目录 `.csv` 规格表自动发现。 |
| 双框架多版本兼容 | 同时面向 `net472`（Plant 3D 2019-2024）与 `net8.0-windows`（2025-2027），通过 `P3dPyPad.bundle` 自动加载。 |

## 界面与效果

| AutoCAD Plant 3D 热更新编辑器 (`PYPAD`) | Manifold 独立三维工作台 |
|---|---|
| ![PYPAD 界面](./docs/images/01_csharp_script_pad.png) | ![Manifold 工作台](./docs/images/04_python_workbench.png) |

![Manifold 着色与边线轮廓轴测预览图](./docs/images/05_exact_hlr_preview.png)

## 架构概览

```mermaid
flowchart TB
    subgraph Shared["共享资产 (pyscripts/ · skills/)"]
        A["594 套参数化脚本 + 434 份 CSV 规格表"]
        B["plant3d-python-cad-generator 技能包"]
    end
    subgraph Frontends["三端运行前端"]
        C["AutoCAD Plant 3D 插件<br/>C# / WPF (net472 · net8)"]
        D["Manifold 离线工作台<br/>PySide6 + manifold3d"]
        E["WebAssembly 三维工作台<br/>Three.js + manifold-3d"]
    end
    A --> C
    A --> D
    A --> E
    B --> C
    C --> F["元件库 / 等级库 / 设备包<br/>.acat · .pcat · .pspc · .peqx"]
    D --> F
    E --> G["轴测 PNG / 静态站点"]
```

## 快速开始

| 入口 | 适用场景 | 安装方式 |
|---|---|---|
| **Plant 3D 插件（推荐）** | 在 AutoCAD Plant 3D 内使用构件、部署、批量测试 | 下载 `P3dPyPad-Plugin-Setup-v*.exe`，关闭 Plant 3D 后安装 |
| **Manifold 离线工作台** | 脱离 AutoCAD 建模、预览、发布 | 下载 `P3dPyPad-v*-Portable-x64.7z` 解压运行 |
| **WebAssembly 工作台** | 浏览器在线预览 | 打开 [GitHub Pages 在线演示](https://zly258.github.io/P3dPyPad/) |
| **源码运行** | 开发 / 调试 | `python -m plant3d_manifold.main` 或 `dotnet build src/P3dPyPad/P3dPyPad.csproj` |

**下载渠道**：[GitHub Releases](https://github.com/zly258/P3dPyPad/releases/latest)（主）｜ [百度网盘（提取码 `dnwm`）](https://pan.baidu.com/s/1iJSH0z4QNAA484NPdoNZqA?pwd=dnwm) ｜ [Gitee 镜像](https://gitee.com/zhangly1403/P3dPyPad)

**三步上手**：① 关闭 Plant 3D / Spec Editor → 安装安装包；② 打开工程 → Ribbon【参数化构件】→【一键部署】(`PYDEPLOY`)；③ 重启 Plant 3D / Spec Editor 即可使用。

## 常用命令

| 命令 | 作用 |
|---|---|
| `PYPAD` | 打开单件构件脚本测试器，`F5` 热更新当前视口实体 |
| `PYBATCH` / `PYBATCH_RUN` | 交互式 / 无人值守批量测试目录下全部脚本 |
| `PYDEPLOY` / `PYCHECK` / `PYROLLBACK` | 一键部署 / 体检修复 / 还原部署 |
| `PYLANG` / `PYABOUT` | 中英文切换 / 关于窗口 |
| `PYTRAYCONV` / `PYDUCTCONV` | 桥架 / 风管转换工具（详见命令文档） |

完整命令、环境变量与脚本规范见 [docs/COMMANDS.md](./docs/COMMANDS.md)、[docs/SCRIPT-GUIDE.md](./docs/SCRIPT-GUIDE.md)。

## 文档导航

| 主题 | 内容 | 链接 |
|---|---|---|
| 工程师使用手册 | 零基础安装、部署、故障排查 | [docs/工程师使用手册.md](./docs/工程师使用手册.md) |
| 594 个脚本全量图文清单 | 分类合集大图、文件索引与 CSV 规格表 | [docs/SCRIPTS.zh-CN.md](./docs/SCRIPTS.zh-CN.md) |
| 完整命令参考 | AutoCAD 命令、CLI、Web 与测试命令 | [docs/COMMANDS.md](./docs/COMMANDS.md) |
| 配置与脚本规范 | 环境变量、原厂构件按需加载、双端兼容规范 | [docs/SCRIPT-GUIDE.md](./docs/SCRIPT-GUIDE.md) |
| 用户反馈与修复记录 | 一线工程真实反馈与对应修复（按版本倒序） | [docs/FEEDBACK.md](./docs/FEEDBACK.md) |
| 版本更新日志 | 各版本发布说明 | [docs/release-notes/README.md](./docs/release-notes/README.md) |
| 自动回归测试 | Manifold → Plant 3D 三级回归流水线 | [docs/自动回归测试.md](./docs/自动回归测试.md) |
| 脚本生成技能包 | 双端 Python 2.7/3.x 建模规则与 API 参考 | [skills/.../SKILL.md](./skills/plant3d-python-cad-generator/SKILL.md) |

## 赞助支持

如果这个工具有用，欢迎赞助支持作者持续维护。**完全自愿，不影响任何功能。**

<p align="center">
  <img src="./docs/images/alipay_qr.png" width="150" alt="支付宝扫码赞助">
</p>
<p align="center"><b>支付宝扫码赞助</b> ｜ <a href="https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377">爱发电赞助</a></p>

- **问题反馈**：[zhangly1403@qq.com](mailto:zhangly1403@qq.com) ｜ [GitHub Issues](https://github.com/zly258/P3dPyPad/issues)
- **启动提示规则**：首次启动显示赞助提示，之后每 7 天最多一次；勾选「不再显示赞助提示」仅关闭赞助提示，更新提示仍会正常显示；可在「关于」窗口中重新开启或手动检查更新；仅请求 GitHub Release API，无遥测。

## 许可证

本项目基于 [GNU General Public License v3.0 (GPL-3.0)](./LICENSE) 开源发布。

Copyright (c) 2026 zhangly1403 · [zhangly1403@qq.com](mailto:zhangly1403@qq.com)

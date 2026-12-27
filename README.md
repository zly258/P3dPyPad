<p align="center">
  <img src="./docs/images/app_icon.png" width="88" alt="P3dPyPad 应用图标">
</p>

<h1 align="center">P3dPyPad</h1>

<p align="center">围绕 AutoCAD Plant 3D 参数化建库的全流程开源方案：以 AI 技能包（Skills）驱动脚本生成为核心，配套免重启热更新、独立 Python 三维外形复刻、WebAssembly 在线预览、一键部署发布与回滚管理，同时攻克槽式电缆桥架矩形直段转换难题，内置 594 个构件脚本即拿即用。</p>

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

**想给 AutoCAD Plant 3D 建库，却卡在写参数化脚本难、调试反复重启、打包发布繁琐？**

P3dPyPad 把整条建库链路打通：**核心是 AI 驱动的 `plant3d-python-cad-generator` 技能包（Skills）**——给尺寸表、图纸或一句话描述，AI 就能按真机规范直接写出可运行的参数化脚本与成套资产；再配上**免重启热更新**、**独立 Python 三维外形复刻**与**一键管理发布**，彻底解决「想建库但建库难」的问题。仓库同时自带 **594 个开源参数化构件脚本**，开箱即用。

## 核心优势

- **AI Skills 驱动（最大特点）**：省时省力、效果好。无需从头啃完复杂的 Plant 3D Python API，AI 直接按规则、母版和防坑门禁生成规范脚本、尺寸表与四档预览图。
- **免重启热更新**：在 Plant 3D 内按 `F5` 即可重绘并替换当前视口三维实体，改代码不用反复重启 AutoCAD。
- **独立 Python 三维外形复刻**：脱离 AutoCAD 也能在本地工作台或浏览器实时建模、核验外形并输出标准预览图。
- **一键管理与发布**：`PYDEPLOY` 自动同步脚本、生成 `.peqx` 设备模板、部署 `.acat/.pcat/.pspc/.pspx` 并重建注册表，支持体检修复、无损回滚与旧版残留安全清理。
- **594 个开源构件即拿即用**：覆盖法兰、管件、阀门、仪表、支吊架、设备与槽式电缆桥架，附带配套规格表/尺寸表，直接复用或二次改造。
- **攻克电缆桥架矩形直段难题**：针对 Plant 3D 原生 `PLANTPIPEADD` 直段只能生成圆管的限制，提供独立 `P3dPyPadCableTray` 等级库与 `PYTRAYCONV` / `PYTRAYFLIP` 工具，框选连续管道与弯通即可一键转为矩形桥架并原地复用连接器，消除断开与水滴标记。

## 从需求到可用库：四步闭环

```mermaid
flowchart TB
    subgraph AI["1. AI 技能驱动 (核心)"]
        A["尺寸表 / 图纸 / 自然语言描述"]
        B["plant3d-python-cad-generator Skills"]
        A --> B
    end
    subgraph Assets["2. 共享资产库 (pyscripts/)"]
        C["594 个参数化脚本 + 434 份规格表<br/>四档预览图 (_32/_64/_200/_640)"]
    end
    subgraph Tools["3. 三端调试与复刻"]
        D["Plant 3D 插件 (C#/WPF)<br/>免重启热更新 · 批量测试"]
        E["独立 Python 三维工作台<br/>PySide6 + manifold3d"]
        F["WebAssembly 浏览器工作台<br/>Three.js + manifold-3d"]
    end
    subgraph Publish["4. 管理与发布"]
        G["PYDEPLOY 一键部署 / 体检 / 回滚<br/>.acat · .pcat · .pspc · .peqx"]
    end
    B --> C
    C --> D
    C --> E
    C --> F
    D --> G
    E --> G
```

## 核心亮点展开

### 1. AI 技能包：`plant3d-python-cad-generator`（最大特点）

过去编写一个能稳定入库的 Plant 3D 构件，要同时掌握图元 API、布尔顺序、端口方向、握点标注、装饰器元数据、规格表格式、四档缩略图和数据库注册结构，耗时长且极易踩坑。

本仓库的 [Skills 技能包](./skills/plant3d-python-cad-generator/SKILL.md) 把这些实战经验固化为 AI 可直接执行的规则、参考手册与交付脚本：

- **AI 驱动，省时省力**：输入尺寸表、图纸或自然语言需求，AI 按白名单原生 API 编写双端兼容脚本，把原本数小时到数天的开发压缩为几分钟。
- **规范输出，效果好**：每个构件默认交付同名 `6 件套`——`NAME.py`、`NAME.csv`（规格表/尺寸表）以及 `_32/_64/_200/_640.png` 四档白底轴测与消隐标注图，命名与入口函数严格一致。
- **按需自动建库**：需要成套元件库或等级库时，按规范直接生成并校验 `.pcat/.acat`、`.pspc/.pspx`、同名缩略图目录与 `manifest.json`。
- **真机防坑门禁**：内置几何完整性硬规则（禁止把保留零件当布尔刀具、强制连接面与尺寸一致、严格区分离线通过与真机验证），大幅降低“离线能跑、真机残缺”的返工率。

### 2. 免重启热更新（`PYPAD` / `PYBATCH`）

- **单件热更新 (`PYPAD`)**：通过 `DEV_PROXY.py` 与 `PnP3dACPAdapter.arx`，改完脚本按 `F5` 直接在当前 CAD 视口重绘替换三维实体，无需重启 AutoCAD。
- **批量验证 (`PYBATCH` / `PYBATCH_RUN`)**：递归扫描目录批量建模、生成预览图并输出完整 Python 异常堆栈，支持交互式与无人值守流水线。

### 3. 独立 Python 三维外形复刻与 Web 预览

- **Manifold 离线工作台 (`plant3d_manifold/`)**：基于 PySide6 + Manifold-3D，无需打开 AutoCAD 即可复刻构件三维外形、生成 45° 轴测与消隐标注图，并直接管理 `.acat` / `.pcat` / `.peqx` / SQLite 库发布。
- **WebAssembly 三维工作台 (`web/`)**：Three.js + Manifold-3D WASM，零外部依赖静态服务，打开浏览器即可预览并导出纯实体/带标注 PNG。

### 4. 一键管理、安全清理与多版本兼容

- **一键部署 (`PYDEPLOY`)**：自动同步脚本与四档预览图、生成 `.peqx` 设备模板、拷贝扩展元件库与等级库并重建注册表。
- **安全清理与回滚 (`PYROLLBACK`)**：安装器与一键部署均按清单差集清理旧版已删除或错位的受管文件，不触碰用户自建脚本；配合快照机制支持无损还原。
- **多版本兼容**：同时编译 `net472`（Plant 3D 2019-2024）与 `net8.0-windows`（2025-2027），通过标准 `P3dPyPad.bundle` 自动加载。

### 5. 槽式电缆桥架转换与翻转（`PYTRAYCONV` / `PYTRAYFLIP`）

AutoCAD Plant 3D 原生布管 `PLANTPIPEADD` 对直段硬编码生成 `AcDbTube` 圆管，做槽式电缆桥架一直很不顺手。P3dPyPad 提供完整解决方案：

- **独立桥架等级库 (`P3dPyPadCableTray`)**：依据 T/CECS 31-2017 / JB/T 10216 体系，内置矩形直段及水平/垂直弯通、三通、四通与变径。
- **一键批量转换 (`PYTRAYCONV`)**：先用圆管布设路径，再框选整段连续管道与弯通，按拓扑顺序自动替换为 `Sleeve(Custom)` 矩形桥架直段并原地复用原有 `Connector` 连接器，消除断开与水滴标记（`ESC` 退出连续循环）。
- **弯通智能翻转 (`PYTRAYFLIP`)**：绕端口法向角平分轴原地翻转 180°，内置相邻构件朝向预判防误翻。

## 界面与效果

| AutoCAD Plant 3D 免重启热更新 (`PYPAD`) | 独立 Python 三维工作台 (`plant3d_manifold`) |
|---|---|
| ![PYPAD 界面](./docs/images/01_csharp_script_pad.png) | ![Manifold 工作台](./docs/images/04_python_workbench.png) |

![Manifold 着色与边线轮廓轴测预览图](./docs/images/05_exact_hlr_preview.png)

## 快速开始

| 入口 | 适用场景 | 安装与使用 |
|---|---|---|
| **Plant 3D 插件（推荐）** | 在 AutoCAD Plant 3D 2019-2027 内热更新、批测、一键部署 | 下载 `P3dPyPad-Plugin-Setup-v*.exe`，关闭 Plant 3D 后安装 |
| **独立 Python 三维工作台** | 脱离 AutoCAD 复刻外形、出预览图、发布管理库 | 下载 `P3dPyPad-v*-Portable-x64.7z` 解压运行 |
| **WebAssembly 工作台** | 免安装浏览器在线预览 | 打开 [GitHub Pages 在线演示](https://zly258.github.io/P3dPyPad/) |
| **AI 技能包（Skills）** | 配合支持 Skill 的 AI 助手快速生成新构件 | 引用 [skills/plant3d-python-cad-generator](./skills/plant3d-python-cad-generator/SKILL.md) |
| **源码运行** | 开发与调试 | `python -m plant3d_manifold.main` 或 `dotnet build src/P3dPyPad/P3dPyPad.csproj` |

**下载渠道**：[GitHub Releases](https://github.com/zly258/P3dPyPad/releases/latest)（主）｜ [百度网盘（提取码 `dnwm`）](https://pan.baidu.com/s/1iJSH0z4QNAA484NPdoNZqA?pwd=dnwm) ｜ [Gitee 镜像](https://gitee.com/zhangly258/P3dPyPad)

**三步上手**：
1. 关闭 AutoCAD Plant 3D / Spec Editor，运行 `P3dPyPad-Plugin-Setup-v*.exe` 完成安装；
2. 打开工程 → Ribbon【参数化构件】→【一键部署】（`PYDEPLOY`）；
3. 重启 Plant 3D / Spec Editor 即可使用内置构件与等级库，或用 `PYPAD` 热更新调试新脚本。

## 常用命令

| 命令 | 作用 |
|---|---|
| `PYPAD` | 打开单件构件脚本测试器，`F5` 免重启热更新当前视口实体 |
| `PYBATCH` / `PYBATCH_RUN` | 交互式 / 无人值守批量测试目录下全部脚本并输出异常堆栈 |
| `PYDEPLOY` / `PYCHECK` / `PYROLLBACK` | 一键部署 / 体检修复 / 快照无损还原 |
| `PYLANG` / `PYABOUT` | 中英文切换 / 关于与更新检查 |
| `PYTRAYCONV` / `PYTRAYFLIP` | 连续圆管/弯通一键转矩形桥架并复用连接器 / 弯通智能翻转防误翻 |

完整命令、环境变量与脚本规范见 [docs/COMMANDS.md](./docs/COMMANDS.md)、[docs/SCRIPT-GUIDE.md](./docs/SCRIPT-GUIDE.md)。

## 文档导航

| 主题 | 内容 | 链接 |
|---|---|---|
| AI 技能包 (Skills) | 规则、API 手册、6 类参考母版与交付脚本 | [skills/.../SKILL.md](./skills/plant3d-python-cad-generator/SKILL.md) |
| 工程师使用手册 | 零基础安装、部署、故障排查 | [docs/工程师使用手册.md](./docs/工程师使用手册.md) |
| 594 个脚本全量图文清单 | 分类合集大图、文件索引与规格表/尺寸表 | [docs/SCRIPTS.zh-CN.md](./docs/SCRIPTS.zh-CN.md) |
| 完整命令参考 | AutoCAD 命令、CLI、Web 与测试命令 | [docs/COMMANDS.md](./docs/COMMANDS.md) |
| 配置与脚本规范 | 环境变量、双端脚本兼容规范与部署说明 | [docs/SCRIPT-GUIDE.md](./docs/SCRIPT-GUIDE.md) |
| 用户反馈与修复记录 | 一线工程真实反馈与对应修复 | [docs/FEEDBACK.md](./docs/FEEDBACK.md) |
| 版本更新日志 | 各版本发布说明 | [docs/release-notes/README.md](./docs/release-notes/README.md) |
| 自动回归测试 | Manifold → Plant 3D 回归流水线 | [docs/自动回归测试.md](./docs/自动回归测试.md) |

## 赞助支持

如果这个工具帮你省下了建库和调试时间，欢迎自愿赞助支持持续维护（**不影响任何功能**）。

<p align="center">
  <img src="./docs/images/alipay_qr.png" width="150" alt="支付宝扫码赞助">
</p>
<p align="center"><b>支付宝扫码赞助</b> ｜ <a href="https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377">爱发电赞助</a></p>

- **问题反馈**：[zhangly1403@qq.com](mailto:zhangly1403@qq.com) ｜ [GitHub Issues](https://github.com/zly258/P3dPyPad/issues)
- **启动提示规则**：首次启动显示赞助提示，之后每 7 天最多一次；勾选「不再显示赞助提示」仅关闭赞助提示，更新提示仍会正常显示；可在「关于」窗口中重新开启或手动检查更新；仅请求 GitHub Release API，无遥测。

## 许可证

本项目基于 [GNU General Public License v3.0 (GPL-3.0)](./LICENSE) 开源发布。

Copyright (c) 2026 zhangly1403 · [zhangly1403@qq.com](mailto:zhangly1403@qq.com)

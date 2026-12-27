<h1 align="center">P3dPyPad</h1>

<p align="center"><b>AutoCAD Plant 3D 参数化构件开发与建库工具</b><br>Open-source Plant 3D component authoring toolkit</p>

<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

<p align="center">
<a href="https://github.com/zly258/P3dPyPad/releases/latest"><img src="https://img.shields.io/badge/Download-Windows-176c82?style=for-the-badge" alt="Windows Downloads"></a>
<a href="https://zly258.github.io/P3dPyPad/"><img src="https://img.shields.io/badge/Try-Web%20Workbench-3b8791?style=for-the-badge" alt="Online Workbench"></a>
<a href="./skills/plant3d-python-cad-generator/SKILL.md"><img src="https://img.shields.io/badge/AI-Skills-546b85?style=for-the-badge" alt="AI Skills"></a>
<a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-60717f?style=for-the-badge" alt="GPL-3.0"></a>
</p>

![P3dPyPad: actual script authoring UI, component previews and publishing interface](./docs/images/social-preview.png)

Plant 3D 的参数化脚本调试需要反复注册、重启软件，还要手工维护尺寸表和缩略图。P3dPyPad 将 **脚本生成、F5 热更新、离线几何预览和元件库部署** 放在同一条工作流里。

## 选择适合你的入口

| 工具 | 适合谁 | 如何开始 |
|---|---|---|
| Plant 3D 插件 | 在真机中调试、替换和部署构件 | [下载安装程序](https://github.com/zly258/P3dPyPad/releases/latest)，关闭 Plant 3D 后安装；运行 `PYPAD`，F5 重建 |
| 独立 Python 工作台 | 不启动 AutoCAD 也可检查外形、生成预览、管理目录 | [下载便携版](https://github.com/zly258/P3dPyPad/releases/latest)，解压运行 |
| AI Skills | 依据尺寸表、图纸或描述生成参数化脚本及同名交付资产 | [Skills 文档](./skills/plant3d-python-cad-generator/SKILL.md)；任何能读取技能文件并运行所需工具的 Agent 均可按规范使用 |
| 浏览器工作台 | 快速试用离线几何的在线版本 | [打开在线演示](https://zly258.github.io/P3dPyPad/) |

**注意**：插件需要相应版本的 AutoCAD Plant 3D；独立工作台和浏览器是离线几何复刻，不等于 Plant 3D 原生 ACIS 实体验证。AI 生成的脚本仍须按目标版本做真实尺寸、端口、布尔结果及真机检查。

## 真实界面与开源构件

| Plant 3D 单脚本编辑器 | 独立 Python 三维工作台 |
|---|---|
| ![脚本编辑与F5运行](./docs/images/01_csharp_script_pad_en.png) | ![独立工作台](./docs/images/04_python_workbench_en.png) |

![仓库中的阀门、支架、压缩机、过滤机和泵的样本预览](./docs/images/project-models.png)

上图采用仓库原有真实界面截图及公开脚本预览，不是重新绘制的产品效果图。可浏览 [当前自定义脚本](./pyscripts/custom_scripts/) 与 [当前支吊架脚本](./pyscripts/supports/)；每个构件应结合对应规格表及真机结果使用。原有型录文档属于历史快照，不能直接作为最新品类数量或全部兼容性的证明。

## 从需求到可用库：四步闭环

```mermaid
flowchart TB
    subgraph AI["1. AI 技能驱动 (核心)"]
        A["尺寸表 / 图纸 / 自然语言描述"]
        B["plant3d-python-cad-generator Skills"]
        A --> B
    end
    subgraph Assets["2. 共享资产库 (pyscripts/)"]
        C["公开参数化脚本 + 配套规格表<br/>四档预览图 (_32/_64/_200/_640)"]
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

- **AI 驱动，省时省力**：输入尺寸表、图纸或自然语言需求，AI 按白名单原生 API 编写双端兼容脚本，减少重复编写与查阅 API 的时间。
- **规范输出，效果好**：每个构件默认交付同名 `6 件套`——`NAME.py`、`NAME.csv`（规格表/尺寸表）以及 `_32/_64/_200/_640.png` 四档白底轴测与消隐标注图，命名与入口函数严格一致。
- **按需自动建库**：需要成套元件库或等级库时，按规范直接生成并校验 `.pcat/.acat`、`.pspc/.pspx`、同名缩略图目录与 `manifest.json`。
- **真机防坑门禁**：内置几何完整性硬规则（禁止把保留零件当布尔刀具、强制连接面与尺寸一致、严格区分离线通过与真机验证），有助于发现离线与真机的兼容差异。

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

## 更多效果（离线预览）

| AutoCAD Plant 3D 免重启热更新 (`PYPAD`) | 独立 Python 三维工作台 (`plant3d_manifold`) |
|---|---|
| ![PYPAD 界面](./docs/images/01_csharp_script_pad.png) | ![Manifold 工作台](./docs/images/04_python_workbench.png) |

![Manifold 着色与边线轮廓轴测预览图](./docs/images/05_exact_hlr_preview.png)

## 完整安装、源码与下载渠道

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
| 历史脚本型录与图文清单 | 分类合集大图、文件索引与规格表/尺寸表 | [docs/SCRIPTS.zh-CN.md](./docs/SCRIPTS.zh-CN.md) |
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

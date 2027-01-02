<h1 align="center">P3dPyPad</h1>

<p align="center"><b>不会编程也能开始创建 Plant 3D 参数化构件：AI Skills 从图纸、样本和尺寸表生成脚本、规格表与预览图，支持 F5 热更新、离线验证、元件库及等级库构建和部署。</b></p>

<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

<p align="center">
<a href="https://github.com/zly258/P3dPyPad/releases/latest"><img src="https://img.shields.io/badge/Download-Windows-176c82?style=for-the-badge" alt="Windows Downloads"></a>
<a href="https://zly258.github.io/P3dPyPad/"><img src="https://img.shields.io/badge/Try-Web%20Workbench-3b8791?style=for-the-badge" alt="Online Workbench"></a>
<a href="./skills/plant3d-python-cad-generator/SKILL.md"><img src="https://img.shields.io/badge/AI-Skills-546b85?style=for-the-badge" alt="AI Skills"></a>
<a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-60717f?style=for-the-badge" alt="GPL-3.0"></a>
</p>

<p align="center"><a href="./docs/images/social-preview-zh.png"><img src="./docs/images/social-preview-zh.png" width="820" alt="P3dPyPad 参数化工业构件实际离线渲染"></a></p>

<p align="center"><b><a href="./docs/QUICKSTART.md">10 分钟快速上手</a></b></p>

**从厂家样本到可用元件库，不必先学会 Python。** 提供图纸、尺寸表或自然语言需求，配合支持 Skills 的 AI Agent 即可按规则生成参数化 Python 脚本、规格 CSV 和四档缩略图。再用 Plant 3D 插件 F5 免重启调试，或用独立 Manifold 工作台离线核对外形与端口，按需构建 `.pcat`/`.acat` 元件库及 `.pspc` 等级库并部署。它让工程师把精力放在尺寸、规格和工程质量上，而不是反复编程、注册和手工整理资产。AI 负责辅助生成，工程人员仍需核验数据和真机结果。

> [!WARNING]
> **v1.9.4 库重构风险提示与项目定位说明**：自 v1.9.4 起，公开元件库与等级库已全面梳理重构为 11 个元件库 / 17 套等级库（拆分/合并并调整了部分库名与结构）。升级或执行 `PYDEPLOY` 前请务必自行备份现有项目、`Piping.dcf`、`Spec Sheets\` 及自定义脚本；`PYDEPLOY` 内置默认不勾选的「归档废弃旧库到备份目录（默认不删）」选项（若旧库被占用将在下次启动 Plant 3D 时安全归档至 `%LOCALAPPDATA%\P3dPyPad\deploy_backup\obsolete_libs\`）。本项目的初衷是降低参数化难度而非维护库，后续不再增加新库，继续维护和修复插件本身功能。

## 选择适合你的入口

| 工具 | 适合谁 | 如何开始 |
|---|---|---|
| Plant 3D 插件 | 在真机中调试、替换和部署构件 | [下载安装程序](https://github.com/zly258/P3dPyPad/releases/latest)，关闭 Plant 3D 后安装；运行 `PYPAD`，F5 重建 |
| 独立 Python 工作台 | 不启动 AutoCAD 也可检查外形、生成预览、管理目录 | [下载便携版](https://github.com/zly258/P3dPyPad/releases/latest)，解压运行 |
| AI Skills | 依据尺寸表、图纸或描述生成参数化脚本，或生成并校验 Web 积木 `.p3d.json` | [Python 脚本技能](./skills/plant3d-python-cad-generator/SKILL.md) ｜ [积木 JSON 技能](./skills/plant3d-block-json/SKILL.md) |
| 浏览器工作台 | 免安装在线**节点搭积木建模**、3D 测量、639 个案例预览与一键导出 `.py` | [打开 Plant 3D 仿真工作台](https://zly258.github.io/P3dPyPad/) |

**注意**：插件需要相应版本的 AutoCAD Plant 3D；独立工作台和浏览器是离线几何复刻，不等于 Plant 3D 原生 ACIS 实体验证。AI 生成的脚本仍须按目标版本做真实尺寸、端口、布尔结果及真机检查。

## 精选精细建模效果

不再堆叠大量简化外形，以下精选四个模型，重点展示开孔、散热筋、法兰、紧固件、弹簧、分体夹具等真实几何细节。全部由 P3dPyPad Manifold 后端实际运行参数化脚本渲染，非 AI 效果图。

| 明杆闸阀 | 卧式离心泵组 |
|---|---|
| [<img src="./docs/images/readme-preview/SHOWCASE_GATE_VALVE.png" width="350" alt="带孔法兰、明杆及手轮的闸阀">](./docs/showcase/detailed/SHOWCASE_GATE_VALVE.png) | [<img src="./docs/images/readme-preview/SHOWCASE_PUMP_SKID.png" width="350" alt="带散热筋、电机和法兰的泵组">](./docs/showcase/detailed/SHOWCASE_PUMP_SKID.png) |
| 法兰真实开孔、流道、明杆、辐条手轮与阀盖紧固件。 | 电机散热筋、接线盒、联轴器护罩、接管法兰和钢结构底座。 |
| [示例脚本](./docs/showcase/detailed/SHOWCASE_GATE_VALVE.py) | [示例脚本](./docs/showcase/detailed/SHOWCASE_PUMP_SKID.py) |

| 双抱箍管托 | 开放式弹簧安全阀 |
|---|---|
| [<img src="./docs/images/readme-preview/SHOWCASE_PIPE_SUPPORT.png" width="350" alt="分体抱箍、六角紧固件和开孔底座">](./docs/showcase/detailed/SHOWCASE_PIPE_SUPPORT.png) | [<img src="./docs/images/readme-preview/VALVE_SAFETY_HG20592_PN16_B.png" width="350" alt="带法兰孔与开放式弹簧的安全阀">](./docs/showcase/detailed/VALVE_SAFETY_HG20592_PN16_B.png) |
| 分体抱箍、六角螺栓螺母及底板开孔；三种管径沿 X 轴的主管包络检测零干涉。 | 仓库已有模型，展示真实法兰孔、开放式弹簧和阀帽。 |
| [示例脚本](./docs/showcase/detailed/SHOWCASE_PIPE_SUPPORT.py) | [已有安全阀脚本](./pyscripts/custom_scripts/03_valves/VALVE_SAFETY_HG20592_PN16_B.py) |

[模型复现、源脚本及验证报告](./docs/showcase/detailed/README.md) · [完整参数化脚本](./pyscripts/custom_scripts/) · [支吊架脚本库](./pyscripts/supports/)。

8 组 Manifold 离线测试通过实体有效性及端口数量检查。三个新增展示模型采用示意参数，不是厂家精确尺寸或可直接入库的生产元件，尚未做 Plant 3D 原生真机验收。

## 真实操作界面

**Plant 3D 插件：** 编辑脚本、设置参数、F5 免重启重建。

<p align="center"><a href="./docs/images/01_csharp_script_pad.png"><img src="./docs/images/01_csharp_script_pad.png" width="760" alt="Plant 3D 单脚本编辑器"></a></p>

**独立工作台：** 设备模板批量发布与管理界面。

<p align="center"><a href="./docs/images/07_publish_equipment.png"><img src="./docs/images/07_publish_equipment.png" width="760" alt="独立工作台设备发布界面"></a></p>

离线预览验证的是几何外形，不代表已完成 Plant 3D 原生 ACIS 实体兼容性及尺寸验收。

## 从需求到可用库：四步闭环

```mermaid
flowchart TB
    Req["样本、图纸或描述"]
    AI["Plant 3D AI Skills"]
    Assets["脚本、CSV 与缩略图"]
    Plugin["Plant 3D 插件 / F5"]
    Preview["Python / WebAssembly 预览"]
    Deploy["元件库 / 等级库部署"]
    Req --> AI
    AI --> Assets
    Assets --> Plugin
    Assets --> Preview
    Plugin --> Deploy
    Preview --> Deploy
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

### 6. Web 可视化积木建模工作台（免安装浏览器端）

打开 [Plant 3D 仿真工作台](https://zly258.github.io/P3dPyPad/) 即可在浏览器中直接进行参数化建模（Manifold-3D WASM + Three.js，无需安装 AutoCAD 或本地 Python）：

- **三种工作模式**：
  - **积木搭建（默认）**：内置 11 大分组 / **43 类图元**与 **32 套 `.p3d.json` 模板**（法兰、弯头、三通、异径管、封头、阀门、支吊架、容器过渡件），拖拽连线后按 `F5` 实时渲染，支持一键导出兼容 Plant 3D 的 `.py` 脚本。
  - **案例预览**：按中文分类浏览 **639 个纯参数化构件脚本**（自动排除 `p3d_cad_ext` 公共库与测试脚本），点击即看三维外形。
  - **代码测试**：直接在线编写与调试 Python 构件代码。
- **高效建模与防误操作**：
  - **节点快速定位（`定位` / `Ctrl+F`）**：按 ID、变量名、中文名、API 或参数值模糊检索并居中高亮闪烁。
  - **紧凑参数表与引用安全**：`@param` 默认单行展示且折叠键置于最左侧防误删；参数改名按独立标识符级联同步全部表达式与标注（支持单步撤销）；被引用参数阻止删除并列出可点击的定位胶囊。
  - **三维测量**：支持按「端口 > 顶点 > 表面」优先级吸附测距。
- **配套 AI 积木技能（`plant3d-block-json`）**：独立于 `plant3d-python-cad-generator`，支持通过 Node 无头脚本直接复用仓库 `validator.js` / `codegen.js` / `kernel.js` 做全链路校验：
  ```bash
  node skills/plant3d-block-json/scripts/validate_block_json.mjs --all-templates --sync-check
  ```

## 完整安装、源码与下载渠道

| 入口 | 适用场景 | 安装与使用 |
|---|---|---|
| **Plant 3D 插件（推荐）** | 在 AutoCAD Plant 3D 2019-2027 内热更新、批测、一键部署 | 下载 `P3dPyPad-Plugin-Setup-v*.exe`，关闭 Plant 3D 后安装 |
| **独立 Python 三维工作台** | 脱离 AutoCAD 复刻外形、出预览图、发布管理库 | 下载 `P3dPyPad-v*-Portable-x64.7z` 解压运行 |
| **Web 积木工作台（在线）** | 免安装可视化节点搭积木、3D 测量、639 案例预览、导出 `.py` | 打开 [Plant 3D 仿真工作台](https://zly258.github.io/P3dPyPad/) |
| **AI 技能包（双技能）** | 配合支持 Skill 的 AI 助手生成脚本或积木 `.p3d.json` | [plant3d-python-cad-generator](./skills/plant3d-python-cad-generator/SKILL.md) ｜ [plant3d-block-json](./skills/plant3d-block-json/SKILL.md) |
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
| 已知问题与回归基线 | Plant 3D 2025/2026 四类高频缺陷根因、门禁编号与复测清单 | [docs/KNOWN_ISSUES.md](./docs/KNOWN_ISSUES.md) |
| 版本更新日志 | 各版本发布说明 | [docs/release-notes/README.md](./docs/release-notes/README.md) |
| 自动回归测试 | Manifold → Plant 3D 回归流水线 | [docs/自动回归测试.md](./docs/自动回归测试.md) |

## 赞助支持

如果这个工具帮你省下了建库和调试时间，欢迎自愿赞助支持持续维护（**不影响任何功能**）。

[查看赞助鸣谢名单](./docs/SPONSORS.md)

<p align="center">
  <img src="./docs/images/alipay_qr.png" width="150" alt="支付宝扫码赞助">
</p>
<p align="center"><b>支付宝扫码赞助</b> ｜ <a href="https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377">爱发电赞助</a></p>

- **问题反馈**：[zhangly1403@qq.com](mailto:zhangly1403@qq.com) ｜ [GitHub Issues](https://github.com/zly258/P3dPyPad/issues)
- **启动提示规则**：首次启动显示赞助提示，之后每 7 天最多一次；勾选「不再显示赞助提示」仅关闭赞助提示，更新提示仍会正常显示；可在「关于」窗口中重新开启或手动检查更新；仅请求 GitHub Release API，无遥测。

## 许可证

本项目基于 [GNU General Public License v3.0 (GPL-3.0)](./LICENSE) 开源发布。

Copyright (c) 2026 zhangly1403 · [zhangly1403@qq.com](mailto:zhangly1403@qq.com)

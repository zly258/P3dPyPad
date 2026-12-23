# 08 · 真机 AutoCAD Plant 3D 无人值守验收

> ⚠️ **安全边界**：`unattended_runner.py` 会写入当前用户的 AutoCAD 注册表（`SECURELOAD=0`，并把 `ApplicationPlugins` 与工程目录注入 `TRUSTEDPATHS`），仅用于本地无人值守测试。共享机器、生产机器或受管终端请先征得同意，测试后按需恢复。

## 一、入口

```bash
python <skill_dir>/scripts/unattended_runner.py \
  --scripts-dir pyscripts/custom_scripts \
  --output-dir pyscripts/cad_renders --close-after

# 项目内等价入口
python tools/autocad_runner/unattended_runner.py ...
python tools/unattended_plant3d_runner.py ...
```

`find_repo_root()` 会自底向上寻找包含 `plant3d_manifold/` 或 `pyscripts/` 的目录，因此从任意子目录启动都能定位工程根。

## 二、自动化机制

1. **注册表安全绕行**：扫描各版本 AutoCAD 配置，`SECURELOAD=0` + `TRUSTEDPATHS` 注入，消除「安全性 - 未签名的可执行文件 / 是否加载此插件」模态框。
2. **模态看门狗（`ModalWatchdog`）**：Win32 API + TaskDialog/DirectUI 轮询；
   - 安全弹窗 → `Alt+A` / `CommandLink-1001`「始终加载」；
   - 「发生未处理异常」→「继续」；
   - 「图形修复管理器 / 代理信息 / 缺失字体」→「关闭 / 确定 / 忽略」。
3. **批处理下发**：发送 `PYBATCH_RUN`，逐个加载脚本、应用 `ShadedWithEdges`、全屏自适应，每个构件输出一张轴测图或四视图拼图。
4. **异常回传**：脚本失败时从 `dev_reload.log` 抓取出错文件、函数、行号与堆栈，写入 `batch_report.json`。

## 三、输出

| 文件 | 内容 |
| :--- | :--- |
| `batch_report.json` | 每个脚本的 `ok/failed`、耗时、实体数、异常堆栈、输出图路径 |
| `<stem>_640.png` 等 | 真机渲染结果（ShadedWithEdges） |
| `dev_reload.log` | 插件热重载日志（异常定位依据） |

## 四、常见故障

| 现象 | 原因 | 处理 |
| :--- | :--- | :--- |
| 启动即弹安全框 | `SECURELOAD` 未生效或被组策略覆盖 | 手工确认一次，或检查 `TRUSTEDPATHS` 写入的注册表根 |
| 命令无响应 | 模态框未被看门狗识别 | 查看运行日志末尾的窗口标题，补充 `ModalWatchdog` 规则 |
| 脚本报 `SyntaxError: from __future__` | 热重载拼接把 `__future__` 挤到非首行 | 删除脚本中的 `from __future__ import ...`（见铁律 4） |
| 报「使用给定的参数无法生成几何图元」 | 脚本没跑起来或运行崩溃 | 看 `dev_reload.log` 堆栈，不是端口问题 |
| 报「找不到表示指定的零件的符号」 | 几何失败后的块符号回退 | 先修几何 |

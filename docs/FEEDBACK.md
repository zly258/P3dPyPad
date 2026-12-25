# P3dPyPad 用户反馈与修复记录

> 整理自一线工程使用中的真实反馈与对应修复进展（按版本倒序）。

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

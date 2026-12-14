# 通用自定义扩展元件库与等级库使用说明（AutoCAD Plant 3D 2019–2026）

本说明适用于 **P3dPyPad 通用自定义扩展元件库与等级库（`P3dPyPadCustom`）**，覆盖法兰与垫片、管件与支管座、阀门、仪表、支吊架及化工与公用工程设备（含 `custom_scripts` 254+ 构件与 `supports` 242 个标准支吊架图集）。

> 完整图文使用流程请参阅 [工程师使用手册.md](工程师使用手册.md)，离线浏览与检索全部构件请用浏览器打开 `pyscripts/index.html`。

## 推荐方式：插件【一键部署】
1. 安装 `P3dPyPad-Plugin-Setup-v<ver>.exe`。
2. 打开 AutoCAD Plant 3D 及您的工程项目，点击顶部 **参数化构件 -> 一键部署**（命令 `PYDEPLOY`）。
3. 重启一次 Plant 3D 即可在当前项目中使用全部扩展元件库、等级库与设备模板。

## 手动部署方式（仅使用独立压缩包时）
1. 将 `CPak Common` 内的 `.pcat`、`.acat` 与 `CustomScripts` 拷贝到本机 `C:\AutoCAD Plant 3D <版本> Content\CPak Common\`（合并覆盖）。
2. 将 `Spec Sheets (等级库工作表)` 内的 `P3dPyPadCustom.pspc/.pspx`、`P3dPyPadCustomSupports.pspc/.pspx` 拷贝到当前项目的 `Spec Sheets` 目录。
3. 打开 AutoCAD Plant 3D，命令行执行 `PLANTREGISTERCUSTOMSCRIPTS`，完成后重启 Plant 3D。

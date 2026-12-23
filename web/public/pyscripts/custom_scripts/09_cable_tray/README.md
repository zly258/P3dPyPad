# 槽式电缆桥架 AutoCAD Plant 3D 参数化构件库

本套件严格遵循 `plant3d-python-cad-generator` 规范（Python 2.7 / 3.x 双版本兼容、UTF-8 无 BOM、装饰器零空行、零 XML 非法字符、全量 OCP B-Rep 与 CSV 边界校验），共包含 **22 套槽式电缆桥架参数化脚本**、**22 份同名 CSV 规格表**及 **88 张四档缩略图（`_32/_64/_200/_640.png`）**。

## 部署与注册步骤

1. 将本包内的 `p3d_cable_tray` 文件夹（纯 ASCII 英文路径）复制到：
   `C:\AutoCAD Plant 3D <年份> Content\CPak Common\CustomScripts\p3d_cable_tray\`
2. 在 AutoCAD Plant 3D 命令行执行注册命令：
   ```
   PLANTREGISTERCUSTOMSCRIPTS
   ```
3. **完全退出并重新启动 AutoCAD Plant 3D** 使新注册表生效。
4. 在命令行加载适配器并测试任意构件（以水平弯通为例）：
   ```lisp
   (arxload "PnP3dACPAdapter.arx")
   (TESTACPSCRIPT "CT_ELBOW_H90")
   ```

## 相对参考脚本的关键修复与增强

- **编码与双版本兼容**：去除参考文件 UTF-8 BOM 与非法 `# -+- coding` 头，统一 `# -*- coding: utf-8 -*-` + `u"..."` 中文与 `float(...)` 显式浮点，兼容 Plant 3D 2019–2024（Python 2.7）与 2025–2026（Python 3）。
- **元数据与 XML 安全**：移除装饰器与 `def` 间空行；补全 `@activate`/`@group`/`@param` 的 `TooltipShort` 与 `TooltipLong`，严禁 `<`、`>`、`&`；规范 `Group` 为官方枚举（`Pipe`/`Elbow`/`Tee`/`Cross`/`Reducer`）。
- **几何与端口修复**：补全 `CT_ELBOW_V_UP`、`CT_TEE_H`、`CT_CROSS_H`、`CT_REDUCER_TL` 及大跨距 `CT_STRAIGHT_LONGSPAN`；修复 `CT_ELBOW_V_DOWN` 端口数误标为 3、`CT_TEE_VS_DOWN` 端口法向朝内、`CT_ELBOW_VL_UP/2G/2A/4B` 布尔切刀未 `.erase()` 泄漏；为所有 `Ask4Dist=True` 参数补充 3 位置参数 `s.setLinearDimension` 握点。
- **离线验证**：22/22 构件均通过真实 OpenCASCADE (OCP) `BRepCheck_Analyzer` 校验、悬空间距 `0.00 mm`、CSV 首/中/末三档规格回归及带盖板（`T=1`）回归。

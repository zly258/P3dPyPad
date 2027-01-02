# Release 发布规范（Release Notes Standard）

本目录是 P3dPyPad 对外发布文案的**唯一权威来源**。GitHub 上每个 Release 的正文必须与本目录下同名文件逐字一致。

## 目录内容

| 文件 | 说明 |
| :--- | :--- |
| `TEMPLATE.md` | 发版正文模板，新版本从这里复制 |
| `v1.0.0.md` | v1.0.0 Release 正文（与线上 Release 一致） |
| `v1.1.0.md` | v1.1.0 Release 正文（与线上 Release 一致） |
| `v1.2.0.md` | v1.2.0 Release 正文（与线上 Release 一致） |
| `v1.4.0.md` | v1.4.0 Release 正文（与线上 Release 一致） |
| `v1.6.7.md` | v1.6.7 Release 正文（与线上 Release 一致） |
| `v1.7.0.md` | v1.7.0 Release 正文（与线上 Release 一致） |
| `v1.8.0.md` | v1.8.0 Release 正文（与线上 Release 一致） |
| `v1.8.3.md` | v1.8.3 Release 正文（单页双语新模板） |
| `v1.9.0.md` | v1.9.0 Release 正文（单页双语新模板） |
| `v1.9.4.md` | v1.9.4 Release 正文（单页双语新模板） |

## 强制风格约定

所有版本必须遵守以下结构，**不得逐版本自由发挥**：

1. **语言切换居中**：顶部使用 HTML 居中块

   ```html
   <p align="center">
     <a href="#-简体中文"><b>简体中文</b></a> | <a href="#-english"><b>English</b></a>
   </p>
   ```

   之后紧跟一行 `---`，再进入正文。

2. **语种顺序固定**：中文段在前，English 段在后；两段之间用 `---` 分隔。

3. **小节顺序固定**（中文 / 英文一一对应）：

   | 中文 | English |
   | :--- | :--- |
   | `### 📦 安装包类型说明与下载指南` | `### 📦 Package Types & Download Guide` |
   | `### ✨ 核心功能亮点` | `### ✨ Key Features` |
   | `### 🚀 快速上手` | `### 🚀 Quick Start` |
   | `### 📄 License & Community` | `### 📄 License & Community` |

   标题层级固定：版本大标题用 `#`，小节用 `###`，正文用普通段落与列表。

4. **资产表列固定四列**：`文件 | 平台 / 目标环境 | 体积 | 说明`（英文为 `File | Platform / Target | Size | Notes`）。
   表中只列出**真实上传为 Release 资产**的文件；未上传的构建产物需明确标注（如“构建产物，可按需自行打包”）。

5. **文末固定两块**：SHA256 校验代码块（`sha256  文件名` 每行一条），以及变更记录链接
   `https://github.com/zly258/P3dPyPad/compare/<上一版本>...<当前版本>`。

## 发布资产清单（固定 3 个，不得增减）

每个版本只上传下面 3 个文件（v1.6.6 起执行；v1.6.6 及以前缺 Skills 包的历史 Release 已按此补齐）：

| 资产 | 说明 |
| :--- | :--- |
| `P3dPyPad-Plugin-Setup-vX.Y.Z.exe` | AutoCAD Plant 3D 插件安装程序（2019–2026），一站式包含脚本库与元件库 |
| `P3dPyPad-vX.Y.Z-Portable-x64.7z` | 独立离线三维工作台便携包 |
| `P3dPyPad-Skills-vX.Y.Z.zip` | AI 辅助构件编写技能包（`skills/plant3d-python-cad-generator`） |

> 不再生成、也不上传 `P3dPyPad-Setup-vX.Y.Z.exe`（插件包的旧别名）、
> `P3dPyPad-vX.Y.Z-Portable-x64.zip`（便携包的同内容 ZIP 版本）、
> `P3dPyPad-Scripts-vX.Y.Z.zip`（脚本已内置在插件安装包内）与
> `ChemicalPlant170-Plant3D2026-vX.Y.Z.zip`（旧化工库，已由 `P3dPyPadCustom` 取代）。

## 发版流程

```powershell
# 1. 复制模板
Copy-Item docs\release-notes\TEMPLATE.md docs\release-notes\vX.Y.Z.md

# 2. 填写正文（替换所有 {{...}} 占位符，中英两段一一对应）

# 3. 打标签并推送（tag 一经推送不再改动）
git tag -a vX.Y.Z -m "vX.Y.Z - <一句话摘要>"
git push origin vX.Y.Z

# 4. 发布
gh release create vX.Y.Z --title "P3dPyPad vX.Y.Z Official Release" `
  --notes-file docs\release-notes\vX.Y.Z.md --notes-start-tag <上一版本> `
  <资产路径...>

# 5. 核对线上正文与本目录是否一致
gh release view vX.Y.Z --json body --jq .body
```

## 修改已有 Release 正文

tag 保留不动，只改 Release 正文：

```powershell
gh release edit vX.Y.Z --notes-file docs\release-notes\vX.Y.Z.md
```

改完务必同步更新本目录下对应文件并提交，两边保持一致。

<!--
Release 正文模板（Release Notes Template）
用法：
  1. 复制本文件为 docs\release-notes\vX.Y.Z.md
  2. 替换所有 {{...}} 占位符；中英文两段必须一一对应、章节顺序相同
  3. 打标签（tag 一旦推送不再改动，标签注释保持简短摘要即可）：
       git tag -a vX.Y.Z -m "vX.Y.Z - <一句话摘要>"
  4. 发布（正文以本文件为准）：
       gh release create vX.Y.Z --title "P3dPyPad vX.Y.Z Official Release" `
         --notes-file docs\release-notes\vX.Y.Z.md --notes-start-tag vX.Y.Z-1 `
         <资产路径...>
  5. 发布后核对：gh release view vX.Y.Z
  6. 正文字段后续调整时，同步更新本目录下对应版本的 md 并执行
       gh release edit vX.Y.Z --notes-file docs\release-notes\vX.Y.Z.md
  7. 保持本目录文件与 GitHub Release 正文一致 —— 本目录即发布规范。

风格约定（务必保持一致）：
  - 顶部语言切换使用居中 HTML：<p align="center"> ... </p>
  - 中文段在前，English 段在后
  - 每段小节固定为：📦 安装包类型说明与下载指南 / ✨ 核心功能亮点 / 🚀 快速上手 / 📄 License & Community
    英文对应：📦 Package Types & Download Guide / ✨ Key Features / 🚀 Quick Start / 📄 License & Community
  - 资产表列固定为：文件 | 平台 / 目标环境 | 体积 | 说明
  - 文末给出 SHA256 校验块与变更记录链接
-->

<p align="center">
  <a href="#-简体中文"><b>简体中文</b></a> | <a href="#-english"><b>English</b></a>
</p>

---

<a id="-简体中文"></a>
# 🇨🇳 简体中文：P3dPyPad {{VERSION}} 正式发布

> **{{ONE_LINE_ZH}}**

### 📦 安装包类型说明与下载指南

| 文件 | 平台 / 目标环境 | 体积 | 说明 |
| :--- | :--- | :--- | :--- |
| `{{ASSET_1}}` | {{ASSET_1_TARGET}} | {{ASSET_1_SIZE}} | {{ASSET_1_NOTE}} |

### ✨ 核心功能亮点

1. **{{FEATURE_1_TITLE}}**：{{FEATURE_1_ZH}}
2. **{{FEATURE_2_TITLE}}**：{{FEATURE_2_ZH}}

### 🚀 快速上手

1. {{QUICK_START_1_ZH}}
2. {{QUICK_START_2_ZH}}

### 📄 License & Community

- 采用 **MIT License** 发布。
- 在线三维工作台 / 报告：https://zly258.github.io/P3dPyPad/
- 项目主页：https://github.com/zly258/P3dPyPad

```text
{{SHA256_BLOCK}}
```

**完整变更记录**：https://github.com/zly258/P3dPyPad/compare/{{PREV_TAG}}...{{VERSION}}

---

<a id="-english"></a>
# 🇺🇸 English: P3dPyPad {{VERSION}} Official Release

> **{{ONE_LINE_EN}}**

### 📦 Package Types & Download Guide

| File | Platform / Target | Size | Notes |
| :--- | :--- | :--- | :--- |
| `{{ASSET_1}}` | {{ASSET_1_TARGET}} | {{ASSET_1_SIZE}} | {{ASSET_1_NOTE_EN}} |

### ✨ Key Features

1. **{{FEATURE_1_TITLE_EN}}**: {{FEATURE_1_EN}}
2. **{{FEATURE_2_TITLE_EN}}**: {{FEATURE_2_EN}}

### 🚀 Quick Start

1. {{QUICK_START_1_EN}}
2. {{QUICK_START_2_EN}}

### 📄 License & Community

- Distributed under the **MIT License**.
- Online 3D Workbench & Report: https://zly258.github.io/P3dPyPad/
- Project home: https://github.com/zly258/P3dPyPad

```text
{{SHA256_BLOCK}}
```

**Full Changelog**: https://github.com/zly258/P3dPyPad/compare/{{PREV_TAG}}...{{VERSION}}

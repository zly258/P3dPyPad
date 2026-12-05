# -*- coding: utf-8 -*-
"""刷新 v1.4.0 Release 正文里的资产大小与 SHA256 代码块（可重复执行）。"""
import hashlib
import io
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "installer", "output")
NOTES = os.path.join(REPO, "docs", "release-notes", "v1.4.0.md")

ASSETS = [
    "P3dPyPad-Plugin-Setup-v1.4.0.exe",
    "P3dPyPad-v1.4.0-Portable-x64.7z",
    "P3dPyPad-Scripts-v1.4.0.zip",
    "P3dPyPad-Skills-v1.4.0.zip",
    "ChemicalPlant170-Plant3D2026-v1.4.0.zip",
]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    lines = []
    sizes = {}
    for name in ASSETS:
        path = os.path.join(OUT, name)
        if not os.path.isfile(path):
            print("缺少产物:", path)
            return 2
        sizes[name] = os.path.getsize(path)
        lines.append("%s  %s" % (sha256(path), name))
    block = "\n".join(lines)

    text = io.open(NOTES, encoding="utf-8").read()
    # 替换所有 ```text ... ``` 代码块中的校验清单
    text = re.sub(r"```text\n(?:[0-9a-f]{64}  [^\n]+\n?)+```", "```text\n" + block + "\n```", text)

    # 刷新体积（保留原有排版，只换数字）
    def human(name):
        return "%.2f MB" % (sizes[name] / 1048576.0)

    def replace_size(pattern, name):
        return re.sub(pattern, human(name), text)

    text = re.sub(r"\d+\.\d+ MB \| (Plugin installer|插件安装程序)", "%s | \\1" % human(ASSETS[0]), text)
    text = re.sub(r"\d+\.\d+ MB \| (Standalone offline|独立离线)", "%s | \\1" % human(ASSETS[1]), text)
    text = re.sub(r"\d+\.\d+ MB \| (All parametric|全部参数化)", "%s | \\1" % human(ASSETS[2]), text)
    text = re.sub(r"\d+\.\d+ MB \| (Plant 3D component authoring|Plant 3D 自定义构件编写)", "%s | \\1" % human(ASSETS[3]), text)
    text = re.sub(r"\d+\.\d+ MB \| (Chemical catalog|化工元件库)", "%s | \\1" % human(ASSETS[4]), text)

    io.open(NOTES, "w", encoding="utf-8", newline="").write(text)
    for name in ASSETS:
        print("  %-44s %s" % (name, human(name)))
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())

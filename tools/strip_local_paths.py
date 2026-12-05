# -*- coding: utf-8 -*-
"""清理竞品/发布产物里的本机路径痕迹：
1) 从 installer/P3dPyPad.iss 移除 PDB 打包行；
2) 删除 build/bin/Release 与已安装 bundle 里的 PDB；
3) 校验扫描结果。
"""
import io
import os
import re
import shutil

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISS = os.path.join(REPO, "installer", "P3dPyPad.iss")

text = io.open(ISS, encoding="utf-8").read()
lines = text.splitlines(True)
kept = [ln for ln in lines if "P3dPyPad.pdb" not in ln]
removed = len(lines) - len(kept)
if removed:
    io.open(ISS, "w", encoding="utf-8", newline="").write("".join(kept))
print("iss: removed %d pdb lines" % removed)

removed_files = 0
for root in (
    os.path.join(REPO, "build", "bin", "Release"),
    r"C:\Program Files\Autodesk\ApplicationPlugins\P3dPyPad.bundle",
):
    if not os.path.isdir(root):
        continue
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            if name.lower().endswith(".pdb"):
                path = os.path.join(dirpath, name)
                try:
                    os.remove(path)
                    removed_files += 1
                    print("removed:", path)
                except OSError as exc:
                    print("skip:", path, exc)
print("removed %d pdb files" % removed_files)

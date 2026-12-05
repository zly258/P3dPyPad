# -*- coding: utf-8 -*-
"""把仓库内所有版本号从旧值提升到新值（文本级精确替换，UTF-8 无 BOM 写回）。"""
import io
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = "1.3.1"
NEW = "1.4.0"

# (相对路径, [(旧串, 新串), ...])
TARGETS = [
    ("installer/P3dPyPad.iss", [
        ('#define MyAppVersion "1.3.1"', '#define MyAppVersion "1.4.0"'),
        ("Plugin-Setup-v1.2.0.exe", "Plugin-Setup-v1.4.0.exe"),
        ("P3dPyPad-Setup-v1.2.0.exe", "P3dPyPad-Setup-v1.4.0.exe"),
        ("AllInOne-Setup-v1.2.0.exe", "AllInOne-Setup-v1.4.0.exe"),
    ]),
    ("installer/PackageContents.xml", [
        ('AppVersion="1.1.0"', 'AppVersion="1.4.0"'),
        ('FriendlyVersion="1.1.0"', 'FriendlyVersion="1.4.0"'),
        ('Version="1.1.0"', 'Version="1.4.0"'),
    ]),
    ("installer/Publish-AllRelease.ps1", [
        ("-Version 1.3.1", "-Version 1.4.0"),
        ("[string]$Version = '1.3.1'", "[string]$Version = '1.4.0'"),
    ]),
    ("installer/Publish-PluginExe.ps1", [
        ("P3dPyPad-Setup-v1.1.0.exe", "P3dPyPad-Setup-v1.4.0.exe"),
    ]),
    ("installer/build_pad_exe.py", [
        ('APP_VERSION = "1.3.1"', 'APP_VERSION = "1.4.0"'),
    ]),
    ("package.json", [
        ('"version": "1.2.0"', '"version": "1.4.0"'),
    ]),
    ("plant3d_occ/__init__.py", [
        ('__version__ = "1.2.0"', '__version__ = "1.4.0"'),
    ]),
    ("src/P3dPyPad/P3dPyPad.csproj", [
        ("<Version>1.1.0</Version>", "<Version>1.4.0</Version>"),
    ]),
    ("src/P3dPyPad/Core/LocalizationManager.cs", [
        ("v1.1.0 (2026.11)", "v1.4.0 (2026.12)"),
    ]),
]


def main():
    changed = 0
    for rel, pairs in TARGETS:
        path = os.path.join(REPO, rel.replace("/", os.sep))
        text = io.open(path, encoding="utf-8").read()
        original = text
        for old, new in pairs:
            if old not in text:
                print("  [miss] %s : %r" % (rel, old))
            text = text.replace(old, new)
        if text != original:
            io.open(path, "w", encoding="utf-8", newline="").write(text)
            changed += 1
            print("  [ok] %s" % rel)
    print("changed %d files" % changed)
    return 0


if __name__ == "__main__":
    sys.exit(main())

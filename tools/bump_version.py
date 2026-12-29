# -*- coding: utf-8 -*-
"""把仓库内所有版本号从旧值提升到新值（文本级精确替换，UTF-8 无 BOM 写回）。

用法：python tools/bump_version.py 1.4.1 1.5.0
"""
import io
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build_targets(old, new):
    return [
        ("installer/P3dPyPad.iss", [
            ('#define MyAppVersion "%s"' % old, '#define MyAppVersion "%s"' % new),
            ("Plugin-Setup-v%s.exe" % old, "Plugin-Setup-v%s.exe" % new),
            ("AllInOne-Setup-v%s.exe" % old, "AllInOne-Setup-v%s.exe" % new),
        ]),
        ("installer/PackageContents.xml", [
            ('AppVersion="%s"' % old, 'AppVersion="%s"' % new),
            ('FriendlyVersion="%s"' % old, 'FriendlyVersion="%s"' % new),
            ('Version="%s"' % old, 'Version="%s"' % new),
        ]),
        ("installer/Publish-AllRelease.ps1", [
            ("$Version = '%s'" % old, "$Version = '%s'" % new),
        ]),
        ("installer/Build-AppStoreBundle.ps1", [
            ("$Version = '%s'" % old, "$Version = '%s'" % new),
        ]),
        ("installer/build_pad_exe.py", [
            ('APP_VERSION = "%s"' % old, 'APP_VERSION = "%s"' % new),
        ]),
        ("package.json", [
            ('"version": "%s"' % old, '"version": "%s"' % new),
        ]),
        ("plant3d_manifold/__init__.py", [
            ('__version__ = "%s"' % old, '__version__ = "%s"' % new),
        ]),
        ("plant3d_manifold/gui/about_dialog.py", [
            ('return "%s"' % old, 'return "%s"' % new),
        ]),
        ("src/P3dPyPad/P3dPyPad.csproj", [
            ("<Version>%s</Version>" % old, "<Version>%s</Version>" % new),
        ]),
        ("src/P3dPyPad/Core/LocalizationManager.cs", [
            ("v%s (2026.12)" % old, "v%s (2026.12)" % new),
        ]),
        ("web/index.html", [
            ("版本 v%s · GPL-3.0" % old, "版本 v%s · GPL-3.0" % new),
        ]),
        ("web/src/i18n.js", [
            ("版本 v%s · GPL-3.0" % old, "版本 v%s · GPL-3.0" % new),
            ("Version v%s · GPL-3.0" % old, "Version v%s · GPL-3.0" % new),
        ]),
    ]


def main():
    if len(sys.argv) != 3:
        print("用法：python tools/bump_version.py <old> <new>")
        return 2
    old, new = sys.argv[1], sys.argv[2]
    targets = build_targets(old, new)
    changed = 0
    for rel, pairs in targets:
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

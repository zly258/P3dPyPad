#!/usr/bin/env python3
"""Build the P3dPyPad scripts and skills release archives."""
import os
import re
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "installer" / "output"

VERSION = re.search(
    r'APP_VERSION\s*=\s*"([^"]+)"',
    (REPO / "installer" / "build_pad_exe.py").read_text(encoding="utf-8"),
).group(1)

IGNORE_DIRS = {"__pycache__"}
IGNORE_SUFFIXES = {".pyc"}


def iter_files(root):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in IGNORE_SUFFIXES:
            continue
        yield path


def build_zip(top_name, src_root, zip_path):
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        zip_path.unlink()
    count = 0
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in iter_files(src_root):
            arcname = (Path(top_name) / path.relative_to(src_root)).as_posix()
            zf.write(path, arcname)
            count += 1
    size_mb = zip_path.stat().st_size / 1048576
    print("[ok] %s (%.2f MB, %d files)" % (zip_path.name, size_mb, count))


def main():
    build_zip(
        "pyscripts",
        REPO / "pyscripts",
        OUT_DIR / ("P3dPyPad-Scripts-v%s.zip" % VERSION),
    )
    build_zip(
        "plant3d-python-cad-generator",
        REPO / "skills" / "plant3d-python-cad-generator",
        OUT_DIR / ("P3dPyPad-Skills-v%s.zip" % VERSION),
    )


if __name__ == "__main__":
    main()

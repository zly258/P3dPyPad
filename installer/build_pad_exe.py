# -*- coding: utf-8 -*-
"""Build the standalone pure-Python Plant 3D desktop workbench."""

import os
import shutil
import subprocess
import sys
import time
import zipfile

for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

APP_NAME = "P3dPyPad"
APP_VERSION = "2.0.0"


def get_repo_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def generate_spec_file(repo_root, spec_path, icon_path):
    entry_script = os.path.join(repo_root, "plant3d", "main.py")
    package_dir = os.path.join(repo_root, "plant3d")
    pyscripts_dir = os.path.join(repo_root, "pyscripts")
    datas = [
        (pyscripts_dir, "pyscripts"),
        (package_dir, "plant3d"),
    ]
    if os.path.isfile(icon_path):
        datas.append((icon_path, "."))

    hidden_imports = [
        "plant3d",
        "plant3d.core.backend",
        "plant3d.gui.app_window",
        "plant3d.gui.fallback_viewer",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "PIL",
        "PIL.Image",
        "PIL.ImageDraw",
        "PIL.ImageFont",
        "numpy",
        "sqlite3",
        "csv",
    ]
    excludes = [
        "cv2", "opencv", "tkinter", "matplotlib", "scipy", "pandas",
        "IPython", "notebook", "jupyter", "tornado", "PyQt5", "PyQt6", "wx",
        "OCC", "OCCT",
    ]
    icon_str = repr(icon_path) if os.path.isfile(icon_path) else "None"
    spec = f'''# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

a = Analysis(
    [{entry_script!r}],
    pathex=[{repo_root!r}],
    binaries=[],
    datas={datas!r},
    hiddenimports={hidden_imports!r},
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes={excludes!r},
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name={APP_NAME!r},
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    icon={icon_str},
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name={APP_NAME!r},
)
'''
    with open(spec_path, "w", encoding="utf-8") as fp:
        fp.write(spec)


def create_portable_zip(source_dir, output_zip_path):
    with zipfile.ZipFile(output_zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for root, _dirs, files in os.walk(source_dir):
            for file in files:
                full_path = os.path.join(root, file)
                rel_path = os.path.join(APP_NAME, os.path.relpath(full_path, source_dir))
                zf.write(full_path, rel_path)


def run_smoke_test(exe_path, repo_root):
    sample = os.path.join(repo_root, "pyscripts", "custom_scripts", "05_supports", "HANGER_RIGID_ROD.py")
    if not os.path.isfile(sample):
        return False
    proc = subprocess.run(
        [os.path.abspath(exe_path), "--render-preview", os.path.abspath(sample)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        text=True,
        cwd=os.path.dirname(exe_path),
    )
    if proc.returncode == 0 and '"ok": true' in proc.stdout.replace("\u00a0", " "):
        print("[build] smoke test passed")
        return True
    print("[build] smoke test failed:", proc.returncode, proc.stdout[-400:], proc.stderr[-400:])
    return False


def build():
    started = time.time()
    repo_root = get_repo_root()
    installer_dir = os.path.join(repo_root, "installer")
    icon_path = os.path.join(installer_dir, "app_icon.ico")
    spec_path = os.path.join(installer_dir, f"{APP_NAME}.spec")
    dist_dir = os.path.join(installer_dir, "output")
    work_dir = os.path.join(installer_dir, "build_temp")
    os.makedirs(dist_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    generate_spec_file(repo_root, spec_path, icon_path)
    import PyInstaller.__main__

    PyInstaller.__main__.run([
        spec_path,
        f"--distpath={dist_dir}",
        f"--workpath={work_dir}",
        "--noconfirm",
        "--clean",
    ])
    if os.path.isdir(work_dir):
        shutil.rmtree(work_dir, ignore_errors=True)

    app_dir = os.path.join(dist_dir, APP_NAME)
    exe_path = os.path.join(app_dir, f"{APP_NAME}.exe")
    if not os.path.isfile(exe_path):
        print("[build] missing executable:", exe_path)
        return False
    run_smoke_test(exe_path, repo_root)
    zip_path = os.path.join(dist_dir, f"{APP_NAME}-v{APP_VERSION}-Portable-x64.zip")
    create_portable_zip(app_dir, zip_path)
    print(f"[build] done in {time.time() - started:.1f}s")
    print(f"[build] folder: {app_dir}")
    print(f"[build] zip:    {zip_path}")
    return True


if __name__ == "__main__":
    sys.exit(0 if build() else 1)

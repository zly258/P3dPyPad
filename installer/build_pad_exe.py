# -*- coding: utf-8 -*-
"""Build the standalone OCC-backed Plant 3D desktop workbench."""

import os
import shutil
import subprocess
import sys
import time

for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

APP_NAME = "P3dPyPad"
APP_VERSION = "1.7.0"


def get_repo_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


_PRUNE_OCC_TK_SOURCE = '''
def _prune_occ_tk(binaries):
    """只保留被实际打进包的 OCC .pyd 依赖到的 TK*.dll（去掉 STEP/IGES/Draw 等）。"""
    import os
    try:
        import pefile
    except Exception:
        return binaries
    info = {}
    for dest, src, _typ in binaries:
        norm = dest.replace('\\\\', '/').lower()
        if '/occ/' not in norm and not norm.startswith('occ/'):
            continue
        name = os.path.basename(dest).lower()
        if not (name.endswith('.pyd') or name.endswith('.dll')):
            continue
        try:
            pe = pefile.PE(src, fast_load=True)
            pe.parse_data_directories(
                directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
            info[name] = [entry.dll.decode('ascii', 'ignore').lower()
                          for entry in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', [])]
        except Exception:
            info[name] = []
    needed = set()
    stack = [name for name in info if name.endswith('.pyd')]
    while stack:
        name = stack.pop()
        for dep in info.get(name, []):
            if dep not in needed:
                needed.add(dep)
                if dep in info:
                    stack.append(dep)
    drop = {name for name in info
            if name.startswith('tk') and name.endswith('.dll')
            and name not in needed and name != 'tkopengl.dll'}
    return [item for item in binaries if os.path.basename(item[0]).lower() not in drop]
'''


def generate_spec_file(repo_root, spec_path, icon_path):
    entry_script = os.path.join(repo_root, "plant3d_occ", "main.py")
    package_dir = os.path.join(repo_root, "plant3d_occ")
    pyscripts_dir = os.path.join(repo_root, "pyscripts")
    datas = [
        (pyscripts_dir, "pyscripts"),
        (package_dir, "plant3d_occ"),
    ]
    if os.path.isfile(icon_path):
        datas.append((icon_path, "."))

    hidden_imports = [
        "plant3d_occ",
        "plant3d_occ.core.backend",
        "plant3d_occ.gui.app_window",
        "plant3d_occ.gui.fallback_viewer",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "shiboken6",
        "shiboken6.Shiboken",
        "PIL",
        "PIL.Image",
        "PIL.ImageDraw",
        "PIL.ImageFont",
        "numpy",
        "sqlite3",
        "csv",
        # pythonocc-core：几何内核（建模只用它，没有自定义兜底）
        "OCC",
        "OCC.Core",
        "OCC.Core.gp",
        "OCC.Core.BRep",
        "OCC.Core.BRepAlgoAPI",
        "OCC.Core.BRepAdaptor",
        "OCC.Core.BRepBndLib",
        "OCC.Core.BRepBuilderAPI",
        "OCC.Core.BRepCheck",
        "OCC.Core.BRepExtrema",
        "OCC.Core.BRepGProp",
        "OCC.Core.BRepMesh",
        "OCC.Core.BRepOffsetAPI",
        "OCC.Core.BRepPrimAPI",
        "OCC.Core.Bnd",
        "OCC.Core.GProp",
        "OCC.Core.ShapeUpgrade",
        "OCC.Core.TopAbs",
        "OCC.Core.TopExp",
        "OCC.Core.TopLoc",
        "OCC.Core.TopoDS",
        "OCC.Core.TopTools",
        "OCC.Core.Quantity",
        "OCC.Core.Aspect",
        "OCC.Core.Graphic3d",
        "OCC.Core.V3d",
        "OCC.Core.AIS",
        "OCC.Core.Prs3d",
        "OCC.Core.HLRAlgo",
        "OCC.Core.HLRBRep",
        "OCC.Display",
        "OCC.Display.backend",
        "OCC.Display.OCCViewer",
        "OCC.Display.qtDisplay",
        "PySide6.QtOpenGL",
        "PySide6.QtOpenGLWidgets",
    ]
    excludes = [
        "cv2", "opencv", "tkinter", "matplotlib", "scipy", "pandas",
        "IPython", "notebook", "jupyter", "tornado", "PyQt5", "PyQt6", "wx",
        # 本项目只用到 QtCore/QtGui/QtWidgets，裁掉未使用的 Qt 模块，
        # 避免 PyInstaller 连带收集 QtQuick/Qml/Pdf/Network/OpenGL 等 DLL。
        "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets",
        "PySide6.QtPdf", "PySide6.QtPdfWidgets",
        "PySide6.QtNetwork", "PySide6.QtSvg",
        "PySide6.QtVirtualKeyboard", "PySide6.QtWebEngineCore",
    ]
    icon_str = repr(icon_path) if os.path.isfile(icon_path) else "None"
    # pythonocc-core 的原生 TK*.dll 与 OCC 包内的 .pyd 放在同一个目录，
    # 这样即便构建机（conda）的 Library\bin 不在 PATH 上也能加载。
    import OCC
    occ_dir = os.path.dirname(os.path.abspath(OCC.__file__))
    occ_core = os.path.join(occ_dir, "Core")
    occ_dll_dirs = [occ_core]
    # conda 版 pythonocc-core 把 TK*.dll 放在 <env>\Library\bin，构建时一并收集。
    _conda_bin = os.path.join(sys.prefix, "Library", "bin")
    if os.path.isdir(_conda_bin):
        occ_dll_dirs.append(_conda_bin)
    occ_binaries = []
    for _dir in occ_dll_dirs:
        for _name in sorted(os.listdir(_dir)):
            _low = _name.lower()
            if _low.endswith(".dll") and (
                _low.startswith("tk") or _low.startswith(("tbb", "freetype", "freeimage"))
            ):
                occ_binaries.append((os.path.join(_dir, _name), "OCC/Core"))
    _icons_dir = os.path.join(occ_dir, "Display", "icons")
    if os.path.isdir(_icons_dir):
        datas.append((_icons_dir, "OCC/Display/icons"))
    # conda 版 PySide6/shiboken6 的核心 DLL（shiboken6.cp312-win_amd64.dll / pyside6.cp312-win_amd64.dll）只在 <env>\Library\bin，不在 site-packages 里，PyInstaller 的 PySide6 hook 收集不到。
    # 缺了它冻结版一 import PySide6 就报 "DLL load failed while importing Shiboken"，整个便携包不可用。
    # 这里显式收进 shiboken6/ 与 PySide6/ 目录（与 .pyd 同目录，DLL 搜索路径直接命中）。
    _site = os.path.join(sys.prefix, "Lib", "site-packages")
    for _name, _dest in (
        ("shiboken6.cp312-win_amd64.dll", "shiboken6"),
        ("pyside6.cp312-win_amd64.dll", "PySide6"),
    ):
        for _cand in (os.path.join(_conda_bin, _name),
                      os.path.join(_site, "shiboken6", _name),
                      os.path.join(_site, "PySide6", _name)):
            if os.path.isfile(_cand):
                occ_binaries.append((_cand, _dest))
                break
        else:
            print("[build] WARN: 未找到 " + _name)

    # Pillow 的 _imaging / _webp 依赖 conda Library\bin 的 zlib-ng2.dll / libwebpdemux.dll，不收集就报 "DLL load failed while importing _imaging"。
    for _n in ("zlib-ng2.dll", "libwebpdemux.dll"):
        _cand = os.path.join(_conda_bin, _n)
        if os.path.isfile(_cand):
            occ_binaries.append((_cand, "PIL"))
    spec = _PRUNE_OCC_TK_SOURCE + f'''# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

a = Analysis(
    [{entry_script!r}],
    pathex=[{repo_root!r}],
    binaries={occ_binaries!r},
    datas={datas!r},
    hiddenimports={hidden_imports!r},
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes={excludes!r},
    noarchive=False,
)

# ---- 发布瘦身 ----
# 1) 剔除本应用从不加载的 Qt 子模块二进制、软件 OpenGL 回退库、Tcl/Tk、
#    以及 conda 版 numpy 才会带上的冗余 MKL 内核（Scalapack/BLACS/MPI/AVX512/AVX10）。
#    保留 mkl_rt/mkl_core/mkl_avx2/mkl_vc3 等 numpy 实际使用的内核，
#    即使换回 conda numpy 也能正常 import，只是体积小很多。
_QT = 'qt6'
UNUSED_BINARY_PREFIXES = (
    'opengl32sw',
    _QT + 'quick', _QT + 'qml', _QT + 'pdf', _QT + 'virtualkeyboard',
    # 右侧视口用 OCC.Display.qtViewer3d（QOpenGLWidget）渲染，
    # 必须保留 Qt6OpenGL.dll / Qt6OpenGLWidgets.dll，不能再按未使用模块裁掉。
    _QT + 'network', _QT + 'svg', _QT + 'quickshapes',
    'mkl_scalapack', 'mkl_blacs', 'mkl_cdft', 'mkl_pgi', 'impi',
    'mkl_avx512', 'mkl_avx10',
    'tcl86t', 'tk86t', 'libtcl', 'libtk',
    '_avif', '_imagingtk',
)
UNUSED_BINARY_SUBSTRINGS = (
    '/plugins/tls/',
    '/plugins/imageformats/qsvg',
    '/plugins/networkinformation/',
    '/plugins/generic/',
)


def _bin_unused(dest):
    name = os.path.basename(dest).lower()
    norm = dest.replace('\\\\', '/').lower()
    if any(name.startswith(p) for p in UNUSED_BINARY_PREFIXES):
        return True
    return any(s in norm for s in UNUSED_BINARY_SUBSTRINGS)


a.binaries = [x for x in a.binaries if not _bin_unused(x[0])]
a.binaries = _prune_occ_tk(a.binaries)

# 2) 不打包 __pycache__/.pyc 与 Qt 翻译文件（界面只有中文，Qt 内建字符串足够）。
def _data_keep(dest):
    norm = dest.replace('\\\\', '/').lower()
    if '__pycache__' in norm or norm.endswith('.pyc'):
        return False
    if '/translations/' in norm or norm.startswith('pyside6/translations'):
        return False
    return True


a.datas = [x for x in a.datas if _data_keep(x[0])]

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
    upx=False,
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
    upx=False,
    upx_exclude=[],
    name={APP_NAME!r},
)
'''
    with open(spec_path, "w", encoding="utf-8") as fp:
        fp.write(spec)


def cleanup_app_dir(app_dir):
    """移除构建期缓存与日志，避免它们被打进发布包。"""
    removed = 0
    for root, dirs, _files in os.walk(app_dir):
        for name in list(dirs):
            if name == "__pycache__":
                shutil.rmtree(os.path.join(root, name), ignore_errors=True)
                dirs.remove(name)
                removed += 1
    for stray in ("p3dpypad_crash.log",):
        stray_path = os.path.join(app_dir, stray)
        if os.path.isfile(stray_path):
            os.remove(stray_path)
            removed += 1
    if removed:
        print(f"[build] cleaned {removed} build artifact(s) from {app_dir}")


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
    # 冒烟测试会在工作目录留下空崩溃日志，压缩前再清一次。
    cleanup_app_dir(app_dir)
    # 发布资产固定 5 个：便携包只出 .7z（由 Publish-AllRelease.ps1 压缩），
    # 不再额外生成同名 .zip，避免发布目录里出现重复产物。
    print(f"[build] done in {time.time() - started:.1f}s")
    print(f"[build] folder: {app_dir}")
    return True


if __name__ == "__main__":
    sys.exit(0 if build() else 1)

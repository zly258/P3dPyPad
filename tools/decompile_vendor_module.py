import sys, os, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath("tools/x"))))
sys.stdout.reconfigure(encoding="utf-8")
from plant3d_manifold.decompiler import decompile_pyc_bytes
ZF = r'C:\Program Files\Autodesk\AutoCAD 2026\PLNT3D\ContentScripts\variants.zip'
mod = sys.argv[1]
zf = zipfile.ZipFile(ZF)
entry = mod if mod.endswith('.pyc') else mod + '.pyc'
src = decompile_pyc_bytes(zf.read(entry))
print(src)

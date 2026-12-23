import argparse,sys,os,zipfile
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8')
from plant3d_manifold.decompiler_py311 import _iter_instrs, _load_code311
ZIP_DEFAULT=r'C:\Program Files\Autodesk\AutoCAD 2026\PLNT3D\ContentScripts\variants.zip'
ZIP=ZIP_DEFAULT
def dump(mod, func=None, lo=0, hi=10**9):
    ZF = ZIP
    zf=zipfile.ZipFile(ZF)
    idx={n[:-4].lower():n for n in zf.namelist() if n.endswith('.pyc')}
    version,opc,co=_load_code311(zf.read(idx[mod]))
    def walk(c,path=''):
        for k in c.co_consts:
            if hasattr(k,'co_code'):
                if func is None or k.co_name==func:
                    if func is None or k.co_name==func:
                        yield k
                yield from walk(k)
    for k in walk(co):
        print('==== %s (args=%d vars=%s)'%(k.co_name,k.co_argcount,k.co_varnames[:k.co_argcount]))
        for ins in _iter_instrs(k,opc):
            if lo<=ins.offset<=hi:
                print('%5d %-28s %s'%(ins.offset,ins.opname,ins.argrepr))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Dump raw py3.11 bytecode of a module in variants.zip')
    ap.add_argument('module',help='module path inside variants.zip, e.g. varmain/var_util')
    ap.add_argument('func',nargs='?',help='function name (default: all)')
    ap.add_argument('lo',nargs='?',type=int,default=0)
    ap.add_argument('hi',nargs='?',type=int,default=10**9)
    ap.add_argument('--zip',dest='zip_path',default=ZIP_DEFAULT)
    args=ap.parse_args()
    ZIP=args.zip_path
    dump(args.module, args.func, args.lo, args.hi)

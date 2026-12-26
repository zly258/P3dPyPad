import warnings
warnings.filterwarnings("ignore", category=SyntaxWarning)
# -*- coding: utf-8 -*-
import functools
import importlib.abc
import importlib.machinery
import json
import os
import re
import sys
import types
import zipfile

if __package__ is None or __package__ == "":
    pkg_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if pkg_root not in sys.path:
        sys.path.insert(0, pkg_root)
    from plant3d_manifold.core.session import ManifoldSession
    from plant3d_manifold.core.body import ManifoldBody
    from plant3d_manifold.core import math3d
    from plant3d_manifold import primitives
    from plant3d_manifold.primitives import divsub
    from plant3d_manifold.decompiler import decompile_pyc_bytes
else:
    from ..core.session import ManifoldSession
    from ..core.body import ManifoldBody
    from ..core import math3d
    from .. import primitives
    from ..primitives import divsub
    from ..decompiler import decompile_pyc_bytes


def _py2_range(*args):
    return list(range(*(int(round(a)) for a in args)))


# 原厂 vendor 源码是 Python 2.7 语义（`None <= 数字` 合法，None 最小）。
# 在 Python 3 里这类比较会抛 TypeError，导致 cpr5v/cpr5y 等脚本崩溃，
# 而真机 Plant 3D（Py2）能正常建模。pyc 反编译路径已用 use_p2_cmp=True 处理，
# 这里给 .py 源码路径补上同样的语义：仅把「单操作数」的排序比较
# （< <= > >=，唯一会在 None 时抛错的类型）改写为 _p2_cmp(a, op, b)，
# ==/!=/is/in 与链式比较一律保持原样。_p2_cmp 对非 None 操作数返回与原生
# 完全相同的结果，因此任何当前能跑通的比较都不受影响，只修复原本必崩的
# None 比较。解析失败则回退原始源码，绝不因补丁本身破坏加载。
_ORDER_CMP_MAP = {"Lt": "<", "LtE": "<=", "Gt": ">", "GtE": ">="}


def _py2_order_cmp_tree(src):
    """把单个排序比较（< <= > >=）改写成 _p2_cmp 调用，返回改写后的 AST。

    新 Call 节点 copy_location 自原 Compare，且直接 compile(tree) 不经 unparse，
    运行期 traceback 行号与原始 .py 完全一致。链式比较（a < b < c）与
    ==/!=/is/in 一律不动。解析失败返回 None，由调用方回退原始源码。
    """
    try:
        import ast

        class _T(ast.NodeTransformer):
            def visit_Compare(self, node):
                self.generic_visit(node)
                # 仅处理「单个排序比较」；链式比较（a < b < c）保持原生不动
                if len(node.ops) != 1:
                    return node
                opname = type(node.ops[0]).__name__
                sym = _ORDER_CMP_MAP.get(opname)
                if sym is None:
                    return node
                call = ast.Call(
                    func=ast.Name(id="_p2_cmp", ctx=ast.Load()),
                    args=[node.left, ast.Constant(sym), node.comparators[0]],
                    keywords=[],
                )
                return ast.copy_location(call, node)

        tree = ast.parse(src)
        new_tree = _T().visit(tree)
        ast.fix_missing_locations(new_tree)
        return new_tree
    except Exception:
        return None


def _py2_order_cmp_source(src):
    """兼容入口：返回改写后的源码文本（行号可能漂移，优先用 _py2_compile）。"""
    tree = _py2_order_cmp_tree(src)
    if tree is None:
        return src
    try:
        import ast
        return ast.unparse(tree)
    except Exception:
        return src


def _py2_compile(src, filename):
    """编译 src 并应用 Py2 排序比较 shim；AST 直编保留原始行号。"""
    tree = _py2_order_cmp_tree(src)
    if tree is None:
        return compile(src, filename, "exec")
    return compile(tree, filename, "exec")


class DummyModule(types.ModuleType):
    def __init__(self, name):
        super(DummyModule, self).__init__(name)


def _wrap_activated_function(fn, meta=None):
    """Wraps a Plant 3D component/sub-component function with `pyvariant.activate` sub-frame semantics."""
    if getattr(fn, "_plant_wrapped", False):
        if meta:
            fn._plant_activate_meta = dict(meta)
        return fn

    @functools.wraps(fn)
    def _wrapped(*args, **kwargs):
        if not args or not isinstance(args[0], ManifoldSession):
            return fn(*args, **kwargs)

        s: ManifoldSession = args[0]
        start_body_idx = len(s.bodies)
        saved_ports = list(s.ports)
        saved_grips = list(s.grips)
        s._call_depth = getattr(s, "_call_depth", 0) + 1
        s.ports = []
        try:
            ret = fn(*args, **kwargs)
            new_bodies = [b for b in s.bodies[start_body_idx:] if not b.erased and b.shape is not None]
            if isinstance(ret, ManifoldBody):
                result_body = ret
            elif ret is None:
                result_body = new_bodies[0] if new_bodies else None
                # The root component owns every non-erased body.  Automatically
                # fusing root bodies destroys explicit materials and conceals
                # inter-part interference.  Only nested vendor helpers use the
                # legacy single-return-body convention.
                if result_body is not None and s._call_depth > 1:
                    for extra_b in new_bodies[1:]:
                        result_body.uniteWith(extra_b)
                        extra_b.erase()
            else:
                # The function returned something that is not a solid, e.g. the
                # ``(body, port, direction, ...)`` tuples vendor helpers hand
                # back.  That value has to reach the caller untouched.
                result_body = None

            local_ports = list(s.ports)
            if result_body is not None and local_ports:
                result_body.setSubComponentPoints(local_ports)
            return result_body if result_body is not None else ret
        finally:
            s._call_depth -= 1
            if s._call_depth > 0:
                s.ports = saved_ports
                s.grips = saved_grips
                s.linear_dimensions = s.grips
            else:
                if not s.ports and saved_ports:
                    s.ports = saved_ports

    _wrapped._plant_activate = True
    _wrapped._plant_wrapped = True
    _wrapped._plant_activate_meta = dict(meta) if meta else {}
    return _wrapped


def _find_variants_zip():
    env_p = os.environ.get("PLANT3D_VARIANTS_ZIP")
    if env_p and os.path.isfile(env_p):
        return env_p

    # Check user's saved catalog config (~/.p3dpypad_catalog_config.json)
    cfg_path = os.path.expanduser("~/.p3dpypad_catalog_config.json")
    if os.path.isfile(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as fp:
                cfg = json.load(fp)
            cdir = cfg.get("content_dir", "")
            if cdir:
                vz = os.path.join(cdir, "variants.zip")
                if os.path.isfile(vz):
                    return vz
        except Exception:
            pass

    from plant3d_manifold.pyc_version import detect_zip_pyc_version, is_supported_pyc_version

    # Pass 1: prefer a zip we can decompile (Py2.7 or Py3.11).
    fallback = None
    for c in _variants_zip_candidates():
        if not os.path.isfile(c):
            continue
        if fallback is None:
            fallback = c
        if is_supported_pyc_version(detect_zip_pyc_version(c)):
            return c
    # Pass 2: return any existing zip so the caller can decide.
    return fallback


def _variants_zip_candidates():
    """All plausible variants.zip locations, normalized and de-duplicated."""
    from plant3d_manifold.pyc_version import iter_variants_zip_candidates

    extra = [
        "/working_dir/c_7405d0cc1af3ce0a/work/CPak_Common/variants.zip",
        "/working_dir/c_7405d0cc1af3ce0a/work/CPak_Common/CPak Common/variants.zip",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "variants.zip")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "CPak_Common", "variants.zip")),
    ]
    seen = set()
    out = []
    for cand in extra + iter_variants_zip_candidates():
        norm = os.path.normpath(cand)
        if norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def _find_variants_fallback_zip(primary_path):
    """Return a second, decompilable variants.zip used to patch per-module stubs.

    The 3.11 linear decompiler is best-effort and emits ``NotImplementedError`` stubs
    for a handful of functions (``CSGR000``/``CPVA001CORRV``/...). When the machine also
    ships an older content pack (e.g. Plant 3D 2019's Py2.7 ``variants.zip``), whose
    decompiler has full coverage, that pack can fill those gaps module by module.
    """
    if not primary_path:
        return None
    from plant3d_manifold.pyc_version import detect_zip_pyc_version, is_supported_pyc_version

    best = None
    primary_norm = os.path.normpath(primary_path)
    for norm in _variants_zip_candidates():
        if norm == primary_norm or not os.path.isfile(norm):
            continue
        version = detect_zip_pyc_version(norm)
        if not is_supported_pyc_version(version):
            continue
        # Prefer the Py2.7 pack: its decompiler covers the full original bytecode.
        if version.startswith("2"):
            return norm
        best = best or norm
    return best


# Marker emitted by decompiler_py311 when a function body could not be modelled.
_PY311_STUB_MARKER = "py311 fallback stub"


class VariantsZipImporter(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Auto-decompiles and caches `varmain.*` and `aqa.*` submodules on-demand from `variants.zip`."""

    def __init__(self, zip_path, fallback_zip_path=None):
        self.zip_path = zip_path
        self.fallback_zip_path = fallback_zip_path
        self._zf = None
        self._fb_zf = None
        self._fb_index = None
        self._index = {}
        self._dirs = set()
        self._code_cache = {}
        self._module_cache = {}
        self._indexed = False
        self._native_header = None  # set when the running interpreter can exec the zip directly

    def _ensure_index(self):
        if self._indexed:
            return
        self._indexed = True
        self._build_index()

    def _build_index(self):
        if not self.zip_path or not os.path.isfile(self.zip_path):
            return
        try:
            self._zf = zipfile.ZipFile(self.zip_path, "r")
            for name in self._zf.namelist():
                if not name.endswith(".pyc"):
                    continue
                no_ext = name[:-4].lower()
                self._index[no_ext] = name
                r_slash = no_ext.rfind("/")
                if r_slash != -1:
                    self._dirs.add(no_ext[:r_slash])
        except Exception:
            pass
        self._detect_native_header()

    def _detect_native_header(self):
        """When the running interpreter's own magic matches the zip, exec bytecode natively.

        The 3.11 linear decompiler is best-effort and silently emits ``NotImplementedError``
        stubs for opcodes it cannot model (``MAP_ADD``, ``COPY``, exception tables, ...).
        Running the original code object on a matching interpreter is exact, so prefer it
        whenever possible and fall back to decompilation only for other versions.
        """
        import importlib.util as _ilu

        self._native_header = None
        if not self._zf:
            return
        expected_magic = _ilu.MAGIC_NUMBER
        header = 16 if sys.version_info >= (3, 7) else 8
        for name in self._zf.namelist():
            if not name.endswith(".pyc"):
                continue
            raw = self._zf.read(name)
            if raw[:4] != expected_magic:
                return
            self._native_header = header
            return

    def _native_code(self, entry_name):
        import marshal

        return marshal.loads(self._zf.read(entry_name)[self._native_header:])

    def _fallback_source(self, entry_name):
        """Decompile the same module from the secondary pack, when the primary stubbed it."""
        if not self.fallback_zip_path or not os.path.isfile(self.fallback_zip_path):
            return None
        try:
            if self._fb_zf is None:
                self._fb_zf = zipfile.ZipFile(self.fallback_zip_path, "r")
                self._fb_index = {}
                for name in self._fb_zf.namelist():
                    if name.endswith(".pyc"):
                        self._fb_index[name[:-4].lower()] = name
            real_name = self._fb_index.get(entry_name)
            if not real_name and entry_name.lower().endswith(".pyc"):
                real_name = self._fb_index.get(entry_name[:-4].lower())
            src = decompile_pyc_bytes(self._fb_zf.read(real_name), use_p2_cmp=True)
            return src if _PY311_STUB_MARKER not in src else None
        except Exception:
            return None

    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith(("varmain.", "aqa.")):
            return None
        if fullname in sys.modules:
            return None

        self._ensure_index()
        if not self._zf:
            return None

        rel_slash = fullname.replace(".", "/").lower()
        init_key = rel_slash + "/__init__"
        if rel_slash in self._index or init_key in self._index or rel_slash in self._dirs:
            # A package directory may share its name with a module
            # (``varmain/squareconduitssub/cross.py`` next to
            # ``varmain/squareconduitssub/cross/``).  Plant 3D's own loader
            # resolves the package, so the module's own submodules stay
            # importable; keep the package view and load the module's
            # exports as well.
            is_pkg = (init_key in self._index or rel_slash in self._dirs) or (
                rel_slash in self._index and rel_slash in self._dirs
            )
            return importlib.machinery.ModuleSpec(fullname, self, is_package=is_pkg)
        # Content packs differ between releases: e.g. 2026 dropped
        # ``cpv3001000_plplof`` while a sibling module still does ``import *`` on it.
        # Plant 3D's own ``import *`` of an absent optional variant yields nothing, so
        # synthesize an empty module rather than failing the whole component.
        if rel_slash in self._dirs:
            return importlib.machinery.ModuleSpec(fullname, self, is_package=True)
        parent_rel = rel_slash.rsplit("/", 1)[0] if "/" in rel_slash else ""
        if parent_rel in self._dirs and self._is_optional_variant_module(fullname):
            return importlib.machinery.ModuleSpec(fullname, self, is_package=False)
        return None

    @staticmethod
    def _is_optional_variant_module(fullname):
        """True for ``...<base>_<endstyle>`` modules, which are per-endstyle variants.

        Plant 3D names these ``<base>_ofofom``, ``<base>_plplplpl``, ``<base>_pofofofof``
        and so on, where each two-letter group is a port end style. Some releases omit a
        variant that a sibling still imports, so recognize the shape generically.
        """
        leaf = fullname.rsplit(".", 1)[-1].lower()
        if "_" not in leaf:
            return False
        suffix = leaf.rsplit("_", 1)[-1]
        # End-style suffixes are built only from these letters (of/ofom/plplof/pofofofof/n_n_n_).
        return bool(suffix) and len(suffix) >= 2 and set(suffix) <= set("ofplmjn")

    def create_module(self, spec):
        if spec.name in self._module_cache:
            return self._module_cache[spec.name]
        mod = types.ModuleType(spec.name)
        if spec.submodule_search_locations is not None:
            mod.__path__ = [spec.name]
        return mod

    def exec_module(self, module):
        fullname = module.__name__
        if fullname in self._module_cache:
            cached = self._module_cache[fullname]
            module.__dict__.update(cached.__dict__)
            return

        rel_slash = fullname.replace(".", "/").lower()
        entry_name = self._index.get(rel_slash) or self._index.get(rel_slash + "/__init__")
        module.__dict__["range"] = _py2_range
        module.__dict__["xrange"] = _py2_range
        module.__dict__["aqa"] = sys.modules.get("aqa")
        module.__dict__["_p2_cmp"] = math3d._p2_cmp

        if entry_name:
            if entry_name not in self._code_cache:
                if self._native_header is not None:
                    try:
                        self._code_cache[entry_name] = self._native_code(entry_name)
                    except Exception:
                        self._code_cache[entry_name] = None
                if self._code_cache.get(entry_name) is None:
                    raw_pyc = self._zf.read(entry_name)
                    src = decompile_pyc_bytes(raw_pyc, use_p2_cmp=True)
                    if _PY311_STUB_MARKER in src:
                        patched = self._fallback_source(entry_name)
                        if patched is not None:
                            src = patched
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", SyntaxWarning)
                        self._code_cache[entry_name] = compile(src, f"<variants.zip/{entry_name}>", "exec")
            exec(self._code_cache[entry_name], self._prepare_globals(module.__dict__))
            for k, v in list(module.__dict__.items()):
                if callable(v) and isinstance(v, types.FunctionType) and not k.startswith("_"):
                    co_obj = getattr(v, "__code__", None)
                    if co_obj and co_obj.co_argcount >= 1 and co_obj.co_varnames[0] == "s":
                        module.__dict__[k] = _wrap_activated_function(v)

        parent_name, _, child_attr = fullname.rpartition(".")
        if parent_name and parent_name in sys.modules:
            setattr(sys.modules[parent_name], child_attr, module)
        self._module_cache[fullname] = module

    def _prepare_globals(self, g):
        """Inject the implicit Plant 3D runtime names native bytecode expects.

        Native 3.11 modules call ``activate(...)`` and ``linkFuncToDbman(...)`` as bare
        globals, relying on the host (AutoCAD's Python host) to provide them. The
        decompiled 2.7 source instead writes ``from varmain.custom import *``, which
        supplies them. Seed both spellings so a single code path handles either.
        """
        custom = sys.modules.get("varmain.custom")
        for name in ("activate", "linkFuncToDbman", "group", "param", "enum",
                     "LENGTH", "LENGTH0", "ANGLE", "INT", "BOOL", "ENUM", "STRING"):
            if custom is not None and hasattr(custom, name):
                g.setdefault(name, getattr(custom, name))
        g.setdefault("activate", getattr(custom, "activate", None))
        if g.get("activate") is None:
            g["activate"] = lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f))
        if g.get("linkFuncToDbman") is None:
            g["linkFuncToDbman"] = lambda *a, **k: None
        return g


def _inject_runtime_names(g):
    """把 Plant 3D 宿主的隐式运行时名字注入脚本/模块的全局命名空间。

    原厂 3.11 字节码在模块级直接调用 ``activate(...)``、``group(...)``、
    ``param(...)``，这些名字由宿主提供，不出现在 import 里。反编译出来的
    源码要与原厂逐字一致，就不能再往源码里塞 ``from varmain.custom import *``，
    只能由运行时在这里补上。
    """
    custom = sys.modules.get("varmain.custom")
    for name in ("activate", "linkFuncToDbman", "group", "param", "enum",
                 "LENGTH", "LENGTH0", "ANGLE", "INT", "BOOL", "ENUM", "STRING"):
        if custom is not None and hasattr(custom, name):
            g.setdefault(name, getattr(custom, name))
    g.setdefault("activate", getattr(custom, "activate", None))
    if g.get("activate") is None:
        g["activate"] = lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f))
    if g.get("linkFuncToDbman") is None:
        g["linkFuncToDbman"] = lambda *a, **k: None
    return g


class VendorSourceZipImporter(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """按需加载打包好的原厂库源码 zip。

    与 AutoCAD Plant 3D 的做法一致：原厂把 `varmain.*` / `aqa.*` 放在
    ContentScripts 的 variants.zip 里，运行时按 import 需求取用。这里直接
    提供**同一份反编译源码**（已通过语法校验），省掉每次运行现场反编译
    pyc 的开销，同时保证脚本文本与原厂逐字一致。

    找不到 zip 时静默跳过，沙箱会回落到 variants.zip 的 pyc 现场反编译。
    """

    def __init__(self, zip_path):
        self.zip_path = zip_path
        self._zf = None
        self._names = set()
        self._names_lower = {}
        self._stub_names = set()
        self._module_cache = {}

    def _ensure_index(self):
        if self._zf is not None:
            return
        if not self.zip_path or not os.path.isfile(self.zip_path):
            return
        try:
            self._zf = zipfile.ZipFile(self.zip_path, "r")
            for name in self._zf.namelist():
                self._names.add(name)
                self._names_lower.setdefault(name.lower(), name)
                if name.endswith(".py"):
                    try:
                        text = self._zf.read(name).decode("utf-8", "replace")
                    except Exception:
                        continue
                    if _PY311_STUB_MARKER in text:
                        self._stub_names.add(name.lower())
        except Exception:
            self._zf = None

    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith(("varmain.", "aqa.")):
            return None
        if fullname in sys.modules:
            return None
        self._ensure_index()
        if not self._zf:
            return None
        rel = fullname.replace(".", "/")
        rel = rel.lower()
        if rel + "/__init__.py" in self._names_lower \
                and rel + "/__init__.py" not in self._stub_names:
            return importlib.machinery.ModuleSpec(fullname, self, is_package=True)
        if rel + ".py" in self._names_lower and rel + ".py" not in self._stub_names:
            return importlib.machinery.ModuleSpec(fullname, self, is_package=False)
        return None

    def create_module(self, spec):
        if spec.name in self._module_cache:
            return self._module_cache[spec.name]
        mod = types.ModuleType(spec.name)
        if spec.submodule_search_locations is not None:
            mod.__path__ = [spec.name]
        return mod

    def exec_module(self, module):
        fullname = module.__name__
        if fullname in self._module_cache:
            module.__dict__.update(self._module_cache[fullname].__dict__)
            return
        rel = fullname.replace(".", "/")
        key = rel.lower()
        if key + "/__init__.py" in self._names_lower:
            entry = self._names_lower[key + "/__init__.py"]
        else:
            entry = self._names_lower[key + ".py"]
        src = self._zf.read(entry).decode("utf-8", "replace")
        # 原厂 vendor 源码带 Python 2 语义（None <= 数字 合法）；补上 pyc 路径同款的
        # Py2 排序比较 shim，避免 cpr5v/cpr5y 等在 Python 3 下因 None 比较崩溃。
        # 走 _py2_compile（AST 直编）保留原始行号，报错堆栈可对准 vendor .py。
        module.__dict__["range"] = _py2_range
        module.__dict__["xrange"] = _py2_range
        module.__dict__["aqa"] = sys.modules.get("aqa")
        module.__dict__["_p2_cmp"] = math3d._p2_cmp
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            code = _py2_compile(src, "<vendor_libs/%s>" % entry)
        exec(code, VariantsZipImporter._prepare_globals(self, module.__dict__))
        for k, v in list(module.__dict__.items()):
            if callable(v) and isinstance(v, types.FunctionType) and not k.startswith("_"):
                co_obj = getattr(v, "__code__", None)
                if co_obj and co_obj.co_argcount >= 1 and co_obj.co_varnames[0] == "s":
                    module.__dict__[k] = _wrap_activated_function(v)
        parent_name, _, child_attr = fullname.rpartition(".")
        if parent_name and parent_name in sys.modules:
            setattr(sys.modules[parent_name], child_attr, module)
        self._module_cache[fullname] = module


_VARIANTS_IMPORTER = None
_VENDOR_SOURCE_IMPORTER = None
_MOCK_ENV_INITIALIZED = False


def _parse_aqa_activate_meta(aqa_text):
    """Extract activate() metadata from a native ``[Type AQA-Vxxx]`` block.

    The 2.7 build stores this as decorator keywords; the 3.11 build passes the raw
    block to ``activate`` positionally, so parse the fields the sandbox cares about.
    """
    import re as _re

    meta = {}
    if not isinstance(aqa_text, str):
        return meta
    m = _re.search(r"\[Type\s+AQA-V([^\]]+)\]", aqa_text)
    if m:
        meta["Group"] = "Support"
        meta["AqaTypeTag"] = m.group(1).strip()
    ports = _re.search(r"^Ports\s*=\s*(\d+)", aqa_text, _re.M)
    if ports:
        meta["Ports"] = int(ports.group(1))
    for key in ("TooltipShort", "TooltipLong", "LengthUnit", "FirstPortEndtypes"):
        hit = _re.search(r"^%s\s*=\s*(.+)$" % key, aqa_text, _re.M)
        if hit:
            meta[key] = hit.group(1).strip()
    return meta


def _ensure_variants_importer():
    global _VARIANTS_IMPORTER
    _ensure_vendor_source_importer()
    if _VARIANTS_IMPORTER is not None:
        # Ensure cached submodules remain registered in sys.modules
        for mod_name, mod_obj in _VARIANTS_IMPORTER._module_cache.items():
            if mod_name not in sys.modules:
                sys.modules[mod_name] = mod_obj
        return _VARIANTS_IMPORTER
    zpath = _find_variants_zip()
    if zpath:
        _VARIANTS_IMPORTER = VariantsZipImporter(zpath, _find_variants_fallback_zip(zpath))
        sys.meta_path.append(_VARIANTS_IMPORTER)
    return _VARIANTS_IMPORTER


def _find_vendor_source_zip():
    """定位打包好的原厂库源码 zip（优先环境变量，其次仓库内置副本）。"""
    env_path = os.environ.get("PLANT3D_MANIFOLD_VENDOR_LIB") or os.environ.get("PLANT3D_OCC_VENDOR_LIB")
    if env_path and os.path.isfile(env_path):
        return os.path.abspath(env_path)
    pkg_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bundled = os.path.join(pkg_dir, "vendor_libs", "vendor_py311.zip")
    if os.path.isfile(bundled):
        return os.path.abspath(bundled)
    return None


def _ensure_vendor_source_importer():
    """注册原厂库源码 zip 加载器（优先级高于 pyc 现场反编译）。"""
    global _VENDOR_SOURCE_IMPORTER
    if _VENDOR_SOURCE_IMPORTER is not None:
        return _VENDOR_SOURCE_IMPORTER
    zpath = _find_vendor_source_zip()
    if not zpath:
        return None
    _VENDOR_SOURCE_IMPORTER = VendorSourceZipImporter(zpath)
    # meta_path 靠前者优先：源码 zip 先于 pyc 反编译命中。
    sys.meta_path.insert(0, _VENDOR_SOURCE_IMPORTER)
    return _VENDOR_SOURCE_IMPORTER


def get_variants_zip_info():
    """Return (path_or_None, version_str, label_str) for the active variants.zip.

    ``version_str`` is '2.7', '3.11', 'unknown', etc.
    ``label_str`` is a one-liner suitable for the GUI status bar.
    """
    from plant3d_manifold.pyc_version import detect_zip_pyc_version, describe_variants_zip
    zpath = _find_variants_zip()
    version = detect_zip_pyc_version(zpath) if zpath else "unknown"
    label = describe_variants_zip(zpath)
    return zpath, version, label


def build_mock_environment():
    if not hasattr(types, "StringType"):
        types.StringType = str
    import string as _py_string
    if not hasattr(_py_string, "upper"):
        _py_string.upper = lambda s: str(s).upper()
        _py_string.lower = lambda s: str(s).lower()
        _py_string.strip = lambda s, chars=None: str(s).strip(chars)
        _py_string.split = lambda s, sep=None, maxsplit=-1: str(s).split(sep, maxsplit)
        _py_string.join = lambda words, sep=" ": str(sep).join(words)
        _py_string.find = lambda s, sub, *a: str(s).find(sub, *a)
        _py_string.replace = lambda s, old, new, *a: str(s).replace(old, new, *a)
        _py_string.atof = float
        _py_string.atoi = int
    """Constructs and caches the AutoCAD Plant 3D runtime environment (`aqa.math`, `varmain.*`, `pyvariant`)."""
    global _MOCK_ENV_INITIALIZED
    # 确保 pyscripts/custom_scripts 始终在 sys.path 中，以便 pygui 与离线验证器直接 import p3d_cad_ext 等公共库。
    custom_scripts_dir = os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pyscripts", "custom_scripts")
    )
    if os.path.isdir(custom_scripts_dir) and custom_scripts_dir not in sys.path:
        sys.path.insert(0, custom_scripts_dir)
    if _MOCK_ENV_INITIALIZED and "varmain.primitiv" in sys.modules and "aqa.math" in sys.modules:
        _ensure_variants_importer()
        return

    aqa = sys.modules.get("aqa") or DummyModule("aqa")
    aqa.__path__ = ["aqa"]
    aqa_math = sys.modules.get("aqa.math") or DummyModule("aqa.math")
    for attr in dir(math3d):
        if not attr.startswith("_"):
            setattr(aqa_math, attr, getattr(math3d, attr))
    aqa.math = aqa_math
    sys.modules["aqa"] = aqa
    sys.modules["aqa.math"] = aqa_math
    sys.modules["pybasmath"] = aqa_math

    aqa_trace = DummyModule("aqa.debug.trace")
    aqa_trace. trace = lambda *a, **kw: None
    sys.modules["aqa.debug"] = DummyModule("aqa.debug")
    sys.modules["aqa.debug.trace"] = aqa_trace

    varmain = sys.modules.get("varmain") or DummyModule("varmain")
    varmain.__path__ = ["varmain"]
    varmain_primitiv = DummyModule("varmain.primitiv")
    varmain_var_basic = DummyModule("varmain.var_basic")

    # 按 Plant 3D 真机口径拆分导出：
    # - varmain.primitiv 仅导出官方 15 个原生体素；
    # - varmain.var_basic 导出上述 + SPHERE/ARC3DS/ELLIPSE/LOFT 及 var_basic 子函数与数学辅助。
    _NATIVE_PRIMITIV_NAMES = (
        "BOX",
        "CYLINDER",
        "CONE",
        "TORUS",
        "HALFSPHERE",
        "ARC3D",
        "ARC3D2",
        "SPHERESEGMENT",
        "ELLIPSOIDHEAD",
        "ELLIPSOIDSEGMENT",
        "TORISPHERICHEAD",
        "PYRAMID",
        "ROUNDRECT",
        "EXTRUSION",
        "ROTATIONBODY",
    )
    primitiv_all = []
    for name in _NATIVE_PRIMITIV_NAMES:
        if hasattr(primitives, name):
            setattr(varmain_primitiv, name, getattr(primitives, name))
            primitiv_all.append(name)
    varmain_primitiv.__all__ = primitiv_all

    var_basic_all = []
    for attr in dir(primitives):
        if not attr.startswith("_"):
            val = getattr(primitives, attr)
            if isinstance(val, types.ModuleType):
                continue
            setattr(varmain_var_basic, attr, val)
            var_basic_all.append(attr)
    for attr in dir(math3d):
        if not attr.startswith("_") and not hasattr(varmain_var_basic, attr):
            setattr(varmain_var_basic, attr, getattr(math3d, attr))
            var_basic_all.append(attr)
    setattr(varmain_var_basic, "_p2_cmp", math3d._p2_cmp)
    varmain_var_basic.__all__ = sorted(set(var_basic_all))

    varmain_custom = DummyModule("varmain.custom")

    def activate(*args, **kw):
        if "Tooltip" in kw:
            raise TypeError("@activate() got an unexpected keyword argument 'Tooltip'. Use TooltipShort or TooltipLong.")
        # Native Plant 3D bytecode calls ``activate(fn, aqa_docstring, '@VarDataDefault0')``
        # positionally (no decorator syntax survives compilation); the 2.7 source form is
        # ``@activate(Group=..., Ports=...)``. Support both so either bytecode version works.
        if args and callable(args[0]) and not isinstance(args[0], type):
            meta = dict(kw)
            if len(args) > 1 and isinstance(args[1], str):
                meta.setdefault("AqaType", args[1])
                parsed = _parse_aqa_activate_meta(args[1])
                for key, value in parsed.items():
                    meta.setdefault(key, value)
            w = _wrap_activated_function(args[0], meta=meta)
            w._plant_activate = True
            return w
        def dec(f):
            w = _wrap_activated_function(f, meta=kw)
            w._plant_activate = True
            return w
        return dec

    def group(*args, **kw):
        def dec(f):
            return f
        return dec

    def param(*args, **kw):
        def dec(f):
            return f
        return dec

    def enum(*args, **kw):
        def dec(f):
            return f
        return dec

    varmain_custom.activate = activate
    varmain_custom.group = group
    varmain_custom.param = param
    varmain_custom.enum = enum
    varmain_custom.LENGTH = "LENGTH"
    varmain_custom.LENGTH0 = "LENGTH0"
    varmain_custom.ANGLE = "ANGLE"
    varmain_custom.INT = "INT"
    varmain_custom.BOOL = "BOOL"
    varmain_custom.ENUM = "ENUM"
    varmain_custom.STRING = "STRING"

    pyvariant_mod = DummyModule("pyvariant")
    for k in dir(varmain_primitiv):
        if not k.startswith("_"):
            setattr(pyvariant_mod, k, getattr(varmain_primitiv, k))
    pyvariant_mod.activate = activate
    sys.modules["pyvariant"] = pyvariant_mod

    varmain_divsub = DummyModule("varmain.divsub")
    varmain_divsub.__path__ = ["varmain.divsub"]
    divsub_exports = {}
    for attr in dir(divsub):
        if attr.startswith("_"):
            continue
        value = getattr(divsub, attr)
        if callable(value):
            divsub_exports[attr] = value

    _DIVSUB_MODULES = {
        "divutil": ["NUT_BOLT_HEAD_6_001", "CSTE_U", "CSTE_I", "CSTE_L", "CORNERBOX"],
        "cnut6_001": ["CNUT6_001", "NUT_BOLT_HEAD_6_001"],
        "cbolt6_001": ["CBOLT6_001", "NUT_BOLT_HEAD_6_001"],
        "cbolt_001": ["CBOLT_001"],
        "cste_h": ["CSTE_H", "CSTE_I"],
        "cste_i": ["CSTE_I", "CSTE_H"],
        "cste_u": ["CSTE_U"],
        "cste_l": ["CSTE_L"],
        "cste_t": ["CSTE_T"],
        "cste_c": ["CSTE_C"],
        "cste_o": ["CSTE_O"],
        "cste_r": ["CSTE_R"],
        "cste_f": ["CSTE_F"],
        "cste_z": ["CSTE_Z"],
        "cadapt_sq2ro": ["CADAPT_SQ2RO"],
        "cadapt_sq2sq": ["CADAPT_SQ2SQ"],
    }
    for module_name, exports in _DIVSUB_MODULES.items():
        sub = DummyModule("varmain.divsub." + module_name)
        for name in exports:
            if name in divsub_exports:
                setattr(sub, name, divsub_exports[name])
        sub.__all__ = [n for n in exports if hasattr(sub, n)]
        setattr(varmain_divsub, module_name, sub)
        sys.modules["varmain.divsub." + module_name] = sub

    for name, value in divsub_exports.items():
        setattr(varmain_divsub, name, value)
    varmain_divsub.__all__ = sorted(divsub_exports)
    varmain.divsub = varmain_divsub
    sys.modules["varmain.divsub"] = varmain_divsub

    varmain.primitiv = varmain_primitiv
    varmain.var_basic = varmain_var_basic
    varmain.custom = varmain_custom

    sys.modules["varmain"] = varmain
    sys.modules["varmain.primitiv"] = varmain_primitiv
    sys.modules["varmain.var_basic"] = varmain_var_basic
    sys.modules["varmain.custom"] = varmain_custom

    _ensure_variants_importer()
    _MOCK_ENV_INITIALIZED = True


inject_mock_environment = build_mock_environment


def _primitive_names():
    names = set()
    for module in (primitives, divsub):
        for attr in dir(module):
            if not attr.startswith("_"):
                names.add(attr)
    return names


def _find_entry_name(module_globals, source, filename_hint=None):
    if filename_hint:
        if filename_hint in module_globals and callable(module_globals[filename_hint]):
            return filename_hint
        for k, v in module_globals.items():
            if k.upper() == filename_hint.upper() and callable(v):
                return k

    reserved = _primitive_names()
    defined_in_source = [m.group(1) for m in re.finditer(r"^\s*def\s+([A-Za-z0-9_]+)\s*\(", source, re.M)]
    for name in defined_in_source:
        val = module_globals.get(name)
        if callable(val) and getattr(val, "_plant_activate", False) and name not in reserved:
            return name

    for match in re.finditer(r"^\s*def\s+([A-Za-z0-9_]+)\s*\(\s*s\b", source, re.M):
        name = match.group(1)
        if name in reserved:
            continue
        if callable(module_globals.get(name)):
            return name

    activated_candidates = [
        name for name, value in module_globals.items()
        if callable(value) and getattr(value, "_plant_activate", False) and name not in reserved
    ]
    if activated_candidates:
        return activated_candidates[-1]

    for name, value in module_globals.items():
        if callable(value) and name[:1].isupper() and name not in reserved:
            return name
    return None


def execute_script_source(code_text, filename_hint=None, origin="<script>"):
    """Executes script source in the Plant 3D sandbox environment, returning (module_globals, entry_name)."""
    import importlib

    build_mock_environment()

    def _safe_reload(mod):
        if mod is sys or getattr(mod, "__name__", "") == "sys":
            return sys
        try:
            return importlib.reload(mod)
        except Exception:
            return mod

    module_globals = {
        "reload": _safe_reload,
        "range": _py2_range,
        "xrange": _py2_range,
        "aqa": sys.modules.get("aqa"),
        "_p2_cmp": math3d._p2_cmp,
    }
    # 原厂脚本在模块级直接调用 activate()/group()/param()，这些名字由宿主提供。
    # 反编译源码不再注入 "from varmain.custom import *"，改由运行时补齐。
    _inject_runtime_names(module_globals)
    added_setencoding = not hasattr(sys, "setdefaultencoding")
    if added_setencoding:
        sys.setdefaultencoding = lambda encoding=None: None  # noqa: E731
    try:
        # 与 vendor importer 同款 Py2 排序比较 shim（磁盘 .py / 内存源码直跑同样受益，
        # 如单独验证 cpr5v/cpr5y），AST 直编保留原始行号。
        exec(_py2_compile(code_text, origin), module_globals)
    finally:
        if added_setencoding:
            try:
                del sys.setdefaultencoding
            except AttributeError:
                pass

    entry_name = _find_entry_name(module_globals, code_text, filename_hint)
    for k, v in list(module_globals.items()):
        if callable(v) and isinstance(v, types.FunctionType) and not k.startswith("_"):
            co_obj = getattr(v, "__code__", None)
            if co_obj and co_obj.co_argcount >= 1 and co_obj.co_varnames[0] == "s":
                is_ent = (k == entry_name)
                w = _wrap_activated_function(v)
                if not is_ent and not getattr(v, "_plant_activate", False):
                    w._plant_activate = False
                module_globals[k] = w
    return module_globals, entry_name


def run_script_in_sandbox(script_path, kwargs=None):
    """Executes a Plant 3D script file in the sandbox, returning (session, entry_name, final_shapes)."""
    with open(script_path, "r", encoding="utf-8", errors="ignore") as f:
        code_text = f.read()

    filename_base = os.path.splitext(os.path.basename(script_path))[0]
    return run_script_source_in_sandbox(code_text, filename_hint=filename_base,
                                        kwargs=kwargs, origin=script_path)


def run_script_source_in_sandbox(code_text, filename_hint=None, kwargs=None, origin="<script>"):
    """Executes Plant 3D script *source* in the sandbox.

    与 :func:`run_script_in_sandbox` 等价，但源码直接来自内存 —— 用于从原厂
    构件 zip（``vendor_py311.zip``）按需取用，无需在磁盘上铺开 2930 个散文件。
    """
    module_globals, entry_name = execute_script_source(
        code_text, filename_hint=filename_hint, origin=origin
    )
    if not entry_name:
        raise RuntimeError("未在脚本中找到可执行的主入口函数: " + (origin or "<script>"))

    entry_fn = module_globals[entry_name]
    s = ManifoldSession()
    params = dict(kwargs) if kwargs else {}
    entry_fn(s, **params)

    shapes = s.get_final_shapes()
    return s, entry_name, shapes

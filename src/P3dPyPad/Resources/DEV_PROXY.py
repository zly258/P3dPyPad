# -*- coding: utf-8 -*-
#coding=utf-8
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
# 热更新代理外壳：P3dPyPad 将目标脚本写入 dev_core.pyinc 后由本外壳动态编译执行，REV 仅用于刷新图块缓存。
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *
import os
import traceback


def _write_reload_log(log_path, text):
    """将执行结果或异常堆栈以 UTF-8 写入 dev_reload.log（兼容 Python 2.7 与 Python 3）。"""
    try:
        f = open(log_path, "wb")
        try:
            if sys.version_info[0] < 3:
                try:
                    if isinstance(text, unicode):
                        data = text.encode("utf-8")
                    else:
                        data = str(text)
                except NameError:
                    data = str(text)
            else:
                if isinstance(text, str):
                    data = text.encode("utf-8")
                elif isinstance(text, bytes):
                    data = text
                else:
                    data = str(text).encode("utf-8")
            f.write(data)
        finally:
            f.close()
    except Exception:
        pass
    try:
        print(text)
    except Exception:
        pass


def _exec_in_ctx(code_obj, ctx):
    """在独立顶层函数中执行编译后的代码对象，避免 Python 2.7 因闭包函数禁止 unqualified exec 报 SyntaxError。"""
    exec(code_obj, ctx)


@activate(Group="Support", TooltipShort="Dev HotReload Proxy", LengthUnit="mm", Ports="2")
@group("MainDimensions")
@param(REV=LENGTH0, TooltipShort="Reload counter. Do not use in geometry.")
def DEV_PROXY(s, REV=0.0, **kw):
    here = os.path.dirname(os.path.abspath(__file__))
    core_path = os.path.join(here, "dev_core.pyinc")
    log_path = os.path.join(here, "dev_reload.log")

    # 防止 DEV_PROXY 被误当成目标脚本写入 dev_core.pyinc 触发无限递归
    if getattr(sys, "_p3dpypad_proxy_active", False):
        raise RuntimeError("DEV_PROXY recursive invocation blocked")

    setattr(sys, "_p3dpypad_proxy_active", True)
    try:
        f = open(core_path, "rb")
        try:
            source = f.read()
        finally:
            f.close()
        if source.startswith(b"\xef\xbb\xbf"):
            source = source[3:]
        source = source.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        code = compile(source, core_path, "exec")
        ctx = globals().copy()
        ctx["__file__"] = core_path
        ctx["__name__"] = "dev_core"
        _exec_in_ctx(code, ctx)
        fn = ctx.get("ACP_DEV_BUILD")
        if fn is None:
            raise RuntimeError("dev_core.pyinc has no ACP_DEV_BUILD")
        fn(s)
        _write_reload_log(log_path, "OK mtime=%s REV=%s %s" % (os.path.getmtime(core_path), REV, core_path))
    except Exception:
        err = traceback.format_exc()
        _write_reload_log(log_path, err)
        raise
    finally:
        setattr(sys, "_p3dpypad_proxy_active", False)

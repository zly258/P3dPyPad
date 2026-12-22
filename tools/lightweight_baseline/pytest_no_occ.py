# -*- coding: utf-8 -*-
"""无 OCC 环境验证：人为屏蔽所有 `import OCC.*`，跑 pytest 证明 Manifold 默认路径
对 pythonocc-core 零依赖（"彻底去 OCC 兜底"的硬验收）。

用法（occ env，cwd=仓库根）：
  python tools/lightweight_baseline/pytest_no_occ.py [pytest 额外参数...]

机制：在 sys.meta_path 插入拦截器，任何 `import OCC` / `import OCC.Core.*` 立即
抛 ImportError。配合 P3D_KERNEL=manifold（Round-11 后为默认），验证：
  - 建模/预览/校验/出图全部走 Manifold + 软件光栅器，不碰 OCC；
  - native_occ_available() 应返回 False（被拦截），640 自动降级网格消隐。
判定：失败集合不应包含任何 "OCC import" 类错误；剩余失败须与已知既有失败一致。
"""
import importlib.abc
import os
import sys


class _BlockOCC(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "OCC" or fullname.startswith("OCC."):
            raise ImportError(
                "[pytest_no_occ] pythonocc-core 已被人为屏蔽，用于验证无 OCC 依赖：%s" % fullname)
        return None


def main():
    # 屏蔽 OCC（放在最前，覆盖后续所有 import）
    sys.meta_path.insert(0, _BlockOCC())
    # 强制 Manifold 默认（Round-11 后即使不设也应是 manifold）
    os.environ["P3D_KERNEL"] = os.environ.get("P3D_KERNEL", "manifold")

    # 自检：确认拦截生效
    blocked = False
    try:
        import OCC.Core.gp  # noqa: F401
    except ImportError as e:
        blocked = "屏蔽" in str(e) or "blocked" in str(e).lower()
    print("[pytest_no_occ] OCC import blocked =", blocked, flush=True)
    if not blocked:
        print("[pytest_no_occ] 警告：OCC 未被成功屏蔽，验证无效！", flush=True)
        return 3

    # 确认后端报告无 OCC
    sys.path.insert(0, os.getcwd())
    from plant3d_occ.core import backend
    print("[pytest_no_occ] native_occ_available() =", backend.native_occ_available(),
          " manifold_available() =", backend.manifold_available(), flush=True)

    import pytest
    args = sys.argv[1:] or ["tests/", "-q", "-p", "no:cacheprovider"]
    print("[pytest_no_occ] pytest", " ".join(args), flush=True)
    return pytest.main(args)


if __name__ == "__main__":
    sys.exit(main())

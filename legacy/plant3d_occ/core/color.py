# -*- coding: utf-8 -*-
"""Plant 3D ``setColor`` 语义解析（真机实测：仅接受单个 ACI 整数索引）。

AutoCAD Plant 3D 2026 真机验证结果：

- ``b.setColor(1)``（ACI 索引 1..255） ✅ 正常工作；
- ``b.setColor(255, 0, 0)``            ❌ TypeError: setColor() takes exactly 1 argument (3 given)；
- ``b.setColor("red")`` / ``"#ff0000"`` ❌ TypeError: 'str' object cannot be interpreted as an integer；
- ``b.setColor((255, 0, 0))``           ❌ TypeError: 'tuple' object cannot be interpreted as an integer；
- ``s.setColor(5)``                     ❌ 非 Plant 3D API（会话对象不支持，调用会触发 ARX 异常）。

因此独立引擎与 Web 工作台严格对齐该语义：只接受单个整数 ACI 索引（0/256 表示
ByBlock/ByLayer，忽略），其余调用形式按 Plant 3D 同样抛出 ``TypeError``。
ACI 1..255 转换为渲染用 RGB（0..1 浮点元组）。
"""

# ACI 1..9 基础色（AutoCAD 标准）
_ACI_BASIC = {
    1: (255, 0, 0),      # red
    2: (255, 255, 0),    # yellow
    3: (0, 255, 0),      # green
    4: (0, 255, 255),    # cyan
    5: (0, 0, 255),      # blue
    6: (255, 0, 255),    # magenta
    7: (255, 255, 255),  # white / black
    8: (128, 128, 128),  # dark gray
    9: (192, 192, 192),  # light gray
}

# ACI 250..255 灰度阶（AutoCAD 标准）
_ACI_GRAY = {
    250: (51, 51, 51),
    251: (91, 91, 91),
    252: (132, 132, 132),
    253: (173, 173, 173),
    254: (214, 214, 214),
    255: (255, 255, 255),
}

# ACI 10..249：24 个色相 × 10 个明度/饱和度档位
_SHADE_LEVELS = (
    (255, 1.00), (255, 0.50), (204, 1.00), (204, 0.50), (153, 1.00),
    (153, 0.50), (127, 1.00), (127, 0.50), (76, 1.00), (76, 0.50),
)


def _hsv_to_rgb(h: float, s: float, v: float):
    """h in [0,1], s/v in [0,1] → (r, g, b) 0..255 整数。"""
    i = int(h * 6.0) % 6
    f = h * 6.0 - int(h * 6.0)
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    if i == 0:
        r, g, b = v, t, p
    elif i == 1:
        r, g, b = q, v, p
    elif i == 2:
        r, g, b = p, v, t
    elif i == 3:
        r, g, b = p, q, v
    elif i == 4:
        r, g, b = t, p, v
    else:
        r, g, b = v, p, q
    return int(round(r * 255)), int(round(g * 255)), int(round(b * 255))


def aci_to_rgb255(index: int):
    """AutoCAD 颜色索引(1..255) → (r, g, b) 0..255；0/256/越界返回 None。"""
    try:
        n = int(index)
    except (TypeError, ValueError):
        return None
    if n in _ACI_BASIC:
        return _ACI_BASIC[n]
    if n in _ACI_GRAY:
        return _ACI_GRAY[n]
    if 10 <= n <= 249:
        hue_idx = (n - 10) // 10          # 0..23 → 每 15° 一个色相
        shade_idx = (n - 10) % 10         # 0..9
        val, sat = _SHADE_LEVELS[shade_idx]
        return _hsv_to_rgb(hue_idx / 24.0, sat, val / 255.0)
    return None


def _clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def parse_aci_call(args, kwargs=None):
    """按 Plant 3D 语义解析 ``setColor`` 调用，返回归一化 RGB 元组或 None。

    仅接受单个整数 ACI 索引（0/256 = ByBlock/ByLayer → None）；
    参数个数或类型非法时抛出与 Plant 3D 一致的 ``TypeError``。
    """
    kwargs = kwargs or {}
    if not args:
        if "color" in kwargs:
            args = (kwargs["color"],)
        elif "colour" in kwargs:
            args = (kwargs["colour"],)
        else:
            raise TypeError("setColor() takes exactly 1 argument (0 given)")
    if len(args) != 1:
        raise TypeError("setColor() takes exactly 1 argument (%d given)" % len(args))
    c = args[0]
    if isinstance(c, bool) or not isinstance(c, int):
        raise TypeError("'%s' object cannot be interpreted as an integer" % type(c).__name__)
    if c <= 0 or c >= 256:
        return None  # ByBlock / ByLayer
    rgb255 = aci_to_rgb255(c)
    return tuple(v / 255.0 for v in rgb255) if rgb255 else None


class ColoredShape(object):
    """轻量包装：为裸 OCP TopoDS_Shape 携带可选归一化 RGB 颜色元组 (r, g, b)。"""

    __slots__ = ("shape", "color")

    def __init__(self, shape, color=None):
        self.shape = shape
        self.color = color

    def __getattr__(self, name):
        return getattr(self.shape, name)

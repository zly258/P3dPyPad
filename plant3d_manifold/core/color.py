# -*- coding: utf-8 -*-
"""Plant 3D Python 颜色语义解析与归一化。

Plant 3D 参数化脚本的 ``setColor`` 支持多种调用形式，独立引擎需要与之对齐：

- ``setColor(aci)``          单个整数 1..255 → AutoCAD 颜色索引（ACI）调色板；
                             0 / 256 分别表示 ByBlock / ByLayer（视为“不显式着色”）；
- ``setColor(r, g, b)``      三个分量：若任一分量 > 1 按 0..255 解释，否则按 0..1 浮点解释；
- ``setColor((r, g, b))``    三元组 / 四元组（忽略 alpha）；
- ``setColor("#rrggbb")``    十六进制字符串（也支持 ``#rgb``）；
- ``setColor("red")``        常用英文颜色名。

统一输出 ``(r, g, b)`` 浮点元组（0.0~1.0）；无法识别或表示 ByLayer/ByBlock 时返回 ``None``。
"""

import re

# ACI 1..9 基础色（AutoCAD 标准）
_ACI_BASIC = {
    1: (255, 0, 0),      # red
    2: (255, 255, 0),    # yellow
    3: (0, 255, 0),      # green
    4: (0, 255, 255),    # cyan
    5: (0, 0, 255),      # blue
    6: (255, 0, 255),    # magenta
    7: (255, 255, 255),  # white / black (随背景反转，独立引擎统一按白)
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

_NAMED_COLORS = {
    "red": (1, 0, 0), "green": (0, 1, 0), "blue": (0, 0, 1),
    "yellow": (1, 1, 0), "cyan": (0, 1, 1), "magenta": (1, 0, 1),
    "white": (1, 1, 1), "black": (0, 0, 0), "gray": (0.5, 0.5, 0.5),
    "grey": (0.5, 0.5, 0.5), "orange": (1, 0.65, 0), "purple": (0.5, 0, 0.5),
}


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


def _from_components(vals):
    """把 3~4 个数值分量归一化为 (r, g, b) 0..1。"""
    try:
        nums = [float(v) for v in vals[:3]]
    except (TypeError, ValueError):
        return None
    if len(nums) < 3:
        return None
    if any(v > 1.0 for v in nums):
        nums = [v / 255.0 for v in nums]
    return tuple(_clamp01(v) for v in nums)


def normalize_color(*args, **kwargs):
    """把 Plant 3D ``setColor`` 的任意合法调用形式归一化为 (r, g, b) 0..1。

    返回 ``None`` 表示未显式着色（ByBlock/ByLayer/无法识别）。
    """
    if not args:
        arg = kwargs.get("color", kwargs.get("colour"))
        if arg is None:
            return None
        args = (arg,)

    # 单参数
    if len(args) == 1:
        c = args[0]
        if c is None:
            return None
        if isinstance(c, bool):
            return None
        if isinstance(c, int):
            if c <= 0 or c >= 256:
                return None
            rgb255 = aci_to_rgb255(c)
            return tuple(v / 255.0 for v in rgb255) if rgb255 else None
        if isinstance(c, float):
            # 单浮点无法区分 ACI 与灰度，按 ACI 整数语义处理
            return normalize_color(int(c))
        if isinstance(c, str):
            s = c.strip().lower()
            if s in _NAMED_COLORS:
                return _NAMED_COLORS[s]
            if s.startswith("#"):
                hx = s[1:]
                if len(hx) == 3:
                    hx = "".join(ch * 2 for ch in hx)
                if len(hx) >= 6 and re.fullmatch(r"[0-9a-f]{6}([0-9a-f]{2})?", hx):
                    return tuple(int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
                return None
            if s.isdigit():
                return normalize_color(int(s))
            return None
        # 带 rgb 属性的对象
        rgb = getattr(c, "rgb", None)
        if rgb is not None:
            return normalize_color(rgb)
        try:
            return _from_components(list(c))
        except TypeError:
            return None

    # 多参数：setColor(r, g, b [, a])
    if len(args) >= 3:
        return _from_components(args)

    # setColor(r, g) 等两参数形式无意义
    return None


def rgb_to_hex(rgb):
    """(r, g, b) 0..1 → ``#rrggbb`` 字符串；None 返回 None。"""
    if rgb is None:
        return None
    try:
        r, g, b = [max(0, min(255, int(round(float(v) * 255.0)))) for v in rgb[:3]]
    except (TypeError, ValueError):
        return None
    return "#%02x%02x%02x" % (r, g, b)


def hex_to_rgb(hex_str):
    """``#rrggbb`` → (r, g, b) 0..1；失败返回 None。"""
    if not isinstance(hex_str, str):
        return None
    return normalize_color(hex_str)

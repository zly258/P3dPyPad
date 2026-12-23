# -*- coding: utf-8 -*-
"""Detect AutoCAD Plant 3D variants.zip / .pyc bytecode versions."""

from __future__ import annotations

import os
import zipfile
from typing import Optional, Tuple

# CPython magic numbers (first two bytes, little-endian display historically):
#   Python 2.7: 03 f3 0d 0a
#   Python 3.11: a7 0d 0d 0a
_MAGIC_PREFIX = {
    b"\x03\xf3": "2.7",
    b"\xa7\r": "3.11",
}

# Other 3.x magics seen in the wild; treat as 3.x family for header sizing.
_MAGIC_3X_PREFIX = {
    b"\x6f\x0d": "3.7",   # 0x0d6f
    b"\x55\x0d": "3.8",
    b"\x61\x0d": "3.9",
    b"\x6f\x0d": "3.7",
    b"\x92\x0d": "3.10",
    b"\xa7\r": "3.11",
    b"\xcb\r": "3.12",
}


def detect_pyc_version(raw_pyc: bytes) -> str:
    """Return '2.7', '3.11', another '3.x', or 'unknown'."""
    if not raw_pyc or len(raw_pyc) < 4:
        return "unknown"
    prefix = raw_pyc[:2]
    if prefix in _MAGIC_PREFIX:
        return _MAGIC_PREFIX[prefix]
    if prefix in _MAGIC_3X_PREFIX:
        return _MAGIC_3X_PREFIX[prefix]
    # Fallback: classic \r\n terminated magics
    if raw_pyc[2:4] == b"\r\n" or raw_pyc[2:4] == b"\n\r":
        # 3.7+ typically has 16-byte headers with flags
        if len(raw_pyc) >= 16 and raw_pyc[4:8] == b"\x00\x00\x00\x00":
            return "3.x"
        return "2.7"
    return "unknown"


def pyc_header_size(raw_pyc: bytes) -> int:
    """Return 8 for Py2.7-style headers, 16 for PEP 552 / 3.7+ headers."""
    ver = detect_pyc_version(raw_pyc)
    if ver == "2.7":
        return 8
    if ver.startswith("3"):
        return 16
    # Heuristic: if bytes 4:8 look like flags dword, prefer 16
    if len(raw_pyc) >= 16:
        return 16
    return 8


def pyc_payload(raw_pyc: bytes) -> bytes:
    return raw_pyc[pyc_header_size(raw_pyc):]


def is_supported_pyc_version(version: str) -> bool:
    return version in ("2.7", "3.11") or version.startswith("3.11")


def detect_zip_pyc_version(zip_path: str, sample_name: str = "varmain/primitiv.pyc") -> str:
    """Peek one .pyc inside variants.zip and return its bytecode version."""
    if not zip_path or not os.path.isfile(zip_path):
        return "unknown"
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            target = None
            if sample_name in names:
                target = sample_name
            else:
                for n in names:
                    if n.lower().endswith(".pyc") and not n.endswith("/") :
                        target = n
                        break
            if not target:
                return "unknown"
            return detect_pyc_version(zf.read(target))
    except Exception:
        return "unknown"


def describe_variants_zip(zip_path: Optional[str]) -> str:
    """Human-readable one-liner for GUI/status: path + bytecode version."""
    if not zip_path:
        return "variants.zip: (not found)"
    ver = detect_zip_pyc_version(zip_path)
    base = os.path.basename(os.path.dirname(zip_path)) or zip_path
    # Prefer a short location cue
    lower = zip_path.replace("\\", "/").lower()
    if "autocad plant 3d" in lower and "content" in lower:
        # C:\AutoCAD Plant 3D 2019 Content\...
        parts = zip_path.replace("\\", "/").split("/")
        cue = next((p for p in parts if p.lower().startswith("autocad plant 3d")), base)
    elif "contentScripts" in zip_path.replace("\\", "/") or "ContentScripts" in zip_path:
        cue = next((p for p in zip_path.replace("\\", "/").split("/") if p.lower().startswith("autocad")), base)
        cue = f"{cue}/ContentScripts"
    else:
        cue = zip_path
    support = "ok" if is_supported_pyc_version(ver) else "unsupported"
    return f"variants: {cue} | Py{ver} ({support})"


def iter_variants_zip_candidates():
    """Yield likely variants.zip locations (Content + Program Files)."""
    seen = set()

    def _add(path):
        norm = os.path.normpath(path)
        if norm not in seen:
            seen.add(norm)
            yield norm

    # Note: generator with nested yield from pattern
    out = []

    def collect(path):
        norm = os.path.normpath(path)
        if norm not in seen:
            seen.add(norm)
            out.append(norm)

    collect(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "variants.zip")))
    collect(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "CPak_Common", "variants.zip")))
    collect("/working_dir/c_7405d0cc1af3ce0a/work/CPak_Common/variants.zip")
    collect("/working_dir/c_7405d0cc1af3ce0a/work/CPak_Common/CPak Common/variants.zip")

    for year in ("2027", "2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019", "2018"):
        for drive in ("C:", "D:", "E:"):
            collect(f"{drive}/AutoCAD Plant 3D {year} Content/CPak Common/variants.zip")
            collect(
                f"{drive}/Program Files/Autodesk/AutoCAD {year}/PLNT3D/ContentScripts/variants.zip"
            )
    return out

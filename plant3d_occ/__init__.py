# -*- coding: utf-8 -*-
from .core.backend import install_backend, USING_PYTHON_BACKEND

install_backend()

from .core import OccSession, OccBody
from .runner import run_script_in_sandbox, inject_mock_environment

__version__ = "1.2.0"

__all__ = [
    "OccSession",
    "OccBody",
    "run_script_in_sandbox",
    "inject_mock_environment",
    "install_backend",
    "USING_PYTHON_BACKEND",
]

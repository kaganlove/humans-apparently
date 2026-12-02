"""Humans, Apparently — Documentary Production Engine."""
from __future__ import annotations

import sys
from pathlib import Path

_venv_site = (
    Path(__file__).resolve().parent.parent
    / ".venv"
    / "lib"
    / f"python{sys.version_info.major}.{sys.version_info.minor}"
    / "site-packages"
)
if _venv_site.exists() and str(_venv_site) not in sys.path:
    sys.path.insert(0, str(_venv_site))

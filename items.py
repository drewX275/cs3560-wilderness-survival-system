"""Compatibility bridge for the team's existing 'items&traders.py' filename.

The Game Engine uses `from items import Trader`, so this module makes the
existing teammates' item and trader classes importable without changing them.
If the team later renames items&traders.py to items.py, remove this bridge.
"""

import importlib.util
import sys
from pathlib import Path

_source = Path(__file__).with_name("items&traders.py")
_spec = importlib.util.spec_from_file_location("_wss_items_traders", _source)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Unable to load {_source.name}")
_module = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _module
_spec.loader.exec_module(_module)

for _name in vars(_module):
    if not _name.startswith("_"):
        globals()[_name] = getattr(_module, _name)

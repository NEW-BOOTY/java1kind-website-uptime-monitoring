# Copyright © Devin B. Royal. All Rights Reserved.
"""Per-directory conftest: ensures the correct src/ is first on sys.path."""
import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent.parent / "src")
_TESTS_DIR = str(Path(__file__).resolve().parent)

def pytest_runtest_setup(item):
    if str(item.fspath).startswith(_TESTS_DIR):
        for key in list(sys.modules.keys()):
            if key == "app" or key.startswith("app."):
                del sys.modules[key]
        if _SRC in sys.path:
            sys.path.remove(_SRC)
        sys.path.insert(0, _SRC)

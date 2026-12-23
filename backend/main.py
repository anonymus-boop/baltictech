"""Vercel entrypoint. Vercel imports `app` from this file (see [tool.vercel] in pyproject.toml).

The code lives in src/ (the "src layout"), which Vercel's module lookup doesn't search,
so put it on the import path explicitly. Locally, run uvicorn baltictech.api.main:app instead.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from baltictech.api.main import app  # noqa: E402

__all__ = ["app"]

"""Test-wide isolation.

Both environment variables must be set *before* ``app.config`` is imported, which
is why this lives in conftest.py: pytest imports it ahead of every test module.

* ``VENTURESIM_DATA_DIR`` points the JSON stores at a throwaway directory, so a
  test run never reads or writes the developer's real users, sessions or saved
  business ideas.
* ``VENTURESIM_ADMIN_KEY`` is a random per-run value. It is not a fixture value
  to be reused anywhere: the point is that the suite runs against a strong key,
  the same as production must.
"""

from __future__ import annotations

import os
import secrets
import sys
import tempfile
from pathlib import Path

_TEST_DATA_DIR = Path(tempfile.mkdtemp(prefix="venturesim-tests-"))

os.environ["VENTURESIM_DATA_DIR"] = str(_TEST_DATA_DIR)
os.environ.setdefault("VENTURESIM_ADMIN_KEY", secrets.token_urlsafe(32))
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("EMAIL_PROVIDER", "null")

# Ensure server/ is on sys.path for `import app...`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

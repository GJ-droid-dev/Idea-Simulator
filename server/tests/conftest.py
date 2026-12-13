"""Test-wide isolation.

These must be set *before* ``app.config`` is imported, which is why this lives
in conftest.py: pytest imports it ahead of every test module.

``VENTURESIM_DATA_DIR`` points the JSON stores at a throwaway directory, so a
test run never reads or writes the developer's real users, sessions or saved
business ideas.

``VENTURESIM_ADMIN_EMAILS`` is deliberately left unset: admin is a flag on an
account, and a test that needs an admin grants it explicitly on the store, so
nothing here can make a test account an admin by accident.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

_TEST_DATA_DIR = Path(tempfile.mkdtemp(prefix="venturesim-tests-"))

os.environ["VENTURESIM_DATA_DIR"] = str(_TEST_DATA_DIR)
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("EMAIL_PROVIDER", "null")

# Ensure server/ is on sys.path for `import app...`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

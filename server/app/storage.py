"""Recovering from a JSON store file that cannot be read.

Every store here is a JSON file that is rewritten whole on each change. That
makes a read failure dangerous in a way a database would not be: a store that
reacts by starting empty will, at the very next write, put that empty state over
the only copy of the data.

`user_store` already refuses to start rather than do this. Refusing to start is
right for the user table - without it nobody can sign in anyway - but wrong for a
file the app can run without, because one unreadable conversation would take the
whole service down.

So those stores quarantine instead: the unreadable file is copied aside before
anything overwrites it, the failure is logged loudly, and the app carries on with
whatever could be salvaged. Nothing is ever deleted to recover.
"""

from __future__ import annotations

import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger("venturesim.storage")


def quarantine_corrupt_file(path: Path, reason: str) -> Optional[Path]:
    """Copies `path` aside so the next write cannot destroy it.

    Returns where it was put, or None if there was nothing to copy or the copy
    itself failed - recovery must never be the thing that breaks startup.
    """
    if not path.exists():
        return None

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = path.with_name(f"{path.stem}.corrupt-{stamp}{path.suffix}")
    try:
        shutil.copy2(path, target)
    except Exception:
        logger.exception(
            "%s could not be read (%s) and the salvage copy also failed. The file is "
            "still on disk and will be overwritten by the next write.",
            path,
            reason,
        )
        return None

    logger.error(
        "%s could not be read (%s). A copy has been kept at %s. Recover from that copy "
        "rather than the live file, which is about to be rewritten.",
        path,
        reason,
        target,
    )
    return target

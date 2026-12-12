#!/usr/bin/env python3
"""Add the ``user_id`` field to an existing chat_history.json.

Rule applied, and why
---------------------
Every record written before accounts existed gets ``user_id: null``. Such a
record is **orphaned**: it stays on disk, and the API serves it to nobody.

The alternatives were both worse. Assigning them to the first account to sign up
would hand one founder everybody else's business ideas -- the exact leak this
change exists to close. Deleting them would destroy work the real owner may still
want. Orphaning keeps the data and gives it to no one, and
``GET /api/v1/admin/history/orphaned`` lists them (titles and dates only) so a
human can reassign one with ``POST .../assign`` once its owner is actually known.

Usage
-----
    python scripts/migrate_chat_history_owners.py            # migrate in place
    python scripts/migrate_chat_history_owners.py --dry-run  # just report

A timestamped backup is written next to the file before anything is changed.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import data_file  # noqa: E402


def migrate(path: Path, *, dry_run: bool = False) -> int:
    if not path.exists():
        print(f"No history file at {path}; nothing to migrate.")
        return 0

    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        print(f"{path} is not a JSON list; refusing to touch it.", file=sys.stderr)
        return 1

    already = sum(1 for r in raw if "user_id" in r)
    to_orphan = [r for r in raw if not r.get("user_id")]

    print(f"{path}")
    print(f"  records total:              {len(raw)}")
    print(f"  already carry user_id:      {already}")
    print(f"  will be marked orphaned:    {len(to_orphan)}")
    for record in to_orphan:
        title = (record.get("title") or "(untitled)")[:58]
        print(f"    - {record.get('session_id')}  {record.get('updated_at', '?')}  {title}")

    if dry_run:
        print("\nDry run: nothing written.")
        return 0

    if not to_orphan and already == len(raw):
        print("\nAlready migrated; nothing written.")
        return 0

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = path.with_name(f"{path.stem}.pre-auth-{stamp}{path.suffix}")
    shutil.copy2(path, backup)
    print(f"\nBackup written to {backup}")

    for record in raw:
        record.setdefault("user_id", None)
        if not record.get("user_id"):
            record["user_id"] = None

    path.write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Migrated {len(raw)} records. {len(to_orphan)} are orphaned and are served to nobody.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="report without writing")
    parser.add_argument(
        "--path",
        type=Path,
        default=None,
        help="history file to migrate (default: the configured data directory)",
    )
    args = parser.parse_args()
    return migrate(args.path or data_file("chat_history.json"), dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())

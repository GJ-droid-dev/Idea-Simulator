"""The readable category names the client shows are keyed on the catalog's ids.

The twin carries a benchmark key ("Home"); every screen has to turn that back
into something a person can read. The client holds that table, because that is
where it is rendered - which means the two can drift apart with nothing failing.

Drift is not cosmetic here. An id the client does not recognise falls back to
"general retail", so a founder is quietly told they sell something they do not,
and an id the client invents would never match a twin at all.
"""
import re
from pathlib import Path

from app.questionnaire.catalog import QUESTION_CATALOG

CLIENT_TABLE = Path(__file__).resolve().parents[2] / "client/src/utils/categoryLabel.js"


def _client_ids() -> list[str]:
    source = CLIENT_TABLE.read_text()
    block = re.search(r"CATEGORY_OPTIONS = \[(.*?)\];", source, re.S)
    assert block, "CATEGORY_OPTIONS is not where this test expects it"
    return re.findall(r"id: '([^']+)'", block.group(1))


def _catalog_ids() -> list[str]:
    return [o.id for o in QUESTION_CATALOG["s1_category"].options]


def test_the_client_knows_every_category_the_question_offers():
    assert _client_ids() == _catalog_ids()


def test_every_offered_category_has_a_name_a_person_can_read():
    source = CLIENT_TABLE.read_text()
    for cid in _catalog_ids():
        label = re.search(r"id: '%s', label: '([^']+)'" % re.escape(cid), source)
        assert label, f"{cid} has no readable name in the client"
        # The point of the table is that the name is not just the key back again.
        assert label.group(1).lower() != cid.lower() or cid == "Other"


def test_the_catch_all_is_not_offered_as_a_choice():
    """"General" is what the mapper falls back to when nothing was said. It is a
    state, not something a founder picks, so it must not appear in the list."""
    assert "General" not in _client_ids()

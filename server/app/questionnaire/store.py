"""Persistent JSON store for Dynamic Questionnaire questions and hierarchy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional

from app.config import data_file
from app.models.schemas import InteractivePromptCard
from app.questionnaire.catalog import (
    CORE_SEQUENCE,
    PROMOTED_TO_ROOT,
    QUESTION_CATALOG,
    RETIRED_QUESTION_IDS,
)
from app.storage import quarantine_corrupt_file

DATA_FILE = data_file("questions.json")

DEFAULT_TRIGGER_MAP: Dict[str, str] = {
    "s1_fu_marketplace": "marketplace",
    "s1_fu_subscription": "subscription",
    "s1_fu_direct": "direct_selling",
    # Comma-separated means any of these; the tracker splits on it. Someone who is
    # already trading is two options on the stage card, not one, and both of them
    # own figures the app would otherwise guess at.
    "s2_actual_orders": "already_selling,existing_expanding",
    "s2_actual_marketing": "already_selling,existing_expanding",
    # Cash on delivery and GST slabs are India-specific questions.
    "s1_cod_share": "local_india,multi_city_india,pan_india",
    "s5_gst_rate": "local_india,multi_city_india,pan_india",
}


def _build_seed_list() -> List[InteractivePromptCard]:
    """Builds ordered initial question list from catalog.py."""
    order_lookup: Dict[str, int] = {}
    for idx, qid in enumerate(CORE_SEQUENCE):
        if qid == "s5_aov_range":
            order_lookup["s5_aov_range_inr"] = (idx + 1) * 10
            order_lookup["s5_aov_range_usd"] = (idx + 1) * 10 + 1
        else:
            order_lookup[qid] = (idx + 1) * 10

    items: List[InteractivePromptCard] = []
    follow_up_idx = 100
    for qid, card in QUESTION_CATALOG.items():
        d = card.model_dump()
        if card.is_follow_up:
            d["trigger_option_id"] = DEFAULT_TRIGGER_MAP.get(qid)
            d["order"] = follow_up_idx
            follow_up_idx += 10
        else:
            d["order"] = order_lookup.get(qid, card.order if card.order > 0 else 500)
        items.append(InteractivePromptCard(**d))

    items.sort(key=lambda x: (x.stage, x.is_follow_up, x.order, x.question_id))
    return items


def _build_seed_list_by_id() -> Dict[str, InteractivePromptCard]:
    return {card.question_id: card for card in _build_seed_list()}


class QuestionStore:
    """Thread-safe / file-backed store for dynamic questionnaire CRUD."""

    def __init__(self, path: Path = DATA_FILE):
        self.path = path
        self._questions: Dict[str, InteractivePromptCard] = {}
        # Question ids an admin has deleted. Remembered so that reconciling against the
        # catalog on boot cannot quietly bring back a question they removed on purpose.
        self._removed: set[str] = set()
        self.load()

    def load(self) -> None:
        """Loads the stored questions, salvaging what it can.

        This used to swallow any error and call reset_to_defaults(), which rebuilds from
        the catalog and saves at once - so a single malformed question silently threw
        away every wording change an admin had made, with no warning and no copy.
        """
        if not self.path.exists():
            self.reset_to_defaults()
            return

        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception as exc:
            quarantine_corrupt_file(self.path, f"invalid JSON: {exc}")
            self.reset_to_defaults()
            return

        # The file was a bare list before deletions were remembered. Both shapes load,
        # so an existing deployment needs no migration step.
        if isinstance(raw, dict):
            items = raw.get("questions", [])
            self._removed = set(raw.get("removed", []))
        elif isinstance(raw, list):
            items = raw
            self._removed = set()
        else:
            quarantine_corrupt_file(self.path, f"expected a list or object, found {type(raw).__name__}")
            self.reset_to_defaults()
            return

        kept: Dict[str, InteractivePromptCard] = {}
        unreadable = 0
        for item in items:
            try:
                card = InteractivePromptCard(**item)
            except Exception:
                # An edited question that no longer matches the schema. The catalog
                # version is restored by the reconcile below, so the question survives
                # even though the admin's wording of it could not be read.
                unreadable += 1
                continue
            kept[card.question_id] = card

        if unreadable:
            quarantine_corrupt_file(
                self.path, f"{unreadable} of {len(items)} questions could not be read"
            )

        self._questions = kept
        self._retire_withdrawn_questions()
        self._promote_follow_ups_to_root()
        self._reconcile_with_catalog()
        self._apply_wording_fixes()
        if unreadable and not self._questions:
            self.reset_to_defaults()

    def _retire_withdrawn_questions(self) -> None:
        """Drops questions the catalog has withdrawn, and remembers that it did.

        Reconciling only ever adds, so a question deleted from catalog.py went on
        being asked forever in any environment that had already written its store -
        which is every deployed one.

        The reconcile below cannot bring one back, since it only offers what the
        catalog still holds, so there is nothing to record here: removing it once is
        enough, and a second load finds nothing to do and writes nothing.
        """
        changed = False
        for qid in RETIRED_QUESTION_IDS:
            if qid in self._questions:
                del self._questions[qid]
                changed = True
        if changed:
            self._save()

    def _promote_follow_ups_to_root(self) -> None:
        """Stops asking a now-universal question only of a business already trading.

        Reconciling leaves every existing card exactly as written, which protects
        an admin's wording and also froze these two behind an "already selling"
        trigger in every environment that had booted once. A launch plan was
        therefore never asked what it would pay each month, nor what share of
        orders it expected back, and silently took an assumed 48,000 and the
        category's 14%.

        Only the gating is rewritten. Wording, options and order stay as found.
        """
        changed = False
        for qid in PROMOTED_TO_ROOT:
            card = self._questions.get(qid)
            if card is None or not card.is_follow_up:
                continue
            card.is_follow_up = False
            card.parent_question_id = None
            card.trigger_option_id = None
            changed = True
        if changed:
            self._save()

    def _reconcile_with_catalog(self) -> None:
        """Adds questions the catalog has gained since this file was written.

        Seeding only happened when questions.json was absent, so a question added to
        catalog.py never reached an environment that had already booted once - the code
        shipped and the question was simply never asked. Deploying a new question meant
        resetting the whole store, which throws away every admin edit.

        Existing questions are left exactly as they are, including any the admin has
        rewritten, and anything deliberately deleted stays deleted.
        """
        added = False
        for qid, card in _build_seed_list_by_id().items():
            if qid in self._questions or qid in self._removed:
                continue
            self._questions[qid] = card
            added = True
        if added:
            self._save()

    # Wording the app has retired, and what replaces it. Reconcile only ever adds
    # questions, so a label written into questions.json before a copy change stays on
    # screen for good - and the live file sits on a mounted volume, where the repo's
    # copy never reaches it. Each entry is applied only where the label still reads
    # exactly as it did when it shipped, so an admin's own wording is never overwritten,
    # and re-running it changes nothing.
    _RETIRED_OPTION_LABELS: Dict[str, str] = {
        # Shopify is one storefront among several and naming it in a question about
        # channel reads as a recommendation. The option is about selling direct.
        "Own website (Shopify / D2C)": "Own website (D2C)",
        # TikTok has been banned in India since 2020, so offering it as a channel to
        # the sellers this is built for is offering them nothing.
        "Instagram / WhatsApp / TikTok Shop": "Instagram / WhatsApp",
    }

    # Prompts that were actively misleading, and the wording that replaces them.
    #
    # Rewording a question in catalog.py does not reach a store that already has
    # the card: existing questions are left exactly as they are, so an admin's own
    # wording is never trampled. That is the right default and the wrong one for a
    # question that was asking for the wrong figure, which no environment should
    # keep asking just because it booted first.
    #
    # Keyed by the *old* text, so a question someone has deliberately rewritten
    # since is left alone - only the original wording is replaced.
    # Each entry is (every superseded wording, the wording to land on). A card
    # can be reworded more than once - s6_monthly_bills has been through three
    # versions - and an environment can be sitting on any of them, so listing
    # one predecessor is not enough.
    _CORRECTED_PROMPTS: Dict[str, Tuple[Tuple[str, ...], str]] = {
        # It feeds average_order_value, a selling price, but "enter your actual
        # price if you know it" sits next to a landed-cost question and invited
        # founders to type their cost into it.
        "s5_exact_aov": (
            ("What does a typical order come to? Enter your actual price if you know it.",),
            'What does a customer pay for one typical order? The price on the label - GST included, before any discount.',
        ),
        # These two were follow-ups of "already selling" and are now asked of
        # everyone (PROMOTED_TO_ROOT). Promoting a card does not reword it, so
        # without this a launch plan gets asked, in the present tense, what it
        # already pays and what already comes back to it.
        "s2_actual_returns": (
            ("Out of every 100 orders, how many come back to you?",),
            'Out of every 100 orders, how many come back to you - refused at the door, or returned after delivery?',
        ),
        "s6_monthly_bills": (
            (
                # the original, gated behind a store that already trades
                "What do you pay every month whether you sell anything or not? "
                "Rent, salaries, electricity, software, accounting.",
                # what the promotion deploy shipped, before founder pay was asked
                "What will you pay every month whether you sell anything or not? "
                "Rent, salaries, electricity, software, accounting.",
            ),
            "What will you pay every month whether you sell anything or not? Rent, other people's salaries, electricity, software, accounting - but not your own pay, which is the next question.",
        ),
    }

    def _apply_wording_fixes(self) -> None:
        changed = False
        for card in self._questions.values():
            for option in card.options or []:
                replacement = self._RETIRED_OPTION_LABELS.get(option.label)
                if replacement:
                    option.label = replacement
                    changed = True

            correction = self._CORRECTED_PROMPTS.get(card.question_id)
            if correction and card.prompt in correction[0]:
                card.prompt = correction[1]
                changed = True
        if changed:
            self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        ordered = self.list_all()
        self.path.write_text(
            json.dumps(
                {
                    "questions": [q.model_dump() for q in ordered],
                    "removed": sorted(self._removed),
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def reset_to_defaults(self) -> List[InteractivePromptCard]:
        seeded = _build_seed_list()
        self._questions = {q.question_id: q for q in seeded}
        # A reset asks for the catalog as it stands, so past deletions go too.
        self._removed = set()
        self._save()
        return self.list_all()

    def list_all(self) -> List[InteractivePromptCard]:
        items = list(self._questions.values())
        items.sort(key=lambda x: (x.stage, x.is_follow_up, x.order, x.question_id))
        return items

    def as_dict(self) -> Dict[str, InteractivePromptCard]:
        return dict(self._questions)

    def get(self, question_id: str) -> Optional[InteractivePromptCard]:
        return self._questions.get(question_id)

    def create(self, card: InteractivePromptCard) -> InteractivePromptCard:
        if card.question_id in self._questions:
            raise ValueError(f"Question ID '{card.question_id}' already exists.")
        # Re-creating a deleted id is a deliberate undo, so stop suppressing it.
        self._removed.discard(card.question_id)
        self._questions[card.question_id] = card
        self._save()
        return card

    def update(self, question_id: str, card: InteractivePromptCard) -> InteractivePromptCard:
        if question_id not in self._questions:
            raise KeyError(f"Question ID '{question_id}' not found.")
        if card.question_id != question_id:
            del self._questions[question_id]
        self._questions[card.question_id] = card
        self._save()
        return card

    def delete(self, question_id: str) -> None:
        if question_id not in self._questions:
            raise KeyError(f"Question ID '{question_id}' not found.")
        del self._questions[question_id]
        self._removed.add(question_id)
        # Also remove any orphaned child follow-ups referencing this parent
        orphans = [qid for qid, q in self._questions.items() if q.parent_question_id == question_id]
        for o in orphans:
            del self._questions[o]
            self._removed.add(o)
        self._save()


question_store = QuestionStore()

"""Hierarchy-driven QuestionnaireStateTracker for direct-question chat intake."""

from __future__ import annotations

import re

from typing import Any, Dict, List, Optional, Tuple

from app.agents.gemini_client import answer_post_unlock_question, extract_slots_with_gemini
from app.engine.calculator import run_full_simulation
from app.models.schemas import (
    BusinessMode,
    ChatIntakeResponse,
    ChatMessageInput,
    CurrencyCode,
    InferredAnswer,
    InteractivePromptCard,
)
from app.questionnaire.mapper import build_twin_from_state, infer_answers_from_text, parse_free_text_metrics
from app.questionnaire.store import question_store


def _is_non_physical_selection(answers: Dict[str, Any]) -> bool:
    if answers.get("s1_business_type") in ("digital_products", "online_services"):
        return True
    cat = answers.get("s1_category")
    if isinstance(cat, list) and cat and cat[0] == "Digital":
        return True
    if isinstance(cat, str) and cat == "Digital":
        return True
    return False


def _should_skip_question(q, answers: Dict[str, Any], currency: CurrencyCode) -> bool:
    if q.question_id == "s5_aov_range_inr" and currency != CurrencyCode.INR:
        return True
    if q.question_id == "s5_aov_range_usd" and currency != CurrencyCode.USD:
        return True
    # Running businesses have no pre-launch setup spend; don't ask what goes into
    # "one-off setup before you sell anything".
    if q.question_id == "s6_launch_spend" and answers.get("s1_stage") in ("already_selling", "existing_expanding"):
        return True
    # If the founder already entered an exact numeric price, don't ask the broad range pill.
    exact_aov = answers.get("s5_exact_aov")
    if q.question_id in ("s5_aov_range_inr", "s5_aov_range_usd") and isinstance(exact_aov, (int, float)) and exact_aov > 0:
        return True
    # Digital products and online services don't have physical box packing limits or COD.
    if _is_non_physical_selection(answers) and q.question_id in ("s5_packing_capacity", "s1_cod_share"):
        return True
    # If exact landed unit cost was provided, skip broad gross-margin range pill.
    landed = answers.get("s5_landed_unit_cost")
    if q.question_id == "s5_margin_range" and isinstance(landed, (int, float)) and landed >= 0:
        return True
    # If margin range was already chosen, don't force an extra landed-cost question unless revisited.
    if q.question_id == "s5_landed_unit_cost" and answers.get("s5_margin_range") not in (None, "not_sure"):
        return True
    return False


def _pick_next_question(
    answers: Dict[str, Any],
    currency: CurrencyCode,
    base_twin: Optional[Any] = None,
) -> Optional[InteractivePromptCard]:
    """Strictly follows the Admin-configured hierarchy: triggered follow-ups first, then Stage/Order sequence."""
    all_questions = question_store.list_all()

    for q in all_questions:
        if not q.is_follow_up or q.question_id in answers:
            continue
        if _should_skip_question(q, answers, currency):
            continue
        if q.parent_question_id and q.parent_question_id in answers:
            parent_ans = answers[q.parent_question_id]
            wanted = [t.strip() for t in (q.trigger_option_id or "").split(",") if t.strip()]
            given = parent_ans if isinstance(parent_ans, list) else [parent_ans]
            matched = any(t in given for t in wanted)
            if q.trigger_option_id is None or matched:
                return q

    for q in all_questions:
        if q.is_follow_up:
            continue
        if _should_skip_question(q, answers, currency):
            continue
        if (
            q.question_id == "s5_exact_aov"
            and base_twin is not None
            and getattr(getattr(base_twin, "average_order_value", None), "source_note", "")
            in {"The price you entered", "Extracted from your description"}
        ):
            continue
        if q.question_id not in answers:
            return q

    return None


def _count_stages() -> int:
    """How many stages the questionnaire has, so the client can say
    "Stage 2 of 5" without hardcoding a number that the admin editor can
    change underneath it."""
    return len({q.stage for q in question_store.list_all()}) or 1


def _follow_up_is_live(q, answers: Dict[str, Any]) -> bool:
    """Whether a follow-up's trigger has actually fired for this founder."""
    if not q.parent_question_id or q.parent_question_id not in answers:
        return False
    if q.trigger_option_id is None:
        return True
    parent_ans = answers[q.parent_question_id]
    given = parent_ans if isinstance(parent_ans, list) else [parent_ans]
    wanted = [t.strip() for t in q.trigger_option_id.split(",") if t.strip()]
    return any(t in given for t in wanted)


def _count_applicable_roots(currency: CurrencyCode, answers: Optional[Dict[str, Any]] = None) -> int:
    """How many questions this founder will actually be asked.

    Follow-ups used to count in the numerator but never the denominator, which was
    survivable while there were three of them. Now that a store already trading is
    asked for four figures of its own, a progress bar that ignored them would count
    twenty-four answers against a total of nineteen. A follow-up counts once its
    trigger has fired - before that it is not a question this founder will see.
    """
    answers = answers or {}
    count = 0
    for q in question_store.list_all():
        if _should_skip_question(q, answers, currency):
            continue
        if q.is_follow_up and not _follow_up_is_live(q, answers):
            continue
        count += 1
    return max(1, count)


def _evaluate_minimum_context(answers: Dict[str, Any], extracted: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Determines whether we have enough context to generate accurate Profit Forecast,
    Cash Leaks, and What to Fix pages if the user chooses to end the chat early.
    Requires: Stage/Mode + Product Category + Geography/Currency.
    """
    missing: List[str] = []
    has_stage = "s1_stage" in answers or "mode_hint" in extracted
    has_category = "s1_category" in answers or "category" in extracted
    has_geo = "s1_geography" in answers or "currency" in extracted or "geography" in extracted

    if not has_stage:
        missing.append("Stage (New Idea vs. Existing Business)")
    if not has_category:
        missing.append("Product Category")
    if not has_geo:
        missing.append("Target Geography / Currency")

    return len(missing) == 0, missing


SELECTED = "selected"
INFERRED = "inferred"


def _describe_answer(card: InteractivePromptCard, value: Any) -> str:
    """How a founder would read an answer back, rather than its internal id."""
    if card.selection_type == "numeric":
        return "Not sure yet" if value == "not_sure" else f"{value:,.0f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)
    wanted = value if isinstance(value, list) else [value]
    labels = [o.label for o in card.options if o.id in wanted]
    return ", ".join(labels) if labels else str(value)


def _collect_inferred(
    answers: Dict[str, Any],
    sources: Dict[str, str],
    catalog: Dict[str, InteractivePromptCard],
    fresh: Optional[set] = None,
) -> List[InferredAnswer]:
    out: List[InferredAnswer] = []
    for qid, value in answers.items():
        if sources.get(qid) != INFERRED:
            continue
        card = catalog.get(qid)
        if card is None:
            continue
        out.append(
            InferredAnswer(
                question_id=qid,
                prompt=card.prompt,
                label=_describe_answer(card, value),
                new_this_turn=qid in (fresh or set()),
            )
        )
    out.sort(key=lambda a: (catalog[a.question_id].stage, catalog[a.question_id].order))
    return out


_NUM_IN_TEXT = re.compile(r"-?\d[\d,]*\.?\d*")

# What a number may be multiplied by when the word comes straight after it.
_SCALE_WORDS = {
    "k": 1_000.0,
    "thousand": 1_000.0,
    "thousands": 1_000.0,
    "lakh": 100_000.0,
    "lakhs": 100_000.0,
    "lac": 100_000.0,
    "lacs": 100_000.0,
    "crore": 10_000_000.0,
    "crores": 10_000_000.0,
    "cr": 10_000_000.0,
    "million": 1_000_000.0,
    "mn": 1_000_000.0,
}
_SCALE_AFTER_NUMBER = re.compile(
    r"\s*(" + "|".join(sorted(_SCALE_WORDS, key=len, reverse=True)) + r")\b"
)


def _numbers_in(text: str) -> List[float]:
    """Numbers in a typed reply, with the scale word that follows them.

    "25k", "25 thousand" and "2 lakh" are how people write these amounts, and
    reading them as 25, 25 and 2 is worse than reading nothing: the figure is
    recorded silently, wearing the founder's own provenance, three to five orders
    of magnitude out. Lakh and crore are the ordinary units here, not a flourish.

    Bare "m" is deliberately absent - too easily metres, or a stray initial.
    """
    out: List[float] = []
    for match in _NUM_IN_TEXT.finditer(text or ""):
        try:
            value = float(match.group(0).replace(",", ""))
        except ValueError:
            continue
        trailing = (text or "")[match.end() : match.end() + 12].lower()
        scale = _SCALE_AFTER_NUMBER.match(trailing)
        if scale:
            value *= _SCALE_WORDS[scale.group(1)]
        out.append(value)
    return out


def _band_contains(option_id: str, value: float) -> bool:
    """Whether a banded option id covers a number.

    Option ids carry their own range: "under_20", "20_35", "above_35",
    "1000_2500". A founder who types "20%" at a margin question has answered it,
    and should not be asked again just because they typed instead of tapping.
    """
    parts = option_id.split("_")
    nums = [float(p) for p in parts if p.replace(".", "", 1).isdigit()]
    if not nums:
        return False
    if parts[0] == "under":
        return value < nums[0]
    if parts[0] in ("above", "over"):
        return value > nums[0]
    if len(nums) >= 2:
        return nums[0] <= value <= nums[1]
    return False


def _bind_free_text(card: InteractivePromptCard, message: str):
    """What a typed reply means for the question on screen, or None.

    Typing an answer rather than tapping one used to bind to nothing: the message
    went to slot extraction, matched no slot, and the same question came back with
    no explanation of why. Anything a founder plainly means here should count.
    """
    text = (message or "").strip()
    if not text:
        return None
    lowered = text.lower()

    if card.selection_type == "numeric":
        nums = _numbers_in(text)
        if not nums:
            return None
        value = nums[0]
        if value < (card.numeric_min or 0):
            return None
        if card.numeric_max is not None and value > card.numeric_max:
            return None
        return value

    options = [o for o in (card.options or []) if not o.is_not_sure]

    def pick(opt):
        return [opt.id] if card.selection_type == "multi_choice" else opt.id

    # An exact id or label, however they capitalised it.
    for opt in options:
        if lowered == opt.id.lower() or lowered == (opt.label or "").lower():
            return pick(opt)

    # Numbers are matched before words. "3" is a substring of the label "About 20
    # to 35", so a founder typing their actual 3% return rate was being recorded as
    # 20-35% - a wrong answer is worse than no answer, because nothing on the
    # screen afterwards admits it was a guess.
    typed = _numbers_in(text)
    if typed:
        # Both edges of a band, as in "20 to 35".
        for opt in options:
            edges = [
                float(part)
                for part in opt.id.split("_")
                if part.replace(".", "", 1).isdigit()
            ]
            if len(edges) >= 2 and typed[:2] == edges[:2]:
                return pick(opt)
        for value in typed:
            for opt in options:
                if _band_contains(opt.id, value):
                    return pick(opt)

    # Their words inside the label, or the label inside their words. Only for
    # something long enough to mean it: a stray character matches far too much.
    if any(ch.isalpha() for ch in lowered) and len(lowered) >= 3:
        for opt in options:
            label = (opt.label or "").lower()
            if label and (lowered in label or label in lowered):
                return pick(opt)
    return None


def _currency_hint(payload: ChatMessageInput) -> CurrencyCode:
    if payload.current_twin is not None:
        return payload.current_twin.currency
    return CurrencyCode.INR


def _looks_like_a_reply(message: str) -> bool:
    """Short enough to be an attempt at the question, not a new description."""
    return len(message.strip().split()) <= 8


def process_chat_turn(payload: ChatMessageInput) -> ChatIntakeResponse:
    """Evaluates a user message or chip click and asks only the direct hierarchy question (no AI commentary)."""
    answers = dict(payload.answers)
    catalog = question_store.as_dict()

    # Anything already recorded but not accounted for came from a conversation saved
    # before sources were tracked. Treat it as the founder's own, which is the cautious
    # reading: it will not be silently overwritten.
    sources: Dict[str, str] = {
        qid: payload.answer_sources.get(qid, SELECTED) for qid in answers
    }
    # Guesses made on this turn, so the chat can show each one as it happens rather than
    # repeating every guess so far above every question.
    inferred_before = {qid for qid, src in sources.items() if src == INFERRED}

    # "That's wrong, ask me again." Discarding the answer is what lets the question come
    # back round, since _pick_next_question skips anything already answered.
    forced_card: Optional[InteractivePromptCard] = None
    if payload.revisit_question_id:
        answers.pop(payload.revisit_question_id, None)
        sources.pop(payload.revisit_question_id, None)
        forced_card = catalog.get(payload.revisit_question_id)

    if payload.selected_question_id and payload.selected_option_ids:
        q_def = catalog.get(payload.selected_question_id)
        raw = payload.selected_option_ids
        # The founder answering is always the last word, including when they are
        # changing an answer they gave earlier.
        sources[payload.selected_question_id] = SELECTED
        if q_def and q_def.selection_type == "multi_choice":
            answers[payload.selected_question_id] = raw
        elif q_def and q_def.selection_type == "numeric":
            # A typed figure arrives as text. Store it as a number so the mapper reads a
            # founder's 600 as 600, and keep an explicit "not sure" as the opt-out it is.
            value = str(raw[0]).strip().replace(",", "")
            if value and value != "not_sure":
                try:
                    parsed = float(value)
                except ValueError:
                    parsed = None
                if parsed is not None and parsed >= (q_def.numeric_min or 0):
                    if q_def.numeric_max is None or parsed <= q_def.numeric_max:
                        answers[payload.selected_question_id] = parsed
            else:
                answers[payload.selected_question_id] = "not_sure"
        else:
            answers[payload.selected_question_id] = raw[0]

    extracted = parse_free_text_metrics(payload.message)
    if payload.message.strip():
        unanswered_summary = [
            {
                "question_id": q.question_id,
                "prompt": q.prompt,
                "selection_type": q.selection_type,
                "options": [{"id": o.id, "label": o.label} for o in q.options],
            }
            for q in question_store.list_all()
            # A question the app answered for itself stays open to revision, so a
            # later message saying "no, it's kitchen storage" can replace an earlier
            # guess of Apparel. Only what the founder chose is off limits.
            if sources.get(q.question_id) != SELECTED
        ]
        gemini_data = extract_slots_with_gemini(payload.message, answers, unanswered_summary)
    else:
        gemini_data = None

    if gemini_data:
        gemini_data.pop("assistant_reply", None)
        raw_inferred = gemini_data.pop("inferred_answers", None)
        for k, v in gemini_data.items():
            if v is not None and k not in extracted:
                if k == "currency" and v in ("INR", "USD"):
                    extracted[k] = CurrencyCode(v)
                elif k == "mode_hint" and v in ("new_idea", "running_business"):
                    extracted[k] = BusinessMode(v)
                else:
                    extracted[k] = v

        # Validate & merge any hierarchy questions Gemini detected as already answered
        if isinstance(raw_inferred, dict):
            for qid, opt_val in raw_inferred.items():
                if qid in catalog and sources.get(qid) != SELECTED:
                    q_obj = catalog[qid]
                    valid_ids = {o.id for o in q_obj.options}
                    if q_obj.selection_type == "multi_choice":
                        vals = opt_val if isinstance(opt_val, list) else [opt_val]
                        filtered = [v for v in vals if v in valid_ids]
                        if filtered:
                            answers[qid] = filtered
                            sources[qid] = INFERRED
                    elif isinstance(opt_val, str) and opt_val in valid_ids:
                        answers[qid] = opt_val
                        sources[qid] = INFERRED

    # Deterministically infer answers from text on every input so answered questions are always skipped
    if payload.message.strip():
        det_inferred = infer_answers_from_text(payload.message, extracted, catalog)
        for qid, val in det_inferred.items():
            if sources.get(qid) != SELECTED:
                answers[qid] = val
                sources[qid] = INFERRED

    # A typed reply to the question on screen. Nothing above binds to the card the
    # founder is actually looking at: the message goes to slot extraction, matches
    # no slot, and the same question comes back with no word about why. Typing
    # "20%" at a margin question, or "about 40" at a numeric one, is an answer.
    unmatched_reply = False
    # Nothing NEW, rather than nothing at all.
    #
    # This used to ask whether slot extraction returned anything, and extraction
    # returns the category and the stage from almost any sentence - including
    # ones already answered. So a reply that taught the model nothing still
    # counted as informative and the nudge stayed silent: type "Home decor" at a
    # question about ad spend and the same question comes straight back, with no
    # word about why and nothing recorded. That is the re-ask founders reported.
    #
    # answers starts as a copy of payload.answers, so anything added or changed
    # above came from this message.
    taught_us_something = any(
        answers.get(qid) != payload.answers.get(qid) for qid in answers
    )
    # Only once a card has actually been on screen. The opening message of a
    # conversation answers nothing - it describes the business - and telling a
    # founder their first sentence could not be matched is a poor hello.
    if payload.message.strip() and not payload.selected_question_id and payload.answers:
        pending = _pick_next_question(dict(payload.answers), _currency_hint(payload))
        if pending is not None and pending.question_id not in answers:
            bound = _bind_free_text(pending, payload.message)
            if bound is not None:
                answers[pending.question_id] = bound
                sources[pending.question_id] = SELECTED
            elif _looks_like_a_reply(payload.message) and not taught_us_something:
                # Said nothing this question wanted, and told us nothing we did
                # not already have. A message that moved the model on is not a
                # failed answer and deserves no complaint.
                unmatched_reply = True

    fresh_guesses = {
        qid for qid, src in sources.items() if src == INFERRED and qid not in inferred_before
    }

    twin, summary = build_twin_from_state(
        answers=answers,
        extracted_text=extracted,
        base_twin=payload.current_twin,
        mode_override=payload.mode_override,
    )
    # The founder's description of their business, set once from the message that
    # gave it. This used to take *every* message, so typing "20%" at a pending
    # question replaced "a luxury candle business, selling on Instagram and at
    # offline stalls" with "20%" - and that line is what the summary page shows
    # back to them under the heading "Here is what we understood". A reply to a
    # question is not a new description of the business. To change it deliberately
    # there is the Edit button on that panel, which routes through onProfileChange.
    if payload.message.strip() and not (twin.idea_summary or "").strip():
        twin.idea_summary = payload.message.strip()

    # Post-unlock continuous chat Q&A / live what-if parameter tuning
    if payload.already_unlocked and payload.message.strip() and not payload.selected_question_id:
        sim = run_full_simulation(twin)
        snapshot = {
            "mode": twin.mode.value,
            "currency": twin.currency.value,
            "net_monthly_profit": sim.baseline.net_monthly_profit,
            "market_avg_profit": sim.market_average.net_monthly_profit,
            "breakeven_orders": sim.baseline.breakeven_orders,
            "top_lever": sim.sensitivity_levers[0].label if sim.sensitivity_levers else "",
            "plain_summary": sim.plain_summary.model_dump() if sim.plain_summary else {},
        }
        ai_answer = answer_post_unlock_question(payload.message, snapshot)
        if not ai_answer:
            ps = sim.plain_summary
            ai_answer = (
                f"Updated your model! {ps.profit_forecast_summary} {ps.what_to_fix_summary}"
                if ps
                else "Updated your Digital Twin and refreshed all 3 forecast pages."
            )
        return ChatIntakeResponse(
            assistant_message=ai_answer,
            route_taken="ready_to_simulate",
            recommended_mode=twin.mode,
            extracted_slots_summary=summary,
            next_card=None,
            answers=answers,
            answer_sources=sources,
            inferred_answers=_collect_inferred(answers, sources, catalog, fresh_guesses),
            twin=twin,
            progress_pct=100,
            answered_count=len(answers),
            total_questions=_count_applicable_roots(twin.currency, answers),
            total_stages=_count_stages(),
            ready_for_forecast=True,
            has_enough_context=True,
            missing_context_hints=[],
            is_post_unlock_qa=True,
        )

    # Path A: User provided >= 3 concrete metrics directly in text
    concrete_keys = {"monthly_visitors", "average_order_value", "customer_acquisition_cost", "daily_packing_limit", "return_rate"}
    matched_concrete = concrete_keys.intersection(extracted.keys())
    if len(matched_concrete) >= 3 and not payload.selected_question_id:
        return ChatIntakeResponse(
            assistant_message="I have enough to model this. Check what I understood, and the result pages open up.",
            route_taken="path_a_direct_metrics",
            recommended_mode=twin.mode,
            extracted_slots_summary=summary,
            next_card=None,
            answers=answers,
            answer_sources=sources,
            inferred_answers=_collect_inferred(answers, sources, catalog, fresh_guesses),
            twin=twin,
            progress_pct=100,
            answered_count=len(answers),
            total_questions=_count_applicable_roots(twin.currency, answers),
            total_stages=_count_stages(),
            ready_for_forecast=True,
            has_enough_context=True,
            missing_context_hints=[],
        )

    # Path B: Strictly follow the Admin Question Hierarchy (skipping everything already answered)
    next_card = forced_card or _pick_next_question(answers, twin.currency, base_twin=twin)
    total_roots = _count_applicable_roots(twin.currency, answers)
    answered_count = len(answers)
    ready = next_card is None
    progress = 100 if ready else min(95, int((answered_count / total_roots) * 100))
    enough_context, missing_hints = _evaluate_minimum_context(answers, extracted)

    if ready:
        route = "ready_to_simulate"
        # The questions no longer open the result pages. They open Our Understanding,
        # and the four result tabs wait until the founder has confirmed the numbers
        # there. Saying otherwise sent them looking for tabs that were still shut.
        msg = (
            "All questions complete. Here is what I understood - check the numbers, and "
            "your Profit Forecast, Cash Leaks, What to Fix and Summary pages open up."
        )
        enough_context = True
    else:
        route = "path_b_guided_chips"
        # Ask the question directly with zero AI filler commentary
        msg = ""
        if unmatched_reply and next_card is not None:
            # Repeating the question with no comment reads as though the app ignored
            # them, which is how a founder learns to distrust it.
            msg = (
                "I could not match that to this question - tap one of the options "
                "below, or type it a different way."
            )

    return ChatIntakeResponse(
        assistant_message=msg,
        route_taken=route,
        recommended_mode=twin.mode,
        extracted_slots_summary=summary,
        next_card=next_card,
        answers=answers,
        answer_sources=sources,
        inferred_answers=_collect_inferred(answers, sources, catalog, fresh_guesses),
        twin=twin,
        progress_pct=progress,
        answered_count=answered_count,
        total_questions=total_roots,
        total_stages=_count_stages(),
        ready_for_forecast=ready,
        has_enough_context=enough_context,
        missing_context_hints=missing_hints,
    )

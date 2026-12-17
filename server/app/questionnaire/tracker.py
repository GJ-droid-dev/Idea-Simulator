"""Hierarchy-driven QuestionnaireStateTracker for direct-question chat intake."""

from __future__ import annotations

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

    fresh_guesses = {
        qid for qid, src in sources.items() if src == INFERRED and qid not in inferred_before
    }

    twin, summary = build_twin_from_state(
        answers=answers,
        extracted_text=extracted,
        base_twin=payload.current_twin,
        mode_override=payload.mode_override,
    )
    if payload.message.strip():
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

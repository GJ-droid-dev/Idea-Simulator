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
    InteractivePromptCard,
)
from app.questionnaire.mapper import build_twin_from_state, parse_free_text_metrics
from app.questionnaire.store import question_store


def _pick_next_question(answers: Dict[str, Any], currency: CurrencyCode) -> Optional[InteractivePromptCard]:
    """Strictly follows the Admin-configured hierarchy: triggered follow-ups first, then Stage/Order sequence."""
    all_questions = question_store.list_all()

    for q in all_questions:
        if not q.is_follow_up or q.question_id in answers:
            continue
        if q.parent_question_id and q.parent_question_id in answers:
            parent_ans = answers[q.parent_question_id]
            matched = (
                q.trigger_option_id in parent_ans
                if isinstance(parent_ans, list)
                else parent_ans == q.trigger_option_id
            )
            if q.trigger_option_id is None or matched:
                return q

    for q in all_questions:
        if q.is_follow_up:
            continue
        if q.question_id == "s5_aov_range_inr" and currency != CurrencyCode.INR:
            continue
        if q.question_id == "s5_aov_range_usd" and currency != CurrencyCode.USD:
            continue
        if q.question_id not in answers:
            return q

    return None


def _count_applicable_roots(currency: CurrencyCode) -> int:
    count = 0
    for q in question_store.list_all():
        if q.is_follow_up:
            continue
        if q.question_id == "s5_aov_range_inr" and currency != CurrencyCode.INR:
            continue
        if q.question_id == "s5_aov_range_usd" and currency != CurrencyCode.USD:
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


def process_chat_turn(payload: ChatMessageInput) -> ChatIntakeResponse:
    """Evaluates a user message or chip click and asks only the direct hierarchy question (no AI commentary)."""
    answers = dict(payload.answers)
    catalog = question_store.as_dict()

    if payload.selected_question_id and payload.selected_option_ids:
        q_def = catalog.get(payload.selected_question_id)
        if q_def and q_def.selection_type == "multi_choice":
            answers[payload.selected_question_id] = payload.selected_option_ids
        else:
            answers[payload.selected_question_id] = payload.selected_option_ids[0]

    extracted = parse_free_text_metrics(payload.message)
    gemini_data = extract_slots_with_gemini(payload.message, answers) if payload.message.strip() else None
    if gemini_data:
        gemini_data.pop("assistant_reply", None)
        for k, v in gemini_data.items():
            if v is not None and k not in extracted:
                if k == "currency" and v in ("INR", "USD"):
                    extracted[k] = CurrencyCode(v)
                elif k == "mode_hint" and v in ("new_idea", "running_business"):
                    extracted[k] = BusinessMode(v)
                else:
                    extracted[k] = v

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
            twin=twin,
            progress_pct=100,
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
            assistant_message="Your Profit Forecast, Cash Leaks, and What to Fix pages are ready.",
            route_taken="path_a_direct_metrics",
            recommended_mode=twin.mode,
            extracted_slots_summary=summary,
            next_card=None,
            answers=answers,
            twin=twin,
            progress_pct=100,
            ready_for_forecast=True,
            has_enough_context=True,
            missing_context_hints=[],
        )

    # Path B: Strictly follow the Admin Question Hierarchy
    if payload.message.strip() and "category" in extracted and "s1_category" not in answers and "s1_category" in catalog:
        answers["s1_category"] = [extracted["category"]]
    if payload.message.strip() and "geography" in extracted and "s1_geography" not in answers and "s1_geography" in catalog:
        answers["s1_geography"] = "pan_india" if extracted["geography"] == "India" else "global"

    next_card = _pick_next_question(answers, twin.currency)
    total_roots = _count_applicable_roots(twin.currency)
    answered_count = len(answers)
    ready = next_card is None
    progress = 100 if ready else min(95, int((answered_count / total_roots) * 100))
    enough_context, missing_hints = _evaluate_minimum_context(answers, extracted)

    if ready:
        route = "ready_to_simulate"
        msg = "All questions complete. Your Profit Forecast, Cash Leaks, and What to Fix pages are unlocked."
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
        twin=twin,
        progress_pct=progress,
        ready_for_forecast=ready,
        has_enough_context=enough_context,
        missing_context_hints=missing_hints,
    )

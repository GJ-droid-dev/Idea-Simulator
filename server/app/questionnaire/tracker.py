"""Intent-triggered QuestionnaireStateTracker for chat-first Gen-AI intake."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.agents.gemini_client import extract_slots_with_gemini, generate_conversational_followup
from app.models.schemas import (
    BusinessMode,
    ChatIntakeResponse,
    ChatMessageInput,
    CurrencyCode,
    InteractivePromptCard,
)
from app.questionnaire.mapper import build_twin_from_state, parse_free_text_metrics
from app.questionnaire.store import question_store


def _pick_next_question(answers: Dict[str, Any], user_text: str, currency: CurrencyCode) -> Optional[InteractivePromptCard]:
    """Selects the next most relevant unanswered question or dynamic follow-up from the live store."""
    t = (user_text or "").lower()
    catalog = question_store.as_dict()
    all_questions = question_store.list_all()

    # 1. Dynamic conditional follow-ups (matches parent_question_id + trigger_option_id)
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

    # 2. Topic-driven intent jumping (Stages 2-5) using live store
    if any(k in t for k in ["price", "margin", "profit", "cost", "aov", "charge"]) and (
        "s5_aov_range_inr" not in answers and "s5_aov_range_usd" not in answers
    ):
        aov_id = "s5_aov_range_inr" if currency == CurrencyCode.INR else "s5_aov_range_usd"
        if aov_id in catalog:
            return catalog[aov_id]

    if any(k in t for k in ["competitor", "amazon", "flipkart", "stand out", "saturated", "moat"]) and "s4_differentiation" not in answers:
        if "s4_differentiation" in catalog:
            return catalog["s4_differentiation"]

    if any(k in t for k in ["market", "demand", "buy this", "customers", "validate"]) and "s2_evidence" not in answers:
        if "s2_evidence" in catalog:
            return catalog["s2_evidence"]

    # 3. Walk ordered non-follow-up questions from live store
    for q in all_questions:
        if q.is_follow_up:
            continue
        # Skip the non-matching currency AOV card
        if q.question_id == "s5_aov_range_inr" and currency != CurrencyCode.INR:
            continue
        if q.question_id == "s5_aov_range_usd" and currency != CurrencyCode.USD:
            continue
        if q.question_id not in answers:
            return q

    return None


def _context_aware_reply(
    selected_qid: Optional[str],
    selected_opts: List[str],
    next_card: Optional[InteractivePromptCard],
    category: str,
    geography: str,
    is_final: bool,
) -> str:
    """Natural, context-specific fallback replies so chat feels conversational even offline."""
    if is_final:
        return (
            f"Everything is mapped out! I've calibrated your {category} Digital Twin for {geography} "
            "using 2024–2025 industry benchmarks. Your Profit Forecast, Cash Leaks, and What to Fix pages are now unlocked."
        )

    if selected_opts == ["not_sure"]:
        return (
            "No worries—I'll keep that flexible and anchor it to 2024–2025 industry averages for now. "
            f"{next_card.prompt if next_card else ''}"
        )

    contextual_intros = {
        "s1_stage": "Great context—that helps tailor whether we focus on launch risk or live unit margins.",
        "s1_category": f"Got it, {category} has distinct return and acquisition dynamics we'll benchmark automatically.",
        "s1_geography": f"Perfect—I've tuned currency and regional market rules for {geography}.",
        "s1_business_type": "Makes sense! That shapes how inventory, fulfillment, and platform take-rates work.",
        "s1_channel": "Good choice—your sales channel directly drives ad costs and platform commissions.",
        "s2_evidence": "Thanks for being candid about validation—we'll reflect this in your priority test plan.",
        "s3_customer_understanding": "Understood—customer feedback strength is one of the biggest predictors of launch success.",
        "s4_differentiation": "Clear positioning helps protect margins when ad costs fluctuate.",
    }
    if selected_qid and selected_qid in contextual_intros:
        return contextual_intros[selected_qid]

    return f"Great start on your {category} concept! Let's dial in a few quick details so your forecast is accurate."


def process_chat_turn(payload: ChatMessageInput) -> ChatIntakeResponse:
    """Evaluates a user message or chip click and routes Path A (direct sim) vs Path B (guided Gen-AI chat)."""
    answers = dict(payload.answers)
    selected_labels: List[str] = []
    catalog = question_store.as_dict()
    if payload.selected_question_id and payload.selected_option_ids:
        q_def = catalog.get(payload.selected_question_id)
        if q_def:
            selected_labels = [o.label for o in q_def.options if o.id in payload.selected_option_ids]
        if q_def and q_def.selection_type == "multi_choice":
            answers[payload.selected_question_id] = payload.selected_option_ids
        else:
            answers[payload.selected_question_id] = payload.selected_option_ids[0]

    extracted = parse_free_text_metrics(payload.message)
    gemini_data = extract_slots_with_gemini(payload.message, answers) if payload.message.strip() else None
    gemini_reply = None
    if gemini_data:
        gemini_reply = gemini_data.pop("assistant_reply", None)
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

    # Path A: User provided >= 3 concrete metrics directly in text
    concrete_keys = {"monthly_visitors", "average_order_value", "customer_acquisition_cost", "daily_packing_limit", "return_rate"}
    matched_concrete = concrete_keys.intersection(extracted.keys())
    if len(matched_concrete) >= 3 and not payload.selected_question_id:
        msg = gemini_reply or (
            f"Got it—I pulled your core numbers ({', '.join(summary)}) and anchored any missing metrics to "
            f"2024–2025 {twin.category} benchmarks. Your Profit Forecast, Cash Leaks, and What to Fix pages are now unlocked!"
        )
        return ChatIntakeResponse(
            assistant_message=msg,
            route_taken="path_a_direct_metrics",
            recommended_mode=twin.mode,
            extracted_slots_summary=summary,
            next_card=None,
            answers=answers,
            twin=twin,
            progress_pct=100,
            ready_for_forecast=True,
        )

    # Path B: Guided conversational Gen-AI flow
    if payload.message.strip() and "category" in extracted and "s1_category" not in answers:
        answers["s1_category"] = [extracted["category"]]
    if payload.message.strip() and "geography" in extracted and "s1_geography" not in answers:
        answers["s1_geography"] = "pan_india" if extracted["geography"] == "India" else "global"

    next_card = _pick_next_question(answers, payload.message, twin.currency)
    total_target = 5
    answered_count = len(answers)
    progress = min(100, int((answered_count / total_target) * 100))
    ready = answered_count >= total_target or next_card is None

    if ready:
        next_card = None
        route = "ready_to_simulate"
        msg = (
            gemini_reply
            or generate_conversational_followup(
                payload.selected_question_id or "",
                selected_labels,
                None,
                twin.category,
                twin.geography,
                True,
            )
            or _context_aware_reply(
                payload.selected_question_id,
                payload.selected_option_ids,
                None,
                twin.category,
                twin.geography,
                True,
            )
        )
    else:
        route = "path_b_guided_chips"
        msg = (
            gemini_reply
            or _context_aware_reply(
                payload.selected_question_id,
                payload.selected_option_ids,
                next_card,
                twin.category,
                twin.geography,
                False,
            )
        )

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
    )

"""Intent-triggered QuestionnaireStateTracker for chat-first intake."""

from __future__ import annotations

from typing import Any, Dict, Optional

from app.agents.gemini_client import extract_slots_with_gemini
from app.models.schemas import (
    BusinessMode,
    ChatIntakeResponse,
    ChatMessageInput,
    CurrencyCode,
    InteractivePromptCard,
)
from app.questionnaire.catalog import CORE_SEQUENCE, QUESTION_CATALOG
from app.questionnaire.mapper import build_twin_from_state, parse_free_text_metrics


def _pick_next_question(answers: Dict[str, Any], user_text: str, currency: CurrencyCode) -> Optional[InteractivePromptCard]:
    """Selects the next most relevant unanswered question or dynamic follow-up."""
    t = (user_text or "").lower()

    # 1. Dynamic follow-up checks first
    btype = answers.get("s1_business_type")
    if btype == "marketplace" and "s1_fu_marketplace" not in answers:
        return QUESTION_CATALOG["s1_fu_marketplace"]
    if btype == "subscription" and "s1_fu_subscription" not in answers:
        return QUESTION_CATALOG["s1_fu_subscription"]
    if btype == "direct_selling" and "s1_fu_direct" not in answers:
        return QUESTION_CATALOG["s1_fu_direct"]

    # 2. Topic-driven intent jumping (Stages 2-5) if user asks about specific topics
    if any(k in t for k in ["price", "margin", "profit", "cost", "aov", "charge"]) and (
        "s5_aov_range_inr" not in answers and "s5_aov_range_usd" not in answers
    ):
        return QUESTION_CATALOG["s5_aov_range_inr" if currency == CurrencyCode.INR else "s5_aov_range_usd"]

    if any(k in t for k in ["competitor", "amazon", "flipkart", "stand out", "saturated", "moat"]) and "s4_differentiation" not in answers:
        return QUESTION_CATALOG["s4_differentiation"]

    if any(k in t for k in ["market", "demand", "buy this", "customers", "validate"]) and "s2_evidence" not in answers:
        return QUESTION_CATALOG["s2_evidence"]

    # 3. Walk remaining unanswered core questions (limit to key slots so chat stays crisp)
    for qid in CORE_SEQUENCE:
        if qid == "s5_aov_range":
            resolved_id = "s5_aov_range_inr" if currency == CurrencyCode.INR else "s5_aov_range_usd"
        else:
            resolved_id = qid

        if resolved_id not in answers:
            return QUESTION_CATALOG[resolved_id]

    return None


def process_chat_turn(payload: ChatMessageInput) -> ChatIntakeResponse:
    """Evaluates a user message or chip click and decides Path A (direct sim) vs Path B (guided chips)."""
    answers = dict(payload.answers)
    if payload.selected_question_id and payload.selected_option_ids:
        q_def = QUESTION_CATALOG.get(payload.selected_question_id)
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

    # Path A: User provided >= 3 concrete operational/financial metrics directly in text
    concrete_keys = {"monthly_visitors", "average_order_value", "customer_acquisition_cost", "daily_packing_limit", "return_rate"}
    matched_concrete = concrete_keys.intersection(extracted.keys())
    if len(matched_concrete) >= 3 and not payload.selected_question_id:
        return ChatIntakeResponse(
            assistant_message=(
                f"Got it — I extracted your core numbers ({', '.join(summary)}) and anchored any missing metrics to "
                f"2024–2025 {twin.category} benchmarks. Your Reality Check and Profit Forecast are ready below."
            ),
            route_taken="path_a_direct_metrics",
            recommended_mode=twin.mode,
            extracted_slots_summary=summary,
            next_card=None,
            answers=answers,
            twin=twin,
            progress_pct=100,
            ready_for_forecast=True,
        )

    # Path B: Guided conversational chips
    # Auto-mark stage/category/geography if strongly inferred from initial message so we don't re-ask obvious things
    if payload.message.strip() and "category" in extracted and "s1_category" not in answers:
        answers["s1_category"] = [extracted["category"]]
    if payload.message.strip() and "geography" in extracted and "s1_geography" not in answers:
        answers["s1_geography"] = "pan_india" if extracted["geography"] == "India" else "global"

    next_card = _pick_next_question(answers, payload.message, twin.currency)
    total_target = 6  # fast 6-turn conversational target before readiness
    answered_count = len(answers)
    progress = min(100, int((answered_count / total_target) * 100))
    ready = answered_count >= 5 or next_card is None

    if next_card is None:
        msg = (
            f"Awesome — I have a clear picture of your {twin.category} venture in {twin.geography}. "
            "I've pre-filled your digital twin with 2024–2025 benchmarks for any 'Not sure yet' items. "
            "Review your Reality Check or jump straight to the Profit Forecast!"
        )
        route = "ready_to_simulate"
    else:
        if gemini_reply:
            msg = gemini_reply
        elif answered_count == 0:
            msg = (
                f"I'd love to help validate your {twin.category} concept before you crunch numbers. "
                "Let's start with a quick tap:"
            )
        elif answers.get(payload.selected_question_id or "") == "not_sure":
            msg = "No problem — I'll mark that as uncertain and anchor it to 2024–2025 industry averages. Next quick check:"
        else:
            msg = "Got it! Let's narrow down the next key piece:"
        route = "path_b_guided_chips"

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

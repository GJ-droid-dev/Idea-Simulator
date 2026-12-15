"""Gemini 3.8 Flash integration for conversational slot extraction & Gen-AI coaching."""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional

try:
    from google import genai  # type: ignore
    from google.genai import types as genai_types  # type: ignore
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def _strip_questions(text: Optional[str]) -> Optional[str]:
    """Removes any sentence ending with '?' so Gemini never adds a competing question."""
    if not text:
        return None
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    statements = [s.strip() for s in sentences if s.strip() and "?" not in s]
    cleaned = " ".join(statements).strip()
    return cleaned or None


def _get_client() -> Optional[Any]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not HAS_GENAI:
        return None
    try:
        return genai.Client(
            api_key=api_key,
            http_options=genai_types.HttpOptions(timeout=10000),
        )
    except Exception:
        return genai.Client(api_key=api_key)


def extract_slots_with_gemini(
    user_message: str,
    answers: Dict[str, Any],
    unanswered_questions: Optional[List[Dict[str, Any]]] = None,
) -> Optional[Dict[str, Any]]:
    """
    Calls Gemini 3.8 Flash to extract e-commerce metrics AND actively infer answers
    for any unanswered hierarchy questions already covered in the user's message.
    """
    client = _get_client()
    if client is None or not user_message.strip():
        return None

    q_context = json.dumps(unanswered_questions or [])
    system_instruction = (
        "You are VentureSim's Intake Extractor. Extract any explicit metrics AND actively detect which "
        "unanswered questions in the hierarchy the user's message ALREADY answers so we skip redundant questions. "
        "Return ONLY valid JSON with optional keys: "
        "category (Apparel|Beauty|Food|Electronics|Home|General), "
        "geography (India|Global), currency (INR|USD), "
        "mode_hint (new_idea|running_business), "
        "monthly_visitors (number), average_order_value (number), "
        "customer_acquisition_cost (number), daily_packing_limit (number), "
        "return_rate (decimal 0-1), starting_cash (number), "
        "inferred_answers (object mapping question_id -> matching option_id or [option_id] from Unanswered Questions ONLY when clearly answered)."
    )

    try:
        resp = client.models.generate_content(
            model=DEFAULT_GEMINI_MODEL,
            contents=(
                f"Existing answers: {json.dumps(answers)}\n"
                f"Unanswered Questions: {q_context}\n"
                f"User message: {user_message}"
            ),
            config={
                "system_instruction": system_instruction,
                "response_mime_type": "application/json",
                "temperature": 0.1,
            },
        )
        text = (resp.text or "").strip()
        if not text:
            return None
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            return None
        return parsed
    except Exception:
        return None


def generate_conversational_followup(
    selected_question_id: str,
    selected_labels: List[str],
    next_prompt: Optional[str],
    category: str,
    geography: str,
    is_final: bool,
) -> Optional[str]:
    """Optional concise Gen-AI acknowledgment when a chip is selected (never adds extra questions)."""
    client = _get_client()
    if client is None:
        return None

    try:
        goal = (
            "Write an upbeat 1-2 sentence synthesis telling the founder their Business "
            "Digital Twin is ready, and that checking the numbers on Our Understanding "
            "opens the Profit Forecast, Cash Leaks, What to Fix and Summary pages. Do "
            "not say those four are unlocked already - they wait on that confirmation."
            if is_final
            else "Acknowledge their selection in 1 concise, encouraging sentence. Do NOT ask any question or include '?'."
        )
        resp = client.models.generate_content(
            model=DEFAULT_GEMINI_MODEL,
            contents=(
                f"Context: {category} venture in {geography}. "
                f"User just answered '{selected_question_id}' with: {', '.join(selected_labels)}. {goal}"
            ),
            config={"temperature": 0.35},
        )
        raw = (resp.text or "").strip()
        return raw if is_final else _strip_questions(raw)
    except Exception:
        return None


def answer_post_unlock_question(
    user_message: str,
    context_snapshot: Dict[str, Any],
) -> Optional[str]:
    """Answers follow-up what-if questions after the 3 forecast pages are unlocked."""
    client = _get_client()
    if client is None or not user_message.strip():
        return None

    try:
        resp = client.models.generate_content(
            model=DEFAULT_GEMINI_MODEL,
            contents=(
                f"Current Simulation Snapshot: {json.dumps(context_snapshot)}\n"
                f"Founder Question: {user_message}"
            ),
            config={
                "system_instruction": (
                    "You are VentureSim AI. Answer the founder's follow-up question concisely in 2-3 sentences "
                    "using ONLY numbers from the provided simulation snapshot. Give actionable advice."
                ),
                "temperature": 0.3,
            },
        )
        text = (resp.text or "").strip()
        return text or None
    except Exception:
        return None

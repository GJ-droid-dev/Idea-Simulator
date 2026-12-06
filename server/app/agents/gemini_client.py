"""Gemini 3.8 Flash integration for conversational slot extraction & founder coaching."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

try:
    from google import genai  # type: ignore
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def extract_slots_with_gemini(
    user_message: str,
    answers: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """
    Calls Gemini 3.8 Flash to extract e-commerce metrics and generate a concise
    conversational response. Returns None if GEMINI_API_KEY is unset or unavailable.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not HAS_GENAI or not user_message.strip():
        return None

    system_instruction = (
        "You are VentureSim's Intake Agent. Extract any explicit e-commerce metrics from the user's message "
        "and return ONLY valid JSON with these optional keys: "
        "category (Apparel|Beauty|Food|Electronics|Home|General), "
        "geography (India|Global), currency (INR|USD), "
        "mode_hint (new_idea|running_business), "
        "monthly_visitors (number), average_order_value (number), "
        "customer_acquisition_cost (number), daily_packing_limit (number), "
        "return_rate (decimal 0-1), starting_cash (number), "
        "assistant_reply (concise 1-2 sentence encouraging response)."
    )

    try:
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model=DEFAULT_GEMINI_MODEL,
            contents=f"Existing answers: {json.dumps(answers)}\nUser message: {user_message}",
            config={
                "system_instruction": system_instruction,
                "response_mime_type": "application/json",
                "temperature": 0.2,
            },
        )
        text = (resp.text or "").strip()
        if not text:
            return None
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None

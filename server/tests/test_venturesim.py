"""Unit and API tests for VentureSim chat intake, mode toggle, math engine, and observations."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

# Ensure server/ is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app
from app.models.schemas import BusinessMode, ChatMessageInput, CurrencyCode, ObservationInput
from app.questionnaire.mapper import build_twin_from_state, parse_free_text_metrics
from app.questionnaire.tracker import process_chat_turn
from app.engine.calculator import compute_observation_delta, run_full_simulation

client = TestClient(app)

ADMIN_EMAIL = "question-editor@example.com"
ADMIN_PASSWORD = "lantern harbour nine spoons"


def signed_in_admin() -> TestClient:
    """A client whose cookie belongs to an admin account.

    Admin used to be a header any caller could present. It is a flag on the
    account now, so a test has to actually be someone.
    """
    from app.auth.passwords import hash_password
    from app.auth.user_store import user_store

    existing = user_store.get_by_email(ADMIN_EMAIL)
    if existing is None:
        existing = user_store.create(ADMIN_EMAIL, hash_password(ADMIN_PASSWORD))
        user_store.mark_verified(existing.id)
    user_store.set_admin(existing.id, True)

    session = TestClient(app)
    res = session.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    assert res.status_code == 200, res.text
    return session


def signed_in_client(email: str) -> TestClient:
    """A TestClient with a verified account's session cookie.

    Verification tokens are only ever in the email body, so this swaps in a
    capturing sender for the duration of the signup.
    """
    import re

    from app.api import auth_routes
    from app.auth.email_sender import email_sender as real_sender

    captured: list[str] = []

    class _Capture:
        def send(self, *, to: str, subject: str, body: str) -> None:
            found = re.search(r"\?verify=([A-Za-z0-9_\-]+)", body)
            if found:
                captured.append(found.group(1))

    auth_routes.email_sender = _Capture()
    try:
        authed = TestClient(app)
        signup = authed.post(
            "/api/v1/auth/signup",
            json={"email": email, "password": "harbour lantern nine spoons"},
        )
        assert signup.status_code == 202, signup.text
        assert captured, "no verification link was issued"
        verified = authed.post("/api/v1/auth/verify", json={"token": captured[-1]})
        assert verified.status_code == 200, verified.text
        return authed
    finally:
        auth_routes.email_sender = real_sender


def test_path_a_direct_metrics_skips_questionnaire():
    resp = process_chat_turn(
        ChatMessageInput(
            message="We do 20 orders/day on Shopify, $85 leggings, 25,000 visitors, $5 test ads, 22% returns"
        )
    )
    assert resp.route_taken == "path_a_direct_metrics"
    assert resp.recommended_mode == BusinessMode.RUNNING_BUSINESS
    assert resp.ready_for_forecast is True
    assert resp.next_card is None
    assert resp.twin.average_order_value.nominal == 85.0
    assert resp.twin.customer_acquisition_cost.nominal == 5.0
    assert resp.twin.daily_packing_limit.nominal == 20.0


def test_path_b_exploring_triggers_inline_chips_and_followups():
    # Turn 1: vague idea -> guided chips
    r1 = process_chat_turn(ChatMessageInput(message="Thinking of starting a pet treats brand in India"))
    assert r1.route_taken == "path_b_guided_chips"
    assert r1.recommended_mode == BusinessMode.NEW_IDEA
    assert r1.twin.currency == CurrencyCode.INR
    assert r1.next_card is not None

    # Turn 2: selecting marketplace triggers marketplace follow-up
    r2 = process_chat_turn(
        ChatMessageInput(
            selected_question_id="s1_business_type",
            selected_option_ids=["marketplace"],
            answers={"s1_stage": "just_idea", "s1_category": ["Pet"], "s1_geography": "pan_india"},
        )
    )
    assert r2.next_card is not None
    assert r2.next_card.question_id == "s1_fu_marketplace"
    assert r2.next_card.is_follow_up is True


def test_not_sure_yet_preserves_unknown_flag_and_uses_benchmark():
    twin, _ = build_twin_from_state(
        answers={"s1_stage": "just_idea", "s5_aov_range_usd": "not_sure"},
        extracted_text={},
    )
    assert twin.mode == BusinessMode.NEW_IDEA
    assert twin.average_order_value.is_unknown is True
    assert twin.average_order_value.nominal > 0


def test_simulation_detects_low_cac_and_packing_bottleneck():
    extracted = parse_free_text_metrics(
        "25,000 visitors, $85 leggings, $5 test ads, 20 orders/day"
    )
    twin, _ = build_twin_from_state(answers={}, extracted_text=extracted, mode_override=BusinessMode.NEW_IDEA)
    sim = run_full_simulation(twin)

    alert_ids = {a.alert_id for a in sim.reality_checks}
    assert "CAC_TOO_LOW" in alert_ids
    assert sim.baseline.startup_payback_months is not None or not sim.baseline.is_profitable
    assert len(sim.sensitivity_levers) == 4


def test_india_cod_rto_check_and_new_idea_experiment():
    twin, _ = build_twin_from_state(
        answers={
            "s1_stage": "just_idea",
            "s1_geography": "pan_india",
            "s1_category": ["Apparel"],
            "s2_evidence": "no_evidence",
        },
        extracted_text={"return_rate": 0.08},
    )
    sim = run_full_simulation(twin)
    alert_ids = {a.alert_id for a in sim.reality_checks}
    assert "IND_LOG_001" in alert_ids
    assert "Q_UNVALIDATED_DEMAND" in alert_ids
    # The badge is the founder-facing label, rewritten out of launch-consultant
    # register. What the test actually cares about is that a pre-launch idea is told
    # to test before it spends, so assert that rather than the exact wording.
    assert sim.recommended_experiment.badge == "TEST THIS FIRST"


def test_running_business_observation_delta_turnaround():
    twin, _ = build_twin_from_state(
        answers={"s1_stage": "already_selling"},
        extracted_text={"customer_acquisition_cost": 38.0, "return_rate": 0.22, "average_order_value": 85.0},
    )
    obs_res = compute_observation_delta(
        twin,
        ObservationInput(actual_cac=36.4, actual_return_rate=0.168, note="After Sizing Quiz"),
    )
    assert obs_res.previous_version == "v1.0"
    assert obs_res.new_version == "v1.1"
    assert obs_res.summary_cards["monthly_gain"] > 0


def test_api_observations_blocked_in_new_idea_mode():
    res = client.post("/api/v1/twin/default", json={"mode": "new_idea", "category": "Apparel", "currency": "USD"})
    assert res.status_code == 200
    twin = res.json()["twin"]
    obs_res = client.post("/api/v1/observations", json={"twin": twin, "observation": {"actual_cac": 30.0}})
    assert obs_res.status_code == 400


def test_admin_endpoints_require_auth_and_support_crud_and_chat_sync():
    # An anonymous caller is not told anything beyond "sign in".
    assert client.get("/api/v1/admin/questions").status_code == 401

    admin = signed_in_admin()
    headers: dict = {}

    # List initial hierarchy
    list_res = admin.get("/api/v1/admin/questions", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 10

    # Create a custom question and verify update + delete + reset
    custom_q = {
        "question_id": "test_custom_q",
        "stage": 1,
        "stage_title": "Understanding the Idea",
        "prompt": "Do you already have a supplier?",
        "selection_type": "single_choice",
        "options": [
            {"id": "yes", "label": "Yes", "is_not_sure": False},
            {"id": "no", "label": "No", "is_not_sure": False},
        ],
        "is_follow_up": False,
        "order": 1,
    }
    create_res = admin.post("/api/v1/admin/questions", headers=headers, json=custom_q)
    assert create_res.status_code == 200

    # Chat should pick up order=1 custom question
    chat_res = client.post("/api/v1/chat/intake", json={"message": "hello", "answers": {}})
    assert chat_res.status_code == 200
    assert chat_res.json()["next_card"]["question_id"] == "test_custom_q"

    # Update prompt
    custom_q["prompt"] = "Updated supplier prompt?"
    upd_res = admin.put("/api/v1/admin/questions/test_custom_q", headers=headers, json=custom_q)
    assert upd_res.status_code == 200
    assert upd_res.json()["prompt"] == "Updated supplier prompt?"

    # Delete and reset defaults
    del_res = admin.delete("/api/v1/admin/questions/test_custom_q", headers=headers)
    assert del_res.status_code == 200
    reset_res = admin.post("/api/v1/admin/questions/reset", headers=headers)
    assert reset_res.status_code == 200


def test_strip_questions_prevents_competing_questions():
    from app.agents.gemini_client import _strip_questions

    raw = "Organic activewear has huge viral potential on TikTok. What starting cash do you have?"
    assert _strip_questions(raw) == "Organic activewear has huge viral potential on TikTok."
    assert _strip_questions("Only a question?") is None


def test_direct_questions_only_and_early_finish_context():
    # Turn 1: zero context -> asks s1_stage, no AI comment
    r1 = process_chat_turn(ChatMessageInput(message="Hello, I need help evaluating my venture"))
    assert r1.assistant_message == ""
    assert r1.has_enough_context is False
    assert r1.next_card is not None
    assert r1.next_card.question_id == "s1_stage"

    # Turn 2: stage answered -> missing category & geography still
    r2 = process_chat_turn(
        ChatMessageInput(
            selected_question_id="s1_stage",
            selected_option_ids=["just_idea"],
            answers=r1.answers,
        )
    )
    assert r2.assistant_message == ""
    assert r2.has_enough_context is False

    # Turn 3: user mentions pet treats + India in general text -> skips category & geography & unlocks Finish & Build
    r3 = process_chat_turn(ChatMessageInput(message="We will sell pet treats across India", answers=r2.answers))
    assert r3.has_enough_context is True
    assert r3.missing_context_hints == []


def test_actively_skips_answered_questions_from_conversation():
    r = process_chat_turn(
        ChatMessageInput(message="I want to launch an organic activewear brand on TikTok with $85 leggings")
    )
    # Stage, Category, Geography, Business Type, Channel, and AOV are all inferred and skipped!
    assert r.answers.get("s1_stage") == "just_idea"
    assert r.answers.get("s1_category") == ["Apparel"]
    assert r.answers.get("s1_geography") == "global"
    assert r.answers.get("s1_business_type") == "direct_selling"
    assert r.answers.get("s1_channel") == "social_media"
    assert r.answers.get("s5_aov_range_usd") == "60_100"
    assert r.has_enough_context is True
    assert r.next_card is not None
    assert r.next_card.question_id not in r.answers


def test_plain_summary_post_unlock_qa_and_chat_history():
    # 1. Plain summary populated on simulation
    sim_res = client.post("/api/v1/twin/default", json={"mode": "new_idea", "category": "Apparel", "currency": "USD"})
    assert sim_res.status_code == 200
    sim_json = sim_res.json()
    ps = sim_json["plain_summary"]
    assert ps["business_state_label"]
    assert len(ps["improvement_suggestions"]) >= 1
    assert len(ps["next_action_steps"]) >= 1

    # 2. Post-unlock continuous chat updates twin & returns Q&A reply
    qa_res = process_chat_turn(
        ChatMessageInput(
            message="What if price point is $95?",
            already_unlocked=True,
            current_twin=sim_json["twin"],
        )
    )
    assert qa_res.is_post_unlock_qa is True
    assert qa_res.twin.average_order_value.nominal == 95.0
    assert qa_res.assistant_message != ""

    # 3. Chat history API stores & lists the caller's own sessions.
    #    History is private now: an anonymous caller gets nothing, and a
    #    signed-in one gets only their own records. See tests/test_auth.py for
    #    the full ownership coverage.
    rec = {
        "session_id": "test_sess_1",
        "title": "Apparel Launch Test",
        "updated_at": "2026-12-10T19:55:00Z",
        "messages": [{"role": "user", "text": "Apparel brand"}],
        "answers": {},
        "is_forecast_unlocked": True,
        "has_enough_context": True,
        "progress": 100,
    }
    assert client.post("/api/v1/history", json=rec).status_code == 401
    assert client.get("/api/v1/history").status_code == 401

    signed_in = signed_in_client("history-smoke@example.com")
    save_res = signed_in.post("/api/v1/history", json=rec)
    assert save_res.status_code == 200
    list_res = signed_in.get("/api/v1/history")
    assert list_res.status_code == 200
    assert any(s["session_id"] == "test_sess_1" for s in list_res.json())


def test_duckdb_parquet_empirical_benchmarks():
    from app.engine.benchmark_sql import benchmark_service

    assert benchmark_service.has_parquet is True
    b = benchmark_service.get_benchmarks("Apparel", "USD")
    assert "real Olist Apparel orders" in b["sample_size"]
    assert b["aov_p50_empirical"] > 0
    assert b["repeat_purchase_rate"] > 0
    assert 0.15 <= b["cogs_percentage"] <= 0.85






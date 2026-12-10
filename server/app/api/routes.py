"""REST API endpoints for VentureSim chat intake, simulation, benchmarks, and live observations."""

from __future__ import annotations

import os
import secrets
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from app.engine.benchmark_sql import benchmark_service
from app.engine.calculator import compute_observation_delta, run_full_simulation
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    ChatIntakeResponse,
    ChatMessageInput,
    ChatSessionRecord,
    CurrencyCode,
    InteractivePromptCard,
    ObservationInput,
    ObservationResponse,
    SimulationResponse,
)
from app.questionnaire.history_store import chat_history_store
from app.questionnaire.mapper import build_twin_from_state
from app.questionnaire.store import question_store
from app.questionnaire.tracker import process_chat_turn

router = APIRouter(prefix="/api/v1")


class DefaultTwinRequest(BaseModel):
    mode: BusinessMode = BusinessMode.NEW_IDEA
    category: str = "Apparel"
    currency: CurrencyCode = CurrencyCode.USD


class ObservationRequest(BaseModel):
    twin: BusinessDigitalTwin
    observation: ObservationInput


class AdminLoginRequest(BaseModel):
    admin_key: str


def _expected_admin_key() -> str:
    return os.getenv("ADMIN_KEY", "venturesim-admin")


def require_admin(x_admin_key: str = Header(default="")) -> None:
    expected = _expected_admin_key()
    if not x_admin_key or not secrets.compare_digest(x_admin_key, expected):
        raise HTTPException(status_code=401, detail="Admin access required. Invalid or missing admin key.")


@router.get("/health")
def health_check() -> Dict[str, str]:
    return {"status": "ok", "service": "venturesim-api"}


@router.get("/questionnaire/schema")
def get_questionnaire_schema() -> Dict[str, Any]:
    return {qid: card.model_dump() for qid, card in question_store.as_dict().items()}


@router.post("/chat/intake", response_model=ChatIntakeResponse)
def chat_intake(payload: ChatMessageInput) -> ChatIntakeResponse:
    return process_chat_turn(payload)


@router.post("/twin/default", response_model=SimulationResponse)
def create_default_twin(req: DefaultTwinRequest) -> SimulationResponse:
    answers: Dict[str, Any] = {}
    extracted: Dict[str, Any] = {"category": req.category, "currency": req.currency}
    if req.currency == CurrencyCode.INR:
        extracted["geography"] = "India"
    twin, _ = build_twin_from_state(answers=answers, extracted_text=extracted, mode_override=req.mode)
    return run_full_simulation(twin)


@router.post("/simulate", response_model=SimulationResponse)
def simulate(twin: BusinessDigitalTwin) -> SimulationResponse:
    return run_full_simulation(twin)


@router.post("/observations", response_model=ObservationResponse)
def apply_observation(req: ObservationRequest) -> ObservationResponse:
    if req.twin.mode != BusinessMode.RUNNING_BUSINESS:
        raise HTTPException(
            status_code=400,
            detail="Live store observations are only enabled in Existing Store / Running Business mode.",
        )
    return compute_observation_delta(req.twin, req.observation)


@router.get("/benchmarks/{category}")
def get_category_benchmarks(category: str, currency: str = "USD") -> Dict[str, Any]:
    return benchmark_service.get_benchmarks(category, currency)


@router.get("/history", response_model=List[ChatSessionRecord])
def list_chat_history() -> List[ChatSessionRecord]:
    return chat_history_store.list_all()


@router.post("/history", response_model=ChatSessionRecord)
def save_chat_history(record: ChatSessionRecord) -> ChatSessionRecord:
    return chat_history_store.upsert(record)


# --- Admin-Only Dynamic Questions Editor Endpoints ---


@router.post("/admin/login")
def admin_login(req: AdminLoginRequest) -> Dict[str, bool]:
    if not secrets.compare_digest(req.admin_key, _expected_admin_key()):
        raise HTTPException(status_code=401, detail="Invalid admin passkey.")
    return {"authorized": True}


@router.get("/admin/questions", dependencies=[Depends(require_admin)], response_model=List[InteractivePromptCard])
def admin_list_questions() -> List[InteractivePromptCard]:
    return question_store.list_all()


@router.post("/admin/questions", dependencies=[Depends(require_admin)], response_model=InteractivePromptCard)
def admin_create_question(card: InteractivePromptCard) -> InteractivePromptCard:
    try:
        return question_store.create(card)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.put("/admin/questions/{question_id}", dependencies=[Depends(require_admin)], response_model=InteractivePromptCard)
def admin_update_question(question_id: str, card: InteractivePromptCard) -> InteractivePromptCard:
    try:
        return question_store.update(question_id, card)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/admin/questions/{question_id}", dependencies=[Depends(require_admin)])
def admin_delete_question(question_id: str) -> Dict[str, str]:
    try:
        question_store.delete(question_id)
        return {"deleted": question_id}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/admin/questions/reset", dependencies=[Depends(require_admin)], response_model=List[InteractivePromptCard])
def admin_reset_questions() -> List[InteractivePromptCard]:
    return question_store.reset_to_defaults()

"""REST API endpoints for VentureSim chat intake, simulation, benchmarks, and live observations."""

from __future__ import annotations

import secrets
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel

from app.auth.dependencies import require_user
from app.config import ADMIN_KEY
from app.engine.benchmark_sql import benchmark_service
from app.engine.calculator import compute_observation_delta, run_full_simulation
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    ChatIntakeResponse,
    ChatMessageInput,
    ChatSessionRecord,
    ChatSessionSummary,
    CurrencyCode,
    InteractivePromptCard,
    ObservationInput,
    ObservationResponse,
    SimulationResponse,
    User,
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
    """The validated admin key. ``app.config`` refuses to boot on a weak one, so
    there is no default to fall back to here."""
    return ADMIN_KEY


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


@router.get("/history", response_model=List[ChatSessionSummary])
def list_chat_history(user: User = Depends(require_user)) -> List[ChatSessionSummary]:
    """The caller's own saved conversations, newest first.

    Summaries only: the full transcript, answers and twin come from
    ``GET /history/{session_id}`` so that a list view never ships one founder's
    whole business model over the wire.
    """
    return chat_history_store.list_summaries_for_user(user.id)


@router.get("/history/{session_id}", response_model=ChatSessionRecord)
def get_chat_session(session_id: str, user: User = Depends(require_user)) -> ChatSessionRecord:
    """One saved conversation, to reopen and keep building on.

    A session the caller does not own answers 404, not 403: whether somebody
    else's session exists is not the caller's business.
    """
    record = chat_history_store.get_for_user(session_id, user.id)
    if record is None:
        raise HTTPException(status_code=404, detail="No saved session with that id.")
    return record


@router.post("/history", response_model=ChatSessionRecord)
def save_chat_history(record: ChatSessionRecord, user: User = Depends(require_user)) -> ChatSessionRecord:
    """Save or update one of the caller's sessions.

    The owner is taken from the login, never from the payload.
    """
    try:
        return chat_history_store.upsert_for_user(record, user.id)
    except PermissionError:
        raise HTTPException(status_code=404, detail="No saved session with that id.")


@router.delete("/history/{session_id}")
def delete_chat_session(session_id: str, user: User = Depends(require_user)) -> Dict[str, str]:
    if not chat_history_store.delete_for_user(session_id, user.id):
        raise HTTPException(status_code=404, detail="No saved session with that id.")
    return {"deleted": session_id}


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


# --- Pre-accounts chat records ---------------------------------------------


@router.get(
    "/admin/history/orphaned",
    dependencies=[Depends(require_admin)],
    response_model=List[ChatSessionSummary],
)
def admin_list_orphaned_history() -> List[ChatSessionSummary]:
    """Saved sessions from before accounts existed, which are served to nobody.

    Titles and timestamps only, so this view does not itself become a way to
    read the ideas it describes.
    """
    return chat_history_store.list_orphaned_summaries()


@router.post(
    "/admin/history/orphaned/{session_id}/assign",
    dependencies=[Depends(require_admin)],
    response_model=ChatSessionSummary,
)
def admin_assign_orphaned_history(session_id: str, user_id: str) -> ChatSessionSummary:
    """Hand one unowned record to a named account, once its owner is known."""
    claimed = chat_history_store.claim_orphan(session_id, user_id)
    if claimed is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No unowned session with that id.",
        )
    return ChatSessionSummary(
        session_id=claimed.session_id,
        title=claimed.title,
        updated_at=claimed.updated_at,
        is_forecast_unlocked=claimed.is_forecast_unlocked,
        progress=claimed.progress,
        message_count=len(claimed.messages or []),
    )

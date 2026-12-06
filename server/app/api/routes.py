"""REST API endpoints for VentureSim chat intake, simulation, benchmarks, and live observations."""

from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.engine.benchmark_sql import benchmark_service
from app.engine.calculator import compute_observation_delta, run_full_simulation
from app.models.schemas import (
    BusinessDigitalTwin,
    BusinessMode,
    ChatIntakeResponse,
    ChatMessageInput,
    CurrencyCode,
    ObservationInput,
    ObservationResponse,
    SimulationResponse,
)
from app.questionnaire.catalog import QUESTION_CATALOG
from app.questionnaire.mapper import build_twin_from_state
from app.questionnaire.tracker import process_chat_turn

router = APIRouter(prefix="/api/v1")


class DefaultTwinRequest(BaseModel):
    mode: BusinessMode = BusinessMode.NEW_IDEA
    category: str = "Apparel"
    currency: CurrencyCode = CurrencyCode.USD


class ObservationRequest(BaseModel):
    twin: BusinessDigitalTwin
    observation: ObservationInput


@router.get("/health")
def health_check() -> Dict[str, str]:
    return {"status": "ok", "service": "venturesim-api"}


@router.get("/questionnaire/schema")
def get_questionnaire_schema() -> Dict[str, Any]:
    return {qid: card.model_dump() for qid, card in QUESTION_CATALOG.items()}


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

from __future__ import annotations

from functools import lru_cache

from fastapi import APIRouter

from app.agent.conversation import handle_conversation
from app.config import get_settings
from app.schemas.request import ChatRequest
from app.schemas.response import ChatResponse
from app.services.recommender import RecommenderService

router = APIRouter()


@lru_cache
def get_recommender_service() -> RecommenderService:
    return RecommenderService(get_settings())


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    service = get_recommender_service()
    return handle_conversation(request.messages, service)


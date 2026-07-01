"""
Pydantic models for the API request / response contracts.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ── Chat ─────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Natural-language question from the user")
    conversation_id: str | None = Field(
        None,
        description="Optional conversation thread ID for multi-turn context",
    )


class SourceCitation(BaseModel):
    tool: str = Field(..., description="Name of the tool that was called")
    data_preview: str = Field(..., description="Preview of the data returned by the tool")


class ChartData(BaseModel):
    chart_type: str = Field(..., description="Type of chart (bar, pie, line, …)")
    title: str = ""
    labels: list[str] = []
    values: list[float | int] = []
    datasets: list[dict[str, Any]] = []


class ChatResponse(BaseModel):
    response: str = Field(..., description="Natural-language answer from the assistant")
    sources: list[SourceCitation] = Field(default_factory=list)
    chart_data: ChartData | None = None
    conversation_id: str = Field(..., description="Thread ID to continue the conversation")


# ── Auth (Bonus) ─────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=6, max_length=71)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── Conversation History (Bonus) ─────────────────────────────────────────────

class ConversationTurn(BaseModel):
    role: str  # "user" | "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ConversationHistoryResponse(BaseModel):
    conversation_id: str
    turns: list[ConversationTurn]

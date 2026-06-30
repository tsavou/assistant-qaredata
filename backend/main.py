"""
FastAPI application – main entry point for the QareData AI Assistant backend.

Endpoints:
  POST /api/chat           – Send a message to the AI assistant
  GET  /api/history/{id}   – Retrieve conversation history (Bonus)
  POST /api/auth/register  – Register a new user (Bonus)
  POST /api/auth/login     – Login and get JWT (Bonus)
"""
from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage

from agent import agent, extract_response
from auth import authenticate_user, decode_token, register_user
from database import Database
from schemas import (
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
    ConversationTurn,
    LoginRequest,
    RegisterRequest,
    SourceCitation,
    TokenResponse,
)

# ── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s",
)
logger = logging.getLogger("qaredata")

# ── In-memory conversation store (Bonus: history) ───────────────────────────

_conversations: dict[str, list[ConversationTurn]] = defaultdict(list)

# ── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting QareData AI Assistant backend…")
    # Warm up the DB connection
    try:
        db = Database.get_db()
        db.list_collection_names()
        logger.info("MongoDB connection OK ✓")
    except Exception as e:
        logger.error(f"MongoDB connection failed: {e}")
    yield
    Database.close()
    logger.info("Backend shutdown complete.")

# ── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="QareData AI Assistant",
    version="1.0.0",
    description="API for the QareData maintenance AI assistant",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Middleware: request logging (Bonus: supervision) ─────────────────────────

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = round((time.time() - start) * 1000, 1)
    logger.info(f"{request.method} {request.url.path} → {response.status_code} ({duration}ms)")
    return response


# ── Auth helpers ─────────────────────────────────────────────────────────────

def _get_current_user(authorization: str | None) -> str | None:
    """Extract username from Bearer token. Returns None if auth is disabled / missing."""
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return decode_token(parts[1])


# ── Routes: Chat ─────────────────────────────────────────────────────────────

@app.post("/api/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    authorization: str | None = Header(None),
):
    """Send a natural-language question to the QareData AI assistant."""
    conversation_id = body.conversation_id or str(uuid.uuid4())

    logger.info(f"[{conversation_id}] User: {body.message[:120]}")

    # Store user turn
    _conversations[conversation_id].append(
        ConversationTurn(role="user", content=body.message, timestamp=datetime.utcnow())
    )

    try:
        result = agent.invoke(
            {"messages": [HumanMessage(content=body.message)]},
            config={"configurable": {"thread_id": conversation_id}},
        )
    except Exception as exc:
        logger.exception(f"[{conversation_id}] Agent error")
        raise HTTPException(status_code=500, detail=str(exc))

    parsed = extract_response(result)

    # Store assistant turn
    _conversations[conversation_id].append(
        ConversationTurn(role="assistant", content=parsed["response"], timestamp=datetime.utcnow())
    )

    logger.info(f"[{conversation_id}] Assistant responded ({len(parsed['sources'])} tool calls)")

    return ChatResponse(
        response=parsed["response"],
        sources=[SourceCitation(**s) for s in parsed["sources"]],
        chart_data=parsed.get("chart_data"),
        conversation_id=conversation_id,
    )


# ── Routes: Conversation History (Bonus) ─────────────────────────────────────

@app.get("/api/history/{conversation_id}", response_model=ConversationHistoryResponse)
async def get_history(conversation_id: str):
    """Retrieve the full turn-by-turn history for a conversation."""
    turns = _conversations.get(conversation_id)
    if turns is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ConversationHistoryResponse(conversation_id=conversation_id, turns=turns)


@app.get("/api/conversations")
async def list_conversations():
    """List all conversation IDs with their turn count."""
    return [
        {"conversation_id": cid, "turns": len(turns), "last_updated": turns[-1].timestamp.isoformat() if turns else None}
        for cid, turns in _conversations.items()
    ]


# ── Routes: Auth (Bonus) ────────────────────────────────────────────────────

@app.post("/api/auth/register", response_model=TokenResponse)
async def register(body: RegisterRequest):
    if not register_user(body.username, body.password):
        raise HTTPException(status_code=409, detail="Username already taken")
    token = authenticate_user(body.username, body.password)
    return TokenResponse(access_token=token)


@app.post("/api/auth/login", response_model=TokenResponse)
async def login(body: LoginRequest):
    token = authenticate_user(body.username, body.password)
    if not token:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return TokenResponse(access_token=token)


# ── Health ───────────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}

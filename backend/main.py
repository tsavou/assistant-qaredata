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
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
import json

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
_conv_owners: dict[str, str] = {}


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

@app.post("/api/chat")
async def chat(
    body: ChatRequest,
    authorization: str | None = Header(None),
):
    """Send a natural-language question to the QareData AI assistant (Streaming)."""
    user = _get_current_user(authorization)
    conversation_id = body.conversation_id or str(uuid.uuid4())

    # Check ownership if the conversation already exists
    if conversation_id in _conv_owners and user:
        if _conv_owners[conversation_id] != user:
            raise HTTPException(status_code=403, detail="Forbidden: Not your conversation")
            
    # Assign ownership for a new conversation if user is logged in
    if user and conversation_id not in _conv_owners:
        _conv_owners[conversation_id] = user

    logger.info(f"[{conversation_id}] User: {body.message[:120]}")

    # Store user turn
    _conversations[conversation_id].append(
        ConversationTurn(role="user", content=body.message, timestamp=datetime.utcnow())
    )

    async def event_generator():
        try:
            # Yield the conversation_id immediately so frontend knows it
            yield f"data: {json.dumps({'type': 'init', 'conversation_id': conversation_id})}\n\n"
            
            final_text = ""
            sources = []
            
            # Use LangChain astream_events v2 to get fine-grained events (tools + text chunks)
            async for event in agent.astream_events(
                {"messages": [HumanMessage(content=body.message)]},
                config={"configurable": {"thread_id": conversation_id}},
                version="v2"
            ):
                kind = event["event"]
                
                # 1. Tool Call Start
                if kind == "on_tool_start":
                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': event['name']})}\n\n"
                    
                # 2. Tool Call End
                elif kind == "on_tool_end":
                    tool_name = event['name']
                    raw_output = str(event['data'].get('output', ''))
                    
                    # Vulgarize tool name
                    titles = {
                        "list_buildings": "Consultation des bâtiments",
                        "get_equipment_for_building": "Recherche des équipements",
                        "get_interventions": "Historique des interventions",
                        "check_overdue_maintenance": "Vérification des retards",
                        "get_service_providers": "Annuaire des prestataires",
                        "get_maintenance_summary": "Résumé de maintenance",
                        "find_equipment_without_recent_intervention": "Recherche d'équipements non entretenus",
                        "get_upcoming_interventions": "Interventions prévues",
                    }
                    nice_name = titles.get(tool_name, tool_name)
                    
                    # Vulgarize output preview
                    try:
                        import json as _json
                        parsed = _json.loads(raw_output)
                        if isinstance(parsed, list):
                            nice_preview = f"{len(parsed)} résultat(s) récupéré(s) depuis la base de données."
                        elif isinstance(parsed, dict):
                            nice_preview = "Données récupérées avec succès."
                        else:
                            nice_preview = str(parsed)[:150]
                    except Exception:
                        if raw_output and "Aucun" in raw_output:
                            nice_preview = raw_output
                        else:
                            nice_preview = "Recherche effectuée dans la base."
                            
                    sources.append({"tool": nice_name, "data_preview": nice_preview})
                    yield f"data: {json.dumps({'type': 'tool_end', 'tool': tool_name})}\n\n"
                
                # 3. Chat Model Streaming Text
                elif kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if getattr(chunk, "content", None) and isinstance(chunk.content, str):
                        final_text += chunk.content
                        yield f"data: {json.dumps({'type': 'chunk', 'content': chunk.content})}\n\n"

            # After stream completes, parse chart data if any
            from agent import _extract_chart_data
            chart_data = _extract_chart_data(final_text)
            
            # Send the final 'done' event with sources and chart
            final_payload = {
                "type": "done",
                "sources": sources,
                "chart_data": chart_data
            }
            yield f"data: {json.dumps(final_payload)}\n\n"
            
            # Store assistant turn in history
            _conversations[conversation_id].append(
                ConversationTurn(role="assistant", content=final_text, timestamp=datetime.utcnow())
            )
            logger.info(f"[{conversation_id}] Assistant finished streaming.")
            
        except Exception as exc:
            logger.exception(f"[{conversation_id}] Streaming error")
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ── Routes: Conversation History (Bonus) ─────────────────────────────────────

@app.get("/api/history/{conversation_id}", response_model=ConversationHistoryResponse)
async def get_history(conversation_id: str, authorization: str | None = Header(None)):
    """Retrieve the full turn-by-turn history for a conversation."""
    user = _get_current_user(authorization)
    
    if conversation_id in _conv_owners and user:
        if _conv_owners[conversation_id] != user:
            raise HTTPException(status_code=403, detail="Forbidden: Not your conversation")

    turns = _conversations.get(conversation_id)
    if turns is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ConversationHistoryResponse(conversation_id=conversation_id, turns=turns)


@app.get("/api/conversations")
async def list_conversations(authorization: str | None = Header(None)):
    """List all conversation IDs with their turn count for the current user."""
    user = _get_current_user(authorization)
    
    # Filter by user if logged in, else return empty list (since all should be auth'd ideally)
    if not user:
        return []

    return [
        {
            "conversation_id": cid,
            "title": turns[0].content[:40] + ("..." if len(turns[0].content) > 40 else "") if turns else f"Conversation {cid[:6]}",
            "turns": len(turns),
            "last_updated": turns[-1].timestamp.isoformat() if turns else None
        }
        for cid, turns in _conversations.items()
        if _conv_owners.get(cid) == user
    ]


# ── Routes: Auth (Bonus) ────────────────────────────────────────────────────

@app.get("/api/auth/me")
async def get_me(authorization: str | None = Header(None)):
    """Return the username of the currently authenticated user."""
    user = _get_current_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {"username": user}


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


# ── Routes: Dashboard (Bonus) ────────────────────────────────────────────────

@app.get("/api/dashboard")
async def dashboard_data(authorization: str | None = Header(None)):
    """Fetch dashboard KPIs and critical alerts."""
    # Basic auth check
    if authorization:
        _get_current_user(authorization)
        
    try:
        db = Database.get_db()
        
        # Total buildings (copropriétés)
        buildings_count = db["datasets"].count_documents({"name": {"$regex": "copropri", "$options": "i"}})
        
        # Total equipments (assets)
        equipments_count = db["assets"].count_documents({})
        
        # Overdue maintenances (find where status is "en retard" or dueDate < now)
        now = datetime.utcnow()
        overdue_interventions = db["interventions"].count_documents({
            "status": {"$in": ["planifié", "en retard", "Planifié", "En retard", "A faire"]},
            "date": {"$lt": now}
        })
        
        # Fetch 5 most critical alerts
        cursor = db["interventions"].aggregate([
            {"$match": {"status": {"$in": ["planifié", "en retard", "Planifié", "En retard", "A faire"]}, "date": {"$lt": now}}},
            {"$lookup": {
                "from": "assets",
                "localField": "assetId",
                "foreignField": "shortUid",
                "as": "equipment"
            }},
            {"$unwind": {"path": "$equipment", "preserveNullAndEmptyArrays": True}},
            {"$sort": {"date": 1}},
            {"$limit": 5}
        ])
        
        alerts = []
        for doc in cursor:
            eq_name = "Équipement inconnu"
            if "equipment" in doc and doc["equipment"]:
                # Try to extract name from properties
                props = doc["equipment"].get("properties", [])
                for p in props:
                    if p.get("dataName") == "Nom / Identifiant":
                        eq_name = p.get("value", eq_name)
                        break

            alerts.append({
                "type": "Critique",
                "message": f"Retard: {doc.get('label', 'Intervention')} sur {eq_name}",
                "date": doc.get("date").isoformat() if doc.get("date") else None
            })
            
        return {
            "kpis": {
                "buildings": buildings_count,
                "equipments": equipments_count,
                "overdue": overdue_interventions
            },
            "alerts": alerts
        }
    except Exception as e:
        logger.exception("Dashboard error")
        raise HTTPException(status_code=500, detail="Could not load dashboard data")


# ── Health ───────────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}

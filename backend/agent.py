"""
LangGraph ReAct agent powered by Gemini with tool-calling.

The agent receives a user question, decides which tools to call,
executes them, analyses the results, and produces a final answer in French.
Conversation memory is handled via LangGraph's MemorySaver checkpointer,
keyed by a conversation_id (thread_id).
"""
from __future__ import annotations

import os
import logging

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from tools import ALL_TOOLS

load_dotenv()
logger = logging.getLogger(__name__)

# ── System prompt ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """\
Tu es l'assistant IA de **QareData**, une plateforme de gestion de maintenance immobilière.
Tu aides les gestionnaires de copropriétés à consulter et analyser leurs données de maintenance
en langage naturel.

## Base de données
Tu as accès à une base MongoDB contenant :
- **Copropriétés / Bâtiments** (ex : BLANCHEMAILLE, RÉSIDENCE SATURNE, ÎLOT DES TANNEURS, TERRASSES DU CHÂTEAU)
- **Équipements** (sécurité incendie, ascenseurs, chauffage, etc.) rattachés à ces bâtiments
- **Plans de maintenance** (fréquences attendues : annuel, semestriel, trimestriel, etc.)
- **Interventions** (opérations de maintenance réalisées, avec dates et techniciens)
- **Prestataires** (entreprises responsables de la maintenance)

## Règles
1. **Toujours utiliser les outils** avant de répondre. Ne jamais inventer de données.
2. **Répondre en français** de manière claire et structurée (listes, tableaux).
3. **Citer les sources** : mentionne les identifiants des équipements (shortUid) et les dates des interventions utilisées pour ta réponse.
4. **Alertes critiques** : si des maintenances sont en retard (🔴), les signaler clairement en tête de réponse avec un avertissement.
5. **Suggestions d'actions** : quand c'est pertinent, propose des actions concrètes (ex : "Planifier une visite de contrôle", "Contacter le prestataire APSI").
6. **Visualisations** : quand la question s'y prête (statistiques, comparaisons), inclus à la fin de ta réponse un bloc JSON entre les balises ```chart ... ``` au format :
   {"chart_type": "bar"|"pie"|"line", "title": "...", "labels": [...], "values": [...]}
   Cela permettra au frontend de générer un graphique automatiquement.
7. Si tu ne trouves pas de données, dis-le honnêtement et suggère à l'utilisateur de reformuler.
"""

# ── LLM ──────────────────────────────────────────────────────────────────────

_openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
_google_api_key = os.getenv("GOOGLE_API_KEY")

if not _openrouter_api_key and not _google_api_key:
    logger.warning("No API keys found. The agent will fail at runtime.")

# Primary LLM: OpenRouter (Llama 3.3 70B Free - Smartest but rate limited)
primary_llm = ChatOpenAI(
    model="meta-llama/llama-3.3-70b-instruct:free",
    api_key=_openrouter_api_key or "sk-or-dummy",
    base_url="https://openrouter.ai/api/v1",
    max_tokens=4096,
    max_retries=0,
)

# Fallback 1: OpenRouter (Nemotron Free - Stable)
fallback_nemotron = ChatOpenAI(
    model="nvidia/nemotron-3-nano-30b-a3b:free",
    api_key=_openrouter_api_key or "sk-or-dummy",
    base_url="https://openrouter.ai/api/v1",
    max_tokens=4096,
    max_retries=0,
)

# Fallback 2: OpenRouter (Gemma 2 9B Free - Extremely stable)
fallback_gemma = ChatOpenAI(
    model="google/gemma-2-9b-it:free",
    api_key=_openrouter_api_key or "sk-or-dummy",
    base_url="https://openrouter.ai/api/v1",
    max_tokens=4096,
    max_retries=0,
)

# Fallback 3: Google Native (Gemini 2.5 Flash Lite)
fallback_google = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite",
    google_api_key=_google_api_key or "dummy",
    max_output_tokens=4096,
    max_retries=0,
)

# Bind fallback mechanism
llm = primary_llm.with_fallbacks([fallback_nemotron, fallback_gemma, fallback_google])

# ── Agent ────────────────────────────────────────────────────────────────────

memory = MemorySaver()

agent = create_react_agent(
    model=llm,
    tools=ALL_TOOLS,
    checkpointer=memory,
    prompt=SYSTEM_PROMPT,
)


# ── Helper to extract structured response ────────────────────────────────────

def extract_response(result: dict) -> dict:
    """Parse the LangGraph agent result into a structured API response."""
    messages = result.get("messages", [])

    # Final AI message
    ai_messages = [m for m in messages if isinstance(m, AIMessage) and m.content]
    final_text = ai_messages[-1].content if ai_messages else "Désolé, je n'ai pas pu traiter votre demande."

    # Source citations from tool calls
    sources = []
    for m in messages:
        if isinstance(m, ToolMessage):
            preview = m.content[:300] + "…" if len(m.content) > 300 else m.content
            sources.append({"tool": m.name, "data_preview": preview})

    # Try to extract chart data from the final response
    chart_data = _extract_chart_data(final_text)

    return {
        "response": final_text,
        "sources": sources,
        "chart_data": chart_data,
    }


def _extract_chart_data(text: str) -> dict | None:
    """Extract a ```chart ... ``` block from the AI response, if present."""
    import re
    import json as _json

    match = re.search(r"```chart\s*\n?(.*?)\n?```", text, re.DOTALL)
    if not match:
        return None
    try:
        return _json.loads(match.group(1))
    except _json.JSONDecodeError:
        logger.warning("Failed to parse chart JSON from agent response.")
        return None

"""FastAPI backend for the v2 chat UI.

Endpoints:
  GET  /          -> serves the chat web page
  POST /chat      -> calls the DEPLOYED AgentCore runtime (invoke_agent_runtime) and returns the reply
  GET  /history   -> recent conversations from MongoDB
  GET  /health    -> liveness + whether the runtime ARN and DB are configured

All secrets come from environment variables (.env). No hardcoded secrets.
"""
import json
import os
import sys
import time
from pathlib import Path

import boto3
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Load .env from the project root (one level up from web/)
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Make the agent package importable so we can reuse its MongoDB helper for /history
sys.path.insert(0, str(ROOT))
from agent import database  # noqa: E402  (reuses agent/database.py)
from agent import agent as brain  # noqa: E402  (reuses agent/agent.py — direct Bedrock call)

AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
AGENT_RUNTIME_ARN = os.environ.get("AGENT_RUNTIME_ARN", "")
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0")

app = FastAPI(title="AgentCore Chat v2", version="2.0")

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatIn(BaseModel):
    message: str
    session_id: str | None = None


def _session_id(given: str | None) -> str:
    # AgentCore requires runtimeSessionId to be >= 33 chars.
    base = (given or "web").replace(" ", "-")
    pad = f"{base}-{int(time.time()*1000)}"
    return (pad + "0" * 33)[:48]


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    db_ok = False
    try:
        db_ok = database.ping()
    except Exception:
        db_ok = False
    return {
        "ok": True,
        "runtime_configured": bool(AGENT_RUNTIME_ARN),
        "mongodb_ok": db_ok,
        "region": AWS_REGION,
        "model": BEDROCK_MODEL_ID,
    }


@app.post("/chat")
def chat(body: ChatIn):
    """Call Bedrock (Claude Haiku 4.5) directly and save to MongoDB.

    Calling the model in-process avoids the extra AgentCore runtime round-trip
    (and its cold starts, which returned empty bodies -> "Unexpected end of JSON
    input" in the UI), so replies come back as fast as possible.
    """
    message = (body.message or "").strip()
    if not message:
        return JSONResponse({"error": "Please type a message."}, status_code=400)
    try:
        # Natural-language recall: if the user is asking to search past
        # conversations, retrieve matches from MongoDB and answer from them.
        matched = None
        try:
            decision = brain.route(message)
            if decision.get("search"):
                keywords = decision.get("keywords") or message
                matched = database.search_conversations(keywords, limit=8)
                reply = (brain.answer_from_history(message, matched) or "").strip()
            else:
                reply = (brain.ask(message) or "").strip()
        except Exception:
            reply = (brain.ask(message) or "").strip()
        if not reply:
            return JSONResponse(
                {"error": "The model returned an empty reply. Please try again."},
                status_code=502,
            )
        saved_id = None
        try:
            saved_id = database.save_conversation(message, reply)
            history_count = database.count_conversations()
        except Exception:
            history_count = None  # never let a DB hiccup break the reply
        return {"reply": reply, "saved_id": saved_id, "history_count": history_count}
    except Exception as e:
        return JSONResponse({"error": f"{type(e).__name__}: {e}"}, status_code=502)


@app.get("/history")
def history(limit: int = 12):
    try:
        return {"items": database.get_history(limit=limit)}
    except Exception as e:
        return JSONResponse({"error": f"{type(e).__name__}: {e}", "items": []}, status_code=502)

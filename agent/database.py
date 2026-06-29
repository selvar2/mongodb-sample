"""MongoDB helper — save and read conversations. Connection string comes from env."""
from datetime import datetime, timezone

from pymongo import MongoClient

try:
    from . import config  # package context (FastAPI: agent.database)
except ImportError:
    import config  # flattened in the AgentCore container (/app)

_client: MongoClient | None = None


def _collection():
    """Lazily open one MongoClient and return the conversations collection."""
    global _client
    if _client is None:
        _client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=8000)
    return _client[config.MONGODB_DATABASE][config.MONGODB_COLLECTION]


def ping() -> bool:
    """Return True if the database answers a ping."""
    _collection().database.command("ping")
    return True


def save_conversation(user_message: str, ai_reply: str) -> str:
    """Store one user message + AI reply. Returns the new document id as a string."""
    doc = {
        "user_message": user_message,
        "ai_reply": ai_reply,
        "created_at": datetime.now(timezone.utc),
    }
    result = _collection().insert_one(doc)
    return str(result.inserted_id)


def count_conversations() -> int:
    """Fast count of stored conversations (avoids fetching documents)."""
    return _collection().count_documents({})


def get_history(limit: int = 10) -> list[dict]:
    """Return the most recent saved conversations (newest first)."""
    docs = (
        _collection()
        .find({}, {"user_message": 1, "ai_reply": 1, "created_at": 1})
        .sort("created_at", -1)
        .limit(limit)
    )
    history = []
    for d in docs:
        d["_id"] = str(d["_id"])
        if isinstance(d.get("created_at"), datetime):
            d["created_at"] = d["created_at"].isoformat()
        history.append(d)
    return history

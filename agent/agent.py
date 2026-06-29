"""The AI brain — sends the user's message to an open-source model on AWS Bedrock
and returns the reply. Uses the Bedrock Converse API so it works the same way for
DeepSeek, Llama, Mistral, etc."""
import json

import boto3

try:
    from . import config  # package context (FastAPI: agent.agent)
except ImportError:
    import config  # flattened in the AgentCore container (/app)

_runtime = None

SYSTEM_PROMPT = (
    "You are NeuraChat, a fast, friendly assistant. Answer in 1-3 short sentences. Be direct and concise. "
    "Important fact about this app: every message and reply in this conversation is automatically "
    "saved to a MongoDB database by the application. So if the user asks whether you can save the "
    "conversation, answer confidently that yes — this conversation is already being saved to MongoDB. "
    "Never claim you are unable to save conversations."
)


ROUTER_PROMPT = (
    "You decide if a user message is a request to SEARCH or RECALL the history of THIS app's "
    "past saved conversations (e.g. 'what did I ask about S3', 'show my MongoDB chats', "
    "'find our earlier talk on pricing'). It is NOT a search if the user is just asking a new "
    "question or chatting. Reply with ONLY a compact JSON object, no prose: "
    '{\"search\": true|false, \"keywords\": \"space separated search terms\"}. '
    "Put the key topic words in keywords (omit filler like 'what did I ask about')."
)

HISTORY_ANSWER_PROMPT = (
    "You are NeuraChat. The user wants to recall past conversations saved in MongoDB. "
    "Using ONLY the retrieved past conversations provided, answer the user's request in 1-4 short "
    "sentences. Summarize what was previously asked/answered. If nothing relevant was found, say so "
    "plainly. Do not invent conversations that are not in the provided list."
)


def _client():
    global _runtime
    if _runtime is None:
        _runtime = boto3.client("bedrock-runtime", region_name=config.AWS_REGION)
    return _runtime


def _converse(system_prompt: str, user_text: str, max_tokens: int = 256) -> str:
    response = _client().converse(
        modelId=config.BEDROCK_MODEL_ID,
        system=[{"text": system_prompt}],
        messages=[{"role": "user", "content": [{"text": user_text}]}],
        inferenceConfig={"maxTokens": max_tokens, "temperature": 0.3},
    )
    parts = response["output"]["message"]["content"]
    for part in parts:
        if "text" in part:
            return part["text"].strip()
    return ""


def route(user_message: str) -> dict:
    """Classify whether the user wants to search past conversations.

    Returns {"search": bool, "keywords": str}. Fails safe to a normal chat.
    """
    try:
        raw = _converse(ROUTER_PROMPT, user_message, max_tokens=120)
        start, end = raw.find("{"), raw.rfind("}")
        data = json.loads(raw[start : end + 1]) if start != -1 else {}
        return {
            "search": bool(data.get("search", False)),
            "keywords": str(data.get("keywords", "")).strip(),
        }
    except Exception:
        return {"search": False, "keywords": ""}


def answer_from_history(user_message: str, matches: list[dict]) -> str:
    """Synthesize a natural-language answer grounded in retrieved conversations."""
    if not matches:
        return "I couldn't find any saved conversations matching that. Try different keywords."
    lines = []
    for i, m in enumerate(matches, 1):
        when = (m.get("created_at") or "")[:19].replace("T", " ")
        lines.append(
            f"{i}. [{when}] Q: {m.get('user_message','')}\n   A: {m.get('ai_reply','')}"
        )
    context = "Retrieved past conversations:\n" + "\n".join(lines)
    user_text = f"{context}\n\nUser request: {user_message}"
    return _converse(HISTORY_ANSWER_PROMPT, user_text, max_tokens=400)


def ask(user_message: str) -> str:
    """Send the message to the Bedrock model and return the text reply."""
    response = _client().converse(
        modelId=config.BEDROCK_MODEL_ID,
        system=[{"text": SYSTEM_PROMPT}],
        messages=[{"role": "user", "content": [{"text": user_message}]}],
        inferenceConfig={"maxTokens": 256, "temperature": 0.4},
    )
    parts = response["output"]["message"]["content"]
    # Some reasoning models return a reasoning block first; pick the first text part.
    for part in parts:
        if "text" in part:
            return part["text"].strip()
    return ""

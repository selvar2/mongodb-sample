"""Configuration — all values come from environment variables (no hardcoded secrets)."""
import os


def _get(name: str, default: str | None = None, required: bool = False) -> str:
    val = os.environ.get(name, default)
    if required and not val:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            f"Set it in your shell or .env (see .env.example)."
        )
    return val or ""


# MongoDB Atlas connection (secret — provided via env only)
MONGODB_URI = _get("MONGODB_URI", required=True)
MONGODB_DATABASE = _get("MONGODB_DATABASE", "ai_agentcore_test_db")
MONGODB_COLLECTION = _get("MONGODB_COLLECTION", "conversations")

# AWS Bedrock
AWS_REGION = _get("AWS_REGION", "us-east-1")
# Model on Bedrock. Default: Claude Haiku 4.5 (fastest + cheapest Claude) via the
# US cross-region inference profile. Override with BEDROCK_MODEL_ID.
BEDROCK_MODEL_ID = _get("BEDROCK_MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0")

"""The AI brain — sends the user's message to an open-source model on AWS Bedrock
and returns the reply. Uses the Bedrock Converse API so it works the same way for
DeepSeek, Llama, Mistral, etc."""
import boto3

try:
    from . import config  # package context (FastAPI: agent.agent)
except ImportError:
    import config  # flattened in the AgentCore container (/app)

_runtime = None

SYSTEM_PROMPT = (
    "You are a fast, friendly assistant. Answer in 1-3 short sentences. Be direct and concise. "
    "If the user asks you to save the conversation, confirm that it will be saved."
)


def _client():
    global _runtime
    if _runtime is None:
        _runtime = boto3.client("bedrock-runtime", region_name=config.AWS_REGION)
    return _runtime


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

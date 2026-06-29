"""AgentCore entrypoint.

When deployed to AWS Bedrock AgentCore Runtime, AgentCore calls `invoke(payload)`.
The payload is a JSON object like: {"prompt": "Hello, can you save this conversation?"}

Flow: take the user's message -> ask the Bedrock model -> save both to MongoDB ->
return the reply plus the saved id and recent history.

Run locally with:  python -m app.main "your message here"
"""
import sys

from bedrock_agentcore import BedrockAgentCoreApp

try:
    from . import agent, database  # package context
except ImportError:
    import agent, database  # flattened in the AgentCore container (/app)

app = BedrockAgentCoreApp()


def handle(prompt: str) -> dict:
    """Core logic shared by the AgentCore entrypoint and local runs."""
    if not prompt:
        return {"error": "Please provide a 'prompt'."}
    reply = agent.ask(prompt)
    saved_id = database.save_conversation(prompt, reply)
    return {
        "reply": reply,
        "saved_id": saved_id,
        "history_count": database.count_conversations(),
    }


@app.entrypoint
def invoke(payload: dict) -> dict:
    """AgentCore calls this. `payload` is the JSON the caller sent."""
    prompt = (payload or {}).get("prompt", "")
    return handle(prompt)


if __name__ == "__main__":
    # Two modes:
    #   Local test:  python -m app.main --local "your message here"
    #   Server mode (what AgentCore runs in the container):  python -m app.main
    if len(sys.argv) > 1 and sys.argv[1] == "--local":
        msg = " ".join(sys.argv[2:]) or "Hello, can you save this conversation?"
        print(f"\nUser: {msg}")
        result = handle(msg)
        print(f"\nAI reply: {result.get('reply')}")
        print(f"Saved to MongoDB with id: {result.get('saved_id')}")
        print(f"Total conversations stored: {result.get('history_count')}")
    else:
        # Start the AgentCore HTTP server so the runtime stays alive and serves requests.
        app.run()

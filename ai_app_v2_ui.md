# 💬 NeuraChat — v2 Web UI over AgentCore

*A pretty chat web page for our AI agent. Beginner-friendly — even a 10-year-old can follow along.*

## 🤔 What is this?

In **v1**, our AI was like a **robot with no face** 🤖 — you could only talk to it by typing commands in a black box (the terminal).

In **v2**, we gave the robot a **beautiful face**: a web page called **NeuraChat**. You type in a chat box and answers pop up in bubbles, just like texting a friend! 📱

Behind the scenes it still uses the same brain: **DeepSeek** (the AI living on AWS Bedrock) and **MongoDB Atlas** (the notebook that remembers chats). The brand-new part is a **FastAPI web server** that connects the pretty page to the agent.

> 🧒 **Picture it:** v1 = talking through a keyhole. v2 = a real front door with a doorbell and a window. Same house, much friendlier!

## 🗂️ Table of Contents

- [How the pieces connect (architecture)](#-how-the-pieces-connect)
- [What's new in v2 vs v1](#-whats-new-in-v2-vs-v1)
- [Project folder map](#-project-folder-map)
- [What you need first](#-what-you-need-first)
- [Step-by-step build & deploy](#️-step-by-step-build--deploy)
- [The key code](#-the-key-code)
- [UI tour](#-ui-tour--what-the-page-has)
- [Testing](#-testing--does-it-really-work)
- [Troubleshooting](#-troubleshooting-real-bumps-we-hit)
- [Keeping secrets safe](#-keeping-secrets-safe)
- [Final checklist](#-final-checklist)

## 🔗 How the pieces connect

When you press **Send**, your message takes a little journey and comes back as an answer:

```
Browser (NeuraChat UI)
        │  you type a message + press Send
        ▼
FastAPI  /chat
        │  boto3 invoke_agent_runtime(...)
        ▼
AWS Bedrock AgentCore runtime (mongoaiappv2)
        │  DeepSeek writes a reply + saves it
        ▼
MongoDB Atlas (the notebook)
        │  JSON answer travels back
        ▼
Browser — answer appears in a chat bubble 💬
```

> 🧒 Like ordering pizza: you order (browser) → the phone line carries it (FastAPI) → the kitchen cooks (AgentCore + DeepSeek) → they write it in their order book (MongoDB) → the pizza comes back to you (the bubble).

![NeuraChat welcome screen — status dots, suggestion chips, history, badges.](docs/screenshots/01-ui-home.png)

## ✨ What's new in v2 vs v1

| Thing | v1 (old) | v2 (new) |
|---|---|---|
| How you talk to it | Command line only 🖥️ | A pretty web page 💬 |
| Backend | none | FastAPI with `/chat`, `/history`, `/health` |
| How it's built & deployed | Finch (build on your laptop) | AWS CodeBuild (builds in the cloud ☁️) |
| The old version | — | Kept safe and untouched in its own folder |

> ✅ No Docker or Finch needed anymore! CodeBuild does the heavy building up in the cloud for us.

## 📁 Project folder map

```
agentcore-chat-ui-v2/
  agent/                  # the brain (CodeBuild-deployed)
    config.py
    database.py
    agent.py
    main.py
    __init__.py
    requirements.txt
  web/
    server.py             # FastAPI server
    static/
      index.html          # the stunning UI
      style.css
      app.js
  docs/screenshots/
  requirements.txt
  .env.example
  .gitignore
  README.md
  ai_app_v2_ui.md
  ai_app_v2_ui.html
```

## 🎒 What you need first

- **Python 3.10 or newer** (we used Python 3.14).
- An **AWS account** with Bedrock turned on in `us-east-1`, and an AgentCore runtime already deployed.
- A **MongoDB Atlas** cluster (the cloud notebook).
- The **bedrock-agentcore-starter-toolkit** (the helper that deploys the agent).

> 🧒 Our real setup: AWS account `<AWS_ACCOUNT_ID>`, region `us-east-1`, model `deepseek.v3.2`, FastAPI 0.138 + uvicorn.

## 🛠️ Step-by-step build & deploy

### 1. Make the v2 folder & copy the brain

Create the new `agentcore-chat-ui-v2` folder, copy the `agent/` brain over from v1, and add an `agent/requirements.txt` listing `bedrock-agentcore`, `boto3`, and `pymongo[srv]`. (v1 stays untouched in its own folder!)

### 2. Make a venv & install everything

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt "botocore[crt]" bedrock-agentcore-starter-toolkit
```

> 🧒 A **venv** is a clean lunchbox just for this project's tools, so they don't get mixed up with everything else on your computer.

### 3. Configure the agent

```bash
agentcore configure -e agent/main.py -n mongoaiappv2 -rf agent/requirements.txt --disable-memory
```

### 4. Deploy with CodeBuild (in the cloud)

Notice there is **no** `--local-build` — that's what tells it to build up in the cloud with CodeBuild:

```bash
set -a; source .env; set +a
agentcore launch \
  --env MONGODB_URI="$MONGODB_URI" --env MONGODB_DATABASE="$MONGODB_DATABASE" \
  --env MONGODB_COLLECTION="$MONGODB_COLLECTION" --env AWS_REGION="$AWS_REGION" \
  --env BEDROCK_MODEL_ID="$BEDROCK_MODEL_ID"
```

> ✅ **Real result:** CodeBuild project `bedrock-agentcore-mongoaiappv2-builder` built the image in about **25–29 seconds**, pushed it to ECR `bedrock-agentcore-mongoaiappv2`, and created the runtime `mongoaiappv2-<RUNTIME_ID>` — Status **READY**. 🎉

![Deployed with AWS CodeBuild — build SUCCEEDED, runtime READY.](docs/screenshots/03-codebuild-deploy.png)

![AWS console: the v2 runtime mongoaiappv2, Status Ready, source ECR.](docs/screenshots/04-agentcore-runtime.png)

### 5. Save the runtime ARN

Copy the runtime ARN into your `.env` file as `AGENT_RUNTIME_ARN`. Ours is:

```
AGENT_RUNTIME_ARN="arn:aws:bedrock-agentcore:us-east-1:<AWS_ACCOUNT_ID>:runtime/mongoaiappv2-<RUNTIME_ID>"
```

### 6. Run the web app!

```bash
.venv/bin/uvicorn web.server:app --port 8000
```

Then open 👉 `http://localhost:8000` in your browser and start chatting!

## 🧩 The key code

**web/server.py** — the FastAPI server (the most important parts):

```python
import boto3, json, os, time
from fastapi import FastAPI
_bedrock = boto3.client("bedrock-agentcore", region_name=AWS_REGION)

@app.post("/chat")
def chat(body):
    resp = _bedrock.invoke_agent_runtime(
        agentRuntimeArn=AGENT_RUNTIME_ARN,
        runtimeSessionId=session_id,           # must be >= 33 chars
        payload=json.dumps({"prompt": body.message}).encode(),
    )
    data = json.loads(resp["response"].read())
    return data    # {reply, saved_id, history_count}

@app.get("/history")
def history(limit=12):
    return {"items": database.get_history(limit=limit)}   # reads MongoDB

@app.get("/health")
def health():
    return {"ok": True, "runtime_configured": bool(AGENT_RUNTIME_ARN), "mongodb_ok": database.ping()}
```

**agent/main.py** — a clever import trick (this fixed a real bug!). The agent files use a try/except so they work both as a Python package (for FastAPI) *and* when CodeBuild flattens them into `/app` inside the container:

```python
try:
    from . import agent, database     # package context
except ImportError:
    import agent, database            # flattened in the container (/app)
```

**.env.example** — placeholders only. **Never** put real passwords here!

```bash
MONGODB_URI="mongodb+srv://<username>:<password>@<cluster-url>/?retryWrites=true&w=majority"
MONGODB_DATABASE="ai_agentcore_test_db"
MONGODB_COLLECTION="conversations"
AWS_REGION="us-east-1"
BEDROCK_MODEL_ID="deepseek.v3.2"
AGENT_RUNTIME_ARN="arn:aws:bedrock-agentcore:us-east-1:<account>:runtime/<name>-<id>"
```

## 🎨 UI tour — what the page has

- **"NeuraChat" brand** at the top.
- A **left sidebar** with live **status dots** (AgentCore runtime, MongoDB Atlas, DeepSeek v3.2 — all green when healthy 🟢), a **"Recent conversations"** list (loaded from `/history`), and tech badges (Bedrock, AgentCore, FastAPI, Atlas).
- A big **chat area**: a welcome screen with suggestion chips, animated message bubbles (you = purple, AI = dark), and a **typing indicator** (three bouncing dots) while DeepSeek thinks.
- Each AI reply shows a tiny tag: **"saved to MongoDB · #N total"**.
- An animated aurora / glassmorphism background, a gradient Send button, and **Enter-to-send**.

![A real chat: DeepSeek answers and the reply is saved to MongoDB (#38).](docs/screenshots/02-chat-in-action.png)

## 🧪 Testing — does it really work?

Yes! Every test below really passed:

- `GET /health` → `{"ok":true,"runtime_configured":true,"mongodb_ok":true,...}`
- `POST /chat {"message":"Hello..."}` → returned `{"reply":"...","saved_id":"6a416bc0...","history_count":34}`
- In the browser, we asked **"Explain MongoDB in one sentence."** DeepSeek replied:
  *"MongoDB is a flexible NoSQL database that stores data in JSON-like documents, enabling scalable and dynamic data models for modern applications."*
  It was saved to MongoDB (**#38 total**) and appeared in the history list. 🎉

> ✅ Chat works end-to-end in the browser, and the data really lands in MongoDB.

## 🐞 Troubleshooting (real bumps we hit)

> ⚠️ **The import bug.** Our first CodeBuild deploy *started but crashed*. CloudWatch showed `ImportError: attempted relative import with no known parent package` at `/app/main.py`. Why? CodeBuild flattened the agent files into `/app` and ran `python main.py`, so `from . import ...` broke. **Fix:** wrap the imports in try/except (relative first, then absolute) in `main.py`, `agent.py`, and `database.py`, then redeploy. After that, it worked! ✅

> ⚠️ **"Missing Dependency botocore[crt]".** boto3 complained. Fix: `pip install "botocore[crt]"`.

> ⚠️ **Cold start.** The first `/chat` after a deploy (or after the runtime sits idle) can take 20–40 seconds or even time out once. Just send again — or watch the typing dots keep spinning, then resolve. A quick "warmup" message wakes it up. ☕

> ⚠️ **Session ID too short.** The `runtimeSessionId` must be **at least 33 characters** or `invoke_agent_runtime` throws an error.

## 🔒 Keeping secrets safe

- Secrets live **only** in `.env` (set `chmod 600` and keep it gitignored). All the examples use `<placeholders>`.
- The FastAPI app runs **locally** and uses your AWS credentials to call AgentCore. Don't put it on the public internet without adding a login first.

> ⚠️ **Danger:** Atlas still allows `0.0.0.0/0` (that means "anyone, anywhere can try to connect") from earlier testing. **Tighten this** when you're done so only your computer can reach the database!

> 🧒 Never give your house key to strangers. Same with passwords and database access!

## ✅ Final checklist

- [x] v2 folder created (v1 untouched)
- [x] Brain copied from v1
- [x] venv + dependencies installed
- [x] Agent deployed via CodeBuild (READY)
- [x] FastAPI backend (`/chat` `/history` `/health`)
- [x] Stunning UI built
- [x] Ran locally
- [x] Chat works end-to-end in the browser
- [x] Data saved to MongoDB
- [x] Screenshots captured & verified
- [x] Docs written

> 🚀 Everything works. NeuraChat is alive — go say hello to your AI!

---

*v2 built 2026-06-29. The UI, CodeBuild deploy, and a live chat were all really run; every screenshot was captured from the real page and verified.*

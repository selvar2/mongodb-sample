# NeuraChat

> An agentic AI chat web app on **AWS Bedrock** + **MongoDB Atlas** — model-agnostic, secret-free, and deployable to a serverless **Bedrock AgentCore** runtime.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Uvicorn-009688?logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-47A248?logo=mongodb&logoColor=white)
![AWS Bedrock](https://img.shields.io/badge/AWS-Bedrock-FF9900?logo=amazonaws&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

NeuraChat is a polished, hackathon-ready chat application. A user types a message in a clean web UI; a **FastAPI** backend sends it to a model on **AWS Bedrock**, gets a reply, and stores the conversation in **MongoDB Atlas**. The UI shows the reply, a live history list, and real-time health status. The same agent "brain" is **deployed on AWS Bedrock AgentCore Runtime** (built in the cloud via **AWS CodeBuild**), running as a serverless hosted endpoint — no local Docker required.

---

## Highlights

- **Model-agnostic** — swap the model by changing one env var, `BEDROCK_MODEL_ID`. No code or UI changes (e.g. Claude Haiku 4.5 ⇄ DeepSeek).
- **Secrets only via environment** — everything comes from `.env` (gitignored). Nothing is hardcoded; nothing secret is committed.
- **Portable** — no hardcoded local paths. Runs from a fresh clone (GitHub Copilot workspace, Codespaces, or laptop) with zero build step.
- **Two model-call paths** — (a) FastAPI calls Bedrock **in-process** (lowest latency, default) and (b) routes to the **already-deployed AgentCore runtime** via `invoke_agent_runtime`.

---

## Features

- Model-agnostic model selection via a single env var
- Fast, in-process Bedrock Converse calls
- MongoDB-backed conversation history
- Live health / status reporting
- Polished, responsive UI (glassmorphism, typing indicator, history panel)
- Serverless deployment on AWS Bedrock AgentCore (live — built via CodeBuild)
- Zero build step — vanilla HTML/CSS/JS, no bundler
- Portable, clone-and-run

---

## Screenshots

| | |
|---|---|
| ![NeuraChat web UI](docs/screenshots/01-ui-home.png) | ![Live chat — reply saved to MongoDB](docs/screenshots/02-chat-in-action.png) |
| **NeuraChat web UI** | **Live chat — reply saved to MongoDB** |
| ![Deployed via AWS CodeBuild](docs/screenshots/03-codebuild-deploy.png) | ![AWS Bedrock AgentCore runtime (Ready)](docs/screenshots/04-agentcore-runtime.png) |
| **Deployed via AWS CodeBuild** | **AWS Bedrock AgentCore runtime (Ready)** |

---

## Tech stack

- **Backend:** Python 3.10+ (tested on 3.14), FastAPI + Uvicorn
- **AWS:** boto3 (Bedrock Runtime), Bedrock AgentCore Runtime (deployed)
- **Database:** PyMongo → MongoDB Atlas
- **Frontend:** vanilla HTML / CSS / JS (no build step)
- **Deploy tooling:** `bedrock-agentcore-starter-toolkit` + AWS CodeBuild
- **Models:** Anthropic Claude (e.g. Haiku 4.5) or open models (DeepSeek, etc.)

---

## Architecture

```
                 ┌──────────────────────────────┐
   Browser ────► │  FastAPI (web/server.py)     │
   (chat UI)     │  GET / · POST /chat          │
                 │  GET /history · GET /health  │
                 └───────┬───────────────┬──────┘
                         │ (a) default   │ (b) deployed
                in-process boto3   invoke_agent_runtime
                         │               │
                 ┌───────▼──────┐  ┌─────▼──────────────────┐
                 │ AWS Bedrock  │  │ Bedrock AgentCore      │
                 │  (Converse)  │  │  Runtime (serverless)  │
                 └───────┬──────┘  └─────┬──────────────────┘
                         │               │
                         └──────► agent/ "brain" ◄──────┘
                                    │
                          ┌─────────▼─────────┐
                          │  MongoDB Atlas    │
                          │ (conversations)   │
                          └───────────────────┘
```

---

## Repository structure

```
.
├── agent/                 # The "brain" — reusable, also deployable to AgentCore
│   ├── config.py          #   reads env vars (no hardcoded secrets)
│   ├── database.py        #   MongoDB save/read/count helpers (PyMongo)
│   ├── agent.py           #   Bedrock Converse call (model from BEDROCK_MODEL_ID)
│   ├── main.py            #   AgentCore entrypoint (BedrockAgentCoreApp) + local runner
│   ├── __init__.py
│   └── requirements.txt   #   container deps for AgentCore
├── web/
│   ├── server.py          # FastAPI app: GET / , POST /chat , GET /history , GET /health
│   └── static/            # index.html, style.css, app.js (the chat UI)
├── docs/screenshots/      # UI + deployment screenshots
├── requirements.txt       # web app deps
├── .env.example           # copy to .env and fill (placeholders only)
├── run.sh                 # one-command local run
├── LICENSE                # MIT
└── README.md
```

> **Note:** imports are written to work whether `agent/` is run as a package (FastAPI) or flattened into a container (AgentCore) — so the app keeps working even if files are reorganized.

---

## Prerequisites

- An **AWS account with Bedrock access** in your region. For Anthropic Claude models, first-time accounts must submit the one-time **"Anthropic use case details"** form in the Bedrock console (Model catalog) before invoking.
- **AWS credentials** available to boto3 (env vars / `aws configure` / SSO). Least-privilege IAM recommended (`bedrock:InvokeModel` + the inference profile).
- A **MongoDB Atlas** cluster + database user; allow your app's network access.

---

## Quickstart

```bash
git clone https://github.com/selvar2/mongodb-sample.git
cd mongodb-sample
cp .env.example .env        # then edit .env with your values
./run.sh                    # creates venv, installs deps, starts the app
# open http://localhost:8000
```

**Manual alternative:**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt "botocore[crt]"
.venv/bin/uvicorn web.server:app --host 0.0.0.0 --port 8000
```

> **GitHub Copilot workspace / Codespaces:** clone, set the env vars (or create `.env`), `pip install -r requirements.txt`, then `uvicorn web.server:app` — no other setup needed (no build step, no local Docker).

---

## Environment variables

Copy `.env.example` to `.env` and fill in your values. **Use the placeholders below only as a guide — never commit real values.**

| Variable | Required | Example / placeholder | Purpose |
|---|---|---|---|
| `MONGODB_URI` | **yes** | `mongodb+srv://<user>:<pass>@<cluster>/?retryWrites=true&w=majority` | Atlas connection string (secret) |
| `MONGODB_DATABASE` | no | `ai_agentcore_test_db` | Database name |
| `MONGODB_COLLECTION` | no | `conversations` | Collection name |
| `AWS_REGION` | no | `us-east-1` | Bedrock region |
| `BEDROCK_MODEL_ID` | no | `us.anthropic.claude-haiku-4-5-20251001-v1:0` | Model / inference-profile id (swappable) |
| `AGENT_RUNTIME_ARN` | optional | `arn:aws:bedrock-agentcore:us-east-1:<account-id>:runtime/<name>-<id>` | Only if calling the deployed runtime |

---

## API reference

| Method | Path | Body | Returns |
|---|---|---|---|
| `GET` | `/` | — | The chat web page |
| `POST` | `/chat` | `{"message": "..."}` | `{"reply": "...", "saved_id": "...", "history_count": N}` |
| `GET` | `/history?limit=N` | — | `{"items": [ {user_message, ai_reply, created_at}, ... ]}` |
| `GET` | `/health` | — | `{"ok": true, "runtime_configured": bool, "mongodb_ok": bool, "region": "...", "model": "..."}` |

---

## Deploy / Re-deploy to AWS AgentCore (CodeBuild)

The agent is **already deployed** as a serverless AgentCore runtime. Use the steps below to re-deploy or to deploy your own copy. **No local Docker needed** — AWS CodeBuild builds the arm64 image in the cloud.

```bash
.venv/bin/pip install bedrock-agentcore-starter-toolkit

.venv/bin/agentcore configure -e agent/main.py -n <agent-name> -rf agent/requirements.txt --disable-memory

set -a; source .env; set +a

.venv/bin/agentcore launch \
  --env MONGODB_URI="$MONGODB_URI" --env MONGODB_DATABASE="$MONGODB_DATABASE" \
  --env MONGODB_COLLECTION="$MONGODB_COLLECTION" --env AWS_REGION="$AWS_REGION" \
  --env BEDROCK_MODEL_ID="$BEDROCK_MODEL_ID"
# (no --local-build => AWS CodeBuild builds the arm64 image in the cloud; no Docker needed)
```

Then set `AGENT_RUNTIME_ARN` in `.env` if you want the UI to call the hosted runtime.

---

## Security

Security is a first-class concern in NeuraChat. **This is a public repository — read this section before pushing.**

- **No secrets in the repo.** All credentials come from environment variables / `.env`, which is gitignored. `.env`, `.env.*`, and `*.bak` are excluded by `.gitignore`. The container/IaC files that contain account/role ARNs (`.bedrock_agentcore*`) are also gitignored.
- **Never commit** real connection strings, AWS keys, or ARNs. Use `.env.example` (placeholders) as the template.
- **Rotate** any credential that was ever shared or pasted. Restrict the MongoDB Atlas IP access list (avoid `0.0.0.0/0` in production — use specific ranges or PrivateLink).
- **Least-privilege IAM** — grant only `bedrock:InvokeModel` (+ the specific inference profile / model ARNs) to the runtime/app identity; prefer an IAM role over root.
- **Transport** — run the web app behind HTTPS and authentication before exposing it publicly; the bundled server is for local/dev.
- **If a secret is ever committed by accident**, treat it as compromised: rotate it and purge history.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ResourceNotFoundException` — *"Model use case details have not been submitted"* | Submit the Anthropic use-case form in the Bedrock console (Model catalog). Can take ~15 min to propagate. |
| boto3 *"Missing Dependency botocore[crt]"* | `pip install "botocore[crt]"` |
| `/chat` returns an error | Check AWS creds are valid (`aws sts get-caller-identity`), the model id, and Bedrock access in your region. |
| MongoDB connection errors | Verify `MONGODB_URI` and that your IP is allowed in Atlas **Network Access**. |
| AgentCore relative-import error in the container | The agent uses `try/except` imports so it works both as a package and flattened in the container — keep that pattern if you refactor. |

---

## Cost note

- **Bedrock** — billed per token (varies by model; Haiku is cheap).
- **AgentCore Runtime** — consumption-based (idle ≈ free).
- **CodeBuild** — free tier covers small builds (~free).
- **MongoDB Atlas** — free tier (M0) = $0.

See the AWS and MongoDB pricing pages for specifics.

---

## License

Released under the **MIT License**. See [LICENSE](LICENSE).

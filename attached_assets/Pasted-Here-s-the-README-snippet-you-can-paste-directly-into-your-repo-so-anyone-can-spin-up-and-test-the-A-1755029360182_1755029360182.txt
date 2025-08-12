Here’s the README snippet you can paste directly into your repo so anyone can spin up and test the Abraham CUA Worker, including CI details.

⸻

🖥 Abraham CUA Worker

Computer-Use Agent worker for Abraham, built on trycua with App-Use profiles for scoped desktops (e.g., browser-only, Slack-only).
Enables Abraham to execute desktop automation tasks (PO parsing, screenshots, deploy UI actions) from the mobile agent interface.

⸻

Features
	•	🔹 Scoped Desktops (App-Use) — run in restricted environments for safety/precision.
	•	🔹 REST API for sessions & runs — easy UI integration.
	•	🔹 TypeScript Client wrapper for OpenAI CUA tool calls.
	•	🔹 Mock mode for CI (no real API calls).
	•	🔹 Dockerized for local/prod deploy.

⸻

Quick Start (Local / Replit)

1. Install & Build

cd workers/cua
npm i
npm run build

2. Environment Variables

Variable	Description
OPENAI_API_KEY	Your OpenAI API key
OPENAI_CUA_MODEL	A computer-use capable model (e.g., gpt-4o-cua)
PORT	Optional; default 8081
MOCK_CUA	1 = mock mode for CI/local testing without real API calls

Set these in Replit secrets or .env file.

3. Run server

npm start

Server listens on PORT (default 8081).

⸻

API Overview

Health

GET /healthz
→ { "ok": true, "service": "abraham-cua", "ts": "..." }

Create Session

POST /cua/sessions
{ "profile": "browser", "name": "po-parse" }
→ { "session_id": "s_xxx", "status": "READY" }

Run Task

POST /cua/sessions/s_xxx/run
{ "task": "screenshot", "args": { "url": "https://example.com" } }
→ { "run_id": "r_xxx", "status": "QUEUED" }

Check Run

GET /cua/runs/r_xxx
→ { "id": "r_xxx", "status": "SUCCESS", "steps": [...], "artifacts": [...] }

Kill Session

DELETE /cua/sessions/s_xxx
→ 204 No Content


⸻

CI Integration

CI uses .github/workflows/cua.yml to:
	1.	Build the worker
	2.	Start the server in mock mode (MOCK_CUA=1)
	3.	Create a session, run a mock task, poll for SUCCESS
	4.	Build the Docker image

Manual CI Trigger

gh workflow run "CUA Worker — Build & Smoke"


⸻

Docker Build

docker build -t abraham-cua ./workers/cua
docker run --rm -p 8081:8081 \
  -e OPENAI_API_KEY=sk-... \
  -e OPENAI_CUA_MODEL=gpt-4o-cua \
  abraham-cua


⸻

Profiles

App-Use profiles live in workers/cua/appuse/:
	•	browser.yaml — Chromium-only desktop for PO scraping/portal automation.
	•	slack.yaml — Slack-only desktop for notifications & IssueOps.

Add more for other scoped environments as needed.

⸻

Example Frontend Flow (Abraham Mobile UI)
	1.	Trigger Execution button → POST /cua/sessions → store session_id.
	2.	Immediately call POST /cua/sessions/:id/run with task payload.
	3.	Poll GET /cua/runs/:run_id until SUCCESS or FAILURE.
	4.	Show logs/artifacts in a Run Details drawer.
	5.	Kill session when done.

⸻

Do you want me to also include a one-command mock demo script (npm run mock:demo) so even without API keys, someone can see a full run from session → success? That would make onboarding Replit testers painless.
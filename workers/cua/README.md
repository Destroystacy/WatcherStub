# 🖥 Abraham CUA Worker

Computer-Use Agent worker for Abraham, built on trycua with App-Use profiles for scoped desktops (e.g., browser-only, Slack-only).
Enables Abraham to execute desktop automation tasks (PO parsing, screenshots, deploy UI actions) from the mobile agent interface.

## Features
• 🔹 **Scoped Desktops (App-Use)** — run in restricted environments for safety/precision.
• 🔹 **REST API for sessions & runs** — easy UI integration.
• 🔹 **TypeScript Client wrapper** for OpenAI CUA tool calls.
• 🔹 **Mock mode for CI** (no real API calls).
• 🔹 **Dockerized** for local/prod deploy.

## Quick Start (Local / Replit)

### 1. Install & Build

```bash
cd workers/cua
npm i
npm run build
```

### 2. Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | Your OpenAI API key |
| `OPENAI_CUA_MODEL` | A computer-use capable model (e.g., gpt-4o-cua) |
| `PORT` | Optional; default 8081 |
| `MOCK_CUA` | 1 = mock mode for CI/local testing without real API calls |

Set these in Replit secrets or .env file.

### 3. Run server

```bash
npm start
```

Server listens on PORT (default 8081).

## API Overview

### Health
```bash
GET /healthz
→ { "ok": true, "service": "abraham-cua", "ts": "..." }
```

### Create Session
```bash
POST /cua/sessions
{ "profile": "browser", "name": "po-parse" }
→ { "session_id": "s_xxx", "status": "READY" }
```

### Run Task
```bash
POST /cua/sessions/s_xxx/run
{ "task": "screenshot", "args": { "url": "https://example.com" } }
→ { "run_id": "r_xxx", "status": "QUEUED" }
```

### Check Run
```bash
GET /cua/runs/r_xxx
→ { "id": "r_xxx", "status": "SUCCESS", "steps": [...], "artifacts": [...] }
```

### Kill Session
```bash
DELETE /cua/sessions/s_xxx
→ 204 No Content
```

## CI Integration

CI uses `.github/workflows/cua.yml` to:
1. Build the worker
2. Start the server in mock mode (MOCK_CUA=1)
3. Create a session, run a mock task, poll for SUCCESS
4. Build the Docker image

### Manual CI Trigger
```bash
gh workflow run "CUA Worker — Build & Smoke"
```

## Docker Build

```bash
docker build -t abraham-cua ./workers/cua
docker run --rm -p 8081:8081 \
  -e OPENAI_API_KEY=sk-... \
  -e OPENAI_CUA_MODEL=gpt-4o-cua \
  abraham-cua
```

## Profiles

App-Use profiles live in `workers/cua/appuse/`:
• `browser.yaml` — Chromium-only desktop for PO scraping/portal automation.
• `slack.yaml` — Slack-only desktop for notifications & IssueOps.

Add more for other scoped environments as needed.

## Mock Demo

Run a complete demo without API keys:

```bash
npm run build
npm run mock:demo
```

Output shows full session lifecycle:
- Health check ✅
- Session creation ✅
- Task execution ✅
- Status polling ✅
- Session cleanup ✅

## Example Frontend Flow (Abraham Mobile UI)

1. **Trigger Execution** button → POST /cua/sessions → store session_id.
2. Immediately call POST /cua/sessions/:id/run with task payload.
3. Poll GET /cua/runs/:run_id until SUCCESS or FAILURE.
4. Show logs/artifacts in a Run Details drawer.
5. Kill session when done.

## Integration with Abraham

The CUA worker integrates with Abraham's enhanced interface through:

- **Action Cards**: CUA Screenshot, CUA Parse PO, CUA Browser session cards
- **Real-time Coordination**: All CUA events logged to Abraham's sync system
- **Multi-agent Flow**: CUA tasks coordinate with GLM-4.5V and other agents
- **Strategic Positioning**: Demonstrates cutting-edge desktop automation capabilities

Abraham now provides enterprise-grade computer-use automation alongside its existing multi-agent orchestration platform.
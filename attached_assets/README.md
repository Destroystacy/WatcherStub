# Abraham Spec Agent + CI Pack

This add-on gives you a simple **Spec Agent** that proposes/self-applies safe code mutations,
a **CLI** to run it in dry-run or apply mode, and a tiny **CI** surface to gate merges.

## What’s inside
- `app/core/spec_agent.py` — scans repo, proposes mutations (e.g., extend translator, add tests),
  renders a proposal JSON, and can apply patches via the existing `/api/cua/edit` or direct writes.
- `app/cli/spec_agent_cli.py` — run: dry-run (proposal only) or apply (executes patch, runs tests).
- `app/routes/ci.py` — `/ci/trigger`, `/ci/metrics`, `/healthz` (pytest-backed gate; returns pass/fail).
- `app/routes/evolve.py` — `/evolve` endpoint that applies a proposal **only** if `CUA_SANDBOX=0` (otherwise dry-run).

## Quick start
1. Upload these files into your Replit project (keep paths intact).
2. Ensure deps from the previous pack are installed.
3. Start server: `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`
4. Dry-run proposal (CLI): `python app/cli/spec_agent_cli.py --dry-run`
5. Apply proposal (CLI): `CUA_SANDBOX=0 python app/cli/spec_agent_cli.py --apply`
6. CI run: `curl -X POST http://localhost:8000/ci/trigger`

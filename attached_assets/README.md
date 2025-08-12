# Abraham Continuous Self‑Evolution Loop Pack (v0.2)

This pack adds a small control loop that:
1) PROPOSES changes (via `/evolve?apply=false`)
2) ATTESTS (calls your `/api/cua/attest` if present)
3) WAITS FOR QUORUM (manual flag or optional HTTP)
4) APPLIES changes (temporarily sets `CUA_SANDBOX=0`)
5) RUNS CI (`/ci/trigger`) and PLM gates (fabric schema, ML merge score)
6) PROMOTES when all gates pass

It also adds:
- `/api/peer_review/chain/status` (simple status + notes store)
- `/gates/fabric_validate` and `/gates/merge_score` (stubs you can harden)
- `Makefile` target: `make evolve-loop`

## Quick Start
1. Add the routes to your FastAPI `app/main.py`:
   ```python
   from app.routes.peer_review import router as peer_router
   from app.routes.gates import router as gates_router
   app.include_router(peer_router)
   app.include_router(gates_router)
   ```
2. Run your API server, then start the loop:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   make evolve-loop
   # or: python app/loops/self_evolve_loop.py
   ```

## Governance & Quorum
- Default quorum mode is **manual**: the loop waits for a file flag `governance/approved.flag`.
- To approve: `mkdir -p governance && touch governance/approved.flag`
- You can switch to HTTP quorum by setting `QUORUM_URL` (GET that returns {"approved": true}).

## Env knobs
- `CUA_SANDBOX` — guarded by you; loop flips to "0" just for APPLY, then back to "1".
- `FABRIC_SCHEMA_FILE` + `FABRIC_BUNDLE_FILE` — optional local JSON file paths for schema validation.
- `MERGE_SCORE_THRESHOLD` — risk threshold [0..1] (default 0.7) to block promotion.
- `QUORUM_URL` — if set, loop polls this endpoint for approvals.

## Metrics
Loop writes JSON lines to `metrics/self_evolve.jsonl`:
`{"proposal_id": "...", "ci_pass": true, "fabric_valid": true, "merge_risk": 0.2, ...}`

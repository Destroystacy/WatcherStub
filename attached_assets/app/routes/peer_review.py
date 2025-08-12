from fastapi import APIRouter, Body
from typing import List, Optional
from datetime import datetime
import json, os
from pathlib import Path

router = APIRouter()
LOG = Path("logs/peer_review_chain.jsonl")
LOG.parent.mkdir(parents=True, exist_ok=True)

@router.get("/api/peer_review/chain/status")
def chain_status():
    # Return the last 50 entries; if none, provide a default skeleton
    if not LOG.exists():
        return {"chain": [
            {"reviewer":"Copilot","role":"Systems architect","status":"Reviewed","ts":datetime.utcnow().isoformat()},
            {"reviewer":"ChatGPT","role":"Peer agent","status":"Reviewed","ts":datetime.utcnow().isoformat()},
            {"reviewer":"Grok","role":"Governance validator","status":"Reviewed","ts":datetime.utcnow().isoformat()},
            {"reviewer":"Replit AI","role":"Execution sandbox","status":"Running","ts":datetime.utcnow().isoformat()},
            {"reviewer":"Human (Z)","role":"Architect","status":"Leading","ts":datetime.utcnow().isoformat()}
        ]}
    lines = LOG.read_text().strip().splitlines()[-50:]
    return {"chain":[json.loads(l) for l in lines if l.strip()]}

@router.post("/api/peer_review/chain/note")
def add_note(reviewer: str = Body(...), note: str = Body(...), status: str = Body("Noted")):
    entry = {"reviewer": reviewer, "note": note, "status": status, "ts": datetime.utcnow().isoformat()}
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return {"ok": True, "entry": entry}

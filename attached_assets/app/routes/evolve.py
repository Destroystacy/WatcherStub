from fastapi import APIRouter, HTTPException
import os
from app.core.spec_agent import propose_mutations, apply_proposal

router = APIRouter()

@router.post("/evolve")
def evolve(apply: bool = False):
    proposal = propose_mutations()
    if not apply:
        return {"mode": "dry-run", "proposal": proposal}
    if os.getenv("CUA_SANDBOX", "1") != "0":
        raise HTTPException(status_code=400, detail="CUA_SANDBOX is ON. Set CUA_SANDBOX=0 to allow apply.")
    result = apply_proposal(proposal)
    return {"mode": "apply", "result": result}

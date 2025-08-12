from fastapi import APIRouter
import os, json
from pathlib import Path

router = APIRouter()

@router.post("/gates/fabric_validate")
def fabric_validate():
    # Simple local-file validator to simulate Fabric schema checks
    schema_path = os.environ.get("FABRIC_SCHEMA_FILE")
    bundle_path = os.environ.get("FABRIC_BUNDLE_FILE")
    if not (schema_path and bundle_path):
        # if not configured, default pass (non-blocking stub)
        return {"ok": True, "detail": "no schema/bundle configured (stub pass)"}
    try:
        schema = json.loads(Path(schema_path).read_text())
        bundle = json.loads(Path(bundle_path).read_text())
    except Exception as e:
        return {"ok": False, "error": f"cannot load files: {e}"}
    # Minimal shape check
    if isinstance(schema, dict) and isinstance(bundle, dict):
        # very naive: require that all schema top-level keys appear in bundle
        missing = [k for k in schema.keys() if k not in bundle]
        if missing:
            return {"ok": False, "missing": missing}
        return {"ok": True, "checked_keys": list(schema.keys())}
    return {"ok": False, "error": "invalid json structures"}

@router.get("/gates/merge_score")
def merge_score():
    # Risk in [0..1], lower is safer. Use env to override for demo.
    risk = float(os.environ.get("MERGE_RISK", "0.2"))
    return {"risk": risk}

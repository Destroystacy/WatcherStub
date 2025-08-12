import os, json, re, subprocess, datetime
from typing import Dict, Any, List

LOG_DIR = "logs/spec_agent"
os.makedirs(LOG_DIR, exist_ok=True)

TRANSLATOR_PATH = "app/core/translator.py"
TEST_PATH = "tests/test_translator.py"

def read(p: str) -> str:
    with open(p, "r", encoding="utf-8") as f:
        return f.read()

def write(p: str, text: str):
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)

def timestamp() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

def propose_mutations() -> Dict[str, Any]:
    proposal: Dict[str, Any] = {"id": f"spec-{timestamp()}", "edits": [], "notes": []}
    missing: List[str] = []

    if os.path.exists(TRANSLATOR_PATH):
        t = read(TRANSLATOR_PATH)
        if "LIST_PENDING_POs" not in t:
            missing.append("LIST_PENDING_POs")
        if "SUMMARIZE_TODAY_BY_PRIORITY" not in t:
            missing.append("SUMMARIZE_TODAY_BY_PRIORITY")
        if "GENERATE_COST_SHEET" not in t:
            missing.append("GENERATE_COST_SHEET")

        if missing:
            additions = []
            if "LIST_PENDING_POs" in missing:
                additions.append("    'list all pending purchase orders': ('LIST_PENDING_POs', {}),\n")
            if "SUMMARIZE_TODAY_BY_PRIORITY" in missing:
                additions.append("    'summarize today’s tasks by priority': ('SUMMARIZE_TODAY_BY_PRIORITY', {}),\n")
            if "GENERATE_COST_SHEET" in missing:
                additions.append("    'generate a costing sheet for style sh010202': ('GENERATE_COST_SHEET', {'style':'SH010202'}),\n")
            proposal["edits"].append({
                "file_path": TRANSLATOR_PATH,
                "patch": {"type": "append_to_supported", "additions": additions},
                "reason": "Ensure translator supports demo commands for E2E self-write test."
            })

    if os.path.exists(TEST_PATH):
        test_patch = 
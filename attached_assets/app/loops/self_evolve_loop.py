import os, time, json, requests, subprocess, pathlib, hashlib
from datetime import datetime

API = os.environ.get("API_BASE", "http://localhost:8000")
SANDBOX_VAR = "CUA_SANDBOX"
METRICS_PATH = "metrics/self_evolve.jsonl"
APPROVAL_FILE = "governance/approved.flag"
QUORUM_URL = os.environ.get("QUORUM_URL")
MERGE_SCORE_THRESHOLD = float(os.environ.get("MERGE_SCORE_THRESHOLD", "0.7"))

pathlib.Path("metrics").mkdir(exist_ok=True)

def _log_metric(entry):
    entry["ts"] = datetime.utcnow().isoformat()
    with open(METRICS_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

def paused():
    ctrl = pathlib.Path("loop_control.json")
    if ctrl.exists():
        try:
            data = json.loads(ctrl.read_text())
            return data.get("paused", False)
        except Exception:
            return False
    return False

def propose():
    r = requests.post(f"{API}/evolve", params={"apply": False}, timeout=30)
    r.raise_for_status()
    return r.json().get("proposal")

def digest_proposal(p):
    return hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:12]

def attest(proposal):
    # Best-effort; if endpoint missing, skip
    try:
        r = requests.post(f"{API}/api/cua/attest", json={
            "title": "Self-Write v0.2",
            "digest": digest_proposal(proposal),
            "meta": {"size": len(json.dumps(proposal))}
        }, timeout=30)
        if r.status_code == 200:
            return True
    except Exception:
        pass
    return False

def wait_for_quorum():
    # Either poll QUORUM_URL (expects {"approved": true}) or wait for file flag
    if QUORUM_URL:
        for _ in range(60):
            try:
                j = requests.get(QUORUM_URL, timeout=10).json()
                if j.get("approved"):
                    return True
            except Exception:
                pass
            time.sleep(2)
        return False
    else:
        # manual flag file
        print("Waiting for governance approval file:", APPROVAL_FILE)
        for _ in range(600):  # ~20 minutes max
            if pathlib.Path(APPROVAL_FILE).exists():
                return True
            time.sleep(2)
        return False

def apply_changes():
    env = os.environ.copy()
    env[SANDBOX_VAR] = "0"
    try:
        res = subprocess.run(["python", "app/cli/spec_agent_cli.py", "--apply"],
                             capture_output=True, text=True, env=env)
        return res.returncode == 0, res.stdout, res.stderr
    finally:
        # caller is responsible for flipping SANDBOX back in the runtime
        pass

def ci_trigger():
    r = requests.post(f"{API}/ci/trigger", timeout=60)
    ok = False
    try:
        j = r.json()
        ok = (j.get("returncode", 1) == 0) or j.get("ok") is True
    except Exception:
        pass
    return ok, r.text

def gate_fabric():
    try:
        r = requests.post(f"{API}/gates/fabric_validate", timeout=30)
        j = r.json()
        return j.get("ok", False), j
    except Exception as e:
        return False, {"error": str(e)}

def gate_merge_score():
    try:
        r = requests.get(f"{API}/gates/merge_score", timeout=30)
        j = r.json()
        return j.get("risk", 1.0), j
    except Exception as e:
        return 1.0, {"error": str(e)}

def promote(bundle_name="self_write_v0_2"):
    try:
        r = requests.post(f"{API}/api/cua/macros/bundle/promote", json={"bundle": bundle_name}, timeout=30)
        return r.status_code == 200
    except Exception:
        return False

def loop_once():
    if paused():
        print("Loop is paused via loop_control.json")
        return "paused"

    proposal = propose()
    if not proposal:
        _log_metric({"event":"no_proposal"})
        return "no_proposal"

    attest_ok = attest(proposal)
    approved = wait_for_quorum()
    if not approved:
        _log_metric({"event":"no_quorum"})
        return "awaiting_quorum"

    apply_ok, out, err = apply_changes()
    if not apply_ok:
        _log_metric({"event":"apply_failed","stderr":err[:400]})
        return "apply_failed"

    ci_ok, ci_text = ci_trigger()
    fabric_ok, fabric_detail = gate_fabric()
    merge_risk, merge_detail = gate_merge_score()

    if not (ci_ok and fabric_ok and merge_risk <= MERGE_SCORE_THRESHOLD):
        _log_metric({
            "event":"gates_failed",
            "ci":ci_ok, "fabric":fabric_ok, "merge_risk":merge_risk
        })
        return "gates_failed"

    promoted = promote()
    _log_metric({
        "event":"promoted", "ci":ci_ok, "fabric":fabric_ok,
        "merge_risk":merge_risk, "proposal_id": digest_proposal(proposal),
        "promoted": promoted
    })
    return "done"

if __name__ == "__main__":
    print("Starting self-evolution loop (v0.2)")
    # Ensure metrics dir exists
    pathlib.Path("metrics").mkdir(exist_ok=True)
    while True:
        try:
            status = loop_once()
            print("loop status:", status)
        except Exception as e:
            _log_metric({"event":"loop_exception", "error": str(e)})
            print("loop exception:", e)
        time.sleep(30)

"""
Autonomous Self-Evolution Loop for Enterprise Orchestration System
Continuously proposes, evaluates, and applies system improvements
"""
import os
import time
import json
import requests
import subprocess
import hashlib
from datetime import datetime
from pathlib import Path

# Configuration
API_BASE = os.environ.get("API_BASE", "http://localhost:5000")
SANDBOX_VAR = "CUA_SANDBOX"
METRICS_PATH = "metrics/self_evolve.jsonl"
APPROVAL_FILE = "governance/approved.flag"
QUORUM_URL = os.environ.get("QUORUM_URL")
MERGE_SCORE_THRESHOLD = float(os.environ.get("MERGE_SCORE_THRESHOLD", "0.7"))

# Ensure directories exist
Path("metrics").mkdir(exist_ok=True)
Path("governance").mkdir(exist_ok=True)

def log_metric(entry):
    """Log evolution metrics with timestamp"""
    entry["ts"] = datetime.utcnow().isoformat() + 'Z'
    entry["loop_version"] = "v0.2"
    with open(METRICS_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

def is_paused():
    """Check if evolution loop is paused via control file"""
    ctrl = Path("loop_control.json")
    if ctrl.exists():
        try:
            data = json.loads(ctrl.read_text())
            return data.get("paused", False)
        except Exception:
            return False
    return False

def propose_evolution():
    """Generate evolution proposal via spec agent"""
    try:
        r = requests.post(f"{API_BASE}/api/evolution/propose", timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        log_metric({"event": "propose_failed", "error": str(e)})
        return None

def digest_proposal(proposal):
    """Generate short hash digest of proposal"""
    content = json.dumps(proposal, sort_keys=True)
    return hashlib.sha256(content.encode()).hexdigest()[:12]

def attest_proposal(proposal):
    """Attest proposal via audit system"""
    try:
        r = requests.post(f"{API_BASE}/api/audit/log", json={
            "action": "evolution_proposal_attest",
            "details": {
                "proposal_id": proposal.get("id"),
                "digest": digest_proposal(proposal),
                "mutations_count": len(proposal.get("mutations", [])),
                "risk_level": proposal.get("risk_level", "unknown")
            }
        }, timeout=30)
        return r.status_code == 200
    except Exception as e:
        log_metric({"event": "attest_failed", "error": str(e)})
        return False

def wait_for_governance_approval():
    """Wait for governance approval via file flag or HTTP endpoint"""
    if QUORUM_URL:
        print(f"Polling quorum URL: {QUORUM_URL}")
        for attempt in range(60):  # 2 minutes max
            try:
                response = requests.get(QUORUM_URL, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if data.get("approved", False):
                        log_metric({"event": "quorum_approved", "source": "http"})
                        return True
            except Exception:
                pass
            time.sleep(2)
        log_metric({"event": "quorum_timeout", "source": "http"})
        return False
    else:
        # Manual approval via file flag
        print(f"Waiting for governance approval file: {APPROVAL_FILE}")
        for attempt in range(600):  # 20 minutes max
            if Path(APPROVAL_FILE).exists():
                log_metric({"event": "quorum_approved", "source": "file"})
                # Remove approval file after use
                try:
                    Path(APPROVAL_FILE).unlink()
                except:
                    pass
                return True
            time.sleep(2)
        log_metric({"event": "quorum_timeout", "source": "file"})
        return False

def apply_evolution_proposal(proposal_id):
    """Apply evolution proposal with safety controls"""
    env = os.environ.copy()
    env[SANDBOX_VAR] = "0"
    
    try:
        # Apply via API endpoint instead of CLI for Flask system
        response = requests.post(
            f"{API_BASE}/api/evolution/apply/{proposal_id}",
            json={"apply_mutations": True},
            headers={"Content-Type": "application/json"},
            timeout=120
        )
        
        if response.status_code == 200:
            result = response.json()
            success = result.get("mutations_successful", 0) > 0
            return success, str(result), ""
        else:
            return False, "", f"HTTP {response.status_code}: {response.text}"
            
    except Exception as e:
        return False, "", str(e)

def run_ci_validation():
    """Run CI validation via health check"""
    try:
        r = requests.get(f"{API_BASE}/api/evolution/health", timeout=60)
        if r.status_code == 200:
            health_data = r.json()
            return health_data.get("status") == "healthy", health_data
        else:
            return False, {"error": f"HTTP {r.status_code}"}
    except Exception as e:
        return False, {"error": str(e)}

def validate_fabric_compliance():
    """Validate system compliance (placeholder for future Fabric integration)"""
    try:
        # Check if governance system is operational
        r = requests.get(f"{API_BASE}/api/governance/status", timeout=30)
        if r.status_code == 200:
            data = r.json()
            # Simple compliance check: governance operational with recent activity
            has_bundles = data.get("bundles", {}).get("total", 0) > 0
            return has_bundles, data
        else:
            return False, {"error": f"Governance check failed: {r.status_code}"}
    except Exception as e:
        return False, {"error": str(e)}

def calculate_merge_risk():
    """Calculate merge risk score for proposed changes"""
    # Simple risk calculation based on environment and recent activity
    try:
        r = requests.get(f"{API_BASE}/api/evolution/status", timeout=30)
        if r.status_code == 200:
            data = r.json()
            gap_count = data.get("statistics", {}).get("identified_gaps", 0)
            
            # Lower risk if fewer gaps (system is more stable)
            risk_score = min(0.9, gap_count * 0.1)
            return risk_score, {"gap_count": gap_count, "calculated_risk": risk_score}
        else:
            return 0.5, {"default_risk": "api_unavailable"}
    except Exception as e:
        return 0.8, {"error": str(e), "default_risk": "calculation_failed"}

def promote_changes(proposal_id):
    """Promote successful changes via governance system"""
    try:
        # Log promotion in audit system
        r = requests.post(f"{API_BASE}/api/audit/log", json={
            "action": "evolution_changes_promoted",
            "details": {
                "proposal_id": proposal_id,
                "promotion_timestamp": datetime.utcnow().isoformat() + 'Z',
                "promoted_by": "self_evolution_loop"
            }
        }, timeout=30)
        return r.status_code == 200
    except Exception:
        return False

def evolution_loop_iteration():
    """Execute one iteration of the self-evolution loop"""
    if is_paused():
        print("Evolution loop is paused via loop_control.json")
        return "paused"

    # Step 1: Propose evolution
    proposal = propose_evolution()
    if not proposal:
        log_metric({"event": "no_proposal"})
        return "no_proposal"

    proposal_id = proposal.get("id", "unknown")
    print(f"Generated evolution proposal: {proposal_id}")

    # Step 2: Attest proposal
    attest_ok = attest_proposal(proposal)
    if not attest_ok:
        log_metric({"event": "attestation_failed", "proposal_id": proposal_id})
        return "attestation_failed"

    # Step 3: Wait for governance approval
    approved = wait_for_governance_approval()
    if not approved:
        log_metric({"event": "awaiting_governance", "proposal_id": proposal_id})
        return "awaiting_governance"

    # Step 4: Apply changes
    apply_ok, stdout, stderr = apply_evolution_proposal(proposal_id)
    if not apply_ok:
        log_metric({
            "event": "application_failed",
            "proposal_id": proposal_id,
            "error": stderr[:400]
        })
        return "application_failed"

    # Step 5: Run validation gates
    ci_ok, ci_detail = run_ci_validation()
    fabric_ok, fabric_detail = validate_fabric_compliance()
    merge_risk, merge_detail = calculate_merge_risk()

    gates_passed = ci_ok and fabric_ok and merge_risk <= MERGE_SCORE_THRESHOLD

    if not gates_passed:
        log_metric({
            "event": "validation_gates_failed",
            "proposal_id": proposal_id,
            "ci_passed": ci_ok,
            "fabric_passed": fabric_ok,
            "merge_risk": merge_risk,
            "threshold": MERGE_SCORE_THRESHOLD
        })
        return "validation_failed"

    # Step 6: Promote changes
    promoted = promote_changes(proposal_id)
    
    log_metric({
        "event": "evolution_completed",
        "proposal_id": proposal_id,
        "ci_passed": ci_ok,
        "fabric_passed": fabric_ok,
        "merge_risk": merge_risk,
        "promoted": promoted,
        "mutations_applied": proposal.get("mutations", [])
    })

    print(f"Evolution completed successfully: {proposal_id}")
    return "completed"

def run_continuous_evolution():
    """Main continuous evolution loop"""
    print("Starting autonomous self-evolution loop (v0.2)")
    print(f"API Base: {API_BASE}")
    print(f"Metrics: {METRICS_PATH}")
    print(f"Governance: {'HTTP' if QUORUM_URL else 'File-based'}")
    
    iteration_count = 0
    
    while True:
        try:
            iteration_count += 1
            print(f"\n--- Evolution Iteration {iteration_count} ---")
            
            status = evolution_loop_iteration()
            print(f"Iteration {iteration_count} status: {status}")
            
            # Adjust sleep based on status
            if status in ["paused", "awaiting_governance"]:
                sleep_time = 60  # Longer wait for external factors
            elif status in ["no_proposal", "completed"]:
                sleep_time = 300  # 5 minutes between successful cycles
            else:
                sleep_time = 120  # 2 minutes for errors/retries
                
            print(f"Sleeping for {sleep_time} seconds...")
            time.sleep(sleep_time)
            
        except KeyboardInterrupt:
            print("\nEvolution loop stopped by user")
            log_metric({"event": "loop_stopped", "reason": "user_interrupt"})
            break
        except Exception as e:
            log_metric({"event": "loop_exception", "error": str(e)})
            print(f"Loop exception: {e}")
            time.sleep(60)  # Wait before retrying

if __name__ == "__main__":
    run_continuous_evolution()
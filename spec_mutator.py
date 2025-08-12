# ================================================
# Module: spec_mutator
# Purpose: Evolve chain specs based on execution feedback
# Version: 0.2 - Fixed schema writes + canary gates + attestation
# Created: 2025-08-12T00:50Z
# Registry-ID: REG-SPEC-MUTATOR-002
# ================================================

"""
Intelligent spec mutation based on live execution feedback.
Adapts orchestration parameters for optimal performance with proper schema handling.
"""

import os, json, datetime, hashlib, hmac, random
from pathlib import Path

CFG_PATH = "chain_config.json"
AUDIT_DIR = Path("audit")
PROV_LOG = AUDIT_DIR / "spec_provenance.jsonl"

def _load_cfg(path=CFG_PATH):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def _save_cfg(cfg, path=CFG_PATH):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, sort_keys=True)
    os.replace(tmp, path)

def _hmac_key() -> bytes:
    k = os.getenv("ATTEST_KEY", "dev-attest-key")
    return k.encode()

def _canonical(obj) -> bytes:
    return json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()

def _sign(payload: dict) -> dict:
    sig = hmac.new(_hmac_key(), _canonical(payload), hashlib.sha256).hexdigest()
    return {"payload": payload, "sig_alg": "HMAC-SHA256", "sig": sig}

def _append_jsonl(path: Path, obj: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, separators=(",", ":"), sort_keys=True) + "\n")

def _hash_cfg(cfg: dict) -> str:
    return "sha256:" + hashlib.sha256(_canonical(cfg)).hexdigest()

# ---- shadow sim (replace with your real executor hook) ----------------------
def _run_chain_stub(cfg: dict, payload: dict, shadow: bool) -> dict:
    """
    Replace this with: from engine.executor_bridge import run_chain
    and call: run_chain(cfg, payload, shadow=True/False)
    """
    base_lat = 180 if shadow else 190
    lat = base_lat + random.randint(-20, 20)
    err = 0.01 if random.random() > 0.1 else 0.03
    sla = (lat <= cfg.get("globals", {}).get("timeouts", {}).get("default_ms", 30000)) and (err <= 0.05)
    return {"latency_ms": lat, "error_rate": err, "sla_pass": sla}

def _aggregate(samples):
    if not samples: return {"latency_ms":0, "error_rate":0.0, "sla_pass_rate":1.0}
    lat = sorted(s["latency_ms"] for s in samples)[len(samples)//2]
    err = sum(s["error_rate"] for s in samples) / len(samples)
    sla = sum(s["sla_pass"] for s in samples) / len(samples)
    return {"latency_ms": lat, "error_rate": err, "sla_pass_rate": sla}

def _check_canary_gates(baseline: dict, candidate: dict, gates: dict) -> dict:
    lat_delta = candidate["latency_ms"] - baseline["latency_ms"]
    err_delta = candidate["error_rate"] - baseline["error_rate"]
    sla_rate = candidate["sla_pass_rate"]
    
    checks = {
        "latency_ok": lat_delta <= gates.get("max_latency_delta_ms", 250),
        "error_ok": err_delta <= gates.get("max_error_delta", 0.02),
        "sla_ok": sla_rate >= gates.get("min_sla", 0.95)
    }
    
    return {"all_pass": all(checks.values()), "checks": checks}

# ---- main mutation logic ----------------------------------------------------
def apply_safe_mutations(cfg: dict) -> dict:
    """Apply small, safe mutations to globals.* schema"""
    mutated = json.loads(json.dumps(cfg))  # deep copy
    
    # Ensure globals structure exists
    if "globals" not in mutated:
        mutated["globals"] = {}
    
    globals_cfg = mutated["globals"]
    
    # Safe timeout adjustment (±5s)
    if "timeouts" not in globals_cfg:
        globals_cfg["timeouts"] = {}
    
    current_timeout = globals_cfg["timeouts"].get("default_ms", 30000)
    delta = random.choice([-5000, 5000])
    new_timeout = max(5000, min(60000, current_timeout + delta))
    globals_cfg["timeouts"]["default_ms"] = new_timeout
    
    # Safe retry adjustment (±1)
    if "retry_budget" not in globals_cfg:
        globals_cfg["retry_budget"] = {}
    
    current_retries = globals_cfg["retry_budget"].get("max_retries", 3)
    delta = random.choice([-1, 1])
    new_retries = max(1, min(5, current_retries + delta))
    globals_cfg["retry_budget"]["max_retries"] = new_retries
    
    return mutated

def validate_with_canary_sim(baseline_cfg: dict, candidate_cfg: dict) -> dict:
    """Run shadow simulation and validate against canary gates"""
    gates = baseline_cfg.get("policies", {}).get("canary_gates", {
        "max_error_delta": 0.02,
        "max_latency_delta_ms": 250,
        "min_sla": 0.95
    })
    
    # Run baseline samples
    baseline_samples = [_run_chain_stub(baseline_cfg, {}, shadow=True) for _ in range(3)]
    baseline_agg = _aggregate(baseline_samples)
    
    # Run candidate samples
    candidate_samples = [_run_chain_stub(candidate_cfg, {}, shadow=True) for _ in range(3)]
    candidate_agg = _aggregate(candidate_samples)
    
    # Check canary gates
    gate_result = _check_canary_gates(baseline_agg, candidate_agg, gates)
    
    return {
        "baseline": baseline_agg,
        "candidate": candidate_agg,
        "gates": gate_result,
        "approved": gate_result["all_pass"]
    }

def log_provenance(baseline_hash: str, candidate_hash: str, sim_result: dict, approved: bool):
    """Log signed mutation provenance"""
    provenance = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "mutation_type": "adaptive_tuning",
        "baseline_cfg_hash": baseline_hash,
        "candidate_cfg_hash": candidate_hash,
        "simulation_result": sim_result,
        "approved": approved,
        "env": "development"
    }
    
    signed_record = _sign(provenance)
    _append_jsonl(PROV_LOG, signed_record)
    
    return signed_record

def main():
    """Main spec mutator with proper schema handling and canary validation"""
    print("[SPEC_MUTATOR] Starting intelligent configuration evolution...")
    
    try:
        # Load current configuration
        baseline_cfg = _load_cfg()
        baseline_hash = _hash_cfg(baseline_cfg)
        
        # Apply safe mutations
        candidate_cfg = apply_safe_mutations(baseline_cfg)
        candidate_hash = _hash_cfg(candidate_cfg)
        
        print(f"[SPEC_MUTATOR] Generated candidate: {candidate_hash[:16]}")
        
        # Run canary simulation
        sim_result = validate_with_canary_sim(baseline_cfg, candidate_cfg)
        approved = sim_result["approved"]
        
        print(f"[SPEC_MUTATOR] Canary validation: {'PASSED' if approved else 'FAILED'}")
        
        # Log provenance
        prov_record = log_provenance(baseline_hash, candidate_hash, sim_result, approved)
        
        if approved:
            # Save the new configuration
            _save_cfg(candidate_cfg)
            print(f"[SPEC_MUTATOR] ✓ Configuration updated successfully")
            print(f"[SPEC_MUTATOR] ✓ Provenance logged: {prov_record['payload']['timestamp']}")
            
            # Log the changes made
            baseline_timeout = baseline_cfg.get("globals", {}).get("timeouts", {}).get("default_ms", 30000)
            candidate_timeout = candidate_cfg.get("globals", {}).get("timeouts", {}).get("default_ms", 30000)
            baseline_retries = baseline_cfg.get("globals", {}).get("retry_budget", {}).get("max_retries", 3)
            candidate_retries = candidate_cfg.get("globals", {}).get("retry_budget", {}).get("max_retries", 3)
            
            print(f"[SPEC_MUTATOR] Changes applied:")
            print(f"  - Timeout: {baseline_timeout}ms → {candidate_timeout}ms")
            print(f"  - Max retries: {baseline_retries} → {candidate_retries}")
        else:
            print(f"[SPEC_MUTATOR] ✗ Mutation rejected by canary gates")
            print(f"[SPEC_MUTATOR] Baseline performance: {sim_result['baseline']}")
            print(f"[SPEC_MUTATOR] Candidate performance: {sim_result['candidate']}")
            
        return {
            "success": approved,
            "baseline_hash": baseline_hash,
            "candidate_hash": candidate_hash,
            "simulation": sim_result,
            "provenance": prov_record
        }
        
    except Exception as e:
        print(f"[SPEC_MUTATOR] Error: {e}")
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    result = main()
    exit(0 if result.get("success", False) else 1)
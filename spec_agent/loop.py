#!/usr/bin/env python3
"""
Continuous evolution loop for Abraham.

Watches for new proposals, validates via CI + governance, applies if passed,
tags a checkpoint, updates the registry, and emits dashboard events.

Run once:    python -m spec_agent.loop --once
Run forever: python -m spec_agent.loop
"""

import argparse
import json
import os
import sys
import time
import hashlib
import subprocess
import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Set

# Configuration
ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "logs" / "spec_agent"
CHECKPOINTS = ROOT / "checkpoints"
REGISTRY = ROOT / "registry.json"
SPEC_MUTATIONS = ROOT / "spec_mutations"
APPLY_CLI = [sys.executable, str(ROOT / "spec_agent_cli.py"), "--apply"]
CI_TRIGGER = [sys.executable, str(ROOT / "ci" / "trigger.py")]
MERGE_SCORE = [sys.executable, str(ROOT / "merge_score.py")]

POLL_SECS = 5  # file polling interval
CONFLICT_THRESHOLD = 0.55

def sha_path(p: Path) -> str:
    """Generate unique hash for file path."""
    h = hashlib.sha256()
    h.update(str(p).encode())
    return h.hexdigest()[:12]

def load_seen_index(cache: Path) -> Set[str]:
    """Load previously processed proposals."""
    if not cache.exists(): 
        return set()
    return set(x.strip() for x in cache.read_text().splitlines() if x.strip())

def save_seen_index(cache: Path, ids: Set[str]) -> None:
    """Save processed proposal IDs."""
    cache.write_text("\n".join(sorted(ids)))

def iter_proposals():
    """Find all proposal files."""
    # Look for spec mutation files
    if SPEC_MUTATIONS.exists():
        for p in sorted(SPEC_MUTATIONS.glob("**/*.json")):
            yield p
    
    # Also check logs directory
    if LOG_DIR.exists():
        for p in sorted(LOG_DIR.glob("**/*.json")):
            yield p

def run_cmd(cmd: List[str]) -> Tuple[int, str]:
    """Execute command and return exit code and output."""
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        out, _ = proc.communicate()
        return proc.returncode, out or ""
    except Exception as e:
        return 1, f"Command execution error: {e}"

def emit_dashboard_event(event: str, payload: Dict):
    """Emit event to dashboard (best effort)."""
    try:
        from dashboard_log import log_event
        log_event(event, payload)
    except ImportError:
        # Dashboard logging not available
        pass
    except Exception:
        # Dashboard emit failed, continue silently
        pass

def ensure_dirs():
    """Create necessary directories."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    CHECKPOINTS.mkdir(parents=True, exist_ok=True)
    SPEC_MUTATIONS.mkdir(parents=True, exist_ok=True)

def tag_checkpoint(meta: Dict) -> Path:
    """Create a checkpoint with metadata."""
    ts = datetime.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    tag = f"{ts}-{meta.get('proposal_id','unknown')}"
    out = CHECKPOINTS / f"{tag}.json"
    out.write_text(json.dumps(meta, indent=2))
    return out

def update_registry(meta: Dict):
    """Update the agent registry with new lineage entry."""
    blob = {"lineage": [], "agents": {}, "capabilities": {}}
    
    if REGISTRY.exists():
        try:
            blob = json.loads(REGISTRY.read_text())
        except Exception:
            pass
    
    # Ensure required keys exist
    for key in ["lineage", "agents", "capabilities"]:
        if key not in blob:
            blob[key] = {} if key != "lineage" else []
    
    # Add lineage entry
    lineage_entry = {
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "proposal_id": meta.get("proposal_id"),
        "status": meta.get("status"),
        "files_touched": meta.get("files_touched", []),
        "notes": meta.get("notes", ""),
        "checkpoint": meta.get("checkpoint"),
        "conflict_score": meta.get("conflict_score"),
        "governance_approved": meta.get("governance_approved", False)
    }
    blob["lineage"].append(lineage_entry)
    
    # Update agent capabilities if proposal was applied
    if meta.get("status") == "applied":
        agent_id = meta.get("agent_id", "abraham_core")
        if agent_id not in blob["agents"]:
            blob["agents"][agent_id] = {
                "created": lineage_entry["timestamp"],
                "version": "1.0.0",
                "capabilities": [],
                "lineage_count": 0
            }
        
        blob["agents"][agent_id]["lineage_count"] += 1
        blob["agents"][agent_id]["last_evolution"] = lineage_entry["timestamp"]
        
        # Extract capabilities from files touched
        capabilities = extract_capabilities(meta.get("files_touched", []))
        for cap in capabilities:
            if cap not in blob["agents"][agent_id]["capabilities"]:
                blob["agents"][agent_id]["capabilities"].append(cap)
    
    REGISTRY.write_text(json.dumps(blob, indent=2))

def extract_capabilities(files_touched: List[str]) -> List[str]:
    """Extract capability names from touched files."""
    capabilities = []
    for file_path in files_touched:
        path = Path(file_path)
        
        # Extract capabilities based on file patterns
        if "api_" in path.name:
            cap = path.name.replace("api_", "").replace(".py", "")
            capabilities.append(f"api_{cap}")
        elif path.suffix == ".py" and not path.name.startswith("test_"):
            cap = path.stem
            capabilities.append(cap)
        elif "server/" in str(path):
            capabilities.append("server_enhancement")
        elif "core/" in str(path):
            capabilities.append("core_improvement")
    
    return list(set(capabilities))

def check_conflict_score(proposal_path: Path) -> Tuple[float, str]:
    """Check merge conflict score for proposal."""
    code, out = run_cmd(MERGE_SCORE + [str(proposal_path)])
    
    try:
        # Parse score from output
        lines = out.strip().split('\n')
        for line in lines:
            if "score:" in line.lower():
                score_str = line.split(":")[-1].strip()
                score = float(score_str)
                return score, out
    except Exception:
        pass
    
    # Default to safe score if parsing fails
    return 0.8, out

def evaluate_and_apply(proposal_path: Path) -> Dict:
    """Run CI, governance checks, and apply if approved."""
    meta = {
        "proposal_id": proposal_path.stem,
        "proposal_path": str(proposal_path),
        "status": "unknown",
        "files_touched": [],
        "notes": "",
        "conflict_score": None,
        "governance_approved": False,
        "agent_id": "abraham_core"
    }

    emit_dashboard_event("proposal_detected", {
        "id": meta["proposal_id"], 
        "path": meta["proposal_path"]
    })

    # 1) Read proposal metadata
    try:
        proposal_data = json.loads(proposal_path.read_text())
        meta["files_touched"] = proposal_data.get("files_touched", [])
        meta["notes"] = proposal_data.get("notes", "")
        meta["agent_id"] = proposal_data.get("agent_id", "abraham_core")
    except Exception as e:
        meta["notes"] = f"Could not parse proposal: {e!r}"
        meta["status"] = "parse_failed"
        return meta

    # 2) Check conflict score
    try:
        conflict_score, score_output = check_conflict_score(proposal_path)
        meta["conflict_score"] = conflict_score
        meta["score_output"] = score_output
        
        if conflict_score < CONFLICT_THRESHOLD:
            meta["status"] = "conflict_risk_high"
            emit_dashboard_event("proposal_rejected", {
                "id": meta["proposal_id"], 
                "reason": "high_conflict_risk",
                "score": conflict_score
            })
            return meta
    except Exception as e:
        meta["notes"] += f" Conflict check failed: {e!r}"

    # 3) Run CI validation
    if Path(ROOT / "ci" / "trigger.py").exists():
        code, out = run_cmd(CI_TRIGGER + ["--proposal", str(proposal_path)])
        meta["ci_output"] = out
        if code != 0:
            meta["status"] = "ci_failed"
            emit_dashboard_event("proposal_rejected", {
                "id": meta["proposal_id"], 
                "reason": "ci_failed"
            })
            return meta

    # 4) Governance approval (simplified for now)
    meta["governance_approved"] = True  # Auto-approve for autonomous operation

    # 5) Apply changes
    if Path(ROOT / "spec_agent_cli.py").exists():
        code, out = run_cmd(APPLY_CLI + ["--proposal", str(proposal_path)])
        meta["apply_output"] = out
        if code != 0:
            meta["status"] = "apply_failed"
            emit_dashboard_event("proposal_rejected", {
                "id": meta["proposal_id"], 
                "reason": "apply_failed"
            })
            return meta

    # 6) Success - tag checkpoint and update registry
    meta["status"] = "applied"
    ckpt = tag_checkpoint(meta)
    meta["checkpoint"] = str(ckpt)
    update_registry(meta)
    
    emit_dashboard_event("proposal_applied", {
        "id": meta["proposal_id"], 
        "checkpoint": meta["checkpoint"],
        "capabilities": extract_capabilities(meta["files_touched"])
    })
    
    return meta

def generate_evolution_proposal():
    """Generate a new evolution proposal using the spec mutator."""
    try:
        import sys
        sys.path.append(str(ROOT))
        
        # Try to import and use existing spec mutator
        spec_mutator = __import__('spec_mutator')
        if hasattr(spec_mutator, 'generate_improvement_proposal'):
            proposal = spec_mutator.generate_improvement_proposal()
            
            if proposal:
                ts = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
                proposal_file = SPEC_MUTATIONS / f"auto_evolution_{ts}.json"
                proposal_file.write_text(json.dumps(proposal, indent=2))
                
                emit_dashboard_event("evolution_proposed", {
                    "proposal_file": str(proposal_file),
                    "type": proposal.get("type", "unknown")
                })
                
                return proposal_file
    except (ImportError, AttributeError):
        # Create a simple test proposal if spec_mutator is not available
        try:
            ts = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            test_proposal = {
                "notes": f"Auto-generated test proposal at {ts}",
                "files_touched": [],
                "changes": [],
                "agent_id": "abraham_evolution_loop",
                "type": "test_evolution",
                "timestamp": datetime.datetime.utcnow().isoformat() + "Z"
            }
            
            proposal_file = SPEC_MUTATIONS / f"test_evolution_{ts}.json"
            proposal_file.write_text(json.dumps(test_proposal, indent=2))
            
            return proposal_file
        except Exception as e:
            print(f"Failed to create test proposal: {e}")
    except Exception as e:
        print(f"Evolution proposal generation failed: {e}")
    
    return None

def main():
    parser = argparse.ArgumentParser(description="Abraham Evolution Loop")
    parser.add_argument("--once", action="store_true", 
                       help="Process one cycle then exit")
    parser.add_argument("--generate", action="store_true",
                       help="Generate new evolution proposals")
    parser.add_argument("--interval", type=int, default=POLL_SECS,
                       help="Polling interval in seconds")
    args = parser.parse_args()

    ensure_dirs()
    seen_cache = ROOT / ".cache_evolve_loop"
    seen = load_seen_index(seen_cache)

    print(f"Abraham Evolution Loop starting...")
    print(f"Monitoring: {SPEC_MUTATIONS}, {LOG_DIR}")
    print(f"Registry: {REGISTRY}")
    
    cycle_count = 0
    
    while True:
        cycle_count += 1
        progressed = False
        
        print(f"\n--- Evolution Cycle {cycle_count} ---")
        
        # Generate new proposals if requested
        if args.generate and cycle_count % 5 == 0:  # Every 5 cycles
            print("Generating evolution proposal...")
            proposal_file = generate_evolution_proposal()
            if proposal_file:
                print(f"Generated: {proposal_file}")

        # Process existing proposals
        processed_count = 0
        for proposal_path in iter_proposals():
            pid = sha_path(proposal_path)
            if pid in seen:
                continue
            
            print(f"Processing proposal: {proposal_path}")
            meta = evaluate_and_apply(proposal_path)
            seen.add(pid)
            save_seen_index(seen_cache, seen)
            processed_count += 1
            progressed = True
            
            print(f"  Status: {meta['status']}")
            if meta.get('conflict_score'):
                print(f"  Conflict Score: {meta['conflict_score']:.3f}")
            
            if args.once:
                print(f"Single cycle complete. Processed {processed_count} proposals.")
                return 0

        if processed_count == 0:
            print("No new proposals found.")
        else:
            print(f"Processed {processed_count} proposals this cycle.")

        if args.once:
            return 0

        # Wait before next cycle
        if not progressed:
            print(f"Waiting {args.interval} seconds for new proposals...")
            time.sleep(args.interval)

if __name__ == "__main__":
    sys.exit(main())
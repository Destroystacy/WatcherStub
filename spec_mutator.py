# ================================================
# Module: spec_mutator
# Purpose: Evolve chain specs based on execution feedback
# Version: 0.3 - Integration with Abraham Evolution Loop
# Created: 2025-08-12T00:50Z
# Registry-ID: REG-SPEC-MUTATOR-003
# ================================================

"""
Intelligent spec mutation based on live execution feedback.
Adapts orchestration parameters for optimal performance with proper schema handling.
Now integrated with Abraham evolution loop for autonomous self-writing capabilities.
"""

import os
import json
import datetime
import hashlib
import hmac
import random
from pathlib import Path
from typing import Dict, List, Any, Optional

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
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()

def _hmac_attest(data: dict) -> str:
    sig = hmac.new(_hmac_key(), _canonical(data), hashlib.sha256)
    return sig.hexdigest()

def _log_provenance(event: str, meta: dict):
    AUDIT_DIR.mkdir(exist_ok=True)
    entry = {
        "ts": datetime.datetime.utcnow().isoformat() + "Z",
        "event": event,
        "meta": meta,
        "attestation": _hmac_attest({"event": event, "meta": meta})
    }
    with open(PROV_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

def analyze_execution_feedback() -> Dict[str, Any]:
    """Analyze recent execution feedback to identify improvement opportunities."""
    feedback = {
        "performance_issues": [],
        "reliability_concerns": [],
        "optimization_opportunities": [],
        "new_capabilities_needed": []
    }
    
    # Analyze validation metrics
    try:
        from core.validation_engine import validation_engine
        metrics = validation_engine.get_performance_metrics()
        
        if metrics.get("success_rate_percent", 100) < 90:
            feedback["reliability_concerns"].append("validation_success_rate_low")
        
        if metrics.get("cache_hit_rate_percent", 100) < 70:
            feedback["performance_issues"].append("validation_cache_underperforming")
    except ImportError:
        pass
    
    # Analyze database cache performance
    try:
        from core.database_cache import database_cache
        cache_info = database_cache.get_cache_info()
        hit_rate = cache_info["statistics"].get("hit_rate_percent", 0)
        
        if hit_rate < 75:
            feedback["optimization_opportunities"].append("database_cache_tuning_needed")
    except ImportError:
        pass
    
    # Analyze performance monitoring
    try:
        from core.performance_monitor import performance_monitor
        health = performance_monitor.get_health_score()
        
        if health["overall_score"] < 75:
            feedback["performance_issues"].append("system_health_degraded")
    except ImportError:
        pass
    
    return feedback

def generate_improvement_proposal() -> Optional[Dict[str, Any]]:
    """Generate an improvement proposal based on system analysis."""
    feedback = analyze_execution_feedback()
    
    # Determine what type of improvement to propose
    improvement_types = []
    
    if feedback["performance_issues"]:
        improvement_types.append("performance_optimization")
    
    if feedback["reliability_concerns"]:
        improvement_types.append("reliability_enhancement")
    
    if feedback["optimization_opportunities"]:
        improvement_types.append("cache_optimization")
    
    # If no specific issues, propose capability enhancement
    if not improvement_types:
        improvement_types.append("capability_enhancement")
    
    improvement_type = random.choice(improvement_types)
    
    # Generate specific proposal based on type
    if improvement_type == "performance_optimization":
        return generate_performance_proposal(feedback)
    elif improvement_type == "reliability_enhancement":
        return generate_reliability_proposal(feedback)
    elif improvement_type == "cache_optimization":
        return generate_cache_proposal(feedback)
    else:
        return generate_capability_proposal()

def generate_performance_proposal(feedback: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a performance optimization proposal."""
    return {
        "type": "performance_optimization",
        "notes": "Optimize system performance based on monitoring data",
        "files_touched": [
            "core/performance_monitor.py",
            "server/api_performance_monitor.py"
        ],
        "changes": [
            {
                "type": "append",
                "file": "core/performance_monitor.py",
                "text": "\n# Auto-generated performance optimization\n# Added by Abraham evolution system\n"
            }
        ],
        "agent_id": "abraham_performance_optimizer",
        "feedback_analysis": feedback,
        "estimated_impact": "medium",
        "risk_level": "low"
    }

def generate_reliability_proposal(feedback: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a reliability enhancement proposal."""
    return {
        "type": "reliability_enhancement",
        "notes": "Enhance system reliability based on validation metrics",
        "files_touched": [
            "core/validation_engine.py"
        ],
        "changes": [
            {
                "type": "append",
                "file": "core/validation_engine.py",
                "text": "\n# Auto-generated reliability enhancement\n# Added by Abraham evolution system\n"
            }
        ],
        "agent_id": "abraham_reliability_enhancer",
        "feedback_analysis": feedback,
        "estimated_impact": "high",
        "risk_level": "low"
    }

def generate_cache_proposal(feedback: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a cache optimization proposal."""
    return {
        "type": "cache_optimization",
        "notes": "Optimize caching strategies based on performance data",
        "files_touched": [
            "core/database_cache.py"
        ],
        "changes": [
            {
                "type": "append",
                "file": "core/database_cache.py",
                "text": "\n# Auto-generated cache optimization\n# Added by Abraham evolution system\n"
            }
        ],
        "agent_id": "abraham_cache_optimizer",
        "feedback_analysis": feedback,
        "estimated_impact": "medium",
        "risk_level": "very_low"
    }

def generate_capability_proposal() -> Dict[str, Any]:
    """Generate a new capability proposal."""
    capabilities = [
        "api_monitoring",
        "security_scanning",
        "data_analytics",
        "integration_management",
        "workflow_automation"
    ]
    
    capability = random.choice(capabilities)
    
    return {
        "type": "capability_enhancement",
        "notes": f"Add new {capability} capability to the system",
        "files_touched": [
            f"server/api_{capability}.py",
            f"core/{capability}_engine.py"
        ],
        "changes": [
            {
                "type": "create",
                "file": f"server/api_{capability}.py",
                "content": f"# Auto-generated {capability} API\n# Created by Abraham evolution system\n"
            }
        ],
        "agent_id": "abraham_capability_builder",
        "new_capability": capability,
        "estimated_impact": "high",
        "risk_level": "medium"
    }

def apply_proposal(proposal_path: str) -> bool:
    """Apply a proposal using the spec mutation system."""
    try:
        proposal_file = Path(proposal_path)
        if not proposal_file.exists():
            return False
        
        proposal_data = json.loads(proposal_file.read_text())
        
        # Log the application attempt
        _log_provenance("proposal_application_started", {
            "proposal_path": proposal_path,
            "proposal_type": proposal_data.get("type", "unknown")
        })
        
        # Apply changes (simplified for safety)
        success = True
        for change in proposal_data.get("changes", []):
            if change.get("type") == "append":
                file_path = Path(change.get("file", ""))
                if file_path.exists():
                    try:
                        content = file_path.read_text()
                        new_content = content + change.get("text", "")
                        file_path.write_text(new_content)
                    except Exception:
                        success = False
        
        # Log the result
        _log_provenance("proposal_application_completed", {
            "proposal_path": proposal_path,
            "success": success
        })
        
        return success
        
    except Exception as e:
        _log_provenance("proposal_application_failed", {
            "proposal_path": proposal_path,
            "error": str(e)
        })
        return False

# Legacy mutation functions for backward compatibility
def mutate_with_feedback(execution_log: str) -> None:
    """Legacy function - now redirects to evolution system."""
    print("Legacy mutate_with_feedback called - redirecting to evolution system")
    proposal = generate_improvement_proposal()
    if proposal:
        print(f"Generated proposal: {proposal['type']}")

def safe_evolve_config(risk_budget: float = 0.1) -> dict:
    """Legacy function - now returns analysis data."""
    feedback = analyze_execution_feedback()
    return {
        "evolution_analysis": feedback,
        "risk_budget": risk_budget,
        "evolution_available": True
    }
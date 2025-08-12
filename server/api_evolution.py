"""
Autonomous System Evolution API
Provides endpoints for spec agent evolution and CI/CD integration
"""

from flask import Blueprint, request, jsonify
import os
import sys
from pathlib import Path

# Add core directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.spec_agent import (
    propose_system_evolution,
    apply_proposal,
    analyze_system_gaps,
    read_file
)

evolution_bp = Blueprint('evolution', __name__, url_prefix='/api/evolution')

@evolution_bp.route('/propose', methods=['POST'])
def propose_evolution():
    """Generate system evolution proposals based on gap analysis"""
    try:
        proposal = propose_system_evolution()
        return jsonify(proposal)
    except Exception as e:
        return jsonify({"error": f"proposal_failed: {str(e)}"}), 500

@evolution_bp.route('/apply/<proposal_id>', methods=['POST'])
def apply_evolution(proposal_id):
    """Apply a specific evolution proposal"""
    try:
        # Check if we're in sandbox mode
        sandbox_mode = os.getenv("CUA_SANDBOX", "1") == "1"
        
        if sandbox_mode and not request.json.get("force_sandbox", False):
            return jsonify({
                "error": "sandbox_mode_active",
                "message": "Set CUA_SANDBOX=0 or use force_sandbox=true to apply changes"
            }), 400
        
        # Load the proposal
        proposal_file = f"governance/proposals/evolution_{proposal_id}.json"
        if not os.path.exists(proposal_file):
            return jsonify({"error": "proposal_not_found"}), 404
        
        import json
        with open(proposal_file, 'r') as f:
            proposal = json.load(f)
        
        # Apply the proposal
        result = apply_proposal(proposal)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": f"application_failed: {str(e)}"}), 500

@evolution_bp.route('/gaps', methods=['GET'])
def system_gaps():
    """Analyze system and return identified gaps"""
    try:
        gaps = analyze_system_gaps()
        return jsonify({
            "timestamp": "2025-08-12T04:00:00Z",
            "gaps_found": len(gaps),
            "gaps": gaps,
            "analysis_summary": {
                "enhancement_gaps": len([g for g in gaps if g["type"] == "enhancement"]),
                "reliability_gaps": len([g for g in gaps if g["type"] == "reliability"]),
                "performance_gaps": len([g for g in gaps if g["type"] == "performance"]),
                "observability_gaps": len([g for g in gaps if g["type"] == "observability"])
            }
        })
    except Exception as e:
        return jsonify({"error": f"gap_analysis_failed: {str(e)}"}), 500

@evolution_bp.route('/proposals', methods=['GET'])
def list_proposals():
    """List all evolution proposals"""
    try:
        proposal_dir = "governance/proposals"
        if not os.path.exists(proposal_dir):
            return jsonify({"proposals": [], "total": 0})
        
        import json
        import glob
        
        proposals = []
        for proposal_file in glob.glob(f"{proposal_dir}/evolution_*.json"):
            try:
                with open(proposal_file, 'r') as f:
                    proposal = json.load(f)
                    proposals.append({
                        "id": proposal["id"],
                        "timestamp": proposal["timestamp"],
                        "type": proposal["type"],
                        "mutations_count": len(proposal.get("mutations", [])),
                        "risk_level": proposal.get("risk_level", "unknown"),
                        "file_path": proposal_file
                    })
            except Exception:
                continue  # Skip corrupted files
        
        # Sort by timestamp (newest first)
        proposals.sort(key=lambda x: x["timestamp"], reverse=True)
        
        return jsonify({
            "proposals": proposals,
            "total": len(proposals),
            "timestamp": "2025-08-12T04:00:00Z"
        })
        
    except Exception as e:
        return jsonify({"error": f"list_failed: {str(e)}"}), 500

@evolution_bp.route('/status', methods=['GET'])
def evolution_status():
    """Get evolution system status and statistics"""
    try:
        import json
        import glob
        from datetime import datetime, date
        
        # Count proposals
        proposal_count = len(glob.glob("governance/proposals/evolution_*.json"))
        
        # Count recent logs
        log_file = f"logs/spec_agent/proposals_{date.today().isoformat()}.json"
        recent_proposals = 0
        if os.path.exists(log_file):
            try:
                with open(log_file, 'r') as f:
                    logs = json.load(f)
                    recent_proposals = len(logs)
            except:
                recent_proposals = 0
        
        # Check sandbox mode
        sandbox_mode = os.getenv("CUA_SANDBOX", "1") == "1"
        
        # Gap analysis
        gaps = analyze_system_gaps()
        
        return jsonify({
            "timestamp": datetime.utcnow().isoformat() + 'Z',
            "system_status": "operational",
            "sandbox_mode": sandbox_mode,
            "statistics": {
                "total_proposals": proposal_count,
                "recent_proposals": recent_proposals,
                "identified_gaps": len(gaps),
                "gap_breakdown": {
                    "enhancement": len([g for g in gaps if g["type"] == "enhancement"]),
                    "reliability": len([g for g in gaps if g["type"] == "reliability"]),
                    "performance": len([g for g in gaps if g["type"] == "performance"]),
                    "observability": len([g for g in gaps if g["type"] == "observability"])
                }
            },
            "next_actions": [
                "Run gap analysis to identify improvement opportunities",
                "Generate evolution proposals for identified gaps",
                "Review and apply proposals in controlled manner"
            ]
        })
        
    except Exception as e:
        return jsonify({"error": f"status_failed: {str(e)}"}), 500

@evolution_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for CI/CD integration"""
    try:
        # Basic health checks
        checks = {
            "spec_agent_module": True,
            "proposal_directory": os.path.exists("governance/proposals"),
            "log_directory": os.path.exists("logs/spec_agent"),
            "core_files_accessible": True
        }
        
        # Test core file access
        try:
            from core.spec_agent import analyze_system_gaps
            gaps = analyze_system_gaps()
            checks["gap_analysis"] = True
        except Exception:
            checks["gap_analysis"] = False
            checks["core_files_accessible"] = False
        
        all_healthy = all(checks.values())
        status_code = 200 if all_healthy else 503
        
        return jsonify({
            "status": "healthy" if all_healthy else "degraded",
            "timestamp": "2025-08-12T04:00:00Z",
            "checks": checks,
            "version": "1.0.0"
        }), status_code
        
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e),
            "timestamp": "2025-08-12T04:00:00Z"
        }), 500
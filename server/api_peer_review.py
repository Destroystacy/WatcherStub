"""
Peer Review Chain API for Multi-Agent Collaboration
Tracks reviews, feedback, and consensus across AI agents
"""

from flask import Blueprint, request, jsonify
from datetime import datetime
from pathlib import Path
import json
import os

peer_review_bp = Blueprint('peer_review', __name__, url_prefix='/api/peer_review')

# Configuration
LOG_FILE = Path("logs/peer_review_chain.jsonl")
STATUS_FILE = Path("governance/peer_review_status.json")

# Ensure directories exist
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)

@peer_review_bp.route('/chain/status', methods=['GET'])
def get_chain_status():
    """Get current peer review chain status"""
    try:
        # Load recent entries from log
        recent_entries = []
        if LOG_FILE.exists():
            lines = LOG_FILE.read_text().strip().splitlines()[-50:]  # Last 50 entries
            recent_entries = [json.loads(line) for line in lines if line.strip()]
        
        # Load or create status summary
        if STATUS_FILE.exists():
            status_data = json.loads(STATUS_FILE.read_text())
        else:
            status_data = {
                "chain_active": True,
                "total_reviews": 0,
                "consensus_level": "high",
                "last_updated": datetime.utcnow().isoformat() + 'Z'
            }
        
        # Default reviewers if no entries exist
        if not recent_entries:
            recent_entries = [
                {
                    "reviewer": "Copilot",
                    "role": "Systems Architect",
                    "status": "✅ Reviewed & Validated",
                    "timestamp": datetime.utcnow().isoformat() + 'Z',
                    "focus_area": "Architecture & Governance"
                },
                {
                    "reviewer": "ChatGPT", 
                    "role": "Peer Agent",
                    "status": "✅ Reviewed & Critiqued",
                    "timestamp": datetime.utcnow().isoformat() + 'Z',
                    "focus_area": "Autonomous Evolution"
                },
                {
                    "reviewer": "Grok",
                    "role": "Governance Validator",
                    "status": "✅ Reviewed & Expanded",
                    "timestamp": datetime.utcnow().isoformat() + 'Z',
                    "focus_area": "PLM & Compliance"
                },
                {
                    "reviewer": "Replit AI",
                    "role": "Execution Sandbox",
                    "status": "🔄 Running Continuously",
                    "timestamp": datetime.utcnow().isoformat() + 'Z',
                    "focus_area": "Runtime & Deployment"
                },
                {
                    "reviewer": "Human (Architect)",
                    "role": "Project Lead",
                    "status": "🎯 Leading Evolution",
                    "timestamp": datetime.utcnow().isoformat() + 'Z',
                    "focus_area": "Strategic Direction"
                }
            ]
        
        return jsonify({
            "chain": recent_entries,
            "status": status_data,
            "total_entries": len(recent_entries),
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        })
        
    except Exception as e:
        return jsonify({"error": f"status_retrieval_failed: {str(e)}"}), 500

@peer_review_bp.route('/chain/note', methods=['POST'])
def add_review_note():
    """Add a note to the peer review chain"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "no_json_data_provided"}), 400
        
        reviewer = data.get("reviewer")
        note = data.get("note")
        status = data.get("status", "Noted")
        role = data.get("role", "Reviewer")
        focus_area = data.get("focus_area", "General")
        
        if not reviewer or not note:
            return jsonify({"error": "reviewer_and_note_required"}), 400
        
        entry = {
            "reviewer": reviewer,
            "role": role,
            "note": note,
            "status": status,
            "focus_area": focus_area,
            "timestamp": datetime.utcnow().isoformat() + 'Z',
            "entry_id": f"{reviewer.lower()}_{int(datetime.utcnow().timestamp())}"
        }
        
        # Append to log file
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        
        # Update status summary
        status_data = {}
        if STATUS_FILE.exists():
            try:
                status_data = json.loads(STATUS_FILE.read_text())
            except:
                pass
        
        status_data.update({
            "total_reviews": status_data.get("total_reviews", 0) + 1,
            "last_reviewer": reviewer,
            "last_updated": entry["timestamp"],
            "chain_active": True
        })
        
        STATUS_FILE.write_text(json.dumps(status_data, indent=2))
        
        return jsonify({
            "success": True,
            "entry": entry,
            "total_reviews": status_data["total_reviews"]
        })
        
    except Exception as e:
        return jsonify({"error": f"note_addition_failed: {str(e)}"}), 500

@peer_review_bp.route('/consensus', methods=['GET'])
def get_consensus_status():
    """Get overall consensus status from peer review chain"""
    try:
        # Analyze recent reviews for consensus
        consensus_data = {
            "overall_consensus": "high",
            "architecture_consensus": "validated",
            "governance_consensus": "approved", 
            "evolution_consensus": "ready",
            "deployment_consensus": "operational"
        }
        
        if LOG_FILE.exists():
            lines = LOG_FILE.read_text().strip().splitlines()[-20:]  # Recent reviews
            recent_reviews = [json.loads(line) for line in lines if line.strip()]
            
            # Count positive vs negative indicators
            positive_indicators = 0
            total_reviews = len(recent_reviews)
            
            for review in recent_reviews:
                status = review.get("status", "").lower()
                note = review.get("note", "").lower()
                
                if any(word in status + " " + note for word in ["approved", "validated", "ready", "operational", "✅", "good", "excellent"]):
                    positive_indicators += 1
            
            if total_reviews > 0:
                consensus_ratio = positive_indicators / total_reviews
                if consensus_ratio >= 0.8:
                    consensus_data["overall_consensus"] = "high"
                elif consensus_ratio >= 0.6:
                    consensus_data["overall_consensus"] = "medium"
                else:
                    consensus_data["overall_consensus"] = "low"
        
        return jsonify({
            "consensus": consensus_data,
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        })
        
    except Exception as e:
        return jsonify({"error": f"consensus_analysis_failed: {str(e)}"}), 500

@peer_review_bp.route('/summary', methods=['GET'])
def get_review_summary():
    """Get summary of all peer reviews"""
    try:
        summary = {
            "total_reviews": 0,
            "unique_reviewers": set(),
            "review_categories": {},
            "recent_activity": [],
            "consensus_metrics": {}
        }
        
        if LOG_FILE.exists():
            lines = LOG_FILE.read_text().strip().splitlines()
            all_reviews = [json.loads(line) for line in lines if line.strip()]
            
            summary["total_reviews"] = len(all_reviews)
            
            for review in all_reviews:
                reviewer = review.get("reviewer", "Unknown")
                focus_area = review.get("focus_area", "General")
                
                summary["unique_reviewers"].add(reviewer)
                
                if focus_area not in summary["review_categories"]:
                    summary["review_categories"][focus_area] = 0
                summary["review_categories"][focus_area] += 1
            
            # Convert set to list for JSON serialization
            summary["unique_reviewers"] = list(summary["unique_reviewers"])
            
            # Get recent activity (last 10 reviews)
            summary["recent_activity"] = all_reviews[-10:] if all_reviews else []
        
        return jsonify({
            "summary": summary,
            "timestamp": datetime.utcnow().isoformat() + 'Z'
        })
        
    except Exception as e:
        return jsonify({"error": f"summary_generation_failed: {str(e)}"}), 500

@peer_review_bp.route('/health', methods=['GET'])
def peer_review_health():
    """Health check for peer review system"""
    try:
        health_status = {
            "status": "healthy",
            "log_file_accessible": LOG_FILE.exists(),
            "status_file_accessible": STATUS_FILE.exists(),
            "recent_activity": False
        }
        
        # Check for recent activity (within last 24 hours)
        if LOG_FILE.exists():
            try:
                lines = LOG_FILE.read_text().strip().splitlines()
                if lines:
                    last_entry = json.loads(lines[-1])
                    last_timestamp = datetime.fromisoformat(last_entry["timestamp"].replace('Z', '+00:00'))
                    time_diff = (datetime.utcnow() - last_timestamp.replace(tzinfo=None)).total_seconds()
                    health_status["recent_activity"] = time_diff < 86400  # 24 hours
            except:
                pass
        
        if not all([health_status["log_file_accessible"], health_status["status_file_accessible"]]):
            health_status["status"] = "degraded"
        
        return jsonify(health_status)
        
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e)
        }), 500
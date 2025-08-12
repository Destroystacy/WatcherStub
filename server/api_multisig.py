"""
Multi-signature attestation module for enterprise-grade governance.
Implements M-of-N signature requirements for workflow approvals.
"""

import json
import hashlib
from datetime import datetime
from pathlib import Path
from flask import Blueprint, request, jsonify

# Create blueprint for multi-sig endpoints
multisig_bp = Blueprint('multisig', __name__, url_prefix='/api/multisig')

# In-memory signature storage (in production, use persistent storage)
SIGNATURES = {}
MULTISIG_LOG = Path("audit/multisig_attestations.jsonl")

def _record_signature(workflow: str, signer: str):
    """Record a signature for a workflow."""
    # Calculate workflow digest
    try:
        with open(workflow, 'rb') as f:
            content = f.read()
        digest = hashlib.sha256(content).hexdigest()
    except Exception:
        return {}
    
    # Initialize workflow signatures if not exists
    if workflow not in SIGNATURES:
        SIGNATURES[workflow] = {}
    
    # Record the signature
    SIGNATURES[workflow][signer] = {
        "digest": digest,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "signer": signer
    }
    
    return SIGNATURES[workflow]

def _finalize_attestation(workflow: str, required: int) -> dict:
    """Finalize attestation if enough signatures are collected."""
    signatures = SIGNATURES.get(workflow, {})
    
    if len(signatures) >= required:
        # Create finalized attestation record
        attestation = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "workflow": workflow,
            "signers": list(signatures.keys()),
            "digest": list(signatures.values())[0]["digest"],  # All should have same digest
            "required_signatures": required,
            "actual_signatures": len(signatures),
            "status": "finalized"
        }
        
        # Save to persistent log
        MULTISIG_LOG.parent.mkdir(parents=True, exist_ok=True)
        with MULTISIG_LOG.open("a") as f:
            f.write(json.dumps(attestation) + "\n")
        
        # Clear from memory (attestation complete)
        del SIGNATURES[workflow]
        
        return attestation
    
    return None

@multisig_bp.route("/sign", methods=["POST"])
def sign_workflow():
    """Sign a workflow as part of multi-signature approval."""
    try:
        body = request.get_json()
        if not body:
            return jsonify({"error": "no_json_data"}), 400
        
        workflow_path = body.get("path", "")
        signer = body.get("signer", "")
        required = body.get("required", 2)
        
        if not workflow_path or not signer:
            return jsonify({"error": "missing_path_or_signer"}), 400
        
        if not Path(workflow_path).exists():
            return jsonify({"error": "workflow_not_found"}), 404
        
        if required < 1:
            return jsonify({"error": "invalid_required_count"}), 400
        
        # Record the signature
        current_signatures = _record_signature(workflow_path, signer)
        if not current_signatures:
            return jsonify({"error": "failed_to_record_signature"}), 500
        
        # Check if we can finalize
        finalized_attestation = _finalize_attestation(workflow_path, required)
        
        # Prepare response
        response = {
            "success": True,
            "workflow": workflow_path,
            "signer": signer,
            "current_signers": list(current_signatures.keys()),
            "signatures_count": len(current_signatures),
            "required_count": required,
            "finalized": finalized_attestation is not None
        }
        
        if finalized_attestation:
            response["attestation"] = finalized_attestation
            response["message"] = f"Workflow finalized with {len(current_signatures)} signatures"
        else:
            needed = required - len(current_signatures)
            response["message"] = f"Signature recorded. {needed} more signature(s) needed."
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"error": f"signature_failed: {str(e)}"}), 500

@multisig_bp.route("/status/<path:workflow_path>", methods=["GET"])
def get_workflow_status(workflow_path):
    """Get multi-signature status for a workflow."""
    try:
        if not Path(workflow_path).exists():
            return jsonify({"error": "workflow_not_found"}), 404
        
        current_signatures = SIGNATURES.get(workflow_path, {})
        
        return jsonify({
            "workflow": workflow_path,
            "signatures": [
                {
                    "signer": signer,
                    "timestamp": sig_data["timestamp"],
                    "digest": sig_data["digest"][:16] + "..."
                }
                for signer, sig_data in current_signatures.items()
            ],
            "signatures_count": len(current_signatures),
            "pending": len(current_signatures) > 0
        })
        
    except Exception as e:
        return jsonify({"error": f"status_failed: {str(e)}"}), 500

@multisig_bp.route("/pending", methods=["GET"])
def list_pending_signatures():
    """List all workflows with pending signatures."""
    try:
        pending_workflows = []
        
        for workflow, signatures in SIGNATURES.items():
            pending_workflows.append({
                "workflow": workflow,
                "signatures_count": len(signatures),
                "signers": list(signatures.keys()),
                "last_signature": max(
                    signatures.values(),
                    key=lambda x: x["timestamp"]
                )["timestamp"] if signatures else None
            })
        
        return jsonify({
            "pending_workflows": pending_workflows,
            "total_pending": len(pending_workflows),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })
        
    except Exception as e:
        return jsonify({"error": f"pending_list_failed: {str(e)}"}), 500

@multisig_bp.route("/history", methods=["GET"])
def get_attestation_history():
    """Get history of finalized multi-signature attestations."""
    try:
        limit = int(request.args.get('limit', 50))
        
        attestations = []
        if MULTISIG_LOG.exists():
            with MULTISIG_LOG.open('r') as f:
                for line in f:
                    if line.strip():
                        try:
                            attestation = json.loads(line.strip())
                            attestations.append(attestation)
                        except json.JSONDecodeError:
                            continue
        
        # Sort by timestamp, most recent first
        attestations = sorted(
            attestations,
            key=lambda x: x.get("timestamp", ""),
            reverse=True
        )[:limit]
        
        return jsonify({
            "attestations": attestations,
            "total": len(attestations),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })
        
    except Exception as e:
        return jsonify({"error": f"history_failed: {str(e)}"}), 500

@multisig_bp.route("/clear/<path:workflow_path>", methods=["DELETE"])
def clear_workflow_signatures(workflow_path):
    """Clear pending signatures for a workflow (admin function)."""
    try:
        if workflow_path in SIGNATURES:
            cleared_count = len(SIGNATURES[workflow_path])
            del SIGNATURES[workflow_path]
            
            return jsonify({
                "success": True,
                "workflow": workflow_path,
                "cleared_signatures": cleared_count,
                "message": "Pending signatures cleared"
            })
        else:
            return jsonify({
                "success": True,
                "workflow": workflow_path,
                "cleared_signatures": 0,
                "message": "No pending signatures found"
            })
        
    except Exception as e:
        return jsonify({"error": f"clear_failed: {str(e)}"}), 500

@multisig_bp.route("/requirements", methods=["POST"])
def set_workflow_requirements():
    """Set signature requirements for workflow types."""
    try:
        body = request.get_json()
        if not body:
            return jsonify({"error": "no_json_data"}), 400
        
        # This would typically be stored in a database
        # For now, we'll just validate the structure
        workflow_type = body.get("workflow_type", "")
        required_signatures = body.get("required_signatures", 2)
        authorized_signers = body.get("authorized_signers", [])
        
        if not workflow_type or required_signatures < 1:
            return jsonify({"error": "invalid_requirements"}), 400
        
        # In a real implementation, store these requirements
        return jsonify({
            "success": True,
            "workflow_type": workflow_type,
            "required_signatures": required_signatures,
            "authorized_signers": len(authorized_signers),
            "message": "Requirements would be stored (not implemented in demo)"
        })
        
    except Exception as e:
        return jsonify({"error": f"requirements_failed: {str(e)}"}), 500
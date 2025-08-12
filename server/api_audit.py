"""
Enhanced audit trail API with diff tracking, compliance export, and attestation capabilities.
Implements enterprise-grade audit features from peer review recommendations.
"""

import json
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from flask import Blueprint, request, jsonify, send_file
from zipfile import ZipFile
from io import BytesIO
import hmac
import os

# Create blueprint for audit endpoints
audit_bp = Blueprint('audit_enhanced', __name__, url_prefix='/api/audit')

def _get_attest_key() -> bytes:
    """Get attestation key from environment or use development fallback."""
    key = os.getenv("ATTEST_KEY", "dev-attest-key-for-orchestration")
    return key.encode()

def _canonical_json(obj) -> bytes:
    """Create canonical JSON representation for signing."""
    return json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()

def _sign_record(payload: dict) -> dict:
    """Sign a record with HMAC-SHA256."""
    data = _canonical_json(payload)
    sig = hmac.new(_get_attest_key(), data, hashlib.sha256).hexdigest()
    return {"payload": payload, "sig_alg": "HMAC-SHA256", "sig": sig}

def _verify_record(record: dict) -> bool:
    """Verify a signed record."""
    if "payload" not in record or "sig" not in record:
        return False
    expected = hmac.new(_get_attest_key(), _canonical_json(record["payload"]), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, record.get("sig", ""))

def _safe_read_jsonl(filepath, limit=100):
    """Safely read JSONL file with limit."""
    try:
        if Path(filepath).exists():
            with open(filepath, 'r') as f:
                lines = []
                for line in f:
                    if line.strip():
                        try:
                            lines.append(json.loads(line.strip()))
                        except json.JSONDecodeError:
                            continue
                return lines[-limit:]
    except Exception:
        pass
    return []

def _log_audit_action(user: str, action: str, target: str, **kwargs):
    """Log an audit action with cryptographic attestation."""
    audit_dir = Path("audit")
    audit_dir.mkdir(exist_ok=True)
    
    audit_log = audit_dir / "audit_trail.jsonl"
    
    # Create audit record
    record = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "user": user,
        "action": action,
        "target": target,
        "session_id": datetime.now().strftime("%Y%m%d_%H%M%S"),
        **kwargs
    }
    
    # Sign the record
    signed_record = _sign_record(record)
    
    # Append to audit log
    with audit_log.open("a") as f:
        f.write(json.dumps(signed_record) + "\n")
    
    return signed_record

@audit_bp.route("/diff", methods=["POST"])
def log_workflow_diff():
    """Log workflow differences directly into audit trail."""
    try:
        body = request.get_json()
        if not body:
            return jsonify({"error": "no_json_data"}), 400
        
        user = body.get("user", "unknown")
        path = body.get("path", "")
        old_path = body.get("old_path", "")
        reason = body.get("reason", "workflow updated")
        
        if not path or not old_path:
            return jsonify({"error": "missing_paths"}), 400
        
        # Read workflow files
        try:
            with open(path, 'r') as f:
                new_workflow = json.load(f)
            with open(old_path, 'r') as f:
                old_workflow = json.load(f)
        except Exception as e:
            return jsonify({"error": f"file_read_error: {str(e)}"}), 400
        
        # Calculate differences
        changes = []
        new_steps = new_workflow.get("steps", []) if isinstance(new_workflow, dict) else []
        old_steps = old_workflow.get("steps", []) if isinstance(old_workflow, dict) else []
        
        # Added steps
        for i, step in enumerate(new_steps):
            if i >= len(old_steps):
                changes.append({"type": "add", "index": i, "step": step})
            elif step != old_steps[i]:
                changes.append({"type": "modify", "index": i, "before": old_steps[i], "after": step})
        
        # Removed steps
        for i in range(len(new_steps), len(old_steps)):
            changes.append({"type": "remove", "index": i, "step": old_steps[i]})
        
        # Log the diff
        signed_record = _log_audit_action(
            user=user,
            action="workflow_diff",
            target=path,
            before=old_workflow,
            after=new_workflow,
            changes=changes,
            reason=reason,
            changes_count=len(changes)
        )
        
        return jsonify({
            "success": True,
            "changes": changes,
            "changes_count": len(changes),
            "audit_signature": signed_record["sig"][:16] + "..."
        })
        
    except Exception as e:
        return jsonify({"error": f"diff_failed: {str(e)}"}), 500

@audit_bp.route("/export", methods=["GET"])
def export_compliance_logs():
    """Export all audit logs as ZIP archive for compliance."""
    try:
        archive = BytesIO()
        
        with ZipFile(archive, "w") as zipf:
            # Add audit logs
            audit_dir = Path("audit")
            if audit_dir.exists():
                for log_file in audit_dir.glob("*.jsonl"):
                    zipf.write(log_file, arcname=f"audit/{log_file.name}")
            
            # Add compliance logs
            logs_dir = Path("logs")
            if logs_dir.exists():
                for log_file in logs_dir.glob("*.log"):
                    zipf.write(log_file, arcname=f"compliance/{log_file.name}")
                for log_file in logs_dir.glob("compliance_audit_*.jsonl"):
                    zipf.write(log_file, arcname=f"compliance/{log_file.name}")
            
            # Add rollback logs
            if Path("rollback_events.json").exists():
                zipf.write("rollback_events.json", arcname="rollback/rollback_events.json")
            if Path("rollback_log.md").exists():
                zipf.write("rollback_log.md", arcname="rollback/rollback_log.md")
            
            # Add system snapshots
            if Path("status.json").exists():
                zipf.write("status.json", arcname="snapshots/status.json")
            if Path("chain_config.json").exists():
                zipf.write("chain_config.json", arcname="snapshots/chain_config.json")
            
            # Create export manifest
            manifest = {
                "export_timestamp": datetime.utcnow().isoformat() + "Z",
                "export_type": "compliance_audit",
                "files_included": [item.filename for item in zipf.infolist()],
                "total_files": len(zipf.infolist())
            }
            
            # Sign the manifest
            signed_manifest = _sign_record(manifest)
            zipf.writestr("export_manifest.json", json.dumps(signed_manifest, indent=2))
        
        archive.seek(0)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"compliance_export_{timestamp}.zip"
        
        # Log the export
        _log_audit_action(
            user=request.remote_addr or "system",
            action="compliance_export",
            target=filename,
            files_count=len(manifest["files_included"])
        )
        
        return send_file(
            archive,
            download_name=filename,
            as_attachment=True,
            mimetype="application/zip"
        )
        
    except Exception as e:
        return jsonify({"error": f"export_failed: {str(e)}"}), 500

@audit_bp.route("/attest", methods=["POST"])
def attest_workflow():
    """Attest (approve) a workflow with cryptographic signature."""
    try:
        body = request.get_json()
        if not body:
            return jsonify({"error": "no_json_data"}), 400
        
        workflow_path = body.get("path", "")
        approver = body.get("approver", "unknown")
        
        if not workflow_path or not approver:
            return jsonify({"error": "missing_path_or_approver"}), 400
        
        if not Path(workflow_path).exists():
            return jsonify({"error": "workflow_not_found"}), 404
        
        # Read workflow content
        with open(workflow_path, 'r') as f:
            workflow_content = f.read()
        
        # Create content digest
        content_digest = hashlib.sha256(workflow_content.encode()).hexdigest()
        
        # Create attestation record
        attestation = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "workflow": workflow_path,
            "approver": approver,
            "content_digest": content_digest,
            "attestation_type": "workflow_approval"
        }
        
        # Sign and log the attestation
        signed_record = _log_audit_action(
            user=approver,
            action="workflow_attestation",
            target=workflow_path,
            content_digest=content_digest,
            attestation=attestation
        )
        
        # Also save to dedicated attestation log
        attest_dir = Path("audit/attestations")
        attest_dir.mkdir(parents=True, exist_ok=True)
        
        attest_log = attest_dir / "workflow_attestations.jsonl"
        with attest_log.open("a") as f:
            f.write(json.dumps(signed_record) + "\n")
        
        return jsonify({
            "success": True,
            "attestation": attestation,
            "signature": signed_record["sig"][:16] + "...",
            "digest": content_digest
        })
        
    except Exception as e:
        return jsonify({"error": f"attestation_failed: {str(e)}"}), 500

@audit_bp.route("/verify", methods=["POST"])
def verify_audit_record():
    """Verify the integrity of an audit record."""
    try:
        body = request.get_json()
        if not body:
            return jsonify({"error": "no_json_data"}), 400
        
        # Verify the record signature
        is_valid = _verify_record(body)
        
        return jsonify({
            "valid": is_valid,
            "signature_algorithm": body.get("sig_alg", "unknown"),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })
        
    except Exception as e:
        return jsonify({
            "valid": False,
            "error": f"verification_failed: {str(e)}"
        })

@audit_bp.route("/trail", methods=["GET"])
def get_audit_trail():
    """Get complete audit trail with pagination."""
    try:
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        action_filter = request.args.get('action', '')
        user_filter = request.args.get('user', '')
        
        audit_entries = []
        
        # Read main audit trail
        audit_log = Path("audit/audit_trail.jsonl")
        if audit_log.exists():
            entries = _safe_read_jsonl(audit_log, limit * 2)  # Get more for filtering
            for entry in entries:
                payload = entry.get("payload", {})
                
                # Apply filters
                if action_filter and action_filter not in payload.get("action", ""):
                    continue
                if user_filter and user_filter not in payload.get("user", ""):
                    continue
                
                audit_entries.append({
                    "timestamp": payload.get("timestamp", ""),
                    "user": payload.get("user", "unknown"),
                    "action": payload.get("action", ""),
                    "target": payload.get("target", ""),
                    "verified": _verify_record(entry),
                    "signature": entry.get("sig", "")[:16] + "..." if entry.get("sig") else ""
                })
        
        # Sort by timestamp and apply pagination
        audit_entries = sorted(audit_entries, key=lambda x: x.get("timestamp", ""), reverse=True)
        total_entries = len(audit_entries)
        audit_entries = audit_entries[offset:offset + limit]
        
        return jsonify({
            "audit_trail": audit_entries,
            "total": total_entries,
            "limit": limit,
            "offset": offset,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })
        
    except Exception as e:
        return jsonify({"error": f"trail_failed: {str(e)}"}), 500

@audit_bp.route("/statistics", methods=["GET"])
def get_audit_statistics():
    """Get audit trail statistics and metrics."""
    try:
        stats = {
            "total_entries": 0,
            "actions_by_type": {},
            "users_active": set(),
            "recent_activity": [],
            "integrity_status": {"verified": 0, "failed": 0}
        }
        
        # Analyze audit trail
        audit_log = Path("audit/audit_trail.jsonl")
        if audit_log.exists():
            entries = _safe_read_jsonl(audit_log, 1000)  # Analyze recent entries
            stats["total_entries"] = len(entries)
            
            for entry in entries:
                payload = entry.get("payload", {})
                
                # Count actions by type
                action = payload.get("action", "unknown")
                stats["actions_by_type"][action] = stats["actions_by_type"].get(action, 0) + 1
                
                # Track active users
                user = payload.get("user", "unknown")
                stats["users_active"].add(user)
                
                # Check integrity
                if _verify_record(entry):
                    stats["integrity_status"]["verified"] += 1
                else:
                    stats["integrity_status"]["failed"] += 1
                
                # Recent activity (last 10)
                if len(stats["recent_activity"]) < 10:
                    stats["recent_activity"].append({
                        "timestamp": payload.get("timestamp", ""),
                        "user": user,
                        "action": action,
                        "target": payload.get("target", "")
                    })
        
        # Convert set to list for JSON serialization
        stats["users_active"] = list(stats["users_active"])
        stats["users_count"] = len(stats["users_active"])
        
        return jsonify({
            "statistics": stats,
            "generated_at": datetime.utcnow().isoformat() + "Z"
        })
        
    except Exception as e:
        return jsonify({"error": f"statistics_failed: {str(e)}"}), 500
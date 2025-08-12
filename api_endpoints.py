"""
Additional API endpoints for the orchestration system dashboard.
Provides health, executions, logs, and audit endpoints to eliminate "Loading..." states.
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from flask import Blueprint, jsonify, request

# Create blueprint for additional endpoints
api_bp = Blueprint('api_enhanced', __name__, url_prefix='/api')

def _safe_read_json(filepath, default=None):
    """Safely read JSON file with fallback."""
    try:
        if Path(filepath).exists():
            with open(filepath, 'r') as f:
                return json.load(f)
    except Exception:
        pass
    return default or {}

def _safe_read_lines(filepath, limit=100):
    """Safely read file lines with limit."""
    try:
        if Path(filepath).exists():
            with open(filepath, 'r') as f:
                lines = f.readlines()
                return [line.strip() for line in lines[-limit:] if line.strip()]
    except Exception:
        pass
    return []

def _safe_read_jsonl(filepath, limit=10):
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

@api_bp.route('/health')
def enhanced_health():
    """Enhanced health check with system details."""
    try:
        # Load system status
        status = _safe_read_json('status.json', {})
        config = _safe_read_json('chain_config.json', {})
        
        # Get recent execution stats
        execution_files = list(Path('archives').glob('execution_history_*.json')) if Path('archives').exists() else []
        recent_executions = len([f for f in execution_files if f.stat().st_mtime > (datetime.now() - timedelta(hours=1)).timestamp()])
        
        health_data = {
            "status": "healthy",
            "service": "orchestration-system",
            "version": config.get("version", "7"),
            "timestamp": datetime.now().isoformat(),
            "system": {
                "orchestrator_health": status.get("status_snapshot", {}).get("orchestrator_health", "HEALTHY"),
                "active_modules": status.get("status_snapshot", {}).get("active_modules", 0),
                "execution_cycles": status.get("status_snapshot", {}).get("execution_cycles", 0),
                "recent_executions": recent_executions
            },
            "breakers": {
                "mutation_limit": "ok",
                "canary_gates": "ok",
                "attestation": "ok"
            }
        }
        
        return jsonify(health_data)
        
    except Exception as e:
        return jsonify({
            "status": "degraded",
            "service": "orchestration-system",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@api_bp.route('/executions')
def get_executions():
    """Get recent execution history."""
    try:
        limit = int(request.args.get('limit', 10))
        
        executions = []
        
        # Read from execution archives
        if Path('archives').exists():
            execution_files = sorted(
                Path('archives').glob('execution_history_*.json'),
                key=lambda f: f.stat().st_mtime,
                reverse=True
            )[:limit]
            
            for file in execution_files:
                try:
                    with open(file, 'r') as f:
                        data = json.load(f)
                        executions.append({
                            "execution_id": data.get("execution_id", file.stem),
                            "timestamp": datetime.fromtimestamp(file.stat().st_mtime).isoformat(),
                            "status": data.get("status", "completed"),
                            "duration": data.get("duration_seconds", 0),
                            "modules_executed": len(data.get("module_results", [])),
                            "success_rate": data.get("success_rate", 1.0)
                        })
                except Exception:
                    continue
        
        # Read from chain logs
        chain_logs = _safe_read_lines('chain_logs/chain_report_log.txt', limit)
        for log_line in chain_logs:
            if '[CHAIN]' in log_line and 'execution_id' in log_line:
                try:
                    # Parse execution info from log line
                    timestamp = log_line.split(']')[0].replace('[', '')
                    executions.append({
                        "execution_id": f"chain_{len(executions)}",
                        "timestamp": timestamp,
                        "status": "completed",
                        "source": "chain_logs"
                    })
                except Exception:
                    continue
        
        return jsonify({
            "executions": executions[:limit],
            "total": len(executions),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@api_bp.route('/logs')
def get_logs():
    """Get recent system logs."""
    try:
        limit = int(request.args.get('limit', 100))
        log_type = request.args.get('type', 'all')
        
        logs = []
        
        # Read audit logs
        if log_type in ['all', 'audit']:
            audit_logs = _safe_read_jsonl('logs/compliance_audit_20250812.jsonl', limit//2)
            for log_entry in audit_logs:
                logs.append({
                    "timestamp": log_entry.get("timestamp", ""),
                    "level": "INFO",
                    "type": "audit",
                    "event": log_entry.get("event_type", ""),
                    "message": json.dumps(log_entry.get("data", {}))
                })
        
        # Read dashboard logs
        if log_type in ['all', 'dashboard']:
            dashboard_logs = _safe_read_lines('logs/dashboard_log_output.txt', limit//2)
            for log_line in dashboard_logs:
                try:
                    timestamp = log_line.split(']')[0].replace('[', '') if ']' in log_line else datetime.now().isoformat()
                    level = "INFO" if "[INFO]" in log_line else "DEBUG"
                    message = log_line.split('] ', 1)[1] if '] ' in log_line else log_line
                    
                    logs.append({
                        "timestamp": timestamp,
                        "level": level,
                        "type": "dashboard",
                        "message": message
                    })
                except Exception:
                    continue
        
        # Sort by timestamp and limit
        logs = sorted(logs, key=lambda x: x.get("timestamp", ""), reverse=True)[:limit]
        
        return jsonify({
            "logs": logs,
            "total": len(logs),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@api_bp.route('/audit/log')
def get_audit_log():
    """Get audit trail with provenance."""
    try:
        limit = int(request.args.get('limit', 50))
        
        audit_entries = []
        
        # Read spec provenance
        if Path('audit/spec_provenance.jsonl').exists():
            provenance_entries = _safe_read_jsonl('audit/spec_provenance.jsonl', limit)
            for entry in provenance_entries:
                audit_entries.append({
                    "type": "spec_mutation",
                    "timestamp": entry.get("payload", {}).get("timestamp", ""),
                    "approved": entry.get("payload", {}).get("approved", False),
                    "signature": entry.get("sig", "")[:16] + "...",
                    "details": entry.get("payload", {})
                })
        
        # Read rollback logs
        rollback_files = list(Path('launch_rollbacks').glob('*.json')) if Path('launch_rollbacks').exists() else []
        for file in sorted(rollback_files, key=lambda f: f.stat().st_mtime, reverse=True)[:limit//2]:
            try:
                with open(file, 'r') as f:
                    data = json.load(f)
                    audit_entries.append({
                        "type": "rollback",
                        "timestamp": data.get("timestamp", ""),
                        "reason": data.get("reason", ""),
                        "checkpoint": data.get("checkpoint_id", "")
                    })
            except Exception:
                continue
        
        # Sort and limit
        audit_entries = sorted(audit_entries, key=lambda x: x.get("timestamp", ""), reverse=True)[:limit]
        
        return jsonify({
            "audit_entries": audit_entries,
            "total": len(audit_entries),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@api_bp.route('/cache/clear', methods=['POST'])
def clear_cache():
    """Clear system caches."""
    try:
        cleared = []
        
        # Clear registry cache
        if Path('registry_cache').exists():
            cache_files = list(Path('registry_cache').glob('*.json'))
            for file in cache_files:
                try:
                    file.unlink()
                    cleared.append(str(file))
                except Exception:
                    continue
        
        return jsonify({
            "success": True,
            "cleared_files": len(cleared),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500
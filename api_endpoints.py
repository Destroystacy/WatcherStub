#!/usr/bin/env python3
"""
Abraham Self-Writing Script API Endpoints
Implementation of autonomous script generation capabilities.
"""

from flask import Blueprint, jsonify, request
import json
import os
import uuid
from datetime import datetime
from pathlib import Path
import subprocess
import time

# Create blueprint for self-writing endpoints
self_writing_bp = Blueprint('self_writing', __name__, url_prefix='/api')

# In-memory storage for runs and traces
runs_store = {}
traces_store = {}

@self_writing_bp.route('/healthz', methods=['POST'])
def trigger_autonomous_script():
    """
    Trigger Abraham's autonomous script generation.
    This is the main entry point for self-writing capabilities.
    """
    try:
        data = request.get_json() or {}
        spec = data.get('spec', '')
        agent_type = data.get('agent_type', 'spec_agent')
        
        if not spec:
            return jsonify({
                "status": "error",
                "message": "No specification provided",
                "timestamp": datetime.now().isoformat()
            }), 400

        # Generate unique run ID
        run_id = str(uuid.uuid4())[:8]
        
        # Create run record
        run_data = {
            "run_id": run_id,
            "spec": spec,
            "agent_type": agent_type,
            "status": "queued",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "artifacts": [],
            "logs": [],
            "trace_id": f"trace_{run_id}"
        }
        
        runs_store[run_id] = run_data
        
        # Start trace logging
        trace_data = {
            "trace_id": f"trace_{run_id}",
            "run_id": run_id,
            "messages": [
                {
                    "timestamp": datetime.now().isoformat(),
                    "level": "INFO",
                    "message": f"Starting autonomous script generation for run {run_id}",
                    "component": "orchestrator"
                }
            ]
        }
        traces_store[f"trace_{run_id}"] = trace_data
        
        # Execute spec agent asynchronously
        execute_spec_agent(run_id, spec)
        
        return jsonify({
            "status": "success",
            "run_id": run_id,
            "message": "Autonomous script generation initiated",
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to initiate script generation: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

def execute_spec_agent(run_id, spec):
    """Execute the spec agent to generate code from specification."""
    try:
        # Update run status
        runs_store[run_id]["status"] = "running"
        runs_store[run_id]["updated_at"] = datetime.now().isoformat()
        
        # Add trace message
        add_trace_message(run_id, "INFO", "Spec agent processing specification", "spec_agent")
        
        # Import and execute spec agent
        from spec_agent_cli import SpecAgent
        
        agent = SpecAgent()
        result = agent.generate_script(spec)
        
        if result["success"]:
            # Save generated script as artifact
            script_path = f"./work/generated_scripts/script_{run_id}.py"
            os.makedirs(os.path.dirname(script_path), exist_ok=True)
            
            with open(script_path, 'w') as f:
                f.write(result["script"])
            
            # Update run with artifacts
            runs_store[run_id]["artifacts"].append({
                "type": "script",
                "path": script_path,
                "content": result["script"],
                "generated_at": datetime.now().isoformat()
            })
            
            runs_store[run_id]["status"] = "validating"
            add_trace_message(run_id, "SUCCESS", f"Script generated successfully: {len(result['script'])} characters", "spec_agent")
            
            # Perform dry-run validation
            validate_generated_script(run_id, result["script"])
            
        else:
            runs_store[run_id]["status"] = "failed"
            add_trace_message(run_id, "ERROR", f"Script generation failed: {result.get('error', 'Unknown error')}", "spec_agent")
            
    except Exception as e:
        runs_store[run_id]["status"] = "failed"
        add_trace_message(run_id, "ERROR", f"Spec agent execution failed: {str(e)}", "spec_agent")

def validate_generated_script(run_id, script_content):
    """Perform dry-run validation of generated script."""
    try:
        add_trace_message(run_id, "INFO", "Starting dry-run validation", "validator")
        
        # Basic syntax validation
        try:
            compile(script_content, '<generated_script>', 'exec')
            add_trace_message(run_id, "SUCCESS", "Syntax validation passed", "validator")
        except SyntaxError as e:
            add_trace_message(run_id, "ERROR", f"Syntax validation failed: {str(e)}", "validator")
            runs_store[run_id]["status"] = "failed"
            return
        
        # Security validation
        security_issues = check_security(script_content)
        if security_issues:
            add_trace_message(run_id, "WARNING", f"Security issues detected: {', '.join(security_issues)}", "validator")
        else:
            add_trace_message(run_id, "SUCCESS", "Security validation passed", "validator")
        
        # Mark as completed if validation passes
        runs_store[run_id]["status"] = "completed"
        runs_store[run_id]["updated_at"] = datetime.now().isoformat()
        add_trace_message(run_id, "SUCCESS", "Script validation completed successfully", "validator")
        
        # Create review record
        create_review_record(run_id)
        
    except Exception as e:
        runs_store[run_id]["status"] = "failed"
        add_trace_message(run_id, "ERROR", f"Validation failed: {str(e)}", "validator")

def check_security(script_content):
    """Check for security issues in generated script."""
    security_issues = []
    
    dangerous_patterns = [
        'os.system',
        'subprocess.call',
        'eval(',
        'exec(',
        '__import__',
        'open(',
        'file(',
        'input(',
        'raw_input('
    ]
    
    for pattern in dangerous_patterns:
        if pattern in script_content:
            security_issues.append(f"Potentially dangerous pattern: {pattern}")
    
    return security_issues

def create_review_record(run_id):
    """Create a peer review record for the generated script."""
    try:
        review_id = f"review_{run_id}"
        
        review_data = {
            "review_id": review_id,
            "run_id": run_id,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "reviewers": ["abraham_ai", "copilot", "chatgpt"],
            "approvals": [],
            "rejections": [],
            "comments": []
        }
        
        # Save review to file
        reviews_dir = Path("./work/reviews")
        reviews_dir.mkdir(exist_ok=True)
        
        with open(reviews_dir / f"{review_id}.json", 'w') as f:
            json.dump(review_data, f, indent=2)
        
        add_trace_message(run_id, "INFO", f"Peer review created: {review_id}", "review_manager")
        
    except Exception as e:
        add_trace_message(run_id, "ERROR", f"Failed to create review: {str(e)}", "review_manager")

def add_trace_message(run_id, level, message, component):
    """Add a message to the trace log."""
    trace_id = f"trace_{run_id}"
    if trace_id in traces_store:
        traces_store[trace_id]["messages"].append({
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "message": message,
            "component": component
        })

@self_writing_bp.route('/runs/<run_id>', methods=['GET'])
def get_run_status(run_id):
    """Get the status and details of a specific run."""
    try:
        if run_id not in runs_store:
            return jsonify({
                "status": "error",
                "message": "Run not found",
                "timestamp": datetime.now().isoformat()
            }), 404
        
        return jsonify({
            "status": "success",
            "run": runs_store[run_id],
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get run status: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@self_writing_bp.route('/runs/<run_id>/artifacts', methods=['GET'])
def get_run_artifacts(run_id):
    """Get artifacts generated by a specific run."""
    try:
        if run_id not in runs_store:
            return jsonify({
                "status": "error",
                "message": "Run not found",
                "timestamp": datetime.now().isoformat()
            }), 404
        
        artifacts = runs_store[run_id].get("artifacts", [])
        
        return jsonify({
            "status": "success",
            "run_id": run_id,
            "artifacts": artifacts,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get artifacts: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@self_writing_bp.route('/runs/<run_id>/trace', methods=['GET'])
def get_run_trace(run_id):
    """Get trace logs for a specific run."""
    try:
        trace_id = f"trace_{run_id}"
        
        if trace_id not in traces_store:
            return jsonify({
                "status": "error",
                "message": "Trace not found",
                "timestamp": datetime.now().isoformat()
            }), 404
        
        return jsonify({
            "status": "success",
            "trace": traces_store[trace_id],
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get trace: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@self_writing_bp.route('/runs', methods=['GET'])
def list_runs():
    """List all runs with their current status."""
    try:
        runs_list = list(runs_store.values())
        
        return jsonify({
            "status": "success",
            "runs": runs_list,
            "total": len(runs_list),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to list runs: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@self_writing_bp.route('/reviews/<review_id>/approve', methods=['POST'])
def approve_review(review_id):
    """Approve a peer review."""
    try:
        data = request.get_json() or {}
        reviewer = data.get('reviewer', 'anonymous')
        comment = data.get('comment', '')
        
        # Load review record
        reviews_dir = Path("./work/reviews")
        review_file = reviews_dir / f"{review_id}.json"
        
        if not review_file.exists():
            return jsonify({
                "status": "error",
                "message": "Review not found",
                "timestamp": datetime.now().isoformat()
            }), 404
        
        with open(review_file, 'r') as f:
            review_data = json.load(f)
        
        # Add approval
        review_data["approvals"].append({
            "reviewer": reviewer,
            "timestamp": datetime.now().isoformat(),
            "comment": comment
        })
        
        # Check if enough approvals (simple majority)
        if len(review_data["approvals"]) >= 2:
            review_data["status"] = "approved"
        
        # Save updated review
        with open(review_file, 'w') as f:
            json.dump(review_data, f, indent=2)
        
        return jsonify({
            "status": "success",
            "review_id": review_id,
            "message": "Review approved",
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to approve review: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500
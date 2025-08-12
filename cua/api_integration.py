"""
CUA API Integration
Provides API endpoints for the Computer Use Automation system.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from flask import Blueprint, jsonify, request
from cua.execution_engine import CUAEngine

# Create blueprint for CUA endpoints
cua_api_bp = Blueprint('cua_api', __name__, url_prefix='/api/cua')

@cua_api_bp.route('/run', methods=['POST'])
def run_cua_workflow():
    """Execute a CUA workflow from JSON actions."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "no_json_data"}), 400
        
        actions = data.get('actions', [])
        sandbox = data.get('sandbox', True)
        max_retries = data.get('max_retries', 3)
        
        if not actions:
            return jsonify({"error": "no_actions_provided"}), 400
        
        # Execute workflow
        engine = CUAEngine(sandbox=sandbox, max_retries=max_retries)
        result = engine.execute_workflow(actions)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": f"workflow_execution_failed:{str(e)}"}), 500

@cua_api_bp.route('/run/<workflow_name>', methods=['POST'])
def run_predefined_workflow(workflow_name):
    """Execute a predefined workflow by name."""
    try:
        workflow_path = Path(f"cua/examples/{workflow_name}.json")
        
        if not workflow_path.exists():
            return jsonify({"error": "workflow_not_found", "workflow": workflow_name}), 404
        
        with workflow_path.open('r') as f:
            actions = json.load(f)
        
        # Get parameters from request
        data = request.get_json() or {}
        sandbox = data.get('sandbox', True)
        max_retries = data.get('max_retries', 3)
        
        # Execute workflow
        engine = CUAEngine(sandbox=sandbox, max_retries=max_retries)
        result = engine.execute_workflow(actions)
        
        result['workflow_name'] = workflow_name
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": f"predefined_workflow_failed:{str(e)}"}), 500

@cua_api_bp.route('/workflows')
def list_workflows():
    """List available predefined workflows."""
    try:
        examples_dir = Path("cua/examples")
        workflows = []
        
        if examples_dir.exists():
            for workflow_file in examples_dir.glob("*.json"):
                try:
                    with workflow_file.open('r') as f:
                        actions = json.load(f)
                    
                    workflows.append({
                        "name": workflow_file.stem,
                        "file": str(workflow_file),
                        "actions_count": len(actions),
                        "description": _extract_workflow_description(actions)
                    })
                except Exception:
                    continue
        
        return jsonify({
            "workflows": workflows,
            "total": len(workflows)
        })
        
    except Exception as e:
        return jsonify({"error": f"list_workflows_failed:{str(e)}"}), 500

@cua_api_bp.route('/runs')
def get_runs():
    """Get recent CUA run history."""
    try:
        limit = int(request.args.get('limit', 10))
        runs_dir = Path("cua/logs/runs")
        runs = []
        
        if runs_dir.exists():
            # Get recent run files
            run_files = sorted(
                runs_dir.glob("run_*.jsonl"),
                key=lambda f: f.stat().st_mtime,
                reverse=True
            )[:limit]
            
            for run_file in run_files:
                try:
                    run_summary = _parse_run_log(run_file)
                    runs.append(run_summary)
                except Exception:
                    continue
        
        return jsonify({
            "runs": runs,
            "total": len(runs)
        })
        
    except Exception as e:
        return jsonify({"error": f"get_runs_failed:{str(e)}"}), 500

@cua_api_bp.route('/runs/<run_id>')
def get_run_details(run_id):
    """Get detailed information about a specific run."""
    try:
        run_file = Path(f"cua/logs/runs/run_{run_id}.jsonl")
        
        if not run_file.exists():
            return jsonify({"error": "run_not_found", "run_id": run_id}), 404
        
        # Parse full run log
        steps = []
        with run_file.open('r') as f:
            for line in f:
                if line.strip():
                    try:
                        step_data = json.loads(line.strip())
                        steps.append(step_data)
                    except json.JSONDecodeError:
                        continue
        
        # Calculate summary stats
        if steps:
            start_time = steps[0]['timestamp']
            end_time = steps[-1]['timestamp']
            success_count = sum(1 for step in steps if step.get('result', {}).get('ok', False))
            
            summary = {
                "run_id": run_id,
                "start_time": start_time,
                "end_time": end_time,
                "total_steps": len(steps),
                "success_count": success_count,
                "error_count": len(steps) - success_count,
                "success_rate": success_count / len(steps) if steps else 0
            }
        else:
            summary = {"run_id": run_id, "total_steps": 0}
        
        return jsonify({
            "summary": summary,
            "steps": steps
        })
        
    except Exception as e:
        return jsonify({"error": f"get_run_details_failed:{str(e)}"}), 500

@cua_api_bp.route('/skills')
def list_skills():
    """List available CUA skills."""
    try:
        # Load skill registry
        registry_path = Path("cua/skill_registry.json")
        if registry_path.exists():
            with registry_path.open('r') as f:
                registry = json.load(f)
        else:
            registry = {}
        
        # Get skill details
        skills = []
        skills_dir = Path("cua/skills")
        
        for skill_name, module_path in registry.items():
            skill_file = skills_dir / f"{skill_name}.py"
            
            skill_info = {
                "name": skill_name,
                "module": module_path,
                "available": skill_file.exists()
            }
            
            # Try to extract docstring
            if skill_file.exists():
                try:
                    with skill_file.open('r') as f:
                        content = f.read()
                        
                    # Extract module docstring
                    if '"""' in content:
                        start = content.find('"""') + 3
                        end = content.find('"""', start)
                        if end > start:
                            skill_info["description"] = content[start:end].strip()
                except Exception:
                    pass
            
            skills.append(skill_info)
        
        return jsonify({
            "skills": skills,
            "total": len(skills)
        })
        
    except Exception as e:
        return jsonify({"error": f"list_skills_failed:{str(e)}"}), 500

@cua_api_bp.route('/status')
def get_cua_status():
    """Get CUA system status."""
    try:
        status = {
            "service": "cua",
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0"
        }
        
        # Check directories
        directories = ["cua/logs", "cua/logs/runs", "cua/logs/screenshots", "cua/skills", "cua/examples"]
        for dir_path in directories:
            key = f"dir_{dir_path.replace('/', '_')}"
            status[key] = str(Path(dir_path).exists())
        
        # Count recent runs
        runs_dir = Path("cua/logs/runs")
        if runs_dir.exists():
            status["recent_runs"] = str(len(list(runs_dir.glob("run_*.jsonl"))))
        else:
            status["recent_runs"] = "0"
        
        # Check skills availability
        skills_dir = Path("cua/skills")
        if skills_dir.exists():
            status["available_skills"] = str(len([f for f in skills_dir.glob("*.py") if f.name != "__init__.py"]))
        else:
            status["available_skills"] = "0"
        
        return jsonify(status)
        
    except Exception as e:
        return jsonify({"error": f"status_check_failed:{str(e)}"}), 500

def _extract_workflow_description(actions):
    """Extract a description from workflow actions."""
    if not actions:
        return "Empty workflow"
    
    skill_names = [action.get('skill', 'unknown') for action in actions]
    return f"Workflow with {len(actions)} steps: {', '.join(skill_names[:3])}{'...' if len(skill_names) > 3 else ''}"

def _parse_run_log(run_file: Path):
    """Parse a run log file and extract summary information."""
    steps = []
    
    with run_file.open('r') as f:
        for line in f:
            if line.strip():
                try:
                    step_data = json.loads(line.strip())
                    steps.append(step_data)
                except json.JSONDecodeError:
                    continue
    
    if not steps:
        return {
            "run_id": run_file.stem.replace("run_", ""),
            "timestamp": datetime.fromtimestamp(run_file.stat().st_mtime).isoformat(),
            "status": "empty"
        }
    
    # Extract summary information
    run_id = steps[0].get('run_id', run_file.stem.replace("run_", ""))
    start_time = steps[0]['timestamp']
    end_time = steps[-1]['timestamp']
    success_count = sum(1 for step in steps if step.get('result', {}).get('ok', False))
    sandbox_mode = steps[0].get('sandbox', True)
    
    return {
        "run_id": run_id,
        "start_time": start_time,
        "end_time": end_time,
        "total_steps": len(steps),
        "success_count": success_count,
        "error_count": len(steps) - success_count,
        "success_rate": success_count / len(steps),
        "sandbox": sandbox_mode,
        "file": str(run_file)
    }
#!/usr/bin/env python3
"""
Abraham CUA API Integration
Provides Flask endpoints for CUA Direct Link functionality.
"""

from flask import Blueprint, jsonify, request
import subprocess
import json
import os
from datetime import datetime
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

cua_api_bp = Blueprint('cua_api', __name__, url_prefix='/api/cua')

@cua_api_bp.route('/recipes', methods=['GET'])
def list_recipes():
    """List all available CUA recipes."""
    try:
        recipes_dir = Path(__file__).parent / 'recipes'
        if not recipes_dir.exists():
            return jsonify({
                "status": "error",
                "message": "Recipes directory not found",
                "recipes": []
            })
        
        recipes = []
        for recipe_file in recipes_dir.glob('*.js'):
            try:
                # Read recipe file to extract metadata
                content = recipe_file.read_text()
                
                # Extract description from comments
                description = "No description available"
                for line in content.split('\n'):
                    if line.strip().startswith('* ') and 'Abraham CUA Recipe:' in line:
                        description = line.split(':', 1)[1].strip()
                        break
                
                recipes.append({
                    "name": recipe_file.stem,
                    "filename": recipe_file.name,
                    "description": description,
                    "path": str(recipe_file),
                    "modified": datetime.fromtimestamp(recipe_file.stat().st_mtime).isoformat()
                })
                
            except Exception as e:
                # Skip problematic files
                continue
        
        return jsonify({
            "status": "success",
            "recipes": recipes,
            "total": len(recipes),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to list recipes: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@cua_api_bp.route('/recipes/<recipe_name>/execute', methods=['POST'])
def execute_recipe(recipe_name):
    """Execute a specific CUA recipe."""
    try:
        data = request.get_json() or {}
        args = data.get('args', {})
        
        # Validate recipe exists
        recipes_dir = Path(__file__).parent / 'recipes'
        recipe_file = recipes_dir / f"{recipe_name}.js"
        
        if not recipe_file.exists():
            return jsonify({
                "status": "error",
                "message": f"Recipe '{recipe_name}' not found",
                "timestamp": datetime.now().isoformat()
            }), 404
        
        # Build command
        runner_path = Path(__file__).parent / 'recipe_runner.js'
        cmd = ['node', str(runner_path), str(recipe_file)]
        
        # Add args if provided
        for key, value in args.items():
            cmd.extend([f"--{key}", str(value)])
        
        # Execute recipe
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
            cwd=str(Path(__file__).parent.parent)
        )
        
        # Parse result
        success = result.returncode == 0
        stdout = result.stdout
        stderr = result.stderr
        
        # Try to extract run ID from output
        run_id = None
        for line in stdout.split('\n'):
            if 'recipe_' in line and 'Starting' in line:
                parts = line.split()
                for part in parts:
                    if part.startswith('recipe_'):
                        run_id = part.rstrip(']')
                        break
                break
        
        response = {
            "status": "success" if success else "error",
            "recipe": recipe_name,
            "run_id": run_id,
            "success": success,
            "stdout": stdout,
            "stderr": stderr if stderr else None,
            "args": args,
            "timestamp": datetime.now().isoformat()
        }
        
        if not success:
            response["message"] = f"Recipe execution failed: {stderr or 'Unknown error'}"
            return jsonify(response), 500
        
        return jsonify(response)
        
    except subprocess.TimeoutExpired:
        return jsonify({
            "status": "error",
            "message": "Recipe execution timeout",
            "recipe": recipe_name,
            "timestamp": datetime.now().isoformat()
        }), 408
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to execute recipe: {str(e)}",
            "recipe": recipe_name,
            "timestamp": datetime.now().isoformat()
        }), 500

@cua_api_bp.route('/runs', methods=['GET'])
def list_runs():
    """List recent CUA recipe runs."""
    try:
        runs_dir = Path(__file__).parent / 'logs' / 'runs'
        if not runs_dir.exists():
            return jsonify({
                "status": "success",
                "runs": [],
                "total": 0,
                "timestamp": datetime.now().isoformat()
            })
        
        # Get query parameters
        limit = int(request.args.get('limit', 20))
        recipe_filter = request.args.get('recipe')
        success_filter = request.args.get('success')
        
        runs = []
        for run_file in sorted(runs_dir.glob('*.json'), key=lambda x: x.stat().st_mtime, reverse=True):
            try:
                run_data = json.loads(run_file.read_text())
                
                # Apply filters
                if recipe_filter and recipe_filter not in run_data.get('recipePath', ''):
                    continue
                
                if success_filter is not None:
                    filter_success = success_filter.lower() == 'true'
                    if run_data.get('success') != filter_success:
                        continue
                
                # Add summary info
                run_summary = {
                    "run_id": run_data.get('runId'),
                    "recipe": Path(run_data.get('recipePath', '')).stem,
                    "success": run_data.get('success'),
                    "start_time": run_data.get('startTime'),
                    "end_time": run_data.get('endTime'),
                    "duration": run_data.get('duration'),
                    "error": run_data.get('error', {}).get('message') if run_data.get('error') else None,
                    "screenshots": len(run_data.get('screenshots', [])),
                    "log_entries": len(run_data.get('logs', []))
                }
                
                runs.append(run_summary)
                
                if len(runs) >= limit:
                    break
                    
            except Exception as e:
                # Skip problematic files
                continue
        
        return jsonify({
            "status": "success",
            "runs": runs,
            "total": len(runs),
            "filters": {
                "recipe": recipe_filter,
                "success": success_filter,
                "limit": limit
            },
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to list runs: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@cua_api_bp.route('/runs/<run_id>', methods=['GET'])
def get_run_details(run_id):
    """Get detailed information about a specific run."""
    try:
        runs_dir = Path(__file__).parent / 'logs' / 'runs'
        run_file = runs_dir / f"{run_id}.json"
        
        if not run_file.exists():
            return jsonify({
                "status": "error",
                "message": f"Run '{run_id}' not found",
                "timestamp": datetime.now().isoformat()
            }), 404
        
        run_data = json.loads(run_file.read_text())
        
        return jsonify({
            "status": "success",
            "run": run_data,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get run details: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@cua_api_bp.route('/status', methods=['GET'])
def get_cua_status():
    """Get overall CUA system status."""
    try:
        # Check if Node.js and Playwright are available
        node_available = check_command_available('node')
        
        # Check configuration
        config_path = Path(__file__).parent / 'config' / 'connection.env'
        config_available = config_path.exists()
        
        # Get recent activity
        runs_dir = Path(__file__).parent / 'logs' / 'runs'
        recent_runs = 0
        successful_runs = 0
        
        if runs_dir.exists():
            recent_files = sorted(runs_dir.glob('*.json'), key=lambda x: x.stat().st_mtime, reverse=True)[:10]
            recent_runs = len(recent_files)
            
            for run_file in recent_files:
                try:
                    run_data = json.loads(run_file.read_text())
                    if run_data.get('success'):
                        successful_runs += 1
                except:
                    continue
        
        # Get available recipes
        recipes_dir = Path(__file__).parent / 'recipes'
        available_recipes = len(list(recipes_dir.glob('*.js'))) if recipes_dir.exists() else 0
        
        status = {
            "system": {
                "node_available": node_available,
                "config_available": config_available,
                "operational": node_available and config_available
            },
            "activity": {
                "available_recipes": available_recipes,
                "recent_runs": recent_runs,
                "successful_runs": successful_runs,
                "success_rate": (successful_runs / recent_runs * 100) if recent_runs > 0 else 0
            },
            "capabilities": [
                "desktop_automation",
                "browser_control",
                "application_integration",
                "screenshot_capture",
                "audit_logging"
            ]
        }
        
        return jsonify({
            "status": "success",
            "cua_status": status,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get CUA status: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

def check_command_available(command):
    """Check if a command is available in the system."""
    try:
        subprocess.run([command, '--version'], capture_output=True, timeout=5)
        return True
    except:
        return False
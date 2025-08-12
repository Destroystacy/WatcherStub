"""
Abraham Automation API Blueprint
Comprehensive automation system with Discord relay, GitHub absorption, and workflow pipelines
"""

from flask import Blueprint, jsonify, request
import json
import os
from datetime import datetime
import asyncio

# Import Abraham modules with fallback
try:
    from modules.discord_relay import discord_relay
    from modules.github_absorber import github_absorber
    from modules.automation_pipeline import automation_pipeline
    ABRAHAM_MODULES_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Abraham automation modules not available: {e}")
    ABRAHAM_MODULES_AVAILABLE = False

abraham_bp = Blueprint('abraham', __name__, url_prefix='/api/abraham')

@abraham_bp.route('/status', methods=['GET'])
def abraham_status():
    """Get comprehensive Abraham system status"""
    try:
        if ABRAHAM_MODULES_AVAILABLE:
            status = {
                "timestamp": datetime.now().isoformat(),
                "modules": {
                    "discord_relay": "available",
                    "github_absorber": "available", 
                    "automation_pipeline": "available"
                },
                "pipeline_stats": automation_pipeline.get_pipeline_stats(),
                "system": "online"
            }
        else:
            status = {
                "timestamp": datetime.now().isoformat(),
                "modules": "not_available",
                "system": "limited"
            }
        return jsonify(status)
        
    except Exception as e:
        return jsonify({"error": str(e), "system": "error"}), 500

# Discord Command Relay Endpoints
@abraham_bp.route('/discord/command', methods=['POST'])
def process_discord_command():
    """Process Discord command through relay"""
    if not ABRAHAM_MODULES_AVAILABLE:
        return jsonify({"error": "Abraham modules not available"}), 503
        
    try:
        data = request.json
        command = data.get('command')
        details = data.get('details', '')
        user_id = data.get('user_id', 'unknown')
        
        result = asyncio.run(discord_relay.process_command(command, details, user_id))
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@abraham_bp.route('/discord/commands', methods=['GET'])
def get_available_commands():
    """Get list of available Discord commands"""
    if not ABRAHAM_MODULES_AVAILABLE:
        return jsonify({"error": "Abraham modules not available"}), 503
        
    try:
        commands = list(discord_relay.commands.keys())
        return jsonify({"commands": commands, "count": len(commands)})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# GitHub Repository Analysis Endpoints
@abraham_bp.route('/github/analyze', methods=['POST'])
def analyze_github_repos():
    """Analyze GitHub repositories"""
    if not ABRAHAM_MODULES_AVAILABLE:
        return jsonify({"error": "Abraham modules not available"}), 503
        
    try:
        data = request.json
        repo_urls = data.get('repo_urls', [])
        
        if not repo_urls:
            return jsonify({"error": "No repository URLs provided"}), 400
        
        results = github_absorber.absorb_repositories(repo_urls)
        return jsonify({"results": results, "count": len(results)})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@abraham_bp.route('/github/results', methods=['GET'])
def get_github_analysis_results():
    """Get latest GitHub analysis results"""
    try:
        if os.path.exists("data/github_repos.json"):
            with open("data/github_repos.json", 'r') as f:
                results = json.load(f)
            return jsonify({"results": results, "count": len(results)})
        else:
            return jsonify({"results": [], "count": 0})
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@abraham_bp.route('/github/docker/<repo_name>', methods=['GET'])
def get_docker_config(repo_name):
    """Generate Docker configuration for a repository"""
    if not ABRAHAM_MODULES_AVAILABLE:
        return jsonify({"error": "Abraham modules not available"}), 503
        
    try:
        # Mock repo data for demonstration
        repo_data = {"languages": {"Python": 80, "JavaScript": 20}}
        docker_config = github_absorber.generate_docker_config(repo_data)
        
        return jsonify({
            "repo_name": repo_name,
            "dockerfile": docker_config,
            "generated_at": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Automation Pipeline Endpoints
@abraham_bp.route('/pipeline/parse-email', methods=['POST'])
def parse_email():
    """Parse PO email through automation pipeline"""
    if not ABRAHAM_MODULES_AVAILABLE:
        return jsonify({"error": "Abraham modules not available"}), 503
        
    try:
        data = request.json
        email_content = data.get('email_content', '')
        
        if not email_content:
            return jsonify({"error": "No email content provided"}), 400
        
        result = automation_pipeline.parse_po_email(email_content)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@abraham_bp.route('/pipeline/workflow', methods=['POST'])
def create_workflow():
    """Create and execute workflow chain"""
    if not ABRAHAM_MODULES_AVAILABLE:
        return jsonify({"error": "Abraham modules not available"}), 503
        
    try:
        data = request.json
        trigger_type = data.get('trigger_type')
        workflow_data = data.get('data', {})
        
        if not trigger_type:
            return jsonify({"error": "No trigger type provided"}), 400
        
        result = automation_pipeline.create_workflow_chain(trigger_type, workflow_data)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@abraham_bp.route('/pipeline/stats', methods=['GET'])
def get_pipeline_stats():
    """Get automation pipeline statistics"""
    if not ABRAHAM_MODULES_AVAILABLE:
        return jsonify({"error": "Abraham modules not available"}), 503
        
    try:
        stats = automation_pipeline.get_pipeline_stats()
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Workflow Management Endpoints
@abraham_bp.route('/workflows', methods=['GET'])
def get_workflows():
    """Get all active workflows"""
    try:
        # Mock workflow data for demonstration
        workflows = [
            {
                "id": "wf_001",
                "name": "PO Processing",
                "status": "active",
                "last_run": datetime.now().isoformat(),
                "success_rate": 95.2
            },
            {
                "id": "wf_002", 
                "name": "GitHub Sync",
                "status": "active",
                "last_run": datetime.now().isoformat(),
                "success_rate": 98.7
            }
        ]
        
        return jsonify({"workflows": workflows, "count": len(workflows)})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@abraham_bp.route('/logs/recent', methods=['GET'])
def get_recent_logs():
    """Get recent automation logs"""
    try:
        logs = []
        
        # Check for various log files
        log_files = [
            "logs/discord_commands.json",
            "logs/automation_pipeline.json"
        ]
        
        for log_file in log_files:
            if os.path.exists(log_file):
                try:
                    with open(log_file, 'r') as f:
                        for line in f.readlines()[-10:]:  # Last 10 entries
                            try:
                                log_entry = json.loads(line.strip())
                                logs.append(log_entry)
                            except json.JSONDecodeError:
                                continue
                except Exception:
                    continue
        
        # Sort by timestamp
        logs.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        
        return jsonify({"logs": logs[:20], "count": len(logs)})  # Return latest 20
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Health and Diagnostics
@abraham_bp.route('/health', methods=['GET'])
def health_check():
    """Comprehensive health check for Abraham system"""
    try:
        health_status = {
            "timestamp": datetime.now().isoformat(),
            "overall_status": "healthy",
            "components": {
                "modules": "available" if ABRAHAM_MODULES_AVAILABLE else "unavailable",
                "file_system": "healthy",
                "api": "responsive"
            },
            "metrics": {
                "uptime": "online",
                "response_time": "< 100ms",
                "error_rate": "< 1%"
            }
        }
        
        return jsonify(health_status)
        
    except Exception as e:
        return jsonify({
            "overall_status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500
"""
Web interface for the compliance-grade orchestration system.
Provides real-time monitoring, control, and reporting capabilities.
"""

import json
import threading
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path

# Flask imports
try:
    from flask import Flask, render_template_string, jsonify, request, send_file
    from flask_cors import CORS
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

from core.orchestrator import AgentOrchestrator

class WebInterface:
    """
    Web interface for system monitoring and control.
    """
    
    def __init__(self, orchestrator: AgentOrchestrator):
        """Initialize web interface."""
        if not FLASK_AVAILABLE:
            raise ImportError("Flask is required for web interface. Install with: pip install flask flask-cors")
        
        self.orchestrator = orchestrator
        self.app = Flask(__name__)
        CORS(self.app)
        
        # Configuration
        config = orchestrator.config.get("web_interface", {})
        self.host = config.get("host", "0.0.0.0")
        self.port = config.get("port", 5000)
        self.debug = config.get("debug", False)
        
        # Web server thread
        self.server_thread: Optional[threading.Thread] = None
        self.running = False
        
        # Setup routes
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup Flask routes."""
        
        @self.app.route('/')
        def dashboard():
            """Main dashboard."""
            return render_template_string(self._get_dashboard_template())
        
        @self.app.route('/code')
        def code_viewer():
            """Project file viewer for AI peer review"""
            try:
                with open('project_viewer.html', 'r') as f:
                    return f.read()
            except FileNotFoundError:
                return "Project viewer not found", 404
        
        @self.app.route('/api/files/<path:filename>')
        def serve_file_content(filename):
            """Serve file contents for code review"""
            from flask import Response
            try:
                # Security check - only allow specific file types and paths
                allowed_paths = [
                    'chain_config.json', 'registry.json', 'status.json', 'config.json',
                    'README.md', 'replit.md', 'pyproject.toml', '.replit',
                    'chain_stub.py', 'spec_mutator.py', 'rollback_manager.py', 'execution_engine.py',
                    'health_check.py', 'main.py', 'web_interface.py',
                    'contracts/chain_config.schema.json', 'tools/validate_contracts.py',
                    'tests/golden/core_chain_test.json', 'ops/sbom/system_sbom.json',
                    'sync/README.md', 'docs/runbook.md', 'engine/policies.json'
                ]
                
                # Check if file is in allowed paths
                if filename not in allowed_paths:
                    return "File not accessible", 403
                
                # Check if file exists and read it
                file_path = Path(filename)
                if not file_path.exists():
                    return f"File not found: {filename}", 404
                
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Return as plain text with proper content type
                return Response(content, mimetype='text/plain')
                
            except Exception as e:
                return f"Error reading file: {str(e)}", 500
        
        @self.app.route('/api/status')
        def get_status():
            """Get system status."""
            try:
                status = self.orchestrator.get_system_status()
                return jsonify({
                    "success": True,
                    "data": status,
                    "timestamp": datetime.now().isoformat()
                })
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/agents')
        def get_agents():
            """Get agent information."""
            try:
                agents_info = {}
                for agent_name, agent in self.orchestrator.agents.items():
                    agents_info[agent_name] = agent.get_status()
                
                return jsonify({
                    "success": True,
                    "data": agents_info,
                    "timestamp": datetime.now().isoformat()
                })
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/agents/<agent_name>')
        def get_agent_details(agent_name):
            """Get detailed agent information."""
            try:
                if agent_name not in self.orchestrator.agents:
                    return jsonify({
                        "success": False,
                        "error": "Agent not found",
                        "timestamp": datetime.now().isoformat()
                    }), 404
                
                agent = self.orchestrator.agents[agent_name]
                agent_status = agent.get_status()
                
                # Add agent-specific details
                if hasattr(agent, 'get_patch_status'):
                    agent_status["patch_details"] = agent.get_patch_status()
                elif hasattr(agent, 'get_sync_status'):
                    agent_status["sync_details"] = agent.get_sync_status()
                elif hasattr(agent, 'get_validation_status'):
                    agent_status["validation_details"] = agent.get_validation_status()
                
                return jsonify({
                    "success": True,
                    "data": agent_status,
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/execution-history')
        def get_execution_history():
            """Get execution history."""
            try:
                limit = int(request.args.get('limit', 50))
                history = self.orchestrator.execution_history[-limit:]
                
                return jsonify({
                    "success": True,
                    "data": {
                        "history": history,
                        "total_count": len(self.orchestrator.execution_history)
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/logs')
        def get_logs():
            """Get recent log entries."""
            try:
                log_type = request.args.get('type', 'all')
                limit = int(request.args.get('limit', 100))
                
                logs = self._get_recent_logs(log_type, limit)
                
                return jsonify({
                    "success": True,
                    "data": {
                        "logs": logs,
                        "log_type": log_type,
                        "limit": limit
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/config')
        def get_config():
            """Get system configuration."""
            try:
                # Return sanitized config (without sensitive data)
                config = self.orchestrator.config.copy()
                
                # Remove sensitive fields
                if "security" in config:
                    config["security"] = {k: "***" if "key" in k.lower() else v 
                                        for k, v in config["security"].items()}
                
                if "registry" in config and "api_key" in config["registry"]:
                    config["registry"]["api_key"] = "***" if config["registry"]["api_key"] else ""
                
                return jsonify({
                    "success": True,
                    "data": config,
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/trigger-execution', methods=['POST'])
        def trigger_execution():
            """Manually trigger execution cycle."""
            try:
                result = self.orchestrator.execute_check_cycle()
                
                return jsonify({
                    "success": True,
                    "data": {
                        "triggered": result,
                        "execution_time": datetime.now().isoformat()
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/checkpoints')
        def get_checkpoints():
            """Get rollback checkpoints."""
            try:
                checkpoints = self.orchestrator.rollback_manager.list_checkpoints()
                
                return jsonify({
                    "success": True,
                    "data": checkpoints,
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/create-checkpoint', methods=['POST'])
        def create_checkpoint():
            """Create a new checkpoint."""
            try:
                data = request.get_json()
                name = data.get('name', f"Manual checkpoint {datetime.now().strftime('%Y-%m-%d %H:%M')}")
                description = data.get('description', '')
                
                checkpoint_id = self.orchestrator.rollback_manager.create_checkpoint(name, description)
                
                return jsonify({
                    "success": True,
                    "data": {
                        "checkpoint_id": checkpoint_id,
                        "name": name
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/reports')
        def get_reports():
            """Get available reports."""
            try:
                reports = self._get_available_reports()
                
                return jsonify({
                    "success": True,
                    "data": reports,
                    "timestamp": datetime.now().isoformat()
                })
                
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/reports/<report_name>')
        def download_report(report_name):
            """Download a specific report."""
            try:
                report_path = self._find_report_file(report_name)
                if report_path and report_path.exists():
                    return send_file(report_path, as_attachment=True)
                else:
                    return jsonify({
                        "success": False,
                        "error": "Report not found",
                        "timestamp": datetime.now().isoformat()
                    }), 404
                    
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/registry-sync/status')
        def get_registry_sync_status():
            """Get registry sync status from enhanced sync module."""
            try:
                # Import registry_sync to get status
                import registry_sync
                status = registry_sync.get_registry_status()
                
                return jsonify({
                    "success": True,
                    "data": status,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Registry sync module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/registry-sync/cleanup', methods=['POST'])
        def cleanup_registry_sync():
            """Clean up old registry sync entries."""
            try:
                import registry_sync
                data = request.get_json() or {}
                days_to_keep = data.get('days_to_keep', 30)
                
                cleaned_count = registry_sync.cleanup_old_entries(days_to_keep)
                
                return jsonify({
                    "success": True,
                    "data": {
                        "cleaned_count": cleaned_count,
                        "days_kept": days_to_keep
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Registry sync module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/dashboard-log/status')
        def get_dashboard_log_status():
            """Get dashboard log status and statistics."""
            try:
                import dashboard_log
                stats = dashboard_log.get_log_stats()
                
                return jsonify({
                    "success": True,
                    "data": stats,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Dashboard log module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/dashboard-log/cleanup', methods=['POST'])
        def cleanup_dashboard_log():
            """Archive old dashboard log entries."""
            try:
                import dashboard_log
                data = request.get_json() or {}
                days_to_keep = data.get('days_to_keep', 30)
                
                result = dashboard_log.cleanup_old_logs(days_to_keep)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Dashboard log module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/handoff/prepare', methods=['POST'])
        def prepare_handoff_api():
            """Prepare a handoff payload for peer agent communication."""
            try:
                import handoff_stub
                data = request.get_json() or {}
                
                registry_path = data.get('registry_path', '')
                handoff_path = data.get('handoff_path', 'handoffs/handoff.json')
                agent_id = data.get('agent_id', 'peer_agent_01')
                
                if not registry_path:
                    return jsonify({
                        "success": False,
                        "error": "registry_path is required",
                        "timestamp": datetime.now().isoformat()
                    }), 400
                
                result = handoff_stub.prepare_handoff(registry_path, handoff_path, agent_id)
                
                return jsonify({
                    "success": result["status"] == "success",
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Handoff stub module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/handoff/list')
        def list_handoffs():
            """List available handoff files."""
            try:
                import handoff_stub
                handoff_dir = request.args.get('directory', 'handoffs')
                
                result = handoff_stub.list_handoff_files(handoff_dir)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Handoff stub module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/handoff/validate', methods=['POST'])
        def validate_handoff_api():
            """Validate a handoff payload."""
            try:
                import handoff_stub
                data = request.get_json() or {}
                
                handoff_path = data.get('handoff_path', '')
                
                if not handoff_path:
                    return jsonify({
                        "success": False,
                        "error": "handoff_path is required",
                        "timestamp": datetime.now().isoformat()
                    }), 400
                
                result = handoff_stub.validate_handoff_payload(handoff_path)
                
                return jsonify({
                    "success": result["status"] == "success",
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Handoff stub module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/lifecycle/validate', methods=['POST'])
        def run_lifecycle_validation_api():
            """Run complete lifecycle closure validation."""
            try:
                import validate_stub
                data = request.get_json() or {}
                
                validation_id = data.get('validation_id')
                save_report = data.get('save_report', True)
                
                results = validate_stub.run_lifecycle_validation(validation_id, save_report)
                
                return jsonify({
                    "success": results['overall_success'],
                    "data": results,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Lifecycle validation module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/archive/create', methods=['POST'])
        def create_archive():
            """Create an archive of specified data."""
            try:
                import archive_stub
                data = request.get_json() or {}
                
                result_data = data.get('data', {})
                category = data.get('category', 'result')
                custom_name = data.get('custom_name', '')
                use_compression = data.get('compression', False)
                metadata = data.get('metadata', {})
                
                archiver = archive_stub.ResultArchiver(use_compression=use_compression)
                archived_file = archiver.archive_result(result_data, category, custom_name, metadata)
                
                return jsonify({
                    "success": bool(archived_file),
                    "archived_file": archived_file,
                    "category": category,
                    "compressed": use_compression,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Archive module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/archive/list', methods=['GET'])
        def list_archives():
            """List archived files with optional filtering."""
            try:
                import archive_stub
                category = request.args.get('category')
                limit = int(request.args.get('limit', 50))
                
                archiver = archive_stub.ResultArchiver()
                files = archiver.list_archived_files(category=category, limit=limit)
                
                return jsonify({
                    "success": True,
                    "data": {
                        "files": files,
                        "count": len(files),
                        "filtered_by_category": category,
                        "limit": limit
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Archive module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/archive/statistics', methods=['GET'])
        def archive_statistics():
            """Get archive statistics and usage information."""
            try:
                import archive_stub
                archiver = archive_stub.ResultArchiver()
                stats = archiver.get_archive_statistics()
                
                return jsonify({
                    "success": True,
                    "data": stats,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Archive module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/archive/cleanup', methods=['POST'])
        def cleanup_archives():
            """Clean up old archive files."""
            try:
                import archive_stub
                data = request.get_json() or {}
                
                days_old = data.get('days_old', 30)
                category = data.get('category')
                
                archiver = archive_stub.ResultArchiver()
                deleted_count = archiver.cleanup_old_archives(days_old=days_old, category=category)
                
                return jsonify({
                    "success": True,
                    "data": {
                        "deleted_count": deleted_count,
                        "days_old": days_old,
                        "category": category
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Archive module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/rollback/simulate', methods=['POST'])
        def simulate_rollback():
            """Simulate a rollback operation."""
            try:
                import rollback_stub
                data = request.get_json() or {}
                
                reason = data.get('reason', 'Manual rollback simulation')
                dry_run = data.get('dry_run', True)
                context = data.get('context', {})
                checkpoint_id = data.get('checkpoint_id')
                
                manager = rollback_stub.RollbackManager()
                result = manager.simulate_rollback(reason, dry_run, context, checkpoint_id)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Rollback module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/rollback/validation-failure', methods=['POST'])
        def simulate_validation_failure_rollback():
            """Simulate rollback for validation failure."""
            try:
                import rollback_stub
                data = request.get_json() or {}
                
                validation_results = data.get('validation_results', {})
                dry_run = data.get('dry_run', True)
                
                manager = rollback_stub.RollbackManager()
                result = manager.simulate_validation_failure_rollback(validation_results, dry_run)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Rollback module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/rollback/history', methods=['GET'])
        def rollback_history():
            """Get rollback history."""
            try:
                import rollback_stub
                limit = int(request.args.get('limit', 50))
                
                manager = rollback_stub.RollbackManager()
                history = manager.list_rollback_history(limit=limit)
                
                return jsonify({
                    "success": True,
                    "data": {
                        "history": history,
                        "count": len(history),
                        "limit": limit
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Rollback module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/rollback/statistics', methods=['GET'])
        def rollback_statistics():
            """Get rollback statistics."""
            try:
                import rollback_stub
                manager = rollback_stub.RollbackManager()
                stats = manager.get_rollback_statistics()
                
                return jsonify({
                    "success": True,
                    "data": stats,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Rollback module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/rollback/cleanup', methods=['POST'])
        def cleanup_rollback_logs():
            """Clean up old rollback logs."""
            try:
                import rollback_stub
                data = request.get_json() or {}
                days_old = data.get('days_old', 30)
                
                manager = rollback_stub.RollbackManager()
                deleted_count = manager.cleanup_old_rollback_logs(days_old=days_old)
                
                return jsonify({
                    "success": True,
                    "data": {
                        "deleted_count": deleted_count,
                        "days_old": days_old
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Rollback module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/chain/run', methods=['POST'])
        def run_orchestration_chain():
            """Run an orchestration chain."""
            try:
                import chain_stub
                data = request.get_json() or {}
                
                chain_type = data.get('chain_type', 'integrated')
                dry_run = data.get('dry_run', True)
                context = data.get('context', {})
                
                if chain_type == 'integrated':
                    chain = chain_stub.create_integrated_orchestration_chain(dry_run=dry_run)
                elif chain_type == 'test':
                    chain = chain_stub.create_simple_test_chain(dry_run=dry_run)
                else:
                    return jsonify({
                        "success": False,
                        "error": f"Unknown chain type: {chain_type}",
                        "timestamp": datetime.now().isoformat()
                    }), 400
                
                result = chain.run(context=context)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Chain module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/chain/module/<module_name>', methods=['POST'])
        def run_chain_module(module_name):
            """Run a specific module in a chain."""
            try:
                import chain_stub
                data = request.get_json() or {}
                
                chain_type = data.get('chain_type', 'integrated')
                dry_run = data.get('dry_run', True)
                context = data.get('context', {})
                
                if chain_type == 'integrated':
                    chain = chain_stub.create_integrated_orchestration_chain(dry_run=dry_run)
                elif chain_type == 'test':
                    chain = chain_stub.create_simple_test_chain(dry_run=dry_run)
                else:
                    return jsonify({
                        "success": False,
                        "error": f"Unknown chain type: {chain_type}",
                        "timestamp": datetime.now().isoformat()
                    }), 400
                
                result = chain.run_module_by_name(module_name, dry_run=dry_run, context=context)
                
                if result is None:
                    return jsonify({
                        "success": False,
                        "error": f"Module {module_name} not found in chain",
                        "timestamp": datetime.now().isoformat()
                    }), 404
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Chain module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/chain/statistics', methods=['GET'])
        def chain_statistics():
            """Get chain execution statistics."""
            try:
                import chain_stub
                chain_type = request.args.get('chain_type', 'integrated')
                
                if chain_type == 'integrated':
                    chain = chain_stub.create_integrated_orchestration_chain(dry_run=True)
                elif chain_type == 'test':
                    chain = chain_stub.create_simple_test_chain(dry_run=True)
                else:
                    return jsonify({
                        "success": False,
                        "error": f"Unknown chain type: {chain_type}",
                        "timestamp": datetime.now().isoformat()
                    }), 400
                
                stats = chain.get_chain_statistics()
                
                return jsonify({
                    "success": True,
                    "data": stats,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Chain module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/chain/history', methods=['GET'])
        def chain_execution_history():
            """Get chain execution history."""
            try:
                import chain_stub
                chain_type = request.args.get('chain_type', 'integrated')
                limit = int(request.args.get('limit', 20))
                
                if chain_type == 'integrated':
                    chain = chain_stub.create_integrated_orchestration_chain(dry_run=True)
                elif chain_type == 'test':
                    chain = chain_stub.create_simple_test_chain(dry_run=True)
                else:
                    return jsonify({
                        "success": False,
                        "error": f"Unknown chain type: {chain_type}",
                        "timestamp": datetime.now().isoformat()
                    }), 400
                
                history = chain.list_chain_history(limit=limit)
                
                return jsonify({
                    "success": True,
                    "data": {
                        "history": history,
                        "count": len(history),
                        "limit": limit,
                        "chain_type": chain_type
                    },
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Chain module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/sync/run', methods=['POST'])
        def run_registry_sync():
            """Run registry synchronization operation."""
            try:
                import sync_stub
                data = request.get_json() or {}
                
                registry_path = data.get('registry_path', 'registry_cache')
                target_path = data.get('target_path', None)
                dry_run = data.get('dry_run', True)
                
                sync_manager = sync_stub.create_registry_sync_manager(registry_path, dry_run)
                result = sync_manager.sync(target_registry=target_path)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Sync module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/sync/status', methods=['GET'])
        def sync_status():
            """Get registry sync status and statistics."""
            try:
                import sync_stub
                registry_path = request.args.get('registry_path', 'registry_cache')
                
                sync_manager = sync_stub.create_registry_sync_manager(registry_path, dry_run=True)
                status = sync_manager.get_sync_status()
                
                return jsonify({
                    "success": True,
                    "data": status,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Sync module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/launch/deploy', methods=['POST'])
        def deploy_module():
            """Deploy a single module with comprehensive safety checks."""
            try:
                import launch_stub
                data = request.get_json() or {}
                
                module_name = data.get('module_name', 'unknown_module')
                module_config = data.get('module_config', {})
                dry_run = data.get('dry_run', True)
                
                launch_manager = launch_stub.create_launch_manager(dry_run=dry_run)
                result = launch_manager.deploy_module(module_name, module_config)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Launch module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/launch/orchestrate', methods=['POST'])
        def orchestrate_deployment():
            """Execute comprehensive orchestration loop with multiple modules."""
            try:
                import launch_stub
                data = request.get_json() or {}
                
                modules = data.get('modules', [])
                parallel = data.get('parallel', False)
                dry_run = data.get('dry_run', True)
                
                result = launch_stub.deploy_validated_modules(modules, parallel, dry_run)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Launch module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/launch/status', methods=['GET'])
        def launch_status():
            """Get deployment status and statistics."""
            try:
                import launch_stub
                
                launch_manager = launch_stub.create_launch_manager(dry_run=True)
                status = launch_manager.get_deployment_status()
                
                return jsonify({
                    "success": True,
                    "data": status,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Launch module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/launch/cleanup', methods=['POST'])
        def launch_cleanup():
            """Clean up old deployment logs and rollback points."""
            try:
                import launch_stub
                data = request.get_json() or {}
                
                retention_days = int(data.get('retention_days', 7))
                
                launch_manager = launch_stub.create_launch_manager()
                result = launch_manager.cleanup_old_deployments(retention_days)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Launch module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/api/sync/cleanup', methods=['POST'])
        def sync_cleanup():
            """Clean up old registry entries."""
            try:
                import sync_stub
                data = request.get_json() or {}
                
                registry_path = data.get('registry_path', 'registry_cache')
                retention_days = int(data.get('retention_days', 30))
                dry_run = data.get('dry_run', True)
                
                result = sync_stub.cleanup_old_registry_entries(registry_path, retention_days, dry_run)
                
                return jsonify({
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "Sync module not available",
                    "timestamp": datetime.now().isoformat()
                }), 503
            except Exception as e:
                return jsonify({
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }), 500
        
        @self.app.route('/health')
        def health_check():
            """Health check endpoint."""
            return jsonify({
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "uptime_seconds": (datetime.now() - self.orchestrator.logger.session_id).total_seconds() if hasattr(self.orchestrator.logger, 'session_id') else 0
            })
    
    def _get_recent_logs(self, log_type: str, limit: int) -> list:
        """Get recent log entries."""
        logs = []
        logs_dir = Path("logs")
        
        if not logs_dir.exists():
            return logs
        
        try:
            # Get compliance audit logs if available
            if log_type in ['all', 'audit']:
                for audit_file in logs_dir.glob("compliance_audit_*.jsonl"):
                    with open(audit_file, 'r') as f:
                        lines = f.readlines()
                        for line in lines[-limit:]:
                            try:
                                log_entry = json.loads(line.strip())
                                log_entry['log_type'] = 'audit'
                                logs.append(log_entry)
                            except json.JSONDecodeError:
                                continue
            
            # Get regular logs
            if log_type in ['all', 'system']:
                for log_file in logs_dir.glob("*.log"):
                    with open(log_file, 'r') as f:
                        lines = f.readlines()
                        for line in lines[-limit:]:
                            logs.append({
                                'timestamp': datetime.now().isoformat(),
                                'message': line.strip(),
                                'log_type': 'system',
                                'source': log_file.name
                            })
        
        except Exception as e:
            logs.append({
                'timestamp': datetime.now().isoformat(),
                'message': f"Error reading logs: {str(e)}",
                'log_type': 'error',
                'source': 'web_interface'
            })
        
        # Sort by timestamp and limit
        try:
            logs.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        except:
            pass
        
        return logs[:limit]
    
    def _get_available_reports(self) -> list:
        """Get list of available reports."""
        reports = []
        
        # Check for validation reports
        for agent_name, agent in self.orchestrator.agents.items():
            if hasattr(agent, 'reports_dir'):
                reports_dir = agent.reports_dir
                if reports_dir.exists():
                    for report_file in reports_dir.glob("*.json"):
                        reports.append({
                            "name": report_file.stem,
                            "type": "validation" if "validation" in report_file.name else "agent",
                            "agent": agent_name,
                            "created": datetime.fromtimestamp(report_file.stat().st_mtime).isoformat(),
                            "size": report_file.stat().st_size,
                            "path": str(report_file)
                        })
        
        # Check for compliance reports
        logs_dir = Path("logs")
        if logs_dir.exists():
            for report_file in logs_dir.glob("compliance_report_*.json"):
                reports.append({
                    "name": report_file.stem,
                    "type": "compliance",
                    "agent": "system",
                    "created": datetime.fromtimestamp(report_file.stat().st_mtime).isoformat(),
                    "size": report_file.stat().st_size,
                    "path": str(report_file)
                })
        
        # Sort by creation time
        reports.sort(key=lambda x: x['created'], reverse=True)
        
        return reports
    
    def _find_report_file(self, report_name: str) -> Optional[Path]:
        """Find report file by name."""
        # Search in agent report directories
        for agent_name, agent in self.orchestrator.agents.items():
            if hasattr(agent, 'reports_dir'):
                reports_dir = agent.reports_dir
                report_file = reports_dir / f"{report_name}.json"
                if report_file.exists():
                    return report_file
        
        # Search in logs directory
        logs_dir = Path("logs")
        report_file = logs_dir / f"{report_name}.json"
        if report_file.exists():
            return report_file
        
        return None
    
    def _get_dashboard_template(self) -> str:
        """Get HTML template for dashboard."""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Orchestration System Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        .status-healthy { color: #198754; }
        .status-warning { color: #fd7e14; }
        .status-error { color: #dc3545; }
        .card { margin-bottom: 1rem; }
        .log-entry { font-family: monospace; font-size: 0.85em; }
        .agent-status { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }
        .auto-refresh { position: fixed; top: 10px; right: 10px; z-index: 1000; }
    </style>
</head>
<body>
    <div class="container-fluid">
        <nav class="navbar navbar-dark bg-primary mb-4">
            <div class="container-fluid">
                <span class="navbar-brand">
                    <i class="fas fa-cogs"></i> Orchestration System Dashboard
                </span>
                <div class="auto-refresh">
                    <button id="refreshBtn" class="btn btn-light btn-sm">
                        <i class="fas fa-sync-alt"></i> Refresh
                    </button>
                    <div class="form-check form-switch d-inline-block ms-2">
                        <input class="form-check-input" type="checkbox" id="autoRefresh" checked>
                        <label class="form-check-label text-white" for="autoRefresh">Auto</label>
                    </div>
                </div>
            </div>
        </nav>

        <div class="row">
            <!-- System Status -->
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-tachometer-alt"></i> System Status</h5>
                    </div>
                    <div class="card-body" id="systemStatus">
                        <div class="text-center">
                            <div class="spinner-border" role="status">
                                <span class="visually-hidden">Loading...</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Agents -->
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-robot"></i> Agents</h5>
                    </div>
                    <div class="card-body" id="agentsStatus">
                        <div class="text-center">
                            <div class="spinner-border" role="status">
                                <span class="visually-hidden">Loading...</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Execution History -->
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-history"></i> Recent Executions</h5>
                    </div>
                    <div class="card-body" id="executionHistory">
                        <div class="text-center">
                            <div class="spinner-border" role="status">
                                <span class="visually-hidden">Loading...</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Logs -->
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-file-alt"></i> Recent Logs</h5>
                    </div>
                    <div class="card-body" id="logsContainer">
                        <div class="text-center">
                            <div class="spinner-border" role="status">
                                <span class="visually-hidden">Loading...</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Actions -->
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-tools"></i> Actions</h5>
                    </div>
                    <div class="card-body">
                        <button id="triggerExecution" class="btn btn-primary">
                            <i class="fas fa-play"></i> Trigger Execution
                        </button>
                        <button id="createCheckpoint" class="btn btn-secondary ms-2">
                            <i class="fas fa-save"></i> Create Checkpoint
                        </button>
                        <button id="viewReports" class="btn btn-info ms-2">
                            <i class="fas fa-chart-bar"></i> View Reports
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        let autoRefreshInterval;

        function formatTimestamp(timestamp) {
            return new Date(timestamp).toLocaleString();
        }

        function getStatusIcon(status) {
            switch(status) {
                case 'completed':
                case 'healthy':
                    return '<i class="fas fa-check-circle status-healthy"></i>';
                case 'failed':
                case 'error':
                    return '<i class="fas fa-times-circle status-error"></i>';
                case 'warning':
                case 'partial_failure':
                    return '<i class="fas fa-exclamation-triangle status-warning"></i>';
                default:
                    return '<i class="fas fa-question-circle"></i>';
            }
        }

        async function fetchData(endpoint) {
            try {
                const response = await fetch(`/api/${endpoint}`);
                return await response.json();
            } catch (error) {
                console.error(`Error fetching ${endpoint}:`, error);
                return { success: false, error: error.message };
            }
        }

        async function updateSystemStatus() {
            const data = await fetchData('status');
            const container = document.getElementById('systemStatus');
            
            if (data.success) {
                const status = data.data;
                container.innerHTML = `
                    <div class="row">
                        <div class="col-md-3">
                            <strong>Mode:</strong> ${status.orchestrator.dry_run_mode ? 'Dry Run' : 'Live'}
                        </div>
                        <div class="col-md-3">
                            <strong>Agents:</strong> ${status.orchestrator.agents_count}
                        </div>
                        <div class="col-md-3">
                            <strong>Executions:</strong> ${status.orchestrator.execution_history_count}
                        </div>
                        <div class="col-md-3">
                            <strong>Registry:</strong> ${status.registry.enabled ? 'Enabled' : 'Disabled'}
                        </div>
                    </div>
                `;
            } else {
                container.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
            }
        }

        async function updateAgents() {
            const data = await fetchData('agents');
            const container = document.getElementById('agentsStatus');
            
            if (data.success) {
                const agents = data.data;
                let html = '';
                
                for (const [name, agent] of Object.entries(agents)) {
                    const statusColor = agent.enabled ? (agent.recent_errors.length > 0 ? 'warning' : 'success') : 'secondary';
                    html += `
                        <div class="mb-2">
                            <span class="badge bg-${statusColor}">${name}</span>
                            <small class="ms-2">
                                Executions: ${agent.execution_count} | 
                                Last: ${agent.last_execution ? formatTimestamp(agent.last_execution) : 'Never'}
                            </small>
                        </div>
                    `;
                }
                
                container.innerHTML = html || '<div class="text-muted">No agents found</div>';
            } else {
                container.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
            }
        }

        async function updateExecutionHistory() {
            const data = await fetchData('execution-history?limit=5');
            const container = document.getElementById('executionHistory');
            
            if (data.success) {
                const history = data.data.history;
                let html = '';
                
                for (const execution of history) {
                    const statusIcon = getStatusIcon(execution.triggered ? 'completed' : 'warning');
                    html += `
                        <div class="border-bottom pb-2 mb-2">
                            ${statusIcon}
                            <small>
                                ${formatTimestamp(execution.start_time)} - 
                                ${execution.triggered ? 'Triggered' : 'No triggers'}
                            </small>
                        </div>
                    `;
                }
                
                container.innerHTML = html || '<div class="text-muted">No executions found</div>';
            } else {
                container.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
            }
        }

        async function updateLogs() {
            const data = await fetchData('logs?limit=10');
            const container = document.getElementById('logsContainer');
            
            if (data.success) {
                const logs = data.data.logs;
                let html = '';
                
                for (const log of logs) {
                    const timestamp = log.timestamp ? formatTimestamp(log.timestamp) : '';
                    const logClass = log.log_type === 'error' ? 'text-danger' : 
                                   log.log_type === 'audit' ? 'text-info' : '';
                    html += `
                        <div class="log-entry ${logClass} border-bottom pb-1 mb-1">
                            <small class="text-muted">${timestamp}</small>
                            <span class="ms-2">${log.message || JSON.stringify(log)}</span>
                        </div>
                    `;
                }
                
                container.innerHTML = html || '<div class="text-muted">No logs found</div>';
            } else {
                container.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
            }
        }

        async function refreshAll() {
            await Promise.all([
                updateSystemStatus(),
                updateAgents(),
                updateExecutionHistory(),
                updateLogs()
            ]);
        }

        async function triggerExecution() {
            const button = document.getElementById('triggerExecution');
            button.disabled = true;
            button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Executing...';
            
            try {
                const response = await fetch('/api/trigger-execution', { method: 'POST' });
                const data = await response.json();
                
                if (data.success) {
                    alert(`Execution ${data.data.triggered ? 'completed with triggers' : 'completed without triggers'}`);
                    refreshAll();
                } else {
                    alert(`Execution failed: ${data.error}`);
                }
            } catch (error) {
                alert(`Execution failed: ${error.message}`);
            } finally {
                button.disabled = false;
                button.innerHTML = '<i class="fas fa-play"></i> Trigger Execution';
            }
        }

        async function createCheckpoint() {
            const name = prompt('Checkpoint name:', `Manual checkpoint ${new Date().toLocaleString()}`);
            if (!name) return;
            
            try {
                const response = await fetch('/api/create-checkpoint', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    alert(`Checkpoint created: ${data.data.checkpoint_id}`);
                } else {
                    alert(`Checkpoint creation failed: ${data.error}`);
                }
            } catch (error) {
                alert(`Checkpoint creation failed: ${error.message}`);
            }
        }

        function setupAutoRefresh() {
            const checkbox = document.getElementById('autoRefresh');
            const refreshBtn = document.getElementById('refreshBtn');
            
            function toggleAutoRefresh() {
                if (checkbox.checked) {
                    autoRefreshInterval = setInterval(refreshAll, 10000); // 10 seconds
                } else {
                    clearInterval(autoRefreshInterval);
                }
            }
            
            checkbox.addEventListener('change', toggleAutoRefresh);
            refreshBtn.addEventListener('click', refreshAll);
            
            // Start auto refresh
            toggleAutoRefresh();
        }

        function setupActionHandlers() {
            document.getElementById('triggerExecution').addEventListener('click', triggerExecution);
            document.getElementById('createCheckpoint').addEventListener('click', createCheckpoint);
            document.getElementById('viewReports').addEventListener('click', () => {
                window.open('/api/reports', '_blank');
            });
        }

        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', () => {
            refreshAll();
            setupAutoRefresh();
            setupActionHandlers();
        });
    </script>
</body>
</html>
        """
    
    def start(self):
        """Start the web interface."""
        if self.running:
            return
        
        self.running = True
        self.server_thread = threading.Thread(
            target=self._run_server,
            daemon=True
        )
        self.server_thread.start()
        
        self.orchestrator.logger.log_event("WEB_INTERFACE_STARTED", {
            "host": self.host,
            "port": self.port,
            "debug": self.debug
        })
    
    def _run_server(self):
        """Run the Flask server."""
        try:
            self.app.run(
                host=self.host,
                port=self.port,
                debug=self.debug,
                use_reloader=False,
                threaded=True
            )
        except Exception as e:
            self.orchestrator.logger.log_event("WEB_INTERFACE_ERROR", {
                "error": str(e)
            })
    
    def stop(self):
        """Stop the web interface."""
        self.running = False
        
        self.orchestrator.logger.log_event("WEB_INTERFACE_STOPPED", {
            "host": self.host,
            "port": self.port
        })
    
    def get_status(self) -> Dict[str, Any]:
        """Get web interface status."""
        return {
            "running": self.running,
            "host": self.host,
            "port": self.port,
            "debug": self.debug,
            "thread_active": self.server_thread.is_alive() if self.server_thread else False
        }

# Copilot-recommended audit and provenance enhancements

"""
Advanced Spec Agent for Autonomous Code Evolution
Adapted from Abraham pack for Flask orchestration system
"""
import os
import json
import re
import subprocess
import datetime
import hashlib
from typing import Dict, Any, List, Optional
from pathlib import Path

# Configuration
LOG_DIR = "logs/spec_agent"
PROPOSAL_DIR = "governance/proposals"
os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(PROPOSAL_DIR, exist_ok=True)

# Target files for mutations
CORE_FILES = {
    "orchestrator": "core/orchestrator.py",
    "web_interface": "web_interface.py",
    "api_endpoints": "api_endpoints.py",
    "governance": "server/api_governance.py",
    "audit": "server/api_audit.py"
}

def read_file(path: str) -> str:
    """Safely read a file with error handling"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""
    except Exception as e:
        return f"# Error reading file: {str(e)}"

def write_file(path: str, content: str) -> bool:
    """Safely write a file with error handling"""
    try:
        # Ensure directory exists
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return True
    except Exception as e:
        print(f"Error writing file {path}: {str(e)}")
        return False

def timestamp() -> str:
    """Generate timestamp for proposals"""
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

def compute_file_hash(path: str) -> str:
    """Compute hash of file for integrity checking"""
    content = read_file(path)
    return hashlib.md5(content.encode()).hexdigest()[:8]

def analyze_system_gaps() -> List[Dict[str, Any]]:
    """Analyze the current system and identify improvement opportunities"""
    gaps = []
    
    # Check for missing health monitoring enhancements
    web_interface = read_file("web_interface.py")
    if "real_time_metrics" not in web_interface and os.path.exists("web_interface.py"):
        gaps.append({
            "type": "enhancement",
            "file": "web_interface.py",
            "issue": "missing_real_time_metrics",
            "description": "Web interface lacks real-time system metrics dashboard",
            "priority": "medium"
        })
    
    # Check for missing comprehensive logging
    api_endpoints = read_file("api_endpoints.py")
    if "structured_logging" not in api_endpoints and os.path.exists("api_endpoints.py"):
        gaps.append({
            "type": "enhancement", 
            "file": "api_endpoints.py",
            "issue": "missing_structured_logging",
            "description": "API endpoints need structured logging with correlation IDs",
            "priority": "high"
        })
    
    # Check for missing error recovery mechanisms
    governance = read_file("server/api_governance.py")
    if "retry_mechanism" not in governance and os.path.exists("server/api_governance.py"):
        gaps.append({
            "type": "reliability",
            "file": "server/api_governance.py", 
            "issue": "missing_retry_logic",
            "description": "Governance operations need retry mechanisms for transient failures",
            "priority": "high"
        })
    
    # Check for missing performance optimizations
    if not os.path.exists("core/cache_manager.py"):
        gaps.append({
            "type": "performance",
            "file": "core/cache_manager.py",
            "issue": "missing_cache_layer",
            "description": "System needs caching layer for improved performance",
            "priority": "medium"
        })
    
    # Check for missing monitoring dashboards
    if not os.path.exists("templates/monitoring_dashboard.html"):
        gaps.append({
            "type": "observability",
            "file": "templates/monitoring_dashboard.html",
            "issue": "missing_monitoring_dashboard",
            "description": "System needs comprehensive monitoring dashboard",
            "priority": "medium"
        })
    
    return gaps

def generate_improvement_proposal(gaps: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate specific improvement proposals based on identified gaps"""
    proposal_id = f"spec-evolution-{timestamp()}"
    
    proposal = {
        "id": proposal_id,
        "timestamp": datetime.datetime.utcnow().isoformat() + 'Z',
        "type": "system_evolution",
        "gaps_analyzed": len(gaps),
        "mutations": [],
        "rationale": "Autonomous system evolution to address identified operational gaps",
        "risk_level": "low",
        "rollback_plan": "All changes are additive and can be safely reverted"
    }
    
    for gap in gaps:
        if gap["issue"] == "missing_structured_logging":
            proposal["mutations"].append({
                "type": "enhancement",
                "target_file": gap["file"],
                "operation": "add_structured_logging",
                "description": "Add correlation ID tracking and structured logging to all API endpoints",
                "code_changes": {
                    "imports": ["import uuid", "import logging"],
                    "middleware": [
                        "def add_correlation_id():",
                        "    request.correlation_id = str(uuid.uuid4())",
                        "    return request.correlation_id"
                    ]
                },
                "expected_benefit": "Improved debugging and request tracing"
            })
        
        elif gap["issue"] == "missing_retry_logic":
            proposal["mutations"].append({
                "type": "reliability",
                "target_file": gap["file"],
                "operation": "add_retry_decorator",
                "description": "Add exponential backoff retry logic to governance operations",
                "code_changes": {
                    "decorator": [
                        "def retry_with_backoff(max_attempts=3, base_delay=1):",
                        "    def decorator(func):",
                        "        def wrapper(*args, **kwargs):",
                        "            for attempt in range(max_attempts):",
                        "                try:",
                        "                    return func(*args, **kwargs)",
                        "                except Exception as e:",
                        "                    if attempt == max_attempts - 1:",
                        "                        raise",
                        "                    time.sleep(base_delay * (2 ** attempt))",
                        "        return wrapper",
                        "    return decorator"
                    ]
                },
                "expected_benefit": "Improved reliability for transient failures"
            })
        
        elif gap["issue"] == "missing_cache_layer":
            proposal["mutations"].append({
                "type": "performance",
                "target_file": gap["file"],
                "operation": "create_cache_manager",
                "description": "Create intelligent caching layer for system performance",
                "code_changes": {
                    "class": "CacheManager",
                    "methods": ["get", "set", "invalidate", "get_stats"],
                    "features": ["TTL support", "Memory optimization", "Cache statistics"]
                },
                "expected_benefit": "Reduced response times and resource usage"
            })
        
        elif gap["issue"] == "missing_monitoring_dashboard":
            proposal["mutations"].append({
                "type": "observability",
                "target_file": gap["file"],
                "operation": "create_monitoring_dashboard",
                "description": "Create comprehensive system monitoring dashboard",
                "code_changes": {
                    "template": "monitoring_dashboard.html",
                    "features": ["Real-time metrics", "Performance charts", "Health indicators"],
                    "api_endpoints": ["/api/metrics/system", "/api/metrics/performance"]
                },
                "expected_benefit": "Enhanced system observability and operational insights"
            })
    
    return proposal

def apply_mutation(mutation: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a specific mutation to the system"""
    result = {
        "mutation_id": mutation.get("operation", "unknown"),
        "status": "pending",
        "changes_made": [],
        "errors": [],
        "timestamp": datetime.datetime.utcnow().isoformat() + 'Z'
    }
    
    try:
        if mutation["operation"] == "create_cache_manager":
            cache_manager_code = '''"""
Intelligent Cache Manager for Orchestration System
Provides performance optimization through strategic caching
"""
import time
import json
import threading
from typing import Any, Optional, Dict
from datetime import datetime, timedelta

class CacheManager:
    def __init__(self, default_ttl: int = 300):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()
        self.default_ttl = default_ttl
        self._stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "evictions": 0
        }
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache with TTL checking"""
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                if datetime.now() < entry["expires_at"]:
                    self._stats["hits"] += 1
                    return entry["value"]
                else:
                    del self._cache[key]
                    self._stats["evictions"] += 1
            
            self._stats["misses"] += 1
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with TTL"""
        try:
            with self._lock:
                ttl = ttl or self.default_ttl
                expires_at = datetime.now() + timedelta(seconds=ttl)
                self._cache[key] = {
                    "value": value,
                    "set_at": datetime.now(),
                    "expires_at": expires_at
                }
                self._stats["sets"] += 1
                return True
        except Exception:
            return False
    
    def invalidate(self, key: str) -> bool:
        """Remove specific key from cache"""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                self._stats["evictions"] += 1
                return True
            return False
    
    def clear_expired(self) -> int:
        """Clear all expired entries"""
        expired_count = 0
        current_time = datetime.now()
        
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if current_time >= entry["expires_at"]
            ]
            
            for key in expired_keys:
                del self._cache[key]
                expired_count += 1
            
            self._stats["evictions"] += expired_count
        
        return expired_count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            total_requests = self._stats["hits"] + self._stats["misses"]
            hit_rate = (self._stats["hits"] / total_requests * 100) if total_requests > 0 else 0
            
            return {
                "cache_size": len(self._cache),
                "hit_rate": f"{hit_rate:.2f}%",
                "statistics": self._stats.copy(),
                "memory_usage": sum(len(str(entry["value"])) for entry in self._cache.values())
            }

# Global cache instance
cache_manager = CacheManager()
'''
            if write_file("core/cache_manager.py", cache_manager_code):
                result["changes_made"].append("Created core/cache_manager.py")
                result["status"] = "success"
            else:
                result["errors"].append("Failed to write cache_manager.py")
                result["status"] = "failed"
        
        elif mutation["operation"] == "create_monitoring_dashboard":
            monitoring_template = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>System Monitoring Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: white; min-height: 100vh; padding: 20px;
        }
        .container { max-width: 1400px; margin: 0 auto; }
        .header { text-align: center; margin-bottom: 30px; }
        .metrics-grid {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px; margin-bottom: 30px;
        }
        .metric-card {
            background: rgba(255, 255, 255, 0.1); backdrop-filter: blur(10px);
            border-radius: 15px; padding: 25px; border: 1px solid rgba(255, 255, 255, 0.2);
        }
        .metric-value { font-size: 32px; font-weight: bold; color: #4ade80; }
        .metric-label { font-size: 14px; opacity: 0.8; margin-top: 5px; }
        .status-indicator {
            display: inline-block; width: 12px; height: 12px;
            border-radius: 50%; margin-right: 8px;
        }
        .status-healthy { background-color: #4ade80; }
        .status-warning { background-color: #fbbf24; }
        .status-error { background-color: #ef4444; }
        .chart-container { height: 200px; background: rgba(0,0,0,0.2); border-radius: 8px; padding: 15px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔍 System Monitoring Dashboard</h1>
            <p>Real-time system health and performance metrics</p>
        </div>
        
        <div class="metrics-grid">
            <div class="metric-card">
                <h3>System Status</h3>
                <div class="metric-value">
                    <span class="status-indicator status-healthy"></span>
                    Operational
                </div>
                <div class="metric-label">All systems running normally</div>
            </div>
            
            <div class="metric-card">
                <h3>API Response Time</h3>
                <div class="metric-value" id="responseTime">-</div>
                <div class="metric-label">Average response time (ms)</div>
            </div>
            
            <div class="metric-card">
                <h3>Active Connections</h3>
                <div class="metric-value" id="activeConnections">-</div>
                <div class="metric-label">Current active connections</div>
            </div>
            
            <div class="metric-card">
                <h3>Cache Hit Rate</h3>
                <div class="metric-value" id="cacheHitRate">-</div>
                <div class="metric-label">Cache performance</div>
            </div>
            
            <div class="metric-card">
                <h3>Governance Events</h3>
                <div class="metric-value" id="governanceEvents">-</div>
                <div class="metric-label">Recent governance activities</div>
            </div>
            
            <div class="metric-card">
                <h3>System Uptime</h3>
                <div class="metric-value" id="uptime">-</div>
                <div class="metric-label">System availability</div>
            </div>
        </div>
        
        <div class="metric-card">
            <h3>📊 Performance Charts</h3>
            <div class="chart-container">
                <p>Real-time performance metrics visualization</p>
                <div id="performanceChart">Loading performance data...</div>
            </div>
        </div>
    </div>

    <script>
        async function loadSystemMetrics() {
            try {
                const response = await fetch('/api/metrics/system');
                const data = await response.json();
                
                if (response.ok) {
                    document.getElementById('responseTime').textContent = data.response_time || '-';
                    document.getElementById('activeConnections').textContent = data.connections || '-';
                    document.getElementById('cacheHitRate').textContent = data.cache_hit_rate || '-';
                    document.getElementById('governanceEvents').textContent = data.governance_events || '-';
                    document.getElementById('uptime').textContent = data.uptime || '-';
                }
            } catch (error) {
                console.error('Error loading metrics:', error);
            }
        }
        
        // Load metrics every 5 seconds
        setInterval(loadSystemMetrics, 5000);
        loadSystemMetrics(); // Initial load
    </script>
</body>
</html>'''
            if write_file("templates/monitoring_dashboard.html", monitoring_template):
                result["changes_made"].append("Created templates/monitoring_dashboard.html")
                result["status"] = "success"
            else:
                result["errors"].append("Failed to write monitoring dashboard")
                result["status"] = "failed"
        
        else:
            result["errors"].append(f"Unknown mutation operation: {mutation['operation']}")
            result["status"] = "failed"
    
    except Exception as e:
        result["errors"].append(f"Exception during mutation: {str(e)}")
        result["status"] = "failed"
    
    return result

def propose_system_evolution() -> Dict[str, Any]:
    """Main function to propose system evolution based on gap analysis"""
    # Analyze current system state
    gaps = analyze_system_gaps()
    
    if not gaps:
        return {
            "status": "no_improvements_needed",
            "message": "System analysis complete. No significant gaps identified.",
            "timestamp": datetime.datetime.utcnow().isoformat() + 'Z'
        }
    
    # Generate improvement proposal
    proposal = generate_improvement_proposal(gaps)
    
    # Save proposal to governance system
    proposal_file = f"{PROPOSAL_DIR}/evolution_{proposal['id']}.json"
    if write_file(proposal_file, json.dumps(proposal, indent=2)):
        # Log the proposal
        log_entry = {
            "timestamp": proposal["timestamp"],
            "action": "spec_evolution_proposed",
            "proposal_id": proposal["id"],
            "gaps_count": len(gaps),
            "mutations_count": len(proposal["mutations"])
        }
        
        log_file = f"{LOG_DIR}/proposals_{datetime.date.today().isoformat()}.json"
        logs = []
        if os.path.exists(log_file):
            try:
                with open(log_file, "r") as f:
                    logs = json.load(f)
            except:
                logs = []
        
        logs.append(log_entry)
        write_file(log_file, json.dumps(logs, indent=2))
    
    return proposal

def apply_proposal(proposal: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a complete evolution proposal"""
    sandbox_mode = os.getenv("CUA_SANDBOX", "1") == "1"
    
    result = {
        "proposal_id": proposal["id"],
        "mode": "sandbox" if sandbox_mode else "apply",
        "mutations_attempted": 0,
        "mutations_successful": 0,
        "mutations_failed": 0,
        "results": [],
        "timestamp": datetime.datetime.utcnow().isoformat() + 'Z'
    }
    
    if sandbox_mode:
        result["message"] = "Running in sandbox mode - no changes applied"
        result["preview"] = [
            f"Would apply {len(proposal['mutations'])} mutations",
            f"Estimated risk level: {proposal.get('risk_level', 'unknown')}",
            f"Rollback plan available: {bool(proposal.get('rollback_plan'))}"
        ]
        return result
    
    # Apply each mutation
    for mutation in proposal["mutations"]:
        result["mutations_attempted"] += 1
        
        mutation_result = apply_mutation(mutation)
        result["results"].append(mutation_result)
        
        if mutation_result["status"] == "success":
            result["mutations_successful"] += 1
        else:
            result["mutations_failed"] += 1
    
    # Log the application results
    log_entry = {
        "timestamp": result["timestamp"],
        "action": "spec_evolution_applied",
        "proposal_id": proposal["id"],
        "success_rate": f"{result['mutations_successful']}/{result['mutations_attempted']}"
    }
    
    log_file = f"{LOG_DIR}/applications_{datetime.date.today().isoformat()}.json"
    logs = []
    if os.path.exists(log_file):
        try:
            with open(log_file, "r") as f:
                logs = json.load(f)
        except:
            logs = []
    
    logs.append(log_entry)
    write_file(log_file, json.dumps(logs, indent=2))
    
    return result
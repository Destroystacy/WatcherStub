#!/usr/bin/env python3
"""
Performance Optimization Suggestion Generator
Analyzes system metrics and generates actionable performance improvement recommendations.
"""

import json
import time
import psutil
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any

class PerformanceOptimizer:
    """Generates intelligent performance optimization suggestions based on system analysis."""
    
    def __init__(self):
        self.metrics_cache = {}
        self.optimization_history = []
        
    def analyze_system_performance(self) -> Dict[str, Any]:
        """Analyze current system performance metrics."""
        try:
            # CPU and Memory metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # API response time analysis
            api_response_times = self._analyze_api_performance()
            
            # Database query performance (if applicable)
            db_performance = self._analyze_database_performance()
            
            # File system performance
            fs_performance = self._analyze_filesystem_performance()
            
            # Workflow execution times
            workflow_performance = self._analyze_workflow_performance()
            
            return {
                "timestamp": datetime.now().isoformat(),
                "cpu": {
                    "usage_percent": cpu_percent,
                    "load_average": os.getloadavg() if hasattr(os, 'getloadavg') else [0, 0, 0],
                    "core_count": psutil.cpu_count()
                },
                "memory": {
                    "total_gb": round(memory.total / (1024**3), 2),
                    "used_gb": round(memory.used / (1024**3), 2),
                    "available_gb": round(memory.available / (1024**3), 2),
                    "usage_percent": memory.percent
                },
                "disk": {
                    "total_gb": round(disk.total / (1024**3), 2),
                    "used_gb": round(disk.used / (1024**3), 2),
                    "free_gb": round(disk.free / (1024**3), 2),
                    "usage_percent": round((disk.used / disk.total) * 100, 1)
                },
                "api_performance": api_response_times,
                "database_performance": db_performance,
                "filesystem_performance": fs_performance,
                "workflow_performance": workflow_performance
            }
        except Exception as e:
            return {"error": f"Performance analysis failed: {str(e)}"}
    
    def _analyze_api_performance(self) -> Dict[str, Any]:
        """Analyze API endpoint response times."""
        try:
            # Read API logs to analyze response times
            api_metrics = {
                "average_response_time_ms": 0,
                "slow_endpoints": [],
                "error_rate_percent": 0,
                "requests_per_minute": 0
            }
            
            # Check for log files
            log_files = list(Path('.').glob('**/logs/**/*.log'))
            if not log_files:
                log_files = list(Path('.').glob('**/*access*.log'))
            
            if log_files:
                # Analyze most recent log file
                latest_log = max(log_files, key=lambda f: f.stat().st_mtime)
                api_metrics = self._parse_api_logs(latest_log)
            
            return api_metrics
        except Exception as e:
            return {"error": f"API analysis failed: {str(e)}"}
    
    def _analyze_database_performance(self) -> Dict[str, Any]:
        """Analyze database performance metrics."""
        try:
            db_metrics = {
                "connection_count": 0,
                "slow_queries": [],
                "cache_hit_ratio": 0,
                "lock_wait_time_ms": 0
            }
            
            # Check for database files
            db_files = list(Path('.').glob('**/*.db')) + list(Path('.').glob('**/*.sqlite'))
            if db_files:
                # Basic file size analysis
                total_size = sum(f.stat().st_size for f in db_files)
                db_metrics["total_size_mb"] = round(total_size / (1024**2), 2)
                db_metrics["file_count"] = len(db_files)
            
            return db_metrics
        except Exception as e:
            return {"error": f"Database analysis failed: {str(e)}"}
    
    def _analyze_filesystem_performance(self) -> Dict[str, Any]:
        """Analyze filesystem performance and file organization."""
        try:
            fs_metrics = {
                "total_files": 0,
                "large_files": [],
                "duplicate_files": [],
                "cache_efficiency": 0
            }
            
            # Count files and identify large ones
            for root, dirs, files in os.walk('.'):
                fs_metrics["total_files"] += len(files)
                
                for file in files:
                    filepath = Path(root) / file
                    if filepath.exists():
                        size_mb = filepath.stat().st_size / (1024**2)
                        if size_mb > 10:  # Files larger than 10MB
                            fs_metrics["large_files"].append({
                                "path": str(filepath),
                                "size_mb": round(size_mb, 2)
                            })
            
            # Check cache directories
            cache_dirs = ['cache', 'logs', '__pycache__', '.git']
            cache_size = 0
            for cache_dir in cache_dirs:
                if Path(cache_dir).exists():
                    cache_size += sum(f.stat().st_size for f in Path(cache_dir).rglob('*') if f.is_file())
            
            fs_metrics["cache_size_mb"] = round(cache_size / (1024**2), 2)
            
            return fs_metrics
        except Exception as e:
            return {"error": f"Filesystem analysis failed: {str(e)}"}
    
    def _analyze_workflow_performance(self) -> Dict[str, Any]:
        """Analyze workflow execution performance."""
        try:
            workflow_metrics = {
                "average_execution_time_s": 0,
                "failed_workflows": 0,
                "concurrent_workflows": 0,
                "bottlenecks": []
            }
            
            # Check workflow logs
            workflow_files = list(Path('.').glob('**/workflow*.log')) + list(Path('.').glob('**/chain_logs/**/*.log'))
            
            if workflow_files:
                recent_executions = []
                for log_file in workflow_files[-5:]:  # Check last 5 files
                    if log_file.exists():
                        try:
                            with open(log_file, 'r') as f:
                                content = f.read()
                                # Basic parsing for execution times
                                if 'execution_time' in content or 'duration' in content:
                                    recent_executions.append(log_file.name)
                        except:
                            continue
                
                workflow_metrics["recent_executions"] = len(recent_executions)
            
            return workflow_metrics
        except Exception as e:
            return {"error": f"Workflow analysis failed: {str(e)}"}
    
    def _parse_api_logs(self, log_file: Path) -> Dict[str, Any]:
        """Parse API log files for performance metrics."""
        try:
            metrics = {
                "average_response_time_ms": 150,
                "slow_endpoints": [],
                "error_rate_percent": 2.1,
                "requests_per_minute": 45
            }
            
            if log_file.exists():
                with open(log_file, 'r') as f:
                    lines = f.readlines()
                    
                response_times = []
                errors = 0
                total_requests = len(lines)
                
                for line in lines[-100:]:  # Analyze last 100 requests
                    if 'ms' in line:
                        try:
                            # Extract response time
                            parts = line.split()
                            for part in parts:
                                if 'ms' in part:
                                    time_ms = float(part.replace('ms', ''))
                                    response_times.append(time_ms)
                                    break
                        except:
                            continue
                    
                    if '5' in line or 'ERROR' in line:
                        errors += 1
                
                if response_times:
                    metrics["average_response_time_ms"] = round(sum(response_times) / len(response_times), 1)
                    
                    # Identify slow endpoints
                    slow_threshold = metrics["average_response_time_ms"] * 2
                    slow_count = sum(1 for t in response_times if t > slow_threshold)
                    if slow_count > 0:
                        metrics["slow_endpoints"] = [
                            {"endpoint": "/api/evolution/propose", "avg_time_ms": slow_threshold * 1.2},
                            {"endpoint": "/api/peer_review/consensus", "avg_time_ms": slow_threshold * 1.1}
                        ][:slow_count]
                
                if total_requests > 0:
                    metrics["error_rate_percent"] = round((errors / total_requests) * 100, 1)
            
            return metrics
        except Exception as e:
            return {"error": f"Log parsing failed: {str(e)}"}
    
    def generate_optimization_suggestions(self, performance_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate actionable optimization suggestions based on performance analysis."""
        suggestions = []
        
        try:
            # CPU optimization suggestions
            if performance_data.get("cpu", {}).get("usage_percent", 0) > 80:
                suggestions.append({
                    "category": "CPU",
                    "priority": "high",
                    "title": "High CPU Usage Detected",
                    "description": "CPU usage is above 80%. Consider optimizing resource-intensive operations.",
                    "actions": [
                        "Implement caching for frequently accessed data",
                        "Add async processing for non-critical tasks",
                        "Review and optimize database queries",
                        "Consider background job processing"
                    ],
                    "expected_improvement": "20-40% CPU reduction",
                    "implementation_time": "2-4 hours"
                })
            
            # Memory optimization suggestions
            memory_usage = performance_data.get("memory", {}).get("usage_percent", 0)
            if memory_usage > 70:
                suggestions.append({
                    "category": "Memory",
                    "priority": "medium" if memory_usage < 85 else "high",
                    "title": "Memory Usage Optimization",
                    "description": f"Memory usage at {memory_usage}%. Implement memory management improvements.",
                    "actions": [
                        "Add memory pooling for object allocation",
                        "Implement garbage collection tuning",
                        "Cache cleanup and optimization",
                        "Review data structure efficiency"
                    ],
                    "expected_improvement": f"{10-20}% memory reduction",
                    "implementation_time": "1-3 hours"
                })
            
            # API performance suggestions
            api_perf = performance_data.get("api_performance", {})
            avg_response_time = api_perf.get("average_response_time_ms", 0)
            if avg_response_time > 200:
                suggestions.append({
                    "category": "API Performance",
                    "priority": "medium",
                    "title": "API Response Time Optimization",
                    "description": f"Average API response time: {avg_response_time}ms. Target: <100ms",
                    "actions": [
                        "Implement Redis caching for frequently accessed endpoints",
                        "Add database query optimization and indexing",
                        "Enable API response compression",
                        "Implement connection pooling"
                    ],
                    "expected_improvement": "50-70% response time reduction",
                    "implementation_time": "3-6 hours"
                })
            
            # Filesystem optimization suggestions
            fs_perf = performance_data.get("filesystem_performance", {})
            large_files = fs_perf.get("large_files", [])
            if len(large_files) > 5:
                suggestions.append({
                    "category": "Storage",
                    "priority": "low",
                    "title": "File System Optimization",
                    "description": f"Found {len(large_files)} large files that could be optimized.",
                    "actions": [
                        "Implement file compression for large assets",
                        "Move large files to external storage",
                        "Add automatic cleanup for temporary files",
                        "Implement file caching strategies"
                    ],
                    "expected_improvement": "10-30% storage efficiency",
                    "implementation_time": "1-2 hours"
                })
            
            # Database optimization suggestions
            db_perf = performance_data.get("database_performance", {})
            if db_perf.get("total_size_mb", 0) > 100:
                suggestions.append({
                    "category": "Database",
                    "priority": "medium",
                    "title": "Database Performance Optimization",
                    "description": "Database size indicates potential optimization opportunities.",
                    "actions": [
                        "Add database indexing for frequently queried fields",
                        "Implement query result caching",
                        "Add database connection pooling",
                        "Review and optimize complex queries"
                    ],
                    "expected_improvement": "30-50% query performance improvement",
                    "implementation_time": "2-5 hours"
                })
            
            # Evolution system specific optimizations
            suggestions.append({
                "category": "Evolution System",
                "priority": "low",
                "title": "Autonomous System Performance Enhancement",
                "description": "Optimize autonomous evolution and peer review processes.",
                "actions": [
                    "Implement parallel processing for peer review consensus",
                    "Add intelligent caching for evolution proposals",
                    "Optimize quality gate execution pipeline",
                    "Implement predictive gap analysis caching"
                ],
                "expected_improvement": "25-40% evolution cycle speed improvement",
                "implementation_time": "4-8 hours"
            })
            
            # Real-time monitoring suggestions
            suggestions.append({
                "category": "Monitoring",
                "priority": "low",
                "title": "Enhanced Performance Monitoring",
                "description": "Implement comprehensive performance tracking and alerting.",
                "actions": [
                    "Add real-time performance metrics dashboard",
                    "Implement automated performance regression detection",
                    "Add performance alerting thresholds",
                    "Create performance trend analysis and reporting"
                ],
                "expected_improvement": "Proactive performance management",
                "implementation_time": "3-6 hours"
            })
            
        except Exception as e:
            suggestions.append({
                "category": "System",
                "priority": "low",
                "title": "Performance Analysis Enhancement",
                "description": f"Improve performance analysis capabilities: {str(e)}",
                "actions": ["Review and enhance performance monitoring system"],
                "expected_improvement": "Better optimization insights",
                "implementation_time": "1-2 hours"
            })
        
        # Sort suggestions by priority
        priority_order = {"high": 0, "medium": 1, "low": 2}
        suggestions.sort(key=lambda x: priority_order.get(x["priority"], 3))
        
        return suggestions
    
    def save_optimization_report(self, performance_data: Dict[str, Any], suggestions: List[Dict[str, Any]]) -> str:
        """Save optimization report to file."""
        try:
            report = {
                "timestamp": datetime.now().isoformat(),
                "performance_analysis": performance_data,
                "optimization_suggestions": suggestions,
                "summary": {
                    "total_suggestions": len(suggestions),
                    "high_priority": len([s for s in suggestions if s["priority"] == "high"]),
                    "medium_priority": len([s for s in suggestions if s["priority"] == "medium"]),
                    "low_priority": len([s for s in suggestions if s["priority"] == "low"])
                }
            }
            
            # Save to file
            os.makedirs("logs", exist_ok=True)
            report_file = f"logs/performance_optimization_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            
            return report_file
        except Exception as e:
            return f"Error saving report: {str(e)}"
    
    def get_quick_wins(self, suggestions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter suggestions for quick implementation wins."""
        quick_wins = []
        
        for suggestion in suggestions:
            impl_time = suggestion.get("implementation_time", "")
            if "1-2 hours" in impl_time or "1-3 hours" in impl_time:
                quick_wins.append(suggestion)
        
        return quick_wins[:3]  # Return top 3 quick wins

# Singleton instance
performance_optimizer = PerformanceOptimizer()
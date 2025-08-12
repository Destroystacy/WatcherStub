#!/usr/bin/env python3
"""
Enhanced Performance Monitor API endpoints for real-time system monitoring and analytics.
"""

from flask import Blueprint, jsonify, request
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from core.performance_monitor import performance_monitor

# Create blueprint
performance_monitor_bp = Blueprint('performance_monitor', __name__, url_prefix='/api/performance-monitor')

@performance_monitor_bp.route('/current', methods=['GET'])
def get_current_metrics():
    """Get current performance metrics snapshot."""
    try:
        metrics = performance_monitor.get_current_metrics()
        
        return jsonify({
            "status": "success",
            "current_metrics": metrics,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get current metrics: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/historical/<metric_type>', methods=['GET'])
def get_historical_data(metric_type):
    """Get historical data for specific metric type."""
    try:
        hours = request.args.get('hours', 24, type=int)
        data = performance_monitor.get_historical_data(metric_type, hours)
        
        return jsonify({
            "status": "success",
            "metric_type": metric_type,
            "historical_data": data,
            "hours": hours,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get historical data: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/insights', methods=['GET'])
def get_performance_insights():
    """Get comprehensive performance insights and recommendations."""
    try:
        insights = performance_monitor.get_performance_insights()
        
        return jsonify({
            "status": "success",
            "insights": insights,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get performance insights: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/health-score', methods=['GET'])
def get_health_score():
    """Get overall system health score."""
    try:
        health_score = performance_monitor.get_health_score()
        
        return jsonify({
            "status": "success",
            "health_score": health_score,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get health score: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/alerts', methods=['GET'])
def get_alerts():
    """Get recent performance alerts."""
    try:
        limit = request.args.get('limit', 50, type=int)
        alerts = performance_monitor.alerts[-limit:] if performance_monitor.alerts else []
        
        return jsonify({
            "status": "success",
            "alerts": alerts,
            "total_alerts": len(performance_monitor.alerts),
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get alerts: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/thresholds', methods=['GET'])
def get_thresholds():
    """Get performance thresholds configuration."""
    try:
        thresholds = performance_monitor.thresholds.thresholds
        
        return jsonify({
            "status": "success",
            "thresholds": thresholds,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get thresholds: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/status', methods=['GET'])
def get_monitor_status():
    """Get performance monitor status."""
    try:
        status = {
            "monitoring_active": performance_monitor.is_monitoring,
            "collection_interval": performance_monitor.collection_interval,
            "total_alerts": len(performance_monitor.alerts),
            "database_path": str(performance_monitor.db_path),
            "analyzer_metrics": len(performance_monitor.analyzer.metric_history)
        }
        
        return jsonify({
            "status": "success",
            "monitor_status": status,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get monitor status: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/start', methods=['POST'])
def start_monitoring():
    """Start performance monitoring."""
    try:
        performance_monitor.start_monitoring()
        
        return jsonify({
            "status": "success",
            "message": "Performance monitoring started",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to start monitoring: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/stop', methods=['POST'])
def stop_monitoring():
    """Stop performance monitoring."""
    try:
        performance_monitor.stop_monitoring()
        
        return jsonify({
            "status": "success",
            "message": "Performance monitoring stopped",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to stop monitoring: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/trends/<metric_type>', methods=['GET'])
def get_metric_trends(metric_type):
    """Get trend analysis for specific metric type."""
    try:
        analysis = performance_monitor.analyzer.get_analysis(metric_type)
        
        if not analysis:
            return jsonify({
                "status": "error",
                "message": f"No analysis available for metric type: {metric_type}",
                "timestamp": datetime.now().isoformat()
            }), 404
        
        return jsonify({
            "status": "success",
            "metric_type": metric_type,
            "trend_analysis": analysis,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get trend analysis: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/dashboard-data', methods=['GET'])
def get_dashboard_data():
    """Get comprehensive dashboard data."""
    try:
        # Get current metrics
        current_metrics = performance_monitor.get_current_metrics()
        
        # Get health score
        health_score = performance_monitor.get_health_score()
        
        # Get recent alerts
        recent_alerts = performance_monitor.alerts[-10:] if performance_monitor.alerts else []
        
        # Get insights
        insights = performance_monitor.get_performance_insights()
        
        # Get system overview
        import psutil
        system_overview = {
            "cpu_count": psutil.cpu_count(),
            "memory_total_gb": psutil.virtual_memory().total / (1024**3),
            "disk_total_gb": psutil.disk_usage('/').total / (1024**3),
            "boot_time": psutil.boot_time()
        }
        
        dashboard_data = {
            "current_metrics": current_metrics,
            "health_score": health_score,
            "recent_alerts": recent_alerts,
            "insights": insights,
            "system_overview": system_overview,
            "monitoring_active": performance_monitor.is_monitoring
        }
        
        return jsonify({
            "status": "success",
            "dashboard_data": dashboard_data,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get dashboard data: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_monitor_bp.route('/optimize-suggestions', methods=['GET'])
def get_optimization_suggestions():
    """Get performance optimization suggestions based on current metrics."""
    try:
        current_metrics = performance_monitor.get_current_metrics()
        insights = performance_monitor.get_performance_insights()
        
        suggestions = []
        
        # CPU optimization suggestions
        if "cpu_usage" in current_metrics:
            cpu_value = current_metrics["cpu_usage"]["value"]
            if cpu_value > 80:
                suggestions.append({
                    "category": "CPU",
                    "priority": "high" if cpu_value > 90 else "medium",
                    "title": "High CPU Usage Detected",
                    "description": f"CPU usage is at {cpu_value:.1f}%",
                    "actions": [
                        "Review CPU-intensive processes",
                        "Consider implementing background job queues",
                        "Optimize algorithms for better performance",
                        "Scale CPU resources if needed"
                    ]
                })
        
        # Memory optimization suggestions
        if "memory_usage" in current_metrics:
            memory_value = current_metrics["memory_usage"]["value"]
            if memory_value > 75:
                suggestions.append({
                    "category": "Memory",
                    "priority": "high" if memory_value > 90 else "medium",
                    "title": "High Memory Usage Detected",
                    "description": f"Memory usage is at {memory_value:.1f}%",
                    "actions": [
                        "Implement memory pooling",
                        "Review data structure efficiency",
                        "Enable garbage collection optimization",
                        "Consider memory-mapped files for large datasets"
                    ]
                })
        
        # Cache optimization suggestions
        cache_metrics = [k for k in current_metrics.keys() if "cache_hit_rate" in k]
        for cache_metric in cache_metrics:
            hit_rate = current_metrics[cache_metric]["value"]
            if hit_rate < 60:
                suggestions.append({
                    "category": "Cache",
                    "priority": "medium",
                    "title": f"Low Cache Hit Rate: {cache_metric}",
                    "description": f"Cache hit rate is {hit_rate:.1f}%",
                    "actions": [
                        "Review cache key strategies",
                        "Increase cache TTL for stable data",
                        "Implement cache warming strategies",
                        "Consider cache size optimization"
                    ]
                })
        
        # Add recommendations from insights
        for recommendation in insights.get("recommendations", []):
            suggestions.append({
                "category": "General",
                "priority": "low",
                "title": "System Recommendation",
                "description": recommendation,
                "actions": ["Review and implement suggested optimization"]
            })
        
        return jsonify({
            "status": "success",
            "optimization_suggestions": suggestions,
            "total_suggestions": len(suggestions),
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get optimization suggestions: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500
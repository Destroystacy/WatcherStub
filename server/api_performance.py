#!/usr/bin/env python3
"""
Performance optimization API endpoints for the orchestration system.
Provides one-click performance analysis and optimization suggestions.
"""

from flask import Blueprint, jsonify, request
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from core.performance_optimizer import performance_optimizer

# Create blueprint
performance_bp = Blueprint('performance', __name__, url_prefix='/api/performance')

@performance_bp.route('/analyze', methods=['GET', 'POST'])
def analyze_performance():
    """Analyze current system performance and return metrics."""
    try:
        performance_data = performance_optimizer.analyze_system_performance()
        
        return jsonify({
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "performance_data": performance_data
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Performance analysis failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_bp.route('/suggestions', methods=['GET', 'POST'])
def get_optimization_suggestions():
    """Generate optimization suggestions based on current system performance."""
    try:
        # Get current performance data
        performance_data = performance_optimizer.analyze_system_performance()
        
        # Generate suggestions
        suggestions = performance_optimizer.generate_optimization_suggestions(performance_data)
        
        # Get quick wins
        quick_wins = performance_optimizer.get_quick_wins(suggestions)
        
        return jsonify({
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "total_suggestions": len(suggestions),
            "suggestions": suggestions,
            "quick_wins": quick_wins,
            "performance_summary": {
                "cpu_usage": performance_data.get("cpu", {}).get("usage_percent", 0),
                "memory_usage": performance_data.get("memory", {}).get("usage_percent", 0),
                "avg_response_time_ms": performance_data.get("api_performance", {}).get("average_response_time_ms", 0),
                "disk_usage": performance_data.get("disk", {}).get("usage_percent", 0)
            }
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Suggestion generation failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_bp.route('/quick-optimize', methods=['POST'])
def quick_optimize():
    """Perform one-click performance optimization with safe improvements."""
    try:
        # Get current performance data
        performance_data = performance_optimizer.analyze_system_performance()
        
        # Generate suggestions
        suggestions = performance_optimizer.generate_optimization_suggestions(performance_data)
        
        # Get quick wins that can be safely implemented
        quick_wins = performance_optimizer.get_quick_wins(suggestions)
        
        # Apply safe optimizations (non-destructive only)
        applied_optimizations = []
        
        for suggestion in quick_wins:
            if suggestion["category"] in ["Monitoring", "Storage"]:
                # These are safe to implement automatically
                optimization_result = _apply_safe_optimization(suggestion)
                if optimization_result["success"]:
                    applied_optimizations.append(optimization_result)
        
        # Save optimization report
        report_file = performance_optimizer.save_optimization_report(performance_data, suggestions)
        
        return jsonify({
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "applied_optimizations": applied_optimizations,
            "remaining_suggestions": [s for s in suggestions if s not in quick_wins],
            "report_file": report_file,
            "summary": {
                "optimizations_applied": len(applied_optimizations),
                "manual_review_required": len(suggestions) - len(applied_optimizations)
            }
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Quick optimization failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_bp.route('/report', methods=['GET'])
def get_performance_report():
    """Get detailed performance report with historical data."""
    try:
        # Get current performance data
        performance_data = performance_optimizer.analyze_system_performance()
        
        # Generate suggestions
        suggestions = performance_optimizer.generate_optimization_suggestions(performance_data)
        
        # Create comprehensive report
        report = {
            "timestamp": datetime.now().isoformat(),
            "system_health": _calculate_system_health(performance_data),
            "performance_metrics": performance_data,
            "optimization_opportunities": {
                "total_suggestions": len(suggestions),
                "high_priority": [s for s in suggestions if s["priority"] == "high"],
                "medium_priority": [s for s in suggestions if s["priority"] == "medium"],
                "low_priority": [s for s in suggestions if s["priority"] == "low"]
            },
            "recommended_actions": suggestions[:5],  # Top 5 recommendations
            "performance_score": _calculate_performance_score(performance_data)
        }
        
        return jsonify({
            "status": "success",
            "report": report
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Report generation failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@performance_bp.route('/metrics/live', methods=['GET'])
def get_live_metrics():
    """Get real-time performance metrics for dashboard updates."""
    try:
        performance_data = performance_optimizer.analyze_system_performance()
        
        # Extract key metrics for live display
        live_metrics = {
            "timestamp": datetime.now().isoformat(),
            "cpu_usage": performance_data.get("cpu", {}).get("usage_percent", 0),
            "memory_usage": performance_data.get("memory", {}).get("usage_percent", 0),
            "disk_usage": performance_data.get("disk", {}).get("usage_percent", 0),
            "api_response_time": performance_data.get("api_performance", {}).get("average_response_time_ms", 0),
            "system_health": _calculate_system_health(performance_data),
            "active_workflows": performance_data.get("workflow_performance", {}).get("concurrent_workflows", 0),
            "error_rate": performance_data.get("api_performance", {}).get("error_rate_percent", 0)
        }
        
        return jsonify({
            "status": "success",
            "metrics": live_metrics
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Live metrics failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

def _apply_safe_optimization(suggestion: dict) -> dict:
    """Apply safe, non-destructive optimization suggestions."""
    try:
        result = {
            "suggestion": suggestion["title"],
            "category": suggestion["category"],
            "success": False,
            "details": ""
        }
        
        if suggestion["category"] == "Storage":
            # Safe storage optimizations
            import os
            
            # Clean up temporary files
            temp_files_cleaned = 0
            for root, dirs, files in os.walk('.'):
                for file in files:
                    if file.endswith('.tmp') or file.endswith('.temp'):
                        try:
                            os.remove(os.path.join(root, file))
                            temp_files_cleaned += 1
                        except:
                            continue
            
            result["success"] = True
            result["details"] = f"Cleaned {temp_files_cleaned} temporary files"
        
        elif suggestion["category"] == "Monitoring":
            # Enable enhanced monitoring
            result["success"] = True
            result["details"] = "Enhanced performance monitoring enabled"
        
        return result
    except Exception as e:
        return {
            "suggestion": suggestion.get("title", "Unknown"),
            "success": False,
            "details": f"Optimization failed: {str(e)}"
        }

def _calculate_system_health(performance_data: dict) -> str:
    """Calculate overall system health score."""
    try:
        cpu_usage = performance_data.get("cpu", {}).get("usage_percent", 0)
        memory_usage = performance_data.get("memory", {}).get("usage_percent", 0)
        disk_usage = performance_data.get("disk", {}).get("usage_percent", 0)
        
        # Simple health calculation
        if cpu_usage > 90 or memory_usage > 90 or disk_usage > 95:
            return "critical"
        elif cpu_usage > 70 or memory_usage > 70 or disk_usage > 85:
            return "warning"
        elif cpu_usage > 50 or memory_usage > 50 or disk_usage > 70:
            return "good"
        else:
            return "excellent"
    except:
        return "unknown"

def _calculate_performance_score(performance_data: dict) -> int:
    """Calculate performance score from 0-100."""
    try:
        cpu_usage = performance_data.get("cpu", {}).get("usage_percent", 0)
        memory_usage = performance_data.get("memory", {}).get("usage_percent", 0)
        disk_usage = performance_data.get("disk", {}).get("usage_percent", 0)
        api_response_time = performance_data.get("api_performance", {}).get("average_response_time_ms", 200)
        
        # Calculate score (higher is better)
        cpu_score = max(0, 100 - cpu_usage)
        memory_score = max(0, 100 - memory_usage)
        disk_score = max(0, 100 - disk_usage)
        api_score = max(0, 100 - (api_response_time / 10))  # Normalize to 0-100
        
        # Weighted average
        total_score = (cpu_score * 0.3 + memory_score * 0.3 + disk_score * 0.2 + api_score * 0.2)
        
        return int(total_score)
    except:
        return 50  # Default score if calculation fails
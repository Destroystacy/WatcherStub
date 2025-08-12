#!/usr/bin/env python3
"""
Validation Engine API endpoints for enhanced validation with retry logic and performance monitoring.
"""

from flask import Blueprint, jsonify, request
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from core.validation_engine import validation_engine

# Create blueprint
validation_engine_bp = Blueprint('validation_engine', __name__, url_prefix='/api/validation')

@validation_engine_bp.route('/validate', methods=['POST'])
def validate_data():
    """Enhanced validation endpoint with retry logic and intelligent caching."""
    try:
        data = request.get_json() or {}
        validation_type = data.get('validation_type', 'generic')
        validation_data = data.get('data', {})
        
        if not validation_data:
            return jsonify({
                "status": "error",
                "message": "No validation data provided",
                "timestamp": datetime.now().isoformat()
            }), 400
        
        # Perform validation with retry logic
        result = validation_engine.validate_with_retry(validation_data, validation_type)
        
        return jsonify({
            "status": "success",
            "validation_result": {
                "passed": result.passed,
                "score": result.score,
                "errors": result.errors,
                "warnings": result.warnings,
                "suggestions": result.suggestions,
                "execution_time_ms": result.execution_time_ms,
                "validation_type": result.validation_type,
                "confidence": result.confidence
            },
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Validation failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@validation_engine_bp.route('/pre-validate', methods=['POST'])
def pre_validate_data():
    """Lightweight pre-validation endpoint for quick checks."""
    try:
        data = request.get_json() or {}
        validation_type = data.get('validation_type', 'generic')
        validation_data = data.get('data', {})
        
        # Perform pre-validation
        result = validation_engine.pre_validate(validation_data, validation_type)
        
        return jsonify({
            "status": "success",
            "pre_validation_result": {
                "passed": result.passed,
                "score": result.score,
                "errors": result.errors,
                "warnings": result.warnings,
                "suggestions": result.suggestions,
                "execution_time_ms": result.execution_time_ms
            },
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Pre-validation failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@validation_engine_bp.route('/batch-validate', methods=['POST'])
def batch_validate():
    """Batch validation endpoint for validating multiple items."""
    try:
        data = request.get_json() or {}
        validation_requests = data.get('validation_requests', [])
        
        if not validation_requests:
            return jsonify({
                "status": "error",
                "message": "No validation requests provided",
                "timestamp": datetime.now().isoformat()
            }), 400
        
        results = []
        for i, request_data in enumerate(validation_requests):
            validation_type = request_data.get('validation_type', 'generic')
            validation_data = request_data.get('data', {})
            
            try:
                result = validation_engine.validate_with_retry(validation_data, validation_type)
                results.append({
                    "index": i,
                    "status": "success",
                    "result": {
                        "passed": result.passed,
                        "score": result.score,
                        "errors": result.errors,
                        "warnings": result.warnings,
                        "execution_time_ms": result.execution_time_ms
                    }
                })
            except Exception as e:
                results.append({
                    "index": i,
                    "status": "error",
                    "message": str(e)
                })
        
        return jsonify({
            "status": "success",
            "batch_results": results,
            "total_requests": len(validation_requests),
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Batch validation failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@validation_engine_bp.route('/performance-metrics', methods=['GET'])
def get_performance_metrics():
    """Get validation engine performance metrics."""
    try:
        metrics = validation_engine.get_performance_metrics()
        
        return jsonify({
            "status": "success",
            "performance_metrics": metrics,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get performance metrics: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@validation_engine_bp.route('/analytics', methods=['GET'])
def get_validation_analytics():
    """Get detailed validation analytics and insights."""
    try:
        analytics = validation_engine.get_validation_analytics()
        
        return jsonify({
            "status": "success",
            "validation_analytics": analytics,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get validation analytics: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@validation_engine_bp.route('/health', methods=['GET'])
def get_validation_health():
    """Get validation engine health status."""
    try:
        metrics = validation_engine.get_performance_metrics()
        analytics = validation_engine.get_validation_analytics()
        
        # Calculate health score
        success_rate = metrics.get("success_rate_percent", 0)
        cache_hit_rate = metrics.get("cache_hit_rate_percent", 0)
        
        if success_rate >= 90:
            health_status = "excellent"
        elif success_rate >= 75:
            health_status = "good"
        elif success_rate >= 50:
            health_status = "warning"
        else:
            health_status = "critical"
        
        health_score = (success_rate * 0.7) + (cache_hit_rate * 0.3)
        
        return jsonify({
            "status": "success",
            "health": {
                "status": health_status,
                "health_score": health_score,
                "success_rate_percent": success_rate,
                "cache_hit_rate_percent": cache_hit_rate,
                "total_validations": metrics.get("total_validations", 0),
                "retry_successes": metrics.get("retry_successes", 0)
            },
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Health check failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@validation_engine_bp.route('/rules', methods=['GET'])
def get_validation_rules():
    """Get current validation rules and configuration."""
    try:
        rules = validation_engine.validation_rules
        retry_strategies = validation_engine.retry_strategies
        
        return jsonify({
            "status": "success",
            "validation_rules": rules,
            "retry_strategies": retry_strategies,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get validation rules: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@validation_engine_bp.route('/clear-cache', methods=['POST'])
def clear_validation_cache():
    """Clear validation cache."""
    try:
        # Clear cache
        validation_engine.cache.cache.clear()
        
        return jsonify({
            "status": "success",
            "message": "Validation cache cleared successfully",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to clear cache: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@validation_engine_bp.route('/test-validation', methods=['POST'])
def test_validation():
    """Test validation with sample data."""
    try:
        # Test different validation types with sample data
        test_cases = [
            {
                "validation_type": "bundle_validation",
                "data": {
                    "id": "test-bundle-001",
                    "version": "1.0.0",
                    "type": "agent",
                    "manifest": {
                        "entry_point": "main.py",
                        "dependencies": []
                    }
                }
            },
            {
                "validation_type": "workflow_validation",
                "data": {
                    "name": "test-workflow",
                    "steps": [
                        {"action": "validate", "params": {}},
                        {"action": "execute", "params": {}}
                    ],
                    "trigger": "manual"
                }
            },
            {
                "validation_type": "governance_validation",
                "data": {
                    "workflow_type": "bundle_approval",
                    "reviewers": ["admin", "security"],
                    "signatures": ["admin", "security", "compliance"]
                }
            }
        ]
        
        results = []
        for test_case in test_cases:
            result = validation_engine.validate_with_retry(
                test_case["data"], 
                test_case["validation_type"]
            )
            results.append({
                "validation_type": test_case["validation_type"],
                "passed": result.passed,
                "score": result.score,
                "execution_time_ms": result.execution_time_ms
            })
        
        return jsonify({
            "status": "success",
            "test_results": results,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Validation test failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500
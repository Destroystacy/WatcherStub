#!/usr/bin/env python3
"""
Database Cache API endpoints for intelligent caching system management and monitoring.
"""

from flask import Blueprint, jsonify, request
from datetime import datetime
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from core.database_cache import database_cache

# Create blueprint
database_cache_bp = Blueprint('database_cache', __name__, url_prefix='/api/cache')

@database_cache_bp.route('/info', methods=['GET'])
def get_cache_info():
    """Get comprehensive cache information and statistics."""
    try:
        cache_info = database_cache.get_cache_info()
        
        return jsonify({
            "status": "success",
            "cache_info": cache_info,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get cache info: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/statistics', methods=['GET'])
def get_cache_statistics():
    """Get cache performance statistics."""
    try:
        stats = database_cache.stats.get_stats()
        
        return jsonify({
            "status": "success",
            "statistics": stats,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get cache statistics: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/set', methods=['POST'])
def set_cache_entry():
    """Manually set cache entry for testing purposes."""
    try:
        data = request.get_json() or {}
        query = data.get('query', '')
        value = data.get('value')
        params = tuple(data.get('params', []))
        ttl_seconds = data.get('ttl_seconds')
        tags = data.get('tags', [])
        
        if not query or value is None:
            return jsonify({
                "status": "error",
                "message": "Query and value are required",
                "timestamp": datetime.now().isoformat()
            }), 400
        
        success = database_cache.set(query, value, params, ttl_seconds, tags)
        
        return jsonify({
            "status": "success" if success else "error",
            "message": "Cache entry set successfully" if success else "Failed to set cache entry",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to set cache entry: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/get', methods=['POST'])
def get_cache_entry():
    """Get cache entry for testing purposes."""
    try:
        data = request.get_json() or {}
        query = data.get('query', '')
        params = tuple(data.get('params', []))
        
        if not query:
            return jsonify({
                "status": "error",
                "message": "Query is required",
                "timestamp": datetime.now().isoformat()
            }), 400
        
        value = database_cache.get(query, params)
        
        return jsonify({
            "status": "success",
            "cached": value is not None,
            "value": value,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to get cache entry: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/invalidate', methods=['POST'])
def invalidate_cache():
    """Invalidate cache entries by pattern or tags."""
    try:
        data = request.get_json() or {}
        pattern = data.get('pattern')
        tags = data.get('tags', [])
        
        if not pattern and not tags:
            return jsonify({
                "status": "error",
                "message": "Pattern or tags must be provided",
                "timestamp": datetime.now().isoformat()
            }), 400
        
        database_cache.invalidate(pattern, tags)
        
        return jsonify({
            "status": "success",
            "message": "Cache invalidated successfully",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to invalidate cache: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/clear', methods=['POST'])
def clear_cache():
    """Clear all cache entries."""
    try:
        database_cache.clear()
        
        return jsonify({
            "status": "success",
            "message": "Cache cleared successfully",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to clear cache: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/warm-up', methods=['POST'])
def warm_up_cache():
    """Warm up cache with predefined queries."""
    try:
        # Warm up with common queries
        common_queries = [
            ("SELECT * FROM status WHERE active = 1", ()),
            ("SELECT count(*) FROM modules", ()),
            ("SELECT * FROM recent_executions LIMIT 10", ()),
            ("SELECT health_status FROM system_health", ())
        ]
        
        database_cache.warm_up(common_queries)
        
        return jsonify({
            "status": "success",
            "message": f"Cache warmed up with {len(common_queries)} queries",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to warm up cache: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/prefetch', methods=['POST'])
def prefetch_cache():
    """Trigger intelligent prefetching for related cache entries."""
    try:
        data = request.get_json() or {}
        query = data.get('query', '')
        params = tuple(data.get('params', []))
        
        if not query:
            return jsonify({
                "status": "error",
                "message": "Query is required for prefetching",
                "timestamp": datetime.now().isoformat()
            }), 400
        
        database_cache.prefetch(query, params)
        
        return jsonify({
            "status": "success",
            "message": "Prefetching triggered successfully",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to trigger prefetching: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/health', methods=['GET'])
def get_cache_health():
    """Get cache system health status."""
    try:
        cache_info = database_cache.get_cache_info()
        stats = cache_info["statistics"]
        
        # Calculate health score
        hit_rate = stats.get("hit_rate_percent", 0)
        memory_util = cache_info["memory_cache"].get("utilization_percent", 0)
        disk_util = cache_info["disk_cache"].get("utilization_percent", 0)
        
        # Health scoring logic
        if hit_rate >= 80 and memory_util < 90 and disk_util < 90:
            health_status = "excellent"
            health_score = 95
        elif hit_rate >= 60 and memory_util < 95 and disk_util < 95:
            health_status = "good"
            health_score = 80
        elif hit_rate >= 40:
            health_status = "warning"
            health_score = 60
        else:
            health_status = "critical"
            health_score = 30
        
        return jsonify({
            "status": "success",
            "health": {
                "status": health_status,
                "health_score": health_score,
                "hit_rate_percent": hit_rate,
                "memory_utilization_percent": memory_util,
                "disk_utilization_percent": disk_util,
                "total_requests": stats.get("total_requests", 0),
                "cache_efficiency": "high" if hit_rate >= 70 else "medium" if hit_rate >= 40 else "low"
            },
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Health check failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/optimize', methods=['POST'])
def optimize_cache():
    """Perform cache optimization operations."""
    try:
        # Trigger cleanup and optimization
        database_cache._cleanup_expired_entries()
        database_cache._cleanup_disk_cache()
        
        # Get updated cache info
        cache_info = database_cache.get_cache_info()
        
        return jsonify({
            "status": "success",
            "message": "Cache optimization completed",
            "cache_info": cache_info,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Cache optimization failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500

@database_cache_bp.route('/test', methods=['POST'])
def test_cache_performance():
    """Test cache performance with sample operations."""
    try:
        import time
        import random
        
        test_results = {
            "set_operations": [],
            "get_operations": [],
            "cache_hits": 0,
            "cache_misses": 0
        }
        
        # Test set operations
        for i in range(10):
            start_time = time.time()
            test_key = f"test_query_{i}"
            test_value = {"data": f"test_data_{i}", "timestamp": time.time()}
            
            success = database_cache.set(test_key, test_value, (), 300, ["test"])
            end_time = time.time()
            
            test_results["set_operations"].append({
                "operation": f"set_{i}",
                "success": success,
                "duration_ms": (end_time - start_time) * 1000
            })
        
        # Test get operations (including cache hits)
        for i in range(15):
            start_time = time.time()
            # Mix of existing and non-existing keys
            test_key = f"test_query_{random.randint(0, 12)}"
            
            value = database_cache.get(test_key, ())
            end_time = time.time()
            
            if value is not None:
                test_results["cache_hits"] += 1
            else:
                test_results["cache_misses"] += 1
            
            test_results["get_operations"].append({
                "operation": f"get_{i}",
                "cache_hit": value is not None,
                "duration_ms": (end_time - start_time) * 1000
            })
        
        # Calculate performance metrics
        avg_set_time = sum(op["duration_ms"] for op in test_results["set_operations"]) / len(test_results["set_operations"])
        avg_get_time = sum(op["duration_ms"] for op in test_results["get_operations"]) / len(test_results["get_operations"])
        hit_rate = (test_results["cache_hits"] / len(test_results["get_operations"])) * 100
        
        return jsonify({
            "status": "success",
            "test_results": test_results,
            "performance_metrics": {
                "average_set_time_ms": avg_set_time,
                "average_get_time_ms": avg_get_time,
                "cache_hit_rate_percent": hit_rate
            },
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Cache performance test failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 500
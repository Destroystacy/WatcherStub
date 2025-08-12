#!/usr/bin/env python3
"""
Simple test script for system improvements without external dependencies.
"""

import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:5000"

def test_validation_improvements():
    """Test enhanced validation engine."""
    print("Testing Validation Engine Improvements...")
    
    # Test validation health
    try:
        response = requests.get(f"{BASE_URL}/api/validation/health")
        if response.status_code == 200:
            health = response.json()["health"]
            print(f"  ✓ Validation Health: {health['status']} (Score: {health['health_score']:.1f})")
        else:
            print(f"  ✗ Validation health check failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Validation health check error: {e}")
    
    # Test validation with good data
    try:
        validation_data = {
            "validation_type": "bundle_validation",
            "data": {
                "id": "test-bundle-003",
                "version": "1.0.0",
                "type": "agent",
                "manifest": {"entry_point": "main.py"},
                "description": "Test bundle"
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/api/validation/validate",
            json=validation_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()["validation_result"]
            print(f"  ✓ Bundle Validation: {'PASSED' if result['passed'] else 'FAILED'} (Score: {result['score']:.1f})")
        else:
            print(f"  ✗ Bundle validation failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Bundle validation error: {e}")
    
    # Test validation performance metrics
    try:
        response = requests.get(f"{BASE_URL}/api/validation/performance-metrics")
        if response.status_code == 200:
            metrics = response.json()["performance_metrics"]
            print(f"  ✓ Performance Metrics: {metrics['total_validations']} validations, {metrics['success_rate_percent']:.1f}% success rate")
        else:
            print(f"  ✗ Performance metrics failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Performance metrics error: {e}")

def test_database_cache_improvements():
    """Test enhanced database cache."""
    print("\nTesting Database Cache Improvements...")
    
    # Test cache set operation
    try:
        cache_data = {
            "query": "SELECT * FROM test_performance WHERE id = ?",
            "value": {"id": 1, "name": "performance_test", "timestamp": time.time()},
            "params": [1],
            "ttl_seconds": 300
        }
        
        response = requests.post(
            f"{BASE_URL}/api/cache/set",
            json=cache_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            print(f"  ✓ Cache Set Operation: SUCCESS")
        else:
            print(f"  ✗ Cache set failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Cache set error: {e}")
    
    # Test cache get operation
    try:
        get_data = {
            "query": "SELECT * FROM test_performance WHERE id = ?",
            "params": [1]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/cache/get",
            json=get_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            cache_hit = result.get("cached", False)
            print(f"  ✓ Cache Get Operation: {'HIT' if cache_hit else 'MISS'}")
        else:
            print(f"  ✗ Cache get failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Cache get error: {e}")
    
    # Test cache performance
    try:
        response = requests.post(f"{BASE_URL}/api/cache/test")
        if response.status_code == 200:
            result = response.json()
            hit_rate = result["performance_metrics"]["cache_hit_rate_percent"]
            print(f"  ✓ Cache Performance Test: {hit_rate:.1f}% hit rate")
        else:
            print(f"  ✗ Cache performance test failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Cache performance test error: {e}")

def test_performance_monitor_improvements():
    """Test enhanced performance monitoring."""
    print("\nTesting Performance Monitor Improvements...")
    
    # Test monitor status
    try:
        response = requests.get(f"{BASE_URL}/api/performance-monitor/status")
        if response.status_code == 200:
            status = response.json()["monitor_status"]
            print(f"  ✓ Monitor Status: {'ACTIVE' if status['monitoring_active'] else 'INACTIVE'}")
        else:
            print(f"  ✗ Monitor status failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Monitor status error: {e}")
    
    # Test current metrics
    try:
        response = requests.get(f"{BASE_URL}/api/performance-monitor/current")
        if response.status_code == 200:
            metrics = response.json()["current_metrics"]
            cpu_usage = metrics.get("cpu_usage", {}).get("value", "N/A")
            memory_usage = metrics.get("memory_usage", {}).get("value", "N/A")
            print(f"  ✓ Current Metrics: CPU {cpu_usage}%, Memory {memory_usage}%")
        else:
            print(f"  ✗ Current metrics failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Current metrics error: {e}")
    
    # Test health score
    try:
        response = requests.get(f"{BASE_URL}/api/performance-monitor/health-score")
        if response.status_code == 200:
            health = response.json()["health_score"]
            print(f"  ✓ Health Score: {health['overall_score']:.1f} ({health['status'].upper()})")
        else:
            print(f"  ✗ Health score failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Health score error: {e}")

def test_system_integration():
    """Test integration between improved systems."""
    print("\nTesting System Integration...")
    
    # Test comprehensive dashboard data
    try:
        response = requests.get(f"{BASE_URL}/api/performance-monitor/dashboard-data")
        if response.status_code == 200:
            dashboard = response.json()["dashboard_data"]
            print(f"  ✓ Dashboard Integration: {len(dashboard)} data sections available")
            print(f"    - System Overview: {'✓' if 'system_overview' in dashboard else '✗'}")
            print(f"    - Current Metrics: {'✓' if 'current_metrics' in dashboard else '✗'}")
            print(f"    - Health Score: {'✓' if 'health_score' in dashboard else '✗'}")
        else:
            print(f"  ✗ Dashboard data failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Dashboard data error: {e}")
    
    # Test optimization suggestions
    try:
        response = requests.get(f"{BASE_URL}/api/performance-monitor/optimize-suggestions")
        if response.status_code == 200:
            suggestions = response.json()
            count = suggestions["total_suggestions"]
            print(f"  ✓ Optimization Suggestions: {count} recommendations available")
        else:
            print(f"  ✗ Optimization suggestions failed: {response.status_code}")
    except Exception as e:
        print(f"  ✗ Optimization suggestions error: {e}")

def run_validation_load_test():
    """Run a simple load test to check validation improvements."""
    print("\nRunning Validation Load Test...")
    
    start_time = time.time()
    successes = 0
    failures = 0
    
    # Run 10 validation requests
    for i in range(10):
        try:
            validation_data = {
                "validation_type": "workflow_validation",
                "data": {
                    "name": f"load-test-workflow-{i}",
                    "steps": [{"action": "test", "params": {"id": i}}],
                    "trigger": "automatic"
                }
            }
            
            response = requests.post(
                f"{BASE_URL}/api/validation/validate",
                json=validation_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200 and response.json()["validation_result"]["passed"]:
                successes += 1
            else:
                failures += 1
        except Exception:
            failures += 1
    
    end_time = time.time()
    total_time = end_time - start_time
    
    print(f"  ✓ Load Test Results:")
    print(f"    - Total Requests: 10")
    print(f"    - Successes: {successes}")
    print(f"    - Failures: {failures}")
    print(f"    - Success Rate: {(successes/10)*100:.1f}%")
    print(f"    - Total Time: {total_time:.2f}s")
    print(f"    - Average Response Time: {(total_time/10)*1000:.1f}ms")

def main():
    """Run all improvement tests."""
    print("=" * 60)
    print("SYSTEM IMPROVEMENT VERIFICATION")
    print("=" * 60)
    print(f"Testing started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Target system: {BASE_URL}")
    
    # Wait for system to be ready
    print("\nWaiting for system to stabilize...")
    time.sleep(3)
    
    # Run all tests
    test_validation_improvements()
    test_database_cache_improvements()
    test_performance_monitor_improvements()
    test_system_integration()
    run_validation_load_test()
    
    print("\n" + "=" * 60)
    print("VERIFICATION COMPLETE")
    print("=" * 60)
    
    # Final system status check
    try:
        # Get validation metrics
        val_response = requests.get(f"{BASE_URL}/api/validation/performance-metrics")
        val_data = val_response.json()["performance_metrics"]
        
        # Get cache info
        cache_response = requests.get(f"{BASE_URL}/api/cache/statistics")
        
        # Get performance health
        perf_response = requests.get(f"{BASE_URL}/api/performance-monitor/health-score")
        perf_data = perf_response.json()["health_score"]
        
        print(f"\nFINAL SYSTEM STATUS:")
        print(f"- Validation Engine: {val_data['total_validations']} validations, {val_data['success_rate_percent']:.1f}% success")
        print(f"- Database Cache: {cache_response.status_code == 200 and 'Operational' or 'Error'}")
        print(f"- Performance Monitor: {perf_data['status'].title()} ({perf_data['overall_score']:.1f}/100)")
        
        # Calculate improvement impact
        original_failure_rate = 50.0  # From status.json
        current_success_rate = val_data['success_rate_percent']
        
        if current_success_rate > 0:
            improvement = current_success_rate - (100 - original_failure_rate)
            print(f"- Validation Improvement: {improvement:+.1f}% from baseline")
        
    except Exception as e:
        print(f"Final status check error: {e}")

if __name__ == "__main__":
    main()
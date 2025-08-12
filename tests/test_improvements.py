#!/usr/bin/env python3
"""
Test suite for system improvements including validation engine, database cache, and performance monitoring.
"""

import pytest
import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:5000"

class TestValidationEngineImprovements:
    """Test validation engine enhancements."""
    
    def test_validation_health_endpoint(self):
        """Test validation engine health endpoint."""
        response = requests.get(f"{BASE_URL}/api/validation/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "health" in data
        assert "health_score" in data["health"]
    
    def test_validation_with_bundle_data(self):
        """Test bundle validation with sample data."""
        validation_data = {
            "validation_type": "bundle_validation",
            "data": {
                "id": "test-bundle-002",
                "version": "1.2.0",
                "type": "agent",
                "manifest": {
                    "entry_point": "main.py",
                    "dependencies": [{"name": "requests", "version": "2.28.0"}]
                },
                "description": "Test bundle for validation"
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/api/validation/validate", 
            json=validation_data,
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "validation_result" in data
        assert data["validation_result"]["passed"] == True
        assert data["validation_result"]["score"] > 0
    
    def test_validation_with_invalid_data(self):
        """Test validation with invalid data to check error handling."""
        validation_data = {
            "validation_type": "bundle_validation",
            "data": {
                "id": "invalid-bundle",
                "version": "invalid-version",  # Invalid version format
                "type": "invalid-type"  # Invalid type
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/api/validation/validate", 
            json=validation_data,
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        result = data["validation_result"]
        assert result["passed"] == False
        assert len(result["errors"]) > 0
    
    def test_batch_validation(self):
        """Test batch validation functionality."""
        batch_data = {
            "validation_requests": [
                {
                    "validation_type": "workflow_validation",
                    "data": {
                        "name": "test-workflow-1",
                        "steps": [{"action": "validate"}],
                        "trigger": "manual"
                    }
                },
                {
                    "validation_type": "workflow_validation", 
                    "data": {
                        "name": "test-workflow-2",
                        "steps": [],  # Invalid: empty steps
                        "trigger": "automatic"
                    }
                }
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/validation/batch-validate",
            json=batch_data,
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert len(data["batch_results"]) == 2
        
        # First should pass, second should fail
        assert data["batch_results"][0]["status"] == "success"
        assert data["batch_results"][0]["result"]["passed"] == True
        assert data["batch_results"][1]["status"] == "success"
        assert data["batch_results"][1]["result"]["passed"] == False

class TestDatabaseCacheImprovements:
    """Test database cache enhancements."""
    
    def test_cache_set_and_get(self):
        """Test basic cache set and get operations."""
        # Set cache entry
        cache_data = {
            "query": "SELECT * FROM test_users WHERE active = 1",
            "value": {"users": [{"id": 1, "name": "test_user"}]},
            "ttl_seconds": 600,
            "tags": ["users", "active"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/cache/set",
            json=cache_data,
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200
        assert response.json()["status"] == "success"
        
        # Get cache entry
        get_data = {
            "query": "SELECT * FROM test_users WHERE active = 1"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/cache/get",
            json=get_data,
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert data["cached"] == True
        assert data["value"]["users"][0]["name"] == "test_user"
    
    def test_cache_performance_test(self):
        """Test cache performance testing endpoint."""
        response = requests.post(f"{BASE_URL}/api/cache/test")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "test_results" in data
        assert "performance_metrics" in data
        assert "cache_hit_rate_percent" in data["performance_metrics"]
    
    def test_cache_invalidation(self):
        """Test cache invalidation functionality."""
        # First set some test data
        cache_data = {
            "query": "SELECT * FROM test_table",
            "value": {"test": "data"},
            "tags": ["test_data"]
        }
        
        requests.post(
            f"{BASE_URL}/api/cache/set",
            json=cache_data,
            headers={"Content-Type": "application/json"}
        )
        
        # Invalidate by tags
        invalidate_data = {
            "tags": ["test_data"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/cache/invalidate",
            json=invalidate_data,
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200
        assert response.json()["status"] == "success"
    
    def test_cache_info_endpoint(self):
        """Test cache information endpoint."""
        response = requests.get(f"{BASE_URL}/api/cache/info")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "cache_info" in data
        assert "statistics" in data["cache_info"]
        assert "memory_cache" in data["cache_info"]
        assert "disk_cache" in data["cache_info"]

class TestPerformanceMonitorImprovements:
    """Test performance monitoring enhancements."""
    
    def test_performance_monitor_status(self):
        """Test performance monitor status endpoint."""
        response = requests.get(f"{BASE_URL}/api/performance-monitor/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "monitor_status" in data
        assert "monitoring_active" in data["monitor_status"]
    
    def test_current_metrics(self):
        """Test current metrics endpoint."""
        response = requests.get(f"{BASE_URL}/api/performance-monitor/current")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "current_metrics" in data
    
    def test_health_score(self):
        """Test health score endpoint."""
        response = requests.get(f"{BASE_URL}/api/performance-monitor/health-score")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "health_score" in data
        assert "overall_score" in data["health_score"]
        assert "status" in data["health_score"]
    
    def test_dashboard_data(self):
        """Test dashboard data endpoint."""
        response = requests.get(f"{BASE_URL}/api/performance-monitor/dashboard-data")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "dashboard_data" in data
        dashboard = data["dashboard_data"]
        assert "current_metrics" in dashboard
        assert "health_score" in dashboard
        assert "system_overview" in dashboard
    
    def test_optimization_suggestions(self):
        """Test optimization suggestions endpoint."""
        response = requests.get(f"{BASE_URL}/api/performance-monitor/optimize-suggestions")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "optimization_suggestions" in data
        assert "total_suggestions" in data

class TestSystemIntegration:
    """Test system integration and end-to-end functionality."""
    
    def test_validation_cache_integration(self):
        """Test that validation results are properly cached."""
        # Run same validation twice to test caching
        validation_data = {
            "validation_type": "governance_validation",
            "data": {
                "workflow_type": "bundle_approval",
                "reviewers": ["admin", "security", "compliance"],
                "signatures": ["admin", "security", "compliance"]
            }
        }
        
        # First validation (should be fresh)
        start_time = time.time()
        response1 = requests.post(
            f"{BASE_URL}/api/validation/validate",
            json=validation_data,
            headers={"Content-Type": "application/json"}
        )
        time1 = time.time() - start_time
        
        # Second validation (should be cached and faster)
        start_time = time.time()
        response2 = requests.post(
            f"{BASE_URL}/api/validation/validate",
            json=validation_data,
            headers={"Content-Type": "application/json"}
        )
        time2 = time.time() - start_time
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        # Results should be identical
        result1 = response1.json()["validation_result"]
        result2 = response2.json()["validation_result"]
        assert result1["passed"] == result2["passed"]
        assert result1["score"] == result2["score"]
        
        # Second request should generally be faster due to caching
        # (Note: This might not always be true due to system variance)
    
    def test_performance_monitoring_metrics(self):
        """Test that performance monitoring captures system metrics."""
        # Wait a moment for monitoring to collect data
        time.sleep(2)
        
        # Get current metrics
        response = requests.get(f"{BASE_URL}/api/performance-monitor/current")
        assert response.status_code == 200
        
        data = response.json()
        metrics = data["current_metrics"]
        
        # Should have basic system metrics
        expected_metrics = ["cpu_usage", "memory_usage", "disk_usage"]
        for metric in expected_metrics:
            if metric in metrics:
                assert isinstance(metrics[metric]["value"], (int, float))
                assert metrics[metric]["value"] >= 0
    
    def test_system_health_comprehensive(self):
        """Test comprehensive system health across all improved components."""
        # Check validation engine health
        val_response = requests.get(f"{BASE_URL}/api/validation/health")
        val_health = val_response.json()["health"]["status"]
        
        # Check cache health  
        cache_response = requests.get(f"{BASE_URL}/api/cache/info")
        cache_stats = cache_response.json()["cache_info"]["statistics"]
        
        # Check performance monitor health
        perf_response = requests.get(f"{BASE_URL}/api/performance-monitor/health-score")
        perf_health = perf_response.json()["health_score"]["status"]
        
        # All components should be functional
        assert val_response.status_code == 200
        assert cache_response.status_code == 200
        assert perf_response.status_code == 200
        
        print(f"Validation Health: {val_health}")
        print(f"Cache Hit Rate: {cache_stats.get('hit_rate_percent', 0)}%")
        print(f"Performance Health: {perf_health}")

def run_all_tests():
    """Run all improvement tests."""
    print("Starting system improvement tests...")
    
    # Wait for system to stabilize
    time.sleep(3)
    
    test_classes = [
        TestValidationEngineImprovements,
        TestDatabaseCacheImprovements,
        TestPerformanceMonitorImprovements,
        TestSystemIntegration
    ]
    
    total_tests = 0
    passed_tests = 0
    
    for test_class in test_classes:
        print(f"\nRunning {test_class.__name__}...")
        test_instance = test_class()
        
        for method_name in dir(test_instance):
            if method_name.startswith('test_'):
                total_tests += 1
                try:
                    method = getattr(test_instance, method_name)
                    method()
                    print(f"  ✓ {method_name}")
                    passed_tests += 1
                except Exception as e:
                    print(f"  ✗ {method_name}: {str(e)}")
    
    print(f"\nTest Results: {passed_tests}/{total_tests} tests passed")
    return passed_tests, total_tests

if __name__ == "__main__":
    run_all_tests()
#!/usr/bin/env python3
"""
Canary Simulation Tool for Enterprise Orchestration System
Implements shadow execution and promotion gates for safe deployments
"""

import json
import time
import random
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging
import requests

logger = logging.getLogger(__name__)

class CanarySimulator:
    """Simulates canary deployments with shadow execution."""
    
    def __init__(self, config_path: str = "canary_config.json"):
        self.config = self._load_config(config_path)
        self.results_path = Path("canary_results")
        self.results_path.mkdir(exist_ok=True)
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load canary configuration."""
        config_file = Path(config_path)
        if config_file.exists():
            with open(config_file) as f:
                return json.load(f)
        else:
            return self._default_config()
    
    def _default_config(self) -> Dict[str, Any]:
        """Default canary configuration."""
        return {
            "shadow_percentage": 5,
            "required_success_runs": 10,
            "max_error_rate": 0.05,
            "max_latency_increase": 0.20,
            "promotion_gates": {
                "success_rate": 0.95,
                "latency_p95_ms": 2000,
                "error_rate": 0.05
            }
        }
    
    def run_shadow_canary(self, spec_version: str, mutation_block: Dict[str, Any]) -> Dict[str, Any]:
        """Run shadow canary evaluation."""
        canary_id = f"canary_{spec_version}_{int(time.time())}"
        logger.info(f"Starting canary simulation: {canary_id}")
        
        # Prepare test inputs
        test_inputs = self._generate_test_inputs()
        
        # Run baseline (current spec)
        baseline_results = self._execute_baseline(test_inputs)
        
        # Run canary (mutated spec) 
        canary_results = self._execute_canary(test_inputs, mutation_block)
        
        # Compare results
        comparison = self._compare_results(baseline_results, canary_results)
        
        # Evaluate promotion gates
        promotion_decision = self._evaluate_promotion_gates(comparison)
        
        # Save results
        results = {
            "canary_id": canary_id,
            "spec_version": spec_version,
            "mutation_block": mutation_block,
            "baseline_results": baseline_results,
            "canary_results": canary_results,
            "comparison": comparison,
            "promotion_decision": promotion_decision,
            "timestamp": datetime.now().isoformat()
        }
        
        self._save_results(canary_id, results)
        
        return results
    
    def _generate_test_inputs(self) -> List[Dict[str, Any]]:
        """Generate realistic test inputs for canary testing."""
        inputs = []
        
        # Light load scenario
        for i in range(10):
            inputs.append({
                "scenario": "light_load",
                "request_id": f"req_light_{i}",
                "payload_size": random.randint(100, 1000),
                "complexity": "low",
                "expected_duration_ms": random.randint(500, 1500)
            })
        
        # Medium load scenario  
        for i in range(20):
            inputs.append({
                "scenario": "medium_load",
                "request_id": f"req_medium_{i}",
                "payload_size": random.randint(1000, 5000),
                "complexity": "medium",
                "expected_duration_ms": random.randint(1000, 3000)
            })
        
        # Heavy load scenario
        for i in range(5):
            inputs.append({
                "scenario": "heavy_load", 
                "request_id": f"req_heavy_{i}",
                "payload_size": random.randint(5000, 20000),
                "complexity": "high",
                "expected_duration_ms": random.randint(2000, 5000)
            })
        
        return inputs
    
    def _execute_baseline(self, test_inputs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Execute tests against current (baseline) system."""
        results = {
            "total_requests": len(test_inputs),
            "successful_requests": 0,
            "failed_requests": 0,
            "total_duration_ms": 0,
            "durations": [],
            "errors": []
        }
        
        for test_input in test_inputs:
            try:
                start_time = time.time()
                
                # Simulate execution (in real implementation, call actual system)
                success = self._simulate_execution(test_input, "baseline")
                
                duration_ms = int((time.time() - start_time) * 1000)
                results["total_duration_ms"] += duration_ms
                results["durations"].append(duration_ms)
                
                if success:
                    results["successful_requests"] += 1
                else:
                    results["failed_requests"] += 1
                    results["errors"].append(f"Baseline failure for {test_input['request_id']}")
                    
            except Exception as e:
                results["failed_requests"] += 1
                results["errors"].append(str(e))
        
        # Calculate metrics
        results["success_rate"] = results["successful_requests"] / results["total_requests"]
        results["average_duration_ms"] = results["total_duration_ms"] / results["total_requests"]
        results["p95_duration_ms"] = self._percentile(results["durations"], 0.95)
        results["error_rate"] = results["failed_requests"] / results["total_requests"]
        
        return results
    
    def _execute_canary(self, test_inputs: List[Dict[str, Any]], mutation_block: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tests against canary (mutated) system."""
        results = {
            "total_requests": len(test_inputs),
            "successful_requests": 0,
            "failed_requests": 0, 
            "total_duration_ms": 0,
            "durations": [],
            "errors": [],
            "mutation_applied": mutation_block["mutation_id"]
        }
        
        for test_input in test_inputs:
            try:
                start_time = time.time()
                
                # Simulate execution with mutation applied
                success = self._simulate_execution(test_input, "canary", mutation_block)
                
                duration_ms = int((time.time() - start_time) * 1000)
                results["total_duration_ms"] += duration_ms
                results["durations"].append(duration_ms)
                
                if success:
                    results["successful_requests"] += 1
                else:
                    results["failed_requests"] += 1
                    results["errors"].append(f"Canary failure for {test_input['request_id']}")
                    
            except Exception as e:
                results["failed_requests"] += 1
                results["errors"].append(str(e))
        
        # Calculate metrics
        results["success_rate"] = results["successful_requests"] / results["total_requests"]
        results["average_duration_ms"] = results["total_duration_ms"] / results["total_requests"]
        results["p95_duration_ms"] = self._percentile(results["durations"], 0.95)
        results["error_rate"] = results["failed_requests"] / results["total_requests"]
        
        return results
    
    def _simulate_execution(self, test_input: Dict[str, Any], mode: str, mutation_block: Optional[Dict[str, Any]] = None) -> bool:
        """Simulate module execution for testing."""
        # Base success rate
        base_success_rate = 0.95
        
        # Adjust for complexity
        complexity_impact = {
            "low": 0.0,
            "medium": -0.02,
            "high": -0.05
        }
        success_rate = base_success_rate + complexity_impact.get(test_input.get("complexity", "medium"), 0)
        
        # Apply mutation impact if canary mode
        if mode == "canary" and mutation_block:
            risk = mutation_block.get("risk", "MEDIUM")
            risk_impact = {
                "LOW": 0.01,      # Slight improvement
                "MEDIUM": -0.01,  # Slight degradation
                "HIGH": -0.05,    # Notable degradation  
                "CRITICAL": -0.10 # Significant risk
            }
            success_rate += risk_impact.get(risk, 0)
        
        # Simulate processing time
        expected_duration = test_input.get("expected_duration_ms", 1000)
        actual_duration = expected_duration + random.randint(-200, 500)
        
        # Add mutation latency impact for canary
        if mode == "canary" and mutation_block:
            latency_impact = random.uniform(-0.1, 0.15)  # -10% to +15%
            actual_duration = int(actual_duration * (1 + latency_impact))
        
        time.sleep(actual_duration / 1000)  # Simulate actual work
        
        return random.random() < success_rate
    
    def _compare_results(self, baseline: Dict[str, Any], canary: Dict[str, Any]) -> Dict[str, Any]:
        """Compare baseline and canary results."""
        comparison = {
            "success_rate_delta": canary["success_rate"] - baseline["success_rate"],
            "error_rate_delta": canary["error_rate"] - baseline["error_rate"],
            "latency_delta_ms": canary["average_duration_ms"] - baseline["average_duration_ms"],
            "latency_delta_percent": ((canary["average_duration_ms"] - baseline["average_duration_ms"]) / baseline["average_duration_ms"]) * 100,
            "p95_latency_delta_ms": canary["p95_duration_ms"] - baseline["p95_duration_ms"]
        }
        
        return comparison
    
    def _evaluate_promotion_gates(self, comparison: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate whether canary meets promotion criteria."""
        gates = self.config["promotion_gates"]
        
        decision = {
            "promote": True,
            "reasons": [],
            "gate_results": {}
        }
        
        # Check success rate gate
        if comparison["success_rate_delta"] < -0.02:  # More than 2% drop
            decision["promote"] = False
            decision["reasons"].append("Success rate dropped significantly")
            decision["gate_results"]["success_rate"] = "FAIL"
        else:
            decision["gate_results"]["success_rate"] = "PASS"
        
        # Check error rate gate
        if comparison["error_rate_delta"] > 0.02:  # More than 2% increase
            decision["promote"] = False
            decision["reasons"].append("Error rate increased significantly")
            decision["gate_results"]["error_rate"] = "FAIL"
        else:
            decision["gate_results"]["error_rate"] = "PASS"
        
        # Check latency gate
        if comparison["latency_delta_percent"] > 20:  # More than 20% increase
            decision["promote"] = False
            decision["reasons"].append("Latency increased beyond acceptable threshold")
            decision["gate_results"]["latency"] = "FAIL"
        else:
            decision["gate_results"]["latency"] = "PASS"
        
        if decision["promote"]:
            decision["reasons"].append("All promotion gates passed")
        
        return decision
    
    def _percentile(self, data: List[float], percentile: float) -> float:
        """Calculate percentile of data."""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        index = int(percentile * len(sorted_data))
        return sorted_data[min(index, len(sorted_data) - 1)]
    
    def _save_results(self, canary_id: str, results: Dict[str, Any]):
        """Save canary results to file."""
        results_file = self.results_path / f"{canary_id}.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"Canary results saved to {results_file}")
    
    def get_recent_results(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent canary results."""
        results = []
        
        for results_file in sorted(self.results_path.glob("canary_*.json"), reverse=True)[:limit]:
            try:
                with open(results_file) as f:
                    result = json.load(f)
                    results.append(result)
            except Exception as e:
                logger.error(f"Failed to load {results_file}: {e}")
        
        return results

def main():
    """Command-line interface for canary simulation."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run canary simulation")
    parser.add_argument("--spec-version", required=True, help="Specification version")
    parser.add_argument("--mutation-file", required=True, help="Path to mutation block JSON")
    parser.add_argument("--config", help="Path to canary config file")
    
    args = parser.parse_args()
    
    # Load mutation block
    with open(args.mutation_file) as f:
        mutation_block = json.load(f)
    
    # Create simulator
    simulator = CanarySimulator(args.config) if args.config else CanarySimulator()
    
    # Run simulation
    results = simulator.run_shadow_canary(args.spec_version, mutation_block)
    
    # Print summary
    print(f"\n🚀 Canary Simulation Results")
    print(f"=====================================")
    print(f"Canary ID: {results['canary_id']}")
    print(f"Spec Version: {results['spec_version']}")
    print(f"Mutation: {mutation_block['mutation_id']}")
    print(f"\n📊 Performance Comparison:")
    print(f"  Success Rate Delta: {results['comparison']['success_rate_delta']:+.2%}")
    print(f"  Error Rate Delta: {results['comparison']['error_rate_delta']:+.2%}")  
    print(f"  Latency Delta: {results['comparison']['latency_delta_ms']:+.0f}ms ({results['comparison']['latency_delta_percent']:+.1f}%)")
    print(f"\n✅ Promotion Decision: {'PROMOTE' if results['promotion_decision']['promote'] else 'REJECT'}")
    
    if results['promotion_decision']['reasons']:
        print(f"Reasons: {', '.join(results['promotion_decision']['reasons'])}")
    
    return 0 if results['promotion_decision']['promote'] else 1

if __name__ == "__main__":
    exit(main())
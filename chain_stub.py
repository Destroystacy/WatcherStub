# ================================================
# Module: chain_stub
# Purpose: Link validated modules into orchestration loop
# Version: 0.1
# Created: 2025-08-11T03:15Z
# Validation: PENDING
# Registry-ID: REG-CHAIN-001
# ================================================

"""
This module provides advanced orchestration loop capabilities for compliance-grade
systems. It links validated modules into coordinated execution chains with trigger
conditions, dry-run support, and comprehensive audit logging.
"""

import os
import json
import logging
import datetime
from typing import Callable, List, Dict, Any, Optional, Union
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModuleWrapper:
    """
    Wraps a module with trigger conditions and execution logic for orchestration.
    """
    def __init__(self, name: str, trigger: Callable[[], bool], execute: Callable[[], Any],
                 priority: int = 0, dependencies: Optional[List[str]] = None,
                 timeout: int = 300, retry_count: int = 3):
        self.name = name
        self.trigger = trigger
        self.execute = execute
        self.priority = priority
        self.dependencies = dependencies or []
        self.timeout = timeout
        self.retry_count = retry_count
        self.execution_history = []
        self.last_execution = None
        self.success_count = 0
        self.failure_count = 0

    def run(self, dry_run: bool = False, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Execute the module with comprehensive logging and error handling.
        """
        execution_id = f"exec_{self.name}_{int(datetime.datetime.now().timestamp())}"
        start_time = datetime.datetime.now()
        
        result = {
            "execution_id": execution_id,
            "module_name": self.name,
            "start_time": start_time.isoformat(),
            "dry_run": dry_run,
            "triggered": False,
            "success": False,
            "error": None,
            "duration_seconds": 0,
            "context": context or {}
        }

        try:
            # Check trigger condition
            if self.trigger():
                result["triggered"] = True
                logger.info(f"[Chain] Trigger activated for module: {self.name}")
                
                if dry_run:
                    logger.info(f"[Chain] [Dry-run] Would execute module: {self.name}")
                    result["success"] = True
                    result["dry_run_simulation"] = True
                else:
                    logger.info(f"[Chain] Executing module: {self.name}")
                    
                    # Execute with retry logic
                    for attempt in range(self.retry_count):
                        try:
                            execution_result = self.execute()
                            result["execution_result"] = execution_result
                            result["success"] = True
                            self.success_count += 1
                            break
                        except Exception as e:
                            if attempt == self.retry_count - 1:
                                result["error"] = str(e)
                                result["success"] = False
                                self.failure_count += 1
                                logger.error(f"[Chain] Module {self.name} failed after {self.retry_count} attempts: {e}")
                            else:
                                logger.warning(f"[Chain] Module {self.name} attempt {attempt + 1} failed: {e}")
            else:
                logger.info(f"[Chain] Trigger not activated for module: {self.name}")

        except Exception as e:
            result["error"] = str(e)
            result["success"] = False
            self.failure_count += 1
            logger.error(f"[Chain] Module {self.name} trigger check failed: {e}")

        # Calculate duration
        end_time = datetime.datetime.now()
        result["end_time"] = end_time.isoformat()
        result["duration_seconds"] = (end_time - start_time).total_seconds()
        
        # Update execution history
        self.execution_history.append(result.copy())
        self.last_execution = result.copy()
        
        # Keep only last 100 executions
        if len(self.execution_history) > 100:
            self.execution_history = self.execution_history[-100:]

        return result

    def get_statistics(self) -> Dict[str, Any]:
        """Get module execution statistics."""
        return {
            "name": self.name,
            "total_executions": len(self.execution_history),
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "success_rate": self.success_count / max(1, len(self.execution_history)),
            "last_execution": self.last_execution,
            "dependencies": self.dependencies,
            "priority": self.priority
        }

class ChainOrchestrator:
    """
    Advanced orchestration engine that manages module execution chains with 
    dependency resolution, priority ordering, and comprehensive logging.
    """
    def __init__(self, modules: List[ModuleWrapper], dry_run: bool = False,
                 log_to_dashboard: bool = True, chain_name: str = "default"):
        self.modules = modules
        self.dry_run = dry_run
        self.log_to_dashboard = log_to_dashboard
        self.chain_name = chain_name
        self.execution_history = []
        self.chain_statistics = {
            "total_runs": 0,
            "successful_runs": 0,
            "failed_runs": 0,
            "modules_executed": 0,
            "created_at": datetime.datetime.now().isoformat()
        }
        
        # Create chain logs directory
        self.log_dir = Path("chain_logs")
        self.log_dir.mkdir(exist_ok=True)

    def run(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Execute the orchestration chain with dependency resolution and logging.
        """
        chain_execution_id = f"chain_{self.chain_name}_{int(datetime.datetime.now().timestamp())}"
        start_time = datetime.datetime.now()
        
        chain_result = {
            "chain_execution_id": chain_execution_id,
            "chain_name": self.chain_name,
            "start_time": start_time.isoformat(),
            "dry_run": self.dry_run,
            "context": context or {},
            "module_results": [],
            "overall_success": True,
            "modules_executed": 0,
            "modules_triggered": 0,
            "duration_seconds": 0
        }

        logger.info(f"[Chain] Starting orchestration chain: {self.chain_name}")
        
        try:
            # Sort modules by priority (higher priority first)
            sorted_modules = sorted(self.modules, key=lambda m: m.priority, reverse=True)
            
            # Execute modules in priority order
            for module in sorted_modules:
                try:
                    # Check dependencies
                    if not self._check_dependencies(module, chain_result["module_results"]):
                        logger.warning(f"[Chain] Module {module.name} dependencies not met, skipping")
                        continue
                    
                    # Execute module
                    module_result = module.run(dry_run=self.dry_run, context=context)
                    chain_result["module_results"].append(module_result)
                    
                    if module_result["triggered"]:
                        chain_result["modules_triggered"] += 1
                    
                    if module_result["success"]:
                        chain_result["modules_executed"] += 1
                    else:
                        chain_result["overall_success"] = False
                        
                except Exception as e:
                    logger.error(f"[Chain] Error executing module {module.name}: {e}")
                    chain_result["overall_success"] = False
                    chain_result["module_results"].append({
                        "module_name": module.name,
                        "success": False,
                        "error": str(e),
                        "triggered": False
                    })

        except Exception as e:
            logger.error(f"[Chain] Chain execution failed: {e}")
            chain_result["overall_success"] = False
            chain_result["chain_error"] = str(e)

        # Calculate duration and finalize result
        end_time = datetime.datetime.now()
        chain_result["end_time"] = end_time.isoformat()
        chain_result["duration_seconds"] = (end_time - start_time).total_seconds()
        
        # Update statistics
        self.chain_statistics["total_runs"] += 1
        self.chain_statistics["modules_executed"] += chain_result["modules_executed"]
        
        if chain_result["overall_success"]:
            self.chain_statistics["successful_runs"] += 1
        else:
            self.chain_statistics["failed_runs"] += 1

        # Log to dashboard if enabled
        if self.log_to_dashboard:
            self._log_to_dashboard(chain_result)

        # Save execution history
        self.execution_history.append(chain_result)
        self._save_chain_log(chain_result)

        logger.info(f"[Chain] Orchestration chain completed: {self.chain_name} "
                   f"({chain_result['modules_executed']}/{len(self.modules)} modules executed)")

        return chain_result

    def run_module_by_name(self, module_name: str, dry_run: Optional[bool] = None,
                          context: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Execute a specific module by name.
        """
        use_dry_run = dry_run if dry_run is not None else self.dry_run
        
        for module in self.modules:
            if module.name == module_name:
                result = module.run(dry_run=use_dry_run, context=context)
                if self.log_to_dashboard:
                    self._log_to_dashboard({
                        "chain_execution_id": f"single_{module_name}_{int(datetime.datetime.now().timestamp())}",
                        "chain_name": f"single_module_{self.chain_name}",
                        "module_results": [result],
                        "overall_success": result["success"],
                        "modules_executed": 1 if result["success"] else 0,
                        "modules_triggered": 1 if result["triggered"] else 0
                    })
                return result
        
        logger.warning(f"[Chain] Module {module_name} not found in chain {self.chain_name}")
        return None

    def get_chain_statistics(self) -> Dict[str, Any]:
        """Get comprehensive chain statistics."""
        module_stats = [module.get_statistics() for module in self.modules]
        
        return {
            "chain_name": self.chain_name,
            "chain_statistics": self.chain_statistics,
            "module_statistics": module_stats,
            "recent_executions": self.execution_history[-10:] if self.execution_history else [],
            "total_modules": len(self.modules),
            "generated_at": datetime.datetime.now().isoformat()
        }

    def list_chain_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """List recent chain execution history."""
        return self.execution_history[-limit:] if self.execution_history else []

    def _check_dependencies(self, module: ModuleWrapper, completed_results: List[Dict[str, Any]]) -> bool:
        """Check if module dependencies are satisfied."""
        if not module.dependencies:
            return True
        
        completed_modules = {result["module_name"] for result in completed_results if result.get("success", False)}
        
        for dependency in module.dependencies:
            if dependency not in completed_modules:
                return False
        
        return True

    def _log_to_dashboard(self, chain_result: Dict[str, Any]) -> None:
        """Log chain execution to dashboard."""
        try:
            import dashboard_log
            
            dashboard_entry = {
                'chain_execution_id': chain_result['chain_execution_id'],
                'chain_name': chain_result['chain_name'],
                'modules_executed': chain_result['modules_executed'],
                'modules_triggered': chain_result['modules_triggered'],
                'overall_success': chain_result['overall_success'],
                'duration_seconds': chain_result['duration_seconds'],
                'dry_run': chain_result['dry_run']
            }
            
            dashboard_log.append_to_log(dashboard_entry, "chain")
            
        except ImportError:
            logger.warning("[Chain] Dashboard log module not available")
        except Exception as e:
            logger.error(f"[Chain] Dashboard log error: {e}")

    def _save_chain_log(self, chain_result: Dict[str, Any]) -> None:
        """Save chain execution log to file."""
        try:
            log_filename = self.log_dir / f"chain_{chain_result['chain_execution_id']}.json"
            
            with open(log_filename, 'w', encoding='utf-8') as f:
                json.dump(chain_result, f, indent=2, default=str)
                
        except Exception as e:
            logger.error(f"[Chain] Error saving chain log: {e}")

# Convenience functions for integration
def create_module_chain(modules: List[Dict[str, Any]], dry_run: bool = False, 
                       chain_name: str = "default") -> ChainOrchestrator:
    """
    Create a module chain from configuration dictionaries.
    
    Example:
    modules = [
        {
            "name": "validation",
            "trigger": lambda: True,
            "execute": lambda: validate_stub.run_validation(),
            "priority": 100,
            "dependencies": []
        }
    ]
    """
    wrapped_modules = []
    
    for module_config in modules:
        wrapper = ModuleWrapper(
            name=module_config["name"],
            trigger=module_config["trigger"],
            execute=module_config["execute"],
            priority=module_config.get("priority", 0),
            dependencies=module_config.get("dependencies", []),
            timeout=module_config.get("timeout", 300),
            retry_count=module_config.get("retry_count", 3)
        )
        wrapped_modules.append(wrapper)
    
    return ChainOrchestrator(wrapped_modules, dry_run=dry_run, chain_name=chain_name)

def create_integrated_orchestration_chain(dry_run: bool = True) -> ChainOrchestrator:
    """
    Create an integrated orchestration chain using existing stub modules.
    """
    try:
        import registry_sync
        import sync_stub
        import validate_stub
        import handoff_stub
        import archive_stub
        import rollback_stub
        import launch_stub
        
        modules = [
            {
                "name": "registry_sync",
                "trigger": lambda: True,  # Always trigger registry sync
                "execute": lambda: sync_stub.sync_registry_with_target(
                    source_path="registry_cache",
                    target_path="registry_backup", 
                    dry_run=dry_run
                ) if 'sync_stub' in globals() else registry_sync.sync_registry_entry({
                    "module": "chain_orchestration", 
                    "status": "EXECUTED",
                    "timestamp": datetime.datetime.now().isoformat()
                }),
                "priority": 100,
                "dependencies": []
            },
            {
                "name": "validation",
                "trigger": lambda: True,  # Always trigger validation
                "execute": lambda: validate_stub.run_lifecycle_validation("chain_validation", dry_run),
                "priority": 90,
                "dependencies": ["registry_sync"]
            },
            {
                "name": "handoff_preparation", 
                "trigger": lambda: True,  # Always prepare handoffs
                "execute": lambda: handoff_stub.prepare_handoff_payload("chain_handoff", {
                    "source": "chain_orchestration",
                    "timestamp": datetime.datetime.now().isoformat()
                }),
                "priority": 80,
                "dependencies": ["validation"]
            },
            {
                "name": "archival",
                "trigger": lambda: True,  # Always archive results
                "execute": lambda: archive_stub.ResultArchiver().archive_validation_result({
                    "validation_id": "chain_archival",
                    "overall_success": True,
                    "timestamp": datetime.datetime.now().isoformat()
                }, "chain_archival"),
                "priority": 70,
                "dependencies": ["handoff_preparation"]
            }
        ]
        
        return create_module_chain(modules, dry_run=dry_run, chain_name="integrated_orchestration")
        
    except ImportError as e:
        logger.error(f"[Chain] Missing required modules for integrated chain: {e}")
        return create_simple_test_chain(dry_run)

def create_simple_test_chain(dry_run: bool = True) -> ChainOrchestrator:
    """
    Create a simple test chain for demonstration.
    """
    def trigger_always():
        return True

    def trigger_never():
        return False

    def dummy_execute():
        logger.info("[Chain] Dummy module executed successfully")
        return {"status": "executed", "timestamp": datetime.datetime.now().isoformat()}

    modules = [
        {
            "name": "AlwaysRun",
            "trigger": trigger_always,
            "execute": dummy_execute,
            "priority": 100
        },
        {
            "name": "NeverRun", 
            "trigger": trigger_never,
            "execute": dummy_execute,
            "priority": 50
        },
        {
            "name": "DependentModule",
            "trigger": trigger_always,
            "execute": dummy_execute,
            "priority": 25,
            "dependencies": ["AlwaysRun"]
        }
    ]
    
    return create_module_chain(modules, dry_run=dry_run, chain_name="test_chain")

# Example usage and testing
if __name__ == "__main__":
    # Test integrated orchestration chain
    print("=== Testing Integrated Orchestration Chain ===")
    integrated_chain = create_integrated_orchestration_chain(dry_run=True)
    result = integrated_chain.run()
    
    print(f"Chain executed: {result['overall_success']}")
    print(f"Modules executed: {result['modules_executed']}/{len(integrated_chain.modules)}")
    print(f"Duration: {result['duration_seconds']:.2f} seconds")
    
    # Test simple chain
    print("\n=== Testing Simple Test Chain ===")
    test_chain = create_simple_test_chain(dry_run=True)
    test_result = test_chain.run()
    
    print(f"Test chain executed: {test_result['overall_success']}")
    print(f"Modules executed: {test_result['modules_executed']}/{len(test_chain.modules)}")
    
    # Get statistics
    stats = integrated_chain.get_chain_statistics()
    print(f"\nChain Statistics: {stats['chain_statistics']['successful_runs']} successful runs")
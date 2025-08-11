# ================================================
# Module: rollback_stub
# Purpose: Simulate safe rollback if validation fails
# Version: 0.1
# Created: 2025-08-11T03:00Z
# Validation: PENDING
# Registry-ID: REG-ROLLBACK-001
# ================================================

"""
This module provides safe rollback simulation capabilities for compliance-grade
orchestration systems. Designed for audit-safe rollback operations with comprehensive
logging, checkpoint management, and integration with validation systems.
"""

import os
import json
import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Union

class RollbackManager:
    def __init__(self, rollback_dir: str = "rollback", log_to_dashboard: bool = True):
        self.rollback_dir = Path(rollback_dir)
        self.rollback_dir.mkdir(parents=True, exist_ok=True)
        self.log_to_dashboard = log_to_dashboard
        
        # Create rollback log directory
        self.log_dir = self.rollback_dir / "logs"
        self.log_dir.mkdir(exist_ok=True)

    def simulate_rollback(self, reason: str, dry_run: bool = True, 
                         context: Optional[Dict[str, Any]] = None,
                         checkpoint_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Simulates a rollback operation with comprehensive audit-safe logging.

        Args:
            reason: Reason for rollback (e.g., validation failure).
            dry_run: If True, simulate without applying changes.
            context: Additional context information for the rollback.
            checkpoint_id: Optional checkpoint ID to rollback to.

        Returns:
            dict: Comprehensive rollback log entry
        """
        timestamp = datetime.datetime.utcnow().isoformat()
        rollback_id = f"rollback_{int(datetime.datetime.now().timestamp())}"
        
        entry = {
            "rollback_id": rollback_id,
            "timestamp": timestamp,
            "reason": reason,
            "dry_run": dry_run,
            "status": "SIMULATED" if dry_run else "EXECUTED",
            "checkpoint_id": checkpoint_id,
            "context": context or {},
            "validation_marker": self._generate_validation_marker(),
            "registry_refs": self._get_recent_registry_refs(),
            "affected_modules": self._determine_affected_modules(context)
        }

        # Log the rollback operation
        log_message = f"[Rollback] {entry['status']} - ID: {rollback_id} - Reason: {reason}"
        print(log_message)
        
        # Save rollback log
        self._save_rollback_log(entry)
        
        # Log to dashboard if enabled
        if self.log_to_dashboard:
            try:
                import dashboard_log
                dashboard_log.append_to_log({
                    'rollback_id': rollback_id,
                    'reason': reason,
                    'dry_run': dry_run,
                    'status': entry['status'],
                    'checkpoint_id': checkpoint_id,
                    'timestamp': timestamp
                }, "rollback")
            except ImportError:
                print("[Rollback] Dashboard log module not available")
            except Exception as e:
                print(f"[Rollback] Dashboard log error: {e}")
        
        return entry

    def simulate_validation_failure_rollback(self, validation_results: Dict[str, Any], 
                                           dry_run: bool = True) -> Dict[str, Any]:
        """
        Simulate rollback specifically for validation failures.
        """
        failed_validations = []
        
        if isinstance(validation_results.get('validations'), dict):
            for validation_type, success in validation_results['validations'].items():
                if not success:
                    failed_validations.append(validation_type)
        
        reason = f"Validation failure in: {', '.join(failed_validations) if failed_validations else 'unknown'}"
        
        context = {
            "validation_id": validation_results.get('validation_id'),
            "failed_validations": failed_validations,
            "success_count": validation_results.get('success_count', 0),
            "total_validations": validation_results.get('total_validations', 0),
            "validation_duration": validation_results.get('duration_seconds', 0)
        }
        
        return self.simulate_rollback(reason, dry_run, context)

    def simulate_registry_sync_failure_rollback(self, registry_ref: str, 
                                               error_details: Dict[str, Any],
                                               dry_run: bool = True) -> Dict[str, Any]:
        """
        Simulate rollback for registry sync failures.
        """
        reason = f"Registry sync failure: {registry_ref}"
        
        context = {
            "registry_ref": registry_ref,
            "error_details": error_details,
            "sync_module": "registry_sync",
            "failure_type": "registry_sync_error"
        }
        
        return self.simulate_rollback(reason, dry_run, context)

    def simulate_handoff_failure_rollback(self, handoff_id: str, 
                                         target_agent: str,
                                         error_details: Dict[str, Any],
                                         dry_run: bool = True) -> Dict[str, Any]:
        """
        Simulate rollback for handoff failures.
        """
        reason = f"Handoff failure to {target_agent}: {handoff_id}"
        
        context = {
            "handoff_id": handoff_id,
            "target_agent": target_agent,
            "error_details": error_details,
            "handoff_module": "handoff_stub",
            "failure_type": "handoff_error"
        }
        
        return self.simulate_rollback(reason, dry_run, context)

    def list_rollback_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        List rollback history with optional limit.
        """
        try:
            rollback_logs = []
            
            for log_file in sorted(self.log_dir.glob("rollback_*.json"), 
                                 key=lambda f: f.stat().st_ctime, reverse=True):
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        rollback_data = json.load(f)
                    
                    rollback_logs.append({
                        "rollback_id": rollback_data.get('rollback_id'),
                        "timestamp": rollback_data.get('timestamp'),
                        "reason": rollback_data.get('reason'),
                        "status": rollback_data.get('status'),
                        "dry_run": rollback_data.get('dry_run'),
                        "checkpoint_id": rollback_data.get('checkpoint_id'),
                        "log_file": str(log_file)
                    })
                    
                    if len(rollback_logs) >= limit:
                        break
                        
                except Exception as e:
                    print(f"[Rollback] Error reading log file {log_file}: {e}")
            
            return rollback_logs
            
        except Exception as e:
            print(f"[Rollback] Error listing rollback history: {e}")
            return []

    def get_rollback_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about rollback operations.
        """
        try:
            stats = {
                "total_rollbacks": 0,
                "simulated_rollbacks": 0,
                "executed_rollbacks": 0,
                "failure_types": {},
                "recent_rollbacks": [],
                "oldest_rollback": None,
                "newest_rollback": None,
                "generated_at": datetime.datetime.now().isoformat()
            }
            
            log_files = list(self.log_dir.glob("rollback_*.json"))
            stats["total_rollbacks"] = len(log_files)
            
            oldest_time = float('inf')
            newest_time = 0
            
            for log_file in log_files:
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        rollback_data = json.load(f)
                    
                    # Count by status
                    status = rollback_data.get('status', 'UNKNOWN')
                    if status == 'SIMULATED':
                        stats["simulated_rollbacks"] += 1
                    elif status == 'EXECUTED':
                        stats["executed_rollbacks"] += 1
                    
                    # Count failure types
                    context = rollback_data.get('context', {})
                    failure_type = context.get('failure_type', 'unknown')
                    stats["failure_types"][failure_type] = stats["failure_types"].get(failure_type, 0) + 1
                    
                    # Track timestamps
                    file_time = log_file.stat().st_ctime
                    if file_time < oldest_time:
                        oldest_time = file_time
                        stats["oldest_rollback"] = rollback_data.get('timestamp')
                    
                    if file_time > newest_time:
                        newest_time = file_time
                        stats["newest_rollback"] = rollback_data.get('timestamp')
                    
                    # Add to recent rollbacks
                    if len(stats["recent_rollbacks"]) < 5:
                        stats["recent_rollbacks"].append({
                            "rollback_id": rollback_data.get('rollback_id'),
                            "timestamp": rollback_data.get('timestamp'),
                            "reason": rollback_data.get('reason'),
                            "status": rollback_data.get('status')
                        })
                        
                except Exception as e:
                    print(f"[Rollback] Error processing {log_file}: {e}")
            
            # Sort recent rollbacks by timestamp
            stats["recent_rollbacks"].sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            
            return stats
            
        except Exception as e:
            print(f"[Rollback] Error generating statistics: {e}")
            return {"error": str(e), "generated_at": datetime.datetime.now().isoformat()}

    def cleanup_old_rollback_logs(self, days_old: int = 30) -> int:
        """
        Clean up old rollback logs. Returns count of deleted files.
        """
        try:
            cutoff_time = datetime.datetime.now().timestamp() - (days_old * 24 * 60 * 60)
            deleted_count = 0
            
            for log_file in self.log_dir.glob("rollback_*.json"):
                try:
                    if log_file.stat().st_ctime < cutoff_time:
                        log_file.unlink()
                        deleted_count += 1
                        print(f"[Rollback] Deleted old rollback log: {log_file}")
                except Exception as e:
                    print(f"[Rollback] Error deleting {log_file}: {e}")
            
            print(f"[Rollback] Cleanup completed. Deleted {deleted_count} old logs.")
            return deleted_count
            
        except Exception as e:
            print(f"[Rollback] Cleanup error: {e}")
            return 0

    def _generate_validation_marker(self) -> str:
        """Generate a validation marker for audit purposes."""
        import hashlib
        timestamp = datetime.datetime.now().isoformat()
        return hashlib.md5(timestamp.encode()).hexdigest()[:16]

    def _get_recent_registry_refs(self) -> List[str]:
        """Get recent registry references for context."""
        try:
            registry_cache_dir = Path("registry_cache")
            if not registry_cache_dir.exists():
                return []
            
            recent_refs = []
            for registry_file in sorted(registry_cache_dir.glob("*.json"), 
                                      key=lambda f: f.stat().st_mtime, reverse=True)[:5]:
                try:
                    with open(registry_file, 'r', encoding='utf-8') as f:
                        registry_data = json.load(f)
                    registry_ref = registry_data.get('registry_ref')
                    if registry_ref:
                        recent_refs.append(registry_ref)
                except:
                    pass
            
            return recent_refs
            
        except Exception:
            return []

    def _determine_affected_modules(self, context: Optional[Dict[str, Any]]) -> List[str]:
        """Determine which modules are affected by the rollback."""
        if not context:
            return ["unknown"]
        
        affected = []
        
        if 'validation_id' in context:
            affected.append("validation")
        if 'registry_ref' in context:
            affected.append("registry_sync")
        if 'handoff_id' in context:
            affected.append("handoff")
        if 'patch_id' in context:
            affected.append("patch")
        
        return affected if affected else ["unknown"]

    def _save_rollback_log(self, entry: Dict[str, Any]) -> str:
        """Save rollback log entry to file."""
        try:
            log_filename = self.log_dir / f"rollback_{entry['rollback_id']}.json"
            
            with open(log_filename, 'w', encoding='utf-8') as f:
                json.dump(entry, f, indent=2, default=str)
            
            return str(log_filename)
            
        except Exception as e:
            print(f"[Rollback] Error saving rollback log: {e}")
            return ""


def simulate_rollback(reason: str, dry_run: bool = True, 
                     context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Convenience function for simple rollback simulation.
    """
    manager = RollbackManager()
    return manager.simulate_rollback(reason, dry_run, context)


def simulate_validation_failure_rollback(validation_results: Dict[str, Any], 
                                        dry_run: bool = True) -> Dict[str, Any]:
    """
    Convenience function for validation failure rollback.
    """
    manager = RollbackManager()
    return manager.simulate_validation_failure_rollback(validation_results, dry_run)


# Example usage and testing
if __name__ == "__main__":
    # Test basic rollback simulation
    manager = RollbackManager()
    
    # Simulate validation failure rollback
    sample_validation_failure = {
        "validation_id": "test_validation_001",
        "overall_success": False,
        "success_count": 2,
        "total_validations": 3,
        "validations": {
            "dry_run": True,
            "registry_sync": True,
            "handoff_integrity": False
        },
        "duration_seconds": 5.234
    }
    
    # Simulate rollback
    result = manager.simulate_validation_failure_rollback(sample_validation_failure, dry_run=True)
    print(f"Rollback simulated: {result['rollback_id']}")
    
    # Test basic rollback
    basic_result = simulate_rollback("Test rollback operation", dry_run=True, 
                                   context={"test_mode": True})
    print(f"Basic rollback: {basic_result['status']}")
    
    # Get statistics
    stats = manager.get_rollback_statistics()
    print(f"Rollback statistics: {stats['total_rollbacks']} total rollbacks")
def main():
    print("[rollback_stub] Rollback simulated.")
    return {"status": "rolled_back", "dry_run": True}

"""
Synchronization agent that handles data synchronization with external systems.
Manages registry sync, backup operations, and data consistency checks.
"""

import json
import hashlib
import time
from typing import Dict, Any, List, Optional, Set
from datetime import datetime, timedelta
from pathlib import Path

from .base_agent import BaseAgent, ValidationMixin, RetryMixin

class SyncAgent(BaseAgent, ValidationMixin, RetryMixin):
    """
    Agent responsible for synchronization operations and data consistency.
    """
    
    def __init__(self, name: str, config: Dict[str, Any], logger):
        """Initialize sync agent with configuration."""
        super().__init__(name, config, logger)
        
        # Sync-specific state
        self.sync_targets = self.agent_config.get("sync_targets", ["registry", "backup"])
        self.sync_interval = self.agent_config.get("sync_interval", 300)  # 5 minutes
        self.last_sync_times = {}
        self.sync_failures = {}
        self.data_checksums = {}
        
        # Configuration
        self.batch_size = self.agent_config.get("batch_size", 100)
        self.retry_count = self.agent_config.get("retry_count", 3)
        self.verification_enabled = self.agent_config.get("verification_enabled", True)
        
        # Work directories
        self.sync_dir = self.work_dir / "sync"
        self.backup_dir = self.work_dir / "backup"
        self.checksum_dir = self.work_dir / "checksums"
        
        for directory in [self.sync_dir, self.backup_dir, self.checksum_dir]:
            directory.mkdir(exist_ok=True)
        
        # Load sync state
        self._load_sync_state()
    
    def _load_sync_state(self):
        """Load synchronization state from disk."""
        state_file = self.work_dir / "sync_state.json"
        if state_file.exists():
            try:
                with open(state_file, 'r') as f:
                    state = json.load(f)
                    self.last_sync_times = state.get("last_sync_times", {})
                    self.sync_failures = state.get("sync_failures", {})
                    self.data_checksums = state.get("data_checksums", {})
                    
                self.logger.log_event("SYNC_STATE_LOADED", {
                    "agent_name": self.name,
                    "targets": list(self.last_sync_times.keys()),
                    "failures": sum(self.sync_failures.values())
                })
                
            except Exception as e:
                self.logger.log_event("SYNC_STATE_LOAD_FAILED", {
                    "agent_name": self.name,
                    "error": str(e)
                })
    
    def _save_sync_state(self):
        """Save synchronization state to disk."""
        state_file = self.work_dir / "sync_state.json"
        state = {
            "last_sync_times": {
                target: time.isoformat() if isinstance(time, datetime) else time
                for target, time in self.last_sync_times.items()
            },
            "sync_failures": self.sync_failures,
            "data_checksums": self.data_checksums,
            "last_updated": datetime.now().isoformat()
        }
        
        try:
            with open(state_file, 'w') as f:
                json.dump(state, f, indent=2, default=str)
        except Exception as e:
            self.logger.log_event("SYNC_STATE_SAVE_FAILED", {
                "agent_name": self.name,
                "error": str(e)
            })
    
    def execute(self) -> Dict[str, Any]:
        """Execute synchronization cycle."""
        if not self.pre_execute_check():
            return {
                "triggered": False,
                "status": "skipped",
                "data": {},
                "errors": ["Pre-execution check failed"]
            }
        
        result = {
            "triggered": False,
            "status": "completed",
            "data": {
                "synced_targets": [],
                "failed_targets": [],
                "sync_time": datetime.now().isoformat(),
                "data_changes_detected": False
            },
            "errors": []
        }
        
        try:
            # Check for data changes
            changes_detected = self._check_data_changes()
            result["data"]["data_changes_detected"] = changes_detected
            
            synced_targets = []
            failed_targets = []
            
            # Sync each target
            for target in self.sync_targets:
                try:
                    if self._should_sync_target(target, changes_detected):
                        sync_success = self._sync_target(target)
                        
                        if sync_success:
                            synced_targets.append(target)
                            self.last_sync_times[target] = datetime.now()
                            self.sync_failures[target] = 0
                            result["triggered"] = True
                            
                            self.logger.log_event("SYNC_TARGET_SUCCESS", {
                                "agent_name": self.name,
                                "target": target
                            })
                        else:
                            failed_targets.append(target)
                            self.sync_failures[target] = self.sync_failures.get(target, 0) + 1
                            
                            self.logger.log_event("SYNC_TARGET_FAILED", {
                                "agent_name": self.name,
                                "target": target,
                                "failure_count": self.sync_failures[target]
                            })
                    
                except Exception as e:
                    error_msg = str(e)
                    failed_targets.append(target)
                    result["errors"].append(f"Target {target}: {error_msg}")
                    
                    self.logger.log_event("SYNC_TARGET_ERROR", {
                        "agent_name": self.name,
                        "target": target,
                        "error": error_msg
                    })
            
            result["data"]["synced_targets"] = synced_targets
            result["data"]["failed_targets"] = failed_targets
            
            # Update sync state
            self._save_sync_state()
            
            if failed_targets:
                result["status"] = "partial_failure"
            
        except Exception as e:
            error_msg = str(e)
            result["errors"].append(error_msg)
            result["status"] = "failed"
            
            self.logger.log_event("SYNC_EXECUTION_FAILED", {
                "agent_name": self.name,
                "error": error_msg
            })
        
        self.post_execute_cleanup(result)
        return result
    
    def _should_sync_target(self, target: str, changes_detected: bool) -> bool:
        """Determine if a target should be synced."""
        # Always sync if changes are detected
        if changes_detected:
            return True
        
        # Check if enough time has passed since last sync
        last_sync = self.last_sync_times.get(target)
        if not last_sync:
            return True
        
        if isinstance(last_sync, str):
            last_sync = datetime.fromisoformat(last_sync)
        
        time_since_sync = datetime.now() - last_sync
        return time_since_sync.total_seconds() >= self.sync_interval
    
    def _check_data_changes(self) -> bool:
        """Check if data has changed since last sync."""
        try:
            # Get current data checksums
            current_checksums = self._calculate_data_checksums()
            
            # Compare with stored checksums
            changes_detected = False
            for data_type, checksum in current_checksums.items():
                if self.data_checksums.get(data_type) != checksum:
                    changes_detected = True
                    
                    self.logger.log_event("DATA_CHANGE_DETECTED", {
                        "agent_name": self.name,
                        "data_type": data_type,
                        "old_checksum": self.data_checksums.get(data_type, "none"),
                        "new_checksum": checksum
                    })
            
            # Update stored checksums
            self.data_checksums = current_checksums
            
            return changes_detected
            
        except Exception as e:
            self.logger.log_event("DATA_CHANGE_CHECK_FAILED", {
                "agent_name": self.name,
                "error": str(e)
            })
            return True  # Assume changes if check fails
    
    def _calculate_data_checksums(self) -> Dict[str, str]:
        """Calculate checksums for data that should be synced."""
        checksums = {}
        
        # Check work directory contents
        if self.work_dir.exists():
            work_files = list(self.work_dir.rglob("*.json"))
            work_content = ""
            for file_path in sorted(work_files):
                try:
                    with open(file_path, 'r') as f:
                        work_content += f.read()
                except Exception:
                    continue
            
            if work_content:
                checksums["work_data"] = hashlib.md5(work_content.encode()).hexdigest()
        
        # Check logs directory
        logs_dir = Path("logs")
        if logs_dir.exists():
            log_files = list(logs_dir.glob("*.log"))
            log_content = ""
            for file_path in sorted(log_files):
                try:
                    # Only include recent log content to avoid huge checksums
                    with open(file_path, 'r') as f:
                        lines = f.readlines()
                        log_content += "".join(lines[-100:])  # Last 100 lines
                except Exception:
                    continue
            
            if log_content:
                checksums["log_data"] = hashlib.md5(log_content.encode()).hexdigest()
        
        # Check configuration
        config_file = Path("config.json")
        if config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    config_content = f.read()
                checksums["config"] = hashlib.md5(config_content.encode()).hexdigest()
            except Exception:
                pass
        
        return checksums
    
    def _sync_target(self, target: str) -> bool:
        """Synchronize with a specific target."""
        if target == "registry":
            return self._sync_with_registry()
        elif target == "backup":
            return self._sync_with_backup()
        else:
            self.logger.log_event("UNKNOWN_SYNC_TARGET", {
                "agent_name": self.name,
                "target": target
            })
            return False
    
    def _sync_with_registry(self) -> bool:
        """Synchronize with the registry system."""
        try:
            # Prepare sync data
            sync_data = self._prepare_registry_sync_data()
            
            # In a real implementation, this would send data to the registry API
            # For demonstration, save to local sync directory
            sync_file = self.sync_dir / f"registry_sync_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            with open(sync_file, 'w') as f:
                json.dump(sync_data, f, indent=2, default=str)
            
            # Verify sync if enabled
            if self.verification_enabled:
                verification_result = self._verify_registry_sync(sync_data)
                if not verification_result:
                    return False
            
            self.logger.log_event("REGISTRY_SYNC_COMPLETED", {
                "agent_name": self.name,
                "data_size": len(json.dumps(sync_data, default=str)),
                "sync_file": str(sync_file)
            })
            
            return True
            
        except Exception as e:
            self.logger.log_event("REGISTRY_SYNC_ERROR", {
                "agent_name": self.name,
                "error": str(e)
            })
            return False
    
    def _sync_with_backup(self) -> bool:
        """Synchronize with backup systems."""
        try:
            # Create backup of current state
            backup_data = self._prepare_backup_data()
            
            backup_file = self.backup_dir / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            with open(backup_file, 'w') as f:
                json.dump(backup_data, f, indent=2, default=str)
            
            # Compress backup if it's large
            if backup_file.stat().st_size > 1024 * 1024:  # 1MB
                self._compress_backup(backup_file)
            
            # Clean up old backups
            self._cleanup_old_backups()
            
            self.logger.log_event("BACKUP_SYNC_COMPLETED", {
                "agent_name": self.name,
                "backup_file": str(backup_file),
                "backup_size": backup_file.stat().st_size
            })
            
            return True
            
        except Exception as e:
            self.logger.log_event("BACKUP_SYNC_ERROR", {
                "agent_name": self.name,
                "error": str(e)
            })
            return False
    
    def _prepare_registry_sync_data(self) -> Dict[str, Any]:
        """Prepare data for registry synchronization."""
        return {
            "sync_type": "registry",
            "agent_name": self.name,
            "sync_time": datetime.now().isoformat(),
            "data_checksums": self.data_checksums,
            "sync_targets": self.sync_targets,
            "last_sync_times": {
                target: time.isoformat() if isinstance(time, datetime) else time
                for target, time in self.last_sync_times.items()
            },
            "sync_failures": self.sync_failures,
            "system_status": self._get_system_status()
        }
    
    def _prepare_backup_data(self) -> Dict[str, Any]:
        """Prepare data for backup operations."""
        backup_data = {
            "backup_type": "system_state",
            "agent_name": self.name,
            "backup_time": datetime.now().isoformat(),
            "data_checksums": self.data_checksums,
            "sync_state": {
                "last_sync_times": self.last_sync_times,
                "sync_failures": self.sync_failures
            }
        }
        
        # Include work directory contents
        try:
            work_files_data = {}
            for file_path in self.work_dir.rglob("*.json"):
                rel_path = str(file_path.relative_to(self.work_dir))
                try:
                    with open(file_path, 'r') as f:
                        work_files_data[rel_path] = json.load(f)
                except Exception:
                    work_files_data[rel_path] = "error_reading_file"
            
            backup_data["work_files"] = work_files_data
        except Exception as e:
            backup_data["work_files_error"] = str(e)
        
        return backup_data
    
    def _verify_registry_sync(self, sync_data: Dict[str, Any]) -> bool:
        """Verify that registry sync was successful."""
        # In a real implementation, this would verify with the registry API
        # For demonstration, perform basic validation
        
        required_fields = ["sync_type", "agent_name", "sync_time", "data_checksums"]
        for field in required_fields:
            if field not in sync_data:
                self.logger.log_event("REGISTRY_SYNC_VERIFICATION_FAILED", {
                    "agent_name": self.name,
                    "missing_field": field
                })
                return False
        
        return True
    
    def _compress_backup(self, backup_file: Path):
        """Compress a backup file to save space."""
        import gzip
        
        try:
            with open(backup_file, 'rb') as f_in:
                with gzip.open(backup_file.with_suffix('.json.gz'), 'wb') as f_out:
                    f_out.writelines(f_in)
            
            # Remove uncompressed file
            backup_file.unlink()
            
            self.logger.log_event("BACKUP_COMPRESSED", {
                "agent_name": self.name,
                "backup_file": str(backup_file.with_suffix('.json.gz'))
            })
            
        except Exception as e:
            self.logger.log_event("BACKUP_COMPRESSION_FAILED", {
                "agent_name": self.name,
                "backup_file": str(backup_file),
                "error": str(e)
            })
    
    def _cleanup_old_backups(self, days_to_keep: int = 30):
        """Clean up old backup files."""
        cutoff_time = time.time() - (days_to_keep * 24 * 60 * 60)
        cleaned_count = 0
        
        try:
            for backup_file in self.backup_dir.glob("backup_*.json*"):
                if backup_file.stat().st_mtime < cutoff_time:
                    backup_file.unlink()
                    cleaned_count += 1
            
            if cleaned_count > 0:
                self.logger.log_event("BACKUP_CLEANUP_COMPLETED", {
                    "agent_name": self.name,
                    "files_cleaned": cleaned_count,
                    "days_kept": days_to_keep
                })
                
        except Exception as e:
            self.logger.log_event("BACKUP_CLEANUP_FAILED", {
                "agent_name": self.name,
                "error": str(e)
            })
    
    def _get_system_status(self) -> Dict[str, Any]:
        """Get current system status for sync reporting."""
        return {
            "sync_agent_version": "1.0.0",
            "sync_targets": self.sync_targets,
            "sync_interval": self.sync_interval,
            "verification_enabled": self.verification_enabled,
            "batch_size": self.batch_size,
            "total_sync_failures": sum(self.sync_failures.values())
        }
    
    def validate_config(self) -> bool:
        """Validate sync agent configuration."""
        # Validate sync targets
        if not self.sync_targets:
            self.logger.log_event("SYNC_NO_TARGETS", {
                "agent_name": self.name
            })
            return False
        
        # Validate sync interval
        if self.sync_interval < 60:  # Minimum 1 minute
            self.logger.log_event("SYNC_INVALID_INTERVAL", {
                "agent_name": self.name,
                "interval": self.sync_interval
            })
            return False
        
        # Validate batch size
        if self.batch_size < 1:
            self.logger.log_event("SYNC_INVALID_BATCH_SIZE", {
                "agent_name": self.name,
                "batch_size": self.batch_size
            })
            return False
        
        return True
    
    def get_sync_status(self) -> Dict[str, Any]:
        """Get detailed sync status information."""
        return {
            "sync_targets": self.sync_targets,
            "last_sync_times": {
                target: time.isoformat() if isinstance(time, datetime) else time
                for target, time in self.last_sync_times.items()
            },
            "sync_failures": self.sync_failures,
            "data_checksums": self.data_checksums,
            "sync_interval": self.sync_interval,
            "verification_enabled": self.verification_enabled,
            "total_failures": sum(self.sync_failures.values())
        }
    
    def force_sync(self, target: Optional[str] = None) -> Dict[str, bool]:
        """Force synchronization with specified target(s)."""
        targets = [target] if target else self.sync_targets
        results = {}
        
        for sync_target in targets:
            if sync_target in self.sync_targets:
                success = self._sync_target(sync_target)
                results[sync_target] = success
                
                if success:
                    self.last_sync_times[sync_target] = datetime.now()
                    self.sync_failures[sync_target] = 0
                else:
                    self.sync_failures[sync_target] = self.sync_failures.get(sync_target, 0) + 1
            else:
                results[sync_target] = False
        
        # Save updated state
        self._save_sync_state()
        
        return results

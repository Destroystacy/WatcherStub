"""
Rollback management system for safe system state recovery.
Provides checkpoint creation, state tracking, and rollback capabilities.
"""

import json
import shutil
import time
import hashlib
import os
import sys
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timedelta
from pathlib import Path

from core.logger import ComplianceLogger
from .path_utils import PathUtils

class RollbackCheckpoint:
    """Represents a system state checkpoint for rollback operations."""
    
    def __init__(self, checkpoint_id: str, name: str, description: str = ""):
        """
        Initialize checkpoint.
        
        Args:
            checkpoint_id: Unique checkpoint identifier
            name: Human-readable checkpoint name
            description: Optional description
        """
        self.checkpoint_id = checkpoint_id
        self.name = name
        self.description = description
        self.created_at = datetime.now()
        self.files_backed_up: List[Dict[str, Any]] = []
        self.system_state: Dict[str, Any] = {}
        self.rollback_actions: List[Dict[str, Any]] = []
        self.metadata: Dict[str, Any] = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert checkpoint to dictionary."""
        return {
            "checkpoint_id": self.checkpoint_id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
            "files_backed_up": self.files_backed_up,
            "system_state": self.system_state,
            "rollback_actions": self.rollback_actions,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RollbackCheckpoint':
        """Create checkpoint from dictionary."""
        checkpoint = cls(
            checkpoint_id=data["checkpoint_id"],
            name=data["name"],
            description=data.get("description", "")
        )
        checkpoint.created_at = datetime.fromisoformat(data["created_at"])
        checkpoint.files_backed_up = data.get("files_backed_up", [])
        checkpoint.system_state = data.get("system_state", {})
        checkpoint.rollback_actions = data.get("rollback_actions", [])
        checkpoint.metadata = data.get("metadata", {})
        return checkpoint

class RollbackManager:
    """
    Manages system state checkpoints and rollback operations for safe recovery.
    """
    
    def __init__(self, logger: ComplianceLogger):
        """
        Initialize rollback manager.
        
        Args:
            logger: Compliance logger instance
        """
        self.logger = logger
        self.checkpoints: Dict[str, RollbackCheckpoint] = {}
        
        # Configuration
        self.max_checkpoints = 50
        self.max_checkpoint_age_days = 30
        self.backup_compression = True
        
        # Directories
        self.rollback_dir = Path("rollback")
        self.checkpoints_dir = self.rollback_dir / "checkpoints"
        self.backups_dir = self.rollback_dir / "backups"
        
        # Initialize directories
        self._initialize_directories()
        
        # Load existing checkpoints
        self._load_checkpoints()
    
    def _initialize_directories(self):
        """Initialize rollback directories."""
        for directory in [self.rollback_dir, self.checkpoints_dir, self.backups_dir]:
            if not PathUtils.create_directory_safe(directory):
                raise Exception(f"Failed to create rollback directory: {directory}")
    
    def _load_checkpoints(self):
        """Load existing checkpoints from disk."""
        try:
            for checkpoint_file in self.checkpoints_dir.glob("checkpoint_*.json"):
                try:
                    with open(checkpoint_file, 'r') as f:
                        checkpoint_data = json.load(f)
                    
                    checkpoint = RollbackCheckpoint.from_dict(checkpoint_data)
                    self.checkpoints[checkpoint.checkpoint_id] = checkpoint
                    
                except Exception as e:
                    self.logger.log_event("CHECKPOINT_LOAD_FAILED", {
                        "checkpoint_file": str(checkpoint_file),
                        "error": str(e)
                    })
            
            self.logger.log_event("CHECKPOINTS_LOADED", {
                "checkpoint_count": len(self.checkpoints)
            })
            
        except Exception as e:
            self.logger.log_event("CHECKPOINT_LOADING_FAILED", {
                "error": str(e)
            })
    
    def create_checkpoint(self, name: str, description: str = "", 
                         backup_paths: Optional[List[Union[str, Path]]] = None) -> str:
        """
        Create a new system state checkpoint.
        
        Args:
            name: Checkpoint name
            description: Optional description
            backup_paths: Specific paths to backup (defaults to important system files)
            
        Returns:
            Checkpoint ID
        """
        checkpoint_id = f"checkpoint_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        try:
            checkpoint = RollbackCheckpoint(checkpoint_id, name, description)
            
            # Set default backup paths if none provided
            if backup_paths is None:
                backup_paths = self._get_default_backup_paths()
            
            # Create file backups
            self._backup_files(checkpoint, backup_paths)
            
            # Capture system state
            self._capture_system_state(checkpoint)
            
            # Generate rollback actions
            self._generate_rollback_actions(checkpoint)
            
            # Save checkpoint
            self._save_checkpoint(checkpoint)
            
            # Store in memory
            self.checkpoints[checkpoint_id] = checkpoint
            
            # Cleanup old checkpoints
            self._cleanup_old_checkpoints()
            
            self.logger.log_event("CHECKPOINT_CREATED", {
                "checkpoint_id": checkpoint_id,
                "name": name,
                "files_backed_up": len(checkpoint.files_backed_up)
            })
            
            return checkpoint_id
            
        except Exception as e:
            self.logger.log_event("CHECKPOINT_CREATION_FAILED", {
                "checkpoint_id": checkpoint_id,
                "name": name,
                "error": str(e)
            })
            raise Exception(f"Failed to create checkpoint: {str(e)}")
    
    def _get_default_backup_paths(self) -> List[Path]:
        """Get default paths to backup for checkpoints."""
        paths = []
        
        # Configuration files
        for config_file in ["config.json", "*.conf", "*.ini"]:
            paths.extend(Path(".").glob(config_file))
        
        # Work directories
        for work_dir in ["work", "logs", "cache"]:
            work_path = Path(work_dir)
            if work_path.exists():
                paths.append(work_path)
        
        # Agent state files
        for state_file in Path(".").rglob("*state*.json"):
            paths.append(state_file)
        
        return paths
    
    def _backup_files(self, checkpoint: RollbackCheckpoint, backup_paths: List[Union[str, Path]]):
        """Create backups of specified files and directories."""
        checkpoint_backup_dir = self.backups_dir / checkpoint.checkpoint_id
        PathUtils.create_directory_safe(checkpoint_backup_dir)
        
        for path in backup_paths:
            try:
                source_path = PathUtils.normalize_path(path)
                
                if not PathUtils.is_safe_path(source_path):
                    continue
                
                if not source_path.exists():
                    continue
                
                # Create backup entry
                backup_entry = {
                    "original_path": str(source_path),
                    "backup_time": datetime.now().isoformat(),
                    "file_type": "directory" if source_path.is_dir() else "file",
                    "size": self._get_path_size(source_path),
                    "checksum": self._calculate_checksum(source_path) if source_path.is_file() else None
                }
                
                # Determine backup destination
                relative_path = source_path.name
                backup_dest = checkpoint_backup_dir / relative_path
                
                # Create backup
                if source_path.is_file():
                    if PathUtils.copy_file_safe(source_path, backup_dest):
                        backup_entry["backup_path"] = str(backup_dest)
                        backup_entry["backup_success"] = True
                    else:
                        backup_entry["backup_success"] = False
                        backup_entry["backup_error"] = "Failed to copy file"
                
                elif source_path.is_dir():
                    try:
                        shutil.copytree(source_path, backup_dest, dirs_exist_ok=True)
                        backup_entry["backup_path"] = str(backup_dest)
                        backup_entry["backup_success"] = True
                    except Exception as e:
                        backup_entry["backup_success"] = False
                        backup_entry["backup_error"] = str(e)
                
                checkpoint.files_backed_up.append(backup_entry)
                
            except Exception as e:
                self.logger.log_event("FILE_BACKUP_FAILED", {
                    "checkpoint_id": checkpoint.checkpoint_id,
                    "path": str(path),
                    "error": str(e)
                })
    
    def _capture_system_state(self, checkpoint: RollbackCheckpoint):
        """Capture current system state information."""
        try:
            system_state = {
                "timestamp": datetime.now().isoformat(),
                "working_directory": str(Path.cwd()),
                "environment_variables": dict(os.environ) if hasattr(os, 'environ') else {},
                "python_path": sys.path if 'sys' in globals() else [],
                "disk_usage": {}
            }
            
            # Capture disk usage for important directories
            for directory in [".", "work", "logs", "cache"]:
                dir_path = Path(directory)
                if dir_path.exists():
                    usage = PathUtils.get_disk_usage(dir_path)
                    if usage:
                        system_state["disk_usage"][directory] = usage
            
            # Capture file system state
            system_state["file_system"] = {
                "current_files": self._get_current_file_list(),
                "permissions": self._get_file_permissions()
            }
            
            checkpoint.system_state = system_state
            
        except Exception as e:
            self.logger.log_event("SYSTEM_STATE_CAPTURE_FAILED", {
                "checkpoint_id": checkpoint.checkpoint_id,
                "error": str(e)
            })
    
    def _generate_rollback_actions(self, checkpoint: RollbackCheckpoint):
        """Generate rollback actions for the checkpoint."""
        rollback_actions = []
        
        # Generate file restoration actions
        for backup_entry in checkpoint.files_backed_up:
            if backup_entry.get("backup_success", False):
                action = {
                    "type": "restore_file",
                    "source": backup_entry.get("backup_path"),
                    "destination": backup_entry["original_path"],
                    "file_type": backup_entry["file_type"],
                    "original_checksum": backup_entry.get("checksum"),
                    "priority": 1
                }
                rollback_actions.append(action)
        
        # Generate system state restoration actions
        if checkpoint.system_state:
            action = {
                "type": "restore_system_state",
                "system_state": checkpoint.system_state,
                "priority": 2
            }
            rollback_actions.append(action)
        
        # Sort actions by priority
        rollback_actions.sort(key=lambda x: x.get("priority", 999))
        checkpoint.rollback_actions = rollback_actions
    
    def _save_checkpoint(self, checkpoint: RollbackCheckpoint):
        """Save checkpoint to disk."""
        checkpoint_file = self.checkpoints_dir / f"checkpoint_{checkpoint.checkpoint_id}.json"
        
        with open(checkpoint_file, 'w') as f:
            json.dump(checkpoint.to_dict(), f, indent=2, default=str)
    
    def rollback_to_checkpoint(self, checkpoint_id: str) -> bool:
        """
        Rollback system to specified checkpoint.
        
        Args:
            checkpoint_id: Checkpoint ID to rollback to
            
        Returns:
            True if rollback successful, False otherwise
        """
        if checkpoint_id not in self.checkpoints:
            self.logger.log_event("ROLLBACK_CHECKPOINT_NOT_FOUND", {
                "checkpoint_id": checkpoint_id
            })
            return False
        
        checkpoint = self.checkpoints[checkpoint_id]
        
        try:
            self.logger.log_event("ROLLBACK_STARTED", {
                "checkpoint_id": checkpoint_id,
                "checkpoint_name": checkpoint.name,
                "created_at": checkpoint.created_at.isoformat()
            })
            
            # Execute rollback actions
            success_count = 0
            failed_count = 0
            
            for action in checkpoint.rollback_actions:
                try:
                    if self._execute_rollback_action(action):
                        success_count += 1
                    else:
                        failed_count += 1
                        
                except Exception as e:
                    failed_count += 1
                    self.logger.log_event("ROLLBACK_ACTION_FAILED", {
                        "checkpoint_id": checkpoint_id,
                        "action_type": action.get("type", "unknown"),
                        "error": str(e)
                    })
            
            rollback_success = failed_count == 0
            
            self.logger.log_event("ROLLBACK_COMPLETED", {
                "checkpoint_id": checkpoint_id,
                "success": rollback_success,
                "successful_actions": success_count,
                "failed_actions": failed_count
            })
            
            return rollback_success
            
        except Exception as e:
            self.logger.log_event("ROLLBACK_FAILED", {
                "checkpoint_id": checkpoint_id,
                "error": str(e)
            })
            return False
    
    def _execute_rollback_action(self, action: Dict[str, Any]) -> bool:
        """Execute a single rollback action."""
        action_type = action.get("type")
        
        if action_type == "restore_file":
            return self._restore_file(action)
        elif action_type == "restore_system_state":
            return self._restore_system_state(action)
        else:
            self.logger.log_event("UNKNOWN_ROLLBACK_ACTION", {
                "action_type": action_type
            })
            return False
    
    def _restore_file(self, action: Dict[str, Any]) -> bool:
        """Restore a file from backup."""
        try:
            source = Path(action["source"])
            destination = Path(action["destination"])
            
            if not source.exists():
                return False
            
            if action["file_type"] == "file":
                return PathUtils.copy_file_safe(source, destination)
            elif action["file_type"] == "directory":
                if destination.exists():
                    shutil.rmtree(destination)
                shutil.copytree(source, destination)
                return True
            
            return False
            
        except Exception:
            return False
    
    def _restore_system_state(self, action: Dict[str, Any]) -> bool:
        """Restore system state (limited restoration for safety)."""
        try:
            # For safety, only restore working directory
            system_state = action.get("system_state", {})
            original_wd = system_state.get("working_directory")
            
            if original_wd and Path(original_wd).exists():
                os.chdir(original_wd)
            
            return True
            
        except Exception:
            return False
    
    def _get_path_size(self, path: Path) -> int:
        """Get size of file or directory."""
        try:
            if path.is_file():
                return path.stat().st_size
            elif path.is_dir():
                total_size = 0
                for file_path in path.rglob("*"):
                    if file_path.is_file():
                        total_size += file_path.stat().st_size
                return total_size
            return 0
        except Exception:
            return 0
    
    def _calculate_checksum(self, file_path: Path) -> Optional[str]:
        """Calculate MD5 checksum of file."""
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return None
    
    def _get_current_file_list(self) -> List[str]:
        """Get list of current files in system."""
        try:
            files = []
            for file_path in Path(".").rglob("*"):
                if file_path.is_file():
                    files.append(str(file_path))
            return files[:1000]  # Limit to prevent huge lists
        except Exception:
            return []
    
    def _get_file_permissions(self) -> Dict[str, str]:
        """Get file permissions for important files."""
        try:
            permissions = {}
            for file_path in Path(".").glob("*"):
                if file_path.is_file():
                    try:
                        stat_info = file_path.stat()
                        permissions[str(file_path)] = oct(stat_info.st_mode)[-3:]
                    except Exception:
                        continue
            return permissions
        except Exception:
            return {}
    
    def _cleanup_old_checkpoints(self):
        """Clean up old checkpoints based on age and count limits."""
        try:
            # Sort checkpoints by creation time
            sorted_checkpoints = sorted(
                self.checkpoints.values(),
                key=lambda cp: cp.created_at,
                reverse=True
            )
            
            # Remove excess checkpoints
            if len(sorted_checkpoints) > self.max_checkpoints:
                excess_checkpoints = sorted_checkpoints[self.max_checkpoints:]
                for checkpoint in excess_checkpoints:
                    self._remove_checkpoint(checkpoint.checkpoint_id)
            
            # Remove old checkpoints
            cutoff_date = datetime.now() - timedelta(days=self.max_checkpoint_age_days)
            for checkpoint in sorted_checkpoints:
                if checkpoint.created_at < cutoff_date:
                    self._remove_checkpoint(checkpoint.checkpoint_id)
            
        except Exception as e:
            self.logger.log_event("CHECKPOINT_CLEANUP_FAILED", {
                "error": str(e)
            })
    
    def _remove_checkpoint(self, checkpoint_id: str):
        """Remove a checkpoint and its associated files."""
        try:
            # Remove from memory
            if checkpoint_id in self.checkpoints:
                del self.checkpoints[checkpoint_id]
            
            # Remove checkpoint file
            checkpoint_file = self.checkpoints_dir / f"checkpoint_{checkpoint_id}.json"
            if checkpoint_file.exists():
                checkpoint_file.unlink()
            
            # Remove backup directory
            backup_dir = self.backups_dir / checkpoint_id
            if backup_dir.exists():
                shutil.rmtree(backup_dir)
            
            self.logger.log_event("CHECKPOINT_REMOVED", {
                "checkpoint_id": checkpoint_id
            })
            
        except Exception as e:
            self.logger.log_event("CHECKPOINT_REMOVAL_FAILED", {
                "checkpoint_id": checkpoint_id,
                "error": str(e)
            })
    
    def list_checkpoints(self) -> List[Dict[str, Any]]:
        """Get list of all checkpoints."""
        checkpoints = []
        for checkpoint in sorted(self.checkpoints.values(), key=lambda cp: cp.created_at, reverse=True):
            checkpoints.append({
                "checkpoint_id": checkpoint.checkpoint_id,
                "name": checkpoint.name,
                "description": checkpoint.description,
                "created_at": checkpoint.created_at.isoformat(),
                "files_backed_up": len(checkpoint.files_backed_up),
                "rollback_actions": len(checkpoint.rollback_actions)
            })
        return checkpoints
    
    def get_checkpoint_info(self, checkpoint_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a checkpoint."""
        if checkpoint_id not in self.checkpoints:
            return None
        
        checkpoint = self.checkpoints[checkpoint_id]
        return checkpoint.to_dict()
    
    def validate_checkpoint(self, checkpoint_id: str) -> Dict[str, Any]:
        """Validate that a checkpoint is still viable for rollback."""
        if checkpoint_id not in self.checkpoints:
            return {"valid": False, "reason": "Checkpoint not found"}
        
        checkpoint = self.checkpoints[checkpoint_id]
        validation_result = {
            "valid": True,
            "issues": [],
            "warnings": []
        }
        
        # Check if backup files still exist
        for backup_entry in checkpoint.files_backed_up:
            if backup_entry.get("backup_success", False):
                backup_path = Path(backup_entry.get("backup_path", ""))
                if not backup_path.exists():
                    validation_result["issues"].append(
                        f"Backup file missing: {backup_path}"
                    )
        
        # Check if checkpoint is too old
        age_days = (datetime.now() - checkpoint.created_at).days
        if age_days > self.max_checkpoint_age_days:
            validation_result["warnings"].append(
                f"Checkpoint is {age_days} days old"
            )
        
        # Mark as invalid if critical issues found
        if validation_result["issues"]:
            validation_result["valid"] = False
            validation_result["reason"] = "Missing backup files"
        
        return validation_result

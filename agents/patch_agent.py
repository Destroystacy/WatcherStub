"""
Patch management agent that handles system updates and patch application.
Monitors for available patches and manages the patch application process.
"""

import json
import subprocess
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from pathlib import Path

from .base_agent import BaseAgent, ValidationMixin, RetryMixin

class PatchAgent(BaseAgent, ValidationMixin, RetryMixin):
    """
    Agent responsible for patch management, monitoring, and application.
    """
    
    def __init__(self, name: str, config: Dict[str, Any], logger):
        """Initialize patch agent with configuration."""
        super().__init__(name, config, logger)
        
        # Patch-specific state
        self.available_patches = []
        self.applied_patches = []
        self.failed_patches = []
        self.last_patch_check = None
        
        # Configuration
        self.patch_sources = self.agent_config.get("patch_sources", ["security_patches", "bug_fixes"])
        self.auto_apply = self.agent_config.get("auto_apply", False)
        self.check_interval = self.agent_config.get("check_interval", 3600)  # 1 hour
        self.patch_timeout = self.agent_config.get("timeout", 300)  # 5 minutes
        
        # Work directories
        self.patches_dir = self.work_dir / "patches"
        self.backups_dir = self.work_dir / "backups"
        self.patches_dir.mkdir(exist_ok=True)
        self.backups_dir.mkdir(exist_ok=True)
        
        # Load patch history
        self._load_patch_history()
    
    def _load_patch_history(self):
        """Load patch application history from disk."""
        history_file = self.work_dir / "patch_history.json"
        if history_file.exists():
            try:
                with open(history_file, 'r') as f:
                    history = json.load(f)
                    self.applied_patches = history.get("applied", [])
                    self.failed_patches = history.get("failed", [])
                    
                self.logger.log_event("PATCH_HISTORY_LOADED", {
                    "agent_name": self.name,
                    "applied_count": len(self.applied_patches),
                    "failed_count": len(self.failed_patches)
                })
                
            except Exception as e:
                self.logger.log_event("PATCH_HISTORY_LOAD_FAILED", {
                    "agent_name": self.name,
                    "error": str(e)
                })
    
    def _save_patch_history(self):
        """Save patch application history to disk."""
        history_file = self.work_dir / "patch_history.json"
        history = {
            "applied": self.applied_patches,
            "failed": self.failed_patches,
            "last_updated": datetime.now().isoformat()
        }
        
        try:
            with open(history_file, 'w') as f:
                json.dump(history, f, indent=2, default=str)
        except Exception as e:
            self.logger.log_event("PATCH_HISTORY_SAVE_FAILED", {
                "agent_name": self.name,
                "error": str(e)
            })
    
    def execute(self) -> Dict[str, Any]:
        """Execute patch management cycle."""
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
                "available_patches": [],
                "applied_patches": [],
                "check_time": datetime.now().isoformat()
            },
            "errors": []
        }
        
        try:
            # Check if it's time to check for patches
            if self._should_check_patches():
                self.logger.log_event("PATCH_CHECK_START", {
                    "agent_name": self.name,
                    "sources": self.patch_sources
                })
                
                # Check for available patches
                available_patches = self._check_available_patches()
                self.available_patches = available_patches
                result["data"]["available_patches"] = available_patches
                
                # If patches are available, set triggered
                if available_patches:
                    result["triggered"] = True
                    
                    self.logger.log_event("PATCHES_AVAILABLE", {
                        "agent_name": self.name,
                        "patch_count": len(available_patches),
                        "patches": [p["id"] for p in available_patches]
                    })
                    
                    # Apply patches if auto-apply is enabled
                    if self.auto_apply:
                        applied_patches = self._apply_patches(available_patches)
                        result["data"]["applied_patches"] = applied_patches
                
                self.last_patch_check = datetime.now()
            else:
                result["status"] = "skipped_interval"
                
        except Exception as e:
            error_msg = str(e)
            result["errors"].append(error_msg)
            result["status"] = "failed"
            
            self.logger.log_event("PATCH_EXECUTION_FAILED", {
                "agent_name": self.name,
                "error": error_msg
            })
        
        self.post_execute_cleanup(result)
        return result
    
    def _should_check_patches(self) -> bool:
        """Determine if it's time to check for patches."""
        if not self.last_patch_check:
            return True
        
        time_since_check = datetime.now() - self.last_patch_check
        return time_since_check.total_seconds() >= self.check_interval
    
    def _check_available_patches(self) -> List[Dict[str, Any]]:
        """Check for available patches from configured sources."""
        all_patches = []
        
        for source in self.patch_sources:
            try:
                patches = self._check_patch_source(source)
                all_patches.extend(patches)
                
                self.logger.log_event("PATCH_SOURCE_CHECKED", {
                    "agent_name": self.name,
                    "source": source,
                    "patches_found": len(patches)
                })
                
            except Exception as e:
                self.logger.log_event("PATCH_SOURCE_CHECK_FAILED", {
                    "agent_name": self.name,
                    "source": source,
                    "error": str(e)
                })
        
        # Filter out already applied patches
        applied_patch_ids = {p["id"] for p in self.applied_patches}
        new_patches = [p for p in all_patches if p["id"] not in applied_patch_ids]
        
        return new_patches
    
    def _check_patch_source(self, source: str) -> List[Dict[str, Any]]:
        """Check a specific patch source for available patches."""
        # In a real implementation, this would connect to patch repositories
        # For demonstration, we'll simulate patch availability
        
        patches = []
        
        if source == "security_patches":
            # Simulate security patches
            patches.append({
                "id": f"security_patch_{datetime.now().strftime('%Y%m%d')}",
                "type": "security",
                "severity": "high",
                "description": "Security patch for known vulnerability",
                "size": 1024 * 1024,  # 1MB
                "release_date": datetime.now().isoformat(),
                "source": source
            })
            
        elif source == "bug_fixes":
            # Simulate bug fix patches
            patches.append({
                "id": f"bugfix_patch_{datetime.now().strftime('%Y%m%d')}",
                "type": "bugfix",
                "severity": "medium",
                "description": "Bug fix patch for stability improvements",
                "size": 512 * 1024,  # 512KB
                "release_date": datetime.now().isoformat(),
                "source": source
            })
        
        return patches
    
    def _apply_patches(self, patches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Apply a list of patches."""
        applied_patches = []
        
        for patch in patches:
            try:
                self.logger.log_event("PATCH_APPLICATION_START", {
                    "agent_name": self.name,
                    "patch_id": patch["id"],
                    "patch_type": patch["type"]
                })
                
                # Create backup before applying patch
                backup_result = self._create_backup(patch)
                
                # Apply the patch
                apply_result = self._apply_single_patch(patch)
                
                if apply_result["success"]:
                    # Mark as applied
                    applied_patch = {
                        **patch,
                        "applied_at": datetime.now().isoformat(),
                        "backup_location": backup_result.get("backup_path"),
                        "apply_result": apply_result
                    }
                    
                    self.applied_patches.append(applied_patch)
                    applied_patches.append(applied_patch)
                    
                    self.logger.log_event("PATCH_APPLICATION_SUCCESS", {
                        "agent_name": self.name,
                        "patch_id": patch["id"]
                    })
                else:
                    # Mark as failed
                    failed_patch = {
                        **patch,
                        "failed_at": datetime.now().isoformat(),
                        "failure_reason": apply_result.get("error"),
                        "backup_location": backup_result.get("backup_path")
                    }
                    
                    self.failed_patches.append(failed_patch)
                    
                    self.logger.log_event("PATCH_APPLICATION_FAILED", {
                        "agent_name": self.name,
                        "patch_id": patch["id"],
                        "error": apply_result.get("error")
                    })
                
            except Exception as e:
                self.logger.log_event("PATCH_APPLICATION_ERROR", {
                    "agent_name": self.name,
                    "patch_id": patch["id"],
                    "error": str(e)
                })
        
        # Save updated patch history
        self._save_patch_history()
        
        return applied_patches
    
    def _create_backup(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        """Create a backup before applying a patch."""
        try:
            backup_name = f"backup_{patch['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            backup_path = self.backups_dir / backup_name
            
            # In a real implementation, this would backup affected files
            # For demonstration, create a backup metadata file
            backup_info = {
                "patch_id": patch["id"],
                "backup_time": datetime.now().isoformat(),
                "backup_path": str(backup_path)
            }
            
            with open(backup_path.with_suffix(".json"), 'w') as f:
                json.dump(backup_info, f, indent=2)
            
            self.logger.log_event("PATCH_BACKUP_CREATED", {
                "agent_name": self.name,
                "patch_id": patch["id"],
                "backup_path": str(backup_path)
            })
            
            return {"success": True, "backup_path": str(backup_path)}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _apply_single_patch(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        """Apply a single patch."""
        try:
            # In a real implementation, this would:
            # 1. Download the patch if needed
            # 2. Verify patch integrity
            # 3. Apply the patch using appropriate tools
            # 4. Verify successful application
            
            # For demonstration, simulate patch application
            time.sleep(1)  # Simulate patch application time
            
            # Simulate success/failure based on patch type
            if patch["type"] == "security":
                # Security patches have high priority and success rate
                success_rate = 0.95
            else:
                success_rate = 0.85
            
            import random
            success = random.random() < success_rate
            
            if success:
                return {
                    "success": True,
                    "applied_at": datetime.now().isoformat(),
                    "details": f"Successfully applied {patch['type']} patch"
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to apply {patch['type']} patch - simulated failure"
                }
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def validate_config(self) -> bool:
        """Validate patch agent configuration."""
        required_keys = []  # No strictly required keys for basic operation
        
        if not self.validate_required_config(required_keys):
            return False
        
        # Validate patch sources
        if not self.patch_sources:
            self.logger.log_event("PATCH_NO_SOURCES", {
                "agent_name": self.name
            })
            return False
        
        # Validate intervals
        if self.check_interval < 60:  # Minimum 1 minute
            self.logger.log_event("PATCH_INVALID_INTERVAL", {
                "agent_name": self.name,
                "interval": self.check_interval
            })
            return False
        
        return True
    
    def get_patch_status(self) -> Dict[str, Any]:
        """Get detailed patch status information."""
        return {
            "available_patches_count": len(self.available_patches),
            "applied_patches_count": len(self.applied_patches),
            "failed_patches_count": len(self.failed_patches),
            "last_check": self.last_patch_check.isoformat() if self.last_patch_check else None,
            "auto_apply_enabled": self.auto_apply,
            "patch_sources": self.patch_sources,
            "check_interval": self.check_interval,
            "recent_patches": self.available_patches[-5:] if self.available_patches else []
        }
    
    def rollback_patch(self, patch_id: str) -> bool:
        """Rollback a previously applied patch."""
        try:
            # Find the applied patch
            applied_patch = None
            for patch in self.applied_patches:
                if patch["id"] == patch_id:
                    applied_patch = patch
                    break
            
            if not applied_patch:
                self.logger.log_event("PATCH_ROLLBACK_NOT_FOUND", {
                    "agent_name": self.name,
                    "patch_id": patch_id
                })
                return False
            
            # Restore from backup
            backup_path = applied_patch.get("backup_location")
            if backup_path and Path(backup_path).exists():
                # In a real implementation, restore files from backup
                self.logger.log_event("PATCH_ROLLBACK_SUCCESS", {
                    "agent_name": self.name,
                    "patch_id": patch_id,
                    "backup_path": backup_path
                })
                return True
            else:
                self.logger.log_event("PATCH_ROLLBACK_NO_BACKUP", {
                    "agent_name": self.name,
                    "patch_id": patch_id
                })
                return False
                
        except Exception as e:
            self.logger.log_event("PATCH_ROLLBACK_FAILED", {
                "agent_name": self.name,
                "patch_id": patch_id,
                "error": str(e)
            })
            return False

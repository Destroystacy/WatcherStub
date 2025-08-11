"""
Registry management for upstream reporting and synchronization.
Handles communication with external compliance and monitoring systems.
"""

import json
import time
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

from .logger import ComplianceLogger

# Import the new registry sync module
try:
    import registry_sync
    REGISTRY_SYNC_AVAILABLE = True
except ImportError:
    REGISTRY_SYNC_AVAILABLE = False

class RegistryManager:
    """
    Manages registry operations for upstream reporting and sync coordination.
    """
    
    def __init__(self, config: Dict[str, Any], logger: ComplianceLogger):
        """Initialize registry manager with configuration."""
        self.config = config
        self.logger = logger
        self.enabled = config.get("enabled", True)
        self.registry_url = config.get("url", "")
        self.sync_interval = config.get("sync_interval", 300)  # 5 minutes
        self.local_cache_path = Path("registry_cache")
        
        # Registry state
        self.last_sync = None
        self.sync_failures = 0
        self.pending_reports = []
        
        self._ensure_cache_directory()
        self._load_pending_reports()
    
    def _ensure_cache_directory(self):
        """Ensure registry cache directory exists."""
        self.local_cache_path.mkdir(exist_ok=True)
    
    def _load_pending_reports(self):
        """Load any pending reports from disk."""
        pending_file = self.local_cache_path / "pending_reports.json"
        if pending_file.exists():
            try:
                with open(pending_file, 'r') as f:
                    self.pending_reports = json.load(f)
                self.logger.log_event("PENDING_REPORTS_LOADED", {
                    "count": len(self.pending_reports)
                })
            except Exception as e:
                self.logger.log_event("PENDING_REPORTS_LOAD_FAILED", {
                    "error": str(e)
                })
    
    def _save_pending_reports(self):
        """Save pending reports to disk."""
        pending_file = self.local_cache_path / "pending_reports.json"
        try:
            with open(pending_file, 'w') as f:
                json.dump(self.pending_reports, f, indent=2, default=str)
        except Exception as e:
            self.logger.log_event("PENDING_REPORTS_SAVE_FAILED", {
                "error": str(e)
            })
    
    def report_execution(self, execution_record: Dict[str, Any]):
        """Report execution results to the registry."""
        if not self.enabled:
            return
        
        report = {
            "type": "execution_report",
            "timestamp": datetime.now().isoformat(),
            "execution_record": execution_record,
            "system_info": self._get_system_info()
        }
        
        self.logger.log_event("REGISTRY_REPORT_CREATED", {
            "execution_id": execution_record.get("execution_id"),
            "triggered": execution_record.get("triggered", False)
        })
        
        # Use enhanced registry sync if available
        if REGISTRY_SYNC_AVAILABLE and execution_record.get("results"):
            self._sync_with_enhanced_registry(execution_record)
        
        # Try immediate submission
        if self._submit_report(report):
            self.logger.log_event("REGISTRY_REPORT_SUBMITTED", {
                "execution_id": execution_record.get("execution_id")
            })
        else:
            # Queue for later submission
            self.pending_reports.append(report)
            self._save_pending_reports()
            self.logger.log_event("REGISTRY_REPORT_QUEUED", {
                "execution_id": execution_record.get("execution_id"),
                "pending_count": len(self.pending_reports)
            })
    
    def _submit_report(self, report: Dict[str, Any]) -> bool:
        """Submit a report to the registry. Returns True if successful."""
        if not self.registry_url:
            # No registry URL configured - simulate success
            self.logger.log_event("REGISTRY_REPORT_SIMULATED", {
                "report_type": report.get("type")
            })
            return True
        
        try:
            # In a real implementation, this would make HTTP requests
            # For now, we'll save to local files as a fallback
            self._save_report_locally(report)
            return True
            
        except Exception as e:
            self.logger.log_event("REGISTRY_SUBMISSION_FAILED", {
                "error": str(e),
                "report_type": report.get("type")
            })
            return False
    
    def _save_report_locally(self, report: Dict[str, Any]):
        """Save report to local storage as backup."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        report_file = self.local_cache_path / f"report_{timestamp}.json"
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
    
    def sync_with_registry(self) -> bool:
        """Synchronize with the registry and submit pending reports."""
        if not self.enabled:
            return True
        
        self.logger.log_event("REGISTRY_SYNC_START", {
            "pending_reports": len(self.pending_reports)
        })
        
        sync_success = True
        submitted_reports = []
        
        # Submit pending reports
        for report in self.pending_reports:
            if self._submit_report(report):
                submitted_reports.append(report)
            else:
                sync_success = False
        
        # Remove successfully submitted reports
        for report in submitted_reports:
            self.pending_reports.remove(report)
        
        if submitted_reports:
            self._save_pending_reports()
        
        # Update sync status
        if sync_success:
            self.last_sync = datetime.now()
            self.sync_failures = 0
            self.logger.log_event("REGISTRY_SYNC_SUCCESS", {
                "submitted_reports": len(submitted_reports),
                "remaining_pending": len(self.pending_reports)
            })
        else:
            self.sync_failures += 1
            self.logger.log_event("REGISTRY_SYNC_PARTIAL_FAILURE", {
                "submitted_reports": len(submitted_reports),
                "failed_reports": len(self.pending_reports),
                "consecutive_failures": self.sync_failures
            })
        
        return sync_success
    
    def get_registry_updates(self) -> List[Dict[str, Any]]:
        """Check for updates from the registry."""
        if not self.enabled:
            return []
        
        # In a real implementation, this would query the registry API
        # For now, return empty list
        return []
    
    def report_agent_status(self, agent_name: str, status: Dict[str, Any]):
        """Report individual agent status to registry."""
        if not self.enabled:
            return
        
        report = {
            "type": "agent_status",
            "timestamp": datetime.now().isoformat(),
            "agent_name": agent_name,
            "status": status
        }
        
        self._submit_report(report)
    
    def _get_system_info(self) -> Dict[str, Any]:
        """Get system information for reports."""
        return {
            "registry_manager_version": "1.0.0",
            "sync_interval": self.sync_interval,
            "last_sync": self.last_sync.isoformat() if self.last_sync else None,
            "pending_reports_count": len(self.pending_reports)
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get registry manager status."""
        return {
            "enabled": self.enabled,
            "registry_url": self.registry_url,
            "last_sync": self.last_sync.isoformat() if self.last_sync else None,
            "sync_failures": self.sync_failures,
            "pending_reports": len(self.pending_reports),
            "sync_interval": self.sync_interval
        }
    
    def cleanup_old_reports(self, days_to_keep: int = 30):
        """Clean up old local report files."""
        if not self.local_cache_path.exists():
            return
        
        cutoff_time = time.time() - (days_to_keep * 24 * 60 * 60)
        cleaned_count = 0
        
        try:
            for report_file in self.local_cache_path.glob("report_*.json"):
                if report_file.stat().st_mtime < cutoff_time:
                    report_file.unlink()
                    cleaned_count += 1
            
            if cleaned_count > 0:
                self.logger.log_event("REGISTRY_CLEANUP_COMPLETED", {
                    "files_cleaned": cleaned_count,
                    "days_kept": days_to_keep
                })
                
        except Exception as e:
            self.logger.log_event("REGISTRY_CLEANUP_FAILED", {
                "error": str(e)
            })
    
    def _sync_with_enhanced_registry(self, execution_record: Dict[str, Any]):
        """Sync execution results using the enhanced registry sync module."""
        if not REGISTRY_SYNC_AVAILABLE:
            return
        
        try:
            # Process each agent result for registry sync
            for agent_name, result in execution_record.get("results", {}).items():
                if result.get("triggered", False):
                    # Format result for registry sync
                    patch_result = {
                        "input": {
                            "module": agent_name,
                            "registry_ref": f"REG-{agent_name.upper()}-{execution_record.get('execution_id', 'unknown')}"
                        },
                        "status": result.get("status", "UNKNOWN").upper(),
                        "patch_id": execution_record.get("execution_id"),
                        "execution_time": execution_record.get("end_time").isoformat() if execution_record.get("end_time") else None,
                        "validation": {
                            "passed": result.get("status") not in ["failed", "error"]
                        },
                        "rollback_info": {
                            "available": True
                        }
                    }
                    
                    # Call enhanced registry sync
                    registry_entry = registry_sync.sync_registry(
                        patch_result, 
                        dry_run=execution_record.get("dry_run", False)
                    )
                    
                    self.logger.log_event("ENHANCED_REGISTRY_SYNC", {
                        "agent_name": agent_name,
                        "execution_id": execution_record.get("execution_id"),
                        "registry_entry": registry_entry
                    })
                    
        except Exception as e:
            self.logger.log_event("ENHANCED_REGISTRY_SYNC_FAILED", {
                "execution_id": execution_record.get("execution_id"),
                "error": str(e)
            })

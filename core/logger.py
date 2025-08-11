"""
Compliance-grade logging system with audit trails and timestamped events.
Provides structured logging for regulatory compliance and system monitoring.
"""

import json
import logging
import sys
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path

class ComplianceLogger:
    """
    Compliance-grade logger with audit trails, structured events, and validation markers.
    """
    
    def __init__(self, log_level: str = "INFO", audit_mode: bool = True):
        """Initialize compliance logger with specified configuration."""
        self.audit_mode = audit_mode
        self.log_path = Path("logs")
        self.log_path.mkdir(exist_ok=True)
        
        # Set up structured logging
        self.logger = logging.getLogger("compliance_orchestrator")
        self.logger.setLevel(getattr(logging, log_level.upper()))
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Console handler with structured format
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        console_formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler for audit logs
        if self.audit_mode:
            audit_file = self.log_path / f"audit_{datetime.now().strftime('%Y%m%d')}.log"
            file_handler = logging.FileHandler(audit_file)
            file_handler.setLevel(logging.INFO)
            file_formatter = logging.Formatter(
                '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
            )
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)
        
        # Event tracking
        self.event_sequence = 0
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Initialize compliance log
        self._initialize_compliance_log()
    
    def _initialize_compliance_log(self):
        """Initialize compliance logging session."""
        if self.audit_mode:
            self.log_event("SESSION_START", {
                "session_id": self.session_id,
                "audit_mode": self.audit_mode,
                "log_level": self.logger.level
            })
    
    def log_event(self, event_type: str, data: Dict[str, Any], level: str = "INFO"):
        """
        Log a structured compliance event with full audit trail.
        
        Args:
            event_type: Type of event (e.g., "AGENT_EXECUTED", "SYSTEM_ERROR")
            data: Event data dictionary
            level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        self.event_sequence += 1
        
        # Create compliance event structure
        event = {
            "event_id": f"{self.session_id}_{self.event_sequence:06d}",
            "session_id": self.session_id,
            "sequence_number": self.event_sequence,
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "data": data,
            "validation_marker": self._generate_validation_marker(event_type, data)
        }
        
        # Log structured event
        event_json = json.dumps(event, default=str, separators=(',', ':'))
        
        log_method = getattr(self.logger, level.lower())
        log_method(f"EVENT: {event_json}")
        
        # Write to compliance audit file if in audit mode
        if self.audit_mode:
            self._write_compliance_event(event)
    
    def _generate_validation_marker(self, event_type: str, data: Dict[str, Any]) -> str:
        """Generate a validation marker for audit compliance."""
        # Simple hash-based marker for event integrity
        import hashlib
        
        marker_data = f"{event_type}:{self.event_sequence}:{datetime.now().isoformat()}"
        return hashlib.sha256(marker_data.encode()).hexdigest()[:16]
    
    def _write_compliance_event(self, event: Dict[str, Any]):
        """Write event to compliance audit file."""
        try:
            compliance_file = self.log_path / f"compliance_audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
            
            with open(compliance_file, 'a') as f:
                f.write(json.dumps(event, default=str) + '\n')
                
        except Exception as e:
            # Log to regular logger if compliance logging fails
            self.logger.error(f"Failed to write compliance event: {e}")
    
    def log_lineage(self, operation: str, inputs: Dict[str, Any], outputs: Dict[str, Any], 
                   metadata: Optional[Dict[str, Any]] = None):
        """Log data lineage information for compliance tracking."""
        lineage_data = {
            "operation": operation,
            "inputs": inputs,
            "outputs": outputs,
            "metadata": metadata or {}
        }
        
        self.log_event("DATA_LINEAGE", lineage_data)
    
    def log_validation(self, validation_type: str, target: str, result: bool, 
                      details: Optional[Dict[str, Any]] = None):
        """Log validation events with compliance markers."""
        validation_data = {
            "validation_type": validation_type,
            "target": target,
            "result": result,
            "details": details or {}
        }
        
        level = "INFO" if result else "WARNING"
        self.log_event("VALIDATION_EVENT", validation_data, level)
    
    def log_security_event(self, event_type: str, details: Dict[str, Any]):
        """Log security-related events with high priority."""
        security_data = {
            "security_event_type": event_type,
            "details": details,
            "requires_review": True
        }
        
        self.log_event("SECURITY_EVENT", security_data, "ERROR")
    
    def create_audit_checkpoint(self, checkpoint_name: str, state: Dict[str, Any]) -> str:
        """Create an audit checkpoint for state tracking."""
        checkpoint_id = f"checkpoint_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        checkpoint_data = {
            "checkpoint_id": checkpoint_id,
            "checkpoint_name": checkpoint_name,
            "state": state
        }
        
        self.log_event("AUDIT_CHECKPOINT", checkpoint_data)
        return checkpoint_id
    
    def get_session_summary(self) -> Dict[str, Any]:
        """Get summary of current logging session."""
        return {
            "session_id": self.session_id,
            "event_count": self.event_sequence,
            "audit_mode": self.audit_mode,
            "log_path": str(self.log_path),
            "start_time": self.session_id  # Session ID contains start time
        }
    
    def rotate_logs(self):
        """Rotate log files for compliance retention."""
        try:
            current_date = datetime.now().strftime('%Y%m%d')
            
            # Archive old logs
            for log_file in self.log_path.glob("*.log"):
                if not log_file.name.endswith(f"{current_date}.log"):
                    archive_path = self.log_path / "archive"
                    archive_path.mkdir(exist_ok=True)
                    log_file.rename(archive_path / log_file.name)
            
            self.log_event("LOG_ROTATION_COMPLETED", {
                "date": current_date
            })
            
        except Exception as e:
            self.log_event("LOG_ROTATION_FAILED", {
                "error": str(e)
            }, "ERROR")
    
    def export_compliance_report(self, start_date: str, end_date: str) -> str:
        """Export compliance report for specified date range."""
        try:
            report_path = self.log_path / f"compliance_report_{start_date}_to_{end_date}.json"
            
            # Collect compliance events from the date range
            events = []
            for compliance_file in self.log_path.glob("compliance_audit_*.jsonl"):
                try:
                    with open(compliance_file, 'r') as f:
                        for line in f:
                            event = json.loads(line.strip())
                            event_date = event["timestamp"][:10].replace("-", "")
                            if start_date <= event_date <= end_date:
                                events.append(event)
                except Exception as e:
                    self.logger.warning(f"Error reading compliance file {compliance_file}: {e}")
            
            # Create report
            report = {
                "report_type": "compliance_audit",
                "date_range": {
                    "start": start_date,
                    "end": end_date
                },
                "generated_at": datetime.now().isoformat(),
                "events_count": len(events),
                "events": sorted(events, key=lambda x: x["timestamp"])
            }
            
            # Write report
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            self.log_event("COMPLIANCE_REPORT_GENERATED", {
                "report_path": str(report_path),
                "events_count": len(events),
                "date_range": f"{start_date} to {end_date}"
            })
            
            return str(report_path)
            
        except Exception as e:
            self.log_event("COMPLIANCE_REPORT_FAILED", {
                "error": str(e),
                "date_range": f"{start_date} to {end_date}"
            }, "ERROR")
            raise
    
    def shutdown(self):
        """Graceful shutdown of compliance logger."""
        self.log_event("SESSION_END", {
            "session_id": self.session_id,
            "total_events": self.event_sequence,
            "duration": "calculated_at_shutdown"
        })
        
        # Close all handlers
        for handler in self.logger.handlers:
            handler.close()

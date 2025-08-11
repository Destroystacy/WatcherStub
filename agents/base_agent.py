"""
Base agent class that defines the interface and common functionality
for all orchestration agents.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path

from core.logger import ComplianceLogger

class BaseAgent(ABC):
    """
    Abstract base class for all orchestration agents.
    Defines the common interface and shared functionality.
    """
    
    def __init__(self, name: str, config: Dict[str, Any], logger: ComplianceLogger):
        """Initialize base agent with common properties."""
        self.name = name
        self.config = config
        self.logger = logger
        
        # Agent state
        self.enabled = config.get("enabled", True)
        self.critical = config.get("critical", False)
        self.last_execution = None
        self.execution_count = 0
        self.errors = []
        
        # Agent-specific config
        self.agent_config = config.get("config", {})
        
        # Work directory
        self.work_dir = Path("work") / self.name
        self.work_dir.mkdir(parents=True, exist_ok=True)
        
        self._initialize()
    
    def _initialize(self):
        """Initialize agent-specific resources. Override in subclasses."""
        pass
    
    @abstractmethod
    def execute(self) -> Dict[str, Any]:
        """
        Execute the agent's primary function.
        
        Returns:
            Dictionary with execution results including:
            - triggered: bool indicating if trigger conditions were met
            - status: execution status
            - data: any relevant execution data
            - errors: list of any errors encountered
        """
        pass
    
    @abstractmethod
    def validate_config(self) -> bool:
        """
        Validate agent configuration.
        
        Returns:
            True if configuration is valid, False otherwise
        """
        pass
    
    def pre_execute_check(self) -> bool:
        """
        Perform pre-execution checks.
        
        Returns:
            True if agent should execute, False otherwise
        """
        if not self.enabled:
            self.logger.log_event("AGENT_DISABLED", {
                "agent_name": self.name
            })
            return False
        
        if not self.validate_config():
            self.logger.log_event("AGENT_CONFIG_INVALID", {
                "agent_name": self.name
            })
            return False
        
        return True
    
    def post_execute_cleanup(self, result: Dict[str, Any]):
        """Perform post-execution cleanup and logging."""
        self.last_execution = datetime.now()
        self.execution_count += 1
        
        # Log execution result
        self.logger.log_event("AGENT_EXECUTION_COMPLETE", {
            "agent_name": self.name,
            "execution_count": self.execution_count,
            "result": result
        })
        
        # Track errors
        if result.get("errors"):
            self.errors.extend(result["errors"])
            # Keep only last 10 errors
            self.errors = self.errors[-10:]
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status."""
        return {
            "name": self.name,
            "type": self.__class__.__name__,
            "enabled": self.enabled,
            "critical": self.critical,
            "last_execution": self.last_execution.isoformat() if self.last_execution else None,
            "execution_count": self.execution_count,
            "recent_errors": self.errors[-5:] if self.errors else [],
            "config_valid": self.validate_config()
        }
    
    def create_work_file(self, filename: str, content: str) -> Path:
        """Create a work file in the agent's work directory."""
        file_path = self.work_dir / filename
        
        try:
            with open(file_path, 'w') as f:
                f.write(content)
            
            self.logger.log_event("AGENT_WORK_FILE_CREATED", {
                "agent_name": self.name,
                "file_path": str(file_path),
                "file_size": len(content)
            })
            
            return file_path
            
        except Exception as e:
            self.logger.log_event("AGENT_WORK_FILE_FAILED", {
                "agent_name": self.name,
                "file_path": str(file_path),
                "error": str(e)
            })
            raise
    
    def read_work_file(self, filename: str) -> Optional[str]:
        """Read a work file from the agent's work directory."""
        file_path = self.work_dir / filename
        
        if not file_path.exists():
            return None
        
        try:
            with open(file_path, 'r') as f:
                return f.read()
        except Exception as e:
            self.logger.log_event("AGENT_WORK_FILE_READ_FAILED", {
                "agent_name": self.name,
                "file_path": str(file_path),
                "error": str(e)
            })
            return None
    
    def cleanup_work_files(self, max_age_days: int = 7):
        """Clean up old work files."""
        import time
        
        cutoff_time = time.time() - (max_age_days * 24 * 60 * 60)
        cleaned_count = 0
        
        try:
            for file_path in self.work_dir.iterdir():
                if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
                    file_path.unlink()
                    cleaned_count += 1
            
            if cleaned_count > 0:
                self.logger.log_event("AGENT_WORK_FILES_CLEANED", {
                    "agent_name": self.name,
                    "files_cleaned": cleaned_count,
                    "max_age_days": max_age_days
                })
                
        except Exception as e:
            self.logger.log_event("AGENT_WORK_FILES_CLEANUP_FAILED", {
                "agent_name": self.name,
                "error": str(e)
            })
    
    def shutdown(self):
        """Graceful shutdown of the agent."""
        self.logger.log_event("AGENT_SHUTDOWN", {
            "agent_name": self.name,
            "execution_count": self.execution_count,
            "last_execution": self.last_execution.isoformat() if self.last_execution else None
        })
        
        # Cleanup work files on shutdown
        self.cleanup_work_files()


class ValidationMixin:
    """Mixin class providing common validation utilities for agents."""
    
    def validate_required_config(self, required_keys: List[str]) -> bool:
        """Validate that required configuration keys are present."""
        missing_keys = []
        for key in required_keys:
            if key not in self.agent_config:
                missing_keys.append(key)
        
        if missing_keys:
            self.logger.log_event("AGENT_MISSING_CONFIG", {
                "agent_name": self.name,
                "missing_keys": missing_keys
            })
            return False
        
        return True
    
    def validate_path_exists(self, path_key: str) -> bool:
        """Validate that a configured path exists."""
        path_value = self.agent_config.get(path_key)
        if not path_value:
            return False
        
        path = Path(path_value)
        exists = path.exists()
        
        if not exists:
            self.logger.log_event("AGENT_PATH_NOT_FOUND", {
                "agent_name": self.name,
                "path_key": path_key,
                "path_value": str(path)
            })
        
        return exists


class RetryMixin:
    """Mixin class providing retry functionality for agents."""
    
    def execute_with_retry(self, operation, max_retries: int = 3, retry_delay: int = 1):
        """Execute an operation with retry logic."""
        import time
        
        last_error = None
        
        for attempt in range(max_retries + 1):
            try:
                return operation()
            except Exception as e:
                last_error = e
                
                if attempt < max_retries:
                    self.logger.log_event("AGENT_RETRY_ATTEMPT", {
                        "agent_name": self.name,
                        "attempt": attempt + 1,
                        "max_retries": max_retries,
                        "error": str(e)
                    })
                    time.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    self.logger.log_event("AGENT_RETRY_EXHAUSTED", {
                        "agent_name": self.name,
                        "attempts": max_retries + 1,
                        "final_error": str(e)
                    })
        
        raise last_error

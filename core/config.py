"""
Configuration management for the orchestration system.
Handles loading, validation, and management of system configuration.
"""

import json
import os
from typing import Dict, Any, Optional
from pathlib import Path

class ConfigManager:
    """
    Manages configuration loading, validation, and environment variable integration.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize configuration manager."""
        self.config_path = Path(config_path or "config.json")
        self.config_data: Dict[str, Any] = {}
        self.load_config()
    
    def load_config(self):
        """Load configuration from file and environment variables."""
        # Load base configuration
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    self.config_data = json.load(f)
            except Exception as e:
                print(f"Warning: Failed to load config file {self.config_path}: {e}")
                self.config_data = self._get_default_config()
        else:
            print(f"Config file {self.config_path} not found, using defaults")
            self.config_data = self._get_default_config()
        
        # Apply environment variable overrides
        self._apply_env_overrides()
        
        # Validate configuration
        self._validate_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration when no config file is present."""
        return {
            "execution_mode": "live",  # or "dry_run"
            "watcher": {
                "interval": 30
            },
            "logging": {
                "level": "INFO",
                "audit_mode": True
            },
            "orchestrator": {
                "max_execution_time": 300,
                "execution_order": ["validation", "patch", "sync"]
            },
            "agents": {
                "validation": {
                    "enabled": True,
                    "type": "validation",
                    "critical": True,
                    "config": {
                        "validation_types": ["syntax", "security", "compliance"]
                    }
                },
                "patch": {
                    "enabled": True,
                    "type": "patch",
                    "critical": False,
                    "config": {
                        "patch_sources": ["security_patches", "bug_fixes"],
                        "auto_apply": False
                    }
                },
                "sync": {
                    "enabled": True,
                    "type": "sync",
                    "critical": False,
                    "config": {
                        "sync_targets": ["registry", "backup"],
                        "sync_interval": 300
                    }
                }
            },
            "registry": {
                "enabled": True,
                "url": os.getenv("REGISTRY_URL", ""),
                "sync_interval": 300,
                "api_key": os.getenv("REGISTRY_API_KEY", "")
            },
            "web_interface": {
                "enabled": True,
                "host": "0.0.0.0",
                "port": 5000,
                "debug": False
            },
            "security": {
                "require_authentication": False,
                "api_key": os.getenv("ORCHESTRATOR_API_KEY", "default_key"),
                "allowed_origins": ["*"]
            },
            "paths": {
                "work_directory": "work",
                "archive_directory": "archives",
                "logs_directory": "logs",
                "cache_directory": "cache"
            }
        }
    
    def _apply_env_overrides(self):
        """Apply environment variable overrides to configuration."""
        # Execution mode
        if os.getenv("EXECUTION_MODE"):
            self.config_data["execution_mode"] = os.getenv("EXECUTION_MODE")
        
        # Watcher interval
        if os.getenv("WATCHER_INTERVAL"):
            try:
                self.config_data["watcher"]["interval"] = int(os.getenv("WATCHER_INTERVAL"))
            except ValueError:
                print("Warning: Invalid WATCHER_INTERVAL, using default")
        
        # Logging level
        if os.getenv("LOG_LEVEL"):
            self.config_data["logging"]["level"] = os.getenv("LOG_LEVEL")
        
        # Registry settings
        if os.getenv("REGISTRY_URL"):
            self.config_data["registry"]["url"] = os.getenv("REGISTRY_URL")
        
        if os.getenv("REGISTRY_API_KEY"):
            self.config_data["registry"]["api_key"] = os.getenv("REGISTRY_API_KEY")
        
        # Security settings
        if os.getenv("ORCHESTRATOR_API_KEY"):
            self.config_data["security"]["api_key"] = os.getenv("ORCHESTRATOR_API_KEY")
        
        # Web interface settings
        if os.getenv("WEB_PORT"):
            try:
                self.config_data["web_interface"]["port"] = int(os.getenv("WEB_PORT"))
            except ValueError:
                print("Warning: Invalid WEB_PORT, using default")
        
        if os.getenv("WEB_DEBUG"):
            self.config_data["web_interface"]["debug"] = os.getenv("WEB_DEBUG").lower() == "true"
    
    def _validate_config(self):
        """Validate configuration values."""
        # Validate execution mode
        if self.config_data.get("execution_mode") not in ["live", "dry_run"]:
            print("Warning: Invalid execution_mode, defaulting to 'live'")
            self.config_data["execution_mode"] = "live"
        
        # Validate watcher interval
        interval = self.config_data.get("watcher", {}).get("interval", 30)
        if not isinstance(interval, int) or interval < 1:
            print("Warning: Invalid watcher interval, defaulting to 30 seconds")
            self.config_data["watcher"]["interval"] = 30
        
        # Validate agent configuration
        agents = self.config_data.get("agents", {})
        for agent_name, agent_config in agents.items():
            if not isinstance(agent_config, dict):
                print(f"Warning: Invalid config for agent {agent_name}")
                continue
            
            # Ensure required fields
            agent_config.setdefault("enabled", True)
            agent_config.setdefault("type", agent_name)
            agent_config.setdefault("critical", False)
            agent_config.setdefault("config", {})
        
        # Validate paths
        paths = self.config_data.get("paths", {})
        for path_name, path_value in paths.items():
            if path_value:
                try:
                    Path(path_value).mkdir(exist_ok=True)
                except Exception as e:
                    print(f"Warning: Cannot create path {path_name}={path_value}: {e}")
    
    def get_config(self) -> Dict[str, Any]:
        """Get the current configuration."""
        return self.config_data.copy()
    
    def get_agent_config(self, agent_name: str) -> Dict[str, Any]:
        """Get configuration for a specific agent."""
        return self.config_data.get("agents", {}).get(agent_name, {})
    
    def update_config(self, updates: Dict[str, Any]):
        """Update configuration with new values."""
        def deep_update(base_dict, update_dict):
            for key, value in update_dict.items():
                if isinstance(value, dict) and key in base_dict and isinstance(base_dict[key], dict):
                    deep_update(base_dict[key], value)
                else:
                    base_dict[key] = value
        
        deep_update(self.config_data, updates)
        self._validate_config()
    
    def save_config(self, path: Optional[str] = None):
        """Save current configuration to file."""
        save_path = Path(path or self.config_path)
        try:
            with open(save_path, 'w') as f:
                json.dump(self.config_data, f, indent=2)
        except Exception as e:
            raise Exception(f"Failed to save configuration: {e}")
    
    def get_environment_info(self) -> Dict[str, Any]:
        """Get information about environment variables and overrides."""
        env_vars = {}
        
        # Check for known environment variables
        known_vars = [
            "EXECUTION_MODE", "WATCHER_INTERVAL", "LOG_LEVEL",
            "REGISTRY_URL", "REGISTRY_API_KEY", "ORCHESTRATOR_API_KEY",
            "WEB_PORT", "WEB_DEBUG"
        ]
        
        for var in known_vars:
            value = os.getenv(var)
            if value is not None:
                env_vars[var] = value
        
        return {
            "config_file_path": str(self.config_path),
            "config_file_exists": self.config_path.exists(),
            "environment_overrides": env_vars,
            "execution_mode": self.config_data.get("execution_mode"),
            "agents_enabled": {
                name: config.get("enabled", False) 
                for name, config in self.config_data.get("agents", {}).items()
            }
        }

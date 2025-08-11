"""
Main entry point for the compliance-grade modular agent orchestration system.
Provides the core watcher functionality with lineage tracking and audit-safe logging.
"""

import os
import sys
import json
import signal
import logging
from pathlib import Path
from typing import Optional, Dict, Any

from watcher_stub import RegistryWatcher
from core.orchestrator import AgentOrchestrator
from core.logger import ComplianceLogger
from core.config import ConfigManager
from web_interface import WebInterface

def setup_signal_handlers(orchestrator: AgentOrchestrator):
    """Set up graceful shutdown signal handlers."""
    def signal_handler(signum, frame):
        orchestrator.logger.log_event("SYSTEM_SHUTDOWN", {"signal": signum})
        orchestrator.shutdown()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

def mock_check():
    """Mock validation check for basic watcher functionality."""
    # This will be replaced by the orchestrator's comprehensive checks
    return True

def main():
    """Main application entry point."""
    try:
        # Initialize configuration
        config_manager = ConfigManager()
        config = config_manager.get_config()
        
        # Initialize compliance logger
        compliance_logger = ComplianceLogger(
            log_level=config.get("logging", {}).get("level", "INFO"),
            audit_mode=config.get("logging", {}).get("audit_mode", True)
        )
        
        # Initialize orchestrator
        orchestrator = AgentOrchestrator(config, compliance_logger)
        
        # Set up signal handlers for graceful shutdown
        setup_signal_handlers(orchestrator)
        
        # Start web interface if enabled
        web_interface = None
        if config.get("web_interface", {}).get("enabled", True):
            web_interface = WebInterface(orchestrator)
            web_interface.start()
        
        # Initialize and start the watcher with registry monitoring
        watcher = RegistryWatcher(
            registry_path="./registry.json",
            interval=config.get("watcher", {}).get("interval", 30)
        )
        
        compliance_logger.log_event("SYSTEM_STARTUP", {
            "mode": config.get("execution_mode", "live"),
            "agents_enabled": list(config.get("agents", {}).keys()),
            "web_interface": config.get("web_interface", {}).get("enabled", True)
        })
        
        print(f"Starting compliance-grade agent orchestration system...")
        print(f"Mode: {config.get('execution_mode', 'live')}")
        print(f"Web interface: http://0.0.0.0:5000 (if enabled)")
        
        # Start orchestrator with watcher
        print("Watcher started with 30s interval")
        
        # Continuous execution loop
        import time
        while True:
            try:
                orchestrator.execute_check_cycle()
                time.sleep(config.get("watcher", {}).get("interval", 30))
            except KeyboardInterrupt:
                print("\nShutting down gracefully...")
                orchestrator.shutdown()
                break
            except Exception as e:
                logging.error(f"Error in execution cycle: {e}")
                time.sleep(5)
        
    except Exception as e:
        logging.error(f"Failed to start orchestration system: {e}")
        sys.exit(1)

def test_registry_sync():
    """Test the registry sync integration with patch stub."""
    from patch_stub import apply_patch
    from registry_sync import sync_registry

    mock_payload = {
        "module": "watcher_stub",
        "action": "triggered",
        "registry_ref": "REG-WATCHER-001"
    }

    patch_result = apply_patch(mock_payload, dry_run=True)
    registry_entry = sync_registry(patch_result, dry_run=True)
    
    print(f"[Test] Patch result: {patch_result}")
    print(f"[Test] Registry entry: {registry_entry}")

if __name__ == "__main__":
    # Test registry sync integration if requested
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_registry_sync()
    else:
        main()

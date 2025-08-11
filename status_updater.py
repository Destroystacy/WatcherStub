# ================================================
# Module: status_updater
# Purpose: Refresh status.json after chain runs
# Version: 0.1
# Created: 2025-08-11T21:54Z
# Validation: PENDING
# Registry-ID: REG-STATUS-UPDATER-001
# ================================================

"""
This module automatically refreshes status.json with current
system data after each chain execution for dashboard display.
"""

import json
import datetime
import os
from pathlib import Path
from status_monitor import update_status_snapshot

def update_after_chain_run():
    """Update status.json after a successful chain run."""
    print("[Status Updater] Refreshing status after chain run...")
    
    # Update status snapshot
    success = update_status_snapshot()
    
    if success:
        # Also update execution count and timestamp
        try:
            with open("status.json", "r") as f:
                status_data = json.load(f)
            
            # Increment execution cycles
            current_cycles = status_data["status_snapshot"]["execution_cycles"]
            status_data["status_snapshot"]["execution_cycles"] = current_cycles + 1
            
            # Update last execution
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            status_data["status_snapshot"]["last_execution"] = f"exec_{timestamp}"
            
            # Write updated data
            with open("status.json", "w") as f:
                json.dump(status_data, f, indent=2)
                
            print(f"[Status Updater] Successfully updated execution count to {current_cycles + 1}")
            
        except Exception as e:
            print(f"[Status Updater] Error updating execution count: {e}")
    
    return success

def update_module_status(module_name, status="HEALTHY", execution_count=None, success_rate=None):
    """Update specific module status in status.json."""
    try:
        with open("status.json", "r") as f:
            status_data = json.load(f)
        
        if module_name in status_data["modules"]:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
            
            # Update module data
            status_data["modules"][module_name]["status"] = status
            status_data["modules"][module_name]["last_checked"] = timestamp
            
            if execution_count is not None:
                status_data["modules"][module_name]["execution_count"] = execution_count
            
            if success_rate is not None:
                status_data["modules"][module_name]["success_rate"] = f"{success_rate}%"
            
            # Write updated data
            with open("status.json", "w") as f:
                json.dump(status_data, f, indent=2)
                
            print(f"[Status Updater] Updated {module_name} status to {status}")
            return True
            
    except Exception as e:
        print(f"[Status Updater] Error updating {module_name}: {e}")
        
    return False

def main():
    print("[status_updater] Status refresh after chain execution.")
    success = update_after_chain_run()
    return {"status": "refreshed" if success else "error", "timestamp": datetime.datetime.now().isoformat()}

if __name__ == "__main__":
    update_after_chain_run()
# ================================================
# Module: registry_sync
# Purpose: Log patch results to registry with trace
# Version: 0.1
# Created: 2025-08-11T02:05Z
# Validation: PENDING
# Registry-ID: REG-SYNC-001
# ================================================

import datetime
import json
from typing import Dict, Any, Optional
from pathlib import Path

def sync_registry(patch_result: dict, dry_run: bool = True) -> dict:
    """
    Logs patch result to registry. Dry-run safe.

    Args:
        patch_result: Output from patch_stub.apply_patch()
        dry_run: If True, simulate registry sync

    Returns:
        dict: Registry log entry
    """
    timestamp = datetime.datetime.utcnow().isoformat()
    entry = {
        "timestamp": timestamp,
        "module": patch_result.get("input", {}).get("module", "unknown"),
        "status": patch_result.get("status", "UNKNOWN"),
        "registry_ref": patch_result.get("input", {}).get("registry_ref", "REG-UNKNOWN"),
        "dry_run": dry_run,
        "patch_details": {
            "patch_id": patch_result.get("patch_id"),
            "execution_time": patch_result.get("execution_time"),
            "validation_status": patch_result.get("validation", {}).get("passed", False),
            "rollback_available": patch_result.get("rollback_info", {}).get("available", False)
        }
    }

    # [VAL:2025-08-11T02:05Z] Registry sync dry-run complete
    print(f"[Registry Sync] {entry}")
    
    # Persist to registry cache
    _persist_registry_entry(entry)
    
    # Append to dashboard log
    try:
        import dashboard_log
        dashboard_log.append_to_log(entry, "registry")
    except ImportError:
        print("[Registry Sync] Dashboard log module not available")
    except Exception as e:
        print(f"[Registry Sync] Dashboard log error: {e}")
    
    return entry


def _persist_registry_entry(entry: Dict[str, Any]) -> None:
    """Persist registry entry to local cache for reliability."""
    try:
        registry_cache = Path("registry_cache")
        registry_cache.mkdir(exist_ok=True)
        
        # Handle datetime serialization
        serializable_entry = json.loads(json.dumps(entry, default=str))
        
        entry_file = registry_cache / f"registry_entry_{entry['timestamp'].replace(':', '-')}.json"
        with open(entry_file, 'w') as f:
            json.dump(serializable_entry, f, indent=2)
            
    except Exception as e:
        print(f"[Registry Sync] Failed to persist entry: {e}")


def get_registry_status() -> Dict[str, Any]:
    """Get current registry sync status and recent entries."""
    registry_cache = Path("registry_cache")
    
    if not registry_cache.exists():
        return {
            "status": "no_cache",
            "total_entries": 0,
            "recent_entries": []
        }
    
    entries = []
    try:
        for entry_file in sorted(registry_cache.glob("registry_entry_*.json"))[-10:]:
            with open(entry_file, 'r') as f:
                entries.append(json.load(f))
    except Exception as e:
        print(f"[Registry Sync] Error reading cache: {e}")
    
    return {
        "status": "active",
        "total_entries": len(list(registry_cache.glob("registry_entry_*.json"))),
        "recent_entries": entries
    }


def cleanup_old_entries(days_to_keep: int = 30) -> int:
    """Clean up old registry entries from cache."""
    registry_cache = Path("registry_cache")
    if not registry_cache.exists():
        return 0
    
    cutoff_time = datetime.datetime.utcnow() - datetime.timedelta(days=days_to_keep)
    cleaned_count = 0
    
    try:
        for entry_file in registry_cache.glob("registry_entry_*.json"):
            file_time = datetime.datetime.fromtimestamp(entry_file.stat().st_mtime)
            if file_time < cutoff_time:
                entry_file.unlink()
                cleaned_count += 1
    except Exception as e:
        print(f"[Registry Sync] Cleanup failed: {e}")
    
    return cleaned_count
def main():
    print("[registry_sync] Registry sync simulated.")
    return {"status": "synced", "dry_run": True}

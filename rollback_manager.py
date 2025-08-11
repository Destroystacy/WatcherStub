# ================================================
# Module: rollback_manager
# Purpose: Restore archived chain specs and system state
# Version: 0.1
# Created: 2025-08-11T22:24Z
# Registry-ID: REG-ROLLBACK-MANAGER-001
# ================================================

"""
Enterprise-grade rollback manager for restoring system state from versioned archives.
Integrates with chain_archiver.py and provides comprehensive rollback capabilities.
"""

import os
import json
import shutil
import datetime
from pathlib import Path

ARCHIVE_DIR = "archives"
REGISTRY_FILE = "archive_registry.json"
ROLLBACK_LOG = "rollback_log.json"
TARGET_FILES = [
    "chain_config.json",
    "registry.json", 
    "status.json",
    "handoff_payload.json"
]
SENSITIVE_FILES = {"chain_config.json"}

def _hash_file(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()

def load_archive_registry():
    """Load the archive registry with available snapshots."""
    if not os.path.exists(REGISTRY_FILE):
        print("[ROLLBACK] No archive registry found. Run chain_archiver.py first.")
        return None
    
    try:
        with open(REGISTRY_FILE, "r") as f:
            registry = json.load(f)
        return registry
    except Exception as e:
        print(f"[ROLLBACK] Error loading archive registry: {e}")
        return None

def list_available_snapshots():
    """Display all available snapshots for rollback."""
    registry = load_archive_registry()
    if not registry:
        return []
    
    snapshots = registry.get("snapshots", [])
    if not snapshots:
        print("[ROLLBACK] No snapshots available for rollback.")
        return []
    
    print("[ROLLBACK] Available snapshots:")
    print("=" * 60)
    
    for i, snapshot in enumerate(snapshots, 1):
        timestamp = snapshot.get("timestamp", "unknown")
        description = snapshot.get("description", "No description")
        files_count = snapshot.get("files_count", 0)
        metrics = snapshot.get("system_metrics", {})
        cycles = metrics.get("execution_cycles", "N/A")
        
        print(f"{i:2d}. {timestamp}")
        print(f"    Description: {description}")
        print(f"    Files: {files_count} | Execution Cycles: {cycles}")
        print(f"    Path: {snapshot.get('archive_path', 'unknown')}")
        print()
    
    return snapshots

def validate_snapshot(snapshot_path):
    """Validate that a snapshot contains expected files."""
    if not os.path.exists(snapshot_path):
        return False, f"Snapshot path does not exist: {snapshot_path}"
    
    missing_files = []
    available_files = []
    
    for target_file in TARGET_FILES:
        file_path = os.path.join(snapshot_path, target_file)
        nested_path = os.path.join(snapshot_path, os.path.basename(target_file))
        
        if os.path.exists(file_path):
            available_files.append(target_file)
        elif os.path.exists(nested_path):
            available_files.append(target_file)
        else:
            missing_files.append(target_file)
    
    if available_files:
            return True, f"Found {len(available_files)} files: {', '.join(available_files)}"
    else:
        return False, f"No target files found in snapshot: {', '.join(missing_files)}"

def _collect_source(snapshot_path, target_file):
    # check both root and nested file name
    paths = [
        os.path.join(snapshot_path, target_file),
        os.path.join(snapshot_path, os.path.basename(target_file))
    ]
    for p in paths:
        if os.path.exists(p):
            return p
    return None

def dry_run_rollback(snapshot_timestamp):
    """Validate snapshot contents and compute hashes without writing."""
    registry = load_archive_registry()
    if not registry:
        return False, "No registry"
    target_snapshot = next((s for s in registry.get("snapshots", [])
                            if s.get("timestamp") == snapshot_timestamp), None)
    if not target_snapshot:
        return False, f"Snapshot not found: {snapshot_timestamp}"
    snapshot_path = target_snapshot.get("archive_path", f"archives/snapshot_{snapshot_timestamp}")
    is_valid, msg = validate_snapshot(snapshot_path)
    if not is_valid:
        return False, f"Snapshot invalid: {msg}"
    preview = []
    for tf in TARGET_FILES:
        sp = _collect_source(snapshot_path, tf)
        if sp:
            preview.append({"file": tf, "hash": _hash_file(sp)})
    return True, {"preview": preview, "snapshot_path": snapshot_path}

def create_backup_before_rollback():
    """Create a backup of current state before rollback."""
    backup_timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = f"rollback_backups/pre_rollback_{backup_timestamp}"
    
    os.makedirs(backup_dir, exist_ok=True)
    
    backed_up_files = []
    for target_file in TARGET_FILES:
        if os.path.exists(target_file):
            try:
                shutil.copy2(target_file, os.path.join(backup_dir, target_file))
                backed_up_files.append(target_file)
            except Exception as e:
                print(f"[ROLLBACK] Warning: Could not backup {target_file}: {e}")
    
    print(f"[ROLLBACK] Pre-rollback backup created: {backup_dir}")
    print(f"[ROLLBACK] Backed up {len(backed_up_files)} files")
    
    return backup_dir, backed_up_files

def perform_rollback(snapshot_timestamp, approvals=None):
    """Execute the rollback to specified snapshot."""
    approvals = approvals or []
    registry = load_archive_registry()
    if not registry:
        return False
    
    # Find the snapshot
    target_snapshot = None
    for snapshot in registry.get("snapshots", []):
        if snapshot.get("timestamp") == snapshot_timestamp:
            target_snapshot = snapshot
            break
    
    if not target_snapshot:
        print(f"[ROLLBACK] Snapshot not found: {snapshot_timestamp}")
        return False
    
    snapshot_path = target_snapshot.get("archive_path", f"archives/snapshot_{snapshot_timestamp}")
    
    # Validate snapshot
    is_valid, validation_msg = validate_snapshot(snapshot_path)
    if not is_valid:
        print(f"[ROLLBACK] Snapshot validation failed: {validation_msg}")
        return False
    
    print(f"[ROLLBACK] Snapshot validation passed: {validation_msg}")
    
    # Dual approval if sensitive files are included
    if any(tf in SENSITIVE_FILES for tf in TARGET_FILES):
        if len(approvals) < 2:
            print("[ROLLBACK] Dual approval required for sensitive files")
            return False

    # Create pre-rollback backup
    backup_dir, backed_up_files = create_backup_before_rollback()
    
    # Perform the rollback
    restored_files = []
    failed_files = []
    
    for target_file in TARGET_FILES:
        # Check different possible locations in snapshot
        source_paths = [
            os.path.join(snapshot_path, target_file),
            os.path.join(snapshot_path, os.path.basename(target_file))
        ]
        
        restored = False
        for source_path in source_paths:
            if os.path.exists(source_path):
                try:
                    # Handle nested directories
                    target_dir = os.path.dirname(target_file)
                    if target_dir:
                        os.makedirs(target_dir, exist_ok=True)
                    
                    shutil.copy2(source_path, target_file)
                    restored_files.append(target_file)
                    restored = True
                    print(f"[ROLLBACK] Restored: {target_file}")
                    break
                except Exception as e:
                    print(f"[ROLLBACK] Error restoring {target_file}: {e}")
        
        if not restored:
            failed_files.append(target_file)
    
    # Log the rollback operation
    log_rollback_operation(snapshot_timestamp, target_snapshot, restored_files, failed_files, backup_dir)
    
    # Summary
    print(f"\n[ROLLBACK] Rollback completed:")
    print(f"  Restored files: {len(restored_files)}")
    print(f"  Failed files: {len(failed_files)}")
    print(f"  Pre-rollback backup: {backup_dir}")
    
    if restored_files:
        print(f"  Successfully restored: {', '.join(restored_files)}")
    if failed_files:
        print(f"  Failed to restore: {', '.join(failed_files)}")
    
    return len(restored_files) > 0

def log_rollback_operation(snapshot_timestamp, snapshot_info, restored_files, failed_files, backup_dir):
    """Log the rollback operation for audit purposes."""
    rollback_entry = {
        "rollback_timestamp": datetime.datetime.now().isoformat(),
        "target_snapshot": snapshot_timestamp,
        "snapshot_description": snapshot_info.get("description", ""),
        "snapshot_metrics": snapshot_info.get("system_metrics", {}),
        "restored_files": restored_files,
        "failed_files": failed_files,
        "pre_rollback_backup": backup_dir,
        "rollback_status": "SUCCESS" if restored_files and not failed_files else "PARTIAL" if restored_files else "FAILED"
    }
    
    # Enhanced logging with rollback_logger integration
    try:
        from rollback_logger import log_rollback_event
        log_rollback_event(
            snapshot_timestamp, 
            restored_files, 
            failed_files, 
            backup_dir,
            rollback_entry["rollback_status"]
        )
    except ImportError:
        print("[ROLLBACK] rollback_logger not available, using basic logging")
    except Exception as e:
        print(f"[ROLLBACK] Enhanced logging failed: {e}")
    
    # Load existing log or create new one
    rollback_log = []
    if os.path.exists(ROLLBACK_LOG):
        try:
            with open(ROLLBACK_LOG, "r") as f:
                rollback_log = json.load(f)
        except Exception:
            rollback_log = []
    
    rollback_log.append(rollback_entry)
    
    # Keep only last 50 rollback entries
    if len(rollback_log) > 50:
        rollback_log = rollback_log[-50:]
    
    # Save updated log
    with open(ROLLBACK_LOG, "w") as f:
        json.dump(rollback_log, f, indent=2)
    
    print(f"[ROLLBACK] Operation logged to {ROLLBACK_LOG}")

def interactive_rollback():
    """Interactive rollback selection interface."""
    print("[rollback_manager] Enterprise Rollback Manager")
    print("=" * 50)
    
    snapshots = list_available_snapshots()
    if not snapshots:
        return
    
    try:
        choice = input("\nEnter snapshot number to rollback to (or 'q' to quit): ").strip()
        
        if choice.lower() == 'q':
            print("[ROLLBACK] Rollback cancelled.")
            return
        
        snapshot_index = int(choice) - 1
        if 0 <= snapshot_index < len(snapshots):
            selected_snapshot = snapshots[snapshot_index]
            timestamp = selected_snapshot.get("timestamp")
            description = selected_snapshot.get("description", "No description")
            
            print(f"\nSelected snapshot: {timestamp}")
            print(f"Description: {description}")
            
            confirm = input("\nConfirm rollback? This will overwrite current files (y/N): ").strip().lower()
            
            if confirm == 'y':
                success = perform_rollback(timestamp)
                if success:
                    print("\n[ROLLBACK] Rollback completed successfully!")
                    print("[ROLLBACK] You may need to restart the system for changes to take effect.")
                else:
                    print("\n[ROLLBACK] Rollback failed or incomplete.")
            else:
                print("[ROLLBACK] Rollback cancelled.")
        else:
            print("[ROLLBACK] Invalid selection.")
            
    except ValueError:
        print("[ROLLBACK] Invalid input. Please enter a number.")
    except KeyboardInterrupt:
        print("\n[ROLLBACK] Rollback cancelled.")

def rollback_by_timestamp(timestamp):
    """Direct rollback by timestamp (for programmatic use)."""
    return perform_rollback(timestamp)

def main():
    """Main function for command-line execution."""
    import sys
    
    if len(sys.argv) > 1:
        # Direct rollback by timestamp
        timestamp = sys.argv[1]
        success = rollback_by_timestamp(timestamp)
        sys.exit(0 if success else 1)
    else:
        # Interactive mode
        interactive_rollback()

if __name__ == "__main__":
    main()
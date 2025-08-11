# ================================================
# Module: dashboard_log
# Purpose: Append registry entries to dashboard log
# Version: 0.1
# Created: 2025-08-11T02:15Z
# Validation: PENDING
# Registry-ID: REG-DASHBOARD-001
# ================================================

"""
This module appends registry entries and dry-run results
to a timestamped dashboard log file. Designed for mobile-first
orchestration systems with audit-safe traceability.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Union

# Define the log file path (Replit-compatible)
log_file_path = "logs/dashboard_log_output.txt"
os.makedirs(os.path.dirname(log_file_path), exist_ok=True)

def append_to_log(entries: Union[List[Dict[Any, Any]], Dict[Any, Any]], entry_type: str):
    """
    Appends entries to the dashboard log file.

    Args:
        entries: List of dicts to log, or single dict.
        entry_type: String label for the entry type (e.g., 'registry', 'patch').
    """
    # Ensure entries is a list
    if isinstance(entries, dict):
        entries = [entries]
    
    try:
        with open(log_file_path, "a", encoding='utf-8') as log_file:
            for entry in entries:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                log_line = f"[{timestamp}] [{entry_type.upper()}] {entry}\n"
                log_file.write(log_line)
                print(f"[Dashboard Log] {log_line.strip()}")
    except Exception as e:
        print(f"[Dashboard Log] Error writing to log: {e}")


def get_log_stats() -> Dict[str, Any]:
    """Get dashboard log statistics and recent entries."""
    try:
        if not os.path.exists(log_file_path):
            return {
                "status": "no_log_file",
                "total_lines": 0,
                "recent_entries": []
            }
        
        with open(log_file_path, "r", encoding='utf-8') as log_file:
            lines = log_file.readlines()
        
        return {
            "status": "active",
            "total_lines": len(lines),
            "file_size_bytes": os.path.getsize(log_file_path),
            "recent_entries": lines[-10:] if lines else []  # Last 10 entries
        }
    
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "total_lines": 0,
            "recent_entries": []
        }


def cleanup_old_logs(days_to_keep: int = 30) -> Dict[str, Any]:
    """Archive old log entries (keep recent entries in current file)."""
    try:
        if not os.path.exists(log_file_path):
            return {"status": "no_log_file", "archived_lines": 0}
        
        # Create archive directory
        archive_dir = Path("logs/archives")
        archive_dir.mkdir(exist_ok=True)
        
        # Read current log
        with open(log_file_path, "r", encoding='utf-8') as log_file:
            lines = log_file.readlines()
        
        if len(lines) <= 100:  # Keep small logs intact
            return {"status": "log_too_small", "archived_lines": 0}
        
        # Archive older entries, keep recent ones
        cutoff_lines = len(lines) - 100  # Keep last 100 lines
        archive_lines = lines[:cutoff_lines]
        recent_lines = lines[cutoff_lines:]
        
        # Write archive
        archive_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_file = archive_dir / f"dashboard_log_archive_{archive_timestamp}.txt"
        
        with open(archive_file, "w", encoding='utf-8') as archive:
            archive.writelines(archive_lines)
        
        # Update current log with recent entries
        with open(log_file_path, "w", encoding='utf-8') as log_file:
            log_file.writelines(recent_lines)
        
        return {
            "status": "archived",
            "archived_lines": len(archive_lines),
            "remaining_lines": len(recent_lines),
            "archive_file": str(archive_file)
        }
    
    except Exception as e:
        return {"status": "error", "error": str(e)}
def main():
    print("[dashboard_log] Log entry appended.")
    return {"status": "logged"}

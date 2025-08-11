# ================================================
# Module: rollback_logger
# Purpose: Log rollback events in markdown format
# Version: 0.1
# Created: 2025-08-11T22:26Z
# Registry-ID: REG-ROLLBACK-LOGGER-001
# ================================================

"""
Enterprise-grade rollback event logging with markdown formatting.
Provides comprehensive audit trails for all rollback operations.
"""

import os
import json
import datetime
from pathlib import Path

LOG_PATH = "rollback_log.md"
JSON_LOG_PATH = "rollback_events.json"

def initialize_rollback_logs():
    """Initialize rollback log files if they don't exist."""
    if not os.path.exists(LOG_PATH):
        with open(LOG_PATH, "w") as f:
            f.write("# Rollback Event Log\n\n")
            f.write("Enterprise orchestration system rollback audit trail.\n\n")
            f.write("---\n\n")
    
    if not os.path.exists(JSON_LOG_PATH):
        with open(JSON_LOG_PATH, "w") as f:
            json.dump({"log_metadata": {"created": datetime.datetime.now().isoformat(), "total_events": 0}, "events": []}, f, indent=2)

def log_rollback_event(snapshot_id, restored_files, failed_files=None, pre_backup_path=None, operation_status="SUCCESS"):
    """Log a rollback event with comprehensive details."""
    initialize_rollback_logs()
    
    timestamp = datetime.datetime.now()
    iso_timestamp = timestamp.isoformat()
    formatted_timestamp = timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
    
    failed_files = failed_files or []
    
    # Markdown entry
    markdown_entry = f"""## Rollback Event - {formatted_timestamp}

**Operation Details:**
- **Snapshot ID:** `{snapshot_id}`
- **Operation Status:** `{operation_status}`
- **Files Restored:** {len(restored_files)}
- **Files Failed:** {len(failed_files)}
- **Pre-backup Location:** `{pre_backup_path or 'N/A'}`

**Successfully Restored Files:**
"""
    
    if restored_files:
        for file in restored_files:
            markdown_entry += f"- ✅ `{file}`\n"
    else:
        markdown_entry += "- *No files restored*\n"
    
    if failed_files:
        markdown_entry += "\n**Failed Restorations:**\n"
        for file in failed_files:
            markdown_entry += f"- ❌ `{file}`\n"
    
    markdown_entry += f"\n**Recovery Information:**\n"
    markdown_entry += f"- Current state backed up to: `{pre_backup_path}`\n"
    markdown_entry += f"- Rollback can be reversed if needed\n"
    markdown_entry += f"- System restart may be required for full effect\n\n"
    markdown_entry += "---\n\n"
    
    # Append to markdown log
    try:
        with open(LOG_PATH, "a", encoding='utf-8') as f:
            f.write(markdown_entry)
        print(f"[ROLLBACK_LOGGER] Event logged to {LOG_PATH}")
    except Exception as e:
        print(f"[ROLLBACK_LOGGER] Error writing markdown log: {e}")
    
    # JSON entry for programmatic access
    json_entry = {
        "timestamp": iso_timestamp,
        "snapshot_id": snapshot_id,
        "operation_status": operation_status,
        "restored_files": restored_files,
        "failed_files": failed_files,
        "pre_backup_path": pre_backup_path,
        "files_restored_count": len(restored_files),
        "files_failed_count": len(failed_files)
    }
    
    # Update JSON log
    try:
        with open(JSON_LOG_PATH, "r") as f:
            json_log = json.load(f)
        
        json_log["events"].append(json_entry)
        json_log["log_metadata"]["total_events"] = len(json_log["events"])
        json_log["log_metadata"]["last_update"] = iso_timestamp
        
        # Keep only last 100 events for performance
        if len(json_log["events"]) > 100:
            json_log["events"] = json_log["events"][-100:]
        
        with open(JSON_LOG_PATH, "w") as f:
            json.dump(json_log, f, indent=2)
        
        print(f"[ROLLBACK_LOGGER] Event logged to {JSON_LOG_PATH}")
    except Exception as e:
        print(f"[ROLLBACK_LOGGER] Error writing JSON log: {e}")

def log_rollback_attempt(snapshot_id, reason="User initiated rollback"):
    """Log a rollback attempt (before execution)."""
    initialize_rollback_logs()
    
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
    
    attempt_entry = f"""### Rollback Attempt - {timestamp}

**Preparation:**
- **Target Snapshot:** `{snapshot_id}`
- **Reason:** {reason}
- **Status:** Initializing rollback operation
- **Pre-validation:** In progress

---

"""
    
    try:
        with open(LOG_PATH, "a", encoding='utf-8') as f:
            f.write(attempt_entry)
        print(f"[ROLLBACK_LOGGER] Attempt logged for snapshot {snapshot_id}")
    except Exception as e:
        print(f"[ROLLBACK_LOGGER] Error logging attempt: {e}")

def get_rollback_statistics():
    """Get rollback operation statistics."""
    try:
        if not os.path.exists(JSON_LOG_PATH):
            return {"total_events": 0, "successful_events": 0, "failed_events": 0, "recent_events": []}
        
        with open(JSON_LOG_PATH, "r") as f:
            json_log = json.load(f)
        
        events = json_log.get("events", [])
        total_events = len(events)
        successful_events = len([e for e in events if e.get("operation_status") == "SUCCESS"])
        failed_events = len([e for e in events if e.get("operation_status") in ["FAILED", "PARTIAL"]])
        recent_events = events[-5:] if events else []
        
        return {
            "total_events": total_events,
            "successful_events": successful_events,
            "failed_events": failed_events,
            "recent_events": recent_events,
            "success_rate": (successful_events / total_events * 100) if total_events > 0 else 0
        }
    except Exception as e:
        print(f"[ROLLBACK_LOGGER] Error getting statistics: {e}")
        return {"error": str(e)}

def generate_rollback_report():
    """Generate a comprehensive rollback report."""
    stats = get_rollback_statistics()
    
    if "error" in stats:
        return f"Error generating report: {stats['error']}"
    
    report = f"""# Rollback Operations Report

**Generated:** {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")}

## Summary Statistics

- **Total Rollback Operations:** {stats['total_events']}
- **Successful Operations:** {stats['successful_events']}
- **Failed Operations:** {stats['failed_events']}
- **Success Rate:** {stats['success_rate']:.1f}%

## Recent Operations

"""
    
    if stats['recent_events']:
        for event in reversed(stats['recent_events']):
            report += f"- **{event['timestamp'][:19]}** - Snapshot `{event['snapshot_id']}` - {event['operation_status']}\n"
    else:
        report += "- *No recent rollback operations*\n"
    
    report += f"\n---\n*Report generated by rollback_logger.py*\n"
    
    return report

def main():
    """Main function for testing and demonstration."""
    print("[rollback_logger] Rollback Logger initialized")
    
    # Initialize logs
    initialize_rollback_logs()
    
    # Display current statistics
    stats = get_rollback_statistics()
    print(f"[rollback_logger] Current statistics: {stats['total_events']} total events, {stats.get('success_rate', 0):.1f}% success rate")
    
    return {
        "status": "initialized",
        "log_path": LOG_PATH,
        "json_log_path": JSON_LOG_PATH,
        "statistics": stats
    }

if __name__ == "__main__":
    main()
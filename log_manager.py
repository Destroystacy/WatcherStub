#!/usr/bin/env python3
"""
Enhanced Log Manager for Abraham Agent Orchestration System
Provides tiered storage, compression, rotation, and audit-safe logging
"""

import json
import gzip
import hashlib
import hmac
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import threading
from collections import deque

class AbrahamLogManager:
    """Enterprise-grade logging system for multi-agent orchestration"""
    
    def __init__(self, base_dir: str = "logs"):
        self.base_dir = Path(base_dir)
        self.hot_dir = self.base_dir / "hot"
        self.warm_dir = self.base_dir / "warm" 
        self.audit_dir = self.base_dir / "audit"
        
        # In-memory cache for real-time access
        self.memory_cache = deque(maxlen=1000)
        self.session_id = self.generate_session_id()
        self._lock = threading.Lock()
        
        # Create directory structure
        self.ensure_directories()
        
        # Secret key for attestation (in production, use proper key management)
        self.attestation_key = "abraham_attestation_key_2025"
        
    def ensure_directories(self):
        """Create logging directory structure"""
        for directory in [self.hot_dir, self.warm_dir, self.audit_dir]:
            directory.mkdir(parents=True, exist_ok=True)
    
    def generate_session_id(self) -> str:
        """Generate unique session ID for this run"""
        timestamp = datetime.utcnow().isoformat()
        return hashlib.sha256(f"abraham_{timestamp}".encode()).hexdigest()[:16]
    
    def create_attestation(self, agent_id: str, action: str, payload: Dict) -> str:
        """Create HMAC attestation for audit trail"""
        message = f"{agent_id}:{action}:{json.dumps(payload, sort_keys=True)}"
        return hmac.new(
            self.attestation_key.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
    
    def log_agent_action(self, agent_id: str, action_type: str, status: str, 
                        payload_summary: str, details: Optional[Dict] = None) -> str:
        """Log agent coordination action with full audit trail"""
        
        entry_id = f"log_{int(datetime.utcnow().timestamp() * 1000)}"
        details = details or {}
        
        entry = {
            "id": entry_id,
            "timestamp": datetime.utcnow().isoformat(),
            "agent_id": agent_id,
            "action_type": action_type,
            "status": status,
            "payload_summary": payload_summary,
            "details": details,
            "session_id": self.session_id,
            "attestation_hash": "",  # Will be filled after creation
            "run_id": f"r_{int(datetime.utcnow().timestamp())}"
        }
        
        # Create attestation
        entry["attestation_hash"] = self.create_attestation(agent_id, action_type, entry)
        
        with self._lock:
            # Add to memory cache for real-time access
            self.memory_cache.append(entry)
            
            # Write to hot storage
            self.write_to_hot_storage(entry)
            
            # Write to audit trail
            self.write_to_audit_trail(entry)
        
        return entry_id
    
    def write_to_hot_storage(self, entry: Dict):
        """Write to hot storage (JSON Lines format)"""
        today_file = self.hot_dir / f"{datetime.now().strftime('%Y%m%d')}.jsonl"
        
        try:
            with open(today_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry) + '\n')
        except Exception as e:
            print(f"Error writing to hot storage: {e}")
    
    def write_to_audit_trail(self, entry: Dict):
        """Write to tamper-evident audit trail"""
        month_file = self.audit_dir / f"{datetime.now().strftime('%Y%m')}_audit.jsonl"
        
        # Add audit metadata
        audit_entry = {
            **entry,
            "audit_timestamp": datetime.utcnow().isoformat(),
            "audit_signature": self.create_audit_signature(entry)
        }
        
        try:
            with open(month_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(audit_entry) + '\n')
        except Exception as e:
            print(f"Error writing to audit trail: {e}")
    
    def create_audit_signature(self, entry: Dict) -> str:
        """Create cryptographic signature for audit entry"""
        canonical = json.dumps(entry, sort_keys=True, separators=(',', ':'))
        return hmac.new(
            f"{self.attestation_key}_audit".encode(),
            canonical.encode(),
            hashlib.sha256
        ).hexdigest()
    
    def get_recent_logs(self, limit: int = 100, agent_id: Optional[str] = None) -> List[Dict]:
        """Get recent logs from memory cache and hot storage"""
        
        # Start with memory cache
        recent_entries = list(self.memory_cache)
        
        # Filter by agent if specified
        if agent_id:
            recent_entries = [e for e in recent_entries if e["agent_id"] == agent_id]
        
        # If we need more entries, read from hot storage
        if len(recent_entries) < limit:
            needed = limit - len(recent_entries)
            hot_entries = self.read_from_hot_storage(needed, agent_id)
            recent_entries.extend(hot_entries)
        
        # Sort by timestamp (newest first) and limit
        recent_entries.sort(key=lambda x: x["timestamp"], reverse=True)
        return recent_entries[:limit]
    
    def read_from_hot_storage(self, limit: int, agent_id: Optional[str] = None) -> List[Dict]:
        """Read entries from hot storage files"""
        entries = []
        
        # Read from today's file first, then yesterday's if needed
        for days_back in range(0, 3):  # Check last 3 days max
            date = datetime.now() - timedelta(days=days_back)
            file_path = self.hot_dir / f"{date.strftime('%Y%m%d')}.jsonl"
            
            if not file_path.exists():
                continue
                
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in reversed(f.readlines()):  # Newest first
                        if len(entries) >= limit:
                            break
                        
                        try:
                            entry = json.loads(line.strip())
                            if not agent_id or entry.get("agent_id") == agent_id:
                                entries.append(entry)
                        except json.JSONDecodeError:
                            continue
            except Exception as e:
                print(f"Error reading hot storage {file_path}: {e}")
        
        return entries
    
    def rotate_logs(self):
        """Rotate and compress old logs"""
        yesterday = datetime.now() - timedelta(days=1)
        hot_file = self.hot_dir / f"{yesterday.strftime('%Y%m%d')}.jsonl"
        
        if hot_file.exists():
            # Compress and move to warm storage
            warm_file = self.warm_dir / f"{yesterday.strftime('%Y%m%d')}.jsonl.gz"
            
            try:
                with open(hot_file, 'rb') as f_in:
                    with gzip.open(warm_file, 'wb') as f_out:
                        f_out.writelines(f_in)
                
                # Remove original
                hot_file.unlink()
                print(f"Rotated and compressed {hot_file} to {warm_file}")
                
            except Exception as e:
                print(f"Error rotating logs: {e}")
    
    def cleanup_old_logs(self, days_to_keep: int = 30):
        """Remove old log files beyond retention period"""
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        # Clean warm storage
        for log_file in self.warm_dir.glob("*.jsonl.gz"):
            try:
                file_date = datetime.strptime(log_file.stem.split('.')[0], '%Y%m%d')
                if file_date < cutoff_date:
                    log_file.unlink()
                    print(f"Cleaned up old log: {log_file}")
            except (ValueError, IndexError):
                continue
    
    def get_log_statistics(self) -> Dict[str, Any]:
        """Get logging system statistics"""
        stats = {
            "memory_cache_size": len(self.memory_cache),
            "session_id": self.session_id,
            "hot_storage_files": len(list(self.hot_dir.glob("*.jsonl"))),
            "warm_storage_files": len(list(self.warm_dir.glob("*.jsonl.gz"))),
            "audit_files": len(list(self.audit_dir.glob("*_audit.jsonl"))),
            "total_size_mb": self.calculate_total_size()
        }
        
        return stats
    
    def calculate_total_size(self) -> float:
        """Calculate total size of all log files in MB"""
        total_bytes = 0
        
        for directory in [self.hot_dir, self.warm_dir, self.audit_dir]:
            for file_path in directory.rglob("*"):
                if file_path.is_file():
                    total_bytes += file_path.stat().st_size
        
        return round(total_bytes / (1024 * 1024), 2)
    
    def export_logs(self, start_date: Optional[str] = None, 
                   end_date: Optional[str] = None, format: str = "json") -> str:
        """Export logs in specified format"""
        
        # For now, export recent logs from memory cache and hot storage
        all_entries = self.get_recent_logs(limit=10000)
        
        if format.lower() == "csv":
            return self.export_as_csv(all_entries)
        else:
            return json.dumps({
                "export_timestamp": datetime.utcnow().isoformat(),
                "total_entries": len(all_entries),
                "entries": all_entries
            }, indent=2)
    
    def export_as_csv(self, entries: List[Dict]) -> str:
        """Export entries as CSV format"""
        if not entries:
            return "No entries to export"
        
        # CSV header
        csv_lines = ["timestamp,agent_id,action_type,status,payload_summary,session_id"]
        
        # CSV rows
        for entry in entries:
            row = [
                entry.get("timestamp", ""),
                entry.get("agent_id", ""),
                entry.get("action_type", ""),
                entry.get("status", ""),
                entry.get("payload_summary", "").replace(",", ";"),  # Escape commas
                entry.get("session_id", "")
            ]
            csv_lines.append(",".join(row))
        
        return "\n".join(csv_lines)


# Global log manager instance
log_manager = AbrahamLogManager()

# Convenience functions for easy import
def log_agent_action(agent_id: str, action_type: str, status: str, payload_summary: str, details: Optional[Dict] = None) -> str:
    """Log agent action with the global log manager"""
    return log_manager.log_agent_action(agent_id, action_type, status, payload_summary, details)

def get_recent_logs(limit: int = 100, agent_id: Optional[str] = None) -> List[Dict]:
    """Get recent logs from the global log manager"""
    return log_manager.get_recent_logs(limit, agent_id)

def get_log_stats() -> Dict[str, Any]:
    """Get logging statistics from the global log manager"""
    return log_manager.get_log_statistics()
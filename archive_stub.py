# ================================================
# Module: archive_stub
# Purpose: Store validated results with timestamp
# Version: 0.1
# Created: 2025-08-11T02:45Z
# Validation: PENDING
# Registry-ID: REG-ARCHIVE-001
# ================================================

"""
This module provides result archiving capabilities with timestamp management,
compression options, and integration with compliance-grade orchestration systems.
Designed for long-term storage of validated results with audit-safe metadata.
"""

import os
import json
import gzip
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

class ResultArchiver:
    def __init__(self, archive_dir: str = 'archives', use_compression: bool = False):
        self.archive_dir = Path(archive_dir)
        self.use_compression = use_compression
        self.archive_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for organization
        (self.archive_dir / 'validation').mkdir(exist_ok=True)
        (self.archive_dir / 'registry').mkdir(exist_ok=True)
        (self.archive_dir / 'handoff').mkdir(exist_ok=True)
        (self.archive_dir / 'patch').mkdir(exist_ok=True)

    def _get_timestamped_filename(self, category: str = "result", custom_name: str = "") -> Path:
        """Generate timestamped filename with category and optional custom name."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]  # Include milliseconds
        
        if custom_name:
            base_name = f"{category}_{custom_name}_{timestamp}"
        else:
            base_name = f"{category}_{timestamp}"
        
        ext = '.json.gz' if self.use_compression else '.json'
        return self.archive_dir / category / f'{base_name}{ext}'

    def archive_result(self, result: Dict[str, Any], category: str = "result", 
                      custom_name: str = "", metadata: Optional[Dict[str, Any]] = None) -> str:
        """Archive a result with metadata and return the archived file path."""
        try:
            # Enhance result with archiving metadata
            enhanced_result = {
                "archived_at": datetime.now().isoformat(),
                "archive_version": "0.1",
                "category": category,
                "compression_used": self.use_compression,
                "metadata": metadata or {},
                "original_data": result
            }
            
            filename = self._get_timestamped_filename(category, custom_name)
            
            if self.use_compression:
                with gzip.open(filename, 'wt', encoding='utf-8') as f:
                    json.dump(enhanced_result, f, indent=2, default=str)
            else:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(enhanced_result, f, indent=2, default=str)
            
            print(f"[Archive] Result archived to: {filename}")
            
            # Log to dashboard if available
            try:
                import dashboard_log
                dashboard_log.append_to_log({
                    'archive_file': str(filename),
                    'category': category,
                    'custom_name': custom_name,
                    'compressed': self.use_compression,
                    'size_bytes': filename.stat().st_size,
                    'timestamp': datetime.now().isoformat()
                }, "archive")
            except ImportError:
                pass
            except Exception as e:
                print(f"[Archive] Dashboard log warning: {e}")
            
            return str(filename)
            
        except Exception as e:
            print(f"[Archive] Failed to archive result: {e}")
            return ""

    def archive_validation_result(self, validation_data: Dict[str, Any], 
                                 validation_id: str = "") -> str:
        """Archive validation results with specific validation metadata."""
        metadata = {
            "validation_id": validation_id,
            "validation_type": "lifecycle_closure",
            "source_module": "validate_stub"
        }
        return self.archive_result(validation_data, "validation", validation_id, metadata)

    def archive_registry_sync(self, registry_data: Dict[str, Any], 
                             registry_ref: str = "") -> str:
        """Archive registry sync results."""
        metadata = {
            "registry_ref": registry_ref,
            "sync_type": "registry_operation",
            "source_module": "registry_sync"
        }
        return self.archive_result(registry_data, "registry", registry_ref, metadata)

    def archive_handoff_result(self, handoff_data: Dict[str, Any], 
                              handoff_id: str = "") -> str:
        """Archive handoff operation results."""
        metadata = {
            "handoff_id": handoff_id,
            "handoff_type": "peer_agent_communication",
            "source_module": "handoff_stub"
        }
        return self.archive_result(handoff_data, "handoff", handoff_id, metadata)

    def archive_patch_result(self, patch_data: Dict[str, Any], 
                            patch_id: str = "") -> str:
        """Archive patch operation results."""
        metadata = {
            "patch_id": patch_id,
            "patch_type": "system_update",
            "source_module": "patch_stub"
        }
        return self.archive_result(patch_data, "patch", patch_id, metadata)

    def list_archived_files(self, category: Optional[str] = None, 
                           limit: int = 50) -> List[Dict[str, Any]]:
        """List archived files with metadata, optionally filtered by category."""
        try:
            files_info = []
            
            if category:
                search_dirs = [self.archive_dir / category] if (self.archive_dir / category).exists() else []
            else:
                search_dirs = [d for d in self.archive_dir.iterdir() if d.is_dir()]
            
            for search_dir in search_dirs:
                for file_path in search_dir.glob("*.json*"):
                    try:
                        stat_info = file_path.stat()
                        files_info.append({
                            "filename": file_path.name,
                            "category": file_path.parent.name,
                            "full_path": str(file_path),
                            "size_bytes": stat_info.st_size,
                            "created": datetime.fromtimestamp(stat_info.st_ctime).isoformat(),
                            "modified": datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                            "compressed": file_path.suffix == '.gz'
                        })
                    except Exception as e:
                        print(f"[Archive] Error reading file {file_path}: {e}")
            
            # Sort by creation time, newest first
            files_info.sort(key=lambda x: x['created'], reverse=True)
            return files_info[:limit]
            
        except Exception as e:
            print(f"[Archive] Error listing files: {e}")
            return []

    def load_archived_result(self, file_path: Union[str, Path]) -> Optional[Dict[str, Any]]:
        """Load and return an archived result."""
        try:
            file_path = Path(file_path)
            
            if file_path.suffix == '.gz':
                with gzip.open(file_path, 'rt', encoding='utf-8') as f:
                    return json.load(f)
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
                    
        except Exception as e:
            print(f"[Archive] Error loading archived result from {file_path}: {e}")
            return None

    def cleanup_old_archives(self, days_old: int = 30, category: Optional[str] = None) -> int:
        """Clean up archives older than specified days. Returns count of deleted files."""
        try:
            cutoff_time = datetime.now().timestamp() - (days_old * 24 * 60 * 60)
            deleted_count = 0
            
            if category:
                search_dirs = [self.archive_dir / category] if (self.archive_dir / category).exists() else []
            else:
                search_dirs = [d for d in self.archive_dir.iterdir() if d.is_dir()]
            
            for search_dir in search_dirs:
                for file_path in search_dir.glob("*.json*"):
                    try:
                        if file_path.stat().st_ctime < cutoff_time:
                            file_path.unlink()
                            deleted_count += 1
                            print(f"[Archive] Deleted old archive: {file_path}")
                    except Exception as e:
                        print(f"[Archive] Error deleting {file_path}: {e}")
            
            print(f"[Archive] Cleanup completed. Deleted {deleted_count} old archives.")
            return deleted_count
            
        except Exception as e:
            print(f"[Archive] Cleanup error: {e}")
            return 0

    def get_archive_statistics(self) -> Dict[str, Any]:
        """Get statistics about archived files."""
        try:
            stats = {
                "total_files": 0,
                "total_size_bytes": 0,
                "categories": {},
                "compressed_files": 0,
                "oldest_archive": None,
                "newest_archive": None,
                "generated_at": datetime.now().isoformat()
            }
            
            oldest_time = float('inf')
            newest_time = 0
            
            for category_dir in self.archive_dir.iterdir():
                if category_dir.is_dir():
                    category_stats = {
                        "files": 0,
                        "size_bytes": 0,
                        "compressed": 0
                    }
                    
                    for file_path in category_dir.glob("*.json*"):
                        try:
                            stat_info = file_path.stat()
                            category_stats["files"] += 1
                            category_stats["size_bytes"] += stat_info.st_size
                            stats["total_files"] += 1
                            stats["total_size_bytes"] += stat_info.st_size
                            
                            if file_path.suffix == '.gz':
                                category_stats["compressed"] += 1
                                stats["compressed_files"] += 1
                            
                            # Track oldest and newest
                            if stat_info.st_ctime < oldest_time:
                                oldest_time = stat_info.st_ctime
                                stats["oldest_archive"] = datetime.fromtimestamp(stat_info.st_ctime).isoformat()
                            
                            if stat_info.st_ctime > newest_time:
                                newest_time = stat_info.st_ctime
                                stats["newest_archive"] = datetime.fromtimestamp(stat_info.st_ctime).isoformat()
                                
                        except Exception as e:
                            print(f"[Archive] Error processing {file_path}: {e}")
                    
                    stats["categories"][category_dir.name] = category_stats
            
            return stats
            
        except Exception as e:
            print(f"[Archive] Error generating statistics: {e}")
            return {"error": str(e), "generated_at": datetime.now().isoformat()}


def archive_validation_result(validation_data: Dict[str, Any], validation_id: str = "", 
                             compressed: bool = False) -> str:
    """Convenience function to archive validation results."""
    archiver = ResultArchiver(use_compression=compressed)
    return archiver.archive_validation_result(validation_data, validation_id)


def archive_registry_sync(registry_data: Dict[str, Any], registry_ref: str = "", 
                         compressed: bool = False) -> str:
    """Convenience function to archive registry sync results."""
    archiver = ResultArchiver(use_compression=compressed)
    return archiver.archive_registry_sync(registry_data, registry_ref)


def archive_handoff_result(handoff_data: Dict[str, Any], handoff_id: str = "", 
                          compressed: bool = False) -> str:
    """Convenience function to archive handoff results."""
    archiver = ResultArchiver(use_compression=compressed)
    return archiver.archive_handoff_result(handoff_data, handoff_id)


def archive_patch_result(patch_data: Dict[str, Any], patch_id: str = "", 
                        compressed: bool = False) -> str:
    """Convenience function to archive patch results."""
    archiver = ResultArchiver(use_compression=compressed)
    return archiver.archive_patch_result(patch_data, patch_id)


# Example usage and testing
if __name__ == '__main__':
    # Test basic archiving
    archiver = ResultArchiver(use_compression=True)
    
    # Sample validation result
    sample_validation = {
        "validation_id": "test_validation_001",
        "overall_success": True,
        "success_count": 3,
        "total_validations": 3,
        "validations": {
            "dry_run": True,
            "registry_sync": True,
            "handoff_integrity": True
        },
        "duration_seconds": 1.234
    }
    
    # Archive the result
    archived_file = archiver.archive_validation_result(sample_validation, "test_validation_001")
    print(f"Archived validation result: {archived_file}")
    
    # List archived files
    files = archiver.list_archived_files(category="validation", limit=5)
    print(f"Found {len(files)} archived validation files")
    
    # Get statistics
    stats = archiver.get_archive_statistics()
    print(f"Archive statistics: {json.dumps(stats, indent=2)}")
def main():
    print("[archive_stub] Archive stored.")
    return {"status": "archived"}

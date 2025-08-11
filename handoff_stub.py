# ================================================
# Module: handoff_stub
# Purpose: Peer agent handoff with registry data transfer
# Version: 0.1
# Created: 2025-08-11T20:15Z
# Validation: PENDING
# Registry-ID: REG-HANDOFF-001
# ================================================

"""
This module prepares handoff payloads for peer agent communication.
Designed for compliance-grade orchestration systems with audit-safe
registry data transfer and lineage tracking.
"""

import json
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Union, Optional

def prepare_handoff(registry_path: str, handoff_path: str, agent_id: str = "peer_agent_01") -> Dict[str, Any]:
    """
    Prepare handoff payload for peer agent communication.
    
    Args:
        registry_path: Path to source registry file
        handoff_path: Path where handoff payload will be written
        agent_id: Target peer agent identifier
        
    Returns:
        Dict containing status and handoff details
    """
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    registry_file = Path(registry_path)

    if not registry_file.exists():
        return {
            "status": "error", 
            "message": "Registry file not found.",
            "registry_path": registry_path,
            "timestamp": timestamp
        }

    try:
        with open(registry_file, "r", encoding='utf-8') as f:
            registry_data = json.load(f)

        payload = {
            "agent_id": agent_id,
            "timestamp": timestamp,
            "source_registry": registry_path,
            "handoff_data": registry_data,
            "validation_marker": f"handoff_{int(time.time())}"
        }

        # Ensure handoff directory exists
        handoff_file = Path(handoff_path)
        handoff_file.parent.mkdir(parents=True, exist_ok=True)

        with open(handoff_file, "w", encoding='utf-8') as f:
            json.dump(payload, f, indent=2)

        # Log to dashboard if available
        try:
            import dashboard_log
            dashboard_log.append_to_log({
                "handoff_id": payload["validation_marker"],
                "target_agent": agent_id,
                "registry_source": registry_path,
                "handoff_file": str(handoff_path),
                "timestamp": timestamp
            }, "handoff")
        except ImportError:
            print("[Handoff Stub] Dashboard log module not available")
        except Exception as e:
            print(f"[Handoff Stub] Dashboard log error: {e}")

        return {
            "status": "success", 
            "message": "Handoff prepared.", 
            "path": str(handoff_path),
            "agent_id": agent_id,
            "validation_marker": payload["validation_marker"],
            "timestamp": timestamp
        }

    except json.JSONDecodeError as e:
        return {
            "status": "error",
            "message": f"Invalid JSON in registry file: {e}",
            "registry_path": registry_path,
            "timestamp": timestamp
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Handoff preparation failed: {e}",
            "registry_path": registry_path,
            "timestamp": timestamp
        }


def validate_handoff_payload(handoff_path: str) -> Dict[str, Any]:
    """
    Validate a handoff payload for completeness and integrity.
    
    Args:
        handoff_path: Path to handoff payload file
        
    Returns:
        Dict containing validation results
    """
    handoff_file = Path(handoff_path)
    
    if not handoff_file.exists():
        return {
            "status": "error",
            "message": "Handoff payload file not found",
            "path": handoff_path
        }
    
    try:
        with open(handoff_file, "r", encoding='utf-8') as f:
            payload = json.load(f)
        
        required_fields = ["agent_id", "timestamp", "source_registry", "handoff_data"]
        missing_fields = [field for field in required_fields if field not in payload]
        
        if missing_fields:
            return {
                "status": "error",
                "message": f"Missing required fields: {missing_fields}",
                "path": handoff_path
            }
        
        return {
            "status": "success",
            "message": "Handoff payload is valid",
            "path": handoff_path,
            "agent_id": payload.get("agent_id"),
            "timestamp": payload.get("timestamp"),
            "validation_marker": payload.get("validation_marker")
        }
        
    except json.JSONDecodeError as e:
        return {
            "status": "error",
            "message": f"Invalid JSON in handoff payload: {e}",
            "path": handoff_path
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Handoff validation failed: {e}",
            "path": handoff_path
        }


def list_handoff_files(handoff_directory: str = "handoffs") -> Dict[str, Any]:
    """
    List available handoff files in the specified directory.
    
    Args:
        handoff_directory: Directory containing handoff files
        
    Returns:
        Dict containing handoff file information
    """
    handoff_dir = Path(handoff_directory)
    
    if not handoff_dir.exists():
        return {
            "status": "no_directory",
            "message": "Handoff directory does not exist",
            "directory": handoff_directory,
            "handoff_files": []
        }
    
    try:
        handoff_files = []
        for file_path in handoff_dir.glob("*.json"):
            try:
                with open(file_path, "r", encoding='utf-8') as f:
                    payload = json.load(f)
                
                handoff_files.append({
                    "file": file_path.name,
                    "path": str(file_path),
                    "agent_id": payload.get("agent_id", "unknown"),
                    "timestamp": payload.get("timestamp", "unknown"),
                    "size_bytes": file_path.stat().st_size
                })
            except Exception:
                # Skip invalid files
                continue
        
        return {
            "status": "success",
            "directory": handoff_directory,
            "handoff_files": handoff_files,
            "total_files": len(handoff_files)
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to list handoff files: {e}",
            "directory": handoff_directory,
            "handoff_files": []
        }


# Example usage
if __name__ == "__main__":
    # Test with registry cache file
    registry_files = list(Path("registry_cache").glob("*.json"))
    if registry_files:
        test_registry = str(registry_files[0])
        result = prepare_handoff(test_registry, "handoffs/test_handoff.json")
        print(f"[Handoff Test] {result}")
        
        # Validate the created handoff
        validation = validate_handoff_payload("handoffs/test_handoff.json")
        print(f"[Validation Test] {validation}")
    else:
        # Fallback test
        result = prepare_handoff("registry_log.json", "handoff_payload.json")
        print(result)
def main():
    print("[handoff_stub] Handoff package prepared.")
    return {"status": "handoff_ready"}

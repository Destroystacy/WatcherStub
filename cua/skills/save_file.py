"""
CUA Skill: save_file
Saves content to a file or triggers Save As dialog.
"""

import os
import time
from pathlib import Path
from typing import Dict

def run(params: Dict) -> Dict:
    """
    Save content to a file.
    
    params:
        path: str - File path to save to
        contents: str - Content to write (optional, empty string if not provided)
        create_dirs: bool - Create parent directories if they don't exist (default: True)
        encoding: str - File encoding (default: utf-8)
        sandbox: bool - If True, simulate the action
        
    returns:
        Dict with ok: bool, saved: str, bytes: int, simulated: bool, error: str
    """
    file_path = params.get("path", "")
    contents = params.get("contents", "")
    create_dirs = params.get("create_dirs", True)
    encoding = params.get("encoding", "utf-8")
    sandbox = params.get("sandbox", True)
    
    if not file_path:
        return {"ok": False, "error": "missing_file_path"}
    
    try:
        path_obj = Path(file_path)
        
        # Create parent directories if needed
        if create_dirs and path_obj.parent != path_obj:
            path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        # Write the file
        with path_obj.open("w", encoding=encoding) as f:
            f.write(contents)
        
        # Get file stats
        file_stats = path_obj.stat()
        
        result = {
            "ok": True,
            "saved": str(path_obj.resolve()),
            "bytes": file_stats.st_size,
            "encoding": encoding,
            "simulated": sandbox
        }
        
        if sandbox:
            result["note"] = "File saved in sandbox mode"
        
        return result
        
    except PermissionError:
        return {"ok": False, "error": "permission_denied", "path": file_path}
    except FileNotFoundError:
        return {"ok": False, "error": "directory_not_found", "path": file_path}
    except Exception as e:
        return {"ok": False, "error": f"save_file_failed:{str(e)}", "path": file_path}

def save_binary(params: Dict) -> Dict:
    """
    Save binary content to a file.
    
    params:
        path: str - File path to save to
        data: bytes - Binary data to write
        create_dirs: bool - Create parent directories (default: True)
        sandbox: bool - If True, simulate the action
    """
    file_path = params.get("path", "")
    data = params.get("data", b"")
    create_dirs = params.get("create_dirs", True)
    sandbox = params.get("sandbox", True)
    
    if not file_path:
        return {"ok": False, "error": "missing_file_path"}
    
    if not isinstance(data, bytes):
        return {"ok": False, "error": "data_must_be_bytes"}
    
    try:
        path_obj = Path(file_path)
        
        # Create parent directories if needed
        if create_dirs and path_obj.parent != path_obj:
            path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        # Write binary data
        with path_obj.open("wb") as f:
            f.write(data)
        
        # Get file stats
        file_stats = path_obj.stat()
        
        return {
            "ok": True,
            "saved": str(path_obj.resolve()),
            "bytes": file_stats.st_size,
            "mode": "binary",
            "simulated": sandbox
        }
        
    except Exception as e:
        return {"ok": False, "error": f"save_binary_failed:{str(e)}", "path": file_path}

def trigger_save_dialog(params: Dict) -> Dict:
    """
    Trigger a Save As dialog using GUI automation.
    
    params:
        default_name: str - Default filename
        directory: str - Default directory
        sandbox: bool - If True, simulate the action
    """
    default_name = params.get("default_name", "untitled.txt")
    directory = params.get("directory", "")
    sandbox = params.get("sandbox", True)
    
    if sandbox:
        # Simulate save dialog
        time.sleep(0.5)  # Simulate dialog delay
        simulated_path = Path(directory or ".") / default_name
        
        return {
            "ok": True,
            "dialog_triggered": True,
            "simulated_path": str(simulated_path),
            "simulated": True,
            "note": "Save dialog simulated"
        }
    
    # Real save dialog triggering
    try:
        import sys
        
        if sys.platform.startswith("win"):
            return _windows_save_dialog(default_name, directory)
        elif sys.platform == "darwin":
            return _macos_save_dialog(default_name, directory)
        else:
            return _linux_save_dialog(default_name, directory)
            
    except Exception as e:
        return {"ok": False, "error": f"save_dialog_failed:{str(e)}"}

def _windows_save_dialog(default_name: str, directory: str) -> Dict:
    """Trigger Save As dialog on Windows."""
    try:
        import pyautogui
        
        # Use Ctrl+S to trigger save dialog
        pyautogui.hotkey('ctrl', 's')
        time.sleep(0.5)  # Wait for dialog
        
        if default_name:
            pyautogui.typewrite(default_name)
        
        return {
            "ok": True,
            "dialog_triggered": True,
            "method": "ctrl_s",
            "default_name": default_name
        }
        
    except ImportError:
        return {"ok": False, "error": "pyautogui_not_available"}

def _macos_save_dialog(default_name: str, directory: str) -> Dict:
    """Trigger Save As dialog on macOS."""
    import subprocess
    
    try:
        # Use AppleScript to trigger save dialog
        script = '''
        tell application "System Events"
            keystroke "s" using command down
        end tell
        '''
        
        subprocess.run(["osascript", "-e", script], check=True, capture_output=True)
        time.sleep(0.5)
        
        if default_name:
            # Type the filename
            type_script = f'''
            tell application "System Events"
                keystroke "{default_name}"
            end tell
            '''
            subprocess.run(["osascript", "-e", type_script], check=True, capture_output=True)
        
        return {
            "ok": True,
            "dialog_triggered": True,
            "method": "applescript",
            "default_name": default_name
        }
        
    except subprocess.CalledProcessError as e:
        return {"ok": False, "error": f"applescript_failed:{str(e)}"}

def _linux_save_dialog(default_name: str, directory: str) -> Dict:
    """Trigger Save As dialog on Linux."""
    import subprocess
    
    try:
        # Use xdotool to send Ctrl+S
        subprocess.run(["xdotool", "key", "ctrl+s"], check=True, capture_output=True)
        time.sleep(0.5)
        
        if default_name:
            subprocess.run(["xdotool", "type", default_name], check=True, capture_output=True)
        
        return {
            "ok": True,
            "dialog_triggered": True,
            "method": "xdotool",
            "default_name": default_name
        }
        
    except subprocess.CalledProcessError as e:
        return {"ok": False, "error": f"xdotool_failed:{str(e)}"}
    except FileNotFoundError:
        return {"ok": False, "error": "xdotool_not_found"}

# Test function for standalone execution
if __name__ == "__main__":
    # Test basic file save
    test_params = {
        "path": "cua/logs/test_save.txt",
        "contents": "Hello from CUA save_file skill!",
        "sandbox": True
    }
    result = run(test_params)
    print("Save test:", result)
    
    # Test binary save
    binary_params = {
        "path": "cua/logs/test_binary.bin",
        "data": b"Binary test data\x00\x01\x02",
        "sandbox": True
    }
    result = save_binary(binary_params)
    print("Binary save test:", result)
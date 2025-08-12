"""
CUA Skill: open_app
Opens an application by name using OS-specific methods.
"""

import os
import sys
import subprocess
import time
from typing import Dict

def run(params: Dict) -> Dict:
    """
    Open an application by name.
    
    params:
        name: str - Application name (e.g., "Excel", "Notepad", "Google Chrome")
        wait_time: float - Time to wait after opening (seconds, default: 2.0)
        sandbox: bool - If True, simulate the action
    
    returns:
        Dict with ok: bool, opened: str, simulated: bool, error: str
    """
    app_name = params.get("name", "")
    wait_time = params.get("wait_time", 2.0)
    sandbox = params.get("sandbox", True)
    
    if not app_name:
        return {"ok": False, "error": "missing_app_name"}
    
    if sandbox:
        # Simulate opening the app
        time.sleep(0.1)  # Brief delay to simulate action
        return {
            "ok": True, 
            "opened": app_name, 
            "simulated": True,
            "message": f"Simulated opening {app_name}"
        }
    
    # Real app opening logic
    try:
        system = sys.platform.lower()
        
        if system.startswith("win"):
            # Windows
            result = _open_windows_app(app_name)
        elif system == "darwin":
            # macOS
            result = _open_macos_app(app_name)
        else:
            # Linux/Unix
            result = _open_linux_app(app_name)
        
        if result["ok"]:
            # Wait for app to start
            time.sleep(wait_time)
        
        return result
        
    except Exception as e:
        return {"ok": False, "error": f"open_app_failed:{str(e)}", "app": app_name}

def _open_windows_app(app_name: str) -> Dict:
    """Open app on Windows."""
    # Common Windows app mappings
    app_mappings = {
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
        "excel": "excel.exe",
        "word": "winword.exe",
        "powerpoint": "powerpnt.exe",
        "chrome": "chrome.exe",
        "firefox": "firefox.exe",
        "edge": "msedge.exe"
    }
    
    app_lower = app_name.lower()
    executable = app_mappings.get(app_lower, app_name)
    
    try:
        # Try to start the application
        subprocess.Popen([executable], shell=True)
        return {"ok": True, "opened": app_name, "method": "windows_shell"}
    except Exception as e:
        # Fallback: try with start command
        try:
            subprocess.run(["start", app_name], shell=True, check=True)
            return {"ok": True, "opened": app_name, "method": "windows_start"}
        except subprocess.CalledProcessError:
            return {"ok": False, "error": f"windows_open_failed:{str(e)}", "app": app_name}

def _open_macos_app(app_name: str) -> Dict:
    """Open app on macOS."""
    # Common macOS app mappings
    app_mappings = {
        "safari": "Safari",
        "chrome": "Google Chrome",
        "firefox": "Firefox",
        "excel": "Microsoft Excel",
        "word": "Microsoft Word",
        "powerpoint": "Microsoft PowerPoint",
        "notes": "Notes",
        "textedit": "TextEdit"
    }
    
    app_lower = app_name.lower()
    app_proper = app_mappings.get(app_lower, app_name)
    
    try:
        # Use AppleScript to open the application
        script = f'tell application "{app_proper}" to activate'
        subprocess.run(["osascript", "-e", script], check=True, capture_output=True)
        return {"ok": True, "opened": app_proper, "method": "applescript"}
    except subprocess.CalledProcessError as e:
        # Fallback: try with open command
        try:
            subprocess.run(["open", "-a", app_name], check=True)
            return {"ok": True, "opened": app_name, "method": "open_command"}
        except subprocess.CalledProcessError:
            return {"ok": False, "error": f"macos_open_failed:{str(e)}", "app": app_name}

def _open_linux_app(app_name: str) -> Dict:
    """Open app on Linux."""
    # Common Linux app mappings
    app_mappings = {
        "firefox": "firefox",
        "chrome": "google-chrome",
        "chromium": "chromium-browser",
        "gedit": "gedit",
        "kate": "kate",
        "libreoffice": "libreoffice",
        "calc": "libreoffice --calc",
        "writer": "libreoffice --writer"
    }
    
    app_lower = app_name.lower()
    command = app_mappings.get(app_lower, app_name)
    
    try:
        # Try to launch with subprocess
        subprocess.Popen(command.split(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"ok": True, "opened": app_name, "method": "subprocess"}
    except Exception as e:
        # Fallback: try with xdg-open for GUI apps
        try:
            subprocess.run(["xdg-open", app_name], check=True, capture_output=True)
            return {"ok": True, "opened": app_name, "method": "xdg_open"}
        except subprocess.CalledProcessError:
            return {"ok": False, "error": f"linux_open_failed:{str(e)}", "app": app_name}

# Test function for standalone execution
if __name__ == "__main__":
    # Test sandbox mode
    test_params = {"name": "Notepad", "sandbox": True}
    result = run(test_params)
    print("Sandbox test:", result)
    
    # Uncomment to test real mode (be careful!)
    # test_params = {"name": "Notepad", "sandbox": False}
    # result = run(test_params)
    # print("Real test:", result)
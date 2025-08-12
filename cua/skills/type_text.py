"""
CUA Skill: type_text
Types text with optional key combinations and delays.
"""

import time
from typing import Dict

def run(params: Dict) -> Dict:
    """
    Type text with optional special keys.
    
    params:
        text: str - Text to type
        enter: bool - Press Enter after typing (default: False)
        delay: float - Delay between characters in seconds (default: 0.05)
        sandbox: bool - If True, simulate the action
        
    returns:
        Dict with ok: bool, typed: str, simulated: bool, error: str
    """
    text = params.get("text", "")
    press_enter = params.get("enter", False)
    delay = params.get("delay", 0.05)
    sandbox = params.get("sandbox", True)
    
    if not text:
        return {"ok": False, "error": "missing_text"}
    
    if sandbox:
        # Simulate typing
        simulated_delay = len(text) * delay
        time.sleep(min(simulated_delay, 1.0))  # Cap simulation time
        
        result = {
            "ok": True,
            "typed": text,
            "simulated": True,
            "characters": len(text),
            "press_enter": press_enter
        }
        return result
    
    # Real typing logic
    try:
        import pyautogui
        
        # Configure pyautogui
        pyautogui.FAILSAFE = True  # Move mouse to corner to abort
        pyautogui.PAUSE = delay
        
        # Type the text
        pyautogui.typewrite(text, interval=delay)
        
        # Press Enter if requested
        if press_enter:
            pyautogui.press('enter')
        
        return {
            "ok": True,
            "typed": text,
            "characters": len(text),
            "press_enter": press_enter,
            "method": "pyautogui"
        }
        
    except ImportError:
        # pyautogui not available, try platform-specific fallbacks
        return _fallback_type_text(text, press_enter, delay)
    except Exception as e:
        return {"ok": False, "error": f"type_text_failed:{str(e)}", "text": text}

def _fallback_type_text(text: str, press_enter: bool, delay: float) -> Dict:
    """Fallback typing methods when pyautogui is not available."""
    import sys
    
    try:
        if sys.platform.startswith("win"):
            return _windows_type_text(text, press_enter)
        elif sys.platform == "darwin":
            return _macos_type_text(text, press_enter)
        else:
            return _linux_type_text(text, press_enter)
    except Exception as e:
        return {"ok": False, "error": f"fallback_type_failed:{str(e)}", "text": text}

def _windows_type_text(text: str, press_enter: bool) -> Dict:
    """Type text on Windows using win32 API or SendKeys."""
    try:
        # Try using pynput as a lightweight alternative
        from pynput.keyboard import Key, Controller
        
        keyboard = Controller()
        keyboard.type(text)
        
        if press_enter:
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
        
        return {"ok": True, "typed": text, "method": "pynput", "press_enter": press_enter}
        
    except ImportError:
        # Fallback: simulate with print (for debugging)
        print(f"[SIMULATED TYPING] {text}")
        if press_enter:
            print("[SIMULATED ENTER]")
        
        return {
            "ok": True,
            "typed": text,
            "method": "fallback_simulation", 
            "press_enter": press_enter,
            "note": "Real typing not available - install pyautogui or pynput"
        }

def _macos_type_text(text: str, press_enter: bool) -> Dict:
    """Type text on macOS using AppleScript."""
    import subprocess
    
    try:
        # Escape quotes in text for AppleScript
        escaped_text = text.replace('"', '\\"')
        script = f'tell application "System Events" to keystroke "{escaped_text}"'
        
        subprocess.run(["osascript", "-e", script], check=True, capture_output=True)
        
        if press_enter:
            enter_script = 'tell application "System Events" to key code 36'  # Enter key
            subprocess.run(["osascript", "-e", enter_script], check=True, capture_output=True)
        
        return {"ok": True, "typed": text, "method": "applescript", "press_enter": press_enter}
        
    except subprocess.CalledProcessError as e:
        return {"ok": False, "error": f"applescript_failed:{str(e)}", "text": text}

def _linux_type_text(text: str, press_enter: bool) -> Dict:
    """Type text on Linux using xdotool."""
    import subprocess
    
    try:
        # Use xdotool to type text
        subprocess.run(["xdotool", "type", "--delay", "50", text], check=True, capture_output=True)
        
        if press_enter:
            subprocess.run(["xdotool", "key", "Return"], check=True, capture_output=True)
        
        return {"ok": True, "typed": text, "method": "xdotool", "press_enter": press_enter}
        
    except subprocess.CalledProcessError as e:
        return {"ok": False, "error": f"xdotool_failed:{str(e)}", "text": text}
    except FileNotFoundError:
        # xdotool not installed
        return {"ok": False, "error": "xdotool_not_found", "text": text, "note": "Install xdotool for Linux typing"}

# Test function for standalone execution
if __name__ == "__main__":
    # Test sandbox mode
    test_params = {"text": "Hello from CUA!", "enter": True, "sandbox": True}
    result = run(test_params)
    print("Sandbox test:", result)
    
    # Uncomment to test real mode (be careful - will actually type!)
    # test_params = {"text": "Test typing", "sandbox": False}
    # result = run(test_params)
    # print("Real test:", result)
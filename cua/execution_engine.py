#!/usr/bin/env python3
"""
CUA Execution Engine - Computer Use Automation
Executes sequential actions with retry logic, logging, and screenshot capture.
"""

import json
import time
import uuid
import argparse
import importlib
import importlib.util
import traceback
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Global settings
CUA_SANDBOX = True
MAX_RETRIES = 3
DEFAULT_TIMEOUT_MS = 30000
LOGS_DIR = Path("cua/logs")
RUNS_DIR = LOGS_DIR / "runs"
SCREENSHOTS_DIR = LOGS_DIR / "screenshots"

class CUAEngine:
    def __init__(self, sandbox: bool = True, max_retries: int = MAX_RETRIES):
        self.sandbox = sandbox
        self.max_retries = max_retries
        self.run_id = str(uuid.uuid4())[:8]
        self.start_time = datetime.now()
        self.skills_cache = {}
        
        # Ensure directories exist
        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        
        # Initialize run log
        self.run_log_path = RUNS_DIR / f"run_{self.run_id}.jsonl"
        self.step_count = 0
        
    def _load_skill(self, skill_name: str):
        """Load skill module dynamically."""
        if skill_name in self.skills_cache:
            return self.skills_cache[skill_name]
            
        try:
            # Try direct import from skills directory first
            import sys
            from pathlib import Path
            
            # Add current directory to Python path if not already there
            current_dir = str(Path(__file__).parent.parent)
            if current_dir not in sys.path:
                sys.path.insert(0, current_dir)
            
            # Load from skills directory
            module_path = f"cua.skills.{skill_name}"
            module = importlib.import_module(module_path)
            self.skills_cache[skill_name] = module
            return module
        except ImportError as e:
            # Fallback: try direct file import
            try:
                skill_file = Path(__file__).parent / "skills" / f"{skill_name}.py"
                if skill_file.exists():
                    spec = importlib.util.spec_from_file_location(skill_name, skill_file)
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    self.skills_cache[skill_name] = module
                    return module
            except Exception as fallback_e:
                pass
            
            raise ImportError(f"Skill '{skill_name}' not found: {e}")
    
    def _take_screenshot(self, step_name: str) -> Optional[str]:
        """Take screenshot if available."""
        try:
            import pyautogui
            screenshot_path = SCREENSHOTS_DIR / f"{self.run_id}_step_{self.step_count}_{step_name}.png"
            screenshot = pyautogui.screenshot()
            screenshot.save(screenshot_path)
            return str(screenshot_path)
        except ImportError:
            # pyautogui not available, create placeholder
            screenshot_path = SCREENSHOTS_DIR / f"{self.run_id}_step_{self.step_count}_{step_name}.txt"
            screenshot_path.write_text(f"Screenshot placeholder for step: {step_name}")
            return str(screenshot_path)
        except Exception as e:
            return f"screenshot_error:{e}"
    
    def _log_step(self, action: Dict, result: Dict, attempt: int, duration_ms: float, screenshot_path: Optional[str]):
        """Log step to JSONL file."""
        log_entry = {
            "run_id": self.run_id,
            "step": self.step_count,
            "timestamp": datetime.now().isoformat(),
            "skill": action.get("skill"),
            "params": action.get("params", {}),
            "attempt": attempt,
            "duration_ms": round(duration_ms, 2),
            "result": result,
            "screenshot": screenshot_path,
            "sandbox": self.sandbox
        }
        
        with self.run_log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
    
    def _exponential_backoff(self, attempt: int) -> float:
        """Calculate exponential backoff with jitter."""
        import random
        base_delay = min(2 ** attempt, 30)  # Cap at 30 seconds
        jitter = random.uniform(0.1, 0.3)
        return base_delay + jitter
    
    def execute_action(self, action: Dict) -> Dict:
        """Execute a single action with retry logic."""
        skill_name = action.get("skill")
        params = action.get("params", {})
        max_retries = action.get("max_retries", self.max_retries)
        timeout_ms = action.get("timeout_ms", DEFAULT_TIMEOUT_MS)
        
        if not skill_name:
            return {"ok": False, "error": "missing_skill_name"}
        
        # Add sandbox flag to params
        params["sandbox"] = self.sandbox
        
        self.step_count += 1
        
        for attempt in range(1, max_retries + 1):
            start_time = time.time()
            screenshot_path = None
            
            try:
                # Take screenshot before action
                screenshot_path = self._take_screenshot(f"{skill_name}_before")
                
                # Load and execute skill
                skill_module = self._load_skill(skill_name)
                result = skill_module.run(params)
                
                duration_ms = (time.time() - start_time) * 1000
                
                # Log the step
                self._log_step(action, result, attempt, duration_ms, screenshot_path)
                
                # Check if successful
                if result.get("ok", False):
                    return result
                
                # If not successful and not last attempt, wait before retry
                if attempt < max_retries:
                    backoff_time = self._exponential_backoff(attempt)
                    time.sleep(backoff_time)
                
            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                error_result = {
                    "ok": False, 
                    "error": f"skill_execution_failed:{str(e)}", 
                    "traceback": traceback.format_exc()
                }
                
                # Log the error
                self._log_step(action, error_result, attempt, duration_ms, screenshot_path)
                
                # If not last attempt, wait before retry
                if attempt < max_retries:
                    backoff_time = self._exponential_backoff(attempt)
                    time.sleep(backoff_time)
        
        # All attempts failed
        return {"ok": False, "error": f"max_retries_exceeded:{max_retries}"}
    
    def execute_workflow(self, actions: List[Dict]) -> Dict:
        """Execute a complete workflow."""
        workflow_start = time.time()
        results = []
        success_count = 0
        error_count = 0
        
        print(f"[CUA] Starting workflow execution (Run ID: {self.run_id})")
        print(f"[CUA] Sandbox mode: {'ON' if self.sandbox else 'OFF'}")
        print(f"[CUA] Actions to execute: {len(actions)}")
        
        for i, action in enumerate(actions, 1):
            print(f"[CUA] Step {i}/{len(actions)}: {action.get('skill', 'unknown')}")
            
            result = self.execute_action(action)
            results.append(result)
            
            if result.get("ok", False):
                success_count += 1
                print(f"[CUA] ✓ Step {i} completed successfully")
            else:
                error_count += 1
                print(f"[CUA] ✗ Step {i} failed: {result.get('error', 'unknown_error')}")
                
                # Check if this is a hard failure (should stop workflow)
                if action.get("stop_on_failure", False):
                    print(f"[CUA] Stopping workflow due to critical failure")
                    break
        
        workflow_duration = (time.time() - workflow_start) * 1000
        
        # Create summary report
        report = {
            "run_id": self.run_id,
            "timestamp": self.start_time.isoformat(),
            "duration_ms": round(workflow_duration, 2),
            "sandbox": self.sandbox,
            "actions_total": len(actions),
            "actions_executed": len(results),
            "success_count": success_count,
            "error_count": error_count,
            "success_rate": success_count / len(results) if results else 0,
            "ok": error_count == 0,
            "results": results,
            "log_file": str(self.run_log_path)
        }
        
        print(f"[CUA] Workflow completed in {workflow_duration:.1f}ms")
        print(f"[CUA] Success rate: {success_count}/{len(results)} ({report['success_rate']:.1%})")
        print(f"[CUA] Log file: {self.run_log_path}")
        
        return report

def load_skill_registry() -> Dict[str, str]:
    """Load skill registry mapping."""
    try:
        with open("cua/skill_registry.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        # Return default registry
        return {
            "open_app": "cua.skills.open_app",
            "type_text": "cua.skills.type_text",
            "save_file": "cua.skills.save_file",
            "browser_open_url": "cua.skills.browser_open_url",
            "download_file": "cua.skills.download_file"
        }

def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(description="CUA Execution Engine")
    parser.add_argument("--actions", required=True, help="Path to actions JSON file")
    parser.add_argument("--sandbox", type=int, default=1, help="Sandbox mode (1=on, 0=off)")
    parser.add_argument("--max-retries", type=int, default=MAX_RETRIES, help="Max retries per action")
    
    args = parser.parse_args()
    
    # Load actions
    try:
        with open(args.actions, "r") as f:
            actions = json.load(f)
    except Exception as e:
        print(f"Error loading actions file: {e}")
        return 1
    
    # Initialize engine
    sandbox_mode = bool(args.sandbox)
    engine = CUAEngine(sandbox=sandbox_mode, max_retries=args.max_retries)
    
    # Execute workflow
    try:
        report = engine.execute_workflow(actions)
        
        # Print JSON report
        print("\n" + "="*60)
        print("EXECUTION REPORT")
        print("="*60)
        print(json.dumps(report, indent=2))
        
        # Return appropriate exit code
        return 0 if report["ok"] else 1
        
    except Exception as e:
        print(f"Fatal error: {e}")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())
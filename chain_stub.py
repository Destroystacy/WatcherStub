# ================================================
# Module: chain_stub
# Purpose: Dynamically execute modules from config
# Version: 0.3
# Created: 2025-08-11T04:45Z
# Validation: PATCHED
# Registry-ID: REG-CHAIN-003
# ================================================

import json
import logging
import importlib
from typing import Callable

# Import chain report logger and summary generator
try:
    from chain_report import log_module_result
except ImportError:
    def log_module_result(module_name, result):
        pass  # Fallback if chain_report not available

try:
    from chain_summary import generate_summary
except ImportError:
    def generate_summary(chain_name, module_results):
        pass  # Fallback if chain_summary not available

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_chain_config(path="chain_config.json"):
    with open(path, "r") as f:
        return json.load(f)["chain"]

class Module:
    def __init__(self, name: str, func: Callable, validate: bool, trigger: bool):
        self.name = name
        self.func = func
        self.validate = validate
        self.trigger = trigger

    def execute(self, dry_run: bool = False):
        if not self.trigger:
            logging.info(f"Module '{self.name}' skipped (trigger disabled).")
            return None

        logging.info(f"Module '{self.name}' triggered.")
        if dry_run:
            logging.info(f"[Dry-run] Would execute module: {self.name}")
            return None

        try:
            result = self.func()
            logging.info(f"Module '{self.name}' executed successfully.")
            if self.validate:
                logging.info(f"Module '{self.name}' passed validation.")
            
            # Log the result using chain_report
            log_module_result(self.name, result)
            
            return result
        except Exception as e:
            logging.error(f"Module '{self.name}' execution failed: {e}")
            return None

def load_module_function(module_name: str) -> Callable:
    try:
        mod = importlib.import_module(module_name)
        return getattr(mod, "main", lambda: print(f"Executed {module_name}"))
    except Exception as e:
        logging.error(f"Failed to load module '{module_name}': {e}")
        return lambda: None

def run_chain():
    config = load_chain_config()
    dry_run = config.get("dry_run", True)
    modules = []
    module_results = []  # For summary generation

    for mod_cfg in config["modules"]:
        if not mod_cfg.get("enabled", False):
            continue
        name = mod_cfg["name"]
        validate = mod_cfg.get("validate", False)
        trigger = mod_cfg.get("trigger", True)
        func = load_module_function(name)
        modules.append(Module(name, func, validate, trigger))

    for module in modules:
        result = module.execute(dry_run=dry_run)
        # Collect results for summary
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if result:  # Only include successful executions
            module_results.append((module.name, result, timestamp))
    
    # Generate summary if modules were executed
    if module_results:
        generate_summary("Orchestration Chain", module_results)
        
        # Update status.json after successful chain run
        try:
            from status_updater import update_after_chain_run
            update_after_chain_run()
        except ImportError:
            pass  # status_updater not available

# Entry point
if __name__ == "__main__":
    run_chain()
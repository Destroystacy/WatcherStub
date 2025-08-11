# ================================================
# Module: watcher_stub
# Purpose: Poll registry and trigger chain updates
# Version: 0.1
# Created: 2025-08-11T04:15Z
# Validation: PENDING
# Registry-ID: REG-WATCHER-001
# ================================================

import json
import time
import os
from datetime import datetime

# Alias for compatibility with main orchestrator
Watcher = None

class RegistryWatcher:
    def __init__(self, registry_path, interval=60):
        self.registry_path = registry_path
        self.interval = interval
        self.last_triggered = {}

    def load_registry(self):
        if not os.path.exists(self.registry_path):
            print(f"Registry file not found: {self.registry_path}")
            return {}
        with open(self.registry_path, 'r') as f:
            return json.load(f).get("registry", {})

    def check_for_updates(self, registry):
        triggered_modules = []
        for module, data in registry.items():
            last_run = data.get("last_run", "")
            if module not in self.last_triggered or self.last_triggered[module] != last_run:
                triggered_modules.append(module)
                self.last_triggered[module] = last_run
        return triggered_modules

    def run(self):
        print("Starting registry watcher...")
        while True:
            registry = self.load_registry()
            triggered = self.check_for_updates(registry)
            timestamp = datetime.utcnow().isoformat()
            if triggered:
                print(f"[{timestamp}] Triggered modules: {triggered}")
            else:
                print(f"[{timestamp}] No updates detected.")
            time.sleep(self.interval)

# Create alias for main orchestrator compatibility
Watcher = RegistryWatcher

def main():
    print("[watcher_stub] Trigger check simulated.")
    return {"status": "triggered"}

# Example usage
if __name__ == "__main__":
    watcher = RegistryWatcher(registry_path="./registry.json", interval=60)
    watcher.run()
# ================================================
# Module: test_modules
# Purpose: Dry-run test scripts per module
# Version: 0.1
# Created: 2025-08-11T22:00Z
# Registry-ID: REG-TEST-MODULES-001
# ================================================

"""
Comprehensive dry-run test scripts for all orchestration modules.
Validates module functionality without affecting system state.
"""

import sys
import importlib
import json

def test_module_import(module_name):
    """Test if a module can be imported and has main() function."""
    try:
        mod = importlib.import_module(module_name)
        if hasattr(mod, 'main'):
            print(f"✅ {module_name}: Import successful, main() found")
            return True
        else:
            print(f"⚠️ {module_name}: Import successful, but no main() function")
            return False
    except Exception as e:
        print(f"❌ {module_name}: Import failed - {e}")
        return False

def test_chain_config():
    """Test chain configuration file validity."""
    try:
        with open("chain_config.json", "r") as f:
            config = json.load(f)
        
        required_keys = ["chain", "dry_run"]
        for key in required_keys:
            if key not in config:
                print(f"❌ chain_config.json: Missing key '{key}'")
                return False
        
        modules = config["chain"]["modules"]
        print(f"✅ chain_config.json: Valid with {len(modules)} modules configured")
        return True
        
    except Exception as e:
        print(f"❌ chain_config.json: Invalid - {e}")
        return False

def test_registry_file():
    """Test registry.json validity."""
    try:
        with open("registry.json", "r") as f:
            registry = json.load(f)
        
        module_count = len(registry.get("modules", {}))
        print(f"✅ registry.json: Valid with {module_count} registered modules")
        return True
        
    except Exception as e:
        print(f"❌ registry.json: Invalid - {e}")
        return False

def test_status_file():
    """Test status.json validity and structure."""
    try:
        with open("status.json", "r") as f:
            status = json.load(f)
        
        required_sections = ["status_snapshot", "modules"]
        for section in required_sections:
            if section not in status:
                print(f"❌ status.json: Missing section '{section}'")
                return False
        
        cycles = status["status_snapshot"].get("execution_cycles", 0)
        print(f"✅ status.json: Valid with {cycles} execution cycles")
        return True
        
    except Exception as e:
        print(f"❌ status.json: Invalid - {e}")
        return False

def run_dry_run_tests():
    """Run comprehensive dry-run tests for all modules."""
    print("🧪 Running Orchestration System Dry-Run Tests\n")
    
    # Test configuration files
    print("📄 Testing Configuration Files:")
    config_tests = [
        test_chain_config(),
        test_registry_file(), 
        test_status_file()
    ]
    
    # Test module imports
    print("\n📦 Testing Module Imports:")
    test_modules = [
        "watcher_stub", "patch_stub", "registry_sync", "dashboard_log",
        "handoff_stub", "validate_stub", "archive_stub", "rollback_stub", 
        "chain_stub", "sync_stub", "launch_stub", "status_stub",
        "chain_report", "chain_summary", "summary_watcher", "status_monitor",
        "status_updater"
    ]
    
    import_tests = [test_module_import(module) for module in test_modules]
    
    # Summary
    print(f"\n📊 Test Results:")
    print(f"Configuration Tests: {sum(config_tests)}/{len(config_tests)} passed")
    print(f"Module Import Tests: {sum(import_tests)}/{len(import_tests)} passed")
    
    total_passed = sum(config_tests) + sum(import_tests)
    total_tests = len(config_tests) + len(import_tests)
    
    if total_passed == total_tests:
        print(f"🎉 All {total_tests} tests passed! System ready for execution.")
        return True
    else:
        print(f"⚠️ {total_tests - total_passed} tests failed. Please review before execution.")
        return False

if __name__ == "__main__":
    run_dry_run_tests()
#!/usr/bin/env python3
"""
Deployment validation script for Abraham Orchestration System.
This script validates that all deployment requirements are met.
"""

import sys
import os
from pathlib import Path

def validate_deployment():
    """Validate deployment readiness."""
    print("🔍 Abraham Orchestration System - Deployment Validation")
    print("=" * 60)
    
    checks = []
    
    # Check 1: Requirements file exists
    try:
        req_path = Path("requirements.txt")
        if req_path.exists():
            with open(req_path, 'r') as f:
                reqs = [line.strip() for line in f if line.strip() and not line.startswith('#')]
            checks.append(("✅", f"requirements.txt exists with {len(reqs)} dependencies"))
        else:
            checks.append(("❌", "requirements.txt missing"))
    except Exception as e:
        checks.append(("❌", f"Error reading requirements.txt: {e}"))
    
    # Check 2: Entry points exist
    entry_points = ["main.py", "wsgi.py", "app.py", "run.py"]
    for entry in entry_points:
        if Path(entry).exists():
            checks.append(("✅", f"{entry} exists"))
        else:
            checks.append(("❌", f"{entry} missing"))
    
    # Check 3: WSGI application callable
    try:
        import main
        if hasattr(main, 'application'):
            checks.append(("✅", "WSGI application callable available"))
        else:
            checks.append(("❌", "WSGI application callable not found"))
    except ImportError as e:
        checks.append(("❌", f"Cannot import main.py: {e}"))
    
    # Check 4: Flask app imports
    try:
        from app import app
        checks.append(("✅", "Flask app imports successfully"))
    except ImportError as e:
        checks.append(("❌", f"Cannot import Flask app: {e}"))
    
    # Check 5: Package configuration
    config_files = ["pyproject.toml", "setup.py"]
    for config in config_files:
        if Path(config).exists():
            checks.append(("✅", f"{config} exists"))
        else:
            checks.append(("❌", f"{config} missing"))
    
    # Print results
    for status, message in checks:
        print(f"{status} {message}")
    
    # Summary
    passed = sum(1 for status, _ in checks if status == "✅")
    total = len(checks)
    print("\n" + "=" * 60)
    print(f"Validation Summary: {passed}/{total} checks passed")
    
    if passed == total:
        print("🎉 Deployment validation PASSED - Ready to deploy!")
        return True
    else:
        print("⚠️  Deployment validation FAILED - Issues need to be resolved")
        return False

if __name__ == "__main__":
    success = validate_deployment()
    sys.exit(0 if success else 1)
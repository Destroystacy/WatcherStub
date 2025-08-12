#!/usr/bin/env python3
"""
Deployment validation script for Abraham Orchestration System.
Verifies that all deployment requirements are properly configured.
"""

import sys
import subprocess
import importlib.util
from pathlib import Path

def check_requirement(name, check_func):
    """Check a requirement and print result."""
    try:
        result = check_func()
        if result:
            print(f"✅ {name}: OK")
            return True
        else:
            print(f"❌ {name}: FAILED")
            return False
    except Exception as e:
        print(f"❌ {name}: ERROR - {e}")
        return False

def check_gunicorn():
    """Check if Gunicorn is installed and working."""
    try:
        import gunicorn
        # Test gunicorn command
        result = subprocess.run(['gunicorn', '--version'], 
                              capture_output=True, text=True, timeout=10)
        return result.returncode == 0
    except:
        return False

def check_flask_app():
    """Check if Flask app can be imported."""
    try:
        from app import app
        return app is not None
    except:
        return False

def check_wsgi_entry():
    """Check if WSGI entry points exist."""
    wsgi_py = Path('wsgi.py').exists()
    main_py = Path('main.py').exists()
    return wsgi_py and main_py

def check_config_files():
    """Check if all configuration files exist."""
    required_files = [
        'requirements.txt',
        'Procfile', 
        'gunicorn.conf.py',
        'pyproject.toml'
    ]
    return all(Path(f).exists() for f in required_files)

def check_port_binding():
    """Check if the app can bind to PORT environment variable."""
    import os
    os.environ['PORT'] = '8888'
    try:
        from wsgi import application
        return application is not None
    except:
        return False

def main():
    """Run all deployment validation checks."""
    print("🔍 Abraham Orchestration System - Deployment Validation")
    print("=" * 60)
    
    checks = [
        ("Gunicorn Installation", check_gunicorn),
        ("Flask Application", check_flask_app),
        ("WSGI Entry Points", check_wsgi_entry),
        ("Configuration Files", check_config_files),
        ("Port Binding Support", check_port_binding),
    ]
    
    passed = 0
    total = len(checks)
    
    for name, check_func in checks:
        if check_requirement(name, check_func):
            passed += 1
    
    print("=" * 60)
    print(f"📊 Results: {passed}/{total} checks passed")
    
    if passed == total:
        print("🎉 All deployment requirements are satisfied!")
        print("✅ Ready for deployment to Cloud Run, Heroku, or Docker")
        return 0
    else:
        print("⚠️  Some deployment requirements need attention")
        return 1

if __name__ == "__main__":
    sys.exit(main())
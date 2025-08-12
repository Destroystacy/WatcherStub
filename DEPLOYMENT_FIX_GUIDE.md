# Deployment Configuration Fix Guide

## Issue Identified
The deployment configuration was attempting to use `uvicorn` (FastAPI/ASGI server) to run a Flask application (WSGI), which causes the deployment failure.

## Root Cause
```
Current (INCORRECT): uvicorn main:app --host 0.0.0.0 --port ${PORT}
Should be (CORRECT): gunicorn --bind 0.0.0.0:${PORT} main:application
```

## Required Fixes

### 1. Update Deployment Run Command
**In the `.replit` file, change the deployment configuration:**

From:
```toml
[deployment]
deploymentTarget = "cloudrun"
build = ["sh", "-c", "pip install -r requirements.txt || pip install -e"]
run = ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
```

To:
```toml
[deployment]
deploymentTarget = "cloudrun"
build = ["sh", "-c", "pip install -r requirements.txt"]
run = ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT} main:application"]
```

### 2. Alternative Deployment Options

If you prefer using Python directly instead of gunicorn:
```toml
run = ["sh", "-c", "python main.py"]
```

### 3. Verification Steps

After applying the fix:

1. **Test local WSGI compatibility:**
   ```bash
   python -c "from main import application; print('WSGI OK')"
   ```

2. **Test gunicorn locally:**
   ```bash
   gunicorn --bind 0.0.0.0:5000 main:application
   ```

3. **Test Python entry point:**
   ```bash
   PORT=5000 python main.py
   ```

## Available Entry Points

Your application supports multiple entry points:

- `main:application` - Primary WSGI entry point (recommended for production)
- `wsgi:application` - Alternative WSGI entry point
- `python main.py` - Direct Python execution (respects PORT env var)
- `python app.py` - Development server

## Dependencies Confirmed

✅ All required dependencies are present:
- Flask==3.1.1
- flask-cors==6.0.1
- gunicorn>=21.2.0 (for production WSGI server)

## Quick Fix Summary

**The core issue:** Replace `uvicorn main:app` with `gunicorn --bind 0.0.0.0:${PORT} main:application` in the deployment run command.

This change aligns the deployment with your Flask/WSGI application architecture instead of trying to use a FastAPI/ASGI server.
# Abraham Orchestration System - Deployment Guide

## Deployment Configuration Fixed

This project has been configured to resolve the Flask/WSGI vs FastAPI/ASGI deployment mismatch that was causing deployment failures.

### Fixed Issues

1. **Server Mismatch**: Changed from `uvicorn` (ASGI) to `gunicorn` (WSGI) to properly serve the Flask application
2. **Build Command**: Cleaned up build command to use standard `pip install -r requirements.txt`
3. **WSGI Entry Point**: Created proper WSGI entry points for deployment compatibility

### Deployment Files

- **`wsgi.py`**: Primary WSGI entry point for Gunicorn deployment
- **`main.py`**: Alternative WSGI entry point with backward compatibility
- **`gunicorn.conf.py`**: Production-ready Gunicorn configuration
- **`Procfile`**: Heroku-compatible process definition
- **`requirements.txt`**: All dependencies including Gunicorn >=21.2.0
- **`pyproject.toml`**: Project metadata and dependencies

### Current Configuration

```toml
# .replit file contains (cannot be modified directly):
[deployment]
deploymentTarget = "cloudrun"
build = ["sh", "-c", "pip install -r requirements.txt"]
run = ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT} main:application"]
```

### Recommended Deployment Commands

For **Google Cloud Run** (current target):
```bash
gunicorn --config gunicorn.conf.py wsgi:application
```

For **Heroku**:
```bash
gunicorn --bind 0.0.0.0:$PORT wsgi:application
```

For **Docker**:
```dockerfile
CMD ["gunicorn", "--config", "gunicorn.conf.py", "wsgi:application"]
```

### Testing Deployment Configuration

Test locally with Gunicorn:
```bash
# Install dependencies
pip install -r requirements.txt

# Test with Gunicorn (production-like)
gunicorn --bind 0.0.0.0:5000 wsgi:application

# Test with Flask development server
python app.py
```

### Environment Variables

- `PORT`: Server port (default: 5000)
- `GUNICORN_WORKERS`: Number of worker processes (default: 2)

### Production Features

- **Auto-scaling workers**: Configurable worker processes
- **Request limiting**: Max 1000 requests per worker before restart
- **Proper logging**: Structured access and error logs
- **Health monitoring**: Built-in health check endpoint at `/api/healthz`
- **Memory management**: Worker restart on memory leaks
- **SSL support**: Ready for HTTPS configuration

### Key Changes Made

1. ✅ **Added Gunicorn** to requirements.txt and pyproject.toml
2. ✅ **Created wsgi.py** as primary WSGI entry point
3. ✅ **Updated Procfile** to use Gunicorn with proper config
4. ✅ **Added gunicorn.conf.py** with production settings
5. ✅ **Maintained main.py** for backward compatibility
6. ✅ **Verified Flask app compatibility** with WSGI

The deployment should now work correctly with any WSGI-compatible server and cloud platform.
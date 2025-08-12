#!/usr/bin/env python3
"""
WSGI entry point for Gunicorn deployment.
Alternative entry point that ensures proper WSGI compatibility.
"""

import os
import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

# Import the Flask app
from app import app

# WSGI application object
application = app

if __name__ == "__main__":
    # For direct execution (development mode)
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
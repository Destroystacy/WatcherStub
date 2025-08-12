#!/usr/bin/env python3
"""
WSGI entry point for deployment compatibility.
This file provides a WSGI-compatible entry point for the Flask app.
Compatible with Gunicorn, uWSGI, and other WSGI servers.
"""

import os
import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

# Import the Flask app from app.py
from app import app

# For WSGI deployment compatibility
application = app

if __name__ == '__main__':
    # Get port from environment variable or default to 5000
    port = int(os.environ.get('PORT', 5000))
    
    # Run the Flask application
    app.run(
        host='0.0.0.0',
        port=port,
        debug=False,
        threaded=True
    )
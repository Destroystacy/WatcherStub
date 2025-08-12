#!/usr/bin/env python3
"""
WSGI application entry point.
This is a standard WSGI entry point that many deployment systems expect.
"""

from app import app

# Standard WSGI application callable
application = app

if __name__ == "__main__":
    app.run()
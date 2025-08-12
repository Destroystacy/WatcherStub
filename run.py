#!/usr/bin/env python3
"""
Universal run script for Abraham Orchestration System.
This handles different deployment scenarios and environments.
"""

import os
import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

def main():
    """Main entry point for running the Abraham system."""
    # Import the Flask app
    from app import app
    
    # Get port from environment variable or default to 5000
    port = int(os.environ.get('PORT', 5000))
    
    # For Cloud Run and similar deployments, bind to all interfaces
    host = '0.0.0.0'
    
    print(f"Starting Abraham Orchestration System on {host}:{port}")
    
    # Run the Flask application
    app.run(
        host=host,
        port=port,
        debug=False,
        threaded=True
    )

if __name__ == '__main__':
    main()
#!/usr/bin/env python3
"""
Quick Start for Auriel AI Server
Bypasses complex initialization and starts the simple server directly
"""

import sys
import os
from pathlib import Path

def main():
    """Quick start the simple server"""
    print("=" * 50)
    print("Auriel AI Quick Start")
    print("=" * 50)
    
    # Change to the project directory
    project_root = Path(__file__).parent
    os.chdir(project_root)
    
    print(f"Working directory: {os.getcwd()}")
    print("Starting simple server...")
    print()
    print("Server will be available at:")
    print("  http://localhost:8000")
    print("  http://localhost:8000/upload")
    print("  http://localhost:8000/docs")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 50)
    
    try:
        # Import and run the simple server directly
        exec(open('simple_server.py').read())
    except KeyboardInterrupt:
        print("\n[INFO] Server stopped by user")
    except Exception as e:
        print(f"\n[ERROR] Failed to start server: {e}")
        print("\n[INFO] Manual fallback:")
        print("1. Run: python simple_server.py")
        print("2. Or run: python -m uvicorn simple_server:app --host 0.0.0.0 --port 8000 --reload")

if __name__ == "__main__":
    main()
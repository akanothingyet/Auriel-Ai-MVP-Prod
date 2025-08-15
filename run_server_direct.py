#!/usr/bin/env python3
"""
Direct Server Execution - Run the actual Auriel AI server
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    # Change to project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    print("=" * 60)
    print("AURIEL AI SERVER - DIRECT EXECUTION")
    print("=" * 60)
    print(f"Working directory: {os.getcwd()}")
    print("Executing: python infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py")
    print("=" * 60)
    
    # Execute the server directly
    server_path = "infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py"
    
    try:
        # Use subprocess.run to execute and show output in real-time
        result = subprocess.run([
            sys.executable, server_path
        ], cwd=str(project_dir))
        
        print(f"Server process completed with exit code: {result.returncode}")
        
    except KeyboardInterrupt:
        print("\nServer shutdown requested by user")
    except Exception as e:
        print(f"Error running server: {e}")

if __name__ == "__main__":
    main()
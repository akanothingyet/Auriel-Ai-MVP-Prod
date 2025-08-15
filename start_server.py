#!/usr/bin/env python3
"""
Server Startup Script for Auriel AI
Orchestrated by workflow-orchestrator for devops-engineer
"""

import subprocess
import sys
import os
import time
import requests
from pathlib import Path

def start_auriel_server():
    """Start the Auriel AI server and verify it's running"""
    
    # Change to the project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    print("=" * 60)
    print("STARTING AURIEL AI SERVER")
    print("=" * 60)
    print(f"Working directory: {os.getcwd()}")
    print(f"Starting server: python infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py")
    print("=" * 60)
    
    # Start the server as a subprocess
    server_path = "infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py"
    
    try:
        # Start the server
        process = subprocess.Popen([
            sys.executable, server_path
        ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        
        print("Server process started. Waiting for initialization...")
        
        # Monitor server output for a bit to see startup
        start_time = time.time()
        while time.time() - start_time < 30:  # Wait up to 30 seconds
            if process.poll() is not None:
                print(f"Server process exited early with code: {process.returncode}")
                output, _ = process.communicate()
                print("Server output:")
                print(output)
                return False
                
            # Try to check if server is responding
            try:
                response = requests.get("http://localhost:7777/health", timeout=2)
                if response.status_code == 200:
                    print("✅ Server is responding!")
                    print(f"Health check: {response.json()}")
                    return True
            except requests.exceptions.RequestException:
                pass  # Server not ready yet
                
            time.sleep(2)
            print(".", end="", flush=True)
        
        print("\n⚠️  Server startup taking longer than expected")
        print("Check server logs for more details")
        return False
        
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        return False

if __name__ == "__main__":
    success = start_auriel_server()
    if success:
        print("\n🚀 Server started successfully!")
        print("Key endpoints:")
        print("  • Health: http://localhost:7777/health")
        print("  • Upload: http://localhost:7777/upload")
        print("  • Docs: http://localhost:7777/docs")
    else:
        print("\n❌ Server startup failed")
        sys.exit(1)
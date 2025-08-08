#!/usr/bin/env python3
"""
Auriel AI Server Startup Script
Handles port conflicts and starts the server cleanly
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def main():
    """Start the Auriel AI server with proper setup"""
    print("🚀 Auriel AI Server Startup")
    print("=" * 40)
    
    # Get the project root
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    # Change to project directory
    os.chdir(project_root)
    
    # Step 1: Check and free ports if needed
    print("🔍 Checking ports...")
    try:
        result = subprocess.run([
            sys.executable, 
            "scripts/port_manager.py", 
            "--auriel-ports", 
            "--check-only"
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            print("❌ Some ports are occupied. Attempting to free them...")
            
            # Ask user for permission
            response = input("Do you want to automatically free occupied ports? (y/N): ").lower()
            if response in ['y', 'yes']:
                subprocess.run([
                    sys.executable, 
                    "scripts/port_manager.py", 
                    "--auriel-ports", 
                    "--force"
                ])
            else:
                print("❌ Ports not freed. Server may fail to start.")
        else:
            print("✅ All common ports are free")
            
    except Exception as e:
        print(f"⚠️  Warning: Could not check ports: {e}")
    
    # Step 2: Start the main API server
    print("\n🚀 Starting Auriel AI API Server...")
    print("📱 Web interface will be available at: http://localhost:8000/upload")
    print("📚 API documentation will be available at: http://localhost:8000/docs")
    print("\n🛑 Press Ctrl+C to stop the server")
    print("-" * 40)
    
    try:
        # Start the server
        subprocess.run([
            sys.executable, 
            "src/backend/main.py"
        ])
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
#!/usr/bin/env python3
"""
Simple Auriel AI Enhanced Server Restart Script
Switches from simple_server.py to auriel_enhanced_server.py
"""

import os
import sys
import time
import signal
import subprocess
from pathlib import Path

def kill_processes_on_port(port):
    """Kill all processes using the specified port"""
    try:
        print(f"Killing processes on port {port}...")
        
        if os.name == "nt":  # Windows
            result = subprocess.run(
                ["netstat", "-ano"], 
                capture_output=True, 
                text=True
            )
            
            pids = []
            for line in result.stdout.split("\n"):
                if f":{port}" in line and "LISTENING" in line:
                    parts = line.split()
                    if len(parts) >= 5:
                        pid = parts[-1]
                        try:
                            pids.append(int(pid))
                        except ValueError:
                            continue
            
            for pid in pids:
                try:
                    os.kill(pid, signal.SIGTERM)
                    print(f"  Terminated process {pid}")
                    time.sleep(0.5)
                except (OSError, ProcessLookupError):
                    print(f"  Process {pid} already terminated")
                    
        else:  # Unix/Linux
            subprocess.run(["pkill", "-f", f".*:{port}"], check=False)
            
    except Exception as e:
        print(f"Error killing processes: {e}")

def clear_cache():
    """Clear Python cache"""
    print("Clearing Python cache...")
    
    cache_dirs = ["__pycache__", "backend/__pycache__"]
    for cache_dir in cache_dirs:
        if os.path.exists(cache_dir):
            import shutil
            try:
                shutil.rmtree(cache_dir)
                print(f"  Cleared {cache_dir}")
            except Exception as e:
                print(f"  Could not clear {cache_dir}: {e}")

def verify_files():
    """Verify enhanced server files exist"""
    print("Verifying enhanced server files...")
    
    if not Path("auriel_enhanced_server.py").exists():
        print("ERROR: auriel_enhanced_server.py not found!")
        return False
        
    if not Path("enhanced_ai_orchestrator.py").exists():
        print("ERROR: enhanced_ai_orchestrator.py not found!")
        return False
        
    print("  All required files found")
    return True

def start_server():
    """Start the enhanced server"""
    try:
        print("Starting Auriel AI Enhanced Server...")
        
        import uvicorn
        
        print("\n" + "="*60)
        print("AURIEL AI ENHANCED SERVER - STARTING")
        print("="*60)
        print("Server URL:     http://localhost:8000")
        print("Upload Page:    http://localhost:8000/upload")  
        print("Clips Gallery:  http://localhost:8000/clips")
        print("Dashboard:      http://localhost:8000/dashboard")
        print("API Docs:       http://localhost:8000/docs")
        print("Health Check:   http://localhost:8000/health")
        print("="*60)
        print("AI Systems:     52 Active")
        print("Features:       Video Processing, Clip Generation")
        print("Performance:    Optimized for Speed")
        print("="*60)
        print("NOTE: /clips route is now available!")
        print("This replaces the old simple_server.py")
        print("="*60)
        print()
        
        uvicorn.run(
            "auriel_enhanced_server:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
        
    except Exception as e:
        print(f"Failed to start server: {e}")
        print("\nManual startup:")
        print("  python auriel_enhanced_server.py")
        print("  OR")
        print("  python -m uvicorn auriel_enhanced_server:app --host 0.0.0.0 --port 8000 --reload")
        sys.exit(1)

def main():
    """Main function"""
    print("="*60)
    print("AURIEL AI ENHANCED SERVER RESTART")
    print("Switching to Enhanced Server with /clips route")
    print("="*60)
    
    print("\nStep 1: Stopping old server...")
    kill_processes_on_port(8000)
    
    print("\nStep 2: Clearing cache...")
    clear_cache()
    
    print("\nStep 3: Verifying files...")
    if not verify_files():
        print("File verification failed!")
        sys.exit(1)
    
    print("\nStep 4: Starting enhanced server...")
    print("="*60)
    
    start_server()

if __name__ == "__main__":
    main()
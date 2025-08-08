#!/usr/bin/env python3
"""
Restart Enhanced Auriel AI Server with 52 AI Systems
"""
import os
import sys
import time
import subprocess
import signal

def kill_processes_on_port(port=8000):
    """Kill all processes using the specified port"""
    print(f"Stopping any processes on port {port}...")
    
    try:
        # Windows command to find process using port
        cmd = f'netstat -ano | findstr :{port}'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.stdout:
            lines = result.stdout.strip().split('\n')
            pids = set()
            
            for line in lines:
                parts = line.split()
                if len(parts) > 4:
                    pid = parts[-1]
                    if pid.isdigit():
                        pids.add(pid)
            
            for pid in pids:
                try:
                    # Kill the process
                    subprocess.run(f'taskkill /F /PID {pid}', shell=True, check=True)
                    print(f"  Killed process {pid}")
                except:
                    pass
                    
            if pids:
                print("  Waiting for ports to be released...")
                time.sleep(2)
        else:
            print("  No processes found on port 8000")
            
    except Exception as e:
        print(f"  Error checking port: {e}")

def clear_cache():
    """Clear Python cache"""
    print("Clearing Python cache...")
    cache_cleared = 0
    
    for root, dirs, files in os.walk('.'):
        if '__pycache__' in dirs:
            cache_dir = os.path.join(root, '__pycache__')
            try:
                import shutil
                shutil.rmtree(cache_dir)
                cache_cleared += 1
            except:
                pass
                
    print(f"  Cleared {cache_cleared} cache directories")

def start_enhanced_server():
    """Start the enhanced server with all features"""
    print("\n" + "="*60)
    print("STARTING ENHANCED AURIEL AI SERVER")
    print("="*60)
    print("\nFeatures:")
    print("  - 52 AI Systems with real processing")
    print("  - Video clip generation with FFmpeg")
    print("  - Working video players in clips gallery")
    print("  - Real-time progress tracking")
    print("\nStarting server...")
    print("-"*60)
    
    # Start the enhanced server
    try:
        subprocess.run([sys.executable, "auriel_enhanced_server.py"])
    except KeyboardInterrupt:
        print("\n\nServer stopped by user")
    except Exception as e:
        print(f"\nError starting server: {e}")
        print("\nTrying alternative start method...")
        os.system("python auriel_enhanced_server.py")

def main():
    print("="*60)
    print("AURIEL AI ENHANCED SERVER RESTART")
    print("="*60)
    
    # Kill existing processes
    kill_processes_on_port(8000)
    
    # Clear cache
    clear_cache()
    
    # Start enhanced server
    start_enhanced_server()

if __name__ == "__main__":
    main()
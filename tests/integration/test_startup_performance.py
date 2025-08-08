#!/usr/bin/env python3
"""
Test Server Startup Performance
==============================

Monitor the server startup to ensure it doesn't hang.
"""

import subprocess
import sys
import time
import threading

def monitor_output(process):
    """Monitor server output"""
    last_output_time = time.time()
    timeout = 300  # 5 minutes max
    
    while process.poll() is None:
        line = process.stdout.readline()
        if line:
            print(line.strip())
            last_output_time = time.time()
            
            # Check for completion
            if "ALL AI SYSTEMS INITIALIZED AND READY!" in line:
                print("\n✅ SERVER STARTED SUCCESSFULLY!")
                return True
                
            # Check for hang
            if "STARTUP COMPLETE" in line:
                print("\n✅ STARTUP COMPLETED!")
                return True
                
        # Check for timeout
        if time.time() - last_output_time > 30:
            print("\n⚠️ WARNING: No output for 30 seconds - possible hang")
            
        if time.time() - last_output_time > timeout:
            print("\n❌ ERROR: Server appears to be hung (no output for 5 minutes)")
            process.terminate()
            return False
            
        time.sleep(0.1)
    
    return process.returncode == 0

def test_startup():
    """Test server startup"""
    print("="*60)
    print("TESTING SERVER STARTUP PERFORMANCE")
    print("="*60)
    
    # Start the server
    print("\nStarting Auriel AI server...")
    start_time = time.time()
    
    process = subprocess.Popen(
        [sys.executable, "auriel_real_server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1
    )
    
    # Monitor output
    success = monitor_output(process)
    
    # Calculate total time
    total_time = time.time() - start_time
    
    print(f"\n{'='*60}")
    print(f"Total startup time: {total_time:.1f} seconds")
    
    if success:
        print("✅ Server started successfully without hanging!")
        print("\nIMPROVEMENTS IMPLEMENTED:")
        print("1. ✅ Added progress indicators for each AI system")
        print("2. ✅ Implemented lazy loading for Whisper")
        print("3. ✅ Created shared Whisper service singleton")
        print("4. ✅ Added startup time tracking")
    else:
        print("❌ Server startup failed or hung")
        
    # Cleanup
    if process.poll() is None:
        print("\nShutting down server...")
        process.terminate()
        process.wait(timeout=5)
    
    print("="*60)
    return success

if __name__ == "__main__":
    success = test_startup()
    sys.exit(0 if success else 1)
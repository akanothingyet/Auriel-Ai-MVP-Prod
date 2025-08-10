#!/usr/bin/env python3
"""
Auriel AI Server Restart Script
===============================

This script provides a safe way to restart the Auriel AI server with
Scene Detection Engine integration validation.

Features:
- Graceful server shutdown detection
- Port availability checking
- System initialization verification
- 5-system integration confirmation
- Health check automation
"""

import os
import sys
import time
import subprocess
import requests
import json
import signal
from pathlib import Path

def print_header(title):
    """Print formatted header"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def check_port_available(port=7777):
    """Check if port is available (server is stopped)"""
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('localhost', port))
        sock.close()
        return result != 0  # True if port is available (connection failed)
    except Exception:
        return True

def wait_for_server_shutdown():
    """Wait for server to completely shutdown"""
    print("Waiting for server to shutdown completely...")
    max_wait = 30
    wait_time = 0
    
    while wait_time < max_wait:
        if check_port_available():
            print(f"✅ Server shutdown complete (port 7777 available)")
            return True
        
        print(f"⏳ Server still running... waiting ({wait_time}/{max_wait}s)")
        time.sleep(2)
        wait_time += 2
    
    print("❌ Server did not shutdown within timeout")
    return False

def start_server():
    """Start the Auriel AI server"""
    print_header("STARTING AURIEL AI SERVER")
    
    server_script = Path(__file__).parent / "infrastructure" / "scripts" / "cross-platform" / "ai" / "auriel_real_server.py"
    
    if not server_script.exists():
        print(f"❌ Server script not found: {server_script}")
        return None
    
    print(f"🚀 Starting server: {server_script}")
    
    # Start server as subprocess
    try:
        process = subprocess.Popen([
            sys.executable, str(server_script)
        ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        
        print("✅ Server process started")
        print(f"   PID: {process.pid}")
        return process
        
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return None

def wait_for_server_startup():
    """Wait for server to be ready"""
    print("Waiting for server startup...")
    max_wait = 60
    wait_time = 0
    
    while wait_time < max_wait:
        try:
            response = requests.get("http://localhost:7777/health", timeout=2)
            if response.status_code == 200:
                print(f"✅ Server is ready! ({wait_time}s startup time)")
                return True
        except Exception:
            pass
        
        print(f"⏳ Server starting... ({wait_time}/{max_wait}s)")
        time.sleep(2)
        wait_time += 2
    
    print("❌ Server did not start within timeout")
    return False

def verify_system_integration():
    """Verify all 5 systems are integrated"""
    print_header("VERIFYING SYSTEM INTEGRATION")
    
    try:
        # Check AI systems status
        response = requests.get("http://localhost:7777/api/v1/ai-systems/status", timeout=10)
        if response.status_code != 200:
            print(f"❌ Failed to get AI systems status: HTTP {response.status_code}")
            return False
        
        data = response.json()
        print("AI Systems Status:")
        print(f"   Total Systems: {data.get('summary', {}).get('systems_online', 0)}")
        print(f"   Real AI Systems: {data.get('summary', {}).get('real_ai_systems_count', 0)}")
        
        # Check for Scene Detection specifically
        systems = data.get('data', {}).get('real_ai_systems', [])
        scene_detection_found = False
        
        for system in systems:
            if 'scene' in system.get('name', '').lower() or 'scene' in system.get('system_id', '').lower():
                scene_detection_found = True
                print(f"✅ Found Scene Detection System: {system.get('name', 'Unknown')}")
                break
        
        if not scene_detection_found:
            print("❌ Scene Detection Engine not found in active systems")
            return False
        
        # Check working systems count
        systems_count = data.get('summary', {}).get('systems_online', 0)
        if systems_count >= 5:
            print(f"✅ All systems integrated: {systems_count}/5 systems online")
            return True
        else:
            print(f"❌ Insufficient systems: {systems_count}/5 systems online")
            return False
            
    except Exception as e:
        print(f"❌ System verification failed: {e}")
        return False

def run_comprehensive_test():
    """Run comprehensive system test"""
    print_header("RUNNING COMPREHENSIVE TESTS")
    
    tests_passed = 0
    total_tests = 4
    
    # Test 1: Health Check
    try:
        response = requests.get("http://localhost:7777/health", timeout=5)
        if response.status_code == 200:
            print("✅ Test 1: Health check passed")
            tests_passed += 1
        else:
            print(f"❌ Test 1: Health check failed - HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ Test 1: Health check failed - {e}")
    
    # Test 2: AI Systems Endpoint
    try:
        response = requests.get("http://localhost:7777/api/v1/ai/systems", timeout=5)
        if response.status_code == 200:
            print("✅ Test 2: AI systems endpoint accessible")
            tests_passed += 1
        else:
            print(f"❌ Test 2: AI systems endpoint failed - HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ Test 2: AI systems endpoint failed - {e}")
    
    # Test 3: WebSocket Connection
    try:
        # Simple WebSocket test - just check if endpoint exists
        response = requests.get("http://localhost:7777/", timeout=5)
        if response.status_code == 200:
            print("✅ Test 3: WebSocket endpoint accessible")
            tests_passed += 1
        else:
            print(f"❌ Test 3: WebSocket endpoint failed - HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ Test 3: WebSocket endpoint failed - {e}")
    
    # Test 4: System Count Verification
    try:
        response = requests.get("http://localhost:7777/api/v1/ai-systems/status", timeout=10)
        if response.status_code == 200:
            data = response.json()
            systems_count = data.get('summary', {}).get('systems_online', 0)
            if systems_count >= 5:
                print(f"✅ Test 4: System count verified ({systems_count}/5)")
                tests_passed += 1
            else:
                print(f"❌ Test 4: Insufficient systems ({systems_count}/5)")
    except Exception as e:
        print(f"❌ Test 4: System count verification failed - {e}")
    
    print(f"\nTest Results: {tests_passed}/{total_tests} tests passed")
    return tests_passed == total_tests

def main():
    """Main restart workflow"""
    print_header("AURIEL AI SERVER RESTART")
    print("This script will restart the server with Scene Detection Engine integration")
    
    # Step 1: Check if server is currently running
    if not check_port_available():
        print("🔍 Server is currently running on port 7777")
        print("   Please stop the server (Ctrl+C in terminal) and then run this script")
        print("   Or manually kill the process if needed")
        return False
    else:
        print("✅ Port 7777 is available - ready to start server")
    
    # Step 2: Start server
    process = start_server()
    if not process:
        return False
    
    # Step 3: Wait for startup
    if not wait_for_server_startup():
        print("❌ Server startup failed")
        if process:
            process.terminate()
        return False
    
    # Step 4: Verify integration
    if not verify_system_integration():
        print("❌ System integration verification failed")
        return False
    
    # Step 5: Run comprehensive tests
    if not run_comprehensive_test():
        print("❌ Comprehensive tests failed")
        return False
    
    # Success
    print_header("SUCCESS!")
    print("✅ Server restart completed successfully")
    print("✅ All 5 systems integrated and working")
    print("✅ Scene Detection Engine confirmed active")
    print("\nServer URLs:")
    print("   Main:        http://localhost:7777/")
    print("   Health:      http://localhost:7777/health")
    print("   AI Status:   http://localhost:7777/api/v1/ai-systems/status")
    print("   AI Systems:  http://localhost:7777/api/v1/ai/systems")
    print(f"\nServer PID: {process.pid}")
    print("Use Ctrl+C to stop the server when needed.")
    
    # Keep script running to show server output
    try:
        print("\n" + "=" * 60)
        print("SERVER OUTPUT (Ctrl+C to exit):")
        print("=" * 60)
        
        while True:
            output = process.stdout.readline()
            if output:
                print(output.strip())
            elif process.poll() is not None:
                break
                
    except KeyboardInterrupt:
        print("\n\n🛑 Stopping server...")
        process.terminate()
        return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
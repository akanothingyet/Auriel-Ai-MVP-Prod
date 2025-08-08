#!/usr/bin/env python3
"""
Start Auriel AI System
======================

This script starts the complete Auriel AI system:
1. Kills any existing processes on port 7777
2. Starts the real backend server
3. Provides instructions for testing

Usage: python start_auriel_system.py
"""

import os
import sys
import time
import signal
import subprocess
import psutil
from pathlib import Path

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}")
    print(f"🔥 {text}")
    print(f"{'='*80}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.END}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠️ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.CYAN}ℹ️ {text}{Colors.END}")

def kill_processes_on_port(port):
    """Kill any processes using the specified port"""
    print_header(f"Cleaning Up Port {port}")
    
    killed_count = 0
    
    for proc in psutil.process_iter(['pid', 'name', 'connections']):
        try:
            connections = proc.info['connections']
            if connections:
                for conn in connections:
                    if conn.laddr.port == port:
                        print_warning(f"Found process {proc.info['name']} (PID: {proc.info['pid']}) using port {port}")
                        try:
                            proc.terminate()
                            proc.wait(timeout=3)
                            print_success(f"Terminated process {proc.info['name']} (PID: {proc.info['pid']})")
                            killed_count += 1
                        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
                            try:
                                proc.kill()
                                print_warning(f"Force killed process {proc.info['name']} (PID: {proc.info['pid']})")
                                killed_count += 1
                            except (psutil.NoSuchProcess, psutil.AccessDenied):
                                print_error(f"Could not kill process {proc.info['name']} (PID: {proc.info['pid']})")
        except (psutil.AccessDenied, psutil.ZombieProcess, AttributeError, TypeError):
            continue
    
    if killed_count == 0:
        print_success(f"No processes found using port {port}")
    else:
        print_info(f"Killed {killed_count} processes")
        time.sleep(2)  # Wait for cleanup

def start_backend_server():
    """Start the Auriel AI backend server"""
    print_header("Starting Auriel AI Backend Server")
    
    # Check if server file exists
    server_path = Path("auriel_real_server.py")
    if not server_path.exists():
        print_error(f"Backend server file not found: {server_path}")
        return None
    
    try:
        # Start the server process
        print_info("Starting backend server on port 7777...")
        process = subprocess.Popen(
            [sys.executable, "auriel_real_server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )
        
        print_success(f"Backend server started with PID: {process.pid}")
        return process
        
    except Exception as e:
        print_error(f"Failed to start backend server: {e}")
        return None

def wait_for_server_ready(max_wait=30):
    """Wait for the server to be ready"""
    print_info("Waiting for server to be ready...")
    
    import requests
    
    for i in range(max_wait):
        try:
            response = requests.get("http://localhost:7777/health", timeout=2)
            if response.status_code == 200:
                print_success("Backend server is ready!")
                return True
        except:
            pass
        
        time.sleep(1)
        if i % 5 == 0:
            print_info(f"Still waiting... ({i}/{max_wait}s)")
    
    print_warning("Server may not be fully ready, but continuing...")
    return False

def show_usage_instructions():
    """Show usage instructions"""
    print_header("Auriel AI System Ready!")
    
    print_info("🌐 Backend Server URLs:")
    print(f"   • Main Server:    http://localhost:7777")
    print(f"   • Upload Page:    http://localhost:7777/upload")
    print(f"   • Clips Gallery:  http://localhost:7777/clips")
    print(f"   • API Docs:       http://localhost:7777/docs")
    print(f"   • Health Check:   http://localhost:7777/health")
    print(f"   • AI Status:      http://localhost:7777/api/v1/ai-systems/status")
    
    print_info("\n🧪 To test the complete pipeline:")
    print(f"   python test_complete_pipeline.py")
    
    print_info("\n📁 Frontend Development (if using):")
    print(f"   cd frontend")
    print(f"   npm run dev")
    print(f"   # Then visit http://localhost:3000")
    
    print_info("\n📹 Test Video Upload:")
    print(f"   1. Open http://localhost:7777/upload")
    print(f"   2. Upload: What Jeff Bezos Says About Sleep - Sleep Gods.mp4")
    print(f"   3. Watch real-time processing logs in this terminal")
    print(f"   4. View generated clips at http://localhost:7777/clips")
    
    print_warning("\n⚠️ Important Notes:")
    print(f"   • Keep this terminal open to see processing logs")
    print(f"   • All uploads go directly to the real backend (no mocks)")
    print(f"   • AI processing will show visible progress updates")
    print(f"   • Generated clips can be viewed and downloaded")
    
    print_success("\n✨ The system is configured for real video processing!")

def main():
    print_header("AURIEL AI SYSTEM STARTUP")
    
    try:
        # 1. Clean up any existing processes on port 7777
        kill_processes_on_port(7777)
        
        # 2. Start the backend server
        server_process = start_backend_server()
        if not server_process:
            print_error("Failed to start backend server")
            return 1
        
        # 3. Wait for server to be ready
        wait_for_server_ready()
        
        # 4. Show usage instructions
        show_usage_instructions()
        
        # 5. Keep the script running and show server output
        print_header("Server Output (Press Ctrl+C to stop)")
        
        try:
            while True:
                output = server_process.stdout.readline()
                if output == '' and server_process.poll() is not None:
                    break
                if output:
                    print(output.strip())
        except KeyboardInterrupt:
            print_warning("\nShutting down Auriel AI system...")
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_process.kill()
            print_success("System shut down successfully")
        
        return 0
        
    except Exception as e:
        print_error(f"System startup failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
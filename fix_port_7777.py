#!/usr/bin/env python3
"""
Port 7777 Fix Script for Auriel AI
==================================

Identifies and kills any processes using port 7777 to free it for the server.
Cross-platform solution for Windows, Linux, and Mac.
"""

import sys
import subprocess
import platform
import time
from typing import List, Tuple, Optional

def run_command(cmd: List[str]) -> Tuple[bool, str, str]:
    """Run a command and return success, stdout, stderr."""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"
    except Exception as e:
        return False, "", str(e)

def find_processes_on_port_windows(port: int) -> List[Tuple[str, str]]:
    """Find processes using a port on Windows."""
    print(f"🔍 Checking for processes on port {port} (Windows)...")
    
    # Use netstat to find processes
    success, stdout, stderr = run_command(['netstat', '-ano'])
    
    if not success:
        print(f"❌ Failed to run netstat: {stderr}")
        return []
    
    processes = []
    for line in stdout.split('\n'):
        if f':{port}' in line and 'LISTENING' in line:
            parts = line.split()
            if len(parts) >= 5:
                pid = parts[-1]
                address = parts[1]
                processes.append((pid, address))
                print(f"   Found process PID {pid} on {address}")
    
    return processes

def find_processes_on_port_unix(port: int) -> List[Tuple[str, str]]:
    """Find processes using a port on Linux/Mac."""
    print(f"🔍 Checking for processes on port {port} (Unix)...")
    
    # Use lsof to find processes
    success, stdout, stderr = run_command(['lsof', '-i', f':{port}'])
    
    if not success:
        if "command not found" in stderr:
            print("⚠️  lsof not available, trying netstat...")
            return find_processes_netstat_unix(port)
        print(f"❌ Failed to run lsof: {stderr}")
        return []
    
    processes = []
    lines = stdout.split('\n')[1:]  # Skip header
    for line in lines:
        if line.strip():
            parts = line.split()
            if len(parts) >= 2:
                pid = parts[1]
                name = parts[0]
                processes.append((pid, name))
                print(f"   Found process {name} (PID {pid})")
    
    return processes

def find_processes_netstat_unix(port: int) -> List[Tuple[str, str]]:
    """Fallback: Use netstat on Unix systems."""
    success, stdout, stderr = run_command(['netstat', '-tulnp'])
    
    if not success:
        print(f"❌ Failed to run netstat: {stderr}")
        return []
    
    processes = []
    for line in stdout.split('\n'):
        if f':{port}' in line and 'LISTEN' in line:
            parts = line.split()
            if len(parts) >= 7:
                process_info = parts[-1]  # Usually PID/name format
                if '/' in process_info:
                    pid = process_info.split('/')[0]
                    processes.append((pid, f"port {port}"))
                    print(f"   Found process PID {pid} on port {port}")
    
    return processes

def kill_process_windows(pid: str) -> bool:
    """Kill a process on Windows."""
    print(f"🔪 Killing process PID {pid} (Windows)...")
    success, stdout, stderr = run_command(['taskkill', '/PID', pid, '/F'])
    
    if success:
        print(f"✅ Successfully killed process PID {pid}")
        return True
    else:
        print(f"❌ Failed to kill process PID {pid}: {stderr}")
        return False

def kill_process_unix(pid: str) -> bool:
    """Kill a process on Linux/Mac."""
    print(f"🔪 Killing process PID {pid} (Unix)...")
    success, stdout, stderr = run_command(['kill', '-9', pid])
    
    if success:
        print(f"✅ Successfully killed process PID {pid}")
        return True
    else:
        print(f"❌ Failed to kill process PID {pid}: {stderr}")
        return False

def verify_port_free(port: int) -> bool:
    """Verify that the port is now free."""
    print(f"🔍 Verifying port {port} is free...")
    
    if platform.system() == "Windows":
        processes = find_processes_on_port_windows(port)
    else:
        processes = find_processes_on_port_unix(port)
    
    if not processes:
        print(f"✅ Port {port} is now free!")
        return True
    else:
        print(f"❌ Port {port} is still in use by {len(processes)} process(es)")
        return False

def main():
    """Main port fixing function."""
    port = 7777
    print("Auriel AI Port 7777 Fix Tool")
    print("=" * 50)
    print(f"Operating System: {platform.system()}")
    print()
    
    # Find processes using the port
    if platform.system() == "Windows":
        processes = find_processes_on_port_windows(port)
    else:
        processes = find_processes_on_port_unix(port)
    
    if not processes:
        print(f"✅ Port {port} is already free!")
        return True
    
    print(f"\n⚠️  Found {len(processes)} process(es) using port {port}")
    
    # Ask for confirmation
    try:
        response = input("\nDo you want to kill these processes? [y/N]: ").lower()
        if response not in ['y', 'yes']:
            print("❌ Operation cancelled by user")
            return False
    except KeyboardInterrupt:
        print("\n❌ Operation cancelled by user")
        return False
    
    # Kill processes
    print(f"\n🔪 Killing processes on port {port}...")
    killed_count = 0
    
    for pid, info in processes:
        if platform.system() == "Windows":
            if kill_process_windows(pid):
                killed_count += 1
        else:
            if kill_process_unix(pid):
                killed_count += 1
    
    print(f"\n📊 Killed {killed_count}/{len(processes)} processes")
    
    # Wait a moment for processes to die
    time.sleep(2)
    
    # Verify port is free
    port_free = verify_port_free(port)
    
    if port_free:
        print("\n🎉 SUCCESS: Port 7777 is now available for the Auriel AI server!")
    else:
        print("\n❌ Some processes are still using port 7777")
        print("💡 You may need to manually investigate remaining processes")
        
        # Show remaining processes
        if platform.system() == "Windows":
            remaining = find_processes_on_port_windows(port)
        else:
            remaining = find_processes_on_port_unix(port)
            
        if remaining:
            print("Remaining processes:")
            for pid, info in remaining:
                print(f"   PID {pid}: {info}")
    
    return port_free

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
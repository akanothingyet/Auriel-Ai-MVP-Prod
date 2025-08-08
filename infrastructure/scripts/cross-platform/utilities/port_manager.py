#!/usr/bin/env python3
"""
Port Management Script for Auriel AI
Handles port conflicts and ensures clean server startup
"""

import subprocess
import sys
import time
import argparse
from typing import List, Tuple, Optional

def run_command(command: str) -> Tuple[int, str, str]:
    """Run a command and return exit code, stdout, stderr"""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return 1, "", "Command timed out"
    except Exception as e:
        return 1, "", str(e)

def find_process_using_port(port: int) -> Optional[str]:
    """Find the process ID using a specific port"""
    try:
        # Windows command to find process using port
        cmd = f'netstat -ano | findstr :{port}'
        exit_code, stdout, stderr = run_command(cmd)
        
        if exit_code != 0 or not stdout:
            return None
            
        # Parse netstat output to get PID
        lines = stdout.strip().split('\n')
        for line in lines:
            if 'LISTENING' in line:
                parts = line.split()
                if len(parts) >= 5:
                    pid = parts[-1]
                    return pid
        return None
    except Exception as e:
        print(f"Error finding process on port {port}: {e}")
        return None

def get_process_name(pid: str) -> Optional[str]:
    """Get the process name for a given PID"""
    try:
        cmd = f'tasklist | findstr {pid}'
        exit_code, stdout, stderr = run_command(cmd)
        
        if exit_code == 0 and stdout:
            # Parse tasklist output
            parts = stdout.split()
            if len(parts) >= 1:
                return parts[0]
        return None
    except Exception as e:
        print(f"Error getting process name for PID {pid}: {e}")
        return None

def kill_process(pid: str, force: bool = False) -> bool:
    """Kill a process by PID"""
    try:
        # Use PowerShell to kill process (more reliable on Windows)
        force_flag = "-Force" if force else ""
        cmd = f'powershell -Command "Stop-Process -Id {pid} {force_flag}"'
        exit_code, stdout, stderr = run_command(cmd)
        
        if exit_code == 0:
            print(f"✅ Successfully killed process {pid}")
            return True
        else:
            print(f"❌ Failed to kill process {pid}: {stderr}")
            return False
    except Exception as e:
        print(f"Error killing process {pid}: {e}")
        return False

def free_port(port: int, force: bool = False) -> bool:
    """Free up a port by killing the process using it"""
    print(f"🔍 Checking port {port}...")
    
    pid = find_process_using_port(port)
    if not pid:
        print(f"✅ Port {port} is already free")
        return True
    
    process_name = get_process_name(pid)
    process_info = f"{process_name} (PID: {pid})" if process_name else f"PID: {pid}"
    
    print(f"🚨 Port {port} is being used by {process_info}")
    
    if not force:
        response = input(f"Do you want to kill {process_info}? (y/N): ").lower()
        if response not in ['y', 'yes']:
            print("❌ Aborting - port not freed")
            return False
    
    success = kill_process(pid, force=True)
    if success:
        # Wait a moment for the port to be released
        time.sleep(2)
        
        # Verify port is now free
        if not find_process_using_port(port):
            print(f"✅ Port {port} is now free")
            return True
        else:
            print(f"❌ Port {port} is still in use")
            return False
    
    return False

def check_multiple_ports(ports: List[int]) -> List[int]:
    """Check multiple ports and return list of occupied ports"""
    occupied = []
    for port in ports:
        if find_process_using_port(port):
            occupied.append(port)
    return occupied

def main():
    parser = argparse.ArgumentParser(description="Manage ports for Auriel AI services")
    parser.add_argument("--port", type=int, default=8000, help="Port to check/free (default: 8000)")
    parser.add_argument("--ports", nargs="+", type=int, help="Multiple ports to check")
    parser.add_argument("--force", action="store_true", help="Force kill without confirmation")
    parser.add_argument("--check-only", action="store_true", help="Only check ports, don't kill")
    parser.add_argument("--auriel-ports", action="store_true", help="Check all common Auriel AI ports")
    
    args = parser.parse_args()
    
    # Define common Auriel AI ports
    auriel_ports = [8000, 8001, 5000, 5173, 54321, 54323, 3000, 3001, 6379, 5432]
    
    if args.auriel_ports:
        ports_to_check = auriel_ports
    elif args.ports:
        ports_to_check = args.ports
    else:
        ports_to_check = [args.port]
    
    print("🚀 Auriel AI Port Manager")
    print("=" * 40)
    
    if args.check_only:
        occupied = check_multiple_ports(ports_to_check)
        if occupied:
            print(f"❌ Occupied ports: {occupied}")
            for port in occupied:
                pid = find_process_using_port(port)
                if pid:
                    process_name = get_process_name(pid)
                    print(f"  Port {port}: {process_name or 'Unknown'} (PID: {pid})")
            sys.exit(1)
        else:
            print("✅ All specified ports are free")
            sys.exit(0)
    
    # Free up ports
    all_freed = True
    for port in ports_to_check:
        if not free_port(port, args.force):
            all_freed = False
    
    if all_freed:
        print("\n✅ All ports are now available!")
        print("🚀 You can now start the Auriel AI services")
    else:
        print("\n❌ Some ports could not be freed")
        print("💡 Try running with --force flag or manually kill the processes")
        sys.exit(1)

if __name__ == "__main__":
    main()
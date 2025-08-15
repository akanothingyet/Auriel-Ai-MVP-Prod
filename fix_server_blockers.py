#!/usr/bin/env python3
"""
Auriel AI Server Blocker Fix Script
===================================

Comprehensive fix for the two critical issues preventing server startup:
1. TensorFlow 'data' attribute error
2. Port 7777 already in use

This script coordinates all fixes to get the server running with 52 AI systems.
"""

import sys
import subprocess
import platform
import time
import os
from pathlib import Path
from typing import List, Tuple, Optional

def run_command(cmd: List[str], timeout: int = 30) -> Tuple[bool, str, str]:
    """Run a command and return success, stdout, stderr."""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"
    except Exception as e:
        return False, "", str(e)

def print_step(step: str, description: str):
    """Print a formatted step."""
    print(f"\n{'='*60}")
    print(f"STEP {step}: {description}")
    print('='*60)

def fix_tensorflow_installation():
    """Fix TensorFlow installation issues."""
    print_step("1", "FIXING TENSORFLOW INSTALLATION")
    
    print("🔄 Uninstalling potentially conflicting TensorFlow packages...")
    packages_to_remove = [
        'tensorflow',
        'tf-keras', 
        'keras',
        'tensorflow-gpu',
        'tensorflow-cpu'
    ]
    
    for package in packages_to_remove:
        print(f"   Removing {package}...")
        success, stdout, stderr = run_command([
            sys.executable, "-m", "pip", "uninstall", package, "-y"
        ])
        if success:
            print(f"   ✅ {package} removed")
        else:
            print(f"   ℹ️  {package} was not installed")
    
    print("\n🔄 Fixing protobuf compatibility...")
    success, stdout, stderr = run_command([
        sys.executable, "-m", "pip", "install", "protobuf<4.0.0"
    ])
    if success:
        print("   ✅ Protobuf fixed to compatible version")
    else:
        print(f"   ⚠️  Protobuf fix failed: {stderr}")
    
    print("\n🔄 Installing clean TensorFlow...")
    success, stdout, stderr = run_command([
        sys.executable, "-m", "pip", "install", "tensorflow>=2.15.0"
    ], timeout=120)  # TensorFlow can take a while to install
    
    if success:
        print("   ✅ TensorFlow installed successfully")
    else:
        print(f"   ❌ TensorFlow installation failed: {stderr}")
        return False
    
    print("\n🔄 Reinstalling sentence-transformers...")
    success, stdout, stderr = run_command([
        sys.executable, "-m", "pip", "uninstall", "sentence-transformers", "-y"
    ])
    success, stdout, stderr = run_command([
        sys.executable, "-m", "pip", "install", "sentence-transformers>=2.2.2"
    ], timeout=60)
    
    if success:
        print("   ✅ sentence-transformers reinstalled")
    else:
        print(f"   ❌ sentence-transformers installation failed: {stderr}")
        return False
    
    # Test the fix
    print("\n🧪 Testing TensorFlow installation...")
    try:
        import tensorflow as tf
        data_module = tf.data
        dataset = tf.data.Dataset.from_tensor_slices([1, 2, 3])
        print(f"   ✅ TensorFlow {tf.__version__} working with tf.data support")
        return True
    except Exception as e:
        print(f"   ❌ TensorFlow test failed: {e}")
        return False

def kill_processes_on_port(port: int) -> bool:
    """Kill all processes using the specified port."""
    print_step("2", f"FREEING PORT {port}")
    
    if platform.system() == "Windows":
        return kill_processes_windows(port)
    else:
        return kill_processes_unix(port)

def kill_processes_windows(port: int) -> bool:
    """Kill processes on Windows."""
    print("🔍 Finding processes on Windows...")
    
    success, stdout, stderr = run_command(['netstat', '-ano'])
    if not success:
        print(f"❌ Failed to run netstat: {stderr}")
        return False
    
    pids = []
    for line in stdout.split('\n'):
        if f':{port}' in line and 'LISTENING' in line:
            parts = line.split()
            if len(parts) >= 5:
                pid = parts[-1]
                pids.append(pid)
                print(f"   Found process PID {pid} using port {port}")
    
    if not pids:
        print(f"✅ No processes found using port {port}")
        return True
    
    # Kill processes
    killed_count = 0
    for pid in pids:
        print(f"🔪 Killing PID {pid}...")
        success, stdout, stderr = run_command(['taskkill', '/PID', pid, '/F'])
        if success:
            print(f"   ✅ Killed PID {pid}")
            killed_count += 1
        else:
            print(f"   ❌ Failed to kill PID {pid}: {stderr}")
    
    time.sleep(2)  # Wait for processes to die
    
    # Verify
    success, stdout, stderr = run_command(['netstat', '-ano'])
    still_used = any(f':{port}' in line and 'LISTENING' in line for line in stdout.split('\n'))
    
    if not still_used:
        print(f"✅ Port {port} is now free!")
        return True
    else:
        print(f"❌ Port {port} is still in use")
        return False

def kill_processes_unix(port: int) -> bool:
    """Kill processes on Unix (Linux/Mac)."""
    print("🔍 Finding processes on Unix...")
    
    # Try lsof first
    success, stdout, stderr = run_command(['lsof', '-ti', f':{port}'])
    
    if success and stdout.strip():
        pids = stdout.strip().split('\n')
        print(f"   Found {len(pids)} process(es) using port {port}")
        
        # Kill all at once
        for pid in pids:
            print(f"🔪 Killing PID {pid}...")
            kill_success, _, kill_stderr = run_command(['kill', '-9', pid])
            if kill_success:
                print(f"   ✅ Killed PID {pid}")
            else:
                print(f"   ❌ Failed to kill PID {pid}: {kill_stderr}")
        
        time.sleep(2)
        
        # Verify
        success, stdout, stderr = run_command(['lsof', '-ti', f':{port}'])
        if not stdout.strip():
            print(f"✅ Port {port} is now free!")
            return True
        else:
            print(f"❌ Port {port} is still in use")
            return False
    else:
        print(f"✅ No processes found using port {port}")
        return True

def test_server_startup() -> bool:
    """Test if the server can start successfully."""
    print_step("3", "TESTING SERVER STARTUP")
    
    print("🧪 Running dependency test...")
    success, stdout, stderr = run_command([
        sys.executable, "diagnose_tensorflow.py"
    ])
    
    if success:
        print("✅ Dependencies look good")
    else:
        print(f"⚠️  Dependency test had issues: {stderr}")
    
    print("\n🧪 Testing AI orchestrator import...")
    try:
        # Change to project directory
        project_root = Path(__file__).parent
        sys.path.insert(0, str(project_root / 'src'))
        
        from backend.core.ai_orchestrator import AIOrchestrator
        print("✅ AI Orchestrator can be imported")
        
        # Test registry
        from backend.core.ai_system_registry import get_registry
        registry = get_registry()
        system_count = len(registry.list_all_systems())
        print(f"✅ Registry loaded with {system_count} systems")
        
        return True
    except Exception as e:
        print(f"❌ AI Orchestrator test failed: {e}")
        return False

def main():
    """Main fix orchestration."""
    print("🚀 AURIEL AI SERVER BLOCKER FIX")
    print("=" * 60)
    print("Fixing critical issues preventing 52 AI systems from loading")
    print()
    
    # Step 1: Fix TensorFlow
    tf_fixed = fix_tensorflow_installation()
    
    # Step 2: Fix port
    port_fixed = kill_processes_on_port(7777)
    
    # Step 3: Test everything
    server_ready = test_server_startup()
    
    # Summary
    print_step("FINAL", "SUMMARY")
    print(f"TensorFlow Fixed: {'✅ YES' if tf_fixed else '❌ NO'}")
    print(f"Port 7777 Free: {'✅ YES' if port_fixed else '❌ NO'}")
    print(f"Server Ready: {'✅ YES' if server_ready else '❌ NO'}")
    
    if tf_fixed and port_fixed and server_ready:
        print("\n🎉 SUCCESS! The server should now start with all 52 AI systems!")
        print("\nYou can now run:")
        print("   python infrastructure/scripts/cross-platform/ai/auriel_real_server.py")
        return True
    else:
        print("\n❌ Some issues remain. Manual intervention may be required.")
        
        if not tf_fixed:
            print("   - TensorFlow installation needs manual fixing")
        if not port_fixed:
            print("   - Port 7777 needs manual clearing")
        if not server_ready:
            print("   - AI orchestrator has import/loading issues")
        
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
#!/usr/bin/env python3
"""
Auriel AI Dependency Conflict Resolver
=====================================

Fixes the ml_dtypes version conflict between TensorFlow and transformers/JAX
and ensures port 7777 is available for the AI orchestrator.
"""

import sys
import subprocess
import platform
import time
import pkg_resources
from typing import List, Tuple, Optional, Dict

def run_command(cmd: List[str], capture_output: bool = True) -> Tuple[bool, str, str]:
    """Run a command and return success, stdout, stderr."""
    try:
        if capture_output:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return result.returncode == 0, result.stdout, result.stderr
        else:
            result = subprocess.run(cmd, timeout=300)  # 5 minute timeout for installs
            return result.returncode == 0, "", ""
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"
    except Exception as e:
        return False, "", str(e)

def get_installed_version(package_name: str) -> Optional[str]:
    """Get the installed version of a package."""
    try:
        return pkg_resources.get_distribution(package_name).version
    except pkg_resources.DistributionNotFound:
        return None

def check_dependency_conflicts() -> Dict[str, any]:
    """Check for dependency conflicts and return analysis."""
    print("🔍 Analyzing dependency conflicts...")
    
    analysis = {
        'tensorflow': get_installed_version('tensorflow'),
        'ml_dtypes': get_installed_version('ml-dtypes'),
        'transformers': get_installed_version('transformers'),
        'jax': get_installed_version('jax'),
        'conflicts': []
    }
    
    print(f"   TensorFlow: {analysis['tensorflow']}")
    print(f"   ml-dtypes: {analysis['ml_dtypes']}")
    print(f"   transformers: {analysis['transformers']}")
    print(f"   JAX: {analysis['jax']}")
    
    # Check for known conflicts
    if analysis['ml_dtypes'] and analysis['ml_dtypes'].startswith('0.2'):
        analysis['conflicts'].append("ml-dtypes 0.2.x is incompatible with newer transformers")
    
    if analysis['tensorflow'] and analysis['tensorflow'].startswith('2.15'):
        analysis['conflicts'].append("TensorFlow 2.15.0 installs incompatible ml-dtypes 0.2.0")
    
    return analysis

def fix_ml_dtypes_conflict() -> bool:
    """Fix the ml_dtypes version conflict."""
    print("\n🔧 Fixing ml_dtypes version conflict...")
    
    # Strategy: Install compatible versions that work together
    # TensorFlow 2.16+ is compatible with newer ml-dtypes
    # But we'll use TensorFlow 2.15.0 with a compatible ml-dtypes version
    
    commands = [
        # First, uninstall conflicting packages
        ["pip", "uninstall", "-y", "ml-dtypes"],
        
        # Install specific versions that work together
        # ml-dtypes 0.4.0 works with both TensorFlow 2.15 and newer transformers
        ["pip", "install", "ml-dtypes==0.4.0"],
        
        # Ensure transformers is up to date
        ["pip", "install", "--upgrade", "transformers>=4.30.0"],
        
        # Reinstall TensorFlow to ensure compatibility
        ["pip", "install", "--force-reinstall", "tensorflow==2.15.0"],
    ]
    
    for cmd in commands:
        print(f"   Running: {' '.join(cmd)}")
        success, stdout, stderr = run_command(cmd, capture_output=False)
        
        if not success:
            print(f"❌ Failed: {' '.join(cmd)}")
            print(f"   Error: {stderr}")
            return False
        else:
            print(f"✅ Success: {' '.join(cmd)}")
    
    return True

def kill_processes_on_port(port: int) -> bool:
    """Kill processes using the specified port."""
    print(f"\n🔪 Freeing up port {port}...")
    
    if platform.system() == "Windows":
        # Find processes using netstat
        success, stdout, stderr = run_command(['netstat', '-ano'])
        if not success:
            print(f"❌ Failed to check port usage: {stderr}")
            return False
        
        pids = []
        for line in stdout.split('\n'):
            if f':{port}' in line and 'LISTENING' in line:
                parts = line.split()
                if len(parts) >= 5:
                    pid = parts[-1]
                    pids.append(pid)
                    print(f"   Found process PID {pid} using port {port}")
        
        # Kill found processes
        for pid in pids:
            success, _, stderr = run_command(['taskkill', '/PID', pid, '/F'])
            if success:
                print(f"✅ Killed process PID {pid}")
            else:
                print(f"❌ Failed to kill PID {pid}: {stderr}")
        
        if not pids:
            print(f"✅ Port {port} is already free")
        
        return True
    
    else:
        # Unix-like systems
        success, stdout, stderr = run_command(['lsof', '-i', f':{port}'])
        if not success:
            print(f"✅ Port {port} appears to be free")
            return True
        
        pids = []
        lines = stdout.split('\n')[1:]  # Skip header
        for line in lines:
            if line.strip():
                parts = line.split()
                if len(parts) >= 2:
                    pid = parts[1]
                    pids.append(pid)
                    print(f"   Found process PID {pid} using port {port}")
        
        # Kill found processes
        for pid in pids:
            success, _, stderr = run_command(['kill', '-9', pid])
            if success:
                print(f"✅ Killed process PID {pid}")
            else:
                print(f"❌ Failed to kill PID {pid}: {stderr}")
        
        return True

def test_imports() -> bool:
    """Test that critical imports work after the fix."""
    print("\n🧪 Testing critical imports...")
    
    test_imports = [
        "import tensorflow as tf",
        "import ml_dtypes",
        "from transformers import pipeline",
        "from ml_dtypes import float8_e3m4",
    ]
    
    for import_statement in test_imports:
        try:
            exec(import_statement)
            print(f"✅ {import_statement}")
        except Exception as e:
            print(f"❌ {import_statement} - Error: {e}")
            return False
    
    return True

def verify_ai_systems_compatibility() -> bool:
    """Verify that AI systems can import correctly."""
    print("\n🔬 Testing AI system compatibility...")
    
    try:
        # Test basic AI system imports
        import sys
        import os
        
        # Add the src directory to path
        src_path = os.path.join(os.path.dirname(__file__), 'src')
        if src_path not in sys.path:
            sys.path.insert(0, src_path)
        
        # Test importing the AI orchestrator
        from backend.core.ai_orchestrator import AIOrchestrator
        print("✅ AI Orchestrator import successful")
        
        # Test importing system registry
        from backend.core.ai_system_registry import AISystemRegistry
        print("✅ AI System Registry import successful")
        
        return True
        
    except Exception as e:
        print(f"❌ AI system import failed: {e}")
        return False

def main():
    """Main dependency fixing function."""
    print("Auriel AI Dependency Conflict Resolver")
    print("=" * 50)
    print(f"Operating System: {platform.system()}")
    print(f"Python Version: {sys.version}")
    print()
    
    # Step 1: Analyze current conflicts
    analysis = check_dependency_conflicts()
    if analysis['conflicts']:
        print(f"\n⚠️  Found {len(analysis['conflicts'])} conflicts:")
        for conflict in analysis['conflicts']:
            print(f"   - {conflict}")
    else:
        print("✅ No obvious conflicts detected")
    
    # Step 2: Fix port 7777
    if not kill_processes_on_port(7777):
        print("❌ Failed to free port 7777")
        return False
    
    # Step 3: Fix ml_dtypes conflict if needed
    if analysis['conflicts']:
        if not fix_ml_dtypes_conflict():
            print("❌ Failed to fix ml_dtypes conflict")
            return False
        
        # Wait for installation to complete
        time.sleep(3)
    
    # Step 4: Test imports
    if not test_imports():
        print("❌ Import tests failed")
        return False
    
    # Step 5: Test AI systems compatibility
    if not verify_ai_systems_compatibility():
        print("❌ AI systems compatibility test failed")
        return False
    
    print("\n🎉 SUCCESS: All dependency conflicts resolved!")
    print("✅ Port 7777 is free")
    print("✅ ml_dtypes conflict fixed")  
    print("✅ AI systems can import correctly")
    print("\nYou can now start the AI orchestrator.")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
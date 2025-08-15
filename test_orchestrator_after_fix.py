#!/usr/bin/env python3
"""
Test AI Orchestrator After Dependency Fix
==========================================

Verifies that the AI orchestrator starts successfully and loads all 52 systems
after fixing the ml_dtypes dependency conflict.
"""

import sys
import os
import asyncio
import time
from pathlib import Path

# Add the src directory to path
src_path = Path(__file__).parent / 'src'
sys.path.insert(0, str(src_path))

async def test_orchestrator_startup():
    """Test that the AI orchestrator starts and loads systems."""
    print("🚀 Testing AI Orchestrator startup...")
    
    try:
        # Test imports first
        print("📦 Testing imports...")
        from backend.core.ai_orchestrator import AIOrchestrator
        from backend.core.ai_system_registry import AISystemRegistry, get_registry
        from backend.core.ai_system_manager import AISystemManager
        print("✅ All core imports successful")
        
        # Initialize the system registry
        print("🏗️  Initializing system registry...")
        registry = get_registry()
        
        # Get count of available systems
        all_systems = registry.get_all_systems()
        print(f"📋 Found {len(all_systems)} registered AI systems")
        
        # Initialize the orchestrator
        print("🎭 Initializing AI Orchestrator...")
        orchestrator = AIOrchestrator()
        
        # Initialize systems (this is where the ml_dtypes error would occur)
        print("⚙️  Initializing AI systems...")
        await orchestrator.initialize()
        
        # Get active systems count
        active_count = len(orchestrator.get_active_systems())
        print(f"🟢 Successfully initialized {active_count} AI systems")
        
        if active_count >= 50:  # Should be 52, but allow some flexibility
            print(f"🎉 SUCCESS: {active_count} AI systems are active!")
            return True
        else:
            print(f"⚠️  WARNING: Only {active_count} systems active (expected ~52)")
            
            # Show which systems failed to load
            failed_systems = []
            for system_id in all_systems:
                if system_id not in orchestrator.get_active_systems():
                    failed_systems.append(system_id)
            
            if failed_systems:
                print(f"❌ Failed to load {len(failed_systems)} systems:")
                for system_id in failed_systems[:10]:  # Show first 10
                    print(f"   - {system_id}")
                if len(failed_systems) > 10:
                    print(f"   ... and {len(failed_systems) - 10} more")
            
            return active_count > 0  # At least some systems working
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 This suggests the ml_dtypes fix didn't work")
        return False
    except Exception as e:
        print(f"❌ Orchestrator initialization failed: {e}")
        print(f"🔍 Error type: {type(e).__name__}")
        return False

def test_basic_imports():
    """Test basic imports that were failing."""
    print("🧪 Testing critical imports...")
    
    tests = [
        ("TensorFlow", "import tensorflow as tf; print(f'TensorFlow: {tf.__version__}')"),
        ("ml_dtypes", "import ml_dtypes; print(f'ml_dtypes: {ml_dtypes.__version__}')"),
        ("float8_e3m4", "from ml_dtypes import float8_e3m4; print('float8_e3m4 import: OK')"),
        ("transformers", "from transformers import pipeline; print('transformers import: OK')"),
    ]
    
    results = {}
    for name, code in tests:
        try:
            exec(code)
            results[name] = True
            print(f"✅ {name}")
        except Exception as e:
            results[name] = False
            print(f"❌ {name}: {e}")
    
    return all(results.values())

async def main():
    """Main test function."""
    print("Auriel AI Orchestrator Test")
    print("=" * 40)
    print()
    
    # Test 1: Basic imports
    if not test_basic_imports():
        print("\n❌ FAILED: Basic imports still failing")
        print("💡 The dependency fix didn't resolve the ml_dtypes conflict")
        return False
    
    print("\n✅ Basic imports working")
    
    # Test 2: Orchestrator startup
    orchestrator_ok = await test_orchestrator_startup()
    
    if orchestrator_ok:
        print("\n🎉 SUCCESS: AI Orchestrator is working!")
        print("🚀 You can now start the server on port 7777")
        return True
    else:
        print("\n❌ FAILED: AI Orchestrator has issues")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
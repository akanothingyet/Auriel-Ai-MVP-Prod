#!/usr/bin/env python3
"""Quick test of system bridge local integration"""

import sys
from pathlib import Path

# Add paths
sys.path.insert(0, str(Path(__file__).parent / 'src'))
infrastructure_path = Path(__file__).parent / 'infrastructure' / 'scripts' / 'cross-platform' / 'utilities'
sys.path.insert(0, str(infrastructure_path))

def test_imports():
    """Test that imports work"""
    print("Testing imports...")
    
    try:
        from simplified_ai_orchestrator import get_orchestrator
        print("✅ Orchestrator import works")
        
        orchestrator = get_orchestrator()
        print(f"✅ Orchestrator loaded: {orchestrator.get_active_systems_count()} active systems")
        
    except Exception as e:
        print(f"❌ Orchestrator import failed: {e}")
        return False
    
    try:
        from backend.core.system_bridge import get_system_bridge
        print("✅ System bridge import works")
        
        bridge = get_system_bridge()
        print(f"✅ Bridge loaded: {type(bridge)}")
        
        if hasattr(bridge, 'local_orchestrator') and bridge.local_orchestrator:
            print(f"✅ Local orchestrator in bridge: {bridge.local_orchestrator.get_active_systems_count()} systems")
        else:
            print("❌ No local orchestrator in bridge")
            return False
            
    except Exception as e:
        print(f"❌ System bridge import failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    if test_imports():
        print("\n🎉 SUCCESS: System bridge is properly configured to use local orchestrator!")
    else:
        print("\n❌ ISSUES: System bridge integration has problems")
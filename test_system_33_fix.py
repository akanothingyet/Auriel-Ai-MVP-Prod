#!/usr/bin/env python3
"""
System 33 Fix Verification Test
===============================

This script specifically tests that System 33 (Caption & Hook Generator) 
now loads successfully after fixing the 'content_generation' -> 'content_creation' issue.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / 'src'))

async def test_system_33_fix():
    """Test that System 33 now loads successfully"""
    print("🔧 Testing System 33 Fix")
    print("=" * 40)
    
    try:
        # Import the registry
        from backend.core.ai_system_registry import AISystemRegistry
        
        print("✅ Successfully imported AI System Registry")
        
        # Initialize registry
        systems_path = project_root / 'src' / 'backend' / 'systems'
        registry = AISystemRegistry(systems_path=systems_path, enable_auto_discovery=True)
        
        # Run discovery
        print("\n🔍 Running system discovery...")
        discovered_count = await registry.discover_systems()
        
        print(f"📊 Discovery Results:")
        print(f"   Systems discovered: {discovered_count}")
        
        # Check if System 33 is discovered
        discovered_systems = registry.list_systems()
        system_33 = None
        
        for system in discovered_systems:
            if system.system_id == '33':
                system_33 = system
                break
        
        if system_33:
            print(f"\n✅ System 33 Found:")
            print(f"   ID: {system_33.system_id}")
            print(f"   Name: {system_33.name}")
            print(f"   Type: {system_33.system_type.value}")
            print(f"   Priority: {system_33.priority.value}")
            
            # Test loading System 33
            print(f"\n🚀 Testing System 33 Loading...")
            try:
                load_success = await registry.load_system('33')
                if load_success:
                    print(f"   ✅ System 33 loaded successfully!")
                    
                    # Get system instance
                    instance = registry.get_system_instance('33')
                    if instance:
                        print(f"   ✅ System 33 instance created: {type(instance).__name__}")
                    else:
                        print(f"   ⚠️  System 33 loaded but no instance available")
                else:
                    print(f"   ❌ System 33 failed to load")
                    return False
                    
            except Exception as e:
                print(f"   ❌ System 33 load error: {e}")
                return False
            
        else:
            print(f"\n❌ System 33 not found in discovery")
            return False
        
        # Test all systems can be discovered (should be 52)
        if discovered_count >= 52:
            print(f"\n🎉 SUCCESS: All {discovered_count} systems discovered (including System 33)")
            print(f"✅ System 33 fix verified - 'content_generation' -> 'content_creation' worked!")
            return True
        else:
            print(f"\n⚠️  Only {discovered_count}/52 systems discovered")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main test function"""
    success = await test_system_33_fix()
    return 0 if success else 1

if __name__ == '__main__':
    result = asyncio.run(main())
    print(f"\n{'🎉 SYSTEM 33 FIX VERIFIED' if result == 0 else '❌ SYSTEM 33 FIX FAILED'}")
    sys.exit(result)
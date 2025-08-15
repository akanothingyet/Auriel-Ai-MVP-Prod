#!/usr/bin/env python3
"""
AI Systems Discovery Test
========================

Test script to validate that all 52 AI systems can be discovered and loaded
by the AI System Registry.
"""

import asyncio
import os
import sys
import logging
from pathlib import Path
from typing import Dict, List, Any

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / 'src'))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Expected 52 systems
EXPECTED_SYSTEMS = [
    "01", "02", "03", "04", "05", "06", "07", "08", "09", "10",
    "11", "12", "13", "14", "15", "16", "17", "18", "19", "20",
    "21", "22", "23", "24", "25", "26", "27", "28", "29", "30",
    "31", "32", "33", "34", "35", "36", "37", "38", "39", "40",
    "41", "42", "43", "44", "45", "46", "47", "48", "49", "50",
    "51", "52"
]

async def test_system_discovery():
    """Test AI system discovery"""
    print("🔍 AI Systems Discovery Test")
    print("=" * 50)
    
    try:
        # Import the registry
        from backend.core.ai_system_registry import AISystemRegistry, get_registry
        
        print("✅ Successfully imported AI System Registry")
        
        # Initialize registry with explicit path
        systems_path = project_root / 'src' / 'backend' / 'systems'
        registry = AISystemRegistry(systems_path=systems_path, enable_auto_discovery=True)
        
        print(f"📁 Systems path: {systems_path}")
        
        # Run discovery
        print("\n🔎 Running system discovery...")
        discovered_count = await registry.discover_systems()
        
        print(f"📊 Discovery Results:")
        print(f"   Systems discovered: {discovered_count}")
        print(f"   Expected systems: {len(EXPECTED_SYSTEMS)}")
        
        # Get discovered systems
        discovered_systems = registry.list_systems()
        discovered_ids = [sys.system_id for sys in discovered_systems]
        
        print(f"\n📋 Discovered Systems:")
        for system in sorted(discovered_systems, key=lambda x: x.system_id):
            status = "✅" if system.system_id in EXPECTED_SYSTEMS else "⚠️"
            print(f"   {status} {system.system_id}: {system.name}")
        
        # Check for missing systems
        missing_systems = set(EXPECTED_SYSTEMS) - set(discovered_ids)
        if missing_systems:
            print(f"\n❌ Missing Systems ({len(missing_systems)}):")
            for system_id in sorted(missing_systems):
                print(f"   - System {system_id}")
        
        # Check for extra systems
        extra_systems = set(discovered_ids) - set(EXPECTED_SYSTEMS)
        if extra_systems:
            print(f"\n⚠️  Extra Systems ({len(extra_systems)}):")
            for system_id in sorted(extra_systems):
                print(f"   + System {system_id}")
        
        # Validate system configurations
        print(f"\n🔍 Validating System Configurations...")
        config_issues = []
        
        for system in discovered_systems:
            issues = []
            
            # Check required fields
            required_fields = ['system_id', 'name', 'version', 'system_type', 'priority', 'module_path', 'class_name']
            for field in required_fields:
                if not hasattr(system, field) or getattr(system, field) is None:
                    issues.append(f"Missing {field}")
            
            if issues:
                config_issues.append((system.system_id, issues))
        
        if config_issues:
            print(f"❌ Configuration Issues Found:")
            for system_id, issues in config_issues:
                print(f"   System {system_id}: {', '.join(issues)}")
        else:
            print("✅ All discovered systems have valid configurations")
        
        # Test system loading (sample)
        print(f"\n🚀 Testing System Loading (Sample)...")
        load_test_count = min(5, len(discovered_systems))
        sample_systems = discovered_systems[:load_test_count]
        
        load_results = {}
        for system in sample_systems:
            try:
                print(f"   Loading {system.system_id}: {system.name}")
                success = await registry.load_system(system.system_id)
                load_results[system.system_id] = success
                
                if success:
                    print(f"   ✅ {system.system_id} loaded successfully")
                else:
                    print(f"   ❌ {system.system_id} failed to load")
                    
            except Exception as e:
                print(f"   ❌ {system.system_id} error: {e}")
                load_results[system.system_id] = False
        
        successful_loads = sum(1 for success in load_results.values() if success)
        print(f"   📊 Load test: {successful_loads}/{load_test_count} systems loaded successfully")
        
        # Final summary
        print(f"\n📊 FINAL SUMMARY")
        print("=" * 30)
        print(f"Expected systems: {len(EXPECTED_SYSTEMS)}")
        print(f"Discovered systems: {discovered_count}")
        print(f"Missing systems: {len(missing_systems)}")
        print(f"Extra systems: {len(extra_systems)}")
        print(f"Configuration issues: {len(config_issues)}")
        print(f"Sample load success: {successful_loads}/{load_test_count}")
        
        # Determine overall result
        if (len(missing_systems) == 0 and 
            len(config_issues) == 0 and 
            discovered_count >= len(EXPECTED_SYSTEMS)):
            print(f"\n🎉 SUCCESS: All 52 AI systems are discoverable and properly configured!")
            return True
        else:
            print(f"\n⚠️  ISSUES FOUND: Some systems need attention.")
            return False
        
    except ImportError as e:
        print(f"❌ Failed to import AI System Registry: {e}")
        print("   Make sure the registry is properly installed.")
        return False
        
    except Exception as e:
        print(f"❌ Unexpected error during discovery: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main test function"""
    success = await test_system_discovery()
    return 0 if success else 1

if __name__ == '__main__':
    result = asyncio.run(main())
    sys.exit(result)
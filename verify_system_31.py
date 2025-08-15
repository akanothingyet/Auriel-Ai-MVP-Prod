#!/usr/bin/env python3
"""
Verification script for System 31: Competitive Intelligence Engine
================================================================

Verify that System 31 is properly discoverable and integrates with the AI system registry.
"""

import sys
from pathlib import Path
import asyncio

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

async def verify_system_discovery():
    """Verify that System 31 can be discovered by the AI registry"""
    print("=== Verifying System 31 Discovery ===")
    
    try:
        from src.backend.core.ai_system_registry import AISystemRegistry
        
        # Create registry instance
        systems_path = project_root / "src" / "backend" / "systems"
        registry = AISystemRegistry(systems_path=systems_path, enable_auto_discovery=True)
        
        # Discover systems
        discovered_count = await registry.discover_systems()
        print(f"✓ Discovered {discovered_count} systems total")
        
        # Check if System 31 was discovered
        system_31 = registry.get_system("31")
        if system_31:
            print(f"✓ System 31 discovered successfully")
            print(f"  - Name: {system_31.name}")
            print(f"  - Version: {system_31.version}")
            print(f"  - Module Path: {system_31.module_path}")
            print(f"  - Class Name: {system_31.class_name}")
            print(f"  - System Type: {system_31.system_type}")
            print(f"  - Priority: {system_31.priority}")
            return True
        else:
            print("✗ System 31 not found in registry")
            
            # List all discovered systems for debugging
            all_systems = registry.list_systems()
            print(f"Discovered systems: {[s.system_id for s in all_systems]}")
            return False
            
    except Exception as e:
        print(f"✗ Registry discovery failed: {e}")
        return False

async def verify_system_loading():
    """Verify that System 31 can be loaded by the registry"""
    print("\n=== Verifying System 31 Loading ===")
    
    try:
        from src.backend.core.ai_system_registry import AISystemRegistry
        
        systems_path = project_root / "src" / "backend" / "systems"
        registry = AISystemRegistry(systems_path=systems_path)
        
        # Discover systems first
        await registry.discover_systems()
        
        # Try to load System 31
        success = await registry.load_system("31")
        
        if success:
            print("✓ System 31 loaded successfully")
            
            # Get the instance
            instance = registry.get_system_instance("31")
            if instance:
                print(f"  - Instance type: {type(instance).__name__}")
                print(f"  - System ID: {instance.system_id}")
                print(f"  - System Name: {instance.system_name}")
                
                # Test basic functionality
                if hasattr(instance, 'get_system_info'):
                    info = instance.get_system_info()
                    print(f"  - Supported analysis types: {len(info.get('supported_analysis_types', []))}")
                    print(f"  - Max competitors: {info.get('max_competitors', 'N/A')}")
                
                return True
            else:
                print("✗ System instance not available")
                return False
        else:
            print("✗ Failed to load System 31")
            return False
            
    except Exception as e:
        print(f"✗ System loading failed: {e}")
        return False

async def verify_system_health():
    """Verify System 31 health check"""
    print("\n=== Verifying System 31 Health ===")
    
    try:
        from src.backend.core.ai_system_registry import AISystemRegistry
        
        systems_path = project_root / "src" / "backend" / "systems"
        registry = AISystemRegistry(systems_path=systems_path)
        
        await registry.discover_systems()
        await registry.load_system("31")
        
        # Run health check
        health_results = await registry.health_check_all()
        
        if "31" in health_results:
            is_healthy = health_results["31"]
            print(f"{'✓' if is_healthy else '✗'} System 31 health: {'Healthy' if is_healthy else 'Unhealthy'}")
            
            # Get detailed system info
            system_info = registry.get_system("31")
            if system_info:
                print(f"  - Is loaded: {system_info.is_loaded}")
                print(f"  - Is healthy: {system_info.is_healthy}")
                print(f"  - Load time: {system_info.load_time:.2f}s" if system_info.load_time else "  - Load time: N/A")
                print(f"  - Error count: {system_info.error_count}")
            
            return is_healthy
        else:
            print("✗ System 31 not found in health check results")
            return False
            
    except Exception as e:
        print(f"✗ Health check failed: {e}")
        return False

def verify_file_structure():
    """Verify that all System 31 files are in place"""
    print("=== Verifying System 31 File Structure ===")
    
    system_dir = project_root / "src" / "backend" / "systems" / "system_31_competitive_intelligence"
    
    required_files = [
        "__init__.py",
        "main_engine.py", 
        "system_config.yaml"
    ]
    
    all_present = True
    
    for file_name in required_files:
        file_path = system_dir / file_name
        if file_path.exists():
            print(f"✓ {file_name} exists ({file_path.stat().st_size} bytes)")
        else:
            print(f"✗ {file_name} missing")
            all_present = False
    
    return all_present

def verify_configuration():
    """Verify System 31 configuration is valid"""
    print("\n=== Verifying System 31 Configuration ===")
    
    try:
        import yaml
        
        config_path = project_root / "src" / "backend" / "systems" / "system_31_competitive_intelligence" / "system_config.yaml"
        
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        required_keys = ['system_id', 'name', 'version', 'module_path', 'class_name']
        
        for key in required_keys:
            if key in config:
                print(f"✓ {key}: {config[key]}")
            else:
                print(f"✗ Missing required key: {key}")
                return False
        
        # Verify specific values
        if config.get('system_id') == '31':
            print("✓ System ID is correct")
        else:
            print(f"✗ Incorrect system ID: {config.get('system_id')}")
            return False
        
        if 'CompetitiveIntelligenceEngine' in config.get('class_name', ''):
            print("✓ Class name is correct")
        else:
            print(f"✗ Incorrect class name: {config.get('class_name')}")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Configuration verification failed: {e}")
        return False

async def main():
    """Run all verification tests"""
    print("Verifying System 31: Competitive Intelligence Engine Integration")
    print("=" * 70)
    
    tests = [
        ("File Structure", lambda: verify_file_structure()),
        ("Configuration", lambda: verify_configuration()),
        ("System Discovery", verify_system_discovery),
        ("System Loading", verify_system_loading),
        ("System Health", verify_system_health)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print()  # Add spacing between tests
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"✗ {test_name} verification crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} {test_name}")
    
    print(f"\nResult: {passed}/{total} verifications passed")
    
    if passed == total:
        print("🎉 System 31 is properly integrated and ready for use!")
        print("\nNext steps:")
        print("- System 31 will be automatically discovered by the AI registry")
        print("- Use system_id '31' to access the competitive intelligence engine")
        print("- The system supports comprehensive competitive analysis workflows")
        return True
    else:
        print(f"❌ {total - passed} verifications failed. Please check the integration.")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
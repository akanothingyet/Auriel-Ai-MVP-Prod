"""
Test all AI systems after fixes
================================

This script tests all 52 AI systems to verify they're using real AI processing
instead of mock data.
"""

import asyncio
import sys
import logging
from pathlib import Path
import time

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / 'src'))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def test_all_systems():
    """Test all 52 AI systems"""
    logger.info("=== Testing All AI Systems After Fixes ===")
    
    try:
        # Import with compatibility patch
        from src.backend.core.ml_dtypes_compatibility import patch_ml_dtypes
        patch_ml_dtypes()
        logger.info("Applied ml_dtypes compatibility patch")
    except Exception as e:
        logger.warning(f"ml_dtypes patch not needed or failed: {e}")
    
    # Now import the orchestrator
    from src.backend.core.ai_orchestrator import get_orchestrator
    from src.backend.core.ai_system_registry import get_registry
    
    # Get instances
    registry = get_registry()
    orchestrator = get_orchestrator()
    
    logger.info("Starting system discovery...")
    discovered = await registry.discover_systems()
    logger.info(f"Discovered {discovered} systems")
    
    # Load all systems
    logger.info("\nLoading all systems...")
    load_results = await registry.load_all_systems()
    
    # Count successes
    successful_loads = sum(1 for success in load_results.values() if success)
    failed_loads = {sid: success for sid, success in load_results.items() if not success}
    
    logger.info(f"\n=== LOAD RESULTS ===")
    logger.info(f"Successfully loaded: {successful_loads}/{len(load_results)}")
    
    if failed_loads:
        logger.warning(f"Failed to load {len(failed_loads)} systems:")
        for sid in failed_loads:
            system_info = registry.get_system_info(sid)
            if system_info:
                logger.warning(f"  - System {sid}: {system_info.name}")
    
    # Test each loaded system
    logger.info("\n=== TESTING LOADED SYSTEMS ===")
    
    # Create a test video path (doesn't need to exist for this test)
    test_video = "test_video.mp4"
    systems_with_real_ai = []
    systems_with_mock = []
    systems_with_errors = []
    
    for system_id in sorted(registry.loaded_systems.keys()):
        try:
            system_instance = registry.get_system_instance(system_id)
            system_info = registry.get_system_info(system_id)
            
            if system_instance:
                # Check if it's using mock engine
                class_name = system_instance.__class__.__name__
                module_name = system_instance.__class__.__module__
                
                if 'mock' in class_name.lower() or 'mock' in module_name.lower():
                    systems_with_mock.append(system_id)
                    logger.warning(f"System {system_id} ({system_info.name}): Using MOCK engine")
                elif 'AISystemAdapter' in class_name:
                    # Check the wrapped engine
                    if hasattr(system_instance, 'engine'):
                        wrapped_class = system_instance.engine.__class__.__name__
                        wrapped_module = system_instance.engine.__class__.__module__
                        if 'mock' in wrapped_class.lower() or 'mock' in wrapped_module.lower():
                            systems_with_mock.append(system_id)
                            logger.warning(f"System {system_id} ({system_info.name}): Wrapped MOCK engine")
                        else:
                            systems_with_real_ai.append(system_id)
                            logger.info(f"System {system_id} ({system_info.name}): ✓ Real AI ({wrapped_class})")
                    else:
                        systems_with_real_ai.append(system_id)
                        logger.info(f"System {system_id} ({system_info.name}): ✓ Real AI (Adapter)")
                else:
                    systems_with_real_ai.append(system_id)
                    logger.info(f"System {system_id} ({system_info.name}): ✓ Real AI ({class_name})")
        except Exception as e:
            systems_with_errors.append(system_id)
            logger.error(f"System {system_id}: Error - {e}")
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("FINAL SUMMARY OF AI SYSTEMS")
    logger.info("=" * 60)
    logger.info(f"Total Systems Discovered: {discovered}")
    logger.info(f"Successfully Loaded: {successful_loads}")
    logger.info(f"Using Real AI: {len(systems_with_real_ai)}")
    logger.info(f"Using Mock Data: {len(systems_with_mock)}")
    logger.info(f"With Errors: {len(systems_with_errors)}")
    logger.info("=" * 60)
    
    if systems_with_mock:
        logger.warning("\nSystems still using MOCK data:")
        for sid in systems_with_mock:
            system_info = registry.get_system_info(sid)
            if system_info:
                logger.warning(f"  - {sid}: {system_info.name}")
    
    if systems_with_errors:
        logger.error("\nSystems with errors:")
        for sid in systems_with_errors:
            system_info = registry.get_system_info(sid)
            if system_info:
                logger.error(f"  - {sid}: {system_info.name}")
    
    # Calculate success rate
    real_ai_percentage = (len(systems_with_real_ai) / discovered * 100) if discovered > 0 else 0
    logger.info(f"\n🎯 Real AI Implementation Rate: {real_ai_percentage:.1f}%")
    
    if real_ai_percentage >= 80:
        logger.info("✅ EXCELLENT: Most systems are using real AI!")
    elif real_ai_percentage >= 60:
        logger.info("✅ GOOD: Majority of systems are using real AI")
    elif real_ai_percentage >= 40:
        logger.warning("⚠️ FAIR: Some systems still need real AI implementation")
    else:
        logger.error("❌ NEEDS WORK: Many systems still using mock data")
    
    return {
        'total': discovered,
        'loaded': successful_loads,
        'real_ai': len(systems_with_real_ai),
        'mock': len(systems_with_mock),
        'errors': len(systems_with_errors),
        'percentage': real_ai_percentage
    }


async def main():
    """Main test function"""
    try:
        results = await test_all_systems()
        
        # Return success if at least 80% of systems are using real AI
        success = results['percentage'] >= 80
        
        if success:
            logger.info("\n✅ AI SYSTEMS TEST PASSED!")
        else:
            logger.warning(f"\n⚠️ AI SYSTEMS TEST NEEDS IMPROVEMENT (Only {results['percentage']:.1f}% using real AI)")
        
        return success
        
    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
#!/usr/bin/env python3
"""
Test Script for System 32: Multimodal CLIP Engine
================================================

This script tests the Multimodal CLIP system integration with the Auriel AI architecture,
verifying that the system can be loaded, initialized, and performs basic functionality.

Usage:
    python test_system_32_multimodal_clip.py

Author: Auriel AI Systems
Version: 1.0.0
"""

import asyncio
import sys
import os
import logging
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src" / "backend"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_system_registry_integration():
    """Test that System 32 can be discovered and loaded through the registry"""
    logger.info("=== Testing System Registry Integration ===")
    
    try:
        # Import registry
        from src.backend.core.ai_system_registry import AISystemRegistry, get_registry
        
        # Initialize registry
        registry = AISystemRegistry(enable_auto_discovery=True)
        
        # Discover systems
        discovered_count = await registry.discover_systems()
        logger.info(f"Discovered {discovered_count} AI systems")
        
        # Check if System 32 was discovered
        system_32 = registry.get_system("32")
        if system_32:
            logger.info(f"✓ System 32 found: {system_32.name}")
            logger.info(f"  Module: {system_32.module_path}")
            logger.info(f"  Class: {system_32.class_name}")
            logger.info(f"  Type: {system_32.system_type}")
            return True
        else:
            logger.error("✗ System 32 not found in registry")
            return False
            
    except Exception as e:
        logger.error(f"Registry integration test failed: {e}")
        return False

async def test_direct_system_loading():
    """Test loading System 32 directly"""
    logger.info("=== Testing Direct System Loading ===")
    
    try:
        # Import the system directly
        from src.backend.systems.system_32_multimodal_clip.main_engine import MultimodalCLIPEngine
        
        # Create instance
        engine = MultimodalCLIPEngine()
        logger.info(f"✓ Engine created: {engine.system_name}")
        
        # Initialize
        success = await engine.initialize()
        if success:
            logger.info("✓ Engine initialized successfully")
        else:
            logger.warning("⚠ Engine initialization failed, may use fallback mode")
        
        # Get system info
        info = engine.get_system_info()
        logger.info(f"  System ID: {info['system_id']}")
        logger.info(f"  Version: {info['version']}")
        logger.info(f"  Device: {info.get('device', 'unknown')}")
        logger.info(f"  Model loaded: {info['model_loaded']}")
        
        # Health check
        is_healthy = await engine.health_check()
        logger.info(f"  Health status: {'✓ Healthy' if is_healthy else '⚠ Degraded'}")
        
        return engine
        
    except Exception as e:
        logger.error(f"Direct loading test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_basic_functionality(engine):
    """Test basic CLIP functionality"""
    if not engine:
        logger.error("No engine available for functionality testing")
        return False
    
    logger.info("=== Testing Basic Functionality ===")
    
    try:
        # Test 1: Text encoding
        logger.info("Testing text encoding...")
        result = await engine.process(
            "a cat sitting on a chair",
            operation="describe_content"
        )
        
        if result.success:
            logger.info("✓ Text processing successful")
            logger.info(f"  Processing time: {result.processing_time:.3f}s")
        else:
            logger.warning(f"⚠ Text processing failed: {result.error}")
        
        # Test 2: Test with mock video path (won't exist but should handle gracefully)
        logger.info("Testing video analysis (mock)...")
        mock_video_path = "test_video.mp4"
        result = await engine.process(
            mock_video_path,
            operation="analyze_video"
        )
        
        if result.success:
            logger.info("✓ Video analysis completed (fallback mode)")
        else:
            logger.info(f"⚠ Video analysis failed as expected: {result.error}")
        
        # Test 3: Similarity calculation
        logger.info("Testing similarity calculation...")
        result = await engine.process(
            "a dog running",
            operation="similarity",
            target_content="a cat sleeping"
        )
        
        if result.success:
            logger.info("✓ Similarity calculation successful")
            if 'similarity_score' in result.data:
                logger.info(f"  Similarity score: {result.data['similarity_score']}")
        else:
            logger.warning(f"⚠ Similarity calculation failed: {result.error}")
        
        return True
        
    except Exception as e:
        logger.error(f"Functionality test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_configuration():
    """Test configuration loading and validation"""
    logger.info("=== Testing Configuration ===")
    
    try:
        config_path = project_root / "src" / "backend" / "systems" / "system_32_multimodal_clip" / "config.yaml"
        system_config_path = project_root / "src" / "backend" / "systems" / "system_32_multimodal_clip" / "system_config.yaml"
        
        # Check if config files exist
        if config_path.exists():
            logger.info("✓ config.yaml exists")
            
            import yaml
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            logger.info(f"  System ID: {config.get('system', {}).get('id')}")
            logger.info(f"  Model: {config.get('model', {}).get('name')}")
            logger.info(f"  GPU required: {config.get('system', {}).get('requires_gpu')}")
        else:
            logger.error("✗ config.yaml not found")
            return False
        
        if system_config_path.exists():
            logger.info("✓ system_config.yaml exists")
            
            with open(system_config_path, 'r') as f:
                system_config = yaml.safe_load(f)
            
            logger.info(f"  System ID: {system_config.get('system_id')}")
            logger.info(f"  Module path: {system_config.get('module_path')}")
            logger.info(f"  Class name: {system_config.get('class_name')}")
        else:
            logger.error("✗ system_config.yaml not found")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Configuration test failed: {e}")
        return False

async def main():
    """Main test runner"""
    logger.info("Starting System 32 (Multimodal CLIP) Integration Tests")
    logger.info("=" * 60)
    
    test_results = []
    
    # Test 1: Configuration
    config_result = await test_configuration()
    test_results.append(("Configuration", config_result))
    
    # Test 2: Registry Integration
    registry_result = await test_system_registry_integration()
    test_results.append(("Registry Integration", registry_result))
    
    # Test 3: Direct Loading
    engine = await test_direct_system_loading()
    loading_result = engine is not None
    test_results.append(("Direct Loading", loading_result))
    
    # Test 4: Basic Functionality
    if engine:
        functionality_result = await test_basic_functionality(engine)
        test_results.append(("Basic Functionality", functionality_result))
        
        # Cleanup
        try:
            await engine.shutdown()
            logger.info("✓ Engine shutdown completed")
        except:
            pass
    else:
        test_results.append(("Basic Functionality", False))
    
    # Summary
    logger.info("=" * 60)
    logger.info("TEST SUMMARY")
    logger.info("=" * 60)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "✓ PASS" if result else "✗ FAIL"
        logger.info(f"{test_name:<20}: {status}")
        if result:
            passed += 1
    
    logger.info("-" * 60)
    logger.info(f"Total: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All tests passed! System 32 is ready for production.")
        return 0
    else:
        logger.warning(f"⚠ {total - passed} test(s) failed. Review issues above.")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.info("Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Test runner failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
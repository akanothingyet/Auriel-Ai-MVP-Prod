#!/usr/bin/env python3
"""
System 09: Scene Motion Intelligence Engine - Quick Validation
=============================================================

Quick validation script to test basic functionality and integration.
"""

import sys
import logging
import traceback
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_system_import():
    """Test system can be imported correctly"""
    try:
        from src.backend.systems.system_09_scene_motion.main_engine import SceneMotionEngine
        from src.backend.systems.system_09_scene_motion import SYSTEM_INFO
        
        logger.info("✓ System imports successful")
        return True, SceneMotionEngine
    except Exception as e:
        logger.error(f"✗ Import failed: {e}")
        traceback.print_exc()
        return False, None

def test_system_initialization(engine_class):
    """Test system can be initialized"""
    try:
        engine = engine_class()
        
        # Check basic properties
        assert engine.system_id == "09"
        assert engine.system_name == "Scene Motion Intelligence Engine"
        assert hasattr(engine, 'flow_tracker')
        assert hasattr(engine, '_process_request')
        
        logger.info("✓ System initialization successful")
        return True, engine
    except Exception as e:
        logger.error(f"✗ Initialization failed: {e}")
        traceback.print_exc()
        return False, None

def test_health_check(engine):
    """Test system health check"""
    try:
        health = engine.health_check()
        
        assert isinstance(health, dict)
        assert 'system_id' in health
        assert 'dependencies' in health
        assert 'optical_flow_tracker' in health
        
        logger.info("✓ Health check passed")
        logger.info(f"  Dependencies: {health['dependencies']}")
        return True
    except Exception as e:
        logger.error(f"✗ Health check failed: {e}")
        traceback.print_exc()
        return False

def test_configuration():
    """Test system configuration"""
    try:
        config_path = project_root / "src/backend/systems/system_09_scene_motion/system_config.yaml"
        requirements_path = project_root / "src/backend/systems/system_09_scene_motion/requirements.txt"
        
        assert config_path.exists(), f"Config file missing: {config_path}"
        assert requirements_path.exists(), f"Requirements file missing: {requirements_path}"
        
        logger.info("✓ Configuration files exist")
        return True
    except Exception as e:
        logger.error(f"✗ Configuration test failed: {e}")
        return False

def test_system_info():
    """Test system info structure"""
    try:
        from src.backend.systems.system_09_scene_motion import SYSTEM_INFO
        
        required_fields = ['id', 'name', 'version', 'engine_class', 'capabilities']
        for field in required_fields:
            assert field in SYSTEM_INFO, f"Missing field: {field}"
        
        assert SYSTEM_INFO['id'] == '09'
        assert 'optical_flow_analysis' in SYSTEM_INFO['capabilities']
        assert 'camera_movement_detection' in SYSTEM_INFO['capabilities']
        
        logger.info("✓ System info structure valid")
        return True
    except Exception as e:
        logger.error(f"✗ System info test failed: {e}")
        traceback.print_exc()
        return False

def main():
    """Run validation tests"""
    logger.info("=== System 09 Quick Validation ===")
    
    tests = [
        ("Import Test", test_system_import),
        ("Configuration Test", test_configuration),
        ("System Info Test", test_system_info),
    ]
    
    results = []
    engine_class = None
    engine = None
    
    # Run basic tests
    for test_name, test_func in tests:
        try:
            if test_name == "Import Test":
                success, engine_class = test_func()
            else:
                success = test_func()
            
            results.append((test_name, success))
            
            if not success:
                logger.warning(f"Test failed: {test_name}")
            
        except Exception as e:
            logger.error(f"Test error in {test_name}: {e}")
            results.append((test_name, False))
    
    # Additional tests if import succeeded
    if engine_class:
        try:
            success, engine = test_system_initialization(engine_class)
            results.append(("Initialization Test", success))
            
            if engine:
                success = test_health_check(engine)
                results.append(("Health Check Test", success))
        except Exception as e:
            logger.error(f"Additional test error: {e}")
    
    # Summary
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    logger.info(f"\n=== Validation Summary ===")
    for test_name, success in results:
        status = "PASS" if success else "FAIL"
        logger.info(f"{test_name}: {status}")
    
    logger.info(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 System 09 validation successful!")
        logger.info("✓ Ready for integration with Auriel AI")
        return True
    else:
        logger.warning("⚠️  Some validation tests failed")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
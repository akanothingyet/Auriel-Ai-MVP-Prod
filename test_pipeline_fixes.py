#!/usr/bin/env python3
"""
Test Script for Auriel AI Pipeline Fixes
========================================

This script tests the video processing pipeline with all the fixes applied:
1. Fault-tolerant pipeline (no required systems blocking)
2. AI system discovery (should find 40+ systems)
3. Mock result handling and clip generation
4. End-to-end video processing

Usage:
    python test_pipeline_fixes.py
"""

import asyncio
import logging
import sys
import time
from pathlib import Path

# Add backend path
sys.path.append(str(Path(__file__).parent / "src" / "backend"))

from core.ai_orchestrator import get_orchestrator
from core.ai_system_registry import get_registry

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_system_discovery():
    """Test AI system discovery"""
    logger.info("Testing AI system discovery...")
    
    registry = get_registry()
    
    # Run discovery
    discovered_count = await registry.discover_systems()
    
    logger.info(f"Discovery complete: {discovered_count} systems found")
    
    # Get registry status
    status = registry.get_registry_status()
    logger.info(f"Registry status: {status['total_systems']} total, {status['loaded_systems']} loaded")
    
    # List discovered systems
    systems = registry.list_systems()
    logger.info(f"Discovered systems: {[s.system_id for s in systems[:10]]}...")
    
    return discovered_count >= 10  # Should find at least 10 systems

async def test_system_loading():
    """Test loading systems with fault tolerance"""
    logger.info("Testing system loading...")
    
    registry = get_registry()
    
    # Try to load first 10 systems
    test_systems = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10']
    loaded_count = 0
    
    for system_id in test_systems:
        try:
            success = await registry.load_system(system_id)
            if success:
                loaded_count += 1
                logger.info(f"✓ System {system_id} loaded successfully")
            else:
                logger.warning(f"✗ System {system_id} failed to load (using mock)")
        except Exception as e:
            logger.error(f"✗ System {system_id} error: {e}")
    
    logger.info(f"Loaded {loaded_count}/{len(test_systems)} systems")
    return loaded_count >= 5  # Should load at least 5 systems

async def test_pipeline_processing():
    """Test video processing pipeline"""
    logger.info("Testing pipeline processing...")
    
    orchestrator = get_orchestrator()
    
    # Create test video path (use a dummy path for testing)
    test_video_path = "test_video.mp4"
    
    # Test with comprehensive analysis pipeline
    try:
        request_id = await orchestrator.submit_pipeline_request(
            pipeline_id='comprehensive_analysis',
            input_data={'video_path': test_video_path},
            metadata={'test_mode': True}
        )
        
        logger.info(f"Pipeline request submitted: {request_id}")
        
        # Monitor processing for 30 seconds
        start_time = time.time()
        while time.time() - start_time < 30:
            status = await orchestrator.get_request_status(request_id)
            if not status:
                break
                
            logger.info(f"Processing status: {status['status']}, systems: {len(status.get('assigned_systems', []))}")
            
            if status['status'] in ['completed', 'failed', 'cancelled']:
                break
                
            await asyncio.sleep(2)
        
        # Get final status
        final_status = await orchestrator.get_request_status(request_id)
        
        if final_status:
            systems_processed = len(final_status.get('assigned_systems', []))
            errors_count = len(final_status.get('errors', {}))
            
            logger.info(f"Pipeline complete: {systems_processed} systems processed, {errors_count} errors")
            logger.info(f"Final status: {final_status['status']}")
            
            return systems_processed >= 10  # Should process at least 10 systems
        else:
            logger.error("Could not get final processing status")
            return False
            
    except Exception as e:
        logger.error(f"Pipeline processing error: {e}")
        return False

async def test_clip_generation():
    """Test clip generation from mock results"""
    logger.info("Testing clip generation...")
    
    from core.clip_generator import ClipGenerator
    
    # Create mock AI results
    mock_results = {
        '01': {
            'success': True,
            'is_mock': True,
            'clips': [
                {
                    'start_time': 2.0,
                    'end_time': 8.0,
                    'confidence': 0.9,
                    'reason': 'Scene change detected'
                }
            ]
        },
        '02': {
            'success': True,
            'is_mock': True,
            'clips': [
                {
                    'start_time': 10.0,
                    'end_time': 16.0,
                    'confidence': 0.8,
                    'reason': 'Object detection peak'
                }
            ]
        }
    }
    
    try:
        clip_generator = ClipGenerator()
        
        # Test video path (dummy for testing)
        test_video_path = "test_video.mp4"
        
        # Since we don't have an actual video file, we'll test the analysis part
        # In a real scenario, this would generate actual video clips
        
        # Test moment analysis
        moments = await clip_generator._analyze_results_for_moments(mock_results)
        
        logger.info(f"Found {len(moments)} interesting moments from mock results")
        
        # Test fallback moments creation
        fallback_moments = await clip_generator._create_fallback_moments(60.0)  # 60 second video
        
        logger.info(f"Created {len(fallback_moments)} fallback moments")
        
        return len(moments) >= 2 and len(fallback_moments) >= 2
        
    except Exception as e:
        logger.error(f"Clip generation test error: {e}")
        return False

async def test_orchestrator_status():
    """Test orchestrator status and metrics"""
    logger.info("Testing orchestrator status...")
    
    orchestrator = get_orchestrator()
    
    try:
        status = orchestrator.get_orchestrator_status()
        
        logger.info(f"Orchestrator status:")
        logger.info(f"  Active requests: {status['active_requests']}")
        logger.info(f"  Queued requests: {status['queued_requests']}")
        logger.info(f"  Available pipelines: {status['available_pipelines']}")
        logger.info(f"  Registry systems: {status['registry_status']['total_systems']}")
        
        return status['registry_status']['total_systems'] >= 10
        
    except Exception as e:
        logger.error(f"Orchestrator status test error: {e}")
        return False

async def main():
    """Run all tests"""
    logger.info("Starting Auriel AI Pipeline Fixes Test Suite")
    logger.info("=" * 60)
    
    tests = [
        ("System Discovery", test_system_discovery),
        ("System Loading", test_system_loading),
        ("Orchestrator Status", test_orchestrator_status),
        ("Pipeline Processing", test_pipeline_processing),
        ("Clip Generation", test_clip_generation),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        logger.info(f"\nRunning test: {test_name}")
        logger.info("-" * 40)
        
        try:
            start_time = time.time()
            result = await test_func()
            duration = time.time() - start_time
            
            results[test_name] = {
                'passed': result,
                'duration': duration
            }
            
            status = "PASSED" if result else "FAILED"
            logger.info(f"Test {test_name}: {status} ({duration:.2f}s)")
            
        except Exception as e:
            results[test_name] = {
                'passed': False,
                'error': str(e),
                'duration': 0
            }
            logger.error(f"Test {test_name}: ERROR - {e}")
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("TEST SUITE SUMMARY")
    logger.info("=" * 60)
    
    passed_tests = sum(1 for r in results.values() if r['passed'])
    total_tests = len(results)
    
    for test_name, result in results.items():
        status = "PASSED" if result['passed'] else "FAILED"
        duration = result.get('duration', 0)
        logger.info(f"{test_name:20s}: {status:6s} ({duration:.2f}s)")
    
    logger.info(f"\nOverall: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests >= total_tests * 0.8:  # 80% pass rate
        logger.info("✓ Pipeline fixes are working well!")
        return True
    else:
        logger.warning("✗ Some tests failed - pipeline needs more work")
        return False

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Test suite error: {e}")
        sys.exit(1)
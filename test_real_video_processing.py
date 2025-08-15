#!/usr/bin/env python3
"""
Test Real Video Processing Through Server
========================================
Tests what actually works when processing a video through auriel_real_server.py
"""

import asyncio
import sys
import json
import logging
from pathlib import Path

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))
sys.path.insert(0, str(project_root / "src" / "backend"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_system_processing():
    """Test individual system processing"""
    
    # Test video path
    test_video = project_root / "minimal_test.mp4"
    if not test_video.exists():
        logger.error("Test video not found")
        return
    
    results = {}
    
    # Test critical systems directly
    critical_systems = {
        '01': 'Scene Detection',
        '13': 'Audio Analysis', 
        '23': 'Viral Prediction',
        '30': 'Duration Intelligence'
    }
    
    for system_id, name in critical_systems.items():
        logger.info(f"Testing {name} (System {system_id})...")
        
        try:
            # Try to load and test the system
            if system_id == '01':
                from src.backend.systems.system_01_scene_detection.main_engine import SceneDetectionEngine
                engine = SceneDetectionEngine()
                await engine.initialize()
                result = await engine.process_video(str(test_video))
                
            elif system_id == '13':
                from src.backend.systems.system_13_audio_analysis.main_engine import AudioAnalysisEngine
                engine = AudioAnalysisEngine()
                result = engine.process(str(test_video))
                
            elif system_id == '23':
                from src.backend.systems.system_23_viral_prediction.main_engine import ViralPredictionEngine
                engine = ViralPredictionEngine()
                await engine._load_model()
                result = await engine.process(str(test_video))
                
            elif system_id == '30':
                from src.backend.systems.system_30_duration_intelligence.main_engine import DurationIntelligenceEngine
                engine = DurationIntelligenceEngine()
                result = await engine.process({
                    'duration_seconds': 5.0,
                    'content_type': 'entertainment',
                    'platform': 'tiktok'
                })
            
            # Analyze result
            success = False
            meaningful_data = False
            
            if result:
                success = True
                if hasattr(result, 'success'):
                    success = result.success
                elif isinstance(result, dict):
                    success = result.get('success', True) and not result.get('error')
                
                # Check for meaningful data
                result_data = result.data if hasattr(result, 'data') else result
                if isinstance(result_data, dict):
                    meaningful_keys = ['scenes', 'features', 'viral_score', 'recommendations']
                    meaningful_data = any(key in result_data for key in meaningful_keys)
            
            results[system_id] = {
                'name': name,
                'processed': True,
                'success': success,
                'meaningful_data': meaningful_data,
                'result_type': type(result).__name__,
                'result_keys': list(result.keys()) if isinstance(result, dict) else None
            }
            
            logger.info(f"✓ {name}: Success={success}, Meaningful={meaningful_data}")
            
        except Exception as e:
            results[system_id] = {
                'name': name,
                'processed': False,
                'error': str(e)
            }
            logger.error(f"✗ {name}: {str(e)}")
    
    return results

async def test_ai_orchestrator():
    """Test the AI orchestrator with systems"""
    try:
        from src.backend.core.ai_orchestrator import AIOrchestrator
        
        orchestrator = AIOrchestrator()
        
        # Get available systems
        available_systems = await orchestrator.get_available_systems()
        logger.info(f"Available systems: {available_systems}")
        
        # Test processing a video
        test_video = str(project_root / "minimal_test.mp4")
        
        if Path(test_video).exists():
            logger.info("Testing orchestrator video processing...")
            result = await orchestrator.process_video(test_video)
            
            return {
                'orchestrator_working': True,
                'available_systems': available_systems,
                'processing_result': result is not None,
                'result_type': type(result).__name__ if result else None
            }
        else:
            return {
                'orchestrator_working': True,
                'available_systems': available_systems,
                'processing_result': False,
                'error': 'No test video'
            }
            
    except Exception as e:
        return {
            'orchestrator_working': False,
            'error': str(e)
        }

def generate_report(system_results, orchestrator_result):
    """Generate processing test report"""
    
    print("=" * 60)
    print("REAL VIDEO PROCESSING TEST RESULTS")
    print("=" * 60)
    print()
    
    # System processing results
    print("INDIVIDUAL SYSTEM PROCESSING:")
    print("-" * 40)
    
    working_systems = 0
    total_systems = len(system_results)
    
    for system_id, result in system_results.items():
        name = result['name']
        
        if result.get('processed'):
            success = result.get('success', False)
            meaningful = result.get('meaningful_data', False)
            
            if success and meaningful:
                status = "✓ WORKING"
                working_systems += 1
            elif success:
                status = "~ PARTIAL"
            else:
                status = "✗ FAILED"
                
            print(f"  System {system_id} ({name}): {status}")
            
            if result.get('result_keys'):
                print(f"    Result keys: {', '.join(result['result_keys'][:5])}")
                
        else:
            print(f"  System {system_id} ({name}): ✗ LOAD ERROR")
            print(f"    Error: {result.get('error', 'Unknown')}")
    
    print()
    print(f"Systems Actually Working: {working_systems}/{total_systems}")
    
    # Orchestrator results
    print()
    print("AI ORCHESTRATOR:")
    print("-" * 40)
    
    if orchestrator_result.get('orchestrator_working'):
        print("✓ Orchestrator loads successfully")
        available = orchestrator_result.get('available_systems', [])
        print(f"  Available systems: {len(available)} systems")
        
        if orchestrator_result.get('processing_result'):
            print("✓ Video processing works through orchestrator")
        else:
            print("✗ Video processing failed through orchestrator")
    else:
        print("✗ Orchestrator failed to load")
        print(f"  Error: {orchestrator_result.get('error')}")
    
    # Overall assessment
    print()
    print("OVERALL ASSESSMENT:")
    print("-" * 40)
    
    if working_systems >= 3:
        print("✓ VIABLE: Enough systems working for basic viral short creation")
        print("  - Core video processing pipeline functional")
        print("  - AI analysis capabilities present")
    elif working_systems >= 1:
        print("~ PARTIAL: Some systems working but limited functionality")
        print("  - Basic processing possible")
        print("  - Missing key AI analysis features")
    else:
        print("✗ NOT VIABLE: No systems working properly")
        print("  - Major implementation issues")
        print("  - Cannot process videos effectively")
    
    print()
    print("RECOMMENDATIONS:")
    print("-" * 40)
    
    if working_systems < 2:
        print("  PRIORITY: Fix core system loading and processing")
        print("  - Check dependencies and model files")
        print("  - Implement proper error handling")
    else:
        print("  ENHANCEMENT: Improve AI model accuracy and performance")
        print("  - Focus on viral prediction quality")
        print("  - Optimize processing speed")

async def main():
    """Main test execution"""
    logger.info("Testing real video processing capabilities...")
    
    # Test individual systems
    system_results = await test_system_processing()
    
    # Test orchestrator
    orchestrator_result = await test_ai_orchestrator()
    
    # Generate report
    generate_report(system_results, orchestrator_result)
    
    # Save results
    results = {
        'system_processing': system_results,
        'orchestrator': orchestrator_result,
        'timestamp': str(Path(__file__).stat().st_mtime)
    }
    
    with open('real_processing_test_results.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\nDetailed results saved to: real_processing_test_results.json")

if __name__ == "__main__":
    asyncio.run(main())
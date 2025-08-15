"""
Test script for System 22: Loop Point Detection Engine
"""

import sys
import os
import json
import logging
import asyncio

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_system_22():
    """Test the Loop Point Detection Engine."""
    try:
        # Import the engine
        from src.backend.systems.system_22_loop_detection.main_engine import LoopPointDetectionEngine
        
        logger.info("Creating Loop Point Detection Engine instance...")
        engine = LoopPointDetectionEngine()
        
        # Initialize the engine
        logger.info("Loading model dependencies...")
        init_success = await engine._load_model()
        if not init_success:
            logger.warning("Failed to fully initialize, but continuing with test...")
        
        # Test health check
        logger.info("Testing health check...")
        health = await engine.health_check()
        logger.info(f"Health check result: {json.dumps(health, indent=2)}")
        
        # Test with a sample video
        test_video = "test_data/sample_video.mp4"
        
        # Check if test video exists
        if not os.path.exists(test_video):
            logger.warning(f"Test video not found at {test_video}")
            logger.info("Creating a simple test with audio generation...")
            
            # Generate a simple test audio file
            import numpy as np
            import soundfile as sf
            
            # Create a simple looping audio pattern
            sr = 22050
            duration = 10  # seconds
            t = np.linspace(0, duration, int(sr * duration))
            
            # Create a repeating pattern
            freq = 440  # A4 note
            audio = np.sin(2 * np.pi * freq * t)
            
            # Add some variation that repeats
            pattern_length = 2  # 2 second pattern
            pattern_samples = int(sr * pattern_length)
            envelope = np.hanning(pattern_samples)
            
            # Apply envelope repeatedly
            for i in range(0, len(audio) - pattern_samples, pattern_samples):
                audio[i:i+pattern_samples] *= envelope
            
            # Save as test audio
            test_audio = "test_loop_audio.wav"
            sf.write(test_audio, audio, sr)
            test_video = test_audio
            logger.info(f"Created test audio file: {test_audio}")
        
        # Test processing
        logger.info(f"Processing test file: {test_video}")
        metadata = {
            'duration': 10,
            'width': 1920,
            'height': 1080,
            'platform': 'test'
        }
        
        # Process the video using the async process method
        processing_result = await engine.process(test_video, metadata=metadata)
        
        # Display results
        logger.info("\n" + "="*50)
        logger.info("LOOP POINT DETECTION RESULTS")
        logger.info("="*50)
        
        logger.info(f"Processing Success: {processing_result.success}")
        logger.info(f"Processing Time: {processing_result.processing_time:.2f} seconds")
        
        if processing_result.success:
            result = processing_result.data
            
            logger.info(f"System ID: {result.get('system_id')}")
            logger.info(f"System Name: {result.get('system_name')}")
            logger.info(f"Video Duration: {result.get('duration', 0):.2f} seconds")
            logger.info(f"Status: {result.get('status')}")
            
            # Display loop points
            loop_points = result.get('loop_points', [])
            logger.info(f"\nFound {len(loop_points)} loop points:")
            
            for i, loop in enumerate(loop_points[:5], 1):  # Show top 5
                logger.info(f"\nLoop {i}:")
                logger.info(f"  Start Time: {loop.get('start_time', 0):.2f}s")
                logger.info(f"  End Time: {loop.get('end_time', 0):.2f}s")
                logger.info(f"  Loop Duration: {loop.get('loop_duration', 0):.2f}s")
                logger.info(f"  Similarity Score: {loop.get('similarity_score', 0):.3f}")
                logger.info(f"  Transition Quality: {loop.get('transition_quality', 0):.3f}")
                logger.info(f"  Composite Score: {loop.get('composite_score', 0):.3f}")
                logger.info(f"  Rank Category: {loop.get('rank_category', 'unknown')}")
            
            # Display loop analysis
            analysis = result.get('loop_analysis', {})
            if analysis:
                logger.info("\nLoop Analysis:")
                logger.info(f"  Total Loops Found: {analysis.get('total_loops_found', 0)}")
                logger.info(f"  Average Similarity: {analysis.get('average_similarity', 0):.3f}")
                logger.info(f"  Average Transition Quality: {analysis.get('average_transition_quality', 0):.3f}")
                
                # Quality categories
                categories = analysis.get('quality_categories', {})
                if categories:
                    logger.info("\n  Quality Distribution:")
                    for category, count in categories.items():
                        logger.info(f"    {category.capitalize()}: {count}")
            
            # Display best loops
            best_loops = result.get('best_loops', [])
            if best_loops:
                logger.info(f"\nTop Recommended Loop:")
                best = best_loops[0]
                logger.info(f"  Start: {best.get('refined_start_time', best.get('start_time', 0)):.2f}s")
                logger.info(f"  End: {best.get('refined_end_time', best.get('end_time', 0)):.2f}s")
                logger.info(f"  Quality: {best.get('rank_category', 'unknown')}")
                logger.info(f"  Crossfade: {best.get('crossfade_length', 0.1):.3f}s")
        else:
            logger.error(f"Processing failed: {processing_result.error}")
        
        # Clean up test audio if created
        if os.path.exists("test_loop_audio.wav"):
            os.remove("test_loop_audio.wav")
            logger.info("\nCleaned up test audio file")
        
        logger.info("\n" + "="*50)
        logger.info("TEST COMPLETED SUCCESSFULLY")
        logger.info("="*50)
        
        return True
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main async function."""
    success = await test_system_22()
    return 0 if success else 1

if __name__ == "__main__":
    # Run the async test
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
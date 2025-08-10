#!/usr/bin/env python3
"""
FFmpeg Clip Generation Test Script
==================================

This script validates that FFmpeg and video processing work correctly
after fixing the ffmpeg package conflict issue.

Tests:
1. FFmpeg-python import validation
2. Basic FFmpeg functionality 
3. Video clip extraction
4. Platform-specific optimizations
5. Error handling and recovery

Run this script after installing dependencies to ensure everything works.
"""

import sys
import os
import tempfile
import logging
import time
from pathlib import Path
from typing import Optional, Dict, Any

# Add project paths
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / 'src'))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_dependency_validation():
    """Test the dependency validation system."""
    print("\\n" + "="*60)
    print("TESTING DEPENDENCY VALIDATION SYSTEM")
    print("="*60)
    
    try:
        from src.backend.core.dependency_validator import DependencyValidator
        
        validator = DependencyValidator()
        summary = validator.run_full_validation()
        
        print(f"\\nValidation Results:")
        print(f"  Total Validations: {summary['total_validations']}")
        print(f"  Successful: {summary['successful_validations']}")
        print(f"  Failed: {summary['failed_validations']}")
        print(f"  Critical Failures: {summary['critical_failures']}")
        
        if summary['can_start']:
            print("✅ Dependency validation PASSED")
            return True
        else:
            print("❌ Dependency validation FAILED")
            print("\\nDetailed Report:")
            print(validator.get_validation_report())
            return False
            
    except Exception as e:
        print(f"❌ Failed to run dependency validation: {e}")
        return False

def test_ffmpeg_import():
    """Test FFmpeg-python import and basic functionality."""
    print("\\n" + "="*60)
    print("TESTING FFMPEG-PYTHON IMPORT")
    print("="*60)
    
    try:
        import ffmpeg
        
        # Test that we have the correct package
        if not hasattr(ffmpeg, 'input') or not hasattr(ffmpeg, 'output'):
            print("❌ Wrong FFmpeg package detected!")
            print("   You have the 'ffmpeg' package instead of 'ffmpeg-python'")
            print("   Fix: pip uninstall ffmpeg && pip install ffmpeg-python>=0.2.0")
            return False
        
        print("✅ FFmpeg-python imported successfully")
        print(f"   Module location: {ffmpeg.__file__}")
        
        # Test basic functionality
        try:
            test_stream = ffmpeg.input("color=size=64x64:duration=0.1", f="lavfi")
            print("✅ FFmpeg basic functionality test passed")
            return True
        except Exception as e:
            print(f"❌ FFmpeg functionality test failed: {e}")
            return False
            
    except ImportError as e:
        print(f"❌ Failed to import ffmpeg-python: {e}")
        print("   Install with: pip install ffmpeg-python>=0.2.0")
        return False

def create_test_video(output_path: str, duration: float = 5.0) -> bool:
    """Create a test video file for testing."""
    try:
        import ffmpeg
        
        print(f"Creating test video: {output_path}")
        
        # Create a simple test video with color bars and audio tone
        input_video = ffmpeg.input("testsrc=duration={duration}:size=1280x720:rate=30", f="lavfi")
        input_audio = ffmpeg.input("sine=frequency=440:duration={duration}", f="lavfi")
        
        output = ffmpeg.output(
            input_video,
            input_audio,
            output_path,
            vcodec="libx264",
            acodec="aac",
            pix_fmt="yuv420p",
            y=None  # Overwrite existing file
        )
        
        ffmpeg.run(output, capture_stdout=True, capture_stderr=True)
        
        if Path(output_path).exists():
            print(f"✅ Test video created successfully: {Path(output_path).stat().st_size} bytes")
            return True
        else:
            print("❌ Test video creation failed - file not found")
            return False
            
    except Exception as e:
        print(f"❌ Test video creation failed: {e}")
        return False

def test_video_processing():
    """Test the advanced video processor."""
    print("\\n" + "="*60)
    print("TESTING ADVANCED VIDEO PROCESSOR")
    print("="*60)
    
    try:
        from src.backend.agents.ai_ml.video_processing.advanced_video_processor import (
            AdvancedVideoProcessor,
            VideoProcessingOptions,
            StreamingPlatform
        )
        
        processor = AdvancedVideoProcessor()
        print("✅ AdvancedVideoProcessor initialized successfully")
        print(f"   GPU Available: {processor.gpu_available}")
        print(f"   GPU Type: {getattr(processor, 'gpu_type', 'Unknown')}")
        print(f"   Max Workers: {processor.max_workers}")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to initialize AdvancedVideoProcessor: {e}")
        return False

def test_clip_extraction():
    """Test actual video clip extraction."""
    print("\\n" + "="*60)
    print("TESTING VIDEO CLIP EXTRACTION")
    print("="*60)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            from src.backend.agents.ai_ml.video_processing.advanced_video_processor import (
                AdvancedVideoProcessor,
                VideoProcessingOptions,
                StreamingPlatform
            )
            
            # Create test video
            test_video_path = Path(temp_dir) / "test_video.mp4"
            if not create_test_video(str(test_video_path), duration=10.0):
                return False
            
            # Initialize processor
            processor = AdvancedVideoProcessor(working_directory=temp_dir)
            
            # Test clip extraction
            clip_path = Path(temp_dir) / "test_clip.mp4"
            
            print("\\nExtracting 3-second clip from test video...")
            start_time = time.time()
            
            result = processor.extract_segment(
                input_path=str(test_video_path),
                output_path=str(clip_path),
                start_time=2.0,  # Start at 2 seconds
                duration=3.0     # Extract 3 seconds
            )
            
            processing_time = time.time() - start_time
            
            if result.success:
                print(f"✅ Clip extraction successful!")
                print(f"   Output file: {result.output_path}")
                print(f"   Processing time: {result.processing_time:.2f}s (wall time: {processing_time:.2f}s)")
                print(f"   Original size: {result.original_size} bytes")
                print(f"   Clip size: {result.compressed_size} bytes")
                
                if Path(clip_path).exists():
                    print(f"   Clip file verified: {Path(clip_path).stat().st_size} bytes")
                    return True
                else:
                    print("❌ Clip file not found after successful processing")
                    return False
            else:
                print(f"❌ Clip extraction failed: {result.error_message}")
                return False
                
        except Exception as e:
            print(f"❌ Clip extraction test failed with exception: {e}")
            import traceback
            traceback.print_exc()
            return False

def test_platform_optimization():
    """Test platform-specific optimizations."""
    print("\\n" + "="*60)
    print("TESTING PLATFORM OPTIMIZATIONS")
    print("="*60)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            from src.backend.agents.ai_ml.video_processing.advanced_video_processor import (
                AdvancedVideoProcessor,
                VideoProcessingOptions,
                StreamingPlatform
            )
            
            # Create test video
            test_video_path = Path(temp_dir) / "test_video.mp4"
            if not create_test_video(str(test_video_path), duration=5.0):
                return False
            
            # Initialize processor
            processor = AdvancedVideoProcessor(working_directory=temp_dir)
            
            # Test TikTok optimization (vertical format)
            print("\\nTesting TikTok optimization (vertical format)...")
            tiktok_clip_path = Path(temp_dir) / "tiktok_clip.mp4"
            
            tiktok_options = processor.platform_presets[StreamingPlatform.TIKTOK]
            print(f"   Target resolution: {tiktok_options.resolution}")
            print(f"   Target codec: {tiktok_options.video_codec.value}")
            print(f"   Target preset: {tiktok_options.preset}")
            
            start_time = time.time()
            
            result = processor.extract_segment(
                input_path=str(test_video_path),
                output_path=str(tiktok_clip_path),
                start_time=1.0,
                duration=3.0,
                options=tiktok_options
            )
            
            processing_time = time.time() - start_time
            
            if result.success:
                print(f"✅ TikTok optimization successful!")
                print(f"   Processing time: {processing_time:.2f}s")
                print(f"   Output size: {result.compressed_size} bytes")
                return True
            else:
                print(f"❌ TikTok optimization failed: {result.error_message}")
                return False
                
        except Exception as e:
            print(f"❌ Platform optimization test failed: {e}")
            import traceback
            traceback.print_exc()
            return False

def test_error_handling():
    """Test error handling with invalid inputs."""
    print("\\n" + "="*60)
    print("TESTING ERROR HANDLING")
    print("="*60)
    
    try:
        from src.backend.agents.ai_ml.video_processing.advanced_video_processor import (
            AdvancedVideoProcessor
        )
        
        processor = AdvancedVideoProcessor()
        
        # Test with non-existent input file
        print("Testing with non-existent input file...")
        result = processor.extract_segment(
            input_path="/non/existent/file.mp4",
            output_path="/tmp/output.mp4",
            start_time=0.0,
            duration=1.0
        )
        
        if not result.success and "not found" in result.error_message.lower():
            print("✅ Non-existent file error handled correctly")
        else:
            print(f"❌ Error handling failed: {result}")
            return False
        
        print("✅ Error handling tests passed")
        return True
        
    except Exception as e:
        print(f"❌ Error handling test failed: {e}")
        return False

def run_comprehensive_test():
    """Run all tests and provide summary."""
    print("\\n" + "="*80)
    print("AURIEL AI FFMPEG CLIP GENERATION TEST SUITE")
    print("="*80)
    print("This test validates that the ffmpeg package conflict has been resolved")
    print("and that video processing functionality works correctly.")
    print("="*80)
    
    tests = [
        ("Dependency Validation", test_dependency_validation),
        ("FFmpeg Import", test_ffmpeg_import),
        ("Video Processor Initialization", test_video_processing),
        ("Clip Extraction", test_clip_extraction),
        ("Platform Optimization", test_platform_optimization),
        ("Error Handling", test_error_handling)
    ]
    
    results = []
    start_time = time.time()
    
    for test_name, test_func in tests:
        try:
            print(f"\\n🔄 Running {test_name} test...")
            result = test_func()
            results.append((test_name, result))
            
            if result:
                print(f"✅ {test_name}: PASSED")
            else:
                print(f"❌ {test_name}: FAILED")
                
        except Exception as e:
            print(f"❌ {test_name}: EXCEPTION - {e}")
            results.append((test_name, False))
    
    # Summary
    total_time = time.time() - start_time
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print("\\n" + "="*80)
    print("TEST RESULTS SUMMARY")
    print("="*80)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{status}: {test_name}")
    
    print(f"\\nOverall Results:")
    print(f"  Tests Passed: {passed}/{total}")
    print(f"  Success Rate: {(passed/total)*100:.1f}%")
    print(f"  Total Time: {total_time:.2f} seconds")
    
    if passed == total:
        print("\\n🎉 ALL TESTS PASSED! 🎉")
        print("Your FFmpeg setup is working correctly!")
        print("Clip generation functionality is ready for use.")
        return True
    else:
        print("\\n❌ SOME TESTS FAILED")
        print("Please fix the issues above before using video processing features.")
        return False

if __name__ == "__main__":
    success = run_comprehensive_test()
    
    if success:
        print("\\n✅ Ready to process videos and generate clips!")
        sys.exit(0)
    else:
        print("\\n❌ Setup incomplete - fix issues above")
        sys.exit(1)
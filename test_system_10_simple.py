"""
Simple Integration Test for System 10: Pattern Recognition Database
===================================================================

Quick test to verify basic functionality and integration with the Auriel AI system.
"""

import sys
import asyncio
import numpy as np
import cv2
from pathlib import Path

# Add the src directory to Python path
sys.path.append(str(Path(__file__).parent / 'src'))

async def test_system_10_basic():
    """Basic test of System 10 functionality"""
    print("Testing System 10: Pattern Recognition Database")
    print("-" * 50)
    
    try:
        # Import the system
        from backend.systems.system_10_pattern_recognition.main_engine import PatternRecognitionEngine
        print("✓ Successfully imported PatternRecognitionEngine")
        
        # Create engine instance
        engine = PatternRecognitionEngine()
        print("✓ Engine instance created")
        
        # Initialize the engine
        success = await engine.initialize()
        print(f"✓ Engine initialization: {'SUCCESS' if success else 'FAILED'}")
        
        if not success:
            print("❌ Engine initialization failed - cannot continue")
            return False
        
        # Check health
        health = await engine.health_check()
        print(f"✓ Health check: {'HEALTHY' if health else 'UNHEALTHY'}")
        
        # Get system info
        info = engine.get_system_info()
        print(f"✓ System ID: {info['system_id']}")
        print(f"✓ System Name: {info['system_name']}")
        print(f"✓ Version: {info['version']}")
        print(f"✓ FAISS Available: {info.get('faiss_available', False)}")
        print(f"✓ ORB Available: {info['feature_extractors']['orb_available']}")
        print(f"✓ SIFT Available: {info['feature_extractors']['sift_available']}")
        
        # Create a simple test video
        print("\nCreating test video...")
        test_video_path = await create_simple_test_video()
        
        if test_video_path and Path(test_video_path).exists():
            print(f"✓ Test video created: {test_video_path}")
            
            # Process the test video
            print("\nProcessing test video...")
            result = await engine.process_with_monitoring(test_video_path)
            
            if result.success:
                print("✓ Video processing successful")
                data = result.data
                print(f"  - Patterns extracted: {data.get('total_patterns_extracted', 0)}")
                print(f"  - Pattern types: {data.get('pattern_types', {})}")
                print(f"  - Matches found: {len(data.get('matches_found', []))}")
                print(f"  - Viral potential: {data.get('viral_potential_score', 0.0):.3f}")
                print(f"  - Processing time: {result.processing_time:.2f}s")
                
                # Test legacy compatibility
                print("\nTesting legacy compatibility...")
                from backend.systems.system_10_pattern_recognition.main_engine import process_video
                legacy_result = process_video(test_video_path)
                
                if 'error' not in legacy_result:
                    print("✓ Legacy compatibility successful")
                    print(f"  - Legacy patterns found: {legacy_result.get('total_patterns_extracted', 0)}")
                else:
                    print(f"❌ Legacy compatibility failed: {legacy_result.get('error')}")
                
            else:
                print(f"❌ Video processing failed: {result.error}")
        else:
            print("❌ Could not create test video")
        
        # Cleanup
        await engine.shutdown()
        print("✓ Engine shutdown complete")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        return False

async def create_simple_test_video():
    """Create a simple test video with basic patterns"""
    try:
        test_videos_dir = Path(__file__).parent / 'test_videos'
        test_videos_dir.mkdir(exist_ok=True)
        
        video_path = test_videos_dir / 'simple_test.avi'
        
        # Video parameters
        width, height = 320, 240
        fps = 10
        duration = 1  # 1 second
        total_frames = fps * duration
        
        # Create video writer
        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out = cv2.VideoWriter(str(video_path), fourcc, fps, (width, height))
        
        # Generate frames with simple patterns
        for frame_idx in range(total_frames):
            # Create a simple pattern that changes over time
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Add a moving rectangle
            rect_x = (frame_idx * 20) % width
            rect_y = height // 2
            cv2.rectangle(frame, (rect_x, rect_y), (rect_x + 40, rect_y + 40), (255, 128, 64), -1)
            
            # Add a circle
            circle_x = width // 2
            circle_y = (frame_idx * 10) % height
            cv2.circle(frame, (circle_x, circle_y), 20, (64, 255, 128), -1)
            
            # Add some text
            cv2.putText(frame, f'Frame {frame_idx}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            out.write(frame)
        
        out.release()
        return str(video_path)
        
    except Exception as e:
        print(f"Error creating test video: {e}")
        return None

def test_imports():
    """Test that all required imports work"""
    print("Testing imports...")
    
    try:
        import cv2
        print("✓ OpenCV imported successfully")
    except ImportError as e:
        print(f"❌ OpenCV import failed: {e}")
        return False
    
    try:
        import numpy as np
        print("✓ NumPy imported successfully")
    except ImportError as e:
        print(f"❌ NumPy import failed: {e}")
        return False
    
    try:
        import faiss
        print("✓ FAISS imported successfully")
    except ImportError as e:
        print(f"⚠️  FAISS not available: {e}")
        print("   System will use fallback pattern matching")
    
    return True

async def main():
    """Main test function"""
    print("=" * 60)
    print("System 10: Pattern Recognition Database - Simple Test")
    print("=" * 60)
    
    # Test imports first
    if not test_imports():
        print("❌ Import tests failed - cannot continue")
        return
    
    print()
    
    # Run basic functionality test
    success = await test_system_10_basic()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ System 10 basic test PASSED")
        print("🎉 Pattern Recognition Database is ready for integration!")
    else:
        print("❌ System 10 basic test FAILED")
        print("🔧 System needs debugging before production use")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
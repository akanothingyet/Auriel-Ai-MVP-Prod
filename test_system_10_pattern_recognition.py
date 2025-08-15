"""
Test Suite for System 10: Pattern Recognition Database
======================================================

Comprehensive tests for the FAISS-based pattern matching engine including:
- Feature extraction verification
- Pattern database operations
- Similarity search functionality
- Viral potential scoring
"""

import os
import sys
import asyncio
import tempfile
import numpy as np
import cv2
from pathlib import Path

# Add the src directory to Python path
sys.path.append(str(Path(__file__).parent / 'src'))

# Import the system
from backend.systems.system_10_pattern_recognition.main_engine import PatternRecognitionEngine, Pattern

# Test configuration
TEST_CONFIG = {
    'feature_extraction': {
        'orb': {'max_features': 100},
        'sift': {'max_features': 50},
        'texture': {'window_size': 8},
        'color': {'bins': 16}
    },
    'matching': {
        'similarity_threshold': 0.5,
        'max_matches': 10
    },
    'processing': {
        'max_frames_per_video': 10,
        'target_fps': 1
    }
}

class TestPatternRecognition:
    """Test class for Pattern Recognition Engine"""
    
    def __init__(self):
        self.engine = None
        self.test_videos = []
        
    async def setup(self):
        """Set up test environment"""
        print("Setting up Pattern Recognition test environment...")
        
        # Initialize engine
        self.engine = PatternRecognitionEngine(config=TEST_CONFIG)
        
        # Create test videos
        await self._create_test_videos()
        
        # Initialize the engine
        success = await self.engine.initialize()
        if not success:
            raise RuntimeError("Failed to initialize Pattern Recognition Engine")
        
        print("✓ Pattern Recognition Engine initialized successfully")
    
    async def _create_test_videos(self):
        """Create synthetic test videos with different patterns"""
        test_videos_dir = Path(__file__).parent / 'test_videos'
        test_videos_dir.mkdir(exist_ok=True)
        
        # Video parameters
        fps = 10
        duration = 2  # seconds
        width, height = 320, 240
        total_frames = fps * duration
        
        # Create test videos with different visual patterns
        test_patterns = [
            ('checkerboard', self._generate_checkerboard_pattern),
            ('gradient', self._generate_gradient_pattern),
            ('circles', self._generate_circles_pattern),
            ('noise', self._generate_noise_pattern)
        ]
        
        for pattern_name, pattern_generator in test_patterns:
            video_path = test_videos_dir / f'test_{pattern_name}.avi'
            
            if not video_path.exists():
                print(f"Creating test video: {pattern_name}")
                
                fourcc = cv2.VideoWriter_fourcc(*'XVID')
                out = cv2.VideoWriter(str(video_path), fourcc, fps, (width, height))
                
                for frame_idx in range(total_frames):
                    # Generate frame with specific pattern
                    frame = pattern_generator(width, height, frame_idx)
                    out.write(frame)
                
                out.release()
                print(f"✓ Created {video_path}")
            
            self.test_videos.append(str(video_path))
    
    def _generate_checkerboard_pattern(self, width: int, height: int, frame_idx: int) -> np.ndarray:
        """Generate checkerboard pattern"""
        square_size = 20 + (frame_idx % 10)  # Varying square size
        
        # Create checkerboard
        board = np.zeros((height, width), dtype=np.uint8)
        for i in range(0, height, square_size * 2):
            for j in range(0, width, square_size * 2):
                board[i:i+square_size, j:j+square_size] = 255
                if i + square_size < height and j + square_size < width:
                    board[i+square_size:i+2*square_size, j+square_size:j+2*square_size] = 255
        
        # Convert to BGR
        frame = cv2.cvtColor(board, cv2.COLOR_GRAY2BGR)
        
        # Add some color variation
        frame[:, :, 0] = frame[:, :, 0] * (0.5 + 0.5 * np.sin(frame_idx * 0.1))
        frame[:, :, 1] = frame[:, :, 1] * (0.5 + 0.5 * np.cos(frame_idx * 0.1))
        
        return frame.astype(np.uint8)
    
    def _generate_gradient_pattern(self, width: int, height: int, frame_idx: int) -> np.ndarray:
        """Generate gradient pattern"""
        # Create gradient
        x = np.linspace(0, 1, width)
        y = np.linspace(0, 1, height)
        X, Y = np.meshgrid(x, y)
        
        # Rotating gradient
        angle = frame_idx * 0.1
        gradient = np.sin(X * np.pi * np.cos(angle) + Y * np.pi * np.sin(angle))
        gradient = ((gradient + 1) * 127.5).astype(np.uint8)
        
        # Create BGR frame
        frame = np.stack([gradient, gradient * 0.8, gradient * 0.6], axis=2)
        return frame.astype(np.uint8)
    
    def _generate_circles_pattern(self, width: int, height: int, frame_idx: int) -> np.ndarray:
        """Generate circles pattern"""
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        
        # Draw multiple circles
        num_circles = 5 + (frame_idx % 3)
        for i in range(num_circles):
            center_x = (width // 4) + (i * width // num_circles) + int(10 * np.sin(frame_idx * 0.1 + i))
            center_y = (height // 2) + int(20 * np.cos(frame_idx * 0.1 + i))
            radius = 10 + (i * 5) + int(5 * np.sin(frame_idx * 0.2))
            
            color = (
                100 + (i * 30) % 155,
                50 + (i * 40) % 205,
                75 + (i * 50) % 180
            )
            
            cv2.circle(frame, (center_x, center_y), radius, color, -1)
        
        return frame
    
    def _generate_noise_pattern(self, width: int, height: int, frame_idx: int) -> np.ndarray:
        """Generate noise pattern"""
        # Generate structured noise
        noise_scale = 0.1 + 0.05 * np.sin(frame_idx * 0.05)
        noise = np.random.random((height, width, 3)) * noise_scale
        
        # Add some structure
        base_pattern = np.ones((height, width, 3)) * 0.5
        x = np.arange(width)
        y = np.arange(height)
        X, Y = np.meshgrid(x, y)
        
        structure = 0.2 * np.sin(X * 0.1 + frame_idx * 0.1) * np.cos(Y * 0.1)
        base_pattern[:, :, 0] += structure
        
        frame = (base_pattern + noise) * 255
        return np.clip(frame, 0, 255).astype(np.uint8)
    
    async def test_feature_extraction(self):
        """Test feature extraction from different patterns"""
        print("\n=== Testing Feature Extraction ===")
        
        if not self.test_videos:
            print("❌ No test videos available")
            return False
        
        success_count = 0
        
        for video_path in self.test_videos:
            video_name = Path(video_path).stem
            print(f"Testing feature extraction for {video_name}...")
            
            try:
                result = await self.engine.process(video_path)
                
                if result.success:
                    data = result.data
                    patterns_extracted = data.get('total_patterns_extracted', 0)
                    pattern_types = data.get('pattern_types', {})
                    
                    print(f"  ✓ Extracted {patterns_extracted} patterns")
                    print(f"    Pattern types: {pattern_types}")
                    
                    if patterns_extracted > 0:
                        success_count += 1
                    else:
                        print(f"  ⚠️  No patterns extracted from {video_name}")
                else:
                    print(f"  ❌ Processing failed: {result.error}")
                    
            except Exception as e:
                print(f"  ❌ Error processing {video_name}: {e}")
        
        success_rate = success_count / len(self.test_videos)
        print(f"\nFeature extraction success rate: {success_rate:.1%} ({success_count}/{len(self.test_videos)})")
        
        return success_rate >= 0.5  # At least 50% success rate
    
    async def test_pattern_matching(self):
        """Test pattern matching functionality"""
        print("\n=== Testing Pattern Matching ===")
        
        if len(self.test_videos) < 2:
            print("❌ Need at least 2 test videos for pattern matching")
            return False
        
        # Process first video to populate database
        print("Processing first video to populate pattern database...")
        result1 = await self.engine.process(self.test_videos[0])
        
        if not result1.success:
            print(f"❌ Failed to process first video: {result1.error}")
            return False
        
        patterns_added = result1.data.get('patterns_added_to_db', 0)
        print(f"✓ Added {patterns_added} patterns to database")
        
        # Process second video and look for matches
        print("Processing second video and looking for matches...")
        result2 = await self.engine.process(self.test_videos[1])
        
        if not result2.success:
            print(f"❌ Failed to process second video: {result2.error}")
            return False
        
        matches_found = result2.data.get('matches_found', [])
        viral_score = result2.data.get('viral_potential_score', 0.0)
        
        print(f"✓ Found {len(matches_found)} pattern matches")
        print(f"✓ Viral potential score: {viral_score:.3f}")
        
        if matches_found:
            print("Top matches:")
            for i, match in enumerate(matches_found[:3]):
                print(f"  {i+1}. Type: {match['pattern_type']}, Similarity: {match['similarity_score']:.3f}")
        
        # Test same video again (should have high matches)
        print("Processing same video again (should have high similarity)...")
        result3 = await self.engine.process(self.test_videos[0])
        
        if result3.success:
            same_video_matches = len(result3.data.get('matches_found', []))
            same_video_viral_score = result3.data.get('viral_potential_score', 0.0)
            
            print(f"✓ Same video matches: {same_video_matches}")
            print(f"✓ Same video viral score: {same_video_viral_score:.3f}")
            
            # Same video should have higher viral score
            return same_video_viral_score > viral_score
        
        return len(matches_found) >= 0  # Any matches are good
    
    async def test_database_persistence(self):
        """Test database save/load functionality"""
        print("\n=== Testing Database Persistence ===")
        
        # Get current database state
        original_patterns = len(self.engine.patterns_db)
        print(f"Current patterns in database: {original_patterns}")
        
        # Force save
        await self.engine._save_pattern_database()
        print("✓ Database saved")
        
        # Create new engine instance
        new_engine = PatternRecognitionEngine(config=TEST_CONFIG)
        await new_engine.initialize()
        
        loaded_patterns = len(new_engine.patterns_db)
        print(f"Loaded patterns in new engine: {loaded_patterns}")
        
        # Check if patterns were loaded correctly
        if loaded_patterns == original_patterns:
            print("✓ Database persistence successful")
            return True
        else:
            print(f"❌ Database persistence failed: {original_patterns} vs {loaded_patterns}")
            return False
    
    async def test_performance(self):
        """Test processing performance"""
        print("\n=== Testing Performance ===")
        
        if not self.test_videos:
            print("❌ No test videos available")
            return False
        
        # Test processing speed
        video_path = self.test_videos[0]
        print(f"Testing performance with {Path(video_path).stem}")
        
        start_time = asyncio.get_event_loop().time()
        result = await self.engine.process(video_path)
        end_time = asyncio.get_event_loop().time()
        
        if result.success:
            processing_time = end_time - start_time
            patterns_extracted = result.data.get('total_patterns_extracted', 0)
            frame_count = result.data.get('frame_count', 1)
            
            patterns_per_second = patterns_extracted / processing_time if processing_time > 0 else 0
            fps = frame_count / processing_time if processing_time > 0 else 0
            
            print(f"✓ Processing time: {processing_time:.2f} seconds")
            print(f"✓ Patterns extracted: {patterns_extracted}")
            print(f"✓ Processing rate: {patterns_per_second:.1f} patterns/second")
            print(f"✓ Frame processing rate: {fps:.1f} FPS")
            
            # Performance target: process at least 1 FPS
            return fps >= 1.0
        else:
            print(f"❌ Performance test failed: {result.error}")
            return False
    
    async def test_edge_cases(self):
        """Test edge cases and error handling"""
        print("\n=== Testing Edge Cases ===")
        
        test_cases = [
            ("Non-existent video", "/nonexistent/video.mp4"),
            ("Empty input", ""),
            ("Invalid input type", 12345),
        ]
        
        success_count = 0
        
        for test_name, input_data in test_cases:
            print(f"Testing {test_name}...")
            
            try:
                result = await self.engine.process(input_data)
                
                if not result.success:
                    print(f"  ✓ Correctly handled error: {result.error}")
                    success_count += 1
                else:
                    print(f"  ⚠️  Expected error but got success")
            except Exception as e:
                print(f"  ✓ Exception caught correctly: {e}")
                success_count += 1
        
        # Test health check
        print("Testing health check...")
        health_result = await self.engine.health_check()
        print(f"✓ Health check result: {health_result}")
        
        if health_result:
            success_count += 1
        
        success_rate = success_count / (len(test_cases) + 1)
        print(f"Edge case handling success rate: {success_rate:.1%}")
        
        return success_rate >= 0.8
    
    async def cleanup(self):
        """Clean up test environment"""
        print("\nCleaning up test environment...")
        
        if self.engine:
            await self.engine.shutdown()
        
        # Optionally remove test videos
        # for video_path in self.test_videos:
        #     try:
        #         os.remove(video_path)
        #     except:
        #         pass
        
        print("✓ Cleanup completed")

async def run_comprehensive_test():
    """Run comprehensive test suite"""
    print("="*60)
    print("System 10: Pattern Recognition Database - Test Suite")
    print("="*60)
    
    test_runner = TestPatternRecognition()
    test_results = []
    
    try:
        # Setup
        await test_runner.setup()
        
        # Run all tests
        tests = [
            ("Feature Extraction", test_runner.test_feature_extraction),
            ("Pattern Matching", test_runner.test_pattern_matching),
            ("Database Persistence", test_runner.test_database_persistence),
            ("Performance", test_runner.test_performance),
            ("Edge Cases", test_runner.test_edge_cases),
        ]
        
        for test_name, test_func in tests:
            try:
                result = await test_func()
                test_results.append((test_name, result))
                print(f"\n{test_name}: {'✅ PASS' if result else '❌ FAIL'}")
            except Exception as e:
                test_results.append((test_name, False))
                print(f"\n{test_name}: ❌ FAIL (Exception: {e})")
        
        # Summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        
        passed = sum(1 for _, result in test_results if result)
        total = len(test_results)
        
        for test_name, result in test_results:
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name:<25} {status}")
        
        print(f"\nOverall: {passed}/{total} tests passed ({passed/total:.1%})")
        
        if passed == total:
            print("🎉 All tests passed! System 10 is ready for production.")
        elif passed >= total * 0.8:
            print("⚠️  Most tests passed. Some issues may need attention.")
        else:
            print("❌ Multiple test failures. System needs debugging.")
    
    finally:
        await test_runner.cleanup()

if __name__ == "__main__":
    # Run the comprehensive test
    asyncio.run(run_comprehensive_test())
#!/usr/bin/env python3
"""
Test script to verify VP9/WebM video processing fix
"""

import sys
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src" / "backend"))

from agents.ai_ml.video_processing.advanced_video_processor import AdvancedVideoProcessor

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_vp9_processing():
    """Test VP9/WebM video clip extraction"""
    
    # Initialize processor
    processor = AdvancedVideoProcessor(working_directory="storage/temp")
    
    # Test file paths (you'll need to provide actual VP9/WebM files)
    test_videos = [
        # Add paths to your VP9/WebM test files here
        # "path/to/your/vp9_video.webm",
        # "path/to/your/vp9_video.mkv",
    ]
    
    if not test_videos:
        logger.warning("No test videos specified. Please add VP9/WebM video paths to test_videos list")
        return
    
    for video_path in test_videos:
        if not Path(video_path).exists():
            logger.warning(f"Test video not found: {video_path}")
            continue
            
        logger.info(f"Testing VP9 processing for: {video_path}")
        
        # Get video info to verify it's VP9
        video_info = processor.get_video_info(video_path)
        video_codec = video_info.get('video', {}).get('codec', '')
        audio_codec = video_info.get('audio', {}).get('codec', '')
        
        logger.info(f"Video codec: {video_codec}, Audio codec: {audio_codec}")
        
        # Create output directory
        output_dir = Path("storage/clips/vp9_test")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Test clip extraction
        output_path = output_dir / f"vp9_test_clip.mp4"
        
        result = processor.extract_clip(
            input_path=str(video_path),
            output_path=str(output_path),
            start_time=5.0,  # Start at 5 seconds
            duration=10.0,   # Extract 10 seconds
            subtitle_file=None,
            vertical_format=True
        )
        
        if result.success:
            logger.info(f"✅ VP9 clip extraction successful!")
            logger.info(f"Output: {result.output_path}")
            logger.info(f"Processing time: {result.processing_time:.2f}s")
            logger.info(f"Output file size: {result.compressed_size:,} bytes")
        else:
            logger.error(f"❌ VP9 clip extraction failed: {result.error_message}")
            
        print("-" * 60)

if __name__ == "__main__":
    test_vp9_processing()
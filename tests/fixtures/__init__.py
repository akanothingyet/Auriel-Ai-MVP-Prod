"""
Test fixtures and mock data utilities for Auriel AI testing.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

# Base fixtures directory
FIXTURES_DIR = Path(__file__).parent


def load_fixture(category: str, filename: str) -> Path:
    """Load a fixture file path.
    
    Args:
        category: Fixture category (video, audio, images, etc.)
        filename: Name of the fixture file
        
    Returns:
        Path to the fixture file
        
    Raises:
        FileNotFoundError: If fixture doesn't exist
    """
    fixture_path = FIXTURES_DIR / category / filename
    if not fixture_path.exists():
        raise FileNotFoundError(f"Fixture not found: {fixture_path}")
    return fixture_path


def load_json_fixture(category: str, filename: str) -> Dict[str, Any]:
    """Load a JSON fixture.
    
    Args:
        category: Fixture category
        filename: JSON file name
        
    Returns:
        Parsed JSON data
    """
    fixture_path = load_fixture(category, filename)
    with open(fixture_path, 'r') as f:
        return json.load(f)


def load_text_fixture(category: str, filename: str) -> str:
    """Load a text fixture.
    
    Args:
        category: Fixture category
        filename: Text file name
        
    Returns:
        File contents as string
    """
    fixture_path = load_fixture(category, filename)
    with open(fixture_path, 'r') as f:
        return f.read()


# Convenience functions for common fixtures
def load_video_fixture(filename: str = 'sample_video.mp4') -> Path:
    """Load a video fixture."""
    return load_fixture('video', filename)


def load_audio_fixture(filename: str = 'sample_audio.mp3') -> Path:
    """Load an audio fixture."""
    return load_fixture('audio', filename)


def load_image_fixture(filename: str = 'sample_image.jpg') -> Path:
    """Load an image fixture."""
    return load_fixture('images', filename)


def load_config_fixture(filename: str = 'test_config.yaml') -> Path:
    """Load a configuration fixture."""
    return load_fixture('configs', filename)


def load_api_response(platform: str, endpoint: str) -> Dict[str, Any]:
    """Load a mock API response.
    
    Args:
        platform: Social media platform (twitter, instagram, etc.)
        endpoint: API endpoint name
        
    Returns:
        Mock API response data
    """
    filename = f"{platform}_{endpoint}_response.json"
    return load_json_fixture('api_responses', filename)


def create_mock_video_metadata(duration: float = 60.0, 
                             width: int = 1920, 
                             height: int = 1080,
                             fps: float = 30.0) -> Dict[str, Any]:
    """Create mock video metadata.
    
    Args:
        duration: Video duration in seconds
        width: Video width
        height: Video height
        fps: Frames per second
        
    Returns:
        Mock metadata dictionary
    """
    return {
        'duration': duration,
        'width': width,
        'height': height,
        'fps': fps,
        'codec': 'h264',
        'bitrate': 5000000,
        'has_audio': True,
        'audio_codec': 'aac',
        'audio_bitrate': 128000,
        'audio_channels': 2,
        'file_size': int(duration * 5000000 / 8)  # Approximate file size
    }


def create_mock_api_response(success: bool = True, 
                           data: Optional[Dict[str, Any]] = None,
                           error: Optional[str] = None) -> Dict[str, Any]:
    """Create a mock API response.
    
    Args:
        success: Whether the response indicates success
        data: Response data
        error: Error message if not successful
        
    Returns:
        Mock API response
    """
    response = {
        'success': success,
        'timestamp': '2025-01-01T00:00:00Z'
    }
    
    if success and data:
        response['data'] = data
    elif not success and error:
        response['error'] = {
            'message': error,
            'code': 'TEST_ERROR'
        }
        
    return response


# Sample data generators
def generate_mock_transcript(duration: float = 60.0) -> list:
    """Generate mock transcript data.
    
    Args:
        duration: Duration in seconds
        
    Returns:
        List of transcript segments
    """
    segments = []
    words_per_second = 2.5
    total_words = int(duration * words_per_second)
    
    sample_words = ["This", "is", "a", "sample", "video", "transcript", 
                   "for", "testing", "purposes", "only"]
    
    current_time = 0.0
    for i in range(total_words):
        word = sample_words[i % len(sample_words)]
        word_duration = 1.0 / words_per_second
        
        segments.append({
            'word': word,
            'start': current_time,
            'end': current_time + word_duration,
            'confidence': 0.95
        })
        
        current_time += word_duration
        
    return segments


def generate_mock_face_detection_results(num_faces: int = 1, 
                                       num_frames: int = 30) -> list:
    """Generate mock face detection results.
    
    Args:
        num_faces: Number of faces to detect
        num_frames: Number of frames
        
    Returns:
        List of face detection results
    """
    results = []
    
    for frame_num in range(num_frames):
        frame_result = {
            'frame': frame_num,
            'timestamp': frame_num / 30.0,  # Assuming 30 fps
            'faces': []
        }
        
        for face_id in range(num_faces):
            face = {
                'id': face_id,
                'bbox': {
                    'x': 100 + face_id * 200,
                    'y': 100,
                    'width': 150,
                    'height': 150
                },
                'confidence': 0.98,
                'landmarks': {
                    'left_eye': {'x': 125, 'y': 140},
                    'right_eye': {'x': 175, 'y': 140},
                    'nose': {'x': 150, 'y': 170},
                    'mouth': {'x': 150, 'y': 200}
                }
            }
            frame_result['faces'].append(face)
            
        results.append(frame_result)
        
    return results
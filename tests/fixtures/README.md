# Test Fixtures Directory

This directory contains mock data and fixtures for testing Auriel AI.

## Structure

- **video/** - Mock video files and metadata for testing video processing
- **audio/** - Mock audio files for testing audio extraction and processing
- **images/** - Sample images for testing thumbnail generation and face detection
- **configs/** - Test configuration files
- **api_responses/** - Mock API responses for testing social media integrations
- **database/** - Sample database data and schemas for testing

## Usage

Test fixtures should be loaded using the fixture utilities in `tests/fixtures/__init__.py`.

Example:
```python
from tests.fixtures import load_video_fixture, load_api_response

def test_video_processing():
    video_path = load_video_fixture('sample_video.mp4')
    # Test with the fixture
```

## Adding New Fixtures

1. Place files in the appropriate subdirectory
2. Keep fixtures small (use short video/audio clips)
3. Include metadata files when needed (e.g., video_metadata.json)
4. Document any special requirements
# System 06: Emotion Detection Engine

Advanced emotion detection system using DeepFace with comprehensive facial expression analysis and viral content scoring.

## Overview

The Emotion Detection Engine analyzes video content to detect and classify emotions in human faces. It provides detailed emotion analysis, viral content scoring, and comprehensive metrics for understanding emotional patterns in video content.

## Features

### Core Capabilities
- **DeepFace Integration**: Advanced emotion detection using state-of-the-art models
- **7 Emotion Categories**: Detects angry, disgust, fear, happy, sad, surprise, neutral
- **Fallback Mode**: OpenCV cascade classifier when DeepFace is unavailable
- **GPU Acceleration**: Optional GPU support with CPU fallback

### Video Processing
- **Frame-by-Frame Analysis**: Configurable frame skipping for efficiency
- **Batch Processing**: Process multiple faces per frame
- **Quality Assessment**: Face and frame quality scoring
- **Performance Optimization**: Intelligent frame resizing and processing limits

### Viral Content Analysis
- **Viral Scoring**: Calculate viral potential based on emotional content
- **Peak Detection**: Identify moments of high emotional intensity
- **Emotion Transitions**: Track changes in emotions over time
- **Timeline Analysis**: Comprehensive emotion timeline for videos

### Monitoring & Metrics
- **Real-time Monitoring**: Track processing performance and system health
- **Emotion Distribution**: Statistical analysis of emotion patterns
- **Error Tracking**: Comprehensive error logging and recovery
- **Performance Metrics**: Processing time, accuracy, and resource usage

## System Architecture

```
System 06: Emotion Detection Engine
├── main_engine.py          # Core EmotionDetectionEngine class
├── models.py               # Data models and structures
├── monitoring.py           # Monitoring and metrics collection
├── system_config.yaml      # System configuration
├── __init__.py            # Module initialization
└── README.md              # This documentation
```

## Configuration

The system is configured via `system_config.yaml`:

### Key Configuration Options

```yaml
# Processing settings
processing:
  confidence_threshold: 0.5    # Minimum confidence for emotion detection
  frame_skip: 5               # Process every Nth frame
  max_faces_per_frame: 10     # Maximum faces to analyze per frame

# Emotion detection
emotions:
  categories: ['angry', 'disgust', 'fear', 'happy', 'sad', 'surprise', 'neutral']
  viral_weights:              # Weights for viral content scoring
    happy: 0.8
    surprise: 0.9
    # ... etc
```

## Usage

### Basic Usage

```python
from system_06_emotion_detection import EmotionDetectionEngine

# Initialize the engine
engine = EmotionDetectionEngine()

# Initialize and process video
await engine.initialize()
result = await engine.process("path/to/video.mp4")

if result.success:
    emotion_data = result.data
    print(f"Detected {emotion_data['summary']['total_faces_detected']} faces")
    print(f"Viral score: {emotion_data['summary']['overall_viral_score']}")
```

### Advanced Configuration

```python
config = {
    'processing': {
        'confidence_threshold': 0.7,
        'frame_skip': 3,
    },
    'emotions': {
        'viral_weights': {
            'happy': 1.0,
            'surprise': 0.8
        }
    }
}

engine = EmotionDetectionEngine(config)
```

### Legacy Compatibility

```python
# For existing integrations
from system_06_emotion_detection.main_engine import analyze_video_emotions

result = analyze_video_emotions("video.mp4")
print(f"Emotions detected: {result['emotions_detected']}")
```

## Data Models

### EmotionResult
Contains results for a single frame:
- Frame index and timestamp
- List of detected emotions
- Face coordinates and quality scores
- Processing metadata

### VideoEmotionResult  
Complete video analysis results:
- Frame-by-frame emotion results
- Comprehensive emotion summary
- Viral content analysis
- Performance metrics

### EmotionSummary
Statistical summary of emotions:
- Emotion counts and percentages
- Viral moments and peak emotions
- Quality metrics
- Processing statistics

## Dependencies

### Required
- `opencv-python`: Video processing and fallback face detection
- `numpy`: Numerical computations
- `PyYAML`: Configuration management

### Optional (for full functionality)
- `deepface`: Advanced emotion detection
- `tensorflow`: DeepFace backend
- `torch`: Alternative backend

## Performance

### Optimization Features
- **Frame Skipping**: Process every Nth frame for efficiency
- **Frame Resizing**: Intelligent frame resizing for faster processing
- **Batch Processing**: Multiple faces per frame
- **Memory Management**: Automatic resource cleanup

### Typical Performance
- **Processing Speed**: 2-5 FPS on CPU, 10-15 FPS on GPU
- **Memory Usage**: 1-2GB RAM, 1GB GPU memory (if used)
- **Accuracy**: 85-95% emotion detection accuracy with DeepFace

## Error Handling

The system includes comprehensive error handling:

- **Model Loading Failures**: Automatic fallback to cascade classifier
- **Processing Errors**: Continue processing with error logging
- **Resource Limitations**: Graceful degradation with memory limits
- **Invalid Input**: Clear error messages and recovery

## Monitoring

Real-time monitoring provides:

- **System Health**: Model availability and error rates
- **Performance Metrics**: Processing times and throughput
- **Emotion Analytics**: Distribution and trend analysis
- **Viral Content**: Tracking of high-engagement content

## Integration

### With Auriel AI Platform
The system automatically registers with the AI systems orchestrator and provides:
- Health check endpoints
- Metrics collection
- Configuration management
- Logging integration

### API Integration
```python
# REST API usage (when integrated with FastAPI)
POST /api/ai-systems/06/process
{
    "video_path": "/path/to/video.mp4",
    "config": {
        "confidence_threshold": 0.6,
        "frame_skip": 5
    }
}
```

## Troubleshooting

### Common Issues

1. **DeepFace Import Error**
   - Solution: Install DeepFace: `pip install deepface`
   - Fallback: System automatically uses OpenCV cascade

2. **Out of Memory**
   - Solution: Reduce `max_frames_to_process` or `frame_resize_width`
   - Check: Monitor memory usage in system metrics

3. **Slow Processing**
   - Solution: Increase `frame_skip` or reduce `max_faces_per_frame`
   - Check: Enable GPU acceleration if available

4. **No Emotions Detected**
   - Solution: Lower `confidence_threshold` or check video quality
   - Check: Verify faces are clearly visible in video

### Logging

The system logs to the `auriel_ai.systems.emotion_detection` logger:

```python
import logging
logging.getLogger('auriel_ai.systems.emotion_detection').setLevel(logging.DEBUG)
```

## Version History

- **v1.0.0**: Initial implementation with DeepFace integration
  - Core emotion detection functionality
  - Viral content analysis
  - Comprehensive monitoring
  - Fallback mode support

## Contributing

When contributing to this system:
1. Follow the BaseAIEngine architecture
2. Add comprehensive error handling
3. Update monitoring metrics
4. Test with both DeepFace and fallback modes
5. Update configuration documentation

## License

Part of the Auriel AI platform. See main project license for details.
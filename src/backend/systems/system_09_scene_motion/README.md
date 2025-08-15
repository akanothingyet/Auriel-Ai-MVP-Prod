# System 09: Scene Motion Intelligence Engine

## Overview

The Scene Motion Intelligence Engine is a comprehensive motion analysis system that uses OpenCV optical flow to detect camera movements and object motion patterns with advanced engagement scoring. This system is specifically designed for video content analysis and complements System 03 (Motion Tracking) by focusing on scene-level motion analysis rather than individual object tracking.

## Key Features

### 🔄 Optical Flow Analysis
- **Lucas-Kanade Method**: Advanced feature tracking using pyramid-based optical flow
- **Feature Detection**: Automatic detection of good features to track using corner detection
- **Motion Vector Calculation**: Precise velocity and direction analysis for each tracked point

### 📹 Camera Movement Detection
- **Pan Detection**: Horizontal camera movement analysis
- **Tilt Detection**: Vertical camera movement analysis  
- **Zoom Analysis**: Camera zoom in/out detection using homography
- **Rotation Detection**: Camera rotation angle calculation

### 🗺️ Motion Density Mapping
- **Grid-based Analysis**: Divide frames into regions for localized motion analysis
- **Heat Map Generation**: Create motion density visualizations
- **Spatial Distribution**: Analyze motion patterns across different frame regions

### 🎯 Pattern Recognition
- **Motion Spikes**: Detect sudden increases in motion activity
- **Sustained Motion**: Identify periods of consistent motion
- **Directional Patterns**: Recognize consistent movement directions
- **Oscillation Detection**: Find repetitive motion patterns

### 📊 Engagement Scoring
- **Multi-factor Analysis**: Combine motion, camera movement, density, and patterns
- **Weighted Scoring**: Configurable weights for different engagement factors
- **Temporal Smoothing**: Smooth engagement scores over time for stability

## Architecture

### System Structure
```
system_09_scene_motion/
├── main_engine.py          # Core implementation
├── system_config.yaml      # Configuration parameters
├── requirements.txt        # Dependencies
├── __init__.py             # Module initialization
└── README.md              # This documentation
```

### Key Components

#### SceneMotionEngine Class
- **Inherits from**: `BaseAISystem` (Auriel AI standard)
- **System ID**: `09`
- **Primary Method**: `process_request(video_path)`
- **Health Check**: Built-in system monitoring

#### OpticalFlowTracker Class
- **Feature Detection**: Good features to track identification
- **Flow Calculation**: Lucas-Kanade optical flow implementation
- **Track Management**: Feature point lifecycle management

#### Data Models
- **MotionPoint**: Individual motion vectors with velocity and direction
- **CameraMovement**: Camera motion parameters and classification
- **MotionDensity**: Regional motion analysis results
- **MotionPattern**: Detected temporal motion patterns
- **Frame/VideoMotionAnalysis**: Complete analysis results

## Usage

### Basic Usage

```python
from src.backend.systems.system_09_scene_motion.main_engine import SceneMotionEngine

# Initialize the engine
engine = SceneMotionEngine()

# Process a video file
result = engine.process_request("path/to/video.mp4")

# Access results
motion_score = result['engagement_metrics']['average_engagement']
camera_movement = result['camera_movement_summary']['dominant_movement']
patterns = result['detected_patterns']
```

### Advanced Configuration

```python
# Custom configuration
config = {
    'optical_flow': {
        'max_features': 150,
        'quality_level': 0.4
    },
    'camera_motion': {
        'pan_threshold': 3.0,
        'zoom_threshold': 0.15
    },
    'performance': {
        'sample_rate': 3,
        'max_frames': 800
    }
}

engine = SceneMotionEngine(config)
result = engine.process_request({
    'video_path': 'video.mp4',
    'config': config
})
```

### Legacy Compatibility

```python
from src.backend.systems.system_09_scene_motion.main_engine import analyze_scene_motion

# Direct function call (legacy compatibility)
result = analyze_scene_motion("video.mp4")
```

## Configuration

### Optical Flow Settings
```yaml
optical_flow:
  max_features: 100        # Maximum features to track
  quality_level: 0.3       # Corner detection quality
  min_distance: 7          # Minimum distance between features
  window_size: 15          # Lucas-Kanade search window
```

### Camera Motion Thresholds
```yaml
camera_motion:
  pan_threshold: 2.0       # Pixels for pan detection
  tilt_threshold: 2.0      # Pixels for tilt detection
  zoom_threshold: 0.1      # Scale change for zoom
  rotation_threshold: 1.0  # Degrees for rotation
```

### Performance Optimization
```yaml
performance:
  sample_rate: 5           # Process every Nth frame
  max_frames: 600          # Maximum frames to process
  target_fps: 3.0          # Target processing speed
```

### Engagement Scoring Weights
```yaml
engagement_scoring:
  motion_weight: 0.4              # Overall motion activity
  camera_movement_weight: 0.3     # Camera movement factor
  density_weight: 0.2             # Motion distribution
  pattern_weight: 0.1             # Pattern complexity
```

## Output Format

### Main Result Structure
```python
{
    'video_path': str,                    # Input video path
    'total_frames': int,                  # Total frames in video
    'processed_frames': int,              # Frames actually processed
    'frame_analyses': List[FrameAnalysis], # Per-frame analysis
    'detected_patterns': List[Pattern],   # Motion patterns found
    'motion_timeline': List[TimelinePoint], # Temporal motion data
    'camera_movement_summary': Dict,      # Camera movement summary
    'engagement_metrics': Dict,           # Overall engagement scores
    'processing_stats': Dict              # Performance statistics
}
```

### Frame Analysis Structure
```python
{
    'frame_index': int,                   # Frame number
    'timestamp': float,                   # Time in seconds
    'motion_points_count': int,           # Number of motion points
    'motion_points': List[MotionPoint],   # Motion vectors (limited)
    'camera_movement': CameraMovement,    # Camera motion data
    'motion_density_map': List[Density],  # Regional motion analysis
    'overall_motion_score': float,        # Frame motion score (0-1)
    'engagement_score': float             # Frame engagement score (0-1)
}
```

### Pattern Detection
```python
{
    'pattern_type': str,        # 'spike', 'sustained', 'directional'
    'start_time': float,        # Pattern start time
    'end_time': float,          # Pattern end time
    'duration': float,          # Pattern duration
    'intensity': float,         # Pattern intensity (0-1)
    'direction': float,         # Direction in degrees (if applicable)
    'confidence': float         # Detection confidence (0-1)
}
```

## Performance

### Benchmarks
- **Target Processing Speed**: >3 FPS for 1080p video
- **Memory Usage**: <1GB for 10-minute videos
- **Feature Tracking Success**: >80% success rate
- **Motion Vector Accuracy**: >85% tracking accuracy

### Optimization Features
- **Frame Sampling**: Process every Nth frame for performance
- **Memory Management**: Automatic garbage collection
- **Feature Refresh**: Automatic feature redetection when needed
- **GPU Support**: Optional GPU acceleration (future enhancement)

## Integration

### Auto-Registration
The system automatically registers with the Auriel AI system registry when the server starts. No manual registration required.

### System Dependencies
- **OpenCV**: Computer vision operations
- **NumPy**: Numerical computations
- **SciPy**: Scientific computing (optional)
- **PyYAML**: Configuration parsing

### Health Monitoring
```python
# Check system health
health = engine.health_check()
print(f"System Status: {health['health_status']}")
print(f"Dependencies: {health['dependencies']}")
print(f"Optical Flow Success Rate: {health['optical_flow_success_rate']}")
```

## Testing

### Validation Script
```bash
# Run basic validation
python validate_system_09.py

# Run comprehensive tests
python test_system_09_scene_motion.py
```

### Test Coverage
- ✅ System initialization and configuration
- ✅ Optical flow tracking functionality
- ✅ Camera movement detection
- ✅ Motion density mapping
- ✅ Pattern recognition algorithms
- ✅ Engagement scoring calculation
- ✅ Performance benchmarking
- ✅ Error handling and fallbacks
- ✅ Integration compatibility

## Differences from System 03

| Feature | System 03 (Motion Tracking) | System 09 (Scene Motion Intelligence) |
|---------|----------------------------|-------------------------------------|
| **Focus** | Individual object tracking | Scene-level motion analysis |
| **Method** | Background subtraction | Optical flow analysis |
| **Output** | Object trajectories | Motion patterns & camera movement |
| **Use Case** | Object counting, tracking | Content engagement, scene analysis |
| **Data** | Bounding boxes, trajectories | Motion vectors, density maps |

## Troubleshooting

### Common Issues

**Low Feature Detection**
- Increase `quality_level` in optical flow config
- Decrease `min_distance` between features
- Check video has sufficient texture/contrast

**Poor Tracking Performance**
- Reduce `sample_rate` for more frequent processing
- Increase `max_features` for better coverage
- Check video quality and motion speed

**High Memory Usage**
- Reduce `max_frames` processing limit
- Increase `sample_rate` to skip more frames
- Enable garbage collection more frequently

**Inaccurate Camera Movement**
- Adjust movement thresholds in config
- Check homography calculation parameters
- Verify sufficient feature points for analysis

### Debug Mode
```python
# Enable debug logging
config = {
    'logging': {
        'level': 'DEBUG',
        'debug_enabled': True
    }
}

engine = SceneMotionEngine(config)
```

## Future Enhancements

### Planned Features
- **GPU Acceleration**: CUDA support for faster processing
- **3D Motion Analysis**: Depth-based motion understanding
- **Machine Learning Integration**: Learned motion pattern recognition
- **Real-time Streaming**: Live video analysis capabilities
- **Advanced Visualization**: Interactive motion heat maps

### Performance Improvements
- **Multi-threading**: Parallel frame processing
- **Memory Optimization**: Reduced memory footprint
- **Algorithm Optimization**: Faster optical flow implementation
- **Adaptive Processing**: Dynamic quality adjustment

## Support

### Documentation
- Configuration reference in `system_config.yaml`
- Code documentation in source files
- Test examples in validation scripts

### Integration Support
- Compatible with Auriel AI system registry
- Standard BaseAISystem interface
- Health monitoring and metrics
- Error reporting and logging

---

**System 09: Scene Motion Intelligence Engine** - Part of the Auriel AI 52-System Architecture
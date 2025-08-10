# Scene Detection Engine (System 01)

## System Overview

The Scene Detection Engine is the first of 52 AI systems in the Auriel AI platform, providing automatic scene boundary detection using advanced histogram correlation analysis combined with motion detection and adaptive thresholding.

### Key Capabilities
- **Automatic Scene Boundary Detection**: Identifies scene changes using multiple detection algorithms
- **Adaptive Thresholding**: Dynamically adjusts detection sensitivity based on video content
- **Multi-Algorithm Approach**: Combines histogram, motion, edge, and color analysis
- **Fallback Processing**: Ensures results even when primary algorithms fail
- **Real-time Monitoring**: Prometheus metrics for performance tracking

### Status
- **Version**: 1.0.0
- **System ID**: 01
- **Status**: Production-ready
- **GPU Required**: No
- **Processing Speed**: ~60 seconds of video per minute

## Technical Architecture

### Detection Algorithms

#### Primary Algorithm: Histogram Correlation
- Uses RGB histogram analysis with configurable bins (default: 16)
- Calculates frame-to-frame correlation using OpenCV's HISTCMP_CORREL
- Threshold-based scene change detection (default: 0.7)
- Adaptive threshold adjustment based on content analysis

#### Secondary Algorithms
1. **Motion Detection**
   - Optical flow analysis using Farneback algorithm
   - Detects sudden motion changes indicating scene transitions
   - Configurable motion threshold (default: 0.3)

2. **Color Analysis**
   - LAB color space variance tracking
   - Identifies significant color palette changes

3. **Edge Detection** (Optional)
   - Canny edge detection for structural changes
   - More computationally intensive, disabled by default

### Fallback Method
- Time-based segmentation (30-second intervals)
- Ensures output even with corrupted or problematic videos
- Lower confidence scores (0.5) to indicate fallback usage

### Performance Optimizations
- **Frame Skipping**: Process every Nth frame for faster processing
- **Multithreading**: Parallel processing with configurable worker threads
- **Batch Processing**: Process multiple frames in batches
- **Memory Management**: Streaming processing to handle large videos

## API Specifications

### Process Video Endpoint
```http
POST /api/v1/ai/systems/01/process
Content-Type: application/json

{
  "video_id": "uuid-string",
  "video_path": "/path/to/video.mp4",
  "metadata": {
    "duration": 120.5,
    "fps": 30,
    "resolution": "1920x1080"
  },
  "options": {
    "use_motion_detection": true,
    "adaptive_threshold": true,
    "min_scene_length": 2.0
  }
}
```

### Response Format
```json
{
  "system_id": "01",
  "system_name": "Scene Detection Engine",
  "video_path": "/path/to/video.mp4",
  "video_properties": {
    "width": 1920,
    "height": 1080,
    "fps": 30,
    "total_frames": 3600,
    "duration": 120.0
  },
  "total_scenes": 8,
  "scenes": [
    {
      "scene_id": 1,
      "start_time": 0.0,
      "end_time": 15.2,
      "duration": 15.2,
      "start_frame": 0,
      "end_frame": 456,
      "confidence": 0.85,
      "avg_confidence": 0.82,
      "detection_method": "histogram",
      "metadata": {
        "motion_score": 0.12,
        "color_variance": 45.3,
        "edge_difference": 0.0
      }
    }
  ],
  "processing_time": 45.2,
  "processing_method": "primary",
  "adaptive_threshold_used": true,
  "final_threshold": 0.72,
  "timestamp": "2025-01-10T10:30:00Z"
}
```

### Health Check Endpoint
```http
GET /api/v1/ai/systems/01/health

Response:
{
  "status": "ready",
  "system_id": "01",
  "system_name": "Scene Detection Engine",
  "version": "1.0.0",
  "dependencies": {
    "opencv": true,
    "opencv_version": "4.8.1",
    "numpy": true,
    "numpy_version": "1.24.3",
    "sklearn": true,
    "sklearn_version": "1.3.0"
  },
  "gpu_available": false,
  "config_loaded": true,
  "processing_stats": {
    "total_videos_processed": 156,
    "total_scenes_detected": 1248,
    "average_processing_time": 42.3,
    "last_processing_time": 38.5
  },
  "adaptive_threshold": {
    "enabled": true,
    "current_value": 0.72,
    "history_size": 100
  },
  "features": {
    "motion_detection": true,
    "edge_detection": false,
    "color_analysis": true,
    "multithread": true
  }
}
```

### Configuration Update Endpoint
```http
PUT /api/v1/ai/systems/01/config
Content-Type: application/json

{
  "processing": {
    "threshold": 0.65,
    "min_scene_length": 3.0,
    "use_edge_detection": true
  }
}
```

## Performance Metrics

### Target Performance
- **Processing Speed**: 60 seconds of video content per minute
- **Accuracy**: >85% scene boundary detection accuracy
- **Memory Usage**: <512MB peak memory consumption
- **False Positive Rate**: <10% for scenes >2 seconds duration
- **CPU Usage**: <50% on standard hardware

### Actual Performance (Benchmarks)
| Video Resolution | FPS | Processing Speed | Memory Usage | CPU Usage |
|-----------------|-----|------------------|--------------|-----------|
| 480p | 30 | 72 sec/min | 280 MB | 35% |
| 720p | 30 | 65 sec/min | 380 MB | 42% |
| 1080p | 30 | 58 sec/min | 450 MB | 48% |
| 4K | 30 | 45 sec/min | 510 MB | 55% |

## Prometheus Metrics

### Key Metrics
- `scene_detection_processing_seconds`: Processing time histogram
- `scene_detection_scenes_total`: Total scenes detected counter
- `scene_detection_videos_processed_total`: Videos processed by status
- `scene_detection_fps`: Current processing frame rate
- `scene_detection_confidence`: Scene confidence score distribution
- `scene_detection_adaptive_threshold`: Current adaptive threshold value
- `scene_detection_memory_mb`: Memory usage in MB
- `scene_detection_cpu_percent`: CPU usage percentage
- `scene_detection_health_status`: System health (1=healthy, 0=unhealthy)

### Grafana Dashboard
Import the dashboard from `monitoring/grafana/scene-detection-dashboard.json`

## Integration Points

### Input Sources
- Video upload service
- Storage service (S3, local filesystem)
- Video streaming service
- Batch processing queue

### Output Consumers
- System 02: Motion Tracking Engine
- System 03: Object Detection System
- System 10: Clip Generation Engine
- Video editing interface
- Analytics dashboard

### Event Notifications
WebSocket events emitted:
- `scene_detection_started`
- `scene_detection_progress`
- `scene_detection_completed`
- `scene_detection_failed`

## Testing

### Unit Tests
```bash
python -m pytest tests/test_scene_detection.py -v
```

### Integration Tests
```bash
# Test with sample video
python test_ai_system.py --system=01 --test-video="sample_video.mp4"

# Test health check
curl http://localhost:7777/api/v1/ai/systems/01/health

# Test processing
curl -X POST http://localhost:7777/api/v1/ai/systems/01/process \
  -H "Content-Type: application/json" \
  -d '{"video_id": "test_001", "video_path": "test_video.mp4"}'
```

### Performance Tests
```bash
# Load test with multiple videos
python performance_test.py --system=01 --videos=10 --concurrent=3
```

## Configuration

### Environment Variables
- `SYSTEM_ID`: System identifier (default: "01")
- `LOG_LEVEL`: Logging level (default: "INFO")
- `MAX_WORKERS`: Maximum worker threads (default: 4)
- `METRICS_PORT`: Prometheus metrics port (default: 8001)

### Configuration File
See `config.yaml` for full configuration options.

## Deployment

### Docker
```bash
# Build image
docker build -t auriel/scene-detection:latest .

# Run container
docker run -p 8000:8000 -p 8001:8001 auriel/scene-detection:latest
```

### Kubernetes
```bash
# Apply deployment
kubectl apply -f deployment.yaml

# Check status
kubectl get pods -l app=scene-detection
kubectl get svc scene-detection-service
```

### Docker Compose
```yaml
services:
  scene-detection:
    image: auriel/scene-detection:latest
    ports:
      - "8000:8000"
      - "8001:8001"
    volumes:
      - ./config.yaml:/app/config/config.yaml
      - /tmp/videos:/tmp/videos
    environment:
      - LOG_LEVEL=INFO
      - MAX_WORKERS=4
```

## Troubleshooting

### Common Issues

1. **High Memory Usage**
   - Reduce `histogram_bins` in config
   - Increase `frame_skip` value
   - Disable edge detection

2. **Slow Processing**
   - Enable multithreading
   - Increase `max_workers`
   - Use frame skipping

3. **Poor Detection Accuracy**
   - Enable adaptive thresholding
   - Adjust base threshold value
   - Enable motion detection

4. **OpenCV Import Error**
   - Install system dependencies: `apt-get install libgl1-mesa-glx`
   - Reinstall opencv-python

## Development

### Local Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Run tests
pytest tests/

# Start development server
python -m src.backend.agents.ai_ml.video_analysis.scene_detection.scene_detection_engine
```

### Contributing
1. Create feature branch
2. Write tests for new features
3. Update documentation
4. Submit pull request

## License
Proprietary - Auriel AI © 2025
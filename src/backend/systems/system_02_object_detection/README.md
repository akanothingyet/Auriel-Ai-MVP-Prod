# System 2: Object Detection Engine

## Overview

System 2 is Auriel AI's advanced object detection engine that provides real-time, accurate object identification in video content using state-of-the-art YOLOv8 models. Built on the new modular architecture, it offers high performance, scalability, and comprehensive monitoring capabilities.

## Features

### Core Capabilities
- **YOLOv8 Integration**: Latest YOLO models for superior accuracy and speed
- **Real-time Processing**: Optimized for video streams and batch processing
- **GPU Acceleration**: CUDA support with automatic CPU fallback
- **Multi-class Detection**: 80 COCO classes with configurable filtering
- **Confidence Scoring**: Adjustable confidence thresholds for quality control
- **Batch Processing**: Efficient handling of multiple video files
- **Legacy Compatibility**: Seamless integration with existing orchestrator

### Advanced Features
- **Fallback System**: Cascade classifier fallback when YOLO unavailable
- **Performance Optimization**: Frame skipping, resolution limiting, memory management
- **Health Monitoring**: Comprehensive system health checks and metrics
- **Error Handling**: Robust error handling with detailed logging
- **Configuration Management**: Flexible YAML-based configuration
- **Monitoring Dashboard**: Real-time performance and resource monitoring

## Architecture

```
System 2: Object Detection Engine
├── main_engine.py          # Core detection engine
├── models.py               # Data models and schemas  
├── monitoring.py           # Performance monitoring
├── system_config.yaml      # Configuration file
├── __init__.py            # Module initialization
└── README.md              # This documentation
```

### Core Components

#### ObjectDetectionEngine
Main processing engine that inherits from `BaseAIEngine` and implements:
- Model loading (YOLO + fallback)
- Video processing pipeline
- Result formatting and validation
- Health checks and monitoring

#### Data Models
- `DetectionResult`: Single frame detection results
- `VideoDetectionResult`: Complete video processing results
- `DetectedObject`: Individual object detection with bounding box
- `BoundingBox`: Normalized bounding box coordinates
- `DetectionConfig`: Processing configuration parameters
- `ModelInfo`: Model metadata and status

#### Monitoring System
- Real-time performance metrics
- Resource usage tracking (CPU, Memory, GPU)
- Alert system for anomalies
- Historical data storage
- Performance recommendations

## Installation

### Prerequisites
```bash
# Core dependencies (included in requirements.txt)
pip install ultralytics>=8.0.0    # YOLOv8 models
pip install torch>=2.0.0          # PyTorch
pip install torchvision>=0.15.0   # Vision utilities
pip install opencv-python>=4.8.0  # Computer vision
pip install numpy>=1.24.0         # Numerical computing
pip install pyyaml>=6.0           # Configuration parsing
```

### GPU Support (Optional)
```bash
# For NVIDIA GPU acceleration
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### System Requirements
- **Minimum**: 4GB RAM, 2GB disk space
- **Recommended**: 8GB RAM, NVIDIA GPU with 4GB VRAM
- **GPU**: CUDA 11.8+ for GPU acceleration
- **Python**: 3.8+

## Configuration

### System Configuration (`system_config.yaml`)

```yaml
# Core system information
system_id: '02'
name: 'Object Detection Engine'
version: '2.0.0'
description: 'Real-time object detection using YOLOv8'
system_type: 'video_analysis'
priority: 2

# Processing parameters
processing:
  confidence_threshold: 0.25      # Minimum confidence for detections
  iou_threshold: 0.45            # Intersection over Union threshold
  max_detections: 300            # Maximum objects per frame
  batch_size: 1                  # Processing batch size
  timeout: 600                   # Processing timeout (seconds)

# Model configuration
models:
  primary:
    name: 'yolov8n.pt'          # YOLOv8 nano model (fastest)
    type: 'yolo'
    source: 'ultralytics'
  
  fallback:
    name: 'yolov8s.pt'          # YOLOv8 small model (more accurate)
    type: 'yolo'
    source: 'ultralytics'

# Performance optimization
performance:
  enable_gpu: true               # Use GPU if available
  target_fps: 3                  # Process every 3rd frame at 30fps
  max_frames_to_process: 200     # Limit for long videos
  input_resolution_limit: 640    # Max input resolution
  inference_timeout_seconds: 30   # Single inference timeout

# COCO Classes (80 standard object classes)
classes:
  0: 'person'
  1: 'bicycle'
  2: 'car'
  # ... (full list in system_config.yaml)
```

### Runtime Configuration

```python
# Custom configuration example
config = {
    'processing': {
        'confidence_threshold': 0.5,    # Higher confidence
        'max_detections': 100,          # Fewer objects
        'target_classes': ['person', 'car', 'bike']  # Specific classes only
    },
    'performance': {
        'enable_gpu': True,
        'max_frames_to_process': 50     # Process fewer frames
    }
}

engine = ObjectDetectionEngine(config=config)
```

## Usage

### Basic Usage

```python
import asyncio
from systems.system_02_object_detection.main_engine import ObjectDetectionEngine

async def detect_objects():
    # Initialize engine
    engine = ObjectDetectionEngine()
    await engine.initialize()
    
    # Process video
    result = await engine.process_with_monitoring('path/to/video.mp4')
    
    if result.success:
        video_data = result.data
        print(f"Processed {video_data['processed_frames']} frames")
        print(f"Found {video_data['total_detections']} objects")
        print(f"Unique objects: {video_data['unique_objects']}")
    else:
        print(f"Processing failed: {result.error}")

# Run detection
asyncio.run(detect_objects())
```

### Advanced Usage with Configuration

```python
import asyncio
from systems.system_02_object_detection.main_engine import ObjectDetectionEngine

async def advanced_detection():
    # Custom configuration
    config = {
        'processing': {
            'confidence_threshold': 0.4,
            'target_classes': ['person', 'car', 'truck', 'bus'],  # Vehicle detection
            'exclude_classes': ['bird', 'cat', 'dog']  # Exclude animals
        },
        'performance': {
            'target_fps': 2,  # Process every 15th frame at 30fps
            'max_frames_to_process': 100
        }
    }
    
    # Initialize with config
    engine = ObjectDetectionEngine(config=config)
    await engine.initialize()
    
    # Check health
    is_healthy = await engine.health_check()
    print(f"Engine health: {'✓' if is_healthy else '✗'}")
    
    # Process with detailed input
    input_data = {
        'video_path': 'path/to/video.mp4',
        'confidence_threshold': 0.3,  # Override config
        'save_visualizations': True,
        'output_format': 'json'
    }
    
    result = await engine.process_with_monitoring(input_data)
    
    if result.success:
        # Access detailed results
        for frame_result in result.data['frame_results']:
            frame_idx = frame_result['frame_index']
            timestamp = frame_result['timestamp']
            objects = frame_result['detected_objects']
            
            print(f"Frame {frame_idx} ({timestamp:.2f}s): {len(objects)} objects")
            
            for obj in objects:
                print(f"  - {obj['class_name']}: {obj['confidence']:.3f}")

asyncio.run(advanced_detection())
```

### Legacy Compatibility

```python
# Use legacy interface (for existing orchestrator)
from systems.system_02_object_detection.main_engine import process_video

result = process_video('path/to/video.mp4', metadata={'source': 'upload'})

print(f"System: {result['system_name']}")
print(f"Detections: {result['total_detections']}")
print(f"Processing time: {result['processing_time']:.2f}s")

# Access detection data
for detection in result['detections'][:5]:  # First 5 detections
    print(f"Frame {detection['frame']}: {detection['class_name']} "
          f"({detection['confidence']:.3f}) at {detection['bbox']}")
```

### Monitoring and Health Checks

```python
from systems.system_02_object_detection.monitoring import get_monitor, start_monitoring

# Start monitoring system
start_monitoring()

# Get dashboard data
dashboard = get_monitor().get_dashboard_data()

print(f"System Status: {dashboard['system_info']['status']}")
print(f"Success Rate: {dashboard['detection_metrics']['success_rate']}%")
print(f"Average Processing Time: {dashboard['detection_metrics']['avg_processing_time']}s")
print(f"GPU Usage: {dashboard['system_resources']['gpu_usage']}%")

# Check for active alerts
if dashboard['alerts']['active_alerts']:
    print("Active Alerts:")
    for alert in dashboard['alerts']['active_alerts']:
        print(f"  - {alert['severity'].upper()}: {alert['message']}")
```

## API Reference

### ObjectDetectionEngine

#### Constructor
```python
ObjectDetectionEngine(config: Optional[Dict[str, Any]] = None)
```

#### Methods

##### `async initialize() -> bool`
Initialize the engine and load models.

**Returns**: `True` if successful, `False` otherwise

##### `async process(input_data: Any, **kwargs) -> ProcessingResult`
Process input data through object detection.

**Parameters**:
- `input_data`: Video path (string) or configuration dictionary
- `kwargs`: Additional processing parameters

**Returns**: `ProcessingResult` with detection data

##### `async process_with_monitoring(input_data: Any, **kwargs) -> ProcessingResult`
Process with comprehensive monitoring and error handling.

**Parameters**: Same as `process()`

**Returns**: `ProcessingResult` with monitoring metadata

##### `async health_check() -> bool`
Perform system health check.

**Returns**: `True` if healthy, `False` otherwise

##### `get_status() -> Dict[str, Any]`
Get current system status.

**Returns**: Status dictionary with engine state

##### `get_system_info() -> Dict[str, Any]`
Get comprehensive system information.

**Returns**: System information dictionary

### Data Models

#### ProcessingResult
```python
@dataclass
class ProcessingResult:
    success: bool                           # Processing success flag
    data: Optional[Any] = None             # Result data
    error: Optional[str] = None            # Error message if failed
    processing_time: Optional[float] = None # Processing duration
    metadata: Optional[Dict[str, Any]] = None # Additional metadata
```

#### DetectedObject
```python
@dataclass
class DetectedObject:
    class_id: int                    # COCO class ID
    class_name: str                  # Human-readable class name
    confidence: float                # Detection confidence (0-1)
    bounding_box: BoundingBox        # Normalized bounding box
    tracking_id: Optional[int] = None # Tracking ID (if enabled)
    attributes: Dict[str, Any]       # Additional attributes
```

#### BoundingBox
```python
@dataclass
class BoundingBox:
    x: float      # Top-left x coordinate (0-1)
    y: float      # Top-left y coordinate (0-1) 
    width: float  # Box width (0-1)
    height: float # Box height (0-1)
```

## Performance Optimization

### Model Selection
- **yolov8n.pt**: Fastest, lowest accuracy (default)
- **yolov8s.pt**: Balanced speed/accuracy 
- **yolov8m.pt**: Higher accuracy, slower
- **yolov8l.pt**: Best accuracy, slowest

### Processing Optimization
```python
# High-speed configuration
speed_config = {
    'performance': {
        'target_fps': 5,           # Process every 5th frame
        'input_resolution_limit': 416,  # Lower resolution
        'max_frames_to_process': 50,    # Fewer frames
        'enable_half_precision': True   # FP16 inference
    },
    'processing': {
        'confidence_threshold': 0.5,    # Higher confidence
        'max_detections': 50            # Fewer detections
    }
}

# High-accuracy configuration  
accuracy_config = {
    'models': {
        'primary': {'name': 'yolov8l.pt'}  # Larger model
    },
    'processing': {
        'confidence_threshold': 0.1,        # Lower threshold
        'max_detections': 500              # More detections
    },
    'performance': {
        'target_fps': 1,                   # Process every frame
        'input_resolution_limit': 1280     # Higher resolution
    }
}
```

### GPU Optimization
```python
# Check GPU availability
import torch
print(f"CUDA Available: {torch.cuda.is_available()}")
print(f"GPU Count: {torch.cuda.device_count()}")

# Monitor GPU usage
from systems.system_02_object_detection.monitoring import get_monitor
dashboard = get_monitor().get_dashboard_data()
print(f"GPU Usage: {dashboard['system_resources']['gpu_usage']}%")
print(f"GPU Memory: {dashboard['system_resources']['gpu_memory_usage_mb']}MB")
```

## Troubleshooting

### Common Issues

#### 1. Model Loading Failures
```bash
# Error: "No module named 'ultralytics'"
pip install ultralytics>=8.0.0

# Error: "CUDA out of memory"
# Reduce batch size or input resolution
config = {
    'performance': {
        'input_resolution_limit': 416,  # Lower resolution
        'max_frames_to_process': 50     # Process fewer frames
    }
}
```

#### 2. Poor Detection Quality
```python
# Adjust confidence threshold
config = {
    'processing': {
        'confidence_threshold': 0.1,  # Lower threshold = more detections
        'iou_threshold': 0.3          # Lower IoU = less overlap filtering
    }
}

# Use larger model
config = {
    'models': {
        'primary': {'name': 'yolov8m.pt'}  # Medium model (more accurate)
    }
}
```

#### 3. Slow Processing
```python
# Optimize for speed
config = {
    'performance': {
        'target_fps': 10,             # Skip more frames
        'input_resolution_limit': 320, # Lower resolution
        'enable_half_precision': True  # FP16 inference
    }
}
```

#### 4. Memory Issues
```python
# Reduce memory usage
config = {
    'performance': {
        'max_frames_to_process': 30,      # Fewer frames
        'clear_cache_interval': 10,       # Clear cache more often
        'max_memory_usage_mb': 1024       # 1GB limit
    }
}
```

### Debug Mode
```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Enable detailed logging
engine = ObjectDetectionEngine()
# Debug information will be logged during processing
```

### Health Diagnostics
```python
# Run comprehensive health check
engine = ObjectDetectionEngine()
await engine.initialize()

health_status = await engine.health_check()
system_info = engine.get_system_info()

print("System Health Report:")
print(f"Overall Health: {'✓' if health_status else '✗'}")
print(f"Model Loaded: {'✓' if system_info['model_info'] else '✗'}")
print(f"GPU Available: {'✓' if system_info['gpu_available'] else '✗'}")
print("Dependencies:", system_info['dependencies'])
```

## Integration

### With Legacy Orchestrator
```python
# The system provides automatic legacy compatibility
from systems.system_02_object_detection.main_engine import process_video

# This function maintains the old interface
result = process_video(video_path, metadata)
# Returns data in legacy format expected by existing orchestrator
```

### With New Architecture
```python
# The system automatically registers with the new modular architecture
from core.ai_system_registry import get_registry

registry = get_registry()
await registry.discover_systems()  # Finds System 2 automatically

# Load and use through registry
success = await registry.load_system('02')
system_02 = registry.get_system('02')
```

### With Monitoring
```python
from systems.system_02_object_detection.monitoring import start_monitoring, record_detection

# Start system monitoring
start_monitoring()

# Processing automatically records metrics
engine = ObjectDetectionEngine()
result = await engine.process_with_monitoring(video_path)

# Manual metric recording
record_detection(
    success=True,
    processing_time=2.5,
    objects_detected=15,
    frames_processed=100,
    confidence_scores=[0.8, 0.9, 0.7, 0.85]
)
```

## Testing

### Run Comprehensive Tests
```bash
# Run the complete test suite
python test_system_02_comprehensive.py
```

### Unit Testing
```python
import asyncio
from systems.system_02_object_detection.main_engine import ObjectDetectionEngine

async def test_initialization():
    engine = ObjectDetectionEngine()
    success = await engine.initialize()
    assert success, "Engine initialization failed"
    
    health = await engine.health_check()
    assert health, "Engine health check failed"
    
    print("✓ Basic tests passed")

asyncio.run(test_initialization())
```

### Performance Testing
```python
import time
import asyncio
from systems.system_02_object_detection.main_engine import ObjectDetectionEngine

async def performance_test():
    engine = ObjectDetectionEngine()
    await engine.initialize()
    
    # Test with sample video
    start_time = time.time()
    result = await engine.process_with_monitoring('test_video.mp4')
    processing_time = time.time() - start_time
    
    print(f"Processing time: {processing_time:.2f}s")
    print(f"Success: {result.success}")
    if result.success:
        print(f"Objects detected: {result.data['total_detections']}")

asyncio.run(performance_test())
```

## Maintenance

### Regular Health Checks
```python
# Set up automated health monitoring
from systems.system_02_object_detection.monitoring import System02Monitor

monitor = System02Monitor(
    collection_interval=60.0,  # Check every minute
    enable_alerts=True
)

monitor.start_monitoring()

# Check health periodically
async def periodic_health_check():
    while True:
        dashboard = monitor.get_dashboard_data()
        if dashboard['system_info']['status'] != 'healthy':
            print("⚠️ System requires attention!")
            # Trigger maintenance actions
        
        await asyncio.sleep(300)  # Check every 5 minutes
```

### Log Monitoring
```bash
# Monitor system logs
tail -f logs/system_02_object_detection.log | grep -E "(ERROR|WARN)"
```

### Performance Tuning
```python
# Analyze performance metrics
from systems.system_02_object_detection.monitoring import get_monitor

monitor = get_monitor()
dashboard = monitor.get_dashboard_data()

# Check recommendations
for rec in dashboard['recommendations']:
    print(f"{rec['priority'].upper()}: {rec['message']}")
```

## Changelog

### Version 2.0.0 (Current)
- ✅ Complete rewrite for new modular architecture
- ✅ YOLOv8 integration with GPU acceleration  
- ✅ Comprehensive monitoring and metrics
- ✅ Legacy compatibility maintained
- ✅ Production-ready performance optimizations
- ✅ Robust error handling and health checks
- ✅ Configurable detection parameters
- ✅ Fallback system for reliability

### Version 1.x (Legacy)
- Basic object detection with YOLO
- Limited configuration options
- No comprehensive monitoring
- Orchestrator-specific integration

## Support

For issues, questions, or contributions:

1. **Check the troubleshooting section** for common issues
2. **Run the test suite** to validate your setup
3. **Check system logs** for detailed error information
4. **Monitor dashboard** for performance insights
5. **Review configuration** for optimization opportunities

## License

This system is part of the Auriel AI platform and follows the project's licensing terms.
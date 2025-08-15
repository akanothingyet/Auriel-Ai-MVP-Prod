"""
Object Detection Engine (System 02) - New Modular Architecture
===============================================================

Migrated to use the BaseAIEngine architecture with standardized interfaces,
monitoring, and error handling while maintaining full compatibility with
the existing functionality.
"""

import cv2
import numpy as np
import logging
import torch
import time
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
import yaml

# Import base engine and models
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult
try:
    from .models import DetectionResult, DetectedObject, BoundingBox, VideoDetectionResult, DetectionConfig, ModelInfo
except ImportError:
    # Fallback for direct execution - add current directory to path
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from models import DetectionResult, DetectedObject, BoundingBox, VideoDetectionResult, DetectionConfig, ModelInfo

logger = logging.getLogger(__name__)

class ObjectDetectionEngine(BaseAIEngine):
    """
    System 02: Object Detection and Recognition Engine
    
    Provides real-time object detection using YOLOv8 with multi-class detection,
    confidence scoring, bounding box tracking, and GPU acceleration.
    
    Features:
    - YOLOv8 model integration
    - GPU acceleration with CPU fallback
    - Configurable confidence thresholds
    - Batch processing support
    - Real-time performance monitoring
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Object Detection Engine
        
        Args:
            config: Optional configuration dictionary
        """
        # Load system configuration
        config_path = Path(__file__).parent / 'system_config.yaml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                system_config = yaml.safe_load(f)
        else:
            system_config = {}
        
        # Merge with provided config
        if config:
            system_config.update(config)
        
        # Initialize base engine
        super().__init__(
            engine_name="Object Detection Engine",
            config=system_config,
            enable_metrics=True
        )
        
        # System identification
        self.system_id = "02"
        self.system_name = "Object Detection Engine"
        self.version = "2.0.0"
        self.system_type = "video_analysis"
        
        # Detection parameters
        self.confidence_threshold = self.get_config('processing.confidence_threshold', 0.25)
        self.iou_threshold = self.get_config('processing.iou_threshold', 0.45)
        self.max_detections = self.get_config('processing.max_detections', 300)
        
        # Model information
        self.model_info = None
        self.yolo_model = None
        self.fallback_cascade = None
        
        # Performance settings
        self.performance_config = self.get_config('performance', {})
        
        # Class labels (COCO dataset)
        self.class_labels = self.get_config('classes', {})
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
    
    async def _load_model(self) -> bool:
        """Load the YOLO model and initialize fallback systems"""
        try:
            # Load primary YOLO model
            primary_model = self.get_config('models.primary.name', 'yolov8n.pt')
            
            # Dynamic import to avoid issues if ultralytics is not available
            try:
                from ultralytics import YOLO
                self.yolo_model = YOLO(primary_model)
                
                # Move to GPU if available and configured
                if torch.cuda.is_available() and self.get_config('performance.enable_gpu', True):
                    self.yolo_model.to('cuda')
                    device = 'cuda'
                    logger.info("YOLO model loaded on GPU")
                else:
                    device = 'cpu'
                    logger.info("YOLO model loaded on CPU")
                
                # Create model info
                self.model_info = ModelInfo(
                    name=primary_model,
                    type='yolo',
                    version='8',
                    device=device,
                    classes=list(self.class_labels.values()) if self.class_labels else [],
                    is_loaded=True
                )
                
                # Set this as the primary model
                self.model = self.yolo_model
                
            except ImportError as e:
                logger.warning(f"Ultralytics not available, using fallback: {e}")
                return await self._load_fallback_model()
            
            # Load fallback cascade classifier
            try:
                cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
                self.fallback_cascade = cv2.CascadeClassifier(cascade_path)
                logger.info("Fallback cascade classifier loaded")
            except Exception as e:
                logger.warning(f"Could not load fallback classifier: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            return False
    
    async def _load_fallback_model(self) -> bool:
        """Load fallback detection model"""
        try:
            # Use OpenCV cascade as fallback
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.fallback_cascade = cv2.CascadeClassifier(cascade_path)
            
            if self.fallback_cascade.empty():
                return False
            
            # Create model info for fallback
            self.model_info = ModelInfo(
                name='haarcascade_frontalface_default.xml',
                type='cascade',
                device='cpu',
                classes=['person'],
                is_loaded=True
            )
            
            # Set cascade as the model
            self.model = self.fallback_cascade
            
            logger.info("Fallback cascade model loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load fallback model: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input through object detection
        
        Args:
            input_data: Video path or configuration dictionary
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult with detection results
        """
        start_time = time.time()
        
        try:
            # Parse input data
            if isinstance(input_data, str):
                video_path = input_data
                config = DetectionConfig()
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path')
                if not video_path:
                    return ProcessingResult(
                        success=False,
                        error="No video_path provided in input_data"
                    )
                
                # Create detection config from input
                config = DetectionConfig(
                    confidence_threshold=input_data.get('confidence_threshold', self.confidence_threshold),
                    iou_threshold=input_data.get('iou_threshold', self.iou_threshold),
                    max_detections=input_data.get('max_detections', self.max_detections),
                    target_classes=input_data.get('target_classes'),
                    exclude_classes=input_data.get('exclude_classes'),
                    output_format=input_data.get('output_format', 'json'),
                    save_visualizations=input_data.get('save_visualizations', False)
                )
            else:
                return ProcessingResult(
                    success=False,
                    error=f"Unsupported input type: {type(input_data)}"
                )
            
            # Validate video file
            if not Path(video_path).exists():
                return ProcessingResult(
                    success=False,
                    error=f"Video file not found: {video_path}"
                )
            
            # Process video
            if self.yolo_model is not None:
                result = await self._process_with_yolo(video_path, config)
            else:
                result = await self._process_with_fallback(video_path, config)
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                success=True,
                data=result.to_dict(),
                processing_time=processing_time,
                metadata={
                    'system_id': self.system_id,
                    'model_used': self.model_info.name if self.model_info else 'unknown',
                    'config': config.to_dict()
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Object detection processing failed: {e}")
            
            return ProcessingResult(
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    async def _process_with_yolo(self, video_path: str, config: DetectionConfig) -> VideoDetectionResult:
        """Process video using YOLO model"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        # Performance optimization settings
        target_fps = self.performance_config.get('target_fps', 2)
        max_frames = self.performance_config.get('max_frames_to_process', 100)
        frame_skip = max(1, int(fps / target_fps))
        
        frame_results = []
        frame_count = 0
        processed_frames = 0
        
        logger.info(f"Processing video: {total_frames} frames at {fps:.2f} FPS")
        logger.info(f"Frame skip rate: {frame_skip}, Max frames: {max_frames}")
        
        while processed_frames < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Skip frames for efficiency
            if frame_count % frame_skip != 0:
                frame_count += 1
                continue
            
            # Resize frame if needed for performance
            height, width = frame.shape[:2]
            scale_factor = 1.0
            if width > 640:
                scale_factor = 640 / width
                new_width = 640
                new_height = int(height * scale_factor)
                frame_resized = cv2.resize(frame, (new_width, new_height))
            else:
                frame_resized = frame
            
            # Run YOLO detection
            results = self.yolo_model(
                frame_resized,
                conf=config.confidence_threshold,
                iou=config.iou_threshold,
                max_det=config.max_detections,
                verbose=False
            )
            
            # Parse results
            detected_objects = []
            
            for result in results:
                if result.boxes is not None:
                    for box in result.boxes:
                        # Extract detection data
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = float(box.conf[0].cpu().numpy())
                        class_id = int(box.cls[0].cpu().numpy())
                        class_name = self.yolo_model.names[class_id]
                        
                        # Apply class filtering if specified
                        if config.target_classes and class_name not in config.target_classes:
                            continue
                        if config.exclude_classes and class_name in config.exclude_classes:
                            continue
                        
                        # Scale coordinates back to original frame size
                        x1 /= scale_factor
                        y1 /= scale_factor
                        x2 /= scale_factor
                        y2 /= scale_factor
                        
                        # Create normalized bounding box (0-1 coordinates)
                        bbox = BoundingBox(
                            x=x1 / width,
                            y=y1 / height,
                            width=(x2 - x1) / width,
                            height=(y2 - y1) / height
                        )
                        
                        detected_obj = DetectedObject(
                            class_id=class_id,
                            class_name=class_name,
                            confidence=confidence,
                            bounding_box=bbox
                        )
                        
                        detected_objects.append(detected_obj)
            
            # Create frame result
            frame_result = DetectionResult(
                success=True,
                frame_index=frame_count,
                timestamp=frame_count / fps,
                detected_objects=detected_objects,
                model_used=self.model_info.name if self.model_info else 'yolo',
                image_dimensions=(width, height)
            )
            
            frame_results.append(frame_result)
            frame_count += 1
            processed_frames += 1
            
            # Progress logging
            if processed_frames % 10 == 0:
                progress = (processed_frames / max_frames) * 100
                total_detections = sum(len(r.detected_objects) for r in frame_results)
                logger.info(f"Progress: {progress:.1f}% ({processed_frames}/{max_frames} frames, {total_detections} objects)")
        
        cap.release()
        
        # Calculate unique objects
        unique_objects = {}
        for frame_result in frame_results:
            for obj in frame_result.detected_objects:
                unique_objects[obj.class_name] = unique_objects.get(obj.class_name, 0) + 1
        
        # Create video result
        video_result = VideoDetectionResult(
            success=True,
            video_path=video_path,
            total_frames=total_frames,
            processed_frames=processed_frames,
            frame_results=frame_results,
            unique_objects=unique_objects,
            metadata={
                'frame_skip': frame_skip,
                'scale_factor': scale_factor,
                'model_used': 'yolo',
                'optimization_applied': True
            }
        )
        
        logger.info(f"YOLO processing complete: {len(frame_results)} frames, {sum(len(r.detected_objects) for r in frame_results)} total detections")
        
        return video_result
    
    async def _process_with_fallback(self, video_path: str, config: DetectionConfig) -> VideoDetectionResult:
        """Process video using fallback cascade classifier"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        frame_results = []
        frame_count = 0
        processed_frames = 0
        max_frames = 50  # Limit for fallback processing
        
        logger.info(f"Using fallback cascade processing for {video_path}")
        
        while processed_frames < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process every 5th frame
            if frame_count % 5 != 0:
                frame_count += 1
                continue
            
            height, width = frame.shape[:2]
            
            # Convert to grayscale for cascade
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces using cascade
            faces = self.fallback_cascade.detectMultiScale(gray, 1.1, 4)
            
            detected_objects = []
            for (x, y, w, h) in faces:
                # Create normalized bounding box
                bbox = BoundingBox(
                    x=x / width,
                    y=y / height,
                    width=w / width,
                    height=h / height
                )
                
                detected_obj = DetectedObject(
                    class_id=0,
                    class_name='person',
                    confidence=0.5,  # Fixed confidence for cascade
                    bounding_box=bbox
                )
                
                detected_objects.append(detected_obj)
            
            # Create frame result
            frame_result = DetectionResult(
                success=True,
                frame_index=frame_count,
                timestamp=frame_count / fps,
                detected_objects=detected_objects,
                model_used='cascade_fallback',
                image_dimensions=(width, height)
            )
            
            frame_results.append(frame_result)
            frame_count += 1
            processed_frames += 1
        
        cap.release()
        
        # Create video result
        unique_objects = {'person': sum(len(r.detected_objects) for r in frame_results)}
        
        video_result = VideoDetectionResult(
            success=True,
            video_path=video_path,
            total_frames=total_frames,
            processed_frames=processed_frames,
            frame_results=frame_results,
            unique_objects=unique_objects,
            metadata={
                'model_used': 'cascade_fallback',
                'processing_method': 'fallback'
            }
        )
        
        logger.info(f"Fallback processing complete: {len(frame_results)} frames, {sum(len(r.detected_objects) for r in frame_results)} total detections")
        
        return video_result
    
    async def _engine_health_check(self) -> bool:
        """Engine-specific health check"""
        try:
            # Check if model is loaded
            if not self.model:
                return False
            
            # Check if YOLO model is functional
            if self.yolo_model is not None:
                try:
                    # Test with a small dummy image
                    dummy_image = np.zeros((64, 64, 3), dtype=np.uint8)
                    results = self.yolo_model(dummy_image, verbose=False)
                    return len(results) >= 0  # Should return at least empty results
                except Exception as e:
                    logger.warning(f"YOLO health check failed: {e}")
                    return False
            
            # Check fallback cascade
            if self.fallback_cascade is not None:
                return not self.fallback_cascade.empty()
            
            return True
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'system_type': self.system_type,
            'model_info': self.model_info.to_dict() if self.model_info else None,
            'performance_config': self.performance_config,
            'detection_config': {
                'confidence_threshold': self.confidence_threshold,
                'iou_threshold': self.iou_threshold,
                'max_detections': self.max_detections
            },
            'gpu_available': torch.cuda.is_available(),
            'dependencies': self._check_dependencies(),
            'status': self.get_status()
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check dependency availability"""
        dependencies = {}
        
        try:
            import ultralytics
            dependencies['ultralytics'] = True
        except ImportError:
            dependencies['ultralytics'] = False
        
        try:
            import torch
            dependencies['torch'] = True
        except ImportError:
            dependencies['torch'] = False
        
        try:
            import cv2
            dependencies['opencv'] = True
        except ImportError:
            dependencies['opencv'] = False
        
        return dependencies
    
    async def _cleanup_resources(self):
        """Clean up system resources"""
        try:
            if self.yolo_model is not None:
                # Clear GPU memory if using CUDA
                if hasattr(self.yolo_model, 'device') and 'cuda' in str(self.yolo_model.device):
                    torch.cuda.empty_cache()
                
                self.yolo_model = None
            
            if self.fallback_cascade is not None:
                self.fallback_cascade = None
            
            self.model = None
            self.model_info = None
            
            logger.info("Object Detection Engine resources cleaned up")
            
        except Exception as e:
            logger.error(f"Error cleaning up resources: {e}")


# Legacy compatibility function for the old orchestrator
def process_video(video_path: str, metadata: Dict = None) -> Dict[str, Any]:
    """
    Legacy compatibility function for existing orchestrator integration
    
    This function maintains the same interface as the old ObjectDetectionEngine
    to ensure backwards compatibility during the migration period.
    """
    try:
        # Create engine instance
        engine = ObjectDetectionEngine()
        
        # Run synchronously for compatibility
        import asyncio
        
        async def _async_process():
            await engine.initialize()
            result = await engine.process_with_monitoring(video_path)
            return result
        
        # Get or create event loop
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        processing_result = loop.run_until_complete(_async_process())
        
        if processing_result.success:
            # Convert to legacy format
            video_result_data = processing_result.data
            
            # Extract frame results and convert to legacy format
            frame_results = video_result_data.get('frame_results', [])
            legacy_detections = []
            
            for frame_result in frame_results:
                for obj_data in frame_result.get('detected_objects', []):
                    bbox = obj_data['bounding_box']
                    width = video_result_data.get('image_dimensions', [640, 480])[0]
                    height = video_result_data.get('image_dimensions', [640, 480])[1]
                    
                    # Convert normalized coordinates to pixel coordinates
                    x1 = bbox['x'] * width
                    y1 = bbox['y'] * height
                    x2 = (bbox['x'] + bbox['width']) * width
                    y2 = (bbox['y'] + bbox['height']) * height
                    
                    legacy_detection = {
                        'frame': frame_result.get('frame_index', 0),
                        'timestamp': frame_result.get('timestamp', 0.0),
                        'class_id': obj_data['class_id'],
                        'class_name': obj_data['class_name'],
                        'confidence': obj_data['confidence'],
                        'bbox': {
                            'x1': x1,
                            'y1': y1,
                            'x2': x2,
                            'y2': y2,
                            'width': x2 - x1,
                            'height': y2 - y1,
                            'area': (x2 - x1) * (y2 - y1)
                        }
                    }
                    legacy_detections.append(legacy_detection)
            
            return {
                'system_id': '02',
                'system_name': 'Object Detection Engine',
                'video_path': video_path,
                'total_frames': video_result_data.get('total_frames', 0),
                'frames_processed': video_result_data.get('processed_frames', 0),
                'fps': 30,  # Default FPS
                'total_detections': len(legacy_detections),
                'total_objects': len(legacy_detections),
                'unique_objects': len(video_result_data.get('unique_objects', {})),
                'objects': legacy_detections[:1000],  # Limit for performance
                'detections': legacy_detections[:1000],
                'summary': video_result_data.get('unique_objects', {}),
                'processing_method': 'yolo_modular',
                'processing_time': processing_result.processing_time,
                'gpu_used': torch.cuda.is_available() if torch else False,
                'optimization_applied': True
            }
        else:
            return {
                'system_id': '02',
                'error': processing_result.error,
                'detections': [],
                'objects': []
            }
    
    except Exception as e:
        logger.error(f"Legacy compatibility function failed: {e}")
        return {
            'system_id': '02',
            'error': str(e),
            'detections': [],
            'objects': []
        }
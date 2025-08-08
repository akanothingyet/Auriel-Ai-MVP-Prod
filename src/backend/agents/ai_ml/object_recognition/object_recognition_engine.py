"""
Object Recognition Engine
========================

Advanced object detection and recognition system for video content analysis.
Identifies products, objects, and brand elements for enhanced content understanding.

Features:
- YOLOv8/YOLOv11 integration for real-time detection
- Product and brand recognition
- Scene context understanding  
- GPU acceleration for high-performance processing
- Batch processing capabilities
- Integration with viral intelligence systems

Performance Targets:
- Real-time object detection on GPU
- Frame-level object tracking
- Brand/product identification accuracy >95%
- Integration with content categorization
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple
import json
import cv2
import numpy as np
import torch

try:
    import ultralytics
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

try:
    import torchvision.transforms as transforms
    from PIL import Image
    TORCHVISION_AVAILABLE = True
except ImportError:
    TORCHVISION_AVAILABLE = False

from ..core.base_model import BaseIntelligentModel
from ..core.gpu_manager import GPUManager
from ..core.interfaces import InferenceInterface

logger = logging.getLogger(__name__)


@dataclass
class DetectedObject:
    """Represents a detected object in the video."""
    class_name: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # x1, y1, x2, y2
    timestamp: float
    frame_number: int
    object_id: Optional[str] = None
    attributes: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ObjectRecognitionRequest:
    """Request for object recognition processing."""
    video_path: str
    confidence_threshold: float = 0.5
    track_objects: bool = True
    detect_brands: bool = True
    detect_products: bool = True
    max_objects_per_frame: int = 50
    processing_fps: Optional[int] = None  # Process every N frames
    gpu_enabled: bool = True
    output_format: str = "json"  # json, csv, both


@dataclass
class ObjectRecognitionResult:
    """Result from object recognition processing."""
    video_path: str
    total_objects: int
    unique_classes: List[str]
    objects_by_frame: Dict[int, List[DetectedObject]]
    object_timeline: List[DetectedObject]
    processing_time: float
    fps_processed: float
    brand_detections: List[DetectedObject]
    product_detections: List[DetectedObject]
    scene_objects: Dict[str, List[DetectedObject]]  # Objects grouped by scene
    metadata: Dict[str, Any] = field(default_factory=dict)


class ObjectRecognitionEngine(BaseIntelligentModel):
    """
    High-performance object recognition engine for video content analysis.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Object Recognition Engine."""
        super().__init__(config or {})
        self.model_name = "object_recognition_engine"
        self.version = "1.0.0"
        self.gpu_manager = GPUManager()
        
        # Model configurations
        self.yolo_model_path = config.get('yolo_model_path', 'yolov8n.pt')
        self.custom_model_path = config.get('custom_model_path')
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        
        # Processing parameters
        self.default_confidence = config.get('default_confidence', 0.5)
        self.max_objects_per_frame = config.get('max_objects_per_frame', 50)
        self.batch_size = config.get('batch_size', 8)
        
        # Brand/Product detection
        self.brand_classes = config.get('brand_classes', [
            'bottle', 'cup', 'phone', 'laptop', 'car', 'watch', 'bag', 'shoe'
        ])
        self.product_classes = config.get('product_classes', [
            'food', 'drink', 'clothing', 'electronics', 'furniture', 'book'
        ])
        
        # Models
        self.yolo_model = None
        self.custom_model = None
        self.is_initialized = False
        
        logger.info(f"ObjectRecognitionEngine initialized with device: {self.device}")
    
    async def initialize(self):
        """Initialize the object recognition models."""
        try:
            if not YOLO_AVAILABLE:
                logger.warning("YOLO not available. Using fallback detection.")
                self.is_initialized = True
                return
            
            logger.info("Loading YOLO model...")
            self.yolo_model = YOLO(self.yolo_model_path)
            
            # Move model to GPU if available
            if self.device == 'cuda':
                self.yolo_model.to(self.device)
                logger.info("YOLO model loaded on GPU")
            
            # Load custom brand/product model if available
            if self.custom_model_path and Path(self.custom_model_path).exists():
                logger.info("Loading custom model...")
                self.custom_model = YOLO(self.custom_model_path)
                if self.device == 'cuda':
                    self.custom_model.to(self.device)
            
            self.is_initialized = True
            logger.info("Object recognition engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing object recognition engine: {e}")
            self.is_initialized = False
            raise
    
    async def detect_objects_comprehensive(self, request: ObjectRecognitionRequest) -> ObjectRecognitionResult:
        """
        Comprehensive object detection and recognition.
        """
        start_time = time.time()
        
        if not self.is_initialized:
            await self.initialize()
        
        try:
            logger.info(f"Starting object recognition for: {request.video_path}")
            
            # Validate video file
            if not Path(request.video_path).exists():
                raise FileNotFoundError(f"Video file not found: {request.video_path}")
            
            # Process video
            objects_by_frame, object_timeline = await self._process_video(request)
            
            # Analyze results
            unique_classes = list(set(obj.class_name for obj in object_timeline))
            brand_detections = [obj for obj in object_timeline if obj.class_name in self.brand_classes]
            product_detections = [obj for obj in object_timeline if obj.class_name in self.product_classes]
            
            # Group objects by scene (simple time-based grouping)
            scene_objects = self._group_objects_by_scene(object_timeline)
            
            processing_time = time.time() - start_time
            
            result = ObjectRecognitionResult(
                video_path=request.video_path,
                total_objects=len(object_timeline),
                unique_classes=unique_classes,
                objects_by_frame=objects_by_frame,
                object_timeline=object_timeline,
                processing_time=processing_time,
                fps_processed=len(objects_by_frame) / processing_time if processing_time > 0 else 0,
                brand_detections=brand_detections,
                product_detections=product_detections,
                scene_objects=scene_objects,
                metadata={
                    'model_version': self.version,
                    'device_used': self.device,
                    'confidence_threshold': request.confidence_threshold,
                    'total_frames_processed': len(objects_by_frame)
                }
            )
            
            logger.info(f"Object recognition completed. Found {len(object_timeline)} objects in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Error in object recognition: {e}")
            raise
    
    async def _process_video(self, request: ObjectRecognitionRequest) -> Tuple[Dict[int, List[DetectedObject]], List[DetectedObject]]:
        """Process video frames for object detection."""
        objects_by_frame = {}
        object_timeline = []
        
        try:
            cap = cv2.VideoCapture(request.video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Calculate frame skip for processing_fps
            frame_skip = 1
            if request.processing_fps:
                frame_skip = max(1, int(fps / request.processing_fps))
            
            frame_number = 0
            processed_frames = 0
            
            logger.info(f"Processing video: {total_frames} frames at {fps} FPS")
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Skip frames if needed
                if frame_number % frame_skip != 0:
                    frame_number += 1
                    continue
                
                timestamp = frame_number / fps
                
                # Detect objects in frame
                detected_objects = await self._detect_objects_in_frame(
                    frame, frame_number, timestamp, request.confidence_threshold
                )
                
                if detected_objects:
                    objects_by_frame[frame_number] = detected_objects
                    object_timeline.extend(detected_objects)
                
                processed_frames += 1
                frame_number += 1
                
                # Progress logging
                if processed_frames % 100 == 0:
                    progress = (frame_number / total_frames) * 100
                    logger.info(f"Progress: {progress:.1f}% ({processed_frames} frames processed)")
            
            cap.release()
            logger.info(f"Video processing completed. Processed {processed_frames} frames")
            
        except Exception as e:
            logger.error(f"Error processing video: {e}")
            raise
        
        return objects_by_frame, object_timeline
    
    async def _detect_objects_in_frame(
        self, 
        frame: np.ndarray, 
        frame_number: int, 
        timestamp: float, 
        confidence_threshold: float
    ) -> List[DetectedObject]:
        """Detect objects in a single frame."""
        detected_objects = []
        
        try:
            if not YOLO_AVAILABLE or self.yolo_model is None:
                # Fallback detection (simple color-based detection)
                return await self._fallback_detection(frame, frame_number, timestamp)
            
            # Run YOLO detection
            results = self.yolo_model(frame, conf=confidence_threshold, verbose=False)
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for i, box in enumerate(boxes):
                        # Extract detection info
                        xyxy = box.xyxy[0].cpu().numpy()
                        conf = float(box.conf[0])
                        cls = int(box.cls[0])
                        class_name = self.yolo_model.names[cls]
                        
                        # Create detected object
                        obj = DetectedObject(
                            class_name=class_name,
                            confidence=conf,
                            bbox=(int(xyxy[0]), int(xyxy[1]), int(xyxy[2]), int(xyxy[3])),
                            timestamp=timestamp,
                            frame_number=frame_number,
                            object_id=f"obj_{frame_number}_{i}",
                            attributes={
                                'area': (xyxy[2] - xyxy[0]) * (xyxy[3] - xyxy[1]),
                                'center': ((xyxy[0] + xyxy[2]) / 2, (xyxy[1] + xyxy[3]) / 2)
                            }
                        )
                        
                        detected_objects.append(obj)
            
        except Exception as e:
            logger.error(f"Error detecting objects in frame {frame_number}: {e}")
        
        return detected_objects
    
    async def _fallback_detection(
        self, 
        frame: np.ndarray, 
        frame_number: int, 
        timestamp: float
    ) -> List[DetectedObject]:
        """Fallback object detection when YOLO is not available."""
        detected_objects = []
        
        try:
            # Simple color-based detection for demonstration
            # In production, this would use classical CV methods
            
            # Detect bright objects (simple thresholding)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
            
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for i, contour in enumerate(contours[:10]):  # Limit to 10 objects
                area = cv2.contourArea(contour)
                if area > 1000:  # Minimum area threshold
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    obj = DetectedObject(
                        class_name="unknown_object",
                        confidence=0.7,
                        bbox=(x, y, x + w, y + h),
                        timestamp=timestamp,
                        frame_number=frame_number,
                        object_id=f"fallback_{frame_number}_{i}",
                        attributes={'area': area, 'method': 'fallback'}
                    )
                    
                    detected_objects.append(obj)
        
        except Exception as e:
            logger.error(f"Error in fallback detection: {e}")
        
        return detected_objects
    
    def _group_objects_by_scene(self, object_timeline: List[DetectedObject]) -> Dict[str, List[DetectedObject]]:
        """Group objects by scene (time-based segments)."""
        scene_objects = {}
        scene_duration = 10.0  # 10-second scenes
        
        for obj in object_timeline:
            scene_id = f"scene_{int(obj.timestamp // scene_duration)}"
            if scene_id not in scene_objects:
                scene_objects[scene_id] = []
            scene_objects[scene_id].append(obj)
        
        return scene_objects
    
    async def export_results(
        self, 
        result: ObjectRecognitionResult, 
        output_path: str, 
        format_type: str = "json"
    ):
        """Export object recognition results."""
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            if format_type == "json":
                # Convert to JSON-serializable format
                export_data = {
                    'video_path': result.video_path,
                    'total_objects': result.total_objects,
                    'unique_classes': result.unique_classes,
                    'processing_time': result.processing_time,
                    'fps_processed': result.fps_processed,
                    'objects': [
                        {
                            'class_name': obj.class_name,
                            'confidence': obj.confidence,
                            'bbox': obj.bbox,
                            'timestamp': obj.timestamp,
                            'frame_number': obj.frame_number,
                            'object_id': obj.object_id,
                            'attributes': obj.attributes
                        }
                        for obj in result.object_timeline
                    ],
                    'metadata': result.metadata
                }
                
                with open(output_path, 'w') as f:
                    json.dump(export_data, f, indent=2)
            
            elif format_type == "csv":
                with open(output_path, 'w', newline='') as csvfile:
                    fieldnames = [
                        'timestamp', 'frame_number', 'class_name', 'confidence', 
                        'bbox_x1', 'bbox_y1', 'bbox_x2', 'bbox_y2', 'object_id'
                    ]
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    
                    for obj in result.object_timeline:
                        writer.writerow({
                            'timestamp': obj.timestamp,
                            'frame_number': obj.frame_number,
                            'class_name': obj.class_name,
                            'confidence': obj.confidence,
                            'bbox_x1': obj.bbox[0],
                            'bbox_y1': obj.bbox[1],
                            'bbox_x2': obj.bbox[2],
                            'bbox_y2': obj.bbox[3],
                            'object_id': obj.object_id
                        })
            
            logger.info(f"Results exported to: {output_path}")
            
        except Exception as e:
            logger.error(f"Error exporting results: {e}")
            raise


async def create_object_recognition_engine(config: Optional[Dict[str, Any]] = None) -> ObjectRecognitionEngine:
    """Factory function to create and initialize ObjectRecognitionEngine."""
    engine = ObjectRecognitionEngine(config)
    await engine.initialize()
    return engine


# Example usage and testing
if __name__ == "__main__":
    async def test_object_recognition():
        """Test the object recognition engine."""
        
        # Create engine
        engine = await create_object_recognition_engine({
            'yolo_model_path': 'yolov8n.pt',
            'default_confidence': 0.5
        })
        
        # Create test request
        request = ObjectRecognitionRequest(
            video_path="test_video.mp4",
            confidence_threshold=0.5,
            track_objects=True,
            detect_brands=True,
            processing_fps=1  # Process 1 frame per second
        )
        
        try:
            # Process video
            result = await engine.detect_objects_comprehensive(request)
            
            print(f"Object Recognition Results:")
            print(f"- Total objects detected: {result.total_objects}")
            print(f"- Unique classes: {len(result.unique_classes)}")
            print(f"- Processing time: {result.processing_time:.2f}s")
            print(f"- Brand detections: {len(result.brand_detections)}")
            print(f"- Product detections: {len(result.product_detections)}")
            
            # Export results
            await engine.export_results(result, "object_recognition_results.json", "json")
            
        except Exception as e:
            print(f"Error in test: {e}")
    
    # Run test
    asyncio.run(test_object_recognition())
"""
Data models for Object Detection Engine (System 02)
===================================================

This module defines the data structures used by the Object Detection Engine
for input validation, output formatting, and internal processing.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import json

@dataclass
class BoundingBox:
    """Represents a bounding box for detected objects"""
    x: float  # Top-left x coordinate (normalized 0-1)
    y: float  # Top-left y coordinate (normalized 0-1)
    width: float  # Box width (normalized 0-1)
    height: float  # Box height (normalized 0-1)
    
    def to_pixel_coordinates(self, image_width: int, image_height: int) -> Tuple[int, int, int, int]:
        """Convert normalized coordinates to pixel coordinates"""
        x1 = int(self.x * image_width)
        y1 = int(self.y * image_height)
        x2 = int((self.x + self.width) * image_width)
        y2 = int((self.y + self.height) * image_height)
        return x1, y1, x2, y2
    
    def area(self) -> float:
        """Calculate normalized area of bounding box"""
        return self.width * self.height
    
    def center(self) -> Tuple[float, float]:
        """Get center point of bounding box"""
        return (self.x + self.width / 2, self.y + self.height / 2)
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary representation"""
        return {
            'x': self.x,
            'y': self.y,
            'width': self.width,
            'height': self.height
        }

@dataclass
class DetectedObject:
    """Represents a detected object in the image/video"""
    class_id: int
    class_name: str
    confidence: float
    bounding_box: BoundingBox
    tracking_id: Optional[int] = None
    attributes: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            'class_id': self.class_id,
            'class_name': self.class_name,
            'confidence': self.confidence,
            'bounding_box': self.bounding_box.to_dict(),
            'tracking_id': self.tracking_id,
            'attributes': self.attributes
        }

@dataclass
class DetectionResult:
    """Result from object detection processing"""
    success: bool
    frame_index: Optional[int] = None
    timestamp: Optional[float] = None
    detected_objects: List[DetectedObject] = field(default_factory=list)
    processing_time: Optional[float] = None
    model_used: Optional[str] = None
    image_dimensions: Optional[Tuple[int, int]] = None  # (width, height)
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            'success': self.success,
            'frame_index': self.frame_index,
            'timestamp': self.timestamp,
            'detected_objects': [obj.to_dict() for obj in self.detected_objects],
            'object_count': len(self.detected_objects),
            'processing_time': self.processing_time,
            'model_used': self.model_used,
            'image_dimensions': self.image_dimensions,
            'error_message': self.error_message,
            'metadata': self.metadata
        }
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    def get_objects_by_class(self, class_name: str) -> List[DetectedObject]:
        """Get all detected objects of a specific class"""
        return [obj for obj in self.detected_objects if obj.class_name == class_name]
    
    def get_high_confidence_objects(self, threshold: float = 0.5) -> List[DetectedObject]:
        """Get objects above confidence threshold"""
        return [obj for obj in self.detected_objects if obj.confidence >= threshold]

@dataclass
class VideoDetectionResult:
    """Result from video object detection processing"""
    success: bool
    video_path: str
    total_frames: int
    processed_frames: int
    frame_results: List[DetectionResult] = field(default_factory=list)
    processing_time: float = 0.0
    average_fps: float = 0.0
    unique_objects: Dict[str, int] = field(default_factory=dict)  # class_name -> count
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            'success': self.success,
            'video_path': self.video_path,
            'total_frames': self.total_frames,
            'processed_frames': self.processed_frames,
            'frame_results': [result.to_dict() for result in self.frame_results],
            'processing_time': self.processing_time,
            'average_fps': self.average_fps,
            'unique_objects': self.unique_objects,
            'total_detections': sum(len(result.detected_objects) for result in self.frame_results),
            'error_message': self.error_message,
            'metadata': self.metadata
        }
    
    def get_object_timeline(self, class_name: str) -> List[Tuple[float, List[DetectedObject]]]:
        """Get timeline of specific object appearances"""
        timeline = []
        for result in self.frame_results:
            objects = result.get_objects_by_class(class_name)
            if objects:
                timeline.append((result.timestamp or 0.0, objects))
        return timeline
    
    def get_detection_summary(self) -> Dict[str, Any]:
        """Get summary statistics of detections"""
        all_objects = []
        for result in self.frame_results:
            all_objects.extend(result.detected_objects)
        
        if not all_objects:
            return {'total_detections': 0, 'classes': {}}
        
        # Count objects by class
        class_counts = {}
        confidence_sum = 0
        for obj in all_objects:
            class_counts[obj.class_name] = class_counts.get(obj.class_name, 0) + 1
            confidence_sum += obj.confidence
        
        return {
            'total_detections': len(all_objects),
            'classes': class_counts,
            'average_confidence': confidence_sum / len(all_objects),
            'frames_with_detections': len([r for r in self.frame_results if r.detected_objects])
        }

@dataclass
class DetectionConfig:
    """Configuration for object detection processing"""
    confidence_threshold: float = 0.25
    iou_threshold: float = 0.45
    max_detections: int = 300
    enable_tracking: bool = False
    target_classes: Optional[List[str]] = None  # None means all classes
    exclude_classes: Optional[List[str]] = None
    output_format: str = 'json'  # json, video_overlay, csv
    save_visualizations: bool = False
    visualization_path: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            'confidence_threshold': self.confidence_threshold,
            'iou_threshold': self.iou_threshold,
            'max_detections': self.max_detections,
            'enable_tracking': self.enable_tracking,
            'target_classes': self.target_classes,
            'exclude_classes': self.exclude_classes,
            'output_format': self.output_format,
            'save_visualizations': self.save_visualizations,
            'visualization_path': self.visualization_path
        }

@dataclass
class ModelInfo:
    """Information about the loaded detection model"""
    name: str
    type: str
    version: Optional[str] = None
    input_size: Tuple[int, int] = (640, 640)
    classes: List[str] = field(default_factory=list)
    is_loaded: bool = False
    device: str = 'cpu'
    precision: str = 'fp32'
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            'name': self.name,
            'type': self.type,
            'version': self.version,
            'input_size': self.input_size,
            'num_classes': len(self.classes),
            'classes': self.classes,
            'is_loaded': self.is_loaded,
            'device': self.device,
            'precision': self.precision
        }
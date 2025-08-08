import cv2
import numpy as np
import torch
import torchvision
from typing import List, Dict, Tuple, Optional
import logging
from dataclasses import dataclass
import time
from pathlib import Path
import json

@dataclass
class DetectedObject:
    """Represents a detected object with comprehensive metadata."""
    class_id: int
    class_name: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)
    center: Tuple[float, float]
    area: float
    aspect_ratio: float
    relative_position: str  # "top-left", "center", "bottom-right", etc.
    frame_coverage: float  # Percentage of frame covered

@dataclass
class ObjectDetectionResult:
    """Complete object detection analysis result."""
    frame_id: int
    timestamp: float
    detected_objects: List[DetectedObject]
    total_objects: int
    dominant_classes: List[str]
    scene_complexity: float
    confidence_score: float
    processing_time: float

class YOLOObjectDetector:
    """
    Advanced YOLO Object Detection System
    
    Provides real-time object identification with comprehensive analysis:
    - 80+ COCO object classes detection
    - Confidence scoring and filtering
    - Spatial relationship analysis
    - Scene complexity assessment
    - Performance optimization for video processing
    
    Superior to OpusClip's basic scene understanding with detailed object analysis.
    """
    
    COCO_CLASSES = [
        'person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck',
        'boat', 'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench',
        'bird', 'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra',
        'giraffe', 'backpack', 'umbrella', 'handbag', 'tie', 'suitcase', 'frisbee',
        'skis', 'snowboard', 'sports ball', 'kite', 'baseball bat', 'baseball glove',
        'skateboard', 'surfboard', 'tennis racket', 'bottle', 'wine glass', 'cup',
        'fork', 'knife', 'spoon', 'bowl', 'banana', 'apple', 'sandwich', 'orange',
        'broccoli', 'carrot', 'hot dog', 'pizza', 'donut', 'cake', 'chair', 'couch',
        'potted plant', 'bed', 'dining table', 'toilet', 'tv', 'laptop', 'mouse',
        'remote', 'keyboard', 'cell phone', 'microwave', 'oven', 'toaster', 'sink',
        'refrigerator', 'book', 'clock', 'vase', 'scissors', 'teddy bear', 'hair drier',
        'toothbrush'
    ]
    
    def __init__(self, 
                 model_name: str = "yolov5s",
                 confidence_threshold: float = 0.25,
                 iou_threshold: float = 0.45,
                 device: str = "auto"):
        """
        Initialize YOLO Object Detection System.
        
        Args:
            model_name: YOLO model variant ("yolov5s", "yolov5m", "yolov5l", "yolov5x")
            confidence_threshold: Minimum confidence for object detection
            iou_threshold: IoU threshold for Non-Maximum Suppression
            device: Computing device ("cpu", "cuda", "auto")
        """
        self.model_name = model_name
        self.confidence_threshold = confidence_threshold
        self.iou_threshold = iou_threshold
        self.device = self._setup_device(device)
        
        # Initialize logging
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        
        # Load YOLO model
        self.model = self._load_model()
        
        # Performance tracking
        self.detection_history = []
        self.performance_stats = {
            'total_detections': 0,
            'avg_processing_time': 0.0,
            'avg_objects_per_frame': 0.0,
            'confidence_distribution': {}
        }
        
        self.logger.info(f"YOLO Object Detector initialized with {model_name} on {self.device}")
    
    def _setup_device(self, device: str) -> str:
        """Setup computing device for optimal performance."""
        if device == "auto":
            if torch.cuda.is_available():
                device = "cuda"
                self.logger.info("CUDA available - using GPU acceleration")
            else:
                device = "cpu"
                self.logger.info("CUDA not available - using CPU")
        return device
    
    def _load_model(self):
        """Load and configure YOLO model."""
        try:
            # Load YOLOv5 model from torch hub
            model = torch.hub.load('ultralytics/yolov5', self.model_name, pretrained=True)
            model.to(self.device)
            model.conf = self.confidence_threshold
            model.iou = self.iou_threshold
            
            # Optimize for inference
            model.eval()
            if self.device == "cuda":
                model.half()  # Use FP16 for faster inference on GPU
            
            return model
            
        except Exception as e:
            self.logger.error(f"Failed to load YOLO model: {e}")
            raise
    
    def detect_objects(self, frame: np.ndarray, frame_id: int = 0) -> ObjectDetectionResult:
        """
        Detect objects in a single frame with comprehensive analysis.
        
        Args:
            frame: Input frame as numpy array (BGR format)
            frame_id: Frame identifier for tracking
            
        Returns:
            ObjectDetectionResult with detailed detection information
        """
        start_time = time.time()
        
        try:
            # Convert BGR to RGB for YOLO
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            height, width = frame.shape[:2]
            
            # Run inference
            results = self.model(rgb_frame)
            
            # Parse results
            detected_objects = []
            if len(results.xyxy[0]) > 0:
                detections = results.xyxy[0].cpu().numpy()
                
                for detection in detections:
                    x1, y1, x2, y2, conf, class_id = detection
                    
                    # Calculate object properties
                    bbox_width = int(x2 - x1)
                    bbox_height = int(y2 - y1)
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2
                    area = bbox_width * bbox_height
                    aspect_ratio = bbox_width / bbox_height if bbox_height > 0 else 0
                    frame_coverage = (area / (width * height)) * 100
                    
                    # Determine relative position
                    relative_pos = self._get_relative_position(center_x, center_y, width, height)
                    
                    detected_obj = DetectedObject(
                        class_id=int(class_id),
                        class_name=self.COCO_CLASSES[int(class_id)],
                        confidence=float(conf),
                        bbox=(int(x1), int(y1), bbox_width, bbox_height),
                        center=(center_x, center_y),
                        area=area,
                        aspect_ratio=aspect_ratio,
                        relative_position=relative_pos,
                        frame_coverage=frame_coverage
                    )
                    detected_objects.append(detected_obj)
            
            # Analyze scene complexity and dominant classes
            scene_complexity = self._calculate_scene_complexity(detected_objects, width * height)
            dominant_classes = self._get_dominant_classes(detected_objects)
            avg_confidence = sum(obj.confidence for obj in detected_objects) / len(detected_objects) if detected_objects else 0.0
            
            processing_time = time.time() - start_time
            
            # Create result
            result = ObjectDetectionResult(
                frame_id=frame_id,
                timestamp=time.time(),
                detected_objects=detected_objects,
                total_objects=len(detected_objects),
                dominant_classes=dominant_classes,
                scene_complexity=scene_complexity,
                confidence_score=avg_confidence,
                processing_time=processing_time
            )
            
            # Update performance stats
            self._update_performance_stats(result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Object detection failed: {e}")
            return ObjectDetectionResult(
                frame_id=frame_id,
                timestamp=time.time(),
                detected_objects=[],
                total_objects=0,
                dominant_classes=[],
                scene_complexity=0.0,
                confidence_score=0.0,
                processing_time=time.time() - start_time
            )
    
    def detect_objects_batch(self, frames: List[np.ndarray]) -> List[ObjectDetectionResult]:
        """
        Process multiple frames in batch for efficiency.
        
        Args:
            frames: List of frames to process
            
        Returns:
            List of ObjectDetectionResult for each frame
        """
        results = []
        
        for i, frame in enumerate(frames):
            result = self.detect_objects(frame, frame_id=i)
            results.append(result)
        
        self.logger.info(f"Processed {len(frames)} frames in batch")
        return results
    
    def _get_relative_position(self, center_x: float, center_y: float, 
                              width: int, height: int) -> str:
        """Determine object's relative position in frame."""
        x_third = width / 3
        y_third = height / 3
        
        # Determine horizontal position
        if center_x < x_third:
            h_pos = "left"
        elif center_x < 2 * x_third:
            h_pos = "center"
        else:
            h_pos = "right"
        
        # Determine vertical position
        if center_y < y_third:
            v_pos = "top"
        elif center_y < 2 * y_third:
            v_pos = "middle"
        else:
            v_pos = "bottom"
        
        if h_pos == "center" and v_pos == "middle":
            return "center"
        else:
            return f"{v_pos}-{h_pos}"
    
    def _calculate_scene_complexity(self, objects: List[DetectedObject], frame_area: int) -> float:
        """Calculate scene complexity based on detected objects."""
        if not objects:
            return 0.0
        
        # Factors contributing to complexity
        num_objects = len(objects)
        unique_classes = len(set(obj.class_name for obj in objects))
        avg_size = sum(obj.area for obj in objects) / len(objects)
        size_variation = np.std([obj.area for obj in objects])
        coverage = sum(obj.frame_coverage for obj in objects)
        
        # Normalize and combine factors
        complexity = (
            min(num_objects / 10.0, 1.0) * 0.3 +  # Object count factor
            min(unique_classes / 20.0, 1.0) * 0.3 +  # Diversity factor
            min(coverage / 100.0, 1.0) * 0.2 +  # Coverage factor
            min(size_variation / (frame_area * 0.1), 1.0) * 0.2  # Variation factor
        )
        
        return min(complexity, 1.0)
    
    def _get_dominant_classes(self, objects: List[DetectedObject], top_n: int = 3) -> List[str]:
        """Get the most prominent object classes in the scene."""
        if not objects:
            return []
        
        # Count objects by class and weight by confidence
        class_scores = {}
        for obj in objects:
            if obj.class_name not in class_scores:
                class_scores[obj.class_name] = 0
            class_scores[obj.class_name] += obj.confidence
        
        # Sort by score and return top classes
        sorted_classes = sorted(class_scores.items(), key=lambda x: x[1], reverse=True)
        return [class_name for class_name, _ in sorted_classes[:top_n]]
    
    def _update_performance_stats(self, result: ObjectDetectionResult):
        """Update performance tracking statistics."""
        self.performance_stats['total_detections'] += 1
        
        # Update average processing time
        total_time = (self.performance_stats['avg_processing_time'] * 
                     (self.performance_stats['total_detections'] - 1) + 
                     result.processing_time)
        self.performance_stats['avg_processing_time'] = total_time / self.performance_stats['total_detections']
        
        # Update average objects per frame
        total_objects = (self.performance_stats['avg_objects_per_frame'] * 
                        (self.performance_stats['total_detections'] - 1) + 
                        result.total_objects)
        self.performance_stats['avg_objects_per_frame'] = total_objects / self.performance_stats['total_detections']
        
        # Keep recent history for trend analysis
        self.detection_history.append(result)
        if len(self.detection_history) > 1000:  # Keep last 1000 detections
            self.detection_history.pop(0)
    
    def visualize_detections(self, frame: np.ndarray, result: ObjectDetectionResult) -> np.ndarray:
        """
        Visualize detected objects on frame with annotations.
        
        Args:
            frame: Original frame
            result: Detection result to visualize
            
        Returns:
            Frame with detection overlays
        """
        vis_frame = frame.copy()
        
        for obj in result.detected_objects:
            x, y, w, h = obj.bbox
            
            # Draw bounding box
            color = self._get_class_color(obj.class_id)
            cv2.rectangle(vis_frame, (x, y), (x + w, y + h), color, 2)
            
            # Draw label with confidence
            label = f"{obj.class_name}: {obj.confidence:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            
            # Draw background for label
            cv2.rectangle(vis_frame, (x, y - label_size[1] - 10), 
                         (x + label_size[0], y), color, -1)
            
            # Draw label text
            cv2.putText(vis_frame, label, (x, y - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        # Add summary information
        info_text = f"Objects: {result.total_objects} | Complexity: {result.scene_complexity:.2f}"
        cv2.putText(vis_frame, info_text, (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        return vis_frame
    
    def _get_class_color(self, class_id: int) -> Tuple[int, int, int]:
        """Get consistent color for object class."""
        # Use class ID to generate consistent colors
        np.random.seed(class_id)
        color = tuple(np.random.randint(0, 256, 3).tolist())
        np.random.seed(None)  # Reset random seed
        return color
    
    def get_performance_report(self) -> Dict:
        """Get comprehensive performance analytics."""
        if not self.detection_history:
            return {"error": "No detection history available"}
        
        recent_results = self.detection_history[-100:]  # Last 100 detections
        
        return {
            "total_detections": self.performance_stats['total_detections'],
            "avg_processing_time": self.performance_stats['avg_processing_time'],
            "avg_objects_per_frame": self.performance_stats['avg_objects_per_frame'],
            "recent_performance": {
                "avg_processing_time": sum(r.processing_time for r in recent_results) / len(recent_results),
                "avg_confidence": sum(r.confidence_score for r in recent_results) / len(recent_results),
                "avg_scene_complexity": sum(r.scene_complexity for r in recent_results) / len(recent_results)
            },
            "model_info": {
                "model_name": self.model_name,
                "device": self.device,
                "confidence_threshold": self.confidence_threshold,
                "iou_threshold": self.iou_threshold
            }
        }
    
    def save_results(self, results: List[ObjectDetectionResult], output_path: str):
        """Save detection results to JSON file."""
        serializable_results = []
        
        for result in results:
            serializable_result = {
                "frame_id": result.frame_id,
                "timestamp": result.timestamp,
                "total_objects": result.total_objects,
                "dominant_classes": result.dominant_classes,
                "scene_complexity": result.scene_complexity,
                "confidence_score": result.confidence_score,
                "processing_time": result.processing_time,
                "objects": [
                    {
                        "class_name": obj.class_name,
                        "confidence": obj.confidence,
                        "bbox": obj.bbox,
                        "center": obj.center,
                        "relative_position": obj.relative_position,
                        "frame_coverage": obj.frame_coverage
                    }
                    for obj in result.detected_objects
                ]
            }
            serializable_results.append(serializable_result)
        
        with open(output_path, 'w') as f:
            json.dump({
                "detection_results": serializable_results,
                "performance_stats": self.get_performance_report()
            }, f, indent=2)
        
        self.logger.info(f"Detection results saved to {output_path}")

# Example usage and testing
if __name__ == "__main__":
    # Initialize detector
    detector = YOLOObjectDetector(
        model_name="yolov5s",
        confidence_threshold=0.3,
        device="auto"
    )
    
    # Test with sample frame (would normally load from video)
    print("YOLO Object Detection System Ready")
    print(f"Model: {detector.model_name} on {detector.device}")
    print(f"Confidence threshold: {detector.confidence_threshold}")
    print("System can process real-time object detection for video content analysis")
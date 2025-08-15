"""
Object Detection Engine (System 02)
===================================

Real-time object detection using YOLOv8 architecture with GPU acceleration
and intelligent fallback mechanisms for robust video analysis.
"""

import cv2
import numpy as np
import logging
import torch
from typing import List, Dict, Any, Optional
import yaml
import os
from pathlib import Path
from ultralytics import YOLO
import time
import json
from datetime import datetime

logger = logging.getLogger(__name__)


class ObjectDetectionEngine:
    """
    System 02: Object Detection and Recognition
    
    Provides real-time object detection using YOLOv8 with multi-class detection,
    confidence scoring, bounding box tracking, and GPU acceleration.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize Object Detection Engine.
        
        Args:
            config_path: Optional path to custom configuration file
        """
        # System identification
        self.system_id = "02"
        self.system_name = "Object Detection and Recognition"
        self.version = "1.0.0"
        self.requires_gpu = True
        
        # Load configuration
        self._load_config(config_path)
        
        # Initialize state
        self.is_initialized = False
        self.model = None
        
        # Detection parameters from config
        self.confidence_threshold = self.config['processing']['confidence_threshold']
        self.iou_threshold = self.config['processing']['iou_threshold']
        self.max_detections = self.config['processing']['max_detections']
        
        # Performance tracking
        self.processing_stats = {
            'total_videos_processed': 0,
            'total_objects_detected': 0,
            'average_processing_time': 0.0,
            'last_processing_time': 0.0,
            'gpu_available': torch.cuda.is_available()
        }
        
        # Initialize model
        self._initialize_model()
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
        logger.info(f"GPU Available: {self.processing_stats['gpu_available']}")
        
        self.is_initialized = True
    
    def _load_config(self, config_path: Optional[str] = None):
        """Load configuration from YAML file."""
        if config_path is None:
            config_path = Path(__file__).parent / 'config.yaml'
        
        if Path(config_path).exists():
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            # Default configuration
            self.config = {
                'system': {
                    'id': '02',
                    'name': 'Object Detection and Recognition',
                    'version': '1.0.0',
                    'requires_gpu': True
                },
                'processing': {
                    'confidence_threshold': 0.25,
                    'iou_threshold': 0.45,
                    'max_detections': 300,
                    'batch_size': 1,
                    'timeout': 600,
                    'max_retries': 3
                },
                'models': {
                    'primary_model': 'yolov8n.pt',
                    'fallback_model': 'opencv_cascade'
                },
                'performance': {
                    'target_fps': 2,  # Much more aggressive frame sampling
                    'max_memory_mb': 2048,
                    'target_processing_time': 120,
                    'max_frames_to_process': 100,  # Limit total frames for speed
                    'early_termination_threshold': 50  # Stop early if enough objects detected
                }
            }
    
    def _initialize_model(self):
        """Initialize YOLO model with automatic download if needed."""
        try:
            model_path = self.config['models']['primary_model']
            
            # Initialize YOLO model (will auto-download if not present)
            self.model = YOLO(model_path)
            
            # Move model to GPU if available
            if torch.cuda.is_available():
                self.model.to('cuda')
                logger.info("Model loaded on GPU")
            else:
                logger.info("Model loaded on CPU")
                
        except Exception as e:
            logger.error(f"Failed to initialize YOLO model: {e}")
            self.model = None
    
    def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Process video to detect and track objects.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing object detection results
        """
        start_time = time.time()
        
        try:
            if self.model is not None:
                result = self._primary_process(video_path, metadata)
            else:
                logger.warning("Primary model unavailable, using fallback")
                result = self._fallback_process(video_path, metadata)
            
            # Update statistics
            processing_time = time.time() - start_time
            self.processing_stats['total_videos_processed'] += 1
            self.processing_stats['last_processing_time'] = processing_time
            
            # Update average processing time
            total = self.processing_stats['total_videos_processed']
            avg = self.processing_stats['average_processing_time']
            self.processing_stats['average_processing_time'] = (
                (avg * (total - 1) + processing_time) / total
            )
            
            result['processing_time'] = processing_time
            return result
            
        except Exception as e:
            logger.error(f"Object detection failed: {e}")
            return {
                'system_id': self.system_id,
                'error': str(e),
                'detections': []
            }
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary object detection processing using YOLOv8."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        detections = []
        frame_count = 0
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Track objects across frames
        object_tracks = {}
        track_id_counter = 0
        
        logger.info(f"Starting object detection for {video_path}")
        logger.info(f"Video info: {total_frames} frames at {fps:.2f} FPS")
        
        # Process every nth frame for efficiency - much more aggressive
        frame_skip = max(1, int(fps / self.config['performance']['target_fps']))
        max_frames_to_process = self.config['performance'].get('max_frames_to_process', 100)
        early_termination_threshold = self.config['performance'].get('early_termination_threshold', 50)
        frames_processed = 0
        
        logger.info(f"Optimized processing: will skip every {frame_skip} frames, max {max_frames_to_process} frames")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Skip frames for efficiency
            if frame_count % frame_skip != 0:
                frame_count += 1
                continue
            
            # Early termination for speed - limit total frames processed
            if frames_processed >= max_frames_to_process:
                logger.info(f"Early termination: processed {frames_processed} frames (limit reached)")
                break
            
            # Early termination if we have enough detections already
            if len(detections) >= early_termination_threshold:
                logger.info(f"Early termination: {len(detections)} objects detected (threshold reached)")
                break
            
            # Resize frame for faster processing (trade accuracy for speed)
            height, width = frame.shape[:2]
            if width > 640:  # Resize large frames for speed
                scale = 640 / width
                new_width = 640
                new_height = int(height * scale)
                frame_resized = cv2.resize(frame, (new_width, new_height))
                size_scale = width / 640  # For scaling bounding boxes back
            else:
                frame_resized = frame
                size_scale = 1.0
            
            # Run YOLO detection
            results = self.model(
                frame_resized,
                conf=self.confidence_threshold,
                iou=self.iou_threshold,
                max_det=self.max_detections,
                verbose=False
            )
            
            frame_detections = []
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        # Extract detection data
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = box.conf[0].cpu().numpy()
                        class_id = int(box.cls[0].cpu().numpy())
                        class_name = self.model.names[class_id]
                        
                        # Scale bounding boxes back to original size if frame was resized
                        x1_scaled = float(x1 * size_scale)
                        y1_scaled = float(y1 * size_scale)
                        x2_scaled = float(x2 * size_scale)
                        y2_scaled = float(y2 * size_scale)
                        
                        detection = {
                            'frame': frame_count,
                            'timestamp': frame_count / fps,
                            'class_id': class_id,
                            'class_name': class_name,
                            'confidence': float(confidence),
                            'bbox': {
                                'x1': x1_scaled,
                                'y1': y1_scaled,
                                'x2': x2_scaled,
                                'y2': y2_scaled,
                                'width': x2_scaled - x1_scaled,
                                'height': y2_scaled - y1_scaled,
                                'area': (x2_scaled - x1_scaled) * (y2_scaled - y1_scaled)
                            }
                        }
                        
                        frame_detections.append(detection)
                        self.processing_stats['total_objects_detected'] += 1
            
            # Add frame detections to overall results
            if frame_detections:
                detections.extend(frame_detections)
            
            frame_count += 1
            frames_processed += 1
            
            # Log progress more frequently for faster feedback
            if frames_processed % 10 == 0:
                progress = (frames_processed / max_frames_to_process) * 100
                logger.info(f"Processing progress: {progress:.1f}% ({frames_processed}/{max_frames_to_process} frames, {len(detections)} objects)")
        
        cap.release()
        
        # Post-process detections
        detection_summary = self._summarize_detections(detections)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'total_frames': frame_count,
            'frames_processed': frames_processed,
            'frame_skip_rate': frame_skip,
            'fps': fps,
            'total_detections': len(detections),
            'total_objects': len(detections),  # Add for orchestrator compatibility
            'unique_objects': len(detection_summary),
            'objects': detections[:1000],  # Compatible with orchestrator expectation
            'detections': detections[:1000],  # Keep both for backwards compatibility
            'summary': detection_summary,
            'processing_method': 'yolov8_optimized',
            'gpu_used': torch.cuda.is_available(),
            'early_termination': frames_processed < total_frames // frame_skip,
            'optimization_applied': True
        }
        
        logger.info(f"Detected {len(detections)} objects across {len(detection_summary)} classes")
        
        # Enhanced debug logging for orchestrator troubleshooting
        logger.debug(f"[ORCHESTRATOR_DEBUG] Object detection returning:")
        logger.debug(f"[ORCHESTRATOR_DEBUG]   total_detections: {result['total_detections']}")
        logger.debug(f"[ORCHESTRATOR_DEBUG]   total_objects: {result['total_objects']}")
        logger.debug(f"[ORCHESTRATOR_DEBUG]   objects count: {len(result['objects'])}")
        logger.debug(f"[ORCHESTRATOR_DEBUG]   detections count: {len(result['detections'])}")
        logger.debug(f"[ORCHESTRATOR_DEBUG]   unique_objects: {result['unique_objects']}")
        
        return result
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback processing using OpenCV cascade classifiers."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {'error': 'Cannot open video file', 'detections': []}
        
        # Load OpenCV face cascade as fallback
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        face_cascade = cv2.CascadeClassifier(cascade_path)
        
        detections = []
        frame_count = 0
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        logger.info("Using fallback detection method (OpenCV Cascade)")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process every 5th frame for efficiency
            if frame_count % 5 != 0:
                frame_count += 1
                continue
            
            # Convert to grayscale for cascade detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            
            for (x, y, w, h) in faces:
                detection = {
                    'frame': frame_count,
                    'timestamp': frame_count / fps,
                    'class_id': 0,
                    'class_name': 'person',
                    'confidence': 0.5,
                    'bbox': {
                        'x1': float(x),
                        'y1': float(y),
                        'x2': float(x + w),
                        'y2': float(y + h),
                        'width': float(w),
                        'height': float(h),
                        'area': float(w * h)
                    }
                }
                detections.append(detection)
            
            frame_count += 1
        
        cap.release()
        
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'total_frames': frame_count,
            'fps': fps,
            'total_detections': len(detections),
            'total_objects': len(detections),  # Add for orchestrator compatibility
            'objects': detections,  # Compatible with orchestrator expectation
            'detections': detections,  # Keep both for backwards compatibility
            'processing_method': 'fallback_cascade',
            'summary': {'person': len(detections)}
        }
    
    def _summarize_detections(self, detections: List[Dict]) -> Dict[str, Any]:
        """Summarize detection results by class."""
        class_counts = {}
        confidence_stats = {}
        
        for detection in detections:
            class_name = detection['class_name']
            confidence = detection['confidence']
            
            if class_name not in class_counts:
                class_counts[class_name] = 0
                confidence_stats[class_name] = []
            
            class_counts[class_name] += 1
            confidence_stats[class_name].append(confidence)
        
        # Calculate confidence statistics
        summary = {}
        for class_name, confidences in confidence_stats.items():
            summary[class_name] = {
                'count': class_counts[class_name],
                'avg_confidence': float(np.mean(confidences)),
                'max_confidence': float(np.max(confidences)),
                'min_confidence': float(np.min(confidences))
            }
        
        return summary
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for object detection system."""
        gpu_available = torch.cuda.is_available()
        model_loaded = self.model is not None
        
        is_healthy = model_loaded and self.is_initialized
        status = 'healthy' if is_healthy else 'degraded'
        
        return {
            'health_status': status,
            'is_healthy': is_healthy,
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'gpu_available': gpu_available,
            'model_loaded': model_loaded,
            'config_loaded': hasattr(self, 'config'),
            'processing_stats': self.processing_stats
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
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
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics."""
        return self.processing_stats.copy()
    
    def reset_stats(self):
        """Reset processing statistics."""
        self.processing_stats = {
            'total_videos_processed': 0,
            'total_objects_detected': 0,
            'average_processing_time': 0.0,
            'last_processing_time': 0.0,
            'gpu_available': torch.cuda.is_available()
        }
        logger.info("Processing statistics reset")
"""
AI Video Analyzer - Face detection, object recognition, scene detection, motion analysis
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union, Any
from dataclasses import dataclass
from datetime import datetime
import logging
from collections import defaultdict
import json

from backend.core.platform import Platform
from backend.core.gpu import GPUManager

logger = logging.getLogger(__name__)

@dataclass
class Face:
    """Face detection result"""
    bbox: Tuple[int, int, int, int]  # x, y, w, h
    confidence: float
    landmarks: Optional[List[Tuple[int, int]]] = None
    face_id: Optional[int] = None
    
@dataclass
class Object:
    """Object detection result"""
    bbox: Tuple[int, int, int, int]  # x, y, w, h
    label: str
    confidence: float
    
@dataclass
class Scene:
    """Scene detection result"""
    start_frame: int
    end_frame: int
    scene_type: str
    confidence: float
    
@dataclass
class Motion:
    """Motion analysis result"""
    motion_vectors: np.ndarray
    motion_intensity: float
    motion_direction: str
    
@dataclass
class AnalysisResult:
    """Complete analysis result for a frame or video"""
    frame_number: int
    timestamp: float
    faces: List[Face]
    objects: List[Object]
    scene: Optional[Scene] = None
    motion: Optional[Motion] = None
    content_category: Optional[str] = None

class VideoAnalyzer:
    """AI-powered video analysis engine"""
    
    # Content categories
    CONTENT_CATEGORIES = [
        "People", "Nature", "Urban", "Indoor", "Sports", 
        "Animals", "Food", "Technology", "Art", "Other"
    ]
    
    def __init__(self, model_path: str = None):
        self.platform = Platform()
        self.gpu_manager = GPUManager()
        
        # Initialize models
        self._init_face_detector()
        self._init_object_detector()
        self._init_scene_classifier()
        
        # Face tracking
        self.face_tracker = {}
        self.next_face_id = 0
        
        # Scene detection
        self.scene_history = []
        self.current_scene = None
        
        # Motion analysis
        self.prev_frame = None
        self.motion_history = []
        
    def _init_face_detector(self):
        """Initialize face detection model"""
        try:
            # Use OpenCV's DNN face detector
            model_path = Path(__file__).parent / "models" / "face_detection"
            prototxt = model_path / "deploy.prototxt"
            caffemodel = model_path / "res10_300x300_ssd_iter_140000.caffemodel"
            
            if prototxt.exists() and caffemodel.exists():
                self.face_detector = cv2.dnn.readNetFromCaffe(
                    str(prototxt), str(caffemodel)
                )
            else:
                # Fall back to Haar Cascade
                self.face_detector = cv2.CascadeClassifier(
                    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
                )
                self.use_dnn_face = False
                logger.info("Using Haar Cascade for face detection")
                return
                
            self.use_dnn_face = True
            
            # Try to use GPU if available
            if self.gpu_manager.initialized:
                self.face_detector.setPreferableBackend(cv2.dnn.DNN_BACKEND_CUDA)
                self.face_detector.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA)
                
        except Exception as e:
            logger.error(f"Error initializing face detector: {e}")
            self.face_detector = None
            
    def _init_object_detector(self):
        """Initialize object detection model"""
        try:
            # Use MobileNet SSD for object detection
            model_path = Path(__file__).parent / "models" / "object_detection"
            prototxt = model_path / "MobileNetSSD_deploy.prototxt"
            caffemodel = model_path / "MobileNetSSD_deploy.caffemodel"
            
            self.class_names = [
                "background", "aeroplane", "bicycle", "bird", "boat",
                "bottle", "bus", "car", "cat", "chair", "cow", "diningtable",
                "dog", "horse", "motorbike", "person", "pottedplant",
                "sheep", "sofa", "train", "tvmonitor"
            ]
            
            if prototxt.exists() and caffemodel.exists():
                self.object_detector = cv2.dnn.readNetFromCaffe(
                    str(prototxt), str(caffemodel)
                )
                
                # Try to use GPU if available
                if self.gpu_manager.initialized:
                    self.object_detector.setPreferableBackend(cv2.dnn.DNN_BACKEND_CUDA)
                    self.object_detector.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA)
            else:
                logger.warning("Object detection models not found")
                self.object_detector = None
                
        except Exception as e:
            logger.error(f"Error initializing object detector: {e}")
            self.object_detector = None
            
    def _init_scene_classifier(self):
        """Initialize scene classification model"""
        # For now, use simple heuristics based on detected objects
        # In production, would use a proper scene classification model
        self.scene_classifier = None
        
    def analyze_frame(self, frame: np.ndarray, frame_number: int, 
                     timestamp: float) -> AnalysisResult:
        """Analyze a single frame"""
        result = AnalysisResult(
            frame_number=frame_number,
            timestamp=timestamp,
            faces=[],
            objects=[]
        )
        
        # Detect faces
        if self.face_detector is not None:
            result.faces = self.detect_faces(frame)
            
        # Detect objects
        if self.object_detector is not None:
            result.objects = self.detect_objects(frame)
            
        # Analyze scene
        result.scene = self.classify_scene(frame, result.objects)
        
        # Analyze motion
        if self.prev_frame is not None:
            result.motion = self.analyze_motion(self.prev_frame, frame)
            
        # Categorize content
        result.content_category = self.categorize_content(result)
        
        # Update history
        self.prev_frame = frame.copy()
        
        return result
        
    def detect_faces(self, frame: np.ndarray) -> List[Face]:
        """Detect faces in frame"""
        faces = []
        
        if self.use_dnn_face:
            # DNN-based detection
            h, w = frame.shape[:2]
            blob = cv2.dnn.blobFromImage(
                cv2.resize(frame, (300, 300)), 
                1.0, (300, 300), (104.0, 177.0, 123.0)
            )
            
            self.face_detector.setInput(blob)
            detections = self.face_detector.forward()
            
            for i in range(detections.shape[2]):
                confidence = detections[0, 0, i, 2]
                if confidence > 0.5:
                    box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                    x, y, x2, y2 = box.astype("int")
                    
                    face = Face(
                        bbox=(x, y, x2-x, y2-y),
                        confidence=confidence
                    )
                    
                    # Assign face ID for tracking
                    face.face_id = self._track_face(face, frame)
                    faces.append(face)
                    
        else:
            # Haar Cascade detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            detected = self.face_detector.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5
            )
            
            for (x, y, w, h) in detected:
                face = Face(
                    bbox=(x, y, w, h),
                    confidence=1.0
                )
                face.face_id = self._track_face(face, frame)
                faces.append(face)
                
        return faces
        
    def detect_objects(self, frame: np.ndarray) -> List[Object]:
        """Detect objects in frame"""
        if self.object_detector is None:
            return []
            
        objects = []
        h, w = frame.shape[:2]
        
        # Create blob
        blob = cv2.dnn.blobFromImage(
            frame, 0.007843, (300, 300), 127.5
        )
        
        self.object_detector.setInput(blob)
        detections = self.object_detector.forward()
        
        for i in range(detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            if confidence > 0.3:
                idx = int(detections[0, 0, i, 1])
                if idx < len(self.class_names):
                    box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                    x, y, x2, y2 = box.astype("int")
                    
                    objects.append(Object(
                        bbox=(x, y, x2-x, y2-y),
                        label=self.class_names[idx],
                        confidence=confidence
                    ))
                    
        return objects
        
    def classify_scene(self, frame: np.ndarray, 
                      objects: List[Object]) -> Optional[Scene]:
        """Classify the scene type"""
        # Simple heuristic-based scene classification
        # In production, would use a proper scene classification model
        
        scene_type = "Other"
        confidence = 0.5
        
        # Count object types
        object_counts = defaultdict(int)
        for obj in objects:
            object_counts[obj.label] += 1
            
        # Determine scene type based on objects
        if object_counts["person"] > 2:
            scene_type = "Crowd"
            confidence = 0.8
        elif object_counts["person"] > 0:
            scene_type = "People"
            confidence = 0.8
        elif object_counts["car"] > 0 or object_counts["bus"] > 0:
            scene_type = "Urban"
            confidence = 0.7
        elif any(animal in object_counts for animal in ["cat", "dog", "bird", "cow", "sheep", "horse"]):
            scene_type = "Animals"
            confidence = 0.8
            
        # Check for scene changes
        if self.current_scene is None or self.current_scene.scene_type != scene_type:
            # New scene detected
            if self.current_scene:
                self.current_scene.end_frame = frame
                self.scene_history.append(self.current_scene)
                
            self.current_scene = Scene(
                start_frame=frame,
                end_frame=frame,
                scene_type=scene_type,
                confidence=confidence
            )
            
        return self.current_scene
        
    def analyze_motion(self, prev_frame: np.ndarray, 
                      curr_frame: np.ndarray) -> Motion:
        """Analyze motion between frames"""
        # Convert to grayscale
        prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
        curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)
        
        # Calculate optical flow
        flow = cv2.calcOpticalFlowFarneback(
            prev_gray, curr_gray, None, 
            0.5, 3, 15, 3, 5, 1.2, 0
        )
        
        # Calculate motion metrics
        magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])
        motion_intensity = np.mean(magnitude)
        
        # Determine dominant motion direction
        avg_angle = np.mean(angle[magnitude > 1])
        if avg_angle < np.pi/4 or avg_angle > 7*np.pi/4:
            direction = "right"
        elif avg_angle < 3*np.pi/4:
            direction = "down"
        elif avg_angle < 5*np.pi/4:
            direction = "left"
        else:
            direction = "up"
            
        return Motion(
            motion_vectors=flow,
            motion_intensity=float(motion_intensity),
            motion_direction=direction
        )
        
    def categorize_content(self, result: AnalysisResult) -> str:
        """Categorize content based on analysis"""
        # Simple categorization based on detected elements
        if result.faces:
            return "People"
            
        # Check objects
        object_labels = [obj.label for obj in result.objects]
        
        if any(animal in object_labels for animal in ["cat", "dog", "bird", "cow", "sheep", "horse"]):
            return "Animals"
        elif any(vehicle in object_labels for vehicle in ["car", "bus", "motorbike", "aeroplane", "train"]):
            return "Urban"
        elif result.scene and result.scene.scene_type in self.CONTENT_CATEGORIES:
            return result.scene.scene_type
            
        return "Other"
        
    def _track_face(self, face: Face, frame: np.ndarray) -> int:
        """Track face across frames"""
        # Simple tracking based on position
        # In production, would use proper face recognition
        
        x, y, w, h = face.bbox
        center = (x + w//2, y + h//2)
        
        # Find closest tracked face
        min_dist = float('inf')
        matched_id = None
        
        for face_id, tracked_center in self.face_tracker.items():
            dist = np.sqrt((center[0] - tracked_center[0])**2 + 
                          (center[1] - tracked_center[1])**2)
            if dist < min_dist and dist < 100:  # Max distance threshold
                min_dist = dist
                matched_id = face_id
                
        if matched_id is not None:
            # Update tracked position
            self.face_tracker[matched_id] = center
            return matched_id
        else:
            # New face
            face_id = self.next_face_id
            self.next_face_id += 1
            self.face_tracker[face_id] = center
            return face_id
            
    def analyze_video(self, video_path: Union[str, Path], 
                     sample_rate: int = 30) -> Dict[str, Any]:
        """Analyze entire video"""
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            logger.error(f"Failed to open video: {video_path}")
            return {}
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        results = []
        frame_count = 0
        
        # Reset tracking
        self.face_tracker = {}
        self.next_face_id = 0
        self.scene_history = []
        self.current_scene = None
        self.prev_frame = None
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                # Sample frames
                if frame_count % sample_rate == 0:
                    timestamp = frame_count / fps
                    result = self.analyze_frame(frame, frame_count, timestamp)
                    results.append(result)
                    
                frame_count += 1
                
                # Progress logging
                if frame_count % 1000 == 0:
                    progress = (frame_count / total_frames) * 100
                    logger.info(f"Analysis progress: {progress:.1f}%")
                    
        finally:
            cap.release()
            
        # Compile summary
        summary = self._compile_analysis_summary(results)
        
        return {
            'frame_results': results,
            'summary': summary,
            'total_frames': total_frames,
            'fps': fps,
            'duration': total_frames / fps
        }
        
    def _compile_analysis_summary(self, results: List[AnalysisResult]) -> Dict[str, Any]:
        """Compile analysis summary"""
        summary = {
            'total_faces_detected': 0,
            'unique_faces': len(self.face_tracker),
            'object_counts': defaultdict(int),
            'scene_types': defaultdict(int),
            'content_categories': defaultdict(int),
            'average_motion_intensity': 0,
            'motion_peaks': []
        }
        
        motion_intensities = []
        
        for result in results:
            summary['total_faces_detected'] += len(result.faces)
            
            for obj in result.objects:
                summary['object_counts'][obj.label] += 1
                
            if result.scene:
                summary['scene_types'][result.scene.scene_type] += 1
                
            if result.content_category:
                summary['content_categories'][result.content_category] += 1
                
            if result.motion:
                motion_intensities.append(result.motion.motion_intensity)
                
        # Calculate motion statistics
        if motion_intensities:
            summary['average_motion_intensity'] = np.mean(motion_intensities)
            
            # Find motion peaks
            threshold = np.percentile(motion_intensities, 90)
            for i, intensity in enumerate(motion_intensities):
                if intensity > threshold:
                    summary['motion_peaks'].append({
                        'frame': results[i].frame_number,
                        'timestamp': results[i].timestamp,
                        'intensity': intensity
                    })
                    
        return dict(summary)
        
    def export_analysis(self, analysis_result: Dict[str, Any], 
                       output_path: Union[str, Path]):
        """Export analysis results to JSON"""
        output_path = Path(output_path)
        
        # Convert numpy arrays and other non-serializable types
        def convert_to_serializable(obj):
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, (Face, Object, Scene, Motion)):
                return obj.__dict__
            elif isinstance(obj, AnalysisResult):
                return {
                    'frame_number': obj.frame_number,
                    'timestamp': obj.timestamp,
                    'faces': [f.__dict__ for f in obj.faces],
                    'objects': [o.__dict__ for o in obj.objects],
                    'scene': obj.scene.__dict__ if obj.scene else None,
                    'motion': {
                        'intensity': obj.motion.motion_intensity,
                        'direction': obj.motion.motion_direction
                    } if obj.motion else None,
                    'content_category': obj.content_category
                }
            return obj
            
        # Prepare export data
        export_data = {
            'summary': analysis_result.get('summary', {}),
            'total_frames': analysis_result.get('total_frames', 0),
            'fps': analysis_result.get('fps', 0),
            'duration': analysis_result.get('duration', 0),
            'frame_samples': [
                convert_to_serializable(r) 
                for r in analysis_result.get('frame_results', [])[:100]  # Limit to 100 samples
            ]
        }
        
        # Write to file
        with open(output_path, 'w') as f:
            json.dump(export_data, f, indent=2, default=convert_to_serializable)
            
        logger.info(f"Analysis exported to {output_path}")
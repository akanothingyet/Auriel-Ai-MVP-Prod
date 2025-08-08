"""
InsightFace Detection Engine - High-precision face detection
Implements InsightFace for 99.83% accuracy face detection
"""

import numpy as np
import torch
import cv2
import logging
from typing import List, Optional, Dict, Any, Tuple
from pathlib import Path
import time
from datetime import datetime

# InsightFace imports
try:
    import insightface
    from insightface.app import FaceAnalysis
    from insightface.data import get_image as ins_get_image
    INSIGHTFACE_AVAILABLE = True
except ImportError:
    INSIGHTFACE_AVAILABLE = False
    logging.warning("InsightFace not available. Install with: pip install insightface")

from .face_emotion_models import (
    FaceDetection, 
    FaceQuality,
    INSIGHTFACE_MODELS
)

logger = logging.getLogger(__name__)

class FaceDetectionEngine:
    """High-precision face detection using InsightFace"""
    
    def __init__(
        self, 
        model_name: str = "buffalo_l",
        use_gpu: bool = True,
        max_num: int = 10,
        det_thresh: float = 0.5,
        det_size: Tuple[int, int] = (640, 640)
    ):
        """
        Initialize InsightFace detection engine
        
        Args:
            model_name: InsightFace model variant (buffalo_l, buffalo_m, buffalo_s)
            use_gpu: Whether to use GPU acceleration
            max_num: Maximum number of faces to detect per image
            det_thresh: Detection confidence threshold
            det_size: Input size for detection model
        """
        
        if not INSIGHTFACE_AVAILABLE:
            raise ImportError("InsightFace not available. Install with: pip install insightface")
        
        self.model_name = model_name
        self.use_gpu = use_gpu
        self.max_num = max_num
        self.det_thresh = det_thresh
        self.det_size = det_size
        
        # Model configuration
        self.model_config = INSIGHTFACE_MODELS.get(model_name, INSIGHTFACE_MODELS["buffalo_l"])
        
        # Initialize face analysis app
        self.app = None
        self.device = "cuda" if use_gpu and torch.cuda.is_available() else "cpu"
        
        # Performance tracking
        self.detection_times = []
        self.total_detections = 0
        
        logger.info(f"Initialized FaceDetectionEngine with model: {model_name}, device: {self.device}")
    
    async def initialize(self) -> None:
        """Initialize the InsightFace model"""
        
        try:
            start_time = time.time()
            
            # Initialize FaceAnalysis with specific model
            providers = ['CUDAExecutionProvider', 'CPUExecutionProvider'] if self.use_gpu else ['CPUExecutionProvider']
            
            self.app = FaceAnalysis(
                name=self.model_name,
                providers=providers
            )
            
            # Prepare the model
            self.app.prepare(
                ctx_id=0 if self.use_gpu else -1,
                det_thresh=self.det_thresh,
                det_size=self.det_size
            )
            
            init_time = time.time() - start_time
            logger.info(f"InsightFace model initialized in {init_time:.2f}s")
            
            # Warm up the model with a test image
            await self._warmup_model()
            
        except Exception as e:
            logger.error(f"Failed to initialize InsightFace model: {e}")
            raise
    
    async def _warmup_model(self) -> None:
        """Warm up the model with a test detection"""
        
        try:
            # Create a dummy image for warmup
            test_image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            
            # Perform test detection
            _ = self.app.get(test_image)
            
            logger.info("Model warmup completed")
            
        except Exception as e:
            logger.warning(f"Model warmup failed: {e}")
    
    async def detect_faces(
        self, 
        image: np.ndarray,
        min_face_size: int = 80,
        max_faces: Optional[int] = None
    ) -> List[FaceDetection]:
        """
        Detect faces in image with high precision
        
        Args:
            image: Input image as numpy array (BGR format)
            min_face_size: Minimum face size in pixels
            max_faces: Maximum number of faces to detect
            
        Returns:
            List of FaceDetection objects with detailed face information
        """
        
        if self.app is None:
            raise RuntimeError("FaceDetectionEngine not initialized. Call initialize() first.")
        
        start_time = time.time()
        
        try:
            # Ensure image is in correct format
            if len(image.shape) != 3 or image.shape[2] != 3:
                raise ValueError("Image must be 3-channel BGR format")
            
            # Detect faces using InsightFace
            faces = self.app.get(image)
            
            # Process detections
            face_detections = []
            max_faces = max_faces or self.max_num
            
            for i, face in enumerate(faces[:max_faces]):
                # Extract bounding box
                bbox = face.bbox.astype(int)
                x1, y1, x2, y2 = bbox
                
                # Calculate face dimensions
                face_width = x2 - x1
                face_height = y2 - y1
                face_size = min(face_width, face_height)
                
                # Skip faces that are too small
                if face_size < min_face_size:
                    continue
                
                # Calculate quality metrics
                quality_metrics = self._calculate_face_quality(image, bbox, face)
                
                # Create FaceDetection object
                detection = FaceDetection(
                    bbox=(x1, y1, x2, y2),
                    confidence=float(face.det_score),
                    face_id=f"face_{i}_{int(time.time() * 1000)}",
                    
                    # Face attributes (if available)
                    age=int(face.age) if hasattr(face, 'age') else None,
                    gender=face.gender if hasattr(face, 'gender') else None,
                    race=face.race if hasattr(face, 'race') else None,
                    
                    # Quality metrics
                    quality_score=quality_metrics['overall_quality'],
                    quality_level=quality_metrics['quality_level'],
                    blur_score=quality_metrics['blur_score'],
                    brightness_score=quality_metrics['brightness_score'],
                    resolution_score=quality_metrics['resolution_score'],
                    
                    # Detection metadata
                    detection_model=f"insightface_{self.model_name}",
                    detection_time=0.0  # Will be set below
                )
                
                face_detections.append(detection)
            
            # Calculate detection time
            detection_time = time.time() - start_time
            
            # Update detection times for all faces
            for detection in face_detections:
                detection.detection_time = detection_time
            
            # Update performance tracking
            self.detection_times.append(detection_time)
            self.total_detections += len(face_detections)
            
            logger.debug(f"Detected {len(face_detections)} faces in {detection_time:.3f}s")
            
            return face_detections
            
        except Exception as e:
            logger.error(f"Face detection failed: {e}")
            raise
    
    def _calculate_face_quality(
        self, 
        image: np.ndarray, 
        bbox: np.ndarray, 
        face_obj: Any
    ) -> Dict[str, Any]:
        """Calculate comprehensive face quality metrics"""
        
        x1, y1, x2, y2 = bbox
        face_crop = image[y1:y2, x1:x2]
        
        if face_crop.size == 0:
            return self._default_quality_metrics()
        
        try:
            # Resolution score (based on face size)
            face_width = x2 - x1
            face_height = y2 - y1
            face_area = face_width * face_height
            resolution_score = min(1.0, face_area / (200 * 200))  # Normalized to 200x200 reference
            
            # Blur detection using Laplacian variance
            gray_face = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
            laplacian_var = cv2.Laplacian(gray_face, cv2.CV_64F).var()
            blur_score = min(1.0, laplacian_var / 500.0)  # Normalized threshold
            
            # Brightness analysis
            brightness = np.mean(gray_face)
            # Optimal brightness is around 127 (middle gray)
            brightness_score = 1.0 - abs(brightness - 127) / 127
            
            # Overall quality calculation
            overall_quality = (resolution_score * 0.4 + blur_score * 0.4 + brightness_score * 0.2)
            
            # Determine quality level
            if overall_quality >= 0.8:
                quality_level = FaceQuality.EXCELLENT
            elif overall_quality >= 0.6:
                quality_level = FaceQuality.GOOD
            elif overall_quality >= 0.4:
                quality_level = FaceQuality.FAIR
            else:
                quality_level = FaceQuality.POOR
            
            return {
                'overall_quality': overall_quality,
                'quality_level': quality_level,
                'resolution_score': resolution_score,
                'blur_score': blur_score,
                'brightness_score': brightness_score
            }
            
        except Exception as e:
            logger.warning(f"Quality calculation failed: {e}")
            return self._default_quality_metrics()
    
    def _default_quality_metrics(self) -> Dict[str, Any]:
        """Return default quality metrics when calculation fails"""
        
        return {
            'overall_quality': 0.5,
            'quality_level': FaceQuality.FAIR,
            'resolution_score': 0.5,
            'blur_score': 0.5,
            'brightness_score': 0.5
        }
    
    async def detect_faces_batch(
        self,
        images: List[np.ndarray],
        min_face_size: int = 80,
        max_faces: Optional[int] = None
    ) -> List[List[FaceDetection]]:
        """
        Batch face detection for multiple images
        
        Args:
            images: List of input images
            min_face_size: Minimum face size in pixels  
            max_faces: Maximum faces per image
            
        Returns:
            List of face detection lists (one per image)
        """
        
        results = []
        
        for i, image in enumerate(images):
            try:
                detections = await self.detect_faces(image, min_face_size, max_faces)
                results.append(detections)
                
            except Exception as e:
                logger.error(f"Batch detection failed for image {i}: {e}")
                results.append([])  # Empty result for failed image
        
        return results
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance statistics"""
        
        if not self.detection_times:
            return {'status': 'no_data'}
        
        avg_detection_time = np.mean(self.detection_times)
        fps = 1.0 / avg_detection_time if avg_detection_time > 0 else 0
        
        return {
            'model_name': self.model_name,
            'model_accuracy': self.model_config['accuracy'],
            'device': self.device,
            'total_detections': self.total_detections,
            'total_images_processed': len(self.detection_times),
            'average_detection_time': avg_detection_time,
            'fps': fps,
            'min_detection_time': min(self.detection_times),
            'max_detection_time': max(self.detection_times)
        }
    
    def reset_performance_tracking(self) -> None:
        """Reset performance tracking metrics"""
        
        self.detection_times = []
        self.total_detections = 0
        logger.info("Performance tracking reset")
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information and capabilities"""
        
        return {
            'model_name': self.model_name,
            'model_config': self.model_config,
            'detection_threshold': self.det_thresh,
            'max_faces': self.max_num,
            'detection_size': self.det_size,
            'device': self.device,
            'initialized': self.app is not None
        }
    
    def __del__(self):
        """Cleanup resources"""
        
        if hasattr(self, 'app') and self.app is not None:
            try:
                # Cleanup any GPU memory if needed
                if self.use_gpu and torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass
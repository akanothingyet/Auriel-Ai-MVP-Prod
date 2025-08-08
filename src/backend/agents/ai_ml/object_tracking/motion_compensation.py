"""
Motion Compensation Module for Object Tracking
Checkpoint 9.2: Camera motion compensation algorithms

Features:
- Optical flow-based camera motion estimation
- Background motion compensation
- Stabilization for tracking accuracy
- Global motion vector calculation
- Frame-to-frame transformation estimation
"""

import logging
import time
from typing import Tuple, Dict, Any, Optional, List
import numpy as np
import cv2
from dataclasses import dataclass

@dataclass
class MotionVector:
    """Represents camera motion between frames"""
    translation_x: float
    translation_y: float
    rotation: float
    scale: float
    confidence: float
    
@dataclass
class MotionCompensationResult:
    """Result of motion compensation processing"""
    motion_vector: MotionVector
    compensated_frame: Optional[np.ndarray]
    feature_points: List[Tuple[float, float]]
    processing_time: float
    
class MotionCompensator:
    """
    Advanced camera motion compensation for object tracking
    
    Uses optical flow and feature matching to estimate and compensate
    for camera movement, improving tracking accuracy across frames.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Previous frame data
        self.prev_frame = None
        self.prev_gray = None
        self.prev_features = None
        
        # Feature detection parameters
        self.feature_params = {
            'maxCorners': 200,
            'qualityLevel': 0.01,
            'minDistance': 10,
            'blockSize': 3
        }
        
        # Lucas-Kanade optical flow parameters
        self.lk_params = {
            'winSize': (15, 15),
            'maxLevel': 3,
            'criteria': (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01)
        }
        
        # Motion smoothing buffer
        self.motion_history: List[MotionVector] = []
        self.history_size = 10
        
        # Performance tracking
        self.processing_times: List[float] = []

    def estimate_camera_motion(
        self,
        current_frame: np.ndarray,
        frame_number: int
    ) -> MotionCompensationResult:
        """
        Estimate camera motion between current and previous frame
        
        Args:
            current_frame: Current video frame
            frame_number: Frame sequence number
            
        Returns:
            MotionCompensationResult with motion estimation
        """
        start_time = time.time()
        
        try:
            current_gray = cv2.cvtColor(current_frame, cv2.COLOR_BGR2GRAY)
            
            if self.prev_gray is None:
                # First frame - initialize
                self.prev_gray = current_gray.copy()
                self.prev_features = self._detect_features(current_gray)
                
                return MotionCompensationResult(
                    motion_vector=MotionVector(0, 0, 0, 1.0, 1.0),
                    compensated_frame=current_frame,
                    feature_points=[],
                    processing_time=time.time() - start_time
                )
            
            # Detect features in current frame
            current_features = self._detect_features(current_gray)
            
            # Calculate optical flow
            motion_vector, feature_points = self._calculate_motion_vector(
                self.prev_gray, current_gray, self.prev_features, current_features
            )
            
            # Smooth motion using history
            smoothed_motion = self._smooth_motion(motion_vector)
            
            # Apply motion compensation if requested
            compensated_frame = self._compensate_frame(current_frame, smoothed_motion)
            
            # Update state
            self.prev_gray = current_gray.copy()
            self.prev_features = current_features
            
            processing_time = time.time() - start_time
            self.processing_times.append(processing_time)
            
            if len(self.processing_times) > 100:
                self.processing_times = self.processing_times[-100:]
            
            return MotionCompensationResult(
                motion_vector=smoothed_motion,
                compensated_frame=compensated_frame,
                feature_points=feature_points,
                processing_time=processing_time
            )
            
        except Exception as e:
            self.logger.error(f"Error in camera motion estimation: {e}")
            return MotionCompensationResult(
                motion_vector=MotionVector(0, 0, 0, 1.0, 0.0),
                compensated_frame=current_frame,
                feature_points=[],
                processing_time=time.time() - start_time
            )

    def _detect_features(self, gray_frame: np.ndarray) -> np.ndarray:
        """Detect corner features for tracking"""
        try:
            # Use goodFeaturesToTrack for robust corner detection
            corners = cv2.goodFeaturesToTrack(
                gray_frame,
                mask=None,
                **self.feature_params
            )
            
            return corners if corners is not None else np.array([])
            
        except Exception as e:
            self.logger.warning(f"Feature detection failed: {e}")
            return np.array([])

    def _calculate_motion_vector(
        self,
        prev_gray: np.ndarray,
        curr_gray: np.ndarray,
        prev_features: np.ndarray,
        curr_features: np.ndarray
    ) -> Tuple[MotionVector, List[Tuple[float, float]]]:
        """Calculate camera motion vector using optical flow"""
        
        if len(prev_features) == 0:
            return MotionVector(0, 0, 0, 1.0, 0.0), []
        
        try:
            # Calculate optical flow using Lucas-Kanade method
            next_pts, status, error = cv2.calcOpticalFlowPyrLK(
                prev_gray, curr_gray, prev_features, None, **self.lk_params
            )
            
            # Filter good points
            good_prev = prev_features[status == 1]
            good_next = next_pts[status == 1]
            
            if len(good_prev) < 4:
                return MotionVector(0, 0, 0, 1.0, 0.0), []
            
            # Calculate transformation matrix (affine)
            transform_matrix = cv2.estimateAffine2D(
                good_prev, good_next, 
                method=cv2.RANSAC,
                ransacReprojThreshold=5.0
            )[0]
            
            if transform_matrix is not None:
                # Extract motion parameters
                dx = transform_matrix[0, 2]
                dy = transform_matrix[1, 2]
                
                # Calculate rotation angle
                rotation = np.arctan2(transform_matrix[1, 0], transform_matrix[0, 0])
                
                # Calculate scale factor
                scale_x = np.sqrt(transform_matrix[0, 0]**2 + transform_matrix[1, 0]**2)
                scale_y = np.sqrt(transform_matrix[0, 1]**2 + transform_matrix[1, 1]**2)
                scale = (scale_x + scale_y) / 2
                
                # Calculate confidence based on inlier ratio
                confidence = len(good_prev) / len(prev_features) if len(prev_features) > 0 else 0.0
                
                motion_vector = MotionVector(
                    translation_x=dx,
                    translation_y=dy,
                    rotation=rotation,
                    scale=scale,
                    confidence=confidence
                )
                
                # Convert feature points to list format
                feature_points = [(float(pt[0]), float(pt[1])) for pt in good_next]
                
                return motion_vector, feature_points
            else:
                return MotionVector(0, 0, 0, 1.0, 0.0), []
                
        except Exception as e:
            self.logger.warning(f"Motion vector calculation failed: {e}")
            return MotionVector(0, 0, 0, 1.0, 0.0), []

    def _smooth_motion(self, current_motion: MotionVector) -> MotionVector:
        """Smooth motion using temporal filtering"""
        
        # Add to history
        self.motion_history.append(current_motion)
        if len(self.motion_history) > self.history_size:
            self.motion_history.pop(0)
        
        if len(self.motion_history) == 1:
            return current_motion
        
        # Calculate exponentially weighted moving average
        weights = np.exp(np.linspace(-2, 0, len(self.motion_history)))
        weights /= np.sum(weights)
        
        smoothed_dx = sum(mv.translation_x * w for mv, w in zip(self.motion_history, weights))
        smoothed_dy = sum(mv.translation_y * w for mv, w in zip(self.motion_history, weights))
        smoothed_rotation = sum(mv.rotation * w for mv, w in zip(self.motion_history, weights))
        smoothed_scale = sum(mv.scale * w for mv, w in zip(self.motion_history, weights))
        
        # Average confidence
        avg_confidence = np.mean([mv.confidence for mv in self.motion_history])
        
        return MotionVector(
            translation_x=smoothed_dx,
            translation_y=smoothed_dy,
            rotation=smoothed_rotation,
            scale=smoothed_scale,
            confidence=avg_confidence
        )

    def _compensate_frame(
        self,
        frame: np.ndarray,
        motion: MotionVector
    ) -> np.ndarray:
        """Apply motion compensation to stabilize frame"""
        
        try:
            h, w = frame.shape[:2]
            
            # Create inverse transformation matrix
            # We apply inverse motion to compensate for camera movement
            cos_r = np.cos(-motion.rotation)
            sin_r = np.sin(-motion.rotation)
            inv_scale = 1.0 / motion.scale if motion.scale > 0.1 else 1.0
            
            # Inverse transformation matrix
            transform_matrix = np.array([
                [cos_r * inv_scale, -sin_r * inv_scale, -motion.translation_x],
                [sin_r * inv_scale, cos_r * inv_scale, -motion.translation_y]
            ], dtype=np.float32)
            
            # Apply transformation
            compensated = cv2.warpAffine(
                frame, transform_matrix, (w, h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REFLECT
            )
            
            return compensated
            
        except Exception as e:
            self.logger.warning(f"Frame compensation failed: {e}")
            return frame

    def get_motion_statistics(self) -> Dict[str, Any]:
        """Get motion analysis statistics"""
        if not self.motion_history:
            return {
                "avg_translation": 0.0,
                "avg_rotation": 0.0,
                "avg_scale": 1.0,
                "motion_stability": 1.0,
                "processing_fps": 0.0
            }
        
        translations = [np.sqrt(mv.translation_x**2 + mv.translation_y**2) 
                       for mv in self.motion_history]
        rotations = [abs(mv.rotation) for mv in self.motion_history]
        scales = [mv.scale for mv in self.motion_history]
        
        # Motion stability (inverse of motion variance)
        translation_var = np.var(translations) if translations else 0
        stability = 1.0 / (1.0 + translation_var)
        
        # Processing performance
        avg_processing_time = np.mean(self.processing_times) if self.processing_times else 0
        processing_fps = 1.0 / avg_processing_time if avg_processing_time > 0 else 0
        
        return {
            "avg_translation": np.mean(translations),
            "avg_rotation": np.mean(rotations),
            "avg_scale": np.mean(scales),
            "motion_stability": stability,
            "processing_fps": processing_fps,
            "frames_processed": len(self.motion_history)
        }

    def reset(self):
        """Reset motion compensation state"""
        self.prev_frame = None
        self.prev_gray = None  
        self.prev_features = None
        self.motion_history.clear()
        self.processing_times.clear()
        self.logger.info("Motion compensator reset")
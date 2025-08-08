import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional, NamedTuple
import logging
from dataclasses import dataclass
import time
import json
from scipy import ndimage
from sklearn.cluster import DBSCAN
import matplotlib.pyplot as plt

@dataclass
class MotionVector:
    """Individual motion vector with spatial and temporal properties."""
    start_point: Tuple[int, int]
    end_point: Tuple[int, int]
    magnitude: float
    angle: float  # In radians
    confidence: float
    temporal_consistency: float

@dataclass
class MotionRegion:
    """Coherent motion region with unified movement patterns."""
    center: Tuple[float, float]
    bounding_box: Tuple[int, int, int, int]  # (x, y, width, height)
    average_velocity: Tuple[float, float]
    motion_vectors: List[MotionVector]
    coherence_score: float
    region_area: int
    motion_type: str  # 'linear', 'rotational', 'divergent', 'convergent', 'random'

@dataclass
class CameraMotion:
    """Detected camera movement patterns."""
    motion_type: str  # 'static', 'pan', 'tilt', 'zoom', 'rotation', 'translation'
    magnitude: float
    direction: Tuple[float, float]  # Normalized direction vector
    confidence: float
    stability_score: float

@dataclass
class OpticalFlowResult:
    """Comprehensive optical flow analysis result."""
    frame_id: int
    timestamp: float
    motion_vectors: List[MotionVector]
    motion_regions: List[MotionRegion]
    camera_motion: CameraMotion
    overall_motion_intensity: float
    dominant_motion_direction: Tuple[float, float]
    motion_complexity: float
    temporal_consistency: float
    processing_time: float

class OpticalFlowAnalyzer:
    """
    Advanced Optical Flow Motion Tracking System
    
    Provides comprehensive motion analysis with:
    - Lucas-Kanade and Farneback optical flow algorithms
    - Motion vector clustering and region analysis
    - Camera motion detection and compensation
    - Temporal consistency tracking
    - Motion pattern classification
    - Performance optimization for real-time processing
    
    Superior to OpusClip's basic motion detection with detailed trajectory analysis.
    """
    
    MOTION_TYPES = {
        'linear': 'Consistent linear movement',
        'rotational': 'Circular or rotational motion',
        'divergent': 'Outward radiating motion',
        'convergent': 'Inward converging motion',
        'oscillating': 'Back and forth motion',
        'random': 'Chaotic or random motion',
        'static': 'Minimal motion detected'
    }
    
    CAMERA_MOTIONS = {
        'static': 'Stationary camera',
        'pan': 'Horizontal camera movement',
        'tilt': 'Vertical camera movement',
        'zoom': 'Zoom in/out motion',
        'rotation': 'Camera rotation',
        'translation': 'Camera translation',
        'shake': 'Camera shake/instability'
    }
    
    def __init__(self, 
                 flow_method: str = "farneback",
                 feature_params: Optional[Dict] = None,
                 flow_params: Optional[Dict] = None,
                 motion_threshold: float = 0.5):
        """
        Initialize Optical Flow Analysis System.
        
        Args:
            flow_method: Flow algorithm ("lucas_kanade", "farneback", "rlof")
            feature_params: Parameters for corner detection (Lucas-Kanade)
            flow_params: Parameters for optical flow calculation
            motion_threshold: Minimum motion magnitude to consider significant
        """
        self.flow_method = flow_method
        self.motion_threshold = motion_threshold
        
        # Initialize logging
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        
        # Configure algorithm parameters
        self.feature_params = feature_params or {
            'maxCorners': 1000,
            'qualityLevel': 0.01,
            'minDistance': 10,
            'blockSize': 7
        }
        
        self.flow_params = flow_params or {
            'winSize': (15, 15),
            'maxLevel': 2,
            'criteria': (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03)
        }
        
        self.farneback_params = {
            'pyr_scale': 0.5,
            'levels': 3,
            'winsize': 15,
            'iterations': 3,
            'poly_n': 5,
            'poly_sigma': 1.2,
            'flags': 0
        }
        
        # Motion tracking state
        self.previous_frame = None
        self.previous_features = None
        self.motion_history = []
        self.camera_motion_history = []
        
        # Performance tracking
        self.analysis_history = []
        self.performance_stats = {
            'total_analyses': 0,
            'avg_processing_time': 0.0,
            'avg_motion_vectors': 0.0,
            'motion_type_distribution': {},
            'camera_motion_distribution': {}
        }
        
        self.logger.info(f"Optical Flow Analyzer initialized with {flow_method} method")
    
    def analyze_motion(self, frame: np.ndarray, frame_id: int = 0) -> OpticalFlowResult:
        """
        Analyze motion in a single frame using optical flow.
        
        Args:
            frame: Input frame as numpy array (BGR format)
            frame_id: Frame identifier for tracking
            
        Returns:
            OpticalFlowResult with comprehensive motion analysis
        """
        start_time = time.time()
        
        try:
            # Convert to grayscale for optical flow
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            height, width = gray.shape
            
            # Initialize result with defaults
            motion_vectors = []
            motion_regions = []
            camera_motion = CameraMotion(
                motion_type='static',
                magnitude=0.0,
                direction=(0.0, 0.0),
                confidence=0.0,
                stability_score=1.0
            )
            
            if self.previous_frame is not None:
                # Calculate optical flow
                if self.flow_method == "lucas_kanade":
                    motion_vectors = self._calculate_lucas_kanade_flow(gray)
                elif self.flow_method == "farneback":
                    motion_vectors = self._calculate_farneback_flow(gray)
                else:
                    self.logger.warning(f"Unknown flow method: {self.flow_method}, using Farneback")
                    motion_vectors = self._calculate_farneback_flow(gray)
                
                # Analyze motion patterns
                motion_regions = self._cluster_motion_vectors(motion_vectors)
                camera_motion = self._detect_camera_motion(motion_vectors, width, height)
            
            # Calculate overall motion metrics
            overall_intensity = self._calculate_motion_intensity(motion_vectors)
            dominant_direction = self._get_dominant_direction(motion_vectors)
            motion_complexity = self._calculate_motion_complexity(motion_regions)
            temporal_consistency = self._calculate_temporal_consistency(motion_vectors)
            
            processing_time = time.time() - start_time
            
            # Create result
            result = OpticalFlowResult(
                frame_id=frame_id,
                timestamp=time.time(),
                motion_vectors=motion_vectors,
                motion_regions=motion_regions,
                camera_motion=camera_motion,
                overall_motion_intensity=overall_intensity,
                dominant_motion_direction=dominant_direction,
                motion_complexity=motion_complexity,
                temporal_consistency=temporal_consistency,
                processing_time=processing_time
            )
            
            # Update state
            self.previous_frame = gray.copy()
            self._update_motion_history(result)
            self._update_performance_stats(result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Motion analysis failed: {e}")
            return OpticalFlowResult(
                frame_id=frame_id,
                timestamp=time.time(),
                motion_vectors=[],
                motion_regions=[],
                camera_motion=CameraMotion('static', 0.0, (0.0, 0.0), 0.0, 1.0),
                overall_motion_intensity=0.0,
                dominant_motion_direction=(0.0, 0.0),
                motion_complexity=0.0,
                temporal_consistency=0.0,
                processing_time=time.time() - start_time
            )
    
    def _calculate_lucas_kanade_flow(self, gray: np.ndarray) -> List[MotionVector]:
        """Calculate optical flow using Lucas-Kanade method."""
        motion_vectors = []
        
        try:
            if self.previous_features is None:
                # Detect corners for tracking
                corners = cv2.goodFeaturesToTrack(
                    self.previous_frame, **self.feature_params
                )
                self.previous_features = corners
            
            if self.previous_features is not None and len(self.previous_features) > 0:
                # Calculate optical flow
                next_features, status, error = cv2.calcOpticalFlowPyrLK(
                    self.previous_frame, gray, self.previous_features, None, **self.flow_params
                )
                
                # Filter good points
                good_new = next_features[status == 1]
                good_old = self.previous_features[status == 1]
                
                # Create motion vectors
                for (x1, y1), (x2, y2) in zip(good_old, good_new):
                    dx = x2 - x1
                    dy = y2 - y1
                    magnitude = np.sqrt(dx*dx + dy*dy)
                    
                    if magnitude > self.motion_threshold:
                        angle = np.arctan2(dy, dx)
                        confidence = 1.0 - min(error[len(motion_vectors)] if len(motion_vectors) < len(error) else 1.0, 1.0)
                        
                        motion_vector = MotionVector(
                            start_point=(int(x1), int(y1)),
                            end_point=(int(x2), int(y2)),
                            magnitude=magnitude,
                            angle=angle,
                            confidence=confidence,
                            temporal_consistency=self._calculate_vector_consistency((x1, y1), (dx, dy))
                        )
                        motion_vectors.append(motion_vector)
                
                # Update features for next frame
                self.previous_features = good_new.reshape(-1, 1, 2) if len(good_new) > 0 else None
            
        except Exception as e:
            self.logger.warning(f"Lucas-Kanade flow calculation failed: {e}")
            self.previous_features = None
        
        return motion_vectors
    
    def _calculate_farneback_flow(self, gray: np.ndarray) -> List[MotionVector]:
        """Calculate dense optical flow using Farneback method."""
        motion_vectors = []
        
        try:
            # Calculate dense optical flow
            flow = cv2.calcOpticalFlowPyrLK(
                self.previous_frame, gray, None, None, **self.farneback_params
            )
            
            # Sample flow field to create motion vectors
            h, w = flow.shape[:2]
            step_size = 10  # Sample every 10 pixels
            
            for y in range(0, h, step_size):
                for x in range(0, w, step_size):
                    dx, dy = flow[y, x]
                    magnitude = np.sqrt(dx*dx + dy*dy)
                    
                    if magnitude > self.motion_threshold:
                        angle = np.arctan2(dy, dx)
                        
                        # Estimate confidence based on local flow consistency
                        confidence = self._estimate_flow_confidence(flow, x, y, step_size)
                        
                        motion_vector = MotionVector(
                            start_point=(x, y),
                            end_point=(int(x + dx), int(y + dy)),
                            magnitude=magnitude,
                            angle=angle,
                            confidence=confidence,
                            temporal_consistency=self._calculate_vector_consistency((x, y), (dx, dy))
                        )
                        motion_vectors.append(motion_vector)
            
        except Exception as e:
            self.logger.warning(f"Farneback flow calculation failed: {e}")
        
        return motion_vectors
    
    def _estimate_flow_confidence(self, flow: np.ndarray, x: int, y: int, window_size: int) -> float:
        """Estimate confidence of flow vector based on local consistency."""
        try:
            h, w = flow.shape[:2]
            
            # Define local window
            x1 = max(0, x - window_size)
            x2 = min(w, x + window_size)
            y1 = max(0, y - window_size)
            y2 = min(h, y + window_size)
            
            # Calculate local flow statistics
            local_flow = flow[y1:y2, x1:x2]
            local_magnitudes = np.sqrt(local_flow[:,:,0]**2 + local_flow[:,:,1]**2)
            
            if local_magnitudes.size > 0:
                consistency = 1.0 - (np.std(local_magnitudes) / (np.mean(local_magnitudes) + 1e-6))
                return max(0.0, min(1.0, consistency))
            
            return 0.5
            
        except Exception:
            return 0.5
    
    def _cluster_motion_vectors(self, motion_vectors: List[MotionVector]) -> List[MotionRegion]:
        """Cluster motion vectors into coherent regions."""
        if not motion_vectors:
            return []
        
        try:
            # Extract positions and velocities for clustering
            positions = np.array([[mv.start_point[0], mv.start_point[1]] for mv in motion_vectors])
            velocities = np.array([[mv.end_point[0] - mv.start_point[0], 
                                  mv.end_point[1] - mv.start_point[1]] for mv in motion_vectors])
            
            # Combine spatial and velocity features for clustering
            features = np.hstack([
                positions / 100.0,  # Normalize spatial coordinates
                velocities / 10.0   # Normalize velocity
            ])
            
            # DBSCAN clustering
            clustering = DBSCAN(eps=0.5, min_samples=3).fit(features)
            labels = clustering.labels_
            
            motion_regions = []
            
            # Create motion regions from clusters
            for cluster_id in set(labels):
                if cluster_id == -1:  # Skip noise points
                    continue
                
                cluster_mask = labels == cluster_id
                cluster_vectors = [mv for i, mv in enumerate(motion_vectors) if cluster_mask[i]]
                cluster_positions = positions[cluster_mask]
                cluster_velocities = velocities[cluster_mask]
                
                # Calculate region properties
                center_x = np.mean(cluster_positions[:, 0])
                center_y = np.mean(cluster_positions[:, 1])
                
                min_x, max_x = np.min(cluster_positions[:, 0]), np.max(cluster_positions[:, 0])
                min_y, max_y = np.min(cluster_positions[:, 1]), np.max(cluster_positions[:, 1])
                
                avg_velocity = (np.mean(cluster_velocities[:, 0]), np.mean(cluster_velocities[:, 1]))
                
                # Calculate coherence score
                velocity_std = np.std(cluster_velocities, axis=0)
                coherence = 1.0 / (1.0 + np.mean(velocity_std))
                
                # Classify motion type
                motion_type = self._classify_motion_pattern(cluster_velocities)
                
                region = MotionRegion(
                    center=(center_x, center_y),
                    bounding_box=(int(min_x), int(min_y), int(max_x - min_x), int(max_y - min_y)),
                    average_velocity=avg_velocity,
                    motion_vectors=cluster_vectors,
                    coherence_score=coherence,
                    region_area=len(cluster_vectors),
                    motion_type=motion_type
                )
                motion_regions.append(region)
            
            return motion_regions
            
        except Exception as e:
            self.logger.warning(f"Motion clustering failed: {e}")
            return []
    
    def _classify_motion_pattern(self, velocities: np.ndarray) -> str:
        """Classify motion pattern based on velocity vectors."""
        if len(velocities) == 0:
            return 'static'
        
        try:
            # Calculate velocity statistics
            avg_velocity = np.mean(velocities, axis=0)
            velocity_magnitudes = np.sqrt(velocities[:, 0]**2 + velocities[:, 1]**2)
            avg_magnitude = np.mean(velocity_magnitudes)
            
            if avg_magnitude < self.motion_threshold:
                return 'static'
            
            # Calculate motion coherence
            velocity_angles = np.arctan2(velocities[:, 1], velocities[:, 0])
            angle_std = np.std(velocity_angles)
            
            # Check for rotational motion
            if self._detect_rotational_motion(velocities):
                return 'rotational'
            
            # Check for divergent/convergent motion
            divergence = self._calculate_divergence(velocities)
            if abs(divergence) > 0.5:
                return 'divergent' if divergence > 0 else 'convergent'
            
            # Check for oscillating motion
            if self._detect_oscillating_motion(velocities):
                return 'oscillating'
            
            # Check for linear motion
            if angle_std < 0.5:  # Low angle variation
                return 'linear'
            
            return 'random'
            
        except Exception:
            return 'random'
    
    def _detect_rotational_motion(self, velocities: np.ndarray) -> bool:
        """Detect if motion pattern is rotational."""
        try:
            # Check if velocities form a rotational pattern
            # This is a simplified check - could be enhanced with more sophisticated analysis
            angles = np.arctan2(velocities[:, 1], velocities[:, 0])
            angle_diffs = np.diff(np.sort(angles))
            
            # Look for consistent angular spacing
            return np.std(angle_diffs) < 0.3
            
        except Exception:
            return False
    
    def _calculate_divergence(self, velocities: np.ndarray) -> float:
        """Calculate divergence of velocity field."""
        try:
            # Simplified divergence calculation
            # In a real implementation, this would use proper spatial derivatives
            center = np.mean(velocities, axis=0)
            radial_velocities = []
            
            for vel in velocities:
                # Calculate radial component
                radial = np.dot(vel, center) / (np.linalg.norm(center) + 1e-6)
                radial_velocities.append(radial)
            
            return np.mean(radial_velocities)
            
        except Exception:
            return 0.0
    
    def _detect_oscillating_motion(self, velocities: np.ndarray) -> bool:
        """Detect oscillating motion patterns."""
        try:
            # Check for alternating directions (simplified)
            angles = np.arctan2(velocities[:, 1], velocities[:, 0])
            
            # Look for opposing directions
            angle_pairs = []
            for i in range(len(angles) - 1):
                angle_diff = abs(angles[i] - angles[i+1])
                if angle_diff > np.pi:
                    angle_diff = 2*np.pi - angle_diff
                angle_pairs.append(angle_diff)
            
            # If many pairs are close to opposite (π radians), it's oscillating
            opposite_count = sum(1 for diff in angle_pairs if abs(diff - np.pi) < 0.5)
            return opposite_count > len(angle_pairs) * 0.3
            
        except Exception:
            return False
    
    def _detect_camera_motion(self, motion_vectors: List[MotionVector], 
                            width: int, height: int) -> CameraMotion:
        """Detect camera motion from motion vector field."""
        if not motion_vectors:
            return CameraMotion('static', 0.0, (0.0, 0.0), 0.0, 1.0)
        
        try:
            # Calculate global motion statistics
            velocities = np.array([[mv.end_point[0] - mv.start_point[0], 
                                  mv.end_point[1] - mv.start_point[1]] for mv in motion_vectors])
            
            # Overall motion direction and magnitude
            global_velocity = np.mean(velocities, axis=0)
            global_magnitude = np.linalg.norm(global_velocity)
            
            # Motion consistency (how aligned are the vectors?)
            if global_magnitude > 0:
                normalized_global = global_velocity / global_magnitude
                alignments = []
                for vel in velocities:
                    vel_mag = np.linalg.norm(vel)
                    if vel_mag > 0:
                        alignment = np.dot(vel / vel_mag, normalized_global)
                        alignments.append(alignment)
                
                consistency = np.mean(alignments) if alignments else 0.0
            else:
                consistency = 0.0
            
            # Classify camera motion type
            motion_type = 'static'
            if global_magnitude > 2.0:
                # Check for pan/tilt (dominant horizontal/vertical motion)
                if abs(global_velocity[0]) > abs(global_velocity[1]) * 1.5:
                    motion_type = 'pan'
                elif abs(global_velocity[1]) > abs(global_velocity[0]) * 1.5:
                    motion_type = 'tilt'
                else:
                    motion_type = 'translation'
                
                # Check for zoom (radial motion pattern)
                if self._detect_zoom_motion(motion_vectors, width, height):
                    motion_type = 'zoom'
                
                # Check for rotation
                if self._detect_camera_rotation(motion_vectors, width, height):
                    motion_type = 'rotation'
            
            # Assess stability
            velocity_std = np.std(np.linalg.norm(velocities, axis=1))
            stability_score = 1.0 / (1.0 + velocity_std)
            
            # Normalize direction
            direction = (global_velocity[0] / (global_magnitude + 1e-6), 
                        global_velocity[1] / (global_magnitude + 1e-6))
            
            return CameraMotion(
                motion_type=motion_type,
                magnitude=global_magnitude,
                direction=direction,
                confidence=consistency,
                stability_score=stability_score
            )
            
        except Exception as e:
            self.logger.warning(f"Camera motion detection failed: {e}")
            return CameraMotion('static', 0.0, (0.0, 0.0), 0.0, 1.0)
    
    def _detect_zoom_motion(self, motion_vectors: List[MotionVector], 
                           width: int, height: int) -> bool:
        """Detect zoom motion (radial expansion/contraction)."""
        try:
            center_x, center_y = width // 2, height // 2
            radial_scores = []
            
            for mv in motion_vectors:
                # Vector from center to start point
                to_center = (mv.start_point[0] - center_x, mv.start_point[1] - center_y)
                
                # Motion vector
                motion = (mv.end_point[0] - mv.start_point[0], 
                         mv.end_point[1] - mv.start_point[1])
                
                # Calculate radial component
                center_dist = np.sqrt(to_center[0]**2 + to_center[1]**2)
                if center_dist > 0:
                    radial_component = (to_center[0] * motion[0] + to_center[1] * motion[1]) / center_dist
                    radial_scores.append(radial_component)
            
            if radial_scores:
                # If most vectors point radially outward or inward, it's zoom
                avg_radial = np.mean(radial_scores)
                return abs(avg_radial) > 1.0
            
            return False
            
        except Exception:
            return False
    
    def _detect_camera_rotation(self, motion_vectors: List[MotionVector], 
                               width: int, height: int) -> bool:
        """Detect camera rotation motion."""
        try:
            center_x, center_y = width // 2, height // 2
            angular_velocities = []
            
            for mv in motion_vectors:
                # Vector from center to start point
                radius_vec = (mv.start_point[0] - center_x, mv.start_point[1] - center_y)
                
                # Motion vector
                motion_vec = (mv.end_point[0] - mv.start_point[0], 
                             mv.end_point[1] - mv.start_point[1])
                
                # Calculate tangential component (perpendicular to radius)
                radius_mag = np.sqrt(radius_vec[0]**2 + radius_vec[1]**2)
                if radius_mag > 0:
                    # Perpendicular vector to radius (tangent direction)
                    tangent = (-radius_vec[1] / radius_mag, radius_vec[0] / radius_mag)
                    
                    # Project motion onto tangent
                    angular_component = motion_vec[0] * tangent[0] + motion_vec[1] * tangent[1]
                    angular_velocities.append(angular_component)
            
            if angular_velocities:
                # If most vectors have consistent angular component, it's rotation
                angular_consistency = np.std(angular_velocities) / (np.mean(np.abs(angular_velocities)) + 1e-6)
                return angular_consistency < 0.5 and np.mean(np.abs(angular_velocities)) > 1.0
            
            return False
            
        except Exception:
            return False
    
    def _calculate_motion_intensity(self, motion_vectors: List[MotionVector]) -> float:
        """Calculate overall motion intensity."""
        if not motion_vectors:
            return 0.0
        
        magnitudes = [mv.magnitude for mv in motion_vectors]
        return min(np.mean(magnitudes), 10.0) / 10.0  # Normalize to 0-1
    
    def _get_dominant_direction(self, motion_vectors: List[MotionVector]) -> Tuple[float, float]:
        """Get dominant motion direction."""
        if not motion_vectors:
            return (0.0, 0.0)
        
        # Calculate average direction vector
        dx_sum = sum(mv.end_point[0] - mv.start_point[0] for mv in motion_vectors)
        dy_sum = sum(mv.end_point[1] - mv.start_point[1] for mv in motion_vectors)
        
        magnitude = np.sqrt(dx_sum*dx_sum + dy_sum*dy_sum)
        if magnitude > 0:
            return (dx_sum / magnitude, dy_sum / magnitude)
        else:
            return (0.0, 0.0)
    
    def _calculate_motion_complexity(self, motion_regions: List[MotionRegion]) -> float:
        """Calculate motion complexity based on region analysis."""
        if not motion_regions:
            return 0.0
        
        # Factors contributing to complexity
        num_regions = len(motion_regions)
        motion_types = set(region.motion_type for region in motion_regions)
        avg_coherence = sum(region.coherence_score for region in motion_regions) / num_regions
        
        # Normalize and combine factors
        complexity = (
            min(num_regions / 10.0, 1.0) * 0.4 +  # Number of regions
            min(len(motion_types) / 7.0, 1.0) * 0.3 +  # Diversity of motion types
            (1.0 - avg_coherence) * 0.3  # Incoherence contributes to complexity
        )
        
        return min(complexity, 1.0)
    
    def _calculate_vector_consistency(self, position: Tuple[float, float], 
                                    velocity: Tuple[float, float]) -> float:
        """Calculate temporal consistency of motion vector."""
        if not self.motion_history:
            return 0.5
        
        try:
            # Look for similar vectors in recent history
            recent_results = self.motion_history[-5:]  # Last 5 frames
            
            consistencies = []
            for result in recent_results:
                for mv in result.motion_vectors:
                    # Check spatial proximity
                    pos_dist = np.sqrt(
                        (position[0] - mv.start_point[0])**2 + 
                        (position[1] - mv.start_point[1])**2
                    )
                    
                    if pos_dist < 20:  # Within 20 pixels
                        # Check velocity similarity
                        hist_velocity = (mv.end_point[0] - mv.start_point[0], 
                                       mv.end_point[1] - mv.start_point[1])
                        
                        vel_similarity = (
                            velocity[0] * hist_velocity[0] + velocity[1] * hist_velocity[1]
                        ) / (np.linalg.norm(velocity) * np.linalg.norm(hist_velocity) + 1e-6)
                        
                        consistencies.append(max(0, vel_similarity))
            
            return np.mean(consistencies) if consistencies else 0.5
            
        except Exception:
            return 0.5
    
    def _calculate_temporal_consistency(self, motion_vectors: List[MotionVector]) -> float:
        """Calculate temporal consistency of motion field."""
        if not motion_vectors:
            return 0.0
        
        consistencies = [mv.temporal_consistency for mv in motion_vectors]
        return np.mean(consistencies)
    
    def _update_motion_history(self, result: OpticalFlowResult):
        """Update motion analysis history."""
        self.motion_history.append(result)
        if len(self.motion_history) > 20:
            self.motion_history.pop(0)
        
        self.camera_motion_history.append(result.camera_motion)
        if len(self.camera_motion_history) > 20:
            self.camera_motion_history.pop(0)
    
    def _update_performance_stats(self, result: OpticalFlowResult):
        """Update performance tracking statistics."""
        self.performance_stats['total_analyses'] += 1
        
        # Update average processing time
        total_time = (self.performance_stats['avg_processing_time'] * 
                     (self.performance_stats['total_analyses'] - 1) + 
                     result.processing_time)
        self.performance_stats['avg_processing_time'] = total_time / self.performance_stats['total_analyses']
        
        # Update average motion vectors
        total_vectors = (self.performance_stats['avg_motion_vectors'] * 
                        (self.performance_stats['total_analyses'] - 1) + 
                        len(result.motion_vectors))
        self.performance_stats['avg_motion_vectors'] = total_vectors / self.performance_stats['total_analyses']
        
        # Track camera motion distribution
        cam_motion = result.camera_motion.motion_type
        if cam_motion not in self.performance_stats['camera_motion_distribution']:
            self.performance_stats['camera_motion_distribution'][cam_motion] = 0
        self.performance_stats['camera_motion_distribution'][cam_motion] += 1
        
        # Keep recent results
        self.analysis_history.append(result)
        if len(self.analysis_history) > 1000:
            self.analysis_history.pop(0)
    
    def visualize_motion(self, frame: np.ndarray, result: OpticalFlowResult) -> np.ndarray:
        """
        Visualize motion vectors and regions on frame.
        
        Args:
            frame: Original frame
            result: Motion analysis result to visualize
            
        Returns:
            Frame with motion visualization overlays
        """
        vis_frame = frame.copy()
        
        # Draw motion vectors
        for mv in result.motion_vectors:
            # Draw motion vector as arrow
            cv2.arrowedLine(
                vis_frame,
                mv.start_point,
                mv.end_point,
                (0, 255, 0),
                thickness=1,
                tipLength=0.3
            )
        
        # Draw motion regions
        for i, region in enumerate(result.motion_regions):
            color = (255, 100, 100) if i % 2 == 0 else (100, 100, 255)
            x, y, w, h = region.bounding_box
            
            # Draw bounding box
            cv2.rectangle(vis_frame, (x, y), (x + w, y + h), color, 2)
            
            # Draw region info
            info_text = f"{region.motion_type} ({region.coherence_score:.2f})"
            cv2.putText(vis_frame, info_text, (x, y - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        # Add overall motion info
        info_text = f"Motion: {result.overall_motion_intensity:.2f} | Camera: {result.camera_motion.motion_type}"
        cv2.putText(vis_frame, info_text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        return vis_frame
    
    def get_performance_report(self) -> Dict:
        """Get comprehensive performance analytics."""
        if not self.analysis_history:
            return {"error": "No analysis history available"}
        
        recent_results = self.analysis_history[-100:]
        
        return {
            "total_analyses": self.performance_stats['total_analyses'],
            "avg_processing_time": self.performance_stats['avg_processing_time'],
            "avg_motion_vectors": self.performance_stats['avg_motion_vectors'],
            "camera_motion_distribution": self.performance_stats['camera_motion_distribution'],
            "recent_performance": {
                "avg_processing_time": sum(r.processing_time for r in recent_results) / len(recent_results),
                "avg_motion_intensity": sum(r.overall_motion_intensity for r in recent_results) / len(recent_results),
                "avg_motion_complexity": sum(r.motion_complexity for r in recent_results) / len(recent_results),
                "avg_temporal_consistency": sum(r.temporal_consistency for r in recent_results) / len(recent_results)
            },
            "algorithm_info": {
                "flow_method": self.flow_method,
                "motion_threshold": self.motion_threshold,
                "feature_params": self.feature_params,
                "flow_params": self.flow_params
            }
        }

# Example usage and testing
if __name__ == "__main__":
    # Initialize analyzer
    analyzer = OpticalFlowAnalyzer(
        flow_method="farneback",
        motion_threshold=0.5
    )
    
    print("Optical Flow Motion Analyzer Ready")
    print(f"Flow method: {analyzer.flow_method}")
    print(f"Motion threshold: {analyzer.motion_threshold}")
    print("System can track motion vectors, regions, and camera movement")
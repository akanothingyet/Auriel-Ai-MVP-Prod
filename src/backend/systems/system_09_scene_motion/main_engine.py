"""
System 09: Scene Motion Intelligence Engine - Main Implementation
=================================================================

Advanced scene motion intelligence using optical flow analysis to detect camera movements 
(pan, tilt, zoom) and object motion patterns with engagement scoring.

Features:
- Lucas-Kanade optical flow for feature tracking
- Camera motion detection (pan, tilt, zoom, rotation)
- Motion density mapping and heat maps
- Pattern recognition and motion spikes
- Engagement scoring based on motion activity
- Performance optimized for real-time processing

Key Differences from System 03 (Motion Tracking):
- System 03: Object tracking with trajectories and bounding boxes
- System 09: Scene-level motion analysis with optical flow and camera movement

Author: Auriel AI Systems Team
Version: 1.0.0
System ID: 09
"""

import cv2
import numpy as np
import logging
import time
import asyncio
import gc
from typing import Dict, List, Any, Optional, Tuple, Union
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass
import yaml
import math
from collections import deque

# Base system imports
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.core.base_ai_system import BaseAISystem

logger = logging.getLogger(__name__)

@dataclass
class MotionPoint:
    """Represents a motion point with velocity and direction"""
    x: float
    y: float
    velocity_x: float
    velocity_y: float
    velocity_magnitude: float
    angle: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'x': round(self.x, 2),
            'y': round(self.y, 2),
            'velocity_x': round(self.velocity_x, 3),
            'velocity_y': round(self.velocity_y, 3),
            'velocity_magnitude': round(self.velocity_magnitude, 3),
            'angle': round(self.angle, 2)
        }

@dataclass
class CameraMovement:
    """Represents detected camera movement"""
    pan_velocity: float  # Horizontal movement
    tilt_velocity: float  # Vertical movement
    zoom_factor: float  # Zoom in/out detection
    rotation_angle: float  # Camera rotation
    movement_type: str  # 'static', 'pan', 'tilt', 'zoom', 'complex'
    confidence: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'pan_velocity': round(self.pan_velocity, 3),
            'tilt_velocity': round(self.tilt_velocity, 3),
            'zoom_factor': round(self.zoom_factor, 3),
            'rotation_angle': round(self.rotation_angle, 3),
            'movement_type': self.movement_type,
            'confidence': round(self.confidence, 3)
        }

@dataclass
class MotionDensity:
    """Represents motion density in a region"""
    region_x: int
    region_y: int
    region_width: int
    region_height: int
    motion_score: float
    active_points: int
    average_velocity: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'region': {
                'x': self.region_x,
                'y': self.region_y,
                'width': self.region_width,
                'height': self.region_height
            },
            'motion_score': round(self.motion_score, 3),
            'active_points': self.active_points,
            'average_velocity': round(self.average_velocity, 3)
        }

@dataclass
class MotionPattern:
    """Represents detected motion patterns"""
    pattern_type: str  # 'spike', 'sustained', 'oscillation', 'directional'
    start_time: float
    end_time: float
    intensity: float
    direction: Optional[float]  # Main direction in degrees
    confidence: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'pattern_type': self.pattern_type,
            'start_time': round(self.start_time, 3),
            'end_time': round(self.end_time, 3),
            'duration': round(self.end_time - self.start_time, 3),
            'intensity': round(self.intensity, 3),
            'direction': round(self.direction, 2) if self.direction is not None else None,
            'confidence': round(self.confidence, 3)
        }

@dataclass
class FrameMotionAnalysis:
    """Complete motion analysis for a single frame"""
    frame_index: int
    timestamp: float
    motion_points: List[MotionPoint]
    camera_movement: CameraMovement
    motion_density_map: List[MotionDensity]
    overall_motion_score: float
    engagement_score: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'frame_index': self.frame_index,
            'timestamp': self.timestamp,
            'motion_points_count': len(self.motion_points),
            'motion_points': [p.to_dict() for p in self.motion_points[:50]],  # Limit for size
            'camera_movement': self.camera_movement.to_dict(),
            'motion_density_map': [d.to_dict() for d in self.motion_density_map],
            'overall_motion_score': round(self.overall_motion_score, 3),
            'engagement_score': round(self.engagement_score, 3)
        }

@dataclass
class VideoMotionAnalysis:
    """Complete motion analysis results for entire video"""
    video_path: str
    total_frames: int
    processed_frames: int
    frame_analyses: List[FrameMotionAnalysis]
    detected_patterns: List[MotionPattern]
    motion_timeline: List[Dict[str, Any]]
    camera_movement_summary: Dict[str, Any]
    engagement_metrics: Dict[str, Any]
    processing_stats: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'video_path': self.video_path,
            'total_frames': self.total_frames,
            'processed_frames': self.processed_frames,
            'frame_analyses': [f.to_dict() for f in self.frame_analyses],
            'detected_patterns': [p.to_dict() for p in self.detected_patterns],
            'motion_timeline': self.motion_timeline,
            'camera_movement_summary': self.camera_movement_summary,
            'engagement_metrics': self.engagement_metrics,
            'processing_stats': self.processing_stats
        }

class OpticalFlowTracker:
    """Manages optical flow tracking using Lucas-Kanade method"""
    
    def __init__(self, config: Dict[str, Any]):
        self.max_features = config.get('max_features', 100)
        self.quality_level = config.get('quality_level', 0.3)
        self.min_distance = config.get('min_distance', 7)
        self.block_size = config.get('block_size', 7)
        
        # Lucas-Kanade parameters
        self.lk_params = dict(
            winSize=(15, 15),
            maxLevel=2,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03)
        )
        
        # Feature detection parameters
        self.feature_params = dict(
            maxCorners=self.max_features,
            qualityLevel=self.quality_level,
            minDistance=self.min_distance,
            blockSize=self.block_size
        )
        
        self.tracks = deque(maxlen=100)  # Store recent tracking history
        self.track_id = 0
    
    def detect_features(self, frame: np.ndarray) -> np.ndarray:
        """Detect good features to track"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        corners = cv2.goodFeaturesToTrack(gray, mask=None, **self.feature_params)
        return corners
    
    def track_features(self, old_gray: np.ndarray, gray: np.ndarray, 
                      old_points: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Track features using Lucas-Kanade optical flow"""
        if old_points is None or len(old_points) == 0:
            return None, None, None
        
        # Calculate optical flow
        new_points, status, error = cv2.calcOpticalFlowPyrLK(
            old_gray, gray, old_points, None, **self.lk_params
        )
        
        # Select good points
        if new_points is not None:
            good_new = new_points[status == 1]
            good_old = old_points[status == 1]
            
            return good_new, good_old, status
        
        return None, None, None

class SceneMotionEngine(BaseAISystem):
    """
    System 09: Scene Motion Intelligence Engine
    
    Advanced scene motion analysis using optical flow for camera movement detection
    and motion pattern recognition with engagement scoring.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize Scene Motion Intelligence Engine"""
        
        # Load system configuration
        config_path = Path(__file__).parent / 'system_config.yaml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                system_config = yaml.safe_load(f)
        else:
            system_config = self._get_default_config()
        
        # Merge with provided config
        if config:
            system_config = self._merge_configs(system_config, config)
        
        # Initialize base system
        super().__init__(system_config)
        
        # System identification
        self.system_id = "09"
        self.system_name = "Scene Motion Intelligence Engine"
        self._version = "1.0.0"  # Use _version to set the property
        self.system_type = "video_analysis"
        
        # Extract configuration parameters
        self.optical_flow_config = system_config.get('optical_flow', {})
        self.camera_motion_config = system_config.get('camera_motion', {})
        self.motion_density_config = system_config.get('motion_density', {})
        self.pattern_config = system_config.get('pattern_recognition', {})
        self.performance_config = system_config.get('performance', {})
        self.engagement_config = system_config.get('engagement_scoring', {})
        
        # Performance parameters
        self.sample_rate = self.performance_config.get('sample_rate', 5)
        self.max_frames = self.performance_config.get('max_frames', 600)
        self.target_fps = self.performance_config.get('target_fps', 3.0)
        
        # Initialize optical flow tracker
        self.flow_tracker = OpticalFlowTracker(self.optical_flow_config)
        
        # Motion analysis state
        self.previous_gray = None
        self.previous_points = None
        self.motion_history = deque(maxlen=30)
        self.is_initialized = False
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
    
    def _merge_configs(self, base_config: Dict, override_config: Dict) -> Dict:
        """Deep merge configuration dictionaries"""
        result = base_config.copy()
        for key, value in override_config.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        return result
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration if config file is not available"""
        return {
            'optical_flow': {
                'max_features': 100,
                'quality_level': 0.3,
                'min_distance': 7,
                'block_size': 7
            },
            'camera_motion': {
                'pan_threshold': 2.0,
                'tilt_threshold': 2.0,
                'zoom_threshold': 0.1,
                'rotation_threshold': 1.0
            },
            'motion_density': {
                'grid_size': 8,
                'min_motion_threshold': 1.0
            },
            'pattern_recognition': {
                'spike_threshold': 0.7,
                'sustained_duration': 2.0,
                'oscillation_frequency': 0.5
            },
            'performance': {
                'sample_rate': 5,
                'max_frames': 600,
                'target_fps': 3.0
            },
            'engagement_scoring': {
                'motion_weight': 0.4,
                'camera_movement_weight': 0.3,
                'pattern_weight': 0.2,
                'density_weight': 0.1
            }
        }
    
    async def _initialize_system(self):
        """Initialize motion analysis components"""
        try:
            self.is_initialized = True
            logger.info("Scene Motion Intelligence Engine initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Scene Motion Intelligence Engine: {e}")
            return False
    
    def _process_request(self, request_data: Any) -> Dict[str, Any]:
        """
        Process scene motion analysis request
        
        Args:
            request_data: Video path string or configuration dict
            
        Returns:
            Motion analysis results
        """
        try:
            # Parse input
            if isinstance(request_data, str):
                video_path = request_data
                config_overrides = {}
            elif isinstance(request_data, dict):
                video_path = request_data.get('video_path')
                config_overrides = request_data.get('config', {})
            else:
                raise ValueError(f"Unsupported input type: {type(request_data)}")
            
            if not video_path:
                raise ValueError("No video_path provided")
            
            # Validate video file
            if not Path(video_path).exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")
            
            # Run synchronous processing
            result = asyncio.run(self._analyze_scene_motion(video_path, config_overrides))
            
            return result.to_dict()
            
        except Exception as e:
            logger.error(f"Scene motion analysis request failed: {e}")
            return self._create_error_response(str(e))
    
    async def _analyze_scene_motion(self, video_path: str, config_overrides: Dict = None) -> VideoMotionAnalysis:
        """Main scene motion analysis pipeline"""
        start_time = time.time()
        
        # Initialize if needed
        if not self.is_initialized:
            await self._initialize_system()
        
        logger.info(f"Starting scene motion analysis for: {video_path}")
        
        try:
            # Open video
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video file: {video_path}")
            
            # Get video properties
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # Process frames
            frame_analyses = []
            frame_count = 0
            processed_frames = 0
            
            # Reset motion state
            self.previous_gray = None
            self.previous_points = None
            self.motion_history.clear()
            
            logger.info(f"Processing {total_frames} frames at {fps:.2f} FPS")
            
            while processed_frames < self.max_frames and frame_count < total_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Sample frames for performance
                if frame_count % self.sample_rate != 0:
                    frame_count += 1
                    continue
                
                # Analyze frame motion
                timestamp = frame_count / fps
                frame_analysis = await self._analyze_frame_motion(
                    frame, frame_count, timestamp
                )
                
                if frame_analysis:
                    frame_analyses.append(frame_analysis)
                    processed_frames += 1
                
                # Progress logging
                if processed_frames % 20 == 0:
                    progress = (processed_frames / min(self.max_frames, total_frames // self.sample_rate)) * 100
                    logger.info(f"Motion analysis progress: {progress:.1f}%")
                
                frame_count += 1
                
                # Memory management
                if processed_frames % 50 == 0:
                    gc.collect()
            
            cap.release()
            
            # Analyze patterns and generate timeline
            detected_patterns = self._detect_motion_patterns(frame_analyses)
            motion_timeline = self._generate_motion_timeline(frame_analyses)
            camera_summary = self._summarize_camera_movement(frame_analyses)
            engagement_metrics = self._calculate_engagement_metrics(frame_analyses)
            
            # Processing statistics
            processing_time = time.time() - start_time
            processing_stats = {
                'processing_time_seconds': round(processing_time, 3),
                'frames_per_second': round(processed_frames / processing_time, 2),
                'sample_rate_used': self.sample_rate,
                'optical_flow_success_rate': self._calculate_flow_success_rate(),
                'algorithm_version': '1.0.0'
            }
            
            logger.info(f"Scene motion analysis complete: {processed_frames} frames in {processing_time:.2f}s")
            
            return VideoMotionAnalysis(
                video_path=video_path,
                total_frames=total_frames,
                processed_frames=processed_frames,
                frame_analyses=frame_analyses,
                detected_patterns=detected_patterns,
                motion_timeline=motion_timeline,
                camera_movement_summary=camera_summary,
                engagement_metrics=engagement_metrics,
                processing_stats=processing_stats
            )
            
        except Exception as e:
            logger.error(f"Video motion analysis failed: {e}")
            raise
    
    async def _analyze_frame_motion(self, frame: np.ndarray, frame_index: int, timestamp: float) -> Optional[FrameMotionAnalysis]:
        """Analyze motion in a single frame using optical flow"""
        try:
            # Convert to grayscale for optical flow
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Initialize or update optical flow
            if self.previous_gray is None:
                # First frame - detect initial features
                self.previous_points = self.flow_tracker.detect_features(frame)
                self.previous_gray = gray.copy()
                return None  # Skip first frame
            
            # Track features using optical flow
            new_points, old_points, status = self.flow_tracker.track_features(
                self.previous_gray, gray, self.previous_points
            )
            
            if new_points is None or len(new_points) == 0:
                # No motion detected, reinitialize
                self.previous_points = self.flow_tracker.detect_features(frame)
                self.previous_gray = gray.copy()
                
                return FrameMotionAnalysis(
                    frame_index=frame_index,
                    timestamp=timestamp,
                    motion_points=[],
                    camera_movement=CameraMovement(0, 0, 0, 0, 'static', 1.0),
                    motion_density_map=[],
                    overall_motion_score=0.0,
                    engagement_score=0.0
                )
            
            # Calculate motion vectors
            motion_points = self._calculate_motion_vectors(old_points, new_points)
            
            # Detect camera movement
            camera_movement = self._detect_camera_movement(old_points, new_points, frame.shape)
            
            # Generate motion density map
            motion_density_map = self._generate_motion_density_map(motion_points, frame.shape)
            
            # Calculate overall motion score
            overall_motion_score = self._calculate_overall_motion_score(motion_points)
            
            # Calculate engagement score
            engagement_score = self._calculate_engagement_score(
                motion_points, camera_movement, motion_density_map
            )
            
            # Update state for next frame
            self.previous_points = new_points.reshape(-1, 1, 2)
            self.previous_gray = gray.copy()
            
            # Store in motion history
            self.motion_history.append({
                'timestamp': timestamp,
                'motion_score': overall_motion_score,
                'camera_movement': camera_movement,
                'point_count': len(motion_points)
            })
            
            return FrameMotionAnalysis(
                frame_index=frame_index,
                timestamp=timestamp,
                motion_points=motion_points,
                camera_movement=camera_movement,
                motion_density_map=motion_density_map,
                overall_motion_score=overall_motion_score,
                engagement_score=engagement_score
            )
            
        except Exception as e:
            logger.error(f"Frame motion analysis failed: {e}")
            return None
    
    def _calculate_motion_vectors(self, old_points: np.ndarray, new_points: np.ndarray) -> List[MotionPoint]:
        """Calculate motion vectors from optical flow points"""
        motion_points = []
        
        for i, (old, new) in enumerate(zip(old_points, new_points)):
            old_x, old_y = old.ravel()
            new_x, new_y = new.ravel()
            
            # Calculate velocity
            velocity_x = new_x - old_x
            velocity_y = new_y - old_y
            velocity_magnitude = np.sqrt(velocity_x**2 + velocity_y**2)
            
            # Calculate angle
            angle = np.degrees(np.arctan2(velocity_y, velocity_x))
            if angle < 0:
                angle += 360
            
            motion_point = MotionPoint(
                x=float(new_x),
                y=float(new_y),
                velocity_x=float(velocity_x),
                velocity_y=float(velocity_y),
                velocity_magnitude=float(velocity_magnitude),
                angle=float(angle)
            )
            
            motion_points.append(motion_point)
        
        return motion_points
    
    def _detect_camera_movement(self, old_points: np.ndarray, new_points: np.ndarray, 
                               frame_shape: Tuple[int, int, int]) -> CameraMovement:
        """Detect camera movement from optical flow"""
        height, width = frame_shape[:2]
        
        if len(old_points) < 4:
            return CameraMovement(0, 0, 0, 0, 'static', 0.0)
        
        try:
            # Calculate homography to detect camera motion
            homography, mask = cv2.findHomography(
                old_points, new_points, cv2.RANSAC, 5.0
            )
            
            if homography is None:
                return CameraMovement(0, 0, 0, 0, 'static', 0.0)
            
            # Extract camera motion parameters
            dx = homography[0, 2]  # Translation X (pan)
            dy = homography[1, 2]  # Translation Y (tilt)
            
            # Calculate zoom factor from scale change
            scale_x = np.sqrt(homography[0, 0]**2 + homography[0, 1]**2)
            scale_y = np.sqrt(homography[1, 0]**2 + homography[1, 1]**2)
            zoom_factor = (scale_x + scale_y) / 2.0 - 1.0
            
            # Calculate rotation angle
            rotation_angle = np.degrees(np.arctan2(homography[1, 0], homography[0, 0]))
            
            # Determine movement type
            pan_threshold = self.camera_motion_config.get('pan_threshold', 2.0)
            tilt_threshold = self.camera_motion_config.get('tilt_threshold', 2.0)
            zoom_threshold = self.camera_motion_config.get('zoom_threshold', 0.1)
            
            movement_types = []
            if abs(dx) > pan_threshold:
                movement_types.append('pan')
            if abs(dy) > tilt_threshold:
                movement_types.append('tilt')
            if abs(zoom_factor) > zoom_threshold:
                movement_types.append('zoom')
            
            if len(movement_types) == 0:
                movement_type = 'static'
            elif len(movement_types) == 1:
                movement_type = movement_types[0]
            else:
                movement_type = 'complex'
            
            # Calculate confidence based on homography quality
            confidence = min(1.0, np.sum(mask) / len(old_points))
            
            return CameraMovement(
                pan_velocity=float(dx),
                tilt_velocity=float(dy),
                zoom_factor=float(zoom_factor),
                rotation_angle=float(rotation_angle),
                movement_type=movement_type,
                confidence=float(confidence)
            )
            
        except Exception as e:
            logger.warning(f"Camera movement detection failed: {e}")
            return CameraMovement(0, 0, 0, 0, 'static', 0.0)
    
    def _generate_motion_density_map(self, motion_points: List[MotionPoint], 
                                    frame_shape: Tuple[int, int, int]) -> List[MotionDensity]:
        """Generate motion density map by dividing frame into grid"""
        height, width = frame_shape[:2]
        grid_size = self.motion_density_config.get('grid_size', 8)
        
        cell_width = width // grid_size
        cell_height = height // grid_size
        
        density_map = []
        
        for row in range(grid_size):
            for col in range(grid_size):
                region_x = col * cell_width
                region_y = row * cell_height
                
                # Find motion points in this region
                region_points = []
                for point in motion_points:
                    if (region_x <= point.x < region_x + cell_width and
                        region_y <= point.y < region_y + cell_height):
                        region_points.append(point)
                
                # Calculate motion metrics for region
                active_points = len(region_points)
                if active_points > 0:
                    average_velocity = np.mean([p.velocity_magnitude for p in region_points])
                    motion_score = min(1.0, average_velocity / 10.0)  # Normalize to 0-1
                else:
                    average_velocity = 0.0
                    motion_score = 0.0
                
                density = MotionDensity(
                    region_x=region_x,
                    region_y=region_y,
                    region_width=cell_width,
                    region_height=cell_height,
                    motion_score=motion_score,
                    active_points=active_points,
                    average_velocity=average_velocity
                )
                
                density_map.append(density)
        
        return density_map
    
    def _calculate_overall_motion_score(self, motion_points: List[MotionPoint]) -> float:
        """Calculate overall motion score for the frame"""
        if not motion_points:
            return 0.0
        
        # Average velocity magnitude, normalized
        avg_velocity = np.mean([p.velocity_magnitude for p in motion_points])
        
        # Number of active points factor
        point_factor = min(1.0, len(motion_points) / 50.0)
        
        # Combine factors
        motion_score = (avg_velocity / 20.0) * 0.7 + point_factor * 0.3
        
        return min(1.0, motion_score)
    
    def _calculate_engagement_score(self, motion_points: List[MotionPoint], 
                                   camera_movement: CameraMovement,
                                   motion_density_map: List[MotionDensity]) -> float:
        """Calculate engagement score based on motion characteristics"""
        weights = self.engagement_config
        
        # Motion activity score
        motion_score = self._calculate_overall_motion_score(motion_points)
        
        # Camera movement score
        camera_score = 0.0
        if camera_movement.movement_type != 'static':
            camera_activity = (
                abs(camera_movement.pan_velocity) / 10.0 +
                abs(camera_movement.tilt_velocity) / 10.0 +
                abs(camera_movement.zoom_factor) * 2.0
            )
            camera_score = min(1.0, camera_activity * camera_movement.confidence)
        
        # Motion density score
        active_regions = sum(1 for d in motion_density_map if d.motion_score > 0.1)
        density_score = min(1.0, active_regions / len(motion_density_map))
        
        # Pattern diversity score (simplified)
        direction_diversity = self._calculate_direction_diversity(motion_points)
        
        # Combine scores
        engagement_score = (
            motion_score * weights.get('motion_weight', 0.4) +
            camera_score * weights.get('camera_movement_weight', 0.3) +
            density_score * weights.get('density_weight', 0.2) +
            direction_diversity * weights.get('pattern_weight', 0.1)
        )
        
        return min(1.0, engagement_score)
    
    def _calculate_direction_diversity(self, motion_points: List[MotionPoint]) -> float:
        """Calculate directional diversity of motion"""
        if not motion_points:
            return 0.0
        
        # Group angles into 8 directional bins (45 degrees each)
        bins = np.zeros(8)
        for point in motion_points:
            if point.velocity_magnitude > 1.0:  # Only consider significant motion
                bin_index = int(point.angle // 45) % 8
                bins[bin_index] += 1
        
        # Calculate entropy of direction distribution
        total = np.sum(bins)
        if total == 0:
            return 0.0
        
        probabilities = bins / total
        entropy = -np.sum(p * np.log2(p + 1e-10) for p in probabilities if p > 0)
        
        # Normalize by maximum entropy (log2(8))
        max_entropy = np.log2(8)
        diversity_score = entropy / max_entropy if max_entropy > 0 else 0.0
        
        return diversity_score
    
    def _detect_motion_patterns(self, frame_analyses: List[FrameMotionAnalysis]) -> List[MotionPattern]:
        """Detect motion patterns across frames"""
        patterns = []
        
        if len(frame_analyses) < 10:
            return patterns
        
        # Extract motion scores timeline
        motion_scores = [f.overall_motion_score for f in frame_analyses]
        timestamps = [f.timestamp for f in frame_analyses]
        
        # Detect motion spikes
        spike_patterns = self._detect_motion_spikes(motion_scores, timestamps)
        patterns.extend(spike_patterns)
        
        # Detect sustained motion
        sustained_patterns = self._detect_sustained_motion(motion_scores, timestamps)
        patterns.extend(sustained_patterns)
        
        # Detect directional patterns
        directional_patterns = self._detect_directional_patterns(frame_analyses)
        patterns.extend(directional_patterns)
        
        logger.info(f"Detected {len(patterns)} motion patterns")
        return patterns
    
    def _detect_motion_spikes(self, motion_scores: List[float], timestamps: List[float]) -> List[MotionPattern]:
        """Detect sudden motion spikes"""
        patterns = []
        spike_threshold = self.pattern_config.get('spike_threshold', 0.7)
        
        for i in range(1, len(motion_scores) - 1):
            current_score = motion_scores[i]
            prev_score = motion_scores[i - 1]
            next_score = motion_scores[i + 1]
            
            # Check for spike (high value with lower neighbors)
            if (current_score > spike_threshold and 
                current_score > prev_score * 1.5 and 
                current_score > next_score * 1.5):
                
                pattern = MotionPattern(
                    pattern_type='spike',
                    start_time=timestamps[i],
                    end_time=timestamps[i],
                    intensity=current_score,
                    direction=None,
                    confidence=0.8
                )
                patterns.append(pattern)
        
        return patterns
    
    def _detect_sustained_motion(self, motion_scores: List[float], timestamps: List[float]) -> List[MotionPattern]:
        """Detect sustained motion periods"""
        patterns = []
        min_score = 0.4
        min_duration = self.pattern_config.get('sustained_duration', 2.0)
        
        start_idx = None
        for i, score in enumerate(motion_scores):
            if score > min_score:
                if start_idx is None:
                    start_idx = i
            else:
                if start_idx is not None:
                    duration = timestamps[i - 1] - timestamps[start_idx]
                    if duration >= min_duration:
                        avg_intensity = np.mean(motion_scores[start_idx:i])
                        
                        pattern = MotionPattern(
                            pattern_type='sustained',
                            start_time=timestamps[start_idx],
                            end_time=timestamps[i - 1],
                            intensity=avg_intensity,
                            direction=None,
                            confidence=0.7
                        )
                        patterns.append(pattern)
                    
                    start_idx = None
        
        return patterns
    
    def _detect_directional_patterns(self, frame_analyses: List[FrameMotionAnalysis]) -> List[MotionPattern]:
        """Detect consistent directional motion patterns"""
        patterns = []
        
        # Analyze camera movement patterns
        camera_movements = [f.camera_movement for f in frame_analyses]
        
        # Look for consistent panning
        pan_velocities = [cm.pan_velocity for cm in camera_movements]
        if len(pan_velocities) > 5:
            avg_pan = np.mean(pan_velocities)
            if abs(avg_pan) > 1.0:  # Significant panning
                direction = 0 if avg_pan > 0 else 180  # Right or left
                
                pattern = MotionPattern(
                    pattern_type='directional',
                    start_time=frame_analyses[0].timestamp,
                    end_time=frame_analyses[-1].timestamp,
                    intensity=abs(avg_pan) / 10.0,
                    direction=direction,
                    confidence=0.6
                )
                patterns.append(pattern)
        
        return patterns
    
    def _generate_motion_timeline(self, frame_analyses: List[FrameMotionAnalysis]) -> List[Dict[str, Any]]:
        """Generate motion timeline for visualization"""
        timeline = []
        
        for analysis in frame_analyses[::5]:  # Sample every 5th frame
            timeline_point = {
                'timestamp': analysis.timestamp,
                'motion_score': analysis.overall_motion_score,
                'engagement_score': analysis.engagement_score,
                'camera_movement': analysis.camera_movement.movement_type,
                'active_regions': sum(1 for d in analysis.motion_density_map if d.motion_score > 0.1),
                'motion_points_count': len(analysis.motion_points)
            }
            timeline.append(timeline_point)
        
        return timeline
    
    def _summarize_camera_movement(self, frame_analyses: List[FrameMotionAnalysis]) -> Dict[str, Any]:
        """Summarize camera movement across video"""
        movements = [f.camera_movement for f in frame_analyses]
        
        # Count movement types
        movement_counts = {}
        for movement in movements:
            movement_type = movement.movement_type
            movement_counts[movement_type] = movement_counts.get(movement_type, 0) + 1
        
        # Calculate averages
        avg_pan = np.mean([m.pan_velocity for m in movements])
        avg_tilt = np.mean([m.tilt_velocity for m in movements])
        avg_zoom = np.mean([m.zoom_factor for m in movements])
        avg_confidence = np.mean([m.confidence for m in movements])
        
        # Determine dominant movement pattern
        if movement_counts:
            dominant_movement = max(movement_counts.items(), key=lambda x: x[1])[0]
        else:
            dominant_movement = 'static'
        
        return {
            'movement_distribution': movement_counts,
            'dominant_movement': dominant_movement,
            'average_pan_velocity': round(avg_pan, 3),
            'average_tilt_velocity': round(avg_tilt, 3),
            'average_zoom_factor': round(avg_zoom, 3),
            'average_confidence': round(avg_confidence, 3),
            'stability_score': 1.0 - (abs(avg_pan) + abs(avg_tilt)) / 20.0
        }
    
    def _calculate_engagement_metrics(self, frame_analyses: List[FrameMotionAnalysis]) -> Dict[str, Any]:
        """Calculate overall engagement metrics"""
        if not frame_analyses:
            return {}
        
        engagement_scores = [f.engagement_score for f in frame_analyses]
        motion_scores = [f.overall_motion_score for f in frame_analyses]
        
        return {
            'average_engagement': round(np.mean(engagement_scores), 3),
            'max_engagement': round(np.max(engagement_scores), 3),
            'min_engagement': round(np.min(engagement_scores), 3),
            'engagement_variance': round(np.var(engagement_scores), 3),
            'average_motion_score': round(np.mean(motion_scores), 3),
            'motion_consistency': round(1.0 - np.var(motion_scores), 3),
            'high_engagement_ratio': round(np.mean([1 for s in engagement_scores if s > 0.6]), 3)
        }
    
    def _calculate_flow_success_rate(self) -> float:
        """Calculate optical flow success rate from recent history"""
        if not self.motion_history:
            return 0.0
        
        successful_frames = sum(1 for h in self.motion_history if h['point_count'] > 0)
        return successful_frames / len(self.motion_history)
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            'success': False,
            'error': error_message,
            'system_id': self.system_id,
            'system_name': self.system_name,
            'timestamp': datetime.now().isoformat(),
            'frame_analyses': [],
            'detected_patterns': [],
            'motion_timeline': [],
            'camera_movement_summary': {},
            'engagement_metrics': {}
        }
    
    def _system_health_check(self) -> Dict[str, Any]:
        """System-specific health check"""
        health_data = {}
        
        try:
            # Check optical flow tracker
            health_data['optical_flow_tracker'] = 'initialized' if self.flow_tracker else 'not_initialized'
            
            # Check motion history
            health_data['motion_history_size'] = len(self.motion_history)
            
            # Check dependencies
            health_data['dependencies'] = self._check_dependencies()
            
            # Memory status
            health_data['memory_usage'] = self.get_memory_usage()
            
            # Configuration status
            health_data['configuration'] = {
                'sample_rate': self.sample_rate,
                'max_frames': self.max_frames,
                'max_features': self.flow_tracker.max_features if self.flow_tracker else 0
            }
            
            # Flow success rate
            health_data['optical_flow_success_rate'] = self._calculate_flow_success_rate()
            
            return health_data
            
        except Exception as e:
            return {'error': str(e)}
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available"""
        dependencies = {}
        
        try:
            import cv2
            dependencies['opencv'] = True
        except ImportError:
            dependencies['opencv'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        return dependencies

# Legacy compatibility function
def analyze_scene_motion(video_path: str, config: Dict = None) -> Dict[str, Any]:
    """
    Legacy compatibility function for existing integrations
    
    Args:
        video_path: Path to video file
        config: Optional configuration overrides
        
    Returns:
        Scene motion analysis results in legacy format
    """
    try:
        # Create engine instance
        engine = SceneMotionEngine(config)
        
        # Process video
        result = engine.process_request(video_path)
        
        if result.get('success') is not False:
            return result
        else:
            return {
                'system_id': '09',
                'error': result.get('error', 'Unknown error'),
                'frame_analyses': [],
                'detected_patterns': []
            }
    
    except Exception as e:
        logger.error(f"Legacy scene motion analysis function failed: {e}")
        return {
            'system_id': '09',
            'error': str(e),
            'frame_analyses': [],
            'detected_patterns': []
        }
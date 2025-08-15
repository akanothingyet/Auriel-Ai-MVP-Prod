"""
Data models for Motion Tracking Intelligence System 03
=====================================================

This module defines the data structures used by the motion tracking system
for representing motion data, trajectories, and tracking results.
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import numpy as np


@dataclass
class Point2D:
    """2D point coordinates"""
    x: float
    y: float
    
    def distance_to(self, other: 'Point2D') -> float:
        """Calculate Euclidean distance to another point"""
        return np.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)
    
    def to_tuple(self) -> Tuple[float, float]:
        """Convert to tuple format"""
        return (self.x, self.y)
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary format"""
        return {'x': self.x, 'y': self.y}


@dataclass
class BoundingBox:
    """Bounding box for tracked objects"""
    x: float  # Top-left x coordinate (normalized 0-1)
    y: float  # Top-left y coordinate (normalized 0-1)
    width: float  # Width (normalized 0-1)
    height: float  # Height (normalized 0-1)
    
    @property
    def center(self) -> Point2D:
        """Get center point of bounding box"""
        return Point2D(
            x=self.x + self.width / 2,
            y=self.y + self.height / 2
        )
    
    @property
    def area(self) -> float:
        """Get area of bounding box"""
        return self.width * self.height
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary format"""
        return {
            'x': self.x,
            'y': self.y,
            'width': self.width,
            'height': self.height,
            'center': self.center.to_dict(),
            'area': self.area
        }


@dataclass
class MotionVector:
    """Motion vector representing movement"""
    dx: float  # Change in x
    dy: float  # Change in y
    magnitude: float  # Speed/magnitude
    direction: float  # Direction in radians
    
    @classmethod
    def from_points(cls, p1: Point2D, p2: Point2D, time_delta: float = 1.0) -> 'MotionVector':
        """Create motion vector from two points"""
        dx = p2.x - p1.x
        dy = p2.y - p1.y
        magnitude = np.sqrt(dx**2 + dy**2) / time_delta
        direction = np.arctan2(dy, dx)
        
        return cls(dx=dx, dy=dy, magnitude=magnitude, direction=direction)
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary format"""
        return {
            'dx': self.dx,
            'dy': self.dy,
            'magnitude': self.magnitude,
            'direction': self.direction,
            'direction_degrees': np.degrees(self.direction)
        }


@dataclass
class TrajectoryPoint:
    """Single point in a trajectory"""
    position: Point2D
    timestamp: float
    frame_index: int
    velocity: Optional[MotionVector] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'position': self.position.to_dict(),
            'timestamp': self.timestamp,
            'frame_index': self.frame_index,
            'velocity': self.velocity.to_dict() if self.velocity else None
        }


@dataclass
class Trajectory:
    """Complete trajectory of a tracked object"""
    track_id: int
    points: List[TrajectoryPoint]
    start_time: float
    end_time: float
    total_distance: float = 0.0
    average_speed: float = 0.0
    max_speed: float = 0.0
    
    def __post_init__(self):
        """Calculate trajectory statistics"""
        if len(self.points) > 1:
            self._calculate_statistics()
    
    def _calculate_statistics(self):
        """Calculate trajectory statistics"""
        distances = []
        speeds = []
        
        for i in range(1, len(self.points)):
            prev_point = self.points[i-1]
            curr_point = self.points[i]
            
            # Calculate distance
            distance = prev_point.position.distance_to(curr_point.position)
            distances.append(distance)
            
            # Calculate speed
            time_delta = curr_point.timestamp - prev_point.timestamp
            if time_delta > 0:
                speed = distance / time_delta
                speeds.append(speed)
        
        self.total_distance = sum(distances)
        self.average_speed = np.mean(speeds) if speeds else 0.0
        self.max_speed = max(speeds) if speeds else 0.0
    
    def add_point(self, point: TrajectoryPoint):
        """Add a new point to the trajectory"""
        self.points.append(point)
        self.end_time = point.timestamp
        
        if len(self.points) > 1:
            self._calculate_statistics()
    
    @property
    def duration(self) -> float:
        """Get trajectory duration"""
        return self.end_time - self.start_time
    
    @property
    def length(self) -> int:
        """Get number of points in trajectory"""
        return len(self.points)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'track_id': self.track_id,
            'points': [point.to_dict() for point in self.points],
            'start_time': self.start_time,
            'end_time': self.end_time,
            'duration': self.duration,
            'length': self.length,
            'total_distance': self.total_distance,
            'average_speed': self.average_speed,
            'max_speed': self.max_speed
        }


@dataclass
class TrackedObject:
    """Tracked object with motion information"""
    track_id: int
    bounding_box: BoundingBox
    confidence: float
    trajectory: Trajectory
    motion_vector: Optional[MotionVector] = None
    last_seen_frame: int = 0
    frames_since_detection: int = 0
    is_active: bool = True
    
    def update_position(self, new_bbox: BoundingBox, frame_index: int, timestamp: float):
        """Update object position and trajectory"""
        # Create new trajectory point
        new_point = TrajectoryPoint(
            position=new_bbox.center,
            timestamp=timestamp,
            frame_index=frame_index
        )
        
        # Calculate motion vector if we have previous positions
        if len(self.trajectory.points) > 0:
            prev_point = self.trajectory.points[-1]
            time_delta = timestamp - prev_point.timestamp
            
            if time_delta > 0:
                new_point.velocity = MotionVector.from_points(
                    prev_point.position,
                    new_point.position,
                    time_delta
                )
                self.motion_vector = new_point.velocity
        
        # Update trajectory
        self.trajectory.add_point(new_point)
        
        # Update tracking info
        self.bounding_box = new_bbox
        self.last_seen_frame = frame_index
        self.frames_since_detection = 0
    
    def mark_missed(self):
        """Mark object as missed in current frame"""
        self.frames_since_detection += 1
        
        # Deactivate if missed for too long
        if self.frames_since_detection > 10:
            self.is_active = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'track_id': self.track_id,
            'bounding_box': self.bounding_box.to_dict(),
            'confidence': self.confidence,
            'trajectory': self.trajectory.to_dict(),
            'motion_vector': self.motion_vector.to_dict() if self.motion_vector else None,
            'last_seen_frame': self.last_seen_frame,
            'frames_since_detection': self.frames_since_detection,
            'is_active': self.is_active
        }


@dataclass
class MotionAnalysis:
    """Motion analysis results for a frame"""
    frame_index: int
    timestamp: float
    motion_intensity: float  # Overall motion intensity (0-1)
    motion_areas: List[BoundingBox]  # Areas with significant motion
    dominant_motion_direction: Optional[float] = None  # Dominant direction in radians
    total_motion_pixels: int = 0
    motion_percentage: float = 0.0  # Percentage of frame with motion
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'frame_index': self.frame_index,
            'timestamp': self.timestamp,
            'motion_intensity': self.motion_intensity,
            'motion_areas': [area.to_dict() for area in self.motion_areas],
            'dominant_motion_direction': self.dominant_motion_direction,
            'dominant_motion_direction_degrees': np.degrees(self.dominant_motion_direction) if self.dominant_motion_direction else None,
            'total_motion_pixels': self.total_motion_pixels,
            'motion_percentage': self.motion_percentage
        }


@dataclass
class FrameMotionResult:
    """Motion tracking result for a single frame"""
    success: bool
    frame_index: int
    timestamp: float
    tracked_objects: List[TrackedObject]
    motion_analysis: MotionAnalysis
    processing_time: float = 0.0
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'success': self.success,
            'frame_index': self.frame_index,
            'timestamp': self.timestamp,
            'tracked_objects': [obj.to_dict() for obj in self.tracked_objects],
            'motion_analysis': self.motion_analysis.to_dict(),
            'processing_time': self.processing_time,
            'error': self.error
        }


@dataclass
class VideoMotionResult:
    """Complete motion tracking result for a video"""
    success: bool
    video_path: str
    total_frames: int
    processed_frames: int
    frame_results: List[FrameMotionResult]
    unique_tracks: Dict[int, Trajectory]  # Track ID -> Complete trajectory
    motion_summary: Dict[str, Any]
    processing_time: float = 0.0
    metadata: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    
    def __post_init__(self):
        """Calculate motion summary statistics"""
        if self.success and self.frame_results:
            self._calculate_motion_summary()
    
    def _calculate_motion_summary(self):
        """Calculate summary statistics"""
        motion_intensities = []
        active_tracks = set()
        total_motion_pixels = 0
        motion_percentages = []
        
        for frame_result in self.frame_results:
            if frame_result.success:
                motion_intensities.append(frame_result.motion_analysis.motion_intensity)
                motion_percentages.append(frame_result.motion_analysis.motion_percentage)
                total_motion_pixels += frame_result.motion_analysis.total_motion_pixels
                
                for obj in frame_result.tracked_objects:
                    if obj.is_active:
                        active_tracks.add(obj.track_id)
        
        self.motion_summary = {
            'average_motion_intensity': np.mean(motion_intensities) if motion_intensities else 0.0,
            'max_motion_intensity': max(motion_intensities) if motion_intensities else 0.0,
            'average_motion_percentage': np.mean(motion_percentages) if motion_percentages else 0.0,
            'total_unique_tracks': len(active_tracks),
            'total_motion_pixels': total_motion_pixels,
            'frames_with_motion': sum(1 for intensity in motion_intensities if intensity > 0.1),
            'motion_activity_ratio': sum(1 for intensity in motion_intensities if intensity > 0.1) / len(motion_intensities) if motion_intensities else 0.0
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'success': self.success,
            'video_path': self.video_path,
            'total_frames': self.total_frames,
            'processed_frames': self.processed_frames,
            'frame_results': [result.to_dict() for result in self.frame_results],
            'unique_tracks': {track_id: trajectory.to_dict() for track_id, trajectory in self.unique_tracks.items()},
            'motion_summary': self.motion_summary,
            'processing_time': self.processing_time,
            'metadata': self.metadata or {},
            'error': self.error
        }


@dataclass
class MotionConfig:
    """Configuration for motion tracking"""
    background_subtractor: str = 'MOG2'  # 'MOG2', 'KNN', 'GMM'
    motion_threshold: float = 0.1  # Minimum motion intensity to consider
    min_contour_area: int = 500  # Minimum contour area for motion detection
    max_objects: int = 50  # Maximum number of objects to track
    track_max_age: int = 10  # Maximum frames to keep inactive tracks
    track_min_hits: int = 3  # Minimum detections to create track
    iou_threshold: float = 0.3  # IoU threshold for matching detections to tracks
    enable_trajectory_smoothing: bool = True
    enable_kalman_filtering: bool = False  # Optional Kalman filter
    fallback_method: str = 'frame_diff'  # 'frame_diff', 'optical_flow'
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'background_subtractor': self.background_subtractor,
            'motion_threshold': self.motion_threshold,
            'min_contour_area': self.min_contour_area,
            'max_objects': self.max_objects,
            'track_max_age': self.track_max_age,
            'track_min_hits': self.track_min_hits,
            'iou_threshold': self.iou_threshold,
            'enable_trajectory_smoothing': self.enable_trajectory_smoothing,
            'enable_kalman_filtering': self.enable_kalman_filtering,
            'fallback_method': self.fallback_method
        }
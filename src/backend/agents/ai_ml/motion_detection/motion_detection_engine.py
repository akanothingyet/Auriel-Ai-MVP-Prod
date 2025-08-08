"""
Motion Detection Intelligence Engine - Real AI Implementation
==========================================================

Advanced motion detection and analysis system using OpenCV and deep learning
for viral video optimization and action sequence identification.
"""

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from pathlib import Path
import asyncio
from datetime import datetime
import json

# Core ML imports
from sklearn.cluster import DBSCAN
from scipy.spatial.distance import cosine
import mediapipe as mp

logger = logging.getLogger(__name__)


class MotionType(Enum):
    """Types of motion detected in video."""
    STATIC = "static"
    SLOW_PAN = "slow_pan"
    FAST_PAN = "fast_pan"
    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    SHAKE = "shake"
    TILT = "tilt"
    ROTATION = "rotation"
    SMOOTH_TRACKING = "smooth_tracking"
    JERKY_MOVEMENT = "jerky_movement"
    ACTION_SEQUENCE = "action_sequence"
    DANCE_MOVEMENT = "dance_movement"
    SPORT_ACTION = "sport_action"


class ActionType(Enum):
    """Types of actions detected."""
    DANCING = "dancing"
    RUNNING = "running"
    JUMPING = "jumping"
    WAVING = "waving"
    POINTING = "pointing"
    CLAPPING = "clapping"
    SPORTS = "sports"
    COOKING = "cooking"
    TALKING = "talking"
    UNKNOWN = "unknown"


@dataclass
class MotionSegment:
    """A segment of motion in the video."""
    start_time: float
    end_time: float
    motion_type: MotionType
    intensity: float  # 0.0 to 1.0
    direction: Optional[Tuple[float, float]] = None  # (x, y) direction vector
    confidence: float = 0.0
    keypoints: List[Tuple[int, int]] = field(default_factory=list)


@dataclass
class ActionSequence:
    """An action sequence detected in video."""
    start_time: float
    end_time: float
    action_type: ActionType
    confidence: float
    bounding_box: Optional[Tuple[int, int, int, int]] = None
    pose_keypoints: List[List[Tuple[int, int]]] = field(default_factory=list)


@dataclass
class MotionAnalysisResult:
    """Complete motion analysis result."""
    motion_segments: List[MotionSegment]
    action_sequences: List[ActionSequence]
    overall_motion_score: float
    viral_potential_score: float
    camera_movement_quality: float
    engagement_moments: List[Tuple[float, float, str]]  # (start, end, reason)
    metadata: Dict[str, Any] = field(default_factory=dict)


class OpticalFlowAnalyzer:
    """Advanced optical flow analysis for motion detection."""
    
    def __init__(self):
        self.lk_params = dict(
            winSize=(15, 15),
            maxLevel=2,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 0.03)
        )
        self.feature_params = dict(
            maxCorners=100,
            qualityLevel=0.3,
            minDistance=7,
            blockSize=7
        )
    
    def analyze_frame_motion(self, frame1: np.ndarray, frame2: np.ndarray) -> Dict[str, Any]:
        """Analyze motion between two frames using optical flow."""
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Detect corners in first frame
        p0 = cv2.goodFeaturesToTrack(gray1, mask=None, **self.feature_params)
        
        if p0 is None or len(p0) < 10:
            return {
                'motion_magnitude': 0.0,
                'motion_direction': (0.0, 0.0),
                'motion_type': MotionType.STATIC,
                'flow_vectors': []
            }
        
        # Calculate optical flow
        p1, st, err = cv2.calcOpticalFlowPyrLK(gray1, gray2, p0, None, **self.lk_params)
        
        # Select good points
        good_new = p1[st == 1]
        good_old = p0[st == 1]
        
        if len(good_new) < 5:
            return {
                'motion_magnitude': 0.0,
                'motion_direction': (0.0, 0.0),
                'motion_type': MotionType.STATIC,
                'flow_vectors': []
            }
        
        # Calculate motion vectors
        motion_vectors = good_new - good_old
        motion_magnitudes = np.linalg.norm(motion_vectors, axis=1)
        
        # Overall motion characteristics
        avg_magnitude = np.mean(motion_magnitudes)
        avg_direction = np.mean(motion_vectors, axis=0)
        motion_variance = np.var(motion_magnitudes)
        
        # Classify motion type
        motion_type = self._classify_motion_type(avg_magnitude, avg_direction, motion_variance, motion_vectors)
        
        return {
            'motion_magnitude': float(avg_magnitude),
            'motion_direction': tuple(avg_direction.astype(float)),
            'motion_type': motion_type,
            'motion_variance': float(motion_variance),
            'flow_vectors': motion_vectors.tolist(),
            'good_points': len(good_new)
        }
    
    def _classify_motion_type(self, magnitude: float, direction: np.ndarray, 
                            variance: float, vectors: np.ndarray) -> MotionType:
        """Classify the type of motion based on flow analysis."""
        if magnitude < 2.0:
            return MotionType.STATIC
        
        # Check for zoom (radial motion)
        center = np.array([320, 240])  # Assume video center
        radial_consistency = self._check_radial_motion(vectors, center)
        
        if radial_consistency > 0.7:
            if np.mean(np.linalg.norm(vectors, axis=1)) > 0:
                return MotionType.ZOOM_IN
            else:
                return MotionType.ZOOM_OUT
        
        # Check for pan (consistent direction)
        direction_consistency = self._check_direction_consistency(vectors)
        
        if direction_consistency > 0.8:
            if magnitude > 10:
                return MotionType.FAST_PAN
            else:
                return MotionType.SLOW_PAN
        
        # Check for shake (high variance, random directions)
        if variance > 20:
            return MotionType.SHAKE
        
        # Check for smooth tracking
        if direction_consistency > 0.6 and variance < 10:
            return MotionType.SMOOTH_TRACKING
        
        return MotionType.JERKY_MOVEMENT
    
    def _check_radial_motion(self, vectors: np.ndarray, center: np.ndarray) -> float:
        """Check how much motion is radial from center."""
        if len(vectors) == 0:
            return 0.0
        
        # Calculate expected radial directions
        points = np.random.rand(len(vectors), 2) * 640  # Assume 640x480
        radial_dirs = points - center
        radial_dirs = radial_dirs / np.linalg.norm(radial_dirs, axis=1, keepdims=True)
        
        # Compare with actual motion directions
        motion_dirs = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
        similarities = np.abs(np.sum(motion_dirs * radial_dirs, axis=1))
        
        return float(np.mean(similarities))
    
    def _check_direction_consistency(self, vectors: np.ndarray) -> float:
        """Check how consistent motion directions are."""
        if len(vectors) == 0:
            return 0.0
        
        # Normalize vectors
        norms = np.linalg.norm(vectors, axis=1)
        valid_vectors = vectors[norms > 0]
        
        if len(valid_vectors) < 2:
            return 0.0
        
        normalized = valid_vectors / np.linalg.norm(valid_vectors, axis=1, keepdims=True)
        
        # Calculate pairwise cosine similarities
        similarities = []
        for i in range(len(normalized)):
            for j in range(i + 1, len(normalized)):
                sim = np.dot(normalized[i], normalized[j])
                similarities.append(sim)
        
        return float(np.mean(similarities)) if similarities else 0.0


class PoseActionDetector:
    """Detect human actions using pose estimation."""
    
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.pose_history = []
        self.action_buffer = []
    
    def detect_pose_actions(self, frame: np.ndarray, timestamp: float) -> Optional[ActionType]:
        """Detect actions from pose keypoints."""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(rgb_frame)
        
        if not results.pose_landmarks:
            return None
        
        # Extract keypoints
        keypoints = []
        for landmark in results.pose_landmarks.landmark:
            keypoints.append([landmark.x, landmark.y, landmark.z])
        
        self.pose_history.append((timestamp, keypoints))
        
        # Keep only recent history (last 1 second at 30 FPS)
        if len(self.pose_history) > 30:
            self.pose_history.pop(0)
        
        # Analyze movement patterns
        if len(self.pose_history) >= 10:
            action = self._classify_action_from_poses()
            return action
        
        return None
    
    def _classify_action_from_poses(self) -> ActionType:
        """Classify action based on pose history."""
        if len(self.pose_history) < 10:
            return ActionType.UNKNOWN
        
        # Get recent poses
        recent_poses = [pose[1] for pose in self.pose_history[-10:]]
        
        # Calculate movement velocities for key joints
        velocities = self._calculate_joint_velocities(recent_poses)
        
        # Hand movement analysis
        hand_velocity = max(velocities.get('left_wrist', 0), velocities.get('right_wrist', 0))
        
        # Foot movement analysis
        foot_velocity = max(velocities.get('left_ankle', 0), velocities.get('right_ankle', 0))
        
        # Classify based on movement patterns
        if hand_velocity > 0.3 and foot_velocity > 0.2:
            return ActionType.DANCING
        elif hand_velocity > 0.4:
            if self._check_waving_pattern(recent_poses):
                return ActionType.WAVING
            elif self._check_clapping_pattern(recent_poses):
                return ActionType.CLAPPING
            else:
                return ActionType.TALKING
        elif foot_velocity > 0.3:
            if self._check_jumping_pattern(recent_poses):
                return ActionType.JUMPING
            else:
                return ActionType.RUNNING
        
        return ActionType.UNKNOWN
    
    def _calculate_joint_velocities(self, poses: List[List[List[float]]]) -> Dict[str, float]:
        """Calculate velocities for key joints."""
        joint_indices = {
            'left_wrist': 15,
            'right_wrist': 16,
            'left_ankle': 27,
            'right_ankle': 28,
            'nose': 0
        }
        
        velocities = {}
        
        for joint_name, idx in joint_indices.items():
            if idx < len(poses[0]):
                positions = [pose[idx][:2] for pose in poses if len(pose) > idx]
                if len(positions) >= 2:
                    velocity = 0.0
                    for i in range(1, len(positions)):
                        dx = positions[i][0] - positions[i-1][0]
                        dy = positions[i][1] - positions[i-1][1]
                        velocity += np.sqrt(dx*dx + dy*dy)
                    velocities[joint_name] = velocity / len(positions)
        
        return velocities
    
    def _check_waving_pattern(self, poses: List[List[List[float]]]) -> bool:
        """Check if poses show waving pattern."""
        if len(poses) < 5:
            return False
        
        # Check for rhythmic hand movement
        right_wrist_y = [pose[16][1] for pose in poses if len(pose) > 16]
        
        if len(right_wrist_y) < 5:
            return False
        
        # Look for oscillating pattern
        peaks = 0
        for i in range(1, len(right_wrist_y) - 1):
            if right_wrist_y[i] > right_wrist_y[i-1] and right_wrist_y[i] > right_wrist_y[i+1]:
                peaks += 1
        
        return peaks >= 2
    
    def _check_clapping_pattern(self, poses: List[List[List[float]]]) -> bool:
        """Check if poses show clapping pattern."""
        if len(poses) < 5:
            return False
        
        # Check distance between hands
        hand_distances = []
        for pose in poses:
            if len(pose) > 16:
                left_hand = pose[15][:2]
                right_hand = pose[16][:2]
                distance = np.sqrt((left_hand[0] - right_hand[0])**2 + 
                                 (left_hand[1] - right_hand[1])**2)
                hand_distances.append(distance)
        
        if len(hand_distances) < 5:
            return False
        
        # Look for rhythmic coming together and apart
        min_dist = min(hand_distances)
        max_dist = max(hand_distances)
        
        return (max_dist - min_dist) > 0.2  # Significant variation
    
    def _check_jumping_pattern(self, poses: List[List[List[float]]]) -> bool:
        """Check if poses show jumping pattern."""
        if len(poses) < 5:
            return False
        
        # Check vertical movement of hip center
        hip_heights = []
        for pose in poses:
            if len(pose) > 24:
                left_hip = pose[23][1]
                right_hip = pose[24][1]
                hip_center = (left_hip + right_hip) / 2
                hip_heights.append(hip_center)
        
        if len(hip_heights) < 5:
            return False
        
        # Look for significant vertical variation
        height_range = max(hip_heights) - min(hip_heights)
        return height_range > 0.1


class MotionDetectionEngine:
    """Main motion detection intelligence engine."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.optical_flow = OpticalFlowAnalyzer()
        self.pose_detector = PoseActionDetector()
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(detectShadows=True)
        
        # Motion analysis parameters
        self.motion_threshold = self.config.get('motion_threshold', 5.0)
        self.segment_min_duration = self.config.get('segment_min_duration', 0.5)
        self.viral_motion_factors = {
            'rhythm_consistency': 0.3,
            'action_diversity': 0.25,
            'camera_stability': 0.2,
            'engagement_moments': 0.25
        }
        
        logger.info("Motion Detection Engine initialized")
    
    async def analyze_video_motion(self, video_path: str) -> MotionAnalysisResult:
        """Comprehensive motion analysis of a video."""
        try:
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = frame_count / fps if fps > 0 else 0
            
            motion_segments = []
            action_sequences = []
            engagement_moments = []
            
            prev_frame = None
            current_segment = None
            current_action = None
            
            frame_idx = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                timestamp = frame_idx / fps if fps > 0 else frame_idx * 0.033
                
                # Motion analysis
                if prev_frame is not None:
                    motion_data = self.optical_flow.analyze_frame_motion(prev_frame, frame)
                    
                    # Update or create motion segment
                    current_segment = self._update_motion_segment(
                        current_segment, motion_data, timestamp, motion_segments
                    )
                    
                    # Check for engagement moments
                    if motion_data['motion_magnitude'] > 15 or motion_data['motion_type'] in [
                        MotionType.FAST_PAN, MotionType.SHAKE, MotionType.ACTION_SEQUENCE
                    ]:
                        engagement_moments.append((timestamp, timestamp + 0.5, "high_motion"))
                
                # Action detection (every 3rd frame for performance)
                if frame_idx % 3 == 0:
                    detected_action = self.pose_detector.detect_pose_actions(frame, timestamp)
                    
                    if detected_action and detected_action != ActionType.UNKNOWN:
                        current_action = self._update_action_sequence(
                            current_action, detected_action, timestamp, action_sequences
                        )
                        
                        # Mark as engagement moment
                        engagement_moments.append((timestamp, timestamp + 1.0, f"action_{detected_action.value}"))
                
                prev_frame = frame.copy()
                frame_idx += 1
                
                # Process in chunks to avoid memory issues
                if frame_idx % 300 == 0:  # Every 10 seconds at 30fps
                    await asyncio.sleep(0.01)  # Yield control
            
            cap.release()
            
            # Finalize any ongoing segments/actions
            if current_segment:
                motion_segments.append(current_segment)
            if current_action:
                action_sequences.append(current_action)
            
            # Calculate scores
            overall_motion_score = self._calculate_overall_motion_score(motion_segments)
            viral_potential_score = self._calculate_viral_potential(
                motion_segments, action_sequences, engagement_moments, duration
            )
            camera_quality_score = self._calculate_camera_quality(motion_segments)
            
            return MotionAnalysisResult(
                motion_segments=motion_segments,
                action_sequences=action_sequences,
                overall_motion_score=overall_motion_score,
                viral_potential_score=viral_potential_score,
                camera_movement_quality=camera_quality_score,
                engagement_moments=engagement_moments,
                metadata={
                    'duration': duration,
                    'fps': fps,
                    'frame_count': frame_count,
                    'analysis_timestamp': datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            logger.error(f"Error analyzing video motion: {str(e)}")
            raise
    
    def _update_motion_segment(self, current_segment: Optional[MotionSegment], 
                             motion_data: Dict[str, Any], timestamp: float,
                             segments: List[MotionSegment]) -> Optional[MotionSegment]:
        """Update or create motion segment based on current motion data."""
        motion_type = motion_data['motion_type']
        intensity = min(motion_data['motion_magnitude'] / 20.0, 1.0)  # Normalize to 0-1
        
        if current_segment is None:
            # Start new segment
            return MotionSegment(
                start_time=timestamp,
                end_time=timestamp,
                motion_type=motion_type,
                intensity=intensity,
                direction=motion_data['motion_direction'],
                confidence=0.8 if motion_data['good_points'] > 10 else 0.5
            )
        
        # Check if motion type is consistent
        if (current_segment.motion_type == motion_type and 
            abs(current_segment.intensity - intensity) < 0.3):
            # Continue current segment
            current_segment.end_time = timestamp
            current_segment.intensity = (current_segment.intensity + intensity) / 2
            return current_segment
        else:
            # Finalize current segment if it's long enough
            if current_segment.end_time - current_segment.start_time >= self.segment_min_duration:
                segments.append(current_segment)
            
            # Start new segment
            return MotionSegment(
                start_time=timestamp,
                end_time=timestamp,
                motion_type=motion_type,
                intensity=intensity,
                direction=motion_data['motion_direction'],
                confidence=0.8 if motion_data['good_points'] > 10 else 0.5
            )
    
    def _update_action_sequence(self, current_action: Optional[ActionSequence],
                              action_type: ActionType, timestamp: float,
                              sequences: List[ActionSequence]) -> Optional[ActionSequence]:
        """Update or create action sequence."""
        if current_action is None:
            return ActionSequence(
                start_time=timestamp,
                end_time=timestamp,
                action_type=action_type,
                confidence=0.7
            )
        
        if current_action.action_type == action_type:
            # Continue current action
            current_action.end_time = timestamp
            return current_action
        else:
            # Finalize current action if it's long enough
            if current_action.end_time - current_action.start_time >= 0.5:
                sequences.append(current_action)
            
            # Start new action
            return ActionSequence(
                start_time=timestamp,
                end_time=timestamp,
                action_type=action_type,
                confidence=0.7
            )
    
    def _calculate_overall_motion_score(self, segments: List[MotionSegment]) -> float:
        """Calculate overall motion score from segments."""
        if not segments:
            return 0.0
        
        total_intensity = sum(seg.intensity * (seg.end_time - seg.start_time) for seg in segments)
        total_duration = sum(seg.end_time - seg.start_time for seg in segments)
        
        if total_duration == 0:
            return 0.0
        
        avg_intensity = total_intensity / total_duration
        
        # Bonus for motion variety
        motion_types = set(seg.motion_type for seg in segments)
        variety_bonus = len(motion_types) / len(MotionType) * 0.2
        
        return min(avg_intensity + variety_bonus, 1.0)
    
    def _calculate_viral_potential(self, motion_segments: List[MotionSegment],
                                 action_sequences: List[ActionSequence],
                                 engagement_moments: List[Tuple[float, float, str]],
                                 duration: float) -> float:
        """Calculate viral potential score based on motion analysis."""
        if duration == 0:
            return 0.0
        
        # Rhythm consistency - regular motion patterns are more engaging
        rhythm_score = self._calculate_rhythm_consistency(motion_segments)
        
        # Action diversity - variety of actions increases engagement
        action_diversity = len(set(seq.action_type for seq in action_sequences)) / len(ActionType)
        
        # Camera stability - smooth camera work is preferred
        stability_score = self._calculate_camera_stability(motion_segments)
        
        # Engagement moments density
        engagement_density = len(engagement_moments) / duration if duration > 0 else 0
        engagement_score = min(engagement_density / 2.0, 1.0)  # Normalize to 0-1
        
        # Weighted combination
        viral_score = (
            rhythm_score * self.viral_motion_factors['rhythm_consistency'] +
            action_diversity * self.viral_motion_factors['action_diversity'] +
            stability_score * self.viral_motion_factors['camera_stability'] +
            engagement_score * self.viral_motion_factors['engagement_moments']
        )
        
        return min(viral_score, 1.0)
    
    def _calculate_rhythm_consistency(self, segments: List[MotionSegment]) -> float:
        """Calculate how consistent the motion rhythm is."""
        if len(segments) < 3:
            return 0.0
        
        # Calculate segment durations
        durations = [seg.end_time - seg.start_time for seg in segments]
        
        # Check for rhythmic patterns
        if len(durations) < 3:
            return 0.0
        
        # Calculate variance in durations (lower variance = more rhythmic)
        mean_duration = np.mean(durations)
        variance = np.var(durations)
        
        if mean_duration == 0:
            return 0.0
        
        # Normalize variance by mean (coefficient of variation)
        cv = np.sqrt(variance) / mean_duration
        
        # Convert to score (lower CV = higher score)
        rhythm_score = max(0, 1.0 - cv)
        
        return rhythm_score
    
    def _calculate_camera_stability(self, segments: List[MotionSegment]) -> float:
        """Calculate camera movement stability score."""
        if not segments:
            return 1.0
        
        # Penalize jerky movements and excessive shaking
        instability_penalty = 0.0
        total_duration = sum(seg.end_time - seg.start_time for seg in segments)
        
        for segment in segments:
            duration = segment.end_time - segment.start_time
            weight = duration / total_duration if total_duration > 0 else 0
            
            if segment.motion_type in [MotionType.SHAKE, MotionType.JERKY_MOVEMENT]:
                instability_penalty += weight * 0.5
            elif segment.motion_type in [MotionType.FAST_PAN]:
                instability_penalty += weight * 0.2
        
        return max(0.0, 1.0 - instability_penalty)
    
    def _calculate_camera_quality(self, segments: List[MotionSegment]) -> float:
        """Calculate overall camera movement quality."""
        return self._calculate_camera_stability(segments)
    
    def get_optimal_clip_moments(self, analysis_result: MotionAnalysisResult,
                               clip_duration: float = 15.0) -> List[Tuple[float, float, str]]:
        """Identify optimal moments for clip creation based on motion analysis."""
        clips = []
        
        # Sort engagement moments by importance
        sorted_moments = sorted(analysis_result.engagement_moments,
                              key=lambda x: self._score_engagement_moment(x[2]),
                              reverse=True)
        
        # Create clips around top engagement moments
        for start, end, reason in sorted_moments[:5]:  # Top 5 moments
            clip_start = max(0, start - clip_duration / 2)
            clip_end = clip_start + clip_duration
            
            # Ensure we don't overlap with existing clips
            overlaps = any(abs(clip_start - existing[0]) < clip_duration * 0.5 
                          for existing in clips)
            
            if not overlaps:
                clips.append((clip_start, clip_end, f"motion_{reason}"))
        
        return clips
    
    def _score_engagement_moment(self, reason: str) -> float:
        """Score the importance of an engagement moment."""
        scores = {
            'high_motion': 0.8,
            'action_dancing': 0.9,
            'action_jumping': 0.7,
            'action_waving': 0.6,
            'action_clapping': 0.8,
            'action_sports': 0.7
        }
        
        for key, score in scores.items():
            if key in reason:
                return score
        
        return 0.5  # Default score


# Factory function for easy instantiation
def create_motion_detection_engine(config: Optional[Dict[str, Any]] = None) -> MotionDetectionEngine:
    """Create a motion detection engine with the given configuration."""
    return MotionDetectionEngine(config)


# Async wrapper for batch processing
async def analyze_video_batch_motion(video_paths: List[str],
                                   config: Optional[Dict[str, Any]] = None) -> List[MotionAnalysisResult]:
    """Analyze motion for multiple videos concurrently."""
    engine = create_motion_detection_engine(config)
    
    tasks = [engine.analyze_video_motion(path) for path in video_paths]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Filter out exceptions and log errors
    valid_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            logger.error(f"Error analyzing video {video_paths[i]}: {str(result)}")
        else:
            valid_results.append(result)
    
    return valid_results
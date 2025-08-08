"""
Skeleton-Based Action Recognition Component - Phase 9.4
Advanced pose-based action recognition using human skeleton data
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import cv2
import torch
import json
from dataclasses import asdict
from scipy.spatial.distance import cosine
from sklearn.preprocessing import normalize

from .action_models import (
    SkeletonData, ActionRecognitionRequest, ActionDetection,
    ActionCategory, KINETICS_400_CATEGORIES
)

logger = logging.getLogger(__name__)

class SkeletonBasedRecognizer:
    """
    Skeleton-Based Action Recognition System
    
    Features:
    - Human pose estimation and tracking
    - Skeleton-based action classification
    - Pose sequence analysis
    - Joint movement pattern recognition
    - Multi-person pose tracking
    - Action intensity scoring
    """
    
    def __init__(self, 
                 device: torch.device,
                 confidence_threshold: float = 0.5):
        """
        Initialize SkeletonBasedRecognizer
        
        Args:
            device: Computing device for processing
            confidence_threshold: Minimum confidence for pose detection
        """
        self.device = device
        self.confidence_threshold = confidence_threshold
        
        # COCO pose model keypoints (17 points)
        self.coco_keypoints = [
            'nose', 'left_eye', 'right_eye', 'left_ear', 'right_ear',
            'left_shoulder', 'right_shoulder', 'left_elbow', 'right_elbow',
            'left_wrist', 'right_wrist', 'left_hip', 'right_hip',
            'left_knee', 'right_knee', 'left_ankle', 'right_ankle'
        ]
        
        # Body connections for pose visualization
        self.pose_connections = [
            (0, 1), (0, 2), (1, 3), (2, 4), (5, 6), (5, 7), (7, 9),
            (6, 8), (8, 10), (5, 11), (6, 12), (11, 12), (11, 13),
            (13, 15), (12, 14), (14, 16)
        ]
        
        # Action-specific joint importance weights
        self.joint_weights = {
            "dance_actions": {
                "left_shoulder": 1.0, "right_shoulder": 1.0,
                "left_hip": 0.8, "right_hip": 0.8,
                "left_wrist": 0.9, "right_wrist": 0.9
            },
            "sport_actions": {
                "left_knee": 1.0, "right_knee": 1.0,
                "left_ankle": 0.9, "right_ankle": 0.9,
                "left_shoulder": 0.8, "right_shoulder": 0.8
            },
            "gesture_actions": {
                "left_wrist": 1.0, "right_wrist": 1.0,
                "left_elbow": 0.8, "right_elbow": 0.8,
                "nose": 0.6
            }
        }
        
        # Skeleton sequence parameters
        self.sequence_length = 16  # frames
        self.overlap_frames = 8
        
        logger.info("SkeletonBasedRecognizer initialized")

    async def initialize(self):
        """Initialize skeleton recognition models"""
        try:
            # Initialize pose estimation model
            await self._initialize_pose_estimator()
            
            # Initialize skeleton action classifier
            await self._initialize_skeleton_classifier()
            
            # Initialize pose tracking system
            await self._initialize_pose_tracker()
            
            logger.info("Skeleton-based recognizer initialization completed")
            
        except Exception as e:
            logger.error(f"Failed to initialize skeleton recognizer: {e}")
            raise

    async def _initialize_pose_estimator(self):
        """Initialize pose estimation model"""
        try:
            # In production, use OpenPose, MediaPipe, or similar
            # For MVP, use mock pose estimator
            
            self.pose_estimator = MockPoseEstimator(
                keypoint_count=17,
                device=self.device,
                confidence_threshold=self.confidence_threshold
            )
            
            logger.info("Pose estimator initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize pose estimator: {e}")
            raise

    async def _initialize_skeleton_classifier(self):
        """Initialize skeleton-based action classifier"""
        try:
            # In production, use ST-GCN, PoseNet, or similar
            # For MVP, use mock classifier
            
            self.skeleton_classifier = MockSkeletonClassifier(
                action_categories=KINETICS_400_CATEGORIES,
                sequence_length=self.sequence_length,
                device=self.device
            )
            
            logger.info("Skeleton classifier initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize skeleton classifier: {e}")
            raise

    async def _initialize_pose_tracker(self):
        """Initialize multi-person pose tracking"""
        try:
            self.pose_tracker = MockPoseTracker(
                max_persons=5,
                tracking_threshold=0.3,
                device=self.device
            )
            
            logger.info("Pose tracker initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize pose tracker: {e}")
            raise

    async def analyze_skeleton_actions(self, video_data: Dict[str, Any],
                                     request: ActionRecognitionRequest) -> List[SkeletonData]:
        """
        Analyze skeleton-based actions in video
        
        Args:
            video_data: Video frames and metadata
            request: Action recognition request parameters
            
        Returns:
            List of SkeletonData with pose and action information
        """
        try:
            logger.info("Starting skeleton-based action analysis")
            
            frames = video_data["frames"]
            frame_rate = video_data["frame_rate"]
            
            # Extract pose sequences from video
            pose_sequences = await self._extract_pose_sequences(frames, frame_rate)
            
            # Track poses across frames
            tracked_poses = await self._track_poses(pose_sequences, frame_rate)
            
            # Classify actions from pose sequences
            skeleton_actions = await self._classify_skeleton_actions(
                tracked_poses, frame_rate, request
            )
            
            # Create SkeletonData objects
            skeleton_data = []
            for i, pose_seq in enumerate(tracked_poses):
                for j, pose in enumerate(pose_seq):
                    skeleton_datum = SkeletonData(
                        keypoints=pose["keypoints"],
                        frame_number=pose["frame_number"],
                        timestamp=pose["timestamp"],
                        person_id=pose["person_id"],
                        pose_confidence=pose["confidence"],
                        joints_visibility=pose["visibility"]
                    )
                    skeleton_data.append(skeleton_datum)
            
            logger.info(f"Skeleton analysis completed: {len(skeleton_data)} pose detections")
            return skeleton_data
            
        except Exception as e:
            logger.error(f"Skeleton action analysis failed: {e}")
            return []

    async def _extract_pose_sequences(self, frames: List[np.ndarray], 
                                    frame_rate: float) -> List[Dict[str, Any]]:
        """Extract pose sequences from video frames"""
        try:
            pose_sequences = []
            
            for frame_idx, frame in enumerate(frames):
                timestamp = frame_idx / frame_rate
                
                # Estimate poses in current frame
                poses = await self.pose_estimator.estimate_poses(frame)
                
                # Process each detected person
                for person_idx, pose in enumerate(poses):
                    if pose["confidence"] >= self.confidence_threshold:
                        pose_data = {
                            "frame_number": frame_idx,
                            "timestamp": timestamp,
                            "person_id": person_idx,  # Will be updated by tracker
                            "keypoints": pose["keypoints"],
                            "confidence": pose["confidence"],
                            "visibility": pose["visibility"],
                            "bounding_box": pose.get("bounding_box"),
                            "pose_features": self._extract_pose_features(pose["keypoints"])
                        }
                        pose_sequences.append(pose_data)
            
            logger.debug(f"Extracted {len(pose_sequences)} pose detections from {len(frames)} frames")
            return pose_sequences
            
        except Exception as e:
            logger.error(f"Pose sequence extraction failed: {e}")
            return []

    async def _track_poses(self, pose_sequences: List[Dict[str, Any]], 
                         frame_rate: float) -> List[List[Dict[str, Any]]]:
        """Track poses across frames to maintain person identity"""
        try:
            if not pose_sequences:
                return []
            
            # Group poses by frame
            frames_poses = {}
            for pose in pose_sequences:
                frame_num = pose["frame_number"]
                if frame_num not in frames_poses:
                    frames_poses[frame_num] = []
                frames_poses[frame_num].append(pose)
            
            # Track poses using pose tracker
            tracked_sequences = await self.pose_tracker.track_poses(frames_poses)
            
            # Group by person ID
            person_sequences = {}
            for pose in tracked_sequences:
                person_id = pose["person_id"]
                if person_id not in person_sequences:
                    person_sequences[person_id] = []
                person_sequences[person_id].append(pose)
            
            # Sort each person's sequence by frame number
            for person_id in person_sequences:
                person_sequences[person_id].sort(key=lambda x: x["frame_number"])
            
            # Convert to list format
            tracked_pose_lists = list(person_sequences.values())
            
            logger.debug(f"Tracked {len(tracked_pose_lists)} person sequences")
            return tracked_pose_lists
            
        except Exception as e:
            logger.error(f"Pose tracking failed: {e}")
            return []

    async def _classify_skeleton_actions(self, tracked_poses: List[List[Dict[str, Any]]],
                                       frame_rate: float,
                                       request: ActionRecognitionRequest) -> List[ActionDetection]:
        """Classify actions from tracked pose sequences"""
        try:
            skeleton_actions = []
            
            for person_poses in tracked_poses:
                if len(person_poses) < self.sequence_length:
                    continue
                
                # Process pose sequence in sliding windows
                for i in range(0, len(person_poses) - self.sequence_length, self.overlap_frames):
                    sequence = person_poses[i:i + self.sequence_length]
                    
                    # Extract sequence features
                    sequence_features = self._extract_sequence_features(sequence)
                    
                    # Classify action
                    action_predictions = await self.skeleton_classifier.classify_action(
                        sequence_features, sequence
                    )
                    
                    # Convert predictions to ActionDetection objects
                    for prediction in action_predictions:
                        if prediction["confidence"] >= request.detection_threshold:
                            start_time = sequence[0]["timestamp"]
                            end_time = sequence[-1]["timestamp"]
                            
                            action = ActionDetection(
                                action_id=prediction["action_id"],
                                action_name=prediction["action_name"],
                                category=self._get_action_category_from_skeleton(prediction["action_name"]),
                                confidence=prediction["confidence"],
                                start_time=start_time,
                                end_time=end_time,
                                duration=end_time - start_time,
                                keypoints=self._get_representative_keypoints(sequence),
                                viral_score=self._calculate_skeleton_viral_score(
                                    prediction["action_name"], sequence_features
                                ),
                                engagement_prediction=prediction.get("engagement_score", 0.5),
                                metadata={
                                    "skeleton_prediction": prediction,
                                    "sequence_features": sequence_features,
                                    "person_id": sequence[0]["person_id"],
                                    "pose_quality": np.mean([p["confidence"] for p in sequence])
                                }
                            )
                            skeleton_actions.append(action)
            
            logger.debug(f"Classified {len(skeleton_actions)} skeleton-based actions")
            return skeleton_actions
            
        except Exception as e:
            logger.error(f"Skeleton action classification failed: {e}")
            return []

    def _extract_pose_features(self, keypoints: List[Tuple[float, float, float]]) -> Dict[str, Any]:
        """Extract features from single pose"""
        try:
            features = {
                "joint_angles": [],
                "limb_lengths": [],
                "pose_symmetry": 0.0,
                "center_of_mass": (0.0, 0.0),
                "pose_compactness": 0.0,
                "upper_body_activity": 0.0,
                "lower_body_activity": 0.0
            }
            
            if len(keypoints) < 17:  # COCO keypoints
                return features
            
            # Calculate joint angles
            features["joint_angles"] = self._calculate_joint_angles(keypoints)
            
            # Calculate limb lengths
            features["limb_lengths"] = self._calculate_limb_lengths(keypoints)
            
            # Calculate pose symmetry
            features["pose_symmetry"] = self._calculate_pose_symmetry(keypoints)
            
            # Calculate center of mass
            features["center_of_mass"] = self._calculate_center_of_mass(keypoints)
            
            # Calculate pose compactness
            features["pose_compactness"] = self._calculate_pose_compactness(keypoints)
            
            # Calculate body region activity
            features["upper_body_activity"] = self._calculate_upper_body_activity(keypoints)
            features["lower_body_activity"] = self._calculate_lower_body_activity(keypoints)
            
            return features
            
        except Exception as e:
            logger.warning(f"Pose feature extraction failed: {e}")
            return {}

    def _extract_sequence_features(self, sequence: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract features from pose sequence"""
        try:
            features = {
                "sequence_length": len(sequence),
                "temporal_features": [],
                "movement_patterns": {},
                "action_intensity": 0.0,
                "rhythm_features": {},
                "spatial_features": {}
            }
            
            # Extract temporal movement features
            for i in range(1, len(sequence)):
                prev_pose = sequence[i-1]["keypoints"]
                curr_pose = sequence[i]["keypoints"]
                
                # Calculate keypoint velocities
                velocities = []
                for j in range(min(len(prev_pose), len(curr_pose))):
                    prev_x, prev_y = prev_pose[j][:2]
                    curr_x, curr_y = curr_pose[j][:2]
                    
                    velocity = np.sqrt((curr_x - prev_x)**2 + (curr_y - prev_y)**2)
                    velocities.append(velocity)
                
                features["temporal_features"].append({
                    "frame_velocity": np.mean(velocities) if velocities else 0.0,
                    "max_velocity": np.max(velocities) if velocities else 0.0,
                    "velocity_variance": np.var(velocities) if velocities else 0.0
                })
            
            # Calculate action intensity
            if features["temporal_features"]:
                frame_velocities = [tf["frame_velocity"] for tf in features["temporal_features"]]
                features["action_intensity"] = np.mean(frame_velocities)
            
            # Extract movement patterns
            features["movement_patterns"] = self._analyze_movement_patterns(sequence)
            
            # Extract rhythm features
            features["rhythm_features"] = self._extract_rhythm_features(features["temporal_features"])
            
            # Extract spatial features
            features["spatial_features"] = self._extract_spatial_features(sequence)
            
            return features
            
        except Exception as e:
            logger.warning(f"Sequence feature extraction failed: {e}")
            return {}

    def _calculate_joint_angles(self, keypoints: List[Tuple[float, float, float]]) -> List[float]:
        """Calculate joint angles from keypoints"""
        try:
            angles = []
            
            # Define joint angle calculations (simplified)
            angle_definitions = [
                (5, 7, 9),   # Left arm angle (shoulder-elbow-wrist)
                (6, 8, 10),  # Right arm angle
                (11, 13, 15), # Left leg angle (hip-knee-ankle)
                (12, 14, 16)  # Right leg angle
            ]
            
            for joint_triplet in angle_definitions:
                try:
                    p1, p2, p3 = [keypoints[i][:2] for i in joint_triplet]
                    
                    # Calculate angle between vectors
                    v1 = np.array(p1) - np.array(p2)
                    v2 = np.array(p3) - np.array(p2)
                    
                    # Calculate angle
                    cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
                    angle = np.arccos(np.clip(cos_angle, -1.0, 1.0))
                    angles.append(np.degrees(angle))
                    
                except (IndexError, ValueError):
                    angles.append(0.0)
            
            return angles
            
        except Exception as e:
            logger.warning(f"Joint angle calculation failed: {e}")
            return []

    def _calculate_limb_lengths(self, keypoints: List[Tuple[float, float, float]]) -> List[float]:
        """Calculate limb lengths from keypoints"""
        try:
            lengths = []
            
            # Define limb connections
            limb_connections = [
                (5, 7),   # Left upper arm
                (7, 9),   # Left forearm
                (6, 8),   # Right upper arm
                (8, 10),  # Right forearm
                (11, 13), # Left thigh
                (13, 15), # Left shin
                (12, 14), # Right thigh
                (14, 16)  # Right shin
            ]
            
            for connection in limb_connections:
                try:
                    p1, p2 = [keypoints[i][:2] for i in connection]
                    length = np.linalg.norm(np.array(p1) - np.array(p2))
                    lengths.append(length)
                except (IndexError, ValueError):
                    lengths.append(0.0)
            
            return lengths
            
        except Exception as e:
            logger.warning(f"Limb length calculation failed: {e}")
            return []

    def _calculate_pose_symmetry(self, keypoints: List[Tuple[float, float, float]]) -> float:
        """Calculate pose symmetry score"""
        try:
            # Compare left and right body parts
            symmetry_pairs = [
                (1, 2),   # Eyes
                (3, 4),   # Ears
                (5, 6),   # Shoulders
                (7, 8),   # Elbows
                (9, 10),  # Wrists
                (11, 12), # Hips
                (13, 14), # Knees
                (15, 16)  # Ankles
            ]
            
            symmetry_scores = []
            for left_idx, right_idx in symmetry_pairs:
                try:
                    if left_idx < len(keypoints) and right_idx < len(keypoints):
                        left_point = np.array(keypoints[left_idx][:2])
                        right_point = np.array(keypoints[right_idx][:2])
                        
                        # Calculate symmetry based on distance from center
                        center_x = (left_point[0] + right_point[0]) / 2
                        left_dist = abs(left_point[0] - center_x)
                        right_dist = abs(right_point[0] - center_x)
                        
                        if left_dist + right_dist > 0:
                            symmetry = 1.0 - abs(left_dist - right_dist) / (left_dist + right_dist)
                            symmetry_scores.append(symmetry)
                except:
                    continue
            
            return np.mean(symmetry_scores) if symmetry_scores else 0.5
            
        except Exception as e:
            logger.warning(f"Pose symmetry calculation failed: {e}")
            return 0.5

    def _calculate_center_of_mass(self, keypoints: List[Tuple[float, float, float]]) -> Tuple[float, float]:
        """Calculate center of mass from keypoints"""
        try:
            valid_points = [(x, y) for x, y, c in keypoints if c > 0.3]
            
            if not valid_points:
                return (0.0, 0.0)
            
            center_x = np.mean([p[0] for p in valid_points])
            center_y = np.mean([p[1] for p in valid_points])
            
            return (center_x, center_y)
            
        except Exception as e:
            logger.warning(f"Center of mass calculation failed: {e}")
            return (0.0, 0.0)

    def _calculate_pose_compactness(self, keypoints: List[Tuple[float, float, float]]) -> float:
        """Calculate pose compactness score"""
        try:
            valid_points = [(x, y) for x, y, c in keypoints if c > 0.3]
            
            if len(valid_points) < 3:
                return 0.0
            
            # Calculate bounding box area
            x_coords = [p[0] for p in valid_points]
            y_coords = [p[1] for p in valid_points]
            
            width = max(x_coords) - min(x_coords)
            height = max(y_coords) - min(y_coords)
            
            if width * height == 0:
                return 0.0
            
            # Compactness is inverse of area (normalized)
            area = width * height
            compactness = 1.0 / (1.0 + area / 10000)  # Normalize by typical pose area
            
            return compactness
            
        except Exception as e:
            logger.warning(f"Pose compactness calculation failed: {e}")
            return 0.0

    def _calculate_upper_body_activity(self, keypoints: List[Tuple[float, float, float]]) -> float:
        """Calculate upper body activity level"""
        try:
            # Upper body keypoints: shoulders, elbows, wrists
            upper_body_indices = [5, 6, 7, 8, 9, 10]
            upper_body_confidences = []
            
            for idx in upper_body_indices:
                if idx < len(keypoints):
                    confidence = keypoints[idx][2] if len(keypoints[idx]) > 2 else 0.0
                    upper_body_confidences.append(confidence)
            
            return np.mean(upper_body_confidences) if upper_body_confidences else 0.0
            
        except Exception as e:
            logger.warning(f"Upper body activity calculation failed: {e}")
            return 0.0

    def _calculate_lower_body_activity(self, keypoints: List[Tuple[float, float, float]]) -> float:
        """Calculate lower body activity level"""
        try:
            # Lower body keypoints: hips, knees, ankles
            lower_body_indices = [11, 12, 13, 14, 15, 16]
            lower_body_confidences = []
            
            for idx in lower_body_indices:
                if idx < len(keypoints):
                    confidence = keypoints[idx][2] if len(keypoints[idx]) > 2 else 0.0
                    lower_body_confidences.append(confidence)
            
            return np.mean(lower_body_confidences) if lower_body_confidences else 0.0
            
        except Exception as e:
            logger.warning(f"Lower body activity calculation failed: {e}")
            return 0.0

    def _analyze_movement_patterns(self, sequence: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze movement patterns in pose sequence"""
        try:
            patterns = {
                "dominant_movement_type": "static",
                "movement_consistency": 0.0,
                "periodic_movement": False,
                "movement_direction": "neutral"
            }
            
            if len(sequence) < 3:
                return patterns
            
            # Analyze movement consistency
            velocities = []
            for frame in sequence:
                if "pose_features" in frame:
                    temporal_features = frame.get("temporal_features", {})
                    velocity = temporal_features.get("frame_velocity", 0.0)
                    velocities.append(velocity)
            
            if velocities:
                patterns["movement_consistency"] = 1.0 - (np.std(velocities) / (np.mean(velocities) + 1e-6))
                
                # Determine dominant movement type
                avg_velocity = np.mean(velocities)
                if avg_velocity > 0.1:
                    patterns["dominant_movement_type"] = "dynamic"
                elif avg_velocity > 0.05:
                    patterns["dominant_movement_type"] = "moderate"
                else:
                    patterns["dominant_movement_type"] = "static"
            
            return patterns
            
        except Exception as e:
            logger.warning(f"Movement pattern analysis failed: {e}")
            return {}

    def _extract_rhythm_features(self, temporal_features: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract rhythm features from temporal data"""
        try:
            rhythm = {
                "has_rhythm": False,
                "rhythm_strength": 0.0,
                "tempo_estimate": 0.0,
                "rhythm_consistency": 0.0
            }
            
            if len(temporal_features) < 8:
                return rhythm
            
            # Extract velocity signal
            velocities = [tf["frame_velocity"] for tf in temporal_features]
            
            if velocities:
                # Simple rhythm detection using autocorrelation
                velocity_array = np.array(velocities)
                autocorr = np.correlate(velocity_array, velocity_array, mode='full')
                autocorr = autocorr[autocorr.size // 2:]
                
                # Find peaks in autocorrelation (indicating rhythm)
                if len(autocorr) > 3:
                    peak_indices = []
                    for i in range(1, len(autocorr) - 1):
                        if autocorr[i] > autocorr[i-1] and autocorr[i] > autocorr[i+1]:
                            if autocorr[i] > 0.1 * np.max(autocorr):
                                peak_indices.append(i)
                    
                    if peak_indices:
                        rhythm["has_rhythm"] = True
                        rhythm["rhythm_strength"] = np.max(autocorr[1:]) / np.max(autocorr)
                        
                        # Estimate tempo from first significant peak
                        if peak_indices:
                            first_peak = peak_indices[0]
                            rhythm["tempo_estimate"] = 30.0 / first_peak  # Approximate BPM
            
            return rhythm
            
        except Exception as e:
            logger.warning(f"Rhythm feature extraction failed: {e}")
            return {}

    def _extract_spatial_features(self, sequence: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract spatial features from pose sequence"""
        try:
            spatial = {
                "movement_area": 0.0,
                "position_variance": 0.0,
                "trajectory_smoothness": 0.0,
                "spatial_complexity": 0.0
            }
            
            if len(sequence) < 3:
                return spatial
            
            # Calculate center of mass trajectory
            trajectories = []
            for frame in sequence:
                if "pose_features" in frame:
                    com = frame["pose_features"].get("center_of_mass", (0.0, 0.0))
                    trajectories.append(com)
            
            if len(trajectories) >= 3:
                trajectories = np.array(trajectories)
                
                # Calculate movement area (bounding box)
                x_range = np.max(trajectories[:, 0]) - np.min(trajectories[:, 0])
                y_range = np.max(trajectories[:, 1]) - np.min(trajectories[:, 1])
                spatial["movement_area"] = x_range * y_range
                
                # Calculate position variance
                spatial["position_variance"] = np.mean(np.var(trajectories, axis=0))
                
                # Calculate trajectory smoothness
                if len(trajectories) > 2:
                    velocities = np.diff(trajectories, axis=0)
                    accelerations = np.diff(velocities, axis=0)
                    spatial["trajectory_smoothness"] = 1.0 / (1.0 + np.mean(np.linalg.norm(accelerations, axis=1)))
            
            return spatial
            
        except Exception as e:
            logger.warning(f"Spatial feature extraction failed: {e}")
            return {}

    def _get_representative_keypoints(self, sequence: List[Dict[str, Any]]) -> List[Tuple[float, float]]:
        """Get representative keypoints from pose sequence"""
        try:
            if not sequence:
                return []
            
            # Use middle frame keypoints as representative
            middle_idx = len(sequence) // 2
            middle_pose = sequence[middle_idx]
            
            keypoints = middle_pose.get("keypoints", [])
            return [(x, y) for x, y, c in keypoints]
            
        except Exception as e:
            logger.warning(f"Representative keypoints extraction failed: {e}")
            return []

    def _get_action_category_from_skeleton(self, action_name: str) -> ActionCategory:
        """Get action category based on skeleton-detected action"""
        action_lower = action_name.lower()
        
        if any(dance in action_lower for dance in ["dancing", "dance", "ballet", "breakdancing"]):
            return ActionCategory.DANCE_MOVE
        elif any(sport in action_lower for sport in ["playing", "kicking", "throwing", "jumping", "swimming"]):
            return ActionCategory.SPORT_ACTION
        elif any(gesture in action_lower for gesture in ["waving", "clapping", "pointing", "sign_language"]):
            return ActionCategory.GESTURE
        elif action_lower in ["hugging", "shaking_hands", "high_five"]:
            return ActionCategory.INTERACTION
        else:
            return ActionCategory.BODY_MOVEMENT

    def _calculate_skeleton_viral_score(self, action_name: str, 
                                      sequence_features: Dict[str, Any]) -> float:
        """Calculate viral score based on skeleton features"""
        try:
            base_score = 0.3
            
            # Bonus for dance and gesture actions
            action_lower = action_name.lower()
            if any(dance in action_lower for dance in ["dancing", "dance"]):
                base_score += 0.3
            elif any(gesture in action_lower for gesture in ["waving", "clapping"]):
                base_score += 0.2
            
            # Movement intensity bonus
            action_intensity = sequence_features.get("action_intensity", 0.0)
            intensity_bonus = min(0.2, action_intensity * 0.4)
            
            # Rhythm bonus
            rhythm_features = sequence_features.get("rhythm_features", {})
            if rhythm_features.get("has_rhythm", False):
                rhythm_bonus = rhythm_features.get("rhythm_strength", 0.0) * 0.15
            else:
                rhythm_bonus = 0.0
            
            total_score = base_score + intensity_bonus + rhythm_bonus
            return min(1.0, total_score)
            
        except Exception as e:
            logger.warning(f"Skeleton viral score calculation failed: {e}")
            return 0.5


class MockPoseEstimator:
    """Mock pose estimator for MVP demonstration"""
    
    def __init__(self, keypoint_count: int, device: torch.device, confidence_threshold: float):
        self.keypoint_count = keypoint_count
        self.device = device
        self.confidence_threshold = confidence_threshold
    
    async def estimate_poses(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Mock pose estimation"""
        await asyncio.sleep(0.02)  # Simulate processing time
        
        poses = []
        
        # Simulate 1-3 people detected
        num_people = np.random.randint(1, 4)
        
        for person_idx in range(num_people):
            # Generate mock keypoints
            keypoints = []
            for i in range(self.keypoint_count):
                x = np.random.uniform(0.2, 0.8) * frame.shape[1]
                y = np.random.uniform(0.2, 0.8) * frame.shape[0]
                confidence = np.random.uniform(0.3, 0.9)
                keypoints.append((x, y, confidence))
            
            # Generate mock pose data
            pose = {
                "keypoints": keypoints,
                "confidence": np.random.uniform(0.5, 0.9),
                "visibility": [kp[2] > 0.5 for kp in keypoints],
                "bounding_box": (
                    int(np.random.uniform(0, frame.shape[1] * 0.3)),
                    int(np.random.uniform(0, frame.shape[0] * 0.3)),
                    int(np.random.uniform(frame.shape[1] * 0.3, frame.shape[1] * 0.7)),
                    int(np.random.uniform(frame.shape[0] * 0.3, frame.shape[0] * 0.7))
                )
            }
            poses.append(pose)
        
        return poses


class MockSkeletonClassifier:
    """Mock skeleton action classifier for MVP demonstration"""
    
    def __init__(self, action_categories: List[str], sequence_length: int, device: torch.device):
        self.action_categories = action_categories
        self.sequence_length = sequence_length
        self.device = device
    
    async def classify_action(self, sequence_features: Dict[str, Any], 
                            sequence: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Mock skeleton action classification"""
        await asyncio.sleep(0.03)  # Simulate processing time
        
        predictions = []
        
        # Simulate action classification
        common_skeleton_actions = [
            "walking", "running", "dancing", "waving", "clapping", 
            "jumping", "sitting", "standing", "playing_guitar", "singing",
            "dancing_ballet", "breakdancing", "yoga", "exercising"
        ]
        
        # Generate 1-2 predictions
        for i, action in enumerate(common_skeleton_actions[:2]):
            confidence = max(0.4, 0.8 - i * 0.2 + np.random.normal(0, 0.1))
            
            prediction = {
                "action_id": hash(action) % 1000,
                "action_name": action,
                "confidence": min(1.0, confidence),
                "engagement_score": min(1.0, confidence * 0.7 + np.random.normal(0, 0.1)),
                "skeleton_confidence": np.random.uniform(0.6, 0.9)
            }
            predictions.append(prediction)
        
        return predictions


class MockPoseTracker:
    """Mock pose tracker for MVP demonstration"""
    
    def __init__(self, max_persons: int, tracking_threshold: float, device: torch.device):
        self.max_persons = max_persons
        self.tracking_threshold = tracking_threshold
        self.device = device
        self.person_id_counter = 0
    
    async def track_poses(self, frames_poses: Dict[int, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Mock pose tracking across frames"""
        await asyncio.sleep(0.01)  # Simulate processing time
        
        tracked_poses = []
        
        # Simple mock tracking - assign consistent person IDs
        for frame_num in sorted(frames_poses.keys()):
            poses = frames_poses[frame_num]
            
            for pose_idx, pose in enumerate(poses):
                # Assign person ID (simplified tracking)
                person_id = pose_idx % self.max_persons
                pose["person_id"] = person_id
                tracked_poses.append(pose)
        
        return tracked_poses
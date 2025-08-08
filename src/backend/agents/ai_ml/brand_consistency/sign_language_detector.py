"""
Sign Language Detection System
Claude #5 - Checkpoint 8.4: Deaf and Hard-of-Hearing audience optimization

Advanced sign language detection and analysis system for identifying sign language content,
optimizing for deaf/HoH audiences, and ensuring accessibility compliance.
"""

import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Union
import json
import logging
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime
import mediapipe as mp
import torch
import torch.nn as nn
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import joblib
from collections import deque, Counter
import math

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class HandLandmark:
    """Hand landmark with 3D coordinates"""
    x: float
    y: float
    z: float
    visibility: float

@dataclass
class SignLanguageDetection:
    """Sign language detection result"""
    is_signing: bool
    confidence: float
    sign_type: str  # 'ASL', 'BSL', 'unknown', 'gesture'
    hand_landmarks: List[List[HandLandmark]]
    pose_landmarks: Optional[List[HandLandmark]]
    movement_intensity: float
    frame_number: int
    timestamp: float
    bbox: Optional[Tuple[int, int, int, int]] = None

@dataclass
class SignLanguageAnalysis:
    """Comprehensive sign language analysis result"""
    video_duration: float
    total_frames_analyzed: int
    sign_language_segments: List[Dict[str, Any]]
    overall_signing_percentage: float
    primary_sign_language: str
    deaf_hoh_optimization_score: float
    accessibility_recommendations: List[str]
    detailed_analysis: Dict[str, Any]
    timestamp: str

class SignLanguageDetector:
    """Advanced sign language detection and analysis system"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize sign language detector
        
        Args:
            config: Configuration parameters
        """
        self.config = config or {}
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Initialize MediaPipe components
        self._setup_mediapipe()
        
        # Sign language classification parameters
        self.confidence_threshold = self.config.get('confidence_threshold', 0.7)
        self.movement_threshold = self.config.get('movement_threshold', 0.3)
        self.temporal_window = self.config.get('temporal_window', 30)  # frames
        
        # Feature extraction setup
        self._setup_feature_extraction()
        
        # Sign language models (would be trained models in production)
        self._setup_classification_models()
        
        # Temporal tracking
        self.frame_history = deque(maxlen=self.temporal_window)
        self.detection_history = deque(maxlen=100)
        
        logger.info("Sign Language Detector initialized")
    
    def _setup_mediapipe(self):
        """Setup MediaPipe for hand and pose detection"""
        try:
            self.mp_hands = mp.solutions.hands
            self.mp_pose = mp.solutions.pose
            self.mp_drawing = mp.solutions.drawing_utils
            
            # Initialize hand detector
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=2,
                min_detection_confidence=0.7,
                min_tracking_confidence=0.5
            )
            
            # Initialize pose detector
            self.pose = self.mp_pose.Pose(
                static_image_mode=False,
                model_complexity=1,
                enable_segmentation=False,
                min_detection_confidence=0.7,
                min_tracking_confidence=0.5
            )
            
            logger.info("MediaPipe initialized successfully")
            
        except Exception as e:
            logger.error(f"MediaPipe initialization error: {e}")
            self.hands = None
            self.pose = None
    
    def _setup_feature_extraction(self):
        """Setup feature extraction for sign language classification"""
        # Hand shape features
        self.hand_shape_features = [
            'finger_angles',
            'palm_orientation',
            'hand_openness',
            'thumb_position',
            'finger_spread'
        ]
        
        # Movement features
        self.movement_features = [
            'velocity_magnitude',
            'acceleration',
            'direction_changes',
            'hand_distance',
            'symmetry'
        ]
        
        # Pose features
        self.pose_features = [
            'shoulder_position',
            'elbow_angles',
            'torso_orientation',
            'head_position'
        ]
        
        # Feature scaler
        self.feature_scaler = StandardScaler()
    
    def _setup_classification_models(self):
        """Setup classification models for sign language detection"""
        # In production, these would be trained models
        # For demo, using simple rule-based classification
        
        self.signing_classifier = RandomForestClassifier(
            n_estimators=100,
            random_state=42
        )
        
        self.sign_language_classifier = RandomForestClassifier(
            n_estimators=50,
            random_state=42
        )
        
        # Sign language patterns (simplified for demo)
        self.asl_patterns = {
            'hand_height_ratio': (0.3, 0.8),  # Hands typically in upper body area
            'movement_frequency': (1.0, 4.0),  # Movements per second
            'symmetry_threshold': 0.4,  # ASL often uses both hands
            'finger_articulation': 0.6  # High finger movement
        }
        
        self.gesture_patterns = {
            'hand_height_ratio': (0.2, 0.6),  # Lower positioning
            'movement_frequency': (0.5, 2.0),  # Slower movements
            'symmetry_threshold': 0.6,  # Often one-handed
            'finger_articulation': 0.3  # Less finger detail
        }
    
    def detect_sign_language_frame(self, frame: np.ndarray, frame_number: int = 0) -> SignLanguageDetection:
        """
        Detect sign language in a single frame
        
        Args:
            frame: Input video frame
            frame_number: Frame number for tracking
            
        Returns:
            SignLanguageDetection result
        """
        try:
            if self.hands is None or self.pose is None:
                return self._create_error_detection(frame_number, "MediaPipe not available")
            
            # Convert BGR to RGB for MediaPipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detect hands and pose
            hand_results = self.hands.process(rgb_frame)
            pose_results = self.pose.process(rgb_frame)
            
            # Extract landmarks
            hand_landmarks = self._extract_hand_landmarks(hand_results)
            pose_landmarks = self._extract_pose_landmarks(pose_results)
            
            # Calculate features
            features = self._calculate_features(hand_landmarks, pose_landmarks, frame.shape)
            
            # Classify signing activity
            is_signing, confidence = self._classify_signing_activity(features)
            
            # Determine sign language type
            sign_type = self._classify_sign_language_type(features) if is_signing else 'none'
            
            # Calculate movement intensity
            movement_intensity = self._calculate_movement_intensity(features)
            
            # Create detection result
            detection = SignLanguageDetection(
                is_signing=is_signing,
                confidence=confidence,
                sign_type=sign_type,
                hand_landmarks=hand_landmarks,
                pose_landmarks=pose_landmarks,
                movement_intensity=movement_intensity,
                frame_number=frame_number,
                timestamp=datetime.now().timestamp(),
                bbox=self._calculate_signing_bbox(hand_landmarks, pose_landmarks, frame.shape)
            )
            
            # Update temporal tracking
            self.frame_history.append(features)
            self.detection_history.append(detection)
            
            return detection
            
        except Exception as e:
            logger.error(f"Sign language detection error: {e}")
            return self._create_error_detection(frame_number, str(e))
    
    def _extract_hand_landmarks(self, hand_results) -> List[List[HandLandmark]]:
        """Extract hand landmarks from MediaPipe results"""
        landmarks = []
        
        if hand_results.multi_hand_landmarks:
            for hand_landmarks in hand_results.multi_hand_landmarks:
                hand_points = []
                
                for landmark in hand_landmarks.landmark:
                    point = HandLandmark(
                        x=landmark.x,
                        y=landmark.y,
                        z=landmark.z,
                        visibility=getattr(landmark, 'visibility', 1.0)
                    )
                    hand_points.append(point)
                
                landmarks.append(hand_points)
        
        return landmarks
    
    def _extract_pose_landmarks(self, pose_results) -> Optional[List[HandLandmark]]:
        """Extract pose landmarks from MediaPipe results"""
        if not pose_results.pose_landmarks:
            return None
        
        landmarks = []
        for landmark in pose_results.pose_landmarks.landmark:
            point = HandLandmark(
                x=landmark.x,
                y=landmark.y,
                z=landmark.z,
                visibility=landmark.visibility
            )
            landmarks.append(point)
        
        return landmarks
    
    def _calculate_features(self, hand_landmarks: List[List[HandLandmark]], 
                          pose_landmarks: Optional[List[HandLandmark]], 
                          frame_shape: Tuple[int, int, int]) -> Dict[str, Any]:
        """Calculate comprehensive features for sign language detection"""
        features = {
            'hand_features': {},
            'movement_features': {},
            'pose_features': {},
            'temporal_features': {}
        }
        
        try:
            # Hand shape features
            if hand_landmarks:
                features['hand_features'] = self._calculate_hand_features(hand_landmarks)
            
            # Movement features (requires temporal history)
            if len(self.frame_history) > 1:
                features['movement_features'] = self._calculate_movement_features(hand_landmarks)
            
            # Pose features
            if pose_landmarks:
                features['pose_features'] = self._calculate_pose_features(pose_landmarks)
            
            # Temporal features
            features['temporal_features'] = self._calculate_temporal_features()
            
        except Exception as e:
            logger.error(f"Feature calculation error: {e}")
        
        return features
    
    def _calculate_hand_features(self, hand_landmarks: List[List[HandLandmark]]) -> Dict[str, Any]:
        """Calculate hand shape and configuration features"""
        hand_features = {
            'num_hands': len(hand_landmarks),
            'hand_openness': [],
            'finger_spread': [],
            'palm_orientation': [],
            'thumb_position': []
        }
        
        for hand in hand_landmarks:
            if len(hand) >= 21:  # MediaPipe hand has 21 landmarks
                # Calculate hand openness (distance between fingertips and palm center)
                palm_center = hand[9]  # Middle finger MCP joint as palm center
                fingertips = [hand[4], hand[8], hand[12], hand[16], hand[20]]  # Thumb, Index, Middle, Ring, Pinky tips
                
                distances = []
                for tip in fingertips:
                    dist = math.sqrt((tip.x - palm_center.x)**2 + (tip.y - palm_center.y)**2)
                    distances.append(dist)
                
                hand_features['hand_openness'].append(np.mean(distances))
                
                # Calculate finger spread
                finger_spreads = []
                for i in range(len(fingertips) - 1):
                    spread = math.sqrt((fingertips[i].x - fingertips[i+1].x)**2 + 
                                     (fingertips[i].y - fingertips[i+1].y)**2)
                    finger_spreads.append(spread)
                
                hand_features['finger_spread'].append(np.mean(finger_spreads))
                
                # Calculate palm orientation (angle of palm plane)
                wrist = hand[0]
                middle_mcp = hand[9]
                palm_vector = np.array([middle_mcp.x - wrist.x, middle_mcp.y - wrist.y])
                palm_angle = math.atan2(palm_vector[1], palm_vector[0])
                hand_features['palm_orientation'].append(palm_angle)
                
                # Calculate thumb position relative to palm
                thumb_tip = hand[4]
                thumb_distance = math.sqrt((thumb_tip.x - palm_center.x)**2 + (thumb_tip.y - palm_center.y)**2)
                hand_features['thumb_position'].append(thumb_distance)
        
        # Convert lists to summary statistics
        for key in ['hand_openness', 'finger_spread', 'palm_orientation', 'thumb_position']:
            if hand_features[key]:
                values = hand_features[key]
                hand_features[key] = {
                    'mean': np.mean(values),
                    'std': np.std(values),
                    'max': np.max(values),
                    'min': np.min(values)
                }
            else:
                hand_features[key] = {'mean': 0, 'std': 0, 'max': 0, 'min': 0}
        
        return hand_features
    
    def _calculate_movement_features(self, current_hand_landmarks: List[List[HandLandmark]]) -> Dict[str, Any]:
        """Calculate movement-based features"""
        movement_features = {
            'velocity_magnitude': 0,
            'acceleration': 0,
            'direction_changes': 0,
            'hand_distance': 0,
            'symmetry': 0
        }
        
        if len(self.frame_history) < 2 or not current_hand_landmarks:
            return movement_features
        
        try:
            # Get previous frame landmarks (simplified - would need better temporal tracking)
            prev_features = self.frame_history[-1] if self.frame_history else None
            
            if prev_features and 'hand_features' in prev_features:
                # Calculate velocity (change in hand position)
                current_positions = []
                for hand in current_hand_landmarks:
                    if hand:  # Check if hand landmarks exist
                        # Use wrist position as hand center
                        center_x = np.mean([lm.x for lm in hand])
                        center_y = np.mean([lm.y for lm in hand])
                        current_positions.append([center_x, center_y])
                
                if current_positions and len(current_positions) > 0:
                    # Calculate average movement
                    avg_movement = np.mean([
                        math.sqrt(pos[0]**2 + pos[1]**2) 
                        for pos in current_positions
                    ])
                    movement_features['velocity_magnitude'] = avg_movement
                    
                    # Calculate hand distance (for two-handed signs)
                    if len(current_positions) >= 2:
                        hand_distance = math.sqrt(
                            (current_positions[0][0] - current_positions[1][0])**2 +
                            (current_positions[0][1] - current_positions[1][1])**2
                        )
                        movement_features['hand_distance'] = hand_distance
                        
                        # Calculate symmetry (how similar are the hand movements)
                        symmetry = 1 - min(1, abs(current_positions[0][1] - current_positions[1][1]))
                        movement_features['symmetry'] = symmetry
        
        except Exception as e:
            logger.error(f"Movement feature calculation error: {e}")
        
        return movement_features
    
    def _calculate_pose_features(self, pose_landmarks: List[HandLandmark]) -> Dict[str, Any]:
        """Calculate pose-based features for sign language detection"""
        pose_features = {
            'shoulder_width': 0,
            'elbow_position': {'left': 0, 'right': 0},
            'hand_height_ratio': 0,
            'torso_orientation': 0
        }
        
        try:
            if len(pose_landmarks) >= 33:  # MediaPipe pose has 33 landmarks
                # Shoulder landmarks
                left_shoulder = pose_landmarks[11]
                right_shoulder = pose_landmarks[12]
                
                # Calculate shoulder width
                shoulder_width = math.sqrt(
                    (left_shoulder.x - right_shoulder.x)**2 + 
                    (left_shoulder.y - right_shoulder.y)**2
                )
                pose_features['shoulder_width'] = shoulder_width
                
                # Elbow positions
                left_elbow = pose_landmarks[13]
                right_elbow = pose_landmarks[14]
                
                # Calculate elbow height relative to shoulders
                left_elbow_height = (left_shoulder.y - left_elbow.y) / shoulder_width if shoulder_width > 0 else 0
                right_elbow_height = (right_shoulder.y - right_elbow.y) / shoulder_width if shoulder_width > 0 else 0
                
                pose_features['elbow_position'] = {
                    'left': left_elbow_height,
                    'right': right_elbow_height
                }
                
                # Hand height ratio (hands relative to body)
                left_wrist = pose_landmarks[15]
                right_wrist = pose_landmarks[16]
                
                # Calculate average hand height
                avg_hand_height = (left_wrist.y + right_wrist.y) / 2
                
                # Body height reference (hip to head)
                nose = pose_landmarks[0]
                left_hip = pose_landmarks[23]
                body_height = abs(nose.y - left_hip.y)
                
                hand_height_ratio = (left_hip.y - avg_hand_height) / body_height if body_height > 0 else 0
                pose_features['hand_height_ratio'] = max(0, hand_height_ratio)
                
                # Torso orientation (shoulder line angle)
                torso_vector = np.array([right_shoulder.x - left_shoulder.x, right_shoulder.y - left_shoulder.y])
                torso_angle = math.atan2(torso_vector[1], torso_vector[0])
                pose_features['torso_orientation'] = torso_angle
        
        except Exception as e:
            logger.error(f"Pose feature calculation error: {e}")
        
        return pose_features
    
    def _calculate_temporal_features(self) -> Dict[str, Any]:
        """Calculate temporal features from frame history"""
        temporal_features = {
            'movement_consistency': 0,
            'signing_duration': 0,
            'gesture_frequency': 0,
            'pause_ratio': 0
        }
        
        try:
            if len(self.detection_history) < 5:
                return temporal_features
            
            # Recent detections
            recent_detections = list(self.detection_history)[-10:]
            
            # Calculate signing consistency
            signing_flags = [det.is_signing for det in recent_detections]
            if signing_flags:
                consistency = len([x for x in signing_flags if x]) / len(signing_flags)
                temporal_features['movement_consistency'] = consistency
            
            # Calculate movement frequency
            movement_intensities = [det.movement_intensity for det in recent_detections]
            if movement_intensities:
                temporal_features['gesture_frequency'] = np.mean(movement_intensities)
            
            # Calculate pause ratio
            low_movement_count = len([x for x in movement_intensities if x < 0.2])
            pause_ratio = low_movement_count / len(movement_intensities) if movement_intensities else 0
            temporal_features['pause_ratio'] = pause_ratio
        
        except Exception as e:
            logger.error(f"Temporal feature calculation error: {e}")
        
        return temporal_features
    
    def _classify_signing_activity(self, features: Dict[str, Any]) -> Tuple[bool, float]:
        """Classify whether signing activity is occurring"""
        try:
            # Simple rule-based classification (would use trained model in production)
            confidence = 0.0
            is_signing = False
            
            hand_features = features.get('hand_features', {})
            movement_features = features.get('movement_features', {})
            pose_features = features.get('pose_features', {})
            temporal_features = features.get('temporal_features', {})
            
            # Check number of hands
            num_hands = hand_features.get('num_hands', 0)
            if num_hands > 0:
                confidence += 0.3
            
            # Check hand movement
            velocity = movement_features.get('velocity_magnitude', 0)
            if velocity > 0.1:
                confidence += 0.2
            
            # Check hand height (signs typically happen in upper body area)
            hand_height = pose_features.get('hand_height_ratio', 0)
            if 0.3 <= hand_height <= 0.8:
                confidence += 0.2
            
            # Check temporal consistency
            movement_consistency = temporal_features.get('movement_consistency', 0)
            if movement_consistency > 0.3:
                confidence += 0.2
            
            # Check finger articulation
            hand_openness = hand_features.get('hand_openness', {})
            if isinstance(hand_openness, dict):
                openness_std = hand_openness.get('std', 0)
                if openness_std > 0.05:  # Variable hand shapes suggest signing
                    confidence += 0.1
            
            is_signing = confidence >= self.confidence_threshold
            
            return is_signing, min(1.0, confidence)
            
        except Exception as e:
            logger.error(f"Signing classification error: {e}")
            return False, 0.0
    
    def _classify_sign_language_type(self, features: Dict[str, Any]) -> str:
        """Classify the type of sign language (ASL, gesture, etc.)"""
        try:
            hand_features = features.get('hand_features', {})
            movement_features = features.get('movement_features', {})
            pose_features = features.get('pose_features', {})
            
            # ASL characteristics
            asl_score = 0.0
            
            # Check hand height (ASL typically uses upper body space)
            hand_height = pose_features.get('hand_height_ratio', 0)
            if 0.4 <= hand_height <= 0.8:
                asl_score += 0.3
            
            # Check two-handed usage
            num_hands = hand_features.get('num_hands', 0)
            if num_hands == 2:
                asl_score += 0.2
            
            # Check finger articulation
            finger_spread = hand_features.get('finger_spread', {})
            if isinstance(finger_spread, dict):
                spread_std = finger_spread.get('std', 0)
                if spread_std > 0.03:  # Variable finger positions
                    asl_score += 0.2
            
            # Check movement complexity
            velocity = movement_features.get('velocity_magnitude', 0)
            if 0.1 <= velocity <= 0.4:  # Moderate, controlled movement
                asl_score += 0.2
            
            # Check symmetry (ASL often uses both hands)
            symmetry = movement_features.get('symmetry', 0)
            if symmetry > 0.4:
                asl_score += 0.1
            
            # Classify based on scores
            if asl_score >= 0.6:
                return 'ASL'
            elif asl_score >= 0.4:
                return 'sign_language'
            else:
                return 'gesture'
                
        except Exception as e:
            logger.error(f"Sign language type classification error: {e}")
            return 'unknown'
    
    def _calculate_movement_intensity(self, features: Dict[str, Any]) -> float:
        """Calculate overall movement intensity"""
        try:
            movement_features = features.get('movement_features', {})
            velocity = movement_features.get('velocity_magnitude', 0)
            
            # Normalize velocity to 0-1 range
            normalized_intensity = min(1.0, velocity * 2.5)
            
            return normalized_intensity
            
        except Exception as e:
            logger.error(f"Movement intensity calculation error: {e}")
            return 0.0
    
    def _calculate_signing_bbox(self, hand_landmarks: List[List[HandLandmark]], 
                               pose_landmarks: Optional[List[HandLandmark]], 
                               frame_shape: Tuple[int, int, int]) -> Optional[Tuple[int, int, int, int]]:
        """Calculate bounding box around signing region"""
        try:
            if not hand_landmarks:
                return None
            
            all_points = []
            
            # Collect all hand points
            for hand in hand_landmarks:
                for landmark in hand:
                    all_points.append((landmark.x, landmark.y))
            
            # Add relevant pose points (shoulders, elbows, wrists)
            if pose_landmarks and len(pose_landmarks) >= 17:
                for idx in [11, 12, 13, 14, 15, 16]:  # Shoulders, elbows, wrists
                    if idx < len(pose_landmarks):
                        landmark = pose_landmarks[idx]
                        all_points.append((landmark.x, landmark.y))
            
            if not all_points:
                return None
            
            # Convert normalized coordinates to pixel coordinates
            height, width = frame_shape[:2]
            pixel_points = [(int(x * width), int(y * height)) for x, y in all_points]
            
            # Calculate bounding box
            min_x = min(point[0] for point in pixel_points)
            max_x = max(point[0] for point in pixel_points)
            min_y = min(point[1] for point in pixel_points)
            max_y = max(point[1] for point in pixel_points)
            
            # Add padding
            padding = 20
            min_x = max(0, min_x - padding)
            min_y = max(0, min_y - padding)
            max_x = min(width, max_x + padding)
            max_y = min(height, max_y + padding)
            
            return (min_x, min_y, max_x - min_x, max_y - min_y)
            
        except Exception as e:
            logger.error(f"Bbox calculation error: {e}")
            return None
    
    def analyze_video_sign_language(self, video_path: str, sampling_rate: int = 5) -> SignLanguageAnalysis:
        """
        Analyze entire video for sign language content
        
        Args:
            video_path: Path to video file
            sampling_rate: Analyze every N frames
            
        Returns:
            SignLanguageAnalysis with comprehensive results
        """
        try:
            detections = []
            
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            frame_count = 0
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % sampling_rate == 0:
                    detection = self.detect_sign_language_frame(frame, frame_count)
                    detections.append(detection)
                
                frame_count += 1
            
            cap.release()
            
            # Analyze results
            video_duration = total_frames / fps
            sign_language_segments = self._identify_sign_language_segments(detections, fps, sampling_rate)
            
            # Calculate statistics
            signing_frames = [d for d in detections if d.is_signing]
            signing_percentage = len(signing_frames) / len(detections) * 100 if detections else 0
            
            # Determine primary sign language
            sign_types = [d.sign_type for d in signing_frames if d.sign_type != 'none']
            primary_sign_language = Counter(sign_types).most_common(1)[0][0] if sign_types else 'none'
            
            # Calculate deaf/HoH optimization score
            optimization_score = self._calculate_deaf_hoh_optimization_score(detections, sign_language_segments)
            
            # Generate recommendations
            recommendations = self._generate_sign_language_recommendations(
                detections, sign_language_segments, optimization_score
            )
            
            # Detailed analysis
            detailed_analysis = {
                'detection_statistics': self._calculate_detection_statistics(detections),
                'temporal_analysis': self._analyze_temporal_patterns(detections),
                'quality_metrics': self._calculate_sign_language_quality_metrics(detections)
            }
            
            return SignLanguageAnalysis(
                video_duration=video_duration,
                total_frames_analyzed=len(detections),
                sign_language_segments=sign_language_segments,
                overall_signing_percentage=signing_percentage,
                primary_sign_language=primary_sign_language,
                deaf_hoh_optimization_score=optimization_score,
                accessibility_recommendations=recommendations,
                detailed_analysis=detailed_analysis,
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Video sign language analysis error: {e}")
            return self._generate_error_analysis(str(e))
    
    def _identify_sign_language_segments(self, detections: List[SignLanguageDetection], 
                                       fps: float, sampling_rate: int) -> List[Dict[str, Any]]:
        """Identify continuous sign language segments"""
        segments = []
        
        if not detections:
            return segments
        
        try:
            current_segment = None
            
            for detection in detections:
                timestamp = (detection.frame_number / fps) if fps > 0 else 0
                
                if detection.is_signing and detection.confidence > 0.6:
                    if current_segment is None:
                        # Start new segment
                        current_segment = {
                            'start_time': timestamp,
                            'end_time': timestamp,
                            'start_frame': detection.frame_number,
                            'end_frame': detection.frame_number,
                            'sign_type': detection.sign_type,
                            'avg_confidence': detection.confidence,
                            'avg_movement_intensity': detection.movement_intensity,
                            'detection_count': 1
                        }
                    else:
                        # Continue current segment
                        current_segment['end_time'] = timestamp
                        current_segment['end_frame'] = detection.frame_number
                        current_segment['avg_confidence'] = (
                            (current_segment['avg_confidence'] * current_segment['detection_count'] + detection.confidence) /
                            (current_segment['detection_count'] + 1)
                        )
                        current_segment['avg_movement_intensity'] = (
                            (current_segment['avg_movement_intensity'] * current_segment['detection_count'] + detection.movement_intensity) /
                            (current_segment['detection_count'] + 1)
                        )
                        current_segment['detection_count'] += 1
                        
                        # Update sign type if more confident
                        if detection.confidence > current_segment['avg_confidence'] * 0.9:
                            current_segment['sign_type'] = detection.sign_type
                else:
                    if current_segment is not None:
                        # End current segment
                        current_segment['duration'] = current_segment['end_time'] - current_segment['start_time']
                        
                        # Only include segments longer than 0.5 seconds
                        if current_segment['duration'] >= 0.5:
                            segments.append(current_segment)
                        
                        current_segment = None
            
            # Handle case where video ends with signing
            if current_segment is not None:
                current_segment['duration'] = current_segment['end_time'] - current_segment['start_time']
                if current_segment['duration'] >= 0.5:
                    segments.append(current_segment)
        
        except Exception as e:
            logger.error(f"Segment identification error: {e}")
        
        return segments
    
    def _calculate_deaf_hoh_optimization_score(self, detections: List[SignLanguageDetection],
                                             segments: List[Dict[str, Any]]) -> float:
        """Calculate optimization score for deaf/hard of hearing accessibility"""
        try:
            score = 0.0
            
            # Base score for sign language presence
            signing_detections = [d for d in detections if d.is_signing]
            if signing_detections:
                sign_presence_score = min(50, len(signing_detections) / len(detections) * 100)
                score += sign_presence_score
            
            # Quality of sign language
            if signing_detections:
                avg_confidence = np.mean([d.confidence for d in signing_detections])
                quality_score = avg_confidence * 30
                score += quality_score
                
                # Movement clarity
                avg_movement = np.mean([d.movement_intensity for d in signing_detections])
                movement_score = min(20, avg_movement * 40)  # Optimal movement range
                score += movement_score
            
            # Segment continuity
            if segments:
                total_segment_duration = sum(seg['duration'] for seg in segments)
                video_duration = max(1, max(d.frame_number for d in detections) / 30)  # Assume 30fps
                continuity_score = min(15, (total_segment_duration / video_duration) * 30)
                score += continuity_score
            
            # Penalty for inconsistent signing
            if detections:
                signing_consistency = len([d for d in detections if d.is_signing]) / len(detections)
                if signing_consistency < 0.3:
                    score *= 0.8  # Penalty for sparse signing
            
            return min(100, score)
            
        except Exception as e:
            logger.error(f"Deaf/HoH optimization score calculation error: {e}")
            return 0.0
    
    def _generate_sign_language_recommendations(self, detections: List[SignLanguageDetection],
                                              segments: List[Dict[str, Any]],
                                              optimization_score: float) -> List[str]:
        """Generate recommendations for sign language accessibility"""
        recommendations = []
        
        try:
            signing_detections = [d for d in detections if d.is_signing]
            
            if not signing_detections:
                recommendations.append("Consider adding sign language interpretation for deaf/HoH accessibility")
                recommendations.append("Ensure captions are available and accurate")
                recommendations.append("Use clear visual communication and text overlays")
            else:
                # Quality recommendations
                avg_confidence = np.mean([d.confidence for d in signing_detections])
                if avg_confidence < 0.7:
                    recommendations.append("Improve sign language visibility and clarity")
                    recommendations.append("Ensure proper lighting on the interpreter")
                
                # Movement recommendations
                avg_movement = np.mean([d.movement_intensity for d in signing_detections])
                if avg_movement < 0.2:
                    recommendations.append("Encourage more dynamic signing for better comprehension")
                elif avg_movement > 0.8:
                    recommendations.append("Consider slower, more deliberate signing for clarity")
                
                # Positioning recommendations
                if segments:
                    short_segments = [seg for seg in segments if seg['duration'] < 2.0]
                    if len(short_segments) > len(segments) * 0.5:
                        recommendations.append("Maintain consistent sign language interpretation throughout")
                
                # Type-specific recommendations
                sign_types = [d.sign_type for d in signing_detections]
                if 'gesture' in sign_types and len([t for t in sign_types if t == 'gesture']) > len(sign_types) * 0.5:
                    recommendations.append("Consider using formal sign language instead of gestures for better accessibility")
            
            # Overall optimization recommendations
            if optimization_score < 50:
                recommendations.append("Significantly improve sign language accessibility features")
            elif optimization_score < 75:
                recommendations.append("Enhance sign language quality and consistency")
            else:
                recommendations.append("Maintain excellent sign language accessibility standards")
        
        except Exception as e:
            logger.error(f"Recommendation generation error: {e}")
        
        return recommendations[:8]  # Limit to 8 recommendations
    
    def _calculate_detection_statistics(self, detections: List[SignLanguageDetection]) -> Dict[str, Any]:
        """Calculate detection statistics"""
        stats = {
            'total_detections': len(detections),
            'signing_detections': 0,
            'avg_confidence': 0,
            'sign_type_distribution': {},
            'movement_intensity_stats': {}
        }
        
        if detections:
            signing_detections = [d for d in detections if d.is_signing]
            stats['signing_detections'] = len(signing_detections)
            
            if signing_detections:
                stats['avg_confidence'] = np.mean([d.confidence for d in signing_detections])
                
                # Sign type distribution
                sign_types = [d.sign_type for d in signing_detections]
                stats['sign_type_distribution'] = dict(Counter(sign_types))
                
                # Movement intensity statistics
                movements = [d.movement_intensity for d in signing_detections]
                stats['movement_intensity_stats'] = {
                    'mean': np.mean(movements),
                    'std': np.std(movements),
                    'min': np.min(movements),
                    'max': np.max(movements)
                }
        
        return stats
    
    def _analyze_temporal_patterns(self, detections: List[SignLanguageDetection]) -> Dict[str, Any]:
        """Analyze temporal patterns in sign language"""
        patterns = {
            'signing_frequency': 0,
            'pause_patterns': [],
            'consistency_score': 0
        }
        
        if len(detections) < 5:
            return patterns
        
        # Calculate signing frequency
        signing_flags = [d.is_signing for d in detections]
        patterns['signing_frequency'] = sum(signing_flags) / len(signing_flags)
        
        # Analyze pause patterns
        current_pause_length = 0
        pause_lengths = []
        
        for flag in signing_flags:
            if flag:  # Signing
                if current_pause_length > 0:
                    pause_lengths.append(current_pause_length)
                    current_pause_length = 0
            else:  # Not signing
                current_pause_length += 1
        
        if pause_lengths:
            patterns['pause_patterns'] = {
                'avg_pause_length': np.mean(pause_lengths),
                'max_pause_length': np.max(pause_lengths),
                'total_pauses': len(pause_lengths)
            }
        
        # Calculate consistency
        if len(signing_flags) > 10:
            # Use sliding window to measure consistency
            window_size = min(10, len(signing_flags) // 3)
            consistency_scores = []
            
            for i in range(len(signing_flags) - window_size + 1):
                window = signing_flags[i:i + window_size]
                window_consistency = sum(window) / len(window)
                consistency_scores.append(window_consistency)
            
            # Consistency is measured by how stable the signing frequency is
            patterns['consistency_score'] = 1 - np.std(consistency_scores)
        
        return patterns
    
    def _calculate_sign_language_quality_metrics(self, detections: List[SignLanguageDetection]) -> Dict[str, Any]:
        """Calculate quality metrics for sign language"""
        metrics = {
            'visibility_score': 0,
            'clarity_score': 0,
            'completeness_score': 0,
            'overall_quality': 0
        }
        
        signing_detections = [d for d in detections if d.is_signing]
        
        if signing_detections:
            # Visibility score (based on confidence)
            confidences = [d.confidence for d in signing_detections]
            metrics['visibility_score'] = np.mean(confidences) * 100
            
            # Clarity score (based on movement intensity and consistency)
            movements = [d.movement_intensity for d in signing_detections]
            movement_consistency = 1 - (np.std(movements) / np.mean(movements)) if np.mean(movements) > 0 else 0
            metrics['clarity_score'] = movement_consistency * 100
            
            # Completeness score (based on coverage)
            total_frames = len(detections)
            signing_frames = len(signing_detections)
            metrics['completeness_score'] = (signing_frames / total_frames) * 100
            
            # Overall quality
            metrics['overall_quality'] = np.mean([
                metrics['visibility_score'],
                metrics['clarity_score'],
                metrics['completeness_score']
            ])
        
        return metrics
    
    def _create_error_detection(self, frame_number: int, error_msg: str) -> SignLanguageDetection:
        """Create error detection result"""
        return SignLanguageDetection(
            is_signing=False,
            confidence=0.0,
            sign_type='error',
            hand_landmarks=[],
            pose_landmarks=None,
            movement_intensity=0.0,
            frame_number=frame_number,
            timestamp=datetime.now().timestamp()
        )
    
    def _generate_error_analysis(self, error_msg: str) -> SignLanguageAnalysis:
        """Generate error analysis result"""
        return SignLanguageAnalysis(
            video_duration=0.0,
            total_frames_analyzed=0,
            sign_language_segments=[],
            overall_signing_percentage=0.0,
            primary_sign_language='error',
            deaf_hoh_optimization_score=0.0,
            accessibility_recommendations=[f"Error in analysis: {error_msg}"],
            detailed_analysis={'error': error_msg},
            timestamp=datetime.now().isoformat()
        )

# Example usage and testing
if __name__ == "__main__":
    # Initialize sign language detector
    detector = SignLanguageDetector()
    
    # Test with sample frame
    test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    detection = detector.detect_sign_language_frame(test_frame)
    
    print("Sign Language Detection Result:")
    print(f"Is Signing: {detection.is_signing}")
    print(f"Confidence: {detection.confidence:.2f}")
    print(f"Sign Type: {detection.sign_type}")
    print(f"Movement Intensity: {detection.movement_intensity:.2f}")
    
    # Test video analysis (would use real video file)
    # analysis = detector.analyze_video_sign_language("sample_video.mp4")
    
    logger.info("Sign Language Detector test completed successfully")
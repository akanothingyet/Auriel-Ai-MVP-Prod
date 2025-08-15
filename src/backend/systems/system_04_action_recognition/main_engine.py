"""
System 04: Action Recognition Engine
Real-time action recognition using pose estimation for viral content detection
"""

import cv2
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
import os
import json
import asyncio
from datetime import datetime
from collections import deque
import mediapipe as mp

# Import base class from new architecture
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

class ActionRecognitionEngine(BaseAIEngine):
    """
    System 04: Action Recognition for viral content detection
    Uses MediaPipe Pose for real-time human action classification
    """
    
    def __init__(self):
        """Initialize the Action Recognition Engine with MediaPipe Pose."""
        super().__init__(
            engine_name="ActionRecognitionEngine",
            config={
                'system_id': '04',
                'system_name': 'Action Recognition',
                'version': '1.0.0',
                'requires_gpu': False
            }
        )
        
        # Set system attributes
        self.system_id = "04"
        self.system_name = "Action Recognition"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Initialize MediaPipe Pose
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.pose = None
        
        # Action classes optimized for viral content
        self.action_classes = {
            'dancing': {'id': 0, 'viral_score': 0.9},
            'jumping': {'id': 1, 'viral_score': 0.8},
            'running': {'id': 2, 'viral_score': 0.5},
            'waving': {'id': 3, 'viral_score': 0.7},
            'clapping': {'id': 4, 'viral_score': 0.6},
            'pointing': {'id': 5, 'viral_score': 0.7},
            'sitting': {'id': 6, 'viral_score': 0.3},
            'standing': {'id': 7, 'viral_score': 0.3},
            'walking': {'id': 8, 'viral_score': 0.4},
            'exercise': {'id': 9, 'viral_score': 0.8},
            'celebration': {'id': 10, 'viral_score': 0.9},
            'gesture': {'id': 11, 'viral_score': 0.6},
            'other': {'id': 12, 'viral_score': 0.5}
        }
        
        # Pose tracking buffer for temporal analysis
        self.pose_buffer = deque(maxlen=30)  # 1 second at 30fps
        
        # Processing configuration
        self.config = {
            'confidence_threshold': 0.5,
            'min_detection_confidence': 0.5,
            'min_tracking_confidence': 0.5,
            'action_window': 30,  # frames
            'smoothing_factor': 0.7
        }
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    async def _load_model(self) -> bool:
        """Load the MediaPipe Pose model."""
        try:
            self.pose = self.mp_pose.Pose(
                static_image_mode=False,
                model_complexity=1,
                enable_segmentation=False,
                min_detection_confidence=self.config['min_detection_confidence'],
                min_tracking_confidence=self.config['min_tracking_confidence']
            )
            self.logger.info("MediaPipe Pose model loaded successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to load MediaPipe Pose model: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input data through the action recognition system.
        
        Args:
            input_data: Video path or frame data
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult: Standardized processing result
        """
        try:
            if isinstance(input_data, str):
                # Process video file
                result = self.process_video(input_data, **kwargs)
            elif isinstance(input_data, np.ndarray):
                # Process single frame
                result = self.process_frame(input_data, **kwargs)
            else:
                return ProcessingResult(
                    success=False,
                    error=f"Unsupported input type: {type(input_data)}"
                )
            
            return ProcessingResult(
                success=True,
                data=result,
                metadata={'system_id': self.system_id, 'system_name': self.system_name}
            )
        except Exception as e:
            self.logger.error(f"Processing error: {e}")
            return ProcessingResult(
                success=False,
                error=str(e)
            )
    
    def initialize(self) -> bool:
        """Initialize MediaPipe Pose model."""
        try:
            self.pose = self.mp_pose.Pose(
                static_image_mode=False,
                model_complexity=1,
                enable_segmentation=False,
                min_detection_confidence=self.config['min_detection_confidence'],
                min_tracking_confidence=self.config['min_tracking_confidence']
            )
            self.logger.info("MediaPipe Pose initialized successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize MediaPipe Pose: {e}")
            return False
    
    def process_frame(self, frame: np.ndarray, frame_number: int = 0) -> Dict[str, Any]:
        """
        Process a single frame for action recognition.
        
        Args:
            frame: Input frame as numpy array
            frame_number: Current frame number
            
        Returns:
            Dictionary containing detected actions and confidence scores
        """
        if self.pose is None:
            self.initialize()
        
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process pose estimation
        results = self.pose.process(rgb_frame)
        
        frame_result = {
            'frame_number': frame_number,
            'has_pose': False,
            'action': 'none',
            'confidence': 0.0,
            'viral_score': 0.0,
            'landmarks': []
        }
        
        if results.pose_landmarks:
            frame_result['has_pose'] = True
            
            # Extract landmarks
            landmarks = self._extract_landmarks(results.pose_landmarks)
            frame_result['landmarks'] = landmarks
            
            # Add to buffer for temporal analysis
            self.pose_buffer.append(landmarks)
            
            # Classify action based on pose
            action_result = self._classify_action(landmarks)
            frame_result.update(action_result)
            
            # Calculate viral score
            if action_result['action'] in self.action_classes:
                frame_result['viral_score'] = self.action_classes[action_result['action']]['viral_score'] * action_result['confidence']
        
        return frame_result
    
    def process_video(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Process entire video for action recognition.
        
        Args:
            video_path: Path to the video file
            **kwargs: Additional parameters
            
        Returns:
            Complete action recognition results
        """
        start_time = datetime.now()
        
        if not os.path.exists(video_path):
            return self._create_error_response(f"Video file not found: {video_path}")
        
        # Initialize pose if needed
        if self.pose is None:
            self.initialize()
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return self._create_error_response(f"Failed to open video: {video_path}")
        
        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # Process frames
        actions = []
        viral_moments = []
        frame_num = 0
        
        # Sample every nth frame for efficiency
        sample_rate = max(1, int(fps / 10))  # Process ~10 frames per second
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process sampled frames
            if frame_num % sample_rate == 0:
                result = self.process_frame(frame, frame_num)
                
                if result['has_pose'] and result['confidence'] > self.config['confidence_threshold']:
                    action_entry = {
                        'frame_number': frame_num,
                        'timestamp': frame_num / fps,
                        'action': result['action'],
                        'confidence': result['confidence'],
                        'viral_score': result['viral_score']
                    }
                    actions.append(action_entry)
                    
                    # Track viral moments
                    if result['viral_score'] > 0.7:
                        viral_moments.append({
                            'start_frame': frame_num,
                            'end_frame': min(frame_num + int(fps * 2), frame_count),  # 2-second clips
                            'start_time': frame_num / fps,
                            'end_time': min((frame_num / fps) + 2, frame_count / fps),
                            'action': result['action'],
                            'viral_score': result['viral_score']
                        })
            
            frame_num += 1
        
        cap.release()
        
        # Aggregate results
        action_summary = self._summarize_actions(actions)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'video_properties': {
                'fps': fps,
                'frame_count': frame_count,
                'duration': frame_count / fps if fps > 0 else 0,
                'resolution': f"{width}x{height}"
            },
            'total_actions_detected': len(actions),
            'actions': actions[:100],  # Limit to first 100 for response size
            'action_summary': action_summary,
            'viral_moments': viral_moments,
            'avg_viral_score': np.mean([a['viral_score'] for a in actions]) if actions else 0,
            'processing_time': processing_time,
            'processing_fps': frame_count / processing_time if processing_time > 0 else 0,
            'status': 'success'
        }
    
    def _extract_landmarks(self, pose_landmarks) -> List[Dict[str, float]]:
        """Extract and normalize pose landmarks."""
        landmarks = []
        for landmark in pose_landmarks.landmark:
            landmarks.append({
                'x': landmark.x,
                'y': landmark.y,
                'z': landmark.z,
                'visibility': landmark.visibility
            })
        return landmarks
    
    def _classify_action(self, landmarks: List[Dict[str, float]]) -> Dict[str, Any]:
        """
        Classify action based on pose landmarks using rule-based approach.
        Production version would use trained ML model.
        """
        # Simple rule-based classification for MVP
        # Uses key body points for action detection
        
        # Key landmark indices (MediaPipe pose)
        LEFT_SHOULDER = 11
        RIGHT_SHOULDER = 12
        LEFT_ELBOW = 13
        RIGHT_ELBOW = 14
        LEFT_WRIST = 15
        RIGHT_WRIST = 16
        LEFT_HIP = 23
        RIGHT_HIP = 24
        LEFT_KNEE = 25
        RIGHT_KNEE = 26
        LEFT_ANKLE = 27
        RIGHT_ANKLE = 28
        
        # Extract key points
        left_wrist = landmarks[LEFT_WRIST]
        right_wrist = landmarks[RIGHT_WRIST]
        left_shoulder = landmarks[LEFT_SHOULDER]
        right_shoulder = landmarks[RIGHT_SHOULDER]
        left_hip = landmarks[LEFT_HIP]
        right_hip = landmarks[RIGHT_HIP]
        left_knee = landmarks[LEFT_KNEE]
        right_knee = landmarks[RIGHT_KNEE]
        
        # Rule-based action detection
        action = 'other'
        confidence = 0.5
        
        # Dancing: arms raised and body movement
        if (left_wrist['y'] < left_shoulder['y'] and 
            right_wrist['y'] < right_shoulder['y']):
            action = 'dancing'
            confidence = 0.85
            
        # Jumping: knees bent and feet off ground (high hip position)
        elif (left_hip['y'] < 0.4 and right_hip['y'] < 0.4):
            action = 'jumping'
            confidence = 0.75
            
        # Waving: one arm raised above shoulder
        elif (left_wrist['y'] < left_shoulder['y'] or 
              right_wrist['y'] < right_shoulder['y']):
            action = 'waving'
            confidence = 0.7
            
        # Exercise: dynamic knee positions
        elif abs(left_knee['y'] - right_knee['y']) > 0.1:
            action = 'exercise'
            confidence = 0.65
            
        # Clapping: hands close together in front
        elif (abs(left_wrist['x'] - right_wrist['x']) < 0.1 and
              left_wrist['y'] > left_shoulder['y'] and
              right_wrist['y'] > right_shoulder['y']):
            action = 'clapping'
            confidence = 0.7
            
        # Standing: neutral pose
        elif (left_wrist['y'] > left_shoulder['y'] and 
              right_wrist['y'] > right_shoulder['y'] and
              abs(left_knee['y'] - right_knee['y']) < 0.05):
            action = 'standing'
            confidence = 0.6
        
        return {
            'action': action,
            'confidence': confidence
        }
    
    def _summarize_actions(self, actions: List[Dict]) -> Dict[str, Any]:
        """Summarize detected actions."""
        if not actions:
            return {}
        
        action_counts = {}
        for action_entry in actions:
            action = action_entry['action']
            if action not in action_counts:
                action_counts[action] = {
                    'count': 0,
                    'total_confidence': 0,
                    'total_viral_score': 0
                }
            action_counts[action]['count'] += 1
            action_counts[action]['total_confidence'] += action_entry['confidence']
            action_counts[action]['total_viral_score'] += action_entry['viral_score']
        
        # Calculate averages
        for action in action_counts:
            count = action_counts[action]['count']
            action_counts[action]['avg_confidence'] = action_counts[action]['total_confidence'] / count
            action_counts[action]['avg_viral_score'] = action_counts[action]['total_viral_score'] / count
            del action_counts[action]['total_confidence']
            del action_counts[action]['total_viral_score']
        
        return action_counts
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'status': 'error',
            'error': error_message,
            'timestamp': datetime.now().isoformat()
        }
    
    def cleanup(self):
        """Clean up resources."""
        if self.pose:
            self.pose.close()
            self.pose = None
        self.logger.info("Action Recognition Engine cleaned up")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current system status."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'status': 'ready' if self.pose is not None else 'not_initialized',
            'requires_gpu': self.requires_gpu,
            'config': self.config,
            'action_classes': list(self.action_classes.keys()),
            'buffer_size': len(self.pose_buffer)
        }

# Export the engine class
__all__ = ['ActionRecognitionEngine']
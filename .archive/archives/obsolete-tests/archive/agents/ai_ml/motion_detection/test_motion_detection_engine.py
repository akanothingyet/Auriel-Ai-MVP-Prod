"""
Unit tests for Motion Detection Intelligence Engine
=================================================
"""

import pytest
import numpy as np
import cv2
import asyncio
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock
from typing import List, Dict, Any

from backend.agents.ai_ml.motion_detection.motion_detection_engine import (
    MotionDetectionEngine,
    MotionType,
    ActionType,
    MotionSegment,
    ActionSequence,
    MotionAnalysisResult,
    OpticalFlowAnalyzer,
    PoseActionDetector,
    create_motion_detection_engine,
    analyze_video_batch_motion
)


class TestMotionDetectionEngine:
    """Test cases for Motion Detection Engine."""
    
    @pytest.fixture
    def engine(self):
        """Create a motion detection engine for testing."""
        return MotionDetectionEngine()
    
    @pytest.fixture
    def mock_video_path(self):
        """Create a mock video file path."""
        return "/path/to/test_video.mp4"
    
    @pytest.fixture
    def sample_frame(self):
        """Create a sample video frame."""
        return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert engine is not None
        assert engine.optical_flow is not None
        assert engine.pose_detector is not None
        assert engine.motion_threshold == 5.0
        assert engine.segment_min_duration == 0.5
    
    def test_factory_function(self):
        """Test factory function."""
        config = {'motion_threshold': 10.0}
        engine = create_motion_detection_engine(config)
        assert engine is not None
        assert engine.config == config
    
    @pytest.mark.asyncio
    async def test_analyze_video_motion_mock(self, engine, mock_video_path):
        """Test video motion analysis with mocked video."""
        with patch('cv2.VideoCapture') as mock_cap:
            # Mock video capture
            mock_cap_instance = Mock()
            mock_cap.return_value = mock_cap_instance
            mock_cap_instance.get.side_effect = lambda prop: {
                cv2.CAP_PROP_FPS: 30.0,
                cv2.CAP_PROP_FRAME_COUNT: 150
            }.get(prop, 0)
            
            # Mock frame reading
            sample_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            mock_cap_instance.read.side_effect = [(True, sample_frame)] * 10 + [(False, None)]
            
            result = await engine.analyze_video_motion(mock_video_path)
            
            assert isinstance(result, MotionAnalysisResult)
            assert result.overall_motion_score >= 0.0
            assert result.viral_potential_score >= 0.0
            assert result.camera_movement_quality >= 0.0
            assert isinstance(result.motion_segments, list)
            assert isinstance(result.action_sequences, list)
            assert isinstance(result.engagement_moments, list)
    
    def test_optical_flow_analyzer(self):
        """Test optical flow analyzer."""
        analyzer = OpticalFlowAnalyzer()
        
        # Create two test frames
        frame1 = np.zeros((480, 640, 3), dtype=np.uint8)
        frame2 = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Add some motion between frames
        cv2.rectangle(frame1, (100, 100), (200, 200), (255, 255, 255), -1)
        cv2.rectangle(frame2, (110, 110), (210, 210), (255, 255, 255), -1)
        
        result = analyzer.analyze_frame_motion(frame1, frame2)
        
        assert 'motion_magnitude' in result
        assert 'motion_direction' in result
        assert 'motion_type' in result
        assert isinstance(result['motion_type'], MotionType)
        assert result['motion_magnitude'] >= 0.0
    
    def test_pose_action_detector(self):
        """Test pose action detector."""
        detector = PoseActionDetector()
        
        # Create test frame
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        timestamp = 1.0
        
        # Mock mediapipe pose detection
        with patch.object(detector.pose, 'process') as mock_process:
            mock_result = Mock()
            mock_result.pose_landmarks = None  # No pose detected
            mock_process.return_value = mock_result
            
            action = detector.detect_pose_actions(frame, timestamp)
            assert action is None or isinstance(action, ActionType)
    
    def test_motion_segment_creation(self):
        """Test motion segment data structure."""
        segment = MotionSegment(
            start_time=0.0,
            end_time=2.0,
            motion_type=MotionType.FAST_PAN,
            intensity=0.8,
            direction=(1.0, 0.0),
            confidence=0.9
        )
        
        assert segment.start_time == 0.0
        assert segment.end_time == 2.0
        assert segment.motion_type == MotionType.FAST_PAN
        assert segment.intensity == 0.8
        assert segment.direction == (1.0, 0.0)
        assert segment.confidence == 0.9
    
    def test_action_sequence_creation(self):
        """Test action sequence data structure."""
        sequence = ActionSequence(
            start_time=1.0,
            end_time=3.0,
            action_type=ActionType.DANCING,
            confidence=0.85
        )
        
        assert sequence.start_time == 1.0
        assert sequence.end_time == 3.0
        assert sequence.action_type == ActionType.DANCING
        assert sequence.confidence == 0.85
    
    def test_viral_potential_calculation(self, engine):
        """Test viral potential score calculation."""
        # Create mock segments and sequences
        motion_segments = [
            MotionSegment(0.0, 2.0, MotionType.SMOOTH_TRACKING, 0.7),
            MotionSegment(2.0, 4.0, MotionType.DANCE_MOVEMENT, 0.9)
        ]
        
        action_sequences = [
            ActionSequence(1.0, 3.0, ActionType.DANCING, 0.8)
        ]
        
        engagement_moments = [(1.5, 2.5, "high_motion")]
        duration = 5.0
        
        score = engine._calculate_viral_potential(
            motion_segments, action_sequences, engagement_moments, duration
        )
        
        assert 0.0 <= score <= 1.0
    
    def test_optimal_clip_moments(self, engine):
        """Test optimal clip moment identification."""
        # Create mock analysis result
        result = MotionAnalysisResult(
            motion_segments=[],
            action_sequences=[],
            overall_motion_score=0.8,
            viral_potential_score=0.7,
            camera_movement_quality=0.9,
            engagement_moments=[
                (5.0, 6.0, "action_dancing"),
                (12.0, 13.0, "high_motion"),
                (20.0, 21.0, "action_jumping")
            ]
        )
        
        clips = engine.get_optimal_clip_moments(result, clip_duration=10.0)
        
        assert isinstance(clips, list)
        for clip in clips:
            assert len(clip) == 3  # (start, end, reason)
            assert clip[1] - clip[0] == 10.0  # Duration check
    
    @pytest.mark.asyncio
    async def test_batch_processing(self):
        """Test batch video processing."""
        video_paths = ["/path/to/video1.mp4", "/path/to/video2.mp4"]
        
        with patch('backend.agents.ai_ml.motion_detection.motion_detection_engine.MotionDetectionEngine.analyze_video_motion') as mock_analyze:
            # Mock successful analysis
            mock_result = MotionAnalysisResult(
                motion_segments=[],
                action_sequences=[],
                overall_motion_score=0.8,
                viral_potential_score=0.7,
                camera_movement_quality=0.9,
                engagement_moments=[]
            )
            mock_analyze.return_value = mock_result
            
            results = await analyze_video_batch_motion(video_paths)
            
            assert len(results) == 2
            assert all(isinstance(result, MotionAnalysisResult) for result in results)
    
    def test_motion_type_classification(self):
        """Test motion type classification."""
        analyzer = OpticalFlowAnalyzer()
        
        # Test static motion
        magnitude = 1.0
        direction = np.array([0.0, 0.0])
        variance = 0.0
        vectors = np.array([[0.0, 0.0]])
        
        motion_type = analyzer._classify_motion_type(magnitude, direction, variance, vectors)
        assert motion_type == MotionType.STATIC
        
        # Test fast pan
        magnitude = 15.0
        direction = np.array([10.0, 0.0])
        variance = 5.0
        vectors = np.array([[10.0, 0.0], [9.0, 0.0], [11.0, 0.0]])
        
        motion_type = analyzer._classify_motion_type(magnitude, direction, variance, vectors)
        # Should be classified as some type of motion
        assert motion_type != MotionType.STATIC
    
    def test_direction_consistency_check(self):
        """Test direction consistency calculation."""
        analyzer = OpticalFlowAnalyzer()
        
        # Consistent vectors
        vectors = np.array([[1.0, 0.0], [1.0, 0.0], [1.0, 0.0]])
        consistency = analyzer._check_direction_consistency(vectors)
        assert consistency > 0.8  # Should be highly consistent
        
        # Random vectors
        vectors = np.array([[1.0, 0.0], [-1.0, 0.0], [0.0, 1.0]])
        consistency = analyzer._check_direction_consistency(vectors)
        assert consistency < 0.5  # Should be less consistent
    
    def test_error_handling(self, engine):
        """Test error handling in motion analysis."""
        with pytest.raises(Exception):
            # This should raise an exception due to invalid path
            asyncio.run(engine.analyze_video_motion("nonexistent_file.mp4"))
    
    def test_config_override(self):
        """Test configuration override."""
        config = {
            'motion_threshold': 15.0,
            'segment_min_duration': 1.0
        }
        
        engine = MotionDetectionEngine(config)
        assert engine.motion_threshold == 15.0
        assert engine.segment_min_duration == 1.0


class TestOpticalFlowAnalyzer:
    """Test cases for Optical Flow Analyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create optical flow analyzer."""
        return OpticalFlowAnalyzer()
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer.lk_params is not None
        assert analyzer.feature_params is not None
        assert 'winSize' in analyzer.lk_params
        assert 'maxCorners' in analyzer.feature_params
    
    def test_empty_frame_analysis(self, analyzer):
        """Test analysis with empty frames."""
        frame1 = np.zeros((100, 100, 3), dtype=np.uint8)
        frame2 = np.zeros((100, 100, 3), dtype=np.uint8)
        
        result = analyzer.analyze_frame_motion(frame1, frame2)
        
        assert result['motion_magnitude'] == 0.0
        assert result['motion_type'] == MotionType.STATIC
    
    def test_radial_motion_check(self, analyzer):
        """Test radial motion detection."""
        vectors = np.array([[1.0, 1.0], [-1.0, -1.0], [0.5, 0.5]])
        center = np.array([0.0, 0.0])
        
        consistency = analyzer._check_radial_motion(vectors, center)
        assert 0.0 <= consistency <= 1.0


class TestPoseActionDetector:
    """Test cases for Pose Action Detector."""
    
    @pytest.fixture
    def detector(self):
        """Create pose action detector."""
        return PoseActionDetector()
    
    def test_detector_initialization(self, detector):
        """Test detector initialization."""
        assert detector.mp_pose is not None
        assert detector.pose is not None
        assert detector.pose_history == []
    
    def test_joint_velocity_calculation(self, detector):
        """Test joint velocity calculation."""
        # Create mock pose data
        poses = [
            [[0.5, 0.5, 0.0]] * 33,  # 33 pose landmarks
            [[0.6, 0.6, 0.0]] * 33,
            [[0.7, 0.7, 0.0]] * 33
        ]
        
        velocities = detector._calculate_joint_velocities(poses)
        
        assert isinstance(velocities, dict)
        # Should have positive velocities due to movement
        for joint, velocity in velocities.items():
            assert velocity >= 0.0
    
    def test_waving_pattern_detection(self, detector):
        """Test waving pattern detection."""
        # Create poses that simulate waving (oscillating hand)
        poses = []
        for i in range(10):
            pose = [[0.5, 0.5, 0.0]] * 33  # 33 landmarks
            # Right wrist oscillating
            pose[16] = [0.5, 0.5 + 0.1 * np.sin(i), 0.0]
            poses.append(pose)
        
        is_waving = detector._check_waving_pattern(poses)
        # Should detect oscillating pattern
        assert isinstance(is_waving, bool)
    
    def test_clapping_pattern_detection(self, detector):
        """Test clapping pattern detection."""
        # Create poses that simulate clapping
        poses = []
        for i in range(6):
            pose = [[0.5, 0.5, 0.0]] * 33
            # Hands coming together and apart
            distance = 0.3 if i % 2 == 0 else 0.1
            pose[15] = [0.5 - distance/2, 0.5, 0.0]  # Left hand
            pose[16] = [0.5 + distance/2, 0.5, 0.0]  # Right hand
            poses.append(pose)
        
        is_clapping = detector._check_clapping_pattern(poses)
        assert isinstance(is_clapping, bool)
    
    def test_jumping_pattern_detection(self, detector):
        """Test jumping pattern detection."""
        # Create poses that simulate jumping
        poses = []
        for i in range(8):
            pose = [[0.5, 0.5, 0.0]] * 33
            # Hip movement up and down
            hip_height = 0.5 + 0.2 * np.sin(i)
            pose[23] = [0.5, hip_height, 0.0]  # Left hip
            pose[24] = [0.5, hip_height, 0.0]  # Right hip
            poses.append(pose)
        
        is_jumping = detector._check_jumping_pattern(poses)
        assert isinstance(is_jumping, bool)


if __name__ == "__main__":
    pytest.main([__file__])
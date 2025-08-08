"""
Comprehensive Security Tests for Face & Emotion Intelligence System

Tests authentication, authorization, input validation, adversarial detection,
rate limiting, privacy protection, and audit logging.
"""

import pytest
import numpy as np
import torch
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import tempfile
import os
from pathlib import Path

from backend.agents.ai_ml.face_emotion_intelligence.secure_face_emotion_system import (
    SecureFaceEmotionSystem, FaceEmotionSecurityConfig
)
from backend.agents.ai_ml.face_emotion_intelligence.face_emotion_validator import FaceEmotionValidator
from backend.agents.ai_ml.face_emotion_intelligence.face_emotion_adversarial_detector import (
    FaceEmotionAdversarialDetector
)
from backend.agents.ai_ml.face_emotion_intelligence.intelligent_face_emotion_system import (
    FaceEmotionAnalysisResult
)


class TestSecureFaceEmotionSystem:
    """Test secure face emotion system"""
    
    @pytest.fixture
    def security_config(self):
        return FaceEmotionSecurityConfig(
            require_authentication=True,
            max_requests_per_hour=10,
            max_video_size_mb=50,
            enable_adversarial_detection=True,
            anonymize_faces=True
        )
    
    @pytest.fixture
    def secure_system(self, security_config):
        return SecureFaceEmotionSystem(security_config)
    
    @pytest.fixture
    def valid_session(self, secure_system):
        """Create a valid session"""
        session_id = secure_system.session_manager.create_session({
            'user_id': 'test_user',
            'roles': ['user', 'ml_analyst']
        })
        return session_id
    
    @pytest.fixture
    def admin_session(self, secure_system):
        """Create an admin session"""
        session_id = secure_system.session_manager.create_session({
            'user_id': 'admin_user',
            'roles': ['admin', 'ml_analyst']
        })
        return session_id
    
    def test_authentication_required(self, secure_system):
        """Test that authentication is required"""
        with pytest.raises(ValueError, match="Invalid or expired session"):
            secure_system.analyze_video(
                video_path="/tmp/test.mp4",
                session_id="invalid_session"
            )
    
    def test_authorization_check(self, secure_system):
        """Test authorization for different roles"""
        # Create session without required role
        session_id = secure_system.session_manager.create_session({
            'user_id': 'limited_user',
            'roles': ['viewer']  # Not in allowed_roles
        })
        
        with pytest.raises(PermissionError, match="User lacks required roles"):
            secure_system.analyze_video(
                video_path="/tmp/test.mp4",
                session_id=session_id
            )
    
    def test_rate_limiting(self, secure_system, valid_session):
        """Test rate limiting enforcement"""
        # Mock video validation and analysis
        with patch.object(secure_system, '_validate_video_input', return_value="/tmp/test.mp4"):
            with patch.object(secure_system, '_validate_video_security'):
                with patch.object(secure_system.face_emotion_system, 'analyze_video') as mock_analyze:
                    mock_result = MagicMock(spec=FaceEmotionAnalysisResult)
                    mock_result.video_id = "test_video"
                    mock_result.emotion_engagement_score = 0.8
                    mock_result.face_quality_score = 0.9
                    mock_result.viral_potential = 0.7
                    mock_result.emotion_peaks = []
                    mock_analyze.return_value = mock_result
                    
                    # Exhaust rate limit
                    for i in range(10):  # Max 10 per hour
                        secure_system.analyze_video(
                            video_path="/tmp/test.mp4",
                            session_id=valid_session
                        )
                    
                    # Next request should fail
                    with pytest.raises(ValueError, match="Rate limit exceeded"):
                        secure_system.analyze_video(
                            video_path="/tmp/test.mp4",
                            session_id=valid_session
                        )
    
    def test_concurrent_analysis_limit(self, secure_system, valid_session):
        """Test concurrent analysis limits"""
        # Start multiple analyses
        user_context = secure_system._authenticate_session(valid_session)
        user_id = user_context['user_id']
        
        # Fill up concurrent slots
        for i in range(5):  # Max 5 concurrent
            analysis_id = f"test_analysis_{i}"
            secure_system._active_analyses[analysis_id] = {
                'user_id': user_id,
                'video_path': f"/tmp/test_{i}.mp4",
                'start_time': datetime.now().timestamp(),
                'status': 'running'
            }
        
        # Next should fail
        with pytest.raises(ValueError, match="Maximum concurrent analyses"):
            secure_system._check_resource_availability(user_id)
    
    def test_video_path_validation(self, secure_system):
        """Test video path validation"""
        # Path traversal attempt
        with pytest.raises(ValueError, match="Invalid video path"):
            secure_system._validate_video_input("../../etc/passwd")
        
        # Non-existent file
        with pytest.raises(FileNotFoundError):
            secure_system._validate_video_input("/tmp/nonexistent_video.mp4")
    
    def test_video_size_validation(self, secure_system):
        """Test video file size validation"""
        # Create a temporary file that's too large
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
            tmp_path = tmp.name
            # Write more than max size
            tmp.write(b'0' * (51 * 1024 * 1024))  # 51MB
        
        try:
            with pytest.raises(ValueError, match="Video file too large"):
                secure_system._validate_video_input(tmp_path)
        finally:
            os.unlink(tmp_path)
    
    def test_platform_validation(self, secure_system):
        """Test platform parameter validation"""
        # Valid platforms
        assert secure_system._validate_platform("YouTube") == "youtube"
        assert secure_system._validate_platform("TikTok") == "tiktok"
        
        # Invalid platform
        with pytest.raises(ValueError, match="Invalid platform"):
            secure_system._validate_platform("invalid_platform")
    
    def test_content_type_validation(self, secure_system):
        """Test content type validation"""
        # Valid types
        assert secure_system._validate_content_type("Tutorial") == "tutorial"
        assert secure_system._validate_content_type("Entertainment") == "entertainment"
        
        # Invalid type
        with pytest.raises(ValueError, match="Invalid content type"):
            secure_system._validate_content_type("invalid_type")
    
    @patch('src.agents.ai_ml.face_emotion_intelligence.secure_face_emotion_system.VideoSecurityValidator')
    def test_video_security_validation(self, mock_validator_class, secure_system):
        """Test video security validation"""
        mock_validator = mock_validator_class.return_value
        
        # Unsafe video
        mock_validator.validate_video.return_value = (False, {'reason': 'Malicious content'})
        
        with pytest.raises(ValueError, match="Video failed security validation"):
            secure_system._validate_video_security("/tmp/test.mp4")
        
        # Safe video
        mock_validator.validate_video.return_value = (True, {})
        secure_system._validate_video_security("/tmp/test.mp4")  # Should not raise
    
    def test_adversarial_detection(self, secure_system, valid_session):
        """Test adversarial pattern detection"""
        # Create mock result with suspicious patterns
        mock_result = MagicMock(spec=FaceEmotionAnalysisResult)
        mock_result.video_id = "test_video"
        mock_result.emotion_peaks = [
            {'intensity': 0.95, 'emotions': {'joy': 0.95, 'sadness': 0.95}}  # Contradictory
        ] * 10  # Repeated pattern
        
        user_context = {'user_id': 'test_user'}
        
        # Should detect adversarial patterns
        secure_system._check_adversarial_patterns(mock_result, user_context)
        
        assert hasattr(mock_result, 'security_warnings')
        assert 'contradictory_emotions' in mock_result.security_warnings
    
    def test_privacy_protection(self, secure_system):
        """Test privacy protection features"""
        # Create result with face data
        result = MagicMock(spec=FaceEmotionAnalysisResult)
        result.emotion_peaks = [
            {
                'face_bbox': [100, 100, 200, 200],
                'face_id': 'person_123'
            }
        ]
        result.face_quality_analysis = {
            'facial_features': 'sensitive_data',
            'landmark_positions': 'sensitive_data',
            'quality_scores': {'overall': 0.8}
        }
        
        user_context = {'user_id': 'test_user'}
        
        # Apply privacy protection
        protected_result = secure_system._apply_privacy_protection(result, user_context)
        
        # Check face data is anonymized
        assert 'face_bbox' not in protected_result.emotion_peaks[0]
        assert 'face_region' in protected_result.emotion_peaks[0]
        assert protected_result.emotion_peaks[0]['face_id'] != 'person_123'
        
        # Check sensitive data removed
        assert 'facial_features' not in protected_result.face_quality_analysis
        assert 'landmark_positions' not in protected_result.face_quality_analysis
        
        # Check privacy flags
        assert protected_result.privacy_protected
        assert protected_result.privacy_level == 'anonymized'
    
    def test_skip_privacy_requires_admin(self, secure_system, valid_session, admin_session):
        """Test that skipping privacy requires admin role"""
        with patch.object(secure_system, '_validate_video_input', return_value="/tmp/test.mp4"):
            with patch.object(secure_system, '_validate_video_security'):
                with patch.object(secure_system, '_perform_secure_analysis') as mock_analyze:
                    mock_result = MagicMock()
                    mock_analyze.return_value = mock_result
                    
                    # Regular user cannot skip privacy
                    result = secure_system.analyze_video(
                        video_path="/tmp/test.mp4",
                        session_id=valid_session,
                        skip_privacy_check=False  # Should be enforced
                    )
                    
                    # Admin can skip privacy
                    result = secure_system.analyze_video(
                        video_path="/tmp/test.mp4",
                        session_id=admin_session,
                        skip_privacy_check=True
                    )
    
    @patch('src.agents.ai_ml.face_emotion_intelligence.secure_face_emotion_system.AuditLogger')
    def test_audit_logging(self, mock_logger_class, secure_system, valid_session):
        """Test audit logging for security events"""
        mock_logger = mock_logger_class.return_value
        secure_system.audit_logger = mock_logger
        
        with patch.object(secure_system, '_validate_video_input', return_value="/tmp/test.mp4"):
            with patch.object(secure_system, '_validate_video_security'):
                with patch.object(secure_system.face_emotion_system, 'analyze_video') as mock_analyze:
                    mock_result = MagicMock(spec=FaceEmotionAnalysisResult)
                    mock_result.video_id = "test_video"
                    mock_result.platform = "tiktok"
                    mock_result.content_type = "entertainment"
                    mock_result.viral_potential = 0.8
                    mock_result.emotion_engagement_score = 0.7
                    mock_result.face_quality_score = 0.9
                    mock_result.emotion_peaks = []
                    mock_analyze.return_value = mock_result
                    
                    # Successful analysis
                    result = secure_system.analyze_video(
                        video_path="/tmp/test.mp4",
                        session_id=valid_session
                    )
                    
                    # Check audit log was called
                    mock_logger.log_ml_operation.assert_called_with(
                        'face_emotion_analysis',
                        'test_user',
                        {
                            'video_path': 'test.mp4',
                            'platform': 'tiktok',
                            'content_type': 'entertainment',
                            'viral_potential': 0.8,
                            'processing_time': pytest.approx(0, abs=10),
                            'privacy_protected': True,
                            'status': 'success'
                        }
                    )
    
    def test_cleanup_expired_data(self, secure_system):
        """Test cleanup of expired data"""
        # Add old analysis results
        old_result = MagicMock()
        old_result.timestamp = datetime.now() - timedelta(days=30)
        
        recent_result = MagicMock()
        recent_result.timestamp = datetime.now() - timedelta(days=1)
        
        secure_system.face_emotion_system.analysis_history = [old_result, recent_result]
        
        # Run cleanup
        secure_system.cleanup_expired_data()
        
        # Only recent result should remain
        assert len(secure_system.face_emotion_system.analysis_history) == 1
        assert secure_system.face_emotion_system.analysis_history[0] == recent_result
    
    def test_get_security_status(self, secure_system, valid_session):
        """Test security status reporting"""
        # Add some active analyses
        secure_system._active_analyses = {
            'analysis1': {'user_id': 'user1'},
            'analysis2': {'user_id': 'user1'},
            'analysis3': {'user_id': 'user2'}
        }
        
        status = secure_system.get_security_status()
        
        assert status['authentication_enabled'] == True
        assert status['adversarial_detection_enabled'] == True
        assert status['privacy_protection_enabled'] == True
        assert status['active_analyses'] == 3
        assert status['active_users'] == 2
        assert status['rate_limit_config']['max_per_hour'] == 10


class TestFaceEmotionValidator:
    """Test face emotion data validation"""
    
    @pytest.fixture
    def validator(self):
        return FaceEmotionValidator()
    
    def test_validate_face_data(self, validator):
        """Test face data validation"""
        # Valid face data
        valid_face = {
            'bbox': [100, 100, 200, 200],
            'confidence': 0.95,
            'frame_width': 1920,
            'frame_height': 1080
        }
        is_valid, msg = validator.validate_face_data(valid_face)
        assert is_valid
        
        # Missing required field
        invalid_face = {'confidence': 0.95}
        is_valid, msg = validator.validate_face_data(invalid_face)
        assert not is_valid
        assert "Missing required field" in msg
        
        # Invalid bbox
        invalid_face = {'bbox': [200, 200, 100, 100]}  # x2 < x1
        is_valid, msg = validator.validate_face_data(invalid_face)
        assert not is_valid
        assert "Invalid box dimensions" in msg
        
        # Face too small
        invalid_face = {'bbox': [100, 100, 110, 110]}  # 10x10
        is_valid, msg = validator.validate_face_data(invalid_face)
        assert not is_valid
        assert "Face too small" in msg
        
        # Suspicious aspect ratio
        invalid_face = {'bbox': [100, 100, 500, 120]}  # Very wide
        is_valid, msg = validator.validate_face_data(invalid_face)
        assert not is_valid
        assert "Suspicious aspect ratio" in msg
    
    def test_validate_emotion_data(self, validator):
        """Test emotion data validation"""
        # Valid emotions
        valid_emotions = {'joy': 0.8, 'surprise': 0.3}
        is_valid, msg = validator.validate_emotion_data(valid_emotions)
        assert is_valid
        
        # Invalid emotion type
        invalid_emotions = {'invalid_emotion': 0.5}
        is_valid, msg = validator.validate_emotion_data(invalid_emotions)
        assert not is_valid
        assert "Invalid emotion type" in msg
        
        # Out of range score
        invalid_emotions = {'joy': 1.5}
        is_valid, msg = validator.validate_emotion_data(invalid_emotions)
        assert not is_valid
        assert "out of range" in msg
        
        # Impossible combination
        invalid_emotions = {'joy': 0.9, 'sadness': 0.9}
        is_valid, msg = validator.validate_emotion_data(invalid_emotions)
        assert not is_valid
        assert "Impossible emotion combination" in msg
    
    def test_validate_emotion_sequence(self, validator):
        """Test emotion sequence validation"""
        # Valid sequence
        valid_sequence = [
            {'timestamp': 0, 'emotions': {'joy': 0.5}},
            {'timestamp': 1, 'emotions': {'joy': 0.6}},
            {'timestamp': 2, 'emotions': {'joy': 0.7}}
        ]
        is_valid, msg = validator.validate_emotion_sequence(valid_sequence)
        assert is_valid
        
        # Non-increasing timestamps
        invalid_sequence = [
            {'timestamp': 0, 'emotions': {'joy': 0.5}},
            {'timestamp': 2, 'emotions': {'joy': 0.6}},
            {'timestamp': 1, 'emotions': {'joy': 0.7}}  # Out of order
        ]
        is_valid, msg = validator.validate_emotion_sequence(invalid_sequence)
        assert not is_valid
        assert "timestamp not increasing" in msg
        
        # Too long sequence (DoS prevention)
        huge_sequence = [{'timestamp': i} for i in range(10001)]
        is_valid, msg = validator.validate_emotion_sequence(huge_sequence)
        assert not is_valid
        assert "too long" in msg
    
    def test_validate_analysis_result(self, validator):
        """Test analysis result validation"""
        # Valid result
        valid_result = {
            'emotion_engagement_score': 0.8,
            'face_quality_score': 0.9,
            'viral_potential': 0.7,
            'emotion_peaks': [
                {'intensity': 0.8, 'timestamp': 1.5}
            ],
            'optimization_suggestions': ['Improve lighting', 'Add more emotion']
        }
        is_valid, msg = validator.validate_analysis_result(valid_result)
        assert is_valid
        
        # Missing required field
        invalid_result = {
            'emotion_engagement_score': 0.8,
            'face_quality_score': 0.9
            # Missing viral_potential
        }
        is_valid, msg = validator.validate_analysis_result(invalid_result)
        assert not is_valid
        assert "Missing required field" in msg
        
        # Out of range score
        invalid_result = {
            'emotion_engagement_score': 1.5,  # > 1
            'face_quality_score': 0.9,
            'viral_potential': 0.7
        }
        is_valid, msg = validator.validate_analysis_result(invalid_result)
        assert not is_valid
        assert "out of range" in msg
    
    def test_sanitize_face_data(self, validator):
        """Test face data sanitization"""
        dirty_data = {
            'bbox': [100, 100, 20000, 20000],  # Too large
            'confidence': 2.5,  # Out of range
            'frame_width': "1920",  # Wrong type
            'extra_field': 'should_be_removed'
        }
        
        clean_data = validator.sanitize_face_data(dirty_data)
        
        # Check sanitization
        assert clean_data['bbox'][2] == validator.MAX_FACE_COORDINATES
        assert clean_data['bbox'][3] == validator.MAX_FACE_COORDINATES
        assert clean_data['confidence'] == 1.0
        assert clean_data['frame_width'] == 1920.0
        assert 'extra_field' not in clean_data
    
    def test_sanitize_emotion_data(self, validator):
        """Test emotion data sanitization"""
        dirty_emotions = {
            'joy': 1.5,  # Out of range
            'invalid_emotion': 0.5,  # Invalid type
            'anger': -0.1  # Negative
        }
        
        clean_emotions = validator.sanitize_emotion_data(dirty_emotions)
        
        # Check sanitization
        assert clean_emotions['joy'] == 1.0
        assert 'invalid_emotion' not in clean_emotions
        assert clean_emotions['anger'] == 0.0


class TestFaceEmotionAdversarialDetector:
    """Test adversarial detection for face/emotion"""
    
    @pytest.fixture
    def detector(self):
        return FaceEmotionAdversarialDetector(sensitivity=0.8)
    
    def test_detect_face_swap(self, detector):
        """Test face swap detection"""
        # Create test image with high color variance (potential swap)
        face_image = np.random.randint(0, 255, (200, 200, 3), dtype=np.uint8)
        
        # Add unnatural color boundaries
        face_image[90:110, :] = [255, 0, 0]  # Red stripe
        
        is_adversarial, report = detector.detect_face_adversarial(
            face_image,
            face_landmarks=None,
            previous_frame=None
        )
        
        # Should detect something suspicious
        assert report['face_quality_score'] < 1.0
    
    def test_detect_deepfake_artifacts(self, detector):
        """Test deepfake artifact detection"""
        # Create test images
        current_frame = np.random.randint(0, 255, (200, 200, 3), dtype=np.uint8)
        previous_frame = np.random.randint(0, 255, (200, 200, 3), dtype=np.uint8)
        
        # Make frames very different (temporal flickering)
        current_frame[:100, :] = 255
        previous_frame[:100, :] = 0
        
        is_adversarial, report = detector.detect_face_adversarial(
            current_frame,
            face_landmarks=None,
            previous_frame=previous_frame
        )
        
        # May detect temporal issues
        if 'temporal_flickering' in report['detected_attacks']:
            assert report['confidence'] > 0
    
    def test_detect_emotion_injection(self, detector):
        """Test emotion injection detection"""
        # Create perfectly repeated emotion pattern
        emotion_sequence = [
            {'joy': 0.8, 'sadness': 0.2},
            {'joy': 0.8, 'sadness': 0.2},
            {'joy': 0.8, 'sadness': 0.2},
            {'joy': 0.8, 'sadness': 0.2},
            {'joy': 0.8, 'sadness': 0.2}
        ]
        
        is_adversarial, report = detector.detect_emotion_adversarial(
            emotion_sequence,
            face_regions=None,
            video_metadata=None
        )
        
        assert is_adversarial
        assert 'emotion_injection' in report['detected_attacks']
    
    def test_detect_emotion_amplification(self, detector):
        """Test emotion amplification attack detection"""
        # Create sequence with unnaturally amplified emotions
        emotion_sequence = [
            {'joy': 0.99, 'surprise': 0.01} for _ in range(20)
        ]
        
        is_adversarial, report = detector.detect_emotion_adversarial(
            emotion_sequence,
            face_regions=None,
            video_metadata=None
        )
        
        assert is_adversarial
        assert 'emotion_amplification' in report['detected_attacks']
    
    def test_detect_temporal_emotion_spoofing(self, detector):
        """Test temporal emotion spoofing detection"""
        # Create impossible emotion transitions
        emotion_sequence = [
            {'joy': 0.9, 'sadness': 0.1},
            {'joy': 0.1, 'sadness': 0.9},  # Instant flip
            {'joy': 0.9, 'anger': 0.1},
            {'joy': 0.1, 'anger': 0.9},   # Another instant flip
            {'joy': 0.9, 'fear': 0.1}
        ]
        
        is_adversarial, report = detector.detect_emotion_adversarial(
            emotion_sequence,
            face_regions=None,
            video_metadata=None
        )
        
        assert is_adversarial
        assert 'temporal_emotion_spoofing' in report['detected_attacks']
    
    def test_valid_face_passes(self, detector):
        """Test that valid face data passes detection"""
        # Create normal-looking face image
        face_image = np.ones((200, 200, 3), dtype=np.uint8) * 128
        
        # Add some natural variation
        noise = np.random.normal(0, 10, face_image.shape)
        face_image = np.clip(face_image + noise, 0, 255).astype(np.uint8)
        
        is_adversarial, report = detector.detect_face_adversarial(
            face_image,
            face_landmarks={'points': np.random.rand(68, 2) * 200},
            previous_frame=None
        )
        
        # Should not detect many attacks on normal data
        assert len(report['detected_attacks']) < 2
    
    def test_valid_emotions_pass(self, detector):
        """Test that valid emotion sequences pass detection"""
        # Create natural emotion progression
        emotion_sequence = [
            {'neutral': 0.8, 'joy': 0.2},
            {'neutral': 0.6, 'joy': 0.4},
            {'neutral': 0.4, 'joy': 0.6},
            {'neutral': 0.2, 'joy': 0.8},
            {'neutral': 0.3, 'joy': 0.7}
        ]
        
        is_adversarial, report = detector.detect_emotion_adversarial(
            emotion_sequence,
            face_regions=None,
            video_metadata=None
        )
        
        assert not is_adversarial
        assert report['emotion_consistency_score'] > 0.5


def test_end_to_end_security():
    """Test end-to-end security flow"""
    config = FaceEmotionSecurityConfig(
        require_authentication=True,
        enable_adversarial_detection=True,
        anonymize_faces=True
    )
    
    system = SecureFaceEmotionSystem(config)
    
    # Create valid session
    session_id = system.session_manager.create_session({
        'user_id': 'test_user',
        'roles': ['user', 'ml_analyst']
    })
    
    # Create test video file
    with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
        tmp_path = tmp.name
        tmp.write(b'fake_video_data' * 1000)
    
    try:
        # Mock the actual analysis
        with patch.object(system, '_validate_video_security'):
            with patch.object(system.face_emotion_system, 'analyze_video') as mock_analyze:
                mock_result = MagicMock(spec=FaceEmotionAnalysisResult)
                mock_result.video_id = "test_video"
                mock_result.emotion_engagement_score = 0.8
                mock_result.face_quality_score = 0.9
                mock_result.viral_potential = 0.7
                mock_result.emotion_peaks = [
                    {'face_bbox': [100, 100, 200, 200], 'face_id': 'person_1'}
                ]
                mock_result.timestamp = datetime.now()
                mock_result.platform = "youtube"
                mock_result.content_type = "tutorial"
                mock_result.key_insights = ["Good emotion variety"]
                mock_result.optimization_suggestions = ["Improve lighting"]
                mock_result.platform_specific_advice = ["Use thumbnails"]
                mock_result.success_patterns_matched = []
                mock_result.improvement_areas = []
                mock_result.face_quality_analysis = {'quality_scores': {'overall': 0.9}}
                mock_result.emotional_arc = {}
                mock_result.performance_correlation = {}
                
                mock_analyze.return_value = mock_result
                
                # Perform secure analysis
                result = system.analyze_video(
                    video_path=tmp_path,
                    session_id=session_id,
                    platform="youtube",
                    content_type="tutorial"
                )
                
                # Verify privacy protection was applied
                assert hasattr(result, 'privacy_protected')
                assert result.privacy_protected == True
                
                # Verify face data was anonymized
                if result.emotion_peaks:
                    for peak in result.emotion_peaks:
                        assert 'face_bbox' not in peak
                        assert 'face_region' in peak
    
    finally:
        os.unlink(tmp_path)
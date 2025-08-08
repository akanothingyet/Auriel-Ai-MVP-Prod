"""Tests for Duration Intelligence Security."""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from backend.agents.ai_ml.duration_intelligence.security.secure_duration_intelligence import (
    SecureDurationIntelligence,
    DurationSecurityConfig,
    DurationInputValidator,
    DurationAdversarialDetector,
    DurationRateLimiter
)


class TestDurationSecurityConfig:
    """Test security configuration."""
    
    def test_default_config(self):
        """Test default security configuration."""
        config = DurationSecurityConfig()
        
        assert config.max_duration_seconds == 43200.0  # 12 hours
        assert config.min_duration_seconds == 0.5
        assert config.max_variants_per_test == 10
        assert config.max_tests_per_video == 5
        assert config.max_requests_per_minute == 60
        assert config.require_authentication == True
        assert config.enable_audit_logging == True
        assert config.encrypt_sensitive_data == True
        
    def test_custom_config(self):
        """Test custom security configuration."""
        config = DurationSecurityConfig(
            max_duration_seconds=3600.0,
            max_variants_per_test=5,
            require_authentication=False
        )
        
        assert config.max_duration_seconds == 3600.0
        assert config.max_variants_per_test == 5
        assert config.require_authentication == False


class TestDurationInputValidator:
    """Test input validation."""
    
    def test_duration_validation(self):
        """Test duration value validation."""
        config = DurationSecurityConfig()
        validator = DurationInputValidator(config)
        
        # Valid durations
        valid, msg = validator.validate_duration(180.0)
        assert valid
        assert msg is None
        
        valid, msg = validator.validate_duration(3600)
        assert valid
        
        # Invalid durations
        valid, msg = validator.validate_duration(-10.0)
        assert not valid
        assert "at least" in msg
        
        valid, msg = validator.validate_duration(50000.0)
        assert not valid
        assert "not exceed" in msg
        
        valid, msg = validator.validate_duration(np.nan)
        assert not valid
        assert "finite" in msg
        
        valid, msg = validator.validate_duration(np.inf)
        assert not valid
        assert "finite" in msg
        
        valid, msg = validator.validate_duration("180")
        assert not valid
        assert "must be a number" in msg
        
    def test_video_features_validation(self):
        """Test video features validation."""
        validator = DurationInputValidator(DurationSecurityConfig())
        
        # Valid features
        features = {
            'content_type': 'tutorial',
            'feature_vector': np.random.randn(64)
        }
        valid, msg = validator.validate_video_features(features)
        assert valid
        
        # Invalid - not a dict
        valid, msg = validator.validate_video_features([])
        assert not valid
        assert "dictionary" in msg
        
        # Missing required fields
        valid, msg = validator.validate_video_features({})
        assert not valid
        assert "Missing required" in msg
        
        # Invalid feature vector
        features = {
            'content_type': 'tutorial',
            'feature_vector': np.array([])  # Empty
        }
        valid, msg = validator.validate_video_features(features)
        assert not valid
        assert "cannot be empty" in msg
        
        # Invalid feature vector values
        features = {
            'content_type': 'tutorial',
            'feature_vector': np.array([1.0, np.nan, 3.0])
        }
        valid, msg = validator.validate_video_features(features)
        assert not valid
        assert "invalid values" in msg
        
        # Invalid content type
        features = {
            'content_type': 'tutorial@#$%',  # Invalid characters
            'feature_vector': np.ones(64)
        }
        valid, msg = validator.validate_video_features(features)
        assert not valid
        assert "Invalid content type" in msg
        
    def test_platform_validation(self):
        """Test platform validation."""
        validator = DurationInputValidator(DurationSecurityConfig())
        
        # Valid platforms
        valid_platforms = [
            'tiktok', 'youtube', 'youtube_shorts', 'instagram_reels',
            'instagram_feed', 'facebook', 'twitter', 'linkedin'
        ]
        
        for platform in valid_platforms:
            valid, msg = validator.validate_platform(platform)
            assert valid
            
        # Invalid platforms
        valid, msg = validator.validate_platform('invalid_platform')
        assert not valid
        assert "Invalid platform" in msg
        
        valid, msg = validator.validate_platform(123)
        assert not valid
        assert "must be a string" in msg
        
    def test_ab_test_params_validation(self):
        """Test A/B test parameters validation."""
        validator = DurationInputValidator(DurationSecurityConfig())
        
        # Valid params
        valid, msg = validator.validate_ab_test_params(3, "video_123")
        assert valid
        
        # Invalid variant count
        valid, msg = validator.validate_ab_test_params(1, "video_123")
        assert not valid
        assert "at least 2" in msg
        
        valid, msg = validator.validate_ab_test_params(15, "video_123")
        assert not valid
        assert "Maximum" in msg
        
        valid, msg = validator.validate_ab_test_params("3", "video_123")
        assert not valid
        assert "integer" in msg
        
        # Invalid video ID
        valid, msg = validator.validate_ab_test_params(3, 123)
        assert not valid
        assert "string" in msg
        
        valid, msg = validator.validate_ab_test_params(3, "video@#$%")
        assert not valid
        assert "Invalid video ID" in msg


class TestDurationAdversarialDetector:
    """Test adversarial attack detection."""
    
    def test_duration_manipulation_detection(self):
        """Test detecting duration manipulation attempts."""
        detector = DurationAdversarialDetector()
        
        # Normal duration sequence
        normal_sequence = [30.0, 45.0, 60.0, 90.0, 120.0]
        is_adversarial, msg = detector.detect_duration_manipulation(normal_sequence)
        assert not is_adversarial
        
        # All durations identical (suspicious)
        identical_sequence = [60.0, 60.0, 60.0, 60.0, 60.0]
        is_adversarial, msg = detector.detect_duration_manipulation(identical_sequence)
        assert is_adversarial
        assert "identical" in msg
        
        # Extreme variations (suspicious)
        extreme_sequence = [1.0, 1000.0, 2.0, 2000.0, 3.0]
        is_adversarial, msg = detector.detect_duration_manipulation(extreme_sequence)
        assert is_adversarial
        assert "Extreme" in msg
        
        # Alternating pattern (potential attack)
        alternating_sequence = [10.0, 100.0, 10.0, 100.0, 10.0, 100.0]
        is_adversarial, msg = detector.detect_duration_manipulation(alternating_sequence)
        assert is_adversarial
        assert "Alternating" in msg
        
        # Empty sequence
        is_adversarial, msg = detector.detect_duration_manipulation([])
        assert not is_adversarial
        
    def test_feature_poisoning_detection(self):
        """Test detecting feature poisoning attacks."""
        detector = DurationAdversarialDetector()
        
        # Normal features
        normal_features = {
            'feature_vector': np.random.randn(64),
            'content_type': 'tutorial'
        }
        is_adversarial, msg = detector.detect_feature_poisoning(normal_features)
        assert not is_adversarial
        
        # Extreme feature values (suspicious)
        extreme_features = {
            'feature_vector': np.ones(64) * 1000  # Very large values
        }
        is_adversarial, msg = detector.detect_feature_poisoning(extreme_features)
        assert is_adversarial
        assert "Extreme" in msg
        
        # Sparse attack (mostly zeros)
        sparse_vector = np.zeros(1000)
        sparse_vector[0] = 1.0  # Only one non-zero
        sparse_features = {'feature_vector': sparse_vector}
        is_adversarial, msg = detector.detect_feature_poisoning(sparse_features)
        assert is_adversarial
        assert "Sparse" in msg


class TestDurationRateLimiter:
    """Test rate limiting."""
    
    def test_rate_limiting(self):
        """Test rate limit enforcement."""
        config = DurationSecurityConfig(max_requests_per_minute=5)
        limiter = DurationRateLimiter(config)
        
        user_id = "test_user"
        request_type = "duration_analysis"
        
        # First 5 requests should pass
        for i in range(5):
            allowed, msg = limiter.check_rate_limit(user_id, request_type)
            assert allowed
            assert msg is None
            
        # 6th request should fail
        allowed, msg = limiter.check_rate_limit(user_id, request_type)
        assert not allowed
        assert "Rate limit exceeded" in msg
        
    def test_rate_limit_reset(self):
        """Test rate limit reset after time window."""
        config = DurationSecurityConfig(max_requests_per_minute=2)
        limiter = DurationRateLimiter(config)
        
        user_id = "reset_user"
        request_type = "test"
        
        # Use up rate limit
        limiter.check_rate_limit(user_id, request_type)
        limiter.check_rate_limit(user_id, request_type)
        
        # Should be blocked
        allowed, _ = limiter.check_rate_limit(user_id, request_type)
        assert not allowed
        
        # Mock time passing
        key = f"{user_id}:{request_type}"
        limiter.request_history[key] = [
            datetime.now() - timedelta(minutes=2)  # Old request
        ]
        
        # Should be allowed now
        allowed, _ = limiter.check_rate_limit(user_id, request_type)
        assert allowed


class TestSecureDurationIntelligence:
    """Test secure duration intelligence wrapper."""
    
    def test_initialization(self):
        """Test secure wrapper initialization."""
        mock_intelligence = Mock()
        config = DurationSecurityConfig()
        
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        assert secure.duration_intelligence == mock_intelligence
        assert secure.config == config
        assert hasattr(secure, 'validator')
        assert hasattr(secure, 'adversarial_detector')
        assert hasattr(secure, 'rate_limiter')
        assert hasattr(secure, 'security_metrics')
        
    def test_secure_duration_analysis(self):
        """Test secure duration analysis."""
        mock_intelligence = Mock()
        mock_intelligence.analyze_video_duration.return_value = Mock(
            optimal_duration=180.0
        )
        
        config = DurationSecurityConfig(require_authentication=False)
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        # Valid request
        result = secure.secure_analyze_duration(
            video_id="secure_test",
            video_features={
                'content_type': 'tutorial',
                'feature_vector': np.random.randn(64)
            },
            video_frames=[np.random.randn(64) for _ in range(30)],
            detected_hooks=[(5.0, 0.8)],
            target_platforms=['youtube'],
            enable_ab_testing=True
        )
        
        assert result.optimal_duration == 180.0
        assert secure.security_metrics['total_requests'] == 1
        assert secure.security_metrics['blocked_requests'] == 0
        
    def test_authentication_requirement(self):
        """Test authentication enforcement."""
        mock_intelligence = Mock()
        config = DurationSecurityConfig(require_authentication=True)
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        # Mock auth manager
        secure.auth_manager = Mock()
        secure.auth_manager.validate_token.return_value = None  # Invalid token
        
        # Should fail without valid token
        with pytest.raises(ValueError, match="Authentication failed"):
            secure.secure_analyze_duration(
                video_id="auth_test",
                video_features={'content_type': 'test', 'feature_vector': np.zeros(64)},
                video_frames=[],
                detected_hooks=[],
                target_platforms=['youtube'],
                auth_token="invalid_token"
            )
            
        assert secure.security_metrics['blocked_requests'] == 1
        
    def test_input_validation_enforcement(self):
        """Test input validation in secure wrapper."""
        mock_intelligence = Mock()
        config = DurationSecurityConfig(require_authentication=False)
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        # Invalid video features
        with pytest.raises(ValueError, match="Invalid video features"):
            secure.secure_analyze_duration(
                video_id="validation_test",
                video_features={},  # Missing required fields
                video_frames=[],
                detected_hooks=[],
                target_platforms=['youtube']
            )
            
        # Invalid platform
        with pytest.raises(ValueError, match="Invalid platform"):
            secure.secure_analyze_duration(
                video_id="platform_test",
                video_features={'content_type': 'test', 'feature_vector': np.zeros(64)},
                video_frames=[],
                detected_hooks=[],
                target_platforms=['invalid_platform']
            )
            
    def test_adversarial_detection_enforcement(self):
        """Test adversarial detection in secure wrapper."""
        mock_intelligence = Mock()
        config = DurationSecurityConfig(require_authentication=False)
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        # Adversarial features
        with pytest.raises(ValueError, match="Adversarial input detected"):
            secure.secure_analyze_duration(
                video_id="adversarial_test",
                video_features={
                    'content_type': 'test',
                    'feature_vector': np.ones(64) * 1000  # Extreme values
                },
                video_frames=[],
                detected_hooks=[],
                target_platforms=['youtube']
            )
            
        assert secure.security_metrics['adversarial_attempts'] == 1
        
    def test_rate_limiting_enforcement(self):
        """Test rate limiting in secure wrapper."""
        mock_intelligence = Mock()
        mock_intelligence.analyze_video_duration.return_value = Mock(optimal_duration=180.0)
        
        config = DurationSecurityConfig(
            require_authentication=False,
            max_requests_per_minute=2
        )
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        # First two requests should succeed
        for i in range(2):
            secure.secure_analyze_duration(
                video_id=f"rate_test_{i}",
                video_features={'content_type': 'test', 'feature_vector': np.zeros(64)},
                video_frames=[],
                detected_hooks=[],
                target_platforms=['youtube']
            )
            
        # Third request should fail
        with pytest.raises(ValueError, match="Rate limit exceeded"):
            secure.secure_analyze_duration(
                video_id="rate_test_3",
                video_features={'content_type': 'test', 'feature_vector': np.zeros(64)},
                video_frames=[],
                detected_hooks=[],
                target_platforms=['youtube']
            )
            
        assert secure.security_metrics['rate_limit_hits'] == 1
        
    def test_string_sanitization(self):
        """Test string input sanitization."""
        mock_intelligence = Mock()
        config = DurationSecurityConfig(require_authentication=False)
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        # Test control character removal
        dirty_string = "test\x00\x01\x02content"
        clean_string = secure._sanitize_string(dirty_string)
        assert "\x00" not in clean_string
        assert "testcontent" == clean_string
        
        # Test length limiting
        long_string = "a" * 2000
        limited_string = secure._sanitize_string(long_string)
        assert len(limited_string) == 1000
        
    def test_feature_sanitization(self):
        """Test feature dictionary sanitization."""
        mock_intelligence = Mock()
        config = DurationSecurityConfig(require_authentication=False)
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        dirty_features = {
            'content_type': 'tutorial\x00\x01',
            'score!!!': 0.8,  # Invalid key characters
            'vector': np.array([1, 2, 3]),
            'complex_obj': {'nested': 'value'}  # Should be skipped
        }
        
        clean_features = secure._sanitize_features(dirty_features)
        
        assert 'content_type' in clean_features
        assert clean_features['content_type'] == 'tutorial'
        assert 'score' in clean_features  # Sanitized key
        assert 'vector' in clean_features
        assert 'complex_obj' not in clean_features  # Skipped
        
    def test_secure_ab_test_processing(self):
        """Test secure A/B test processing."""
        mock_intelligence = Mock()
        mock_intelligence.process_ab_test_results.return_value = {
            'winner': 'variant_1',
            'confidence': 0.95
        }
        
        config = DurationSecurityConfig(require_authentication=False)
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        # Valid test processing
        result = secure.secure_process_ab_test(
            test_id="test_12345678",
            variant_performances={
                'variant_1': {'completion_rate': 0.85, 'engagement_score': 0.9},
                'variant_2': {'completion_rate': 0.75, 'engagement_score': 0.8}
            }
        )
        
        assert result['winner'] == 'variant_1'
        
        # Invalid test ID format
        with pytest.raises(ValueError, match="Invalid test ID"):
            secure.secure_process_ab_test(
                test_id="invalid@test",
                variant_performances={}
            )
            
        # Invalid metric values
        with pytest.raises(ValueError, match="between 0 and 1"):
            secure.secure_process_ab_test(
                test_id="test_99999999",
                variant_performances={
                    'variant_1': {'completion_rate': 1.5}  # Invalid value
                }
            )
            
    def test_security_metrics(self):
        """Test security metrics tracking."""
        mock_intelligence = Mock()
        mock_intelligence.analyze_video_duration.return_value = Mock(optimal_duration=180.0)
        
        config = DurationSecurityConfig(require_authentication=False)
        secure = SecureDurationIntelligence(mock_intelligence, config)
        
        # Perform some operations
        secure.secure_analyze_duration(
            "test1",
            {'content_type': 'test', 'feature_vector': np.zeros(64)},
            [], [], ['youtube']
        )
        
        try:
            secure.secure_analyze_duration(
                "test2",
                {},  # Invalid
                [], [], ['youtube']
            )
        except:
            pass
            
        metrics = secure.get_security_metrics()
        
        assert metrics['total_requests'] == 2
        assert metrics['blocked_requests'] >= 0
        assert 'success_rate' in metrics
        assert 'adversarial_rate' in metrics
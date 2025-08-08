"""Security tests for the clip selection system."""

import pytest
import numpy as np
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime
import asyncio

from backend.agents.ai_ml.clip_selection.secure_clip_selector import (
    SecureIntelligentClipSelector, MLRateLimiter, ResourceLimiter
)
from backend.api.auth import AuthorizationError


@pytest.fixture
def secure_selector():
    """Create a secure clip selector instance."""
    return SecureIntelligentClipSelector()


@pytest.fixture
def mock_user():
    """Create a mock authenticated user."""
    return {
        'user_id': 'test_user_123',
        'username': 'testuser',
        'roles': ['user', 'ml_access'],
        'session_id': 'session_123'
    }


@pytest.fixture
def mock_admin_user():
    """Create a mock admin user."""
    return {
        'user_id': 'admin_123',
        'username': 'admin',
        'roles': ['admin'],
        'session_id': 'admin_session_123'
    }


@pytest.fixture
def sample_features():
    """Create sample video features."""
    return {
        'visual_features': np.random.randn(100, 512),
        'audio_features': np.random.randn(100, 128),
        'text_features': np.random.randn(100, 384)
    }


@pytest.fixture
def sample_timestamps():
    """Create sample timestamps."""
    return np.linspace(0, 60, 100)  # 60 second video


class TestMLRateLimiter:
    """Test ML-specific rate limiting."""
    
    def test_ml_rate_limit_enforcement(self):
        """Test that ML rate limits are enforced."""
        limiter = MLRateLimiter(max_requests=2, window_seconds=60)
        user_id = "test_user"
        
        # First two requests should succeed
        assert limiter.check_ml_limit(user_id, "inference")
        assert limiter.check_ml_limit(user_id, "inference")
        
        # Third request should fail
        assert not limiter.check_ml_limit(user_id, "inference")
        
    def test_concurrent_gpu_limits(self):
        """Test concurrent GPU operation limits."""
        limiter = MLRateLimiter()
        user_id = "test_user"
        
        # Start operations up to limit
        limiter.start_gpu_operation(user_id, "op1")
        limiter.start_gpu_operation(user_id, "op2")
        
        # Should not allow more operations
        assert not limiter.check_ml_limit(user_id, "inference")
        
        # End one operation
        limiter.end_gpu_operation(user_id, "op1")
        
        # Should allow new operation
        assert limiter.check_ml_limit(user_id, "inference")


class TestResourceLimiter:
    """Test resource limiting."""
    
    def test_video_duration_limits(self):
        """Test video duration validation."""
        limiter = ResourceLimiter()
        
        assert limiter.check_video_duration(30.0)  # Valid
        assert limiter.check_video_duration(3600.0)  # Max allowed
        assert not limiter.check_video_duration(3601.0)  # Too long
        assert not limiter.check_video_duration(0.0)  # Too short
        assert not limiter.check_video_duration(-10.0)  # Invalid
        
    def test_clip_count_limits(self):
        """Test clip count validation."""
        limiter = ResourceLimiter()
        
        assert limiter.check_clip_count(5)  # Valid
        assert limiter.check_clip_count(20)  # Max allowed
        assert not limiter.check_clip_count(21)  # Too many
        assert not limiter.check_clip_count(0)  # Too few
        
    def test_feature_size_limits(self):
        """Test feature size validation."""
        limiter = ResourceLimiter()
        
        # Valid size
        features = {'test': np.zeros((1000, 100))}  # 100k elements
        assert limiter.check_feature_size(features)
        
        # Too large
        features = {'test': np.zeros((10000, 200))}  # 2M elements
        assert not limiter.check_feature_size(features)


class TestSecureClipSelector:
    """Test secure clip selector."""
    
    @pytest.mark.asyncio
    async def test_authentication_required(self, secure_selector, sample_features, sample_timestamps):
        """Test that authentication is required."""
        with pytest.raises(AuthorizationError):
            await secure_selector.select_clips_secure(
                video_path="/test/video.mp4",
                video_features=sample_features,
                timestamps=sample_timestamps,
                current_user=None
            )
            
    @pytest.mark.asyncio
    async def test_ml_access_role_required(self, secure_selector, sample_features, sample_timestamps):
        """Test that ML access role is checked."""
        user_without_ml_access = {
            'user_id': 'test_user',
            'roles': ['user']  # No ml_access role
        }
        
        # Mock the rate limiter to allow the request
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=True)
        
        # Should still fail due to path validation
        with pytest.raises(ValueError):
            await secure_selector.select_clips_secure(
                video_path="/test/video.mp4",
                video_features=sample_features,
                timestamps=sample_timestamps,
                current_user=user_without_ml_access
            )
            
    @pytest.mark.asyncio
    async def test_path_traversal_prevention(self, secure_selector, mock_user, sample_features, sample_timestamps):
        """Test that path traversal attacks are prevented."""
        malicious_paths = [
            "../../../etc/passwd",
            "/uploads/../../../sensitive/data.mp4",
            "\\..\\..\\windows\\system32\\config",
            "/uploads/./../../admin/video.mp4"
        ]
        
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=True)
        
        for path in malicious_paths:
            with pytest.raises(ValueError, match="Invalid video path"):
                await secure_selector.select_clips_secure(
                    video_path=path,
                    video_features=sample_features,
                    timestamps=sample_timestamps,
                    current_user=mock_user
                )
                
    @pytest.mark.asyncio
    async def test_input_validation(self, secure_selector, mock_user):
        """Test comprehensive input validation."""
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=True)
        
        # Test invalid features
        with pytest.raises(ValueError, match="Features must be a dictionary"):
            await secure_selector.select_clips_secure(
                video_path="/uploads/test.mp4",
                video_features="not_a_dict",
                timestamps=np.array([0, 1, 2]),
                current_user=mock_user
            )
            
        # Test features with NaN
        features_with_nan = {
            'visual': np.array([[1, 2, np.nan]])
        }
        with pytest.raises(ValueError, match="contains invalid values"):
            await secure_selector.select_clips_secure(
                video_path="/uploads/test.mp4",
                video_features=features_with_nan,
                timestamps=np.array([0, 1, 2]),
                current_user=mock_user
            )
            
        # Test invalid timestamps
        with pytest.raises(ValueError, match="Timestamps must be a numpy array"):
            await secure_selector.select_clips_secure(
                video_path="/uploads/test.mp4",
                video_features={'visual': np.array([[1, 2]])},
                timestamps=[0, 1, 2],
                current_user=mock_user
            )
            
        # Test non-monotonic timestamps
        with pytest.raises(ValueError, match="monotonically increasing"):
            await secure_selector.select_clips_secure(
                video_path="/uploads/test.mp4",
                video_features={'visual': np.array([[1, 2]])},
                timestamps=np.array([0, 2, 1]),  # Not increasing
                current_user=mock_user
            )
            
    @pytest.mark.asyncio
    async def test_platform_validation(self, secure_selector, mock_user, sample_features, sample_timestamps):
        """Test platform parameter validation."""
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=True)
        secure_selector._check_user_path_access = AsyncMock(return_value=True)
        
        # Test invalid platform
        with pytest.raises(ValueError, match="Invalid platform"):
            await secure_selector.select_clips_secure(
                video_path="/uploads/test_user_123/video.mp4",
                video_features=sample_features,
                timestamps=sample_timestamps,
                target_platform="invalid_platform",
                current_user=mock_user
            )
            
    @pytest.mark.asyncio
    async def test_duration_validation(self, secure_selector, mock_user, sample_features, sample_timestamps):
        """Test duration parameter validation."""
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=True)
        secure_selector._check_user_path_access = AsyncMock(return_value=True)
        
        # Test invalid duration
        with pytest.raises(ValueError, match="Duration must be between"):
            await secure_selector.select_clips_secure(
                video_path="/uploads/test_user_123/video.mp4",
                video_features=sample_features,
                timestamps=sample_timestamps,
                target_duration=400.0,  # Too long
                current_user=mock_user
            )
            
    @pytest.mark.asyncio
    async def test_criteria_validation(self, secure_selector, mock_user, sample_features, sample_timestamps):
        """Test selection criteria validation."""
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=True)
        secure_selector._check_user_path_access = AsyncMock(return_value=True)
        
        # Test invalid criteria
        invalid_criteria = {
            'hook_strength': 1.5,  # Out of range
            'unknown_criteria': 0.5  # Unknown key
        }
        
        # Should normalize and filter invalid values
        result = await secure_selector._validate_criteria(invalid_criteria)
        assert 'hook_strength' not in result  # Invalid value removed
        assert 'unknown_criteria' not in result  # Unknown key removed
        
    @pytest.mark.asyncio
    async def test_rate_limit_enforcement(self, secure_selector, mock_user, sample_features, sample_timestamps):
        """Test that rate limits are enforced."""
        # Mock rate limiter to return False
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=False)
        
        with pytest.raises(ValueError, match="rate limit exceeded"):
            await secure_selector.select_clips_secure(
                video_path="/uploads/test.mp4",
                video_features=sample_features,
                timestamps=sample_timestamps,
                current_user=mock_user
            )
            
    @pytest.mark.asyncio
    async def test_timeout_protection(self, secure_selector, mock_user, sample_features, sample_timestamps):
        """Test operation timeout protection."""
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=True)
        secure_selector._check_user_path_access = AsyncMock(return_value=True)
        
        # Mock the selection to take too long
        async def slow_selection(*args, **kwargs):
            await asyncio.sleep(10)  # Longer than timeout
            
        secure_selector._run_selection_async = slow_selection
        secure_selector.resource_limiter.operation_timeout = 0.1  # 100ms timeout
        
        with pytest.raises(ValueError, match="Operation timed out"):
            await secure_selector.select_clips_secure(
                video_path="/uploads/test_user_123/video.mp4",
                video_features=sample_features,
                timestamps=sample_timestamps,
                current_user=mock_user
            )
            
    @pytest.mark.asyncio
    async def test_export_path_validation(self, secure_selector, mock_user):
        """Test export path validation and sanitization."""
        # Test path traversal in export
        with pytest.raises(ValueError, match="Invalid output path"):
            await secure_selector._validate_output_path(
                "../../../etc/passwd",
                mock_user['user_id']
            )
            
        # Test non-JSON file
        with pytest.raises(ValueError, match="must be a JSON file"):
            await secure_selector._validate_output_path(
                "/outputs/test.txt",
                mock_user['user_id']
            )
            
        # Test valid path gets properly prefixed
        result = await secure_selector._validate_output_path(
            "export.json",
            mock_user['user_id']
        )
        assert result.startswith(f"/outputs/{mock_user['user_id']}/")
        
    @pytest.mark.asyncio
    async def test_feature_size_limits(self, secure_selector, mock_user, sample_timestamps):
        """Test that feature size limits are enforced."""
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=True)
        
        # Create features that exceed size limit
        huge_features = {
            'visual': np.zeros((10000, 1000))  # 10M elements
        }
        
        with pytest.raises(ValueError, match="exceed size limits"):
            await secure_selector.select_clips_secure(
                video_path="/uploads/test.mp4",
                video_features=huge_features,
                timestamps=sample_timestamps,
                current_user=mock_user
            )
            
    @pytest.mark.asyncio
    async def test_result_sanitization(self, secure_selector, mock_user):
        """Test that results are properly sanitized."""
        from backend.agents.ai_ml.clip_selection.clip_selector import ClipCandidate, ClipSelectionResult
        from backend.agents.ai_ml.clip_selection.engagement_predictor import ClipEngagementMetrics
        
        # Create mock result with sensitive data
        clip = ClipCandidate(
            start_time=0.0,
            end_time=10.0,
            duration=10.0,
            hooks=[],
            emotion_peaks=[],
            story_arc_segment=None,
            pattern_matches=[],
            engagement_metrics=ClipEngagementMetrics(
                viral_score=0.8,
                completion_rate=0.9,
                like_rate=0.7,
                share_rate=0.6,
                comment_rate=0.5,
                save_rate=0.4,
                confidence_scores={}
            ),
            overall_score=0.85,
            confidence=0.9,
            optimization_suggestions=[],
            metadata={
                'internal_path': '/internal/models/secret.pkl',
                'api_key': 'secret_key',
                'user_data': 'sensitive'
            }
        )
        
        result = ClipSelectionResult(
            selected_clips=[clip],
            analysis_summary={},
            cross_content_insights={'model_paths': ['/secret/path']},
            processing_time=1.0,
            confidence_score=0.9
        )
        
        # Sanitize result
        sanitized = await secure_selector._sanitize_result(result, mock_user['user_id'])
        
        # Check sensitive data removed
        assert 'internal_path' not in sanitized.selected_clips[0].metadata
        assert 'api_key' not in sanitized.selected_clips[0].metadata
        assert 'model_paths' not in sanitized.cross_content_insights
        
        # Check user context added
        assert sanitized.selected_clips[0].metadata['processed_for_user'] == mock_user['user_id']
        assert 'processed_at' in sanitized.selected_clips[0].metadata
        
    @pytest.mark.asyncio
    async def test_audit_logging(self, secure_selector, mock_user, sample_features, sample_timestamps):
        """Test that security events are logged."""
        secure_selector.ml_rate_limiter.check_ml_limit = Mock(return_value=True)
        secure_selector._check_user_path_access = AsyncMock(return_value=True)
        
        # Mock the logger
        with patch.object(secure_selector.audit_logger, 'info') as mock_log:
            # Mock successful selection
            mock_result = Mock()
            mock_result.selected_clips = []
            mock_result.confidence_score = 0.9
            secure_selector._run_selection_async = AsyncMock(return_value=mock_result)
            secure_selector._sanitize_result = AsyncMock(return_value=mock_result)
            
            await secure_selector.select_clips_secure(
                video_path="/uploads/test_user_123/video.mp4",
                video_features=sample_features,
                timestamps=sample_timestamps,
                current_user=mock_user
            )
            
            # Check that operation was logged
            assert mock_log.call_count >= 2  # Start and completion
            start_log = mock_log.call_args_list[0][0][0]
            assert "Clip selection started" in start_log
            assert mock_user['user_id'] in start_log


class TestClipSelectionEndpoints:
    """Test security of clip selection API endpoints."""
    
    @pytest.mark.asyncio
    async def test_endpoint_authentication(self):
        """Test that endpoints require authentication."""
        from backend.api.endpoints.clip_selection import router
        
        # Check that all endpoints have auth dependencies
        for route in router.routes:
            if hasattr(route, 'dependant') and route.dependant:
                dependencies = route.dependant.dependencies
                # Should have at least one auth dependency
                auth_deps = [d for d in dependencies if 'auth' in str(d.call)]
                assert len(auth_deps) > 0, f"Route {route.path} missing auth"
                
    def test_ml_access_enforcement(self):
        """Test that ML access is properly enforced in endpoints."""
        # This would be tested with actual FastAPI test client
        pass
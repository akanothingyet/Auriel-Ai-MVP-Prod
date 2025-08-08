"""
Comprehensive Security Tests for Learning-Based Batch Processing
===============================================================

Tests all security controls, authentication, authorization, input validation,
encryption, logging, and monitoring for the batch processing system.
"""

import pytest
import asyncio
import tempfile
import os
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
import uuid

from backend.agents.ai_ml.batch_processing.batch_processor import IntelligentBatchProcessor
from backend.agents.ai_ml.batch_processing.security.batch_security_manager import (
    BatchSecurityManager, SecurityContext, BatchSecurityPolicy, SecurityViolation
)

class TestBatchProcessingSecurity:
    """Comprehensive security tests for batch processing system"""
    
    @pytest.fixture
    async def security_manager(self):
        """Create a test security manager"""
        policy = BatchSecurityPolicy(
            max_videos_per_batch=10,
            max_batch_size_gb=1.0,
            max_concurrent_batches=2,
            rate_limit_per_hour=20
        )
        manager = BatchSecurityManager(policy)
        yield manager
        await manager.cleanup()
        
    @pytest.fixture
    async def batch_processor(self):
        """Create a test batch processor with security enabled"""
        policy = BatchSecurityPolicy(
            max_videos_per_batch=5,
            max_batch_size_gb=0.5,
            rate_limit_per_hour=10
        )
        processor = IntelligentBatchProcessor(
            max_parallel_jobs=2,
            security_policy=policy,
            enable_security=True
        )
        yield processor
        await processor.cleanup()
        
    @pytest.fixture
    def valid_credentials(self):
        """Valid user credentials for testing"""
        return {
            'username': 'test_user',
            'password': 'secure_password_123',
            'api_key': 'test_api_key_12345'
        }
        
    @pytest.fixture
    def security_context(self):
        """Valid security context for testing"""
        return SecurityContext(
            user_id='test_user_123',
            session_id=str(uuid.uuid4()),
            permissions={'batch_submit_batch', 'batch_cancel_batch', 'batch_get_status'},
            resource_quotas={'max_videos_per_hour': 50},
            security_level='standard'
        )
        
    @pytest.fixture
    def test_video_paths(self):
        """Create temporary test video files"""
        test_files = []
        for i in range(3):
            with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as f:
                f.write(b'fake video content for testing')
                test_files.append(f.name)
        
        yield test_files
        
        # Cleanup
        for file_path in test_files:
            try:
                os.unlink(file_path)
            except:
                pass
                
    # Authentication Tests
    @pytest.mark.asyncio
    async def test_authentication_success(self, security_manager, valid_credentials):
        """Test successful authentication"""
        with patch.object(security_manager.pattern_auth, 'authenticate_user') as mock_auth:
            mock_auth.return_value = {
                'authenticated': True,
                'user_id': 'test_user_123',
                'permissions': ['batch_submit_batch'],
                'quotas': {'max_videos_per_hour': 50},
                'security_level': 'standard'
            }
            
            success, context = await security_manager.authenticate_batch_request(
                valid_credentials,
                {'operation': 'submit_batch'}
            )
            
            assert success is True
            assert context is not None
            assert context.user_id == 'test_user_123'
            assert 'batch_submit_batch' in context.permissions
            
    @pytest.mark.asyncio
    async def test_authentication_failure(self, security_manager):
        """Test authentication failure"""
        invalid_credentials = {
            'username': 'invalid_user',
            'password': 'wrong_password'
        }
        
        with patch.object(security_manager.pattern_auth, 'authenticate_user') as mock_auth:
            mock_auth.return_value = {
                'authenticated': False,
                'reason': 'Invalid credentials'
            }
            
            success, context = await security_manager.authenticate_batch_request(
                invalid_credentials,
                {'operation': 'submit_batch'}
            )
            
            assert success is False
            assert context is None
            assert security_manager.security_metrics['failed_authentications'] > 0
            
    @pytest.mark.asyncio
    async def test_authentication_invalid_input(self, security_manager):
        """Test authentication with invalid input format"""
        invalid_credentials = {
            'username': {'nested': 'invalid'},  # Invalid nested structure
            'password': 'test'
        }
        
        success, context = await security_manager.authenticate_batch_request(
            invalid_credentials,
            {'operation': 'submit_batch'}
        )
        
        assert success is False
        assert context is None
        
    # Authorization Tests
    @pytest.mark.asyncio
    async def test_authorization_success(self, security_manager, security_context):
        """Test successful authorization"""
        success, details = await security_manager.authorize_batch_operation(
            security_context,
            'submit_batch',
            ['video1.mp4', 'video2.mp4']
        )
        
        assert success is True
        assert details['authorized'] is True
        
    @pytest.mark.asyncio
    async def test_authorization_missing_permission(self, security_manager):
        """Test authorization failure due to missing permissions"""
        limited_context = SecurityContext(
            user_id='limited_user',
            session_id=str(uuid.uuid4()),
            permissions={'batch_get_status'},  # Missing submit_batch permission
            security_level='standard'
        )
        
        success, details = await security_manager.authorize_batch_operation(
            limited_context,
            'submit_batch',
            ['video1.mp4']
        )
        
        assert success is False
        assert 'Missing permission' in details['reason']
        
    @pytest.mark.asyncio
    async def test_authorization_quota_exceeded(self, security_manager):
        """Test authorization failure due to quota exceeded"""
        # Create multiple active batches to exceed quota
        security_manager.active_batches = {
            f'batch_{i}': {'user_id': 'test_user_123'} 
            for i in range(5)  # Exceeds max_concurrent_batches=2
        }
        
        context = SecurityContext(
            user_id='test_user_123',
            session_id=str(uuid.uuid4()),
            permissions={'batch_submit_batch'},
            security_level='standard'
        )
        
        success, details = await security_manager.authorize_batch_operation(
            context,
            'submit_batch',
            ['video1.mp4']
        )
        
        assert success is False
        assert 'concurrent batches' in details['reason']
        
    @pytest.mark.asyncio
    async def test_rate_limiting(self, security_manager, security_context):
        """Test rate limiting functionality"""
        # Mock rate limiter to return False (rate limit exceeded)
        with patch.object(security_manager.rate_limiter, 'allow_request') as mock_limiter:
            mock_limiter.return_value = False
            
            success, details = await security_manager.authorize_batch_operation(
                security_context,
                'submit_batch',
                ['video1.mp4']
            )
            
            assert success is False
            assert 'Rate limit exceeded' in details['reason']
            
    # Input Validation Tests
    @pytest.mark.asyncio
    async def test_input_validation_success(self, security_manager, security_context, test_video_paths):
        """Test successful input validation"""
        batch_data = {
            'video_paths': test_video_paths,
            'platform_target': 'youtube',
            'optimization_profile': 'balanced'
        }
        
        with patch.object(security_manager, '_validate_video_path') as mock_validate:
            mock_validate.return_value = {
                'is_valid': True,
                'errors': [],
                'sanitized_path': test_video_paths[0]
            }
            
            is_valid, report = await security_manager.validate_batch_input(
                security_context,
                batch_data
            )
            
            assert is_valid is True
            assert len(report['errors']) == 0
            assert 'sanitized_data' in report
            
    @pytest.mark.asyncio
    async def test_input_validation_invalid_batch_size(self, security_manager, security_context):
        """Test validation failure for oversized batch"""
        large_batch = {
            'video_paths': [f'video_{i}.mp4' for i in range(20)],  # Exceeds limit of 10
            'platform_target': 'youtube',
            'optimization_profile': 'balanced'
        }
        
        is_valid, report = await security_manager.validate_batch_input(
            security_context,
            large_batch
        )
        
        assert is_valid is False
        assert any('exceeds limit' in error for error in report['errors'])
        
    @pytest.mark.asyncio
    async def test_input_validation_invalid_platform(self, security_manager, security_context, test_video_paths):
        """Test validation failure for invalid platform"""
        batch_data = {
            'video_paths': test_video_paths,
            'platform_target': 'invalid_platform_with_very_long_name_that_exceeds_limit',
            'optimization_profile': 'balanced'
        }
        
        is_valid, report = await security_manager.validate_batch_input(
            security_context,
            batch_data
        )
        
        assert is_valid is False
        assert any('Invalid platform_target' in error for error in report['errors'])
        
    @pytest.mark.asyncio
    async def test_adversarial_detection(self, security_manager, security_context, test_video_paths):
        """Test adversarial input detection"""
        batch_data = {
            'video_paths': test_video_paths,
            'platform_target': 'youtube',
            'optimization_profile': 'balanced',
            'metadata': {'malicious': 'payload'}  # This would trigger adversarial detection
        }
        
        with patch.object(security_manager.adversarial_detector, 'validate_input') as mock_detector:
            mock_detector.return_value = (False, {
                'confidence': 0.3,
                'detected_attacks': ['pattern_injection']
            })
            
            is_valid, report = await security_manager.validate_batch_input(
                security_context,
                batch_data
            )
            
            assert is_valid is False
            assert any('Adversarial pattern detected' in error for error in report['errors'])
            assert report['security_score'] < 1.0
            
    # Video Path Validation Tests
    @pytest.mark.asyncio
    async def test_video_path_validation_success(self, security_manager, security_context):
        """Test successful video path validation"""
        # Create a temporary video file
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as f:
            f.write(b'test video content')
            test_path = f.name
            
        try:
            with patch.object(security_manager.secure_video_handler, 'validate_video_file') as mock_validate:
                mock_validate.return_value = {'is_valid': True, 'errors': []}
                
                result = await security_manager._validate_video_path(test_path, security_context)
                
                assert result['is_valid'] is True
                assert len(result['errors']) == 0
                assert 'sanitized_path' in result
        finally:
            os.unlink(test_path)
            
    @pytest.mark.asyncio
    async def test_video_path_validation_invalid_format(self, security_manager, security_context):
        """Test video path validation with invalid format"""
        invalid_path = '/path/to/file.txt'  # Invalid video format
        
        result = await security_manager._validate_video_path(invalid_path, security_context)
        
        assert result['is_valid'] is False
        assert any('Unsupported video format' in error for error in result['errors'])
        
    @pytest.mark.asyncio
    async def test_video_path_validation_file_not_found(self, security_manager, security_context):
        """Test video path validation with non-existent file"""
        nonexistent_path = '/path/to/nonexistent/file.mp4'
        
        result = await security_manager._validate_video_path(nonexistent_path, security_context)
        
        assert result['is_valid'] is False
        assert any('File not found' in error for error in result['errors'])
        
    # Data Encryption Tests
    @pytest.mark.asyncio
    async def test_data_encryption(self, security_manager, security_context):
        """Test batch data encryption"""
        batch_data = {
            'video_paths': ['video1.mp4', 'video2.mp4'],
            'platform_target': 'youtube',
            'metadata': {'sensitive': 'data'}
        }
        
        with patch.object(security_manager.pattern_encryption, 'encrypt_batch_data') as mock_encrypt:
            mock_encrypt.return_value = {
                'encrypted_data': 'encrypted_payload',
                'encryption_key_id': 'key_123'
            }
            
            secured_data = await security_manager.secure_batch_data(
                security_context,
                batch_data
            )
            
            assert '_security' in secured_data
            assert secured_data['_security']['encrypted'] is True
            assert secured_data['_security']['user_id'] == security_context.user_id
            
    # Monitoring Tests
    @pytest.mark.asyncio
    async def test_batch_execution_monitoring(self, security_manager, security_context):
        """Test batch execution monitoring"""
        batch_id = str(uuid.uuid4())
        execution_data = {
            'status': 'processing',
            'cpu_usage': 50,
            'memory_usage': 60,
            'gpu_usage': 70
        }
        
        await security_manager.monitor_batch_execution(
            batch_id,
            security_context,
            execution_data
        )
        
        assert batch_id in security_manager.active_batches
        assert security_manager.active_batches[batch_id]['user_id'] == security_context.user_id
        
    @pytest.mark.asyncio
    async def test_resource_abuse_detection(self, security_manager, security_context):
        """Test detection of resource abuse"""
        batch_id = str(uuid.uuid4())
        execution_data = {
            'status': 'processing',
            'cpu_usage': 95,  # High CPU usage
            'memory_usage': 95,  # High memory usage
            'gpu_usage': 98  # High GPU usage
        }
        
        await security_manager.monitor_batch_execution(
            batch_id,
            security_context,
            execution_data
        )
        
        # Check if violation was recorded
        resource_violations = [
            v for v in security_manager.security_violations
            if v.violation_type == 'resource_abuse'
        ]
        assert len(resource_violations) > 0
        
    # Integrated Security Tests
    @pytest.mark.asyncio
    async def test_end_to_end_secure_batch_submission(self, batch_processor, test_video_paths, valid_credentials):
        """Test complete secure batch submission flow"""
        with patch.object(batch_processor.security_manager.pattern_auth, 'authenticate_user') as mock_auth:
            mock_auth.return_value = {
                'authenticated': True,
                'user_id': 'test_user_123',
                'permissions': ['batch_submit_batch'],
                'quotas': {'max_videos_per_hour': 50},
                'security_level': 'standard'
            }
            
            with patch.object(batch_processor.security_manager, '_validate_video_path') as mock_validate:
                mock_validate.return_value = {
                    'is_valid': True,
                    'errors': [],
                    'sanitized_path': test_video_paths[0]
                }
                
                batch_id = await batch_processor.submit_batch(
                    video_paths=test_video_paths,
                    platform_target='youtube',
                    optimization_profile='balanced',
                    user_credentials=valid_credentials
                )
                
                assert batch_id is not None
                assert batch_id in batch_processor.active_jobs
                
    @pytest.mark.asyncio
    async def test_batch_submission_authentication_failure(self, batch_processor, test_video_paths):
        """Test batch submission with authentication failure"""
        invalid_credentials = {
            'username': 'invalid_user',
            'password': 'wrong_password'
        }
        
        with patch.object(batch_processor.security_manager.pattern_auth, 'authenticate_user') as mock_auth:
            mock_auth.return_value = {
                'authenticated': False,
                'reason': 'Invalid credentials'
            }
            
            with pytest.raises(PermissionError, match="Authentication failed"):
                await batch_processor.submit_batch(
                    video_paths=test_video_paths,
                    user_credentials=invalid_credentials
                )
                
    @pytest.mark.asyncio
    async def test_batch_submission_authorization_failure(self, batch_processor, test_video_paths):
        """Test batch submission with authorization failure"""
        limited_credentials = {
            'username': 'limited_user',
            'password': 'password'
        }
        
        with patch.object(batch_processor.security_manager.pattern_auth, 'authenticate_user') as mock_auth:
            mock_auth.return_value = {
                'authenticated': True,
                'user_id': 'limited_user',
                'permissions': ['batch_get_status'],  # Missing submit permission
                'quotas': {},
                'security_level': 'standard'
            }
            
            with pytest.raises(PermissionError, match="Authorization failed"):
                await batch_processor.submit_batch(
                    video_paths=test_video_paths,
                    user_credentials=limited_credentials
                )
                
    @pytest.mark.asyncio
    async def test_batch_submission_validation_failure(self, batch_processor):
        """Test batch submission with input validation failure"""
        valid_credentials = {
            'username': 'test_user',
            'password': 'password'
        }
        
        invalid_video_paths = ['/nonexistent/file.mp4']
        
        with patch.object(batch_processor.security_manager.pattern_auth, 'authenticate_user') as mock_auth:
            mock_auth.return_value = {
                'authenticated': True,
                'user_id': 'test_user',
                'permissions': ['batch_submit_batch'],
                'quotas': {},
                'security_level': 'standard'
            }
            
            with pytest.raises(ValueError, match="Input validation failed"):
                await batch_processor.submit_batch(
                    video_paths=invalid_video_paths,
                    user_credentials=valid_credentials
                )
                
    # Security Metrics Tests
    @pytest.mark.asyncio
    async def test_security_metrics_collection(self, security_manager, security_context):
        """Test security metrics are properly collected"""
        # Perform various operations to generate metrics
        await security_manager.validate_batch_input(
            security_context,
            {'video_paths': [], 'platform_target': 'youtube', 'optimization_profile': 'balanced'}
        )
        
        metrics = await security_manager.get_security_metrics()
        
        assert 'total_validations' in metrics
        assert 'blocked_requests' in metrics
        assert 'violations_detected' in metrics
        assert 'active_contexts' in metrics
        assert metrics['total_validations'] > 0
        
    # Security Context Validation Tests
    def test_security_context_validation_success(self, security_manager):
        """Test successful security context validation"""
        context = SecurityContext(
            user_id='test_user',
            session_id=str(uuid.uuid4()),
            permissions={'batch_submit_batch'},
            security_level='standard'
        )
        
        # Add to active contexts
        security_manager.active_contexts[context.session_id] = context
        
        is_valid = security_manager._validate_security_context(context)
        assert is_valid is True
        
    def test_security_context_validation_expired(self, security_manager):
        """Test security context validation with expired context"""
        context = SecurityContext(
            user_id='test_user',
            session_id=str(uuid.uuid4()),
            permissions={'batch_submit_batch'},
            security_level='standard',
            last_validated=datetime.now() - timedelta(days=2)  # Expired
        )
        
        # Add to active contexts
        security_manager.active_contexts[context.session_id] = context
        
        is_valid = security_manager._validate_security_context(context)
        assert is_valid is False
        
    # Security Violation Tests
    def test_security_violation_recording(self, security_manager):
        """Test security violation recording"""
        initial_count = len(security_manager.security_violations)
        
        security_manager._record_violation(
            'test_violation',
            'high',
            'Test violation description',
            {'user_id': 'test_user', 'context': 'test'}
        )
        
        assert len(security_manager.security_violations) == initial_count + 1
        assert security_manager.security_metrics['violations_detected'] > 0
        
        # Check quarantine for high severity
        violation = security_manager.security_violations[-1]
        assert violation.severity == 'high'
        
    def test_quarantine_on_critical_violation(self, security_manager):
        """Test automatic quarantine on critical violations"""
        security_manager._record_violation(
            'critical_violation',
            'critical',
            'Critical security violation',
            {'user_id': 'malicious_user'}
        )
        
        assert 'malicious_user' in security_manager.quarantined_items
        
    # Cleanup Tests
    @pytest.mark.asyncio
    async def test_security_manager_cleanup(self, security_manager):
        """Test security manager cleanup"""
        # Add some test data
        security_manager.active_contexts['test'] = SecurityContext(
            user_id='test',
            session_id='test',
            permissions=set(),
            security_level='standard'
        )
        
        await security_manager.cleanup()
        
        # Verify cleanup completed
        assert not security_manager._security_monitoring_active
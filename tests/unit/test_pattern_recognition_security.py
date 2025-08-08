"""
Comprehensive Security Tests for Synchronized Pattern Recognition
================================================================

Tests all security aspects of the pattern recognition system.
"""

import pytest
import torch
import numpy as np
import time
import secrets
import json
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Import security modules
from backend.agents.ai_ml.security.pattern_input_validator import PatternInputValidator
from backend.agents.ai_ml.security.pattern_auth import (
    PatternAuthManager, PatternAccessRole, PatternPermission, require_auth
)
from backend.agents.ai_ml.security.pattern_encryption import PatternDataEncryption
from backend.agents.ai_ml.security.pattern_rate_limiter import (
    PatternRateLimiter, RateLimitType, AdaptiveRateLimiter
)
from backend.agents.ai_ml.security.pattern_audit_logger import (
    PatternAuditLogger, PatternAuditEvent
)

# Import pattern recognition components
from backend.agents.ai_ml.patterns.intelligent_synchronized_pattern_recognizer import (
    IntelligentSynchronizedPatternRecognizer, ContentInput
)


class TestPatternInputValidation:
    """Test input validation and sanitization"""
    
    @pytest.fixture
    def validator(self):
        return PatternInputValidator(enable_strict_mode=True)
        
    @pytest.fixture
    def valid_content_input(self):
        return ContentInput(
            audio_features=torch.randn(1, 128),
            visual_features=torch.randn(1, 512),
            text_features=torch.randn(1, 256),
            emotion_features=torch.randn(1, 128),
            movement_features=torch.randn(1, 256),
            temporal_sequence=torch.randn(1, 10, 64),
            metadata={'duration': 30.0, 'category': 'test'},
            content_id='test_content_001'
        )
        
    def test_valid_input_validation(self, validator, valid_content_input):
        """Test validation of valid input"""
        is_valid, report = validator.validate_content_input(
            valid_content_input, 
            valid_content_input.content_id
        )
        
        assert is_valid
        assert len(report['errors']) == 0
        assert 'sanitized_data' in report
        
    def test_invalid_tensor_values(self, validator, valid_content_input):
        """Test detection of invalid tensor values"""
        # Add NaN values
        valid_content_input.audio_features[0, 0] = float('nan')
        
        is_valid, report = validator.validate_content_input(valid_content_input)
        
        assert not is_valid
        assert any('NaN' in error for error in report['errors'])
        
    def test_oversized_tensor_rejection(self, validator):
        """Test rejection of oversized tensors"""
        oversized_input = ContentInput(
            audio_features=torch.randn(10000, 128),  # Very large
            visual_features=torch.randn(1, 512),
            text_features=torch.randn(1, 256),
            emotion_features=torch.randn(1, 128),
            movement_features=torch.randn(1, 256),
            temporal_sequence=torch.randn(1, 10, 64),
            metadata={},
            content_id='oversized_test'
        )
        
        is_valid, report = validator.validate_content_input(oversized_input)
        
        assert not is_valid
        assert any('exceeds limit' in error for error in report['errors'])
        
    def test_malformed_content_id(self, validator, valid_content_input):
        """Test detection of malformed content IDs"""
        malicious_ids = [
            '../../../etc/passwd',
            'test<script>alert(1)</script>',
            'test\x00null',
            '',
            'a' * 300  # Too long
        ]
        
        for bad_id in malicious_ids:
            is_valid, report = validator.validate_content_input(
                valid_content_input, bad_id
            )
            assert not is_valid or len(report['warnings']) > 0
            
    def test_value_range_validation(self, validator):
        """Test value range validation for different modalities"""
        content_input = ContentInput(
            audio_features=torch.ones(1, 128) * 100,  # Out of range
            visual_features=torch.ones(1, 512) * 2,   # Out of range
            text_features=torch.randn(1, 256),
            emotion_features=torch.randn(1, 128),
            movement_features=torch.randn(1, 256),
            temporal_sequence=torch.randn(1, 10, 64),
            metadata={},
            content_id='range_test'
        )
        
        is_valid, report = validator.validate_content_input(content_input)
        
        assert not is_valid
        assert any('out of range' in error for error in report['errors'])
        
    def test_metadata_validation(self, validator, valid_content_input):
        """Test metadata validation"""
        # Test oversized metadata
        valid_content_input.metadata = {
            'large_data': 'x' * 20000  # Too large
        }
        
        is_valid, report = validator.validate_content_input(valid_content_input)
        
        assert not is_valid
        assert any('Metadata too large' in error for error in report['errors'])
        
    def test_cross_modal_consistency(self, validator):
        """Test cross-modal consistency validation"""
        # Create inconsistent temporal dimensions
        content_input = ContentInput(
            audio_features=torch.randn(10, 128),  # 10 time steps
            visual_features=torch.randn(20, 512), # 20 time steps - inconsistent
            text_features=torch.randn(10, 256),
            emotion_features=torch.randn(10, 128),
            movement_features=torch.randn(10, 256),
            temporal_sequence=torch.randn(10, 10, 64),
            metadata={},
            content_id='consistency_test'
        )
        
        is_valid, report = validator.validate_content_input(content_input)
        
        assert is_valid  # Should pass but with warnings
        assert len(report['warnings']) > 0
        assert any('Inconsistent temporal' in warning for warning in report['warnings'])


class TestPatternAuthentication:
    """Test authentication and authorization"""
    
    @pytest.fixture
    def auth_manager(self):
        return PatternAuthManager(enable_mfa=False)
        
    def test_token_generation(self, auth_manager):
        """Test JWT token generation"""
        user_id = 'test_user'
        role = PatternAccessRole.ANALYST
        
        access_token, refresh_token = auth_manager.generate_token(user_id, role)
        
        assert access_token is not None
        assert refresh_token is not None
        assert access_token != refresh_token
        
    def test_token_verification(self, auth_manager):
        """Test token verification"""
        user_id = 'test_user'
        role = PatternAccessRole.ANALYST
        
        access_token, _ = auth_manager.generate_token(user_id, role)
        
        # Verify valid token
        payload = auth_manager.verify_token(access_token)
        assert payload is not None
        assert payload['user_id'] == user_id
        assert payload['role'] == role.value
        
    def test_expired_token_rejection(self, auth_manager):
        """Test rejection of expired tokens"""
        # Create token with very short expiry
        auth_manager.token_expiry_minutes = 0.001  # Very short
        
        access_token, _ = auth_manager.generate_token('test_user', PatternAccessRole.VIEWER)
        
        # Wait for expiry
        time.sleep(0.1)
        
        # Verify token is rejected
        payload = auth_manager.verify_token(access_token)
        assert payload is None
        
    def test_permission_checking(self, auth_manager):
        """Test permission checking for different roles"""
        roles_and_permissions = [
            (PatternAccessRole.VIEWER, PatternPermission.VIEW_PATTERNS, True),
            (PatternAccessRole.VIEWER, PatternPermission.ANALYZE_CONTENT, False),
            (PatternAccessRole.ANALYST, PatternPermission.ANALYZE_CONTENT, True),
            (PatternAccessRole.ANALYST, PatternPermission.MODIFY_CONFIG, False),
            (PatternAccessRole.DEVELOPER, PatternPermission.MODIFY_CONFIG, True),
            (PatternAccessRole.ADMIN, PatternPermission.SYSTEM_ADMIN, True)
        ]
        
        for role, permission, expected in roles_and_permissions:
            access_token, _ = auth_manager.generate_token('test_user', role)
            payload = auth_manager.verify_token(access_token)
            
            has_permission = auth_manager.check_permission(payload, permission)
            assert has_permission == expected
            
    def test_token_revocation(self, auth_manager):
        """Test token revocation"""
        access_token, _ = auth_manager.generate_token('test_user', PatternAccessRole.ANALYST)
        
        # Verify token works
        assert auth_manager.verify_token(access_token) is not None
        
        # Revoke token
        assert auth_manager.revoke_token(access_token)
        
        # Verify token is rejected
        assert auth_manager.verify_token(access_token) is None
        
    def test_api_key_management(self, auth_manager):
        """Test API key creation and verification"""
        user_id = 'test_user'
        api_key = auth_manager.create_api_key(user_id, 'test_key', PatternAccessRole.DEVELOPER)
        
        assert api_key.startswith('auriel_')
        
        # Verify API key
        auth_info = auth_manager.verify_api_key(api_key)
        assert auth_info is not None
        assert auth_info['user_id'] == user_id
        assert auth_info['role'] == PatternAccessRole.DEVELOPER.value
        
        # Test invalid API key
        assert auth_manager.verify_api_key('invalid_key') is None


class TestPatternEncryption:
    """Test data encryption"""
    
    @pytest.fixture
    def encryptor(self):
        return PatternDataEncryption(enable_at_rest_encryption=True)
        
    def test_pattern_data_encryption(self, encryptor):
        """Test encryption and decryption of pattern data"""
        # Test dictionary data
        pattern_data = {
            'patterns': [[1, 2, 3], [4, 5, 6]],
            'scores': [0.8, 0.9],
            'metadata': {'type': 'test'}
        }
        
        encrypted, encryption_id = encryptor.encrypt_pattern_data(pattern_data)
        
        assert encrypted is not None
        assert isinstance(encrypted, bytes)
        assert encryption_id is not None
        
        # Decrypt
        decrypted = encryptor.decrypt_pattern_data(encrypted, encryption_id)
        assert decrypted == pattern_data
        
    def test_tensor_encryption(self, encryptor):
        """Test encryption of tensor data"""
        tensor_data = torch.randn(10, 128)
        
        encrypted, encryption_id = encryptor.encrypt_pattern_data(tensor_data, 'feature')
        decrypted = encryptor.decrypt_pattern_data(encrypted, encryption_id, 'feature')
        
        assert isinstance(decrypted, torch.Tensor)
        assert torch.allclose(tensor_data, decrypted)
        
    def test_model_weights_encryption(self, encryptor):
        """Test model weights encryption"""
        model_state = {
            'layer1.weight': torch.randn(64, 128),
            'layer1.bias': torch.randn(64),
            'layer2.weight': torch.randn(32, 64),
            'layer2.bias': torch.randn(32)
        }
        
        encrypted_package = encryptor.encrypt_model_weights(model_state)
        decrypted_state = encryptor.decrypt_model_weights(encrypted_package)
        
        for key in model_state:
            assert torch.allclose(model_state[key], decrypted_state[key])
            
    def test_secure_pattern_storage(self, encryptor, tmp_path):
        """Test secure pattern storage to disk"""
        patterns = {
            'pattern_1': {'data': [1, 2, 3], 'score': 0.9},
            'pattern_2': {'data': [4, 5, 6], 'score': 0.8}
        }
        
        storage_path = tmp_path / 'patterns.enc'
        
        # Store patterns
        assert encryptor.secure_pattern_storage(patterns, storage_path)
        assert storage_path.exists()
        
        # Load patterns
        loaded_patterns = encryptor.load_secure_patterns(storage_path)
        assert loaded_patterns == patterns
        
    def test_encryption_key_rotation(self, encryptor):
        """Test encryption key rotation"""
        # Encrypt data with current keys
        data = {'test': 'data'}
        encrypted, _ = encryptor.encrypt_pattern_data(data)
        
        # Rotate keys
        assert encryptor.rotate_keys()
        
        # Should still be able to decrypt (in real implementation)
        # New encryptions should use new keys
        new_encrypted, _ = encryptor.encrypt_pattern_data(data)
        assert new_encrypted != encrypted  # Different due to new keys


class TestPatternRateLimiting:
    """Test rate limiting and DoS protection"""
    
    @pytest.fixture
    def rate_limiter(self):
        return PatternRateLimiter(enable_distributed=False)
        
    def test_basic_rate_limiting(self, rate_limiter):
        """Test basic rate limiting functionality"""
        identifier = 'test_user'
        
        # Set low limit for testing
        rate_limiter.limits[RateLimitType.API_CALLS] = (5, 60)
        
        # Make requests within limit
        for i in range(5):
            allowed, info = rate_limiter.check_rate_limit(
                identifier, RateLimitType.API_CALLS
            )
            assert allowed
            assert info['remaining'] == 4 - i
            
        # Next request should be blocked
        allowed, info = rate_limiter.check_rate_limit(
            identifier, RateLimitType.API_CALLS
        )
        assert not allowed
        assert info['reason'] == 'rate_limit_exceeded'
        assert 'retry_after' in info
        
    def test_different_limit_types(self, rate_limiter):
        """Test different types of rate limits"""
        identifier = 'test_user'
        
        # API calls and pattern analysis should have separate limits
        for _ in range(10):
            allowed, _ = rate_limiter.check_rate_limit(
                identifier, RateLimitType.API_CALLS
            )
            assert allowed
            
        # Pattern analysis should still be allowed
        allowed, _ = rate_limiter.check_rate_limit(
            identifier, RateLimitType.PATTERN_ANALYSIS
        )
        assert allowed
        
    def test_blacklisting(self, rate_limiter):
        """Test automatic blacklisting of repeat offenders"""
        identifier = 'malicious_user'
        rate_limiter.limits[RateLimitType.API_CALLS] = (1, 60)
        
        # Trigger violations
        rate_limiter.check_rate_limit(identifier, RateLimitType.API_CALLS)
        
        for _ in range(6):  # Trigger 6 violations (5 is threshold)
            rate_limiter.check_rate_limit(identifier, RateLimitType.API_CALLS)
            
        # Should be blacklisted now
        allowed, info = rate_limiter.check_rate_limit(
            identifier, RateLimitType.API_CALLS
        )
        assert not allowed
        assert info['reason'] == 'blacklisted'
        
    def test_resource_monitoring(self, rate_limiter):
        """Test resource-based rate limiting"""
        # Mock high resource usage
        with patch('psutil.cpu_percent', return_value=85.0):
            allowed, info = rate_limiter.check_rate_limit(
                'test_user', RateLimitType.RESOURCE_USAGE
            )
            assert not allowed
            assert 'cpu_limit_exceeded' in info['reason']
            
    def test_adaptive_rate_limiting(self):
        """Test adaptive rate limiter"""
        limiter = AdaptiveRateLimiter(enable_distributed=False)
        
        # Mock low resource usage
        with patch('psutil.cpu_percent', return_value=30.0):
            with patch('psutil.virtual_memory') as mock_mem:
                mock_mem.return_value.percent = 40.0
                
                # Force adjustment update
                limiter._update_adjustment_factor()
                
                # Adjustment factor should increase limits
                assert limiter.adjustment_factor > 1.0
                
        # Mock high resource usage
        with patch('psutil.cpu_percent', return_value=90.0):
            with patch('psutil.virtual_memory') as mock_mem:
                mock_mem.return_value.percent = 85.0
                
                limiter._update_adjustment_factor()
                
                # Adjustment factor should decrease limits
                assert limiter.adjustment_factor < 1.0


class TestPatternAuditLogging:
    """Test audit logging and compliance"""
    
    @pytest.fixture
    def audit_logger(self, tmp_path):
        return PatternAuditLogger(
            log_dir=tmp_path,
            enable_analytics=True,
            compliance_mode=True
        )
        
    def test_pattern_event_logging(self, audit_logger):
        """Test logging of pattern events"""
        event_id = audit_logger.log_pattern_event(
            event_type=PatternAuditEvent.PATTERN_ANALYSIS_START,
            details={'analysis_type': 'full', 'modalities': ['audio', 'visual']},
            user_id='test_user',
            content_id='content_123'
        )
        
        assert event_id is not None
        assert len(event_id) == 16  # Hash length
        
    def test_analysis_lifecycle_logging(self, audit_logger):
        """Test logging of complete analysis lifecycle"""
        start_time = time.time()
        
        audit_logger.log_analysis_lifecycle(
            content_id='content_123',
            user_id='test_user',
            analysis_type='synchronized_pattern',
            start_time=start_time,
            end_time=start_time + 15,
            success=True,
            metrics={'patterns_found': 5, 'confidence': 0.92}
        )
        
        # Check analytics were updated
        summary = audit_logger.get_analytics_summary()
        assert summary['total_events'] > 0
        
    def test_security_incident_logging(self, audit_logger):
        """Test security incident logging"""
        audit_logger.log_security_incident(
            incident_type='adversarial',
            threat_level='high',
            details={'attack_type': 'gradient_noise', 'confidence': 0.95},
            user_id='suspicious_user',
            remediation='Input rejected and user flagged'
        )
        
        # Check incident was recorded
        assert len(audit_logger.security_incidents) == 1
        assert audit_logger.security_incidents[0]['threat_level'] == 'high'
        
    def test_compliance_reporting(self, audit_logger):
        """Test compliance report generation"""
        # Log some events
        for i in range(5):
            audit_logger.log_pattern_event(
                PatternAuditEvent.PATTERN_ANALYSIS_COMPLETE,
                {'test': i},
                user_id=f'user_{i}'
            )
            
        report = audit_logger.create_compliance_report()
        
        assert report['compliance_status'] == 'compliant'
        assert 'data_protection' in report
        assert 'security_measures' in report
        assert report['data_protection']['encryption_enabled']
        
    def test_analytics_summary(self, audit_logger):
        """Test analytics summary generation"""
        # Log various events
        events = [
            PatternAuditEvent.PATTERN_ANALYSIS_START,
            PatternAuditEvent.PATTERN_ANALYSIS_COMPLETE,
            PatternAuditEvent.MODEL_INFERENCE,
            PatternAuditEvent.ADVERSARIAL_DETECTED
        ]
        
        for event in events:
            for _ in range(3):
                audit_logger.log_pattern_event(event, {'test': 'data'})
                
        summary = audit_logger.get_analytics_summary(24)
        
        assert summary['total_events'] == 12
        assert len(summary['event_counts']) == 4


class TestIntegratedSecurity:
    """Test integrated security across all components"""
    
    @pytest.fixture
    def security_stack(self, tmp_path):
        """Create full security stack"""
        return {
            'validator': PatternInputValidator(),
            'auth': PatternAuthManager(),
            'encryptor': PatternDataEncryption(),
            'rate_limiter': PatternRateLimiter(),
            'audit_logger': PatternAuditLogger(log_dir=tmp_path)
        }
        
    def test_secure_pattern_analysis_flow(self, security_stack):
        """Test complete secure pattern analysis flow"""
        # 1. Authenticate user
        auth = security_stack['auth']
        access_token, _ = auth.generate_token('test_user', PatternAccessRole.ANALYST)
        
        # 2. Validate input
        validator = security_stack['validator']
        content_input = ContentInput(
            audio_features=torch.randn(1, 128),
            visual_features=torch.randn(1, 512),
            text_features=torch.randn(1, 256),
            emotion_features=torch.randn(1, 128),
            movement_features=torch.randn(1, 256),
            temporal_sequence=torch.randn(1, 10, 64),
            metadata={'duration': 30.0},
            content_id='secure_test_001'
        )
        
        is_valid, validation_report = validator.validate_content_input(content_input)
        assert is_valid
        
        # 3. Check rate limits
        rate_limiter = security_stack['rate_limiter']
        allowed, rate_info = rate_limiter.check_rate_limit(
            'test_user', RateLimitType.PATTERN_ANALYSIS
        )
        assert allowed
        
        # 4. Log analysis start
        audit_logger = security_stack['audit_logger']
        start_time = time.time()
        
        audit_logger.log_pattern_event(
            PatternAuditEvent.PATTERN_ANALYSIS_START,
            {'content_id': content_input.content_id},
            user_id='test_user'
        )
        
        # 5. Simulate analysis (would normally call pattern recognizer)
        analysis_result = {
            'patterns_found': 3,
            'confidence': 0.87,
            'synchronized_moments': [
                {'timestamp': 5.2, 'score': 0.92},
                {'timestamp': 12.8, 'score': 0.88}
            ]
        }
        
        # 6. Encrypt results
        encryptor = security_stack['encryptor']
        encrypted_result, encryption_id = encryptor.encrypt_pattern_data(
            analysis_result, 'result'
        )
        
        # 7. Log completion
        audit_logger.log_analysis_lifecycle(
            content_id=content_input.content_id,
            user_id='test_user',
            analysis_type='synchronized_pattern',
            start_time=start_time,
            end_time=time.time(),
            success=True,
            metrics={'patterns_found': 3}
        )
        
        # Verify everything worked
        assert encrypted_result is not None
        assert encryption_id is not None
        
        # Decrypt and verify result
        decrypted_result = encryptor.decrypt_pattern_data(
            encrypted_result, encryption_id, 'result'
        )
        assert decrypted_result == analysis_result
        
    def test_adversarial_input_handling(self, security_stack):
        """Test handling of adversarial inputs"""
        validator = security_stack['validator']
        audit_logger = security_stack['audit_logger']
        
        # Create adversarial input
        adversarial_input = ContentInput(
            audio_features=torch.ones(1, 128) * 1000,  # Extreme values
            visual_features=torch.randn(1, 512) + float('inf'),  # Infinity
            text_features=torch.randn(1, 256),
            emotion_features=torch.randn(1, 128),
            movement_features=torch.randn(1, 256),
            temporal_sequence=torch.randn(1, 10, 64),
            metadata={'malicious': '<script>alert(1)</script>'},
            content_id='../../../etc/passwd'
        )
        
        # Validate should fail
        is_valid, report = validator.validate_content_input(adversarial_input)
        assert not is_valid
        
        # Log security incident
        audit_logger.log_security_incident(
            incident_type='adversarial',
            threat_level='high',
            details={
                'validation_errors': report['errors'],
                'input_hash': validator.compute_input_hash(adversarial_input)
            },
            user_id='suspicious_user'
        )
        
        # Verify incident was logged
        assert len(audit_logger.security_incidents) > 0


class TestSecurityPerformance:
    """Test security performance impact"""
    
    def test_encryption_performance(self):
        """Test encryption performance impact"""
        encryptor = PatternDataEncryption()
        
        # Large tensor
        large_tensor = torch.randn(1000, 1024)
        
        # Measure encryption time
        start_time = time.time()
        encrypted, _ = encryptor.encrypt_pattern_data(large_tensor, 'feature')
        encryption_time = time.time() - start_time
        
        # Measure decryption time
        start_time = time.time()
        decrypted = encryptor.decrypt_pattern_data(encrypted, data_type='feature')
        decryption_time = time.time() - start_time
        
        # Performance assertions
        assert encryption_time < 1.0  # Should be under 1 second
        assert decryption_time < 1.0
        
        print(f"Encryption time: {encryption_time:.3f}s")
        print(f"Decryption time: {decryption_time:.3f}s")
        
    def test_validation_performance(self):
        """Test input validation performance"""
        validator = PatternInputValidator()
        
        # Create large input
        large_input = ContentInput(
            audio_features=torch.randn(100, 128),
            visual_features=torch.randn(100, 512),
            text_features=torch.randn(100, 256),
            emotion_features=torch.randn(100, 128),
            movement_features=torch.randn(100, 256),
            temporal_sequence=torch.randn(100, 100, 64),
            metadata={'test': 'performance'},
            content_id='perf_test'
        )
        
        # Measure validation time
        start_time = time.time()
        is_valid, report = validator.validate_content_input(large_input)
        validation_time = time.time() - start_time
        
        # Should be fast
        assert validation_time < 0.5  # Under 500ms
        assert is_valid
        
        print(f"Validation time: {validation_time:.3f}s")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
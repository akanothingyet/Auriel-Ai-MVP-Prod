"""Security layer for Duration Intelligence System.

Provides input validation, rate limiting, access control, and secure storage
for the duration intelligence components.
"""

import re
import hashlib
import hmac
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime, timedelta
import json
from functools import wraps
import numpy as np

from ....security.adversarial_detector import AdversarialDetector
from ....security.pattern_input_validator import PatternInputValidator
from ....security.pattern_rate_limiter import PatternRateLimiter
from ....security.pattern_auth import PatternAuthManager
from ....security.pattern_encryption import PatternEncryption
from ....security.pattern_audit_logger import PatternAuditLogger


@dataclass
class DurationSecurityConfig:
    """Security configuration for duration intelligence."""
    max_duration_seconds: float = 43200.0  # 12 hours max
    min_duration_seconds: float = 0.5  # 0.5 seconds min
    max_variants_per_test: int = 10
    max_tests_per_video: int = 5
    max_requests_per_minute: int = 60
    require_authentication: bool = True
    enable_audit_logging: bool = True
    encrypt_sensitive_data: bool = True


class DurationInputValidator:
    """Validates inputs for duration intelligence system."""
    
    def __init__(self, config: DurationSecurityConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.pattern_validator = PatternInputValidator()
        
    def validate_duration(self, duration: float) -> Tuple[bool, Optional[str]]:
        """Validate duration value."""
        if not isinstance(duration, (int, float)):
            return False, "Duration must be a number"
            
        if duration < self.config.min_duration_seconds:
            return False, f"Duration must be at least {self.config.min_duration_seconds} seconds"
            
        if duration > self.config.max_duration_seconds:
            return False, f"Duration must not exceed {self.config.max_duration_seconds} seconds"
            
        if np.isnan(duration) or np.isinf(duration):
            return False, "Duration must be a finite number"
            
        return True, None
        
    def validate_video_features(self, features: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate video features."""
        if not isinstance(features, dict):
            return False, "Video features must be a dictionary"
            
        # Check for required fields
        required_fields = ['content_type', 'feature_vector']
        for field in required_fields:
            if field not in features:
                return False, f"Missing required field: {field}"
                
        # Validate feature vector
        if 'feature_vector' in features:
            vector = features['feature_vector']
            if isinstance(vector, np.ndarray):
                if vector.size == 0:
                    return False, "Feature vector cannot be empty"
                if np.any(np.isnan(vector)) or np.any(np.isinf(vector)):
                    return False, "Feature vector contains invalid values"
                    
        # Validate content type
        if 'content_type' in features:
            content_type = features['content_type']
            if not isinstance(content_type, str):
                return False, "Content type must be a string"
            if not re.match(r'^[a-zA-Z0-9_-]+$', content_type):
                return False, "Invalid content type format"
                
        return True, None
        
    def validate_platform(self, platform: str) -> Tuple[bool, Optional[str]]:
        """Validate platform identifier."""
        valid_platforms = [
            'tiktok', 'youtube', 'youtube_shorts', 'instagram_reels',
            'instagram_feed', 'facebook', 'twitter', 'linkedin'
        ]
        
        if not isinstance(platform, str):
            return False, "Platform must be a string"
            
        if platform not in valid_platforms:
            return False, f"Invalid platform. Must be one of: {', '.join(valid_platforms)}"
            
        return True, None
        
    def validate_ab_test_params(
        self,
        num_variants: int,
        video_id: str
    ) -> Tuple[bool, Optional[str]]:
        """Validate A/B test parameters."""
        if not isinstance(num_variants, int):
            return False, "Number of variants must be an integer"
            
        if num_variants < 2:
            return False, "A/B test requires at least 2 variants"
            
        if num_variants > self.config.max_variants_per_test:
            return False, f"Maximum {self.config.max_variants_per_test} variants allowed"
            
        # Validate video ID
        if not isinstance(video_id, str):
            return False, "Video ID must be a string"
            
        if not re.match(r'^[a-zA-Z0-9_-]+$', video_id):
            return False, "Invalid video ID format"
            
        return True, None


class DurationAdversarialDetector:
    """Detects adversarial attacks on duration intelligence."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.base_detector = AdversarialDetector()
        
    def detect_duration_manipulation(
        self,
        duration_sequence: List[float]
    ) -> Tuple[bool, Optional[str]]:
        """Detect attempts to manipulate duration predictions."""
        if not duration_sequence:
            return False, None
            
        # Check for suspicious patterns
        if len(set(duration_sequence)) == 1:
            return True, "Suspicious: All durations identical"
            
        # Check for extreme variations
        if duration_sequence:
            std_dev = np.std(duration_sequence)
            mean_val = np.mean(duration_sequence)
            if std_dev > mean_val * 2:
                return True, "Suspicious: Extreme duration variations"
                
        # Check for alternating patterns (potential attack)
        if len(duration_sequence) > 4:
            diffs = np.diff(duration_sequence)
            if np.all(diffs[::2] > 0) and np.all(diffs[1::2] < 0):
                return True, "Suspicious: Alternating duration pattern"
                
        return False, None
        
    def detect_feature_poisoning(
        self,
        features: Dict[str, Any]
    ) -> Tuple[bool, Optional[str]]:
        """Detect attempts to poison feature inputs."""
        # Check feature vector for adversarial patterns
        if 'feature_vector' in features:
            vector = features['feature_vector']
            if isinstance(vector, np.ndarray):
                # Check for adversarial noise patterns
                if np.max(np.abs(vector)) > 100:
                    return True, "Suspicious: Extreme feature values"
                    
                # Check for sparse attacks
                non_zero_ratio = np.count_nonzero(vector) / vector.size
                if non_zero_ratio < 0.01:
                    return True, "Suspicious: Sparse feature attack"
                    
        return False, None


class DurationRateLimiter:
    """Rate limiting for duration intelligence requests."""
    
    def __init__(self, config: DurationSecurityConfig):
        self.config = config
        self.base_limiter = PatternRateLimiter()
        self.request_history: Dict[str, List[datetime]] = {}
        
    def check_rate_limit(self, user_id: str, request_type: str) -> Tuple[bool, Optional[str]]:
        """Check if request is within rate limits."""
        key = f"{user_id}:{request_type}"
        now = datetime.now()
        
        # Clean old entries
        if key in self.request_history:
            cutoff = now - timedelta(minutes=1)
            self.request_history[key] = [
                t for t in self.request_history[key] if t > cutoff
            ]
        else:
            self.request_history[key] = []
            
        # Check limit
        if len(self.request_history[key]) >= self.config.max_requests_per_minute:
            return False, "Rate limit exceeded. Please try again later."
            
        # Record request
        self.request_history[key].append(now)
        
        return True, None


class SecureDurationIntelligence:
    """Secure wrapper for duration intelligence system."""
    
    def __init__(
        self,
        duration_intelligence,
        config: Optional[DurationSecurityConfig] = None
    ):
        self.duration_intelligence = duration_intelligence
        self.config = config or DurationSecurityConfig()
        self.logger = logging.getLogger(__name__)
        
        # Initialize security components
        self.validator = DurationInputValidator(self.config)
        self.adversarial_detector = DurationAdversarialDetector()
        self.rate_limiter = DurationRateLimiter(self.config)
        self.auth_manager = PatternAuthManager() if self.config.require_authentication else None
        self.encryption = PatternEncryption() if self.config.encrypt_sensitive_data else None
        self.audit_logger = PatternAuditLogger() if self.config.enable_audit_logging else None
        
        # Track security metrics
        self.security_metrics = {
            'total_requests': 0,
            'blocked_requests': 0,
            'adversarial_attempts': 0,
            'rate_limit_hits': 0
        }
        
    def secure_analyze_duration(
        self,
        video_id: str,
        video_features: Dict[str, Any],
        video_frames: List[np.ndarray],
        detected_hooks: List[Tuple[float, float]],
        target_platforms: List[str],
        audience_profile: Optional[Dict[str, float]] = None,
        enable_ab_testing: bool = True,
        auth_token: Optional[str] = None
    ):
        """Secure duration analysis with validation and protection."""
        self.security_metrics['total_requests'] += 1
        
        try:
            # Step 1: Authentication check
            if self.config.require_authentication:
                user_id = self._authenticate(auth_token)
                if not user_id:
                    self.security_metrics['blocked_requests'] += 1
                    raise ValueError("Authentication failed")
            else:
                user_id = "anonymous"
                
            # Step 2: Rate limiting
            allowed, message = self.rate_limiter.check_rate_limit(
                user_id, "duration_analysis"
            )
            if not allowed:
                self.security_metrics['rate_limit_hits'] += 1
                raise ValueError(message)
                
            # Step 3: Input validation
            self._validate_inputs(
                video_id, video_features, target_platforms
            )
            
            # Step 4: Adversarial detection
            self._check_adversarial_inputs(video_features, video_frames)
            
            # Step 5: Sanitize inputs
            sanitized_features = self._sanitize_features(video_features)
            sanitized_platforms = [self._sanitize_string(p) for p in target_platforms]
            
            # Step 6: Log request
            if self.audit_logger:
                self.audit_logger.log_duration_request(
                    user_id, video_id, "duration_analysis"
                )
                
            # Step 7: Perform analysis
            result = self.duration_intelligence.analyze_video_duration(
                video_id,
                sanitized_features,
                video_frames,
                detected_hooks,
                sanitized_platforms,
                audience_profile,
                enable_ab_testing
            )
            
            # Step 8: Encrypt sensitive data if needed
            if self.encryption:
                result = self._encrypt_sensitive_result_data(result)
                
            # Step 9: Log success
            if self.audit_logger:
                self.audit_logger.log_duration_success(
                    user_id, video_id, result.optimal_duration
                )
                
            return result
            
        except Exception as e:
            self.logger.error(f"Secure duration analysis failed: {e}")
            if self.audit_logger:
                self.audit_logger.log_duration_failure(
                    user_id if 'user_id' in locals() else "unknown",
                    video_id,
                    str(e)
                )
            raise
            
    def secure_process_ab_test(
        self,
        test_id: str,
        variant_performances: Dict[str, Dict[str, float]],
        auth_token: Optional[str] = None
    ):
        """Secure A/B test processing."""
        try:
            # Authentication
            if self.config.require_authentication:
                user_id = self._authenticate(auth_token)
                if not user_id:
                    raise ValueError("Authentication failed")
            else:
                user_id = "anonymous"
                
            # Validate test ID
            if not re.match(r'^test_[a-zA-Z0-9]+$', test_id):
                raise ValueError("Invalid test ID format")
                
            # Validate performances
            for variant_id, metrics in variant_performances.items():
                if not isinstance(metrics, dict):
                    raise ValueError(f"Invalid metrics for variant {variant_id}")
                    
                # Validate metric values
                for metric, value in metrics.items():
                    if not isinstance(value, (int, float)):
                        raise ValueError(f"Invalid metric value: {metric}")
                    if value < 0 or value > 1:
                        raise ValueError(f"Metric {metric} must be between 0 and 1")
                        
            # Process test
            result = self.duration_intelligence.process_ab_test_results(
                test_id, variant_performances
            )
            
            # Log success
            if self.audit_logger:
                self.audit_logger.log_ab_test_completion(user_id, test_id)
                
            return result
            
        except Exception as e:
            self.logger.error(f"Secure A/B test processing failed: {e}")
            raise
            
    def _authenticate(self, auth_token: Optional[str]) -> Optional[str]:
        """Authenticate user with token."""
        if not auth_token:
            return None
            
        if self.auth_manager:
            return self.auth_manager.validate_token(auth_token)
            
        return None
        
    def _validate_inputs(
        self,
        video_id: str,
        video_features: Dict[str, Any],
        target_platforms: List[str]
    ):
        """Validate all inputs."""
        # Validate video features
        valid, message = self.validator.validate_video_features(video_features)
        if not valid:
            raise ValueError(f"Invalid video features: {message}")
            
        # Validate platforms
        for platform in target_platforms:
            valid, message = self.validator.validate_platform(platform)
            if not valid:
                raise ValueError(f"Invalid platform: {message}")
                
    def _check_adversarial_inputs(
        self,
        features: Dict[str, Any],
        frames: List[np.ndarray]
    ):
        """Check for adversarial inputs."""
        # Check feature poisoning
        is_adversarial, message = self.adversarial_detector.detect_feature_poisoning(features)
        if is_adversarial:
            self.security_metrics['adversarial_attempts'] += 1
            raise ValueError(f"Adversarial input detected: {message}")
            
        # Check frame manipulation
        if frames and len(frames) > 0:
            # Simple check for consistent frame dimensions
            shapes = [f.shape for f in frames[:10]]  # Check first 10
            if len(set(shapes)) > 1:
                raise ValueError("Inconsistent frame dimensions detected")
                
    def _sanitize_features(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize feature dictionary."""
        sanitized = {}
        
        for key, value in features.items():
            # Sanitize keys
            safe_key = re.sub(r'[^a-zA-Z0-9_]', '', key)
            
            # Sanitize values based on type
            if isinstance(value, str):
                sanitized[safe_key] = self._sanitize_string(value)
            elif isinstance(value, (int, float)):
                sanitized[safe_key] = float(value)  # Ensure numeric
            elif isinstance(value, np.ndarray):
                sanitized[safe_key] = value.copy()  # Defensive copy
            else:
                # Skip complex types
                continue
                
        return sanitized
        
    def _sanitize_string(self, text: str) -> str:
        """Sanitize string input."""
        # Remove control characters and limit length
        sanitized = re.sub(r'[\x00-\x1F\x7F-\x9F]', '', text)
        return sanitized[:1000]  # Limit to 1000 chars
        
    def _encrypt_sensitive_result_data(self, result):
        """Encrypt sensitive data in results."""
        # This would encrypt specific fields if needed
        # For now, return as-is since duration data isn't highly sensitive
        return result
        
    def get_security_metrics(self) -> Dict[str, Any]:
        """Get security metrics."""
        return {
            **self.security_metrics,
            'success_rate': 1 - (self.security_metrics['blocked_requests'] / 
                               max(self.security_metrics['total_requests'], 1)),
            'adversarial_rate': self.security_metrics['adversarial_attempts'] / 
                              max(self.security_metrics['total_requests'], 1)
        }
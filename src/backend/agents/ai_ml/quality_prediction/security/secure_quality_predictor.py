"""
Secure Quality Predictor
========================

Security layer for the quality prediction system with comprehensive validation and threat detection.
"""

import logging
import time
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import hashlib
import json
import numpy as np

from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.rate_limiter import RateLimiter
from backend.agents.ai_ml.security.adversarial_detector import AdversarialDetector
from ..quality_prediction_engine import QualityPredictionEngine

logger = logging.getLogger(__name__)


class SecureQualityPredictor:
    """Secure wrapper for quality prediction engine with comprehensive security measures."""
    
    def __init__(self, 
                 quality_engine: QualityPredictionEngine,
                 max_requests_per_minute: int = 60,
                 max_requests_per_hour: int = 1000,
                 enable_adversarial_detection: bool = True):
        """
        Initialize secure quality predictor.
        
        Args:
            quality_engine: Quality prediction engine instance
            max_requests_per_minute: Rate limit per minute
            max_requests_per_hour: Rate limit per hour
            enable_adversarial_detection: Enable adversarial input detection
        """
        self.quality_engine = quality_engine
        self.enable_adversarial_detection = enable_adversarial_detection
        
        # Security components
        self.input_validator = InputValidator()
        self.rate_limiter = RateLimiter(
            max_requests_per_minute=max_requests_per_minute,
            max_requests_per_hour=max_requests_per_hour
        )
        
        if enable_adversarial_detection:
            self.adversarial_detector = AdversarialDetector()
        else:
            self.adversarial_detector = None
            
        # Security tracking
        self.security_metrics = {
            'total_requests': 0,
            'blocked_requests': 0,
            'adversarial_attempts': 0,
            'rate_limit_violations': 0,
            'validation_failures': 0,
            'suspicious_patterns': 0
        }
        
        # Request tracking for threat detection
        self.request_history = []
        self.suspicious_clients = set()
        
        # Security policies
        self.security_policies = {
            'max_feature_size': 1000000,  # 1MB
            'max_batch_size': 100,
            'allowed_platforms': ['tiktok', 'youtube', 'instagram', 'twitter', 'facebook', 'linkedin', 'snapchat', 'general'],
            'require_client_id': True,
            'log_all_requests': True,
            'block_suspicious_clients': True
        }
        
    def secure_predict_quality(self, 
                             video_features: Dict[str, Any],
                             platform: str = 'general',
                             client_id: Optional[str] = None,
                             include_suggestions: bool = True,
                             include_confidence: bool = True) -> Dict[str, Any]:
        """
        Secure quality prediction with comprehensive security checks.
        
        Args:
            video_features: Video feature dictionary
            platform: Target platform
            client_id: Client identifier
            include_suggestions: Whether to include improvement suggestions
            include_confidence: Whether to include confidence intervals
            
        Returns:
            Quality prediction results or security error
        """
        start_time = time.time()
        
        try:
            # Update security metrics
            self.security_metrics['total_requests'] += 1
            
            # Log request if enabled
            if self.security_policies['log_all_requests']:
                self._log_request(video_features, platform, client_id)
                
            # Client validation
            if self.security_policies['require_client_id'] and not client_id:
                return self._security_error("Client ID required", "missing_client_id")
                
            # Check for suspicious client
            if self.security_policies['block_suspicious_clients'] and client_id in self.suspicious_clients:
                return self._security_error("Client blocked due to suspicious activity", "client_blocked")
                
            # Rate limiting
            if not self.rate_limiter.is_allowed(client_id or 'anonymous'):
                self.security_metrics['rate_limit_violations'] += 1
                return self._security_error("Rate limit exceeded", "rate_limit_exceeded")
                
            # Input validation
            validation_result = self._validate_inputs(video_features, platform)
            if not validation_result['valid']:
                self.security_metrics['validation_failures'] += 1
                return self._security_error(
                    f"Input validation failed: {validation_result['error']}", 
                    "validation_failed"
                )
                
            # Adversarial detection
            if self.adversarial_detector:
                adversarial_result = self._detect_adversarial_input(video_features)
                if not adversarial_result['safe']:
                    self.security_metrics['adversarial_attempts'] += 1
                    self._flag_suspicious_client(client_id)
                    return self._security_error(
                        f"Adversarial input detected: {adversarial_result['reason']}", 
                        "adversarial_detected"
                    )
                    
            # Sanitize inputs
            sanitized_features = self._sanitize_features(video_features)
            
            # Perform prediction
            prediction_result = self.quality_engine.predict_quality(
                sanitized_features,
                platform,
                include_suggestions,
                include_confidence
            )
            
            # Add security metadata
            prediction_result['security'] = {
                'validated': True,
                'sanitized': True,
                'client_id': client_id,
                'processing_time': time.time() - start_time,
                'timestamp': datetime.now().isoformat()
            }
            
            # Update request history
            self._update_request_history(client_id, prediction_result)
            
            return prediction_result
            
        except Exception as e:
            logger.error(f"Error in secure quality prediction: {e}")
            return self._security_error(f"Internal error: {str(e)}", "internal_error")
            
    def secure_batch_predict_quality(self, 
                                   video_list: List[Dict[str, Any]],
                                   platform: str = 'general',
                                   client_id: Optional[str] = None,
                                   max_workers: int = 4) -> List[Dict[str, Any]]:
        """
        Secure batch quality prediction.
        
        Args:
            video_list: List of video feature dictionaries
            platform: Target platform
            client_id: Client identifier
            max_workers: Maximum parallel workers
            
        Returns:
            List of prediction results
        """
        try:
            # Validate batch size
            if len(video_list) > self.security_policies['max_batch_size']:
                return [self._security_error(
                    f"Batch size {len(video_list)} exceeds maximum {self.security_policies['max_batch_size']}", 
                    "batch_size_exceeded"
                )]
                
            # Process each video with security
            results = []
            for video_features in video_list:
                result = self.secure_predict_quality(
                    video_features,
                    platform,
                    client_id,
                    include_suggestions=False,  # Reduced for batch processing
                    include_confidence=False
                )
                results.append(result)
                
            return results
            
        except Exception as e:
            logger.error(f"Error in secure batch prediction: {e}")
            return [self._security_error(f"Batch processing error: {str(e)}", "batch_error")]
            
    def _validate_inputs(self, video_features: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Validate input parameters."""
        try:
            # Platform validation
            if platform not in self.security_policies['allowed_platforms']:
                return {
                    'valid': False,
                    'error': f"Platform '{platform}' not allowed"
                }
                
            # Feature validation
            if not isinstance(video_features, dict):
                return {
                    'valid': False,
                    'error': "Video features must be a dictionary"
                }
                
            # Size validation
            feature_size = len(json.dumps(video_features).encode('utf-8'))
            if feature_size > self.security_policies['max_feature_size']:
                return {
                    'valid': False,
                    'error': f"Feature size {feature_size} exceeds maximum {self.security_policies['max_feature_size']}"
                }
                
            # Value validation
            for key, value in video_features.items():
                if not self._validate_feature_value(key, value):
                    return {
                        'valid': False,
                        'error': f"Invalid value for feature '{key}': {value}"
                    }
                    
            return {'valid': True}
            
        except Exception as e:
            return {
                'valid': False,
                'error': f"Validation error: {str(e)}"
            }
            
    def _validate_feature_value(self, key: str, value: Any) -> bool:
        """Validate individual feature value."""
        try:
            # Check for dangerous types
            if isinstance(value, (type, object)) and not isinstance(value, (str, int, float, bool, list, dict)):
                return False
                
            # Numeric validation
            if isinstance(value, (int, float)):
                if np.isnan(value) or np.isinf(value):
                    return False
                if abs(value) > 1e10:  # Prevent overflow
                    return False
                    
            # String validation
            if isinstance(value, str):
                if len(value) > 10000:  # Prevent memory issues
                    return False
                # Check for suspicious patterns
                suspicious_patterns = ['<script', '{{', 'eval(', 'exec(', '__import__']
                if any(pattern in value.lower() for pattern in suspicious_patterns):
                    return False
                    
            # List validation
            if isinstance(value, list):
                if len(value) > 10000:  # Prevent memory issues
                    return False
                for item in value:
                    if not self._validate_feature_value(f"{key}_item", item):
                        return False
                        
            # Dictionary validation
            if isinstance(value, dict):
                if len(value) > 1000:  # Prevent memory issues
                    return False
                for k, v in value.items():
                    if not self._validate_feature_value(f"{key}_{k}", v):
                        return False
                        
            return True
            
        except Exception:
            return False
            
    def _detect_adversarial_input(self, video_features: Dict[str, Any]) -> Dict[str, Any]:
        """Detect adversarial inputs."""
        try:
            # Convert features to numpy array for detection
            feature_array = self._features_to_array(video_features)
            
            # Run adversarial detection
            is_safe, detection_report = self.adversarial_detector.validate_input(feature_array)
            
            if not is_safe:
                return {
                    'safe': False,
                    'reason': f"Adversarial patterns detected: {detection_report['detected_attacks']}",
                    'confidence': detection_report['confidence'],
                    'recommendations': detection_report['recommendations']
                }
                
            return {'safe': True}
            
        except Exception as e:
            logger.error(f"Error in adversarial detection: {e}")
            return {
                'safe': False,
                'reason': f"Detection error: {str(e)}"
            }
            
    def _features_to_array(self, video_features: Dict[str, Any]) -> np.ndarray:
        """Convert video features to numpy array for adversarial detection."""
        try:
            # Extract numeric features
            numeric_features = []
            
            def extract_numeric(obj, prefix=""):
                if isinstance(obj, (int, float)):
                    if not (np.isnan(obj) or np.isinf(obj)):
                        numeric_features.append(float(obj))
                elif isinstance(obj, dict):
                    for k, v in obj.items():
                        extract_numeric(v, f"{prefix}_{k}")
                elif isinstance(obj, list):
                    for i, item in enumerate(obj):
                        extract_numeric(item, f"{prefix}_{i}")
                        
            extract_numeric(video_features)
            
            # Pad or truncate to standard size
            target_size = 100
            if len(numeric_features) < target_size:
                numeric_features.extend([0.0] * (target_size - len(numeric_features)))
            elif len(numeric_features) > target_size:
                numeric_features = numeric_features[:target_size]
                
            return np.array(numeric_features, dtype=np.float32)
            
        except Exception as e:
            logger.error(f"Error converting features to array: {e}")
            return np.zeros(100, dtype=np.float32)
            
    def _sanitize_features(self, video_features: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize video features."""
        try:
            sanitized = {}
            
            for key, value in video_features.items():
                # Sanitize key
                clean_key = self._sanitize_string(str(key))
                
                # Sanitize value
                if isinstance(value, (int, float)):
                    # Clip extreme values
                    sanitized[clean_key] = max(-1e6, min(1e6, float(value)))
                elif isinstance(value, str):
                    sanitized[clean_key] = self._sanitize_string(value)
                elif isinstance(value, bool):
                    sanitized[clean_key] = bool(value)
                elif isinstance(value, list):
                    sanitized[clean_key] = self._sanitize_list(value)
                elif isinstance(value, dict):
                    sanitized[clean_key] = self._sanitize_dict(value)
                else:
                    # Convert to string and sanitize
                    sanitized[clean_key] = self._sanitize_string(str(value))
                    
            return sanitized
            
        except Exception as e:
            logger.error(f"Error sanitizing features: {e}")
            return video_features
            
    def _sanitize_string(self, text: str) -> str:
        """Sanitize string input."""
        try:
            # Remove potentially dangerous characters
            dangerous_chars = ['<', '>', '{', '}', '$', '`', '|', '&', ';']
            for char in dangerous_chars:
                text = text.replace(char, '')
                
            # Limit length
            if len(text) > 1000:
                text = text[:1000]
                
            return text
            
        except Exception:
            return ""
            
    def _sanitize_list(self, lst: List[Any]) -> List[Any]:
        """Sanitize list input."""
        try:
            sanitized = []
            for item in lst[:100]:  # Limit list size
                if isinstance(item, (int, float)):
                    sanitized.append(max(-1e6, min(1e6, float(item))))
                elif isinstance(item, str):
                    sanitized.append(self._sanitize_string(item))
                elif isinstance(item, bool):
                    sanitized.append(bool(item))
                elif isinstance(item, dict):
                    sanitized.append(self._sanitize_dict(item))
                else:
                    sanitized.append(self._sanitize_string(str(item)))
                    
            return sanitized
            
        except Exception:
            return []
            
    def _sanitize_dict(self, dct: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize dictionary input."""
        try:
            sanitized = {}
            for key, value in list(dct.items())[:100]:  # Limit dict size
                clean_key = self._sanitize_string(str(key))
                
                if isinstance(value, (int, float)):
                    sanitized[clean_key] = max(-1e6, min(1e6, float(value)))
                elif isinstance(value, str):
                    sanitized[clean_key] = self._sanitize_string(value)
                elif isinstance(value, bool):
                    sanitized[clean_key] = bool(value)
                elif isinstance(value, list):
                    sanitized[clean_key] = self._sanitize_list(value)
                else:
                    sanitized[clean_key] = self._sanitize_string(str(value))
                    
            return sanitized
            
        except Exception:
            return {}
            
    def _log_request(self, video_features: Dict[str, Any], platform: str, client_id: Optional[str]):
        """Log request for security monitoring."""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'client_id': client_id,
                'platform': platform,
                'feature_count': len(video_features),
                'feature_size': len(json.dumps(video_features).encode('utf-8')),
                'request_hash': hashlib.md5(json.dumps(video_features, sort_keys=True).encode()).hexdigest()
            }
            
            logger.info(f"Quality prediction request: {log_entry}")
            
        except Exception as e:
            logger.error(f"Error logging request: {e}")
            
    def _update_request_history(self, client_id: Optional[str], result: Dict[str, Any]):
        """Update request history for pattern analysis."""
        try:
            request_record = {
                'timestamp': datetime.now(),
                'client_id': client_id,
                'success': 'error' not in result,
                'processing_time': result.get('security', {}).get('processing_time', 0)
            }
            
            self.request_history.append(request_record)
            
            # Keep only recent history
            cutoff_time = datetime.now() - timedelta(hours=24)
            self.request_history = [
                record for record in self.request_history
                if record['timestamp'] > cutoff_time
            ]
            
            # Check for suspicious patterns
            if client_id:
                self._check_suspicious_patterns(client_id)
                
        except Exception as e:
            logger.error(f"Error updating request history: {e}")
            
    def _check_suspicious_patterns(self, client_id: str):
        """Check for suspicious request patterns."""
        try:
            # Get recent requests from this client
            recent_requests = [
                record for record in self.request_history
                if record['client_id'] == client_id and 
                record['timestamp'] > datetime.now() - timedelta(minutes=10)
            ]
            
            # Check for too many requests
            if len(recent_requests) > 50:
                self._flag_suspicious_client(client_id)
                
            # Check for too many failures
            failures = [r for r in recent_requests if not r['success']]
            if len(failures) > 10:
                self._flag_suspicious_client(client_id)
                
        except Exception as e:
            logger.error(f"Error checking suspicious patterns: {e}")
            
    def _flag_suspicious_client(self, client_id: Optional[str]):
        """Flag a client as suspicious."""
        if client_id:
            self.suspicious_clients.add(client_id)
            self.security_metrics['suspicious_patterns'] += 1
            logger.warning(f"Client {client_id} flagged as suspicious")
            
    def _security_error(self, message: str, error_type: str) -> Dict[str, Any]:
        """Generate security error response."""
        self.security_metrics['blocked_requests'] += 1
        
        return {
            'error': message,
            'error_type': error_type,
            'timestamp': datetime.now().isoformat(),
            'security_blocked': True
        }
        
    def get_security_metrics(self) -> Dict[str, Any]:
        """Get security metrics."""
        return {
            'security_metrics': self.security_metrics.copy(),
            'suspicious_clients': len(self.suspicious_clients),
            'request_history_size': len(self.request_history),
            'security_policies': self.security_policies.copy(),
            'rate_limiter_stats': self.rate_limiter.get_stats() if hasattr(self.rate_limiter, 'get_stats') else {},
            'adversarial_detection_enabled': self.adversarial_detector is not None
        }
        
    def reset_security_metrics(self):
        """Reset security metrics."""
        self.security_metrics = {
            'total_requests': 0,
            'blocked_requests': 0,
            'adversarial_attempts': 0,
            'rate_limit_violations': 0,
            'validation_failures': 0,
            'suspicious_patterns': 0
        }
        
    def unblock_client(self, client_id: str):
        """Unblock a suspicious client."""
        if client_id in self.suspicious_clients:
            self.suspicious_clients.remove(client_id)
            logger.info(f"Client {client_id} unblocked")
            
    def update_security_policies(self, new_policies: Dict[str, Any]):
        """Update security policies."""
        self.security_policies.update(new_policies)
        logger.info("Security policies updated")
        
    def get_health_status(self) -> Dict[str, Any]:
        """Get security system health status."""
        return {
            'status': 'healthy',
            'components': {
                'input_validator': 'healthy',
                'rate_limiter': 'healthy',
                'adversarial_detector': 'healthy' if self.adversarial_detector else 'disabled',
                'quality_engine': 'healthy'
            },
            'security_metrics': self.security_metrics.copy(),
            'last_check': datetime.now().isoformat()
        }
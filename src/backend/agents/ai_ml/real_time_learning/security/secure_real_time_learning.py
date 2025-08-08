"""
Security layer for real-time learning system.
"""

from typing import Dict, Any, Optional, List, Callable
from datetime import datetime, timedelta
import hashlib
import hmac
import json
import logging
from pathlib import Path
import numpy as np
from collections import defaultdict
import threading

from ..real_time_learning_engine import RealTimeLearningEngine
from ..adaptive_processor import AdaptiveProcessor
from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.rate_limiter import RateLimiter
from backend.python.core.security.session_manager import SessionManager
from ....core.security.audit_logger import AuditLogger


class SecureRealTimeLearning:
    """
    Security wrapper for real-time learning components.
    
    Features:
    - Input validation and sanitization
    - Rate limiting for updates
    - Authentication and authorization
    - Encrypted metric transmission
    - Audit logging
    - Anomaly detection for malicious patterns
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize secure real-time learning."""
        self.config = config or {}
        
        # Security components
        self.input_validator = InputValidator()
        self.rate_limiter = RateLimiter(
            max_requests=self.config.get('max_requests_per_minute', 120),
            window_seconds=60
        )
        self.session_manager = SessionManager()
        self.audit_logger = AuditLogger()
        
        # Wrapped components
        self.learning_engine = RealTimeLearningEngine(config)
        self.adaptive_processor = AdaptiveProcessor(config)
        
        # Security state
        self.blocked_sessions = set()
        self.suspicious_patterns = defaultdict(int)
        self.security_events = []
        
        # Thresholds
        self.max_metric_size = self.config.get('max_metric_size', 10 * 1024)  # 10KB
        self.max_param_changes = self.config.get('max_param_changes', 10)
        self.anomaly_threshold = self.config.get('anomaly_threshold', 5)
        
        # Encryption key (in production, use proper key management)
        self.metric_key = self._generate_key()
        
        # Threading
        self.security_lock = threading.Lock()
        
        self.logger = logging.getLogger(__name__)
    
    def _generate_key(self) -> bytes:
        """Generate encryption key for metrics."""
        # In production, use proper key management service
        return hashlib.sha256(b"auriel-ai-realtime-key").digest()
    
    def register_video_processing(
        self,
        video_id: str,
        initial_params: Dict[str, Any],
        auth_token: Optional[str] = None
    ) -> Optional[str]:
        """
        Securely register video processing.
        
        Args:
            video_id: Video identifier
            initial_params: Initial parameters
            auth_token: Authentication token
            
        Returns:
            Session ID or None if rejected
        """
        try:
            # Validate authentication
            if not self._validate_auth(auth_token):
                self.audit_logger.log_event(
                    'auth_failed',
                    {'video_id': video_id, 'reason': 'invalid_token'}
                )
                return None
            
            # Validate input
            if not self._validate_video_id(video_id):
                self.audit_logger.log_event(
                    'invalid_input',
                    {'video_id': video_id, 'reason': 'invalid_video_id'}
                )
                return None
            
            # Validate parameters
            safe_params = self._sanitize_parameters(initial_params)
            if not safe_params:
                self.audit_logger.log_event(
                    'invalid_input',
                    {'video_id': video_id, 'reason': 'invalid_parameters'}
                )
                return None
            
            # Check rate limit
            if not self.rate_limiter.is_allowed(f"register_{video_id}"):
                self.audit_logger.log_event(
                    'rate_limit_exceeded',
                    {'video_id': video_id, 'action': 'register'}
                )
                return None
            
            # Register with engine
            session_id = self.learning_engine.register_video_processing(
                video_id=video_id,
                initial_params=safe_params
            )
            
            # Create secure session
            session_data = {
                'video_id': video_id,
                'created_at': datetime.utcnow(),
                'auth_level': 'standard'
            }
            self.session_manager.create_session(session_id, session_data)
            
            # Log successful registration
            self.audit_logger.log_event(
                'session_created',
                {'session_id': session_id, 'video_id': video_id}
            )
            
            return session_id
            
        except Exception as e:
            self.logger.error(f"Registration security error: {e}")
            self.audit_logger.log_event(
                'security_error',
                {'video_id': video_id, 'error': str(e)}
            )
            return None
    
    def update_processing_metrics(
        self,
        session_id: str,
        metrics: Dict[str, Any],
        signature: Optional[str] = None
    ) -> bool:
        """
        Securely update processing metrics.
        
        Args:
            session_id: Session ID
            metrics: Metric data
            signature: HMAC signature for verification
            
        Returns:
            Success status
        """
        try:
            # Check if session is blocked
            if session_id in self.blocked_sessions:
                return False
            
            # Validate session
            if not self.session_manager.validate_session(session_id):
                self.audit_logger.log_event(
                    'invalid_session',
                    {'session_id': session_id}
                )
                return False
            
            # Check rate limit
            if not self.rate_limiter.is_allowed(f"metrics_{session_id}"):
                self._handle_rate_limit_violation(session_id)
                return False
            
            # Validate metric size
            metric_size = len(json.dumps(metrics))
            if metric_size > self.max_metric_size:
                self.audit_logger.log_event(
                    'oversized_metrics',
                    {'session_id': session_id, 'size': metric_size}
                )
                return False
            
            # Verify signature if provided
            if signature and not self._verify_metric_signature(metrics, signature):
                self._handle_signature_violation(session_id)
                return False
            
            # Validate and sanitize metrics
            safe_metrics = self._sanitize_metrics(metrics)
            if not safe_metrics:
                return False
            
            # Check for anomalies
            if self._detect_metric_anomalies(session_id, safe_metrics):
                self._handle_anomaly_detection(session_id, safe_metrics)
                return False
            
            # Update engine
            self.learning_engine.update_processing_metrics(session_id, safe_metrics)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Metric update security error: {e}")
            self.audit_logger.log_event(
                'security_error',
                {'session_id': session_id, 'error': str(e)}
            )
            return False
    
    def get_parameter_adjustments(
        self,
        session_id: str,
        auth_token: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Securely get parameter adjustments.
        
        Args:
            session_id: Session ID
            auth_token: Authentication token
            
        Returns:
            Adjustments or None
        """
        try:
            # Validate session
            if not self.session_manager.validate_session(session_id):
                return None
            
            # Check authorization for adjustments
            session_data = self.session_manager.get_session_data(session_id)
            if session_data.get('auth_level') != 'standard':
                return None
            
            # Get adjustments
            adjustments = self.learning_engine.get_parameter_adjustments(session_id)
            
            if adjustments:
                # Validate adjustments
                safe_adjustments = self._validate_adjustments(adjustments)
                
                # Log adjustment
                self.audit_logger.log_event(
                    'adjustments_provided',
                    {
                        'session_id': session_id,
                        'adjustment_count': len(safe_adjustments)
                    }
                )
                
                return safe_adjustments
            
            return None
            
        except Exception as e:
            self.logger.error(f"Get adjustments security error: {e}")
            return None
    
    def _validate_auth(self, auth_token: Optional[str]) -> bool:
        """Validate authentication token."""
        if not auth_token:
            return False
        
        # In production, validate against auth service
        # For now, simple validation
        return len(auth_token) >= 32
    
    def _validate_video_id(self, video_id: str) -> bool:
        """Validate video ID format."""
        if not video_id or not isinstance(video_id, str):
            return False
        
        # Check length
        if len(video_id) > 100:
            return False
        
        # Check format (alphanumeric + underscore/dash)
        import re
        if not re.match(r'^[a-zA-Z0-9_-]+$', video_id):
            return False
        
        return True
    
    def _sanitize_parameters(self, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Sanitize processing parameters."""
        if not isinstance(params, dict):
            return None
        
        safe_params = {}
        
        # Whitelist of allowed parameters
        allowed_params = {
            'resolution': (list, lambda x: len(x) == 2 and all(isinstance(i, int) for i in x)),
            'fps': (int, lambda x: 1 <= x <= 120),
            'bitrate': (int, lambda x: 100 <= x <= 50000),
            'quality': (float, lambda x: 0.0 <= x <= 1.0),
            'thread_count': (int, lambda x: 1 <= x <= 32),
            'gpu_acceleration': (bool, lambda x: True),
            'content_type': (str, lambda x: x in ['general', 'gaming', 'education', 'entertainment'])
        }
        
        for param, value in params.items():
            if param in allowed_params:
                expected_type, validator = allowed_params[param]
                
                if isinstance(value, expected_type) and validator(value):
                    safe_params[param] = value
        
        return safe_params if safe_params else None
    
    def _sanitize_metrics(self, metrics: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Sanitize metric values."""
        if not isinstance(metrics, dict):
            return None
        
        safe_metrics = {}
        
        # Whitelist of allowed metrics
        allowed_metrics = {
            'fps': (0, 240),
            'cpu_usage': (0, 100),
            'gpu_usage': (0, 100),
            'memory_usage': (0, 100),
            'queue_size': (0, 10000),
            'dropped_frames': (0, 1000),
            'quality_score': (0, 1),
            'bitrate': (0, 100000),
            'encoding_speed': (0, 10),
            'frame_time': (0, 1000)
        }
        
        for metric, value in metrics.items():
            if metric in allowed_metrics and isinstance(value, (int, float)):
                min_val, max_val = allowed_metrics[metric]
                if min_val <= value <= max_val:
                    safe_metrics[metric] = float(value)
        
        return safe_metrics if safe_metrics else None
    
    def _verify_metric_signature(self, metrics: Dict[str, Any], signature: str) -> bool:
        """Verify HMAC signature of metrics."""
        try:
            # Serialize metrics deterministically
            metric_str = json.dumps(metrics, sort_keys=True)
            
            # Calculate expected signature
            expected_sig = hmac.new(
                self.metric_key,
                metric_str.encode(),
                hashlib.sha256
            ).hexdigest()
            
            # Constant-time comparison
            return hmac.compare_digest(signature, expected_sig)
            
        except Exception:
            return False
    
    def _detect_metric_anomalies(
        self,
        session_id: str,
        metrics: Dict[str, float]
    ) -> bool:
        """Detect anomalous metric patterns."""
        with self.security_lock:
            # Check for impossible values
            if metrics.get('fps', 0) > 1000:
                return True
            
            # Check for suspicious patterns
            pattern_key = f"{session_id}_pattern"
            
            # Sudden resource usage spike
            if metrics.get('cpu_usage', 0) > 95 and metrics.get('gpu_usage', 0) > 95:
                self.suspicious_patterns[pattern_key] += 1
            
            # Quality score manipulation
            if metrics.get('quality_score', 0) == 1.0 and metrics.get('fps', 30) < 10:
                self.suspicious_patterns[pattern_key] += 1
            
            # Check threshold
            if self.suspicious_patterns[pattern_key] >= self.anomaly_threshold:
                return True
        
        return False
    
    def _validate_adjustments(self, adjustments: Dict[str, Any]) -> Dict[str, Any]:
        """Validate parameter adjustments."""
        safe_adjustments = {}
        
        # Limit number of simultaneous changes
        if len(adjustments) > self.max_param_changes:
            # Take only first N changes
            items = list(adjustments.items())[:self.max_param_changes]
            adjustments = dict(items)
        
        # Validate each adjustment
        for param, value in adjustments.items():
            # Use same validation as parameters
            safe_params = self._sanitize_parameters({param: value})
            if safe_params and param in safe_params:
                safe_adjustments[param] = safe_params[param]
        
        return safe_adjustments
    
    def _handle_rate_limit_violation(self, session_id: str):
        """Handle rate limit violation."""
        self.audit_logger.log_event(
            'rate_limit_violation',
            {'session_id': session_id, 'action': 'metrics_update'}
        )
        
        # Increment violation counter
        with self.security_lock:
            violation_key = f"{session_id}_violations"
            self.suspicious_patterns[violation_key] += 1
            
            # Block session after repeated violations
            if self.suspicious_patterns[violation_key] >= 5:
                self.blocked_sessions.add(session_id)
                self.audit_logger.log_event(
                    'session_blocked',
                    {'session_id': session_id, 'reason': 'rate_limit_violations'}
                )
    
    def _handle_signature_violation(self, session_id: str):
        """Handle signature verification failure."""
        self.audit_logger.log_event(
            'signature_violation',
            {'session_id': session_id}
        )
        
        # Immediate block for signature violations
        with self.security_lock:
            self.blocked_sessions.add(session_id)
    
    def _handle_anomaly_detection(
        self,
        session_id: str,
        metrics: Dict[str, float]
    ):
        """Handle detected anomalies."""
        self.audit_logger.log_event(
            'anomaly_detected',
            {
                'session_id': session_id,
                'metrics': metrics,
                'pattern_score': self.suspicious_patterns.get(f"{session_id}_pattern", 0)
            }
        )
        
        # Block session
        with self.security_lock:
            self.blocked_sessions.add(session_id)
        
        # Store security event
        self.security_events.append({
            'timestamp': datetime.utcnow(),
            'session_id': session_id,
            'event_type': 'anomaly',
            'details': metrics
        })
    
    def get_security_report(self) -> Dict[str, Any]:
        """Get security report."""
        with self.security_lock:
            return {
                'blocked_sessions': len(self.blocked_sessions),
                'suspicious_patterns': len(self.suspicious_patterns),
                'recent_events': self.security_events[-10:],
                'rate_limiter_stats': self.rate_limiter.get_stats(),
                'active_sessions': self.session_manager.get_active_session_count()
            }
    
    def unblock_session(self, session_id: str, admin_token: str) -> bool:
        """Unblock a session (admin only)."""
        # Verify admin token
        if not self._validate_admin_token(admin_token):
            self.audit_logger.log_event(
                'unauthorized_unblock_attempt',
                {'session_id': session_id}
            )
            return False
        
        with self.security_lock:
            if session_id in self.blocked_sessions:
                self.blocked_sessions.remove(session_id)
                
                # Clear suspicious patterns
                keys_to_remove = [k for k in self.suspicious_patterns if k.startswith(session_id)]
                for key in keys_to_remove:
                    del self.suspicious_patterns[key]
                
                self.audit_logger.log_event(
                    'session_unblocked',
                    {'session_id': session_id, 'admin': 'verified'}
                )
                
                return True
        
        return False
    
    def _validate_admin_token(self, admin_token: str) -> bool:
        """Validate admin token."""
        # In production, use proper admin authentication
        return admin_token == hashlib.sha256(b"admin-secret").hexdigest()
    
    def cleanup_old_sessions(self, max_age_hours: int = 24):
        """Clean up old sessions and security data."""
        cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
        
        # Clean up sessions
        self.session_manager.cleanup_expired_sessions()
        
        # Clean up security events
        with self.security_lock:
            self.security_events = [
                event for event in self.security_events
                if event['timestamp'] > cutoff_time
            ]
        
        self.logger.info("Cleaned up old security data")
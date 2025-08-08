"""
Secure Performance Optimizer - Security Component
================================================

Comprehensive security validation and threat detection for
performance optimization operations with authentication and monitoring.
"""

import logging
import time
import hashlib
import hmac
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import ipaddress
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class ThreatLevel(Enum):
    """Security threat levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityAction(Enum):
    """Security actions taken."""
    ALLOW = "allow"
    BLOCK = "block"
    MONITOR = "monitor"
    RATE_LIMIT = "rate_limit"


@dataclass
class SecurityEvent:
    """Security event record."""
    event_id: str
    event_type: str
    threat_level: ThreatLevel
    source_ip: str
    user_id: Optional[str]
    action_taken: SecurityAction
    description: str
    timestamp: datetime
    additional_data: Dict[str, Any]


class SecurePerformanceOptimizer:
    """
    Comprehensive security system for performance optimization.
    
    Provides authentication, authorization, rate limiting, threat detection,
    and security monitoring for all performance optimization operations.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or self._generate_api_key()
        
        # Authentication and authorization
        self.authenticated_sessions: Dict[str, datetime] = {}
        self.session_timeout = timedelta(hours=24)
        self.max_sessions_per_user = 5
        
        # Rate limiting
        self.rate_limits: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.rate_limit_windows = {
            'default': {'requests': 100, 'window': 3600},  # 100 req/hour
            'optimization': {'requests': 50, 'window': 3600},  # 50 opt/hour
            'monitoring': {'requests': 1000, 'window': 3600}  # 1000 mon/hour
        }
        
        # Threat detection
        self.security_events: deque = deque(maxlen=10000)
        self.blocked_ips: Dict[str, datetime] = {}
        self.suspicious_patterns: Dict[str, int] = defaultdict(int)
        
        # Input validation
        self.max_request_size = 10 * 1024 * 1024  # 10MB
        self.allowed_operations = {
            'start_optimization',
            'stop_optimization',
            'get_performance_status',
            'get_resource_usage',
            'update_configuration',
            'get_forecasts',
            'get_recommendations'
        }
        
        # Security monitoring
        self.monitoring_enabled = True
        self.log_all_requests = True
        self.anomaly_threshold = 10  # Suspicious events threshold
        
        logger.info("SecurePerformanceOptimizer initialized")
    
    def _generate_api_key(self) -> str:
        """Generate a secure API key."""
        import secrets
        return secrets.token_urlsafe(32)
    
    def authenticate_request(self, api_key: str, user_id: Optional[str] = None, 
                           source_ip: str = "unknown") -> Tuple[bool, Optional[str]]:
        """Authenticate incoming request."""
        try:
            # Validate API key
            if not self._validate_api_key(api_key):
                self._log_security_event(
                    event_type="authentication_failure",
                    threat_level=ThreatLevel.MEDIUM,
                    source_ip=source_ip,
                    user_id=user_id,
                    action_taken=SecurityAction.BLOCK,
                    description="Invalid API key provided"
                )
                return False, "Invalid API key"
            
            # Check IP blocking
            if self._is_ip_blocked(source_ip):
                self._log_security_event(
                    event_type="blocked_ip_access",
                    threat_level=ThreatLevel.HIGH,
                    source_ip=source_ip,
                    user_id=user_id,
                    action_taken=SecurityAction.BLOCK,
                    description="Access attempt from blocked IP"
                )
                return False, "IP address is blocked"
            
            # Generate session token
            session_token = self._generate_session_token(user_id, source_ip)
            
            # Store authenticated session
            self.authenticated_sessions[session_token] = datetime.now()
            
            # Clean old sessions
            self._cleanup_expired_sessions()
            
            self._log_security_event(
                event_type="authentication_success",
                threat_level=ThreatLevel.LOW,
                source_ip=source_ip,
                user_id=user_id,
                action_taken=SecurityAction.ALLOW,
                description="Successful authentication"
            )
            
            return True, session_token
            
        except Exception as e:
            logger.error(f"Error in authentication: {e}")
            return False, "Authentication error"
    
    def _validate_api_key(self, provided_key: str) -> bool:
        """Validate API key using secure comparison."""
        try:
            return hmac.compare_digest(self.api_key, provided_key)
        except Exception:
            return False
    
    def _generate_session_token(self, user_id: Optional[str], source_ip: str) -> str:
        """Generate secure session token."""
        import secrets
        
        # Create token data
        token_data = f"{user_id or 'anonymous'}:{source_ip}:{time.time()}:{secrets.token_hex(16)}"
        
        # Hash the token data
        token_hash = hashlib.sha256(token_data.encode()).hexdigest()
        
        return token_hash
    
    def validate_session(self, session_token: str, source_ip: str = "unknown") -> bool:
        """Validate session token."""
        try:
            if session_token not in self.authenticated_sessions:
                self._log_security_event(
                    event_type="invalid_session",
                    threat_level=ThreatLevel.MEDIUM,
                    source_ip=source_ip,
                    user_id=None,
                    action_taken=SecurityAction.BLOCK,
                    description="Invalid session token provided"
                )
                return False
            
            # Check session expiry
            session_time = self.authenticated_sessions[session_token]
            if datetime.now() - session_time > self.session_timeout:
                del self.authenticated_sessions[session_token]
                self._log_security_event(
                    event_type="session_expired",
                    threat_level=ThreatLevel.LOW,
                    source_ip=source_ip,
                    user_id=None,
                    action_taken=SecurityAction.BLOCK,
                    description="Session token expired"
                )
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating session: {e}")
            return False
    
    def check_rate_limit(self, source_ip: str, operation_type: str = "default") -> Tuple[bool, Optional[str]]:
        """Check if request is within rate limits."""
        try:
            now = time.time()
            
            # Get rate limit configuration
            limit_config = self.rate_limit_windows.get(operation_type, self.rate_limit_windows['default'])
            max_requests = limit_config['requests']
            window_seconds = limit_config['window']
            
            # Clean old requests
            rate_key = f"{source_ip}:{operation_type}"
            request_times = self.rate_limits[rate_key]
            
            # Remove requests outside the window
            cutoff_time = now - window_seconds
            while request_times and request_times[0] < cutoff_time:
                request_times.popleft()
            
            # Check if limit exceeded
            if len(request_times) >= max_requests:
                self._log_security_event(
                    event_type="rate_limit_exceeded",
                    threat_level=ThreatLevel.MEDIUM,
                    source_ip=source_ip,
                    user_id=None,
                    action_taken=SecurityAction.RATE_LIMIT,
                    description=f"Rate limit exceeded for {operation_type}: {len(request_times)}/{max_requests}"
                )
                
                # Consider blocking IP if repeated violations
                self.suspicious_patterns[source_ip] += 1
                if self.suspicious_patterns[source_ip] > 5:
                    self._block_ip(source_ip, "Repeated rate limit violations")
                
                return False, f"Rate limit exceeded: {len(request_times)}/{max_requests} requests in {window_seconds}s"
            
            # Add current request
            request_times.append(now)
            
            return True, None
            
        except Exception as e:
            logger.error(f"Error checking rate limit: {e}")
            return False, "Rate limit check error"
    
    def validate_input(self, data: Any, operation: str, source_ip: str = "unknown") -> Tuple[bool, Optional[str]]:
        """Validate input data for security threats."""
        try:
            # Check operation is allowed
            if operation not in self.allowed_operations:
                self._log_security_event(
                    event_type="unauthorized_operation",
                    threat_level=ThreatLevel.HIGH,
                    source_ip=source_ip,
                    user_id=None,
                    action_taken=SecurityAction.BLOCK,
                    description=f"Attempted unauthorized operation: {operation}"
                )
                return False, f"Operation '{operation}' is not allowed"
            
            # Check data size
            try:
                import pickle
                data_size = len(pickle.dumps(data))
                if data_size > self.max_request_size:
                    self._log_security_event(
                        event_type="oversized_request",
                        threat_level=ThreatLevel.MEDIUM,
                        source_ip=source_ip,
                        user_id=None,
                        action_taken=SecurityAction.BLOCK,
                        description=f"Request size {data_size} exceeds limit {self.max_request_size}"
                    )
                    return False, "Request size exceeds maximum allowed"
            except Exception:
                pass  # If we can't serialize, continue with other checks
            
            # Check for malicious patterns
            if isinstance(data, str):
                if self._contains_malicious_patterns(data):
                    self._log_security_event(
                        event_type="malicious_input",
                        threat_level=ThreatLevel.HIGH,
                        source_ip=source_ip,
                        user_id=None,
                        action_taken=SecurityAction.BLOCK,
                        description="Malicious patterns detected in input"
                    )
                    return False, "Malicious patterns detected"
            
            # Validate specific operation parameters
            if operation == "update_configuration":
                return self._validate_configuration_update(data, source_ip)
            elif operation in ["start_optimization", "stop_optimization"]:
                return self._validate_optimization_operation(data, source_ip)
            
            return True, None
            
        except Exception as e:
            logger.error(f"Error validating input: {e}")
            return False, "Input validation error"
    
    def _contains_malicious_patterns(self, text: str) -> bool:
        """Check for common malicious patterns."""
        malicious_patterns = [
            'DROP TABLE',
            'DELETE FROM',
            'UPDATE SET',
            'INSERT INTO',
            'UNION SELECT',
            '<script',
            'javascript:',
            'eval(',
            'exec(',
            'import os',
            'import subprocess',
            '__import__',
            'open(',
            'file(',
            '../',
            '..\\',
            '/etc/passwd',
            'cmd.exe',
            'powershell'
        ]
        
        text_lower = text.lower()
        return any(pattern.lower() in text_lower for pattern in malicious_patterns)
    
    def _validate_configuration_update(self, data: Any, source_ip: str) -> Tuple[bool, Optional[str]]:
        """Validate configuration update data."""
        try:
            if not isinstance(data, dict):
                return False, "Configuration data must be a dictionary"
            
            # Check for dangerous configuration keys
            dangerous_keys = ['api_key', 'secret', 'password', 'private_key', 'token']
            for key in data.keys():
                if any(dangerous in str(key).lower() for dangerous in dangerous_keys):
                    self._log_security_event(
                        event_type="dangerous_config_key",
                        threat_level=ThreatLevel.HIGH,
                        source_ip=source_ip,
                        user_id=None,
                        action_taken=SecurityAction.BLOCK,
                        description=f"Attempted to update dangerous configuration key: {key}"
                    )
                    return False, f"Configuration key '{key}' is not allowed"
            
            return True, None
            
        except Exception as e:
            logger.error(f"Error validating configuration update: {e}")
            return False, "Configuration validation error"
    
    def _validate_optimization_operation(self, data: Any, source_ip: str) -> Tuple[bool, Optional[str]]:
        """Validate optimization operation data."""
        try:
            # Basic validation for optimization operations
            if data is not None and not isinstance(data, (dict, str, int, float, bool)):
                return False, "Invalid data type for optimization operation"
            
            return True, None
            
        except Exception as e:
            logger.error(f"Error validating optimization operation: {e}")
            return False, "Optimization validation error"
    
    def _is_ip_blocked(self, ip_address: str) -> bool:
        """Check if IP address is blocked."""
        try:
            if ip_address in self.blocked_ips:
                block_time = self.blocked_ips[ip_address]
                # Check if block has expired (24 hours)
                if datetime.now() - block_time > timedelta(hours=24):
                    del self.blocked_ips[ip_address]
                    return False
                return True
            return False
            
        except Exception:
            return False
    
    def _block_ip(self, ip_address: str, reason: str):
        """Block an IP address."""
        try:
            self.blocked_ips[ip_address] = datetime.now()
            
            self._log_security_event(
                event_type="ip_blocked",
                threat_level=ThreatLevel.HIGH,
                source_ip=ip_address,
                user_id=None,
                action_taken=SecurityAction.BLOCK,
                description=f"IP blocked: {reason}"
            )
            
            logger.warning(f"Blocked IP {ip_address}: {reason}")
            
        except Exception as e:
            logger.error(f"Error blocking IP: {e}")
    
    def _cleanup_expired_sessions(self):
        """Clean up expired sessions."""
        try:
            now = datetime.now()
            expired_sessions = [
                token for token, session_time in self.authenticated_sessions.items()
                if now - session_time > self.session_timeout
            ]
            
            for token in expired_sessions:
                del self.authenticated_sessions[token]
            
            if expired_sessions:
                logger.debug(f"Cleaned up {len(expired_sessions)} expired sessions")
                
        except Exception as e:
            logger.error(f"Error cleaning up sessions: {e}")
    
    def _log_security_event(self, event_type: str, threat_level: ThreatLevel, 
                           source_ip: str, user_id: Optional[str], 
                           action_taken: SecurityAction, description: str,
                           additional_data: Optional[Dict[str, Any]] = None):
        """Log security event."""
        try:
            event = SecurityEvent(
                event_id=self._generate_event_id(),
                event_type=event_type,
                threat_level=threat_level,
                source_ip=source_ip,
                user_id=user_id,
                action_taken=action_taken,
                description=description,
                timestamp=datetime.now(),
                additional_data=additional_data or {}
            )
            
            self.security_events.append(event)
            
            # Log to system logger based on threat level
            if threat_level in [ThreatLevel.HIGH, ThreatLevel.CRITICAL]:
                logger.warning(f"Security Event [{threat_level.value}]: {description} (IP: {source_ip})")
            elif threat_level == ThreatLevel.MEDIUM:
                logger.info(f"Security Event [{threat_level.value}]: {description} (IP: {source_ip})")
            else:
                logger.debug(f"Security Event [{threat_level.value}]: {description} (IP: {source_ip})")
            
        except Exception as e:
            logger.error(f"Error logging security event: {e}")
    
    def _generate_event_id(self) -> str:
        """Generate unique event ID."""
        import uuid
        return str(uuid.uuid4())
    
    def detect_anomalies(self) -> List[Dict[str, Any]]:
        """Detect security anomalies."""
        try:
            anomalies = []
            
            # Check for excessive failed authentications
            recent_events = [
                event for event in self.security_events
                if (datetime.now() - event.timestamp).total_seconds() < 3600  # Last hour
            ]
            
            # Count failed authentications by IP
            failed_auth_by_ip = defaultdict(int)
            for event in recent_events:
                if event.event_type == "authentication_failure":
                    failed_auth_by_ip[event.source_ip] += 1
            
            for ip, count in failed_auth_by_ip.items():
                if count > 10:  # More than 10 failed attempts in an hour
                    anomalies.append({
                        'type': 'excessive_failed_authentication',
                        'source_ip': ip,
                        'count': count,
                        'severity': 'high',
                        'description': f"IP {ip} has {count} failed authentication attempts"
                    })
            
            # Check for rate limit violations
            rate_limit_violations = defaultdict(int)
            for event in recent_events:
                if event.event_type == "rate_limit_exceeded":
                    rate_limit_violations[event.source_ip] += 1
            
            for ip, count in rate_limit_violations.items():
                if count > 5:  # More than 5 rate limit violations
                    anomalies.append({
                        'type': 'excessive_rate_limit_violations',
                        'source_ip': ip,
                        'count': count,
                        'severity': 'medium',
                        'description': f"IP {ip} has {count} rate limit violations"
                    })
            
            return anomalies
            
        except Exception as e:
            logger.error(f"Error detecting anomalies: {e}")
            return []
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status."""
        try:
            # Count events by type and threat level
            event_counts = defaultdict(int)
            threat_level_counts = defaultdict(int)
            
            for event in self.security_events:
                event_counts[event.event_type] += 1
                threat_level_counts[event.threat_level.value] += 1
            
            # Recent security events (last hour)
            recent_events = [
                event for event in self.security_events
                if (datetime.now() - event.timestamp).total_seconds() < 3600
            ]
            
            return {
                'active_sessions': len(self.authenticated_sessions),
                'blocked_ips': len(self.blocked_ips),
                'total_security_events': len(self.security_events),
                'recent_events_count': len(recent_events),
                'event_type_counts': dict(event_counts),
                'threat_level_counts': dict(threat_level_counts),
                'monitoring_enabled': self.monitoring_enabled,
                'rate_limit_configurations': self.rate_limit_windows,
                'suspicious_ips': len([ip for ip, count in self.suspicious_patterns.items() if count > 3])
            }
            
        except Exception as e:
            logger.error(f"Error getting security status: {e}")
            return {'error': str(e)}
    
    def get_security_events(self, limit: int = 100, 
                           threat_level: Optional[ThreatLevel] = None) -> List[Dict[str, Any]]:
        """Get recent security events."""
        try:
            # Filter events
            filtered_events = self.security_events
            
            if threat_level:
                filtered_events = [
                    event for event in filtered_events
                    if event.threat_level == threat_level
                ]
            
            # Get recent events
            recent_events = list(filtered_events)[-limit:]
            
            # Convert to dictionaries
            event_dicts = []
            for event in recent_events:
                event_dicts.append({
                    'event_id': event.event_id,
                    'event_type': event.event_type,
                    'threat_level': event.threat_level.value,
                    'source_ip': event.source_ip,
                    'user_id': event.user_id,
                    'action_taken': event.action_taken.value,
                    'description': event.description,
                    'timestamp': event.timestamp.isoformat(),
                    'additional_data': event.additional_data
                })
            
            return event_dicts
            
        except Exception as e:
            logger.error(f"Error getting security events: {e}")
            return []
    
    def cleanup(self):
        """Clean up security resources."""
        try:
            logger.info("Cleaning up SecurePerformanceOptimizer...")
            
            # Clear sensitive data
            self.authenticated_sessions.clear()
            self.rate_limits.clear()
            self.security_events.clear()
            self.blocked_ips.clear()
            self.suspicious_patterns.clear()
            
            logger.info("SecurePerformanceOptimizer cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during SecurePerformanceOptimizer cleanup: {e}")
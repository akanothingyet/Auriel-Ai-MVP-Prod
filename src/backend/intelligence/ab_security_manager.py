"""
Security Manager for A/B Testing Framework
Comprehensive security layer with validation, rate limiting, and audit logging
"""

import hashlib
import hmac
import time
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import uuid
from functools import wraps
import threading
from collections import defaultdict, deque

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SecurityLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ThreatType(Enum):
    INJECTION = "injection"
    TAMPERING = "tampering"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    INVALID_INPUT = "invalid_input"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"

@dataclass
class SecurityEvent:
    """Represents a security event"""
    event_id: str
    timestamp: datetime
    threat_type: ThreatType
    severity: SecurityLevel
    source_ip: str
    user_id: Optional[str]
    details: Dict[str, Any]
    resolved: bool = False

class InputValidator:
    """Validates input data for security threats"""
    
    def __init__(self):
        self.dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'on\w+\s*=',
            r'eval\s*\(',
            r'exec\s*\(',
            r'system\s*\(',
            r'import\s+os',
            r'__import__',
            r'\.\./',
            r'\.\.\\',
            r'SELECT\s+.*\s+FROM',
            r'INSERT\s+INTO',
            r'UPDATE\s+.*\s+SET',
            r'DELETE\s+FROM',
            r'DROP\s+TABLE',
            r'UNION\s+SELECT'
        ]
        
        self.max_string_length = 10000
        self.max_list_length = 1000
        self.max_dict_depth = 10
    
    def validate_input(self, data: Any, context: str = "general") -> Dict[str, Any]:
        """Validate input data for security threats"""
        try:
            validation_result = {
                "valid": True,
                "threats": [],
                "warnings": [],
                "sanitized_data": data
            }
            
            # Check for dangerous patterns
            threats = self._check_dangerous_patterns(data)
            validation_result["threats"].extend(threats)
            
            # Check data structure limits
            warnings = self._check_data_limits(data)
            validation_result["warnings"].extend(warnings)
            
            # Sanitize data
            sanitized = self._sanitize_data(data)
            validation_result["sanitized_data"] = sanitized
            
            # Overall validation status
            validation_result["valid"] = len(validation_result["threats"]) == 0
            
            return validation_result
        except Exception as e:
            logger.error(f"Error validating input: {e}")
            return {
                "valid": False,
                "threats": [{"type": "validation_error", "message": str(e)}],
                "warnings": [],
                "sanitized_data": None
            }
    
    def _check_dangerous_patterns(self, data: Any) -> List[Dict[str, Any]]:
        """Check for dangerous patterns in data"""
        threats = []
        
        try:
            # Convert data to string for pattern matching
            data_str = str(data).lower()
            
            import re
            for pattern in self.dangerous_patterns:
                if re.search(pattern, data_str, re.IGNORECASE):
                    threats.append({
                        "type": "dangerous_pattern",
                        "pattern": pattern,
                        "severity": "high",
                        "message": f"Detected dangerous pattern: {pattern}"
                    })
            
            return threats
        except Exception as e:
            logger.error(f"Error checking dangerous patterns: {e}")
            return []
    
    def _check_data_limits(self, data: Any, depth: int = 0) -> List[Dict[str, Any]]:
        """Check data structure limits"""
        warnings = []
        
        try:
            if depth > self.max_dict_depth:
                warnings.append({
                    "type": "max_depth_exceeded",
                    "message": f"Data structure depth exceeds limit: {self.max_dict_depth}"
                })
                return warnings
            
            if isinstance(data, str):
                if len(data) > self.max_string_length:
                    warnings.append({
                        "type": "string_too_long",
                        "length": len(data),
                        "limit": self.max_string_length,
                        "message": f"String length exceeds limit: {len(data)} > {self.max_string_length}"
                    })
            
            elif isinstance(data, list):
                if len(data) > self.max_list_length:
                    warnings.append({
                        "type": "list_too_long",
                        "length": len(data),
                        "limit": self.max_list_length,
                        "message": f"List length exceeds limit: {len(data)} > {self.max_list_length}"
                    })
                
                # Check each item
                for item in data[:100]:  # Limit checking to first 100 items
                    warnings.extend(self._check_data_limits(item, depth + 1))
            
            elif isinstance(data, dict):
                # Check each value
                for key, value in data.items():
                    warnings.extend(self._check_data_limits(value, depth + 1))
            
            return warnings
        except Exception as e:
            logger.error(f"Error checking data limits: {e}")
            return []
    
    def _sanitize_data(self, data: Any) -> Any:
        """Sanitize data to remove potential threats"""
        try:
            if isinstance(data, str):
                # Remove potentially dangerous characters
                sanitized = data.replace('<', '&lt;').replace('>', '&gt;')
                sanitized = sanitized.replace('&', '&amp;').replace('"', '&quot;')
                sanitized = sanitized.replace("'", '&#x27;')
                return sanitized[:self.max_string_length]
            
            elif isinstance(data, list):
                return [self._sanitize_data(item) for item in data[:self.max_list_length]]
            
            elif isinstance(data, dict):
                return {
                    key: self._sanitize_data(value) 
                    for key, value in data.items()
                }
            
            else:
                return data
        except Exception as e:
            logger.error(f"Error sanitizing data: {e}")
            return data

class RateLimiter:
    """Rate limiting for API endpoints"""
    
    def __init__(self):
        self.requests = defaultdict(lambda: deque())
        self.limits = {
            "test_creation": {"requests": 10, "window": 60},  # 10 requests per minute
            "test_execution": {"requests": 5, "window": 60},   # 5 requests per minute
            "data_upload": {"requests": 100, "window": 60},    # 100 requests per minute
            "analysis": {"requests": 20, "window": 60}         # 20 requests per minute
        }
        self.cleanup_interval = 300  # 5 minutes
        self.last_cleanup = time.time()
    
    def is_allowed(self, identifier: str, endpoint: str) -> bool:
        """Check if request is allowed under rate limit"""
        try:
            current_time = time.time()
            
            # Cleanup old requests periodically
            if current_time - self.last_cleanup > self.cleanup_interval:
                self._cleanup_old_requests()
                self.last_cleanup = current_time
            
            # Get limit for endpoint
            limit_config = self.limits.get(endpoint, {"requests": 100, "window": 60})
            
            # Get request history for this identifier
            request_history = self.requests[f"{identifier}:{endpoint}"]
            
            # Remove old requests outside the window
            window_start = current_time - limit_config["window"]
            while request_history and request_history[0] < window_start:
                request_history.popleft()
            
            # Check if within limit
            if len(request_history) >= limit_config["requests"]:
                return False
            
            # Add current request
            request_history.append(current_time)
            
            return True
        except Exception as e:
            logger.error(f"Error checking rate limit: {e}")
            return True  # Allow on error to avoid blocking legitimate requests
    
    def _cleanup_old_requests(self):
        """Clean up old request records"""
        try:
            current_time = time.time()
            
            # Remove old entries
            to_remove = []
            for key, request_history in self.requests.items():
                # Remove requests older than 1 hour
                cutoff = current_time - 3600
                while request_history and request_history[0] < cutoff:
                    request_history.popleft()
                
                # Remove empty histories
                if not request_history:
                    to_remove.append(key)
            
            for key in to_remove:
                del self.requests[key]
                
        except Exception as e:
            logger.error(f"Error cleaning up rate limiter: {e}")

class AuditLogger:
    """Audit logging for security events"""
    
    def __init__(self):
        self.security_events: List[SecurityEvent] = []
        self.max_events = 10000
        self.log_file = "ab_testing_security.log"
    
    def log_security_event(self, threat_type: ThreatType, severity: SecurityLevel,
                          source_ip: str, user_id: Optional[str] = None,
                          details: Dict[str, Any] = None) -> str:
        """Log a security event"""
        try:
            event_id = str(uuid.uuid4())
            
            event = SecurityEvent(
                event_id=event_id,
                timestamp=datetime.now(),
                threat_type=threat_type,
                severity=severity,
                source_ip=source_ip,
                user_id=user_id,
                details=details or {}
            )
            
            # Add to memory
            self.security_events.append(event)
            
            # Keep only recent events
            if len(self.security_events) > self.max_events:
                self.security_events = self.security_events[-self.max_events:]
            
            # Log to file
            self._log_to_file(event)
            
            # Log to system logger
            logger.warning(f"Security Event: {threat_type.value} - {severity.value} - {source_ip}")
            
            return event_id
        except Exception as e:
            logger.error(f"Error logging security event: {e}")
            return ""
    
    def _log_to_file(self, event: SecurityEvent):
        """Log event to file"""
        try:
            log_entry = {
                "event_id": event.event_id,
                "timestamp": event.timestamp.isoformat(),
                "threat_type": event.threat_type.value,
                "severity": event.severity.value,
                "source_ip": event.source_ip,
                "user_id": event.user_id,
                "details": event.details
            }
            
            with open(self.log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Error writing to audit log file: {e}")
    
    def get_security_events(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get security events from the last N hours"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            recent_events = [
                event for event in self.security_events
                if event.timestamp >= cutoff_time
            ]
            
            return [asdict(event) for event in recent_events]
        except Exception as e:
            logger.error(f"Error getting security events: {e}")
            return []
    
    def get_threat_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Get threat statistics"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            recent_events = [
                event for event in self.security_events
                if event.timestamp >= cutoff_time
            ]
            
            stats = {
                "total_events": len(recent_events),
                "threat_types": defaultdict(int),
                "severity_levels": defaultdict(int),
                "top_sources": defaultdict(int)
            }
            
            for event in recent_events:
                stats["threat_types"][event.threat_type.value] += 1
                stats["severity_levels"][event.severity.value] += 1
                stats["top_sources"][event.source_ip] += 1
            
            # Convert to regular dicts
            stats["threat_types"] = dict(stats["threat_types"])
            stats["severity_levels"] = dict(stats["severity_levels"])
            stats["top_sources"] = dict(stats["top_sources"])
            
            return stats
        except Exception as e:
            logger.error(f"Error getting threat statistics: {e}")
            return {}

class ABSecurityManager:
    """Main security manager for A/B Testing Framework"""
    
    def __init__(self):
        self.validator = InputValidator()
        self.rate_limiter = RateLimiter()
        self.audit_logger = AuditLogger()
        self.security_enabled = True
        self.api_keys: Dict[str, Dict[str, Any]] = {}
        self.session_tokens: Dict[str, Dict[str, Any]] = {}
        self.blocked_ips: set = set()
        self.suspicious_activity_threshold = 10
        self.lock = threading.Lock()
    
    def enable_security(self, enabled: bool = True):
        """Enable or disable security features"""
        self.security_enabled = enabled
        logger.info(f"Security {'enabled' if enabled else 'disabled'}")
    
    def validate_request(self, data: Any, source_ip: str, user_id: Optional[str] = None,
                        endpoint: str = "general") -> Dict[str, Any]:
        """Validate a request for security threats"""
        try:
            if not self.security_enabled:
                return {"valid": True, "data": data}
            
            # Check if IP is blocked
            if source_ip in self.blocked_ips:
                self.audit_logger.log_security_event(
                    ThreatType.UNAUTHORIZED_ACCESS,
                    SecurityLevel.HIGH,
                    source_ip,
                    user_id,
                    {"reason": "blocked_ip", "endpoint": endpoint}
                )
                return {"valid": False, "error": "Access denied"}
            
            # Check rate limits
            identifier = user_id or source_ip
            if not self.rate_limiter.is_allowed(identifier, endpoint):
                self.audit_logger.log_security_event(
                    ThreatType.RATE_LIMIT_EXCEEDED,
                    SecurityLevel.MEDIUM,
                    source_ip,
                    user_id,
                    {"endpoint": endpoint}
                )
                return {"valid": False, "error": "Rate limit exceeded"}
            
            # Validate input
            validation_result = self.validator.validate_input(data, endpoint)
            
            # Log security threats
            if validation_result["threats"]:
                for threat in validation_result["threats"]:
                    self.audit_logger.log_security_event(
                        ThreatType.INVALID_INPUT,
                        SecurityLevel.HIGH,
                        source_ip,
                        user_id,
                        {"threat": threat, "endpoint": endpoint}
                    )
            
            return {
                "valid": validation_result["valid"],
                "data": validation_result["sanitized_data"],
                "threats": validation_result["threats"],
                "warnings": validation_result["warnings"]
            }
        except Exception as e:
            logger.error(f"Error validating request: {e}")
            return {"valid": False, "error": "Validation error"}
    
    def authenticate_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """Authenticate API key"""
        try:
            if api_key in self.api_keys:
                key_info = self.api_keys[api_key]
                
                # Check if key is expired
                if 'expires_at' in key_info:
                    if datetime.now() > key_info['expires_at']:
                        return None
                
                # Update last used
                key_info['last_used'] = datetime.now()
                
                return key_info
            
            return None
        except Exception as e:
            logger.error(f"Error authenticating API key: {e}")
            return None
    
    def create_api_key(self, user_id: str, permissions: List[str],
                      expires_in_days: int = 30) -> str:
        """Create a new API key"""
        try:
            api_key = self._generate_api_key()
            
            self.api_keys[api_key] = {
                "user_id": user_id,
                "permissions": permissions,
                "created_at": datetime.now(),
                "expires_at": datetime.now() + timedelta(days=expires_in_days),
                "last_used": None
            }
            
            return api_key
        except Exception as e:
            logger.error(f"Error creating API key: {e}")
            return ""
    
    def _generate_api_key(self) -> str:
        """Generate a secure API key"""
        try:
            # Generate random bytes and create hash
            random_bytes = uuid.uuid4().bytes
            timestamp = str(int(time.time())).encode()
            
            key_data = random_bytes + timestamp
            api_key = hashlib.sha256(key_data).hexdigest()
            
            return f"ak_{api_key[:32]}"
        except Exception as e:
            logger.error(f"Error generating API key: {e}")
            return ""
    
    def block_ip(self, ip_address: str, reason: str = "suspicious_activity"):
        """Block an IP address"""
        try:
            with self.lock:
                self.blocked_ips.add(ip_address)
            
            self.audit_logger.log_security_event(
                ThreatType.UNAUTHORIZED_ACCESS,
                SecurityLevel.HIGH,
                ip_address,
                None,
                {"action": "ip_blocked", "reason": reason}
            )
            
            logger.warning(f"Blocked IP address: {ip_address} - {reason}")
        except Exception as e:
            logger.error(f"Error blocking IP: {e}")
    
    def unblock_ip(self, ip_address: str):
        """Unblock an IP address"""
        try:
            with self.lock:
                self.blocked_ips.discard(ip_address)
            
            logger.info(f"Unblocked IP address: {ip_address}")
        except Exception as e:
            logger.error(f"Error unblocking IP: {e}")
    
    def detect_suspicious_activity(self, source_ip: str, user_id: Optional[str] = None):
        """Detect and respond to suspicious activity"""
        try:
            # Count recent events from this source
            recent_events = [
                event for event in self.audit_logger.security_events
                if event.source_ip == source_ip and 
                event.timestamp >= datetime.now() - timedelta(hours=1)
            ]
            
            if len(recent_events) >= self.suspicious_activity_threshold:
                # Block IP for suspicious activity
                self.block_ip(source_ip, "excessive_security_events")
                
                self.audit_logger.log_security_event(
                    ThreatType.SUSPICIOUS_ACTIVITY,
                    SecurityLevel.CRITICAL,
                    source_ip,
                    user_id,
                    {"event_count": len(recent_events), "threshold": self.suspicious_activity_threshold}
                )
        except Exception as e:
            logger.error(f"Error detecting suspicious activity: {e}")
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status"""
        try:
            return {
                "security_enabled": self.security_enabled,
                "blocked_ips": len(self.blocked_ips),
                "active_api_keys": len(self.api_keys),
                "recent_events": len([
                    event for event in self.audit_logger.security_events
                    if event.timestamp >= datetime.now() - timedelta(hours=24)
                ]),
                "threat_statistics": self.audit_logger.get_threat_statistics(24)
            }
        except Exception as e:
            logger.error(f"Error getting security status: {e}")
            return {}

def secure_endpoint(endpoint_name: str):
    """Decorator for securing endpoints"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Extract security context
            security_context = kwargs.get('security_context', {})
            source_ip = security_context.get('source_ip', '127.0.0.1')
            user_id = security_context.get('user_id')
            
            # Validate request
            validation_result = ab_security_manager.validate_request(
                data=kwargs.get('data'),
                source_ip=source_ip,
                user_id=user_id,
                endpoint=endpoint_name
            )
            
            if not validation_result["valid"]:
                return {"error": validation_result.get("error", "Security validation failed")}
            
            # Update kwargs with sanitized data
            if 'data' in kwargs:
                kwargs['data'] = validation_result["data"]
            
            # Call original function
            return func(*args, **kwargs)
        
        return wrapper
    return decorator

# Global security manager instance
ab_security_manager = ABSecurityManager()
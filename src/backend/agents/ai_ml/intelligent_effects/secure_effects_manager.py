"""
Secure Effects Manager
=====================

Security layer for the intelligent effects system.
Handles input validation, rate limiting, and secure processing.
"""

from typing import Dict, List, Any, Optional, Tuple
import hashlib
import hmac
import time
import logging
from dataclasses import dataclass
from enum import Enum
import json
import re

from .effect_engagement_mapper import EffectType, EffectApplication, EngagementMetrics

logger = logging.getLogger(__name__)


class SecurityLevel(Enum):
    """Security levels for different operations"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ThreatType(Enum):
    """Types of security threats"""
    MALICIOUS_PARAMETERS = "malicious_parameters"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    INVALID_INPUT = "invalid_input"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    DATA_INJECTION = "data_injection"


@dataclass
class SecurityEvent:
    """Security event record"""
    timestamp: float
    event_type: ThreatType
    severity: SecurityLevel
    source_ip: str
    user_id: Optional[str]
    details: Dict[str, Any]
    mitigated: bool


@dataclass
class RateLimitConfig:
    """Rate limiting configuration"""
    requests_per_minute: int
    requests_per_hour: int
    burst_limit: int
    cooldown_period: int


class EffectValidator:
    """Validates effect parameters and configurations"""
    
    def __init__(self):
        # Define safe parameter ranges
        self.safe_ranges = {
            'intensity': (0.0, 1.0),
            'duration': (0.1, 300.0),  # 0.1s to 5 minutes
            'start_time': (0.0, 7200.0),  # Up to 2 hours
            'opacity': (0.0, 1.0),
            'size': (0.1, 10.0),
            'angle': (0.0, 360.0),
            'radius': (0.0, 100.0),
            'threshold': (0.0, 1.0),
            'gamma': (0.1, 3.0),
            'hue': (0.0, 360.0),
            'brightness': (-1.0, 1.0),
            'contrast': (-1.0, 1.0),
            'saturation': (-1.0, 1.0)
        }
        
        # Dangerous parameter patterns
        self.dangerous_patterns = [
            r'<script.*?>.*?</script>',
            r'javascript:',
            r'data:',
            r'vbscript:',
            r'onload=',
            r'onerror=',
            r'eval\(',
            r'exec\(',
            r'system\(',
            r'__import__',
            r'subprocess',
            r'os\.system'
        ]
        
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.dangerous_patterns]
    
    def validate_effect_application(self, effect: EffectApplication) -> Tuple[bool, List[str]]:
        """Validate an effect application"""
        errors = []
        
        # Validate effect type
        if not isinstance(effect.effect_type, EffectType):
            errors.append("Invalid effect type")
        
        # Validate basic parameters
        if not self._is_in_range(effect.intensity, self.safe_ranges['intensity']):
            errors.append(f"Intensity {effect.intensity} outside safe range {self.safe_ranges['intensity']}")
        
        if not self._is_in_range(effect.duration, self.safe_ranges['duration']):
            errors.append(f"Duration {effect.duration} outside safe range {self.safe_ranges['duration']}")
        
        if not self._is_in_range(effect.start_time, self.safe_ranges['start_time']):
            errors.append(f"Start time {effect.start_time} outside safe range {self.safe_ranges['start_time']}")
        
        # Validate parameters dict
        param_errors = self.validate_parameters(effect.parameters)
        errors.extend(param_errors)
        
        # Validate string fields
        string_fields = [effect.platform, effect.content_type]
        for field in string_fields:
            if not self._is_safe_string(field):
                errors.append(f"Potentially malicious content in string field: {field}")
        
        return len(errors) == 0, errors
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        """Validate effect parameters"""
        errors = []
        
        for key, value in parameters.items():
            # Check for dangerous parameter names
            if not self._is_safe_parameter_name(key):
                errors.append(f"Dangerous parameter name: {key}")
                continue
            
            # Validate parameter values
            if isinstance(value, str):
                if not self._is_safe_string(value):
                    errors.append(f"Potentially malicious content in parameter {key}: {value}")
            elif isinstance(value, (int, float)):
                if key in self.safe_ranges:
                    if not self._is_in_range(value, self.safe_ranges[key]):
                        errors.append(f"Parameter {key} value {value} outside safe range {self.safe_ranges[key]}")
                else:
                    # Generic numeric validation
                    if not self._is_safe_numeric(value):
                        errors.append(f"Unsafe numeric value for parameter {key}: {value}")
            elif isinstance(value, dict):
                # Recursively validate nested parameters
                nested_errors = self.validate_parameters(value)
                errors.extend([f"{key}.{error}" for error in nested_errors])
        
        return errors
    
    def _is_in_range(self, value: float, range_tuple: Tuple[float, float]) -> bool:
        """Check if value is within safe range"""
        min_val, max_val = range_tuple
        return min_val <= value <= max_val
    
    def _is_safe_string(self, text: str) -> bool:
        """Check if string contains malicious patterns"""
        if not isinstance(text, str):
            return False
        
        # Check length
        if len(text) > 1000:  # Arbitrary but reasonable limit
            return False
        
        # Check for malicious patterns
        for pattern in self.compiled_patterns:
            if pattern.search(text):
                return False
        
        return True
    
    def _is_safe_parameter_name(self, name: str) -> bool:
        """Check if parameter name is safe"""
        # Only allow alphanumeric characters and underscores
        return bool(re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', name)) and len(name) <= 50
    
    def _is_safe_numeric(self, value: float) -> bool:
        """Check if numeric value is safe"""
        # Check for extreme values that might cause issues
        return abs(value) < 1e10 and not (value != value)  # NaN check


class RateLimiter:
    """Rate limiting for effect operations"""
    
    def __init__(self, config: RateLimitConfig):
        self.config = config
        self.request_history = {}  # {user_id: [(timestamp, request_type), ...]}
        self.blocked_users = {}  # {user_id: unblock_timestamp}
    
    def check_rate_limit(self, user_id: str, request_type: str = "effect_request") -> Tuple[bool, Optional[str]]:
        """Check if request is within rate limits"""
        current_time = time.time()
        
        # Check if user is temporarily blocked
        if user_id in self.blocked_users:
            if current_time < self.blocked_users[user_id]:
                remaining_time = int(self.blocked_users[user_id] - current_time)
                return False, f"User blocked for {remaining_time} more seconds"
            else:
                # Unblock user
                del self.blocked_users[user_id]
        
        # Initialize user history if not exists
        if user_id not in self.request_history:
            self.request_history[user_id] = []
        
        user_history = self.request_history[user_id]
        
        # Clean old requests (older than 1 hour)
        user_history[:] = [(ts, req_type) for ts, req_type in user_history 
                          if current_time - ts < 3600]
        
        # Count recent requests
        requests_last_minute = sum(1 for ts, _ in user_history 
                                 if current_time - ts < 60)
        requests_last_hour = len(user_history)
        
        # Check limits
        if requests_last_minute > self.config.requests_per_minute:
            self._block_user(user_id, current_time)
            return False, "Rate limit exceeded: too many requests per minute"
        
        if requests_last_hour > self.config.requests_per_hour:
            self._block_user(user_id, current_time)
            return False, "Rate limit exceeded: too many requests per hour"
        
        # Check burst limit (requests in last 10 seconds)
        requests_last_10s = sum(1 for ts, _ in user_history 
                               if current_time - ts < 10)
        if requests_last_10s > self.config.burst_limit:
            self._block_user(user_id, current_time)
            return False, "Rate limit exceeded: burst limit"
        
        # Add current request to history
        user_history.append((current_time, request_type))
        
        return True, None
    
    def _block_user(self, user_id: str, current_time: float):
        """Temporarily block a user"""
        self.blocked_users[user_id] = current_time + self.config.cooldown_period
        logger.warning(f"User {user_id} temporarily blocked for rate limit violation")


class SecurityAuditor:
    """Audits and logs security events"""
    
    def __init__(self, max_events: int = 10000):
        self.security_events = []
        self.max_events = max_events
        self.threat_counters = {threat_type: 0 for threat_type in ThreatType}
    
    def log_security_event(self, event: SecurityEvent):
        """Log a security event"""
        self.security_events.append(event)
        self.threat_counters[event.event_type] += 1
        
        # Limit event history
        if len(self.security_events) > self.max_events:
            self.security_events = self.security_events[-self.max_events:]
        
        # Log based on severity
        if event.severity == SecurityLevel.CRITICAL:
            logger.critical(f"CRITICAL security event: {event.event_type} from {event.source_ip}")
        elif event.severity == SecurityLevel.HIGH:
            logger.error(f"HIGH security event: {event.event_type} from {event.source_ip}")
        elif event.severity == SecurityLevel.MEDIUM:
            logger.warning(f"MEDIUM security event: {event.event_type} from {event.source_ip}")
        else:
            logger.info(f"LOW security event: {event.event_type} from {event.source_ip}")
    
    def get_security_summary(self) -> Dict[str, Any]:
        """Get security event summary"""
        recent_events = [event for event in self.security_events 
                        if time.time() - event.timestamp < 3600]  # Last hour
        
        return {
            'total_events': len(self.security_events),
            'recent_events': len(recent_events),
            'threat_counters': self.threat_counters.copy(),
            'critical_events': len([e for e in recent_events 
                                  if e.severity == SecurityLevel.CRITICAL]),
            'unique_sources': len(set(e.source_ip for e in recent_events))
        }


class SecureEffectsManager:
    """Main security manager for effects system"""
    
    def __init__(self, rate_limit_config: Optional[RateLimitConfig] = None):
        """
        Initialize secure effects manager.
        
        Args:
            rate_limit_config: Rate limiting configuration
        """
        # Initialize components
        self.validator = EffectValidator()
        self.auditor = SecurityAuditor()
        
        # Default rate limiting
        if rate_limit_config is None:
            rate_limit_config = RateLimitConfig(
                requests_per_minute=60,
                requests_per_hour=1000,
                burst_limit=10,
                cooldown_period=300  # 5 minutes
            )
        
        self.rate_limiter = RateLimiter(rate_limit_config)
        
        # Security settings
        self.security_settings = {
            'require_authentication': True,
            'log_all_requests': True,
            'validate_all_inputs': True,
            'enable_rate_limiting': True,
            'block_suspicious_patterns': True
        }
        
        logger.info("Secure effects manager initialized")
    
    def secure_effect_request(self, effect: EffectApplication, 
                            user_id: str, source_ip: str,
                            additional_context: Optional[Dict[str, Any]] = None) -> Tuple[bool, str, Optional[EffectApplication]]:
        """
        Process effect request with security validation.
        
        Args:
            effect: Effect application to validate
            user_id: User identifier
            source_ip: Source IP address
            additional_context: Additional context for validation
            
        Returns:
            Tuple of (success, message, sanitized_effect)
        """
        current_time = time.time()
        
        try:
            # Rate limiting check
            if self.security_settings['enable_rate_limiting']:
                rate_ok, rate_message = self.rate_limiter.check_rate_limit(user_id, "effect_request")
                if not rate_ok:
                    self._log_security_event(
                        ThreatType.RATE_LIMIT_EXCEEDED,
                        SecurityLevel.MEDIUM,
                        source_ip, user_id,
                        {"message": rate_message}
                    )
                    return False, rate_message, None
            
            # Input validation
            if self.security_settings['validate_all_inputs']:
                valid, validation_errors = self.validator.validate_effect_application(effect)
                if not valid:
                    self._log_security_event(
                        ThreatType.INVALID_INPUT,
                        SecurityLevel.HIGH,
                        source_ip, user_id,
                        {"validation_errors": validation_errors}
                    )
                    return False, f"Validation failed: {'; '.join(validation_errors)}", None
            
            # Sanitize effect parameters
            sanitized_effect = self._sanitize_effect(effect)
            
            # Additional security checks
            security_check_result = self._perform_additional_security_checks(
                sanitized_effect, user_id, source_ip, additional_context
            )
            
            if not security_check_result[0]:
                return security_check_result
            
            # Log successful request
            if self.security_settings['log_all_requests']:
                self._log_security_event(
                    ThreatType.UNAUTHORIZED_ACCESS,  # Placeholder - using existing enum
                    SecurityLevel.LOW,
                    source_ip, user_id,
                    {"action": "effect_request_approved", "effect_type": effect.effect_type.value},
                    mitigated=True
                )
            
            return True, "Effect request approved", sanitized_effect
            
        except Exception as e:
            self._log_security_event(
                ThreatType.INVALID_INPUT,
                SecurityLevel.CRITICAL,
                source_ip, user_id,
                {"error": str(e), "exception_type": type(e).__name__}
            )
            logger.exception(f"Security error processing effect request: {e}")
            return False, "Internal security error", None
    
    def _sanitize_effect(self, effect: EffectApplication) -> EffectApplication:
        """Sanitize effect parameters"""
        # Clamp values to safe ranges
        sanitized_intensity = max(0.0, min(1.0, effect.intensity))
        sanitized_duration = max(0.1, min(300.0, effect.duration))
        sanitized_start_time = max(0.0, min(7200.0, effect.start_time))
        
        # Sanitize string fields
        sanitized_platform = self._sanitize_string(effect.platform)
        sanitized_content_type = self._sanitize_string(effect.content_type)
        
        # Sanitize parameters
        sanitized_parameters = self._sanitize_parameters(effect.parameters)
        
        return EffectApplication(
            effect_type=effect.effect_type,
            intensity=sanitized_intensity,
            start_time=sanitized_start_time,
            duration=sanitized_duration,
            parameters=sanitized_parameters,
            platform=sanitized_platform,
            content_type=sanitized_content_type
        )
    
    def _sanitize_string(self, text: str) -> str:
        """Sanitize string input"""
        if not isinstance(text, str):
            return ""
        
        # Remove potentially dangerous characters
        sanitized = re.sub(r'[<>&"\']', '', text)
        
        # Limit length
        sanitized = sanitized[:100]
        
        return sanitized
    
    def _sanitize_parameters(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize parameter dictionary"""
        sanitized = {}
        
        for key, value in parameters.items():
            # Sanitize key
            if not self.validator._is_safe_parameter_name(key):
                continue  # Skip dangerous parameter names
            
            # Sanitize value
            if isinstance(value, str):
                sanitized[key] = self._sanitize_string(value)
            elif isinstance(value, (int, float)):
                # Clamp to reasonable range
                sanitized[key] = max(-1000.0, min(1000.0, float(value)))
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_parameters(value)
            elif isinstance(value, bool):
                sanitized[key] = bool(value)
            # Skip other types
        
        return sanitized
    
    def _perform_additional_security_checks(self, effect: EffectApplication,
                                          user_id: str, source_ip: str,
                                          context: Optional[Dict[str, Any]]) -> Tuple[bool, str, Optional[EffectApplication]]:
        """Perform additional security checks"""
        
        # Check for resource exhaustion patterns
        if effect.duration > 60.0 and effect.intensity > 0.8:
            self._log_security_event(
                ThreatType.RESOURCE_EXHAUSTION,
                SecurityLevel.MEDIUM,
                source_ip, user_id,
                {"duration": effect.duration, "intensity": effect.intensity}
            )
            return False, "Effect configuration may cause resource exhaustion", None
        
        # Check for suspicious parameter combinations
        if self._has_suspicious_parameter_pattern(effect.parameters):
            self._log_security_event(
                ThreatType.MALICIOUS_PARAMETERS,
                SecurityLevel.HIGH,
                source_ip, user_id,
                {"parameters": effect.parameters}
            )
            return False, "Suspicious parameter pattern detected", None
        
        # Context-based checks
        if context:
            content_length = context.get('content_length', 0)
            if content_length > 10000000:  # 10MB limit
                self._log_security_event(
                    ThreatType.RESOURCE_EXHAUSTION,
                    SecurityLevel.HIGH,
                    source_ip, user_id,
                    {"content_length": content_length}
                )
                return False, "Content too large for processing", None
        
        return True, "Additional security checks passed", effect
    
    def _has_suspicious_parameter_pattern(self, parameters: Dict[str, Any]) -> bool:
        """Check for suspicious parameter patterns"""
        # Check for too many parameters (possible DoS)
        if len(parameters) > 50:
            return True
        
        # Check for deeply nested structures
        def check_depth(obj, current_depth=0):
            if current_depth > 10:  # Maximum nesting depth
                return True
            if isinstance(obj, dict):
                return any(check_depth(v, current_depth + 1) for v in obj.values())
            return False
        
        if check_depth(parameters):
            return True
        
        # Check for parameter names that suggest injection attempts
        suspicious_names = ['eval', 'exec', 'system', 'import', 'subprocess']
        for key in parameters.keys():
            if any(suspicious in str(key).lower() for suspicious in suspicious_names):
                return True
        
        return False
    
    def _log_security_event(self, threat_type: ThreatType, severity: SecurityLevel,
                          source_ip: str, user_id: Optional[str],
                          details: Dict[str, Any], mitigated: bool = False):
        """Log a security event"""
        event = SecurityEvent(
            timestamp=time.time(),
            event_type=threat_type,
            severity=severity,
            source_ip=source_ip,
            user_id=user_id,
            details=details,
            mitigated=mitigated
        )
        
        self.auditor.log_security_event(event)
    
    def validate_effect_metrics(self, metrics: EngagementMetrics,
                              user_id: str, source_ip: str) -> Tuple[bool, str]:
        """Validate engagement metrics submission"""
        try:
            # Validate metric values are in expected ranges
            metric_values = [
                metrics.retention_rate,
                metrics.completion_rate,
                metrics.replay_rate,
                metrics.share_rate,
                metrics.viral_score,
                metrics.platform_engagement
            ]
            
            for value in metric_values:
                if not (0.0 <= value <= 1.0):
                    self._log_security_event(
                        ThreatType.INVALID_INPUT,
                        SecurityLevel.MEDIUM,
                        source_ip, user_id,
                        {"invalid_metric_value": value}
                    )
                    return False, f"Invalid metric value: {value}"
            
            return True, "Metrics validation passed"
            
        except Exception as e:
            self._log_security_event(
                ThreatType.INVALID_INPUT,
                SecurityLevel.HIGH,
                source_ip, user_id,
                {"validation_error": str(e)}
            )
            return False, f"Metrics validation error: {e}"
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status"""
        return {
            'security_settings': self.security_settings,
            'rate_limiter_status': {
                'active_users': len(self.rate_limiter.request_history),
                'blocked_users': len(self.rate_limiter.blocked_users),
                'config': {
                    'requests_per_minute': self.rate_limiter.config.requests_per_minute,
                    'requests_per_hour': self.rate_limiter.config.requests_per_hour,
                    'burst_limit': self.rate_limiter.config.burst_limit
                }
            },
            'security_summary': self.auditor.get_security_summary(),
            'validator_ranges': self.validator.safe_ranges
        }
    
    def update_security_settings(self, new_settings: Dict[str, Any]):
        """Update security settings"""
        for key, value in new_settings.items():
            if key in self.security_settings:
                self.security_settings[key] = value
                logger.info(f"Updated security setting {key} to {value}")
    
    def generate_security_report(self, time_range_hours: int = 24) -> Dict[str, Any]:
        """Generate security report for specified time range"""
        cutoff_time = time.time() - (time_range_hours * 3600)
        recent_events = [
            event for event in self.auditor.security_events
            if event.timestamp >= cutoff_time
        ]
        
        # Categorize events by severity
        severity_counts = {level: 0 for level in SecurityLevel}
        threat_counts = {threat: 0 for threat in ThreatType}
        
        for event in recent_events:
            severity_counts[event.severity] += 1
            threat_counts[event.event_type] += 1
        
        # Top source IPs
        source_ips = {}
        for event in recent_events:
            source_ips[event.source_ip] = source_ips.get(event.source_ip, 0) + 1
        
        top_sources = sorted(source_ips.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            'time_range_hours': time_range_hours,
            'total_events': len(recent_events),
            'severity_breakdown': severity_counts,
            'threat_breakdown': threat_counts,
            'top_source_ips': top_sources,
            'blocked_users_count': len(self.rate_limiter.blocked_users),
            'recommendations': self._generate_security_recommendations(recent_events)
        }
    
    def _generate_security_recommendations(self, recent_events: List[SecurityEvent]) -> List[str]:
        """Generate security recommendations based on recent events"""
        recommendations = []
        
        # Check for high rate limit violations
        rate_limit_events = [e for e in recent_events if e.event_type == ThreatType.RATE_LIMIT_EXCEEDED]
        if len(rate_limit_events) > 100:
            recommendations.append("Consider tightening rate limits due to high violation count")
        
        # Check for critical events
        critical_events = [e for e in recent_events if e.severity == SecurityLevel.CRITICAL]
        if critical_events:
            recommendations.append("Investigate critical security events immediately")
        
        # Check for repeated invalid inputs from same sources
        source_violations = {}
        for event in recent_events:
            if event.event_type == ThreatType.INVALID_INPUT:
                source_violations[event.source_ip] = source_violations.get(event.source_ip, 0) + 1
        
        repeat_offenders = [ip for ip, count in source_violations.items() if count > 20]
        if repeat_offenders:
            recommendations.append(f"Consider blocking repeat offenders: {', '.join(repeat_offenders[:5])}")
        
        if not recommendations:
            recommendations.append("Security status is normal")
        
        return recommendations
"""
Secure Viral Intelligence System
================================

Security layer for viral intelligence engine with comprehensive validation,
rate limiting, authentication, and threat detection.
"""

import torch
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import logging
import time
from collections import defaultdict
import hashlib
import jwt
from datetime import datetime, timedelta

from ...security.adversarial_detector import AdversarialDetector
from ...security.pattern_rate_limiter import PatternRateLimiter
from ...security.pattern_input_validator import PatternInputValidator
from ...security.pattern_auth import PatternAuth
from backend.core.security.audit_logger import get_audit_logger

logger = logging.getLogger(__name__)


class ThreatLevel(Enum):
    """Threat level classifications."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityAction(Enum):
    """Security actions to take."""
    ALLOW = "allow"
    WARN = "warn"
    BLOCK = "block"
    QUARANTINE = "quarantine"


@dataclass
class SecurityThreat:
    """Detected security threat."""
    threat_type: str
    severity: ThreatLevel
    confidence: float
    description: str
    source_ip: Optional[str]
    user_id: Optional[str]
    timestamp: datetime
    evidence: Dict[str, Any]
    recommended_action: SecurityAction


@dataclass
class SecurityReport:
    """Security assessment report."""
    is_safe: bool
    threat_level: ThreatLevel
    threats_detected: List[SecurityThreat]
    security_score: float
    recommendations: List[str]
    action_taken: SecurityAction
    processing_time: float


class ViralIntelligenceSecurityManager:
    """Comprehensive security manager for viral intelligence system."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or self._get_default_config()
        
        # Initialize security components
        self.adversarial_detector = AdversarialDetector(
            sensitivity=self.config.get('adversarial_sensitivity', 0.9),
            enable_statistical_checks=True
        )
        
        self.rate_limiter = PatternRateLimiter(
            max_requests_per_minute=self.config.get('max_requests_per_minute', 100),
            max_requests_per_hour=self.config.get('max_requests_per_hour', 1000)
        )
        
        self.input_validator = PatternInputValidator(
            max_feature_size=self.config.get('max_feature_size', 1024),
            allowed_dtypes=[torch.float32, torch.float64]
        )
        
        self.auth_manager = PatternAuth(
            secret_key=self.config.get('secret_key', 'viral-intelligence-secret'),
            token_expiration=self.config.get('token_expiration', 3600)
        )
        
        self.audit_logger = get_audit_logger()
        
        # Threat detection systems
        self.threat_patterns = self._load_threat_patterns()
        self.suspicious_activities = defaultdict(list)
        self.blocked_ips = set()
        self.quarantined_users = set()
        
        # Security metrics
        self.security_metrics = {
            'total_requests': 0,
            'blocked_requests': 0,
            'threats_detected': 0,
            'false_positives': 0,
            'response_times': []
        }
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default security configuration."""
        return {
            'adversarial_sensitivity': 0.9,
            'max_requests_per_minute': 100,
            'max_requests_per_hour': 1000,
            'max_feature_size': 1024,
            'secret_key': 'viral-intelligence-secret',
            'token_expiration': 3600,
            'threat_threshold': 0.7,
            'auto_block_threshold': 0.9,
            'quarantine_duration': 3600,
            'max_concurrent_requests': 50,
            'input_sanitization': True,
            'content_filtering': True,
            'anomaly_detection': True
        }
    
    def _load_threat_patterns(self) -> Dict[str, List[str]]:
        """Load known threat patterns."""
        return {
            'adversarial_patterns': [
                'gradient_based_attack',
                'noise_injection',
                'feature_manipulation',
                'model_inversion'
            ],
            'abuse_patterns': [
                'spam_prediction_requests',
                'resource_exhaustion',
                'api_scraping',
                'unauthorized_access'
            ],
            'data_exfiltration': [
                'model_extraction',
                'pattern_extraction',
                'intelligence_harvesting'
            ]
        }
    
    def validate_request(self, request_data: Dict[str, Any], 
                        user_context: Optional[Dict[str, Any]] = None) -> SecurityReport:
        """Validate incoming request for security threats."""
        start_time = time.time()
        
        # Initialize security report
        threats_detected = []
        security_score = 1.0
        
        # Extract request information
        user_id = user_context.get('user_id') if user_context else None
        source_ip = user_context.get('ip_address') if user_context else None
        
        # Check if user/IP is blocked
        if self._is_blocked(user_id, source_ip):
            threat = SecurityThreat(
                threat_type="blocked_entity",
                severity=ThreatLevel.HIGH,
                confidence=1.0,
                description="Request from blocked user or IP",
                source_ip=source_ip,
                user_id=user_id,
                timestamp=datetime.now(),
                evidence={'blocked_entity': True},
                recommended_action=SecurityAction.BLOCK
            )
            threats_detected.append(threat)
            security_score = 0.0
        
        # Rate limiting check
        if not self.rate_limiter.check_rate_limit(user_id or source_ip or 'anonymous'):
            threat = SecurityThreat(
                threat_type="rate_limit_exceeded",
                severity=ThreatLevel.MEDIUM,
                confidence=1.0,
                description="Rate limit exceeded",
                source_ip=source_ip,
                user_id=user_id,
                timestamp=datetime.now(),
                evidence={'rate_limit': True},
                recommended_action=SecurityAction.WARN
            )
            threats_detected.append(threat)
            security_score *= 0.5
        
        # Input validation
        if 'content_features' in request_data:
            validation_result = self.input_validator.validate_input(
                request_data['content_features']
            )
            if not validation_result['is_valid']:
                threat = SecurityThreat(
                    threat_type="invalid_input",
                    severity=ThreatLevel.MEDIUM,
                    confidence=0.9,
                    description="Invalid input format or content",
                    source_ip=source_ip,
                    user_id=user_id,
                    timestamp=datetime.now(),
                    evidence=validation_result,
                    recommended_action=SecurityAction.BLOCK
                )
                threats_detected.append(threat)
                security_score *= 0.3
        
        # Adversarial detection
        if 'content_features' in request_data:
            content_features = request_data['content_features']
            if isinstance(content_features, (list, np.ndarray)):
                content_features = torch.tensor(content_features, dtype=torch.float32)
            
            is_safe, adversarial_report = self.adversarial_detector.validate_input(content_features)
            if not is_safe:
                threat = SecurityThreat(
                    threat_type="adversarial_attack",
                    severity=ThreatLevel.HIGH,
                    confidence=adversarial_report.get('confidence', 0.8),
                    description="Adversarial attack detected",
                    source_ip=source_ip,
                    user_id=user_id,
                    timestamp=datetime.now(),
                    evidence=adversarial_report,
                    recommended_action=SecurityAction.BLOCK
                )
                threats_detected.append(threat)
                security_score *= 0.1
        
        # Pattern abuse detection
        abuse_threats = self._detect_abuse_patterns(request_data, user_context)
        threats_detected.extend(abuse_threats)
        
        # Anomaly detection
        anomaly_threats = self._detect_anomalies(request_data, user_context)
        threats_detected.extend(anomaly_threats)
        
        # Update security score based on threats
        for threat in abuse_threats + anomaly_threats:
            if threat.severity == ThreatLevel.CRITICAL:
                security_score *= 0.0
            elif threat.severity == ThreatLevel.HIGH:
                security_score *= 0.2
            elif threat.severity == ThreatLevel.MEDIUM:
                security_score *= 0.6
        
        # Determine overall threat level
        if security_score > 0.8:
            threat_level = ThreatLevel.LOW
        elif security_score > 0.5:
            threat_level = ThreatLevel.MEDIUM
        elif security_score > 0.2:
            threat_level = ThreatLevel.HIGH
        else:
            threat_level = ThreatLevel.CRITICAL
        
        # Determine action
        action = self._determine_action(threat_level, threats_detected)
        
        # Apply action
        if action == SecurityAction.BLOCK:
            self._block_entity(user_id, source_ip)
        elif action == SecurityAction.QUARANTINE:
            self._quarantine_user(user_id)
        
        # Generate recommendations
        recommendations = self._generate_security_recommendations(threats_detected)
        
        # Log security event
        self._log_security_event(threats_detected, action, user_context)
        
        # Update metrics
        self._update_security_metrics(threats_detected, time.time() - start_time)
        
        return SecurityReport(
            is_safe=security_score > self.config.get('threat_threshold', 0.7),
            threat_level=threat_level,
            threats_detected=threats_detected,
            security_score=security_score,
            recommendations=recommendations,
            action_taken=action,
            processing_time=time.time() - start_time
        )
    
    def _is_blocked(self, user_id: Optional[str], source_ip: Optional[str]) -> bool:
        """Check if user or IP is blocked."""
        if user_id and user_id in self.quarantined_users:
            return True
        if source_ip and source_ip in self.blocked_ips:
            return True
        return False
    
    def _detect_abuse_patterns(self, request_data: Dict[str, Any], 
                              user_context: Optional[Dict[str, Any]]) -> List[SecurityThreat]:
        """Detect abuse patterns in request."""
        threats = []
        
        # Check for spam patterns
        if self._is_spam_request(request_data, user_context):
            threats.append(SecurityThreat(
                threat_type="spam_request",
                severity=ThreatLevel.MEDIUM,
                confidence=0.8,
                description="Spam request pattern detected",
                source_ip=user_context.get('ip_address') if user_context else None,
                user_id=user_context.get('user_id') if user_context else None,
                timestamp=datetime.now(),
                evidence={'spam_indicators': True},
                recommended_action=SecurityAction.WARN
            ))
        
        # Check for resource exhaustion attempts
        if self._is_resource_exhaustion(request_data, user_context):
            threats.append(SecurityThreat(
                threat_type="resource_exhaustion",
                severity=ThreatLevel.HIGH,
                confidence=0.9,
                description="Resource exhaustion attempt detected",
                source_ip=user_context.get('ip_address') if user_context else None,
                user_id=user_context.get('user_id') if user_context else None,
                timestamp=datetime.now(),
                evidence={'resource_exhaustion': True},
                recommended_action=SecurityAction.BLOCK
            ))
        
        return threats
    
    def _detect_anomalies(self, request_data: Dict[str, Any], 
                         user_context: Optional[Dict[str, Any]]) -> List[SecurityThreat]:
        """Detect anomalous patterns in request."""
        threats = []
        
        # Check for unusual request patterns
        if self._is_unusual_pattern(request_data, user_context):
            threats.append(SecurityThreat(
                threat_type="unusual_pattern",
                severity=ThreatLevel.MEDIUM,
                confidence=0.7,
                description="Unusual request pattern detected",
                source_ip=user_context.get('ip_address') if user_context else None,
                user_id=user_context.get('user_id') if user_context else None,
                timestamp=datetime.now(),
                evidence={'unusual_pattern': True},
                recommended_action=SecurityAction.WARN
            ))
        
        # Check for model probing attempts
        if self._is_model_probing(request_data, user_context):
            threats.append(SecurityThreat(
                threat_type="model_probing",
                severity=ThreatLevel.HIGH,
                confidence=0.85,
                description="Model probing attempt detected",
                source_ip=user_context.get('ip_address') if user_context else None,
                user_id=user_context.get('user_id') if user_context else None,
                timestamp=datetime.now(),
                evidence={'model_probing': True},
                recommended_action=SecurityAction.BLOCK
            ))
        
        return threats
    
    def _is_spam_request(self, request_data: Dict[str, Any], 
                        user_context: Optional[Dict[str, Any]]) -> bool:
        """Check if request appears to be spam."""
        # Simple spam detection logic
        if not user_context:
            return False
        
        user_id = user_context.get('user_id', 'anonymous')
        current_time = time.time()
        
        # Check request frequency
        recent_requests = [
            timestamp for timestamp in self.suspicious_activities[user_id]
            if current_time - timestamp < 60  # Last minute
        ]
        
        return len(recent_requests) > 20  # More than 20 requests per minute
    
    def _is_resource_exhaustion(self, request_data: Dict[str, Any], 
                               user_context: Optional[Dict[str, Any]]) -> bool:
        """Check for resource exhaustion attempts."""
        # Check for unusually large requests
        if 'content_features' in request_data:
            features = request_data['content_features']
            if isinstance(features, (list, np.ndarray, torch.Tensor)):
                size = np.prod(np.array(features).shape) if isinstance(features, (list, np.ndarray)) else features.numel()
                return size > self.config.get('max_feature_size', 1024) * 10
        
        return False
    
    def _is_unusual_pattern(self, request_data: Dict[str, Any], 
                           user_context: Optional[Dict[str, Any]]) -> bool:
        """Check for unusual request patterns."""
        # Simple heuristic for unusual patterns
        if 'content_features' in request_data:
            features = request_data['content_features']
            if isinstance(features, (list, np.ndarray)):
                features = np.array(features)
                # Check for unusual statistical properties
                if np.any(np.abs(features) > 100):  # Unusually large values
                    return True
                if np.std(features) > 50:  # Unusually high variance
                    return True
        
        return False
    
    def _is_model_probing(self, request_data: Dict[str, Any], 
                         user_context: Optional[Dict[str, Any]]) -> bool:
        """Check for model probing attempts."""
        # Check for systematic probing patterns
        if not user_context:
            return False
        
        user_id = user_context.get('user_id', 'anonymous')
        
        # Check for sequential requests with slight variations
        if len(self.suspicious_activities[user_id]) > 10:
            # Simple check for systematic probing
            return len(set(self.suspicious_activities[user_id])) < len(self.suspicious_activities[user_id]) * 0.8
        
        return False
    
    def _determine_action(self, threat_level: ThreatLevel, 
                         threats: List[SecurityThreat]) -> SecurityAction:
        """Determine security action based on threat level."""
        if threat_level == ThreatLevel.CRITICAL:
            return SecurityAction.BLOCK
        elif threat_level == ThreatLevel.HIGH:
            # Check for critical threat types
            critical_threats = [t for t in threats if t.severity == ThreatLevel.CRITICAL]
            if critical_threats:
                return SecurityAction.QUARANTINE
            return SecurityAction.BLOCK
        elif threat_level == ThreatLevel.MEDIUM:
            return SecurityAction.WARN
        else:
            return SecurityAction.ALLOW
    
    def _block_entity(self, user_id: Optional[str], source_ip: Optional[str]):
        """Block user or IP address."""
        if user_id:
            self.quarantined_users.add(user_id)
        if source_ip:
            self.blocked_ips.add(source_ip)
        
        # Log blocking action
        self.audit_logger.log_security_event(
            event_type="entity_blocked",
            user_id=user_id,
            details={'source_ip': source_ip}
        )
    
    def _quarantine_user(self, user_id: Optional[str]):
        """Quarantine user temporarily."""
        if user_id:
            self.quarantined_users.add(user_id)
            # Schedule removal from quarantine
            # In production, this would use a proper scheduler
            logger.info(f"User {user_id} quarantined temporarily")
    
    def _generate_security_recommendations(self, threats: List[SecurityThreat]) -> List[str]:
        """Generate security recommendations based on threats."""
        recommendations = []
        
        threat_types = [threat.threat_type for threat in threats]
        
        if 'adversarial_attack' in threat_types:
            recommendations.append("Implement additional adversarial detection measures")
        
        if 'rate_limit_exceeded' in threat_types:
            recommendations.append("Review rate limiting policies")
        
        if 'spam_request' in threat_types:
            recommendations.append("Implement CAPTCHA or additional verification")
        
        if 'resource_exhaustion' in threat_types:
            recommendations.append("Implement resource usage monitoring")
        
        if 'model_probing' in threat_types:
            recommendations.append("Add query obfuscation and rate limiting")
        
        return recommendations
    
    def _log_security_event(self, threats: List[SecurityThreat], 
                           action: SecurityAction, 
                           user_context: Optional[Dict[str, Any]]):
        """Log security event."""
        event_data = {
            'threats_count': len(threats),
            'threat_types': [t.threat_type for t in threats],
            'action_taken': action.value,
            'user_id': user_context.get('user_id') if user_context else None,
            'source_ip': user_context.get('ip_address') if user_context else None,
            'timestamp': datetime.now().isoformat()
        }
        
        self.audit_logger.log_security_event(
            event_type="viral_intelligence_security_check",
            details=event_data
        )
    
    def _update_security_metrics(self, threats: List[SecurityThreat], processing_time: float):
        """Update security metrics."""
        self.security_metrics['total_requests'] += 1
        self.security_metrics['threats_detected'] += len(threats)
        self.security_metrics['response_times'].append(processing_time)
        
        # Keep only recent response times
        if len(self.security_metrics['response_times']) > 1000:
            self.security_metrics['response_times'] = self.security_metrics['response_times'][-1000:]
    
    def authenticate_user(self, token: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Authenticate user token."""
        try:
            payload = jwt.decode(token, self.config['secret_key'], algorithms=['HS256'])
            user_id = payload.get('user_id')
            
            # Check if user is quarantined
            if user_id and user_id in self.quarantined_users:
                return False, None
            
            return True, payload
        except jwt.ExpiredSignatureError:
            return False, None
        except jwt.InvalidTokenError:
            return False, None
    
    def generate_token(self, user_id: str, permissions: List[str] = None) -> str:
        """Generate authentication token."""
        payload = {
            'user_id': user_id,
            'permissions': permissions or ['viral_intelligence_read'],
            'exp': datetime.utcnow() + timedelta(seconds=self.config['token_expiration'])
        }
        
        return jwt.encode(payload, self.config['secret_key'], algorithm='HS256')
    
    def sanitize_input(self, input_data: Any) -> Any:
        """Sanitize input data."""
        if isinstance(input_data, dict):
            return {k: self.sanitize_input(v) for k, v in input_data.items()}
        elif isinstance(input_data, list):
            return [self.sanitize_input(item) for item in input_data]
        elif isinstance(input_data, str):
            # Remove potentially harmful characters
            return input_data.replace('<', '').replace('>', '').replace('&', '')
        elif isinstance(input_data, (int, float)):
            # Clamp to reasonable ranges
            return max(-1000, min(1000, input_data))
        else:
            return input_data
    
    def get_security_metrics(self) -> Dict[str, Any]:
        """Get security metrics."""
        return {
            'total_requests': self.security_metrics['total_requests'],
            'blocked_requests': self.security_metrics['blocked_requests'],
            'threats_detected': self.security_metrics['threats_detected'],
            'threat_rate': self.security_metrics['threats_detected'] / max(1, self.security_metrics['total_requests']),
            'avg_response_time': np.mean(self.security_metrics['response_times']) if self.security_metrics['response_times'] else 0,
            'blocked_ips_count': len(self.blocked_ips),
            'quarantined_users_count': len(self.quarantined_users)
        }
    
    def reset_security_state(self):
        """Reset security state (for testing purposes)."""
        self.blocked_ips.clear()
        self.quarantined_users.clear()
        self.suspicious_activities.clear()
        self.security_metrics = {
            'total_requests': 0,
            'blocked_requests': 0,
            'threats_detected': 0,
            'false_positives': 0,
            'response_times': []
        }
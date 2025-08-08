"""
Platform Intelligence Security Manager
======================================

Comprehensive security layer for platform intelligence system with input validation,
rate limiting, adversarial detection, audit logging, and threat prevention.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import logging
import hashlib
import json
import time
import threading
from collections import defaultdict, deque
import re
import uuid
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig
from .algorithm_understanding import Platform

logger = logging.getLogger(__name__)


class SecurityLevel(Enum):
    """Security threat levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ThreatType(Enum):
    """Types of security threats."""
    ADVERSARIAL_INPUT = "adversarial_input"
    INJECTION_ATTACK = "injection_attack"
    RATE_LIMIT_VIOLATION = "rate_limit_violation"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    DATA_POISONING = "data_poisoning"
    MODEL_EXTRACTION = "model_extraction"
    PRIVACY_VIOLATION = "privacy_violation"
    MALICIOUS_PATTERN = "malicious_pattern"


@dataclass
class SecurityThreat:
    """Security threat detection result."""
    threat_id: str
    threat_type: ThreatType
    severity_level: SecurityLevel
    source_ip: Optional[str]
    user_agent: Optional[str]
    request_data: Dict[str, Any]
    confidence: float
    risk_score: float
    detection_method: str
    timestamp: datetime
    additional_info: Dict[str, Any]


@dataclass
class SecurityEvent:
    """Security event for audit logging."""
    event_id: str
    event_type: str
    user_id: Optional[str]
    session_id: Optional[str]
    source_ip: Optional[str]
    action: str
    resource: str
    result: str
    risk_score: float
    timestamp: datetime
    metadata: Dict[str, Any]


@dataclass
class RateLimitConfig:
    """Rate limiting configuration."""
    max_requests_per_minute: int
    max_requests_per_hour: int
    max_requests_per_day: int
    burst_allowance: int
    cooldown_period: int  # seconds


class InputValidator:
    """Input validation and sanitization."""
    
    def __init__(self):
        # Dangerous patterns to detect
        self.dangerous_patterns = [
            r'<script[^>]*>.*?</script>',  # Script tags
            r'javascript:',  # JavaScript protocol
            r'on\w+\s*=',  # Event handlers
            r'eval\s*\(',  # eval() calls
            r'exec\s*\(',  # exec() calls
            r'import\s+',  # import statements
            r'__import__',  # __import__ calls
            r'\.\./',  # Directory traversal
            r'[;|&`$]',  # Command injection
            r'(DROP|DELETE|INSERT|UPDATE|CREATE|ALTER)\s+',  # SQL injection
            r'UNION\s+SELECT',  # SQL union
            r'0x[0-9a-fA-F]+',  # Hex encoded strings
            r'%[0-9a-fA-F]{2}',  # URL encoded strings
        ]
        
        # Compile patterns for efficiency
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.dangerous_patterns]
        
        # Maximum input sizes
        self.max_sizes = {
            'text': 10000,
            'json': 100000,
            'array': 1000,
            'object': 500
        }
    
    def validate_input(self, input_data: Any, input_type: str = 'text') -> Tuple[bool, List[str]]:
        """Validate input data for security threats."""
        errors = []
        
        try:
            # Check input size
            if not self._check_input_size(input_data, input_type):
                errors.append(f"Input size exceeds limit for type {input_type}")
            
            # Check for dangerous patterns
            if isinstance(input_data, str):
                for pattern in self.compiled_patterns:
                    if pattern.search(input_data):
                        errors.append(f"Dangerous pattern detected: {pattern.pattern}")
            
            # Check nested structures
            elif isinstance(input_data, dict):
                for key, value in input_data.items():
                    if isinstance(value, str):
                        for pattern in self.compiled_patterns:
                            if pattern.search(value):
                                errors.append(f"Dangerous pattern in key '{key}': {pattern.pattern}")
            
            elif isinstance(input_data, list):
                for i, item in enumerate(input_data):
                    if isinstance(item, str):
                        for pattern in self.compiled_patterns:
                            if pattern.search(item):
                                errors.append(f"Dangerous pattern in item {i}: {pattern.pattern}")
            
            # Additional validation
            if not self._validate_data_types(input_data):
                errors.append("Invalid data types detected")
            
            return len(errors) == 0, errors
            
        except Exception as e:
            logger.error(f"Error validating input: {str(e)}")
            return False, [f"Validation error: {str(e)}"]
    
    def sanitize_input(self, input_data: Any) -> Any:
        """Sanitize input data."""
        if isinstance(input_data, str):
            # Remove or escape dangerous characters
            sanitized = re.sub(r'[<>"\']', '', input_data)
            sanitized = re.sub(r'[;&|`$]', '', sanitized)
            return sanitized.strip()
        
        elif isinstance(input_data, dict):
            return {key: self.sanitize_input(value) for key, value in input_data.items()}
        
        elif isinstance(input_data, list):
            return [self.sanitize_input(item) for item in input_data]
        
        return input_data
    
    def _check_input_size(self, input_data: Any, input_type: str) -> bool:
        """Check if input size is within limits."""
        max_size = self.max_sizes.get(input_type, 1000)
        
        if isinstance(input_data, str):
            return len(input_data) <= max_size
        elif isinstance(input_data, (dict, list)):
            return len(str(input_data)) <= max_size
        
        return True
    
    def _validate_data_types(self, input_data: Any) -> bool:
        """Validate data types."""
        # Check for allowed types
        allowed_types = (str, int, float, bool, list, dict, type(None))
        
        if not isinstance(input_data, allowed_types):
            return False
        
        if isinstance(input_data, dict):
            for key, value in input_data.items():
                if not isinstance(key, str) or not self._validate_data_types(value):
                    return False
        
        elif isinstance(input_data, list):
            for item in input_data:
                if not self._validate_data_types(item):
                    return False
        
        return True


class RateLimiter:
    """Rate limiting system."""
    
    def __init__(self, config: RateLimitConfig):
        self.config = config
        self.request_history = defaultdict(lambda: {
            'minute': deque(),
            'hour': deque(),
            'day': deque(),
            'violations': 0,
            'last_violation': None
        })
        self.lock = threading.Lock()
    
    def is_allowed(self, client_id: str, current_time: float = None) -> Tuple[bool, str]:
        """Check if request is allowed based on rate limits."""
        if current_time is None:
            current_time = time.time()
        
        with self.lock:
            client_history = self.request_history[client_id]
            
            # Clean old requests
            self._clean_old_requests(client_history, current_time)
            
            # Check if client is in cooldown
            if client_history['last_violation']:
                time_since_violation = current_time - client_history['last_violation']
                if time_since_violation < self.config.cooldown_period:
                    return False, f"In cooldown for {self.config.cooldown_period - time_since_violation:.0f} seconds"
            
            # Check rate limits
            if len(client_history['minute']) >= self.config.max_requests_per_minute:
                client_history['violations'] += 1
                client_history['last_violation'] = current_time
                return False, "Rate limit exceeded: requests per minute"
            
            if len(client_history['hour']) >= self.config.max_requests_per_hour:
                client_history['violations'] += 1
                client_history['last_violation'] = current_time
                return False, "Rate limit exceeded: requests per hour"
            
            if len(client_history['day']) >= self.config.max_requests_per_day:
                client_history['violations'] += 1
                client_history['last_violation'] = current_time
                return False, "Rate limit exceeded: requests per day"
            
            # Add current request
            client_history['minute'].append(current_time)
            client_history['hour'].append(current_time)
            client_history['day'].append(current_time)
            
            return True, "Request allowed"
    
    def _clean_old_requests(self, client_history: Dict, current_time: float):
        """Clean old requests from history."""
        # Clean minute requests
        while (client_history['minute'] and 
               current_time - client_history['minute'][0] > 60):
            client_history['minute'].popleft()
        
        # Clean hour requests
        while (client_history['hour'] and 
               current_time - client_history['hour'][0] > 3600):
            client_history['hour'].popleft()
        
        # Clean day requests
        while (client_history['day'] and 
               current_time - client_history['day'][0] > 86400):
            client_history['day'].popleft()
    
    def get_client_stats(self, client_id: str) -> Dict[str, Any]:
        """Get client request statistics."""
        with self.lock:
            client_history = self.request_history[client_id]
            current_time = time.time()
            self._clean_old_requests(client_history, current_time)
            
            return {
                'requests_this_minute': len(client_history['minute']),
                'requests_this_hour': len(client_history['hour']),
                'requests_this_day': len(client_history['day']),
                'violations': client_history['violations'],
                'last_violation': client_history['last_violation'],
                'in_cooldown': (
                    client_history['last_violation'] and 
                    current_time - client_history['last_violation'] < self.config.cooldown_period
                )
            }


class AdversarialDetector(nn.Module):
    """Neural network for adversarial input detection."""
    
    def __init__(self, input_dim: int = 512, hidden_dim: int = 256):
        super().__init__()
        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        
        # Feature extraction network
        self.feature_extractor = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.ReLU()
        )
        
        # Adversarial detection head
        self.adversarial_detector = nn.Sequential(
            nn.Linear(hidden_dim // 4, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Pattern anomaly detector
        self.anomaly_detector = nn.Sequential(
            nn.Linear(hidden_dim // 4, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass for adversarial detection."""
        features = self.feature_extractor(x)
        
        adversarial_score = self.adversarial_detector(features)
        anomaly_score = self.anomaly_detector(features)
        
        return {
            'adversarial_score': adversarial_score,
            'anomaly_score': anomaly_score,
            'features': features
        }


class AuditLogger:
    """Audit logging system."""
    
    def __init__(self, log_file: str = "platform_intelligence_audit.log"):
        self.log_file = log_file
        self.logger = logging.getLogger("audit_logger")
        self.logger.setLevel(logging.INFO)
        
        # Create file handler
        handler = logging.FileHandler(log_file)
        handler.setLevel(logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        
        self.logger.addHandler(handler)
        
        # Event storage
        self.events = deque(maxlen=10000)  # Keep last 10,000 events
        self.lock = threading.Lock()
    
    def log_event(self, event: SecurityEvent):
        """Log security event."""
        with self.lock:
            # Add to memory storage
            self.events.append(event)
            
            # Log to file
            event_data = {
                'event_id': event.event_id,
                'event_type': event.event_type,
                'user_id': event.user_id,
                'session_id': event.session_id,
                'source_ip': event.source_ip,
                'action': event.action,
                'resource': event.resource,
                'result': event.result,
                'risk_score': event.risk_score,
                'timestamp': event.timestamp.isoformat(),
                'metadata': event.metadata
            }
            
            self.logger.info(json.dumps(event_data))
    
    def get_events(self, limit: int = 100, event_type: Optional[str] = None) -> List[SecurityEvent]:
        """Get recent security events."""
        with self.lock:
            events = list(self.events)
            
            if event_type:
                events = [event for event in events if event.event_type == event_type]
            
            return sorted(events, key=lambda x: x.timestamp, reverse=True)[:limit]
    
    def get_risk_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get risk summary for recent events."""
        with self.lock:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            recent_events = [
                event for event in self.events 
                if event.timestamp > cutoff_time
            ]
            
            if not recent_events:
                return {
                    'total_events': 0,
                    'avg_risk_score': 0.0,
                    'high_risk_events': 0,
                    'event_types': {}
                }
            
            # Calculate statistics
            total_events = len(recent_events)
            avg_risk_score = sum(event.risk_score for event in recent_events) / total_events
            high_risk_events = sum(1 for event in recent_events if event.risk_score > 0.7)
            
            # Event type distribution
            event_types = defaultdict(int)
            for event in recent_events:
                event_types[event.event_type] += 1
            
            return {
                'total_events': total_events,
                'avg_risk_score': avg_risk_score,
                'high_risk_events': high_risk_events,
                'event_types': dict(event_types),
                'time_period_hours': hours
            }


class DataEncryption:
    """Data encryption utilities."""
    
    def __init__(self, password: str = None):
        if password is None:
            password = os.environ.get('PLATFORM_INTEL_PASSWORD', 'default_password')
        
        # Generate key from password
        password_bytes = password.encode()
        salt = b'salt_1234567890'  # In production, use random salt
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password_bytes))
        self.cipher = Fernet(key)
    
    def encrypt_data(self, data: str) -> str:
        """Encrypt sensitive data."""
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data."""
        return self.cipher.decrypt(encrypted_data.encode()).decode()
    
    def hash_data(self, data: str) -> str:
        """Create hash of data."""
        return hashlib.sha256(data.encode()).hexdigest()


class PlatformIntelligenceSecurityManager(BaseModel):
    """Main security manager for platform intelligence system."""
    
    def __init__(self, config: ModelConfig):
        super().__init__(config)
        
        # Initialize security components
        self.input_validator = InputValidator()
        self.rate_limiter = RateLimiter(RateLimitConfig(
            max_requests_per_minute=100,
            max_requests_per_hour=1000,
            max_requests_per_day=10000,
            burst_allowance=20,
            cooldown_period=300  # 5 minutes
        ))
        self.audit_logger = AuditLogger()
        self.data_encryption = DataEncryption()
        
        # Initialize adversarial detector
        self.adversarial_detector = AdversarialDetector(
            input_dim=config.feature_dim,
            hidden_dim=256
        )
        
        # Security thresholds
        self.security_thresholds = {
            'adversarial_score': 0.7,
            'anomaly_score': 0.8,
            'risk_score': 0.6
        }
        
        # Active threats tracking
        self.active_threats = {}
        self.threat_history = deque(maxlen=1000)
        
        # Security metrics
        self.security_metrics = {
            'threats_detected': 0,
            'threats_blocked': 0,
            'false_positives': 0,
            'system_uptime': time.time()
        }
    
    def validate_request(self, request_data: Dict[str, Any], client_id: str,
                        source_ip: str = None, user_agent: str = None) -> Tuple[bool, List[str]]:
        """Validate incoming request for security threats."""
        errors = []
        
        try:
            # Check rate limiting
            is_allowed, rate_message = self.rate_limiter.is_allowed(client_id)
            if not is_allowed:
                errors.append(f"Rate limit: {rate_message}")
                self._log_security_event(
                    event_type="rate_limit_violation",
                    client_id=client_id,
                    source_ip=source_ip,
                    action="request_validation",
                    result="blocked",
                    risk_score=0.5,
                    metadata={"message": rate_message}
                )
            
            # Validate input data
            for key, value in request_data.items():
                is_valid, validation_errors = self.input_validator.validate_input(value)
                if not is_valid:
                    errors.extend([f"{key}: {error}" for error in validation_errors])
            
            # Detect adversarial inputs
            adversarial_threats = self.detect_adversarial_input(request_data)
            if adversarial_threats:
                errors.extend([f"Adversarial threat: {threat.threat_type.value}" 
                              for threat in adversarial_threats])
            
            # Log successful validation
            if not errors:
                self._log_security_event(
                    event_type="request_validation",
                    client_id=client_id,
                    source_ip=source_ip,
                    action="validate_request",
                    result="allowed",
                    risk_score=0.1,
                    metadata={"request_size": len(str(request_data))}
                )
            
            return len(errors) == 0, errors
            
        except Exception as e:
            logger.error(f"Error validating request: {str(e)}")
            return False, [f"Validation error: {str(e)}"]
    
    def detect_adversarial_input(self, input_data: Dict[str, Any]) -> List[SecurityThreat]:
        """Detect adversarial inputs using neural network."""
        threats = []
        
        try:
            # Convert input to tensor
            input_tensor = self._convert_to_tensor(input_data)
            
            # Run adversarial detection
            with torch.no_grad():
                detection_result = self.adversarial_detector(input_tensor)
            
            adversarial_score = detection_result['adversarial_score'].item()
            anomaly_score = detection_result['anomaly_score'].item()
            
            # Check thresholds
            if adversarial_score > self.security_thresholds['adversarial_score']:
                threat = SecurityThreat(
                    threat_id=str(uuid.uuid4()),
                    threat_type=ThreatType.ADVERSARIAL_INPUT,
                    severity_level=SecurityLevel.HIGH,
                    source_ip=None,
                    user_agent=None,
                    request_data=input_data,
                    confidence=adversarial_score,
                    risk_score=adversarial_score,
                    detection_method="neural_network",
                    timestamp=datetime.now(),
                    additional_info={"anomaly_score": anomaly_score}
                )
                threats.append(threat)
                self.security_metrics['threats_detected'] += 1
            
            if anomaly_score > self.security_thresholds['anomaly_score']:
                threat = SecurityThreat(
                    threat_id=str(uuid.uuid4()),
                    threat_type=ThreatType.MALICIOUS_PATTERN,
                    severity_level=SecurityLevel.MEDIUM,
                    source_ip=None,
                    user_agent=None,
                    request_data=input_data,
                    confidence=anomaly_score,
                    risk_score=anomaly_score,
                    detection_method="anomaly_detection",
                    timestamp=datetime.now(),
                    additional_info={"adversarial_score": adversarial_score}
                )
                threats.append(threat)
                self.security_metrics['threats_detected'] += 1
            
            # Store threats
            for threat in threats:
                self.active_threats[threat.threat_id] = threat
                self.threat_history.append(threat)
            
            return threats
            
        except Exception as e:
            logger.error(f"Error detecting adversarial input: {str(e)}")
            return []
    
    def sanitize_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize input data."""
        return self.input_validator.sanitize_input(data)
    
    def encrypt_sensitive_data(self, data: Dict[str, Any], 
                             sensitive_keys: List[str]) -> Dict[str, Any]:
        """Encrypt sensitive data fields."""
        encrypted_data = data.copy()
        
        for key in sensitive_keys:
            if key in encrypted_data:
                value = str(encrypted_data[key])
                encrypted_data[key] = self.data_encryption.encrypt_data(value)
        
        return encrypted_data
    
    def decrypt_sensitive_data(self, data: Dict[str, Any], 
                             sensitive_keys: List[str]) -> Dict[str, Any]:
        """Decrypt sensitive data fields."""
        decrypted_data = data.copy()
        
        for key in sensitive_keys:
            if key in decrypted_data:
                encrypted_value = decrypted_data[key]
                decrypted_data[key] = self.data_encryption.decrypt_data(encrypted_value)
        
        return decrypted_data
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status."""
        return {
            'active_threats': len(self.active_threats),
            'total_threats_detected': self.security_metrics['threats_detected'],
            'total_threats_blocked': self.security_metrics['threats_blocked'],
            'false_positives': self.security_metrics['false_positives'],
            'system_uptime_hours': (time.time() - self.security_metrics['system_uptime']) / 3600,
            'recent_risk_summary': self.audit_logger.get_risk_summary(),
            'security_thresholds': self.security_thresholds
        }
    
    def update_security_thresholds(self, new_thresholds: Dict[str, float]):
        """Update security detection thresholds."""
        self.security_thresholds.update(new_thresholds)
        
        self._log_security_event(
            event_type="security_configuration",
            client_id="system",
            source_ip="localhost",
            action="update_thresholds",
            result="success",
            risk_score=0.2,
            metadata={"new_thresholds": new_thresholds}
        )
    
    def get_threat_analysis(self, hours: int = 24) -> Dict[str, Any]:
        """Get threat analysis for specified time period."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_threats = [
            threat for threat in self.threat_history
            if threat.timestamp > cutoff_time
        ]
        
        if not recent_threats:
            return {
                'total_threats': 0,
                'threat_types': {},
                'severity_levels': {},
                'avg_risk_score': 0.0,
                'time_period_hours': hours
            }
        
        # Analyze threat patterns
        threat_types = defaultdict(int)
        severity_levels = defaultdict(int)
        
        for threat in recent_threats:
            threat_types[threat.threat_type.value] += 1
            severity_levels[threat.severity_level.value] += 1
        
        avg_risk_score = sum(threat.risk_score for threat in recent_threats) / len(recent_threats)
        
        return {
            'total_threats': len(recent_threats),
            'threat_types': dict(threat_types),
            'severity_levels': dict(severity_levels),
            'avg_risk_score': avg_risk_score,
            'time_period_hours': hours
        }
    
    def _convert_to_tensor(self, data: Dict[str, Any]) -> torch.Tensor:
        """Convert input data to tensor for neural network."""
        # Simple feature extraction
        features = []
        
        # Convert data to numerical features
        for key, value in data.items():
            if isinstance(value, (int, float)):
                features.append(float(value))
            elif isinstance(value, bool):
                features.append(1.0 if value else 0.0)
            elif isinstance(value, str):
                # Simple string features
                features.extend([
                    len(value),
                    value.count(' '),
                    value.count('\n'),
                    sum(1 for c in value if c.isdigit()),
                    sum(1 for c in value if c.isalpha()),
                    sum(1 for c in value if c in '!@#$%^&*()'),
                ])
            elif isinstance(value, list):
                features.extend([
                    len(value),
                    len(str(value))
                ])
            elif isinstance(value, dict):
                features.extend([
                    len(value),
                    len(str(value))
                ])
        
        # Pad or truncate to required dimension
        required_dim = self.adversarial_detector.input_dim
        while len(features) < required_dim:
            features.append(0.0)
        
        features = features[:required_dim]
        
        return torch.tensor(features, dtype=torch.float32).unsqueeze(0)
    
    def _log_security_event(self, event_type: str, client_id: str, source_ip: str,
                           action: str, result: str, risk_score: float,
                           metadata: Dict[str, Any]):
        """Log security event."""
        event = SecurityEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            user_id=client_id,
            session_id=None,
            source_ip=source_ip,
            action=action,
            resource="platform_intelligence",
            result=result,
            risk_score=risk_score,
            timestamp=datetime.now(),
            metadata=metadata
        )
        
        self.audit_logger.log_event(event)
    
    def export_security_logs(self, filepath: str, hours: int = 24):
        """Export security logs to file."""
        try:
            # Get recent events
            events = self.audit_logger.get_events(limit=10000)
            cutoff_time = datetime.now() - timedelta(hours=hours)
            filtered_events = [
                event for event in events
                if event.timestamp > cutoff_time
            ]
            
            # Convert to serializable format
            export_data = {
                'export_timestamp': datetime.now().isoformat(),
                'time_period_hours': hours,
                'total_events': len(filtered_events),
                'events': [
                    {
                        'event_id': event.event_id,
                        'event_type': event.event_type,
                        'user_id': event.user_id,
                        'session_id': event.session_id,
                        'source_ip': event.source_ip,
                        'action': event.action,
                        'resource': event.resource,
                        'result': event.result,
                        'risk_score': event.risk_score,
                        'timestamp': event.timestamp.isoformat(),
                        'metadata': event.metadata
                    }
                    for event in filtered_events
                ]
            }
            
            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            logger.info(f"Security logs exported to {filepath}")
            
        except Exception as e:
            logger.error(f"Error exporting security logs: {str(e)}")
    
    def generate_security_report(self) -> Dict[str, Any]:
        """Generate comprehensive security report."""
        return {
            'security_status': self.get_security_status(),
            'threat_analysis_24h': self.get_threat_analysis(24),
            'threat_analysis_7d': self.get_threat_analysis(168),
            'rate_limiting_stats': {
                'active_clients': len(self.rate_limiter.request_history),
                'total_violations': sum(
                    client['violations'] 
                    for client in self.rate_limiter.request_history.values()
                )
            },
            'audit_summary': self.audit_logger.get_risk_summary(),
            'security_configuration': {
                'thresholds': self.security_thresholds,
                'rate_limits': {
                    'max_requests_per_minute': self.rate_limiter.config.max_requests_per_minute,
                    'max_requests_per_hour': self.rate_limiter.config.max_requests_per_hour,
                    'max_requests_per_day': self.rate_limiter.config.max_requests_per_day
                }
            },
            'recommendations': self._generate_security_recommendations()
        }
    
    def _generate_security_recommendations(self) -> List[str]:
        """Generate security recommendations based on current status."""
        recommendations = []
        
        # Check threat levels
        threat_analysis = self.get_threat_analysis(24)
        if threat_analysis['total_threats'] > 10:
            recommendations.append("High threat activity detected - consider tightening security thresholds")
        
        # Check rate limiting
        if len(self.rate_limiter.request_history) > 1000:
            recommendations.append("High number of active clients - consider implementing IP-based rate limiting")
        
        # Check risk scores
        audit_summary = self.audit_logger.get_risk_summary()
        if audit_summary['avg_risk_score'] > 0.5:
            recommendations.append("Average risk score is high - review security policies")
        
        return recommendations
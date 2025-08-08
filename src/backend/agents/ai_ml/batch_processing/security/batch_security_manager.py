"""
Batch Processing Security Manager
===============================

Comprehensive security controls for Learning-Based Batch Processing system.
Integrates with existing security infrastructure to provide defense-in-depth protection.
"""

import asyncio
import hashlib
import logging
import time
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
import uuid
import json
import threading
from concurrent.futures import ThreadPoolExecutor

from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.rate_limiter import RateLimiter
from backend.python.core.security.distributed_rate_limiter import DistributedRateLimiter
from backend.core.security.audit_logger import AuditLogger, AuditEventType
from backend.agents.ai_ml.security.adversarial_detector import AdversarialDetector
from backend.agents.ai_ml.security.pattern_input_validator import PatternInputValidator
from backend.agents.ai_ml.security.pattern_encryption import PatternEncryption
from backend.agents.ai_ml.security.pattern_auth import PatternAuth
from backend.agents.ai_ml.security.pattern_audit_logger import PatternAuditLogger
from backend.video_processing.security.secure_video_handler import SecureVideoHandler

logger = logging.getLogger(__name__)

@dataclass
class SecurityContext:
    """Security context for batch processing operations"""
    user_id: str
    session_id: str
    permissions: Set[str] = field(default_factory=set)
    resource_quotas: Dict[str, int] = field(default_factory=dict)
    security_level: str = "standard"  # standard, enhanced, maximum
    created_at: datetime = field(default_factory=datetime.now)
    last_validated: datetime = field(default_factory=datetime.now)
    
@dataclass
class BatchSecurityPolicy:
    """Security policy for batch operations"""
    max_videos_per_batch: int = 50
    max_batch_size_gb: float = 10.0
    max_concurrent_batches: int = 5
    allowed_video_formats: Set[str] = field(default_factory=lambda: {'.mp4', '.mov', '.avi', '.mkv'})
    require_encryption: bool = True
    enable_audit_logging: bool = True
    rate_limit_per_hour: int = 100
    quarantine_suspicious: bool = True
    
@dataclass
class SecurityViolation:
    """Represents a security violation during batch processing"""
    violation_type: str
    severity: str  # low, medium, high, critical
    description: str
    context: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    batch_id: Optional[str] = None
    user_id: Optional[str] = None

class BatchSecurityManager:
    """
    Comprehensive security manager for batch processing operations.
    Provides authentication, authorization, input validation, rate limiting,
    encryption, and audit logging for all batch processing activities.
    """
    
    def __init__(self, 
                 security_policy: Optional[BatchSecurityPolicy] = None,
                 enable_distributed_limiting: bool = True):
        """
        Initialize batch security manager.
        
        Args:
            security_policy: Custom security policy (uses default if None)
            enable_distributed_limiting: Enable distributed rate limiting
        """
        self.policy = security_policy or BatchSecurityPolicy()
        self.enable_distributed_limiting = enable_distributed_limiting
        
        # Initialize security components
        self.input_validator = InputValidator()
        self.pattern_validator = PatternInputValidator()
        self.adversarial_detector = AdversarialDetector()
        self.pattern_encryption = PatternEncryption()
        self.pattern_auth = PatternAuth()
        self.audit_logger = AuditLogger()
        self.pattern_audit_logger = PatternAuditLogger()
        self.secure_video_handler = SecureVideoHandler()
        
        # Rate limiting
        if enable_distributed_limiting:
            self.rate_limiter = DistributedRateLimiter()
        else:
            self.rate_limiter = RateLimiter()
            
        # Active security contexts and monitoring
        self.active_contexts: Dict[str, SecurityContext] = {}
        self.active_batches: Dict[str, Dict[str, Any]] = {}
        self.security_violations: List[SecurityViolation] = []
        self.quarantined_items: Set[str] = set()
        
        # Security metrics
        self.security_metrics = {
            'total_validations': 0,
            'blocked_requests': 0,
            'violations_detected': 0,
            'successful_authentications': 0,
            'failed_authentications': 0
        }
        
        # Threading for background security tasks
        self.security_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="batch_security")
        self._security_monitoring_active = True
        self._start_security_monitoring()
        
        logger.info("Batch Security Manager initialized with comprehensive protection")
        
    def _start_security_monitoring(self):
        """Start background security monitoring tasks"""
        self.security_executor.submit(self._security_monitor_worker)
        self.security_executor.submit(self._cleanup_worker)
        
    def _security_monitor_worker(self):
        """Background worker for continuous security monitoring"""
        while self._security_monitoring_active:
            try:
                # Monitor active contexts for timeout/expiration
                self._validate_active_contexts()
                
                # Check for suspicious patterns in recent activities
                self._analyze_security_patterns()
                
                # Clean up old violations and quarantined items
                self._cleanup_old_violations()
                
                time.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in security monitoring: {e}")
                time.sleep(60)  # Wait longer on error
                
    def _cleanup_worker(self):
        """Background worker for cleanup tasks"""
        while self._security_monitoring_active:
            try:
                # Clean up expired contexts
                current_time = datetime.now()
                expired_contexts = [
                    ctx_id for ctx_id, ctx in self.active_contexts.items()
                    if (current_time - ctx.last_validated) > timedelta(hours=24)
                ]
                
                for ctx_id in expired_contexts:
                    del self.active_contexts[ctx_id]
                    logger.info(f"Cleaned up expired security context: {ctx_id}")
                    
                time.sleep(3600)  # Clean up every hour
                
            except Exception as e:
                logger.error(f"Error in cleanup worker: {e}")
                time.sleep(3600)
                
    async def authenticate_batch_request(self, 
                                       user_credentials: Dict[str, Any],
                                       request_context: Dict[str, Any]) -> Tuple[bool, Optional[SecurityContext]]:
        """
        Authenticate a batch processing request.
        
        Args:
            user_credentials: User authentication credentials
            request_context: Context information about the request
            
        Returns:
            Tuple of (is_authenticated, security_context)
        """
        try:
            # Validate input credentials
            if not self.input_validator.validate_dict(user_credentials, max_depth=3):
                self._record_violation(
                    "authentication_invalid_input",
                    "medium",
                    "Invalid authentication input format",
                    {"credentials_keys": list(user_credentials.keys())}
                )
                self.security_metrics['failed_authentications'] += 1
                return False, None
                
            # Use pattern authentication system
            auth_result = await self.pattern_auth.authenticate_user(
                user_credentials.get('username', ''),
                user_credentials.get('password', ''),
                user_credentials.get('api_key', ''),
                request_context
            )
            
            if not auth_result['authenticated']:
                self._record_violation(
                    "authentication_failed",
                    "medium",
                    f"Authentication failed: {auth_result.get('reason', 'Unknown')}",
                    {"username": user_credentials.get('username', 'unknown')}
                )
                self.security_metrics['failed_authentications'] += 1
                return False, None
                
            # Create security context
            security_context = SecurityContext(
                user_id=auth_result['user_id'],
                session_id=str(uuid.uuid4()),
                permissions=set(auth_result.get('permissions', [])),
                resource_quotas=auth_result.get('quotas', {}),
                security_level=auth_result.get('security_level', 'standard')
            )
            
            # Store active context
            self.active_contexts[security_context.session_id] = security_context
            
            # Log successful authentication
            await self.pattern_audit_logger.log_authentication_event(
                auth_result['user_id'],
                security_context.session_id,
                True,
                request_context
            )
            
            self.security_metrics['successful_authentications'] += 1
            logger.info(f"Successfully authenticated user {auth_result['user_id']} for batch processing")
            
            return True, security_context
            
        except Exception as e:
            logger.error(f"Error during batch authentication: {e}")
            self._record_violation(
                "authentication_error",
                "high",
                f"Authentication system error: {str(e)}",
                {"error": str(e)}
            )
            self.security_metrics['failed_authentications'] += 1
            return False, None
            
    async def authorize_batch_operation(self,
                                       security_context: SecurityContext,
                                       operation: str,
                                       resources: List[str]) -> Tuple[bool, Dict[str, Any]]:
        """
        Authorize a batch operation for the given security context.
        
        Args:
            security_context: User's security context
            operation: Operation being requested (submit_batch, cancel_batch, etc.)
            resources: List of resources being accessed
            
        Returns:
            Tuple of (is_authorized, authorization_details)
        """
        try:
            # Validate security context
            if not self._validate_security_context(security_context):
                return False, {"reason": "Invalid security context"}
                
            # Check operation permissions
            required_permission = f"batch_{operation}"
            if required_permission not in security_context.permissions:
                self._record_violation(
                    "authorization_denied",
                    "medium",
                    f"User lacks permission for operation: {operation}",
                    {
                        "user_id": security_context.user_id,
                        "operation": operation,
                        "required_permission": required_permission
                    }
                )
                return False, {"reason": f"Missing permission: {required_permission}"}
                
            # Check resource quotas
            quota_check = self._check_resource_quotas(security_context, operation, resources)
            if not quota_check['allowed']:
                self._record_violation(
                    "quota_exceeded",
                    "medium",
                    f"Resource quota exceeded for operation: {operation}",
                    {
                        "user_id": security_context.user_id,
                        "quota_violation": quota_check['violation']
                    }
                )
                return False, {"reason": f"Quota exceeded: {quota_check['violation']}"}
                
            # Rate limiting check
            rate_limit_key = f"batch_{security_context.user_id}"
            if not await self.rate_limiter.allow_request(
                rate_limit_key,
                limit=self.policy.rate_limit_per_hour,
                window=3600  # 1 hour
            ):
                self._record_violation(
                    "rate_limit_exceeded",
                    "medium",
                    "Rate limit exceeded for batch operations",
                    {"user_id": security_context.user_id}
                )
                return False, {"reason": "Rate limit exceeded"}
                
            # Log authorization success
            await self.pattern_audit_logger.log_authorization_event(
                security_context.user_id,
                security_context.session_id,
                operation,
                resources,
                True
            )
            
            return True, {
                "authorized": True,
                "quota_remaining": quota_check.get('remaining', {}),
                "security_level": security_context.security_level
            }
            
        except Exception as e:
            logger.error(f"Error during authorization: {e}")
            return False, {"reason": f"Authorization error: {str(e)}"}
            
    async def validate_batch_input(self,
                                  security_context: SecurityContext,
                                  batch_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate and sanitize batch processing input.
        
        Args:
            security_context: User's security context
            batch_data: Batch processing data to validate
            
        Returns:
            Tuple of (is_valid, validation_report)
        """
        validation_report = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'sanitized_data': {},
            'security_score': 1.0
        }
        
        try:
            self.security_metrics['total_validations'] += 1
            
            # Basic input validation
            if not self.input_validator.validate_dict(batch_data, max_depth=5):
                validation_report['errors'].append("Invalid batch data format")
                validation_report['is_valid'] = False
                
            # Validate video paths
            video_paths = batch_data.get('video_paths', [])
            if not isinstance(video_paths, list):
                validation_report['errors'].append("video_paths must be a list")
                validation_report['is_valid'] = False
            else:
                validated_paths = []
                for path in video_paths:
                    path_validation = await self._validate_video_path(path, security_context)
                    if path_validation['is_valid']:
                        validated_paths.append(path_validation['sanitized_path'])
                    else:
                        validation_report['errors'].extend(path_validation['errors'])
                        validation_report['is_valid'] = False
                        
                validation_report['sanitized_data']['video_paths'] = validated_paths
                
            # Validate batch size limits
            if len(video_paths) > self.policy.max_videos_per_batch:
                validation_report['errors'].append(
                    f"Batch size {len(video_paths)} exceeds limit of {self.policy.max_videos_per_batch}"
                )
                validation_report['is_valid'] = False
                
            # Validate platform target
            platform_target = batch_data.get('platform_target', 'general')
            if not self.input_validator.validate_string(platform_target, max_length=50):
                validation_report['errors'].append("Invalid platform_target")
                validation_report['is_valid'] = False
            else:
                validation_report['sanitized_data']['platform_target'] = platform_target
                
            # Validate optimization profile
            optimization_profile = batch_data.get('optimization_profile', 'balanced')
            allowed_profiles = {'balanced', 'quality', 'speed'}
            if optimization_profile not in allowed_profiles:
                validation_report['errors'].append(f"Invalid optimization_profile: {optimization_profile}")
                validation_report['is_valid'] = False
            else:
                validation_report['sanitized_data']['optimization_profile'] = optimization_profile
                
            # Adversarial detection on batch metadata
            if 'metadata' in batch_data:
                is_safe, adversarial_report = self.adversarial_detector.validate_input(
                    batch_data['metadata']
                )
                if not is_safe:
                    validation_report['errors'].append("Adversarial pattern detected in metadata")
                    validation_report['security_score'] *= adversarial_report['confidence']
                    validation_report['is_valid'] = False
                    
                    self._record_violation(
                        "adversarial_input",
                        "high",
                        "Adversarial pattern detected in batch metadata",
                        {
                            "user_id": security_context.user_id,
                            "detected_attacks": adversarial_report['detected_attacks']
                        }
                    )
                    
            # Calculate overall security score
            error_count = len(validation_report['errors'])
            warning_count = len(validation_report['warnings'])
            validation_report['security_score'] *= max(0.1, 1.0 - (error_count * 0.3 + warning_count * 0.1))
            
            # Log validation result
            await self.pattern_audit_logger.log_validation_event(
                security_context.user_id,
                security_context.session_id,
                "batch_input",
                validation_report['is_valid'],
                validation_report
            )
            
            if not validation_report['is_valid']:
                self.security_metrics['blocked_requests'] += 1
                
        except Exception as e:
            logger.error(f"Error during batch input validation: {e}")
            validation_report['is_valid'] = False
            validation_report['errors'].append(f"Validation error: {str(e)}")
            
        return validation_report['is_valid'], validation_report
        
    async def _validate_video_path(self,
                                  path: str,
                                  security_context: SecurityContext) -> Dict[str, Any]:
        """Validate a single video path for security"""
        validation_result = {
            'is_valid': True,
            'errors': [],
            'sanitized_path': path
        }
        
        try:
            # Basic path validation
            if not self.input_validator.validate_file_path(path):
                validation_result['errors'].append(f"Invalid file path: {path}")
                validation_result['is_valid'] = False
                return validation_result
                
            path_obj = Path(path)
            
            # Check file extension
            if path_obj.suffix.lower() not in self.policy.allowed_video_formats:
                validation_result['errors'].append(f"Unsupported video format: {path_obj.suffix}")
                validation_result['is_valid'] = False
                return validation_result
                
            # Check if file exists and is accessible
            if not path_obj.exists():
                validation_result['errors'].append(f"File not found: {path}")
                validation_result['is_valid'] = False
                return validation_result
                
            # Check file size
            file_size_gb = path_obj.stat().st_size / (1024**3)
            if file_size_gb > self.policy.max_batch_size_gb:
                validation_result['errors'].append(f"File too large: {file_size_gb:.2f}GB > {self.policy.max_batch_size_gb}GB")
                validation_result['is_valid'] = False
                return validation_result
                
            # Use secure video handler for additional validation
            secure_validation = await self.secure_video_handler.validate_video_file(path)
            if not secure_validation['is_valid']:
                validation_result['errors'].extend(secure_validation['errors'])
                validation_result['is_valid'] = False
                return validation_result
                
            # Sanitize path (resolve, normalize)
            validation_result['sanitized_path'] = str(path_obj.resolve())
            
        except Exception as e:
            logger.error(f"Error validating video path {path}: {e}")
            validation_result['errors'].append(f"Path validation error: {str(e)}")
            validation_result['is_valid'] = False
            
        return validation_result
        
    async def secure_batch_data(self,
                               security_context: SecurityContext,
                               batch_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Encrypt and secure batch processing data.
        
        Args:
            security_context: User's security context
            batch_data: Batch data to secure
            
        Returns:
            Encrypted and secured batch data
        """
        try:
            if not self.policy.require_encryption:
                return batch_data
                
            # Encrypt sensitive data
            secured_data = await self.pattern_encryption.encrypt_batch_data(
                batch_data,
                security_context.user_id,
                security_context.security_level
            )
            
            # Add security metadata
            secured_data['_security'] = {
                'encrypted': True,
                'user_id': security_context.user_id,
                'session_id': security_context.session_id,
                'timestamp': datetime.now().isoformat(),
                'security_level': security_context.security_level
            }
            
            logger.info(f"Secured batch data for user {security_context.user_id}")
            return secured_data
            
        except Exception as e:
            logger.error(f"Error securing batch data: {e}")
            raise
            
    async def monitor_batch_execution(self,
                                    batch_id: str,
                                    security_context: SecurityContext,
                                    execution_data: Dict[str, Any]):
        """
        Monitor batch execution for security issues.
        
        Args:
            batch_id: Batch job identifier
            security_context: User's security context
            execution_data: Current execution data
        """
        try:
            # Store batch monitoring data
            self.active_batches[batch_id] = {
                'user_id': security_context.user_id,
                'session_id': security_context.session_id,
                'start_time': datetime.now(),
                'last_update': datetime.now(),
                'execution_data': execution_data
            }
            
            # Monitor for suspicious patterns
            await self._analyze_execution_patterns(batch_id, execution_data)
            
            # Log monitoring event
            await self.pattern_audit_logger.log_batch_monitoring_event(
                batch_id,
                security_context.user_id,
                execution_data
            )
            
        except Exception as e:
            logger.error(f"Error monitoring batch execution {batch_id}: {e}")
            
    async def _analyze_execution_patterns(self,
                                        batch_id: str,
                                        execution_data: Dict[str, Any]):
        """Analyze execution patterns for security anomalies"""
        try:
            # Check for unusual resource usage
            cpu_usage = execution_data.get('cpu_usage', 0)
            memory_usage = execution_data.get('memory_usage', 0)
            gpu_usage = execution_data.get('gpu_usage', 0)
            
            # Detect resource abuse
            if cpu_usage > 90 or memory_usage > 90 or gpu_usage > 95:
                self._record_violation(
                    "resource_abuse",
                    "medium",
                    f"Unusual resource usage detected in batch {batch_id}",
                    {
                        "batch_id": batch_id,
                        "cpu_usage": cpu_usage,
                        "memory_usage": memory_usage,
                        "gpu_usage": gpu_usage
                    }
                )
                
            # Check processing time anomalies
            processing_time = execution_data.get('processing_time', 0)
            expected_time = execution_data.get('expected_time', 0)
            
            if expected_time > 0 and processing_time > expected_time * 3:
                self._record_violation(
                    "processing_anomaly",
                    "low",
                    f"Processing time anomaly in batch {batch_id}",
                    {
                        "batch_id": batch_id,
                        "processing_time": processing_time,
                        "expected_time": expected_time
                    }
                )
                
        except Exception as e:
            logger.error(f"Error analyzing execution patterns: {e}")
            
    def _validate_security_context(self, security_context: SecurityContext) -> bool:
        """Validate that a security context is still valid"""
        if not security_context:
            return False
            
        # Check if context exists and is not expired
        if security_context.session_id not in self.active_contexts:
            return False
            
        # Check if context is too old
        age = datetime.now() - security_context.last_validated
        if age > timedelta(hours=24):
            return False
            
        # Update last validated time
        security_context.last_validated = datetime.now()
        return True
        
    def _check_resource_quotas(self,
                              security_context: SecurityContext,
                              operation: str,
                              resources: List[str]) -> Dict[str, Any]:
        """Check if operation is within resource quotas"""
        result = {'allowed': True, 'remaining': {}}
        
        # Check video count quota
        if 'max_videos_per_hour' in security_context.resource_quotas:
            # This would check against actual usage tracking
            # For now, we'll just return the quota
            result['remaining']['videos'] = security_context.resource_quotas['max_videos_per_hour']
            
        # Check concurrent batch quota
        user_active_batches = sum(
            1 for batch_data in self.active_batches.values()
            if batch_data['user_id'] == security_context.user_id
        )
        
        if user_active_batches >= self.policy.max_concurrent_batches:
            result['allowed'] = False
            result['violation'] = f"Too many concurrent batches: {user_active_batches}"
            
        return result
        
    def _record_violation(self,
                         violation_type: str,
                         severity: str,
                         description: str,
                         context: Dict[str, Any]):
        """Record a security violation"""
        violation = SecurityViolation(
            violation_type=violation_type,
            severity=severity,
            description=description,
            context=context,
            batch_id=context.get('batch_id'),
            user_id=context.get('user_id')
        )
        
        self.security_violations.append(violation)
        self.security_metrics['violations_detected'] += 1
        
        # Log violation
        logger.warning(f"Security violation [{severity}]: {description}")
        
        # Auto-quarantine on high/critical violations
        if severity in ['high', 'critical'] and self.policy.quarantine_suspicious:
            user_id = context.get('user_id')
            if user_id:
                self.quarantined_items.add(user_id)
                logger.warning(f"User {user_id} quarantined due to {severity} violation")
                
    def _validate_active_contexts(self):
        """Validate all active security contexts"""
        invalid_contexts = []
        for session_id, context in self.active_contexts.items():
            if not self._validate_security_context(context):
                invalid_contexts.append(session_id)
                
        for session_id in invalid_contexts:
            del self.active_contexts[session_id]
            logger.info(f"Removed invalid security context: {session_id}")
            
    def _analyze_security_patterns(self):
        """Analyze recent security events for patterns"""
        # This would implement more sophisticated pattern analysis
        # For now, just check violation frequency
        recent_violations = [
            v for v in self.security_violations
            if (datetime.now() - v.timestamp) < timedelta(minutes=10)
        ]
        
        if len(recent_violations) > 5:
            logger.warning(f"High violation rate detected: {len(recent_violations)} in 10 minutes")
            
    def _cleanup_old_violations(self):
        """Clean up old security violations"""
        cutoff_time = datetime.now() - timedelta(days=7)
        self.security_violations = [
            v for v in self.security_violations
            if v.timestamp > cutoff_time
        ]
        
    async def get_security_metrics(self) -> Dict[str, Any]:
        """Get current security metrics"""
        return {
            **self.security_metrics,
            'active_contexts': len(self.active_contexts),
            'active_batches': len(self.active_batches),
            'recent_violations': len([
                v for v in self.security_violations
                if (datetime.now() - v.timestamp) < timedelta(hours=1)
            ]),
            'quarantined_items': len(self.quarantined_items)
        }
        
    async def cleanup(self):
        """Clean up security manager resources"""
        self._security_monitoring_active = False
        self.security_executor.shutdown(wait=True)
        logger.info("Batch Security Manager cleanup completed")
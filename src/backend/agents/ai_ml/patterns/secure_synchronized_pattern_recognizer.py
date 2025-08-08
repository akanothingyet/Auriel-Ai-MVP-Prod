"""
Secure Synchronized Pattern Recognizer
======================================

Enhanced pattern recognizer with integrated security features.
"""

import torch
import time
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass
import logging
from pathlib import Path

from .intelligent_synchronized_pattern_recognizer import (
    IntelligentSynchronizedPatternRecognizer,
    ContentInput,
    SynchronizedPatternAnalysis,
    Platform,
    ViralityContext
)

from ..security.pattern_input_validator import PatternInputValidator
from ..security.pattern_auth import PatternAuthManager, PatternAccessRole, PatternPermission
from ..security.pattern_encryption import PatternDataEncryption
from ..security.pattern_rate_limiter import PatternRateLimiter, RateLimitType
from ..security.pattern_audit_logger import PatternAuditLogger, PatternAuditEvent

from backend.core.security.audit_logger import AuditEventType

logger = logging.getLogger(__name__)


@dataclass
class SecureAnalysisRequest:
    """Secure analysis request with authentication"""
    content_input: ContentInput
    auth_token: Optional[str] = None
    api_key: Optional[str] = None
    user_id: Optional[str] = None
    request_metadata: Optional[Dict[str, Any]] = None


@dataclass
class SecureAnalysisResponse:
    """Secure analysis response with encryption option"""
    analysis: Optional[SynchronizedPatternAnalysis] = None
    encrypted_analysis: Optional[bytes] = None
    encryption_id: Optional[str] = None
    request_id: str = ""
    status: str = "success"
    error_message: Optional[str] = None
    performance_metrics: Optional[Dict[str, float]] = None


class SecureSynchronizedPatternRecognizer(IntelligentSynchronizedPatternRecognizer):
    """Secure version with integrated security features"""
    
    def __init__(self, 
                 config: Optional[Any] = None,
                 enable_encryption: bool = True,
                 enable_rate_limiting: bool = True,
                 enable_audit_logging: bool = True,
                 compliance_mode: bool = False,
                 **kwargs):
        """
        Initialize secure pattern recognizer.
        
        Args:
            config: Model configuration
            enable_encryption: Enable data encryption
            enable_rate_limiting: Enable rate limiting
            enable_audit_logging: Enable audit logging
            compliance_mode: Enable compliance features
        """
        super().__init__(config, **kwargs)
        
        # Security components
        self.input_validator = PatternInputValidator(enable_strict_mode=True)
        self.auth_manager = PatternAuthManager()
        self.encryptor = PatternDataEncryption() if enable_encryption else None
        self.rate_limiter = PatternRateLimiter() if enable_rate_limiting else None
        self.pattern_audit_logger = PatternAuditLogger(
            enable_analytics=True,
            compliance_mode=compliance_mode
        ) if enable_audit_logging else None
        
        # Security configuration
        self.enable_encryption = enable_encryption
        self.enable_rate_limiting = enable_rate_limiting
        self.enable_audit_logging = enable_audit_logging
        self.compliance_mode = compliance_mode
        
        # Request tracking
        self.active_requests = {}
        
        logger.info("Initialized secure pattern recognizer with enhanced security features")
        
    def secure_analyze_patterns(self, 
                               request: SecureAnalysisRequest,
                               encrypt_response: bool = False,
                               target_platforms: Optional[List[Platform]] = None) -> SecureAnalysisResponse:
        """
        Securely analyze synchronized patterns with full security stack.
        
        Args:
            request: Secure analysis request
            encrypt_response: Whether to encrypt the response
            target_platforms: Target platforms for optimization
            
        Returns:
            Secure analysis response
        """
        request_id = self._generate_request_id()
        start_time = time.time()
        
        try:
            # Step 1: Authentication
            auth_info = self._authenticate_request(request)
            if not auth_info:
                return SecureAnalysisResponse(
                    request_id=request_id,
                    status="error",
                    error_message="Authentication failed"
                )
                
            user_id = auth_info.get('user_id', 'anonymous')
            
            # Step 2: Authorization check
            if not self._authorize_request(auth_info, PatternPermission.ANALYZE_CONTENT):
                self._log_security_event(
                    PatternAuditEvent.PATTERN_ANALYSIS_FAILED,
                    {'reason': 'unauthorized', 'user_id': user_id},
                    user_id=user_id,
                    severity='warning'
                )
                
                return SecureAnalysisResponse(
                    request_id=request_id,
                    status="error",
                    error_message="Insufficient permissions"
                )
                
            # Step 3: Rate limiting
            if self.enable_rate_limiting:
                allowed, rate_info = self.rate_limiter.check_rate_limit(
                    user_id, RateLimitType.PATTERN_ANALYSIS
                )
                
                if not allowed:
                    self._log_security_event(
                        PatternAuditEvent.PATTERN_ANALYSIS_FAILED,
                        {'reason': 'rate_limit', 'info': rate_info},
                        user_id=user_id,
                        severity='warning'
                    )
                    
                    return SecureAnalysisResponse(
                        request_id=request_id,
                        status="error",
                        error_message=f"Rate limit exceeded. Retry after {rate_info.get('retry_after', 60)} seconds"
                    )
                    
            # Step 4: Input validation
            is_valid, validation_report = self.input_validator.validate_content_input(
                request.content_input,
                request.content_input.content_id
            )
            
            if not is_valid:
                self._log_security_event(
                    PatternAuditEvent.INJECTION_ATTEMPT,
                    {
                        'validation_errors': validation_report['errors'],
                        'content_id': request.content_input.content_id
                    },
                    user_id=user_id,
                    severity='critical'
                )
                
                return SecureAnalysisResponse(
                    request_id=request_id,
                    status="error",
                    error_message="Invalid input detected"
                )
                
            # Step 5: Log analysis start
            self._log_security_event(
                PatternAuditEvent.PATTERN_ANALYSIS_START,
                {
                    'content_id': request.content_input.content_id,
                    'user_id': user_id,
                    'modalities': ['audio', 'visual', 'text', 'emotion', 'movement']
                },
                user_id=user_id
            )
            
            # Step 6: Perform analysis (with monitoring)
            self.active_requests[request_id] = {
                'user_id': user_id,
                'start_time': start_time
            }
            
            try:
                # Use sanitized input
                if 'sanitized_data' in validation_report:
                    # Update content input with sanitized features
                    for modality, sanitized_features in validation_report['sanitized_data'].items():
                        if hasattr(request.content_input, f"{modality}_features"):
                            setattr(request.content_input, f"{modality}_features", sanitized_features)
                
                # Perform analysis
                analysis = self.analyze_synchronized_patterns(
                    request.content_input,
                    target_platforms
                )
                
                # Step 7: Prepare response
                response = SecureAnalysisResponse(
                    analysis=analysis,
                    request_id=request_id,
                    status="success"
                )
                
                # Step 8: Encrypt response if requested
                if encrypt_response and self.enable_encryption:
                    # Sanitize analysis for output
                    sanitized_analysis = self.input_validator.sanitize_pattern_output(
                        analysis.__dict__
                    )
                    
                    encrypted, encryption_id = self.encryptor.encrypt_pattern_data(
                        sanitized_analysis,
                        'result'
                    )
                    
                    response.encrypted_analysis = encrypted
                    response.encryption_id = encryption_id
                    response.analysis = None  # Don't include plain analysis
                    
                # Step 9: Log success
                end_time = time.time()
                self._log_analysis_lifecycle(
                    content_id=request.content_input.content_id,
                    user_id=user_id,
                    start_time=start_time,
                    end_time=end_time,
                    success=True,
                    metrics={
                        'patterns_found': len(analysis.viral_moments),
                        'sync_score': analysis.overall_sync_score,
                        'quality_score': analysis.pattern_quality
                    }
                )
                
                # Add performance metrics
                response.performance_metrics = {
                    'total_time': end_time - start_time,
                    'patterns_found': len(analysis.viral_moments),
                    'sync_score': analysis.overall_sync_score
                }
                
                return response
                
            finally:
                # Clean up active request
                if request_id in self.active_requests:
                    del self.active_requests[request_id]
                    
        except Exception as e:
            logger.error(f"Error in secure pattern analysis: {e}")
            
            # Log failure
            self._log_security_event(
                PatternAuditEvent.PATTERN_ANALYSIS_FAILED,
                {
                    'error': str(e),
                    'request_id': request_id
                },
                user_id=request.user_id,
                severity='error'
            )
            
            return SecureAnalysisResponse(
                request_id=request_id,
                status="error",
                error_message="Analysis failed due to internal error"
            )
            
    def _authenticate_request(self, request: SecureAnalysisRequest) -> Optional[Dict[str, Any]]:
        """Authenticate the request"""
        if request.auth_token:
            return self.auth_manager.verify_token(request.auth_token)
        elif request.api_key:
            return self.auth_manager.verify_api_key(request.api_key)
        else:
            # No authentication provided
            return None
            
    def _authorize_request(self, auth_info: Dict[str, Any], 
                          required_permission: PatternPermission) -> bool:
        """Check if request has required permission"""
        return self.auth_manager.check_permission(auth_info, required_permission)
        
    def _log_security_event(self, event_type: PatternAuditEvent, 
                           details: Dict[str, Any],
                           user_id: Optional[str] = None,
                           severity: str = "info"):
        """Log security event if audit logging is enabled"""
        if self.enable_audit_logging and self.pattern_audit_logger:
            self.pattern_audit_logger.log_pattern_event(
                event_type=event_type,
                details=details,
                user_id=user_id,
                severity=severity
            )
            
    def _log_analysis_lifecycle(self, content_id: str, user_id: str,
                               start_time: float, end_time: float,
                               success: bool, metrics: Dict[str, Any]):
        """Log analysis lifecycle if audit logging is enabled"""
        if self.enable_audit_logging and self.pattern_audit_logger:
            self.pattern_audit_logger.log_analysis_lifecycle(
                content_id=content_id,
                user_id=user_id,
                analysis_type='synchronized_pattern',
                start_time=start_time,
                end_time=end_time,
                success=success,
                metrics=metrics
            )
            
    def _generate_request_id(self) -> str:
        """Generate unique request ID"""
        import uuid
        return str(uuid.uuid4())[:8]
        
    def store_patterns_securely(self, patterns: Dict[str, Any], 
                               storage_path: Path) -> bool:
        """Store patterns with encryption"""
        if self.enable_encryption and self.encryptor:
            return self.encryptor.secure_pattern_storage(patterns, storage_path)
        else:
            # Fallback to standard storage
            import json
            try:
                with open(storage_path, 'w') as f:
                    json.dump(patterns, f)
                return True
            except Exception as e:
                logger.error(f"Error storing patterns: {e}")
                return False
                
    def load_patterns_securely(self, storage_path: Path) -> Optional[Dict[str, Any]]:
        """Load patterns with decryption"""
        if self.enable_encryption and self.encryptor:
            return self.encryptor.load_secure_patterns(storage_path)
        else:
            # Fallback to standard loading
            import json
            try:
                with open(storage_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading patterns: {e}")
                return None
                
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status"""
        status = {
            'encryption_enabled': self.enable_encryption,
            'rate_limiting_enabled': self.enable_rate_limiting,
            'audit_logging_enabled': self.enable_audit_logging,
            'compliance_mode': self.compliance_mode,
            'active_requests': len(self.active_requests)
        }
        
        if self.enable_rate_limiting and self.rate_limiter:
            status['rate_limiter_stats'] = {
                'blacklisted_users': len(self.rate_limiter.blacklist),
                'total_violations': sum(self.rate_limiter.violation_counts.values())
            }
            
        if self.enable_audit_logging and self.pattern_audit_logger:
            status['audit_stats'] = self.pattern_audit_logger.get_analytics_summary(24)
            
        return status
        
    def generate_compliance_report(self) -> Dict[str, Any]:
        """Generate compliance report"""
        if self.compliance_mode and self.pattern_audit_logger:
            return self.pattern_audit_logger.create_compliance_report()
        else:
            return {
                'status': 'compliance_mode_disabled',
                'message': 'Enable compliance mode to generate reports'
            }
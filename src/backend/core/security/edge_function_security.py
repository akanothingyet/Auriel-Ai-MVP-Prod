"""
Edge Function Security Integration

This module provides security wrappers and middleware for all AI Edge Functions,
integrating the comprehensive input validation system with Supabase Edge Functions.

Key Features:
- Security middleware for all Edge Functions
- Input validation integration
- Attack detection and blocking
- Security monitoring and alerting
- Compliance audit trails
- Performance monitoring

Author: Claude #4 - Integration Testing & Production Optimization Specialist
Phase: 15.3.1 - AI Model Input Validation and Sanitization Integration
"""

import json
import time
import logging
from typing import Dict, Any, Optional, Callable, Tuple
from functools import wraps
from datetime import datetime
import traceback

from .ai_input_validator import (
    AIInputValidator, ValidationSeverity, ValidationResult,
    SecurityMonitor, SecurityAlert
)

# Setup logging
logger = logging.getLogger(__name__)

class EdgeFunctionSecurity:
    """Security wrapper for Edge Functions"""
    
    def __init__(self, validator: AIInputValidator = None):
        self.validator = validator or AIInputValidator()
        self.monitor = SecurityMonitor(self.validator.db)
        
        # Security configuration per endpoint
        self.security_config = {
            'predict-viral-score': {
                'validation_level': 'strict',
                'rate_limit_per_minute': 100,
                'max_request_size': 1024 * 1024,  # 1MB
                'require_auth': True,
                'audit_level': 'full'
            },
            'recognize-patterns': {
                'validation_level': 'strict',
                'rate_limit_per_minute': 50,
                'max_request_size': 10 * 1024 * 1024,  # 10MB
                'require_auth': True,
                'audit_level': 'full'
            },
            'moderate-content': {
                'validation_level': 'maximum',
                'rate_limit_per_minute': 200,
                'max_request_size': 5 * 1024 * 1024,  # 5MB
                'require_auth': True,
                'audit_level': 'full'
            },
            'process-video': {
                'validation_level': 'strict',
                'rate_limit_per_minute': 20,
                'max_request_size': 100 * 1024 * 1024,  # 100MB
                'require_auth': True,
                'audit_level': 'full'
            },
            'ml-inference': {
                'validation_level': 'strict',
                'rate_limit_per_minute': 150,
                'max_request_size': 10 * 1024 * 1024,  # 10MB
                'require_auth': True,
                'audit_level': 'full'
            },
            'adaptive-learning': {
                'validation_level': 'maximum',  # Learning endpoints need extra security
                'rate_limit_per_minute': 30,
                'max_request_size': 50 * 1024 * 1024,  # 50MB
                'require_auth': True,
                'audit_level': 'full'
            },
            'batch-process': {
                'validation_level': 'strict',
                'rate_limit_per_minute': 10,
                'max_request_size': 500 * 1024 * 1024,  # 500MB
                'require_auth': True,
                'audit_level': 'full'
            },
            'ai-analytics': {
                'validation_level': 'standard',
                'rate_limit_per_minute': 80,
                'max_request_size': 1024 * 1024,  # 1MB
                'require_auth': True,
                'audit_level': 'standard'
            },
            'webhook-handler': {
                'validation_level': 'maximum',  # External webhooks need maximum security
                'rate_limit_per_minute': 300,
                'max_request_size': 10 * 1024 * 1024,  # 10MB
                'require_auth': False,  # Webhooks may not have standard auth
                'audit_level': 'full'
            },
            'scheduled-jobs': {
                'validation_level': 'standard',
                'rate_limit_per_minute': 60,
                'max_request_size': 1024 * 1024,  # 1MB
                'require_auth': True,
                'audit_level': 'standard'
            }
        }
    
    def secure_edge_function(self, endpoint_name: str):
        """Decorator to secure Edge Functions"""
        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(request, *args, **kwargs):
                return await self._secure_handler(endpoint_name, func, request, *args, **kwargs)
            return wrapper
        return decorator
    
    async def _secure_handler(self, endpoint_name: str, func: Callable, request, *args, **kwargs):
        """Main security handler for Edge Functions"""
        start_time = time.time()
        request_id = f"{endpoint_name}_{int(time.time() * 1000)}"
        
        try:
            # Extract request information
            client_ip = self._extract_client_ip(request)
            user_id = self._extract_user_id(request)
            request_data = await self._extract_request_data(request)
            
            # Security configuration for this endpoint
            config = self.security_config.get(endpoint_name, {})
            
            # 1. Request size validation
            size_check = self._validate_request_size(request_data, config.get('max_request_size', 1024 * 1024))
            if not size_check['valid']:
                return self._create_error_response(400, size_check['error'], request_id)
            
            # 2. Authentication check (if required)
            if config.get('require_auth', True):
                auth_check = self._validate_authentication(request)
                if not auth_check['valid']:
                    return self._create_error_response(401, auth_check['error'], request_id)
            
            # 3. Input validation and sanitization
            validation_result = self.validator.validate_input(
                request_data, endpoint_name, client_ip, user_id
            )
            
            # 4. Security decision based on validation
            security_response = self._evaluate_security_decision(validation_result, config)
            if security_response['block']:
                await self._log_security_event(endpoint_name, client_ip, user_id, request_data, validation_result, 'blocked')
                return self._create_error_response(403, security_response['reason'], request_id, validation_result.validation_id)
            
            # 5. Execute function with sanitized input
            if validation_result.sanitized_input is not None:
                # Update request with sanitized data
                sanitized_request = self._create_sanitized_request(request, validation_result.sanitized_input)
                response = await func(sanitized_request, *args, **kwargs)
            else:
                response = await func(request, *args, **kwargs)
            
            # 6. Post-processing and audit logging
            processing_time = time.time() - start_time
            await self._log_request_completion(endpoint_name, client_ip, user_id, validation_result, processing_time, 'success')
            
            # Add security headers to response
            return self._add_security_headers(response, request_id, validation_result.validation_id)
            
        except Exception as e:
            # Handle errors securely
            processing_time = time.time() - start_time
            error_id = await self._log_error_event(endpoint_name, client_ip, user_id, str(e), processing_time)
            logger.error(f"Edge function error in {endpoint_name}: {e}", exc_info=True)
            
            return self._create_error_response(500, "Internal server error", request_id, error_id)
    
    def _extract_client_ip(self, request) -> str:
        """Extract client IP from request"""
        try:
            # Try various headers for client IP
            headers = getattr(request, 'headers', {})
            
            # Check X-Forwarded-For header
            forwarded_for = headers.get('x-forwarded-for') or headers.get('X-Forwarded-For')
            if forwarded_for:
                return forwarded_for.split(',')[0].strip()
            
            # Check X-Real-IP header
            real_ip = headers.get('x-real-ip') or headers.get('X-Real-IP')
            if real_ip:
                return real_ip.strip()
            
            # Check CF-Connecting-IP (Cloudflare)
            cf_ip = headers.get('cf-connecting-ip') or headers.get('CF-Connecting-IP')
            if cf_ip:
                return cf_ip.strip()
            
            # Fallback to remote address
            return getattr(request, 'remote_addr', 'unknown')
            
        except Exception:
            return 'unknown'
    
    def _extract_user_id(self, request) -> Optional[str]:
        """Extract user ID from request (authentication)"""
        try:
            headers = getattr(request, 'headers', {})
            
            # Check Authorization header for JWT
            auth_header = headers.get('authorization') or headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                # In a real implementation, you would decode the JWT
                # For now, return a placeholder
                return 'authenticated_user'
            
            # Check for API key in headers
            api_key = headers.get('x-api-key') or headers.get('X-API-Key')
            if api_key:
                return f'api_user_{api_key[:8]}'
            
            return None
            
        except Exception:
            return None
    
    async def _extract_request_data(self, request) -> Dict[str, Any]:
        """Extract request data safely"""
        try:
            # Handle different request types
            if hasattr(request, 'json') and callable(request.json):
                try:
                    data = await request.json()
                    if isinstance(data, dict):
                        return data
                except Exception:
                    pass
            
            # Try to get form data
            if hasattr(request, 'form') and callable(request.form):
                try:
                    form_data = await request.form()
                    return dict(form_data)
                except Exception:
                    pass
            
            # Try to get query parameters
            if hasattr(request, 'query_params'):
                return dict(request.query_params)
            
            return {}
            
        except Exception:
            return {}
    
    def _validate_request_size(self, request_data: Dict[str, Any], max_size: int) -> Dict[str, Any]:
        """Validate request size limits"""
        try:
            data_size = len(json.dumps(request_data))
            if data_size > max_size:
                return {
                    'valid': False,
                    'error': f'Request size ({data_size} bytes) exceeds maximum allowed ({max_size} bytes)'
                }
            return {'valid': True}
        except Exception as e:
            return {'valid': False, 'error': f'Unable to validate request size: {e}'}
    
    def _validate_authentication(self, request) -> Dict[str, Any]:
        """Validate authentication requirements"""
        try:
            headers = getattr(request, 'headers', {})
            
            # Check for Authorization header
            auth_header = headers.get('authorization') or headers.get('Authorization')
            if auth_header:
                if auth_header.startswith('Bearer ') and len(auth_header) > 7:
                    return {'valid': True}
            
            # Check for API key
            api_key = headers.get('x-api-key') or headers.get('X-API-Key')
            if api_key and len(api_key) >= 16:
                return {'valid': True}
            
            return {'valid': False, 'error': 'Authentication required'}
            
        except Exception as e:
            return {'valid': False, 'error': f'Authentication validation error: {e}'}
    
    def _evaluate_security_decision(self, validation_result: ValidationResult, config: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate whether to block request based on security analysis"""
        validation_level = config.get('validation_level', 'standard')
        
        # Block if validation failed
        if not validation_result.is_valid:
            return {'block': True, 'reason': 'Input validation failed'}
        
        # Block based on severity and validation level
        if validation_level == 'maximum':
            if validation_result.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL, ValidationSeverity.BLOCKED]:
                return {'block': True, 'reason': 'Security threat detected'}
        elif validation_level == 'strict':
            if validation_result.severity in [ValidationSeverity.CRITICAL, ValidationSeverity.BLOCKED]:
                return {'block': True, 'reason': 'Critical security threat detected'}
        # Standard level only blocks BLOCKED severity
        elif validation_result.severity == ValidationSeverity.BLOCKED:
            return {'block': True, 'reason': 'Request blocked by security policy'}
        
        # Block based on risk score
        risk_thresholds = {
            'maximum': 0.3,
            'strict': 0.7,
            'standard': 0.9
        }
        
        threshold = risk_thresholds.get(validation_level, 0.9)
        if validation_result.risk_score > threshold:
            return {'block': True, 'reason': f'Risk score too high: {validation_result.risk_score:.3f}'}
        
        return {'block': False, 'reason': 'Security checks passed'}
    
    def _create_sanitized_request(self, original_request, sanitized_data: Dict[str, Any]):
        """Create new request object with sanitized data"""
        # This is a simplified implementation
        # In practice, you'd need to properly reconstruct the request object
        sanitized_request = original_request
        
        # Add sanitized data as an attribute
        setattr(sanitized_request, 'sanitized_data', sanitized_data)
        
        return sanitized_request
    
    def _create_error_response(self, status_code: int, message: str, request_id: str, validation_id: str = None) -> Dict[str, Any]:
        """Create standardized error response"""
        response_data = {
            'error': True,
            'message': message,
            'request_id': request_id,
            'timestamp': datetime.now().isoformat()
        }
        
        if validation_id:
            response_data['validation_id'] = validation_id
        
        return {
            'statusCode': status_code,
            'headers': {
                'Content-Type': 'application/json',
                'X-Request-ID': request_id,
                'X-Security-Check': 'failed' if status_code >= 400 else 'passed'
            },
            'body': json.dumps(response_data)
        }
    
    def _add_security_headers(self, response, request_id: str, validation_id: str):
        """Add security headers to response"""
        if isinstance(response, dict):
            headers = response.get('headers', {})
            headers.update({
                'X-Request-ID': request_id,
                'X-Validation-ID': validation_id,
                'X-Security-Check': 'passed',
                'X-Content-Type-Options': 'nosniff',
                'X-Frame-Options': 'DENY',
                'X-XSS-Protection': '1; mode=block',
                'Strict-Transport-Security': 'max-age=31536000; includeSubDomains'
            })
            response['headers'] = headers
        
        return response
    
    async def _log_security_event(self, endpoint: str, client_ip: str, user_id: str, 
                                  request_data: Dict[str, Any], validation_result: ValidationResult, 
                                  action: str):
        """Log security events for monitoring"""
        try:
            log_data = {
                'timestamp': datetime.now().isoformat(),
                'endpoint': endpoint,
                'client_ip': client_ip,
                'user_id': user_id,
                'validation_id': validation_result.validation_id,
                'severity': validation_result.severity.value,
                'risk_score': validation_result.risk_score,
                'attack_indicators': [attack.value for attack in validation_result.attack_indicators],
                'action': action,
                'errors': validation_result.errors,
                'warnings': validation_result.warnings
            }
            
            logger.warning(f"Security event: {action} - {endpoint} - {client_ip} - Risk: {validation_result.risk_score:.3f}")
            
            # In a production environment, you might send this to a SIEM or monitoring system
            
        except Exception as e:
            logger.error(f"Failed to log security event: {e}")
    
    async def _log_request_completion(self, endpoint: str, client_ip: str, user_id: str,
                                     validation_result: ValidationResult, processing_time: float, 
                                     status: str):
        """Log successful request completion"""
        try:
            log_data = {
                'timestamp': datetime.now().isoformat(),
                'endpoint': endpoint,
                'client_ip': client_ip,
                'user_id': user_id,
                'validation_id': validation_result.validation_id,
                'processing_time_ms': processing_time * 1000,
                'status': status,
                'risk_score': validation_result.risk_score
            }
            
            logger.info(f"Request completed: {endpoint} - {client_ip} - {processing_time:.3f}s")
            
        except Exception as e:
            logger.error(f"Failed to log request completion: {e}")
    
    async def _log_error_event(self, endpoint: str, client_ip: str, user_id: str, 
                              error_message: str, processing_time: float) -> str:
        """Log error events"""
        try:
            error_id = f"error_{int(time.time() * 1000)}"
            
            log_data = {
                'error_id': error_id,
                'timestamp': datetime.now().isoformat(),
                'endpoint': endpoint,
                'client_ip': client_ip,
                'user_id': user_id,
                'error_message': error_message,
                'processing_time_ms': processing_time * 1000
            }
            
            logger.error(f"Edge function error: {endpoint} - {client_ip} - {error_message}")
            
            return error_id
            
        except Exception:
            return "unknown_error"
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status and metrics"""
        try:
            dashboard_data = self.monitor.get_security_dashboard_data()
            security_report = self.monitor.generate_security_report(1)  # Last hour
            
            return {
                'status': 'operational',
                'last_update': datetime.now().isoformat(),
                'summary': {
                    'total_requests_last_hour': security_report['summary']['total_requests'],
                    'failed_requests_last_hour': security_report['summary']['failed_requests'],
                    'success_rate': security_report['summary']['success_rate'],
                    'critical_incidents': len(security_report['critical_incidents']),
                    'active_alerts': len(dashboard_data['recent_alerts'])
                },
                'endpoints': {
                    endpoint: {
                        'security_level': config['validation_level'],
                        'rate_limit': config['rate_limit_per_minute'],
                        'max_request_size': config['max_request_size']
                    }
                    for endpoint, config in self.security_config.items()
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get security status: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'last_update': datetime.now().isoformat()
            }

# Example usage for Edge Functions
class EdgeFunctionExamples:
    """Example implementations showing how to integrate security"""
    
    def __init__(self):
        self.security = EdgeFunctionSecurity()
    
    @EdgeFunctionSecurity().secure_edge_function('predict-viral-score')
    async def predict_viral_score_handler(self, request):
        """Secured viral score prediction handler"""
        try:
            # Extract sanitized data
            data = getattr(request, 'sanitized_data', await request.json())
            
            # Your AI processing logic here
            content = data.get('content', '')
            platform = data.get('platform', 'youtube')
            
            # Simulate AI processing
            viral_score = min(len(content) / 1000.0, 1.0)  # Simple mock calculation
            
            return {
                'statusCode': 200,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({
                    'viral_score': viral_score,
                    'platform': platform,
                    'confidence': 0.85,
                    'processed_at': datetime.now().isoformat()
                })
            }
            
        except Exception as e:
            logger.error(f"Viral score prediction error: {e}")
            raise
    
    @EdgeFunctionSecurity().secure_edge_function('moderate-content')
    async def moderate_content_handler(self, request):
        """Secured content moderation handler"""
        try:
            # Extract sanitized data
            data = getattr(request, 'sanitized_data', await request.json())
            
            # Your content moderation logic here
            content = data.get('content', '')
            moderation_type = data.get('moderation_type', 'nsfw')
            
            # Simulate moderation processing
            is_safe = len(content) > 10  # Simple mock check
            
            return {
                'statusCode': 200,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({
                    'is_safe': is_safe,
                    'moderation_type': moderation_type,
                    'confidence': 0.92,
                    'flags': [] if is_safe else ['potential_issue'],
                    'processed_at': datetime.now().isoformat()
                })
            }
            
        except Exception as e:
            logger.error(f"Content moderation error: {e}")
            raise

# Security monitoring dashboard
def create_security_dashboard():
    """Create security monitoring dashboard data"""
    security = EdgeFunctionSecurity()
    return security.get_security_status()

# Export main components
__all__ = [
    'EdgeFunctionSecurity',
    'EdgeFunctionExamples',
    'create_security_dashboard'
]

# Example usage
if __name__ == "__main__":
    # Test security system
    security = EdgeFunctionSecurity()
    status = security.get_security_status()
    
    print("Edge Function Security Status")
    print("=" * 40)
    print(json.dumps(status, indent=2))
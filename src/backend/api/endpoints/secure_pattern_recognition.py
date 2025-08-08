"""
Secure Pattern Recognition API Endpoints
========================================

Secure API endpoints for synchronized pattern recognition with full security stack.
"""

from flask import Blueprint, request, jsonify, g
from functools import wraps
import torch
import numpy as np
from typing import Dict, Any, Optional
import logging
import time

from backend.agents.ai_ml.patterns.secure_synchronized_pattern_recognizer import (
    SecureSynchronizedPatternRecognizer,
    SecureAnalysisRequest,
    ContentInput,
    Platform
)
from backend.agents.ai_ml.security.pattern_auth import (
    PatternAuthManager,
    PatternAccessRole,
    PatternPermission,
    get_current_user_permissions
)
from backend.agents.ai_ml.security.pattern_rate_limiter import RateLimitType

logger = logging.getLogger(__name__)

# Create blueprint
pattern_api = Blueprint('secure_pattern_recognition', __name__)

# Initialize components
pattern_recognizer = None
auth_manager = None


def init_pattern_api(app):
    """Initialize pattern recognition API with app context"""
    global pattern_recognizer, auth_manager
    
    # Initialize secure pattern recognizer
    pattern_recognizer = SecureSynchronizedPatternRecognizer(
        enable_encryption=app.config.get('ENABLE_ENCRYPTION', True),
        enable_rate_limiting=app.config.get('ENABLE_RATE_LIMITING', True),
        enable_audit_logging=app.config.get('ENABLE_AUDIT_LOGGING', True),
        compliance_mode=app.config.get('COMPLIANCE_MODE', False)
    )
    
    # Initialize auth manager
    auth_manager = PatternAuthManager(
        secret_key=app.config.get('JWT_SECRET_KEY'),
        enable_mfa=app.config.get('ENABLE_MFA', False)
    )
    
    logger.info("Initialized secure pattern recognition API")


def require_pattern_auth(required_permission: Optional[PatternPermission] = None):
    """Decorator for pattern API authentication"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get auth token from header
            auth_header = request.headers.get('Authorization', '')
            
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]
                auth_info = auth_manager.verify_token(token)
            else:
                # Check for API key
                api_key = request.headers.get('X-API-Key')
                if api_key:
                    auth_info = auth_manager.verify_api_key(api_key)
                else:
                    return jsonify({'error': 'Authentication required'}), 401
                    
            if not auth_info:
                return jsonify({'error': 'Invalid authentication'}), 401
                
            # Check permission if required
            if required_permission:
                if not auth_manager.check_permission(auth_info, required_permission):
                    return jsonify({'error': 'Insufficient permissions'}), 403
                    
            # Store auth info in g
            g.auth_info = auth_info
            
            return f(*args, **kwargs)
            
        return decorated_function
    return decorator


@pattern_api.route('/analyze', methods=['POST'])
@require_pattern_auth(PatternPermission.ANALYZE_CONTENT)
def analyze_patterns():
    """
    Analyze synchronized patterns in content.
    
    Request body:
    {
        "content_id": "string",
        "audio_features": [...],
        "visual_features": [...],
        "text_features": [...],
        "emotion_features": [...],
        "movement_features": [...],
        "temporal_sequence": [...],
        "metadata": {},
        "encrypt_response": false,
        "target_platforms": ["tiktok", "instagram_reels"]
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        # Extract features
        try:
            content_input = ContentInput(
                audio_features=torch.tensor(data.get('audio_features', [])),
                visual_features=torch.tensor(data.get('visual_features', [])),
                text_features=torch.tensor(data.get('text_features', [])),
                emotion_features=torch.tensor(data.get('emotion_features', [])),
                movement_features=torch.tensor(data.get('movement_features', [])),
                temporal_sequence=torch.tensor(data.get('temporal_sequence', [])),
                metadata=data.get('metadata', {}),
                content_id=data.get('content_id', 'unknown')
            )
        except Exception as e:
            return jsonify({'error': f'Invalid feature format: {str(e)}'}), 400
            
        # Create secure request
        secure_request = SecureAnalysisRequest(
            content_input=content_input,
            auth_token=request.headers.get('Authorization', '').replace('Bearer ', ''),
            user_id=g.auth_info.get('user_id'),
            request_metadata={
                'ip_address': request.remote_addr,
                'user_agent': request.headers.get('User-Agent')
            }
        )
        
        # Parse target platforms
        target_platforms = None
        if 'target_platforms' in data:
            try:
                target_platforms = [
                    Platform[platform.upper()] 
                    for platform in data['target_platforms']
                ]
            except:
                pass
                
        # Perform analysis
        response = pattern_recognizer.secure_analyze_patterns(
            secure_request,
            encrypt_response=data.get('encrypt_response', False),
            target_platforms=target_platforms
        )
        
        # Prepare API response
        if response.status == 'success':
            result = {
                'request_id': response.request_id,
                'status': response.status
            }
            
            if response.encrypted_analysis:
                # Return encrypted response
                result['encrypted_analysis'] = response.encrypted_analysis.hex()
                result['encryption_id'] = response.encryption_id
            else:
                # Return plain analysis
                analysis = response.analysis
                result['analysis'] = {
                    'content_id': analysis.content_id,
                    'overall_sync_score': analysis.overall_sync_score,
                    'pattern_quality': analysis.pattern_quality,
                    'viral_moments': [
                        {
                            'start_time': vm.start_time,
                            'end_time': vm.end_time,
                            'viral_score': vm.viral_score,
                            'moment_type': vm.moment_type.value
                        }
                        for vm in analysis.viral_moments
                    ],
                    'engagement_prediction': {
                        'overall_engagement': analysis.engagement_prediction.overall_engagement,
                        'confidence_score': analysis.engagement_prediction.confidence_score,
                        'recommendations': analysis.engagement_prediction.recommendations
                    },
                    'virality_score': {
                        'overall_score': analysis.virality_score.overall_score,
                        'viral_probability': analysis.virality_score.viral_probability,
                        'recommendations': analysis.virality_score.recommendations
                    },
                    'recommendations': analysis.recommendations
                }
                
            if response.performance_metrics:
                result['performance_metrics'] = response.performance_metrics
                
            return jsonify(result), 200
        else:
            return jsonify({
                'request_id': response.request_id,
                'status': response.status,
                'error': response.error_message
            }), 400
            
    except Exception as e:
        logger.error(f"Error in pattern analysis endpoint: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@pattern_api.route('/batch_analyze', methods=['POST'])
@require_pattern_auth(PatternPermission.BATCH_ANALYZE)
def batch_analyze_patterns():
    """Batch analyze multiple contents"""
    try:
        data = request.get_json()
        
        if not data or 'contents' not in data:
            return jsonify({'error': 'No contents provided'}), 400
            
        # Check batch size limit
        if len(data['contents']) > 10:
            return jsonify({'error': 'Batch size exceeds limit (10)'}), 400
            
        results = []
        
        for content_data in data['contents']:
            # Create content input
            try:
                content_input = ContentInput(
                    audio_features=torch.tensor(content_data.get('audio_features', [])),
                    visual_features=torch.tensor(content_data.get('visual_features', [])),
                    text_features=torch.tensor(content_data.get('text_features', [])),
                    emotion_features=torch.tensor(content_data.get('emotion_features', [])),
                    movement_features=torch.tensor(content_data.get('movement_features', [])),
                    temporal_sequence=torch.tensor(content_data.get('temporal_sequence', [])),
                    metadata=content_data.get('metadata', {}),
                    content_id=content_data.get('content_id', 'unknown')
                )
                
                # Create secure request
                secure_request = SecureAnalysisRequest(
                    content_input=content_input,
                    auth_token=request.headers.get('Authorization', '').replace('Bearer ', ''),
                    user_id=g.auth_info.get('user_id')
                )
                
                # Analyze
                response = pattern_recognizer.secure_analyze_patterns(secure_request)
                
                if response.status == 'success':
                    results.append({
                        'content_id': content_input.content_id,
                        'status': 'success',
                        'sync_score': response.analysis.overall_sync_score,
                        'pattern_quality': response.analysis.pattern_quality
                    })
                else:
                    results.append({
                        'content_id': content_input.content_id,
                        'status': 'error',
                        'error': response.error_message
                    })
                    
            except Exception as e:
                results.append({
                    'content_id': content_data.get('content_id', 'unknown'),
                    'status': 'error',
                    'error': str(e)
                })
                
        return jsonify({
            'batch_id': f"batch_{int(time.time())}",
            'total': len(data['contents']),
            'successful': sum(1 for r in results if r['status'] == 'success'),
            'results': results
        }), 200
        
    except Exception as e:
        logger.error(f"Error in batch analysis endpoint: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@pattern_api.route('/auth/token', methods=['POST'])
def get_auth_token():
    """Get authentication token"""
    try:
        data = request.get_json()
        
        # In production, validate credentials properly
        user_id = data.get('user_id')
        role_str = data.get('role', 'viewer')
        
        if not user_id:
            return jsonify({'error': 'User ID required'}), 400
            
        # Map role
        role_map = {
            'viewer': PatternAccessRole.VIEWER,
            'analyst': PatternAccessRole.ANALYST,
            'developer': PatternAccessRole.DEVELOPER,
            'admin': PatternAccessRole.ADMIN
        }
        
        role = role_map.get(role_str.lower(), PatternAccessRole.VIEWER)
        
        # Generate tokens
        access_token, refresh_token = auth_manager.generate_token(user_id, role)
        
        return jsonify({
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer',
            'expires_in': auth_manager.token_expiry_minutes * 60
        }), 200
        
    except Exception as e:
        logger.error(f"Error generating token: {e}")
        return jsonify({'error': 'Token generation failed'}), 500


@pattern_api.route('/auth/refresh', methods=['POST'])
def refresh_token():
    """Refresh access token"""
    try:
        data = request.get_json()
        refresh_token = data.get('refresh_token')
        
        if not refresh_token:
            return jsonify({'error': 'Refresh token required'}), 400
            
        new_access_token = auth_manager.refresh_access_token(refresh_token)
        
        if new_access_token:
            return jsonify({
                'access_token': new_access_token,
                'token_type': 'Bearer',
                'expires_in': auth_manager.token_expiry_minutes * 60
            }), 200
        else:
            return jsonify({'error': 'Invalid refresh token'}), 401
            
    except Exception as e:
        logger.error(f"Error refreshing token: {e}")
        return jsonify({'error': 'Token refresh failed'}), 500


@pattern_api.route('/status', methods=['GET'])
@require_pattern_auth(PatternPermission.VIEW_METRICS)
def get_system_status():
    """Get system security status"""
    try:
        status = pattern_recognizer.get_security_status()
        
        # Add user's permissions
        status['user_permissions'] = get_current_user_permissions(g.auth_info)
        
        return jsonify(status), 200
        
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        return jsonify({'error': 'Failed to get status'}), 500


@pattern_api.route('/compliance/report', methods=['GET'])
@require_pattern_auth(PatternPermission.SYSTEM_ADMIN)
def get_compliance_report():
    """Get compliance report (admin only)"""
    try:
        report = pattern_recognizer.generate_compliance_report()
        return jsonify(report), 200
        
    except Exception as e:
        logger.error(f"Error generating compliance report: {e}")
        return jsonify({'error': 'Failed to generate report'}), 500


# Error handlers
@pattern_api.errorhandler(401)
def unauthorized(e):
    return jsonify({'error': 'Unauthorized'}), 401


@pattern_api.errorhandler(403)
def forbidden(e):
    return jsonify({'error': 'Forbidden'}), 403


@pattern_api.errorhandler(429)
def rate_limit_exceeded(e):
    return jsonify({'error': 'Rate limit exceeded'}), 429


@pattern_api.errorhandler(500)
def internal_error(e):
    return jsonify({'error': 'Internal server error'}), 500
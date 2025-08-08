"""
Secure Visual Learning
======================

Security layer for the visual learning system. Provides secure processing,
data validation, privacy protection, and safe ML model operations to ensure
the visual learning system operates safely and securely.
"""

import hashlib
import hmac
import secrets
import logging
from typing import Dict, List, Any, Optional, Tuple, Union
import numpy as np
import torch
import cv2
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os
from datetime import datetime, timedelta
import tempfile
import shutil
from pathlib import Path

logger = logging.getLogger(__name__)


class SecureVisualLearning:
    """Security layer for visual learning operations."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize secure visual learning."""
        self.config = config or {}
        
        # Security configuration
        self.max_file_size = self.config.get('max_file_size', 100 * 1024 * 1024)  # 100MB
        self.max_frames = self.config.get('max_frames', 1000)
        self.allowed_extensions = self.config.get('allowed_extensions', ['.mp4', '.avi', '.mov', '.mkv'])
        self.secure_temp_dir = self.config.get('secure_temp_dir', None)
        
        # Initialize encryption
        self._init_encryption()
        
        # Security monitoring
        self.security_events = []
        self.threat_detection = ThreatDetection()
        self.data_sanitizer = DataSanitizer()
        self.model_validator = ModelValidator()
        
        logger.info("Secure Visual Learning initialized")
    
    def _init_encryption(self):
        """Initialize encryption components."""
        # Generate or load encryption key
        key_path = self.config.get('encryption_key_path')
        if key_path and os.path.exists(key_path):
            with open(key_path, 'rb') as f:
                self.encryption_key = f.read()
        else:
            self.encryption_key = Fernet.generate_key()
            if key_path:
                os.makedirs(os.path.dirname(key_path), exist_ok=True)
                with open(key_path, 'wb') as f:
                    f.write(self.encryption_key)
        
        self.cipher_suite = Fernet(self.encryption_key)
    
    def secure_process_video(self, 
                           video_data: Union[str, bytes, List[np.ndarray]],
                           platform: str,
                           content_type: str,
                           user_id: Optional[str] = None) -> Dict[str, Any]:
        """Securely process video data through the visual learning system."""
        
        security_context = {
            'user_id': user_id,
            'platform': platform,
            'content_type': content_type,
            'timestamp': datetime.now().isoformat(),
            'request_id': secrets.token_hex(16)
        }
        
        try:
            # Security validation
            validation_result = self._validate_input_security(video_data, security_context)
            if not validation_result['is_safe']:
                return {
                    'error': 'Security validation failed',
                    'details': validation_result['issues'],
                    'request_id': security_context['request_id']
                }
            
            # Sanitize and prepare data
            sanitized_frames = self._sanitize_video_data(video_data, security_context)
            
            # Process with security monitoring
            with self._security_monitor_context(security_context):
                # This would call the main visual learning system
                # For now, return a secure placeholder
                result = self._secure_visual_analysis(sanitized_frames, platform, content_type, security_context)
            
            # Sanitize output
            sanitized_result = self._sanitize_output(result, security_context)
            
            # Log successful processing
            self._log_security_event('video_processed', security_context, {'success': True})
            
            return sanitized_result
            
        except Exception as e:
            # Log security incident
            self._log_security_event('processing_error', security_context, {
                'error': str(e),
                'error_type': type(e).__name__
            })
            
            return {
                'error': 'Processing failed',
                'request_id': security_context['request_id']
            }
    
    def _validate_input_security(self, video_data: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        """Validate input data for security issues."""
        validation_result = {
            'is_safe': True,
            'issues': [],
            'threat_level': 'low'
        }
        
        try:
            # Check data type and format
            if isinstance(video_data, str):
                # File path validation
                if not self._validate_file_path(video_data):
                    validation_result['is_safe'] = False
                    validation_result['issues'].append('Invalid file path')
                
                # File size check
                if os.path.exists(video_data):
                    file_size = os.path.getsize(video_data)
                    if file_size > self.max_file_size:
                        validation_result['is_safe'] = False
                        validation_result['issues'].append(f'File too large: {file_size} bytes')
                
            elif isinstance(video_data, list):
                # Frame list validation
                if len(video_data) > self.max_frames:
                    validation_result['is_safe'] = False
                    validation_result['issues'].append(f'Too many frames: {len(video_data)}')
                
                # Validate frame data
                for i, frame in enumerate(video_data[:10]):  # Check first 10 frames
                    if not self._validate_frame_data(frame):
                        validation_result['is_safe'] = False
                        validation_result['issues'].append(f'Invalid frame data at index {i}')
                        break
            
            # Content analysis for threats
            threat_analysis = self.threat_detection.analyze_content(video_data, context)
            if threat_analysis['threat_detected']:
                validation_result['is_safe'] = False
                validation_result['threat_level'] = threat_analysis['threat_level']
                validation_result['issues'].extend(threat_analysis['threats'])
            
            # Rate limiting check
            if not self._check_rate_limit(context.get('user_id')):
                validation_result['is_safe'] = False
                validation_result['issues'].append('Rate limit exceeded')
            
        except Exception as e:
            logger.error(f"Error in security validation: {e}")
            validation_result['is_safe'] = False
            validation_result['issues'].append('Validation error occurred')
        
        return validation_result
    
    def _validate_file_path(self, file_path: str) -> bool:
        """Validate file path for security."""
        try:
            # Resolve path to prevent directory traversal
            resolved_path = os.path.realpath(file_path)
            
            # Check if file exists and is readable
            if not os.path.exists(resolved_path) or not os.access(resolved_path, os.R_OK):
                return False
            
            # Check file extension
            file_ext = os.path.splitext(resolved_path)[1].lower()
            if file_ext not in self.allowed_extensions:
                return False
            
            # Check for path traversal attempts
            if '..' in file_path or file_path.startswith('/'):
                # Only allow relative paths in safe directories
                return False
            
            return True
            
        except Exception:
            return False
    
    def _validate_frame_data(self, frame: np.ndarray) -> bool:
        """Validate individual frame data."""
        try:
            # Check if it's a valid numpy array
            if not isinstance(frame, np.ndarray):
                return False
            
            # Check dimensions (should be 3D for color image)
            if len(frame.shape) != 3:
                return False
            
            # Check reasonable size limits
            height, width, channels = frame.shape
            if height > 4096 or width > 4096 or channels > 4:
                return False
            
            # Check data type
            if frame.dtype not in [np.uint8, np.uint16, np.float32]:
                return False
            
            # Check for valid value ranges
            if frame.dtype == np.uint8:
                if np.any(frame < 0) or np.any(frame > 255):
                    return False
            elif frame.dtype == np.float32:
                if np.any(frame < 0.0) or np.any(frame > 1.0):
                    return False
            
            return True
            
        except Exception:
            return False
    
    def _sanitize_video_data(self, video_data: Any, context: Dict[str, Any]) -> List[np.ndarray]:
        """Sanitize video data for safe processing."""
        try:
            if isinstance(video_data, str):
                # Load video file securely
                frames = self._load_video_securely(video_data)
            elif isinstance(video_data, list):
                # Sanitize frame list
                frames = self.data_sanitizer.sanitize_frames(video_data)
            else:
                raise ValueError("Unsupported video data format")
            
            # Apply additional security processing
            sanitized_frames = []
            for frame in frames[:self.max_frames]:  # Limit number of frames
                sanitized_frame = self.data_sanitizer.sanitize_frame(frame)
                if sanitized_frame is not None:
                    sanitized_frames.append(sanitized_frame)
            
            return sanitized_frames
            
        except Exception as e:
            logger.error(f"Error sanitizing video data: {e}")
            raise SecurityError("Data sanitization failed")
    
    def _load_video_securely(self, file_path: str) -> List[np.ndarray]:
        """Load video file with security measures."""
        frames = []
        
        try:
            # Create secure temporary directory
            with tempfile.TemporaryDirectory() as temp_dir:
                # Copy file to secure location
                secure_path = os.path.join(temp_dir, 'video_file')
                shutil.copy2(file_path, secure_path)
                
                # Load video using OpenCV
                cap = cv2.VideoCapture(secure_path)
                
                frame_count = 0
                while True:
                    ret, frame = cap.read()
                    if not ret or frame_count >= self.max_frames:
                        break
                    
                    # Validate and sanitize each frame
                    if self._validate_frame_data(frame):
                        sanitized_frame = self.data_sanitizer.sanitize_frame(frame)
                        if sanitized_frame is not None:
                            frames.append(sanitized_frame)
                    
                    frame_count += 1
                
                cap.release()
            
            return frames
            
        except Exception as e:
            logger.error(f"Error loading video securely: {e}")
            raise SecurityError("Secure video loading failed")
    
    def _secure_visual_analysis(self, frames: List[np.ndarray], 
                              platform: str, content_type: str,
                              context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform visual analysis with security monitoring."""
        
        # This would integrate with the main IntelligentVisualLearningSystem
        # For now, return a secure placeholder result
        
        analysis_result = {
            'analysis_summary': {
                'overall_quality_score': 0.7,
                'platform_compatibility': 0.8,
                'security_checked': True,
                'processing_time': '2.3s'
            },
            'recommendations': [
                {
                    'category': 'color_optimization',
                    'description': 'Adjust color saturation for better engagement',
                    'priority': 'medium',
                    'security_approved': True
                }
            ],
            'security_metadata': {
                'request_id': context['request_id'],
                'processed_frames': len(frames),
                'security_level': 'high',
                'threat_score': 0.1
            }
        }
        
        return analysis_result
    
    def _sanitize_output(self, result: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize output data for security."""
        sanitized_result = {}
        
        # Copy safe fields
        safe_fields = [
            'analysis_summary', 'recommendations', 'visual_adjustments',
            'performance_predictions', 'implementation_guide'
        ]
        
        for field in safe_fields:
            if field in result:
                sanitized_result[field] = self._sanitize_nested_data(result[field])
        
        # Add security metadata
        sanitized_result['security_metadata'] = {
            'request_id': context['request_id'],
            'processed_securely': True,
            'sanitization_level': 'high'
        }
        
        # Remove any potential sensitive information
        sanitized_result = self.data_sanitizer.sanitize_output_data(sanitized_result)
        
        return sanitized_result
    
    def _sanitize_nested_data(self, data: Any) -> Any:
        """Recursively sanitize nested data structures."""
        if isinstance(data, dict):
            sanitized = {}
            for key, value in data.items():
                # Skip potentially sensitive keys
                if key.lower() in ['password', 'token', 'key', 'secret', 'private']:
                    continue
                sanitized[key] = self._sanitize_nested_data(value)
            return sanitized
        elif isinstance(data, list):
            return [self._sanitize_nested_data(item) for item in data]
        elif isinstance(data, str):
            # Remove potential injection attempts
            return self.data_sanitizer.sanitize_string(data)
        else:
            return data
    
    def _security_monitor_context(self, context: Dict[str, Any]):
        """Context manager for security monitoring."""
        class SecurityMonitor:
            def __init__(self, sec_context, logger_ref):
                self.context = sec_context
                self.logger = logger_ref
                self.start_time = datetime.now()
            
            def __enter__(self):
                self.logger._log_security_event('processing_started', self.context, {})
                return self
            
            def __exit__(self, exc_type, exc_val, exc_tb):
                end_time = datetime.now()
                duration = (end_time - self.start_time).total_seconds()
                
                event_data = {
                    'duration_seconds': duration,
                    'success': exc_type is None
                }
                
                if exc_type:
                    event_data['error_type'] = exc_type.__name__
                    event_data['error_message'] = str(exc_val)
                
                self.logger._log_security_event('processing_completed', self.context, event_data)
        
        return SecurityMonitor(context, self)
    
    def _log_security_event(self, event_type: str, context: Dict[str, Any], data: Dict[str, Any]):
        """Log security event."""
        event = {
            'timestamp': datetime.now().isoformat(),
            'event_type': event_type,
            'request_id': context.get('request_id'),
            'user_id': context.get('user_id'),
            'platform': context.get('platform'),
            'data': data
        }
        
        self.security_events.append(event)
        
        # Keep only recent events (last 1000)
        if len(self.security_events) > 1000:
            self.security_events = self.security_events[-1000:]
        
        # Log to system logger based on severity
        if event_type in ['security_violation', 'threat_detected', 'processing_error']:
            logger.warning(f"Security event: {event_type} - {data}")
        else:
            logger.info(f"Security event: {event_type}")
    
    def _check_rate_limit(self, user_id: Optional[str]) -> bool:
        """Check rate limiting for user."""
        if not user_id:
            return True  # Allow anonymous requests with basic limits
        
        # Simple rate limiting implementation
        # In production, this would use a proper rate limiting service
        current_time = datetime.now()
        rate_limit_window = timedelta(hours=1)
        max_requests_per_hour = 100
        
        # Count recent requests for this user
        recent_events = [
            event for event in self.security_events
            if (event.get('user_id') == user_id and 
                datetime.fromisoformat(event['timestamp']) > current_time - rate_limit_window)
        ]
        
        return len(recent_events) < max_requests_per_hour
    
    def encrypt_sensitive_data(self, data: str) -> str:
        """Encrypt sensitive data."""
        try:
            encrypted_data = self.cipher_suite.encrypt(data.encode())
            return base64.b64encode(encrypted_data).decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise SecurityError("Data encryption failed")
    
    def decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data."""
        try:
            decoded_data = base64.b64decode(encrypted_data.encode())
            decrypted_data = self.cipher_suite.decrypt(decoded_data)
            return decrypted_data.decode()
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise SecurityError("Data decryption failed")
    
    def get_security_report(self) -> Dict[str, Any]:
        """Get security monitoring report."""
        current_time = datetime.now()
        last_24h = current_time - timedelta(hours=24)
        
        recent_events = [
            event for event in self.security_events
            if datetime.fromisoformat(event['timestamp']) > last_24h
        ]
        
        event_counts = {}
        for event in recent_events:
            event_type = event['event_type']
            event_counts[event_type] = event_counts.get(event_type, 0) + 1
        
        return {
            'report_timestamp': current_time.isoformat(),
            'total_events_24h': len(recent_events),
            'event_breakdown': event_counts,
            'security_status': 'normal',  # Would be determined by analysis
            'threat_level': 'low',
            'recommendations': []
        }


class SecurityError(Exception):
    """Custom exception for security-related errors."""
    pass


class ThreatDetection:
    """Detects potential security threats in video content."""
    
    def analyze_content(self, content: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze content for potential threats."""
        threat_analysis = {
            'threat_detected': False,
            'threat_level': 'low',
            'threats': [],
            'confidence': 0.0
        }
        
        try:
            # Basic threat detection
            if isinstance(content, list):
                # Check for suspicious patterns in frames
                threat_analysis = self._analyze_frame_threats(content)
            elif isinstance(content, str):
                # Check file for threats
                threat_analysis = self._analyze_file_threats(content)
            
        except Exception as e:
            logger.error(f"Error in threat detection: {e}")
            threat_analysis['threats'].append('Threat analysis failed')
        
        return threat_analysis
    
    def _analyze_frame_threats(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze frames for potential threats."""
        threats = []
        max_threat_level = 'low'
        
        for i, frame in enumerate(frames[:10]):  # Check first 10 frames
            # Check for unusual patterns that might indicate malicious content
            if self._check_frame_anomalies(frame):
                threats.append(f'Anomalous patterns detected in frame {i}')
                max_threat_level = 'medium'
        
        return {
            'threat_detected': len(threats) > 0,
            'threat_level': max_threat_level,
            'threats': threats,
            'confidence': 0.6 if threats else 0.9
        }
    
    def _analyze_file_threats(self, file_path: str) -> Dict[str, Any]:
        """Analyze file for potential threats."""
        threats = []
        
        # Check file size
        if os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            if file_size > 500 * 1024 * 1024:  # 500MB
                threats.append('File size unusually large')
        
        return {
            'threat_detected': len(threats) > 0,
            'threat_level': 'low',
            'threats': threats,
            'confidence': 0.8
        }
    
    def _check_frame_anomalies(self, frame: np.ndarray) -> bool:
        """Check frame for anomalies that might indicate threats."""
        try:
            # Check for extreme values
            if np.any(frame < 0) or np.any(frame > 255):
                return True
            
            # Check for suspicious patterns (all black, all white, etc.)
            if np.all(frame == 0) or np.all(frame == 255):
                return True
            
            # Check for unrealistic dimensions
            height, width = frame.shape[:2]
            if height < 10 or width < 10 or height > 8192 or width > 8192:
                return True
            
            return False
            
        except Exception:
            return True  # Consider error as potential threat


class DataSanitizer:
    """Sanitizes data for safe processing."""
    
    def sanitize_frames(self, frames: List[np.ndarray]) -> List[np.ndarray]:
        """Sanitize list of frames."""
        sanitized = []
        
        for frame in frames:
            sanitized_frame = self.sanitize_frame(frame)
            if sanitized_frame is not None:
                sanitized.append(sanitized_frame)
        
        return sanitized
    
    def sanitize_frame(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """Sanitize individual frame."""
        try:
            # Ensure proper data type
            if frame.dtype != np.uint8:
                if frame.dtype == np.float32:
                    frame = (frame * 255).astype(np.uint8)
                else:
                    frame = frame.astype(np.uint8)
            
            # Clamp values to valid range
            frame = np.clip(frame, 0, 255)
            
            # Ensure proper shape
            if len(frame.shape) == 2:
                # Convert grayscale to RGB
                frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2RGB)
            elif len(frame.shape) == 3 and frame.shape[2] == 4:
                # Convert RGBA to RGB
                frame = cv2.cvtColor(frame, cv2.COLOR_RGBA2RGB)
            
            # Limit frame size
            height, width = frame.shape[:2]
            max_dimension = 2048
            
            if height > max_dimension or width > max_dimension:
                scale = max_dimension / max(height, width)
                new_height = int(height * scale)
                new_width = int(width * scale)
                frame = cv2.resize(frame, (new_width, new_height))
            
            return frame
            
        except Exception as e:
            logger.error(f"Error sanitizing frame: {e}")
            return None
    
    def sanitize_string(self, text: str) -> str:
        """Sanitize string data."""
        if not isinstance(text, str):
            return str(text)
        
        # Remove potential injection patterns
        dangerous_patterns = ['<script', 'javascript:', 'data:', 'vbscript:']
        sanitized = text
        
        for pattern in dangerous_patterns:
            sanitized = sanitized.replace(pattern, '')
        
        # Limit length
        max_length = 1000
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized
    
    def sanitize_output_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize output data structure."""
        # Remove any keys that might contain sensitive information
        sensitive_keys = ['internal_', 'debug_', 'raw_', 'model_weights', 'training_data']
        
        sanitized = {}
        for key, value in data.items():
            # Skip sensitive keys
            if any(sensitive in key.lower() for sensitive in sensitive_keys):
                continue
            
            if isinstance(value, dict):
                sanitized[key] = self.sanitize_output_data(value)
            elif isinstance(value, str):
                sanitized[key] = self.sanitize_string(value)
            else:
                sanitized[key] = value
        
        return sanitized


class ModelValidator:
    """Validates ML models for security."""
    
    def validate_model(self, model_path: str) -> Dict[str, Any]:
        """Validate ML model for security issues."""
        validation_result = {
            'is_safe': True,
            'issues': [],
            'model_info': {}
        }
        
        try:
            if not os.path.exists(model_path):
                validation_result['is_safe'] = False
                validation_result['issues'].append('Model file not found')
                return validation_result
            
            # Check file size
            file_size = os.path.getsize(model_path)
            max_model_size = 1024 * 1024 * 1024  # 1GB
            
            if file_size > max_model_size:
                validation_result['is_safe'] = False
                validation_result['issues'].append(f'Model file too large: {file_size} bytes')
            
            validation_result['model_info']['file_size'] = file_size
            
            # Additional model validation would go here
            # (checking for malicious code, validating model structure, etc.)
            
        except Exception as e:
            validation_result['is_safe'] = False
            validation_result['issues'].append(f'Model validation error: {e}')
        
        return validation_result
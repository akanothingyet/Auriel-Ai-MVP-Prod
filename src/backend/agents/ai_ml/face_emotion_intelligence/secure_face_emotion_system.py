"""
Secure Face & Emotion Intelligence System

Provides comprehensive security wrapper around the IntelligentFaceEmotionSystem
with authentication, authorization, input validation, adversarial detection,
rate limiting, and privacy protection.
"""

import hashlib
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import numpy as np
import threading

from backend.python.core.security.rate_limiter import RateLimiter
from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.session_manager import SessionManager
from ....core.security.audit_logger import AuditLogger
from ....video_processing.security.video_validator import VideoSecurityValidator
from ..security.adversarial_detector import AdversarialDetector
from .intelligent_face_emotion_system import IntelligentFaceEmotionSystem, FaceEmotionAnalysisResult


logger = logging.getLogger(__name__)


@dataclass
class FaceEmotionSecurityConfig:
    """Security configuration for face emotion analysis"""
    # Authentication
    require_authentication: bool = True
    allowed_roles: List[str] = None
    
    # Rate limiting
    max_requests_per_hour: int = 100
    max_concurrent_analyses: int = 5
    
    # Resource limits
    max_video_duration_seconds: int = 600  # 10 minutes
    max_video_size_mb: int = 500
    max_faces_per_frame: int = 10
    max_processing_time_seconds: int = 300  # 5 minutes
    
    # Privacy settings
    anonymize_faces: bool = True
    blur_face_regions: bool = False
    store_face_data: bool = False
    retention_days: int = 7
    
    # Security features
    enable_adversarial_detection: bool = True
    adversarial_threshold: float = 0.85
    enable_audit_logging: bool = True
    validate_video_content: bool = True
    
    def __post_init__(self):
        if self.allowed_roles is None:
            self.allowed_roles = ['user', 'admin', 'ml_analyst']


class SecureFaceEmotionSystem:
    """Secure wrapper for Intelligent Face & Emotion Analysis"""
    
    def __init__(self, config: Optional[FaceEmotionSecurityConfig] = None):
        self.config = config or FaceEmotionSecurityConfig()
        
        # Core system
        self.face_emotion_system = IntelligentFaceEmotionSystem()
        
        # Security components
        self.session_manager = SessionManager()
        self.rate_limiter = RateLimiter(
            max_requests=self.config.max_requests_per_hour,
            window_seconds=3600
        )
        self.input_validator = InputValidator()
        self.video_validator = VideoSecurityValidator()
        self.adversarial_detector = AdversarialDetector()
        self.audit_logger = AuditLogger()
        
        # Resource tracking
        self._active_analyses = {}
        self._analysis_lock = threading.Lock()
        
        # Privacy cache for anonymization
        self._face_hash_cache = {}
        self._cache_lock = threading.Lock()
        
        logger.info("Initialized Secure Face Emotion System with security controls")
    
    def analyze_video(
        self,
        video_path: str,
        session_id: str,
        platform: str = 'default',
        content_type: str = 'general',
        performance_data: Optional[Dict[str, float]] = None,
        skip_privacy_check: bool = False
    ) -> FaceEmotionAnalysisResult:
        """Securely analyze video with face and emotion intelligence"""
        
        try:
            # 1. Authentication check
            user_context = self._authenticate_session(session_id)
            
            # 2. Authorization check
            self._authorize_analysis(user_context)
            
            # 3. Rate limiting
            self._check_rate_limit(user_context['user_id'])
            
            # 4. Resource availability check
            self._check_resource_availability(user_context['user_id'])
            
            # 5. Input validation
            validated_path = self._validate_video_input(video_path)
            platform = self._validate_platform(platform)
            content_type = self._validate_content_type(content_type)
            
            # 6. Video security validation
            if self.config.validate_video_content:
                self._validate_video_security(validated_path)
            
            # 7. Start resource tracking
            analysis_id = self._start_analysis_tracking(user_context['user_id'], video_path)
            
            try:
                # 8. Perform analysis with security monitoring
                result = self._perform_secure_analysis(
                    validated_path,
                    platform,
                    content_type,
                    performance_data,
                    user_context,
                    skip_privacy_check
                )
                
                # 9. Apply privacy protection
                if not skip_privacy_check:
                    result = self._apply_privacy_protection(result, user_context)
                
                # 10. Audit successful analysis
                self._audit_analysis_success(user_context, video_path, result)
                
                return result
                
            finally:
                # Always clean up resources
                self._end_analysis_tracking(analysis_id)
                
        except Exception as e:
            # Audit failures
            self._audit_analysis_failure(session_id, video_path, str(e))
            logger.error(f"Secure face emotion analysis failed: {str(e)}")
            raise
    
    def _authenticate_session(self, session_id: str) -> Dict[str, Any]:
        """Authenticate user session"""
        if not self.config.require_authentication:
            return {'user_id': 'anonymous', 'roles': ['user']}
        
        session = self.session_manager.get_session(session_id)
        if not session:
            raise ValueError("Invalid or expired session")
        
        return session.data
    
    def _authorize_analysis(self, user_context: Dict[str, Any]):
        """Check if user is authorized for face emotion analysis"""
        user_roles = user_context.get('roles', [])
        
        if not any(role in self.config.allowed_roles for role in user_roles):
            raise PermissionError(
                f"User lacks required roles. Need one of: {self.config.allowed_roles}"
            )
    
    def _check_rate_limit(self, user_id: str):
        """Check rate limiting for user"""
        if not self.rate_limiter.check_limit(user_id):
            raise ValueError(
                f"Rate limit exceeded. Max {self.config.max_requests_per_hour} requests per hour"
            )
    
    def _check_resource_availability(self, user_id: str):
        """Check if resources are available for analysis"""
        with self._analysis_lock:
            user_analyses = [
                a for a in self._active_analyses.values()
                if a['user_id'] == user_id
            ]
            
            if len(user_analyses) >= self.config.max_concurrent_analyses:
                raise ValueError(
                    f"Maximum concurrent analyses ({self.config.max_concurrent_analyses}) reached"
                )
    
    def _validate_video_input(self, video_path: str) -> str:
        """Validate video input path"""
        # Validate path
        if not self.input_validator.validate_path(video_path):
            raise ValueError("Invalid video path")
        
        # Check file exists
        path = Path(video_path)
        if not path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        # Check file size
        file_size_mb = path.stat().st_size / (1024 * 1024)
        if file_size_mb > self.config.max_video_size_mb:
            raise ValueError(
                f"Video file too large: {file_size_mb:.1f}MB "
                f"(max: {self.config.max_video_size_mb}MB)"
            )
        
        return str(path.absolute())
    
    def _validate_platform(self, platform: str) -> str:
        """Validate platform parameter"""
        allowed_platforms = [
            'default', 'youtube', 'tiktok', 'instagram', 
            'twitter', 'facebook', 'linkedin'
        ]
        
        platform = platform.lower().strip()
        if platform not in allowed_platforms:
            raise ValueError(f"Invalid platform. Must be one of: {allowed_platforms}")
        
        return platform
    
    def _validate_content_type(self, content_type: str) -> str:
        """Validate content type parameter"""
        allowed_types = [
            'general', 'tutorial', 'entertainment', 'vlog',
            'news', 'educational', 'commercial', 'reaction'
        ]
        
        content_type = content_type.lower().strip()
        if content_type not in allowed_types:
            raise ValueError(f"Invalid content type. Must be one of: {allowed_types}")
        
        return content_type
    
    def _validate_video_security(self, video_path: str):
        """Validate video file security"""
        is_safe, security_report = self.video_validator.validate_video(video_path)
        
        if not is_safe:
            raise ValueError(
                f"Video failed security validation: {security_report.get('reason', 'Unknown')}"
            )
    
    def _start_analysis_tracking(self, user_id: str, video_path: str) -> str:
        """Start tracking analysis for resource management"""
        analysis_id = f"{user_id}_{int(time.time() * 1000)}"
        
        with self._analysis_lock:
            self._active_analyses[analysis_id] = {
                'user_id': user_id,
                'video_path': video_path,
                'start_time': time.time(),
                'status': 'running'
            }
        
        return analysis_id
    
    def _end_analysis_tracking(self, analysis_id: str):
        """End analysis tracking"""
        with self._analysis_lock:
            if analysis_id in self._active_analyses:
                del self._active_analyses[analysis_id]
    
    def _perform_secure_analysis(
        self,
        video_path: str,
        platform: str,
        content_type: str,
        performance_data: Optional[Dict[str, float]],
        user_context: Dict[str, Any],
        skip_privacy_check: bool
    ) -> FaceEmotionAnalysisResult:
        """Perform analysis with security monitoring"""
        
        start_time = time.time()
        
        # Set timeout for analysis
        def timeout_handler():
            time.sleep(self.config.max_processing_time_seconds)
            raise TimeoutError("Analysis exceeded maximum processing time")
        
        timeout_thread = threading.Thread(target=timeout_handler)
        timeout_thread.daemon = True
        timeout_thread.start()
        
        try:
            # Perform core analysis
            result = self.face_emotion_system.analyze_video(
                video_path,
                platform,
                content_type,
                performance_data
            )
            
            # Check for adversarial patterns if enabled
            if self.config.enable_adversarial_detection:
                self._check_adversarial_patterns(result, user_context)
            
            # Validate result integrity
            self._validate_analysis_result(result)
            
            return result
            
        finally:
            processing_time = time.time() - start_time
            logger.info(f"Face emotion analysis completed in {processing_time:.2f}s")
    
    def _check_adversarial_patterns(
        self,
        result: FaceEmotionAnalysisResult,
        user_context: Dict[str, Any]
    ):
        """Check for adversarial patterns in analysis"""
        
        # Check emotion patterns
        suspicious_patterns = []
        
        # Check for unusual emotion distributions
        if result.emotion_peaks:
            emotion_intensities = [peak['intensity'] for peak in result.emotion_peaks]
            if emotion_intensities:
                # Check for suspiciously uniform intensities
                intensity_std = np.std(emotion_intensities)
                if intensity_std < 0.01:  # Very low variance
                    suspicious_patterns.append("uniform_emotion_intensities")
                
                # Check for impossible emotion combinations
                for peak in result.emotion_peaks:
                    if 'emotions' in peak:
                        emotions = peak['emotions']
                        # Check for contradictory emotions
                        if emotions.get('joy', 0) > 0.8 and emotions.get('sadness', 0) > 0.8:
                            suspicious_patterns.append("contradictory_emotions")
        
        # Check face quality patterns
        if hasattr(result, 'face_quality_analysis'):
            quality_scores = result.face_quality_analysis.get('quality_scores', {})
            
            # Check for manipulated face metrics
            if all(score > 0.95 for score in quality_scores.values()):
                suspicious_patterns.append("perfect_face_quality")
        
        # Use adversarial detector for deeper analysis
        if result.emotion_peaks:
            for peak in result.emotion_peaks[:5]:  # Check first 5 peaks
                if 'face_features' in peak:
                    features = np.array(peak['face_features'])
                    is_adversarial, confidence = self.adversarial_detector.detect_adversarial_input(
                        features
                    )
                    
                    if is_adversarial and confidence > self.config.adversarial_threshold:
                        suspicious_patterns.append(f"adversarial_face_peak_{confidence:.2f}")
        
        # Log and potentially block if suspicious
        if suspicious_patterns:
            self.audit_logger.log_security_event(
                'adversarial_detection',
                user_context.get('user_id', 'unknown'),
                {
                    'patterns': suspicious_patterns,
                    'video_id': result.video_id,
                    'action': 'flagged'
                }
            )
            
            # Don't block but add warning to result
            if not hasattr(result, 'security_warnings'):
                result.security_warnings = []
            result.security_warnings.extend(suspicious_patterns)
    
    def _validate_analysis_result(self, result: FaceEmotionAnalysisResult):
        """Validate analysis result integrity"""
        # Check required fields
        required_fields = [
            'emotion_engagement_score', 'face_quality_score',
            'viral_potential', 'emotion_peaks'
        ]
        
        for field in required_fields:
            if not hasattr(result, field):
                raise ValueError(f"Analysis result missing required field: {field}")
        
        # Validate score ranges
        scores = [
            result.emotion_engagement_score,
            result.face_quality_score,
            result.viral_potential
        ]
        
        for score in scores:
            if not 0 <= score <= 1:
                raise ValueError(f"Invalid score value: {score}")
    
    def _apply_privacy_protection(
        self,
        result: FaceEmotionAnalysisResult,
        user_context: Dict[str, Any]
    ) -> FaceEmotionAnalysisResult:
        """Apply privacy protection to results"""
        
        if not self.config.anonymize_faces:
            return result
        
        # Anonymize face data in emotion peaks
        if result.emotion_peaks:
            for peak in result.emotion_peaks:
                if 'face_bbox' in peak:
                    # Replace exact coordinates with relative regions
                    bbox = peak['face_bbox']
                    peak['face_region'] = self._get_face_region(bbox)
                    del peak['face_bbox']
                
                if 'face_id' in peak:
                    # Hash face IDs for anonymization
                    peak['face_id'] = self._hash_face_id(peak['face_id'])
        
        # Remove detailed face quality metrics that could identify individuals
        if hasattr(result, 'face_quality_analysis'):
            sensitive_keys = ['facial_features', 'landmark_positions', 'face_embeddings']
            for key in sensitive_keys:
                if key in result.face_quality_analysis:
                    del result.face_quality_analysis[key]
        
        # Add privacy notice
        result.privacy_protected = True
        result.privacy_level = 'anonymized'
        
        return result
    
    def _get_face_region(self, bbox: List[float]) -> str:
        """Convert bbox to general region description"""
        x_center = (bbox[0] + bbox[2]) / 2
        y_center = (bbox[1] + bbox[3]) / 2
        
        horizontal = 'left' if x_center < 0.33 else 'center' if x_center < 0.67 else 'right'
        vertical = 'top' if y_center < 0.33 else 'middle' if y_center < 0.67 else 'bottom'
        
        return f"{vertical}_{horizontal}"
    
    def _hash_face_id(self, face_id: str) -> str:
        """Create anonymized hash of face ID"""
        with self._cache_lock:
            if face_id in self._face_hash_cache:
                return self._face_hash_cache[face_id]
            
            # Create stable hash
            hash_input = f"{face_id}_face_emotion_privacy"
            hashed = hashlib.sha256(hash_input.encode()).hexdigest()[:8]
            
            self._face_hash_cache[face_id] = hashed
            return hashed
    
    def _audit_analysis_success(
        self,
        user_context: Dict[str, Any],
        video_path: str,
        result: FaceEmotionAnalysisResult
    ):
        """Audit successful analysis"""
        if not self.config.enable_audit_logging:
            return
        
        self.audit_logger.log_ml_operation(
            'face_emotion_analysis',
            user_context.get('user_id', 'unknown'),
            {
                'video_path': Path(video_path).name,  # Log filename only
                'platform': result.platform,
                'content_type': result.content_type,
                'viral_potential': result.viral_potential,
                'processing_time': getattr(result, 'processing_time', 0),
                'privacy_protected': getattr(result, 'privacy_protected', False),
                'status': 'success'
            }
        )
    
    def _audit_analysis_failure(
        self,
        session_id: str,
        video_path: str,
        error: str
    ):
        """Audit failed analysis"""
        if not self.config.enable_audit_logging:
            return
        
        self.audit_logger.log_ml_operation(
            'face_emotion_analysis',
            session_id,
            {
                'video_path': Path(video_path).name if video_path else 'unknown',
                'error': error[:200],  # Truncate error message
                'status': 'failed'
            }
        )
    
    def learn_from_feedback(
        self,
        session_id: str,
        video_id: str,
        actual_performance: Dict[str, float],
        platform: str
    ):
        """Securely learn from video performance feedback"""
        
        try:
            # Authenticate
            user_context = self._authenticate_session(session_id)
            
            # Validate inputs
            if not self.input_validator.validate_json_size(str(actual_performance), 1024):
                raise ValueError("Performance data too large")
            
            platform = self._validate_platform(platform)
            
            # Validate performance metrics
            for key, value in actual_performance.items():
                if not isinstance(value, (int, float)) or value < 0 or value > 1:
                    raise ValueError(f"Invalid performance metric: {key}={value}")
            
            # Perform learning
            self.face_emotion_system.learn_from_feedback(
                video_id,
                actual_performance,
                platform
            )
            
            # Audit
            self.audit_logger.log_ml_operation(
                'face_emotion_learning',
                user_context.get('user_id', 'unknown'),
                {
                    'video_id': video_id,
                    'platform': platform,
                    'metrics_learned': list(actual_performance.keys())
                }
            )
            
        except Exception as e:
            logger.error(f"Secure learning failed: {str(e)}")
            raise
    
    def get_platform_insights(
        self,
        session_id: str,
        platform: str
    ) -> Dict[str, Any]:
        """Get platform insights with security checks"""
        
        # Authenticate
        user_context = self._authenticate_session(session_id)
        
        # Validate platform
        platform = self._validate_platform(platform)
        
        # Get insights
        insights = self.face_emotion_system.get_platform_insights(platform)
        
        # Apply privacy filtering
        if 'top_patterns' in insights:
            # Remove any PII from patterns
            insights['top_patterns'] = [
                pattern for pattern in insights['top_patterns']
                if not self._contains_pii(pattern)
            ]
        
        return insights
    
    def _contains_pii(self, text: str) -> bool:
        """Check if text contains potential PII"""
        # Simple check for common PII patterns
        pii_patterns = ['@', 'email', 'phone', 'address', 'ssn', 'id']
        return any(pattern in text.lower() for pattern in pii_patterns)
    
    def cleanup_expired_data(self):
        """Clean up expired face emotion data based on retention policy"""
        if not self.config.store_face_data:
            return
        
        cutoff_date = datetime.now() - timedelta(days=self.config.retention_days)
        
        # Clean analysis history
        original_count = len(self.face_emotion_system.analysis_history)
        self.face_emotion_system.analysis_history = [
            result for result in self.face_emotion_system.analysis_history
            if result.timestamp > cutoff_date
        ]
        
        removed_count = original_count - len(self.face_emotion_system.analysis_history)
        
        if removed_count > 0:
            logger.info(f"Cleaned up {removed_count} expired face emotion analyses")
            
            self.audit_logger.log_security_event(
                'data_cleanup',
                'system',
                {
                    'component': 'face_emotion',
                    'removed_count': removed_count,
                    'retention_days': self.config.retention_days
                }
            )
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status of the system"""
        with self._analysis_lock:
            active_count = len(self._active_analyses)
            active_users = list(set(
                a['user_id'] for a in self._active_analyses.values()
            ))
        
        return {
            'authentication_enabled': self.config.require_authentication,
            'adversarial_detection_enabled': self.config.enable_adversarial_detection,
            'privacy_protection_enabled': self.config.anonymize_faces,
            'active_analyses': active_count,
            'active_users': len(active_users),
            'rate_limit_config': {
                'max_per_hour': self.config.max_requests_per_hour,
                'max_concurrent': self.config.max_concurrent_analyses
            },
            'retention_policy': {
                'store_data': self.config.store_face_data,
                'retention_days': self.config.retention_days
            }
        }
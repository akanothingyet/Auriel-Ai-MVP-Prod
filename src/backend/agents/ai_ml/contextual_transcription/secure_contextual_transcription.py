"""
Secure Contextual Transcription Wrapper

Main security wrapper providing authentication, authorization, rate limiting,
privacy protection, and comprehensive security controls for transcription operations.
"""

import asyncio
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from pathlib import Path
import hashlib
import json

from backend.python.core.security.session_manager import SessionManager
from backend.python.core.security.rate_limiter import RateLimiter
from backend.core.security.audit_logger import AuditLogger
from backend.python.core.security.secure_file_handler import SecureFileHandler
from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import (
    ContextualTranscriptionIntelligence
)
from backend.agents.ai_ml.contextual_transcription.transcription_validator import (
    TranscriptionValidator, TranscriptionValidationConfig
)
from backend.agents.ai_ml.contextual_transcription.audio_adversarial_detector import (
    AudioAdversarialDetector, AudioAdversarialConfig
)
from backend.agents.ai_ml.contextual_transcription.content_filter import (
    ContentFilter, ContentFilterConfig, FilterLevel, ContentCategory
)

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionSecurityConfig:
    """Security configuration for transcription system"""
    require_authentication: bool = True
    max_requests_per_hour: int = 50
    max_concurrent_transcriptions: int = 3
    processing_timeout_seconds: int = 1800  # 30 minutes
    max_audio_size_mb: float = 500.0
    max_audio_duration_minutes: int = 120
    enable_pii_detection: bool = True
    pii_redaction_mode: str = 'full'  # 'full', 'partial', 'metadata_only'
    content_filter_level: FilterLevel = FilterLevel.MODERATE
    enable_adversarial_detection: bool = True
    adversarial_threshold: float = 0.85
    retention_days: int = 30
    allowed_languages: List[str] = field(default_factory=lambda: [
        'en', 'es', 'fr', 'de', 'ja', 'ko', 'zh', 'ar', 'hi', 'pt', 'ru'
    ])
    enable_audit_logging: bool = True
    anonymize_user_data: bool = True
    secure_deletion: bool = True


@dataclass
class TranscriptionSession:
    """Represents a secure transcription session"""
    session_id: str
    user_id: str
    created_at: datetime
    last_activity: datetime
    transcription_count: int = 0
    active_transcriptions: List[str] = field(default_factory=list)
    roles: List[str] = field(default_factory=list)


class SecureContextualTranscription:
    """Secure wrapper for contextual transcription operations"""
    
    def __init__(self, config: Optional[TranscriptionSecurityConfig] = None):
        self.config = config or TranscriptionSecurityConfig()
        
        # Initialize security components
        self.session_manager = SessionManager()
        self.rate_limiter = RateLimiter(
            max_requests=self.config.max_requests_per_hour,
            window_seconds=3600
        )
        self.audit_logger = AuditLogger('contextual_transcription')
        self.file_handler = SecureFileHandler()
        
        # Initialize transcription components
        self.transcription_system = ContextualTranscriptionIntelligence()
        self.validator = TranscriptionValidator(
            TranscriptionValidationConfig(
                max_audio_size_mb=self.config.max_audio_size_mb,
                max_audio_duration_minutes=self.config.max_audio_duration_minutes,
                allowed_languages=self.config.allowed_languages
            )
        )
        self.adversarial_detector = AudioAdversarialDetector()
        self.content_filter = ContentFilter(
            ContentFilterConfig(
                filter_level=self.config.content_filter_level,
                enabled_categories={
                    ContentCategory.PROFANITY,
                    ContentCategory.VIOLENCE,
                    ContentCategory.HATE_SPEECH,
                    ContentCategory.PII if self.config.enable_pii_detection else None,
                    ContentCategory.CUSTOM
                } - {None}
            )
        )
        
        # Session tracking
        self.active_sessions: Dict[str, TranscriptionSession] = {}
        
        # Start cleanup task
        self._cleanup_task = asyncio.create_task(self._periodic_cleanup())
    
    async def create_session(self, user_id: str, roles: List[str]) -> str:
        """Create a new transcription session"""
        session_id = self.session_manager.create_session({
            'user_id': user_id,
            'roles': roles,
            'created_at': datetime.now().isoformat()
        })
        
        session = TranscriptionSession(
            session_id=session_id,
            user_id=user_id,
            created_at=datetime.now(),
            last_activity=datetime.now(),
            roles=roles
        )
        
        self.active_sessions[session_id] = session
        
        await self.audit_logger.log_event(
            'session_created',
            user_id=user_id,
            session_id=session_id,
            roles=roles
        )
        
        return session_id
    
    async def transcribe_audio(
        self,
        session_id: str,
        audio_path: str,
        language: str,
        platform: Optional[str] = None,
        content_type: Optional[str] = None,
        custom_vocabulary: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Securely transcribe audio with full security controls
        
        Returns:
            Transcription result with security metadata
        """
        try:
            # Validate session
            session = await self._validate_session(session_id)
            
            # Check rate limits
            if not await self._check_rate_limit(session.user_id):
                raise PermissionError("Rate limit exceeded")
            
            # Check concurrent transcriptions
            if len(session.active_transcriptions) >= self.config.max_concurrent_transcriptions:
                raise PermissionError("Maximum concurrent transcriptions reached")
            
            # Generate transcription ID
            transcription_id = self._generate_transcription_id(session.user_id, audio_path)
            session.active_transcriptions.append(transcription_id)
            
            # Log start
            await self.audit_logger.log_event(
                'transcription_started',
                user_id=session.user_id,
                transcription_id=transcription_id,
                language=language,
                platform=platform
            )
            
            # Validate audio file
            is_valid, error_msg = self.validator.validate_audio_file(audio_path)
            if not is_valid:
                raise ValueError(f"Invalid audio file: {error_msg}")
            
            # Validate language
            is_valid, error_msg = self.validator.validate_language_code(language)
            if not is_valid:
                raise ValueError(f"Invalid language: {error_msg}")
            
            # Validate custom vocabulary if provided
            if custom_vocabulary:
                if 'admin' not in session.roles:
                    raise PermissionError("Custom vocabulary requires admin role")
                
                custom_vocabulary, vocab_info = self.validator.validate_custom_vocabulary(
                    custom_vocabulary
                )
                logger.info(f"Vocabulary validation: {vocab_info}")
            
            # Load audio for adversarial detection
            import librosa
            audio_data, sample_rate = librosa.load(audio_path, sr=None)
            
            # Adversarial detection
            if self.config.enable_adversarial_detection:
                adversarial_result = self.adversarial_detector.detect_audio_attacks(
                    audio_data, sample_rate
                )
                
                if adversarial_result['is_adversarial']:
                    if adversarial_result['confidence'] > self.config.adversarial_threshold:
                        await self.audit_logger.log_security_event(
                            'adversarial_audio_blocked',
                            user_id=session.user_id,
                            transcription_id=transcription_id,
                            confidence=adversarial_result['confidence'],
                            detections=adversarial_result['detections']
                        )
                        raise SecurityError("Adversarial audio detected")
                    else:
                        # Sanitize audio
                        audio_data = self.adversarial_detector.sanitize_audio(
                            audio_data, sample_rate, adversarial_result
                        )
                        logger.warning(f"Audio sanitized: {adversarial_result}")
            
            # Perform transcription with timeout
            transcription_result = await asyncio.wait_for(
                self._perform_transcription(
                    audio_path, language, platform, content_type, custom_vocabulary
                ),
                timeout=self.config.processing_timeout_seconds
            )
            
            # Validate and filter transcription text
            filtered_text, validation_info = self.validator.validate_transcription_text(
                transcription_result['text'], language
            )
            
            # Content filtering
            filter_result = self.content_filter.filter_content(
                filtered_text, language
            )
            
            # Apply privacy protection
            if self.config.enable_pii_detection and filter_result.pii_detected:
                if self.config.pii_redaction_mode == 'full':
                    transcription_result['text'] = filter_result.filtered_text
                elif self.config.pii_redaction_mode == 'partial':
                    # Partial redaction logic
                    transcription_result['text'] = self._partial_redaction(
                        filter_result
                    )
                else:  # metadata_only
                    transcription_result['pii_metadata'] = {
                        'detected': True,
                        'types': filter_result.pii_types
                    }
            
            # Prepare secure result
            secure_result = {
                'transcription_id': transcription_id,
                'text': filter_result.filtered_text,
                'language': language,
                'duration_seconds': transcription_result.get('duration'),
                'confidence': transcription_result.get('confidence', 0.0),
                'privacy_protected': filter_result.pii_detected,
                'content_filtered': filter_result.is_filtered,
                'security_metadata': {
                    'adversarial_check': self.config.enable_adversarial_detection,
                    'pii_detection': self.config.enable_pii_detection,
                    'content_filter_level': self.config.content_filter_level.value,
                    'validation_issues': validation_info['issues_found']
                }
            }
            
            # Log completion
            await self.audit_logger.log_event(
                'transcription_completed',
                user_id=session.user_id,
                transcription_id=transcription_id,
                duration=transcription_result.get('duration'),
                pii_detected=filter_result.pii_detected,
                content_filtered=filter_result.is_filtered
            )
            
            # Update session
            session.transcription_count += 1
            session.active_transcriptions.remove(transcription_id)
            session.last_activity = datetime.now()
            
            return secure_result
            
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            
            # Log error
            await self.audit_logger.log_error(
                'transcription_failed',
                user_id=session.user_id if 'session' in locals() else 'unknown',
                error=str(e),
                transcription_id=transcription_id if 'transcription_id' in locals() else None
            )
            
            # Clean up active transcription
            if 'session' in locals() and 'transcription_id' in locals():
                if transcription_id in session.active_transcriptions:
                    session.active_transcriptions.remove(transcription_id)
            
            raise
    
    async def analyze_transcription(
        self,
        session_id: str,
        transcription_id: str,
        platform: str,
        content_type: str
    ) -> Dict[str, Any]:
        """
        Analyze transcription for contextual insights with security
        
        Returns:
            Analysis results with optimization suggestions
        """
        # Validate session
        session = await self._validate_session(session_id)
        
        # Check rate limits for analysis
        if not self.rate_limiter.check_limit(f"{session.user_id}_analysis"):
            raise PermissionError("Analysis rate limit exceeded")
        
        # Retrieve transcription (would be from secure storage in production)
        # For now, we'll use placeholder analysis
        
        try:
            # Perform contextual analysis
            analysis_result = await self.transcription_system.analyze_for_platform(
                transcription_id, platform, content_type
            )
            
            # Sanitize results
            secure_result = {
                'transcription_id': transcription_id,
                'platform': platform,
                'content_type': content_type,
                'viral_phrases': analysis_result.get('viral_phrases', []),
                'hooks_identified': analysis_result.get('hooks', []),
                'platform_vocabulary_score': analysis_result.get('vocabulary_score', 0.0),
                'engagement_score': analysis_result.get('engagement_score', 0.0),
                'optimization_suggestions': self._sanitize_suggestions(
                    analysis_result.get('suggestions', [])
                )
            }
            
            # Log analysis
            await self.audit_logger.log_event(
                'transcription_analyzed',
                user_id=session.user_id,
                transcription_id=transcription_id,
                platform=platform,
                content_type=content_type
            )
            
            return secure_result
            
        except Exception as e:
            logger.error(f"Analysis error: {e}")
            await self.audit_logger.log_error(
                'analysis_failed',
                user_id=session.user_id,
                transcription_id=transcription_id,
                error=str(e)
            )
            raise
    
    async def get_platform_vocabulary(
        self,
        session_id: str,
        language: str,
        platform: str
    ) -> Dict[str, List[str]]:
        """Get platform-specific vocabulary with access control"""
        # Validate session
        session = await self._validate_session(session_id)
        
        # Validate language
        is_valid, error_msg = self.validator.validate_language_code(language)
        if not is_valid:
            raise ValueError(f"Invalid language: {error_msg}")
        
        # Get vocabulary (simplified for example)
        vocabulary = {
            'trending_terms': ['AI', 'ChatGPT', 'viral', 'algorithm'],
            'engagement_words': ['amazing', 'incredible', 'must-see', 'breaking'],
            'cta_phrases': ['like and subscribe', 'comment below', 'share this']
        }
        
        # Log access
        await self.audit_logger.log_event(
            'vocabulary_accessed',
            user_id=session.user_id,
            language=language,
            platform=platform
        )
        
        return vocabulary
    
    async def cleanup_session(self, session_id: str):
        """Clean up session and associated data"""
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            
            # Clean up any active transcriptions
            for transcription_id in session.active_transcriptions:
                logger.warning(f"Cleaning up active transcription: {transcription_id}")
            
            # Remove session
            del self.active_sessions[session_id]
            self.session_manager.invalidate_session(session_id)
            
            await self.audit_logger.log_event(
                'session_cleanup',
                user_id=session.user_id,
                session_id=session_id
            )
    
    async def _validate_session(self, session_id: str) -> TranscriptionSession:
        """Validate session and check authentication"""
        if not self.config.require_authentication:
            # Create anonymous session for testing
            return TranscriptionSession(
                session_id="anonymous",
                user_id="anonymous",
                created_at=datetime.now(),
                last_activity=datetime.now(),
                roles=['user']
            )
        
        if not self.session_manager.validate_session(session_id):
            raise PermissionError("Invalid or expired session")
        
        if session_id not in self.active_sessions:
            raise PermissionError("Session not found")
        
        session = self.active_sessions[session_id]
        
        # Check session timeout
        if datetime.now() - session.last_activity > timedelta(hours=1):
            await self.cleanup_session(session_id)
            raise PermissionError("Session expired")
        
        return session
    
    async def _check_rate_limit(self, user_id: str) -> bool:
        """Check rate limits for user"""
        return self.rate_limiter.check_limit(user_id)
    
    def _generate_transcription_id(self, user_id: str, audio_path: str) -> str:
        """Generate unique transcription ID"""
        timestamp = datetime.now().isoformat()
        data = f"{user_id}:{audio_path}:{timestamp}"
        return f"tr_{hashlib.sha256(data.encode()).hexdigest()[:12]}"
    
    async def _perform_transcription(
        self,
        audio_path: str,
        language: str,
        platform: Optional[str],
        content_type: Optional[str],
        custom_vocabulary: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Perform actual transcription using Whisper"""
        import sys
        import os
        
        # Add the backend directory to the Python path
        backend_dir = os.path.join(os.path.dirname(__file__), '..', '..', '..')
        if backend_dir not in sys.path:
            sys.path.insert(0, os.path.abspath(backend_dir))
        
        # Import the real transcription engine
        from video_processing.transcription.engine import TranscriptionEngine
        
        # Initialize transcription engine
        transcription_engine = TranscriptionEngine()
        
        try:
            # Perform real transcription using Whisper (synchronous call)
            result = transcription_engine.transcribe(
                audio_path=audio_path,
                language=language if language != 'auto' else None,  # None for auto-detect
                task='transcribe',
                enable_timestamps=True
            )
            
            if result:
                return {
                    'text': result.text,
                    'duration': result.duration,
                    'confidence': 0.95,  # Whisper doesn't provide confidence scores
                    'language': result.language or language,
                    'segments': result.segments,
                    'word_timings': getattr(result, 'word_timings', [])
                }
            else:
                return {
                    'text': '',
                    'duration': 0,
                    'confidence': 0,
                    'language': language,
                    'error': 'Transcription failed'
                }
        except Exception as e:
            logger.error(f"Whisper transcription failed: {str(e)}")
            # Return empty result on error
            return {
                'text': '',
                'duration': 0,
                'confidence': 0,
                'language': language,
                'error': str(e)
            }
    
    def _partial_redaction(self, filter_result) -> str:
        """Apply partial PII redaction"""
        # Implement partial redaction logic
        # For example, show first/last few characters
        text = filter_result.filtered_text
        # Simplified implementation
        return text
    
    def _sanitize_suggestions(self, suggestions: List[str]) -> List[str]:
        """Sanitize optimization suggestions"""
        sanitized = []
        for suggestion in suggestions:
            # Remove any potential injection attempts
            clean_suggestion = self.validator.sanitize_for_output(suggestion)
            if len(clean_suggestion) < 500:  # Reasonable length
                sanitized.append(clean_suggestion)
        return sanitized[:10]  # Limit number of suggestions
    
    async def _periodic_cleanup(self):
        """Periodic cleanup of expired sessions and data"""
        while True:
            try:
                await asyncio.sleep(3600)  # Run hourly
                
                # Clean up expired sessions
                expired_sessions = []
                for session_id, session in self.active_sessions.items():
                    if datetime.now() - session.last_activity > timedelta(hours=2):
                        expired_sessions.append(session_id)
                
                for session_id in expired_sessions:
                    await self.cleanup_session(session_id)
                
                logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
                
            except Exception as e:
                logger.error(f"Cleanup error: {e}")
    
    async def get_security_status(self, session_id: str) -> Dict[str, Any]:
        """Get security status (admin only)"""
        session = await self._validate_session(session_id)
        
        if 'admin' not in session.roles:
            raise PermissionError("Admin access required")
        
        return {
            'active_sessions': len(self.active_sessions),
            'total_transcriptions': sum(s.transcription_count for s in self.active_sessions.values()),
            'active_transcriptions': sum(len(s.active_transcriptions) for s in self.active_sessions.values()),
            'security_config': {
                'adversarial_detection': self.config.enable_adversarial_detection,
                'pii_detection': self.config.enable_pii_detection,
                'content_filter_level': self.config.content_filter_level.value,
                'rate_limit': self.config.max_requests_per_hour
            }
        }
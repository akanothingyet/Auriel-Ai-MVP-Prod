"""
Secure video handler - Main security interface for video processing
"""

import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Union, List
from datetime import datetime
import tempfile
import shutil

from backend.core.security.session_manager import SessionManager
from backend.core.security.rate_limiter import RateLimiter
from backend.video_processing.security.video_validator import VideoSecurityValidator, VideoSecurityConfig
from backend.video_processing.security.secure_subprocess import SecureSubprocess
from backend.video_processing.input.handler import VideoInputHandler
from backend.video_processing.core.processor import VideoProcessor
from backend.video_processing.ai.analyzer import VideoAnalyzer
from backend.video_processing.audio.processor import AudioProcessor
from backend.video_processing.transcription.engine import TranscriptionEngine
from backend.video_processing.optimization.manager import OptimizationManager

logger = logging.getLogger(__name__)

class SecureVideoHandler:
    """Secure wrapper for all video processing operations"""
    
    def __init__(self, security_config: VideoSecurityConfig = None):
        # Security components
        self.security_config = security_config or VideoSecurityConfig()
        self.validator = VideoSecurityValidator(self.security_config)
        self.secure_subprocess = SecureSubprocess()
        self.session_manager = SessionManager()
        self.rate_limiter = RateLimiter(limit=100, window=3600)  # 100 operations per hour
        
        # Initialize secure temporary directory
        self.secure_temp_dir = tempfile.mkdtemp(prefix="auriel_secure_video_")
        os.chmod(self.secure_temp_dir, 0o700)  # Owner only
        
        # Video processing components (lazy initialization)
        self._input_handler = None
        self._processor = None
        self._analyzer = None
        self._audio_processor = None
        self._transcription_engine = None
        self._optimization_manager = None
        
    def create_session(self, user_id: str) -> str:
        """Create a new processing session"""
        session_id = self.session_manager.create_session({
            'user_id': user_id,
            'created_at': datetime.now().isoformat(),
            'operations': []
        })
        return session_id
        
    def process_video(self, session_id: str, video_path: Union[str, Path], 
                     operation: str, **kwargs) -> Dict[str, Any]:
        """Securely process a video with session validation"""
        # Validate session
        session = self.session_manager.get_session(session_id)
        if not session:
            return {'error': 'Invalid session', 'code': 'INVALID_SESSION'}
            
        user_id = session['data'].get('user_id', 'anonymous')
        
        # Rate limiting
        if not self.rate_limiter.is_allowed(f"{operation}_{user_id}"):
            return {'error': 'Rate limit exceeded', 'code': 'RATE_LIMIT'}
            
        # Touch session to keep it alive
        self.session_manager.touch_session(session_id)
        
        # Validate video file
        validation_result = self.validator.validate_video_file(video_path, user_id)
        if not validation_result['valid']:
            return {
                'error': validation_result.get('error', 'Validation failed'),
                'code': 'VALIDATION_FAILED',
                'security_issues': validation_result.get('security_issues', [])
            }
            
        # Log operation
        session['data']['operations'].append({
            'operation': operation,
            'timestamp': datetime.now().isoformat(),
            'video_hash': validation_result.get('file_hash')
        })
        
        # Route to appropriate secure processor
        try:
            if operation == 'extract_metadata':
                return self._secure_extract_metadata(video_path)
            elif operation == 'process_frames':
                return self._secure_process_frames(video_path, **kwargs)
            elif operation == 'analyze_content':
                return self._secure_analyze_content(video_path, **kwargs)
            elif operation == 'extract_audio':
                return self._secure_extract_audio(video_path, **kwargs)
            elif operation == 'transcribe':
                return self._secure_transcribe(video_path, **kwargs)
            else:
                return {'error': 'Unknown operation', 'code': 'UNKNOWN_OPERATION'}
                
        except Exception as e:
            logger.error(f"Secure processing error: {e}")
            return {'error': 'Processing failed', 'code': 'PROCESSING_ERROR'}
            
    def _secure_extract_metadata(self, video_path: Path) -> Dict[str, Any]:
        """Securely extract video metadata"""
        try:
            # Use secure subprocess for ffprobe
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                str(video_path)
            ]
            
            result = self.secure_subprocess.run_command(cmd, timeout=30)
            
            if result.returncode != 0:
                return {'error': 'Metadata extraction failed', 'code': 'FFPROBE_ERROR'}
                
            import json
            metadata = json.loads(result.stdout)
            
            # Sanitize metadata before returning
            return self._sanitize_metadata(metadata)
            
        except Exception as e:
            logger.error(f"Metadata extraction error: {e}")
            return {'error': 'Metadata extraction failed', 'code': 'EXTRACTION_ERROR'}
            
    def _sanitize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Remove potentially sensitive information from metadata"""
        # Remove file paths and system information
        if 'format' in metadata:
            metadata['format'].pop('filename', None)
            
        # Remove potentially sensitive tags
        sensitive_keys = ['creation_time', 'location', 'copyright', 'author', 'comment']
        
        if 'format' in metadata and 'tags' in metadata['format']:
            for key in sensitive_keys:
                metadata['format']['tags'].pop(key, None)
                
        return metadata
        
    def _secure_process_frames(self, video_path: Path, **kwargs) -> Dict[str, Any]:
        """Securely process video frames"""
        if not self._processor:
            self._processor = VideoProcessor(self.secure_temp_dir)
            
        # Create secure output path
        output_path = self.validator.create_secure_output_path(video_path)
        
        try:
            # Process with security restrictions
            # Use the processor but with secure subprocess for ffmpeg operations
            success = self._processor.scale_video(
                video_path, 
                output_path,
                kwargs.get('resolution', (1920, 1080))
            )
            
            if success:
                return {
                    'success': True,
                    'output_path': str(output_path),
                    'size': output_path.stat().st_size
                }
            else:
                return {'error': 'Processing failed', 'code': 'PROCESSING_FAILED'}
                
        finally:
            # Clean up output file after a timeout
            self._schedule_cleanup(output_path, timeout=3600)  # 1 hour
            
    def _secure_analyze_content(self, video_path: Path, **kwargs) -> Dict[str, Any]:
        """Securely analyze video content"""
        if not self._analyzer:
            self._analyzer = VideoAnalyzer()
            
        # Limit analysis scope for security
        max_frames = kwargs.get('max_frames', 100)
        sample_rate = kwargs.get('sample_rate', 30)
        
        try:
            results = self._analyzer.analyze_video(video_path, sample_rate=sample_rate)
            
            # Limit results size
            if 'frame_results' in results:
                results['frame_results'] = results['frame_results'][:max_frames]
                
            return {
                'success': True,
                'analysis': results.get('summary', {}),
                'frame_count': results.get('total_frames', 0)
            }
            
        except Exception as e:
            logger.error(f"Content analysis error: {e}")
            return {'error': 'Analysis failed', 'code': 'ANALYSIS_ERROR'}
            
    def _secure_extract_audio(self, video_path: Path, **kwargs) -> Dict[str, Any]:
        """Securely extract audio from video"""
        if not self._audio_processor:
            self._audio_processor = AudioProcessor(self.secure_temp_dir)
            
        output_path = self.validator.create_secure_output_path(video_path, suffix="_audio")
        
        try:
            audio_path = self._audio_processor.extract_audio(video_path, output_path)
            
            if audio_path:
                return {
                    'success': True,
                    'audio_path': str(audio_path),
                    'size': Path(audio_path).stat().st_size
                }
            else:
                return {'error': 'Audio extraction failed', 'code': 'AUDIO_ERROR'}
                
        finally:
            self._schedule_cleanup(output_path, timeout=3600)
            
    def _secure_transcribe(self, video_path: Path, **kwargs) -> Dict[str, Any]:
        """Securely transcribe video"""
        if not self._transcription_engine:
            self._transcription_engine = TranscriptionEngine(
                model_size=kwargs.get('model_size', 'base')
            )
            
        # Extract audio first
        audio_result = self._secure_extract_audio(video_path)
        if not audio_result.get('success'):
            return audio_result
            
        audio_path = audio_result['audio_path']
        
        try:
            # Limit transcription options for security
            result = self._transcription_engine.transcribe(
                audio_path,
                language=kwargs.get('language'),
                task='transcribe',  # Don't allow translate
                enable_timestamps=True,
                enable_diarization=kwargs.get('enable_diarization', False)
            )
            
            if result:
                return {
                    'success': True,
                    'transcription': result.full_text[:10000],  # Limit text size
                    'language': result.language,
                    'word_count': result.word_count
                }
            else:
                return {'error': 'Transcription failed', 'code': 'TRANSCRIPTION_ERROR'}
                
        finally:
            # Clean up audio file
            try:
                Path(audio_path).unlink()
            except:
                pass
                
    def _schedule_cleanup(self, file_path: Path, timeout: int = 3600):
        """Schedule file cleanup after timeout"""
        import threading
        
        def cleanup():
            try:
                if file_path.exists():
                    file_path.unlink()
            except:
                pass
                
        timer = threading.Timer(timeout, cleanup)
        timer.daemon = True
        timer.start()
        
    def cleanup_session(self, session_id: str):
        """Clean up session and associated resources"""
        session = self.session_manager.get_session(session_id)
        if session:
            # Log session end
            logger.info(f"Cleaning up session {session_id} for user {session['data'].get('user_id')}")
            
        self.session_manager.delete_session(session_id)
        
    def cleanup_all(self):
        """Clean up all temporary resources"""
        try:
            shutil.rmtree(self.secure_temp_dir)
        except:
            pass
            
    def get_security_stats(self) -> Dict[str, Any]:
        """Get security statistics"""
        return {
            'active_sessions': len(self.session_manager.sessions),
            'rate_limiter_stats': {
                'total_requests': sum(len(reqs) for reqs in self.rate_limiter.requests.values()),
                'limited_identifiers': len(self.rate_limiter.requests)
            },
            'temp_dir_size': self._get_dir_size(self.secure_temp_dir),
            'security_config': {
                'max_file_size_gb': self.security_config.max_file_size / (1024**3),
                'max_duration_hours': self.security_config.max_duration_seconds / 3600,
                'content_scanning': self.security_config.enable_content_scanning
            }
        }
        
    def _get_dir_size(self, path: Path) -> int:
        """Get directory size in bytes"""
        total = 0
        try:
            for entry in path.rglob('*'):
                if entry.is_file():
                    total += entry.stat().st_size
        except:
            pass
        return total
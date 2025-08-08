"""
Secure video validation and sanitization
"""

import os
import hashlib
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional, Union, Tuple, List
import subprocess
import shlex
import logging
from dataclasses import dataclass
from datetime import datetime

try:
    import magic
except ImportError:
    magic = None

from backend.core.security.input_validator import InputValidator
from backend.core.security.secure_file_handler import SecureFileHandler
from backend.core.security.rate_limiter import RateLimiter
from backend.core.filesystem import SafePath

logger = logging.getLogger(__name__)

@dataclass
class VideoSecurityConfig:
    """Security configuration for video processing"""
    max_file_size: int = 10 * 1024 * 1024 * 1024  # 10GB (reduced from 50GB)
    allowed_mime_types: tuple = (
        'video/mp4', 'video/quicktime', 'video/x-msvideo',
        'video/x-matroska', 'video/webm', 'video/x-flv'
    )
    allowed_extensions: tuple = (
        '.mp4', '.mov', '.avi', '.mkv', '.webm', '.flv',
        '.m4v', '.mpg', '.mpeg', '.3gp'
    )
    max_resolution: Tuple[int, int] = (7680, 4320)  # 8K max
    max_fps: float = 120.0
    max_duration_seconds: int = 36000  # 10 hours
    min_file_size: int = 1024  # 1KB minimum
    enable_content_scanning: bool = True
    quarantine_suspicious: bool = True

class VideoSecurityValidator:
    """Comprehensive security validation for video files"""
    
    def __init__(self, config: VideoSecurityConfig = None):
        self.config = config or VideoSecurityConfig()
        self.input_validator = InputValidator()
        self.file_handler = SecureFileHandler()
        self.safe_path = SafePath()
        self.rate_limiter = RateLimiter(limit=10, window=60)  # 10 validations per minute
        
        # Initialize magic for MIME type detection
        if magic:
            try:
                self.mime_detector = magic.Magic(mime=True)
            except:
                logger.warning("python-magic not available, using basic MIME detection")
                self.mime_detector = None
        else:
            logger.warning("python-magic not installed, using basic MIME detection")
            self.mime_detector = None
            
    def validate_video_file(self, file_path: Union[str, Path], 
                          user_id: str = "anonymous") -> Dict[str, Any]:
        """Comprehensive security validation of video file"""
        # Rate limiting
        if not self.rate_limiter.is_allowed(f"validate_{user_id}"):
            return {
                'valid': False,
                'error': 'Rate limit exceeded',
                'security_issues': ['rate_limit_exceeded']
            }
            
        try:
            # Sanitize and validate path
            file_path = self.safe_path.validate(file_path)
            
            # Basic file checks
            if not file_path.exists():
                return {'valid': False, 'error': 'File does not exist'}
                
            if not file_path.is_file():
                return {'valid': False, 'error': 'Not a file'}
                
            # File size validation
            file_size = file_path.stat().st_size
            if file_size > self.config.max_file_size:
                return {
                    'valid': False,
                    'error': f'File too large: {file_size / (1024**3):.2f}GB',
                    'security_issues': ['file_size_exceeded']
                }
                
            if file_size < self.config.min_file_size:
                return {
                    'valid': False,
                    'error': 'File too small',
                    'security_issues': ['suspicious_file_size']
                }
                
            # Extension validation
            if file_path.suffix.lower() not in self.config.allowed_extensions:
                return {
                    'valid': False,
                    'error': f'Invalid extension: {file_path.suffix}',
                    'security_issues': ['invalid_extension']
                }
                
            # MIME type validation
            mime_type = self._get_mime_type(file_path)
            if mime_type and mime_type not in self.config.allowed_mime_types:
                return {
                    'valid': False,
                    'error': f'Invalid MIME type: {mime_type}',
                    'security_issues': ['mime_type_mismatch']
                }
                
            # Deep file inspection
            inspection_result = self._inspect_video_file(file_path)
            if not inspection_result['valid']:
                return inspection_result
                
            # Content scanning if enabled
            if self.config.enable_content_scanning:
                scan_result = self._scan_video_content(file_path)
                if scan_result.get('malicious'):
                    if self.config.quarantine_suspicious:
                        self._quarantine_file(file_path)
                    return {
                        'valid': False,
                        'error': 'Suspicious content detected',
                        'security_issues': scan_result.get('issues', ['suspicious_content'])
                    }
                    
            # Calculate file hash for integrity
            file_hash = self.file_handler.hash_file(file_path)
            
            return {
                'valid': True,
                'file_path': str(file_path),
                'file_size': file_size,
                'mime_type': mime_type,
                'file_hash': file_hash,
                'inspection': inspection_result
            }
            
        except Exception as e:
            logger.error(f"Security validation error: {e}")
            return {
                'valid': False,
                'error': 'Security validation failed',
                'security_issues': ['validation_error']
            }
            
    def _get_mime_type(self, file_path: Path) -> Optional[str]:
        """Safely detect MIME type"""
        try:
            if self.mime_detector:
                return self.mime_detector.from_file(str(file_path))
            else:
                # Fallback to extension-based detection
                ext_map = {
                    '.mp4': 'video/mp4',
                    '.mov': 'video/quicktime',
                    '.avi': 'video/x-msvideo',
                    '.mkv': 'video/x-matroska',
                    '.webm': 'video/webm'
                }
                return ext_map.get(file_path.suffix.lower())
        except:
            return None
            
    def _inspect_video_file(self, file_path: Path) -> Dict[str, Any]:
        """Deep inspection of video file using ffprobe"""
        try:
            # Sanitize file path for command
            safe_path = shlex.quote(str(file_path))
            
            # Use ffprobe with safe parameters
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                '-show_error',
                safe_path
            ]
            
            # Execute with timeout
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,  # 30 second timeout
                check=False
            )
            
            if result.returncode != 0:
                return {
                    'valid': False,
                    'error': 'Invalid video file',
                    'security_issues': ['invalid_video_format']
                }
                
            import json
            try:
                data = json.loads(result.stdout)
            except json.JSONDecodeError:
                return {
                    'valid': False,
                    'error': 'Invalid ffprobe output',
                    'security_issues': ['corrupted_video']
                }
                
            # Validate video properties
            security_issues = []
            
            # Check for video stream
            video_streams = [s for s in data.get('streams', []) 
                           if s.get('codec_type') == 'video']
            
            if not video_streams:
                security_issues.append('no_video_stream')
                
            for stream in video_streams:
                # Resolution check
                width = stream.get('width', 0)
                height = stream.get('height', 0)
                if width > self.config.max_resolution[0] or height > self.config.max_resolution[1]:
                    security_issues.append('resolution_exceeded')
                    
                # FPS check
                fps_str = stream.get('r_frame_rate', '0/1')
                try:
                    if '/' in fps_str:
                        numerator, denominator = fps_str.split('/')
                        fps = float(numerator) / float(denominator) if float(denominator) != 0 else 0
                    else:
                        fps = float(fps_str)
                    if fps > self.config.max_fps:
                        security_issues.append('fps_exceeded')
                except (ValueError, ZeroDivisionError):
                    pass
                    
            # Duration check
            format_info = data.get('format', {})
            duration = float(format_info.get('duration', 0))
            if duration > self.config.max_duration_seconds:
                security_issues.append('duration_exceeded')
                
            # Check for suspicious metadata
            if self._has_suspicious_metadata(format_info):
                security_issues.append('suspicious_metadata')
                
            return {
                'valid': len(security_issues) == 0,
                'security_issues': security_issues,
                'properties': {
                    'duration': duration,
                    'streams': len(data.get('streams', [])),
                    'format': format_info.get('format_name')
                }
            }
            
        except subprocess.TimeoutExpired:
            return {
                'valid': False,
                'error': 'Video inspection timeout',
                'security_issues': ['inspection_timeout']
            }
        except Exception as e:
            logger.error(f"Video inspection error: {e}")
            return {
                'valid': False,
                'error': 'Inspection failed',
                'security_issues': ['inspection_error']
            }
            
    def _has_suspicious_metadata(self, format_info: Dict[str, Any]) -> bool:
        """Check for suspicious metadata patterns"""
        tags = format_info.get('tags', {})
        
        # Check for suspicious patterns
        suspicious_patterns = [
            'script', 'eval', 'exec', 'system',
            '../', '..\\', 'cmd.exe', '/bin/sh'
        ]
        
        for key, value in tags.items():
            value_str = str(value).lower()
            for pattern in suspicious_patterns:
                if pattern in value_str:
                    return True
                    
        return False
        
    def _scan_video_content(self, file_path: Path) -> Dict[str, Any]:
        """Scan video content for malicious patterns"""
        # This is a placeholder for actual content scanning
        # In production, integrate with antivirus or custom scanning
        return {'malicious': False}
        
    def _quarantine_file(self, file_path: Path):
        """Move suspicious file to quarantine"""
        quarantine_dir = self.safe_path.get_temp_dir() / "quarantine"
        quarantine_dir.mkdir(exist_ok=True)
        
        # Generate unique quarantine name
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_hash = hashlib.sha256(str(file_path).encode()).hexdigest()[:8]
        quarantine_path = quarantine_dir / f"{timestamp}_{file_hash}_{file_path.name}"
        
        try:
            import shutil
            shutil.move(str(file_path), str(quarantine_path))
            logger.warning(f"File quarantined: {file_path} -> {quarantine_path}")
        except Exception as e:
            logger.error(f"Failed to quarantine file: {e}")
            
    def sanitize_ffmpeg_params(self, params: List[str]) -> List[str]:
        """Sanitize parameters for ffmpeg/ffprobe commands"""
        sanitized = []
        
        # Whitelist of safe ffmpeg parameters
        safe_params = {
            '-i', '-v', '-f', '-c', '-codec', '-b', '-r', '-s',
            '-t', '-ss', '-to', '-vf', '-af', '-map', '-metadata',
            '-y', '-n', '-preset', '-crf', '-qp', '-pix_fmt',
            'quiet', 'error', 'warning', 'info', 'verbose', 'debug',
            'copy', 'libx264', 'libx265', 'aac', 'mp3', 'opus'
        }
        
        for param in params:
            # Skip if it's a safe parameter
            if param in safe_params:
                sanitized.append(param)
            # For file paths, use shlex.quote
            elif param.startswith('/') or param.startswith('./') or '.' in param:
                sanitized.append(shlex.quote(param))
            # For other values, validate and sanitize
            else:
                # Remove any shell metacharacters
                clean_param = self.input_validator.sanitize_string(param)
                if clean_param:
                    sanitized.append(clean_param)
                    
        return sanitized
        
    def create_secure_output_path(self, input_path: Path, suffix: str = "_processed") -> Path:
        """Create a secure output path for processed video"""
        # Use secure temporary directory
        temp_dir = tempfile.mkdtemp(prefix="auriel_video_")
        
        # Generate safe filename
        safe_name = self.input_validator.sanitize_filename(input_path.stem)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        output_path = Path(temp_dir) / f"{safe_name}_{timestamp}{suffix}{input_path.suffix}"
        
        return output_path
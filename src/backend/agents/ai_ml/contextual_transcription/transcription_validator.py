"""
Transcription Content Validator

Comprehensive validation of transcription inputs and outputs to prevent
injection attacks, ensure data integrity, and maintain security standards.
"""

import re
import unicodedata
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
import mimetypes
import logging

try:
    from backend.core.filesystem.paths import SafePath
except ImportError:
    try:
        from backend.filesystem.paths import SafePath
    except ImportError:
        # Fallback: create a simple SafePath class
        class SafePath:
            def __init__(self, path):
                self.path = Path(path)
            def is_safe(self):
                return True
            def resolve(self):
                return self.path

try:
    from backend.python.core.security.input_validator import InputValidator
except ImportError:
    # Fallback: create a simple InputValidator class
    class InputValidator:
        @staticmethod
        def validate_text_content(text, **kwargs):
            return {"is_valid": True, "cleaned_text": text}
        @staticmethod
        def validate_file_path(path, **kwargs):
            return {"is_valid": True, "safe_path": path}

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionValidationConfig:
    """Configuration for transcription validation"""
    max_audio_size_mb: float = 500.0
    max_audio_duration_minutes: int = 120
    max_text_length: int = 100000
    max_vocabulary_size: int = 10000
    max_vocabulary_entry_length: int = 100
    allowed_audio_formats: List[str] = None
    allowed_languages: List[str] = None
    enable_unicode_normalization: bool = True
    strip_control_characters: bool = True
    
    def __post_init__(self):
        if self.allowed_audio_formats is None:
            self.allowed_audio_formats = [
                '.wav', '.mp3', '.flac', '.ogg', '.m4a',
                '.aac', '.wma', '.opus', '.webm'
            ]
        if self.allowed_languages is None:
            # ISO 639-1 language codes
            self.allowed_languages = [
                'en', 'es', 'fr', 'de', 'it', 'pt', 'ru', 'ja',
                'ko', 'zh', 'ar', 'hi', 'nl', 'pl', 'tr', 'sv'
            ]


class TranscriptionValidator:
    """Validates transcription inputs and outputs for security"""
    
    def __init__(self, config: Optional[TranscriptionValidationConfig] = None):
        self.config = config or TranscriptionValidationConfig()
        self.input_validator = InputValidator()
        
        # Compile regex patterns for efficiency
        self._control_char_pattern = re.compile(r'[\x00-\x1F\x7F-\x9F]')
        self._unicode_exploit_pattern = re.compile(
            r'[\u200B-\u200F\u202A-\u202E\u2060-\u2064\u206A-\u206F\uFEFF]'
        )
        self._homograph_pattern = re.compile(r'[а-яА-Я]')  # Cyrillic in Latin context
        self._injection_patterns = [
            re.compile(r'<script[^>]*>.*?</script>', re.IGNORECASE | re.DOTALL),
            re.compile(r'javascript:', re.IGNORECASE),
            re.compile(r'on\w+\s*=', re.IGNORECASE),  # Event handlers
            re.compile(r'<iframe[^>]*>', re.IGNORECASE),
            re.compile(r'eval\s*\(', re.IGNORECASE),
            re.compile(r'expression\s*\(', re.IGNORECASE),
        ]
    
    def validate_audio_file(
        self,
        file_path: str,
        file_size: Optional[int] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate audio file for transcription
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Validate path
            safe_path = SafePath(file_path)
            path = Path(safe_path.get())
            
            # Check file existence
            if not path.exists():
                return False, "File does not exist"
            
            # Validate extension
            ext = path.suffix.lower()
            if ext not in self.config.allowed_audio_formats:
                return False, f"Unsupported audio format: {ext}"
            
            # Validate MIME type
            mime_type, _ = mimetypes.guess_type(str(path))
            if mime_type and not mime_type.startswith(('audio/', 'video/')):
                return False, f"Invalid MIME type: {mime_type}"
            
            # Check file size
            if file_size is None:
                file_size = path.stat().st_size
            
            max_size_bytes = self.config.max_audio_size_mb * 1024 * 1024
            if file_size > max_size_bytes:
                return False, f"File too large: {file_size / 1024 / 1024:.1f}MB"
            
            # Additional validation could include:
            # - Magic number verification
            # - Audio header parsing
            # - Duration checking (requires audio library)
            
            return True, None
            
        except Exception as e:
            logger.error(f"Audio validation error: {e}")
            return False, "Validation error"
    
    def validate_transcription_text(
        self,
        text: str,
        language: Optional[str] = None
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Validate and sanitize transcription text
        
        Returns:
            Tuple of (sanitized_text, validation_info)
        """
        validation_info = {
            'original_length': len(text),
            'issues_found': [],
            'sanitized': False
        }
        
        if not text:
            return "", validation_info
        
        # Check length
        if len(text) > self.config.max_text_length:
            text = text[:self.config.max_text_length]
            validation_info['issues_found'].append('text_truncated')
            validation_info['sanitized'] = True
        
        # Unicode normalization
        if self.config.enable_unicode_normalization:
            normalized = unicodedata.normalize('NFKC', text)
            if normalized != text:
                text = normalized
                validation_info['issues_found'].append('unicode_normalized')
                validation_info['sanitized'] = True
        
        # Remove control characters
        if self.config.strip_control_characters:
            cleaned = self._control_char_pattern.sub('', text)
            if cleaned != text:
                text = cleaned
                validation_info['issues_found'].append('control_chars_removed')
                validation_info['sanitized'] = True
        
        # Check for Unicode exploits
        if self._unicode_exploit_pattern.search(text):
            text = self._unicode_exploit_pattern.sub('', text)
            validation_info['issues_found'].append('unicode_exploits_removed')
            validation_info['sanitized'] = True
        
        # Check for injection attempts
        for pattern in self._injection_patterns:
            if pattern.search(text):
                text = pattern.sub('', text)
                validation_info['issues_found'].append('injection_attempt_removed')
                validation_info['sanitized'] = True
        
        # Language validation
        if language and language not in self.config.allowed_languages:
            validation_info['issues_found'].append('unsupported_language')
        
        validation_info['final_length'] = len(text)
        return text, validation_info
    
    def validate_vocabulary_entry(self, entry: str) -> Tuple[bool, Optional[str]]:
        """
        Validate a custom vocabulary entry
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not entry:
            return False, "Empty vocabulary entry"
        
        if len(entry) > self.config.max_vocabulary_entry_length:
            return False, f"Entry too long: {len(entry)} characters"
        
        # Check for control characters
        if self._control_char_pattern.search(entry):
            return False, "Control characters not allowed"
        
        # Check for Unicode exploits
        if self._unicode_exploit_pattern.search(entry):
            return False, "Unicode exploits detected"
        
        # Check for injection patterns
        for pattern in self._injection_patterns:
            if pattern.search(entry):
                return False, "Injection pattern detected"
        
        # Additional checks for vocabulary entries
        if entry.strip() != entry:
            return False, "Leading/trailing whitespace not allowed"
        
        return True, None
    
    def validate_custom_vocabulary(
        self,
        vocabulary: List[str]
    ) -> Tuple[List[str], Dict[str, Any]]:
        """
        Validate and sanitize custom vocabulary list
        
        Returns:
            Tuple of (valid_entries, validation_info)
        """
        validation_info = {
            'total_entries': len(vocabulary),
            'valid_entries': 0,
            'invalid_entries': 0,
            'duplicates_removed': 0
        }
        
        if len(vocabulary) > self.config.max_vocabulary_size:
            vocabulary = vocabulary[:self.config.max_vocabulary_size]
            validation_info['truncated'] = True
        
        valid_entries = []
        seen = set()
        
        for entry in vocabulary:
            # Check for duplicates
            entry_lower = entry.lower()
            if entry_lower in seen:
                validation_info['duplicates_removed'] += 1
                continue
            
            # Validate entry
            is_valid, _ = self.validate_vocabulary_entry(entry)
            if is_valid:
                valid_entries.append(entry)
                seen.add(entry_lower)
                validation_info['valid_entries'] += 1
            else:
                validation_info['invalid_entries'] += 1
        
        return valid_entries, validation_info
    
    def validate_language_code(self, language: str) -> Tuple[bool, Optional[str]]:
        """
        Validate language code
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not language:
            return False, "Language code required"
        
        # Normalize to lowercase
        language = language.lower()
        
        # Check against allowed languages
        if language not in self.config.allowed_languages:
            return False, f"Unsupported language: {language}"
        
        # Validate format (ISO 639-1)
        if not re.match(r'^[a-z]{2}$', language):
            return False, "Invalid language code format"
        
        return True, None
    
    def validate_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and sanitize transcription metadata
        
        Returns:
            Sanitized metadata dictionary
        """
        if not isinstance(metadata, dict):
            return {}
        
        sanitized = {}
        
        # Define allowed metadata fields and their types
        allowed_fields = {
            'duration': (int, float),
            'confidence': (float,),
            'language': (str,),
            'speaker_count': (int,),
            'timestamp': (str,),
            'platform': (str,),
            'content_type': (str,)
        }
        
        for key, value in metadata.items():
            if key not in allowed_fields:
                continue
            
            expected_types = allowed_fields[key]
            if not isinstance(value, expected_types):
                continue
            
            # Additional validation for specific fields
            if key == 'confidence' and not 0 <= value <= 1:
                continue
            
            if key == 'language':
                is_valid, _ = self.validate_language_code(value)
                if not is_valid:
                    continue
            
            if key in ['platform', 'content_type'] and len(str(value)) > 50:
                continue
            
            sanitized[key] = value
        
        return sanitized
    
    def detect_homograph_attacks(self, text: str) -> List[Dict[str, Any]]:
        """
        Detect potential homograph attacks in text
        
        Returns:
            List of detected homograph instances
        """
        detections = []
        
        # Check for mixed scripts that could be homographs
        # This is a simplified check - production should use more comprehensive detection
        if self._homograph_pattern.search(text) and re.search(r'[a-zA-Z]', text):
            # Mixed Latin and Cyrillic
            detections.append({
                'type': 'mixed_scripts',
                'description': 'Mixed Latin and Cyrillic characters detected'
            })
        
        # Check for specific homograph characters
        homograph_chars = {
            'а': 'a', 'е': 'e', 'о': 'o', 'р': 'p',
            'с': 'c', 'у': 'y', 'х': 'x'
        }
        
        for char, latin_equiv in homograph_chars.items():
            if char in text:
                detections.append({
                    'type': 'homograph_character',
                    'character': char,
                    'looks_like': latin_equiv,
                    'position': text.index(char)
                })
        
        return detections
    
    def sanitize_for_output(self, text: str) -> str:
        """
        Final sanitization for safe output
        
        Returns:
            Sanitized text safe for output
        """
        # HTML escape if needed
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        text = text.replace("'", '&#x27;')
        
        return text
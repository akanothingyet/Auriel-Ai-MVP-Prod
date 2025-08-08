"""
Language Detection Module for Text Extraction - Checkpoint 9.6
Automatic language detection for optimal OCR processing
"""

import logging
import asyncio
from typing import List, Dict, Tuple, Optional
import numpy as np

try:
    import langdetect
    from langdetect import detect, detect_langs, LangDetectException
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False
    logging.warning("langdetect not available. Install with: pip install langdetect")

from .text_extraction_models import (
    SupportedLanguage, LanguageDetectionResult, LANGUAGE_MAPPINGS
)

logger = logging.getLogger(__name__)


class LanguageDetector:
    """
    Automatic language detection for text content
    
    Uses multiple detection methods:
    1. Text-based detection using langdetect
    2. Character frequency analysis
    3. Script detection (Latin, Cyrillic, Arabic, CJK, etc.)
    """
    
    def __init__(self):
        self.initialized = False
        
        # Character frequency patterns for different scripts
        self.script_patterns = {
            'latin': (ord('A'), ord('Z'), ord('a'), ord('z')),
            'cyrillic': (ord('А'), ord('я'), ord('Ё'), ord('ё')),
            'arabic': (ord('؀'), ord('ۿ')),
            'cjk': (ord('一'), ord('鿿')),
            'devanagari': (ord('ऀ'), ord('ॿ')),
            'thai': (ord('ก'), ord('๛')),
            'korean_hangul': (ord('가'), ord('힣')),
            'japanese_hiragana': (ord('ひ'), ord('ゖ')),
            'japanese_katakana': (ord('ア'), ord('ヿ'))
        }
        
        # Language to script mapping
        self.language_scripts = {
            SupportedLanguage.ENGLISH: 'latin',
            SupportedLanguage.SPANISH: 'latin',
            SupportedLanguage.FRENCH: 'latin',
            SupportedLanguage.GERMAN: 'latin',
            SupportedLanguage.ITALIAN: 'latin',
            SupportedLanguage.PORTUGUESE: 'latin',
            SupportedLanguage.DUTCH: 'latin',
            SupportedLanguage.RUSSIAN: 'cyrillic',
            SupportedLanguage.BULGARIAN: 'cyrillic',
            SupportedLanguage.UKRAINIAN: 'cyrillic',
            SupportedLanguage.ARABIC: 'arabic',
            SupportedLanguage.PERSIAN: 'arabic',
            SupportedLanguage.URDU: 'arabic',
            SupportedLanguage.HEBREW: 'arabic',
            SupportedLanguage.CHINESE_SIMPLIFIED: 'cjk',
            SupportedLanguage.CHINESE_TRADITIONAL: 'cjk',
            SupportedLanguage.JAPANESE: 'cjk',
            SupportedLanguage.KOREAN: 'korean_hangul',
            SupportedLanguage.THAI: 'thai',
            SupportedLanguage.HINDI: 'devanagari',
            SupportedLanguage.BENGALI: 'devanagari',
            SupportedLanguage.GUJARATI: 'devanagari',
            SupportedLanguage.MARATHI: 'devanagari'
        }
        
        # Common language patterns
        self.language_patterns = {
            'en': ['the', 'and', 'that', 'have', 'for', 'not', 'with', 'you', 'this', 'but'],
            'es': ['que', 'de', 'no', 'la', 'el', 'en', 'un', 'ser', 'se', 'te'],
            'fr': ['le', 'de', 'et', 'un', 'il', 'être', 'et', 'en', 'avoir', 'que'],
            'de': ['der', 'die', 'und', 'in', 'den', 'von', 'zu', 'das', 'mit', 'sich'],
            'ru': ['в', 'и', 'не', 'на', 'я', 'быть', 'тот', 'что', 'он', 'с'],
            'zh': ['的', '了', '在', '是', '我', '有', '和', '就', '不', '人'],
            'ja': ['の', 'に', 'は', 'を', 'た', 'が', 'で', 'て', 'と', 'し'],
            'ar': ['في', 'من', 'إلى', 'على', 'هذا', 'كان', 'التي', 'هي', 'أن', 'كل']
        }
        
    async def initialize(self) -> None:
        """Initialize language detection system"""
        if LANGDETECT_AVAILABLE:
            # Initialize langdetect seed for consistent results
            langdetect.DetectorFactory.seed = 0
            
        self.initialized = True
        logger.info("Language detector initialized successfully")
        
    async def detect_language(self, image: np.ndarray, extracted_text: str = None) -> LanguageDetectionResult:
        """
        Detect language from image or extracted text
        
        Args:
            image: Input image for visual script detection
            extracted_text: Pre-extracted text for analysis
            
        Returns:
            LanguageDetectionResult with detected language and confidence
        """
        if not self.initialized:
            await self.initialize()
            
        # If we have extracted text, use text-based detection
        if extracted_text and len(extracted_text.strip()) > 10:
            return await self._detect_from_text(extracted_text)
            
        # Otherwise, use visual script detection
        return await self._detect_from_visual_cues(image)
        
    async def _detect_from_text(self, text: str) -> LanguageDetectionResult:
        """Detect language from text content"""
        try:
            # Clean text
            clean_text = self._clean_text_for_detection(text)
            
            if len(clean_text) < 10:
                return LanguageDetectionResult(
                    language=SupportedLanguage.ENGLISH,
                    confidence=0.3,
                    script_type='latin'
                )
            
            # Use langdetect if available
            if LANGDETECT_AVAILABLE:
                try:
                    # Get detailed language probabilities
                    lang_probs = detect_langs(clean_text)
                    
                    if lang_probs:
                        primary_lang = lang_probs[0].lang
                        primary_confidence = lang_probs[0].prob
                        
                        # Convert to supported language
                        supported_lang = self._map_to_supported_language(primary_lang)
                        
                        # Get alternatives
                        alternatives = []
                        for lang_prob in lang_probs[1:4]:  # Top 3 alternatives
                            alt_lang = self._map_to_supported_language(lang_prob.lang)
                            if alt_lang != supported_lang:
                                alternatives.append((alt_lang, lang_prob.prob))
                        
                        # Determine script type
                        script_type = self._detect_script_from_text(clean_text)
                        
                        return LanguageDetectionResult(
                            language=supported_lang,
                            confidence=primary_confidence,
                            alternative_languages=alternatives,
                            script_type=script_type
                        )
                        
                except LangDetectException:
                    pass  # Fall back to manual detection
            
            # Fallback: Manual pattern-based detection
            return await self._detect_by_patterns(clean_text)
            
        except Exception as e:
            logger.error(f"Text language detection failed: {e}")
            return LanguageDetectionResult(
                language=SupportedLanguage.ENGLISH,
                confidence=0.1,
                script_type='latin'
            )
            
    async def _detect_from_visual_cues(self, image: np.ndarray) -> LanguageDetectionResult:
        """Detect language from visual characteristics of text in image"""
        try:
            # Analyze character distribution in the image
            # This is a simplified approach - in practice, you'd use more sophisticated
            # visual analysis techniques
            
            
            return LanguageDetectionResult(
                language=SupportedLanguage.ENGLISH,
                confidence=0.2,
                script_type='latin'
            )
            
        except Exception as e:
            logger.error(f"Visual language detection failed: {e}")
            return LanguageDetectionResult(
                language=SupportedLanguage.ENGLISH,
                confidence=0.1,
                script_type='latin'
            )
            
    async def _detect_by_patterns(self, text: str) -> LanguageDetectionResult:
        """Detect language using character and word patterns"""
        try:
            # Detect script first
            script_type = self._detect_script_from_text(text)
            
            # Score languages based on script and patterns
            language_scores = {}
            
            # Script-based scoring
            for lang, lang_script in self.language_scripts.items():
                if lang_script == script_type:
                    language_scores[lang] = 0.5  # Base score for matching script
                else:
                    language_scores[lang] = 0.1
            
            # Pattern-based scoring
            words = text.lower().split()
            for lang_code, patterns in self.language_patterns.items():
                supported_lang = self._map_to_supported_language(lang_code)
                if supported_lang in language_scores:
                    pattern_matches = sum(1 for word in words if word in patterns)
                    if words:
                        pattern_score = pattern_matches / len(words)
                        language_scores[supported_lang] += pattern_score * 0.3
            
            # Find best match
            if language_scores:
                best_lang = max(language_scores, key=language_scores.get)
                confidence = min(language_scores[best_lang], 0.9)
                
                return LanguageDetectionResult(
                    language=best_lang,
                    confidence=confidence,
                    script_type=script_type
                )
            
            # Default fallback
            return LanguageDetectionResult(
                language=SupportedLanguage.ENGLISH,
                confidence=0.2,
                script_type=script_type
            )
            
        except Exception as e:
            logger.error(f"Pattern-based language detection failed: {e}")
            return LanguageDetectionResult(
                language=SupportedLanguage.ENGLISH,
                confidence=0.1,
                script_type='latin'
            )
            
    def _detect_script_from_text(self, text: str) -> str:
        """Detect script type from text characters"""
        char_counts = {}
        total_chars = 0
        
        for char in text:
            char_code = ord(char)
            total_chars += 1
            
            for script, (start1, end1, start2, end2) in self.script_patterns.items():
                if (start1 <= char_code <= end1) or (start2 <= char_code <= end2):
                    char_counts[script] = char_counts.get(script, 0) + 1
                    break
        
        if not char_counts or total_chars == 0:
            return 'latin'
            
        # Find dominant script
        dominant_script = max(char_counts, key=char_counts.get)
        dominant_ratio = char_counts[dominant_script] / total_chars
        
        # Require at least 30% dominance
        if dominant_ratio >= 0.3:
            return dominant_script
        else:
            return 'mixed'
            
    def _map_to_supported_language(self, lang_code: str) -> SupportedLanguage:
        """Map language code to supported language enum"""
        lang_mapping = {
            'en': SupportedLanguage.ENGLISH,
            'zh-cn': SupportedLanguage.CHINESE_SIMPLIFIED,
            'zh': SupportedLanguage.CHINESE_SIMPLIFIED,
            'zh-tw': SupportedLanguage.CHINESE_TRADITIONAL,
            'ja': SupportedLanguage.JAPANESE,
            'ko': SupportedLanguage.KOREAN,
            'ru': SupportedLanguage.RUSSIAN,
            'es': SupportedLanguage.SPANISH,
            'fr': SupportedLanguage.FRENCH,
            'de': SupportedLanguage.GERMAN,
            'it': SupportedLanguage.ITALIAN,
            'pt': SupportedLanguage.PORTUGUESE,
            'ar': SupportedLanguage.ARABIC,
            'hi': SupportedLanguage.HINDI,
            'th': SupportedLanguage.THAI,
            'vi': SupportedLanguage.VIETNAMESE,
            'tr': SupportedLanguage.TURKISH,
            'pl': SupportedLanguage.POLISH,
            'nl': SupportedLanguage.DUTCH,
            'sv': SupportedLanguage.SWEDISH,
            'da': SupportedLanguage.DANISH,
            'no': SupportedLanguage.NORWEGIAN,
            'fi': SupportedLanguage.FINNISH,
            'hu': SupportedLanguage.HUNGARIAN,
            'cs': SupportedLanguage.CZECH,
            'sk': SupportedLanguage.SLOVAK,
            'ro': SupportedLanguage.ROMANIAN,
            'bg': SupportedLanguage.BULGARIAN,
            'hr': SupportedLanguage.CROATIAN,
            'sr': SupportedLanguage.SERBIAN,
            'sl': SupportedLanguage.SLOVENIAN,
            'et': SupportedLanguage.ESTONIAN,
            'lv': SupportedLanguage.LATVIAN,
            'lt': SupportedLanguage.LITHUANIAN,
            'el': SupportedLanguage.GREEK,
            'he': SupportedLanguage.HEBREW,
            'fa': SupportedLanguage.PERSIAN,
            'ur': SupportedLanguage.URDU,
            'bn': SupportedLanguage.BENGALI,
            'ta': SupportedLanguage.TAMIL,
            'te': SupportedLanguage.TELUGU,
            'gu': SupportedLanguage.GUJARATI,
            'kn': SupportedLanguage.KANNADA,
            'ml': SupportedLanguage.MALAYALAM,
            'mr': SupportedLanguage.MARATHI,
            'pa': SupportedLanguage.PUNJABI,
            'id': SupportedLanguage.INDONESIAN,
            'ms': SupportedLanguage.MALAY,
            'tl': SupportedLanguage.TAGALOG,
            'sw': SupportedLanguage.SWAHILI,
            'af': SupportedLanguage.AFRIKAANS,
            'ca': SupportedLanguage.CATALAN,
            'eu': SupportedLanguage.BASQUE,
            'gl': SupportedLanguage.GALICIAN,
            'cy': SupportedLanguage.WELSH,
            'ga': SupportedLanguage.IRISH,
            'mt': SupportedLanguage.MALTESE,
            'is': SupportedLanguage.ICELANDIC,
            'sq': SupportedLanguage.ALBANIAN,
            'mk': SupportedLanguage.MACEDONIAN,
            'bs': SupportedLanguage.BOSNIAN,
            'be': SupportedLanguage.BELARUSIAN,
            'uk': SupportedLanguage.UKRAINIAN,
            'kk': SupportedLanguage.KAZAKH,
            'uz': SupportedLanguage.UZBEK,
            'ky': SupportedLanguage.KYRGYZ,
            'tg': SupportedLanguage.TAJIK,
            'tk': SupportedLanguage.TURKMEN,
            'az': SupportedLanguage.AZERBAIJANI,
            'hy': SupportedLanguage.ARMENIAN,
            'ka': SupportedLanguage.GEORGIAN,
            'my': SupportedLanguage.BURMESE,
            'mn': SupportedLanguage.MONGOLIAN,
            'bo': SupportedLanguage.TIBETAN,
            'am': SupportedLanguage.AMHARIC
        }
        
        return lang_mapping.get(lang_code.lower(), SupportedLanguage.ENGLISH)
        
    def _clean_text_for_detection(self, text: str) -> str:
        """Clean text for better language detection"""
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Remove purely numeric content
        words = text.split()
        clean_words = []
        for word in words:
            # Keep words that contain at least some letters
            if any(c.isalpha() for c in word):
                clean_words.append(word)
                
        return ' '.join(clean_words)
        
    def get_supported_languages(self) -> List[SupportedLanguage]:
        """Get list of all supported languages"""
        return list(SupportedLanguage)
        
    def get_language_info(self, language: SupportedLanguage) -> Dict[str, str]:
        """Get information about a specific language"""
        language_info = {
            SupportedLanguage.ENGLISH: {"name": "English", "native": "English", "code": "en"},
            SupportedLanguage.CHINESE_SIMPLIFIED: {"name": "Chinese (Simplified)", "native": "中文(简体)", "code": "zh"},
            SupportedLanguage.CHINESE_TRADITIONAL: {"name": "Chinese (Traditional)", "native": "中文(繁體)", "code": "zh_tw"},
            SupportedLanguage.JAPANESE: {"name": "Japanese", "native": "日本語", "code": "ja"},
            SupportedLanguage.KOREAN: {"name": "Korean", "native": "한국어", "code": "ko"},
            SupportedLanguage.RUSSIAN: {"name": "Russian", "native": "Русский", "code": "ru"},
            SupportedLanguage.SPANISH: {"name": "Spanish", "native": "Español", "code": "es"},
            SupportedLanguage.FRENCH: {"name": "French", "native": "Français", "code": "fr"},
            SupportedLanguage.GERMAN: {"name": "German", "native": "Deutsch", "code": "de"},
            SupportedLanguage.ITALIAN: {"name": "Italian", "native": "Italiano", "code": "it"},
            SupportedLanguage.PORTUGUESE: {"name": "Portuguese", "native": "Português", "code": "pt"},
            SupportedLanguage.ARABIC: {"name": "Arabic", "native": "العربية", "code": "ar"},
            SupportedLanguage.HINDI: {"name": "Hindi", "native": "हिन्दी", "code": "hi"},
            SupportedLanguage.THAI: {"name": "Thai", "native": "ไทย", "code": "th"},
            SupportedLanguage.VIETNAMESE: {"name": "Vietnamese", "native": "Tiếng Việt", "code": "vi"}
            # Add more as needed...
        }
        
        return language_info.get(language, {"name": "Unknown", "native": "Unknown", "code": "unknown"})
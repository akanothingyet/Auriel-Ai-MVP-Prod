"""
Content Filtering System for Transcriptions

Filters inappropriate or harmful transcribed content with multi-language support,
context-aware filtering, and privacy protection.
"""

import re
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class FilterLevel(Enum):
    """Content filtering levels"""
    STRICT = "strict"      # Blocks all flagged content
    MODERATE = "moderate"  # Replaces inappropriate content
    PERMISSIVE = "permissive"  # Logs but allows content


class ContentCategory(Enum):
    """Categories of content to filter"""
    PROFANITY = "profanity"
    VIOLENCE = "violence"
    HATE_SPEECH = "hate_speech"
    PII = "personal_information"
    COPYRIGHT = "copyright"
    CUSTOM = "custom"


@dataclass
class FilterResult:
    """Result of content filtering"""
    original_text: str
    filtered_text: str
    is_filtered: bool
    categories_detected: List[ContentCategory]
    severity_score: float  # 0.0 to 1.0
    filter_details: List[Dict[str, Any]]
    pii_detected: bool = False
    pii_types: List[str] = field(default_factory=list)


@dataclass
class ContentFilterConfig:
    """Configuration for content filtering"""
    filter_level: FilterLevel = FilterLevel.MODERATE
    enabled_categories: Set[ContentCategory] = field(default_factory=lambda: set(ContentCategory))
    custom_blacklist: List[str] = field(default_factory=list)
    replacement_character: str = "*"
    pii_redaction_text: str = "[REDACTED]"
    min_word_length_to_filter: int = 3
    context_window_size: int = 5  # Words before/after for context
    severity_thresholds: Dict[FilterLevel, float] = field(default_factory=lambda: {
        FilterLevel.STRICT: 0.3,
        FilterLevel.MODERATE: 0.5,
        FilterLevel.PERMISSIVE: 0.8
    })


class ContentFilter:
    """Filters inappropriate or harmful content from transcriptions"""
    
    def __init__(self, config: Optional[ContentFilterConfig] = None):
        self.config = config or ContentFilterConfig()
        self._initialize_filters()
        self._compile_patterns()
    
    def _initialize_filters(self):
        """Initialize filter dictionaries for different languages"""
        # Profanity lists (simplified - production should use comprehensive lists)
        self.profanity_filters = {
            'en': {'fuck', 'shit', 'damn', 'hell', 'ass', 'bitch', 'bastard'},
            'es': {'mierda', 'joder', 'coño', 'puta', 'cabrón'},
            'fr': {'merde', 'putain', 'connard', 'salope'},
            # Add more languages as needed
        }
        
        # Violence-related terms
        self.violence_filters = {
            'en': {'kill', 'murder', 'assault', 'attack', 'bomb', 'weapon'},
            'es': {'matar', 'asesinar', 'asalto', 'ataque', 'bomba', 'arma'},
            'fr': {'tuer', 'assassiner', 'agression', 'attaque', 'bombe', 'arme'},
        }
        
        # Hate speech patterns (simplified)
        self.hate_speech_patterns = {
            'en': [
                r'\b(?:hate|kill|attack)\s+(?:all\s+)?(?:blacks?|whites?|asians?|jews?|muslims?)\b',
                r'\b(?:all\s+)?(?:blacks?|whites?|asians?|jews?|muslims?)\s+(?:are|should)\s+\w+',
            ],
        }
        
        # PII patterns
        self.pii_patterns = {
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
            'credit_card': r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
            'phone': r'\b(?:\+?1[-.\s]?)?\(?[2-9]\d{2}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b',
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'ip_address': r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
            'address': r'\b\d+\s+[A-Za-z\s]+(?:street|st|avenue|ave|road|rd|lane|ln|drive|dr|court|ct|place|pl|boulevard|blvd)\b',
        }
    
    def _compile_patterns(self):
        """Compile regex patterns for efficiency"""
        self.compiled_patterns = {}
        
        # Compile hate speech patterns
        for lang, patterns in self.hate_speech_patterns.items():
            self.compiled_patterns[f'hate_{lang}'] = [
                re.compile(pattern, re.IGNORECASE) for pattern in patterns
            ]
        
        # Compile PII patterns
        self.compiled_patterns['pii'] = {
            pii_type: re.compile(pattern, re.IGNORECASE)
            for pii_type, pattern in self.pii_patterns.items()
        }
    
    def filter_content(
        self,
        text: str,
        language: str = 'en',
        custom_filters: Optional[List[str]] = None
    ) -> FilterResult:
        """
        Filter content based on configuration
        
        Args:
            text: Text to filter
            language: Language code (ISO 639-1)
            custom_filters: Additional filters to apply
            
        Returns:
            FilterResult with filtered text and details
        """
        result = FilterResult(
            original_text=text,
            filtered_text=text,
            is_filtered=False,
            categories_detected=[],
            severity_score=0.0,
            filter_details=[]
        )
        
        # Check each enabled category
        if ContentCategory.PROFANITY in self.config.enabled_categories:
            self._filter_profanity(result, language)
        
        if ContentCategory.VIOLENCE in self.config.enabled_categories:
            self._filter_violence(result, language)
        
        if ContentCategory.HATE_SPEECH in self.config.enabled_categories:
            self._filter_hate_speech(result, language)
        
        if ContentCategory.PII in self.config.enabled_categories:
            self._filter_pii(result)
        
        if ContentCategory.COPYRIGHT in self.config.enabled_categories:
            self._filter_copyright(result)
        
        if ContentCategory.CUSTOM in self.config.enabled_categories:
            self._filter_custom(result, custom_filters)
        
        # Apply filtering based on level and severity
        if result.is_filtered:
            severity_threshold = self.config.severity_thresholds[self.config.filter_level]
            if result.severity_score >= severity_threshold:
                if self.config.filter_level == FilterLevel.STRICT:
                    # Block content entirely
                    result.filtered_text = "[Content blocked due to policy violation]"
                elif self.config.filter_level == FilterLevel.MODERATE:
                    # Content already replaced in individual filters
                    pass
                else:  # PERMISSIVE
                    # Restore original text but log
                    result.filtered_text = result.original_text
        
        return result
    
    def _filter_profanity(self, result: FilterResult, language: str):
        """Filter profanity from text"""
        if language not in self.profanity_filters:
            return
        
        profanity_set = self.profanity_filters[language]
        if self.config.custom_blacklist:
            profanity_set = profanity_set.union(set(self.config.custom_blacklist))
        
        words = result.filtered_text.split()
        filtered_words = []
        found_profanity = False
        
        for i, word in enumerate(words):
            word_lower = word.lower().strip('.,!?;:"')
            
            if (word_lower in profanity_set and 
                len(word_lower) >= self.config.min_word_length_to_filter):
                
                # Check context to reduce false positives
                if not self._is_false_positive(words, i, word_lower):
                    filtered_word = self._replace_word(word, preserve_case=True)
                    filtered_words.append(filtered_word)
                    found_profanity = True
                    
                    result.filter_details.append({
                        'category': ContentCategory.PROFANITY,
                        'word': word,
                        'position': i,
                        'severity': 0.6
                    })
                else:
                    filtered_words.append(word)
            else:
                filtered_words.append(word)
        
        if found_profanity:
            result.filtered_text = ' '.join(filtered_words)
            result.is_filtered = True
            result.categories_detected.append(ContentCategory.PROFANITY)
            result.severity_score = max(result.severity_score, 0.6)
    
    def _filter_violence(self, result: FilterResult, language: str):
        """Filter violence-related content"""
        if language not in self.violence_filters:
            return
        
        violence_terms = self.violence_filters[language]
        text_lower = result.filtered_text.lower()
        
        for term in violence_terms:
            if term in text_lower:
                # Check context - some uses might be legitimate
                if self._is_violent_context(result.filtered_text, term):
                    result.is_filtered = True
                    result.categories_detected.append(ContentCategory.VIOLENCE)
                    result.severity_score = max(result.severity_score, 0.7)
                    
                    # Replace if in moderate mode
                    if self.config.filter_level == FilterLevel.MODERATE:
                        pattern = re.compile(r'\b' + re.escape(term) + r'\b', re.IGNORECASE)
                        result.filtered_text = pattern.sub(
                            self._replace_word(term, preserve_case=False),
                            result.filtered_text
                        )
                    
                    result.filter_details.append({
                        'category': ContentCategory.VIOLENCE,
                        'term': term,
                        'severity': 0.7
                    })
    
    def _filter_hate_speech(self, result: FilterResult, language: str):
        """Filter hate speech patterns"""
        pattern_key = f'hate_{language}'
        if pattern_key not in self.compiled_patterns:
            return
        
        for pattern in self.compiled_patterns[pattern_key]:
            matches = pattern.finditer(result.filtered_text)
            for match in matches:
                result.is_filtered = True
                result.categories_detected.append(ContentCategory.HATE_SPEECH)
                result.severity_score = max(result.severity_score, 0.9)
                
                result.filter_details.append({
                    'category': ContentCategory.HATE_SPEECH,
                    'match': match.group(),
                    'position': match.start(),
                    'severity': 0.9
                })
                
                if self.config.filter_level == FilterLevel.MODERATE:
                    # Replace with generic message
                    result.filtered_text = result.filtered_text[:match.start()] + \
                                         "[inappropriate content]" + \
                                         result.filtered_text[match.end():]
    
    def _filter_pii(self, result: FilterResult):
        """Filter personal identifiable information"""
        for pii_type, pattern in self.compiled_patterns['pii'].items():
            matches = list(pattern.finditer(result.filtered_text))
            
            if matches:
                result.pii_detected = True
                result.pii_types.append(pii_type)
                result.is_filtered = True
                result.categories_detected.append(ContentCategory.PII)
                result.severity_score = max(result.severity_score, 0.8)
                
                # Replace PII with redaction text
                for match in reversed(matches):  # Reverse to maintain positions
                    result.filtered_text = (
                        result.filtered_text[:match.start()] +
                        self.config.pii_redaction_text +
                        result.filtered_text[match.end():]
                    )
                    
                    result.filter_details.append({
                        'category': ContentCategory.PII,
                        'pii_type': pii_type,
                        'position': match.start(),
                        'severity': 0.8
                    })
    
    def _filter_copyright(self, result: FilterResult):
        """Filter potential copyright violations"""
        # Simplified copyright detection - look for common patterns
        copyright_patterns = [
            r'©\s*\d{4}',
            r'copyright\s+\d{4}',
            r'all\s+rights\s+reserved',
            r'™|®',
        ]
        
        for pattern_str in copyright_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            if pattern.search(result.filtered_text):
                result.filter_details.append({
                    'category': ContentCategory.COPYRIGHT,
                    'pattern': pattern_str,
                    'severity': 0.5
                })
                
                # Note: We don't automatically filter copyright text,
                # just flag it for review
                result.categories_detected.append(ContentCategory.COPYRIGHT)
                result.severity_score = max(result.severity_score, 0.5)
    
    def _filter_custom(self, result: FilterResult, custom_filters: Optional[List[str]]):
        """Apply custom filters"""
        filters_to_apply = custom_filters or self.config.custom_blacklist
        
        for filter_term in filters_to_apply:
            pattern = re.compile(r'\b' + re.escape(filter_term) + r'\b', re.IGNORECASE)
            if pattern.search(result.filtered_text):
                result.is_filtered = True
                result.categories_detected.append(ContentCategory.CUSTOM)
                result.severity_score = max(result.severity_score, 0.5)
                
                if self.config.filter_level == FilterLevel.MODERATE:
                    result.filtered_text = pattern.sub(
                        self._replace_word(filter_term, preserve_case=False),
                        result.filtered_text
                    )
                
                result.filter_details.append({
                    'category': ContentCategory.CUSTOM,
                    'term': filter_term,
                    'severity': 0.5
                })
    
    def _replace_word(self, word: str, preserve_case: bool = True) -> str:
        """Replace word with censored version"""
        if len(word) <= 2:
            return self.config.replacement_character * len(word)
        
        if preserve_case:
            if word.isupper():
                return self.config.replacement_character * len(word)
            elif word[0].isupper():
                return word[0] + self.config.replacement_character * (len(word) - 1)
            else:
                return self.config.replacement_character * len(word)
        else:
            return self.config.replacement_character * len(word)
    
    def _is_false_positive(self, words: List[str], index: int, word: str) -> bool:
        """Check if a flagged word might be a false positive based on context"""
        # Simple context checking - can be enhanced
        context_start = max(0, index - self.config.context_window_size)
        context_end = min(len(words), index + self.config.context_window_size + 1)
        context = ' '.join(words[context_start:context_end])
        
        # Example: "class" might be flagged but is okay in programming context
        safe_contexts = {
            'class': ['programming', 'school', 'course'],
            'ass': ['assessment', 'assign', 'class'],
            # Add more as needed
        }
        
        if word in safe_contexts:
            context_lower = context.lower()
            for safe_word in safe_contexts[word]:
                if safe_word in context_lower:
                    return True
        
        return False
    
    def _is_violent_context(self, text: str, term: str) -> bool:
        """Determine if a violence-related term is used in actual violent context"""
        # Simple heuristic - can be enhanced with ML
        violent_modifiers = ['will', 'going to', 'want to', 'should', 'must']
        text_lower = text.lower()
        
        for modifier in violent_modifiers:
            if f"{modifier} {term}" in text_lower:
                return True
        
        # Check for gaming/entertainment context where violence terms are common
        safe_contexts = ['game', 'movie', 'book', 'story', 'play']
        for safe_word in safe_contexts:
            if safe_word in text_lower:
                return False
        
        return True
    
    def get_filter_statistics(self, results: List[FilterResult]) -> Dict[str, Any]:
        """Get statistics about filtering operations"""
        stats = {
            'total_processed': len(results),
            'total_filtered': sum(1 for r in results if r.is_filtered),
            'categories_found': defaultdict(int),
            'pii_types_found': defaultdict(int),
            'average_severity': 0.0,
            'filter_rate': 0.0
        }
        
        total_severity = 0.0
        for result in results:
            for category in result.categories_detected:
                stats['categories_found'][category.value] += 1
            
            for pii_type in result.pii_types:
                stats['pii_types_found'][pii_type] += 1
            
            total_severity += result.severity_score
        
        if results:
            stats['average_severity'] = total_severity / len(results)
            stats['filter_rate'] = stats['total_filtered'] / stats['total_processed']
        
        return stats
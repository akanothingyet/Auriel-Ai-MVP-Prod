"""
Platform Vocabulary Analyzer

Analyzes and learns platform-specific vocabulary preferences to optimize
transcripts for different social media platforms.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import List, Dict, Any, Set, Tuple, Optional
import re
from collections import Counter, defaultdict
import logging
from dataclasses import dataclass

from ..core.base_model import BaseModel
from ..core.interfaces import ModelInterface

logger = logging.getLogger(__name__)


@dataclass
class VocabularyProfile:
    """Platform-specific vocabulary profile"""
    platform: str
    common_terms: Dict[str, float]  # term -> frequency
    power_words: List[str]
    avoided_terms: Set[str]
    hashtag_patterns: List[str]
    avg_word_length: float
    formality_score: float
    emoji_frequency: float


class PlatformLanguageModel(nn.Module):
    """Neural network for platform-specific language modeling"""
    
    def __init__(self, vocab_size: int = 50000, num_platforms: int = 5):
        super().__init__()
        # Shared embedding
        self.embedding = nn.Embedding(vocab_size, 256)
        
        # Platform-specific encoders
        self.platform_encoders = nn.ModuleList([
            nn.LSTM(256, 128, num_layers=2, batch_first=True, dropout=0.2)
            for _ in range(num_platforms)
        ])
        
        # Shared transformer
        self.transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(d_model=256, nhead=8, batch_first=True),
            num_layers=4
        )
        
        # Platform classifier
        self.platform_classifier = nn.Linear(256, num_platforms)
        
        # Vocabulary scorer
        self.vocab_scorer = nn.Linear(256, vocab_size)
        
        # Style analyzers
        self.formality_scorer = nn.Linear(256, 1)
        self.engagement_predictor = nn.Linear(256, 1)
        
        self.dropout = nn.Dropout(0.3)
        self.sigmoid = nn.Sigmoid()
        
    def forward(self, x, platform_idx=None):
        # Embedding
        embedded = self.embedding(x)
        
        # Transformer encoding
        transformed = self.transformer(embedded)
        
        # Platform-specific processing if specified
        if platform_idx is not None and platform_idx < len(self.platform_encoders):
            lstm_out, _ = self.platform_encoders[platform_idx](transformed)
            features = lstm_out
        else:
            features = transformed
            
        # Global pooling
        pooled = torch.mean(features, dim=1)
        
        # Predictions
        platform_probs = torch.softmax(self.platform_classifier(pooled), dim=-1)
        vocab_scores = self.vocab_scorer(pooled)
        formality = self.sigmoid(self.formality_scorer(pooled))
        engagement = self.sigmoid(self.engagement_predictor(pooled))
        
        return platform_probs, vocab_scores, formality, engagement


class PlatformVocabularyAnalyzer(BaseModel):
    """
    Analyzes and optimizes vocabulary for different platforms
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        self.platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'linkedin']
        self.model = PlatformLanguageModel(num_platforms=len(self.platforms))
        self.vocabulary_profiles = self._initialize_vocabulary_profiles()
        self.platform_patterns = self._initialize_platform_patterns()
        
    def _initialize_vocabulary_profiles(self) -> Dict[str, VocabularyProfile]:
        """Initialize platform-specific vocabulary profiles"""
        profiles = {
            'tiktok': VocabularyProfile(
                platform='tiktok',
                common_terms={
                    'vibe': 0.8, 'aesthetic': 0.7, 'pov': 0.9, 'fyp': 0.9,
                    'duet': 0.6, 'trend': 0.8, 'challenge': 0.7, 'viral': 0.8,
                    'bestie': 0.6, 'slay': 0.7, 'periodt': 0.6, 'bussin': 0.5,
                    'cap': 0.6, 'bet': 0.7, 'lowkey': 0.7, 'highkey': 0.6
                },
                power_words=['viral', 'trend', 'challenge', 'duet', 'fyp', 'pov'],
                avoided_terms={'link', 'subscribe', 'website', 'blog', 'article'},
                hashtag_patterns=[r'#\w+challenge', r'#\w+trend', r'#fyp'],
                avg_word_length=4.2,
                formality_score=0.2,
                emoji_frequency=0.3
            ),
            'youtube': VocabularyProfile(
                platform='youtube',
                common_terms={
                    'subscribe': 0.9, 'like': 0.8, 'comment': 0.8, 'notification': 0.7,
                    'channel': 0.8, 'video': 0.9, 'tutorial': 0.6, 'review': 0.6,
                    'unboxing': 0.5, 'vlog': 0.6, 'episode': 0.5, 'series': 0.5,
                    'premiere': 0.4, 'livestream': 0.5, 'playlist': 0.6
                },
                power_words=['subscribe', 'bell', 'like', 'share', 'new', 'exclusive'],
                avoided_terms={'tiktok', 'reel', 'story', 'snap'},
                hashtag_patterns=[r'#\w+tutorial', r'#\w+review', r'#youtube\w+'],
                avg_word_length=5.1,
                formality_score=0.5,
                emoji_frequency=0.15
            ),
            'instagram': VocabularyProfile(
                platform='instagram',
                common_terms={
                    'aesthetic': 0.9, 'vibe': 0.8, 'mood': 0.8, 'inspo': 0.7,
                    'ootd': 0.6, 'throwback': 0.6, 'goals': 0.7, 'blessed': 0.5,
                    'wanderlust': 0.5, 'foodie': 0.6, 'selfie': 0.7, 'reels': 0.8,
                    'story': 0.8, 'highlights': 0.6, 'explore': 0.7, 'igtv': 0.5
                },
                power_words=['aesthetic', 'vibe', 'mood', 'goals', 'inspo', 'love'],
                avoided_terms={'youtube', 'video', 'subscribe', 'tweet'},
                hashtag_patterns=[r'#\w+oftheday', r'#\w+goals', r'#insta\w+'],
                avg_word_length=4.8,
                formality_score=0.3,
                emoji_frequency=0.25
            ),
            'twitter': VocabularyProfile(
                platform='twitter',
                common_terms={
                    'thread': 0.8, 'tweet': 0.9, 'retweet': 0.8, 'quote': 0.7,
                    'trending': 0.8, 'viral': 0.7, 'ratio': 0.6, 'dm': 0.6,
                    'timeline': 0.7, 'follow': 0.8, 'unfollow': 0.5, 'mute': 0.4,
                    'breaking': 0.6, 'update': 0.7, 'thoughts': 0.6, 'hot take': 0.7
                },
                power_words=['breaking', 'thread', 'viral', 'trending', 'urgent', 'exclusive'],
                avoided_terms={'video', 'watch', 'long', 'essay'},
                hashtag_patterns=[r'#Breaking\w*', r'#\w+News', r'#Trending'],
                avg_word_length=4.5,
                formality_score=0.4,
                emoji_frequency=0.2
            ),
            'linkedin': VocabularyProfile(
                platform='linkedin',
                common_terms={
                    'professional': 0.9, 'network': 0.8, 'opportunity': 0.8,
                    'career': 0.9, 'industry': 0.8, 'insights': 0.7, 'leadership': 0.7,
                    'innovation': 0.7, 'strategy': 0.8, 'growth': 0.8, 'expertise': 0.7,
                    'collaborate': 0.6, 'milestone': 0.6, 'achievement': 0.7
                },
                power_words=['opportunity', 'growth', 'success', 'innovation', 'leadership'],
                avoided_terms={'lol', 'omg', 'bestie', 'vibe', 'slay', 'cap'},
                hashtag_patterns=[r'#\w+Leadership', r'#\w+Tips', r'#Career\w+'],
                avg_word_length=6.2,
                formality_score=0.9,
                emoji_frequency=0.05
            )
        }
        return profiles
        
    def _initialize_platform_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific language patterns"""
        return {
            'tiktok': {
                'sentence_length': (5, 15),  # Short and punchy
                'punctuation': {'!': 0.4, '?': 0.3, '...': 0.2},
                'capitalization': 'mixed',  # lowercase preferred
                'slang_acceptable': True,
                'max_hashtags': 5
            },
            'youtube': {
                'sentence_length': (10, 25),  # Medium length
                'punctuation': {'.': 0.5, '!': 0.3, '?': 0.2},
                'capitalization': 'sentence',  # Proper sentences
                'slang_acceptable': False,
                'max_hashtags': 15
            },
            'instagram': {
                'sentence_length': (8, 20),  # Medium-short
                'punctuation': {'!': 0.3, '.': 0.3, '✨': 0.2},
                'capitalization': 'mixed',
                'slang_acceptable': True,
                'max_hashtags': 30
            },
            'twitter': {
                'sentence_length': (5, 20),  # Varies
                'punctuation': {'.': 0.4, '!': 0.2, '?': 0.2},
                'capitalization': 'sentence',
                'slang_acceptable': True,
                'max_hashtags': 3
            },
            'linkedin': {
                'sentence_length': (15, 30),  # Professional length
                'punctuation': {'.': 0.7, '!': 0.1, '?': 0.1},
                'capitalization': 'proper',  # Full proper capitalization
                'slang_acceptable': False,
                'max_hashtags': 5
            }
        }
        
    def analyze_vocabulary(self, transcript: str, target_platform: str = None) -> Dict[str, Any]:
        """
        Analyze vocabulary and suggest platform optimizations
        
        Args:
            transcript: Text to analyze
            target_platform: Target platform for optimization
            
        Returns:
            Analysis results with platform recommendations
        """
        logger.info(f"Analyzing vocabulary for platform: {target_platform or 'general'}")
        
        # Extract vocabulary features
        vocab_features = self._extract_vocabulary_features(transcript)
        
        # Detect current platform style
        detected_platform = self._detect_platform_style(transcript, vocab_features)
        
        # Platform-specific analysis
        if target_platform:
            platform_analysis = self._analyze_for_platform(
                transcript, vocab_features, target_platform
            )
        else:
            platform_analysis = None
            
        # Generate optimization suggestions
        suggestions = self._generate_vocabulary_suggestions(
            vocab_features, detected_platform, target_platform
        )
        
        # Calculate compatibility scores
        compatibility_scores = self._calculate_platform_compatibility(vocab_features)
        
        return {
            'vocabulary_features': vocab_features,
            'detected_style': detected_platform,
            'platform_analysis': platform_analysis,
            'compatibility_scores': compatibility_scores,
            'suggestions': suggestions,
            'optimized_terms': self._suggest_term_replacements(transcript, target_platform)
        }
        
    def _extract_vocabulary_features(self, text: str) -> Dict[str, Any]:
        """Extract vocabulary features from text"""
        words = re.findall(r'\b\w+\b', text.lower())
        sentences = re.split(r'[.!?]+', text)
        
        # Word frequency
        word_freq = Counter(words)
        
        # Calculate features
        features = {
            'total_words': len(words),
            'unique_words': len(set(words)),
            'vocabulary_richness': len(set(words)) / max(len(words), 1),
            'avg_word_length': np.mean([len(w) for w in words]) if words else 0,
            'avg_sentence_length': np.mean([len(s.split()) for s in sentences if s]) if sentences else 0,
            'top_words': dict(word_freq.most_common(20)),
            'hashtags': re.findall(r'#\w+', text),
            'mentions': re.findall(r'@\w+', text),
            'emojis': self._count_emojis(text),
            'formality_indicators': self._calculate_formality_indicators(text),
            'slang_count': self._count_slang(words)
        }
        
        return features
        
    def _detect_platform_style(self, text: str, features: Dict[str, Any]) -> Dict[str, Any]:
        """Detect which platform style the text matches"""
        scores = {}
        
        for platform, profile in self.vocabulary_profiles.items():
            score = 0.0
            
            # Check common terms
            text_lower = text.lower()
            for term, weight in profile.common_terms.items():
                if term in text_lower:
                    score += weight
                    
            # Check word length similarity
            length_diff = abs(features['avg_word_length'] - profile.avg_word_length)
            score += (1 - length_diff / 10) * 2  # Normalize and weight
            
            # Check formality match
            formality_diff = abs(features['formality_indicators']['score'] - profile.formality_score)
            score += (1 - formality_diff) * 3  # Weight formality higher
            
            # Check emoji usage
            emoji_freq = features['emojis'] / max(features['total_words'], 1)
            emoji_diff = abs(emoji_freq - profile.emoji_frequency)
            score += (1 - emoji_diff) * 1.5
            
            scores[platform] = score
            
        # Get best match
        best_platform = max(scores.items(), key=lambda x: x[1])
        
        return {
            'platform': best_platform[0],
            'confidence': best_platform[1] / 10,  # Normalize to 0-1
            'all_scores': scores
        }
        
    def _analyze_for_platform(self, text: str, features: Dict[str, Any], 
                             platform: str) -> Dict[str, Any]:
        """Analyze text for specific platform optimization"""
        if platform not in self.vocabulary_profiles:
            return {}
            
        profile = self.vocabulary_profiles[platform]
        patterns = self.platform_patterns[platform]
        
        analysis = {
            'compatibility_score': 0.0,
            'missing_power_words': [],
            'avoided_terms_found': [],
            'style_matches': {},
            'improvements_needed': []
        }
        
        text_lower = text.lower()
        
        # Check power words
        for word in profile.power_words:
            if word not in text_lower:
                analysis['missing_power_words'].append(word)
                
        # Check avoided terms
        for term in profile.avoided_terms:
            if term in text_lower:
                analysis['avoided_terms_found'].append(term)
                
        # Check style patterns
        analysis['style_matches']['sentence_length'] = (
            patterns['sentence_length'][0] <= features['avg_sentence_length'] <= patterns['sentence_length'][1]
        )
        analysis['style_matches']['hashtag_count'] = (
            len(features['hashtags']) <= patterns['max_hashtags']
        )
        analysis['style_matches']['formality'] = (
            abs(features['formality_indicators']['score'] - profile.formality_score) < 0.2
        )
        
        # Calculate compatibility score
        score = 0.0
        score += (1 - len(analysis['missing_power_words']) / max(len(profile.power_words), 1)) * 30
        score += (1 - len(analysis['avoided_terms_found']) / 5) * 20  # Penalty for avoided terms
        score += sum(analysis['style_matches'].values()) / len(analysis['style_matches']) * 50
        
        analysis['compatibility_score'] = score
        
        # Generate improvements
        if analysis['missing_power_words']:
            analysis['improvements_needed'].append(
                f"Add power words: {', '.join(analysis['missing_power_words'][:3])}"
            )
        if analysis['avoided_terms_found']:
            analysis['improvements_needed'].append(
                f"Remove terms not suited for {platform}: {', '.join(analysis['avoided_terms_found'])}"
            )
        if not analysis['style_matches']['sentence_length']:
            analysis['improvements_needed'].append(
                f"Adjust sentence length to {patterns['sentence_length'][0]}-{patterns['sentence_length'][1]} words"
            )
            
        return analysis
        
    def _calculate_formality_indicators(self, text: str) -> Dict[str, Any]:
        """Calculate formality indicators in text"""
        indicators = {
            'contractions': len(re.findall(r"\b\w+'\w+\b", text)),
            'complex_words': len(re.findall(r'\b\w{10,}\b', text)),
            'passive_voice': len(re.findall(r'\b(was|were|been|being)\s+\w+ed\b', text)),
            'first_person': len(re.findall(r'\b(I|me|my|mine|myself)\b', text, re.I)),
            'formal_phrases': len(re.findall(r'(therefore|however|furthermore|nevertheless)', text, re.I))
        }
        
        # Calculate formality score (0-1, higher = more formal)
        word_count = len(text.split())
        if word_count > 0:
            score = (
                (indicators['complex_words'] * 2 + 
                 indicators['passive_voice'] + 
                 indicators['formal_phrases'] * 3 -
                 indicators['contractions'] -
                 indicators['first_person']) / word_count
            )
            score = max(0, min(1, score))  # Clamp to 0-1
        else:
            score = 0.5
            
        indicators['score'] = score
        return indicators
        
    def _count_slang(self, words: List[str]) -> int:
        """Count slang terms in word list"""
        slang_terms = {
            'lol', 'omg', 'wtf', 'tbh', 'idk', 'imo', 'smh', 'fomo', 'yolo',
            'bae', 'fam', 'lit', 'slay', 'vibe', 'mood', 'lowkey', 'highkey',
            'stan', 'cap', 'bet', 'periodt', 'bussin', 'sheesh', 'sus', 'salty'
        }
        return sum(1 for word in words if word in slang_terms)
        
    def _count_emojis(self, text: str) -> int:
        """Count emojis in text"""
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags (iOS)
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "]+", 
            flags=re.UNICODE
        )
        return len(emoji_pattern.findall(text))
        
    def _calculate_platform_compatibility(self, features: Dict[str, Any]) -> Dict[str, float]:
        """Calculate compatibility scores for all platforms"""
        compatibility = {}
        
        for platform, profile in self.vocabulary_profiles.items():
            score = 0.0
            
            # Word length compatibility
            length_diff = abs(features['avg_word_length'] - profile.avg_word_length)
            score += (1 - min(length_diff / 3, 1)) * 25
            
            # Formality compatibility
            formality_diff = abs(features['formality_indicators']['score'] - profile.formality_score)
            score += (1 - formality_diff) * 35
            
            # Emoji usage compatibility
            emoji_freq = features['emojis'] / max(features['total_words'], 1)
            emoji_diff = abs(emoji_freq - profile.emoji_frequency)
            score += (1 - min(emoji_diff * 5, 1)) * 20
            
            # Vocabulary overlap
            text_words = set(features['top_words'].keys())
            platform_words = set(profile.common_terms.keys())
            overlap = len(text_words & platform_words) / max(len(platform_words), 1)
            score += overlap * 20
            
            compatibility[platform] = min(100, score)
            
        return compatibility
        
    def _generate_vocabulary_suggestions(self, features: Dict[str, Any],
                                       detected_platform: Dict[str, Any],
                                       target_platform: Optional[str]) -> List[str]:
        """Generate vocabulary improvement suggestions"""
        suggestions = []
        
        # Get target profile
        if target_platform and target_platform in self.vocabulary_profiles:
            target_profile = self.vocabulary_profiles[target_platform]
            target_patterns = self.platform_patterns[target_platform]
        else:
            return ["Specify a target platform for detailed suggestions"]
            
        # Vocabulary richness
        if features['vocabulary_richness'] < 0.3:
            suggestions.append("Increase vocabulary variety to avoid repetition")
        elif features['vocabulary_richness'] > 0.8:
            suggestions.append("Consider repeating key terms for emphasis")
            
        # Word length
        if abs(features['avg_word_length'] - target_profile.avg_word_length) > 1:
            if features['avg_word_length'] > target_profile.avg_word_length:
                suggestions.append(f"Use shorter, punchier words for {target_platform}")
            else:
                suggestions.append(f"Use more sophisticated vocabulary for {target_platform}")
                
        # Formality
        formality_diff = features['formality_indicators']['score'] - target_profile.formality_score
        if abs(formality_diff) > 0.3:
            if formality_diff > 0:
                suggestions.append(f"Make language more casual for {target_platform}")
            else:
                suggestions.append(f"Use more professional language for {target_platform}")
                
        # Power words
        missing_power = [w for w in target_profile.power_words 
                        if w not in ' '.join(features['top_words'].keys())]
        if missing_power:
            suggestions.append(f"Include {target_platform} power words: {', '.join(missing_power[:3])}")
            
        # Hashtags
        if len(features['hashtags']) > target_patterns['max_hashtags']:
            suggestions.append(f"Reduce hashtags to {target_patterns['max_hashtags']} for {target_platform}")
            
        return suggestions
        
    def _suggest_term_replacements(self, text: str, platform: str) -> List[Dict[str, str]]:
        """Suggest platform-specific term replacements"""
        if platform not in self.vocabulary_profiles:
            return []
            
        profile = self.vocabulary_profiles[platform]
        replacements = []
        
        # Generic to platform-specific replacements
        replacement_map = {
            'tiktok': {
                'video': 'tiktok',
                'viewers': 'besties',
                'share': 'duet',
                'trending': 'fyp'
            },
            'youtube': {
                'followers': 'subscribers',
                'post': 'video',
                'like': 'like and subscribe'
            },
            'instagram': {
                'video': 'reel',
                'post': 'post',
                'followers': 'followers'
            },
            'twitter': {
                'post': 'tweet',
                'share': 'retweet',
                'message': 'DM'
            },
            'linkedin': {
                'post': 'article',
                'followers': 'connections',
                'share': 'share with your network'
            }
        }
        
        platform_replacements = replacement_map.get(platform, {})
        
        for original, replacement in platform_replacements.items():
            if original in text.lower():
                replacements.append({
                    'original': original,
                    'suggested': replacement,
                    'reason': f"Platform-specific term for {platform}"
                })
                
        # Avoid terms that don't work on platform
        for avoided_term in profile.avoided_terms:
            if avoided_term in text.lower():
                replacements.append({
                    'original': avoided_term,
                    'suggested': '[remove or rephrase]',
                    'reason': f"Not effective on {platform}"
                })
                
        return replacements[:10]  # Limit to top 10 suggestions
        
    def optimize_transcript(self, transcript: str, source_platform: str,
                          target_platform: str) -> Dict[str, Any]:
        """
        Optimize transcript vocabulary from one platform to another
        
        Args:
            transcript: Original transcript
            source_platform: Source platform style
            target_platform: Target platform for optimization
            
        Returns:
            Optimized transcript and changes made
        """
        logger.info(f"Optimizing transcript from {source_platform} to {target_platform}")
        
        # Analyze current vocabulary
        analysis = self.analyze_vocabulary(transcript, target_platform)
        
        # Make replacements
        optimized_text = transcript
        changes_made = []
        
        # Apply term replacements
        for replacement in analysis['optimized_terms']:
            if replacement['original'] in optimized_text.lower():
                # Case-insensitive replacement
                pattern = re.compile(re.escape(replacement['original']), re.IGNORECASE)
                optimized_text = pattern.sub(replacement['suggested'], optimized_text)
                changes_made.append(replacement)
                
        # Adjust formality
        if target_platform in self.vocabulary_profiles:
            target_formality = self.vocabulary_profiles[target_platform].formality_score
            current_formality = analysis['vocabulary_features']['formality_indicators']['score']
            
            if current_formality > target_formality + 0.3:
                # Make more casual
                casual_replacements = {
                    'therefore': 'so',
                    'however': 'but',
                    'furthermore': 'also',
                    'utilize': 'use',
                    'implement': 'do'
                }
                for formal, casual in casual_replacements.items():
                    if formal in optimized_text.lower():
                        optimized_text = optimized_text.replace(formal, casual)
                        changes_made.append({
                            'original': formal,
                            'suggested': casual,
                            'reason': 'Reduced formality'
                        })
                        
        return {
            'original': transcript,
            'optimized': optimized_text,
            'changes_made': changes_made,
            'improvement_score': self._calculate_improvement_score(
                analysis['compatibility_scores'].get(source_platform, 50),
                analysis['compatibility_scores'].get(target_platform, 50)
            ),
            'analysis': analysis
        }
        
    def _calculate_improvement_score(self, before: float, after: float) -> float:
        """Calculate improvement score"""
        return max(0, after - before)
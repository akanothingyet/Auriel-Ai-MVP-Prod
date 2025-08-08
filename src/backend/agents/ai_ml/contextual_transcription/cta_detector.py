"""
CTA (Call-to-Action) Detector

Detects and analyzes calls-to-action in transcripts to optimize
engagement and conversion rates.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import List, Dict, Any, Tuple, Optional
import re
import logging
from dataclasses import dataclass
from collections import defaultdict

from ..core.base_model import BaseModel
from ..core.interfaces import ModelInterface

logger = logging.getLogger(__name__)


@dataclass
class CallToAction:
    """Represents a detected call-to-action"""
    text: str
    cta_type: str  # subscribe, share, comment, purchase, visit, follow
    urgency_level: float  # 0-1
    clarity_score: float  # 0-1
    position: int
    effectiveness_score: float
    platform_alignment: Dict[str, float]


class CTAClassificationModel(nn.Module):
    """Neural network for CTA classification and scoring"""
    
    def __init__(self, vocab_size: int = 50000, num_cta_types: int = 10):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, 256)
        
        # Context encoder
        self.lstm = nn.LSTM(256, 128, num_layers=2, 
                           bidirectional=True, batch_first=True)
        
        # CTA classifier
        self.cta_classifier = nn.Linear(256, num_cta_types)
        
        # Attribute predictors
        self.urgency_scorer = nn.Linear(256, 1)
        self.clarity_scorer = nn.Linear(256, 1)
        self.effectiveness_predictor = nn.Linear(256, 1)
        
        self.dropout = nn.Dropout(0.2)
        self.sigmoid = nn.Sigmoid()
        
    def forward(self, x):
        embedded = self.embedding(x)
        lstm_out, _ = self.lstm(embedded)
        
        # Global pooling
        pooled = torch.mean(lstm_out, dim=1)
        
        # Predictions
        cta_types = torch.softmax(self.cta_classifier(pooled), dim=-1)
        urgency = self.sigmoid(self.urgency_scorer(pooled))
        clarity = self.sigmoid(self.clarity_scorer(pooled))
        effectiveness = self.sigmoid(self.effectiveness_predictor(pooled))
        
        return cta_types, urgency, clarity, effectiveness


class CTADetector(BaseModel):
    """
    Detects and analyzes calls-to-action in transcripts
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        self.model = CTAClassificationModel()
        self.cta_patterns = self._initialize_cta_patterns()
        self.cta_types = ['subscribe', 'share', 'comment', 'like', 'follow',
                         'visit', 'purchase', 'download', 'join', 'watch']
        self.platform_cta_preferences = self._initialize_platform_preferences()
        
    def _initialize_cta_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Initialize CTA detection patterns"""
        return {
            'subscribe': {
                'patterns': [
                    r'(subscribe|subscriber|subscription)',
                    r'(hit|click|press|tap).{0,20}(subscribe|bell)',
                    r'(turn on|enable).{0,20}notification',
                    r'(join|become).{0,20}(subscriber|member)'
                ],
                'urgency_words': ['now', 'today', 'right now', "don't forget"],
                'effectiveness': 0.85
            },
            'share': {
                'patterns': [
                    r'(share|sharing|spread)',
                    r'(send|pass|forward).{0,20}(friend|this)',
                    r'(tag|mention).{0,20}(someone|friend)',
                    r'(repost|retweet|reshare)'
                ],
                'urgency_words': ['please', 'help', 'now', 'quickly'],
                'effectiveness': 0.75
            },
            'comment': {
                'patterns': [
                    r'(comment|comments|commenting)',
                    r'(let me know|tell me|leave).{0,20}(comment|below|thoughts)',
                    r'(drop|write|type).{0,20}(comment|thoughts|opinion)',
                    r'what do you think'
                ],
                'urgency_words': ['below', 'right now', 'quick'],
                'effectiveness': 0.7
            },
            'like': {
                'patterns': [
                    r'(like|likes|liking)',
                    r'(hit|smash|press).{0,20}(like|thumbs up)',
                    r'(give|leave).{0,20}(like|thumbs)',
                    r'if you (enjoyed|liked)'
                ],
                'urgency_words': ['please', 'appreciate', 'helps'],
                'effectiveness': 0.65
            },
            'follow': {
                'patterns': [
                    r'(follow|follower|following)',
                    r'(follow me|follow us|follow along)',
                    r'(stay|keep).{0,20}(updated|tuned)',
                    r'for more.{0,20}(content|videos|posts)'
                ],
                'urgency_words': ['now', 'today', "don't miss"],
                'effectiveness': 0.8
            },
            'visit': {
                'patterns': [
                    r'(visit|go to|check out)',
                    r'(link|url|website).{0,20}(bio|description|below)',
                    r'(click|tap).{0,20}(link|here)',
                    r'(learn more|more info|details).{0,20}(at|on)'
                ],
                'urgency_words': ['now', 'today', 'limited', 'exclusive'],
                'effectiveness': 0.6
            },
            'purchase': {
                'patterns': [
                    r'(buy|purchase|shop|order)',
                    r'(get|grab).{0,20}(yours|one|it)',
                    r'(available|on sale|discount)',
                    r'(use code|promo|coupon)'
                ],
                'urgency_words': ['limited', 'today only', 'while supplies last', 'ending soon'],
                'effectiveness': 0.5
            }
        }
        
    def _initialize_platform_preferences(self) -> Dict[str, Dict[str, float]]:
        """Initialize platform-specific CTA preferences"""
        return {
            'tiktok': {
                'subscribe': 0.6,  # Less emphasis on subscribe
                'share': 0.9,      # High emphasis on sharing
                'comment': 0.8,    # Good for engagement
                'like': 0.7,       # Standard
                'follow': 0.95,    # Very important
                'visit': 0.4,      # Limited link options
                'purchase': 0.3    # Not primary focus
            },
            'youtube': {
                'subscribe': 0.95,  # Critical
                'share': 0.7,      
                'comment': 0.8,    
                'like': 0.85,      
                'follow': 0.6,     # Less relevant
                'visit': 0.7,      
                'purchase': 0.6    
            },
            'instagram': {
                'subscribe': 0.4,   # Not applicable
                'share': 0.85,     
                'comment': 0.9,    
                'like': 0.9,       
                'follow': 0.95,    
                'visit': 0.6,      # Link in bio
                'purchase': 0.7    # Shopping features
            }
        }
        
    def detect_ctas(self, transcript: str, platform: str = 'general') -> Dict[str, Any]:
        """
        Detect calls-to-action in transcript
        
        Args:
            transcript: Text to analyze
            platform: Target platform
            
        Returns:
            CTA analysis results
        """
        logger.info(f"Detecting CTAs for platform: {platform}")
        
        # Detect CTAs using patterns
        pattern_ctas = self._detect_pattern_ctas(transcript)
        
        # Detect CTAs using ML
        ml_ctas = self._detect_ml_ctas(transcript)
        
        # Merge and deduplicate
        all_ctas = self._merge_ctas(pattern_ctas, ml_ctas)
        
        # Analyze CTA effectiveness
        effectiveness_analysis = self._analyze_cta_effectiveness(all_ctas, platform)
        
        # Generate optimization suggestions
        suggestions = self._generate_cta_suggestions(all_ctas, platform)
        
        # Create CTA strategy
        strategy = self._create_cta_strategy(all_ctas, platform)
        
        return {
            'ctas_found': [self._cta_to_dict(cta) for cta in all_ctas],
            'cta_count': len(all_ctas),
            'effectiveness_analysis': effectiveness_analysis,
            'platform_optimization': self._optimize_for_platform(all_ctas, platform),
            'suggestions': suggestions,
            'cta_strategy': strategy,
            'urgency_analysis': self._analyze_urgency(all_ctas)
        }
        
    def _detect_pattern_ctas(self, transcript: str) -> List[CallToAction]:
        """Detect CTAs using pattern matching"""
        ctas = []
        text_lower = transcript.lower()
        
        for cta_type, config in self.cta_patterns.items():
            for pattern in config['patterns']:
                matches = list(re.finditer(pattern, text_lower))
                
                for match in matches:
                    # Extract surrounding context
                    start = max(0, match.start() - 50)
                    end = min(len(transcript), match.end() + 50)
                    context = transcript[start:end]
                    
                    # Calculate urgency
                    urgency = self._calculate_urgency(context, config['urgency_words'])
                    
                    # Calculate clarity
                    clarity = self._calculate_clarity(context)
                    
                    cta = CallToAction(
                        text=context.strip(),
                        cta_type=cta_type,
                        urgency_level=urgency,
                        clarity_score=clarity,
                        position=match.start(),
                        effectiveness_score=config['effectiveness'] * clarity,
                        platform_alignment={}
                    )
                    ctas.append(cta)
                    
        return ctas
        
    def _detect_ml_ctas(self, transcript: str) -> List[CallToAction]:
        """Detect CTAs using machine learning"""
        ctas = []
        
        # Split into sentences
        sentences = re.split(r'[.!?]+', transcript)
        
        for i, sentence in enumerate(sentences):
            if len(sentence.strip()) < 10:
                continue
                
            # Convert to tensor
            tensor = self._text_to_tensor(sentence)
            
            # Get predictions
            with torch.no_grad():
                cta_types, urgency, clarity, effectiveness = self.model(tensor)
                
            # Check if it's a CTA
            max_cta_prob = torch.max(cta_types).item()
            if max_cta_prob > 0.6:
                cta_type_idx = torch.argmax(cta_types).item()
                cta_type = self.cta_types[cta_type_idx]
                
                cta = CallToAction(
                    text=sentence.strip(),
                    cta_type=cta_type,
                    urgency_level=urgency.item(),
                    clarity_score=clarity.item(),
                    position=len(' '.join(sentences[:i])),
                    effectiveness_score=effectiveness.item(),
                    platform_alignment={}
                )
                ctas.append(cta)
                
        return ctas
        
    def _text_to_tensor(self, text: str) -> torch.Tensor:
        """Convert text to tensor (simplified)"""
        words = text.lower().split()[:50]
        indices = [hash(word) % 50000 for word in words]
        indices += [0] * (50 - len(indices))
        return torch.tensor([indices], dtype=torch.long)
        
    def _calculate_urgency(self, text: str, urgency_words: List[str]) -> float:
        """Calculate urgency level of CTA"""
        text_lower = text.lower()
        urgency_score = 0.0
        
        # Check for urgency words
        for word in urgency_words:
            if word in text_lower:
                urgency_score += 0.25
                
        # Check for time-related words
        time_patterns = [r'\b(now|today|tonight|immediately|quickly)\b',
                        r'\b(limited|ending|last chance|final)\b',
                        r'\b\d+\s*(hours?|minutes?|seconds?)\b']
        
        for pattern in time_patterns:
            if re.search(pattern, text_lower):
                urgency_score += 0.2
                
        # Check for exclamation marks
        if '!' in text:
            urgency_score += 0.1
            
        return min(1.0, urgency_score)
        
    def _calculate_clarity(self, text: str) -> float:
        """Calculate clarity of CTA"""
        clarity_score = 1.0
        
        # Penalize for length
        word_count = len(text.split())
        if word_count > 20:
            clarity_score -= 0.2
        elif word_count < 5:
            clarity_score -= 0.1
            
        # Check for clear action verbs
        action_verbs = ['click', 'tap', 'press', 'visit', 'go', 'subscribe',
                       'follow', 'share', 'comment', 'like', 'buy']
        
        has_action_verb = any(verb in text.lower() for verb in action_verbs)
        if not has_action_verb:
            clarity_score -= 0.3
            
        # Check for ambiguity
        ambiguous_phrases = ['maybe', 'perhaps', 'if you want', 'might', 'could']
        has_ambiguity = any(phrase in text.lower() for phrase in ambiguous_phrases)
        if has_ambiguity:
            clarity_score -= 0.3
            
        return max(0.0, clarity_score)
        
    def _merge_ctas(self, pattern_ctas: List[CallToAction], 
                   ml_ctas: List[CallToAction]) -> List[CallToAction]:
        """Merge and deduplicate CTAs"""
        all_ctas = pattern_ctas + ml_ctas
        
        # Sort by position
        all_ctas.sort(key=lambda cta: cta.position)
        
        # Remove duplicates
        merged = []
        for cta in all_ctas:
            if not merged or cta.position > merged[-1].position + 100:
                merged.append(cta)
            elif cta.effectiveness_score > merged[-1].effectiveness_score:
                merged[-1] = cta
                
        return merged
        
    def _cta_to_dict(self, cta: CallToAction) -> Dict[str, Any]:
        """Convert CTA to dictionary"""
        return {
            'text': cta.text,
            'type': cta.cta_type,
            'urgency': cta.urgency_level,
            'clarity': cta.clarity_score,
            'position': cta.position,
            'effectiveness': cta.effectiveness_score,
            'platform_scores': cta.platform_alignment
        }
        
    def _analyze_cta_effectiveness(self, ctas: List[CallToAction], 
                                  platform: str) -> Dict[str, Any]:
        """Analyze overall CTA effectiveness"""
        if not ctas:
            return {
                'overall_effectiveness': 0.0,
                'cta_density': 0.0,
                'clarity_average': 0.0,
                'urgency_average': 0.0
            }
            
        # Calculate averages
        avg_effectiveness = np.mean([cta.effectiveness_score for cta in ctas])
        avg_clarity = np.mean([cta.clarity_score for cta in ctas])
        avg_urgency = np.mean([cta.urgency_level for cta in ctas])
        
        # Calculate density (CTAs per 1000 characters)
        transcript_length = max(cta.position for cta in ctas) if ctas else 1000
        cta_density = len(ctas) / (transcript_length / 1000)
        
        # Platform adjustment
        platform_multiplier = 1.0
        if platform == 'tiktok':
            platform_multiplier = 1.2 if cta_density < 3 else 0.8  # Prefer fewer, stronger CTAs
        elif platform == 'youtube':
            platform_multiplier = 1.1 if cta_density > 1 else 0.9  # Multiple CTAs okay
            
        overall_effectiveness = avg_effectiveness * platform_multiplier
        
        return {
            'overall_effectiveness': overall_effectiveness,
            'cta_density': cta_density,
            'clarity_average': avg_clarity,
            'urgency_average': avg_urgency,
            'distribution': self._analyze_cta_distribution(ctas)
        }
        
    def _analyze_cta_distribution(self, ctas: List[CallToAction]) -> Dict[str, int]:
        """Analyze distribution of CTA types"""
        distribution = defaultdict(int)
        for cta in ctas:
            distribution[cta.cta_type] += 1
        return dict(distribution)
        
    def _optimize_for_platform(self, ctas: List[CallToAction], 
                              platform: str) -> Dict[str, Any]:
        """Optimize CTAs for specific platform"""
        if platform not in self.platform_cta_preferences:
            return {'optimized_ctas': ctas, 'notes': 'No platform-specific optimization'}
            
        preferences = self.platform_cta_preferences[platform]
        
        # Score CTAs based on platform preferences
        for cta in ctas:
            platform_score = preferences.get(cta.cta_type, 0.5)
            cta.platform_alignment[platform] = platform_score
            
        # Sort by platform-adjusted effectiveness
        optimized_ctas = sorted(
            ctas, 
            key=lambda c: c.effectiveness_score * c.platform_alignment.get(platform, 1.0),
            reverse=True
        )
        
        # Identify missing high-value CTAs
        current_types = set(cta.cta_type for cta in ctas)
        high_value_types = [cta_type for cta_type, score in preferences.items() 
                           if score > 0.8 and cta_type not in current_types]
        
        return {
            'optimized_ctas': optimized_ctas[:5],  # Top 5 for platform
            'missing_high_value': high_value_types,
            'platform_notes': self._get_platform_notes(platform)
        }
        
    def _get_platform_notes(self, platform: str) -> str:
        """Get platform-specific CTA notes"""
        notes = {
            'tiktok': "Focus on follow and share CTAs. Keep them brief and urgent.",
            'youtube': "Prioritize subscribe with notification bell. Place early and end.",
            'instagram': "Emphasize engagement (like/comment) and profile visits.",
            'twitter': "Quick, concise CTAs work best. Focus on retweets and follows.",
            'linkedin': "Professional tone. Focus on connections and shares."
        }
        return notes.get(platform, "Optimize CTAs for your target audience.")
        
    def _generate_cta_suggestions(self, ctas: List[CallToAction], 
                                platform: str) -> List[str]:
        """Generate suggestions for improving CTAs"""
        suggestions = []
        
        # Check CTA count
        if len(ctas) == 0:
            suggestions.append("Add clear calls-to-action to drive engagement")
        elif len(ctas) > 10:
            suggestions.append("Too many CTAs may overwhelm - focus on 3-5 key actions")
            
        # Check clarity
        low_clarity_ctas = [cta for cta in ctas if cta.clarity_score < 0.6]
        if low_clarity_ctas:
            suggestions.append("Improve clarity of CTAs - use direct action verbs")
            
        # Check urgency balance
        high_urgency_count = sum(1 for cta in ctas if cta.urgency_level > 0.7)
        if high_urgency_count > len(ctas) * 0.5:
            suggestions.append("Balance urgency - not every CTA needs to be urgent")
        elif high_urgency_count == 0:
            suggestions.append("Add urgency to at least one CTA to drive immediate action")
            
        # Check positioning
        if ctas:
            positions = [cta.position for cta in ctas]
            if min(positions) > 1000:  # No early CTA
                suggestions.append("Add a CTA earlier in the content")
            if max(positions) < len(str(ctas[-1].position)) - 200:  # No end CTA
                suggestions.append("Include a strong CTA at the end")
                
        # Platform-specific suggestions
        if platform == 'youtube' and not any(cta.cta_type == 'subscribe' for cta in ctas):
            suggestions.append("Add a subscribe CTA - critical for YouTube")
        elif platform == 'tiktok' and not any(cta.cta_type == 'follow' for cta in ctas):
            suggestions.append("Add a follow CTA - essential for TikTok growth")
            
        return suggestions
        
    def _create_cta_strategy(self, ctas: List[CallToAction], 
                           platform: str) -> Dict[str, Any]:
        """Create comprehensive CTA strategy"""
        strategy = {
            'primary_cta': None,
            'secondary_ctas': [],
            'timing': {},
            'messaging_tone': '',
            'optimization_priority': []
        }
        
        if not ctas:
            return strategy
            
        # Identify primary CTA (highest effectiveness)
        sorted_ctas = sorted(ctas, key=lambda c: c.effectiveness_score, reverse=True)
        strategy['primary_cta'] = self._cta_to_dict(sorted_ctas[0])
        
        # Secondary CTAs
        if len(sorted_ctas) > 1:
            strategy['secondary_ctas'] = [self._cta_to_dict(cta) for cta in sorted_ctas[1:4]]
            
        # Timing analysis
        total_length = max(cta.position for cta in ctas) if ctas else 1000
        strategy['timing'] = {
            'early_cta': any(cta.position < total_length * 0.2 for cta in ctas),
            'middle_cta': any(total_length * 0.4 < cta.position < total_length * 0.6 for cta in ctas),
            'end_cta': any(cta.position > total_length * 0.8 for cta in ctas)
        }
        
        # Messaging tone
        avg_urgency = np.mean([cta.urgency_level for cta in ctas])
        if avg_urgency > 0.7:
            strategy['messaging_tone'] = 'urgent'
        elif avg_urgency > 0.4:
            strategy['messaging_tone'] = 'encouraging'
        else:
            strategy['messaging_tone'] = 'casual'
            
        # Optimization priorities
        strategy['optimization_priority'] = self._get_optimization_priorities(ctas, platform)
        
        return strategy
        
    def _get_optimization_priorities(self, ctas: List[CallToAction], 
                                   platform: str) -> List[str]:
        """Get CTA optimization priorities"""
        priorities = []
        
        cta_types = [cta.cta_type for cta in ctas]
        
        # Platform-specific priorities
        if platform == 'youtube':
            if 'subscribe' not in cta_types:
                priorities.append("Add subscribe CTA with notification bell")
            if 'like' not in cta_types:
                priorities.append("Include like button reminder")
        elif platform == 'tiktok':
            if 'follow' not in cta_types:
                priorities.append("Add follow CTA")
            if 'share' not in cta_types:
                priorities.append("Encourage sharing/duets")
                
        # General priorities
        if not any(cta.clarity_score > 0.8 for cta in ctas):
            priorities.append("Improve CTA clarity with specific actions")
        if not any(cta.urgency_level > 0.5 for cta in ctas):
            priorities.append("Add time-sensitive element to create urgency")
            
        return priorities
        
    def _analyze_urgency(self, ctas: List[CallToAction]) -> Dict[str, Any]:
        """Analyze urgency patterns in CTAs"""
        if not ctas:
            return {'urgency_distribution': {}, 'recommendations': []}
            
        urgency_levels = [cta.urgency_level for cta in ctas]
        
        distribution = {
            'high': sum(1 for u in urgency_levels if u > 0.7),
            'medium': sum(1 for u in urgency_levels if 0.3 < u <= 0.7),
            'low': sum(1 for u in urgency_levels if u <= 0.3)
        }
        
        recommendations = []
        if distribution['high'] > len(ctas) * 0.6:
            recommendations.append("Reduce urgency overuse to maintain credibility")
        if distribution['high'] == 0 and len(ctas) > 2:
            recommendations.append("Add urgency to your strongest CTA")
            
        return {
            'urgency_distribution': distribution,
            'average_urgency': np.mean(urgency_levels),
            'recommendations': recommendations
        }
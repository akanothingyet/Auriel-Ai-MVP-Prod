"""
Key Moment Highlighter

Identifies and highlights the most important moments in transcripts
that are likely to drive engagement and sharing.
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
class KeyMoment:
    """Represents a key moment in the transcript"""
    text: str
    start_index: int
    end_index: int
    moment_type: str  # revelation, climax, twist, lesson, emotional_peak
    importance_score: float
    viral_potential: float
    context: str
    tags: List[str]


class MomentDetectionModel(nn.Module):
    """Neural network for key moment detection"""
    
    def __init__(self, vocab_size: int = 50000, hidden_dim: int = 256):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, 256)
        
        # Bidirectional LSTM for context understanding
        self.lstm = nn.LSTM(256, hidden_dim, num_layers=3, 
                           bidirectional=True, batch_first=True, dropout=0.3)
        
        # Attention layer for moment detection
        self.attention = nn.MultiheadAttention(hidden_dim * 2, num_heads=8, 
                                              batch_first=True)
        
        # Moment type classifier
        self.moment_classifier = nn.Linear(hidden_dim * 2, 6)  # 6 moment types
        
        # Importance scorer
        self.importance_scorer = nn.Linear(hidden_dim * 2, 1)
        
        # Viral potential predictor
        self.viral_predictor = nn.Linear(hidden_dim * 2, 1)
        
        self.dropout = nn.Dropout(0.3)
        self.sigmoid = nn.Sigmoid()
        
    def forward(self, x):
        embedded = self.embedding(x)
        lstm_out, _ = self.lstm(embedded)
        
        # Self-attention to find important parts
        attended, attention_weights = self.attention(lstm_out, lstm_out, lstm_out)
        
        # Global max pooling
        pooled = torch.max(attended, dim=1)[0]
        
        # Predictions
        moment_types = torch.softmax(self.moment_classifier(pooled), dim=-1)
        importance = self.sigmoid(self.importance_scorer(pooled))
        viral_potential = self.sigmoid(self.viral_predictor(pooled))
        
        return moment_types, importance, viral_potential, attention_weights


class KeyMomentHighlighter(BaseModel):
    """
    Identifies and highlights key moments in transcripts
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        self.model = MomentDetectionModel()
        self.moment_patterns = self._initialize_moment_patterns()
        self.moment_types = ['revelation', 'climax', 'twist', 'lesson', 
                            'emotional_peak', 'call_to_action']
        
    def _initialize_moment_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Initialize patterns for different moment types"""
        return {
            'revelation': {
                'patterns': [
                    r'(realized|discovered|found out|turns out|actually)',
                    r'(the truth is|the secret|nobody knows|hidden)',
                    r'(revealed|uncovered|exposed|showed)',
                    r'(mind.?blown|shocking|unbelievable)'
                ],
                'indicators': ['but', 'however', 'actually', 'truth'],
                'weight': 1.5
            },
            'climax': {
                'patterns': [
                    r'(finally|at last|in the end|ultimately)',
                    r'(biggest|greatest|most important|peak)',
                    r'(explosion|breakthrough|culmination)',
                    r'(everything changed|turning point|pivotal)'
                ],
                'indicators': ['finally', 'biggest', 'most', 'peak'],
                'weight': 1.8
            },
            'twist': {
                'patterns': [
                    r'(plot twist|unexpected|suddenly|out of nowhere)',
                    r'(but then|however|on the contrary)',
                    r'(surprised|shocked|didn\'t expect)',
                    r'(complete 180|opposite|reversal)'
                ],
                'indicators': ['twist', 'unexpected', 'suddenly', 'but'],
                'weight': 1.7
            },
            'lesson': {
                'patterns': [
                    r'(learned|lesson|takeaway|moral)',
                    r'(remember|don\'t forget|key point|important)',
                    r'(this taught me|what I learned|realization)',
                    r'(the point is|bottom line|in summary)'
                ],
                'indicators': ['learned', 'lesson', 'remember', 'important'],
                'weight': 1.4
            },
            'emotional_peak': {
                'patterns': [
                    r'(cried|tears|emotional|moved)',
                    r'(heartbreaking|heartwarming|touching)',
                    r'(overwhelming|intense|powerful)',
                    r'(goosebumps|chills|speechless)'
                ],
                'indicators': ['emotional', 'tears', 'heart', 'felt'],
                'weight': 1.6
            },
            'call_to_action': {
                'patterns': [
                    r'(share|comment|follow|subscribe)',
                    r'(try this|do this|join|participate)',
                    r'(let me know|tell me|what do you think)',
                    r'(tag someone|spread the word|pass it on)'
                ],
                'indicators': ['share', 'comment', 'try', 'join'],
                'weight': 1.3
            }
        }
        
    def identify_key_moments(self, transcript: str, 
                           context_window: int = 100) -> Dict[str, Any]:
        """
        Identify key moments in transcript
        
        Args:
            transcript: Full transcript text
            context_window: Characters to include for context
            
        Returns:
            Dictionary containing identified moments and analysis
        """
        logger.info("Identifying key moments in transcript")
        
        # Split into analyzable chunks
        chunks = self._create_chunks(transcript)
        
        # Detect moments using patterns
        pattern_moments = self._detect_pattern_moments(chunks)
        
        # Detect moments using ML
        ml_moments = self._detect_ml_moments(chunks)
        
        # Merge and rank moments
        all_moments = self._merge_moments(pattern_moments, ml_moments)
        
        # Extract context for each moment
        moments_with_context = self._add_context(all_moments, transcript, context_window)
        
        # Analyze moment distribution
        distribution = self._analyze_moment_distribution(moments_with_context)
        
        # Generate highlight reel
        highlight_reel = self._create_highlight_reel(moments_with_context)
        
        return {
            'key_moments': [self._moment_to_dict(m) for m in moments_with_context],
            'highlight_reel': highlight_reel,
            'moment_distribution': distribution,
            'viral_moments': self._identify_viral_moments(moments_with_context),
            'recommendations': self._generate_moment_recommendations(moments_with_context),
            'moment_density': len(moments_with_context) / max(len(transcript.split()), 1) * 100
        }
        
    def _create_chunks(self, transcript: str, chunk_size: int = 200) -> List[Dict[str, Any]]:
        """Create overlapping chunks for analysis"""
        words = transcript.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size // 2):  # 50% overlap
            chunk_words = words[i:i + chunk_size]
            chunk_text = ' '.join(chunk_words)
            
            chunks.append({
                'text': chunk_text,
                'start_word': i,
                'end_word': min(i + chunk_size, len(words)),
                'position': i / len(words)  # Relative position
            })
            
        return chunks
        
    def _detect_pattern_moments(self, chunks: List[Dict[str, Any]]) -> List[KeyMoment]:
        """Detect moments using pattern matching"""
        moments = []
        
        for chunk in chunks:
            chunk_text = chunk['text'].lower()
            
            for moment_type, config in self.moment_patterns.items():
                patterns = config['patterns']
                
                for pattern in patterns:
                    matches = list(re.finditer(pattern, chunk_text))
                    
                    for match in matches:
                        # Calculate importance based on pattern and position
                        base_importance = config['weight']
                        position_bonus = 0.2 if chunk['position'] > 0.7 else 0  # Bonus for later moments
                        
                        moment = KeyMoment(
                            text=chunk['text'][max(0, match.start()-50):match.end()+50],
                            start_index=chunk['start_word'] * 5 + match.start(),  # Approximate
                            end_index=chunk['start_word'] * 5 + match.end(),
                            moment_type=moment_type,
                            importance_score=base_importance + position_bonus,
                            viral_potential=base_importance * 0.8,
                            context=chunk['text'],
                            tags=self._extract_tags(match.group(), moment_type)
                        )
                        moments.append(moment)
                        
        return moments
        
    def _detect_ml_moments(self, chunks: List[Dict[str, Any]]) -> List[KeyMoment]:
        """Detect moments using machine learning"""
        moments = []
        
        for chunk in chunks:
            # Convert to tensor
            tensor = self._text_to_tensor(chunk['text'])
            
            # Get predictions
            with torch.no_grad():
                moment_types, importance, viral_potential, attention = self.model(tensor)
                
            # Check if significant moment
            if importance.item() > 0.7:
                # Get primary moment type
                moment_type_idx = torch.argmax(moment_types).item()
                moment_type = self.moment_types[moment_type_idx]
                
                # Find the most attended part (simplified)
                attention_scores = torch.mean(attention.squeeze(), dim=0)
                peak_attention = torch.argmax(attention_scores).item()
                
                moment = KeyMoment(
                    text=chunk['text'],
                    start_index=chunk['start_word'] * 5,
                    end_index=chunk['end_word'] * 5,
                    moment_type=moment_type,
                    importance_score=importance.item(),
                    viral_potential=viral_potential.item(),
                    context=chunk['text'],
                    tags=self._generate_ml_tags(moment_types, chunk['text'])
                )
                moments.append(moment)
                
        return moments
        
    def _text_to_tensor(self, text: str) -> torch.Tensor:
        """Convert text to tensor (simplified)"""
        words = text.lower().split()[:100]
        indices = [hash(word) % 50000 for word in words]
        indices += [0] * (100 - len(indices))
        return torch.tensor([indices], dtype=torch.long)
        
    def _merge_moments(self, pattern_moments: List[KeyMoment], 
                      ml_moments: List[KeyMoment]) -> List[KeyMoment]:
        """Merge and deduplicate moments"""
        all_moments = pattern_moments + ml_moments
        
        # Sort by position
        all_moments.sort(key=lambda m: m.start_index)
        
        # Remove overlapping moments, keeping higher scored ones
        merged = []
        for moment in all_moments:
            if not merged or moment.start_index > merged[-1].end_index + 50:
                merged.append(moment)
            elif moment.importance_score > merged[-1].importance_score:
                merged[-1] = moment
                
        return merged
        
    def _add_context(self, moments: List[KeyMoment], transcript: str, 
                    context_window: int) -> List[KeyMoment]:
        """Add surrounding context to moments"""
        for moment in moments:
            start = max(0, moment.start_index - context_window)
            end = min(len(transcript), moment.end_index + context_window)
            moment.context = transcript[start:end]
            
        return moments
        
    def _moment_to_dict(self, moment: KeyMoment) -> Dict[str, Any]:
        """Convert moment to dictionary"""
        return {
            'text': moment.text,
            'type': moment.moment_type,
            'importance': moment.importance_score,
            'viral_potential': moment.viral_potential,
            'position': {
                'start': moment.start_index,
                'end': moment.end_index
            },
            'context': moment.context,
            'tags': moment.tags
        }
        
    def _analyze_moment_distribution(self, moments: List[KeyMoment]) -> Dict[str, Any]:
        """Analyze distribution of moment types"""
        type_counts = defaultdict(int)
        type_importance = defaultdict(float)
        
        for moment in moments:
            type_counts[moment.moment_type] += 1
            type_importance[moment.moment_type] += moment.importance_score
            
        # Calculate timing distribution
        if moments:
            positions = [m.start_index for m in moments]
            first_moment = min(positions)
            last_moment = max(positions)
            spread = last_moment - first_moment
        else:
            first_moment = last_moment = spread = 0
            
        return {
            'type_counts': dict(type_counts),
            'type_importance': dict(type_importance),
            'total_moments': len(moments),
            'moment_spread': spread,
            'first_moment_position': first_moment,
            'last_moment_position': last_moment,
            'balance_score': self._calculate_balance_score(type_counts)
        }
        
    def _calculate_balance_score(self, type_counts: Dict[str, int]) -> float:
        """Calculate how well-balanced the moment types are"""
        if not type_counts:
            return 0.0
            
        counts = list(type_counts.values())
        if len(counts) < 2:
            return 50.0  # Only one type
            
        # Calculate coefficient of variation
        mean = np.mean(counts)
        std = np.std(counts)
        cv = std / mean if mean > 0 else 0
        
        # Convert to 0-100 score (lower CV = higher score)
        balance_score = max(0, 100 - cv * 100)
        
        return balance_score
        
    def _create_highlight_reel(self, moments: List[KeyMoment], 
                              max_moments: int = 5) -> List[Dict[str, Any]]:
        """Create a highlight reel of top moments"""
        # Score moments by importance and viral potential
        scored_moments = []
        for moment in moments:
            combined_score = moment.importance_score * 0.6 + moment.viral_potential * 0.4
            scored_moments.append((moment, combined_score))
            
        # Sort by score
        scored_moments.sort(key=lambda x: x[1], reverse=True)
        
        # Create highlight reel
        highlights = []
        for moment, score in scored_moments[:max_moments]:
            highlights.append({
                'moment': self._moment_to_dict(moment),
                'score': score,
                'suggested_use': self._suggest_moment_use(moment)
            })
            
        return highlights
        
    def _suggest_moment_use(self, moment: KeyMoment) -> str:
        """Suggest how to use this moment"""
        suggestions = {
            'revelation': "Use as a hook or mid-video surprise",
            'climax': "Perfect for video climax or thumbnail moment",
            'twist': "Great for maintaining viewer retention",
            'lesson': "Ideal for ending or educational content",
            'emotional_peak': "Use for emotional connection and shares",
            'call_to_action': "Place at video end for engagement"
        }
        
        return suggestions.get(moment.moment_type, "Highlight this key moment")
        
    def _identify_viral_moments(self, moments: List[KeyMoment]) -> List[Dict[str, Any]]:
        """Identify moments with highest viral potential"""
        viral_moments = [m for m in moments if m.viral_potential > 0.8]
        viral_moments.sort(key=lambda m: m.viral_potential, reverse=True)
        
        return [self._moment_to_dict(m) for m in viral_moments[:3]]
        
    def _extract_tags(self, text: str, moment_type: str) -> List[str]:
        """Extract relevant tags for the moment"""
        tags = [moment_type]
        
        # Add specific tags based on content
        if 'emotional' in text.lower():
            tags.append('emotional')
        if '!' in text:
            tags.append('exclamation')
        if '?' in text:
            tags.append('question')
            
        return tags
        
    def _generate_ml_tags(self, moment_types: torch.Tensor, text: str) -> List[str]:
        """Generate tags from ML predictions"""
        tags = []
        
        # Get top predicted types
        top_types = torch.topk(moment_types, k=2)
        for idx in top_types.indices[0]:
            if moment_types[0][idx] > 0.3:
                tags.append(self.moment_types[idx.item()])
                
        return tags
        
    def _generate_moment_recommendations(self, moments: List[KeyMoment]) -> List[str]:
        """Generate recommendations for improving key moments"""
        recommendations = []
        
        # Check moment density
        if len(moments) < 3:
            recommendations.append("Add more key moments to maintain engagement")
        elif len(moments) > 15:
            recommendations.append("Too many key moments may dilute impact - focus on the best ones")
            
        # Check moment types
        moment_types = set(m.moment_type for m in moments)
        missing_types = set(self.moment_types) - moment_types
        
        if 'emotional_peak' not in moment_types:
            recommendations.append("Add emotional moments for better connection")
        if 'call_to_action' not in moment_types:
            recommendations.append("Include a clear call-to-action")
        if 'revelation' not in moment_types and 'twist' not in moment_types:
            recommendations.append("Add surprising elements to boost retention")
            
        # Check moment distribution
        if moments:
            positions = [m.start_index for m in moments]
            if min(positions) > 1000:  # No early hooks
                recommendations.append("Add a key moment early to hook viewers")
                
        return recommendations
        
    def optimize_for_platform(self, moments: List[Dict[str, Any]], 
                            platform: str) -> Dict[str, Any]:
        """Optimize moment selection for specific platform"""
        platform_preferences = {
            'tiktok': {
                'preferred_types': ['twist', 'emotional_peak', 'revelation'],
                'max_moments': 3,
                'timing': 'front-loaded'
            },
            'youtube': {
                'preferred_types': ['lesson', 'climax', 'call_to_action'],
                'max_moments': 7,
                'timing': 'distributed'
            },
            'instagram': {
                'preferred_types': ['emotional_peak', 'revelation', 'climax'],
                'max_moments': 5,
                'timing': 'balanced'
            }
        }
        
        prefs = platform_preferences.get(platform, {})
        
        # Filter moments by platform preference
        filtered_moments = []
        for moment in moments:
            if moment['type'] in prefs.get('preferred_types', []):
                moment['platform_boost'] = 1.2
            else:
                moment['platform_boost'] = 1.0
            filtered_moments.append(moment)
            
        # Sort by platform-adjusted importance
        filtered_moments.sort(
            key=lambda m: m['importance'] * m.get('platform_boost', 1.0), 
            reverse=True
        )
        
        return {
            'optimized_moments': filtered_moments[:prefs.get('max_moments', 5)],
            'platform': platform,
            'optimization_notes': f"Optimized for {platform} preferences"
        }
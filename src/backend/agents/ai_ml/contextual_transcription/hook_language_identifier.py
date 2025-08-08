"""
Hook Language Identifier

Identifies engaging hooks in transcripts that capture attention and drive engagement.
Specializes in detecting opening hooks, mid-content hooks, and closing hooks.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import List, Dict, Any, Tuple, Optional
import re
import logging
from dataclasses import dataclass

from ..core.base_model import BaseModel
from ..core.interfaces import ModelInterface

logger = logging.getLogger(__name__)


@dataclass
class Hook:
    """Represents a detected hook in the transcript"""
    text: str
    hook_type: str  # opening, middle, closing
    position: int
    confidence: float
    engagement_score: float
    category: str  # question, statement, challenge, etc.


class HookDetectionModel(nn.Module):
    """Neural network for hook detection and scoring"""
    
    def __init__(self, vocab_size: int = 50000, embedding_dim: int = 256):
        super().__init__()
        # Embedding layer
        self.embedding = nn.Embedding(vocab_size, embedding_dim)
        
        # Bidirectional LSTM for context understanding
        self.lstm = nn.LSTM(embedding_dim, 256, num_layers=3, 
                           bidirectional=True, batch_first=True, dropout=0.2)
        
        # Position encoding for understanding hook placement
        self.position_encoding = nn.Linear(1, 64)
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(512 + 64, num_heads=8, batch_first=True)
        
        # Classification layers
        self.fc1 = nn.Linear(576, 256)
        self.fc2 = nn.Linear(256, 128)
        self.fc3 = nn.Linear(128, 64)
        
        # Output heads
        self.hook_classifier = nn.Linear(64, 1)  # Is it a hook?
        self.engagement_predictor = nn.Linear(64, 1)  # Engagement score
        self.category_classifier = nn.Linear(64, 6)  # Hook category
        
        self.dropout = nn.Dropout(0.3)
        self.relu = nn.ReLU()
        self.sigmoid = nn.Sigmoid()
        
    def forward(self, x, positions):
        # Embedding
        embedded = self.embedding(x)
        
        # LSTM processing
        lstm_out, _ = self.lstm(embedded)
        
        # Position encoding
        pos_encoded = self.position_encoding(positions.unsqueeze(-1))
        pos_encoded = pos_encoded.unsqueeze(1).expand(-1, lstm_out.size(1), -1)
        
        # Concatenate LSTM output with position encoding
        combined = torch.cat([lstm_out, pos_encoded], dim=-1)
        
        # Self-attention
        attn_out, _ = self.attention(combined, combined, combined)
        
        # Global pooling
        pooled = torch.mean(attn_out, dim=1)
        
        # Feed through FC layers
        x = self.dropout(self.relu(self.fc1(pooled)))
        x = self.dropout(self.relu(self.fc2(x)))
        features = self.dropout(self.relu(self.fc3(x)))
        
        # Output predictions
        is_hook = self.sigmoid(self.hook_classifier(features))
        engagement = self.sigmoid(self.engagement_predictor(features))
        categories = torch.softmax(self.category_classifier(features), dim=-1)
        
        return is_hook, engagement, categories


class HookLanguageIdentifier(BaseModel):
    """
    Identifies and analyzes hooks in transcripts for maximum engagement
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        self.model = HookDetectionModel()
        self.hook_patterns = self._initialize_hook_patterns()
        self.hook_categories = ['question', 'statement', 'challenge', 
                               'promise', 'story', 'surprise']
        
    def _initialize_hook_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Initialize hook pattern library"""
        return {
            'opening_hooks': {
                'patterns': [
                    r"^(have you ever|did you know|what if)",
                    r"^(imagine|picture this|think about)",
                    r"^(stop|wait|hold on)",
                    r"^(this (will|is going to) change)",
                    r"^(the (secret|truth|reason))",
                    r"^(nobody (tells|talks about))",
                    r"^(here's (what|why|how))",
                    r"^(you('re| are) (probably|definitely))",
                    r"^(most people (don't|think))"
                ],
                'weight': 1.5,
                'categories': {
                    'question': r"\?|^(what|why|how|when|where|who)",
                    'challenge': r"(stop|wrong|mistake|fail|never)",
                    'promise': r"(will|going to|learn|discover|find out)",
                    'story': r"(story|happened|once|yesterday|ago)",
                    'surprise': r"(believe|shock|amaz|surpris|unexpected)"
                }
            },
            'middle_hooks': {
                'patterns': [
                    r"but (here's|wait|then)",
                    r"the (crazy|weird|funny) (part|thing)",
                    r"plot twist",
                    r"(and|but) then",
                    r"you won't believe",
                    r"this is where it gets",
                    r"the best part",
                    r"(now|here) comes"
                ],
                'weight': 1.2,
                'categories': {
                    'transition': r"(but|however|then|next)",
                    'escalation': r"(crazy|weird|best|worst|amazing)",
                    'reveal': r"(truth|secret|real|actual)"
                }
            },
            'closing_hooks': {
                'patterns': [
                    r"(so|and) (that's|there you)",
                    r"the (lesson|takeaway|point)",
                    r"(remember|don't forget)",
                    r"(try|do) this",
                    r"(comment|share|follow)",
                    r"what (do you|would you)",
                    r"let me know",
                    r"(stay|wait) (for|until)"
                ],
                'weight': 1.3,
                'categories': {
                    'summary': r"(that's|lesson|learned|takeaway)",
                    'cta': r"(comment|share|follow|subscribe|like)",
                    'engagement': r"(you think|your opinion|let me know)",
                    'teaser': r"(next|tomorrow|soon|coming)"
                }
            }
        }
        
    def identify_hooks(self, transcript: str, segment_timestamps: Optional[List[Tuple[float, float]]] = None) -> Dict[str, Any]:
        """
        Identify hooks in transcript
        
        Args:
            transcript: Full transcript text
            segment_timestamps: Optional timestamps for each segment
            
        Returns:
            Dictionary containing identified hooks and analysis
        """
        logger.info("Identifying hooks in transcript")
        
        # Split into segments
        segments = self._segment_transcript(transcript)
        
        # Detect hooks in each segment
        all_hooks = []
        opening_hooks = []
        middle_hooks = []
        closing_hooks = []
        
        for i, segment in enumerate(segments):
            # Determine segment position
            position = self._get_segment_position(i, len(segments))
            
            # Detect hooks
            hooks = self._detect_hooks_in_segment(segment, position, i)
            
            # Categorize by position
            for hook in hooks:
                all_hooks.append(hook)
                if hook.hook_type == 'opening':
                    opening_hooks.append(hook)
                elif hook.hook_type == 'middle':
                    middle_hooks.append(hook)
                else:
                    closing_hooks.append(hook)
                    
        # Analyze hook effectiveness
        effectiveness = self._analyze_hook_effectiveness(all_hooks)
        
        # Generate recommendations
        recommendations = self._generate_hook_recommendations(
            opening_hooks, middle_hooks, closing_hooks, len(segments)
        )
        
        return {
            'all_hooks': [self._hook_to_dict(h) for h in all_hooks],
            'opening_hooks': [self._hook_to_dict(h) for h in opening_hooks],
            'middle_hooks': [self._hook_to_dict(h) for h in middle_hooks],
            'closing_hooks': [self._hook_to_dict(h) for h in closing_hooks],
            'hook_density': len(all_hooks) / max(len(segments), 1),
            'effectiveness_score': effectiveness,
            'recommendations': recommendations,
            'hook_distribution': self._analyze_hook_distribution(all_hooks, len(segments))
        }
        
    def _segment_transcript(self, transcript: str) -> List[str]:
        """Segment transcript into analyzable chunks"""
        # Split by sentences
        sentences = re.split(r'(?<=[.!?])\s+', transcript)
        
        # Group into segments (3-5 sentences each)
        segments = []
        current_segment = []
        
        for sentence in sentences:
            current_segment.append(sentence)
            if len(current_segment) >= 3:
                segments.append(' '.join(current_segment))
                current_segment = []
                
        if current_segment:
            segments.append(' '.join(current_segment))
            
        return segments
        
    def _get_segment_position(self, index: int, total: int) -> str:
        """Determine segment position in transcript"""
        if total <= 1:
            return 'opening'
        elif index == 0:
            return 'opening'
        elif index >= total - 1:
            return 'closing'
        elif index <= 2:
            return 'opening'
        elif index >= total - 2:
            return 'closing'
        else:
            return 'middle'
            
    def _detect_hooks_in_segment(self, segment: str, position: str, 
                                segment_index: int) -> List[Hook]:
        """Detect hooks in a segment"""
        hooks = []
        
        # Pattern-based detection
        pattern_hooks = self._detect_pattern_hooks(segment, position)
        hooks.extend(pattern_hooks)
        
        # ML-based detection
        ml_hooks = self._detect_ml_hooks(segment, position, segment_index)
        hooks.extend(ml_hooks)
        
        # Deduplicate and merge
        hooks = self._merge_hooks(hooks)
        
        return hooks
        
    def _detect_pattern_hooks(self, segment: str, position: str) -> List[Hook]:
        """Detect hooks using pattern matching"""
        hooks = []
        segment_lower = segment.lower()
        
        # Get patterns for position
        position_key = f"{position}_hooks"
        if position_key not in self.hook_patterns:
            position_key = 'middle_hooks'
            
        patterns_info = self.hook_patterns[position_key]
        patterns = patterns_info['patterns']
        categories = patterns_info.get('categories', {})
        
        for pattern in patterns:
            matches = re.finditer(pattern, segment_lower)
            for match in matches:
                # Determine category
                hook_category = 'statement'
                for cat, cat_pattern in categories.items():
                    if re.search(cat_pattern, match.group()):
                        hook_category = cat
                        break
                        
                hook = Hook(
                    text=segment[match.start():match.end()],
                    hook_type=position,
                    position=match.start(),
                    confidence=0.8,
                    engagement_score=0.7,
                    category=hook_category
                )
                hooks.append(hook)
                
        return hooks
        
    def _detect_ml_hooks(self, segment: str, position: str, 
                        segment_index: int) -> List[Hook]:
        """Detect hooks using machine learning model"""
        hooks = []
        
        # Convert segment to tensor
        tensor = self._text_to_tensor(segment)
        position_tensor = torch.tensor([segment_index / 100.0], dtype=torch.float32)
        
        # Get model predictions
        with torch.no_grad():
            is_hook, engagement, categories = self.model(tensor, position_tensor)
            
        # If high confidence it's a hook
        if is_hook.item() > 0.7:
            # Get category
            category_idx = torch.argmax(categories).item()
            category = self.hook_categories[category_idx] if category_idx < len(self.hook_categories) else 'statement'
            
            hook = Hook(
                text=segment[:100],  # First 100 chars
                hook_type=position,
                position=0,
                confidence=is_hook.item(),
                engagement_score=engagement.item(),
                category=category
            )
            hooks.append(hook)
            
        return hooks
        
    def _text_to_tensor(self, text: str) -> torch.Tensor:
        """Convert text to tensor (simplified)"""
        words = text.lower().split()[:100]  # Max 100 words
        indices = [hash(word) % 50000 for word in words]
        indices += [0] * (100 - len(indices))  # Pad
        return torch.tensor([indices], dtype=torch.long)
        
    def _merge_hooks(self, hooks: List[Hook]) -> List[Hook]:
        """Merge overlapping hooks"""
        if not hooks:
            return []
            
        # Sort by position
        hooks.sort(key=lambda h: h.position)
        
        merged = [hooks[0]]
        for hook in hooks[1:]:
            last_hook = merged[-1]
            # If overlapping, keep the one with higher confidence
            if hook.position < last_hook.position + len(last_hook.text):
                if hook.confidence > last_hook.confidence:
                    merged[-1] = hook
            else:
                merged.append(hook)
                
        return merged
        
    def _hook_to_dict(self, hook: Hook) -> Dict[str, Any]:
        """Convert Hook object to dictionary"""
        return {
            'text': hook.text,
            'type': hook.hook_type,
            'position': hook.position,
            'confidence': hook.confidence,
            'engagement_score': hook.engagement_score,
            'category': hook.category
        }
        
    def _analyze_hook_effectiveness(self, hooks: List[Hook]) -> float:
        """Analyze overall hook effectiveness"""
        if not hooks:
            return 0.0
            
        # Calculate weighted score
        total_score = 0.0
        total_weight = 0.0
        
        position_weights = {
            'opening': 1.5,
            'middle': 1.0,
            'closing': 1.3
        }
        
        for hook in hooks:
            weight = position_weights.get(hook.hook_type, 1.0)
            score = hook.confidence * hook.engagement_score * weight
            total_score += score
            total_weight += weight
            
        effectiveness = (total_score / total_weight) * 100 if total_weight > 0 else 0
        return min(100, effectiveness)
        
    def _analyze_hook_distribution(self, hooks: List[Hook], 
                                  total_segments: int) -> Dict[str, Any]:
        """Analyze distribution of hooks"""
        distribution = {
            'opening': 0,
            'middle': 0,
            'closing': 0
        }
        
        category_distribution = {}
        
        for hook in hooks:
            distribution[hook.hook_type] += 1
            if hook.category not in category_distribution:
                category_distribution[hook.category] = 0
            category_distribution[hook.category] += 1
            
        return {
            'by_position': distribution,
            'by_category': category_distribution,
            'coverage': len(hooks) / max(total_segments, 1)
        }
        
    def _generate_hook_recommendations(self, opening_hooks: List[Hook],
                                     middle_hooks: List[Hook],
                                     closing_hooks: List[Hook],
                                     total_segments: int) -> List[str]:
        """Generate recommendations for improving hooks"""
        recommendations = []
        
        # Check opening hooks
        if not opening_hooks:
            recommendations.append("Add a strong opening hook to capture attention immediately")
        elif opening_hooks[0].engagement_score < 0.7:
            recommendations.append("Strengthen your opening hook with a question or bold statement")
            
        # Check middle hooks
        middle_hook_ratio = len(middle_hooks) / max(total_segments - 2, 1)
        if middle_hook_ratio < 0.2:
            recommendations.append("Add more mid-content hooks to maintain engagement")
        elif middle_hook_ratio > 0.5:
            recommendations.append("Reduce hook density in the middle to avoid overwhelming viewers")
            
        # Check closing hooks
        if not closing_hooks:
            recommendations.append("Add a closing hook with a clear call-to-action")
        else:
            has_cta = any(h.category == 'cta' for h in closing_hooks)
            if not has_cta:
                recommendations.append("Include a specific call-to-action in your closing")
                
        # Category variety
        all_categories = set()
        for hooks in [opening_hooks, middle_hooks, closing_hooks]:
            all_categories.update(h.category for h in hooks)
            
        if len(all_categories) < 3:
            recommendations.append("Use more variety in hook types (questions, stories, challenges)")
            
        return recommendations
        
    def optimize_hooks(self, transcript: str, target_platform: str = 'general') -> Dict[str, Any]:
        """Optimize hooks for specific platform"""
        logger.info(f"Optimizing hooks for platform: {target_platform}")
        
        # Platform-specific hook preferences
        platform_preferences = {
            'tiktok': {
                'opening_weight': 2.0,  # Super important on TikTok
                'preferred_categories': ['question', 'challenge', 'surprise'],
                'max_hook_length': 50
            },
            'youtube': {
                'opening_weight': 1.5,
                'preferred_categories': ['promise', 'story', 'question'],
                'max_hook_length': 100
            },
            'instagram': {
                'opening_weight': 1.7,
                'preferred_categories': ['question', 'statement', 'story'],
                'max_hook_length': 75
            }
        }
        
        # Get current hooks
        hook_analysis = self.identify_hooks(transcript)
        
        # Apply platform optimization
        prefs = platform_preferences.get(target_platform, {})
        
        optimized_recommendations = []
        
        # Check opening hook optimization
        opening_hooks = hook_analysis['opening_hooks']
        if opening_hooks:
            hook = opening_hooks[0]
            if hook['category'] not in prefs.get('preferred_categories', []):
                optimized_recommendations.append(
                    f"For {target_platform}, try starting with a {prefs['preferred_categories'][0]}"
                )
                
        # Hook length optimization
        max_length = prefs.get('max_hook_length', 100)
        for hook in hook_analysis['all_hooks']:
            if len(hook['text']) > max_length:
                optimized_recommendations.append(
                    f"Shorten hooks to under {max_length} characters for {target_platform}"
                )
                break
                
        return {
            'original_analysis': hook_analysis,
            'platform_optimization': optimized_recommendations,
            'platform_score': self._calculate_platform_score(hook_analysis, prefs)
        }
        
    def _calculate_platform_score(self, hook_analysis: Dict[str, Any], 
                                 preferences: Dict[str, Any]) -> float:
        """Calculate platform-specific hook score"""
        score = hook_analysis['effectiveness_score']
        
        # Adjust for platform preferences
        if preferences:
            # Check category alignment
            preferred_cats = set(preferences.get('preferred_categories', []))
            actual_cats = set(hook['category'] for hook in hook_analysis['all_hooks'])
            
            overlap = len(preferred_cats & actual_cats)
            if preferred_cats:
                category_bonus = (overlap / len(preferred_cats)) * 20
                score += category_bonus
                
        return min(100, score)
"""
Viral Phrase Detector

Identifies phrases and language patterns that commonly go viral across platforms.
Uses machine learning to recognize high-engagement language patterns.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import List, Dict, Any, Tuple, Optional
import re
from collections import Counter
import logging

from ..core.base_model import BaseModel
from ..core.interfaces import ModelInterface
from ..features.feature_vector import FeatureVector

logger = logging.getLogger(__name__)


class ViralPhraseModel(nn.Module):
    """Neural network model for viral phrase detection"""
    
    def __init__(self, vocab_size: int = 50000, embedding_dim: int = 256):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embedding_dim)
        self.lstm = nn.LSTM(embedding_dim, 128, num_layers=2, 
                           bidirectional=True, batch_first=True)
        self.attention = nn.MultiheadAttention(256, num_heads=8, batch_first=True)
        self.fc1 = nn.Linear(256, 128)
        self.fc2 = nn.Linear(128, 64)
        self.fc3 = nn.Linear(64, 1)
        self.dropout = nn.Dropout(0.3)
        self.relu = nn.ReLU()
        self.sigmoid = nn.Sigmoid()
        
    def forward(self, x):
        # Embedding and LSTM
        embedded = self.embedding(x)
        lstm_out, _ = self.lstm(embedded)
        
        # Self-attention
        attn_out, _ = self.attention(lstm_out, lstm_out, lstm_out)
        
        # Global pooling
        pooled = torch.mean(attn_out, dim=1)
        
        # Fully connected layers
        x = self.dropout(self.relu(self.fc1(pooled)))
        x = self.dropout(self.relu(self.fc2(x)))
        x = self.sigmoid(self.fc3(x))
        
        return x


class ViralPhraseDetector(BaseModel):
    """
    Detects viral phrases and language patterns in transcripts
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        self.model = ViralPhraseModel()
        self.viral_patterns = self._initialize_viral_patterns()
        self.phrase_scores = {}
        self.platform_weights = {
            'tiktok': {'short': 1.5, 'emotional': 1.3, 'action': 1.4},
            'youtube': {'storytelling': 1.4, 'educational': 1.3, 'hook': 1.5},
            'instagram': {'aesthetic': 1.3, 'lifestyle': 1.4, 'inspirational': 1.3},
            'twitter': {'controversial': 1.5, 'witty': 1.4, 'news': 1.3}
        }
        
    def _initialize_viral_patterns(self) -> Dict[str, List[str]]:
        """Initialize common viral phrase patterns"""
        return {
            'hooks': [
                r"wait (for it|until you see)",
                r"you won't believe",
                r"this is (insane|crazy|amazing)",
                r"here's (why|how)",
                r"the truth about",
                r"nobody talks about",
                r"life.?changing",
                r"game.?changer",
                r"mind.?blown?"
            ],
            'emotional': [
                r"made me cry",
                r"tears of joy",
                r"can't stop (laughing|crying)",
                r"emotional roller.?coaster",
                r"hit me (hard|different)",
                r"right in the feels",
                r"wholesome",
                r"(pure|absolute) (joy|happiness)"
            ],
            'action': [
                r"try this",
                r"do this (now|today)",
                r"(must|have to) (see|watch|try)",
                r"(save|share) this",
                r"tag (someone|a friend)",
                r"follow for more",
                r"link in (bio|comments)",
                r"swipe up"
            ],
            'curiosity': [
                r"what (happens|happened) next",
                r"plot twist",
                r"(never|didn't) expect",
                r"the (secret|trick) is",
                r"(pro|life) (tip|hack)",
                r"little.?known fact",
                r"behind the scenes",
                r"the real reason"
            ],
            'social_proof': [
                r"everyone is (talking about|doing)",
                r"viral",
                r"trending",
                r"blowing up",
                r"going crazy over",
                r"obsessed with",
                r"can't get enough",
                r"(millions|thousands) of (views|likes)"
            ],
            'urgency': [
                r"(last|final) chance",
                r"(limited|short) time",
                r"(don't|do not) miss",
                r"before it's (gone|too late)",
                r"(only|just) today",
                r"right now",
                r"(hurry|quick)",
                r"while (supplies last|you can)"
            ]
        }
        
    def detect_viral_phrases(self, text: str, platform: str = 'general') -> Dict[str, Any]:
        """
        Detect viral phrases in text
        
        Args:
            text: Transcript text to analyze
            platform: Target platform for optimization
            
        Returns:
            Dictionary containing viral phrases and scores
        """
        logger.info(f"Detecting viral phrases for platform: {platform}")
        
        # Normalize text
        text_lower = text.lower()
        
        # Pattern matching
        detected_patterns = self._match_patterns(text_lower)
        
        # Neural network scoring
        phrase_scores = self._score_phrases(text, detected_patterns)
        
        # Platform-specific weighting
        if platform in self.platform_weights:
            phrase_scores = self._apply_platform_weights(phrase_scores, platform)
            
        # Extract top phrases
        top_phrases = self._extract_top_phrases(text, phrase_scores)
        
        # Calculate overall virality score
        virality_score = self._calculate_virality_score(phrase_scores)
        
        return {
            'viral_phrases': top_phrases,
            'pattern_matches': detected_patterns,
            'phrase_scores': phrase_scores,
            'virality_score': virality_score,
            'platform_optimization': platform,
            'recommendations': self._generate_recommendations(detected_patterns, platform)
        }
        
    def _match_patterns(self, text: str) -> Dict[str, List[Tuple[str, int, int]]]:
        """Match viral patterns in text"""
        matches = {}
        
        for category, patterns in self.viral_patterns.items():
            matches[category] = []
            for pattern in patterns:
                for match in re.finditer(pattern, text):
                    matches[category].append((match.group(), match.start(), match.end()))
                    
        return matches
        
    def _score_phrases(self, text: str, patterns: Dict) -> Dict[str, float]:
        """Score phrases using neural network"""
        scores = {}
        
        # Extract phrases around pattern matches
        phrases = self._extract_phrases(text, patterns)
        
        # Score each phrase
        for phrase in phrases:
            # Convert to tensor (simplified - would use proper tokenization)
            tensor = self._phrase_to_tensor(phrase)
            
            # Get model prediction
            with torch.no_grad():
                score = self.model(tensor).item()
                
            scores[phrase] = score
            
        return scores
        
    def _extract_phrases(self, text: str, patterns: Dict) -> List[str]:
        """Extract phrases around pattern matches"""
        phrases = []
        sentences = re.split(r'[.!?]+', text)
        
        for category, matches in patterns.items():
            for match_text, start, end in matches:
                # Find the sentence containing this match
                for sentence in sentences:
                    if match_text in sentence.lower():
                        phrases.append(sentence.strip())
                        break
                        
        return list(set(phrases))  # Remove duplicates
        
    def _phrase_to_tensor(self, phrase: str) -> torch.Tensor:
        """Convert phrase to tensor (simplified)"""
        # In production, would use proper tokenizer
        words = phrase.lower().split()[:50]  # Max 50 words
        # Simple hash-based encoding
        indices = [hash(word) % 50000 for word in words]
        # Pad to fixed length
        indices += [0] * (50 - len(indices))
        return torch.tensor([indices], dtype=torch.long)
        
    def _apply_platform_weights(self, scores: Dict[str, float], 
                               platform: str) -> Dict[str, float]:
        """Apply platform-specific weights to scores"""
        weights = self.platform_weights.get(platform, {})
        weighted_scores = scores.copy()
        
        for phrase, score in scores.items():
            # Check which category the phrase belongs to
            for category, weight in weights.items():
                if self._phrase_matches_category(phrase, category):
                    weighted_scores[phrase] = score * weight
                    break
                    
        return weighted_scores
        
    def _phrase_matches_category(self, phrase: str, category: str) -> bool:
        """Check if phrase matches a category"""
        phrase_lower = phrase.lower()
        
        category_keywords = {
            'short': ['quick', 'fast', 'seconds', 'moment'],
            'emotional': ['feel', 'cry', 'laugh', 'happy', 'sad'],
            'action': ['do', 'try', 'follow', 'share', 'save'],
            'storytelling': ['story', 'happened', 'when', 'then'],
            'educational': ['learn', 'how', 'why', 'explain', 'understand'],
            'hook': ['wait', 'believe', 'see', 'watch'],
            'aesthetic': ['beautiful', 'gorgeous', 'stunning', 'amazing'],
            'lifestyle': ['life', 'day', 'routine', 'morning', 'night'],
            'inspirational': ['inspire', 'motivate', 'dream', 'achieve'],
            'controversial': ['debate', 'opinion', 'unpopular', 'truth'],
            'witty': ['funny', 'joke', 'humor', 'lol', 'hilarious'],
            'news': ['breaking', 'update', 'report', 'announced']
        }
        
        keywords = category_keywords.get(category, [])
        return any(keyword in phrase_lower for keyword in keywords)
        
    def _extract_top_phrases(self, text: str, scores: Dict[str, float], 
                           top_n: int = 10) -> List[Dict[str, Any]]:
        """Extract top scoring phrases"""
        sorted_phrases = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        top_phrases = []
        for phrase, score in sorted_phrases[:top_n]:
            # Find position in original text
            position = text.lower().find(phrase.lower())
            
            top_phrases.append({
                'text': phrase,
                'score': score,
                'position': position,
                'category': self._categorize_phrase(phrase)
            })
            
        return top_phrases
        
    def _categorize_phrase(self, phrase: str) -> str:
        """Categorize a phrase based on patterns"""
        phrase_lower = phrase.lower()
        
        for category, patterns in self.viral_patterns.items():
            for pattern in patterns:
                if re.search(pattern, phrase_lower):
                    return category
                    
        return 'general'
        
    def _calculate_virality_score(self, scores: Dict[str, float]) -> float:
        """Calculate overall virality score"""
        if not scores:
            return 0.0
            
        # Weighted average with emphasis on top scores
        sorted_scores = sorted(scores.values(), reverse=True)
        
        # Weight top scores more heavily
        weights = [1.0 / (i + 1) for i in range(len(sorted_scores))]
        weight_sum = sum(weights)
        
        weighted_score = sum(score * weight for score, weight in 
                           zip(sorted_scores, weights)) / weight_sum
                           
        # Normalize to 0-100
        return min(100, weighted_score * 100)
        
    def _generate_recommendations(self, patterns: Dict, platform: str) -> List[str]:
        """Generate recommendations based on detected patterns"""
        recommendations = []
        
        # Check missing high-impact categories
        missing_categories = []
        for category in ['hooks', 'action', 'emotional']:
            if not patterns.get(category):
                missing_categories.append(category)
                
        if missing_categories:
            recommendations.append(
                f"Consider adding {', '.join(missing_categories)} phrases for higher engagement"
            )
            
        # Platform-specific recommendations
        platform_tips = {
            'tiktok': "Keep phrases short and punchy. Focus on immediate hooks.",
            'youtube': "Use storytelling phrases and educational hooks.",
            'instagram': "Include lifestyle and inspirational language.",
            'twitter': "Add witty one-liners and controversial takes."
        }
        
        if platform in platform_tips:
            recommendations.append(platform_tips[platform])
            
        # Pattern density recommendation
        total_patterns = sum(len(matches) for matches in patterns.values())
        word_count = len(patterns.get('text', '').split()) if 'text' in patterns else 100
        pattern_density = total_patterns / max(word_count / 100, 1)
        
        if pattern_density < 2:
            recommendations.append("Increase viral phrase density for better engagement")
        elif pattern_density > 5:
            recommendations.append("Reduce viral phrase density to avoid seeming inauthentic")
            
        return recommendations
        
    def train_on_feedback(self, phrases: List[Dict[str, Any]], 
                         performance_data: Dict[str, float]):
        """Train model on performance feedback"""
        logger.info("Training viral phrase detector on feedback")
        
        # Prepare training data
        X = []
        y = []
        
        for phrase_data in phrases:
            phrase = phrase_data['text']
            score = performance_data.get(phrase, 0.0)
            
            # Convert to tensor
            tensor = self._phrase_to_tensor(phrase)
            X.append(tensor)
            y.append(score)
            
        # Update model (simplified)
        if X and y:
            # In production, would use proper training loop
            self.phrase_scores.update({
                phrases[i]['text']: y[i] for i in range(len(phrases))
            })
            
        logger.info(f"Updated phrase scores for {len(phrases)} phrases")
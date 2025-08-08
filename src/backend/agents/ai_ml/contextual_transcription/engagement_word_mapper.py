"""
Engagement Word Mapper

Maps words and phrases to engagement metrics to identify language patterns
that drive viewer engagement across different platforms.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import List, Dict, Any, Tuple, Optional, Set
import re
from collections import defaultdict, Counter
import logging
from dataclasses import dataclass
import json

from ..core.base_model import BaseModel
from ..core.interfaces import ModelInterface

logger = logging.getLogger(__name__)


@dataclass
class EngagementWord:
    """Represents a word with its engagement metrics"""
    word: str
    engagement_score: float
    view_retention: float
    share_likelihood: float
    comment_rate: float
    platform_scores: Dict[str, float]
    context_importance: float
    sentiment: str  # positive, negative, neutral


class WordEngagementModel(nn.Module):
    """Neural network for word-engagement correlation"""
    
    def __init__(self, vocab_size: int = 50000, context_dim: int = 128):
        super().__init__()
        # Word embeddings
        self.word_embedding = nn.Embedding(vocab_size, 256)
        
        # Context encoder
        self.context_encoder = nn.LSTM(256, context_dim, 
                                     num_layers=2, bidirectional=True, 
                                     batch_first=True, dropout=0.2)
        
        # Attention mechanism for context importance
        self.attention = nn.MultiheadAttention(context_dim * 2, num_heads=8, 
                                              batch_first=True)
        
        # Engagement predictors
        self.engagement_scorer = nn.Linear(context_dim * 2, 128)
        self.retention_predictor = nn.Linear(128, 1)
        self.share_predictor = nn.Linear(128, 1)
        self.comment_predictor = nn.Linear(128, 1)
        
        # Platform-specific heads
        self.platform_heads = nn.ModuleDict({
            'tiktok': nn.Linear(128, 1),
            'youtube': nn.Linear(128, 1),
            'instagram': nn.Linear(128, 1),
            'twitter': nn.Linear(128, 1),
            'linkedin': nn.Linear(128, 1)
        })
        
        self.dropout = nn.Dropout(0.3)
        self.relu = nn.ReLU()
        self.sigmoid = nn.Sigmoid()
        
    def forward(self, word_indices, context_indices):
        # Embed words
        word_embeds = self.word_embedding(word_indices)
        context_embeds = self.word_embedding(context_indices)
        
        # Encode context
        context_encoded, _ = self.context_encoder(context_embeds)
        
        # Apply attention to find important context
        attended, attention_weights = self.attention(
            word_embeds.unsqueeze(1), context_encoded, context_encoded
        )
        
        # Combine word and context
        combined = attended.squeeze(1)
        
        # Engagement features
        features = self.dropout(self.relu(self.engagement_scorer(combined)))
        
        # Predictions
        retention = self.sigmoid(self.retention_predictor(features))
        share = self.sigmoid(self.share_predictor(features))
        comment = self.sigmoid(self.comment_predictor(features))
        
        # Platform scores
        platform_scores = {}
        for platform, head in self.platform_heads.items():
            platform_scores[platform] = self.sigmoid(head(features))
            
        return retention, share, comment, platform_scores, attention_weights


class EngagementWordMapper(BaseModel):
    """
    Maps words to engagement metrics for content optimization
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        self.model = WordEngagementModel()
        self.engagement_database = self._initialize_engagement_database()
        self.context_patterns = self._initialize_context_patterns()
        self.sentiment_lexicon = self._initialize_sentiment_lexicon()
        
    def _initialize_engagement_database(self) -> Dict[str, EngagementWord]:
        """Initialize database of word engagement metrics"""
        # In production, this would be learned from real data
        return {
            'amazing': EngagementWord(
                word='amazing',
                engagement_score=0.85,
                view_retention=0.8,
                share_likelihood=0.7,
                comment_rate=0.6,
                platform_scores={'tiktok': 0.9, 'youtube': 0.8, 'instagram': 0.85},
                context_importance=0.7,
                sentiment='positive'
            ),
            'shocking': EngagementWord(
                word='shocking',
                engagement_score=0.9,
                view_retention=0.85,
                share_likelihood=0.8,
                comment_rate=0.9,
                platform_scores={'tiktok': 0.85, 'youtube': 0.9, 'twitter': 0.95},
                context_importance=0.9,
                sentiment='negative'
            ),
            'tutorial': EngagementWord(
                word='tutorial',
                engagement_score=0.75,
                view_retention=0.9,
                share_likelihood=0.6,
                comment_rate=0.5,
                platform_scores={'youtube': 0.95, 'linkedin': 0.8},
                context_importance=0.8,
                sentiment='neutral'
            )
        }
        
    def _initialize_context_patterns(self) -> Dict[str, Dict[str, float]]:
        """Initialize context patterns that affect engagement"""
        return {
            'opening': {
                'multiplier': 1.5,  # Words at opening have 1.5x impact
                'patterns': [r'^.{0,50}', r'first', r'intro']
            },
            'closing': {
                'multiplier': 1.3,  # Words at closing have 1.3x impact
                'patterns': [r'.{0,50}$', r'finally', r'conclusion']
            },
            'question': {
                'multiplier': 1.4,  # Words in questions have higher impact
                'patterns': [r'\?', r'what if', r'how', r'why']
            },
            'exclamation': {
                'multiplier': 1.2,
                'patterns': [r'!', r'wow', r'amazing', r'incredible']
            },
            'list': {
                'multiplier': 1.1,
                'patterns': [r'\d+\.', r'first', r'second', r'finally']
            }
        }
        
    def _initialize_sentiment_lexicon(self) -> Dict[str, str]:
        """Initialize sentiment lexicon"""
        return {
            # Positive
            'amazing': 'positive', 'awesome': 'positive', 'love': 'positive',
            'perfect': 'positive', 'beautiful': 'positive', 'fantastic': 'positive',
            'great': 'positive', 'excellent': 'positive', 'wonderful': 'positive',
            
            # Negative
            'terrible': 'negative', 'awful': 'negative', 'hate': 'negative',
            'horrible': 'negative', 'disgusting': 'negative', 'worst': 'negative',
            'fail': 'negative', 'disappointing': 'negative', 'bad': 'negative',
            
            # Neutral
            'okay': 'neutral', 'fine': 'neutral', 'normal': 'neutral',
            'average': 'neutral', 'standard': 'neutral', 'regular': 'neutral'
        }
        
    def analyze_engagement_words(self, transcript: str, 
                               platform: str = 'general',
                               performance_data: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """
        Analyze words for engagement correlation
        
        Args:
            transcript: Text to analyze
            platform: Target platform
            performance_data: Optional performance metrics for learning
            
        Returns:
            Engagement analysis results
        """
        logger.info(f"Analyzing engagement words for platform: {platform}")
        
        # Extract words with context
        words_with_context = self._extract_words_with_context(transcript)
        
        # Score each word
        word_scores = self._score_words(words_with_context, platform)
        
        # Identify high-impact words
        high_impact_words = self._identify_high_impact_words(word_scores)
        
        # Analyze sentiment distribution
        sentiment_analysis = self._analyze_sentiment_distribution(words_with_context)
        
        # Calculate overall engagement potential
        engagement_potential = self._calculate_engagement_potential(word_scores, platform)
        
        # Generate optimization suggestions
        suggestions = self._generate_word_optimization_suggestions(
            word_scores, high_impact_words, platform
        )
        
        # Learn from performance data if provided
        if performance_data:
            self._update_word_scores(words_with_context, performance_data)
            
        return {
            'word_scores': word_scores,
            'high_impact_words': high_impact_words,
            'sentiment_analysis': sentiment_analysis,
            'engagement_potential': engagement_potential,
            'platform_optimization': {
                'platform': platform,
                'top_words': self._get_platform_top_words(word_scores, platform),
                'missing_power_words': self._find_missing_power_words(transcript, platform)
            },
            'suggestions': suggestions,
            'word_cloud_data': self._generate_word_cloud_data(word_scores)
        }
        
    def _extract_words_with_context(self, text: str) -> List[Dict[str, Any]]:
        """Extract words with their context"""
        sentences = re.split(r'[.!?]+', text)
        words_with_context = []
        
        for sent_idx, sentence in enumerate(sentences):
            words = re.findall(r'\b\w+\b', sentence.lower())
            
            for word_idx, word in enumerate(words):
                # Get surrounding context
                context_start = max(0, word_idx - 5)
                context_end = min(len(words), word_idx + 6)
                context = words[context_start:context_end]
                
                # Determine position in transcript
                position = 'middle'
                if sent_idx == 0:
                    position = 'opening'
                elif sent_idx >= len(sentences) - 2:
                    position = 'closing'
                    
                words_with_context.append({
                    'word': word,
                    'context': context,
                    'position': position,
                    'sentence_idx': sent_idx,
                    'word_idx': word_idx,
                    'in_question': '?' in sentence,
                    'in_exclamation': '!' in sentence
                })
                
        return words_with_context
        
    def _score_words(self, words_with_context: List[Dict[str, Any]], 
                    platform: str) -> Dict[str, Dict[str, float]]:
        """Score words based on engagement potential"""
        word_scores = defaultdict(lambda: {
            'engagement_score': 0.0,
            'retention_score': 0.0,
            'share_score': 0.0,
            'comment_score': 0.0,
            'occurrences': 0,
            'avg_position': 0.0,
            'contexts': []
        })
        
        for word_data in words_with_context:
            word = word_data['word']
            
            # Check if in database
            if word in self.engagement_database:
                db_word = self.engagement_database[word]
                base_engagement = db_word.engagement_score
                base_retention = db_word.view_retention
                base_share = db_word.share_likelihood
                base_comment = db_word.comment_rate
            else:
                # Use ML model to predict
                scores = self._predict_word_engagement(word, word_data['context'])
                base_engagement = scores['engagement']
                base_retention = scores['retention']
                base_share = scores['share']
                base_comment = scores['comment']
                
            # Apply context multipliers
            multiplier = self._get_context_multiplier(word_data)
            
            # Update scores
            word_scores[word]['engagement_score'] += base_engagement * multiplier
            word_scores[word]['retention_score'] += base_retention * multiplier
            word_scores[word]['share_score'] += base_share * multiplier
            word_scores[word]['comment_score'] += base_comment * multiplier
            word_scores[word]['occurrences'] += 1
            word_scores[word]['contexts'].append(word_data['context'])
            
        # Average scores by occurrences
        for word, scores in word_scores.items():
            occurrences = scores['occurrences']
            scores['engagement_score'] /= occurrences
            scores['retention_score'] /= occurrences
            scores['share_score'] /= occurrences
            scores['comment_score'] /= occurrences
            
        return dict(word_scores)
        
    def _predict_word_engagement(self, word: str, context: List[str]) -> Dict[str, float]:
        """Use ML model to predict word engagement"""
        # Convert to tensors (simplified)
        word_tensor = torch.tensor([hash(word) % 50000], dtype=torch.long)
        context_tensor = torch.tensor(
            [hash(w) % 50000 for w in context[:10]], 
            dtype=torch.long
        ).unsqueeze(0)
        
        # Pad context if needed
        if context_tensor.size(1) < 10:
            padding = torch.zeros(1, 10 - context_tensor.size(1), dtype=torch.long)
            context_tensor = torch.cat([context_tensor, padding], dim=1)
            
        # Get predictions
        with torch.no_grad():
            retention, share, comment, platform_scores, _ = self.model(
                word_tensor.unsqueeze(0), context_tensor
            )
            
        return {
            'engagement': (retention.item() + share.item() + comment.item()) / 3,
            'retention': retention.item(),
            'share': share.item(),
            'comment': comment.item(),
            'platform_scores': {k: v.item() for k, v in platform_scores.items()}
        }
        
    def _get_context_multiplier(self, word_data: Dict[str, Any]) -> float:
        """Get context-based multiplier for word impact"""
        multiplier = 1.0
        
        # Position multiplier
        if word_data['position'] == 'opening':
            multiplier *= 1.5
        elif word_data['position'] == 'closing':
            multiplier *= 1.3
            
        # Question/exclamation multiplier
        if word_data['in_question']:
            multiplier *= 1.4
        if word_data['in_exclamation']:
            multiplier *= 1.2
            
        return multiplier
        
    def _identify_high_impact_words(self, word_scores: Dict[str, Dict[str, float]]) -> List[Dict[str, Any]]:
        """Identify words with highest engagement impact"""
        high_impact = []
        
        for word, scores in word_scores.items():
            # Calculate composite impact score
            impact_score = (
                scores['engagement_score'] * 0.3 +
                scores['retention_score'] * 0.3 +
                scores['share_score'] * 0.2 +
                scores['comment_score'] * 0.2
            )
            
            if impact_score > 0.7:  # High impact threshold
                high_impact.append({
                    'word': word,
                    'impact_score': impact_score,
                    'engagement': scores['engagement_score'],
                    'retention': scores['retention_score'],
                    'share': scores['share_score'],
                    'comment': scores['comment_score'],
                    'occurrences': scores['occurrences']
                })
                
        # Sort by impact score
        high_impact.sort(key=lambda x: x['impact_score'], reverse=True)
        
        return high_impact[:20]  # Top 20 words
        
    def _analyze_sentiment_distribution(self, words_with_context: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze sentiment distribution of words"""
        sentiment_counts = Counter()
        sentiment_positions = defaultdict(list)
        
        for word_data in words_with_context:
            word = word_data['word']
            sentiment = self.sentiment_lexicon.get(word, 'neutral')
            
            sentiment_counts[sentiment] += 1
            sentiment_positions[sentiment].append(word_data['sentence_idx'])
            
        # Calculate sentiment flow
        total_words = len(words_with_context)
        sentiment_percentages = {
            sent: count / total_words * 100 
            for sent, count in sentiment_counts.items()
        }
        
        # Analyze sentiment progression
        sentiment_progression = self._analyze_sentiment_progression(sentiment_positions)
        
        return {
            'distribution': dict(sentiment_counts),
            'percentages': sentiment_percentages,
            'progression': sentiment_progression,
            'balance_score': self._calculate_sentiment_balance(sentiment_percentages)
        }
        
    def _analyze_sentiment_progression(self, sentiment_positions: Dict[str, List[int]]) -> str:
        """Analyze how sentiment progresses through the transcript"""
        if not sentiment_positions:
            return 'neutral'
            
        # Calculate average position for each sentiment
        avg_positions = {}
        for sentiment, positions in sentiment_positions.items():
            if positions:
                avg_positions[sentiment] = np.mean(positions)
                
        # Determine progression pattern
        if 'positive' in avg_positions and 'negative' in avg_positions:
            if avg_positions['negative'] < avg_positions['positive']:
                return 'negative_to_positive'  # Good for storytelling
            else:
                return 'positive_to_negative'  # May hurt retention
        elif 'positive' in avg_positions:
            return 'consistently_positive'
        elif 'negative' in avg_positions:
            return 'consistently_negative'
        else:
            return 'neutral'
            
    def _calculate_sentiment_balance(self, percentages: Dict[str, float]) -> float:
        """Calculate sentiment balance score"""
        positive = percentages.get('positive', 0)
        negative = percentages.get('negative', 0)
        neutral = percentages.get('neutral', 0)
        
        # Ideal balance: 60% positive, 20% negative, 20% neutral
        ideal_positive = 60
        ideal_negative = 20
        ideal_neutral = 20
        
        # Calculate deviation from ideal
        deviation = (
            abs(positive - ideal_positive) +
            abs(negative - ideal_negative) +
            abs(neutral - ideal_neutral)
        ) / 3
        
        # Convert to score (0-100)
        balance_score = max(0, 100 - deviation)
        
        return balance_score
        
    def _calculate_engagement_potential(self, word_scores: Dict[str, Dict[str, float]], 
                                      platform: str) -> Dict[str, float]:
        """Calculate overall engagement potential"""
        if not word_scores:
            return {'overall': 0.0, 'retention': 0.0, 'virality': 0.0}
            
        # Average metrics
        avg_engagement = np.mean([s['engagement_score'] for s in word_scores.values()])
        avg_retention = np.mean([s['retention_score'] for s in word_scores.values()])
        avg_share = np.mean([s['share_score'] for s in word_scores.values()])
        avg_comment = np.mean([s['comment_score'] for s in word_scores.values()])
        
        # Platform-specific weighting
        platform_weights = {
            'tiktok': {'share': 1.5, 'comment': 1.2, 'retention': 1.0},
            'youtube': {'retention': 1.5, 'comment': 1.3, 'share': 1.0},
            'instagram': {'share': 1.3, 'comment': 1.1, 'retention': 1.0},
            'twitter': {'share': 1.5, 'comment': 1.4, 'retention': 0.8}
        }
        
        weights = platform_weights.get(platform, {'share': 1.0, 'comment': 1.0, 'retention': 1.0})
        
        # Calculate potential scores
        virality_potential = (avg_share * weights['share'] + avg_comment * weights['comment']) / 2
        retention_potential = avg_retention * weights['retention']
        overall_potential = (avg_engagement + virality_potential + retention_potential) / 3
        
        return {
            'overall': min(100, overall_potential * 100),
            'retention': min(100, retention_potential * 100),
            'virality': min(100, virality_potential * 100)
        }
        
    def _get_platform_top_words(self, word_scores: Dict[str, Dict[str, float]], 
                               platform: str) -> List[str]:
        """Get top words for specific platform"""
        platform_scored = []
        
        for word, scores in word_scores.items():
            # Check platform-specific scores if available
            if word in self.engagement_database:
                platform_score = self.engagement_database[word].platform_scores.get(platform, scores['engagement_score'])
            else:
                platform_score = scores['engagement_score']
                
            platform_scored.append((word, platform_score))
            
        # Sort and return top words
        platform_scored.sort(key=lambda x: x[1], reverse=True)
        
        return [word for word, _ in platform_scored[:10]]
        
    def _find_missing_power_words(self, transcript: str, platform: str) -> List[str]:
        """Find power words missing from transcript"""
        transcript_lower = transcript.lower()
        
        # Platform-specific power words
        platform_power_words = {
            'tiktok': ['viral', 'trend', 'challenge', 'duet', 'fyp', 'pov'],
            'youtube': ['subscribe', 'notification', 'like', 'share', 'new', 'exclusive'],
            'instagram': ['aesthetic', 'vibe', 'goals', 'mood', 'inspo'],
            'twitter': ['breaking', 'thread', 'viral', 'trending', 'urgent'],
            'linkedin': ['opportunity', 'growth', 'success', 'innovation', 'leadership']
        }
        
        power_words = platform_power_words.get(platform, [])
        missing = [word for word in power_words if word not in transcript_lower]
        
        return missing
        
    def _generate_word_optimization_suggestions(self, word_scores: Dict[str, Dict[str, float]],
                                              high_impact_words: List[Dict[str, Any]],
                                              platform: str) -> List[str]:
        """Generate suggestions for word optimization"""
        suggestions = []
        
        # Check word diversity
        unique_high_impact = len(set(w['word'] for w in high_impact_words))
        if unique_high_impact < 5:
            suggestions.append("Increase variety of high-impact words")
            
        # Check sentiment balance
        sentiments = [self.sentiment_lexicon.get(w['word'], 'neutral') for w in high_impact_words]
        sentiment_counts = Counter(sentiments)
        
        if sentiment_counts.get('negative', 0) > sentiment_counts.get('positive', 0):
            suggestions.append("Balance negative words with more positive language")
        elif sentiment_counts.get('positive', 0) > len(high_impact_words) * 0.8:
            suggestions.append("Add contrast with some challenging or provocative words")
            
        # Platform-specific suggestions
        platform_tips = {
            'tiktok': "Use short, punchy words that create immediate impact",
            'youtube': "Include educational and value-driven vocabulary",
            'instagram': "Focus on aspirational and aesthetic language",
            'twitter': "Use concise, news-worthy terminology",
            'linkedin': "Incorporate professional and growth-oriented terms"
        }
        
        if platform in platform_tips:
            suggestions.append(platform_tips[platform])
            
        # Word placement suggestions
        opening_words = [w for w in high_impact_words if any(
            wc['position'] == 'opening' for wc in word_scores[w['word']]['contexts']
        )]
        
        if not opening_words:
            suggestions.append("Place high-impact words in the opening for better hooks")
            
        return suggestions
        
    def _generate_word_cloud_data(self, word_scores: Dict[str, Dict[str, float]]) -> List[Dict[str, Any]]:
        """Generate data for word cloud visualization"""
        word_cloud_data = []
        
        for word, scores in word_scores.items():
            if scores['occurrences'] > 0:
                word_cloud_data.append({
                    'text': word,
                    'value': scores['engagement_score'] * scores['occurrences'],
                    'engagement': scores['engagement_score'],
                    'retention': scores['retention_score'],
                    'virality': (scores['share_score'] + scores['comment_score']) / 2
                })
                
        # Sort by value
        word_cloud_data.sort(key=lambda x: x['value'], reverse=True)
        
        return word_cloud_data[:50]  # Top 50 words
        
    def _update_word_scores(self, words_with_context: List[Dict[str, Any]], 
                          performance_data: Dict[str, float]):
        """Update word scores based on performance feedback"""
        logger.info("Updating word engagement scores from performance data")
        
        # Extract unique words
        unique_words = set(w['word'] for w in words_with_context)
        
        # Update scores based on performance
        for word in unique_words:
            if word not in self.engagement_database:
                # Create new entry
                self.engagement_database[word] = EngagementWord(
                    word=word,
                    engagement_score=performance_data.get('engagement', 0.5),
                    view_retention=performance_data.get('retention', 0.5),
                    share_likelihood=performance_data.get('shares', 0.5),
                    comment_rate=performance_data.get('comments', 0.5),
                    platform_scores={},
                    context_importance=0.5,
                    sentiment=self.sentiment_lexicon.get(word, 'neutral')
                )
            else:
                # Update existing entry with weighted average
                existing = self.engagement_database[word]
                weight = 0.3  # Weight for new data
                
                existing.engagement_score = (
                    existing.engagement_score * (1 - weight) + 
                    performance_data.get('engagement', 0.5) * weight
                )
                existing.view_retention = (
                    existing.view_retention * (1 - weight) + 
                    performance_data.get('retention', 0.5) * weight
                )
                
        logger.info(f"Updated scores for {len(unique_words)} words")
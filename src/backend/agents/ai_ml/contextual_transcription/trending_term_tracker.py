"""
Trending Term Tracker

Tracks and identifies trending terms, phrases, and topics across platforms
to optimize transcript content for maximum virality.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import List, Dict, Any, Set, Tuple, Optional
from datetime import datetime, timedelta
import re
from collections import Counter, defaultdict, deque
import logging
from dataclasses import dataclass
import json

from ..core.base_model import BaseModel
from ..core.interfaces import ModelInterface

logger = logging.getLogger(__name__)


@dataclass
class TrendingTerm:
    """Represents a trending term with metadata"""
    term: str
    trend_score: float
    growth_rate: float
    peak_time: datetime
    platforms: List[str]
    category: str
    lifespan_days: int
    related_terms: List[str]


class TrendPredictionModel(nn.Module):
    """Neural network for trend prediction and analysis"""
    
    def __init__(self, vocab_size: int = 50000, trend_features: int = 20):
        super().__init__()
        # Term embedding
        self.term_embedding = nn.Embedding(vocab_size, 256)
        
        # Temporal features processing
        self.temporal_encoder = nn.LSTM(trend_features, 128, 
                                      num_layers=2, batch_first=True)
        
        # Trend pattern recognition
        self.pattern_encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(d_model=256, nhead=8, batch_first=True),
            num_layers=3
        )
        
        # Prediction heads
        self.trend_predictor = nn.Linear(384, 1)  # Will it trend?
        self.growth_predictor = nn.Linear(384, 1)  # Growth rate
        self.lifespan_predictor = nn.Linear(384, 1)  # How long will it trend?
        self.platform_predictor = nn.Linear(384, 5)  # Which platforms?
        
        self.dropout = nn.Dropout(0.3)
        self.relu = nn.ReLU()
        self.sigmoid = nn.Sigmoid()
        
    def forward(self, term_features, temporal_features):
        # Process term features
        term_embedded = self.term_embedding(term_features)
        pattern_features = self.pattern_encoder(term_embedded)
        pattern_pooled = torch.mean(pattern_features, dim=1)
        
        # Process temporal features
        temporal_out, _ = self.temporal_encoder(temporal_features)
        temporal_pooled = temporal_out[:, -1, :]  # Last timestep
        
        # Combine features
        combined = torch.cat([pattern_pooled, temporal_pooled], dim=-1)
        combined = self.dropout(combined)
        
        # Predictions
        will_trend = self.sigmoid(self.trend_predictor(combined))
        growth_rate = self.relu(self.growth_predictor(combined))
        lifespan = self.relu(self.lifespan_predictor(combined))
        platforms = self.sigmoid(self.platform_predictor(combined))
        
        return will_trend, growth_rate, lifespan, platforms


class TrendingTermTracker(BaseModel):
    """
    Tracks and predicts trending terms for viral content optimization
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        self.model = TrendPredictionModel()
        self.trend_database = self._initialize_trend_database()
        self.trend_history = defaultdict(lambda: deque(maxlen=30))  # 30-day history
        self.platform_trends = self._initialize_platform_trends()
        self.category_patterns = self._initialize_category_patterns()
        
    def _initialize_trend_database(self) -> Dict[str, TrendingTerm]:
        """Initialize database of known trending terms"""
        # In production, this would load from a database
        return {
            'challenge': TrendingTerm(
                term='challenge',
                trend_score=0.8,
                growth_rate=1.2,
                peak_time=datetime.now(),
                platforms=['tiktok', 'instagram'],
                category='participation',
                lifespan_days=14,
                related_terms=['trend', 'viral', 'duet']
            ),
            'pov': TrendingTerm(
                term='pov',
                trend_score=0.9,
                growth_rate=1.1,
                peak_time=datetime.now(),
                platforms=['tiktok'],
                category='format',
                lifespan_days=30,
                related_terms=['storytime', 'perspective', 'imagine']
            ),
            'aesthetic': TrendingTerm(
                term='aesthetic',
                trend_score=0.7,
                growth_rate=1.0,
                peak_time=datetime.now(),
                platforms=['instagram', 'tiktok'],
                category='style',
                lifespan_days=60,
                related_terms=['vibe', 'mood', 'core']
            )
        }
        
    def _initialize_platform_trends(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific trend patterns"""
        return {
            'tiktok': {
                'trend_velocity': 2.0,  # Trends grow 2x faster
                'trend_lifespan': 0.5,  # Trends last half as long
                'categories': ['dance', 'challenge', 'sound', 'effect', 'format'],
                'indicators': ['fyp', 'viral', 'trend', 'challenge', 'duet']
            },
            'youtube': {
                'trend_velocity': 1.0,
                'trend_lifespan': 2.0,  # Trends last longer
                'categories': ['tutorial', 'reaction', 'compilation', 'review'],
                'indicators': ['trending', 'viral', 'blowing up', 'everyone']
            },
            'instagram': {
                'trend_velocity': 1.5,
                'trend_lifespan': 1.0,
                'categories': ['aesthetic', 'lifestyle', 'challenge', 'reel'],
                'indicators': ['reels', 'trending', 'aesthetic', 'vibe']
            },
            'twitter': {
                'trend_velocity': 3.0,  # Very fast
                'trend_lifespan': 0.25,  # Very short
                'categories': ['news', 'meme', 'hashtag', 'event'],
                'indicators': ['trending', 'breaking', 'viral', 'everyone']
            }
        }
        
    def _initialize_category_patterns(self) -> Dict[str, List[str]]:
        """Initialize category-specific patterns"""
        return {
            'participation': ['challenge', 'trend', 'join', 'try', 'duet'],
            'format': ['pov', 'story', 'imagine', 'when', 'that moment'],
            'style': ['aesthetic', 'vibe', 'mood', 'core', 'era'],
            'reaction': ['react', 'response', 'reply', 'thoughts', 'opinion'],
            'educational': ['learn', 'how to', 'tutorial', 'tips', 'guide'],
            'entertainment': ['funny', 'comedy', 'joke', 'meme', 'lol'],
            'lifestyle': ['routine', 'day in', 'life', 'haul', 'grwm'],
            'news': ['breaking', 'update', 'announced', 'revealed', 'news']
        }
        
    def track_terms(self, transcript: str, platform: str = 'general',
                   timestamp: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Track trending terms in transcript
        
        Args:
            transcript: Text to analyze
            platform: Platform context
            timestamp: When this content was created
            
        Returns:
            Trending term analysis
        """
        logger.info(f"Tracking trending terms for platform: {platform}")
        
        if timestamp is None:
            timestamp = datetime.now()
            
        # Extract terms
        terms = self._extract_terms(transcript)
        
        # Identify trending terms
        trending_found = self._identify_trending_terms(terms, platform)
        
        # Predict emerging trends
        emerging_trends = self._predict_emerging_trends(terms, platform)
        
        # Analyze trend alignment
        trend_alignment = self._analyze_trend_alignment(trending_found, platform)
        
        # Generate recommendations
        recommendations = self._generate_trend_recommendations(
            trending_found, emerging_trends, platform
        )
        
        # Update trend history
        self._update_trend_history(terms, platform, timestamp)
        
        return {
            'trending_terms_found': trending_found,
            'emerging_trends': emerging_trends,
            'trend_alignment_score': trend_alignment,
            'recommendations': recommendations,
            'trend_categories': self._categorize_trends(trending_found),
            'platform_optimization': self._optimize_for_platform_trends(
                transcript, trending_found, platform
            )
        }
        
    def _extract_terms(self, text: str) -> List[str]:
        """Extract potential trending terms from text"""
        # Extract single words
        words = re.findall(r'\b\w+\b', text.lower())
        
        # Extract bigrams and trigrams
        bigrams = [f"{words[i]} {words[i+1]}" for i in range(len(words)-1)]
        trigrams = [f"{words[i]} {words[i+1]} {words[i+2]}" for i in range(len(words)-2)]
        
        # Extract hashtags
        hashtags = [tag[1:] for tag in re.findall(r'#\w+', text)]
        
        # Combine all terms
        all_terms = words + bigrams + trigrams + hashtags
        
        # Filter out common words
        stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for'}
        filtered_terms = [term for term in all_terms if term not in stopwords]
        
        return filtered_terms
        
    def _identify_trending_terms(self, terms: List[str], platform: str) -> List[Dict[str, Any]]:
        """Identify which terms are currently trending"""
        trending_found = []
        
        # Check against known trending terms
        for term in set(terms):
            if term in self.trend_database:
                trend = self.trend_database[term]
                if platform in trend.platforms or platform == 'general':
                    trending_found.append({
                        'term': term,
                        'trend_score': trend.trend_score,
                        'growth_rate': trend.growth_rate,
                        'category': trend.category,
                        'days_trending': (datetime.now() - trend.peak_time).days,
                        'estimated_lifespan': trend.lifespan_days,
                        'related_terms': trend.related_terms
                    })
                    
        # Check for platform-specific indicators
        if platform in self.platform_trends:
            indicators = self.platform_trends[platform]['indicators']
            for term in terms:
                if any(indicator in term for indicator in indicators):
                    # Check if not already added
                    if not any(t['term'] == term for t in trending_found):
                        trending_found.append({
                            'term': term,
                            'trend_score': 0.6,  # Medium confidence
                            'growth_rate': 1.0,
                            'category': 'platform_specific',
                            'days_trending': 0,
                            'estimated_lifespan': 7,
                            'related_terms': []
                        })
                        
        return sorted(trending_found, key=lambda x: x['trend_score'], reverse=True)
        
    def _predict_emerging_trends(self, terms: List[str], platform: str) -> List[Dict[str, Any]]:
        """Predict which terms might become trends"""
        emerging = []
        
        # Count term frequencies
        term_counts = Counter(terms)
        
        # Analyze growth patterns in history
        for term, count in term_counts.most_common(20):
            if term in self.trend_history:
                history = list(self.trend_history[term])
                if len(history) >= 3:
                    # Calculate growth rate
                    recent_avg = np.mean([h['count'] for h in history[-3:]])
                    older_avg = np.mean([h['count'] for h in history[:-3]])
                    
                    if older_avg > 0:
                        growth_rate = recent_avg / older_avg
                        
                        if growth_rate > 1.5:  # 50% growth
                            # Use ML model for prediction
                            prediction = self._predict_trend_likelihood(term, growth_rate, platform)
                            
                            if prediction['will_trend'] > 0.6:
                                emerging.append({
                                    'term': term,
                                    'likelihood': prediction['will_trend'],
                                    'predicted_growth': prediction['growth_rate'],
                                    'predicted_lifespan': prediction['lifespan'],
                                    'best_platforms': prediction['platforms'],
                                    'current_count': count
                                })
                                
        return sorted(emerging, key=lambda x: x['likelihood'], reverse=True)[:5]
        
    def _predict_trend_likelihood(self, term: str, growth_rate: float, 
                                 platform: str) -> Dict[str, Any]:
        """Use ML model to predict trend likelihood"""
        # Convert to tensors (simplified)
        term_tensor = self._term_to_tensor(term)
        
        # Create temporal features
        temporal_features = torch.tensor([[
            growth_rate,
            len(term),
            1.0 if any(char.isdigit() for char in term) else 0.0,
            1.0 if '#' in term else 0.0,
            self.platform_trends.get(platform, {}).get('trend_velocity', 1.0)
        ]], dtype=torch.float32)
        
        # Pad temporal features
        temporal_features = temporal_features.repeat(1, 10, 1)  # Sequence length 10
        
        # Get predictions
        with torch.no_grad():
            will_trend, growth, lifespan, platforms = self.model(term_tensor, temporal_features)
            
        # Convert platform predictions to names
        platform_names = ['tiktok', 'youtube', 'instagram', 'twitter', 'linkedin']
        platform_scores = platforms[0].tolist()
        best_platforms = [name for name, score in zip(platform_names, platform_scores) if score > 0.5]
        
        return {
            'will_trend': will_trend.item(),
            'growth_rate': growth.item(),
            'lifespan': int(lifespan.item()),
            'platforms': best_platforms
        }
        
    def _term_to_tensor(self, term: str) -> torch.Tensor:
        """Convert term to tensor (simplified)"""
        words = term.split()[:10]  # Max 10 words
        indices = [hash(word) % 50000 for word in words]
        indices += [0] * (10 - len(indices))
        return torch.tensor([indices], dtype=torch.long)
        
    def _analyze_trend_alignment(self, trending_found: List[Dict[str, Any]], 
                               platform: str) -> float:
        """Analyze how well content aligns with current trends"""
        if not trending_found:
            return 0.0
            
        # Calculate alignment score
        total_score = 0.0
        weights = []
        
        for trend in trending_found:
            # Weight by trend score and freshness
            days_trending = trend['days_trending']
            lifespan = trend['estimated_lifespan']
            
            # Freshness factor (0-1, higher for newer trends)
            if lifespan > 0:
                freshness = 1 - (days_trending / lifespan)
                freshness = max(0, min(1, freshness))
            else:
                freshness = 0.5
                
            weight = trend['trend_score'] * freshness
            weights.append(weight)
            total_score += weight
            
        # Normalize by number of trends and platform velocity
        platform_velocity = self.platform_trends.get(platform, {}).get('trend_velocity', 1.0)
        alignment_score = (total_score / max(len(trending_found), 1)) * platform_velocity
        
        return min(100, alignment_score * 100)
        
    def _categorize_trends(self, trending_found: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Categorize found trends"""
        categories = defaultdict(list)
        
        for trend in trending_found:
            category = trend.get('category', 'uncategorized')
            categories[category].append(trend['term'])
            
        return dict(categories)
        
    def _optimize_for_platform_trends(self, transcript: str, 
                                    trending_found: List[Dict[str, Any]], 
                                    platform: str) -> Dict[str, Any]:
        """Optimize content for platform-specific trends"""
        optimization = {
            'current_trend_usage': len(trending_found),
            'suggested_additions': [],
            'timing_advice': '',
            'category_balance': {}
        }
        
        if platform not in self.platform_trends:
            return optimization
            
        platform_info = self.platform_trends[platform]
        
        # Check trend density
        word_count = len(transcript.split())
        trend_density = len(trending_found) / max(word_count / 100, 1)
        
        if trend_density < 1:
            optimization['suggested_additions'].append(
                "Add more trending terms to increase virality"
            )
        elif trend_density > 3:
            optimization['suggested_additions'].append(
                "Reduce trend density to avoid seeming forced"
            )
            
        # Check category balance
        categories = self._categorize_trends(trending_found)
        platform_categories = platform_info.get('categories', [])
        
        missing_categories = set(platform_categories) - set(categories.keys())
        if missing_categories:
            optimization['suggested_additions'].append(
                f"Consider adding {platform} trends from: {', '.join(missing_categories)}"
            )
            
        # Timing advice based on trend freshness
        avg_days_trending = np.mean([t['days_trending'] for t in trending_found]) if trending_found else 0
        avg_lifespan = np.mean([t['estimated_lifespan'] for t in trending_found]) if trending_found else 7
        
        if avg_days_trending / avg_lifespan > 0.7:
            optimization['timing_advice'] = "Some trends are aging - consider fresher alternatives"
        else:
            optimization['timing_advice'] = "Good timing - trends are still fresh"
            
        optimization['category_balance'] = dict(categories)
        
        return optimization
        
    def _generate_trend_recommendations(self, trending_found: List[Dict[str, Any]],
                                      emerging_trends: List[Dict[str, Any]],
                                      platform: str) -> List[str]:
        """Generate recommendations for trend optimization"""
        recommendations = []
        
        # Check if any trends found
        if not trending_found:
            recommendations.append("Add trending terms to increase discoverability")
            
        # Check trend freshness
        if trending_found:
            stale_trends = [t for t in trending_found 
                          if t['days_trending'] / t['estimated_lifespan'] > 0.8]
            if stale_trends:
                recommendations.append(
                    f"Replace aging trends: {', '.join([t['term'] for t in stale_trends[:3]])}"
                )
                
        # Suggest emerging trends
        if emerging_trends:
            top_emerging = emerging_trends[:3]
            recommendations.append(
                f"Consider emerging trends: {', '.join([t['term'] for t in top_emerging])}"
            )
            
        # Platform-specific recommendations
        if platform in self.platform_trends:
            platform_info = self.platform_trends[platform]
            if platform_info['trend_velocity'] > 1.5:
                recommendations.append(f"Act fast - trends move quickly on {platform}")
            if platform_info['trend_lifespan'] < 1.0:
                recommendations.append(f"Focus on very recent trends for {platform}")
                
        # Related terms
        if trending_found:
            all_related = []
            for trend in trending_found[:3]:
                all_related.extend(trend.get('related_terms', []))
            if all_related:
                recommendations.append(
                    f"Include related terms: {', '.join(set(all_related)[:3])}"
                )
                
        return recommendations
        
    def _update_trend_history(self, terms: List[str], platform: str, 
                            timestamp: datetime):
        """Update trend history for future predictions"""
        term_counts = Counter(terms)
        
        for term, count in term_counts.items():
            self.trend_history[term].append({
                'count': count,
                'platform': platform,
                'timestamp': timestamp
            })
            
    def get_trend_forecast(self, platform: str, days_ahead: int = 7) -> Dict[str, Any]:
        """Forecast upcoming trends for a platform"""
        logger.info(f"Generating trend forecast for {platform} ({days_ahead} days)")
        
        # Analyze current trends
        current_trends = []
        declining_trends = []
        
        for term, trend in self.trend_database.items():
            if platform in trend.platforms or platform == 'general':
                days_active = (datetime.now() - trend.peak_time).days
                remaining_life = trend.lifespan_days - days_active
                
                if remaining_life > days_ahead:
                    current_trends.append({
                        'term': term,
                        'remaining_days': remaining_life,
                        'current_strength': trend.trend_score * (remaining_life / trend.lifespan_days)
                    })
                elif remaining_life > 0:
                    declining_trends.append({
                        'term': term,
                        'days_left': remaining_life
                    })
                    
        # Predict emerging trends
        emerging_predictions = []
        for term, history in self.trend_history.items():
            if len(history) >= 5:
                recent_growth = self._calculate_growth_trend(list(history))
                if recent_growth > 1.3:  # 30% growth
                    prediction = self._predict_trend_likelihood(term, recent_growth, platform)
                    if prediction['will_trend'] > 0.7:
                        emerging_predictions.append({
                            'term': term,
                            'likelihood': prediction['will_trend'],
                            'expected_peak': days_ahead // 2
                        })
                        
        return {
            'continuing_trends': sorted(current_trends, 
                                      key=lambda x: x['current_strength'], 
                                      reverse=True),
            'declining_trends': declining_trends,
            'emerging_trends': sorted(emerging_predictions, 
                                    key=lambda x: x['likelihood'], 
                                    reverse=True)[:5],
            'platform': platform,
            'forecast_days': days_ahead,
            'confidence': 0.75  # Model confidence
        }
        
    def _calculate_growth_trend(self, history: List[Dict[str, Any]]) -> float:
        """Calculate growth trend from history"""
        if len(history) < 2:
            return 1.0
            
        counts = [h['count'] for h in history]
        # Simple linear regression slope
        x = np.arange(len(counts))
        slope = np.polyfit(x, counts, 1)[0]
        
        # Normalize by average
        avg_count = np.mean(counts)
        if avg_count > 0:
            return 1 + (slope / avg_count)
        return 1.0
"""
Auriel AI - Success Factor Identification Engine
Advanced analysis of what makes competitor content successful

Identifies and quantifies success factors including:
- Content characteristics that drive engagement
- Timing and posting strategies
- Visual and audio elements that perform
- Audience engagement tactics
- Platform-specific optimization patterns
- Viral content attributes and patterns
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import statistics
from collections import defaultdict, Counter
import hashlib
import re

# Machine learning dependencies
try:
    from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.cluster import KMeans
    from sklearn.decomposition import PCA
    from sklearn.metrics import r2_score, mean_squared_error
    from sklearn.model_selection import train_test_split
    import matplotlib.pyplot as plt
    import seaborn as sns
except ImportError as e:
    logging.warning(f"ML dependencies not available: {e}. Running in analysis mode.")

@dataclass
class SuccessFactor:
    """Represents an identified success factor"""
    factor_name: str
    factor_type: str  # content, timing, visual, audio, engagement, platform
    importance_score: float  # 0-1, higher is more important
    correlation_strength: float  # -1 to 1, correlation with performance
    frequency_in_successful_content: float  # 0-1, how often it appears in top content
    examples: List[str]
    optimization_suggestions: List[str]
    platform_relevance: Dict[str, float]  # platform-specific relevance scores
    confidence_level: float  # 0-1, confidence in this finding

@dataclass
class SuccessPattern:
    """Represents a pattern of success factors"""
    pattern_id: str
    pattern_name: str
    success_factors: List[SuccessFactor]
    average_performance: float
    content_examples: List[str]
    replication_difficulty: str  # easy, medium, hard
    competitive_advantage: float  # 0-1, how unique this pattern is
    roi_potential: str  # low, medium, high
    implementation_steps: List[str]

@dataclass
class CompetitorSuccessProfile:
    """Success profile for a specific competitor"""
    competitor_name: str
    overall_success_score: float
    key_success_factors: List[SuccessFactor]
    dominant_patterns: List[SuccessPattern]
    unique_advantages: List[str]
    replicable_strategies: List[str]
    competitive_moats: List[str]
    weakness_opportunities: List[str]
    success_consistency: float
    growth_indicators: Dict[str, Any]

class SuccessFactorAnalyzer:
    """Advanced success factor identification and analysis system"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.logger = self._setup_logging()
        self.success_database = []
        self.success_models = {}
        self.factor_definitions = self._define_success_factors()
        
        # Performance thresholds
        self.performance_thresholds = {
            'high_success': 0.75,
            'moderate_success': 0.50,
            'low_success': 0.25,
            'viral_threshold': 0.90
        }
        
        # Initialize ML models
        self._initialize_ml_models()
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger('SuccessFactorAnalyzer')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _initialize_ml_models(self):
        """Initialize machine learning models for success prediction"""
        try:
            self.performance_predictor = RandomForestRegressor(
                n_estimators=100,
                random_state=42,
                max_depth=10
            )
            
            self.factor_importance_model = GradientBoostingRegressor(
                n_estimators=150,
                learning_rate=0.1,
                random_state=42
            )
            
            self.content_clusterer = KMeans(n_clusters=10, random_state=42)
            self.text_vectorizer = TfidfVectorizer(
                max_features=500,
                stop_words='english',
                ngram_range=(1, 2)
            )
            
            self.models_available = True
            self.logger.info("ML models initialized successfully")
            
        except Exception as e:
            self.logger.warning(f"ML models not available: {e}. Using statistical analysis.")
            self.models_available = False
    
    def _define_success_factors(self) -> Dict[str, Dict[str, Any]]:
        """Define comprehensive success factor categories and attributes"""
        
        return {
            'content_factors': {
                'caption_length': {'range': (50, 500), 'optimal': (100, 200), 'weight': 0.3},
                'hashtag_count': {'range': (3, 30), 'optimal': (8, 15), 'weight': 0.4},
                'emoji_usage': {'range': (0, 20), 'optimal': (2, 8), 'weight': 0.2},
                'call_to_action': {'binary': True, 'weight': 0.5},
                'question_usage': {'binary': True, 'weight': 0.4},
                'trending_topics': {'binary': True, 'weight': 0.6},
                'user_mentions': {'range': (0, 10), 'optimal': (1, 3), 'weight': 0.3},
                'content_freshness': {'range': (0, 24), 'optimal': (0, 4), 'weight': 0.3}  # hours since posting
            },
            'timing_factors': {
                'posting_hour': {'range': (0, 23), 'optimal': [11, 15, 19], 'weight': 0.4},
                'posting_day': {'range': (0, 6), 'optimal': [1, 2, 4, 6], 'weight': 0.3},  # Monday=0
                'posting_frequency': {'range': (1, 21), 'optimal': (3, 7), 'weight': 0.5},  # posts per week
                'consistency': {'range': (0, 1), 'optimal': (0.7, 1.0), 'weight': 0.6},
                'trend_timing': {'categories': ['early', 'peak', 'late'], 'optimal': 'early', 'weight': 0.7},
                'seasonal_relevance': {'binary': True, 'weight': 0.3}
            },
            'visual_factors': {
                'face_prominence': {'range': (0, 1), 'optimal': (0.3, 0.8), 'weight': 0.5},
                'color_vibrancy': {'range': (0, 1), 'optimal': (0.6, 0.9), 'weight': 0.4},
                'text_overlay': {'binary': True, 'weight': 0.6},
                'brand_consistency': {'range': (0, 1), 'optimal': (0.8, 1.0), 'weight': 0.5},
                'visual_complexity': {'categories': ['simple', 'moderate', 'complex'], 'optimal': 'moderate', 'weight': 0.3},
                'thumbnail_quality': {'range': (0, 1), 'optimal': (0.7, 1.0), 'weight': 0.7},
                'aspect_ratio_optimization': {'binary': True, 'weight': 0.4}
            },
            'audio_factors': {
                'trending_audio': {'binary': True, 'weight': 0.8},
                'original_audio': {'binary': True, 'weight': 0.3},
                'audio_quality': {'range': (0, 1), 'optimal': (0.7, 1.0), 'weight': 0.5},
                'music_genre_match': {'binary': True, 'weight': 0.4},
                'speech_clarity': {'range': (0, 1), 'optimal': (0.8, 1.0), 'weight': 0.6},
                'background_music_level': {'range': (0, 1), 'optimal': (0.2, 0.4), 'weight': 0.3}
            },
            'engagement_factors': {
                'early_engagement_velocity': {'range': (0, 1000), 'optimal': (100, 500), 'weight': 0.8},
                'comment_sentiment': {'range': (-1, 1), 'optimal': (0.3, 1.0), 'weight': 0.6},
                'share_likelihood': {'range': (0, 1), 'optimal': (0.1, 0.5), 'weight': 0.7},
                'user_retention': {'range': (0, 1), 'optimal': (0.6, 1.0), 'weight': 0.8},
                'repeat_viewers': {'range': (0, 1), 'optimal': (0.2, 0.6), 'weight': 0.5},
                'cross_platform_sharing': {'binary': True, 'weight': 0.6}
            },
            'platform_factors': {
                'algorithm_alignment': {'range': (0, 1), 'optimal': (0.8, 1.0), 'weight': 0.9},
                'format_optimization': {'binary': True, 'weight': 0.7},
                'feature_utilization': {'range': (0, 1), 'optimal': (0.6, 1.0), 'weight': 0.6},
                'community_engagement': {'range': (0, 1), 'optimal': (0.5, 1.0), 'weight': 0.5},
                'platform_native_behavior': {'binary': True, 'weight': 0.8}
            }
        }
    
    async def analyze_success_factors(
        self, 
        content_data: List[Dict], 
        competitor_name: str,
        min_performance_threshold: float = 0.5
    ) -> CompetitorSuccessProfile:
        """
        Analyze success factors for a competitor's content
        
        Args:
            content_data: List of content data with performance metrics
            competitor_name: Name of the competitor
            min_performance_threshold: Minimum performance score to consider content successful
            
        Returns:
            CompetitorSuccessProfile with identified success factors
        """
        
        self.logger.info(f"Analyzing success factors for {competitor_name}")
        
        try:
            # Filter and categorize content by performance
            successful_content = [
                item for item in content_data 
                if item.get('performance_score', 0) >= min_performance_threshold
            ]
            
            if not successful_content:
                self.logger.warning(f"No content above threshold {min_performance_threshold} for {competitor_name}")
                return self._create_empty_profile(competitor_name)
            
            # Extract and analyze features
            feature_analysis = await self._extract_content_features(content_data)
            
            # Identify key success factors
            success_factors = await self._identify_success_factors(
                successful_content, feature_analysis
            )
            
            # Discover success patterns
            success_patterns = await self._discover_success_patterns(
                successful_content, success_factors
            )
            
            # Analyze competitive advantages
            competitive_analysis = await self._analyze_competitive_advantages(
                success_factors, success_patterns
            )
            
            # Calculate overall success metrics
            overall_score = await self._calculate_overall_success_score(content_data)
            consistency_score = await self._calculate_success_consistency(content_data)
            growth_indicators = await self._analyze_growth_indicators(content_data)
            
            # Generate strategic recommendations
            strategic_recommendations = await self._generate_strategic_recommendations(
                success_factors, success_patterns, competitive_analysis
            )
            
            # Create comprehensive profile
            profile = CompetitorSuccessProfile(
                competitor_name=competitor_name,
                overall_success_score=overall_score,
                key_success_factors=success_factors[:10],  # Top 10
                dominant_patterns=success_patterns[:5],  # Top 5 patterns
                unique_advantages=competitive_analysis['unique_advantages'],
                replicable_strategies=strategic_recommendations['replicable'],
                competitive_moats=competitive_analysis['moats'],
                weakness_opportunities=competitive_analysis['weakness_opportunities'],
                success_consistency=consistency_score,
                growth_indicators=growth_indicators
            )
            
            self.logger.info(f"Success analysis completed for {competitor_name}: {len(success_factors)} factors identified")
            return profile
            
        except Exception as e:
            self.logger.error(f"Error in success factor analysis: {e}")
            raise
    
    async def _extract_content_features(self, content_data: List[Dict]) -> Dict[str, Any]:
        """Extract quantifiable features from content data"""
        
        features = {
            'content_features': {},
            'timing_features': {},
            'visual_features': {},
            'audio_features': {},
            'engagement_features': {},
            'platform_features': {}
        }
        
        for item in content_data:
            content_id = item.get('content_id', str(hash(str(item))))
            
            # Content features
            caption = item.get('caption', '')
            hashtags = item.get('hashtags', [])
            
            features['content_features'][content_id] = {
                'caption_length': len(caption),
                'hashtag_count': len(hashtags),
                'emoji_count': len(re.findall(r'[😀-🿿]', caption)),
                'has_cta': any(word in caption.lower() for word in ['comment', 'like', 'share', 'follow']),
                'has_question': '?' in caption,
                'user_mentions': len(re.findall(r'@\w+', caption)),
                'exclamation_count': caption.count('!')
            }
            
            # Timing features
            timestamp = item.get('timestamp')
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    features['timing_features'][content_id] = {
                        'posting_hour': dt.hour,
                        'posting_day': dt.weekday(),
                        'is_weekend': dt.weekday() >= 5,
                        'is_prime_time': 17 <= dt.hour <= 21
                    }
                except:
                    pass
            
            # Visual features (from provided data or mock)
            visual_elements = item.get('visual_elements', {})
            features['visual_features'][content_id] = {
                'has_text_overlay': visual_elements.get('text_overlay', False),
                'face_count': visual_elements.get('face_count', 0),
                'color_count': len(visual_elements.get('dominant_colors', [])),
                'scene_complexity': 1 if visual_elements.get('visual_complexity') == 'high' else 0
            }
            
            # Audio features (from provided data or mock)
            audio_elements = item.get('audio_elements', {})
            features['audio_features'][content_id] = {
                'has_music': audio_elements.get('has_music', False),
                'trending_sound': audio_elements.get('trending_sound', False),
                'original_audio': audio_elements.get('original_audio', True),
                'audio_quality_high': audio_elements.get('audio_quality') == 'high'
            }
            
            # Engagement features
            metrics = item.get('engagement_metrics', {})
            views = max(metrics.get('views', 1), 1)  # Avoid division by zero
            
            features['engagement_features'][content_id] = {
                'like_rate': metrics.get('likes', 0) / views,
                'comment_rate': metrics.get('comments', 0) / views,
                'share_rate': metrics.get('shares', 0) / views,
                'engagement_rate': (metrics.get('likes', 0) + metrics.get('comments', 0) + metrics.get('shares', 0)) / views,
                'performance_score': item.get('performance_score', 0)
            }
            
            # Platform features
            platform = item.get('platform', '').lower()
            content_type = item.get('content_type', '')
            
            features['platform_features'][content_id] = {
                'is_tiktok': platform == 'tiktok',
                'is_instagram': platform == 'instagram',
                'is_youtube': platform == 'youtube',
                'is_video': content_type == 'video',
                'is_image': content_type == 'image',
                'optimal_duration': self._check_optimal_duration(item.get('duration'), platform)
            }
        
        return features
    
    def _check_optimal_duration(self, duration: Optional[float], platform: str) -> bool:
        """Check if content duration is optimal for platform"""
        if not duration:
            return False
        
        optimal_ranges = {
            'tiktok': (15, 60),
            'instagram': (15, 90),
            'youtube': (60, 600),
            'twitter': (15, 45)
        }
        
        if platform in optimal_ranges:
            min_dur, max_dur = optimal_ranges[platform]
            return min_dur <= duration <= max_dur
        
        return True  # Assume optimal if platform not recognized
    
    async def _identify_success_factors(
        self, 
        successful_content: List[Dict], 
        feature_analysis: Dict[str, Any]
    ) -> List[SuccessFactor]:
        """Identify key success factors from successful content"""
        
        success_factors = []
        
        # Analyze each factor category
        for category, factors in self.factor_definitions.items():
            category_features = feature_analysis.get(category, {})
            
            for factor_name, factor_config in factors.items():
                factor = await self._analyze_individual_factor(
                    factor_name,
                    factor_config,
                    category_features,
                    successful_content,
                    category.replace('_factors', '')
                )
                
                if factor and factor.importance_score > 0.3:  # Only include significant factors
                    success_factors.append(factor)
        
        # Sort by importance score
        success_factors.sort(key=lambda x: x.importance_score, reverse=True)
        
        return success_factors
    
    async def _analyze_individual_factor(
        self,
        factor_name: str,
        factor_config: Dict[str, Any],
        category_features: Dict[str, Dict[str, Any]],
        successful_content: List[Dict],
        factor_type: str
    ) -> Optional[SuccessFactor]:
        """Analyze individual success factor"""
        
        try:
            # Extract factor values from successful content
            factor_values = []
            performance_scores = []
            
            for item in successful_content:
                content_id = item.get('content_id', str(hash(str(item))))
                
                if content_id in category_features:
                    feature_data = category_features[content_id]
                    
                    if factor_name in feature_data:
                        factor_values.append(feature_data[factor_name])
                        performance_scores.append(item.get('performance_score', 0))
            
            if not factor_values:
                return None
            
            # Calculate statistics
            if isinstance(factor_values[0], bool):
                # Binary factor analysis
                success_rate_true = statistics.mean([
                    perf for val, perf in zip(factor_values, performance_scores) if val
                ]) if any(factor_values) else 0
                
                success_rate_false = statistics.mean([
                    perf for val, perf in zip(factor_values, performance_scores) if not val
                ]) if not all(factor_values) else 0
                
                importance_score = abs(success_rate_true - success_rate_false)
                correlation = 1.0 if success_rate_true > success_rate_false else -1.0
                frequency = sum(factor_values) / len(factor_values)
                
            else:
                # Numerical factor analysis
                if len(set(factor_values)) <= 1:
                    return None
                
                # Calculate correlation with performance
                try:
                    correlation = np.corrcoef(factor_values, performance_scores)[0, 1]
                    if np.isnan(correlation):
                        correlation = 0.0
                except:
                    correlation = 0.0
                
                importance_score = abs(correlation)
                frequency = self._calculate_frequency_in_optimal_range(factor_values, factor_config)
            
            # Generate examples and suggestions
            examples = await self._generate_factor_examples(factor_name, factor_values, successful_content)
            suggestions = await self._generate_optimization_suggestions(factor_name, factor_config, correlation)
            
            # Calculate platform relevance
            platform_relevance = await self._calculate_platform_relevance(
                factor_name, successful_content, factor_values
            )
            
            # Confidence level based on sample size and consistency
            confidence = min(len(factor_values) / 20, 1.0) * (1 - np.std(performance_scores) / max(np.mean(performance_scores), 0.1))
            
            return SuccessFactor(
                factor_name=factor_name,
                factor_type=factor_type,
                importance_score=importance_score,
                correlation_strength=correlation,
                frequency_in_successful_content=frequency,
                examples=examples,
                optimization_suggestions=suggestions,
                platform_relevance=platform_relevance,
                confidence_level=max(0, min(confidence, 1.0))
            )
            
        except Exception as e:
            self.logger.warning(f"Error analyzing factor {factor_name}: {e}")
            return None
    
    def _calculate_frequency_in_optimal_range(
        self, 
        values: List[float], 
        factor_config: Dict[str, Any]
    ) -> float:
        """Calculate frequency of values in optimal range"""
        
        if 'optimal' not in factor_config:
            return 0.5  # Default neutral frequency
        
        optimal = factor_config['optimal']
        
        if isinstance(optimal, (list, tuple)) and len(optimal) == 2:
            # Range
            min_val, max_val = optimal
            in_range_count = sum(1 for val in values if min_val <= val <= max_val)
            return in_range_count / len(values)
        
        elif isinstance(optimal, list):
            # List of optimal values
            in_optimal_count = sum(1 for val in values if val in optimal)
            return in_optimal_count / len(values)
        
        else:
            # Single optimal value
            near_optimal_count = sum(1 for val in values if abs(val - optimal) <= 0.1 * optimal)
            return near_optimal_count / len(values)
    
    async def _generate_factor_examples(
        self, 
        factor_name: str, 
        factor_values: List[Any], 
        successful_content: List[Dict]
    ) -> List[str]:
        """Generate examples of successful factor usage"""
        
        examples = []
        
        # Find top performers with this factor
        factor_performance_pairs = list(zip(factor_values, successful_content))
        factor_performance_pairs.sort(key=lambda x: x[1].get('performance_score', 0), reverse=True)
        
        top_examples = factor_performance_pairs[:3]
        
        for factor_val, content in top_examples:
            caption = content.get('caption', '')[:100] + '...' if len(content.get('caption', '')) > 100 else content.get('caption', '')
            performance = content.get('performance_score', 0)
            
            examples.append(f"{factor_name}={factor_val}, Performance: {performance:.2f}, Caption: '{caption}'")
        
        return examples
    
    async def _generate_optimization_suggestions(
        self, 
        factor_name: str, 
        factor_config: Dict[str, Any], 
        correlation: float
    ) -> List[str]:
        """Generate optimization suggestions for factor"""
        
        suggestions = []
        
        if abs(correlation) < 0.2:
            suggestions.append(f"{factor_name} has low impact - consider other factors")
            return suggestions
        
        if correlation > 0:
            # Positive correlation - increase this factor
            if 'optimal' in factor_config:
                optimal = factor_config['optimal']
                if isinstance(optimal, (list, tuple)) and len(optimal) == 2:
                    suggestions.append(f"Aim for {factor_name} in range {optimal[0]}-{optimal[1]}")
                elif isinstance(optimal, list):
                    suggestions.append(f"Use {factor_name} values: {', '.join(map(str, optimal))}")
                else:
                    suggestions.append(f"Target {factor_name} around {optimal}")
            else:
                suggestions.append(f"Increase {factor_name} - shows positive correlation with success")
        else:
            # Negative correlation - decrease this factor
            suggestions.append(f"Reduce {factor_name} - shows negative correlation with success")
        
        # Factor-specific suggestions
        factor_suggestions = {
            'caption_length': ['Use concise, impactful captions', 'Front-load important information'],
            'hashtag_count': ['Focus on relevant, targeted hashtags', 'Mix popular and niche hashtags'],
            'posting_hour': ['Test different posting times for your audience', 'Consider time zone of target audience'],
            'face_prominence': ['Show clear, expressive faces', 'Use close-up shots for emotional connection'],
            'trending_audio': ['Use currently trending sounds', 'Put your own spin on popular audio'],
            'early_engagement_velocity': ['Engage with comments quickly', 'Promote content in first hour']
        }
        
        if factor_name in factor_suggestions:
            suggestions.extend(factor_suggestions[factor_name])
        
        return suggestions
    
    async def _calculate_platform_relevance(
        self, 
        factor_name: str, 
        successful_content: List[Dict], 
        factor_values: List[Any]
    ) -> Dict[str, float]:
        """Calculate platform-specific relevance of factor"""
        
        platform_performance = defaultdict(list)
        
        for content, factor_val in zip(successful_content, factor_values):
            platform = content.get('platform', '').lower()
            performance = content.get('performance_score', 0)
            platform_performance[platform].append(performance)
        
        platform_relevance = {}
        
        for platform, performances in platform_performance.items():
            if len(performances) >= 3:  # Minimum sample size
                avg_performance = statistics.mean(performances)
                platform_relevance[platform] = min(avg_performance, 1.0)
            else:
                platform_relevance[platform] = 0.5  # Default neutral relevance
        
        return platform_relevance
    
    async def _discover_success_patterns(
        self, 
        successful_content: List[Dict], 
        success_factors: List[SuccessFactor]
    ) -> List[SuccessPattern]:
        """Discover patterns in successful content"""
        
        patterns = []
        
        # Group content by performance tiers
        performance_tiers = {
            'viral': [c for c in successful_content if c.get('performance_score', 0) >= self.performance_thresholds['viral_threshold']],
            'high_performing': [c for c in successful_content if self.performance_thresholds['high_success'] <= c.get('performance_score', 0) < self.performance_thresholds['viral_threshold']],
            'moderate': [c for c in successful_content if self.performance_thresholds['moderate_success'] <= c.get('performance_score', 0) < self.performance_thresholds['high_success']]
        }
        
        for tier_name, tier_content in performance_tiers.items():
            if len(tier_content) >= 3:  # Minimum for pattern analysis
                pattern = await self._analyze_content_pattern(
                    tier_name, tier_content, success_factors
                )
                if pattern:
                    patterns.append(pattern)
        
        # Identify cross-platform patterns
        cross_platform_pattern = await self._identify_cross_platform_patterns(
            successful_content, success_factors
        )
        if cross_platform_pattern:
            patterns.append(cross_platform_pattern)
        
        # Identify temporal patterns
        temporal_pattern = await self._identify_temporal_patterns(
            successful_content, success_factors
        )
        if temporal_pattern:
            patterns.append(temporal_pattern)
        
        return patterns
    
    async def _analyze_content_pattern(
        self, 
        pattern_name: str, 
        content_group: List[Dict], 
        success_factors: List[SuccessFactor]
    ) -> Optional[SuccessPattern]:
        """Analyze a specific content pattern"""
        
        try:
            # Find dominant success factors in this pattern
            pattern_factors = []
            avg_performance = statistics.mean([c.get('performance_score', 0) for c in content_group])
            
            # Analyze which success factors are most prominent in this pattern
            for factor in success_factors[:10]:  # Top 10 factors
                factor_relevance = await self._calculate_factor_relevance_in_pattern(
                    factor, content_group
                )
                
                if factor_relevance > 0.6:
                    pattern_factors.append(factor)
            
            if not pattern_factors:
                return None
            
            # Generate examples
            content_examples = []
            for content in content_group[:3]:
                caption = content.get('caption', '')[:80] + '...' if len(content.get('caption', '')) > 80 else content.get('caption', '')
                content_examples.append(caption)
            
            # Assess replication difficulty
            difficulty = await self._assess_replication_difficulty(pattern_factors)
            
            # Calculate competitive advantage
            advantage_score = await self._calculate_competitive_advantage(pattern_factors)
            
            # Generate implementation steps
            implementation_steps = await self._generate_implementation_steps(pattern_factors)
            
            # Assess ROI potential
            roi_potential = await self._assess_roi_potential(avg_performance, pattern_factors)
            
            pattern_id = hashlib.md5(f"{pattern_name}_{len(pattern_factors)}".encode()).hexdigest()[:8]
            
            return SuccessPattern(
                pattern_id=pattern_id,
                pattern_name=f"{pattern_name.title()} Content Pattern",
                success_factors=pattern_factors,
                average_performance=avg_performance,
                content_examples=content_examples,
                replication_difficulty=difficulty,
                competitive_advantage=advantage_score,
                roi_potential=roi_potential,
                implementation_steps=implementation_steps
            )
            
        except Exception as e:
            self.logger.warning(f"Error analyzing pattern {pattern_name}: {e}")
            return None
    
    async def _calculate_factor_relevance_in_pattern(
        self, 
        factor: SuccessFactor, 
        content_group: List[Dict]
    ) -> float:
        """Calculate how relevant a factor is in a specific content pattern"""
        
        # This is a simplified relevance calculation
        # In production, this would involve more sophisticated analysis
        
        base_relevance = factor.importance_score * factor.confidence_level
        
        # Boost relevance if factor appears frequently in this pattern
        pattern_frequency = factor.frequency_in_successful_content
        
        # Consider platform relevance
        platforms_in_group = [c.get('platform', '').lower() for c in content_group]
        platform_boost = 0
        
        for platform in set(platforms_in_group):
            if platform in factor.platform_relevance:
                platform_boost += factor.platform_relevance[platform]
        
        platform_boost = platform_boost / len(set(platforms_in_group)) if platforms_in_group else 0
        
        relevance = (base_relevance + pattern_frequency + platform_boost) / 3
        return min(relevance, 1.0)
    
    async def _assess_replication_difficulty(self, factors: List[SuccessFactor]) -> str:
        """Assess how difficult it would be to replicate this pattern"""
        
        difficulty_scores = []
        
        for factor in factors:
            # Factors with high importance and low correlation are harder to replicate
            if factor.factor_type in ['timing', 'platform']:
                difficulty_scores.append(0.3)  # Generally easy to replicate
            elif factor.factor_type in ['content', 'engagement']:
                difficulty_scores.append(0.6)  # Medium difficulty
            else:  # visual, audio
                difficulty_scores.append(0.8)  # Harder to replicate
        
        avg_difficulty = statistics.mean(difficulty_scores) if difficulty_scores else 0.5
        
        if avg_difficulty >= 0.7:
            return 'hard'
        elif avg_difficulty >= 0.4:
            return 'medium'
        else:
            return 'easy'
    
    async def _calculate_competitive_advantage(self, factors: List[SuccessFactor]) -> float:
        """Calculate competitive advantage of this pattern"""
        
        # Higher advantage for patterns with:
        # 1. High-importance factors
        # 2. Unique factor combinations
        # 3. High confidence factors
        
        importance_sum = sum(f.importance_score for f in factors)
        confidence_avg = statistics.mean([f.confidence_level for f in factors]) if factors else 0
        
        # Uniqueness bonus for rare factor combinations
        uniqueness_bonus = 0.2 if len(factors) >= 5 else 0
        
        advantage = (importance_sum / len(factors) + confidence_avg + uniqueness_bonus) / 3 if factors else 0
        return min(advantage, 1.0)
    
    async def _generate_implementation_steps(self, factors: List[SuccessFactor]) -> List[str]:
        """Generate step-by-step implementation guide"""
        
        steps = []
        
        # Group factors by type for organized implementation
        factor_groups = defaultdict(list)
        for factor in factors:
            factor_groups[factor.factor_type].append(factor)
        
        step_order = ['content', 'timing', 'visual', 'audio', 'engagement', 'platform']
        
        for factor_type in step_order:
            if factor_type in factor_groups:
                type_factors = factor_groups[factor_type]
                
                if factor_type == 'content':
                    steps.append("Content Strategy: " + "; ".join([
                        f"Optimize {f.factor_name}" for f in type_factors[:3]
                    ]))
                elif factor_type == 'timing':
                    steps.append("Timing Optimization: " + "; ".join([
                        f"Focus on {f.factor_name}" for f in type_factors[:2]
                    ]))
                elif factor_type == 'visual':
                    steps.append("Visual Enhancement: " + "; ".join([
                        f"Improve {f.factor_name}" for f in type_factors[:3]
                    ]))
                elif factor_type == 'audio':
                    steps.append("Audio Strategy: " + "; ".join([
                        f"Enhance {f.factor_name}" for f in type_factors[:2]
                    ]))
                elif factor_type == 'engagement':
                    steps.append("Engagement Tactics: " + "; ".join([
                        f"Boost {f.factor_name}" for f in type_factors[:2]
                    ]))
                elif factor_type == 'platform':
                    steps.append("Platform Optimization: " + "; ".join([
                        f"Align with {f.factor_name}" for f in type_factors[:2]
                    ]))
        
        # Add monitoring step
        steps.append("Monitor performance and iterate based on results")
        
        return steps[:8]  # Limit to 8 steps for practicality
    
    async def _assess_roi_potential(self, avg_performance: float, factors: List[SuccessFactor]) -> str:
        """Assess ROI potential of implementing this pattern"""
        
        # ROI based on performance potential and implementation difficulty
        performance_score = avg_performance
        
        # Factor in implementation complexity
        complexity_factors = len([f for f in factors if f.factor_type in ['visual', 'audio']])
        complexity_penalty = complexity_factors * 0.1
        
        roi_score = performance_score - complexity_penalty
        
        if roi_score >= 0.7:
            return 'high'
        elif roi_score >= 0.4:
            return 'medium'
        else:
            return 'low'
    
    async def _identify_cross_platform_patterns(
        self, 
        successful_content: List[Dict], 
        success_factors: List[SuccessFactor]
    ) -> Optional[SuccessPattern]:
        """Identify patterns that work across multiple platforms"""
        
        # Group content by platform
        platform_content = defaultdict(list)
        for content in successful_content:
            platform = content.get('platform', '').lower()
            platform_content[platform].append(content)
        
        # Find factors that work well across platforms
        cross_platform_factors = []
        
        for factor in success_factors:
            platform_scores = list(factor.platform_relevance.values())
            
            if len(platform_scores) >= 2 and statistics.mean(platform_scores) > 0.6:
                cross_platform_factors.append(factor)
        
        if len(cross_platform_factors) < 3:
            return None
        
        # Calculate average performance across platforms
        all_performances = [c.get('performance_score', 0) for c in successful_content]
        avg_performance = statistics.mean(all_performances)
        
        return SuccessPattern(
            pattern_id='cross_platform',
            pattern_name='Cross-Platform Success Pattern',
            success_factors=cross_platform_factors[:5],
            average_performance=avg_performance,
            content_examples=["Universal content strategies that work across platforms"],
            replication_difficulty='medium',
            competitive_advantage=0.8,  # High advantage for cross-platform success
            roi_potential='high',
            implementation_steps=[
                "Focus on platform-agnostic content elements",
                "Adapt format while maintaining core success factors",
                "Test across multiple platforms simultaneously",
                "Optimize posting times for each platform",
                "Maintain consistent brand voice across platforms"
            ]
        )
    
    async def _identify_temporal_patterns(
        self, 
        successful_content: List[Dict], 
        success_factors: List[SuccessFactor]
    ) -> Optional[SuccessPattern]:
        """Identify time-based success patterns"""
        
        # Analyze timing-related factors
        timing_factors = [f for f in success_factors if f.factor_type == 'timing']
        
        if not timing_factors:
            return None
        
        # Group content by time periods
        time_performance = defaultdict(list)
        
        for content in successful_content:
            timestamp = content.get('timestamp')
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    hour_period = 'morning' if 6 <= dt.hour < 12 else 'afternoon' if 12 <= dt.hour < 18 else 'evening' if 18 <= dt.hour < 24 else 'night'
                    time_performance[hour_period].append(content.get('performance_score', 0))
                except:
                    continue
        
        if not time_performance:
            return None
        
        # Find optimal time period
        best_period = max(time_performance.keys(), 
                         key=lambda period: statistics.mean(time_performance[period]))
        
        avg_performance = statistics.mean(time_performance[best_period])
        
        return SuccessPattern(
            pattern_id='temporal',
            pattern_name=f'Optimal {best_period.title()} Posting Pattern',
            success_factors=timing_factors,
            average_performance=avg_performance,
            content_examples=[f"Content posted during {best_period} hours"],
            replication_difficulty='easy',
            competitive_advantage=0.6,
            roi_potential='medium',
            implementation_steps=[
                f"Schedule content for {best_period} posting",
                "Analyze audience activity patterns",
                "Test different time slots within optimal period",
                "Consider time zone differences for target audience",
                "Monitor performance by posting time"
            ]
        )
    
    def _create_empty_profile(self, competitor_name: str) -> CompetitorSuccessProfile:
        """Create empty profile when no successful content found"""
        
        return CompetitorSuccessProfile(
            competitor_name=competitor_name,
            overall_success_score=0.0,
            key_success_factors=[],
            dominant_patterns=[],
            unique_advantages=[],
            replicable_strategies=[],
            competitive_moats=[],
            weakness_opportunities=["Low overall content performance", "Opportunity for significant improvement"],
            success_consistency=0.0,
            growth_indicators={'status': 'struggling', 'opportunities': 'high'}
        )
    
    async def _analyze_competitive_advantages(
        self, 
        success_factors: List[SuccessFactor], 
        success_patterns: List[SuccessPattern]
    ) -> Dict[str, List[str]]:
        """Analyze competitive advantages and opportunities"""
        
        analysis = {
            'unique_advantages': [],
            'moats': [],
            'weakness_opportunities': []
        }
        
        # Unique advantages from high-importance factors
        for factor in success_factors[:5]:
            if factor.importance_score > 0.8 and factor.confidence_level > 0.7:
                analysis['unique_advantages'].append(
                    f"Strong {factor.factor_name} optimization ({factor.importance_score:.1%} importance)"
                )
        
        # Competitive moats from hard-to-replicate patterns
        for pattern in success_patterns:
            if pattern.replication_difficulty == 'hard' and pattern.competitive_advantage > 0.7:
                analysis['moats'].append(f"{pattern.pattern_name} - difficult to replicate")
        
        # Weakness opportunities from low-performing factors
        weak_factors = [f for f in success_factors if f.importance_score < 0.4 and f.correlation_strength < 0.3]
        for factor in weak_factors[:3]:
            analysis['weakness_opportunities'].append(f"Underutilized {factor.factor_name}")
        
        return analysis
    
    async def _calculate_overall_success_score(self, content_data: List[Dict]) -> float:
        """Calculate overall success score for competitor"""
        
        if not content_data:
            return 0.0
        
        performance_scores = [item.get('performance_score', 0) for item in content_data]
        
        # Weighted average favoring recent high performance
        recent_weight = 0.7
        overall_weight = 0.3
        
        # Sort by timestamp (most recent first)
        sorted_content = sorted(
            content_data,
            key=lambda x: x.get('timestamp', ''),
            reverse=True
        )
        
        recent_scores = [item.get('performance_score', 0) for item in sorted_content[:10]]  # Last 10 pieces
        
        recent_avg = statistics.mean(recent_scores) if recent_scores else 0
        overall_avg = statistics.mean(performance_scores)
        
        return recent_weight * recent_avg + overall_weight * overall_avg
    
    async def _calculate_success_consistency(self, content_data: List[Dict]) -> float:
        """Calculate consistency of success"""
        
        if not content_data:
            return 0.0
        
        performance_scores = [item.get('performance_score', 0) for item in content_data]
        
        if len(performance_scores) <= 1:
            return 0.0
        
        # Higher consistency = lower standard deviation relative to mean
        mean_performance = statistics.mean(performance_scores)
        std_performance = statistics.stdev(performance_scores)
        
        if mean_performance == 0:
            return 0.0
        
        consistency = 1 - (std_performance / mean_performance)
        return max(0, min(consistency, 1))
    
    async def _analyze_growth_indicators(self, content_data: List[Dict]) -> Dict[str, Any]:
        """Analyze growth and trend indicators"""
        
        indicators = {
            'trend': 'stable',
            'growth_rate': 0.0,
            'momentum': 'neutral',
            'recent_performance': 0.0
        }
        
        if len(content_data) < 3:
            return indicators
        
        # Sort by timestamp
        sorted_content = sorted(
            [c for c in content_data if c.get('timestamp')],
            key=lambda x: x.get('timestamp', '')
        )
        
        if len(sorted_content) < 3:
            return indicators
        
        # Calculate performance trend
        recent_third = len(sorted_content) // 3
        recent_performance = statistics.mean([
            c.get('performance_score', 0) for c in sorted_content[-recent_third:]
        ])
        
        early_performance = statistics.mean([
            c.get('performance_score', 0) for c in sorted_content[:recent_third]
        ])
        
        growth_rate = (recent_performance - early_performance) / max(early_performance, 0.1)
        
        indicators.update({
            'growth_rate': growth_rate,
            'recent_performance': recent_performance,
            'trend': 'growing' if growth_rate > 0.1 else 'declining' if growth_rate < -0.1 else 'stable',
            'momentum': 'strong' if abs(growth_rate) > 0.3 else 'weak' if abs(growth_rate) < 0.1 else 'moderate'
        })
        
        return indicators
    
    async def _generate_strategic_recommendations(
        self, 
        success_factors: List[SuccessFactor], 
        success_patterns: List[SuccessPattern],
        competitive_analysis: Dict[str, List[str]]
    ) -> Dict[str, List[str]]:
        """Generate strategic recommendations"""
        
        recommendations = {
            'replicable': [],
            'innovative': [],
            'defensive': []
        }
        
        # Replicable strategies from easy patterns
        for pattern in success_patterns:
            if pattern.replication_difficulty == 'easy' and pattern.roi_potential in ['medium', 'high']:
                recommendations['replicable'].append(
                    f"Replicate {pattern.pattern_name}: {pattern.implementation_steps[0]}"
                )
        
        # Innovative strategies from high-value factors
        high_value_factors = [f for f in success_factors[:5] if f.importance_score > 0.7]
        for factor in high_value_factors:
            recommendations['innovative'].append(
                f"Innovate on {factor.factor_name}: {factor.optimization_suggestions[0]}"
            )
        
        # Defensive strategies from competitive moats
        for moat in competitive_analysis['moats']:
            recommendations['defensive'].append(f"Counter competitor moat: {moat}")
        
        return recommendations

# Example usage
async def main():
    """Example usage of SuccessFactorAnalyzer"""
    
    analyzer = SuccessFactorAnalyzer()
    
    # Sample content data with performance metrics
    sample_content = [
        {
            'content_id': 'content_1',
            'platform': 'tiktok',
            'content_type': 'video',
            'caption': 'Morning routine that changed my life! ✨ Try these 5 tips #morningroutine #productivity #lifestyle',
            'hashtags': ['#morningroutine', '#productivity', '#lifestyle'],
            'engagement_metrics': {'likes': 25000, 'comments': 800, 'shares': 400, 'views': 100000},
            'performance_score': 0.85,
            'timestamp': '2024-01-15T07:30:00Z',
            'visual_elements': {'text_overlay': True, 'face_count': 1, 'dominant_colors': ['#FF6B6B', '#4ECDC4']},
            'audio_elements': {'has_music': True, 'trending_sound': True, 'audio_quality': 'high'}
        },
        {
            'content_id': 'content_2',
            'platform': 'instagram',
            'content_type': 'carousel',
            'caption': 'Swipe for the best productivity tips! Which one will you try first? 🤔',
            'hashtags': ['#productivity', '#tips', '#motivation'],
            'engagement_metrics': {'likes': 12000, 'comments': 300, 'shares': 150, 'views': 40000},
            'performance_score': 0.72,
            'timestamp': '2024-01-16T15:45:00Z',
            'visual_elements': {'text_overlay': True, 'face_count': 0, 'dominant_colors': ['#6B73FF', '#9B59B6']},
            'audio_elements': {'has_music': False, 'trending_sound': False, 'audio_quality': 'medium'}
        }
    ]
    
    # Analyze success factors
    profile = await analyzer.analyze_success_factors(sample_content, "ProductivityGuru")
    
    print(f"\n=== Success Analysis for {profile.competitor_name} ===")
    print(f"Overall Success Score: {profile.overall_success_score:.2%}")
    print(f"Success Consistency: {profile.success_consistency:.2%}")
    
    print(f"\n=== Top Success Factors ===")
    for factor in profile.key_success_factors[:5]:
        print(f"• {factor.factor_name}: {factor.importance_score:.2%} importance, {factor.correlation_strength:.2f} correlation")
    
    print(f"\n=== Success Patterns ===")
    for pattern in profile.dominant_patterns[:3]:
        print(f"• {pattern.pattern_name}: {pattern.average_performance:.2%} avg performance, {pattern.replication_difficulty} difficulty")
    
    print(f"\n=== Strategic Recommendations ===")
    for strategy in profile.replicable_strategies[:3]:
        print(f"• {strategy}")

if __name__ == "__main__":
    asyncio.run(main())
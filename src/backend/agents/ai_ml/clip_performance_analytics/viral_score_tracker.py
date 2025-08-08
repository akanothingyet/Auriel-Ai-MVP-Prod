"""
Viral Score Tracker

Tracks and calculates viral potential scores for clips using multiple
machine learning models and viral pattern analysis.
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import torch
import torch.nn as nn
from datetime import datetime, timedelta
import json
from pathlib import Path

@dataclass
class ViralFactors:
    """Viral factors contributing to the score"""
    hook_strength: float
    emotional_peak: float
    story_arc: float
    pattern_match: float
    engagement_prediction: float
    platform_optimization: float
    timing_quality: float
    content_novelty: float
    shareability: float
    trend_alignment: float

class ViralScoreModel(nn.Module):
    """Neural network model for viral score prediction"""
    
    def __init__(self, input_dim: int = 128, hidden_dim: int = 256):
        super().__init__()
        self.feature_extractor = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, 64),
            nn.ReLU()
        )
        
        self.viral_predictor = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        self.factor_analyzer = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 10),  # 10 viral factors
            nn.Softmax(dim=1)
        )
    
    def forward(self, x):
        features = self.feature_extractor(x)
        viral_score = self.viral_predictor(features)
        factor_weights = self.factor_analyzer(features)
        return viral_score, factor_weights

class ViralScoreTracker:
    """
    Comprehensive viral score tracking system
    
    Features:
    - Multi-factor viral score calculation
    - Machine learning-based prediction
    - Historical trend analysis
    - Platform-specific optimization
    - Real-time score updates
    """
    
    def __init__(self, model_path: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Initialize model
        self.model = ViralScoreModel().to(self.device)
        if model_path and Path(model_path).exists():
            self.model.load_state_dict(torch.load(model_path, map_location=self.device))
            self.logger.info(f"Loaded viral score model from {model_path}")
        else:
            self.logger.info("Using default viral score model")
        
        # Score history
        self.score_history: List[Dict[str, Any]] = []
        self.viral_patterns: Dict[str, float] = {}
        
        # Configuration
        self.viral_thresholds = {
            'excellent': 0.9,
            'good': 0.7,
            'moderate': 0.5,
            'poor': 0.3
        }
        
        # Platform weights
        self.platform_weights = {
            'tiktok': {'hook_strength': 0.9, 'emotional_peak': 0.8, 'trend_alignment': 0.9},
            'instagram': {'visual_appeal': 0.9, 'story_arc': 0.7, 'shareability': 0.8},
            'youtube': {'retention': 0.9, 'engagement_prediction': 0.8, 'content_novelty': 0.7},
            'twitter': {'shareability': 0.9, 'timing_quality': 0.8, 'trend_alignment': 0.8}
        }
        
        self.logger.info("ViralScoreTracker initialized")
    
    def calculate_viral_score(self, clip_data: Dict[str, Any]) -> float:
        """
        Calculate comprehensive viral score for a clip
        
        Args:
            clip_data: Complete clip data including features and metadata
            
        Returns:
            Viral score between 0 and 1
        """
        try:
            # Extract features
            features = self._extract_viral_features(clip_data)
            
            # Calculate factors
            viral_factors = self._calculate_viral_factors(clip_data, features)
            
            # Get ML prediction
            ml_score = self._get_ml_prediction(features)
            
            # Calculate weighted score
            weighted_score = self._calculate_weighted_score(viral_factors, clip_data)
            
            # Combine scores
            final_score = self._combine_scores(ml_score, weighted_score, viral_factors)
            
            # Track score
            self._track_score(clip_data.get('id', 'unknown'), final_score, viral_factors)
            
            return float(final_score)
            
        except Exception as e:
            self.logger.error(f"Failed to calculate viral score: {e}")
            return 0.5  # Default moderate score
    
    def _extract_viral_features(self, clip_data: Dict[str, Any]) -> np.ndarray:
        """Extract features relevant to viral potential"""
        features = []
        
        # Video features
        if 'video_features' in clip_data:
            video_features = clip_data['video_features']
            features.extend([
                video_features.get('duration', 0),
                video_features.get('resolution_score', 0),
                video_features.get('frame_rate', 0),
                video_features.get('motion_intensity', 0),
                video_features.get('color_variance', 0),
                video_features.get('face_count', 0),
                video_features.get('scene_changes', 0),
                video_features.get('brightness_variance', 0)
            ])
        
        # Audio features
        if 'audio_features' in clip_data:
            audio_features = clip_data['audio_features']
            features.extend([
                audio_features.get('volume_variance', 0),
                audio_features.get('peak_frequency', 0),
                audio_features.get('tempo', 0),
                audio_features.get('rhythm_consistency', 0),
                audio_features.get('silence_ratio', 0),
                audio_features.get('voice_clarity', 0),
                audio_features.get('music_presence', 0),
                audio_features.get('emotional_intensity', 0)
            ])
        
        # Content features
        if 'content_features' in clip_data:
            content_features = clip_data['content_features']
            features.extend([
                content_features.get('hook_presence', 0),
                content_features.get('story_completeness', 0),
                content_features.get('emotional_arc', 0),
                content_features.get('surprise_factor', 0),
                content_features.get('call_to_action', 0),
                content_features.get('relatability', 0),
                content_features.get('humor_score', 0),
                content_features.get('controversy_level', 0)
            ])
        
        # Engagement features
        if 'engagement_features' in clip_data:
            engagement_features = clip_data['engagement_features']
            features.extend([
                engagement_features.get('predicted_retention', 0),
                engagement_features.get('shareability_score', 0),
                engagement_features.get('comment_potential', 0),
                engagement_features.get('replay_value', 0),
                engagement_features.get('social_proof', 0),
                engagement_features.get('trend_relevance', 0),
                engagement_features.get('timing_score', 0),
                engagement_features.get('platform_fit', 0)
            ])
        
        # Pad or truncate to expected size
        if len(features) < 128:
            features.extend([0] * (128 - len(features)))
        else:
            features = features[:128]
        
        return np.array(features, dtype=np.float32)
    
    def _calculate_viral_factors(self, clip_data: Dict[str, Any], features: np.ndarray) -> ViralFactors:
        """Calculate individual viral factors"""
        
        # Hook strength - first 3 seconds impact
        hook_strength = self._calculate_hook_strength(clip_data)
        
        # Emotional peak - maximum emotional response
        emotional_peak = self._calculate_emotional_peak(clip_data)
        
        # Story arc - narrative completeness
        story_arc = self._calculate_story_arc(clip_data)
        
        # Pattern match - similarity to viral patterns
        pattern_match = self._calculate_pattern_match(clip_data)
        
        # Engagement prediction - predicted user engagement
        engagement_prediction = self._calculate_engagement_prediction(clip_data)
        
        # Platform optimization - platform-specific score
        platform_optimization = self._calculate_platform_optimization(clip_data)
        
        # Timing quality - optimal timing elements
        timing_quality = self._calculate_timing_quality(clip_data)
        
        # Content novelty - uniqueness score
        content_novelty = self._calculate_content_novelty(clip_data)
        
        # Shareability - likelihood of sharing
        shareability = self._calculate_shareability(clip_data)
        
        # Trend alignment - alignment with current trends
        trend_alignment = self._calculate_trend_alignment(clip_data)
        
        return ViralFactors(
            hook_strength=hook_strength,
            emotional_peak=emotional_peak,
            story_arc=story_arc,
            pattern_match=pattern_match,
            engagement_prediction=engagement_prediction,
            platform_optimization=platform_optimization,
            timing_quality=timing_quality,
            content_novelty=content_novelty,
            shareability=shareability,
            trend_alignment=trend_alignment
        )
    
    def _calculate_hook_strength(self, clip_data: Dict[str, Any]) -> float:
        """Calculate hook strength score"""
        hook_score = 0.0
        
        if 'hook_analysis' in clip_data:
            hook_data = clip_data['hook_analysis']
            hook_score += hook_data.get('opening_impact', 0) * 0.4
            hook_score += hook_data.get('curiosity_factor', 0) * 0.3
            hook_score += hook_data.get('emotional_trigger', 0) * 0.3
        
        # Fallback to basic analysis
        if hook_score == 0 and 'content_features' in clip_data:
            hook_score = clip_data['content_features'].get('hook_presence', 0.5)
        
        return min(hook_score, 1.0)
    
    def _calculate_emotional_peak(self, clip_data: Dict[str, Any]) -> float:
        """Calculate emotional peak score"""
        emotion_score = 0.0
        
        if 'emotion_analysis' in clip_data:
            emotion_data = clip_data['emotion_analysis']
            emotion_score += emotion_data.get('peak_intensity', 0) * 0.5
            emotion_score += emotion_data.get('emotional_range', 0) * 0.3
            emotion_score += emotion_data.get('emotional_consistency', 0) * 0.2
        
        return min(emotion_score, 1.0)
    
    def _calculate_story_arc(self, clip_data: Dict[str, Any]) -> float:
        """Calculate story arc completeness"""
        story_score = 0.0
        
        if 'story_analysis' in clip_data:
            story_data = clip_data['story_analysis']
            story_score += story_data.get('setup_quality', 0) * 0.3
            story_score += story_data.get('conflict_presence', 0) * 0.3
            story_score += story_data.get('resolution_satisfaction', 0) * 0.4
        
        return min(story_score, 1.0)
    
    def _calculate_pattern_match(self, clip_data: Dict[str, Any]) -> float:
        """Calculate pattern match score"""
        pattern_score = 0.0
        
        if 'pattern_analysis' in clip_data:
            pattern_data = clip_data['pattern_analysis']
            # Get correlation with successful patterns
            correlations = pattern_data.get('pattern_correlations', {})
            if correlations:
                pattern_score = max(correlations.values())
        
        return min(pattern_score, 1.0)
    
    def _calculate_engagement_prediction(self, clip_data: Dict[str, Any]) -> float:
        """Calculate engagement prediction score"""
        engagement_score = 0.0
        
        if 'engagement_prediction' in clip_data:
            engagement_data = clip_data['engagement_prediction']
            engagement_score += engagement_data.get('predicted_retention', 0) * 0.4
            engagement_score += engagement_data.get('predicted_shares', 0) * 0.3
            engagement_score += engagement_data.get('predicted_comments', 0) * 0.3
        
        return min(engagement_score, 1.0)
    
    def _calculate_platform_optimization(self, clip_data: Dict[str, Any]) -> float:
        """Calculate platform optimization score"""
        platform_scores = []
        
        if 'platform_analysis' in clip_data:
            platform_data = clip_data['platform_analysis']
            for platform in ['tiktok', 'instagram', 'youtube', 'twitter']:
                if platform in platform_data:
                    platform_scores.append(platform_data[platform].get('optimization_score', 0))
        
        return np.mean(platform_scores) if platform_scores else 0.5
    
    def _calculate_timing_quality(self, clip_data: Dict[str, Any]) -> float:
        """Calculate timing quality score"""
        timing_score = 0.0
        
        if 'timing_analysis' in clip_data:
            timing_data = clip_data['timing_analysis']
            timing_score += timing_data.get('pacing_quality', 0) * 0.4
            timing_score += timing_data.get('transition_timing', 0) * 0.3
            timing_score += timing_data.get('peak_timing', 0) * 0.3
        
        return min(timing_score, 1.0)
    
    def _calculate_content_novelty(self, clip_data: Dict[str, Any]) -> float:
        """Calculate content novelty score"""
        novelty_score = 0.0
        
        if 'novelty_analysis' in clip_data:
            novelty_data = clip_data['novelty_analysis']
            novelty_score += novelty_data.get('uniqueness_score', 0) * 0.5
            novelty_score += novelty_data.get('creativity_score', 0) * 0.3
            novelty_score += novelty_data.get('innovation_score', 0) * 0.2
        
        return min(novelty_score, 1.0)
    
    def _calculate_shareability(self, clip_data: Dict[str, Any]) -> float:
        """Calculate shareability score"""
        share_score = 0.0
        
        if 'shareability_analysis' in clip_data:
            share_data = clip_data['shareability_analysis']
            share_score += share_data.get('relatability', 0) * 0.3
            share_score += share_data.get('emotional_impact', 0) * 0.3
            share_score += share_data.get('conversation_starter', 0) * 0.2
            share_score += share_data.get('memetic_potential', 0) * 0.2
        
        return min(share_score, 1.0)
    
    def _calculate_trend_alignment(self, clip_data: Dict[str, Any]) -> float:
        """Calculate trend alignment score"""
        trend_score = 0.0
        
        if 'trend_analysis' in clip_data:
            trend_data = clip_data['trend_analysis']
            trend_score += trend_data.get('current_trends', 0) * 0.4
            trend_score += trend_data.get('emerging_trends', 0) * 0.3
            trend_score += trend_data.get('trend_timing', 0) * 0.3
        
        return min(trend_score, 1.0)
    
    def _get_ml_prediction(self, features: np.ndarray) -> float:
        """Get ML model prediction"""
        try:
            with torch.no_grad():
                features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
                viral_score, factor_weights = self.model(features_tensor)
                return viral_score.item()
        except Exception as e:
            self.logger.error(f"ML prediction failed: {e}")
            return 0.5
    
    def _calculate_weighted_score(self, viral_factors: ViralFactors, clip_data: Dict[str, Any]) -> float:
        """Calculate weighted viral score"""
        # Base weights
        weights = {
            'hook_strength': 0.15,
            'emotional_peak': 0.12,
            'story_arc': 0.10,
            'pattern_match': 0.12,
            'engagement_prediction': 0.15,
            'platform_optimization': 0.10,
            'timing_quality': 0.08,
            'content_novelty': 0.06,
            'shareability': 0.08,
            'trend_alignment': 0.04
        }
        
        # Adjust weights based on platform
        target_platform = clip_data.get('target_platform', 'general')
        if target_platform in self.platform_weights:
            platform_adjustments = self.platform_weights[target_platform]
            for factor, adjustment in platform_adjustments.items():
                if factor in weights:
                    weights[factor] *= adjustment
        
        # Calculate weighted score
        score = 0.0
        for factor, weight in weights.items():
            if hasattr(viral_factors, factor):
                score += getattr(viral_factors, factor) * weight
        
        return min(score, 1.0)
    
    def _combine_scores(self, ml_score: float, weighted_score: float, viral_factors: ViralFactors) -> float:
        """Combine different score components"""
        # Weight the different approaches
        ml_weight = 0.4
        weighted_weight = 0.4
        boost_weight = 0.2
        
        # Calculate boost based on exceptional factors
        boost = 0.0
        exceptional_factors = [
            viral_factors.hook_strength,
            viral_factors.emotional_peak,
            viral_factors.engagement_prediction
        ]
        
        if any(factor > 0.9 for factor in exceptional_factors):
            boost = 0.1
        elif any(factor > 0.8 for factor in exceptional_factors):
            boost = 0.05
        
        final_score = (ml_score * ml_weight + 
                      weighted_score * weighted_weight + 
                      boost * boost_weight)
        
        return min(final_score, 1.0)
    
    def _track_score(self, clip_id: str, score: float, viral_factors: ViralFactors):
        """Track viral score for analysis"""
        score_entry = {
            'clip_id': clip_id,
            'timestamp': datetime.now().isoformat(),
            'viral_score': score,
            'viral_factors': {
                'hook_strength': viral_factors.hook_strength,
                'emotional_peak': viral_factors.emotional_peak,
                'story_arc': viral_factors.story_arc,
                'pattern_match': viral_factors.pattern_match,
                'engagement_prediction': viral_factors.engagement_prediction,
                'platform_optimization': viral_factors.platform_optimization,
                'timing_quality': viral_factors.timing_quality,
                'content_novelty': viral_factors.content_novelty,
                'shareability': viral_factors.shareability,
                'trend_alignment': viral_factors.trend_alignment
            }
        }
        
        self.score_history.append(score_entry)
        
        # Maintain history size
        if len(self.score_history) > 10000:
            self.score_history = self.score_history[-5000:]
    
    def get_score_category(self, score: float) -> str:
        """Get score category based on thresholds"""
        if score >= self.viral_thresholds['excellent']:
            return 'excellent'
        elif score >= self.viral_thresholds['good']:
            return 'good'
        elif score >= self.viral_thresholds['moderate']:
            return 'moderate'
        else:
            return 'poor'
    
    def get_score_distribution(self, time_window: int = 24) -> Dict[str, Any]:
        """Get score distribution over time window"""
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        
        recent_scores = [
            entry for entry in self.score_history
            if datetime.fromisoformat(entry['timestamp']) >= cutoff_time
        ]
        
        if not recent_scores:
            return {}
        
        scores = [entry['viral_score'] for entry in recent_scores]
        
        return {
            'total_clips': len(recent_scores),
            'mean_score': np.mean(scores),
            'median_score': np.median(scores),
            'std_score': np.std(scores),
            'distribution': {
                'excellent': len([s for s in scores if s >= self.viral_thresholds['excellent']]),
                'good': len([s for s in scores if self.viral_thresholds['good'] <= s < self.viral_thresholds['excellent']]),
                'moderate': len([s for s in scores if self.viral_thresholds['moderate'] <= s < self.viral_thresholds['good']]),
                'poor': len([s for s in scores if s < self.viral_thresholds['moderate']])
            }
        }
    
    def get_top_performing_factors(self, time_window: int = 24) -> List[Tuple[str, float]]:
        """Get top performing viral factors"""
        cutoff_time = datetime.now() - timedelta(hours=time_window)
        
        recent_scores = [
            entry for entry in self.score_history
            if datetime.fromisoformat(entry['timestamp']) >= cutoff_time
        ]
        
        if not recent_scores:
            return []
        
        # Calculate average factor scores
        factor_averages = {}
        for factor in ['hook_strength', 'emotional_peak', 'story_arc', 'pattern_match',
                      'engagement_prediction', 'platform_optimization', 'timing_quality',
                      'content_novelty', 'shareability', 'trend_alignment']:
            factor_scores = [entry['viral_factors'][factor] for entry in recent_scores]
            factor_averages[factor] = np.mean(factor_scores)
        
        # Sort by average score
        sorted_factors = sorted(factor_averages.items(), key=lambda x: x[1], reverse=True)
        return sorted_factors
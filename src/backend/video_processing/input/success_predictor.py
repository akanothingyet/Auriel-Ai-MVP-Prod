"""
Enhanced Success Prediction System for Video Intake
Predicts video performance using ML models and historical data
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
import logging
import torch
import torch.nn as nn
from sklearn.preprocessing import StandardScaler

from backend.agents.ai_ml.features.engagement_predictor import EngagementPredictor
from backend.agents.ai_ml.patterns.pattern_database import PatternDatabase
from backend.video_processing.input.historical_matcher import HistoricalMatcher, HistoricalMatch
from backend.agents.ai_ml.models.base_model import BaseModel

logger = logging.getLogger(__name__)

@dataclass
class PredictionFactors:
    """Factors contributing to success prediction"""
    technical_quality: float  # 0-1 score
    content_relevance: float  # 0-1 score
    timing_optimization: float  # 0-1 score
    pattern_strength: float  # 0-1 score
    historical_correlation: float  # 0-1 score
    trend_alignment: float  # 0-1 score
    
@dataclass
class SuccessPrediction:
    """Complete success prediction result"""
    overall_score: float  # 0-1 final prediction
    confidence: float  # 0-1 confidence in prediction
    factors: PredictionFactors
    contributing_patterns: List[str]
    risk_factors: List[str]
    opportunities: List[str]
    similar_video_baseline: Optional[float]
    percentile_rank: Optional[int]  # 0-100 percentile among similar videos

class VideoSuccessModel(nn.Module):
    """Neural network model for video success prediction"""
    
    def __init__(self, input_dim: int = 512):
        super().__init__()
        
        # Feature processing layers
        self.feature_encoder = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        # Pattern processing
        self.pattern_encoder = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 16)
        )
        
        # Metadata processing
        self.metadata_encoder = nn.Sequential(
            nn.Linear(16, 32),
            nn.ReLU(),
            nn.Linear(32, 16)
        )
        
        # Fusion and prediction
        self.fusion_layer = nn.Sequential(
            nn.Linear(128 + 16 + 16, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
    def forward(self, features: torch.Tensor, patterns: torch.Tensor, 
                metadata: torch.Tensor) -> torch.Tensor:
        # Encode different input types
        feature_embedding = self.feature_encoder(features)
        pattern_embedding = self.pattern_encoder(patterns)
        metadata_embedding = self.metadata_encoder(metadata)
        
        # Concatenate and predict
        combined = torch.cat([feature_embedding, pattern_embedding, metadata_embedding], dim=1)
        prediction = self.fusion_layer(combined)
        
        return prediction

class EnhancedSuccessPredictor:
    """Enhanced success prediction system with multiple models and factors"""
    
    def __init__(self, model_path: Optional[str] = None):
        # Initialize components
        self.base_predictor = EngagementPredictor()
        self.pattern_db = PatternDatabase()
        self.historical_matcher = HistoricalMatcher()
        
        # Initialize ML model
        self.model = VideoSuccessModel()
        if model_path:
            self.load_model(model_path)
        
        # Feature scalers
        self.feature_scaler = StandardScaler()
        self.pattern_scaler = StandardScaler()
        self.metadata_scaler = StandardScaler()
        
        # Trend data cache
        self._trend_cache = {}
        self._baseline_cache = {}
        
    async def predict_success(
        self,
        feature_vector: np.ndarray,
        content_analysis: Dict[str, Any],
        metadata: Dict[str, Any],
        historical_matches: List[HistoricalMatch]
    ) -> SuccessPrediction:
        """Predict video success with comprehensive analysis"""
        
        # Calculate individual prediction factors
        factors = await self._calculate_prediction_factors(
            feature_vector, content_analysis, metadata, historical_matches
        )
        
        # Prepare inputs for neural network
        pattern_features = await self._extract_pattern_features(content_analysis)
        metadata_features = self._extract_metadata_features(metadata)
        
        # Get base prediction from neural network
        with torch.no_grad():
            features_tensor = torch.FloatTensor(feature_vector).unsqueeze(0)
            patterns_tensor = torch.FloatTensor(pattern_features).unsqueeze(0)
            metadata_tensor = torch.FloatTensor(metadata_features).unsqueeze(0)
            
            nn_prediction = self.model(features_tensor, patterns_tensor, metadata_tensor)
            base_score = nn_prediction.item()
            
        # Combine with factor-based adjustments
        factor_score = self._calculate_factor_score(factors)
        
        # Weight combination (neural network + factors)
        overall_score = 0.7 * base_score + 0.3 * factor_score
        
        # Calculate confidence based on data availability and consistency
        confidence = self._calculate_confidence(
            feature_vector, historical_matches, factors
        )
        
        # Identify contributing patterns
        contributing_patterns = await self._identify_contributing_patterns(
            content_analysis, historical_matches
        )
        
        # Identify risks and opportunities
        risk_factors = self._identify_risks(factors, metadata, historical_matches)
        opportunities = self._identify_opportunities(factors, content_analysis, historical_matches)
        
        # Calculate baseline and percentile
        similar_baseline, percentile = await self._calculate_comparative_metrics(
            overall_score, historical_matches
        )
        
        return SuccessPrediction(
            overall_score=float(np.clip(overall_score, 0, 1)),
            confidence=confidence,
            factors=factors,
            contributing_patterns=contributing_patterns,
            risk_factors=risk_factors,
            opportunities=opportunities,
            similar_video_baseline=similar_baseline,
            percentile_rank=percentile
        )
        
    async def _calculate_prediction_factors(
        self,
        feature_vector: np.ndarray,
        content_analysis: Dict[str, Any],
        metadata: Dict[str, Any],
        historical_matches: List[HistoricalMatch]
    ) -> PredictionFactors:
        """Calculate individual prediction factors"""
        
        # Technical quality score
        technical_quality = self._assess_technical_quality(metadata)
        
        # Content relevance to current trends
        content_relevance = await self._assess_content_relevance(
            content_analysis['content_type']
        )
        
        # Timing optimization (duration, pacing)
        timing_optimization = self._assess_timing(metadata, content_analysis)
        
        # Pattern strength from detected patterns
        pattern_strength = await self._assess_pattern_strength(
            content_analysis.get('detected_patterns', [])
        )
        
        # Historical correlation with successful videos
        historical_correlation = self._assess_historical_correlation(historical_matches)
        
        # Trend alignment
        trend_alignment = await self._assess_trend_alignment(
            content_analysis, metadata
        )
        
        return PredictionFactors(
            technical_quality=technical_quality,
            content_relevance=content_relevance,
            timing_optimization=timing_optimization,
            pattern_strength=pattern_strength,
            historical_correlation=historical_correlation,
            trend_alignment=trend_alignment
        )
        
    def _assess_technical_quality(self, metadata: Dict[str, Any]) -> float:
        """Assess technical quality of video"""
        score = 0.5  # Base score
        
        # Resolution scoring
        height = metadata.get('resolution', [0, 0])[1]
        if height >= 2160:  # 4K
            score += 0.2
        elif height >= 1080:  # Full HD
            score += 0.15
        elif height >= 720:  # HD
            score += 0.1
        else:
            score -= 0.1
            
        # Frame rate scoring
        fps = metadata.get('fps', 30)
        if fps >= 60:
            score += 0.1
        elif fps >= 30:
            score += 0.05
        elif fps < 24:
            score -= 0.1
            
        # Bitrate scoring
        bitrate = metadata.get('bitrate', 0)
        if bitrate > 5000000:  # > 5 Mbps
            score += 0.1
        elif bitrate > 2000000:  # > 2 Mbps
            score += 0.05
        elif bitrate < 1000000:  # < 1 Mbps
            score -= 0.1
            
        # Audio quality
        if metadata.get('has_audio', True):
            audio_bitrate = metadata.get('audio_bitrate', 128000)
            if audio_bitrate >= 192000:
                score += 0.05
                
        return float(np.clip(score, 0, 1))
        
    async def _assess_content_relevance(self, content_type: str) -> float:
        """Assess content relevance to current market"""
        
        # Check trend data for content type
        cache_key = f"relevance_{content_type}"
        if cache_key in self._trend_cache:
            return self._trend_cache[cache_key]
            
        # Base relevance scores by content type
        relevance_scores = {
            'tutorial': 0.85,  # Always in demand
            'gaming': 0.80,    # Strong consistent audience
            'entertainment': 0.75,  # Broad appeal
            'vlog': 0.65,      # Niche dependent
            'music': 0.70,     # Platform dependent
            'news': 0.60,      # Timeliness critical
            'sports': 0.70,    # Event dependent
            'animation': 0.75  # Production value matters
        }
        
        base_score = relevance_scores.get(content_type, 0.5)
        
        # Adjust based on current trends (would query trend database)
        # For now, return base score
        self._trend_cache[cache_key] = base_score
        return base_score
        
    def _assess_timing(self, metadata: Dict[str, Any], 
                      content_analysis: Dict[str, Any]) -> float:
        """Assess timing optimization"""
        duration = metadata.get('duration', 0)
        content_type = content_analysis.get('content_type', 'unknown')
        
        # Optimal duration ranges by content type (in seconds)
        optimal_ranges = {
            'tutorial': (300, 600),    # 5-10 minutes
            'gaming': (600, 1200),     # 10-20 minutes
            'entertainment': (60, 300), # 1-5 minutes
            'vlog': (480, 900),        # 8-15 minutes
            'music': (180, 240),       # 3-4 minutes
            'news': (120, 300),        # 2-5 minutes
            'sports': (180, 600),      # 3-10 minutes
            'animation': (90, 300)     # 1.5-5 minutes
        }
        
        optimal_range = optimal_ranges.get(content_type, (180, 600))
        
        if optimal_range[0] <= duration <= optimal_range[1]:
            return 0.9  # Perfect timing
        elif duration < optimal_range[0]:
            # Too short
            ratio = duration / optimal_range[0]
            return 0.5 + 0.4 * ratio
        else:
            # Too long
            excess_ratio = (duration - optimal_range[1]) / optimal_range[1]
            return max(0.3, 0.9 - 0.3 * excess_ratio)
            
    async def _assess_pattern_strength(self, patterns: List[str]) -> float:
        """Assess strength of detected patterns"""
        if not patterns:
            return 0.5
            
        total_strength = 0
        for pattern in patterns:
            # Query pattern success rate from database
            pattern_data = await self.pattern_db.get_pattern_performance(pattern)
            if pattern_data:
                total_strength += pattern_data.get('success_rate', 0.5)
            else:
                total_strength += 0.5
                
        avg_strength = total_strength / len(patterns)
        
        # Bonus for multiple strong patterns
        if len(patterns) > 5 and avg_strength > 0.7:
            avg_strength = min(1.0, avg_strength + 0.1)
            
        return float(avg_strength)
        
    def _assess_historical_correlation(self, historical_matches: List[HistoricalMatch]) -> float:
        """Assess correlation with historical success"""
        if not historical_matches:
            return 0.5  # Neutral if no history
            
        # Weight by similarity
        weighted_success = 0
        total_weight = 0
        
        for match in historical_matches[:10]:  # Top 10 matches
            weight = match.similarity_score
            success = match.video.performance_metrics.get('success_score', 0.5)
            
            weighted_success += weight * success
            total_weight += weight
            
        if total_weight > 0:
            correlation = weighted_success / total_weight
        else:
            correlation = 0.5
            
        return float(correlation)
        
    async def _assess_trend_alignment(self, content_analysis: Dict[str, Any],
                                    metadata: Dict[str, Any]) -> float:
        """Assess alignment with current trends"""
        # This would query a trend database
        # For now, return a calculated score based on patterns
        
        detected_patterns = content_analysis.get('detected_patterns', [])
        
        # Check for trending patterns
        trending_patterns = [
            'short_form', 'quick_hook', 'emotional_peak',
            'tutorial_style', 'reaction_content'
        ]
        
        matches = sum(1 for p in detected_patterns if any(t in p for t in trending_patterns))
        
        if matches == 0:
            return 0.5
        elif matches <= 2:
            return 0.6 + 0.1 * matches
        else:
            return min(0.9, 0.6 + 0.1 * matches)
            
    def _calculate_factor_score(self, factors: PredictionFactors) -> float:
        """Calculate weighted score from factors"""
        # Weighted combination of factors
        weights = {
            'technical_quality': 0.15,
            'content_relevance': 0.25,
            'timing_optimization': 0.15,
            'pattern_strength': 0.20,
            'historical_correlation': 0.15,
            'trend_alignment': 0.10
        }
        
        score = (
            weights['technical_quality'] * factors.technical_quality +
            weights['content_relevance'] * factors.content_relevance +
            weights['timing_optimization'] * factors.timing_optimization +
            weights['pattern_strength'] * factors.pattern_strength +
            weights['historical_correlation'] * factors.historical_correlation +
            weights['trend_alignment'] * factors.trend_alignment
        )
        
        return float(score)
        
    def _calculate_confidence(self, feature_vector: np.ndarray,
                            historical_matches: List[HistoricalMatch],
                            factors: PredictionFactors) -> float:
        """Calculate confidence in prediction"""
        confidence = 0.5  # Base confidence
        
        # More historical data = higher confidence
        if len(historical_matches) >= 10:
            confidence += 0.2
        elif len(historical_matches) >= 5:
            confidence += 0.1
            
        # Consistent factors = higher confidence
        factor_values = [
            factors.technical_quality, factors.content_relevance,
            factors.timing_optimization, factors.pattern_strength,
            factors.historical_correlation, factors.trend_alignment
        ]
        
        factor_std = np.std(factor_values)
        if factor_std < 0.1:  # Very consistent
            confidence += 0.2
        elif factor_std < 0.2:  # Somewhat consistent
            confidence += 0.1
            
        # Feature vector quality (non-zero values)
        non_zero_ratio = np.count_nonzero(feature_vector) / len(feature_vector)
        if non_zero_ratio > 0.8:
            confidence += 0.1
            
        return float(np.clip(confidence, 0, 1))
        
    async def _identify_contributing_patterns(self, content_analysis: Dict[str, Any],
                                            historical_matches: List[HistoricalMatch]) -> List[str]:
        """Identify patterns contributing to success"""
        contributing = []
        
        # From content analysis
        for pattern in content_analysis.get('detected_patterns', []):
            pattern_perf = await self.pattern_db.get_pattern_performance(pattern)
            if pattern_perf and pattern_perf.get('success_rate', 0) > 0.7:
                contributing.append(pattern)
                
        # From successful historical matches
        for match in historical_matches:
            if match.video.performance_metrics.get('success_score', 0) > 0.7:
                for pattern in match.matching_patterns[:2]:  # Top 2 patterns
                    if pattern not in contributing:
                        contributing.append(pattern)
                        
        return contributing[:10]  # Limit to top 10
        
    def _identify_risks(self, factors: PredictionFactors,
                       metadata: Dict[str, Any],
                       historical_matches: List[HistoricalMatch]) -> List[str]:
        """Identify risk factors"""
        risks = []
        
        # Factor-based risks
        if factors.technical_quality < 0.5:
            risks.append("Low technical quality may impact viewer retention")
            
        if factors.timing_optimization < 0.4:
            risks.append("Video duration not optimized for content type")
            
        if factors.pattern_strength < 0.4:
            risks.append("Weak or missing engagement patterns")
            
        if factors.historical_correlation < 0.3:
            risks.append("Similar videos have historically underperformed")
            
        # Metadata risks
        if metadata.get('duration', 0) > 1800:  # > 30 minutes
            risks.append("Long duration may reduce completion rate")
            
        if metadata.get('resolution', [0, 0])[1] < 720:
            risks.append("Low resolution below platform standards")
            
        # Historical risks
        poor_matches = [m for m in historical_matches[:5] 
                       if m.video.performance_metrics.get('success_score', 0) < 0.3]
        if len(poor_matches) >= 3:
            risks.append("Majority of similar videos performed poorly")
            
        return risks
        
    def _identify_opportunities(self, factors: PredictionFactors,
                              content_analysis: Dict[str, Any],
                              historical_matches: List[HistoricalMatch]) -> List[str]:
        """Identify opportunity factors"""
        opportunities = []
        
        # Factor-based opportunities
        if factors.content_relevance > 0.8:
            opportunities.append("High demand content type")
            
        if factors.trend_alignment > 0.8:
            opportunities.append("Strong alignment with current trends")
            
        if factors.pattern_strength > 0.7:
            opportunities.append("Multiple successful patterns detected")
            
        # Content opportunities
        if len(content_analysis.get('secondary_categories', [])) > 1:
            opportunities.append("Cross-category appeal potential")
            
        # Historical opportunities
        top_performers = [m for m in historical_matches[:5]
                         if m.video.performance_metrics.get('success_score', 0) > 0.8]
        if len(top_performers) >= 2:
            opportunities.append("Similar videos have achieved viral success")
            
        # Improvement opportunities
        if factors.technical_quality < 0.7 and factors.content_relevance > 0.7:
            opportunities.append("Strong content with room for quality improvement")
            
        return opportunities
        
    async def _calculate_comparative_metrics(self, score: float,
                                           historical_matches: List[HistoricalMatch]) -> Tuple[Optional[float], Optional[int]]:
        """Calculate baseline and percentile rank"""
        if not historical_matches:
            return None, None
            
        # Extract success scores from matches
        scores = [m.video.performance_metrics.get('success_score', 0.5) 
                 for m in historical_matches]
        
        if not scores:
            return None, None
            
        # Calculate baseline (average)
        baseline = float(np.mean(scores))
        
        # Calculate percentile
        scores.append(score)
        scores.sort()
        rank_position = scores.index(score)
        percentile = int((rank_position / len(scores)) * 100)
        
        return baseline, percentile
        
    async def _extract_pattern_features(self, content_analysis: Dict[str, Any]) -> np.ndarray:
        """Extract pattern features for neural network"""
        # Create feature vector from patterns
        pattern_vector = np.zeros(64)  # Fixed size pattern embedding
        
        detected_patterns = content_analysis.get('detected_patterns', [])
        for i, pattern in enumerate(detected_patterns[:64]):
            # Simple encoding - would use proper embedding in production
            pattern_hash = hash(pattern) % 64
            pattern_vector[pattern_hash] = 1.0
            
        return pattern_vector
        
    def _extract_metadata_features(self, metadata: Dict[str, Any]) -> np.ndarray:
        """Extract metadata features for neural network"""
        features = []
        
        # Duration (log scale)
        features.append(np.log1p(metadata.get('duration', 0)))
        
        # Resolution (normalized)
        height = metadata.get('resolution', [0, 0])[1]
        features.append(height / 2160.0)  # Normalize by 4K
        
        # FPS (normalized)
        features.append(metadata.get('fps', 30) / 60.0)
        
        # Bitrate (log scale)
        features.append(np.log1p(metadata.get('bitrate', 0)))
        
        # Audio presence
        features.append(1.0 if metadata.get('has_audio', True) else 0.0)
        
        # Pad to fixed size
        while len(features) < 16:
            features.append(0.0)
            
        return np.array(features[:16])
        
    def load_model(self, path: str):
        """Load trained model from disk"""
        try:
            state_dict = torch.load(path, map_location='cpu')
            self.model.load_state_dict(state_dict)
            self.model.eval()
            logger.info(f"Loaded model from {path}")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            
    def save_model(self, path: str):
        """Save model to disk"""
        try:
            torch.save(self.model.state_dict(), path)
            logger.info(f"Saved model to {path}")
        except Exception as e:
            logger.error(f"Error saving model: {e}")
"""
Effect Intensity Optimizer
==========================

Optimizes effect intensity parameters for maximum engagement.
Uses machine learning to find the perfect balance for each effect.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from scipy.optimize import minimize_scalar
import logging
from dataclasses import dataclass
from enum import Enum

from .effect_engagement_mapper import EffectType, EffectApplication, EngagementMetrics

logger = logging.getLogger(__name__)


class OptimizationObjective(Enum):
    """Optimization objectives"""
    VIRAL_SCORE = "viral_score"
    RETENTION = "retention_rate"
    COMPLETION = "completion_rate"
    ENGAGEMENT = "platform_engagement"
    BALANCED = "balanced"


@dataclass
class IntensityRange:
    """Intensity range constraints"""
    min_intensity: float = 0.0
    max_intensity: float = 1.0
    step_size: float = 0.05
    preferred_range: Optional[Tuple[float, float]] = None


@dataclass
class OptimizationResult:
    """Result of intensity optimization"""
    optimal_intensity: float
    predicted_performance: float
    confidence_score: float
    tested_intensities: List[float]
    performance_curve: List[float]
    reasoning: List[str]


class IntensityOptimizationModel(nn.Module):
    """Neural network for intensity optimization"""
    
    def __init__(self, input_dim: int = 32, hidden_dim: int = 64):
        super().__init__()
        
        # Effect encoder
        self.effect_encoder = nn.Embedding(20, 16)  # 20 effect types
        
        # Context encoder (platform, content, audience)
        self.context_encoder = nn.Sequential(
            nn.Linear(16, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        # Intensity predictor
        self.intensity_predictor = nn.Sequential(
            nn.Linear(hidden_dim + 16 + 1, hidden_dim),  # context + effect + current_intensity
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
            nn.Sigmoid()
        )
        
        # Gradient predictor for optimization direction
        self.gradient_predictor = nn.Sequential(
            nn.Linear(hidden_dim + 16 + 1, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
            nn.Tanh()  # -1 to 1 for decrease/increase direction
        )
    
    def forward(self, effect_id, context_features, intensity):
        effect_emb = self.effect_encoder(effect_id)
        context_encoded = self.context_encoder(context_features)
        
        # Combine all features
        combined = torch.cat([context_encoded, effect_emb, intensity.unsqueeze(-1)], dim=-1)
        
        performance_pred = self.intensity_predictor(combined)
        gradient_pred = self.gradient_predictor(combined)
        
        return performance_pred, gradient_pred


class EffectIntensityOptimizer:
    """Optimizes effect intensity for maximum engagement"""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize intensity optimizer.
        
        Args:
            model_path: Path to pre-trained model
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = IntensityOptimizationModel().to(self.device)
        self.optimizer = optim.Adam(self.model.parameters(), lr=0.001)
        self.criterion = nn.MSELoss()
        
        # Historical optimization data
        self.optimization_history = {}
        self.performance_curves = {}
        
        # Effect type mappings
        self.effect_to_id = {effect.value: i for i, effect in enumerate(EffectType)}
        
        # Default intensity ranges for different effects
        self.default_ranges = {
            EffectType.COLOR_FILTER: IntensityRange(0.2, 0.9, 0.05, (0.5, 0.8)),
            EffectType.BRIGHTNESS: IntensityRange(0.1, 0.8, 0.05, (0.3, 0.7)),
            EffectType.CONTRAST: IntensityRange(0.2, 0.9, 0.05, (0.4, 0.8)),
            EffectType.SATURATION: IntensityRange(0.1, 1.0, 0.05, (0.4, 0.9)),
            EffectType.BLUR: IntensityRange(0.1, 0.7, 0.05, (0.2, 0.5)),
            EffectType.SHARPEN: IntensityRange(0.1, 0.8, 0.05, (0.3, 0.6)),
            EffectType.VIGNETTE: IntensityRange(0.1, 0.6, 0.05, (0.2, 0.4)),
            EffectType.TRANSITION: IntensityRange(0.3, 1.0, 0.05, (0.5, 0.9)),
            EffectType.ZOOM: IntensityRange(0.2, 0.8, 0.05, (0.3, 0.6)),
            EffectType.SHAKE: IntensityRange(0.1, 0.6, 0.05, (0.2, 0.4)),
            EffectType.SPEED_UP: IntensityRange(0.2, 1.0, 0.05, (0.4, 0.8)),
            EffectType.SLOW_MOTION: IntensityRange(0.3, 1.0, 0.05, (0.5, 0.9)),
        }
        
        if model_path:
            self.load_model(model_path)
            
        logger.info("Effect intensity optimizer initialized")
    
    def optimize_intensity(self, effect: EffectApplication,
                         context: Dict[str, Any],
                         objective: OptimizationObjective = OptimizationObjective.BALANCED,
                         intensity_range: Optional[IntensityRange] = None) -> OptimizationResult:
        """
        Optimize intensity for an effect.
        
        Args:
            effect: Effect to optimize
            context: Context information (platform, content_type, etc.)
            objective: Optimization objective
            intensity_range: Custom intensity range
            
        Returns:
            Optimization result
        """
        logger.info(f"Optimizing intensity for {effect.effect_type} with {objective.value} objective")
        
        # Get intensity range
        if intensity_range is None:
            intensity_range = self.default_ranges.get(
                effect.effect_type, 
                IntensityRange(0.1, 0.9, 0.05)
            )
        
        # Prepare context features
        context_features = self._extract_context_features(context)
        
        # Optimization method selection
        if self._has_sufficient_data(effect.effect_type, context):
            # Use ML-based optimization
            result = self._ml_based_optimization(effect, context_features, intensity_range, objective)
        else:
            # Use grid search optimization
            result = self._grid_search_optimization(effect, context, intensity_range, objective)
        
        # Store result for learning
        self._store_optimization_result(effect, context, result)
        
        return result
    
    def _extract_context_features(self, context: Dict[str, Any]) -> torch.Tensor:
        """Extract features from context"""
        features = np.zeros(16)
        
        # Platform encoding
        platform = context.get('platform', '').lower()
        platform_map = {'tiktok': 0, 'youtube': 1, 'instagram': 2, 'other': 3}
        features[0] = platform_map.get(platform, 3)
        
        # Content type encoding
        content_type = context.get('content_type', '').lower()
        content_map = {'gaming': 0, 'vlog': 1, 'tutorial': 2, 'music': 3, 'comedy': 4, 'other': 5}
        features[1] = content_map.get(content_type, 5)
        
        # Duration (normalized)
        duration = context.get('duration', 10.0)
        features[2] = min(1.0, duration / 60.0)  # Normalize to 0-1 for 0-60 seconds
        
        # Audience features
        features[3] = context.get('target_age_normalized', 0.5)  # 0-1 for age range
        features[4] = context.get('energy_level', 0.5)  # 0-1 for content energy
        
        # Platform-specific features
        features[5] = context.get('algorithm_weight_engagement', 0.5)
        features[6] = context.get('algorithm_weight_retention', 0.5)
        features[7] = context.get('algorithm_weight_viral', 0.5)
        
        # Content characteristics
        features[8] = context.get('visual_complexity', 0.5)
        features[9] = context.get('audio_intensity', 0.5)
        features[10] = context.get('motion_level', 0.5)
        
        # Trend features
        features[11] = context.get('trend_alignment', 0.5)
        features[12] = context.get('seasonality_factor', 0.5)
        
        # Quality features
        features[13] = context.get('base_video_quality', 0.8)
        features[14] = context.get('audio_quality', 0.8)
        features[15] = context.get('lighting_quality', 0.7)
        
        return torch.FloatTensor(features).to(self.device)
    
    def _has_sufficient_data(self, effect_type: EffectType, context: Dict[str, Any]) -> bool:
        """Check if we have sufficient data for ML optimization"""
        key = self._get_context_key(effect_type, context)
        history = self.optimization_history.get(key, [])
        return len(history) >= 10  # Need at least 10 data points
    
    def _get_context_key(self, effect_type: EffectType, context: Dict[str, Any]) -> str:
        """Generate key for context-specific data storage"""
        platform = context.get('platform', 'unknown').lower()
        content_type = context.get('content_type', 'unknown').lower()
        return f"{effect_type.value}_{platform}_{content_type}"
    
    def _ml_based_optimization(self, effect: EffectApplication,
                             context_features: torch.Tensor,
                             intensity_range: IntensityRange,
                             objective: OptimizationObjective) -> OptimizationResult:
        """ML-based intensity optimization"""
        effect_id = torch.LongTensor([self.effect_to_id[effect.effect_type.value]]).to(self.device)
        
        # Test intensities
        test_intensities = np.arange(
            intensity_range.min_intensity,
            intensity_range.max_intensity + intensity_range.step_size,
            intensity_range.step_size
        )
        
        performance_predictions = []
        
        self.model.eval()
        with torch.no_grad():
            for intensity in test_intensities:
                intensity_tensor = torch.FloatTensor([intensity]).to(self.device)
                performance_pred, _ = self.model(
                    effect_id, 
                    context_features.unsqueeze(0),
                    intensity_tensor
                )
                performance_predictions.append(performance_pred.item())
        
        # Find optimal intensity
        optimal_idx = np.argmax(performance_predictions)
        optimal_intensity = test_intensities[optimal_idx]
        optimal_performance = performance_predictions[optimal_idx]
        
        # Calculate confidence based on prediction variance
        confidence = self._calculate_ml_confidence(performance_predictions, optimal_idx)
        
        # Generate reasoning
        reasoning = self._generate_ml_reasoning(
            optimal_intensity, optimal_performance, test_intensities, 
            performance_predictions, intensity_range
        )
        
        return OptimizationResult(
            optimal_intensity=optimal_intensity,
            predicted_performance=optimal_performance,
            confidence_score=confidence,
            tested_intensities=test_intensities.tolist(),
            performance_curve=performance_predictions,
            reasoning=reasoning
        )
    
    def _grid_search_optimization(self, effect: EffectApplication,
                                context: Dict[str, Any],
                                intensity_range: IntensityRange,
                                objective: OptimizationObjective) -> OptimizationResult:
        """Grid search optimization when ML data is insufficient"""
        # Use heuristic-based optimization
        test_intensities = np.arange(
            intensity_range.min_intensity,
            intensity_range.max_intensity + intensity_range.step_size,
            intensity_range.step_size
        )
        
        performance_scores = []
        
        for intensity in test_intensities:
            score = self._heuristic_performance_prediction(
                effect, intensity, context, objective
            )
            performance_scores.append(score)
        
        # Find optimal intensity
        optimal_idx = np.argmax(performance_scores)
        optimal_intensity = test_intensities[optimal_idx]
        optimal_performance = performance_scores[optimal_idx]
        
        # Calculate confidence based on heuristic certainty
        confidence = self._calculate_heuristic_confidence(
            performance_scores, optimal_idx, intensity_range
        )
        
        # Generate reasoning
        reasoning = self._generate_heuristic_reasoning(
            effect, optimal_intensity, context, objective
        )
        
        return OptimizationResult(
            optimal_intensity=optimal_intensity,
            predicted_performance=optimal_performance,
            confidence_score=confidence,
            tested_intensities=test_intensities.tolist(),
            performance_curve=performance_scores,
            reasoning=reasoning
        )
    
    def _heuristic_performance_prediction(self, effect: EffectApplication,
                                        intensity: float, context: Dict[str, Any],
                                        objective: OptimizationObjective) -> float:
        """Heuristic-based performance prediction"""
        base_score = 0.5
        
        # Platform-specific adjustments
        platform = context.get('platform', '').lower()
        if platform == 'tiktok':
            # TikTok prefers higher intensity
            if intensity > 0.7:
                base_score += 0.2
            elif intensity < 0.4:
                base_score -= 0.1
        elif platform == 'youtube':
            # YouTube prefers moderate intensity
            if 0.4 <= intensity <= 0.7:
                base_score += 0.15
            else:
                base_score -= 0.1
        elif platform == 'instagram':
            # Instagram varies by content type
            content_type = context.get('content_type', '').lower()
            if content_type in ['beauty', 'fashion', 'lifestyle']:
                if 0.5 <= intensity <= 0.8:
                    base_score += 0.2
            else:
                if 0.4 <= intensity <= 0.7:
                    base_score += 0.15
        
        # Content-specific adjustments
        content_type = context.get('content_type', '').lower()
        if content_type == 'gaming':
            # Gaming content can handle higher intensity
            if intensity > 0.6:
                base_score += 0.15
        elif content_type == 'tutorial':
            # Tutorials need subtle effects
            if intensity < 0.6:
                base_score += 0.2
            else:
                base_score -= 0.15
        elif content_type == 'music':
            # Music content benefits from strong effects
            if intensity > 0.7:
                base_score += 0.25
        
        # Effect-specific adjustments
        if effect.effect_type == EffectType.BLUR:
            # Blur should be subtle
            if intensity < 0.5:
                base_score += 0.1
            else:
                base_score -= 0.2
        elif effect.effect_type == EffectType.COLOR_FILTER:
            # Color filters can be stronger
            if 0.6 <= intensity <= 0.9:
                base_score += 0.15
        elif effect.effect_type == EffectType.TRANSITION:
            # Transitions should be noticeable
            if intensity > 0.5:
                base_score += 0.1
        
        # Objective-specific adjustments
        if objective == OptimizationObjective.VIRAL_SCORE:
            # Viral content often benefits from stronger effects
            if intensity > 0.6:
                base_score += 0.1
        elif objective == OptimizationObjective.RETENTION:
            # Retention might prefer subtler effects
            if 0.4 <= intensity <= 0.7:
                base_score += 0.1
        
        # Preferred range bonus
        if intensity_range.preferred_range:
            min_pref, max_pref = intensity_range.preferred_range
            if min_pref <= intensity <= max_pref:
                base_score += 0.1
        
        return max(0.0, min(1.0, base_score))
    
    def _calculate_ml_confidence(self, predictions: List[float], optimal_idx: int) -> float:
        """Calculate confidence for ML-based optimization"""
        predictions_array = np.array(predictions)
        
        # Check if there's a clear optimal point
        optimal_value = predictions_array[optimal_idx]
        
        # Count how many predictions are close to optimal
        close_to_optimal = np.sum(np.abs(predictions_array - optimal_value) < 0.05)
        
        if close_to_optimal == 1:
            # Clear single optimum
            confidence = 0.9
        elif close_to_optimal <= 3:
            # Relatively clear optimum
            confidence = 0.7
        else:
            # Unclear optimum
            confidence = 0.5
        
        # Adjust based on prediction variance
        variance = np.var(predictions_array)
        if variance < 0.01:
            confidence *= 0.7  # Low variance might indicate poor model
        elif variance > 0.1:
            confidence *= 0.8  # High variance indicates uncertainty
        
        return confidence
    
    def _calculate_heuristic_confidence(self, scores: List[float], optimal_idx: int,
                                      intensity_range: IntensityRange) -> float:
        """Calculate confidence for heuristic optimization"""
        scores_array = np.array(scores)
        optimal_value = scores_array[optimal_idx]
        
        # Base confidence on score spread
        score_range = np.max(scores_array) - np.min(scores_array)
        
        if score_range > 0.3:
            # Clear differentiation between good and bad intensities
            confidence = 0.7
        elif score_range > 0.15:
            # Moderate differentiation
            confidence = 0.5
        else:
            # Poor differentiation
            confidence = 0.3
        
        # Bonus if optimal is in preferred range
        if intensity_range.preferred_range:
            min_pref, max_pref = intensity_range.preferred_range
            optimal_intensity = np.arange(
                intensity_range.min_intensity,
                intensity_range.max_intensity + intensity_range.step_size,
                intensity_range.step_size
            )[optimal_idx]
            
            if min_pref <= optimal_intensity <= max_pref:
                confidence += 0.1
        
        return min(0.9, confidence)
    
    def _generate_ml_reasoning(self, optimal_intensity: float, optimal_performance: float,
                             test_intensities: np.ndarray, predictions: List[float],
                             intensity_range: IntensityRange) -> List[str]:
        """Generate reasoning for ML-based optimization"""
        reasoning = [
            f"ML model predicts optimal intensity of {optimal_intensity:.2f}",
            f"Expected performance: {optimal_performance:.2f}"
        ]
        
        # Analyze the performance curve
        predictions_array = np.array(predictions)
        
        # Find peak characteristics
        peak_idx = np.argmax(predictions_array)
        if peak_idx == 0:
            reasoning.append("Performance increases with intensity")
        elif peak_idx == len(predictions_array) - 1:
            reasoning.append("Performance continues to increase at maximum intensity")
        else:
            reasoning.append(f"Performance peaks at intensity {test_intensities[peak_idx]:.2f}")
        
        # Check for preferred range alignment
        if intensity_range.preferred_range:
            min_pref, max_pref = intensity_range.preferred_range
            if min_pref <= optimal_intensity <= max_pref:
                reasoning.append("Optimal intensity falls within preferred range")
            else:
                reasoning.append("Optimal intensity is outside typical preferred range")
        
        return reasoning
    
    def _generate_heuristic_reasoning(self, effect: EffectApplication, optimal_intensity: float,
                                    context: Dict[str, Any], objective: OptimizationObjective) -> List[str]:
        """Generate reasoning for heuristic optimization"""
        reasoning = [
            f"Heuristic analysis suggests intensity of {optimal_intensity:.2f}",
            f"Optimized for {objective.value} objective"
        ]
        
        platform = context.get('platform', '').lower()
        content_type = context.get('content_type', '').lower()
        
        # Platform-specific reasoning
        if platform == 'tiktok' and optimal_intensity > 0.7:
            reasoning.append("High intensity recommended for TikTok's fast-paced environment")
        elif platform == 'youtube' and 0.4 <= optimal_intensity <= 0.7:
            reasoning.append("Moderate intensity preferred for YouTube's longer-form content")
        elif platform == 'instagram':
            reasoning.append("Intensity optimized for Instagram's aesthetic-focused audience")
        
        # Content-specific reasoning
        if content_type == 'tutorial' and optimal_intensity < 0.6:
            reasoning.append("Subtle effects maintain focus on educational content")
        elif content_type == 'music' and optimal_intensity > 0.7:
            reasoning.append("Strong effects complement musical content")
        elif content_type == 'gaming' and optimal_intensity > 0.6:
            reasoning.append("Higher intensity suits gaming content's dynamic nature")
        
        # Effect-specific reasoning
        if effect.effect_type == EffectType.BLUR and optimal_intensity < 0.5:
            reasoning.append("Subtle blur maintains visual clarity")
        elif effect.effect_type == EffectType.COLOR_FILTER:
            reasoning.append("Color filter intensity balanced for aesthetic appeal")
        
        return reasoning
    
    def _store_optimization_result(self, effect: EffectApplication,
                                 context: Dict[str, Any], result: OptimizationResult):
        """Store optimization result for learning"""
        key = self._get_context_key(effect.effect_type, context)
        
        if key not in self.optimization_history:
            self.optimization_history[key] = []
        
        self.optimization_history[key].append({
            'effect': effect,
            'context': context,
            'result': result,
            'timestamp': np.datetime64('now')
        })
        
        # Store performance curve
        self.performance_curves[key] = result.performance_curve
        
        # Limit history size
        if len(self.optimization_history[key]) > 100:
            self.optimization_history[key] = self.optimization_history[key][-100:]
    
    def learn_from_actual_performance(self, effect: EffectApplication,
                                    context: Dict[str, Any],
                                    actual_metrics: EngagementMetrics,
                                    objective: OptimizationObjective):
        """Learn from actual performance results"""
        # Extract target performance based on objective
        if objective == OptimizationObjective.VIRAL_SCORE:
            target_performance = actual_metrics.viral_score
        elif objective == OptimizationObjective.RETENTION:
            target_performance = actual_metrics.retention_rate
        elif objective == OptimizationObjective.COMPLETION:
            target_performance = actual_metrics.completion_rate
        elif objective == OptimizationObjective.ENGAGEMENT:
            target_performance = actual_metrics.platform_engagement
        else:  # BALANCED
            target_performance = np.mean([
                actual_metrics.viral_score,
                actual_metrics.retention_rate,
                actual_metrics.completion_rate,
                actual_metrics.platform_engagement
            ])
        
        # Prepare training data
        context_features = self._extract_context_features(context)
        effect_id = torch.LongTensor([self.effect_to_id[effect.effect_type.value]]).to(self.device)
        intensity = torch.FloatTensor([effect.intensity]).to(self.device)
        target = torch.FloatTensor([target_performance]).to(self.device)
        
        # Train model
        self.model.train()
        self.optimizer.zero_grad()
        
        performance_pred, _ = self.model(
            effect_id,
            context_features.unsqueeze(0),
            intensity
        )
        
        loss = self.criterion(performance_pred, target.unsqueeze(0))
        loss.backward()
        self.optimizer.step()
        
        logger.info(f"Updated model with actual performance: {target_performance:.3f}")
    
    def get_intensity_insights(self, effect_type: EffectType,
                             context: Dict[str, Any]) -> Dict[str, Any]:
        """Get insights about intensity optimization for effect"""
        key = self._get_context_key(effect_type, context)
        history = self.optimization_history.get(key, [])
        
        insights = {
            'effect_type': effect_type.value,
            'context': context,
            'optimization_history_count': len(history),
            'recommended_range': self.default_ranges.get(effect_type),
            'historical_optima': [],
            'performance_trends': {}
        }
        
        if history:
            # Extract historical optimal intensities
            optimal_intensities = [entry['result'].optimal_intensity for entry in history]
            insights['historical_optima'] = {
                'mean': np.mean(optimal_intensities),
                'std': np.std(optimal_intensities),
                'min': np.min(optimal_intensities),
                'max': np.max(optimal_intensities),
                'recent_trend': optimal_intensities[-5:] if len(optimal_intensities) >= 5 else optimal_intensities
            }
            
            # Performance trends
            predicted_performances = [entry['result'].predicted_performance for entry in history]
            insights['performance_trends'] = {
                'mean_predicted': np.mean(predicted_performances),
                'improvement_trend': np.polyfit(range(len(predicted_performances)), predicted_performances, 1)[0]
            }
        
        return insights
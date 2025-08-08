"""
Virality Scoring System
======================

Scores content for viral potential using synchronized multi-modal patterns.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import logging
from collections import defaultdict

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from ..security.adversarial_detector import AdversarialDetector
from backend.core.security.audit_logger import get_audit_logger

logger = logging.getLogger(__name__)


class ViralityFactor(Enum):
    """Factors contributing to virality."""
    NOVELTY = "novelty"
    EMOTIONAL_INTENSITY = "emotional_intensity"
    RELATABILITY = "relatability"
    SURPRISE_ELEMENT = "surprise_element"
    TIMING_PERFECTION = "timing_perfection"
    SOCIAL_PROOF = "social_proof"
    MEMETIC_POTENTIAL = "memetic_potential"
    SHAREABILITY = "shareability"
    HOOK_STRENGTH = "hook_strength"
    CULTURAL_RELEVANCE = "cultural_relevance"


@dataclass
class ViralityScore:
    """Comprehensive virality score."""
    overall_score: float
    factor_scores: Dict[str, float]
    confidence_level: float
    viral_probability: float
    time_to_viral: Optional[float]
    peak_viral_moment: Optional[float]
    risk_factors: List[str]
    amplification_factors: List[str]
    recommendations: List[str]


@dataclass
class ViralityContext:
    """Context for virality scoring."""
    platform_type: str
    target_audience: str
    content_category: str
    cultural_context: str
    timing_context: str
    competitive_landscape: str


class NoveltyDetector(nn.Module):
    """Detect novelty and uniqueness in content."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Novelty scoring network
        self.novelty_scorer = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Uniqueness detector
        self.uniqueness_detector = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Trend deviation detector
        self.trend_deviation = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Tanh()  # Can be positive or negative deviation
        )
    
    def forward(self, features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Detect novelty factors."""
        novelty_score = self.novelty_scorer(features)
        uniqueness_score = self.uniqueness_detector(features)
        trend_dev = self.trend_deviation(features)
        
        return {
            'novelty_score': novelty_score,
            'uniqueness_score': uniqueness_score,
            'trend_deviation': trend_dev
        }


class EmotionalIntensityAnalyzer(nn.Module):
    """Analyze emotional intensity for viral potential."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Emotional intensity predictor
        self.intensity_predictor = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Emotional range analyzer
        self.range_analyzer = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Emotional peak detector
        self.peak_detector = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze emotional intensity."""
        intensity = self.intensity_predictor(features)
        emotional_range = self.range_analyzer(features)
        peak_score = self.peak_detector(features)
        
        return {
            'emotional_intensity': intensity,
            'emotional_range': emotional_range,
            'emotional_peak': peak_score
        }


class MemePotentialAnalyzer(nn.Module):
    """Analyze memetic potential of content."""
    
    def __init__(self, feature_dim: int):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Meme potential predictor
        self.meme_predictor = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Remixability scorer
        self.remix_scorer = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Template potential
        self.template_potential = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze meme potential."""
        meme_score = self.meme_predictor(features)
        remix_score = self.remix_scorer(features)
        template_score = self.template_potential(features)
        
        return {
            'meme_potential': meme_score,
            'remixability': remix_score,
            'template_potential': template_score
        }


class ViralityScorer(BaseModel):
    """Comprehensive virality scoring system."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Configuration
        self.feature_dim = self.config.get('custom_params', {}).get('feature_dim', 128)
        self.multi_modal_dim = self.config.get('custom_params', {}).get('multi_modal_dim', 896)
        
        # Build virality models
        self._build_virality_models()
        
        # Virality database
        self.viral_patterns = []
        self.virality_statistics = defaultdict(list)
        
        # Security
        self.adversarial_detector = AdversarialDetector(
            sensitivity=0.8,
            enable_statistical_checks=True
        )
        self.audit_logger = get_audit_logger()
        
        # Initialize
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="ViralityScorer",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Virality scoring using synchronized patterns",
            input_shape=(896,),
            output_dim=128,
            feature_dim=128,
            hidden_dims=[512, 256, 128],
            dropout_rate=0.1,
            custom_params={
                'feature_dim': 128,
                'multi_modal_dim': 896,
                'viral_threshold': 0.8,
                'confidence_threshold': 0.7,
                'time_horizon': 168.0,  # 1 week in hours
                'viral_factors_weight': {
                    'novelty': 0.15,
                    'emotional_intensity': 0.20,
                    'relatability': 0.12,
                    'surprise_element': 0.10,
                    'timing_perfection': 0.08,
                    'memetic_potential': 0.15,
                    'shareability': 0.12,
                    'hook_strength': 0.08
                }
            }
        )
    
    def _build_virality_models(self):
        """Build virality scoring models."""
        # Multi-modal feature fusion
        self.feature_fusion = nn.Sequential(
            nn.Linear(self.multi_modal_dim, 512),
            nn.ReLU(),
            nn.BatchNorm1d(512),
            nn.Dropout(0.1),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, self.feature_dim)
        )
        
        # Virality factor analyzers
        self.novelty_detector = NoveltyDetector(self.feature_dim)
        self.emotional_analyzer = EmotionalIntensityAnalyzer(self.feature_dim)
        self.meme_analyzer = MemePotentialAnalyzer(self.feature_dim)
        
        # Relatability predictor
        self.relatability_predictor = nn.Sequential(
            nn.Linear(self.feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Surprise element detector
        self.surprise_detector = nn.Sequential(
            nn.Linear(self.feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Timing perfection scorer
        self.timing_scorer = nn.Sequential(
            nn.Linear(self.feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Shareability predictor
        self.shareability_predictor = nn.Sequential(
            nn.Linear(self.feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Hook strength analyzer
        self.hook_analyzer = nn.Sequential(
            nn.Linear(self.feature_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Overall virality predictor
        self.virality_predictor = nn.Sequential(
            nn.Linear(self.feature_dim + 10, 256),  # +10 for factor scores
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.1),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Confidence predictor
        self.confidence_predictor = nn.Sequential(
            nn.Linear(self.feature_dim + 10, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Time to viral predictor
        self.time_predictor = nn.Sequential(
            nn.Linear(self.feature_dim + 10, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()  # Normalized time (0-1)
        )
        
        # Peak moment predictor
        self.peak_predictor = nn.Sequential(
            nn.Linear(self.feature_dim + 10, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, multi_modal_features: torch.Tensor,
                context: Optional[ViralityContext] = None) -> Dict[str, torch.Tensor]:
        """Forward pass for virality scoring."""
        # Security validation
        is_safe, security_report = self.adversarial_detector.validate_input(multi_modal_features)
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'virality_scoring',
                True
            )
        
        # Fuse features
        fused_features = self.feature_fusion(multi_modal_features)
        
        # Analyze virality factors
        novelty_outputs = self.novelty_detector(fused_features)
        emotional_outputs = self.emotional_analyzer(fused_features)
        meme_outputs = self.meme_analyzer(fused_features)
        
        # Individual factor predictions
        relatability_score = self.relatability_predictor(fused_features)
        surprise_score = self.surprise_detector(fused_features)
        timing_score = self.timing_scorer(fused_features)
        shareability_score = self.shareability_predictor(fused_features)
        hook_score = self.hook_analyzer(fused_features)
        
        # Combine all factor scores
        factor_scores = torch.cat([
            novelty_outputs['novelty_score'],
            emotional_outputs['emotional_intensity'],
            relatability_score,
            surprise_score,
            timing_score,
            meme_outputs['meme_potential'],
            shareability_score,
            hook_score,
            novelty_outputs['uniqueness_score'],
            emotional_outputs['emotional_peak']
        ], dim=-1)
        
        # Overall virality prediction
        virality_input = torch.cat([fused_features, factor_scores], dim=-1)
        overall_virality = self.virality_predictor(virality_input)
        
        # Confidence prediction
        confidence_score = self.confidence_predictor(virality_input)
        
        # Time to viral prediction
        time_to_viral = self.time_predictor(virality_input)
        
        # Peak moment prediction
        peak_moment = self.peak_predictor(virality_input)
        
        return {
            'overall_virality': overall_virality,
            'confidence_score': confidence_score,
            'time_to_viral': time_to_viral,
            'peak_moment': peak_moment,
            'novelty_score': novelty_outputs['novelty_score'],
            'emotional_intensity': emotional_outputs['emotional_intensity'],
            'relatability_score': relatability_score,
            'surprise_score': surprise_score,
            'timing_score': timing_score,
            'meme_potential': meme_outputs['meme_potential'],
            'shareability_score': shareability_score,
            'hook_score': hook_score,
            'uniqueness_score': novelty_outputs['uniqueness_score'],
            'emotional_peak': emotional_outputs['emotional_peak'],
            'fused_features': fused_features,
            'security_validated': is_safe
        }
    
    def score_virality(self, multi_modal_features: torch.Tensor,
                      context: Optional[ViralityContext] = None) -> ViralityScore:
        """Score content for viral potential."""
        self.eval()
        with torch.no_grad():
            outputs = self.forward(multi_modal_features, context)
        
        # Extract factor scores
        factor_scores = {
            'novelty': outputs['novelty_score'].item(),
            'emotional_intensity': outputs['emotional_intensity'].item(),
            'relatability': outputs['relatability_score'].item(),
            'surprise_element': outputs['surprise_score'].item(),
            'timing_perfection': outputs['timing_score'].item(),
            'memetic_potential': outputs['meme_potential'].item(),
            'shareability': outputs['shareability_score'].item(),
            'hook_strength': outputs['hook_score'].item()
        }
        
        # Calculate weighted overall score
        weights = self.config.get('custom_params', {}).get('viral_factors_weight', {})
        weighted_score = sum(
            factor_scores.get(factor, 0) * weights.get(factor, 1.0/len(factor_scores))
            for factor in factor_scores.keys()
        )
        
        # Time predictions
        time_horizon = self.config.get('custom_params', {}).get('time_horizon', 168.0)
        time_to_viral = outputs['time_to_viral'].item() * time_horizon if outputs['time_to_viral'].item() > 0.1 else None
        peak_viral_moment = outputs['peak_moment'].item() * time_horizon if outputs['peak_moment'].item() > 0.1 else None
        
        # Analyze risks and amplification factors
        risk_factors = self._identify_risk_factors(factor_scores)
        amplification_factors = self._identify_amplification_factors(factor_scores)
        
        # Generate recommendations
        recommendations = self._generate_virality_recommendations(factor_scores, context)
        
        return ViralityScore(
            overall_score=weighted_score,
            factor_scores=factor_scores,
            confidence_level=outputs['confidence_score'].item(),
            viral_probability=outputs['overall_virality'].item(),
            time_to_viral=time_to_viral,
            peak_viral_moment=peak_viral_moment,
            risk_factors=risk_factors,
            amplification_factors=amplification_factors,
            recommendations=recommendations
        )
    
    def _identify_risk_factors(self, factor_scores: Dict[str, float]) -> List[str]:
        """Identify factors that might limit viral potential."""
        risk_factors = []
        threshold = 0.5
        
        if factor_scores['novelty'] < threshold:
            risk_factors.append("Low novelty - content may seem repetitive")
        
        if factor_scores['emotional_intensity'] < threshold:
            risk_factors.append("Low emotional impact - may not evoke strong reactions")
        
        if factor_scores['shareability'] < threshold:
            risk_factors.append("Low shareability - content may not encourage sharing")
        
        if factor_scores['hook_strength'] < threshold:
            risk_factors.append("Weak hook - may not capture initial attention")
        
        if factor_scores['timing_perfection'] < threshold:
            risk_factors.append("Poor timing - release timing may not be optimal")
        
        return risk_factors
    
    def _identify_amplification_factors(self, factor_scores: Dict[str, float]) -> List[str]:
        """Identify factors that could amplify viral potential."""
        amplification_factors = []
        threshold = 0.8
        
        if factor_scores['novelty'] > threshold:
            amplification_factors.append("High novelty - unique content stands out")
        
        if factor_scores['emotional_intensity'] > threshold:
            amplification_factors.append("Strong emotional impact - drives engagement")
        
        if factor_scores['memetic_potential'] > threshold:
            amplification_factors.append("High meme potential - encourages remixes")
        
        if factor_scores['relatability'] > threshold:
            amplification_factors.append("High relatability - broad audience appeal")
        
        if factor_scores['surprise_element'] > threshold:
            amplification_factors.append("Strong surprise element - creates buzz")
        
        return amplification_factors
    
    def _generate_virality_recommendations(self, 
                                         factor_scores: Dict[str, float],
                                         context: Optional[ViralityContext] = None) -> List[str]:
        """Generate recommendations for improving viral potential."""
        recommendations = []
        improvement_threshold = 0.7
        
        # Factor-specific recommendations
        if factor_scores['novelty'] < improvement_threshold:
            recommendations.append("Add unique elements to differentiate from existing content")
        
        if factor_scores['emotional_intensity'] < improvement_threshold:
            recommendations.append("Enhance emotional moments to create stronger reactions")
        
        if factor_scores['hook_strength'] < improvement_threshold:
            recommendations.append("Strengthen opening hook to capture immediate attention")
        
        if factor_scores['shareability'] < improvement_threshold:
            recommendations.append("Add elements that encourage sharing and discussion")
        
        if factor_scores['memetic_potential'] < improvement_threshold:
            recommendations.append("Create moments that can be easily remixed or referenced")
        
        # Context-specific recommendations
        if context:
            if context.platform_type == "tiktok" and factor_scores['timing_perfection'] < 0.8:
                recommendations.append("Optimize for TikTok's algorithm timing preferences")
            
            if context.target_audience == "gen_z" and factor_scores['relatability'] < 0.8:
                recommendations.append("Include more Gen Z-specific references and humor")
        
        # Combination recommendations
        high_emotion = factor_scores['emotional_intensity'] > 0.8
        low_shareability = factor_scores['shareability'] < 0.6
        
        if high_emotion and low_shareability:
            recommendations.append("Channel emotional intensity into shareable moments")
        
        return recommendations
    
    def predict_viral_trajectory(self, multi_modal_features: torch.Tensor,
                               time_points: List[float]) -> List[float]:
        """Predict viral trajectory over time."""
        virality_scores = []
        
        for time_point in time_points:
            # Modify features based on time (simplified)
            score = self.score_virality(multi_modal_features)
            
            # Apply time-based decay/growth
            time_factor = self._calculate_time_factor(time_point, score.time_to_viral, score.peak_viral_moment)
            adjusted_score = score.overall_score * time_factor
            
            virality_scores.append(adjusted_score)
        
        return virality_scores
    
    def _calculate_time_factor(self, current_time: float, 
                             time_to_viral: Optional[float],
                             peak_moment: Optional[float]) -> float:
        """Calculate time-based adjustment factor."""
        if time_to_viral is None or peak_moment is None:
            return 1.0
        
        # Simple viral curve model
        if current_time < time_to_viral:
            # Pre-viral growth
            return 0.1 + 0.4 * (current_time / time_to_viral)
        elif current_time < peak_moment:
            # Growth to peak
            progress = (current_time - time_to_viral) / (peak_moment - time_to_viral)
            return 0.5 + 0.5 * progress
        else:
            # Post-peak decay
            decay_rate = 0.95
            time_since_peak = current_time - peak_moment
            return max(0.1, 1.0 * (decay_rate ** time_since_peak))
    
    def compare_viral_potential(self, features_list: List[torch.Tensor]) -> Dict[str, Any]:
        """Compare viral potential across multiple content pieces."""
        if not features_list:
            return {'status': 'no_content'}
        
        scores = []
        for features in features_list:
            score = self.score_virality(features)
            scores.append(score)
        
        # Rank by viral potential
        ranked_scores = sorted(enumerate(scores), key=lambda x: x[1].overall_score, reverse=True)
        
        # Analysis
        comparison = {
            'content_count': len(features_list),
            'rankings': [{'index': idx, 'score': score.overall_score} for idx, score in ranked_scores],
            'best_content': {
                'index': ranked_scores[0][0],
                'score': ranked_scores[0][1].overall_score,
                'strongest_factors': [
                    factor for factor, value in ranked_scores[0][1].factor_scores.items()
                    if value > 0.8
                ]
            },
            'avg_viral_score': np.mean([score.overall_score for score in scores]),
            'score_variance': np.var([score.overall_score for score in scores])
        }
        
        return comparison
    
    def learn_from_viral_outcomes(self, features_list: List[torch.Tensor],
                                 actual_viral_success: List[bool]) -> Dict[str, Any]:
        """Learn from actual viral outcomes."""
        if len(features_list) != len(actual_viral_success):
            raise ValueError("Features and outcomes must have same length")
        
        # Make predictions
        predictions = []
        for features in features_list:
            score = self.score_virality(features)
            predictions.append(score.viral_probability > 0.8)
        
        # Calculate accuracy
        correct_predictions = sum(1 for pred, actual in zip(predictions, actual_viral_success) if pred == actual)
        accuracy = correct_predictions / len(predictions)
        
        # Analyze factors in successful vs unsuccessful content
        successful_features = [features_list[i] for i, success in enumerate(actual_viral_success) if success]
        unsuccessful_features = [features_list[i] for i, success in enumerate(actual_viral_success) if not success]
        
        learning_results = {
            'samples_analyzed': len(features_list),
            'prediction_accuracy': accuracy,
            'successful_content_count': sum(actual_viral_success),
            'factor_analysis': self._analyze_success_factors(successful_features, unsuccessful_features)
        }
        
        return learning_results
    
    def _analyze_success_factors(self, successful_features: List[torch.Tensor],
                               unsuccessful_features: List[torch.Tensor]) -> Dict[str, Any]:
        """Analyze factors that distinguish successful from unsuccessful content."""
        if not successful_features or not unsuccessful_features:
            return {}
        
        # Score both groups
        successful_scores = [self.score_virality(features) for features in successful_features]
        unsuccessful_scores = [self.score_virality(features) for features in unsuccessful_features]
        
        # Compare factor averages
        factor_comparison = {}
        for factor in ViralityFactor:
            factor_key = factor.value
            if factor_key in successful_scores[0].factor_scores:
                successful_avg = np.mean([score.factor_scores[factor_key] for score in successful_scores])
                unsuccessful_avg = np.mean([score.factor_scores[factor_key] for score in unsuccessful_scores])
                
                factor_comparison[factor_key] = {
                    'successful_avg': successful_avg,
                    'unsuccessful_avg': unsuccessful_avg,
                    'difference': successful_avg - unsuccessful_avg
                }
        
        # Find most discriminative factors
        most_discriminative = sorted(
            factor_comparison.items(),
            key=lambda x: abs(x[1]['difference']),
            reverse=True
        )[:3]
        
        return {
            'factor_comparison': factor_comparison,
            'most_discriminative_factors': [factor for factor, _ in most_discriminative]
        }
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for virality scoring."""
        # Forward pass
        outputs = self.forward(batch['multi_modal_features'])
        
        losses = {}
        total_loss = 0.0
        
        # Overall virality loss
        if 'virality_labels' in batch:
            virality_loss = F.binary_cross_entropy(
                outputs['overall_virality'].squeeze(),
                batch['virality_labels']
            )
            losses['virality_loss'] = virality_loss.item()
            total_loss += virality_loss
        
        # Individual factor losses
        factor_names = ['novelty', 'emotional_intensity', 'relatability', 'surprise', 
                       'timing', 'meme_potential', 'shareability', 'hook']
        
        for factor in factor_names:
            if f'{factor}_labels' in batch:
                factor_key = f'{factor}_score'
                if factor_key in outputs:
                    loss = F.binary_cross_entropy(
                        outputs[factor_key].squeeze(),
                        batch[f'{factor}_labels']
                    )
                    losses[f'{factor}_loss'] = loss.item()
                    total_loss += loss
        
        # Time prediction losses
        if 'time_to_viral_labels' in batch:
            time_loss = F.mse_loss(
                outputs['time_to_viral'].squeeze(),
                batch['time_to_viral_labels']
            )
            losses['time_loss'] = time_loss.item()
            total_loss += time_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        if total_loss > 0:
            total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for virality scoring."""
        return self.train_step(batch)
"""
Shareability Scorer

Calculates overall shareability score for transcripts by analyzing
multiple factors that contribute to viral sharing behavior.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import List, Dict, Any, Tuple, Optional
import logging
from dataclasses import dataclass

from ..core.base_model import BaseModel
from ..core.interfaces import ModelInterface

logger = logging.getLogger(__name__)


@dataclass
class ShareabilityFactors:
    """Factors that influence shareability"""
    emotional_impact: float
    relatability: float
    novelty: float
    practical_value: float
    social_currency: float
    narrative_quality: float
    controversy_level: float
    clarity: float


class ShareabilityPredictionModel(nn.Module):
    """Neural network for shareability prediction"""
    
    def __init__(self, input_features: int = 50):
        super().__init__()
        self.fc1 = nn.Linear(input_features, 128)
        self.fc2 = nn.Linear(128, 64)
        self.fc3 = nn.Linear(64, 32)
        
        # Output heads
        self.shareability_scorer = nn.Linear(32, 1)
        self.virality_predictor = nn.Linear(32, 1)
        self.platform_scorers = nn.ModuleDict({
            'tiktok': nn.Linear(32, 1),
            'youtube': nn.Linear(32, 1),
            'instagram': nn.Linear(32, 1),
            'twitter': nn.Linear(32, 1)
        })
        
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(0.3)
        self.sigmoid = nn.Sigmoid()
        
    def forward(self, x):
        x = self.dropout(self.relu(self.fc1(x)))
        x = self.dropout(self.relu(self.fc2(x)))
        features = self.relu(self.fc3(x))
        
        shareability = self.sigmoid(self.shareability_scorer(features))
        virality = self.sigmoid(self.virality_predictor(features))
        
        platform_scores = {}
        for platform, scorer in self.platform_scorers.items():
            platform_scores[platform] = self.sigmoid(scorer(features))
            
        return shareability, virality, platform_scores


class ShareabilityScorer(BaseModel):
    """
    Scores transcript shareability based on multiple factors
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        self.model = ShareabilityPredictionModel()
        self.shareability_weights = self._initialize_weights()
        self.platform_preferences = self._initialize_platform_preferences()
        
    def _initialize_weights(self) -> Dict[str, float]:
        """Initialize factor weights"""
        return {
            'emotional_impact': 0.20,
            'relatability': 0.15,
            'novelty': 0.15,
            'practical_value': 0.15,
            'social_currency': 0.15,
            'narrative_quality': 0.10,
            'controversy_level': 0.05,
            'clarity': 0.05
        }
        
    def _initialize_platform_preferences(self) -> Dict[str, Dict[str, float]]:
        """Initialize platform-specific shareability preferences"""
        return {
            'tiktok': {
                'emotional_impact': 1.3,
                'relatability': 1.2,
                'novelty': 1.4,
                'practical_value': 0.8,
                'social_currency': 1.5,
                'narrative_quality': 0.9,
                'controversy_level': 1.1,
                'clarity': 0.9
            },
            'youtube': {
                'emotional_impact': 1.0,
                'relatability': 1.1,
                'novelty': 1.0,
                'practical_value': 1.4,
                'social_currency': 0.9,
                'narrative_quality': 1.3,
                'controversy_level': 0.8,
                'clarity': 1.2
            },
            'instagram': {
                'emotional_impact': 1.4,
                'relatability': 1.3,
                'novelty': 1.1,
                'practical_value': 1.0,
                'social_currency': 1.4,
                'narrative_quality': 1.0,
                'controversy_level': 0.7,
                'clarity': 1.1
            },
            'twitter': {
                'emotional_impact': 1.1,
                'relatability': 1.0,
                'novelty': 1.3,
                'practical_value': 0.9,
                'social_currency': 1.2,
                'narrative_quality': 0.8,
                'controversy_level': 1.5,
                'clarity': 1.0
            }
        }
        
    def calculate_shareability(self, transcript: str, 
                             analysis_results: Dict[str, Any],
                             platform: str = 'general') -> Dict[str, Any]:
        """
        Calculate comprehensive shareability score
        
        Args:
            transcript: Full transcript text
            analysis_results: Results from other analyzers
            platform: Target platform
            
        Returns:
            Shareability analysis
        """
        logger.info(f"Calculating shareability score for platform: {platform}")
        
        # Extract shareability factors
        factors = self._extract_shareability_factors(transcript, analysis_results)
        
        # Calculate base shareability score
        base_score = self._calculate_base_score(factors)
        
        # Apply platform adjustments
        platform_score = self._apply_platform_adjustments(base_score, factors, platform)
        
        # Predict virality potential
        virality_prediction = self._predict_virality(factors, platform)
        
        # Generate shareability insights
        insights = self._generate_insights(factors, platform_score)
        
        # Create improvement recommendations
        recommendations = self._generate_recommendations(factors, platform)
        
        return {
            'overall_score': platform_score,
            'base_score': base_score,
            'factors': self._factors_to_dict(factors),
            'virality_prediction': virality_prediction,
            'platform_optimization': {
                'platform': platform,
                'adjusted_score': platform_score,
                'key_strengths': self._identify_strengths(factors, platform),
                'improvement_areas': self._identify_weaknesses(factors, platform)
            },
            'insights': insights,
            'recommendations': recommendations,
            'share_triggers': self._identify_share_triggers(transcript, analysis_results)
        }
        
    def _extract_shareability_factors(self, transcript: str, 
                                    analysis_results: Dict[str, Any]) -> ShareabilityFactors:
        """Extract shareability factors from analysis"""
        # Emotional impact from sentiment and emotion analysis
        emotional_impact = self._calculate_emotional_impact(analysis_results)
        
        # Relatability from common experiences and universal themes
        relatability = self._calculate_relatability(transcript, analysis_results)
        
        # Novelty from unique content and trending terms
        novelty = self._calculate_novelty(transcript, analysis_results)
        
        # Practical value from tips, tutorials, information
        practical_value = self._calculate_practical_value(transcript, analysis_results)
        
        # Social currency from making sharer look good
        social_currency = self._calculate_social_currency(transcript, analysis_results)
        
        # Narrative quality from story structure
        narrative_quality = self._calculate_narrative_quality(transcript, analysis_results)
        
        # Controversy level (can drive shares but risky)
        controversy_level = self._calculate_controversy(transcript)
        
        # Clarity from readability and comprehension
        clarity = self._calculate_clarity(transcript, analysis_results)
        
        return ShareabilityFactors(
            emotional_impact=emotional_impact,
            relatability=relatability,
            novelty=novelty,
            practical_value=practical_value,
            social_currency=social_currency,
            narrative_quality=narrative_quality,
            controversy_level=controversy_level,
            clarity=clarity
        )
        
    def _calculate_emotional_impact(self, analysis_results: Dict[str, Any]) -> float:
        """Calculate emotional impact score"""
        score = 0.5  # Base score
        
        # Check for emotional words (if available from EngagementWordMapper)
        if 'engagement_words' in analysis_results:
            emotional_words = [w for w in analysis_results['engagement_words'] 
                             if w.get('sentiment') in ['positive', 'negative']]
            if emotional_words:
                avg_engagement = np.mean([w['engagement_score'] for w in emotional_words])
                score = avg_engagement
                
        # Check for emotional moments (if available from KeyMomentHighlighter)
        if 'key_moments' in analysis_results:
            emotional_moments = [m for m in analysis_results['key_moments'] 
                               if m['type'] == 'emotional_peak']
            if emotional_moments:
                score += 0.2 * min(len(emotional_moments) / 3, 1.0)
                
        return min(1.0, score)
        
    def _calculate_relatability(self, transcript: str, 
                              analysis_results: Dict[str, Any]) -> float:
        """Calculate relatability score"""
        score = 0.5
        
        # Check for personal pronouns and inclusive language
        personal_words = ['we', 'us', 'you', 'your', 'our']
        text_lower = transcript.lower()
        personal_count = sum(text_lower.count(word) for word in personal_words)
        word_count = len(transcript.split())
        
        if word_count > 0:
            personal_ratio = personal_count / word_count
            score += personal_ratio * 2  # Weight personal language
            
        # Check for common experiences
        common_phrases = ['we all', 'everyone', 'most people', 'you know when',
                         'that moment when', 'we\'ve all been there']
        common_count = sum(1 for phrase in common_phrases if phrase in text_lower)
        score += common_count * 0.1
        
        return min(1.0, score)
        
    def _calculate_novelty(self, transcript: str, 
                         analysis_results: Dict[str, Any]) -> float:
        """Calculate novelty score"""
        score = 0.3  # Base score
        
        # Check for trending terms (if available)
        if 'trending_terms' in analysis_results:
            trending_count = len(analysis_results['trending_terms'].get('trending_terms_found', []))
            score += min(trending_count * 0.1, 0.3)
            
        # Check for unique/surprising elements
        surprise_words = ['never', 'first', 'only', 'unique', 'exclusive',
                         'revealed', 'secret', 'discovered', 'breakthrough']
        text_lower = transcript.lower()
        surprise_count = sum(1 for word in surprise_words if word in text_lower)
        score += min(surprise_count * 0.1, 0.3)
        
        # Check for statistics or specific numbers
        import re
        numbers = re.findall(r'\b\d+(?:\.\d+)?%?\b', transcript)
        if numbers:
            score += 0.1  # Facts and figures add novelty
            
        return min(1.0, score)
        
    def _calculate_practical_value(self, transcript: str, 
                                 analysis_results: Dict[str, Any]) -> float:
        """Calculate practical value score"""
        score = 0.2  # Base score
        
        # Check for instructional language
        instructional_words = ['how to', 'tutorial', 'guide', 'tips', 'tricks',
                             'steps', 'method', 'technique', 'learn', 'teach']
        text_lower = transcript.lower()
        instructional_count = sum(1 for word in instructional_words if word in text_lower)
        score += min(instructional_count * 0.15, 0.4)
        
        # Check for actionable content
        action_words = ['try', 'do', 'make', 'create', 'build', 'improve',
                       'change', 'start', 'stop', 'avoid']
        action_count = sum(1 for word in action_words if word in text_lower)
        score += min(action_count * 0.05, 0.2)
        
        # Check for lists or numbered content
        if any(marker in transcript for marker in ['1.', '2.', '•', '-', 'first', 'second']):
            score += 0.2  # Structured content is more practical
            
        return min(1.0, score)
        
    def _calculate_social_currency(self, transcript: str, 
                                 analysis_results: Dict[str, Any]) -> float:
        """Calculate social currency score"""
        score = 0.4  # Base score
        
        # Check for insider knowledge or exclusive content
        exclusive_words = ['exclusive', 'insider', 'secret', 'behind the scenes',
                          'never before', 'first look', 'leaked', 'revealed']
        text_lower = transcript.lower()
        exclusive_count = sum(1 for word in exclusive_words if word in text_lower)
        score += min(exclusive_count * 0.15, 0.3)
        
        # Check for remarkable or impressive content
        impressive_words = ['amazing', 'incredible', 'unbelievable', 'mind-blowing',
                          'revolutionary', 'game-changing', 'breakthrough']
        impressive_count = sum(1 for word in impressive_words if word in text_lower)
        score += min(impressive_count * 0.1, 0.2)
        
        # Check for humor (makes sharer look funny)
        humor_indicators = ['lol', 'haha', 'funny', 'hilarious', 'joke', 'comedy']
        if any(indicator in text_lower for indicator in humor_indicators):
            score += 0.1
            
        return min(1.0, score)
        
    def _calculate_narrative_quality(self, transcript: str, 
                                   analysis_results: Dict[str, Any]) -> float:
        """Calculate narrative quality score"""
        score = 0.5  # Base score
        
        # Check for story elements
        story_words = ['once', 'then', 'after', 'before', 'finally', 'suddenly',
                      'meanwhile', 'however', 'but then', 'in the end']
        text_lower = transcript.lower()
        story_count = sum(1 for word in story_words if word in text_lower)
        score += min(story_count * 0.05, 0.2)
        
        # Check for character/personal elements
        if any(pronoun in text_lower for pronoun in ['i', 'me', 'my', 'he', 'she', 'they']):
            score += 0.1  # Personal stories are more engaging
            
        # Check for beginning, middle, end structure
        if 'key_moments' in analysis_results:
            moments = analysis_results['key_moments']
            if any(m['type'] == 'climax' for m in moments):
                score += 0.2  # Has dramatic arc
                
        return min(1.0, score)
        
    def _calculate_controversy(self, transcript: str) -> float:
        """Calculate controversy level (moderate controversy can increase shares)"""
        score = 0.0
        
        # Controversial topics/words
        controversial_words = ['controversial', 'debate', 'unpopular opinion',
                             'hot take', 'disagree', 'wrong', 'myth', 'truth']
        text_lower = transcript.lower()
        controversial_count = sum(1 for word in controversial_words if word in text_lower)
        score = min(controversial_count * 0.2, 0.8)  # Cap at 0.8 to avoid extreme
        
        return score
        
    def _calculate_clarity(self, transcript: str, 
                         analysis_results: Dict[str, Any]) -> float:
        """Calculate clarity score"""
        # Start with base score
        score = 0.7
        
        # Check average sentence length
        sentences = transcript.split('.')
        avg_sentence_length = np.mean([len(s.split()) for s in sentences if s.strip()])
        
        if avg_sentence_length > 25:
            score -= 0.2  # Long sentences reduce clarity
        elif avg_sentence_length < 10:
            score += 0.1  # Short sentences increase clarity
            
        # Check for complex words
        words = transcript.split()
        complex_words = [w for w in words if len(w) > 10]
        complexity_ratio = len(complex_words) / max(len(words), 1)
        score -= complexity_ratio * 2  # Penalize complexity
        
        return max(0.0, min(1.0, score))
        
    def _calculate_base_score(self, factors: ShareabilityFactors) -> float:
        """Calculate base shareability score"""
        score = 0.0
        
        # Apply weights to each factor
        factor_dict = self._factors_to_dict(factors)
        for factor_name, factor_value in factor_dict.items():
            weight = self.shareability_weights.get(factor_name, 0.1)
            score += factor_value * weight
            
        return score
        
    def _apply_platform_adjustments(self, base_score: float, 
                                  factors: ShareabilityFactors,
                                  platform: str) -> float:
        """Apply platform-specific adjustments"""
        if platform not in self.platform_preferences:
            return base_score
            
        adjustments = self.platform_preferences[platform]
        adjusted_score = 0.0
        
        factor_dict = self._factors_to_dict(factors)
        for factor_name, factor_value in factor_dict.items():
            weight = self.shareability_weights.get(factor_name, 0.1)
            adjustment = adjustments.get(factor_name, 1.0)
            adjusted_score += factor_value * weight * adjustment
            
        return min(1.0, adjusted_score)
        
    def _predict_virality(self, factors: ShareabilityFactors, 
                        platform: str) -> Dict[str, Any]:
        """Predict virality potential"""
        # Create feature vector
        features = self._factors_to_feature_vector(factors)
        
        # Get model predictions
        with torch.no_grad():
            shareability, virality, platform_scores = self.model(features)
            
        return {
            'virality_score': virality.item(),
            'shareability_confidence': shareability.item(),
            'platform_scores': {k: v.item() for k, v in platform_scores.items()},
            'viral_likelihood': self._classify_viral_likelihood(virality.item())
        }
        
    def _classify_viral_likelihood(self, score: float) -> str:
        """Classify viral likelihood based on score"""
        if score > 0.8:
            return 'very_high'
        elif score > 0.6:
            return 'high'
        elif score > 0.4:
            return 'moderate'
        elif score > 0.2:
            return 'low'
        else:
            return 'very_low'
            
    def _factors_to_dict(self, factors: ShareabilityFactors) -> Dict[str, float]:
        """Convert factors to dictionary"""
        return {
            'emotional_impact': factors.emotional_impact,
            'relatability': factors.relatability,
            'novelty': factors.novelty,
            'practical_value': factors.practical_value,
            'social_currency': factors.social_currency,
            'narrative_quality': factors.narrative_quality,
            'controversy_level': factors.controversy_level,
            'clarity': factors.clarity
        }
        
    def _factors_to_feature_vector(self, factors: ShareabilityFactors) -> torch.Tensor:
        """Convert factors to feature vector for ML model"""
        factor_values = list(self._factors_to_dict(factors).values())
        
        # Add additional features
        features = factor_values + [
            np.mean(factor_values),  # Average factor
            np.std(factor_values),   # Factor variance
            max(factor_values),      # Peak factor
            min(factor_values)       # Weakest factor
        ]
        
        # Pad to expected size
        while len(features) < 50:
            features.append(0.0)
            
        return torch.tensor([features[:50]], dtype=torch.float32)
        
    def _identify_strengths(self, factors: ShareabilityFactors, 
                          platform: str) -> List[str]:
        """Identify shareability strengths"""
        strengths = []
        factor_dict = self._factors_to_dict(factors)
        
        # Find factors above 0.7
        for factor_name, value in factor_dict.items():
            if value > 0.7:
                if factor_name == 'emotional_impact':
                    strengths.append("Strong emotional resonance")
                elif factor_name == 'relatability':
                    strengths.append("Highly relatable content")
                elif factor_name == 'novelty':
                    strengths.append("Fresh and unique perspective")
                elif factor_name == 'practical_value':
                    strengths.append("Valuable practical information")
                elif factor_name == 'social_currency':
                    strengths.append("Makes sharer look good")
                elif factor_name == 'narrative_quality':
                    strengths.append("Compelling storytelling")
                    
        return strengths[:3]  # Top 3 strengths
        
    def _identify_weaknesses(self, factors: ShareabilityFactors, 
                           platform: str) -> List[str]:
        """Identify areas for improvement"""
        weaknesses = []
        factor_dict = self._factors_to_dict(factors)
        
        # Find factors below 0.4
        for factor_name, value in factor_dict.items():
            if value < 0.4:
                if factor_name == 'emotional_impact':
                    weaknesses.append("Lacks emotional connection")
                elif factor_name == 'relatability':
                    weaknesses.append("Could be more relatable")
                elif factor_name == 'novelty':
                    weaknesses.append("Needs more unique elements")
                elif factor_name == 'practical_value':
                    weaknesses.append("Add actionable takeaways")
                elif factor_name == 'social_currency':
                    weaknesses.append("Include share-worthy moments")
                elif factor_name == 'narrative_quality':
                    weaknesses.append("Improve story structure")
                    
        return weaknesses[:3]  # Top 3 weaknesses
        
    def _generate_insights(self, factors: ShareabilityFactors, 
                         score: float) -> List[str]:
        """Generate shareability insights"""
        insights = []
        factor_dict = self._factors_to_dict(factors)
        
        # Overall assessment
        if score > 0.8:
            insights.append("Excellent shareability potential - likely to go viral")
        elif score > 0.6:
            insights.append("Good shareability - optimize key factors for virality")
        elif score > 0.4:
            insights.append("Moderate shareability - significant improvements needed")
        else:
            insights.append("Low shareability - major revisions recommended")
            
        # Specific insights
        if factors.emotional_impact > factors.practical_value + 0.3:
            insights.append("Emotion-driven content - leverage feelings for shares")
        elif factors.practical_value > factors.emotional_impact + 0.3:
            insights.append("Value-driven content - emphasize usefulness")
            
        if factors.controversy_level > 0.6:
            insights.append("Controversial elements may boost shares but monitor reactions")
            
        return insights
        
    def _generate_recommendations(self, factors: ShareabilityFactors, 
                                platform: str) -> List[str]:
        """Generate improvement recommendations"""
        recommendations = []
        factor_dict = self._factors_to_dict(factors)
        
        # Find lowest factors
        sorted_factors = sorted(factor_dict.items(), key=lambda x: x[1])
        
        for factor_name, value in sorted_factors[:3]:
            if value < 0.6:
                if factor_name == 'emotional_impact':
                    recommendations.append("Add personal stories or emotional moments")
                elif factor_name == 'relatability':
                    recommendations.append("Use more 'we' language and common experiences")
                elif factor_name == 'novelty':
                    recommendations.append("Include surprising facts or unique perspectives")
                elif factor_name == 'practical_value':
                    recommendations.append("Add clear takeaways or action steps")
                elif factor_name == 'social_currency':
                    recommendations.append("Include exclusive insights or impressive stats")
                elif factor_name == 'narrative_quality':
                    recommendations.append("Structure content with clear beginning, middle, end")
                elif factor_name == 'clarity':
                    recommendations.append("Simplify language and shorten sentences")
                    
        # Platform-specific recommendations
        if platform == 'tiktok' and factors.emotional_impact < 0.6:
            recommendations.append("TikTok thrives on emotion - add more feeling")
        elif platform == 'linkedin' and factors.practical_value < 0.6:
            recommendations.append("LinkedIn users want professional value - add insights")
            
        return recommendations
        
    def _identify_share_triggers(self, transcript: str, 
                               analysis_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify specific moments that trigger sharing"""
        triggers = []
        
        # Check for quotable moments
        sentences = transcript.split('.')
        for sentence in sentences:
            if len(sentence.split()) < 15 and any(
                indicator in sentence.lower() 
                for indicator in ['always', 'never', 'everyone', 'truth', 'secret']
            ):
                triggers.append({
                    'type': 'quotable',
                    'text': sentence.strip(),
                    'reason': 'Short, memorable statement'
                })
                
        # Check for surprising statistics
        import re
        stats = re.findall(r'(\d+(?:\.\d+)?%)', transcript)
        for stat in stats[:3]:  # Top 3 stats
            context_start = transcript.find(stat)
            context = transcript[max(0, context_start-50):context_start+50]
            triggers.append({
                'type': 'statistic',
                'text': context,
                'reason': f'Surprising statistic: {stat}'
            })
            
        # Check for emotional peaks from analysis
        if 'key_moments' in analysis_results:
            emotional_moments = [m for m in analysis_results['key_moments'] 
                               if m['type'] == 'emotional_peak']
            for moment in emotional_moments[:2]:
                triggers.append({
                    'type': 'emotional',
                    'text': moment['text'],
                    'reason': 'Strong emotional moment'
                })
                
        return triggers
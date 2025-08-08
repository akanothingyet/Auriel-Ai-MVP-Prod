"""
Cross-Platform Learner
======================

Advanced learning system that transfers knowledge between platforms to optimize
content performance across multiple social media platforms simultaneously.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import logging
from collections import defaultdict, deque
import json

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig
from .algorithm_understanding import Platform
from .audience_behavior_analyzer import AudienceSegment, ContentCategory
from .feature_preferences_analyzer import FeatureType

logger = logging.getLogger(__name__)


class TransferType(Enum):
    """Types of cross-platform knowledge transfer."""
    FEATURE_TRANSFER = "feature_transfer"
    PATTERN_TRANSFER = "pattern_transfer"
    AUDIENCE_TRANSFER = "audience_transfer"
    OPTIMIZATION_TRANSFER = "optimization_transfer"
    TREND_TRANSFER = "trend_transfer"
    CONTENT_TRANSFER = "content_transfer"


class LearningStrategy(Enum):
    """Learning strategies for cross-platform adaptation."""
    DIRECT_TRANSFER = "direct_transfer"
    ADAPTIVE_TRANSFER = "adaptive_transfer"
    SELECTIVE_TRANSFER = "selective_transfer"
    HIERARCHICAL_TRANSFER = "hierarchical_transfer"
    MULTI_TASK_LEARNING = "multi_task_learning"


@dataclass
class TransferKnowledge:
    """Knowledge that can be transferred between platforms."""
    knowledge_id: str
    source_platform: Platform
    target_platforms: List[Platform]
    transfer_type: TransferType
    knowledge_data: Dict[str, Any]
    transferability_score: float
    success_rate: float
    last_updated: datetime
    usage_count: int = 0
    validation_results: Dict[str, float] = None


@dataclass
class CrossPlatformPattern:
    """Pattern that works across multiple platforms."""
    pattern_id: str
    pattern_type: str
    applicable_platforms: Set[Platform]
    pattern_features: Dict[str, Any]
    performance_scores: Dict[Platform, float]
    adaptation_requirements: Dict[Platform, Dict[str, Any]]
    confidence_score: float
    discovery_date: datetime
    last_validation: datetime


@dataclass
class LearningSession:
    """Record of a cross-platform learning session."""
    session_id: str
    source_platform: Platform
    target_platform: Platform
    transfer_type: TransferType
    strategy: LearningStrategy
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    success_metrics: Dict[str, float]
    session_timestamp: datetime
    learning_time: float


class CrossPlatformLearningNetwork(nn.Module):
    """Neural network for cross-platform learning and adaptation."""
    
    def __init__(self, feature_dim: int = 512, num_platforms: int = 8):
        super().__init__()
        self.feature_dim = feature_dim
        self.num_platforms = num_platforms
        
        # Platform embedding layer
        self.platform_embeddings = nn.Embedding(num_platforms, feature_dim)
        
        # Shared feature extractor
        self.shared_encoder = nn.Sequential(
            nn.Linear(feature_dim, feature_dim),
            nn.ReLU(),
            nn.LayerNorm(feature_dim),
            nn.Dropout(0.2),
            nn.Linear(feature_dim, feature_dim),
            nn.ReLU(),
            nn.LayerNorm(feature_dim)
        )
        
        # Platform-specific adaptation layers
        self.platform_adapters = nn.ModuleDict({
            f"platform_{i}": nn.Sequential(
                nn.Linear(feature_dim, feature_dim // 2),
                nn.ReLU(),
                nn.Linear(feature_dim // 2, feature_dim),
                nn.Tanh()
            )
            for i in range(num_platforms)
        })
        
        # Cross-platform attention mechanism
        self.cross_attention = nn.MultiheadAttention(
            embed_dim=feature_dim,
            num_heads=8,
            dropout=0.1
        )
        
        # Transfer learning head
        self.transfer_head = nn.Sequential(
            nn.Linear(feature_dim * 2, feature_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(feature_dim, feature_dim // 2),
            nn.ReLU(),
            nn.Linear(feature_dim // 2, 1),
            nn.Sigmoid()
        )
        
        # Pattern similarity network
        self.similarity_network = nn.Sequential(
            nn.Linear(feature_dim * 2, feature_dim),
            nn.ReLU(),
            nn.Linear(feature_dim, feature_dim // 2),
            nn.ReLU(),
            nn.Linear(feature_dim // 2, 1),
            nn.Sigmoid()
        )
    
    def forward(self, source_features: torch.Tensor, target_platform: torch.Tensor,
                source_platform: torch.Tensor = None) -> Dict[str, torch.Tensor]:
        """
        Forward pass for cross-platform learning.
        
        Args:
            source_features: Features from source platform
            target_platform: Target platform ID
            source_platform: Source platform ID (optional)
            
        Returns:
            Dictionary with adapted features and transfer scores
        """
        batch_size = source_features.size(0)
        
        # Get platform embeddings
        target_embed = self.platform_embeddings(target_platform)
        
        # Shared encoding
        shared_features = self.shared_encoder(source_features)
        
        # Cross-platform attention
        attended_features, attention_weights = self.cross_attention(
            shared_features.unsqueeze(1),
            target_embed.unsqueeze(1).repeat(1, shared_features.size(1), 1),
            target_embed.unsqueeze(1).repeat(1, shared_features.size(1), 1)
        )
        attended_features = attended_features.squeeze(1)
        
        # Platform-specific adaptation
        platform_id = target_platform.item() if target_platform.dim() == 0 else target_platform[0].item()
        adapter_key = f"platform_{platform_id}"
        
        if adapter_key in self.platform_adapters:
            adapted_features = self.platform_adapters[adapter_key](attended_features)
        else:
            adapted_features = attended_features
        
        # Calculate transfer score
        combined_features = torch.cat([shared_features, adapted_features], dim=-1)
        transfer_score = self.transfer_head(combined_features)
        
        # Calculate similarity if source platform is provided
        similarity_score = None
        if source_platform is not None:
            source_embed = self.platform_embeddings(source_platform)
            similarity_features = torch.cat([source_embed, target_embed], dim=-1)
            similarity_score = self.similarity_network(similarity_features)
        
        return {
            'adapted_features': adapted_features,
            'shared_features': shared_features,
            'transfer_score': transfer_score,
            'similarity_score': similarity_score,
            'attention_weights': attention_weights
        }


class CrossPlatformLearner:
    """Advanced cross-platform learning and adaptation system."""
    
    def __init__(self, model_config: Optional[ModelConfig] = None):
        """
        Initialize cross-platform learner.
        
        Args:
            model_config: Optional model configuration
        """
        self.config = model_config or self._get_default_config()
        
        # Initialize neural network
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.learning_network = CrossPlatformLearningNetwork().to(self.device)
        self.optimizer = torch.optim.Adam(self.learning_network.parameters(), lr=0.001)
        
        # Knowledge storage
        self.transfer_knowledge = {}
        self.cross_platform_patterns = {}
        self.learning_sessions = deque(maxlen=1000)
        
        # Platform similarity matrix
        self.platform_similarity = self._initialize_platform_similarity()
        
        # Transfer effectiveness tracking
        self.transfer_effectiveness = defaultdict(lambda: defaultdict(list))
        
        # Performance history
        self.performance_history = defaultdict(lambda: defaultdict(list))
        
        # Platform mappings
        self.platform_to_id = {
            Platform.TIKTOK: 0,
            Platform.YOUTUBE: 1,
            Platform.INSTAGRAM: 2,
            Platform.TWITTER: 3,
            Platform.FACEBOOK: 4,
            Platform.LINKEDIN: 5,
            Platform.SNAPCHAT: 6,
            Platform.PINTEREST: 7
        }
        
        logger.info("Cross-platform learner initialized")
    
    def _get_default_config(self) -> ModelConfig:
        """Get default model configuration."""
        return ModelConfig(
            name="CrossPlatformLearner",
            description="Cross-platform learning and adaptation system",
            feature_dim=512,
            custom_params={
                'min_transfer_score': 0.7,
                'max_transfer_attempts': 5,
                'learning_rate': 0.001,
                'similarity_threshold': 0.8,
                'pattern_discovery_window': 30  # days
            }
        )
    
    def _initialize_platform_similarity(self) -> np.ndarray:
        """Initialize platform similarity matrix based on known relationships."""
        num_platforms = len(self.platform_to_id)
        similarity = np.eye(num_platforms)  # Identity matrix
        
        # Define known platform similarities
        similarities = {
            (Platform.TIKTOK, Platform.INSTAGRAM): 0.8,
            (Platform.YOUTUBE, Platform.FACEBOOK): 0.7,
            (Platform.INSTAGRAM, Platform.PINTEREST): 0.6,
            (Platform.TWITTER, Platform.LINKEDIN): 0.5,
            (Platform.SNAPCHAT, Platform.TIKTOK): 0.7,
            (Platform.FACEBOOK, Platform.INSTAGRAM): 0.6
        }
        
        # Fill similarity matrix
        for (platform1, platform2), sim_score in similarities.items():
            id1 = self.platform_to_id[platform1]
            id2 = self.platform_to_id[platform2]
            similarity[id1, id2] = sim_score
            similarity[id2, id1] = sim_score
        
        return similarity
    
    def learn_from_platform(self, source_platform: Platform, target_platform: Platform,
                          content_data: Dict[str, Any], performance_data: Dict[str, Any],
                          strategy: LearningStrategy = LearningStrategy.ADAPTIVE_TRANSFER) -> Dict[str, Any]:
        """
        Learn from one platform to optimize content for another.
        
        Args:
            source_platform: Platform to learn from
            target_platform: Platform to optimize for
            content_data: Content features and metadata
            performance_data: Performance metrics from source platform
            strategy: Learning strategy to use
            
        Returns:
            Learning results and optimization recommendations
        """
        session_id = f"session_{datetime.now().timestamp()}"
        start_time = datetime.now()
        
        logger.info(f"Starting cross-platform learning: {source_platform.value} → {target_platform.value}")
        
        # Extract transferable knowledge
        transferable_knowledge = self._extract_transferable_knowledge(
            source_platform, content_data, performance_data
        )
        
        # Apply learning strategy
        if strategy == LearningStrategy.DIRECT_TRANSFER:
            results = self._direct_transfer(transferable_knowledge, target_platform)
        elif strategy == LearningStrategy.ADAPTIVE_TRANSFER:
            results = self._adaptive_transfer(transferable_knowledge, source_platform, target_platform)
        elif strategy == LearningStrategy.SELECTIVE_TRANSFER:
            results = self._selective_transfer(transferable_knowledge, target_platform)
        elif strategy == LearningStrategy.HIERARCHICAL_TRANSFER:
            results = self._hierarchical_transfer(transferable_knowledge, source_platform, target_platform)
        else:  # MULTI_TASK_LEARNING
            results = self._multi_task_learning(transferable_knowledge, target_platform)
        
        # Generate optimization recommendations
        recommendations = self._generate_platform_recommendations(
            results, source_platform, target_platform
        )
        
        # Record learning session
        learning_time = (datetime.now() - start_time).total_seconds()
        session = LearningSession(
            session_id=session_id,
            source_platform=source_platform,
            target_platform=target_platform,
            transfer_type=TransferType.FEATURE_TRANSFER,
            strategy=strategy,
            input_data=content_data,
            output_data=results,
            success_metrics=recommendations.get('expected_improvements', {}),
            session_timestamp=start_time,
            learning_time=learning_time
        )
        
        self.learning_sessions.append(session)
        
        return {
            'session_id': session_id,
            'transfer_results': results,
            'recommendations': recommendations,
            'learning_time': learning_time,
            'confidence_score': results.get('confidence', 0.5)
        }
    
    def _extract_transferable_knowledge(self, platform: Platform, content_data: Dict[str, Any],
                                      performance_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract knowledge that can be transferred to other platforms."""
        transferable = {
            'content_features': {},
            'performance_patterns': {},
            'audience_insights': {},
            'timing_patterns': {},
            'engagement_triggers': {}
        }
        
        # Extract content features
        if 'visual_features' in content_data:
            transferable['content_features']['visual'] = content_data['visual_features']
        if 'audio_features' in content_data:
            transferable['content_features']['audio'] = content_data['audio_features']
        if 'text_features' in content_data:
            transferable['content_features']['text'] = content_data['text_features']
        
        # Extract performance patterns
        if 'engagement_rate' in performance_data:
            transferable['performance_patterns']['engagement'] = performance_data['engagement_rate']
        if 'retention_rate' in performance_data:
            transferable['performance_patterns']['retention'] = performance_data['retention_rate']
        if 'viral_score' in performance_data:
            transferable['performance_patterns']['viral'] = performance_data['viral_score']
        
        # Extract audience insights
        if 'audience_demographics' in content_data:
            transferable['audience_insights'] = content_data['audience_demographics']
        
        # Extract timing patterns
        if 'post_time' in content_data:
            transferable['timing_patterns']['post_time'] = content_data['post_time']
        if 'optimal_duration' in performance_data:
            transferable['timing_patterns']['duration'] = performance_data['optimal_duration']
        
        # Extract engagement triggers
        if 'peak_engagement_moments' in performance_data:
            transferable['engagement_triggers'] = performance_data['peak_engagement_moments']
        
        return transferable
    
    def _direct_transfer(self, knowledge: Dict[str, Any], target_platform: Platform) -> Dict[str, Any]:
        """Direct transfer of knowledge without adaptation."""
        return {
            'transferred_features': knowledge,
            'adaptation_level': 0.0,
            'confidence': 0.6,
            'transfer_type': 'direct',
            'recommendations': self._get_direct_transfer_recommendations(knowledge, target_platform)
        }
    
    def _adaptive_transfer(self, knowledge: Dict[str, Any], source_platform: Platform,
                          target_platform: Platform) -> Dict[str, Any]:
        """Adaptive transfer with platform-specific modifications."""
        # Get platform similarity
        source_id = self.platform_to_id[source_platform]
        target_id = self.platform_to_id[target_platform]
        similarity = self.platform_similarity[source_id, target_id]
        
        # Prepare features for neural network
        features = self._prepare_features_for_network(knowledge)
        
        # Apply neural network adaptation
        with torch.no_grad():
            source_tensor = torch.tensor(features, dtype=torch.float32).to(self.device)
            target_tensor = torch.tensor([target_id], dtype=torch.long).to(self.device)
            source_tensor_id = torch.tensor([source_id], dtype=torch.long).to(self.device)
            
            network_output = self.learning_network(source_tensor, target_tensor, source_tensor_id)
            
            adapted_features = network_output['adapted_features'].cpu().numpy()
            transfer_score = network_output['transfer_score'].cpu().numpy()
            similarity_score = network_output['similarity_score'].cpu().numpy() if network_output['similarity_score'] is not None else similarity
        
        return {
            'adapted_features': adapted_features,
            'original_features': features,
            'transfer_score': float(transfer_score),
            'similarity_score': float(similarity_score),
            'adaptation_level': 1.0 - similarity,
            'confidence': float(transfer_score) * similarity,
            'transfer_type': 'adaptive',
            'platform_similarity': similarity,
            'recommendations': self._get_adaptive_transfer_recommendations(knowledge, source_platform, target_platform)
        }
    
    def _selective_transfer(self, knowledge: Dict[str, Any], target_platform: Platform) -> Dict[str, Any]:
        """Selective transfer of only relevant knowledge components."""
        # Determine which knowledge components are relevant for target platform
        relevant_components = self._determine_relevant_components(knowledge, target_platform)
        
        selected_knowledge = {}
        for component in relevant_components:
            if component in knowledge:
                selected_knowledge[component] = knowledge[component]
        
        selection_ratio = len(selected_knowledge) / len(knowledge) if knowledge else 0
        
        return {
            'selected_knowledge': selected_knowledge,
            'selection_ratio': selection_ratio,
            'relevant_components': relevant_components,
            'confidence': 0.7 * selection_ratio,
            'transfer_type': 'selective',
            'recommendations': self._get_selective_transfer_recommendations(selected_knowledge, target_platform)
        }
    
    def _hierarchical_transfer(self, knowledge: Dict[str, Any], source_platform: Platform,
                              target_platform: Platform) -> Dict[str, Any]:
        """Hierarchical transfer with multiple levels of adaptation."""
        # Level 1: Direct transferable features
        direct_features = self._get_direct_transferable_features(knowledge, target_platform)
        
        # Level 2: Adaptable features
        adaptable_features = self._get_adaptable_features(knowledge, source_platform, target_platform)
        
        # Level 3: Platform-specific transformations
        transformed_features = self._apply_platform_transformations(adaptable_features, target_platform)
        
        hierarchy_levels = {
            'level_1_direct': direct_features,
            'level_2_adaptable': adaptable_features,
            'level_3_transformed': transformed_features
        }
        
        # Calculate confidence based on hierarchy completion
        confidence = (len(direct_features) * 0.5 + len(adaptable_features) * 0.3 + 
                     len(transformed_features) * 0.2) / len(knowledge) if knowledge else 0
        
        return {
            'hierarchy_levels': hierarchy_levels,
            'confidence': confidence,
            'transfer_type': 'hierarchical',
            'recommendations': self._get_hierarchical_transfer_recommendations(hierarchy_levels, target_platform)
        }
    
    def _multi_task_learning(self, knowledge: Dict[str, Any], target_platform: Platform) -> Dict[str, Any]:
        """Multi-task learning approach for cross-platform optimization."""
        # Define multiple tasks
        tasks = {
            'engagement_optimization': self._optimize_for_engagement(knowledge, target_platform),
            'retention_optimization': self._optimize_for_retention(knowledge, target_platform),
            'viral_optimization': self._optimize_for_viral(knowledge, target_platform),
            'quality_optimization': self._optimize_for_quality(knowledge, target_platform)
        }
        
        # Combine task results
        combined_results = self._combine_multi_task_results(tasks)
        
        return {
            'task_results': tasks,
            'combined_results': combined_results,
            'confidence': combined_results.get('overall_confidence', 0.5),
            'transfer_type': 'multi_task',
            'recommendations': self._get_multi_task_recommendations(tasks, target_platform)
        }
    
    def _prepare_features_for_network(self, knowledge: Dict[str, Any]) -> np.ndarray:
        """Prepare knowledge for neural network processing."""
        features = np.zeros(512)  # Default feature dimension
        
        # Extract numerical features from knowledge
        feature_idx = 0
        
        for category, data in knowledge.items():
            if isinstance(data, dict):
                for key, value in data.items():
                    if isinstance(value, (int, float)) and feature_idx < 512:
                        features[feature_idx] = float(value)
                        feature_idx += 1
            elif isinstance(data, (int, float)) and feature_idx < 512:
                features[feature_idx] = float(data)
                feature_idx += 1
        
        return features
    
    def _determine_relevant_components(self, knowledge: Dict[str, Any], target_platform: Platform) -> List[str]:
        """Determine which knowledge components are relevant for target platform."""
        relevance_map = {
            Platform.TIKTOK: ['content_features', 'engagement_triggers', 'timing_patterns'],
            Platform.YOUTUBE: ['content_features', 'performance_patterns', 'audience_insights'],
            Platform.INSTAGRAM: ['content_features', 'engagement_triggers', 'audience_insights'],
            Platform.TWITTER: ['text_features', 'timing_patterns', 'engagement_triggers'],
            Platform.FACEBOOK: ['content_features', 'audience_insights', 'performance_patterns'],
            Platform.LINKEDIN: ['text_features', 'audience_insights', 'timing_patterns'],
            Platform.SNAPCHAT: ['content_features', 'engagement_triggers', 'timing_patterns'],
            Platform.PINTEREST: ['content_features', 'audience_insights', 'performance_patterns']
        }
        
        return relevance_map.get(target_platform, list(knowledge.keys()))
    
    def _get_direct_transferable_features(self, knowledge: Dict[str, Any], target_platform: Platform) -> Dict[str, Any]:
        """Get features that can be directly transferred."""
        # Universal features that work across platforms
        universal_features = ['content_quality', 'visual_appeal', 'audio_quality']
        
        direct_features = {}
        for feature in universal_features:
            if feature in knowledge.get('content_features', {}):
                direct_features[feature] = knowledge['content_features'][feature]
        
        return direct_features
    
    def _get_adaptable_features(self, knowledge: Dict[str, Any], source_platform: Platform,
                               target_platform: Platform) -> Dict[str, Any]:
        """Get features that can be adapted."""
        adaptable_features = {}
        
        # Features that need adaptation based on platform differences
        for category, data in knowledge.items():
            if category in ['performance_patterns', 'timing_patterns']:
                adaptable_features[category] = data
        
        return adaptable_features
    
    def _apply_platform_transformations(self, features: Dict[str, Any], target_platform: Platform) -> Dict[str, Any]:
        """Apply platform-specific transformations."""
        transformed = {}
        
        # Platform-specific transformations
        if target_platform == Platform.TIKTOK:
            # TikTok prefers shorter, more energetic content
            if 'duration' in features:
                transformed['duration'] = min(features['duration'], 60)
            if 'energy_level' in features:
                transformed['energy_level'] = min(features['energy_level'] * 1.2, 1.0)
        
        elif target_platform == Platform.YOUTUBE:
            # YouTube allows longer content with more detailed information
            if 'duration' in features:
                transformed['duration'] = max(features['duration'], 300)
            if 'information_density' in features:
                transformed['information_density'] = features['information_density'] * 1.1
        
        elif target_platform == Platform.INSTAGRAM:
            # Instagram emphasizes visual appeal
            if 'visual_quality' in features:
                transformed['visual_quality'] = features['visual_quality'] * 1.15
            if 'aesthetic_score' in features:
                transformed['aesthetic_score'] = features['aesthetic_score'] * 1.1
        
        return transformed
    
    def _optimize_for_engagement(self, knowledge: Dict[str, Any], platform: Platform) -> Dict[str, Any]:
        """Optimize knowledge for engagement on specific platform."""
        engagement_factors = {
            Platform.TIKTOK: ['hook_strength', 'visual_appeal', 'trend_alignment'],
            Platform.YOUTUBE: ['thumbnail_quality', 'title_effectiveness', 'content_value'],
            Platform.INSTAGRAM: ['visual_quality', 'aesthetic_appeal', 'story_telling']
        }
        
        factors = engagement_factors.get(platform, ['general_appeal'])
        
        optimization = {}
        for factor in factors:
            if factor in knowledge.get('content_features', {}):
                # Boost engagement-related features
                optimization[factor] = knowledge['content_features'][factor] * 1.1
        
        return optimization
    
    def _optimize_for_retention(self, knowledge: Dict[str, Any], platform: Platform) -> Dict[str, Any]:
        """Optimize knowledge for retention on specific platform."""
        retention_factors = {
            Platform.YOUTUBE: ['pacing', 'content_structure', 'information_delivery'],
            Platform.TIKTOK: ['hook_strength', 'surprise_elements', 'loop_potential'],
            Platform.INSTAGRAM: ['visual_flow', 'story_progression', 'emotional_arc']
        }
        
        factors = retention_factors.get(platform, ['general_structure'])
        
        optimization = {}
        for factor in factors:
            if factor in knowledge.get('performance_patterns', {}):
                optimization[factor] = knowledge['performance_patterns'][factor] * 1.05
        
        return optimization
    
    def _optimize_for_viral(self, knowledge: Dict[str, Any], platform: Platform) -> Dict[str, Any]:
        """Optimize knowledge for viral potential on specific platform."""
        viral_factors = {
            Platform.TIKTOK: ['trend_alignment', 'shareability', 'remix_potential'],
            Platform.TWITTER: ['controversy_level', 'discussion_potential', 'quote_worthiness'],
            Platform.INSTAGRAM: ['aesthetic_appeal', 'lifestyle_alignment', 'aspirational_value']
        }
        
        factors = viral_factors.get(platform, ['shareability'])
        
        optimization = {}
        for factor in factors:
            if factor in knowledge.get('engagement_triggers', {}):
                optimization[factor] = knowledge['engagement_triggers'][factor] * 1.2
        
        return optimization
    
    def _optimize_for_quality(self, knowledge: Dict[str, Any], platform: Platform) -> Dict[str, Any]:
        """Optimize knowledge for quality standards on specific platform."""
        quality_factors = {
            Platform.YOUTUBE: ['production_value', 'audio_quality', 'information_accuracy'],
            Platform.LINKEDIN: ['professionalism', 'credibility', 'value_proposition'],
            Platform.INSTAGRAM: ['visual_quality', 'aesthetic_consistency', 'brand_alignment']
        }
        
        factors = quality_factors.get(platform, ['general_quality'])
        
        optimization = {}
        for factor in factors:
            if factor in knowledge.get('content_features', {}):
                optimization[factor] = knowledge['content_features'][factor] * 1.1
        
        return optimization
    
    def _combine_multi_task_results(self, tasks: Dict[str, Any]) -> Dict[str, Any]:
        """Combine results from multiple optimization tasks."""
        combined = {}
        confidence_scores = []
        
        for task_name, task_result in tasks.items():
            for feature, value in task_result.items():
                if feature in combined:
                    # Average multiple values
                    combined[feature] = (combined[feature] + value) / 2
                else:
                    combined[feature] = value
                
                # Track confidence
                if isinstance(value, (int, float)):
                    confidence_scores.append(min(1.0, value))
        
        overall_confidence = np.mean(confidence_scores) if confidence_scores else 0.5
        combined['overall_confidence'] = overall_confidence
        
        return combined
    
    def _generate_platform_recommendations(self, results: Dict[str, Any], source_platform: Platform,
                                         target_platform: Platform) -> Dict[str, Any]:
        """Generate platform-specific recommendations."""
        recommendations = {
            'optimization_suggestions': [],
            'content_modifications': [],
            'timing_adjustments': [],
            'engagement_strategies': [],
            'expected_improvements': {}
        }
        
        # Generate recommendations based on transfer results
        if results.get('transfer_type') == 'adaptive':
            recommendations['optimization_suggestions'].extend([
                f"Adapt content style for {target_platform.value} audience",
                f"Leverage successful patterns from {source_platform.value}",
                "Fine-tune platform-specific features"
            ])
        
        # Platform-specific recommendations
        if target_platform == Platform.TIKTOK:
            recommendations['content_modifications'].extend([
                "Shorten content duration to 15-30 seconds",
                "Increase energy and pace",
                "Add trending sounds or effects"
            ])
        elif target_platform == Platform.YOUTUBE:
            recommendations['content_modifications'].extend([
                "Extend content with more detailed information",
                "Improve thumbnail and title optimization",
                "Add chapter markers for better navigation"
            ])
        elif target_platform == Platform.INSTAGRAM:
            recommendations['content_modifications'].extend([
                "Enhance visual aesthetics",
                "Optimize for square or vertical format",
                "Add engaging captions and hashtags"
            ])
        
        # Calculate expected improvements
        confidence = results.get('confidence', 0.5)
        recommendations['expected_improvements'] = {
            'engagement_rate': confidence * 0.2,
            'reach_increase': confidence * 0.15,
            'retention_improvement': confidence * 0.1
        }
        
        return recommendations
    
    def _get_direct_transfer_recommendations(self, knowledge: Dict[str, Any], platform: Platform) -> List[str]:
        """Get recommendations for direct transfer."""
        return [
            "Apply successful content patterns directly",
            "Maintain core content structure",
            "Monitor performance for platform-specific adjustments"
        ]
    
    def _get_adaptive_transfer_recommendations(self, knowledge: Dict[str, Any], source: Platform, target: Platform) -> List[str]:
        """Get recommendations for adaptive transfer."""
        return [
            f"Adapt content style from {source.value} to {target.value}",
            "Adjust timing and pacing for target platform",
            "Modify engagement strategies based on platform preferences"
        ]
    
    def _get_selective_transfer_recommendations(self, knowledge: Dict[str, Any], platform: Platform) -> List[str]:
        """Get recommendations for selective transfer."""
        return [
            "Focus on transferring most relevant content elements",
            "Prioritize platform-specific optimization features",
            "Validate effectiveness of selected components"
        ]
    
    def _get_hierarchical_transfer_recommendations(self, hierarchy: Dict[str, Any], platform: Platform) -> List[str]:
        """Get recommendations for hierarchical transfer."""
        return [
            "Apply direct transfer features first",
            "Gradually implement adaptive features",
            "Monitor and adjust transformation parameters"
        ]
    
    def _get_multi_task_recommendations(self, tasks: Dict[str, Any], platform: Platform) -> List[str]:
        """Get recommendations for multi-task learning."""
        return [
            "Balance optimization across multiple objectives",
            "Prioritize based on platform-specific goals",
            "Continuously monitor and adjust multi-task weights"
        ]
    
    def discover_cross_platform_patterns(self, min_platforms: int = 2, 
                                       discovery_window_days: int = 30) -> List[CrossPlatformPattern]:
        """
        Discover patterns that work across multiple platforms.
        
        Args:
            min_platforms: Minimum number of platforms for pattern to be considered cross-platform
            discovery_window_days: Time window for pattern discovery
            
        Returns:
            List of discovered cross-platform patterns
        """
        cutoff_date = datetime.now() - timedelta(days=discovery_window_days)
        
        # Analyze recent learning sessions
        recent_sessions = [
            session for session in self.learning_sessions
            if session.session_timestamp >= cutoff_date
        ]
        
        # Group sessions by content patterns
        pattern_groups = defaultdict(list)
        
        for session in recent_sessions:
            # Simple pattern identification based on content features
            pattern_key = self._extract_pattern_key(session.input_data)
            pattern_groups[pattern_key].append(session)
        
        # Identify cross-platform patterns
        cross_platform_patterns = []
        
        for pattern_key, sessions in pattern_groups.items():
            platforms = set(session.target_platform for session in sessions)
            
            if len(platforms) >= min_platforms:
                # Calculate performance across platforms
                performance_scores = {}
                for platform in platforms:
                    platform_sessions = [s for s in sessions if s.target_platform == platform]
                    avg_performance = np.mean([
                        s.success_metrics.get('engagement_rate', 0)
                        for s in platform_sessions
                    ])
                    performance_scores[platform] = avg_performance
                
                # Create cross-platform pattern
                pattern = CrossPlatformPattern(
                    pattern_id=f"pattern_{pattern_key}_{datetime.now().timestamp()}",
                    pattern_type=pattern_key,
                    applicable_platforms=platforms,
                    pattern_features=self._extract_pattern_features(sessions),
                    performance_scores=performance_scores,
                    adaptation_requirements=self._calculate_adaptation_requirements(sessions),
                    confidence_score=np.mean(list(performance_scores.values())),
                    discovery_date=datetime.now(),
                    last_validation=datetime.now()
                )
                
                cross_platform_patterns.append(pattern)
                self.cross_platform_patterns[pattern.pattern_id] = pattern
        
        return cross_platform_patterns
    
    def _extract_pattern_key(self, content_data: Dict[str, Any]) -> str:
        """Extract a pattern key from content data."""
        # Simple pattern key based on content characteristics
        key_components = []
        
        if 'content_type' in content_data:
            key_components.append(content_data['content_type'])
        if 'visual_style' in content_data:
            key_components.append(content_data['visual_style'])
        if 'audio_type' in content_data:
            key_components.append(content_data['audio_type'])
        
        return '_'.join(key_components) if key_components else 'generic'
    
    def _extract_pattern_features(self, sessions: List[LearningSession]) -> Dict[str, Any]:
        """Extract common features from sessions."""
        features = {}
        
        # Aggregate common features
        for session in sessions:
            for key, value in session.input_data.items():
                if isinstance(value, (int, float)):
                    if key not in features:
                        features[key] = []
                    features[key].append(value)
        
        # Calculate averages
        for key, values in features.items():
            features[key] = np.mean(values)
        
        return features
    
    def _calculate_adaptation_requirements(self, sessions: List[LearningSession]) -> Dict[Platform, Dict[str, Any]]:
        """Calculate adaptation requirements for each platform."""
        requirements = {}
        
        platform_sessions = defaultdict(list)
        for session in sessions:
            platform_sessions[session.target_platform].append(session)
        
        for platform, platform_session_list in platform_sessions.items():
            platform_requirements = {}
            
            # Calculate platform-specific adjustments
            for session in platform_session_list:
                if session.transfer_type == TransferType.FEATURE_TRANSFER:
                    # Analyze what adaptations were needed
                    platform_requirements['adaptation_level'] = session.output_data.get('adaptation_level', 0.5)
                    platform_requirements['success_rate'] = session.success_metrics.get('engagement_rate', 0.5)
            
            requirements[platform] = platform_requirements
        
        return requirements
    
    def get_learning_insights(self, platform: Platform = None) -> Dict[str, Any]:
        """Get insights about cross-platform learning performance."""
        insights = {
            'total_sessions': len(self.learning_sessions),
            'platform_distribution': {},
            'transfer_effectiveness': {},
            'most_successful_patterns': [],
            'improvement_areas': []
        }
        
        # Analyze session distribution
        for session in self.learning_sessions:
            target = session.target_platform.value
            insights['platform_distribution'][target] = insights['platform_distribution'].get(target, 0) + 1
        
        # Calculate transfer effectiveness
        for session in self.learning_sessions:
            key = f"{session.source_platform.value}_to_{session.target_platform.value}"
            if key not in insights['transfer_effectiveness']:
                insights['transfer_effectiveness'][key] = []
            
            success_rate = session.success_metrics.get('engagement_rate', 0)
            insights['transfer_effectiveness'][key].append(success_rate)
        
        # Average effectiveness scores
        for key, scores in insights['transfer_effectiveness'].items():
            insights['transfer_effectiveness'][key] = np.mean(scores)
        
        # Find most successful patterns
        pattern_success = {}
        for pattern_id, pattern in self.cross_platform_patterns.items():
            avg_performance = np.mean(list(pattern.performance_scores.values()))
            pattern_success[pattern_id] = avg_performance
        
        insights['most_successful_patterns'] = sorted(
            pattern_success.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        return insights
    
    def save_learning_state(self, filepath: str):
        """Save learning state to file."""
        state = {
            'transfer_knowledge': {k: v.__dict__ for k, v in self.transfer_knowledge.items()},
            'cross_platform_patterns': {k: v.__dict__ for k, v in self.cross_platform_patterns.items()},
            'platform_similarity': self.platform_similarity.tolist(),
            'learning_sessions': [session.__dict__ for session in self.learning_sessions],
            'saved_timestamp': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2, default=str)
        
        logger.info(f"Learning state saved to {filepath}")
    
    def load_learning_state(self, filepath: str):
        """Load learning state from file."""
        with open(filepath, 'r') as f:
            state = json.load(f)
        
        # Restore transfer knowledge
        self.transfer_knowledge = {}
        for k, v in state.get('transfer_knowledge', {}).items():
            knowledge = TransferKnowledge(**v)
            self.transfer_knowledge[k] = knowledge
        
        # Restore cross-platform patterns
        self.cross_platform_patterns = {}
        for k, v in state.get('cross_platform_patterns', {}).items():
            pattern = CrossPlatformPattern(**v)
            self.cross_platform_patterns[k] = pattern
        
        # Restore platform similarity
        if 'platform_similarity' in state:
            self.platform_similarity = np.array(state['platform_similarity'])
        
        logger.info(f"Learning state loaded from {filepath}")
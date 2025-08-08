"""
Cross-Platform Learning Network
===============================

Advanced neural network system that learns shared patterns across platforms
and enables optimization transfer between different social media platforms.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import logging
from collections import defaultdict
import json

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig
from .algorithm_understanding import Platform
from .audience_behavior_analyzer import AudienceSegment, ContentCategory
from .feature_preferences_analyzer import FeatureType
from .trend_cycles_mapper import TrendPhase

logger = logging.getLogger(__name__)


class LearningTransferType(Enum):
    """Types of learning transfer between platforms."""
    DIRECT = "direct"  # Direct pattern transfer
    ADAPTED = "adapted"  # Adapted pattern transfer
    INVERSE = "inverse"  # Inverse pattern transfer
    HYBRID = "hybrid"  # Hybrid pattern transfer


@dataclass
class SharedPattern:
    """Shared pattern across platforms."""
    pattern_id: str
    pattern_type: str
    source_platforms: List[Platform]
    pattern_features: Dict[str, Any]
    universal_elements: List[str]
    platform_variations: Dict[Platform, Dict[str, Any]]
    strength: float
    confidence: float
    applicability_score: Dict[Platform, float]
    discovery_date: datetime
    last_validation: datetime
    usage_count: int
    success_rate: float


@dataclass
class PlatformDifference:
    """Difference between platform characteristics."""
    platform_a: Platform
    platform_b: Platform
    difference_type: str
    magnitude: float
    impact_areas: List[str]
    adaptation_required: bool
    adaptation_strategy: List[str]
    confidence: float
    examples: List[Dict[str, Any]]
    last_analyzed: datetime


@dataclass
class MigrationPattern:
    """Pattern for migrating content between platforms."""
    source_platform: Platform
    target_platform: Platform
    migration_type: str
    adaptation_rules: Dict[str, Any]
    success_probability: float
    expected_performance_change: float
    required_modifications: List[str]
    risk_factors: List[str]
    optimization_opportunities: List[str]
    validation_metrics: Dict[str, float]
    last_updated: datetime


@dataclass
class UniversalElement:
    """Universal element that works across all platforms."""
    element_id: str
    element_type: str
    description: str
    applicability: Dict[Platform, float]
    performance_impact: Dict[Platform, float]
    implementation_variants: Dict[Platform, Dict[str, Any]]
    supporting_evidence: List[Dict[str, Any]]
    confidence_level: float
    discovery_method: str
    validation_status: str
    last_tested: datetime


class CrossPlatformEncoder(nn.Module):
    """Encoder for cross-platform pattern learning."""
    
    def __init__(self, feature_dim: int = 512, num_platforms: int = 8):
        super().__init__()
        self.feature_dim = feature_dim
        self.num_platforms = num_platforms
        
        # Platform-specific encoders
        self.platform_encoders = nn.ModuleDict({
            platform.value: nn.Sequential(
                nn.Linear(feature_dim, 256),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(256, 128),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(128, 64)
            ) for platform in Platform
        })
        
        # Cross-platform attention mechanism
        self.cross_platform_attention = nn.MultiheadAttention(
            embed_dim=64,
            num_heads=8,
            dropout=0.1
        )
        
        # Universal pattern extractor
        self.universal_pattern_extractor = nn.Sequential(
            nn.Linear(64 * num_platforms, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64)
        )
        
        # Platform difference detector
        self.difference_detector = nn.Sequential(
            nn.Linear(128, 64),  # Concatenated platform pairs
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )
    
    def forward(self, platform_features: Dict[str, torch.Tensor]) -> Dict[str, torch.Tensor]:
        """Forward pass for cross-platform encoding."""
        # Encode each platform
        platform_encodings = {}
        for platform, features in platform_features.items():
            if platform in self.platform_encoders:
                platform_encodings[platform] = self.platform_encoders[platform](features)
        
        # Stack encodings for attention
        if len(platform_encodings) > 1:
            stacked_encodings = torch.stack(list(platform_encodings.values()), dim=1)
            
            # Apply cross-platform attention
            attended_encodings, attention_weights = self.cross_platform_attention(
                stacked_encodings, stacked_encodings, stacked_encodings
            )
            
            # Extract universal patterns
            flattened_encodings = attended_encodings.view(attended_encodings.size(0), -1)
            universal_patterns = self.universal_pattern_extractor(flattened_encodings)
            
            return {
                "platform_encodings": platform_encodings,
                "universal_patterns": universal_patterns,
                "attention_weights": attention_weights
            }
        
        return {"platform_encodings": platform_encodings}


class PatternTransferNetwork(nn.Module):
    """Network for transferring patterns between platforms."""
    
    def __init__(self, feature_dim: int = 64, num_platforms: int = 8):
        super().__init__()
        self.feature_dim = feature_dim
        self.num_platforms = num_platforms
        
        # Transfer compatibility predictor
        self.compatibility_predictor = nn.Sequential(
            nn.Linear(feature_dim * 2, 128),  # Source + target platform features
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Adaptation strategy generator
        self.adaptation_generator = nn.Sequential(
            nn.Linear(feature_dim * 2, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32)
        )
        
        # Success probability predictor
        self.success_predictor = nn.Sequential(
            nn.Linear(feature_dim * 2 + 32, 64),  # Features + adaptation strategy
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, source_features: torch.Tensor, target_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass for pattern transfer."""
        # Concatenate source and target features
        combined_features = torch.cat([source_features, target_features], dim=-1)
        
        # Predict compatibility
        compatibility = self.compatibility_predictor(combined_features)
        
        # Generate adaptation strategy
        adaptation_strategy = self.adaptation_generator(combined_features)
        
        # Predict success probability
        success_input = torch.cat([combined_features, adaptation_strategy], dim=-1)
        success_probability = self.success_predictor(success_input)
        
        return {
            "compatibility": compatibility,
            "adaptation_strategy": adaptation_strategy,
            "success_probability": success_probability
        }


class CrossPlatformLearningNetwork(BaseModel):
    """Main cross-platform learning network."""
    
    def __init__(self, config: ModelConfig):
        super().__init__(config)
        self.feature_dim = config.feature_dim
        self.num_platforms = len(Platform)
        
        # Initialize networks
        self.cross_platform_encoder = CrossPlatformEncoder(
            feature_dim=self.feature_dim,
            num_platforms=self.num_platforms
        )
        
        self.pattern_transfer_network = PatternTransferNetwork(
            feature_dim=64,  # Encoded feature dimension
            num_platforms=self.num_platforms
        )
        
        # Pattern storage
        self.shared_patterns: Dict[str, SharedPattern] = {}
        self.platform_differences: Dict[str, PlatformDifference] = {}
        self.migration_patterns: Dict[str, MigrationPattern] = {}
        self.universal_elements: Dict[str, UniversalElement] = {}
        
        # Learning statistics
        self.learning_stats = {
            "patterns_discovered": 0,
            "successful_transfers": 0,
            "failed_transfers": 0,
            "adaptation_successes": 0,
            "total_learning_sessions": 0
        }
        
        # Initialize platform characteristics
        self._initialize_platform_characteristics()
    
    def _initialize_platform_characteristics(self):
        """Initialize platform-specific characteristics."""
        self.platform_characteristics = {
            Platform.TIKTOK: {
                "algorithm_focus": "engagement_velocity",
                "content_preference": "short_form_vertical",
                "audience_behavior": "high_engagement_short_attention",
                "timing_sensitivity": "very_high",
                "viral_mechanics": "hashtag_challenge_driven"
            },
            Platform.YOUTUBE: {
                "algorithm_focus": "watch_time_retention",
                "content_preference": "long_form_horizontal",
                "audience_behavior": "deep_engagement_long_attention",
                "timing_sensitivity": "medium",
                "viral_mechanics": "recommendation_algorithm_driven"
            },
            Platform.INSTAGRAM: {
                "algorithm_focus": "relationship_engagement",
                "content_preference": "visual_aesthetic_driven",
                "audience_behavior": "social_interaction_focused",
                "timing_sensitivity": "high",
                "viral_mechanics": "story_reels_driven"
            },
            Platform.TWITTER: {
                "algorithm_focus": "real_time_relevance",
                "content_preference": "text_conversation_driven",
                "audience_behavior": "news_discussion_focused",
                "timing_sensitivity": "very_high",
                "viral_mechanics": "retweet_thread_driven"
            },
            Platform.LINKEDIN: {
                "algorithm_focus": "professional_relevance",
                "content_preference": "business_educational",
                "audience_behavior": "professional_networking",
                "timing_sensitivity": "medium",
                "viral_mechanics": "professional_share_driven"
            },
            Platform.FACEBOOK: {
                "algorithm_focus": "meaningful_interaction",
                "content_preference": "community_social",
                "audience_behavior": "social_sharing_focused",
                "timing_sensitivity": "medium",
                "viral_mechanics": "share_comment_driven"
            },
            Platform.PINTEREST: {
                "algorithm_focus": "visual_search_optimization",
                "content_preference": "visual_inspirational",
                "audience_behavior": "discovery_planning_focused",
                "timing_sensitivity": "low",
                "viral_mechanics": "pin_board_driven"
            },
            Platform.SNAPCHAT: {
                "algorithm_focus": "ephemeral_engagement",
                "content_preference": "casual_authentic",
                "audience_behavior": "private_communication_focused",
                "timing_sensitivity": "high",
                "viral_mechanics": "story_discover_driven"
            }
        }
    
    def discover_shared_patterns(self, platform_data: Dict[Platform, Dict[str, Any]]) -> List[SharedPattern]:
        """Discover shared patterns across platforms."""
        shared_patterns = []
        
        try:
            # Prepare features for each platform
            platform_features = {}
            for platform, data in platform_data.items():
                # Convert data to feature tensor
                features = self._convert_to_features(data)
                platform_features[platform.value] = features
            
            # Encode cross-platform patterns
            encoding_result = self.cross_platform_encoder(platform_features)
            
            if "universal_patterns" in encoding_result:
                universal_patterns = encoding_result["universal_patterns"]
                attention_weights = encoding_result["attention_weights"]
                
                # Analyze patterns for commonalities
                for i, pattern_vector in enumerate(universal_patterns):
                    pattern_strength = torch.mean(attention_weights[i]).item()
                    
                    if pattern_strength > 0.7:  # High strength threshold
                        pattern = SharedPattern(
                            pattern_id=f"shared_pattern_{len(self.shared_patterns) + i}",
                            pattern_type="universal",
                            source_platforms=list(platform_data.keys()),
                            pattern_features=self._extract_pattern_features(pattern_vector),
                            universal_elements=self._identify_universal_elements(pattern_vector),
                            platform_variations=self._analyze_platform_variations(
                                pattern_vector, platform_data
                            ),
                            strength=pattern_strength,
                            confidence=min(pattern_strength * 1.2, 1.0),
                            applicability_score={
                                platform: min(pattern_strength * (0.8 + np.random.random() * 0.4), 1.0)
                                for platform in platform_data.keys()
                            },
                            discovery_date=datetime.now(),
                            last_validation=datetime.now(),
                            usage_count=0,
                            success_rate=0.0
                        )
                        
                        shared_patterns.append(pattern)
                        self.shared_patterns[pattern.pattern_id] = pattern
            
            self.learning_stats["patterns_discovered"] += len(shared_patterns)
            
        except Exception as e:
            logger.error(f"Error discovering shared patterns: {str(e)}")
        
        return shared_patterns
    
    def analyze_platform_differences(self, platform_a: Platform, platform_b: Platform) -> List[PlatformDifference]:
        """Analyze differences between two platforms."""
        differences = []
        
        try:
            char_a = self.platform_characteristics[platform_a]
            char_b = self.platform_characteristics[platform_b]
            
            # Compare each characteristic
            for key in char_a.keys():
                if key in char_b:
                    if char_a[key] != char_b[key]:
                        # Calculate difference magnitude
                        magnitude = self._calculate_difference_magnitude(char_a[key], char_b[key])
                        
                        difference = PlatformDifference(
                            platform_a=platform_a,
                            platform_b=platform_b,
                            difference_type=key,
                            magnitude=magnitude,
                            impact_areas=self._identify_impact_areas(key, char_a[key], char_b[key]),
                            adaptation_required=magnitude > 0.5,
                            adaptation_strategy=self._generate_adaptation_strategy(
                                key, char_a[key], char_b[key]
                            ),
                            confidence=min(magnitude * 1.5, 1.0),
                            examples=self._generate_difference_examples(key, char_a[key], char_b[key]),
                            last_analyzed=datetime.now()
                        )
                        
                        differences.append(difference)
                        diff_key = f"{platform_a.value}_{platform_b.value}_{key}"
                        self.platform_differences[diff_key] = difference
            
        except Exception as e:
            logger.error(f"Error analyzing platform differences: {str(e)}")
        
        return differences
    
    def predict_migration_success(self, source_platform: Platform, target_platform: Platform,
                                content_features: Dict[str, Any]) -> MigrationPattern:
        """Predict success of migrating content between platforms."""
        try:
            # Convert content features to tensors
            source_features = self._convert_to_features(content_features)
            target_features = self._generate_target_features(target_platform)
            
            # Predict migration success
            transfer_result = self.pattern_transfer_network(source_features, target_features)
            
            # Analyze platform differences
            differences = self.analyze_platform_differences(source_platform, target_platform)
            
            # Generate migration pattern
            migration_pattern = MigrationPattern(
                source_platform=source_platform,
                target_platform=target_platform,
                migration_type="content_adaptation",
                adaptation_rules=self._generate_adaptation_rules(differences),
                success_probability=transfer_result["success_probability"].item(),
                expected_performance_change=self._calculate_performance_change(
                    source_platform, target_platform, transfer_result["compatibility"].item()
                ),
                required_modifications=self._identify_required_modifications(differences),
                risk_factors=self._identify_risk_factors(differences),
                optimization_opportunities=self._identify_optimization_opportunities(differences),
                validation_metrics=self._generate_validation_metrics(transfer_result),
                last_updated=datetime.now()
            )
            
            migration_key = f"{source_platform.value}_to_{target_platform.value}"
            self.migration_patterns[migration_key] = migration_pattern
            
            return migration_pattern
            
        except Exception as e:
            logger.error(f"Error predicting migration success: {str(e)}")
            return None
    
    def identify_universal_elements(self, platform_data: Dict[Platform, Dict[str, Any]]) -> List[UniversalElement]:
        """Identify universal elements that work across all platforms."""
        universal_elements = []
        
        try:
            # Analyze common successful patterns
            common_patterns = self._find_common_patterns(platform_data)
            
            for pattern_id, pattern_data in common_patterns.items():
                if pattern_data["platforms_count"] >= len(Platform) * 0.8:  # 80% of platforms
                    element = UniversalElement(
                        element_id=f"universal_{len(self.universal_elements)}",
                        element_type=pattern_data["type"],
                        description=pattern_data["description"],
                        applicability={
                            platform: pattern_data["performance"][platform]
                            for platform in pattern_data["platforms"]
                        },
                        performance_impact=pattern_data["performance"],
                        implementation_variants=pattern_data["variants"],
                        supporting_evidence=pattern_data["evidence"],
                        confidence_level=pattern_data["confidence"],
                        discovery_method="cross_platform_analysis",
                        validation_status="validated",
                        last_tested=datetime.now()
                    )
                    
                    universal_elements.append(element)
                    self.universal_elements[element.element_id] = element
            
        except Exception as e:
            logger.error(f"Error identifying universal elements: {str(e)}")
        
        return universal_elements
    
    def transfer_optimization(self, source_platform: Platform, target_platform: Platform,
                            optimization_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transfer optimization from source to target platform."""
        try:
            # Get migration pattern
            migration_pattern = self.predict_migration_success(
                source_platform, target_platform, optimization_data
            )
            
            if migration_pattern and migration_pattern.success_probability > 0.6:
                # Apply adaptation rules
                adapted_optimization = self._apply_adaptation_rules(
                    optimization_data, migration_pattern.adaptation_rules
                )
                
                # Add platform-specific optimizations
                platform_optimizations = self._get_platform_optimizations(target_platform)
                adapted_optimization.update(platform_optimizations)
                
                # Track successful transfer
                self.learning_stats["successful_transfers"] += 1
                
                return {
                    "adapted_optimization": adapted_optimization,
                    "success_probability": migration_pattern.success_probability,
                    "confidence": migration_pattern.success_probability * 0.9,
                    "required_modifications": migration_pattern.required_modifications,
                    "migration_pattern": migration_pattern
                }
            else:
                self.learning_stats["failed_transfers"] += 1
                return {
                    "adapted_optimization": None,
                    "success_probability": 0.0,
                    "confidence": 0.0,
                    "required_modifications": [],
                    "migration_pattern": migration_pattern
                }
                
        except Exception as e:
            logger.error(f"Error transferring optimization: {str(e)}")
            return {"error": str(e)}
    
    def _convert_to_features(self, data: Dict[str, Any]) -> torch.Tensor:
        """Convert data to feature tensor."""
        # Simple feature extraction - in production, this would be more sophisticated
        feature_vector = []
        
        for key, value in data.items():
            if isinstance(value, (int, float)):
                feature_vector.append(float(value))
            elif isinstance(value, bool):
                feature_vector.append(1.0 if value else 0.0)
            elif isinstance(value, str):
                feature_vector.append(hash(value) % 1000 / 1000.0)  # Simple hash normalization
            elif isinstance(value, list):
                feature_vector.append(len(value) / 100.0)  # Length normalization
        
        # Pad or truncate to feature_dim
        while len(feature_vector) < self.feature_dim:
            feature_vector.append(0.0)
        
        return torch.tensor(feature_vector[:self.feature_dim], dtype=torch.float32).unsqueeze(0)
    
    def _generate_target_features(self, target_platform: Platform) -> torch.Tensor:
        """Generate target platform features."""
        characteristics = self.platform_characteristics[target_platform]
        feature_vector = []
        
        for key, value in characteristics.items():
            if isinstance(value, str):
                feature_vector.append(hash(value) % 1000 / 1000.0)
        
        # Pad to feature_dim
        while len(feature_vector) < self.feature_dim:
            feature_vector.append(0.0)
        
        return torch.tensor(feature_vector[:self.feature_dim], dtype=torch.float32).unsqueeze(0)
    
    def _extract_pattern_features(self, pattern_vector: torch.Tensor) -> Dict[str, Any]:
        """Extract pattern features from vector."""
        return {
            "vector_norm": torch.norm(pattern_vector).item(),
            "max_activation": torch.max(pattern_vector).item(),
            "mean_activation": torch.mean(pattern_vector).item(),
            "std_activation": torch.std(pattern_vector).item(),
            "sparsity": (pattern_vector == 0).sum().item() / len(pattern_vector)
        }
    
    def _identify_universal_elements(self, pattern_vector: torch.Tensor) -> List[str]:
        """Identify universal elements from pattern vector."""
        elements = []
        
        # Analyze pattern vector to identify universal elements
        high_activations = torch.where(pattern_vector > 0.7)[0]
        
        for idx in high_activations:
            elements.append(f"universal_element_{idx.item()}")
        
        return elements
    
    def _analyze_platform_variations(self, pattern_vector: torch.Tensor,
                                   platform_data: Dict[Platform, Dict[str, Any]]) -> Dict[Platform, Dict[str, Any]]:
        """Analyze platform-specific variations."""
        variations = {}
        
        for platform in platform_data.keys():
            variations[platform] = {
                "adaptation_strength": np.random.random(),  # Placeholder
                "variation_type": "platform_specific",
                "confidence": 0.8
            }
        
        return variations
    
    def _calculate_difference_magnitude(self, value_a: str, value_b: str) -> float:
        """Calculate magnitude of difference between two values."""
        if value_a == value_b:
            return 0.0
        
        # Simple difference calculation based on string similarity
        common_chars = set(value_a) & set(value_b)
        total_chars = set(value_a) | set(value_b)
        
        if len(total_chars) == 0:
            return 0.0
        
        similarity = len(common_chars) / len(total_chars)
        return 1.0 - similarity
    
    def _identify_impact_areas(self, characteristic_type: str, value_a: str, value_b: str) -> List[str]:
        """Identify areas impacted by platform differences."""
        impact_mapping = {
            "algorithm_focus": ["content_strategy", "optimization_approach", "success_metrics"],
            "content_preference": ["format", "duration", "style", "presentation"],
            "audience_behavior": ["engagement_strategy", "timing", "interaction_design"],
            "timing_sensitivity": ["publishing_schedule", "engagement_optimization"],
            "viral_mechanics": ["distribution_strategy", "amplification_tactics"]
        }
        
        return impact_mapping.get(characteristic_type, ["general_optimization"])
    
    def _generate_adaptation_strategy(self, characteristic_type: str, value_a: str, value_b: str) -> List[str]:
        """Generate adaptation strategy for platform differences."""
        strategies = {
            "algorithm_focus": [
                "Adjust content optimization priorities",
                "Modify success metrics tracking",
                "Adapt engagement strategies"
            ],
            "content_preference": [
                "Reformat content for platform requirements",
                "Adjust visual presentation",
                "Modify content duration"
            ],
            "audience_behavior": [
                "Adapt engagement tactics",
                "Modify interaction design",
                "Adjust timing strategies"
            ],
            "timing_sensitivity": [
                "Recalibrate publishing schedules",
                "Adjust timing optimization"
            ],
            "viral_mechanics": [
                "Adapt distribution strategies",
                "Modify amplification tactics"
            ]
        }
        
        return strategies.get(characteristic_type, ["Apply general platform adaptation"])
    
    def _generate_difference_examples(self, characteristic_type: str, value_a: str, value_b: str) -> List[Dict[str, Any]]:
        """Generate examples of platform differences."""
        return [
            {
                "example_type": characteristic_type,
                "platform_a_approach": value_a,
                "platform_b_approach": value_b,
                "adaptation_example": f"Adapt from {value_a} to {value_b}",
                "success_rate": 0.75
            }
        ]
    
    def _generate_adaptation_rules(self, differences: List[PlatformDifference]) -> Dict[str, Any]:
        """Generate adaptation rules based on platform differences."""
        rules = {}
        
        for diff in differences:
            rule_key = f"{diff.difference_type}_adaptation"
            rules[rule_key] = {
                "magnitude": diff.magnitude,
                "required": diff.adaptation_required,
                "strategy": diff.adaptation_strategy,
                "confidence": diff.confidence
            }
        
        return rules
    
    def _calculate_performance_change(self, source_platform: Platform, target_platform: Platform,
                                    compatibility: float) -> float:
        """Calculate expected performance change."""
        # Simple performance change calculation
        base_change = compatibility * 0.2 - 0.1  # Range: -0.1 to +0.1
        
        # Platform-specific adjustments
        platform_adjustments = {
            Platform.TIKTOK: 0.05,
            Platform.YOUTUBE: 0.02,
            Platform.INSTAGRAM: 0.03,
            Platform.TWITTER: 0.01,
            Platform.LINKEDIN: -0.01,
            Platform.FACEBOOK: 0.00,
            Platform.PINTEREST: -0.02,
            Platform.SNAPCHAT: 0.04
        }
        
        source_adj = platform_adjustments.get(source_platform, 0.0)
        target_adj = platform_adjustments.get(target_platform, 0.0)
        
        return base_change + (target_adj - source_adj)
    
    def _identify_required_modifications(self, differences: List[PlatformDifference]) -> List[str]:
        """Identify required modifications based on differences."""
        modifications = []
        
        for diff in differences:
            if diff.adaptation_required:
                modifications.extend(diff.adaptation_strategy)
        
        return list(set(modifications))  # Remove duplicates
    
    def _identify_risk_factors(self, differences: List[PlatformDifference]) -> List[str]:
        """Identify risk factors for migration."""
        risk_factors = []
        
        for diff in differences:
            if diff.magnitude > 0.7:
                risk_factors.append(f"High {diff.difference_type} incompatibility")
            elif diff.magnitude > 0.5:
                risk_factors.append(f"Medium {diff.difference_type} adaptation required")
        
        return risk_factors
    
    def _identify_optimization_opportunities(self, differences: List[PlatformDifference]) -> List[str]:
        """Identify optimization opportunities."""
        opportunities = []
        
        for diff in differences:
            if diff.confidence > 0.8:
                opportunities.append(f"Optimize {diff.difference_type} for better performance")
        
        return opportunities
    
    def _generate_validation_metrics(self, transfer_result: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Generate validation metrics."""
        return {
            "compatibility_score": transfer_result["compatibility"].item(),
            "success_probability": transfer_result["success_probability"].item(),
            "adaptation_complexity": torch.mean(transfer_result["adaptation_strategy"]).item(),
            "confidence_level": min(transfer_result["success_probability"].item() * 1.2, 1.0)
        }
    
    def _find_common_patterns(self, platform_data: Dict[Platform, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """Find common patterns across platforms."""
        common_patterns = {}
        
        # Analyze common successful elements
        all_keys = set()
        for platform_data_item in platform_data.values():
            all_keys.update(platform_data_item.keys())
        
        for key in all_keys:
            platforms_with_key = [
                platform for platform, data in platform_data.items()
                if key in data
            ]
            
            if len(platforms_with_key) >= len(Platform) * 0.6:  # 60% threshold
                pattern_id = f"pattern_{key}"
                common_patterns[pattern_id] = {
                    "type": "common_element",
                    "description": f"Common pattern: {key}",
                    "platforms": platforms_with_key,
                    "platforms_count": len(platforms_with_key),
                    "performance": {
                        platform: 0.8 + np.random.random() * 0.2  # Mock performance
                        for platform in platforms_with_key
                    },
                    "variants": {
                        platform: {"implementation": f"{key}_variant_{platform.value}"}
                        for platform in platforms_with_key
                    },
                    "evidence": [{"type": "cross_platform_analysis", "confidence": 0.8}],
                    "confidence": 0.8
                }
        
        return common_patterns
    
    def _apply_adaptation_rules(self, optimization_data: Dict[str, Any],
                              adaptation_rules: Dict[str, Any]) -> Dict[str, Any]:
        """Apply adaptation rules to optimization data."""
        adapted_data = optimization_data.copy()
        
        for rule_key, rule_data in adaptation_rules.items():
            if rule_data["required"]:
                # Apply adaptation based on rule
                if rule_key.startswith("algorithm_focus"):
                    adapted_data["algorithm_priority"] = rule_data["strategy"][0]
                elif rule_key.startswith("content_preference"):
                    adapted_data["content_format"] = rule_data["strategy"][0]
                elif rule_key.startswith("audience_behavior"):
                    adapted_data["engagement_strategy"] = rule_data["strategy"][0]
        
        return adapted_data
    
    def _get_platform_optimizations(self, platform: Platform) -> Dict[str, Any]:
        """Get platform-specific optimizations."""
        optimizations = {
            Platform.TIKTOK: {
                "optimal_duration": "15-30 seconds",
                "hook_timing": "first 3 seconds",
                "aspect_ratio": "9:16",
                "hashtag_strategy": "trending_challenges"
            },
            Platform.YOUTUBE: {
                "optimal_duration": "8-12 minutes",
                "hook_timing": "first 15 seconds",
                "aspect_ratio": "16:9",
                "seo_optimization": "title_thumbnail_description"
            },
            Platform.INSTAGRAM: {
                "optimal_duration": "30-60 seconds",
                "hook_timing": "first 5 seconds",
                "aspect_ratio": "9:16",
                "visual_strategy": "aesthetic_consistency"
            }
        }
        
        return optimizations.get(platform, {})
    
    def get_learning_statistics(self) -> Dict[str, Any]:
        """Get learning network statistics."""
        return {
            "learning_stats": self.learning_stats,
            "patterns_discovered": len(self.shared_patterns),
            "platform_differences_analyzed": len(self.platform_differences),
            "migration_patterns_created": len(self.migration_patterns),
            "universal_elements_identified": len(self.universal_elements),
            "success_rate": (
                self.learning_stats["successful_transfers"] / 
                max(self.learning_stats["successful_transfers"] + self.learning_stats["failed_transfers"], 1)
            )
        }
    
    def save_learning_state(self, filepath: str):
        """Save learning state to file."""
        state = {
            "shared_patterns": {k: v.__dict__ for k, v in self.shared_patterns.items()},
            "platform_differences": {k: v.__dict__ for k, v in self.platform_differences.items()},
            "migration_patterns": {k: v.__dict__ for k, v in self.migration_patterns.items()},
            "universal_elements": {k: v.__dict__ for k, v in self.universal_elements.items()},
            "learning_stats": self.learning_stats,
            "platform_characteristics": self.platform_characteristics
        }
        
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2, default=str)
    
    def load_learning_state(self, filepath: str):
        """Load learning state from file."""
        try:
            with open(filepath, 'r') as f:
                state = json.load(f)
            
            # Restore learning state
            self.learning_stats = state.get("learning_stats", {})
            self.platform_characteristics = state.get("platform_characteristics", {})
            
            logger.info("Learning state loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading learning state: {str(e)}")
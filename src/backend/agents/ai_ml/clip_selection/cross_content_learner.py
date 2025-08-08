"""Cross-Content Learning System.

This module enables learning patterns and insights across different content types,
genres, and styles to improve clip selection universally.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Dict, Tuple, Optional, Any, Set
from dataclasses import dataclass, field
import logging
from collections import defaultdict
from sklearn.cluster import DBSCAN
from datetime import datetime, timedelta

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager
from ..patterns.pattern_database import PatternDatabase
from ..patterns.pattern_recognizer import PatternRecognizer, PatternType


@dataclass
class ContentCluster:
    """Represents a cluster of similar content."""
    cluster_id: str
    content_type: str
    member_count: int
    centroid_features: np.ndarray
    success_metrics: Dict[str, float]
    common_patterns: List[str]
    platform_distribution: Dict[str, float]
    creation_date: datetime
    last_updated: datetime


@dataclass
class CrossContentInsight:
    """Insights learned across different content types."""
    insight_type: str
    source_clusters: List[str]
    confidence: float
    description: str
    applicable_content_types: Set[str]
    performance_impact: Dict[str, float]
    discovered_date: datetime


class ContentEmbeddingNetwork(nn.Module):
    """Neural network for creating content-agnostic embeddings."""
    
    def __init__(self, input_dim: int = 1024, embedding_dim: int = 256):
        super().__init__()
        
        # Content encoder with residual connections
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 512),
            nn.LayerNorm(512),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        
        self.residual_block1 = self._create_residual_block(512)
        self.residual_block2 = self._create_residual_block(512)
        
        # Final embedding layer
        self.embedding_layer = nn.Sequential(
            nn.Linear(512, embedding_dim),
            nn.LayerNorm(embedding_dim)
        )
        
        # Content type classifier (auxiliary task)
        self.content_classifier = nn.Sequential(
            nn.Linear(embedding_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 10)  # 10 content types
        )
        
    def _create_residual_block(self, dim: int) -> nn.Module:
        """Create a residual block."""
        return nn.Sequential(
            nn.Linear(dim, dim),
            nn.LayerNorm(dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(dim, dim),
            nn.LayerNorm(dim)
        )
        
    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Create content embeddings.
        
        Args:
            x: Input features [batch, feature_dim]
            
        Returns:
            Dictionary with embeddings and auxiliary outputs
        """
        # Initial encoding
        encoded = self.encoder(x)
        
        # Residual blocks
        residual1 = self.residual_block1(encoded)
        encoded = F.relu(encoded + residual1)
        
        residual2 = self.residual_block2(encoded)
        encoded = F.relu(encoded + residual2)
        
        # Create embedding
        embedding = self.embedding_layer(encoded)
        
        # Auxiliary classification
        content_logits = self.content_classifier(embedding)
        
        return {
            'embedding': embedding,
            'content_logits': content_logits,
            'pre_embedding': encoded
        }


class CrossContentLearner(BaseModel):
    """Learns patterns and insights across different content types."""
    
    CONTENT_TYPES = [
        'gaming', 'vlog', 'tutorial', 'comedy', 'music',
        'fitness', 'cooking', 'tech', 'fashion', 'educational'
    ]
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize pattern database and recognizer
        self.pattern_db = PatternDatabase(config)
        self.pattern_recognizer = PatternRecognizer(config)
        
        # Initialize embedding network
        self.embedding_model = ContentEmbeddingNetwork(
            input_dim=self.config.get('content_input_dim', 1024),
            embedding_dim=self.config.get('embedding_dim', 256)
        )
        
        # Move to GPU if available
        self.device = self.gpu_manager.get_optimal_device()
        self.embedding_model.to(self.device)
        
        # Content clusters
        self.content_clusters: Dict[str, ContentCluster] = {}
        
        # Cross-content insights
        self.insights: List[CrossContentInsight] = []
        
        # Success pattern memory
        self.success_patterns: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        
    def learn_from_content(self, content_features: Dict[str, Any],
                          performance_metrics: Dict[str, float]) -> Dict[str, Any]:
        """Learn from a piece of content and its performance.
        
        Args:
            content_features: Features from the content
            performance_metrics: Performance metrics (views, engagement, etc.)
            
        Returns:
            Dictionary with learning results
        """
        # Extract content type
        content_type = self._identify_content_type(content_features)
        
        # Create content embedding
        embedding = self._create_content_embedding(content_features)
        
        # Find or create cluster
        cluster = self._assign_to_cluster(embedding, content_type)
        
        # Update cluster with new performance data
        self._update_cluster_metrics(cluster, performance_metrics)
        
        # Extract patterns
        patterns = self._extract_content_patterns(content_features)
        
        # Store successful patterns
        if self._is_successful_content(performance_metrics):
            self._store_success_patterns(content_type, patterns, performance_metrics)
            
        # Look for cross-content insights
        new_insights = self._discover_cross_content_insights(
            content_type, patterns, performance_metrics
        )
        
        return {
            'content_type': content_type,
            'cluster_id': cluster.cluster_id,
            'patterns_found': len(patterns),
            'new_insights': len(new_insights),
            'success_probability': self._calculate_success_probability(
                embedding, content_type
            )
        }
        
    def _identify_content_type(self, content_features: Dict[str, Any]) -> str:
        """Identify the type of content."""
        # Use embedding model's classifier
        features_array = self._prepare_features(content_features)
        features_tensor = torch.FloatTensor(features_array).unsqueeze(0).to(self.device)
        
        self.embedding_model.eval()
        with torch.no_grad():
            outputs = self.embedding_model(features_tensor)
            content_logits = outputs['content_logits'].squeeze()
            
        predicted_idx = torch.argmax(content_logits).item()
        
        # Verify with metadata if available
        if 'content_type' in content_features:
            return content_features['content_type']
            
        return self.CONTENT_TYPES[predicted_idx]
        
    def _create_content_embedding(self, content_features: Dict[str, Any]) -> np.ndarray:
        """Create a unified embedding for content."""
        features_array = self._prepare_features(content_features)
        features_tensor = torch.FloatTensor(features_array).unsqueeze(0).to(self.device)
        
        self.embedding_model.eval()
        with torch.no_grad():
            outputs = self.embedding_model(features_tensor)
            embedding = outputs['embedding'].squeeze().cpu().numpy()
            
        return embedding
        
    def _prepare_features(self, content_features: Dict[str, Any]) -> np.ndarray:
        """Prepare features for embedding model."""
        feature_components = []
        
        # Visual features
        if 'visual_features' in content_features:
            visual_avg = np.mean(content_features['visual_features'], axis=0)
            feature_components.append(visual_avg)
            
        # Audio features
        if 'audio_features' in content_features:
            audio_avg = np.mean(content_features['audio_features'], axis=0)
            feature_components.append(audio_avg)
            
        # Pattern features
        if 'pattern_features' in content_features:
            feature_components.append(content_features['pattern_features'])
            
        # Engagement features
        if 'engagement_features' in content_features:
            feature_components.append(content_features['engagement_features'])
            
        # Concatenate all features
        if feature_components:
            combined = np.concatenate(feature_components)
        else:
            combined = np.zeros(self.config.get('content_input_dim', 1024))
            
        # Ensure correct dimension
        if len(combined) < self.config.get('content_input_dim', 1024):
            combined = np.pad(combined, (0, self.config.get('content_input_dim', 1024) - len(combined)))
        elif len(combined) > self.config.get('content_input_dim', 1024):
            combined = combined[:self.config.get('content_input_dim', 1024)]
            
        return combined
        
    def _assign_to_cluster(self, embedding: np.ndarray, content_type: str) -> ContentCluster:
        """Assign content to a cluster or create new one."""
        # Find existing clusters of the same content type
        type_clusters = [
            cluster for cluster in self.content_clusters.values()
            if cluster.content_type == content_type
        ]
        
        if not type_clusters:
            # Create first cluster for this content type
            return self._create_new_cluster(embedding, content_type)
            
        # Find nearest cluster
        min_distance = float('inf')
        nearest_cluster = None
        
        for cluster in type_clusters:
            distance = np.linalg.norm(embedding - cluster.centroid_features)
            if distance < min_distance:
                min_distance = distance
                nearest_cluster = cluster
                
        # Check if close enough to existing cluster
        threshold = self.config.get('cluster_threshold', 0.5)
        if min_distance < threshold:
            # Update existing cluster
            self._update_cluster_centroid(nearest_cluster, embedding)
            return nearest_cluster
        else:
            # Create new cluster
            return self._create_new_cluster(embedding, content_type)
            
    def _create_new_cluster(self, embedding: np.ndarray, content_type: str) -> ContentCluster:
        """Create a new content cluster."""
        cluster_id = f"{content_type}_{len(self.content_clusters)}"
        
        cluster = ContentCluster(
            cluster_id=cluster_id,
            content_type=content_type,
            member_count=1,
            centroid_features=embedding.copy(),
            success_metrics={},
            common_patterns=[],
            platform_distribution={},
            creation_date=datetime.now(),
            last_updated=datetime.now()
        )
        
        self.content_clusters[cluster_id] = cluster
        return cluster
        
    def _update_cluster_centroid(self, cluster: ContentCluster, new_embedding: np.ndarray):
        """Update cluster centroid with new member."""
        # Incremental update of centroid
        cluster.centroid_features = (
            cluster.centroid_features * cluster.member_count + new_embedding
        ) / (cluster.member_count + 1)
        
        cluster.member_count += 1
        cluster.last_updated = datetime.now()
        
    def _update_cluster_metrics(self, cluster: ContentCluster, 
                              performance_metrics: Dict[str, float]):
        """Update cluster success metrics."""
        for metric, value in performance_metrics.items():
            if metric not in cluster.success_metrics:
                cluster.success_metrics[metric] = value
            else:
                # Running average
                cluster.success_metrics[metric] = (
                    cluster.success_metrics[metric] * (cluster.member_count - 1) + value
                ) / cluster.member_count
                
        # Update platform distribution if available
        if 'platform' in performance_metrics:
            platform = performance_metrics['platform']
            if platform not in cluster.platform_distribution:
                cluster.platform_distribution[platform] = 1
            else:
                cluster.platform_distribution[platform] += 1
                
    def _extract_content_patterns(self, content_features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract patterns from content."""
        patterns = []
        
        # Use pattern recognizer
        if 'video_features' in content_features:
            recognized_patterns = self.pattern_recognizer.recognize_patterns(
                content_features['video_features']
            )
            patterns.extend(recognized_patterns)
            
        # Extract structural patterns
        if 'structure_features' in content_features:
            structural_patterns = self._extract_structural_patterns(
                content_features['structure_features']
            )
            patterns.extend(structural_patterns)
            
        return patterns
        
    def _extract_structural_patterns(self, structure_features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract structural patterns from content."""
        patterns = []
        
        # Hook patterns
        if 'hooks' in structure_features:
            for hook in structure_features['hooks']:
                patterns.append({
                    'type': 'hook',
                    'subtype': hook.get('hook_type', 'unknown'),
                    'timing': hook.get('timestamp', 0),
                    'impact': hook.get('impact_score', 0)
                })
                
        # Emotional arc patterns
        if 'emotional_arc' in structure_features:
            patterns.append({
                'type': 'emotional_arc',
                'subtype': structure_features['emotional_arc'].get('arc_type', 'unknown'),
                'complexity': structure_features['emotional_arc'].get('complexity', 0)
            })
            
        return patterns
        
    def _is_successful_content(self, performance_metrics: Dict[str, float]) -> bool:
        """Determine if content is successful based on metrics."""
        # Define success thresholds
        thresholds = {
            'viral_score': 0.7,
            'engagement_rate': 0.05,
            'completion_rate': 0.6,
            'share_rate': 0.02
        }
        
        # Check if any metric exceeds threshold
        for metric, threshold in thresholds.items():
            if metric in performance_metrics and performance_metrics[metric] > threshold:
                return True
                
        return False
        
    def _store_success_patterns(self, content_type: str, patterns: List[Dict[str, Any]],
                              performance_metrics: Dict[str, float]):
        """Store patterns from successful content."""
        for pattern in patterns:
            self.success_patterns[content_type].append({
                'pattern': pattern,
                'performance': performance_metrics,
                'timestamp': datetime.now()
            })
            
        # Limit memory size
        max_patterns = self.config.get('max_success_patterns', 1000)
        if len(self.success_patterns[content_type]) > max_patterns:
            # Keep most recent patterns
            self.success_patterns[content_type] = \
                self.success_patterns[content_type][-max_patterns:]
                
    def _discover_cross_content_insights(self, content_type: str,
                                       patterns: List[Dict[str, Any]],
                                       performance_metrics: Dict[str, float]) -> List[CrossContentInsight]:
        """Discover insights that apply across content types."""
        new_insights = []
        
        # Look for patterns that work across multiple content types
        pattern_types = {p['type'] for p in patterns}
        
        for pattern_type in pattern_types:
            # Check if this pattern type is successful in other content types
            cross_type_success = self._check_cross_type_pattern_success(
                pattern_type, content_type
            )
            
            if len(cross_type_success) >= 3:  # Pattern works in at least 3 content types
                insight = CrossContentInsight(
                    insight_type='universal_pattern',
                    source_clusters=[content_type] + list(cross_type_success.keys()),
                    confidence=np.mean(list(cross_type_success.values())),
                    description=f"{pattern_type} pattern effective across {len(cross_type_success) + 1} content types",
                    applicable_content_types=set(cross_type_success.keys()) | {content_type},
                    performance_impact={
                        'average_improvement': np.mean(list(cross_type_success.values()))
                    },
                    discovered_date=datetime.now()
                )
                
                new_insights.append(insight)
                self.insights.append(insight)
                
        return new_insights
        
    def _check_cross_type_pattern_success(self, pattern_type: str,
                                        exclude_type: str) -> Dict[str, float]:
        """Check pattern success across different content types."""
        cross_type_success = {}
        
        for content_type, patterns in self.success_patterns.items():
            if content_type == exclude_type:
                continue
                
            # Count successful instances of this pattern type
            pattern_instances = [
                p for p in patterns
                if p['pattern']['type'] == pattern_type
            ]
            
            if len(pattern_instances) >= 5:  # Minimum instances for reliability
                avg_performance = np.mean([
                    p['performance'].get('viral_score', 0)
                    for p in pattern_instances
                ])
                
                if avg_performance > 0.6:  # Above threshold
                    cross_type_success[content_type] = avg_performance
                    
        return cross_type_success
        
    def _calculate_success_probability(self, embedding: np.ndarray,
                                     content_type: str) -> float:
        """Calculate probability of success for content."""
        # Find similar successful content
        similar_content = self._find_similar_successful_content(
            embedding, content_type
        )
        
        if not similar_content:
            # Use cluster average if available
            for cluster in self.content_clusters.values():
                if cluster.content_type == content_type:
                    return cluster.success_metrics.get('viral_score', 0.5)
            return 0.5
            
        # Calculate weighted average based on similarity
        total_weight = 0
        weighted_success = 0
        
        for content, similarity in similar_content:
            weight = similarity
            success_score = content['performance'].get('viral_score', 0.5)
            
            weighted_success += weight * success_score
            total_weight += weight
            
        return weighted_success / total_weight if total_weight > 0 else 0.5
        
    def _find_similar_successful_content(self, embedding: np.ndarray,
                                       content_type: str,
                                       top_k: int = 10) -> List[Tuple[Dict[str, Any], float]]:
        """Find similar successful content."""
        similar_content = []
        
        # Search within same content type
        if content_type in self.success_patterns:
            for pattern_entry in self.success_patterns[content_type]:
                # Calculate similarity (would need stored embeddings in practice)
                # For now, use random similarity
                similarity = np.random.random() * 0.5 + 0.5
                
                similar_content.append((pattern_entry, similarity))
                
        # Sort by similarity
        similar_content.sort(key=lambda x: x[1], reverse=True)
        
        return similar_content[:top_k]
        
    def get_content_recommendations(self, content_features: Dict[str, Any]) -> Dict[str, Any]:
        """Get recommendations based on cross-content learning.
        
        Args:
            content_features: Features of the content to optimize
            
        Returns:
            Dictionary with recommendations
        """
        content_type = self._identify_content_type(content_features)
        embedding = self._create_content_embedding(content_features)
        
        recommendations = {
            'content_type': content_type,
            'universal_patterns': [],
            'successful_elements': [],
            'optimization_suggestions': [],
            'similar_successful_content': []
        }
        
        # Find applicable universal patterns
        for insight in self.insights:
            if content_type in insight.applicable_content_types:
                recommendations['universal_patterns'].append({
                    'pattern': insight.insight_type,
                    'confidence': insight.confidence,
                    'expected_impact': insight.performance_impact
                })
                
        # Find successful elements from similar content
        cluster = self._assign_to_cluster(embedding, content_type)
        if cluster.common_patterns:
            recommendations['successful_elements'] = cluster.common_patterns[:5]
            
        # Generate optimization suggestions
        current_patterns = self._extract_content_patterns(content_features)
        missing_patterns = self._identify_missing_success_patterns(
            current_patterns, content_type
        )
        
        for pattern in missing_patterns:
            recommendations['optimization_suggestions'].append(
                f"Consider adding {pattern['type']} pattern (avg improvement: {pattern['impact']:.1%})"
            )
            
        return recommendations
        
    def _identify_missing_success_patterns(self, current_patterns: List[Dict[str, Any]],
                                         content_type: str) -> List[Dict[str, Any]]:
        """Identify successful patterns missing from current content."""
        current_pattern_types = {p['type'] for p in current_patterns}
        missing_patterns = []
        
        # Analyze successful patterns for this content type
        if content_type in self.success_patterns:
            pattern_performance = defaultdict(list)
            
            for entry in self.success_patterns[content_type]:
                pattern_type = entry['pattern']['type']
                performance = entry['performance'].get('viral_score', 0)
                pattern_performance[pattern_type].append(performance)
                
            # Find high-performing patterns not in current content
            for pattern_type, performances in pattern_performance.items():
                if pattern_type not in current_pattern_types:
                    avg_performance = np.mean(performances)
                    if avg_performance > 0.7:  # High-performing pattern
                        missing_patterns.append({
                            'type': pattern_type,
                            'impact': avg_performance
                        })
                        
        # Sort by impact
        missing_patterns.sort(key=lambda x: x['impact'], reverse=True)
        
        return missing_patterns[:3]  # Top 3 recommendations
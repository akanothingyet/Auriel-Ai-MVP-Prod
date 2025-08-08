"""
Pattern Recognizer
==================

Core pattern recognition system for identifying viral content patterns.
"""

from typing import List, Dict, Any, Optional, Tuple, Union
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.decomposition import PCA
from pathlib import Path

from ..core.base_model import BaseModel
from ..core.interfaces import PatternRecognizerInterface
from ..config.model_config import ModelConfig, ModelType
from ..features.feature_vector import FeatureVector
from ..security.adversarial_detector import AdversarialDetector
from .pattern_types import PatternType, PatternCategory
from backend.core.security.audit_logger import get_audit_logger
import logging

logger = logging.getLogger(__name__)


class PatternRecognizer(BaseModel, PatternRecognizerInterface):
    """Recognizes patterns in content features for viral prediction."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        """
        Initialize pattern recognizer.
        
        Args:
            config: Model configuration
            **kwargs: Additional arguments
        """
        if config is None:
            config = self._get_default_config()
        
        super().__init__(config, **kwargs)
        
        # Pattern categories
        self.pattern_categories = [
            'hook_pattern',
            'emotional_arc',
            'pacing_rhythm',
            'visual_style',
            'audio_signature',
            'engagement_trigger'
        ]
        
        # Build pattern recognition models
        self._build_models()
        
        # Pattern memory bank
        self.pattern_memory = {}
        self.pattern_embeddings = {}
        
        # Initialize adversarial detector
        self.adversarial_detector = AdversarialDetector(
            sensitivity=0.8,
            enable_statistical_checks=True
        )
        
        # Initialize audit logger
        self.audit_logger = get_audit_logger()
        
        # Move to device
        self.post_init()
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration."""
        return ModelConfig(
            name="PatternRecognizer",
            model_type=ModelType.PATTERN_RECOGNIZER,
            description="Recognizes viral content patterns",
            input_shape=(768,),  # Combined feature dimension
            output_dim=128,  # Pattern embedding dimension
            feature_dim=128,
            hidden_dims=[512, 256, 128],
            dropout_rate=0.1,
            custom_params={
                'num_patterns': 100,
                'pattern_threshold': 0.7,
                'clustering_eps': 0.3,
                'min_cluster_size': 5,
                'pattern_memory_size': 1000
            }
        )
    
    def _build_models(self):
        """Build pattern recognition models."""
        # Pattern encoder
        self.pattern_encoder = nn.Sequential(
            nn.Linear(self.config.get('input_shape')[0], self.config.get('hidden_dims')[0]),
            nn.ReLU(),
            nn.BatchNorm1d(self.config.get('hidden_dims')[0]),
            nn.Dropout(self.config.get('dropout_rate', 0.1)),
            
            nn.Linear(self.config.get('hidden_dims')[0], self.config.get('hidden_dims')[1]),
            nn.ReLU(),
            nn.BatchNorm1d(self.config.get('hidden_dims')[1]),
            nn.Dropout(self.config.get('dropout_rate', 0.1)),
            
            nn.Linear(self.config.get('hidden_dims')[1], self.config.get('feature_dim')),
            nn.ReLU()
        )
        
        # Pattern classifier heads
        self.pattern_heads = nn.ModuleDict({
            category: nn.Linear(self.config.get('feature_dim'), 1)
            for category in self.pattern_categories
        })
        
        # Pattern similarity network
        self.similarity_net = nn.Sequential(
            nn.Linear(self.config.get('feature_dim') * 2, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Pattern quality predictor
        self.quality_predictor = nn.Sequential(
            nn.Linear(self.config.get('feature_dim'), 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, inputs: torch.Tensor) -> Dict[str, torch.Tensor]:
        """
        Forward pass to recognize patterns with adversarial detection.
        
        Args:
            inputs: Input feature tensor
            
        Returns:
            Dictionary with pattern embeddings and scores
        """
        # Validate input for adversarial patterns
        is_safe, security_report = self.adversarial_detector.validate_input(inputs)
        
        if not is_safe:
            logger.warning(f"Adversarial input detected: {security_report['detected_attacks']}")
            # Log adversarial detection
            self.audit_logger.log_adversarial_detection(
                security_report['detected_attacks'],
                'pattern_recognition',
                True  # Will be sanitized
            )
            # Sanitize features before processing
            inputs = self.adversarial_detector.sanitize_features(inputs)
            
        # Update feature statistics for future detection
        self.adversarial_detector.update_statistics(inputs)
        
        # Encode to pattern space
        pattern_embedding = self.pattern_encoder(inputs)
        
        # Classify pattern types
        pattern_scores = {}
        for category, head in self.pattern_heads.items():
            pattern_scores[category] = torch.sigmoid(head(pattern_embedding))
        
        # Predict pattern quality
        quality_score = self.quality_predictor(pattern_embedding)
        
        return {
            'pattern_embedding': pattern_embedding,
            'pattern_scores': pattern_scores,
            'quality_score': quality_score,
            'security_validated': is_safe
        }
    
    def identify_patterns(self, features: torch.Tensor) -> Dict[str, Any]:
        """
        Identify patterns in features.
        
        Args:
            features: Feature tensor
            
        Returns:
            Dictionary of identified patterns
        """
        self.eval()
        with torch.no_grad():
            outputs = self.forward(features)
        
        # Extract pattern information
        patterns = {
            'embedding': outputs['pattern_embedding'].cpu().numpy(),
            'categories': {},
            'quality': outputs['quality_score'].item()
        }
        
        # Get active pattern categories
        for category, score in outputs['pattern_scores'].items():
            score_value = score.item()
            if score_value > self.config.get('custom_params', {}).get('pattern_threshold', 0.7):
                patterns['categories'][category] = score_value
        
        return patterns
    
    def match_pattern(self, features: torch.Tensor, 
                     pattern_db: Optional[Dict[str, np.ndarray]] = None) -> List[Tuple[str, float]]:
        """
        Match features against pattern database.
        
        Args:
            features: Feature tensor
            pattern_db: Pattern database (uses internal if None)
            
        Returns:
            List of (pattern_id, similarity_score) tuples
        """
        if pattern_db is None:
            pattern_db = self.pattern_embeddings
        
        if not pattern_db:
            return []
        
        # Get pattern embedding
        self.eval()
        with torch.no_grad():
            outputs = self.forward(features)
            query_embedding = outputs['pattern_embedding']
        
        # Match against database
        matches = []
        for pattern_id, stored_embedding in pattern_db.items():
            stored_tensor = torch.from_numpy(stored_embedding).to(self.device)
            
            # Calculate similarity
            similarity = self._calculate_similarity(query_embedding, stored_tensor)
            matches.append((pattern_id, similarity))
        
        # Sort by similarity
        matches.sort(key=lambda x: x[1], reverse=True)
        
        return matches[:10]  # Top 10 matches
    
    def _calculate_similarity(self, embedding1: torch.Tensor, 
                            embedding2: torch.Tensor) -> float:
        """Calculate similarity between pattern embeddings."""
        # Concatenate embeddings
        combined = torch.cat([embedding1, embedding2], dim=-1)
        
        # Use similarity network
        similarity = self.similarity_net(combined)
        
        return similarity.item()
    
    def learn_pattern(self, features: Union[torch.Tensor, List[FeatureVector]], 
                     pattern_id: str,
                     success_score: float) -> None:
        """
        Learn a new pattern from successful content.
        
        Args:
            features: Feature tensor or list of feature vectors
            pattern_id: Unique pattern identifier
            success_score: Success score of the content
        """
        # Convert to tensor if needed
        if isinstance(features, list):
            # Combine feature vectors
            combined = np.concatenate([fv.features for fv in features])
            features = torch.from_numpy(combined).float().to(self.device)
        
        # Get pattern embedding
        self.eval()
        with torch.no_grad():
            outputs = self.forward(features.unsqueeze(0) if features.dim() == 1 else features)
            pattern_embedding = outputs['pattern_embedding'].squeeze().cpu().numpy()
        
        # Store in pattern memory
        self.pattern_memory[pattern_id] = {
            'embedding': pattern_embedding,
            'success_score': success_score,
            'timestamp': np.datetime64('now'),
            'usage_count': 0
        }
        
        # Update pattern embeddings
        self.pattern_embeddings[pattern_id] = pattern_embedding
        
        # Maintain memory size
        if len(self.pattern_memory) > self.config.get('custom_params', {}).get('pattern_memory_size', 1000):
            # Remove oldest patterns with low success scores
            sorted_patterns = sorted(
                self.pattern_memory.items(),
                key=lambda x: x[1]['success_score'] * (x[1]['usage_count'] + 1)
            )
            to_remove = sorted_patterns[:len(sorted_patterns) // 10]
            for pid, _ in to_remove:
                del self.pattern_memory[pid]
                del self.pattern_embeddings[pid]
    
    def cluster_patterns(self, min_samples: int = 5) -> Dict[int, List[str]]:
        """
        Cluster similar patterns to find pattern families.
        
        Args:
            min_samples: Minimum samples for a cluster
            
        Returns:
            Dictionary mapping cluster ID to pattern IDs
        """
        if len(self.pattern_embeddings) < min_samples:
            return {}
        
        # Stack all embeddings
        pattern_ids = list(self.pattern_embeddings.keys())
        embeddings = np.vstack([
            self.pattern_embeddings[pid] for pid in pattern_ids
        ])
        
        # Perform clustering
        clustering = DBSCAN(
            eps=self.config.get('custom_params', {}).get('clustering_eps', 0.3),
            min_samples=min_samples
        ).fit(embeddings)
        
        # Group patterns by cluster
        clusters = {}
        for idx, label in enumerate(clustering.labels_):
            if label >= 0:  # Ignore noise points (-1)
                if label not in clusters:
                    clusters[label] = []
                clusters[label].append(pattern_ids[idx])
        
        return clusters
    
    def extract_pattern_rules(self, pattern_cluster: List[str]) -> Dict[str, Any]:
        """
        Extract common rules from a pattern cluster.
        
        Args:
            pattern_cluster: List of pattern IDs in the cluster
            
        Returns:
            Dictionary of extracted rules
        """
        if not pattern_cluster:
            return {}
        
        # Get embeddings for cluster
        embeddings = np.vstack([
            self.pattern_embeddings[pid] for pid in pattern_cluster
        ])
        
        # Calculate centroid
        centroid = np.mean(embeddings, axis=0)
        
        # Calculate variance
        variance = np.var(embeddings, axis=0)
        
        # Find most stable dimensions (low variance)
        stable_dims = np.where(variance < np.percentile(variance, 25))[0]
        
        # Extract rules
        rules = {
            'centroid': centroid,
            'stable_dimensions': stable_dims.tolist(),
            'pattern_count': len(pattern_cluster),
            'avg_success_score': np.mean([
                self.pattern_memory[pid]['success_score'] 
                for pid in pattern_cluster
            ])
        }
        
        # Get dominant pattern categories
        category_counts = {}
        for pid in pattern_cluster:
            if pid in self.pattern_memory:
                # Re-evaluate pattern
                embedding = torch.from_numpy(
                    self.pattern_memory[pid]['embedding']
                ).float().to(self.device)
                
                with torch.no_grad():
                    for category, head in self.pattern_heads.items():
                        score = torch.sigmoid(head(embedding)).item()
                        if score > 0.5:
                            category_counts[category] = category_counts.get(category, 0) + 1
        
        rules['dominant_categories'] = sorted(
            category_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return rules
    
    def predict_success_probability(self, features: torch.Tensor) -> float:
        """
        Predict success probability based on pattern matching.
        
        Args:
            features: Feature tensor
            
        Returns:
            Success probability score
        """
        # Get pattern embedding
        patterns = self.identify_patterns(features)
        
        # Match against successful patterns
        matches = self.match_pattern(features)
        
        if not matches:
            # No pattern matches, use quality score
            return patterns['quality']
        
        # Weight matches by similarity and success scores
        weighted_sum = 0.0
        weight_total = 0.0
        
        for pattern_id, similarity in matches[:5]:  # Top 5 matches
            if pattern_id in self.pattern_memory:
                success_score = self.pattern_memory[pattern_id]['success_score']
                weight = similarity
                weighted_sum += success_score * weight
                weight_total += weight
        
        if weight_total > 0:
            return weighted_sum / weight_total
        else:
            return patterns['quality']
    
    def analyze_pattern_evolution(self, time_window: int = 30) -> Dict[str, Any]:
        """
        Analyze how patterns evolve over time.
        
        Args:
            time_window: Time window in days
            
        Returns:
            Pattern evolution analysis
        """
        current_time = np.datetime64('now')
        window_start = current_time - np.timedelta64(time_window, 'D')
        
        # Filter recent patterns
        recent_patterns = {
            pid: info for pid, info in self.pattern_memory.items()
            if info['timestamp'] >= window_start
        }
        
        if len(recent_patterns) < 10:
            return {'status': 'insufficient_data'}
        
        # Perform PCA on recent patterns
        embeddings = np.vstack([
            info['embedding'] for info in recent_patterns.values()
        ])
        
        pca = PCA(n_components=3)
        reduced = pca.fit_transform(embeddings)
        
        # Analyze trends
        timestamps = np.array([
            info['timestamp'] for info in recent_patterns.values()
        ])
        
        # Sort by time
        time_order = np.argsort(timestamps)
        
        # Calculate movement in PCA space
        movement = np.diff(reduced[time_order], axis=0)
        avg_movement = np.mean(np.linalg.norm(movement, axis=1))
        
        return {
            'status': 'analyzed',
            'num_patterns': len(recent_patterns),
            'pca_variance_ratio': pca.explained_variance_ratio_.tolist(),
            'pattern_movement': float(avg_movement),
            'emerging_directions': pca.components_[0].tolist()  # Primary direction
        }
    
    def get_pattern_insights(self, pattern_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed insights about a specific pattern.
        
        Args:
            pattern_id: Pattern identifier
            
        Returns:
            Pattern insights or None
        """
        if pattern_id not in self.pattern_memory:
            return None
        
        pattern_info = self.pattern_memory[pattern_id]
        embedding = pattern_info['embedding']
        
        # Find similar patterns
        similar_patterns = []
        for other_id, other_embedding in self.pattern_embeddings.items():
            if other_id != pattern_id:
                similarity = np.dot(embedding, other_embedding) / (
                    np.linalg.norm(embedding) * np.linalg.norm(other_embedding)
                )
                if similarity > 0.8:
                    similar_patterns.append((other_id, similarity))
        
        similar_patterns.sort(key=lambda x: x[1], reverse=True)
        
        return {
            'pattern_id': pattern_id,
            'success_score': pattern_info['success_score'],
            'usage_count': pattern_info['usage_count'],
            'created_at': str(pattern_info['timestamp']),
            'similar_patterns': similar_patterns[:5],
            'embedding_norm': float(np.linalg.norm(embedding))
        }
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step for pattern recognizer."""
        # Forward pass
        outputs = self.forward(batch['features'])
        
        losses = {}
        total_loss = 0.0
        
        # Pattern classification losses
        if 'pattern_labels' in batch:
            for category in self.pattern_categories:
                if f'{category}_label' in batch:
                    loss = F.binary_cross_entropy(
                        outputs['pattern_scores'][category].squeeze(),
                        batch[f'{category}_label'].float()
                    )
                    losses[f'{category}_loss'] = loss.item()
                    total_loss += loss
        
        # Quality prediction loss
        if 'quality_label' in batch:
            quality_loss = F.binary_cross_entropy(
                outputs['quality_score'].squeeze(),
                batch['quality_label']
            )
            losses['quality_loss'] = quality_loss.item()
            total_loss += quality_loss
        
        # Contrastive loss for pattern similarity
        if 'positive_pairs' in batch and 'negative_pairs' in batch:
            # Implement contrastive loss
            pos_embed1 = outputs['pattern_embedding'][batch['positive_pairs'][:, 0]]
            pos_embed2 = outputs['pattern_embedding'][batch['positive_pairs'][:, 1]]
            
            neg_embed1 = outputs['pattern_embedding'][batch['negative_pairs'][:, 0]]
            neg_embed2 = outputs['pattern_embedding'][batch['negative_pairs'][:, 1]]
            
            pos_sim = self.similarity_net(torch.cat([pos_embed1, pos_embed2], dim=1))
            neg_sim = self.similarity_net(torch.cat([neg_embed1, neg_embed2], dim=1))
            
            contrastive_loss = (
                F.binary_cross_entropy(pos_sim, torch.ones_like(pos_sim)) +
                F.binary_cross_entropy(neg_sim, torch.zeros_like(neg_sim))
            )
            
            losses['contrastive_loss'] = contrastive_loss.item()
            total_loss += contrastive_loss
        
        losses['total_loss'] = total_loss.item()
        
        # Backward pass
        total_loss.backward()
        
        return losses
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step for pattern recognizer."""
        return self.train_step(batch)
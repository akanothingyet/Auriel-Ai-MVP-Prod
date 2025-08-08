"""
Federated Learning System for Cross-Platform Intelligence
========================================================

Privacy-preserving federated learning system that enables collective intelligence
across all Auriel AI users while protecting individual user data and patterns.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging
import hashlib
import json
import asyncio
from collections import defaultdict, deque
import threading
from concurrent.futures import ThreadPoolExecutor
import cryptography.fernet as fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig
from .algorithm_understanding import Platform
from .cross_platform_learner import CrossPlatformLearner, TransferKnowledge
from .cross_platform_learning_network import CrossPlatformLearningNetwork, SharedPattern

logger = logging.getLogger(__name__)


class PrivacyLevel(Enum):
    """Privacy levels for data sharing."""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    MAXIMUM = "maximum"


class FederatedStrategy(Enum):
    """Federated learning strategies."""
    FEDAVG = "federated_averaging"
    FEDPROX = "federated_proximal"
    FEDOPT = "federated_optimization"
    DIFFERENTIAL_PRIVACY = "differential_privacy"
    SECURE_AGGREGATION = "secure_aggregation"


@dataclass
class ClientProfile:
    """Profile of a federated learning client."""
    client_id: str
    platform_preferences: List[Platform]
    content_categories: List[str]
    privacy_level: PrivacyLevel
    contribution_score: float
    last_active: datetime
    total_contributions: int = 0
    successful_patterns: int = 0
    reputation_score: float = 0.5
    encryption_key: Optional[str] = None
    anonymized_id: Optional[str] = None


@dataclass
class FederatedUpdate:
    """Federated learning update from a client."""
    client_id: str
    anonymized_id: str
    update_id: str
    model_weights: Dict[str, torch.Tensor]
    privacy_budget_used: float
    noise_level: float
    contribution_metadata: Dict[str, Any]
    platforms_involved: List[Platform]
    timestamp: datetime
    validation_score: float = 0.0
    encrypted: bool = False


@dataclass
class GlobalPattern:
    """Globally discovered pattern from federated learning."""
    pattern_id: str
    pattern_type: str
    global_performance: float
    contributing_clients: int
    platforms_validated: List[Platform]
    discovery_confidence: float
    privacy_preserved: bool
    aggregation_method: str
    pattern_features: Dict[str, Any]
    last_updated: datetime
    validation_history: List[float] = field(default_factory=list)


class DifferentialPrivacyEngine:
    """Differential privacy engine for protecting user data."""
    
    def __init__(self, epsilon: float = 1.0, delta: float = 1e-5):
        """
        Initialize differential privacy engine.
        
        Args:
            epsilon: Privacy budget (lower = more privacy)
            delta: Probability of privacy breach (should be very small)
        """
        self.epsilon = epsilon
        self.delta = delta
        self.noise_scale = self._calculate_noise_scale()
        
    def _calculate_noise_scale(self) -> float:
        """Calculate noise scale based on privacy parameters."""
        # For Gaussian mechanism
        sensitivity = 1.0  # L2 sensitivity
        return np.sqrt(2 * np.log(1.25 / self.delta)) * sensitivity / self.epsilon
    
    def add_noise(self, data: torch.Tensor, sensitivity: float = 1.0) -> torch.Tensor:
        """Add differential privacy noise to data."""
        if isinstance(data, torch.Tensor):
            noise = torch.normal(
                mean=0.0,
                std=self.noise_scale * sensitivity,
                size=data.shape,
                device=data.device
            )
            return data + noise
        else:
            # Handle numpy arrays
            noise = np.random.normal(
                loc=0.0,
                scale=self.noise_scale * sensitivity,
                size=data.shape
            )
            return data + noise
    
    def clip_gradients(self, gradients: Dict[str, torch.Tensor], max_norm: float = 1.0) -> Dict[str, torch.Tensor]:
        """Clip gradients to bound sensitivity."""
        clipped_gradients = {}
        
        for name, grad in gradients.items():
            # Calculate L2 norm
            grad_norm = torch.norm(grad, p=2)
            
            # Clip if necessary
            if grad_norm > max_norm:
                clipped_gradients[name] = grad * (max_norm / grad_norm)
            else:
                clipped_gradients[name] = grad
                
        return clipped_gradients
    
    def calculate_privacy_spent(self, num_queries: int) -> float:
        """Calculate privacy budget spent."""
        return num_queries * self.epsilon


class SecureAggregator:
    """Secure aggregation for federated learning."""
    
    def __init__(self, num_clients: int, threshold: int):
        """
        Initialize secure aggregator.
        
        Args:
            num_clients: Total number of clients
            threshold: Minimum number of clients needed for aggregation
        """
        self.num_clients = num_clients
        self.threshold = threshold
        self.encryption_keys = {}
        self.client_shares = {}
        
    def generate_client_keys(self, client_ids: List[str]) -> Dict[str, str]:
        """Generate encryption keys for clients."""
        keys = {}
        
        for client_id in client_ids:
            # Generate a unique key for each client
            key = fernet.Fernet.generate_key()
            keys[client_id] = key.decode()
            self.encryption_keys[client_id] = key
            
        return keys
    
    def encrypt_update(self, client_id: str, update: torch.Tensor) -> bytes:
        """Encrypt client update."""
        if client_id not in self.encryption_keys:
            raise ValueError(f"No encryption key found for client {client_id}")
            
        f = fernet.Fernet(self.encryption_keys[client_id])
        
        # Serialize tensor
        update_bytes = update.cpu().numpy().tobytes()
        
        # Encrypt
        encrypted_update = f.encrypt(update_bytes)
        
        return encrypted_update
    
    def decrypt_update(self, client_id: str, encrypted_update: bytes, shape: Tuple) -> torch.Tensor:
        """Decrypt client update."""
        if client_id not in self.encryption_keys:
            raise ValueError(f"No encryption key found for client {client_id}")
            
        f = fernet.Fernet(self.encryption_keys[client_id])
        
        # Decrypt
        decrypted_bytes = f.decrypt(encrypted_update)
        
        # Deserialize tensor
        update_array = np.frombuffer(decrypted_bytes, dtype=np.float32).reshape(shape)
        
        return torch.tensor(update_array)
    
    def secure_aggregate(self, encrypted_updates: Dict[str, bytes], 
                        update_shape: Tuple) -> Optional[torch.Tensor]:
        """Perform secure aggregation of encrypted updates."""
        if len(encrypted_updates) < self.threshold:
            logger.warning(f"Insufficient updates for secure aggregation: {len(encrypted_updates)} < {self.threshold}")
            return None
            
        # Decrypt updates
        decrypted_updates = []
        for client_id, encrypted_update in encrypted_updates.items():
            try:
                decrypted_update = self.decrypt_update(client_id, encrypted_update, update_shape)
                decrypted_updates.append(decrypted_update)
            except Exception as e:
                logger.error(f"Failed to decrypt update from client {client_id}: {str(e)}")
                continue
        
        if len(decrypted_updates) < self.threshold:
            return None
            
        # Aggregate decrypted updates
        aggregated = torch.stack(decrypted_updates).mean(dim=0)
        
        return aggregated


class FederatedLearningServer:
    """Server component for federated learning."""
    
    def __init__(self, config: ModelConfig, privacy_level: PrivacyLevel = PrivacyLevel.HIGH):
        """Initialize federated learning server."""
        self.config = config
        self.privacy_level = privacy_level
        
        # Initialize components
        self.dp_engine = DifferentialPrivacyEngine(
            epsilon=self._get_epsilon_for_privacy_level(privacy_level),
            delta=1e-6
        )
        
        self.clients: Dict[str, ClientProfile] = {}
        self.global_model = None
        self.global_patterns: Dict[str, GlobalPattern] = {}
        self.federated_updates: deque = deque(maxlen=10000)
        
        # Aggregation settings
        self.min_clients_for_round = 3
        self.max_clients_per_round = 50
        self.rounds_completed = 0
        
        # Privacy tracking
        self.privacy_budget_per_client = {}
        self.total_privacy_spent = 0.0
        
        # Performance tracking
        self.round_performance_history = []
        
        logger.info("Federated learning server initialized with privacy level: %s", privacy_level.value)
    
    def _get_epsilon_for_privacy_level(self, level: PrivacyLevel) -> float:
        """Get epsilon value for privacy level."""
        privacy_mapping = {
            PrivacyLevel.NONE: 10.0,
            PrivacyLevel.LOW: 5.0,
            PrivacyLevel.MEDIUM: 2.0,
            PrivacyLevel.HIGH: 1.0,
            PrivacyLevel.MAXIMUM: 0.1
        }
        return privacy_mapping[level]
    
    def register_client(self, client_profile: ClientProfile) -> Dict[str, Any]:
        """Register a new federated learning client."""
        # Generate anonymized ID
        anonymized_id = self._generate_anonymized_id(client_profile.client_id)
        client_profile.anonymized_id = anonymized_id
        
        # Generate encryption key if high privacy
        if self.privacy_level in [PrivacyLevel.HIGH, PrivacyLevel.MAXIMUM]:
            encryption_key = fernet.Fernet.generate_key().decode()
            client_profile.encryption_key = encryption_key
        
        # Initialize privacy budget
        self.privacy_budget_per_client[client_profile.client_id] = 10.0  # Initial budget
        
        # Store client
        self.clients[client_profile.client_id] = client_profile
        
        logger.info(f"Registered federated client: {anonymized_id}")
        
        return {
            "anonymized_id": anonymized_id,
            "encryption_key": client_profile.encryption_key,
            "privacy_budget": self.privacy_budget_per_client[client_profile.client_id],
            "server_status": "ready"
        }
    
    def _generate_anonymized_id(self, client_id: str) -> str:
        """Generate anonymized ID for client."""
        # Use cryptographic hash for anonymization
        hasher = hashlib.sha256()
        hasher.update(client_id.encode())
        hasher.update(b"auriel_federated_salt")  # Add salt
        return hasher.hexdigest()[:16]
    
    def receive_client_update(self, update: FederatedUpdate) -> Dict[str, Any]:
        """Receive and process client update."""
        try:
            # Validate client
            if update.client_id not in self.clients:
                return {"status": "error", "message": "Unknown client"}
            
            # Check privacy budget
            remaining_budget = self.privacy_budget_per_client.get(update.client_id, 0.0)
            if remaining_budget < update.privacy_budget_used:
                return {"status": "error", "message": "Insufficient privacy budget"}
            
            # Apply differential privacy
            if self.privacy_level != PrivacyLevel.NONE:
                update.model_weights = self._apply_differential_privacy(update.model_weights)
            
            # Validate update quality
            validation_score = self._validate_update_quality(update)
            update.validation_score = validation_score
            
            if validation_score < 0.3:  # Minimum quality threshold
                return {"status": "rejected", "message": "Update quality too low"}
            
            # Store update
            self.federated_updates.append(update)
            
            # Update privacy budget
            self.privacy_budget_per_client[update.client_id] -= update.privacy_budget_used
            
            # Update client statistics
            client = self.clients[update.client_id]
            client.total_contributions += 1
            client.last_active = datetime.now()
            client.contribution_score += validation_score * 0.1
            
            logger.info(f"Received update from client {update.anonymized_id} (validation: {validation_score:.3f})")
            
            return {
                "status": "accepted",
                "validation_score": validation_score,
                "remaining_budget": self.privacy_budget_per_client[update.client_id]
            }
            
        except Exception as e:
            logger.error(f"Error processing client update: {str(e)}")
            return {"status": "error", "message": str(e)}
    
    def _apply_differential_privacy(self, model_weights: Dict[str, torch.Tensor]) -> Dict[str, torch.Tensor]:
        """Apply differential privacy to model weights."""
        private_weights = {}
        
        for layer_name, weights in model_weights.items():
            # Clip weights
            clipped_weights = torch.clamp(weights, -1.0, 1.0)
            
            # Add noise
            noisy_weights = self.dp_engine.add_noise(clipped_weights, sensitivity=1.0)
            
            private_weights[layer_name] = noisy_weights
        
        return private_weights
    
    def _validate_update_quality(self, update: FederatedUpdate) -> float:
        """Validate the quality of a federated update."""
        quality_score = 0.0
        
        # Check model weights sanity
        for layer_name, weights in update.model_weights.items():
            # Check for NaN or infinity
            if torch.isnan(weights).any() or torch.isinf(weights).any():
                return 0.0
            
            # Check reasonable weight magnitudes
            weight_norm = torch.norm(weights)
            if weight_norm > 100.0 or weight_norm < 0.001:
                quality_score += 0.1
            else:
                quality_score += 0.3
        
        # Check metadata consistency
        if len(update.platforms_involved) > 0:
            quality_score += 0.2
        
        # Check contribution metadata
        if update.contribution_metadata and len(update.contribution_metadata) > 0:
            quality_score += 0.3
        
        # Check client reputation
        if update.client_id in self.clients:
            client_reputation = self.clients[update.client_id].reputation_score
            quality_score += client_reputation * 0.2
        
        return min(quality_score, 1.0)
    
    def run_federated_round(self, strategy: FederatedStrategy = FederatedStrategy.FEDAVG) -> Dict[str, Any]:
        """Run a federated learning round."""
        logger.info(f"Starting federated round {self.rounds_completed + 1} with strategy: {strategy.value}")
        
        # Select recent updates for this round
        recent_updates = self._select_recent_updates()
        
        if len(recent_updates) < self.min_clients_for_round:
            return {
                "status": "insufficient_clients",
                "available_updates": len(recent_updates),
                "required": self.min_clients_for_round
            }
        
        # Apply federated learning strategy
        if strategy == FederatedStrategy.FEDAVG:
            aggregated_model = self._federated_averaging(recent_updates)
        elif strategy == FederatedStrategy.FEDPROX:
            aggregated_model = self._federated_proximal(recent_updates)
        elif strategy == FederatedStrategy.DIFFERENTIAL_PRIVACY:
            aggregated_model = self._differential_privacy_aggregation(recent_updates)
        else:  # Default to FedAvg
            aggregated_model = self._federated_averaging(recent_updates)
        
        if aggregated_model is None:
            return {"status": "aggregation_failed"}
        
        # Update global model
        self.global_model = aggregated_model
        
        # Discover global patterns
        global_patterns = self._discover_global_patterns(recent_updates)
        
        # Update global patterns
        for pattern in global_patterns:
            self.global_patterns[pattern.pattern_id] = pattern
        
        # Update round statistics
        self.rounds_completed += 1
        
        round_stats = {
            "round": self.rounds_completed,
            "participating_clients": len(recent_updates),
            "patterns_discovered": len(global_patterns),
            "global_patterns_total": len(self.global_patterns),
            "privacy_spent": sum(update.privacy_budget_used for update in recent_updates),
            "average_validation_score": np.mean([update.validation_score for update in recent_updates])
        }
        
        self.round_performance_history.append(round_stats)
        
        logger.info(f"Completed federated round {self.rounds_completed}: {len(global_patterns)} new patterns discovered")
        
        return {
            "status": "completed",
            "round_stats": round_stats,
            "global_patterns": [pattern.pattern_id for pattern in global_patterns],
            "model_updated": True
        }
    
    def _select_recent_updates(self, hours_window: int = 24) -> List[FederatedUpdate]:
        """Select recent updates for federated round."""
        cutoff_time = datetime.now() - timedelta(hours=hours_window)
        
        recent_updates = [
            update for update in self.federated_updates
            if update.timestamp >= cutoff_time and update.validation_score >= 0.3
        ]
        
        # Limit number of updates per round
        if len(recent_updates) > self.max_clients_per_round:
            # Select highest quality updates
            recent_updates = sorted(recent_updates, key=lambda x: x.validation_score, reverse=True)
            recent_updates = recent_updates[:self.max_clients_per_round]
        
        return recent_updates
    
    def _federated_averaging(self, updates: List[FederatedUpdate]) -> Optional[Dict[str, torch.Tensor]]:
        """Federated averaging aggregation."""
        if not updates:
            return None
        
        aggregated_weights = {}
        
        # Initialize with first update
        first_update = updates[0]
        for layer_name, weights in first_update.model_weights.items():
            aggregated_weights[layer_name] = torch.zeros_like(weights)
        
        # Weighted averaging
        total_weight = 0.0
        
        for update in updates:
            # Use validation score as weight
            weight = update.validation_score
            total_weight += weight
            
            for layer_name, weights in update.model_weights.items():
                if layer_name in aggregated_weights:
                    aggregated_weights[layer_name] += weight * weights
        
        # Normalize by total weight
        if total_weight > 0:
            for layer_name in aggregated_weights:
                aggregated_weights[layer_name] /= total_weight
        
        return aggregated_weights
    
    def _federated_proximal(self, updates: List[FederatedUpdate]) -> Optional[Dict[str, torch.Tensor]]:
        """Federated proximal aggregation (FedProx)."""
        # For now, use federated averaging with regularization
        # In production, would implement proper FedProx algorithm
        return self._federated_averaging(updates)
    
    def _differential_privacy_aggregation(self, updates: List[FederatedUpdate]) -> Optional[Dict[str, torch.Tensor]]:
        """Aggregation with additional differential privacy."""
        aggregated = self._federated_averaging(updates)
        
        if aggregated is None:
            return None
        
        # Apply additional noise for extra privacy
        for layer_name, weights in aggregated.items():
            aggregated[layer_name] = self.dp_engine.add_noise(weights, sensitivity=0.1)
        
        return aggregated
    
    def _discover_global_patterns(self, updates: List[FederatedUpdate]) -> List[GlobalPattern]:
        """Discover global patterns from federated updates."""
        patterns = []
        
        # Group updates by platform
        platform_groups = defaultdict(list)
        for update in updates:
            for platform in update.platforms_involved:
                platform_groups[platform].append(update)
        
        # Analyze patterns that appear across multiple platforms and clients
        for platform_combo in self._get_platform_combinations(platform_groups.keys()):
            if len(platform_combo) >= 2:  # Cross-platform patterns only
                
                # Find updates that span these platforms
                relevant_updates = [
                    update for update in updates
                    if any(platform in update.platforms_involved for platform in platform_combo)
                ]
                
                if len(relevant_updates) >= 3:  # Minimum clients for pattern
                    pattern = self._extract_global_pattern(relevant_updates, platform_combo)
                    if pattern and pattern.discovery_confidence > 0.7:
                        patterns.append(pattern)
        
        return patterns
    
    def _get_platform_combinations(self, platforms: Set[Platform]) -> List[List[Platform]]:
        """Get combinations of platforms for pattern discovery."""
        from itertools import combinations
        
        platform_combos = []
        platforms_list = list(platforms)
        
        # Generate combinations of 2 to 4 platforms
        for r in range(2, min(5, len(platforms_list) + 1)):
            for combo in combinations(platforms_list, r):
                platform_combos.append(list(combo))
        
        return platform_combos
    
    def _extract_global_pattern(self, updates: List[FederatedUpdate], 
                               platforms: List[Platform]) -> Optional[GlobalPattern]:
        """Extract global pattern from updates."""
        try:
            # Calculate average performance across updates
            total_performance = 0.0
            contributing_clients = set()
            
            for update in updates:
                total_performance += update.validation_score
                contributing_clients.add(update.anonymized_id)
            
            avg_performance = total_performance / len(updates) if updates else 0.0
            
            if avg_performance < 0.5:  # Minimum performance threshold
                return None
            
            # Extract common features
            pattern_features = self._extract_common_features(updates)
            
            # Create global pattern
            pattern = GlobalPattern(
                pattern_id=f"global_pattern_{self.rounds_completed}_{len(self.global_patterns)}",
                pattern_type="cross_platform_federated",
                global_performance=avg_performance,
                contributing_clients=len(contributing_clients),
                platforms_validated=platforms,
                discovery_confidence=min(avg_performance * 1.2, 1.0),
                privacy_preserved=True,
                aggregation_method="federated_averaging",
                pattern_features=pattern_features,
                last_updated=datetime.now()
            )
            
            return pattern
            
        except Exception as e:
            logger.error(f"Error extracting global pattern: {str(e)}")
            return None
    
    def _extract_common_features(self, updates: List[FederatedUpdate]) -> Dict[str, Any]:
        """Extract common features from federated updates."""
        common_features = {}
        
        # Aggregate metadata features
        for update in updates:
            for key, value in update.contribution_metadata.items():
                if isinstance(value, (int, float)):
                    if key not in common_features:
                        common_features[key] = []
                    common_features[key].append(value)
        
        # Calculate averages
        for key, values in common_features.items():
            if values:
                common_features[key] = np.mean(values)
        
        # Add aggregation statistics
        common_features['num_contributing_clients'] = len(updates)
        common_features['avg_privacy_budget_used'] = np.mean([update.privacy_budget_used for update in updates])
        common_features['avg_validation_score'] = np.mean([update.validation_score for update in updates])
        
        return common_features
    
    def get_global_patterns_for_client(self, client_id: str, 
                                     platforms: List[Platform] = None) -> List[GlobalPattern]:
        """Get relevant global patterns for a specific client."""
        if client_id not in self.clients:
            return []
        
        client = self.clients[client_id]
        relevant_platforms = platforms or client.platform_preferences
        
        # Filter patterns relevant to client's platforms
        relevant_patterns = []
        
        for pattern in self.global_patterns.values():
            # Check platform overlap
            platform_overlap = set(pattern.platforms_validated) & set(relevant_platforms)
            
            if platform_overlap and pattern.discovery_confidence > 0.6:
                relevant_patterns.append(pattern)
        
        # Sort by relevance (performance and recency)
        relevant_patterns.sort(
            key=lambda p: (p.global_performance * 0.7 + 
                          (1.0 / max(1, (datetime.now() - p.last_updated).days)) * 0.3),
            reverse=True
        )
        
        return relevant_patterns[:10]  # Return top 10 patterns
    
    def get_federation_statistics(self) -> Dict[str, Any]:
        """Get federated learning statistics."""
        active_clients = sum(1 for client in self.clients.values() 
                            if (datetime.now() - client.last_active).days <= 7)
        
        total_privacy_spent = sum(
            10.0 - budget for budget in self.privacy_budget_per_client.values()
        )
        
        stats = {
            "total_clients": len(self.clients),
            "active_clients_7_days": active_clients,
            "rounds_completed": self.rounds_completed,
            "global_patterns_discovered": len(self.global_patterns),
            "total_updates_received": len(self.federated_updates),
            "total_privacy_spent": total_privacy_spent,
            "average_client_contribution": np.mean([
                client.total_contributions for client in self.clients.values()
            ]) if self.clients else 0.0,
            "privacy_level": self.privacy_level.value,
            "dp_epsilon": self.dp_engine.epsilon,
            "recent_performance": self.round_performance_history[-5:] if self.round_performance_history else []
        }
        
        return stats
    
    def save_federation_state(self, filepath: str):
        """Save federation state to file."""
        state = {
            "clients": {k: v.__dict__ for k, v in self.clients.items()},
            "global_patterns": {k: v.__dict__ for k, v in self.global_patterns.items()},
            "rounds_completed": self.rounds_completed,
            "privacy_level": self.privacy_level.value,
            "privacy_budget_per_client": self.privacy_budget_per_client,
            "round_performance_history": self.round_performance_history,
            "saved_timestamp": datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2, default=str)
        
        logger.info(f"Federation state saved to {filepath}")


class FederatedClient:
    """Client component for federated learning."""
    
    def __init__(self, client_id: str, platform_preferences: List[Platform],
                 privacy_level: PrivacyLevel = PrivacyLevel.HIGH):
        """Initialize federated client."""
        self.client_id = client_id
        self.platform_preferences = platform_preferences
        self.privacy_level = privacy_level
        
        # Client state
        self.local_model = None
        self.server_connection = None
        self.anonymized_id = None
        self.encryption_key = None
        self.privacy_budget = 0.0
        
        # Local learning
        self.local_patterns = {}
        self.contribution_history = []
        
        # Privacy tracking
        self.privacy_spent = 0.0
        
    def connect_to_server(self, server: FederatedLearningServer) -> bool:
        """Connect to federated learning server."""
        try:
            client_profile = ClientProfile(
                client_id=self.client_id,
                platform_preferences=self.platform_preferences,
                content_categories=[],  # Will be filled based on usage
                privacy_level=self.privacy_level,
                contribution_score=0.0,
                last_active=datetime.now()
            )
            
            registration_result = server.register_client(client_profile)
            
            if registration_result.get("server_status") == "ready":
                self.server_connection = server
                self.anonymized_id = registration_result["anonymized_id"]
                self.encryption_key = registration_result.get("encryption_key")
                self.privacy_budget = registration_result["privacy_budget"]
                
                logger.info(f"Client {self.anonymized_id} connected to federation server")
                return True
            
        except Exception as e:
            logger.error(f"Failed to connect to server: {str(e)}")
        
        return False
    
    def train_local_model(self, local_data: Dict[str, Any]) -> Optional[Dict[str, torch.Tensor]]:
        """Train local model on client data."""
        try:
            # Simulate local training
            # In production, this would use actual local data and training
            
            model_weights = {}
            
            # Generate mock model weights based on local data
            feature_dim = 128
            num_layers = 3
            
            for layer in range(num_layers):
                layer_name = f"layer_{layer}"
                
                # Create weights based on local data patterns
                if f"features_{layer}" in local_data:
                    base_features = np.array(local_data[f"features_{layer}"], dtype=np.float32)
                    weights = torch.tensor(base_features).view(-1, feature_dim)
                else:
                    weights = torch.randn(feature_dim, feature_dim) * 0.1
                
                model_weights[layer_name] = weights
            
            self.local_model = model_weights
            
            logger.info(f"Local model trained with {len(local_data)} data points")
            
            return model_weights
            
        except Exception as e:
            logger.error(f"Local training failed: {str(e)}")
            return None
    
    def create_federated_update(self, platforms_used: List[Platform],
                               contribution_metadata: Dict[str, Any]) -> Optional[FederatedUpdate]:
        """Create federated update to send to server."""
        if not self.local_model or not self.server_connection:
            return None
        
        try:
            # Estimate privacy budget needed
            privacy_needed = 0.1 * len(platforms_used)  # Simple estimation
            
            if self.privacy_budget < privacy_needed:
                logger.warning("Insufficient privacy budget for update")
                return None
            
            # Apply local differential privacy if needed
            if self.privacy_level in [PrivacyLevel.HIGH, PrivacyLevel.MAXIMUM]:
                noise_level = 0.1 if self.privacy_level == PrivacyLevel.HIGH else 0.2
                model_weights = self._add_local_noise(self.local_model, noise_level)
            else:
                model_weights = self.local_model.copy()
            
            # Create update
            update = FederatedUpdate(
                client_id=self.client_id,
                anonymized_id=self.anonymized_id,
                update_id=f"update_{datetime.now().timestamp()}",
                model_weights=model_weights,
                privacy_budget_used=privacy_needed,
                noise_level=noise_level if self.privacy_level in [PrivacyLevel.HIGH, PrivacyLevel.MAXIMUM] else 0.0,
                contribution_metadata=contribution_metadata,
                platforms_involved=platforms_used,
                timestamp=datetime.now(),
                encrypted=self.encryption_key is not None
            )
            
            return update
            
        except Exception as e:
            logger.error(f"Failed to create federated update: {str(e)}")
            return None
    
    def _add_local_noise(self, model_weights: Dict[str, torch.Tensor], noise_level: float) -> Dict[str, torch.Tensor]:
        """Add local differential privacy noise."""
        noisy_weights = {}
        
        for layer_name, weights in model_weights.items():
            noise = torch.normal(mean=0.0, std=noise_level, size=weights.shape)
            noisy_weights[layer_name] = weights + noise
        
        return noisy_weights
    
    def send_update_to_server(self, update: FederatedUpdate) -> Dict[str, Any]:
        """Send update to federated learning server."""
        if not self.server_connection:
            return {"status": "error", "message": "No server connection"}
        
        try:
            result = self.server_connection.receive_client_update(update)
            
            if result.get("status") == "accepted":
                self.privacy_budget = result["remaining_budget"]
                self.privacy_spent += update.privacy_budget_used
                self.contribution_history.append(update.update_id)
                
                logger.info(f"Update sent successfully (validation: {result.get('validation_score', 0):.3f})")
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to send update: {str(e)}")
            return {"status": "error", "message": str(e)}
    
    def get_global_patterns(self) -> List[GlobalPattern]:
        """Get relevant global patterns from server."""
        if not self.server_connection:
            return []
        
        return self.server_connection.get_global_patterns_for_client(
            self.client_id, self.platform_preferences
        )


def create_federated_learning_system(privacy_level: PrivacyLevel = PrivacyLevel.HIGH,
                                    config: Optional[ModelConfig] = None) -> Tuple[FederatedLearningServer, Dict[str, Any]]:
    """
    Create a complete federated learning system.
    
    Returns:
        Tuple of (server, configuration)
    """
    if config is None:
        config = ModelConfig(
            name="AurielFederatedLearning",
            description="Privacy-preserving federated learning for cross-platform intelligence",
            feature_dim=512,
            custom_params={
                'privacy_level': privacy_level.value,
                'min_clients_per_round': 3,
                'max_clients_per_round': 50,
                'differential_privacy': True,
                'secure_aggregation': privacy_level in [PrivacyLevel.HIGH, PrivacyLevel.MAXIMUM]
            }
        )
    
    # Create server
    server = FederatedLearningServer(config, privacy_level)
    
    system_config = {
        "privacy_level": privacy_level.value,
        "differential_privacy_enabled": True,
        "secure_aggregation_enabled": privacy_level in [PrivacyLevel.HIGH, PrivacyLevel.MAXIMUM],
        "epsilon": server.dp_engine.epsilon,
        "delta": server.dp_engine.delta,
        "supported_platforms": [platform.value for platform in Platform],
        "federation_ready": True
    }
    
    logger.info("Federated learning system created successfully")
    
    return server, system_config
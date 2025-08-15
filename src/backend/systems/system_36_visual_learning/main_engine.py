"""
System 36: Visual Learning Pipeline
Continuous learning from user interactions, performance feedback, and pattern recognition enhancement
"""

import os
import sys
import json
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import torchvision.transforms as transforms
from typing import Dict, Any, List, Optional, Tuple
import traceback
from pathlib import Path
import time
import pickle
from dataclasses import dataclass, asdict
from enum import Enum
from collections import deque
import hashlib
import cv2

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

# Import or define BaseEngine
try:
    from src.backend.core.base_engine import BaseEngine
except ImportError:
    # Fallback to direct BaseEngine definition
    import logging
    class BaseEngine:
        """Base engine class for AI systems."""
        def __init__(self, name: str, system_id: int, version: str, capabilities: list):
            self.name = name
            self.system_id = system_id
            self.version = version
            self.capabilities = capabilities
            self.logger = logging.getLogger(self.__class__.__name__)

class FeedbackType(Enum):
    """Types of user feedback"""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    SKIP = "skip"
    EDIT = "edit"
    SHARE = "share"
    DELETE = "delete"

class LearningMode(Enum):
    """Learning pipeline modes"""
    ONLINE = "online"  # Learn from live interactions
    BATCH = "batch"    # Learn from accumulated data
    TRANSFER = "transfer"  # Transfer learning from pre-trained models
    REINFORCEMENT = "reinforcement"  # Learn from rewards

@dataclass
class UserInteraction:
    """User interaction data"""
    timestamp: float
    video_id: str
    action_type: str
    feedback_type: FeedbackType
    context: Dict[str, Any]
    visual_features: Optional[np.ndarray] = None
    performance_metrics: Optional[Dict[str, float]] = None

@dataclass
class LearningSample:
    """Learning sample for model training"""
    features: np.ndarray
    label: float
    metadata: Dict[str, Any]
    weight: float = 1.0

class VisualFeatureExtractor(nn.Module):
    """Neural network for visual feature extraction"""
    
    def __init__(self, input_dim: int = 2048, hidden_dim: int = 512, output_dim: int = 128):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim // 2, output_dim),
            nn.Tanh()
        )
        
    def forward(self, x):
        return self.encoder(x)

class PerformancePredictor(nn.Module):
    """Neural network for performance prediction"""
    
    def __init__(self, feature_dim: int = 128, hidden_dim: int = 64):
        super().__init__()
        self.predictor = nn.Sequential(
            nn.Linear(feature_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
            nn.Sigmoid()
        )
        
    def forward(self, x):
        return self.predictor(x)

class InteractionDataset(Dataset):
    """Dataset for user interaction learning"""
    
    def __init__(self, samples: List[LearningSample]):
        self.samples = samples
        
    def __len__(self):
        return len(self.samples)
    
    def __getitem__(self, idx):
        sample = self.samples[idx]
        return (
            torch.FloatTensor(sample.features),
            torch.FloatTensor([sample.label]),
            torch.FloatTensor([sample.weight])
        )

class VisualLearningEngine(BaseEngine):
    """
    Visual Learning Pipeline for Auriel AI
    
    Features:
    - Continuous learning from user interactions
    - Performance feedback integration
    - Model adaptation and improvement
    - Visual pattern recognition enhancement
    - A/B testing integration
    - Multi-modal learning support
    """
    
    def __init__(self):
        super().__init__(
            name="Visual Learning Pipeline",
            system_id=36,
            version="1.0.0",
            capabilities=[
                "continuous_learning",
                "feedback_integration",
                "model_adaptation",
                "pattern_enhancement",
                "performance_tracking",
                "ab_testing"
            ]
        )
        
        # Initialize models
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.feature_extractor = VisualFeatureExtractor().to(self.device)
        self.performance_predictor = PerformancePredictor().to(self.device)
        
        # Optimizers
        self.feature_optimizer = optim.Adam(self.feature_extractor.parameters(), lr=0.001)
        self.predictor_optimizer = optim.Adam(self.performance_predictor.parameters(), lr=0.001)
        
        # Learning configuration
        self.learning_config = {
            "batch_size": 32,
            "learning_rate": 0.001,
            "update_frequency": 100,  # Update model every N interactions
            "min_samples": 50,  # Minimum samples before training
            "memory_size": 10000,  # Experience replay buffer size
            "exploration_rate": 0.1,  # For exploration vs exploitation
            "model_checkpoint_interval": 1000  # Save model every N updates
        }
        
        # Experience replay buffer
        self.experience_buffer = deque(maxlen=self.learning_config["memory_size"])
        
        # Performance tracking
        self.performance_history = deque(maxlen=1000)
        self.model_versions = []
        self.current_version = 1
        
        # Pattern library (learned patterns)
        self.pattern_library = {}
        
        # A/B testing state
        self.ab_tests = {}
        
        # Load existing models if available
        self._load_models()
        
    def process(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Process video through visual learning pipeline
        
        Args:
            video_path: Path to input video
            **kwargs: Additional parameters
                - mode: Learning mode (online, batch, transfer, reinforcement)
                - user_feedback: User feedback data
                - performance_data: Performance metrics
                - enable_learning: Enable model updating
        
        Returns:
            Dictionary containing predictions and learning status
        """
        try:
            self.logger.info(f"Starting visual learning pipeline for: {video_path}")
            
            # Extract parameters
            mode = LearningMode(kwargs.get('mode', 'online'))
            user_feedback = kwargs.get('user_feedback', None)
            performance_data = kwargs.get('performance_data', None)
            enable_learning = kwargs.get('enable_learning', True)
            
            # Validate video exists
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"Video not found: {video_path}")
            
            # Extract visual features
            visual_features = self._extract_visual_features(video_path)
            
            # Make predictions
            predictions = self._make_predictions(visual_features)
            
            # Process user feedback if provided
            if user_feedback:
                self._process_user_feedback(
                    video_path,
                    visual_features,
                    user_feedback,
                    performance_data
                )
            
            # Update models if learning is enabled
            if enable_learning and len(self.experience_buffer) >= self.learning_config["min_samples"]:
                learning_results = self._update_models(mode)
            else:
                learning_results = {"updated": False, "reason": "Insufficient samples"}
            
            # Identify patterns
            patterns = self._identify_patterns(visual_features)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                visual_features,
                predictions,
                patterns
            )
            
            # Track performance
            if performance_data:
                self._track_performance(performance_data)
            
            # Compile results
            result = {
                "status": "success",
                "predictions": predictions,
                "patterns_identified": patterns,
                "recommendations": recommendations,
                "learning_status": learning_results,
                "model_version": self.current_version,
                "experience_buffer_size": len(self.experience_buffer),
                "performance_metrics": self._calculate_current_performance(),
                "ab_test_status": self._get_ab_test_status(),
                "processing_time": time.time(),
                "system_id": self.system_id
            }
            
            self.logger.info(f"Visual learning pipeline complete. Model version: {self.current_version}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error in visual learning pipeline: {str(e)}")
            self.logger.error(traceback.format_exc())
            return self._create_error_response(str(e))
    
    def _extract_visual_features(self, video_path: str) -> np.ndarray:
        """Extract visual features from video"""
        cap = cv2.VideoCapture(video_path)
        features = []
        
        try:
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            sample_interval = max(1, total_frames // 10)  # Sample 10 frames
            
            for frame_idx in range(0, total_frames, sample_interval):
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                ret, frame = cap.read()
                
                if not ret:
                    continue
                
                # Extract frame features
                frame_features = self._extract_frame_features(frame)
                features.append(frame_features)
            
        finally:
            cap.release()
        
        if features:
            # Average pooling over frames
            return np.mean(features, axis=0)
        else:
            # Return zero features if extraction failed
            return np.zeros(2048)
    
    def _extract_frame_features(self, frame: np.ndarray) -> np.ndarray:
        """Extract features from a single frame"""
        # Resize frame
        frame_resized = cv2.resize(frame, (224, 224))
        
        # Color histogram
        hist_b = cv2.calcHist([frame_resized], [0], None, [64], [0, 256])
        hist_g = cv2.calcHist([frame_resized], [1], None, [64], [0, 256])
        hist_r = cv2.calcHist([frame_resized], [2], None, [64], [0, 256])
        
        hist_features = np.concatenate([hist_b.flatten(), hist_g.flatten(), hist_r.flatten()])
        hist_features = hist_features / (hist_features.sum() + 1e-7)
        
        # Edge features
        gray = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges) / (edges.shape[0] * edges.shape[1] * 255)
        
        # Texture features (using Laplacian)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        texture_var = laplacian.var()
        
        # Motion blur detection
        blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Combine features
        basic_features = np.array([edge_density, texture_var, blur_score])
        
        # Pad to expected dimension (2048)
        combined_features = np.concatenate([hist_features, basic_features])
        if len(combined_features) < 2048:
            combined_features = np.pad(combined_features, (0, 2048 - len(combined_features)))
        else:
            combined_features = combined_features[:2048]
        
        return combined_features
    
    def _make_predictions(self, visual_features: np.ndarray) -> Dict[str, Any]:
        """Make predictions using learned models"""
        self.feature_extractor.eval()
        self.performance_predictor.eval()
        
        with torch.no_grad():
            # Convert to tensor
            features_tensor = torch.FloatTensor(visual_features).unsqueeze(0).to(self.device)
            
            # Extract learned features
            learned_features = self.feature_extractor(features_tensor)
            
            # Predict performance
            performance_score = self.performance_predictor(learned_features).item()
            
            # Additional predictions
            quality_score = self._predict_quality(learned_features)
            engagement_score = self._predict_engagement(learned_features)
            virality_score = self._predict_virality(learned_features)
        
        return {
            "performance_score": performance_score,
            "quality_score": quality_score,
            "engagement_score": engagement_score,
            "virality_score": virality_score,
            "confidence": self._calculate_prediction_confidence(learned_features)
        }
    
    def _predict_quality(self, features: torch.Tensor) -> float:
        """Predict content quality"""
        # Simplified quality prediction
        quality_weights = torch.randn(features.shape[-1]).to(self.device)
        quality_score = torch.sigmoid(torch.sum(features * quality_weights)).item()
        return quality_score
    
    def _predict_engagement(self, features: torch.Tensor) -> float:
        """Predict user engagement"""
        # Simplified engagement prediction
        engagement_weights = torch.randn(features.shape[-1]).to(self.device)
        engagement_score = torch.sigmoid(torch.sum(features * engagement_weights) * 1.2).item()
        return engagement_score
    
    def _predict_virality(self, features: torch.Tensor) -> float:
        """Predict viral potential"""
        # Simplified virality prediction
        virality_weights = torch.randn(features.shape[-1]).to(self.device)
        virality_score = torch.sigmoid(torch.sum(features * virality_weights) * 0.8).item()
        return virality_score
    
    def _calculate_prediction_confidence(self, features: torch.Tensor) -> float:
        """Calculate confidence in predictions"""
        # Based on feature variance and model certainty
        feature_std = torch.std(features).item()
        confidence = 1.0 - min(1.0, feature_std * 0.5)
        return confidence
    
    def _process_user_feedback(
        self,
        video_path: str,
        visual_features: np.ndarray,
        user_feedback: Dict[str, Any],
        performance_data: Optional[Dict[str, Any]]
    ):
        """Process and store user feedback"""
        # Create interaction record
        interaction = UserInteraction(
            timestamp=time.time(),
            video_id=self._generate_video_id(video_path),
            action_type=user_feedback.get("action", "unknown"),
            feedback_type=FeedbackType(user_feedback.get("type", "neutral")),
            context=user_feedback.get("context", {}),
            visual_features=visual_features,
            performance_metrics=performance_data
        )
        
        # Convert to learning sample
        label = self._feedback_to_label(interaction.feedback_type)
        weight = self._calculate_sample_weight(interaction)
        
        sample = LearningSample(
            features=visual_features,
            label=label,
            metadata={
                "video_id": interaction.video_id,
                "timestamp": interaction.timestamp,
                "action": interaction.action_type
            },
            weight=weight
        )
        
        # Add to experience buffer
        self.experience_buffer.append(sample)
        
        # Update pattern library
        self._update_pattern_library(visual_features, interaction)
    
    def _feedback_to_label(self, feedback_type: FeedbackType) -> float:
        """Convert feedback type to numerical label"""
        label_map = {
            FeedbackType.POSITIVE: 1.0,
            FeedbackType.SHARE: 0.9,
            FeedbackType.EDIT: 0.6,
            FeedbackType.NEUTRAL: 0.5,
            FeedbackType.SKIP: 0.3,
            FeedbackType.NEGATIVE: 0.1,
            FeedbackType.DELETE: 0.0
        }
        return label_map.get(feedback_type, 0.5)
    
    def _calculate_sample_weight(self, interaction: UserInteraction) -> float:
        """Calculate importance weight for learning sample"""
        weight = 1.0
        
        # Recent interactions are more important
        age = time.time() - interaction.timestamp
        recency_weight = np.exp(-age / (7 * 24 * 3600))  # Decay over a week
        weight *= recency_weight
        
        # Strong feedback is more important
        if interaction.feedback_type in [FeedbackType.POSITIVE, FeedbackType.NEGATIVE]:
            weight *= 1.5
        elif interaction.feedback_type == FeedbackType.SHARE:
            weight *= 2.0
        
        return weight
    
    def _update_models(self, mode: LearningMode) -> Dict[str, Any]:
        """Update models based on accumulated experience"""
        if mode == LearningMode.ONLINE:
            return self._online_learning()
        elif mode == LearningMode.BATCH:
            return self._batch_learning()
        elif mode == LearningMode.TRANSFER:
            return self._transfer_learning()
        elif mode == LearningMode.REINFORCEMENT:
            return self._reinforcement_learning()
        else:
            return {"updated": False, "reason": "Unknown learning mode"}
    
    def _online_learning(self) -> Dict[str, Any]:
        """Perform online learning from recent samples"""
        # Sample from experience buffer
        batch_size = min(self.learning_config["batch_size"], len(self.experience_buffer))
        indices = np.random.choice(len(self.experience_buffer), batch_size, replace=False)
        samples = [self.experience_buffer[i] for i in indices]
        
        # Create dataset and dataloader
        dataset = InteractionDataset(samples)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
        
        # Training loop
        self.feature_extractor.train()
        self.performance_predictor.train()
        
        total_loss = 0
        for features, labels, weights in dataloader:
            features = features.to(self.device)
            labels = labels.to(self.device)
            weights = weights.to(self.device)
            
            # Forward pass
            learned_features = self.feature_extractor(features)
            predictions = self.performance_predictor(learned_features)
            
            # Calculate weighted loss
            loss = nn.BCELoss(reduction='none')(predictions, labels)
            weighted_loss = (loss * weights).mean()
            
            # Backward pass
            self.feature_optimizer.zero_grad()
            self.predictor_optimizer.zero_grad()
            weighted_loss.backward()
            self.feature_optimizer.step()
            self.predictor_optimizer.step()
            
            total_loss += weighted_loss.item()
        
        # Update model version
        self.current_version += 1
        
        # Save checkpoint if needed
        if self.current_version % self.learning_config["model_checkpoint_interval"] == 0:
            self._save_models()
        
        return {
            "updated": True,
            "mode": "online",
            "samples_used": batch_size,
            "average_loss": total_loss / len(dataloader) if len(dataloader) > 0 else 0,
            "model_version": self.current_version
        }
    
    def _batch_learning(self) -> Dict[str, Any]:
        """Perform batch learning on all accumulated data"""
        # Use all samples in buffer
        samples = list(self.experience_buffer)
        
        if len(samples) < self.learning_config["min_samples"]:
            return {"updated": False, "reason": "Insufficient samples for batch learning"}
        
        # Create dataset and dataloader
        dataset = InteractionDataset(samples)
        dataloader = DataLoader(
            dataset, 
            batch_size=self.learning_config["batch_size"], 
            shuffle=True
        )
        
        # Multiple epochs for batch learning
        num_epochs = 5
        total_loss = 0
        
        for epoch in range(num_epochs):
            epoch_loss = 0
            self.feature_extractor.train()
            self.performance_predictor.train()
            
            for features, labels, weights in dataloader:
                features = features.to(self.device)
                labels = labels.to(self.device)
                weights = weights.to(self.device)
                
                # Forward pass
                learned_features = self.feature_extractor(features)
                predictions = self.performance_predictor(learned_features)
                
                # Calculate weighted loss
                loss = nn.BCELoss(reduction='none')(predictions, labels)
                weighted_loss = (loss * weights).mean()
                
                # Backward pass
                self.feature_optimizer.zero_grad()
                self.predictor_optimizer.zero_grad()
                weighted_loss.backward()
                self.feature_optimizer.step()
                self.predictor_optimizer.step()
                
                epoch_loss += weighted_loss.item()
            
            total_loss += epoch_loss
        
        # Update model version
        self.current_version += 1
        self._save_models()
        
        return {
            "updated": True,
            "mode": "batch",
            "samples_used": len(samples),
            "epochs": num_epochs,
            "average_loss": total_loss / (num_epochs * len(dataloader)),
            "model_version": self.current_version
        }
    
    def _transfer_learning(self) -> Dict[str, Any]:
        """Perform transfer learning from pre-trained models"""
        # Simplified transfer learning - would load pre-trained weights in production
        return {
            "updated": False,
            "mode": "transfer",
            "reason": "Transfer learning requires pre-trained model"
        }
    
    def _reinforcement_learning(self) -> Dict[str, Any]:
        """Perform reinforcement learning based on rewards"""
        # Simplified RL - would implement proper RL algorithm in production
        return {
            "updated": False,
            "mode": "reinforcement",
            "reason": "Reinforcement learning not fully implemented"
        }
    
    def _identify_patterns(self, visual_features: np.ndarray) -> List[Dict[str, Any]]:
        """Identify learned patterns in visual features"""
        patterns = []
        
        # Check against pattern library
        for pattern_name, pattern_data in self.pattern_library.items():
            similarity = self._calculate_pattern_similarity(
                visual_features,
                pattern_data["features"]
            )
            
            if similarity > 0.7:  # Threshold for pattern match
                patterns.append({
                    "name": pattern_name,
                    "similarity": similarity,
                    "performance": pattern_data.get("average_performance", 0),
                    "frequency": pattern_data.get("frequency", 0)
                })
        
        # Sort by similarity
        patterns.sort(key=lambda x: x["similarity"], reverse=True)
        
        return patterns[:5]  # Return top 5 patterns
    
    def _calculate_pattern_similarity(self, features1: np.ndarray, features2: np.ndarray) -> float:
        """Calculate similarity between feature vectors"""
        # Cosine similarity
        dot_product = np.dot(features1, features2)
        norm1 = np.linalg.norm(features1)
        norm2 = np.linalg.norm(features2)
        
        if norm1 == 0 or norm2 == 0:
            return 0
        
        return dot_product / (norm1 * norm2)
    
    def _update_pattern_library(self, features: np.ndarray, interaction: UserInteraction):
        """Update pattern library with new patterns"""
        # Generate pattern ID
        pattern_id = hashlib.md5(features.tobytes()).hexdigest()[:8]
        
        if pattern_id in self.pattern_library:
            # Update existing pattern
            pattern = self.pattern_library[pattern_id]
            pattern["frequency"] += 1
            pattern["interactions"].append(interaction.feedback_type.value)
            
            # Update average performance
            if interaction.performance_metrics:
                perf = interaction.performance_metrics.get("score", 0)
                pattern["total_performance"] += perf
                pattern["average_performance"] = pattern["total_performance"] / pattern["frequency"]
        else:
            # Create new pattern
            self.pattern_library[pattern_id] = {
                "features": features,
                "frequency": 1,
                "interactions": [interaction.feedback_type.value],
                "total_performance": interaction.performance_metrics.get("score", 0) if interaction.performance_metrics else 0,
                "average_performance": interaction.performance_metrics.get("score", 0) if interaction.performance_metrics else 0,
                "created_at": time.time()
            }
        
        # Limit pattern library size
        if len(self.pattern_library) > 1000:
            # Remove oldest patterns
            sorted_patterns = sorted(
                self.pattern_library.items(),
                key=lambda x: x[1]["created_at"]
            )
            self.pattern_library = dict(sorted_patterns[-1000:])
    
    def _generate_recommendations(
        self,
        visual_features: np.ndarray,
        predictions: Dict[str, Any],
        patterns: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate recommendations based on learning"""
        recommendations = []
        
        # Based on predictions
        if predictions["performance_score"] < 0.5:
            recommendations.append("Consider improving visual quality for better performance")
        
        if predictions["engagement_score"] < 0.6:
            recommendations.append("Add more dynamic elements to increase engagement")
        
        if predictions["virality_score"] > 0.8:
            recommendations.append("High viral potential detected - optimize for sharing")
        
        # Based on patterns
        if patterns:
            top_pattern = patterns[0]
            if top_pattern["performance"] > 0.7:
                recommendations.append(f"Uses successful pattern '{top_pattern['name']}' - maintain this style")
            elif top_pattern["performance"] < 0.3:
                recommendations.append(f"Pattern '{top_pattern['name']}' has low performance - consider alternatives")
        
        # Based on confidence
        if predictions["confidence"] < 0.5:
            recommendations.append("Low prediction confidence - gather more user feedback")
        
        return recommendations
    
    def _track_performance(self, performance_data: Dict[str, Any]):
        """Track model performance over time"""
        self.performance_history.append({
            "timestamp": time.time(),
            "metrics": performance_data,
            "model_version": self.current_version
        })
    
    def _calculate_current_performance(self) -> Dict[str, Any]:
        """Calculate current model performance metrics"""
        if not self.performance_history:
            return {"accuracy": 0, "trend": "neutral"}
        
        recent_performance = list(self.performance_history)[-10:]
        
        # Calculate average metrics
        avg_metrics = {}
        for metric_name in recent_performance[0]["metrics"].keys():
            values = [p["metrics"].get(metric_name, 0) for p in recent_performance]
            avg_metrics[metric_name] = np.mean(values)
        
        # Calculate trend
        if len(recent_performance) >= 2:
            old_score = recent_performance[0]["metrics"].get("score", 0)
            new_score = recent_performance[-1]["metrics"].get("score", 0)
            if new_score > old_score * 1.1:
                trend = "improving"
            elif new_score < old_score * 0.9:
                trend = "declining"
            else:
                trend = "stable"
        else:
            trend = "neutral"
        
        return {
            "average_metrics": avg_metrics,
            "trend": trend,
            "samples_evaluated": len(recent_performance)
        }
    
    def _get_ab_test_status(self) -> Dict[str, Any]:
        """Get status of A/B tests"""
        active_tests = []
        
        for test_id, test_data in self.ab_tests.items():
            if test_data.get("active", False):
                active_tests.append({
                    "test_id": test_id,
                    "variant_a_performance": test_data.get("variant_a_performance", 0),
                    "variant_b_performance": test_data.get("variant_b_performance", 0),
                    "samples_collected": test_data.get("samples", 0),
                    "confidence": test_data.get("confidence", 0)
                })
        
        return {
            "active_tests": len(active_tests),
            "tests": active_tests
        }
    
    def _generate_video_id(self, video_path: str) -> str:
        """Generate unique ID for video"""
        return hashlib.md5(video_path.encode()).hexdigest()[:12]
    
    def _save_models(self):
        """Save model checkpoints"""
        checkpoint_dir = Path("model_checkpoints") / f"system_{self.system_id}"
        checkpoint_dir.mkdir(parents=True, exist_ok=True)
        
        # Save feature extractor
        torch.save(
            self.feature_extractor.state_dict(),
            checkpoint_dir / f"feature_extractor_v{self.current_version}.pth"
        )
        
        # Save performance predictor
        torch.save(
            self.performance_predictor.state_dict(),
            checkpoint_dir / f"performance_predictor_v{self.current_version}.pth"
        )
        
        # Save pattern library
        with open(checkpoint_dir / f"pattern_library_v{self.current_version}.pkl", "wb") as f:
            pickle.dump(self.pattern_library, f)
        
        # Keep only last 5 versions
        self._cleanup_old_checkpoints(checkpoint_dir)
    
    def _load_models(self):
        """Load model checkpoints if available"""
        checkpoint_dir = Path("model_checkpoints") / f"system_{self.system_id}"
        
        if not checkpoint_dir.exists():
            return
        
        # Find latest version
        feature_files = list(checkpoint_dir.glob("feature_extractor_v*.pth"))
        if not feature_files:
            return
        
        latest_file = max(feature_files, key=lambda x: int(x.stem.split("_v")[1]))
        version = int(latest_file.stem.split("_v")[1])
        
        try:
            # Load feature extractor
            self.feature_extractor.load_state_dict(
                torch.load(latest_file, map_location=self.device)
            )
            
            # Load performance predictor
            predictor_file = checkpoint_dir / f"performance_predictor_v{version}.pth"
            if predictor_file.exists():
                self.performance_predictor.load_state_dict(
                    torch.load(predictor_file, map_location=self.device)
                )
            
            # Load pattern library
            pattern_file = checkpoint_dir / f"pattern_library_v{version}.pkl"
            if pattern_file.exists():
                with open(pattern_file, "rb") as f:
                    self.pattern_library = pickle.load(f)
            
            self.current_version = version
            self.logger.info(f"Loaded model version {version}")
            
        except Exception as e:
            self.logger.error(f"Error loading models: {str(e)}")
    
    def _cleanup_old_checkpoints(self, checkpoint_dir: Path):
        """Remove old model checkpoints"""
        all_files = list(checkpoint_dir.glob("*_v*.pth")) + list(checkpoint_dir.glob("*_v*.pkl"))
        
        if len(all_files) <= 15:  # Keep last 5 versions (3 files per version)
            return
        
        # Group by version
        versions = {}
        for file in all_files:
            version = int(file.stem.split("_v")[1])
            if version not in versions:
                versions[version] = []
            versions[version].append(file)
        
        # Keep only last 5 versions
        sorted_versions = sorted(versions.keys())
        for version in sorted_versions[:-5]:
            for file in versions[version]:
                file.unlink()
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            "status": "error",
            "error": error_message,
            "predictions": {},
            "system_id": self.system_id,
            "timestamp": time.time()
        }

# Auto-registration with base class
engine = VisualLearningEngine()
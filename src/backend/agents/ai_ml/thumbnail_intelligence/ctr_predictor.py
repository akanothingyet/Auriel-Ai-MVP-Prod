"""
Click-Through Rate Prediction Neural Network
Advanced CNN model for predicting thumbnail CTR based on visual features
"""

import os
import cv2
import numpy as np
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
import torchvision.transforms as transforms
from PIL import Image

logger = logging.getLogger(__name__)

@dataclass
class CTRPrediction:
    """CTR prediction result"""
    predicted_ctr: float
    confidence_score: float
    feature_importance: Dict[str, float]
    platform_scores: Dict[str, float]
    demographic_scores: Dict[str, float]
    metadata: Dict[str, Any]

class ThumbnailCTRDataset(Dataset):
    """Dataset for training CTR prediction model"""
    
    def __init__(self, data_path: str, transform=None):
        self.data_path = Path(data_path)
        self.transform = transform
        self.samples = self._load_samples()
    
    def _load_samples(self) -> List[Dict]:
        """Load training samples with CTR data"""
        samples = []
        
        try:
            # Look for training data files
            for data_file in self.data_path.glob("*.json"):
                with open(data_file, 'r') as f:
                    batch_data = json.load(f)
                    samples.extend(batch_data)
            
            logger.info(f"Loaded {len(samples)} training samples")
            return samples
            
        except Exception as e:
            logger.warning(f"Could not load training data: {e}")
            return []
    
    def __len__(self):
        return len(self.samples)
    
    def __getitem__(self, idx):
        sample = self.samples[idx]
        
        # Load image
        image_path = Path(self.data_path) / sample['image_path']
        image = Image.open(image_path).convert('RGB')
        
        if self.transform:
            image = self.transform(image)
        
        # Get CTR and metadata
        ctr = float(sample['ctr'])
        features = {
            'platform': sample.get('platform', 'youtube'),
            'has_face': sample.get('has_face', False),
            'has_text': sample.get('has_text', False),
            'color_dominant': sample.get('color_dominant', 'unknown'),
            'emotion': sample.get('emotion', 'neutral')
        }
        
        return image, ctr, features

class CTRPredictorCNN(nn.Module):
    """Convolutional Neural Network for CTR prediction"""
    
    def __init__(self, num_platforms=4, num_emotions=6):
        super(CTRPredictorCNN, self).__init__()
        
        # CNN backbone for image features
        self.conv_layers = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            
            nn.Conv2d(32, 64, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            
            nn.Conv2d(64, 128, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            
            nn.Conv2d(128, 256, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((8, 8))
        )
        
        # Feature fusion layers
        self.feature_fc = nn.Sequential(
            nn.Linear(256 * 8 * 8, 512),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.3)
        )
        
        # Platform-specific branches
        self.platform_branch = nn.Sequential(
            nn.Linear(256 + num_platforms, 128),
            nn.ReLU(),
            nn.Linear(128, 64)
        )
        
        # Emotion-specific branches
        self.emotion_branch = nn.Sequential(
            nn.Linear(256 + num_emotions, 128),
            nn.ReLU(),
            nn.Linear(128, 64)
        )
        
        # Final prediction layers
        self.final_layers = nn.Sequential(
            nn.Linear(256 + 64 + 64 + 2, 128),  # image + platform + emotion + binary features
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()  # Output CTR between 0 and 1
        )
        
        self.num_platforms = num_platforms
        self.num_emotions = num_emotions
        
    def forward(self, image, platform_encoded, emotion_encoded, binary_features):
        # Extract image features
        x = self.conv_layers(image)
        x = x.view(x.size(0), -1)
        image_features = self.feature_fc(x)
        
        # Platform branch
        platform_input = torch.cat([image_features, platform_encoded], dim=1)
        platform_features = self.platform_branch(platform_input)
        
        # Emotion branch
        emotion_input = torch.cat([image_features, emotion_encoded], dim=1)
        emotion_features = self.emotion_branch(emotion_input)
        
        # Combine all features
        combined = torch.cat([
            image_features,
            platform_features,
            emotion_features,
            binary_features
        ], dim=1)
        
        # Final prediction
        ctr_pred = self.final_layers(combined)
        return ctr_pred.squeeze()

class CTRPredictor:
    """Advanced CTR prediction system with neural networks"""
    
    def __init__(self, model_path: str = None, config: Dict = None):
        self.config = config or {}
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = None
        self.transform = self._setup_transforms()
        self.platform_encoder = self._setup_encoders()
        
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)
        else:
            self.model = CTRPredictorCNN()
            logger.warning("No pre-trained model found. Using untrained model.")
    
    def _setup_transforms(self):
        """Setup image preprocessing transforms"""
        return transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],
                               std=[0.229, 0.224, 0.225])
        ])
    
    def _setup_encoders(self):
        """Setup categorical encoders"""
        return {
            'platform': {
                'youtube': 0, 'tiktok': 1, 'instagram': 2, 'twitter': 3
            },
            'emotion': {
                'excitement': 0, 'curiosity': 1, 'surprise': 2,
                'joy': 3, 'neutral': 4, 'other': 5
            }
        }
    
    def predict_ctr(self, image_path: str, metadata: Dict = None) -> CTRPrediction:
        """Predict CTR for a thumbnail image"""
        try:
            if self.model is None:
                logger.error("Model not loaded")
                return self._default_prediction()
            
            # Load and preprocess image
            image = Image.open(image_path).convert('RGB')
            image_tensor = self.transform(image).unsqueeze(0).to(self.device)
            
            # Prepare metadata features
            features = self._extract_features(image_path, metadata or {})
            
            # Encode categorical features
            platform_encoded = self._encode_platform(features['platform'])
            emotion_encoded = self._encode_emotion(features['emotion'])
            binary_features = torch.tensor([
                features['has_face'], features['has_text']
            ], dtype=torch.float32).unsqueeze(0).to(self.device)
            
            # Make prediction
            self.model.eval()
            with torch.no_grad():
                predicted_ctr = self.model(
                    image_tensor,
                    platform_encoded,
                    emotion_encoded,
                    binary_features
                ).item()
            
            # Calculate confidence and feature importance
            confidence = self._calculate_confidence(predicted_ctr, features)
            importance = self._calculate_feature_importance(features)
            platform_scores = self._calculate_platform_scores(image_tensor, features)
            demographic_scores = self._calculate_demographic_scores(features)
            
            return CTRPrediction(
                predicted_ctr=predicted_ctr,
                confidence_score=confidence,
                feature_importance=importance,
                platform_scores=platform_scores,
                demographic_scores=demographic_scores,
                metadata={
                    'model_version': '1.0',
                    'prediction_time': datetime.now().isoformat(),
                    'features_used': features
                }
            )
            
        except Exception as e:
            logger.error(f"CTR prediction failed: {e}")
            return self._default_prediction()
    
    def batch_predict(self, image_paths: List[str], 
                     metadata_list: List[Dict] = None) -> List[CTRPrediction]:
        """Predict CTR for multiple thumbnails"""
        predictions = []
        
        for i, image_path in enumerate(image_paths):
            metadata = metadata_list[i] if metadata_list else None
            prediction = self.predict_ctr(image_path, metadata)
            predictions.append(prediction)
        
        return predictions
    
    def _extract_features(self, image_path: str, metadata: Dict) -> Dict:
        """Extract features from image and metadata"""
        features = {
            'platform': metadata.get('platform', 'youtube'),
            'emotion': metadata.get('emotion', 'neutral'),
            'has_face': self._detect_face(image_path),
            'has_text': self._detect_text(image_path)
        }
        
        # Add visual features
        visual_features = self._extract_visual_features(image_path)
        features.update(visual_features)
        
        return features
    
    def _detect_face(self, image_path: str) -> bool:
        """Detect if image contains faces (simplified)"""
        try:
            # This would use a proper face detection model
            # For now, return a placeholder
            return np.random.random() > 0.5
            
        except Exception as e:
            logger.error(f"Face detection failed: {e}")
            return False
    
    def _detect_text(self, image_path: str) -> bool:
        """Detect if image contains text (simplified)"""
        try:
            # This would use OCR or text detection model
            # For now, return a placeholder
            return np.random.random() > 0.4
            
        except Exception as e:
            logger.error(f"Text detection failed: {e}")
            return False
    
    def _extract_visual_features(self, image_path: str) -> Dict:
        """Extract visual features from image"""
        try:
            image = cv2.imread(image_path)
            
            # Color features
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            avg_hue = np.mean(hsv[:, :, 0])
            avg_saturation = np.mean(hsv[:, :, 1])
            avg_brightness = np.mean(hsv[:, :, 2])
            
            # Edge density (complexity measure)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            
            # Contrast measure
            contrast = np.std(gray)
            
            return {
                'avg_hue': float(avg_hue),
                'avg_saturation': float(avg_saturation),
                'avg_brightness': float(avg_brightness),
                'edge_density': float(edge_density),
                'contrast': float(contrast)
            }
            
        except Exception as e:
            logger.error(f"Visual feature extraction failed: {e}")
            return {
                'avg_hue': 0.0,
                'avg_saturation': 0.0,
                'avg_brightness': 0.0,
                'edge_density': 0.0,
                'contrast': 0.0
            }
    
    def _encode_platform(self, platform: str) -> torch.Tensor:
        """One-hot encode platform"""
        platform_idx = self.platform_encoder['platform'].get(platform, 0)
        encoded = torch.zeros(len(self.platform_encoder['platform']))
        encoded[platform_idx] = 1.0
        return encoded.unsqueeze(0).to(self.device)
    
    def _encode_emotion(self, emotion: str) -> torch.Tensor:
        """One-hot encode emotion"""
        emotion_idx = self.platform_encoder['emotion'].get(emotion, 4)  # Default to neutral
        encoded = torch.zeros(len(self.platform_encoder['emotion']))
        encoded[emotion_idx] = 1.0
        return encoded.unsqueeze(0).to(self.device)
    
    def _calculate_confidence(self, predicted_ctr: float, features: Dict) -> float:
        """Calculate prediction confidence score"""
        try:
            # Base confidence from prediction certainty
            certainty = 1.0 - abs(predicted_ctr - 0.5) * 2  # Higher for extreme values
            
            # Adjust based on feature quality
            feature_quality = 0.5
            if features.get('has_face'):
                feature_quality += 0.2
            if features.get('has_text'):
                feature_quality += 0.1
            if features.get('contrast', 0) > 50:  # Good contrast
                feature_quality += 0.2
            
            confidence = (certainty * 0.6 + feature_quality * 0.4)
            return np.clip(confidence, 0.1, 0.95)
            
        except Exception as e:
            logger.error(f"Confidence calculation failed: {e}")
            return 0.5
    
    def _calculate_feature_importance(self, features: Dict) -> Dict[str, float]:
        """Calculate feature importance for prediction explanation"""
        importance = {}
        
        try:
            # Base importance scores (would be learned from model)
            importance['visual_appeal'] = 0.3
            importance['face_presence'] = 0.25 if features.get('has_face') else 0.1
            importance['text_overlay'] = 0.2 if features.get('has_text') else 0.05
            importance['color_harmony'] = 0.15
            importance['contrast'] = 0.1
            importance['platform_optimization'] = 0.1
            
            # Normalize to sum to 1
            total = sum(importance.values())
            importance = {k: v/total for k, v in importance.items()}
            
            return importance
            
        except Exception as e:
            logger.error(f"Feature importance calculation failed: {e}")
            return {'unknown': 1.0}
    
    def _calculate_platform_scores(self, image_tensor: torch.Tensor, 
                                 features: Dict) -> Dict[str, float]:
        """Calculate platform-specific CTR predictions"""
        platform_scores = {}
        
        try:
            platforms = ['youtube', 'tiktok', 'instagram', 'twitter']
            
            for platform in platforms:
                # Use current features but change platform
                platform_encoded = self._encode_platform(platform)
                emotion_encoded = self._encode_emotion(features['emotion'])
                binary_features = torch.tensor([
                    features['has_face'], features['has_text']
                ], dtype=torch.float32).unsqueeze(0).to(self.device)
                
                if self.model is not None:
                    self.model.eval()
                    with torch.no_grad():
                        score = self.model(
                            image_tensor,
                            platform_encoded,
                            emotion_encoded,
                            binary_features
                        ).item()
                    platform_scores[platform] = score
                else:
                    # Placeholder scores
                    platform_scores[platform] = np.random.uniform(0.02, 0.15)
            
            return platform_scores
            
        except Exception as e:
            logger.error(f"Platform score calculation failed: {e}")
            return {p: 0.05 for p in ['youtube', 'tiktok', 'instagram', 'twitter']}
    
    def _calculate_demographic_scores(self, features: Dict) -> Dict[str, float]:
        """Calculate demographic-specific CTR predictions"""
        # Placeholder implementation
        return {
            'age_13_17': np.random.uniform(0.03, 0.12),
            'age_18_24': np.random.uniform(0.04, 0.15),
            'age_25_34': np.random.uniform(0.03, 0.13),
            'age_35_44': np.random.uniform(0.02, 0.10),
            'age_45_plus': np.random.uniform(0.01, 0.08)
        }
    
    def _default_prediction(self) -> CTRPrediction:
        """Return default prediction when model fails"""
        return CTRPrediction(
            predicted_ctr=0.05,  # Average CTR baseline
            confidence_score=0.3,
            feature_importance={'unknown': 1.0},
            platform_scores={
                'youtube': 0.05,
                'tiktok': 0.08,
                'instagram': 0.04,
                'twitter': 0.03
            },
            demographic_scores={
                'age_13_17': 0.06,
                'age_18_24': 0.07,
                'age_25_34': 0.05,
                'age_35_44': 0.04,
                'age_45_plus': 0.03
            },
            metadata={'error': 'Model prediction failed, using defaults'}
        )
    
    def train_model(self, data_path: str, epochs: int = 50, batch_size: int = 32):
        """Train the CTR prediction model"""
        try:
            logger.info(f"Starting model training with data from {data_path}")
            
            # Setup dataset and dataloader
            dataset = ThumbnailCTRDataset(data_path, transform=self.transform)
            if len(dataset) == 0:
                logger.warning("No training data found")
                return
            
            dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)
            
            # Setup model, optimizer, and loss
            self.model = CTRPredictorCNN().to(self.device)
            optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
            criterion = nn.MSELoss()
            
            # Training loop
            self.model.train()
            for epoch in range(epochs):
                total_loss = 0.0
                num_batches = 0
                
                for images, ctrs, features_batch in dataloader:
                    images = images.to(self.device)
                    ctrs = ctrs.to(self.device).float()
                    
                    # Prepare batch features (simplified)
                    platform_encoded = torch.zeros(len(images), 4).to(self.device)
                    emotion_encoded = torch.zeros(len(images), 6).to(self.device)
                    binary_features = torch.zeros(len(images), 2).to(self.device)
                    
                    # Zero gradients
                    optimizer.zero_grad()
                    
                    # Forward pass
                    predictions = self.model(images, platform_encoded, 
                                           emotion_encoded, binary_features)
                    
                    # Calculate loss
                    loss = criterion(predictions, ctrs)
                    
                    # Backward pass
                    loss.backward()
                    optimizer.step()
                    
                    total_loss += loss.item()
                    num_batches += 1
                
                avg_loss = total_loss / num_batches if num_batches > 0 else 0
                logger.info(f"Epoch {epoch+1}/{epochs}, Loss: {avg_loss:.4f}")
            
            logger.info("Model training completed")
            
        except Exception as e:
            logger.error(f"Model training failed: {e}")
    
    def save_model(self, model_path: str):
        """Save trained model"""
        try:
            if self.model is not None:
                torch.save({
                    'model_state_dict': self.model.state_dict(),
                    'platform_encoder': self.platform_encoder,
                    'config': self.config
                }, model_path)
                logger.info(f"Model saved to {model_path}")
            else:
                logger.error("No model to save")
                
        except Exception as e:
            logger.error(f"Model saving failed: {e}")
    
    def load_model(self, model_path: str):
        """Load pre-trained model"""
        try:
            checkpoint = torch.load(model_path, map_location=self.device)
            
            self.model = CTRPredictorCNN().to(self.device)
            self.model.load_state_dict(checkpoint['model_state_dict'])
            self.platform_encoder = checkpoint.get('platform_encoder', self.platform_encoder)
            self.config = checkpoint.get('config', self.config)
            
            logger.info(f"Model loaded from {model_path}")
            
        except Exception as e:
            logger.error(f"Model loading failed: {e}")
            self.model = None
    
    def evaluate_model(self, test_data_path: str) -> Dict[str, float]:
        """Evaluate model performance on test data"""
        try:
            if self.model is None:
                logger.error("No model to evaluate")
                return {}
            
            test_dataset = ThumbnailCTRDataset(test_data_path, transform=self.transform)
            if len(test_dataset) == 0:
                logger.warning("No test data found")
                return {}
            
            test_loader = DataLoader(test_dataset, batch_size=32, shuffle=False)
            
            self.model.eval()
            all_predictions = []
            all_targets = []
            
            with torch.no_grad():
                for images, ctrs, features_batch in test_loader:
                    images = images.to(self.device)
                    ctrs = ctrs.to(self.device).float()
                    
                    # Simplified feature encoding for evaluation
                    platform_encoded = torch.zeros(len(images), 4).to(self.device)
                    emotion_encoded = torch.zeros(len(images), 6).to(self.device)
                    binary_features = torch.zeros(len(images), 2).to(self.device)
                    
                    predictions = self.model(images, platform_encoded, 
                                           emotion_encoded, binary_features)
                    
                    all_predictions.extend(predictions.cpu().numpy())
                    all_targets.extend(ctrs.cpu().numpy())
            
            # Calculate metrics
            predictions = np.array(all_predictions)
            targets = np.array(all_targets)
            
            mse = np.mean((predictions - targets) ** 2)
            mae = np.mean(np.abs(predictions - targets))
            correlation = np.corrcoef(predictions, targets)[0, 1] if len(predictions) > 1 else 0
            
            metrics = {
                'mse': float(mse),
                'mae': float(mae),
                'correlation': float(correlation),
                'samples_evaluated': len(predictions)
            }
            
            logger.info(f"Model evaluation completed: {metrics}")
            return metrics
            
        except Exception as e:
            logger.error(f"Model evaluation failed: {e}")
            return {}
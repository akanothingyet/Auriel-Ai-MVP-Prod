"""
Visual Feature Extractor
=======================

Extracts visual features from images and video frames using pre-trained models.
"""

from typing import List, Optional, Union, Dict, Any, Tuple
import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as transforms
import numpy as np
from PIL import Image
from pathlib import Path

from ..core.base_model import BaseModel
from ..core.interfaces import FeatureExtractorInterface
from ..config.model_config import ModelConfig, get_visual_feature_config
from .feature_vector import FeatureVector, FeatureMetadata
import logging

logger = logging.getLogger(__name__)


class VisualFeatureExtractor(BaseModel, FeatureExtractorInterface):
    """Extracts visual features from images and video frames."""
    
    def __init__(self, config: Optional[ModelConfig] = None, **kwargs):
        """
        Initialize visual feature extractor.
        
        Args:
            config: Model configuration
            **kwargs: Additional arguments
        """
        if config is None:
            config = get_visual_feature_config()
        
        super().__init__(config, **kwargs)
        
        # Initialize backbone model
        self._init_backbone()
        
        # Feature extraction layer
        self.feature_layer = self._get_feature_layer()
        
        # Optional projection head
        if config.custom_params.get('use_projection', False):
            self.projection = nn.Sequential(
                nn.Linear(self._backbone_output_dim, config.feature_dim),
                nn.ReLU(),
                nn.BatchNorm1d(config.feature_dim)
            )
        else:
            self.projection = None
        
        # Image preprocessing
        self.preprocess_transform = self._get_preprocess_transform()
        
        # Move to device
        self.post_init()
    
    def _init_backbone(self):
        """Initialize pre-trained backbone model."""
        model_name = self.config.pretrained_model.lower()
        
        # Map of supported models
        model_map = {
            'resnet50': (models.resnet50, 2048),
            'resnet101': (models.resnet101, 2048),
            'resnet152': (models.resnet152, 2048),
            'efficientnet_b0': (models.efficientnet_b0, 1280),
            'efficientnet_b4': (models.efficientnet_b4, 1792),
            'efficientnet_b7': (models.efficientnet_b7, 2560),
            'vgg16': (models.vgg16, 4096),
            'vgg19': (models.vgg19, 4096),
            'mobilenet_v2': (models.mobilenet_v2, 1280),
            'densenet121': (models.densenet121, 1024),
            'densenet169': (models.densenet169, 1664),
            'inception_v3': (models.inception_v3, 2048),
        }
        
        if model_name not in model_map:
            raise ValueError(f"Unsupported model: {model_name}")
        
        model_class, output_dim = model_map[model_name]
        self._backbone_output_dim = output_dim
        
        # Load pre-trained model
        self.backbone = model_class(pretrained=self.config.use_pretrained)
        
        # Remove classification head
        if model_name.startswith('resnet'):
            self.backbone = nn.Sequential(*list(self.backbone.children())[:-1])
        elif model_name.startswith('efficientnet'):
            self.backbone.classifier = nn.Identity()
        elif model_name.startswith('vgg'):
            self.backbone.classifier = nn.Identity()
        elif model_name == 'mobilenet_v2':
            self.backbone.classifier = nn.Identity()
        elif model_name.startswith('densenet'):
            self.backbone.classifier = nn.Identity()
        elif model_name == 'inception_v3':
            self.backbone.fc = nn.Identity()
            self.backbone.aux_logits = False
        
        # Freeze backbone if specified
        if self.config.freeze_backbone:
            for param in self.backbone.parameters():
                param.requires_grad = False
            logger.info(f"Froze {model_name} backbone")
        
        # Fine-tune specific layers
        if self.config.fine_tune_layers > 0:
            self._setup_fine_tuning()
    
    def _setup_fine_tuning(self):
        """Setup fine-tuning for specific layers."""
        # Get all layers
        layers = []
        for name, module in self.backbone.named_modules():
            if len(list(module.children())) == 0:  # Leaf module
                layers.append((name, module))
        
        # Unfreeze last N layers
        num_layers = len(layers)
        start_idx = max(0, num_layers - self.config.fine_tune_layers)
        
        for i, (name, module) in enumerate(layers[start_idx:]):
            for param in module.parameters():
                param.requires_grad = True
        
        logger.info(f"Fine-tuning last {self.config.fine_tune_layers} layers")
    
    def _get_feature_layer(self) -> Optional[str]:
        """Get the name of the feature extraction layer."""
        model_name = self.config.pretrained_model.lower()
        
        # For models where we already removed the classifier
        # the output is the feature we want
        return None
    
    def _get_preprocess_transform(self) -> transforms.Compose:
        """Get preprocessing transforms for images."""
        # Standard ImageNet preprocessing
        normalize = transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225]
        )
        
        # Get input size from config
        _, height, width = self.config.input_shape
        
        return transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop((height, width)),
            transforms.ToTensor(),
            normalize
        ])
    
    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        """
        Forward pass to extract features.
        
        Args:
            inputs: Input tensor of shape (B, C, H, W)
            
        Returns:
            Feature tensor
        """
        # Extract features from backbone
        features = self.backbone(inputs)
        
        # Handle different output shapes
        if len(features.shape) > 2:
            # Global average pooling for spatial features
            if self.config.get('custom_params', {}).get('pool_type', 'avg') == 'avg':
                features = torch.nn.functional.adaptive_avg_pool2d(features, (1, 1))
            else:
                features = torch.nn.functional.adaptive_max_pool2d(features, (1, 1))
            features = features.flatten(1)
        
        # Apply projection if available
        if self.projection is not None:
            features = self.projection(features)
        
        # Normalize features if specified
        if self.config.normalize_features:
            features = torch.nn.functional.normalize(features, p=2, dim=1)
        
        return features
    
    def extract_features(self, inputs: torch.Tensor) -> torch.Tensor:
        """
        Extract features from inputs.
        
        Args:
            inputs: Input tensor
            
        Returns:
            Feature tensor
        """
        self.eval()
        with torch.no_grad():
            return self.forward(inputs)
    
    def preprocess(self, raw_input: Union[str, Path, Image.Image, np.ndarray]) -> torch.Tensor:
        """
        Preprocess raw input for the model.
        
        Args:
            raw_input: Raw input (file path, PIL Image, or numpy array)
            
        Returns:
            Preprocessed tensor
        """
        # Convert to PIL Image
        if isinstance(raw_input, (str, Path)):
            image = Image.open(raw_input).convert('RGB')
        elif isinstance(raw_input, np.ndarray):
            if raw_input.dtype != np.uint8:
                raw_input = (raw_input * 255).astype(np.uint8)
            image = Image.fromarray(raw_input)
        elif isinstance(raw_input, Image.Image):
            image = raw_input.convert('RGB')
        else:
            raise ValueError(f"Unsupported input type: {type(raw_input)}")
        
        # Apply preprocessing transforms
        tensor = self.preprocess_transform(image)
        
        return tensor
    
    def postprocess(self, output: torch.Tensor) -> np.ndarray:
        """
        Postprocess model output.
        
        Args:
            output: Model output tensor
            
        Returns:
            Postprocessed output as numpy array
        """
        return output.cpu().numpy()
    
    def extract_from_batch(self, images: List[Union[str, Path, Image.Image, np.ndarray]],
                          batch_size: int = 32) -> List[FeatureVector]:
        """
        Extract features from a batch of images.
        
        Args:
            images: List of images
            batch_size: Batch size for processing
            
        Returns:
            List of FeatureVector objects
        """
        feature_vectors = []
        
        # Process in batches
        for i in range(0, len(images), batch_size):
            batch_images = images[i:i + batch_size]
            
            # Preprocess batch
            batch_tensors = []
            for img in batch_images:
                tensor = self.preprocess(img)
                batch_tensors.append(tensor)
            
            # Stack into batch
            batch = torch.stack(batch_tensors).to(self.device)
            
            # Extract features
            features = self.extract_features(batch)
            
            # Create FeatureVector objects
            for j, feat in enumerate(features):
                metadata = FeatureMetadata(
                    extractor_name=self.name,
                    extractor_version=self.version,
                    feature_type='visual',
                    extraction_params={
                        'model': self.config.pretrained_model,
                        'input_shape': self.config.input_shape,
                        'normalized': self.config.normalize_features
                    }
                )
                
                feature_vector = FeatureVector(
                    features=feat.cpu().numpy(),
                    metadata=metadata
                )
                
                feature_vectors.append(feature_vector)
        
        return feature_vectors
    
    def extract_from_video_frames(self, frames: List[np.ndarray],
                                 sample_rate: int = 1) -> List[FeatureVector]:
        """
        Extract features from video frames.
        
        Args:
            frames: List of video frames as numpy arrays
            sample_rate: Sample every Nth frame
            
        Returns:
            List of FeatureVector objects
        """
        # Sample frames
        sampled_frames = frames[::sample_rate]
        
        # Extract features
        return self.extract_from_batch(sampled_frames)
    
    @property
    def feature_dim(self) -> int:
        """Dimension of extracted features."""
        if self.projection is not None:
            return self.config.feature_dim
        else:
            return self._backbone_output_dim
    
    @property
    def input_shape(self) -> Tuple[int, ...]:
        """Expected input shape."""
        return tuple(self.config.input_shape)
    
    def train_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Training step - not typically used for feature extraction."""
        raise NotImplementedError("VisualFeatureExtractor is used for inference only")
    
    def validation_step(self, batch: Dict[str, torch.Tensor]) -> Dict[str, float]:
        """Validation step - not typically used for feature extraction."""
        raise NotImplementedError("VisualFeatureExtractor is used for inference only")
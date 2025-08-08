"""
CLIP Vision-Language Model Implementation
=========================================

OpenCLIP-based vision-language model for multi-modal understanding.
Provides semantic understanding across text, image, and video modalities.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import logging
from typing import Dict, Any, List, Union, Tuple, Optional
from pathlib import Path
import open_clip
from PIL import Image
import cv2

from ..core.base_model import BaseIntelligentModel
from ..core.gpu_manager import GPUManager
from ..config.model_config import ModelConfig

logger = logging.getLogger(__name__)


class CLIPVisionLanguageModel(BaseIntelligentModel):
    """
    CLIP-based vision-language model with GPU optimization.
    
    Features:
    - Multi-modal embedding generation (text, image, video)
    - Cross-modal similarity computation
    - Semantic understanding and representation learning
    - GPU-accelerated inference with mixed precision support
    - Batch processing for efficiency
    """
    
    def __init__(self, config: Optional[ModelConfig] = None, gpu_manager: Optional[GPUManager] = None):
        """
        Initialize CLIP vision-language model.
        
        Args:
            config: Model configuration
            gpu_manager: GPU manager instance
        """
        super().__init__(config, gpu_manager)
        
        # Model configuration
        self.model_name = self.config.get('clip_model', 'ViT-B-32')
        self.pretrained_source = self.config.get('pretrained_source', 'openai')
        self.cache_dir = Path(self.config.get('cache_dir', './models/clip_cache'))
        
        # Feature dimensions
        self.text_feature_dim = self.config.get('text_feature_dim', 512)
        self.vision_feature_dim = self.config.get('vision_feature_dim', 512)
        self.embedding_dim = self.config.get('embedding_dim', 512)
        
        # Processing parameters
        self.max_text_length = self.config.get('max_text_length', 77)
        self.image_size = self.config.get('image_size', 224)
        self.batch_size = self.config.get('batch_size', 32)
        
        # Performance settings
        self.use_mixed_precision = self.config.get('mixed_precision', True)
        self.optimize_memory = self.config.get('optimize_memory', True)
        
        # Initialize model components
        self._initialize_clip_model()
        self._setup_preprocessing()
        
        logger.info(f"CLIP Vision-Language Model initialized: {self.model_name}")
    
    def _initialize_clip_model(self) -> None:
        """Initialize the CLIP model and tokenizer."""
        try:
            # Create cache directory
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            
            # Load CLIP model
            self.model, _, self.preprocess = open_clip.create_model_and_transforms(
                self.model_name,
                pretrained=self.pretrained_source,
                cache_dir=str(self.cache_dir),
                device=self.device
            )
            
            # Load tokenizer
            self.tokenizer = open_clip.get_tokenizer(self.model_name)
            
            # Move to device and set precision
            self.model = self.model.to(self.device)
            if self.use_mixed_precision and self.device.type == 'cuda':
                self.model = self.model.half()
            
            # Set to evaluation mode by default
            self.model.eval()
            
            # Get actual feature dimensions
            with torch.no_grad():
                dummy_image = torch.randn(1, 3, self.image_size, self.image_size).to(self.device)
                dummy_text = self.tokenizer(["test"]).to(self.device)
                
                if self.use_mixed_precision and self.device.type == 'cuda':
                    dummy_image = dummy_image.half()
                
                image_features = self.model.encode_image(dummy_image)
                text_features = self.model.encode_text(dummy_text)
                
                self.vision_feature_dim = image_features.shape[-1]
                self.text_feature_dim = text_features.shape[-1]
                self.embedding_dim = max(self.vision_feature_dim, self.text_feature_dim)
            
        except Exception as e:
            logger.error(f"Failed to initialize CLIP model: {e}")
            raise
    
    def _setup_preprocessing(self) -> None:
        """Setup preprocessing functions for different modalities."""
        # Image normalization (CLIP standard)
        self.image_mean = torch.tensor([0.48145466, 0.4578275, 0.40821073]).to(self.device)
        self.image_std = torch.tensor([0.26862954, 0.26130258, 0.27577711]).to(self.device)
        
        if self.use_mixed_precision and self.device.type == 'cuda':
            self.image_mean = self.image_mean.half()
            self.image_std = self.image_std.half()
    
    def encode_text(self, texts: Union[str, List[str]]) -> torch.Tensor:
        """
        Encode text inputs into embeddings.
        
        Args:
            texts: Single text string or list of text strings
            
        Returns:
            Text embeddings tensor [batch_size, embedding_dim]
        """
        if isinstance(texts, str):
            texts = [texts]
        
        # Tokenize texts
        text_tokens = self.tokenizer(texts)
        text_tokens = text_tokens.to(self.device)
        
        # Encode with model
        with torch.no_grad():
            text_features = self.model.encode_text(text_tokens)
            text_features = F.normalize(text_features, p=2, dim=-1)
        
        return text_features
    
    def encode_image(self, images: Union[torch.Tensor, np.ndarray, List[Image.Image]]) -> torch.Tensor:
        """
        Encode image inputs into embeddings.
        
        Args:
            images: Images as tensor, numpy array, or PIL images
            
        Returns:
            Image embeddings tensor [batch_size, embedding_dim]
        """
        # Convert to tensor if needed
        if isinstance(images, list):
            # Convert PIL images to tensor
            image_tensors = []
            for img in images:
                if isinstance(img, Image.Image):
                    img_tensor = self.preprocess(img).unsqueeze(0)
                else:
                    img_tensor = torch.from_numpy(img).unsqueeze(0)
                image_tensors.append(img_tensor)
            images = torch.cat(image_tensors, dim=0)
        elif isinstance(images, np.ndarray):
            images = torch.from_numpy(images)
        
        # Ensure correct shape and type
        if len(images.shape) == 3:
            images = images.unsqueeze(0)  # Add batch dimension
        
        images = images.to(self.device)
        if self.use_mixed_precision and self.device.type == 'cuda':
            images = images.half()
        
        # Encode with model
        with torch.no_grad():
            image_features = self.model.encode_image(images)
            image_features = F.normalize(image_features, p=2, dim=-1)
        
        return image_features
    
    def encode_video_frames(self, video_frames: Union[torch.Tensor, np.ndarray], 
                          frame_sampling: str = 'uniform') -> torch.Tensor:
        """
        Encode video frames into embeddings.
        
        Args:
            video_frames: Video frames tensor [num_frames, C, H, W]
            frame_sampling: Frame sampling strategy ('uniform', 'keyframes', 'all')
            
        Returns:
            Video embeddings tensor [num_sampled_frames, embedding_dim]
        """
        if isinstance(video_frames, np.ndarray):
            video_frames = torch.from_numpy(video_frames)
        
        video_frames = video_frames.to(self.device)
        if self.use_mixed_precision and self.device.type == 'cuda':
            video_frames = video_frames.half()
        
        # Sample frames based on strategy
        if frame_sampling == 'uniform':
            # Sample frames uniformly
            num_frames = min(video_frames.shape[0], 8)  # Limit for memory
            indices = torch.linspace(0, video_frames.shape[0] - 1, num_frames).long()
            sampled_frames = video_frames[indices]
        elif frame_sampling == 'all':
            sampled_frames = video_frames
        else:
            # Default to uniform sampling
            num_frames = min(video_frames.shape[0], 8)
            indices = torch.linspace(0, video_frames.shape[0] - 1, num_frames).long()
            sampled_frames = video_frames[indices]
        
        # Process frames in batches to manage memory
        frame_embeddings = []
        for i in range(0, sampled_frames.shape[0], self.batch_size):
            batch_frames = sampled_frames[i:i + self.batch_size]
            batch_embeddings = self.encode_image(batch_frames)
            frame_embeddings.append(batch_embeddings)
        
        # Concatenate all embeddings
        video_embeddings = torch.cat(frame_embeddings, dim=0)
        
        return video_embeddings
    
    def compute_similarity(self, text_embeddings: torch.Tensor, 
                         image_embeddings: torch.Tensor) -> torch.Tensor:
        """
        Compute cross-modal similarity scores.
        
        Args:
            text_embeddings: Text embeddings [num_texts, embedding_dim]
            image_embeddings: Image embeddings [num_images, embedding_dim]
            
        Returns:
            Similarity matrix [num_texts, num_images]
        """
        # Ensure embeddings are normalized
        text_embeddings = F.normalize(text_embeddings, p=2, dim=-1)
        image_embeddings = F.normalize(image_embeddings, p=2, dim=-1)
        
        # Compute cosine similarity
        similarity_matrix = torch.matmul(text_embeddings, image_embeddings.T)
        
        # Apply temperature scaling (CLIP-style)
        temperature = getattr(self.model, 'logit_scale', torch.tensor(1.0)).exp()
        similarity_matrix = similarity_matrix * temperature
        
        return similarity_matrix
    
    def get_text_image_pairs_similarity(self, texts: List[str], 
                                      images: List[Image.Image]) -> List[float]:
        """
        Get similarity scores for text-image pairs.
        
        Args:
            texts: List of text strings
            images: List of PIL images
            
        Returns:
            List of similarity scores
        """
        text_embeddings = self.encode_text(texts)
        image_embeddings = self.encode_image(images)
        
        # Compute pairwise similarities
        similarities = []
        for i in range(len(texts)):
            text_emb = text_embeddings[i:i+1]
            image_emb = image_embeddings[i:i+1]
            sim = self.compute_similarity(text_emb, image_emb)
            similarities.append(sim.item())
        
        return similarities
    
    def search_images_by_text(self, query_text: str, image_embeddings: torch.Tensor, 
                            top_k: int = 5) -> Tuple[List[int], List[float]]:
        """
        Search for most similar images given a text query.
        
        Args:
            query_text: Text query string
            image_embeddings: Precomputed image embeddings [num_images, embedding_dim]
            top_k: Number of top results to return
            
        Returns:
            Tuple of (indices, similarity_scores)
        """
        text_embedding = self.encode_text([query_text])
        similarity_scores = self.compute_similarity(text_embedding, image_embeddings)
        similarity_scores = similarity_scores.squeeze(0)  # Remove batch dimension
        
        # Get top-k indices and scores
        top_scores, top_indices = torch.topk(similarity_scores, k=min(top_k, len(similarity_scores)))
        
        return top_indices.cpu().tolist(), top_scores.cpu().tolist()
    
    def search_texts_by_image(self, query_image: Image.Image, text_embeddings: torch.Tensor,
                            top_k: int = 5) -> Tuple[List[int], List[float]]:
        """
        Search for most similar texts given an image query.
        
        Args:
            query_image: PIL image query
            text_embeddings: Precomputed text embeddings [num_texts, embedding_dim]
            top_k: Number of top results to return
            
        Returns:
            Tuple of (indices, similarity_scores)
        """
        image_embedding = self.encode_image([query_image])
        similarity_scores = self.compute_similarity(text_embeddings, image_embedding)
        similarity_scores = similarity_scores.squeeze(-1)  # Remove image dimension
        
        # Get top-k indices and scores
        top_scores, top_indices = torch.topk(similarity_scores, k=min(top_k, len(similarity_scores)))
        
        return top_indices.cpu().tolist(), top_scores.cpu().tolist()
    
    def get_embedding_dimension(self) -> int:
        """Get the embedding dimension."""
        return self.embedding_dim
    
    def get_memory_usage(self) -> Dict[str, float]:
        """Get model memory usage statistics."""
        base_usage = super().get_memory_usage()
        
        # Add CLIP-specific memory info
        if hasattr(self, 'model'):
            try:
                # Estimate CLIP model size
                clip_params = sum(p.numel() * p.element_size() for p in self.model.parameters())
                base_usage['clip_model_size_mb'] = clip_params / 1e6
            except:
                pass
        
        return base_usage
    
    def forward(self, inputs: Dict[str, torch.Tensor]) -> torch.Tensor:
        """
        Forward pass - encode inputs based on modality.
        
        Args:
            inputs: Dictionary with 'text' and/or 'image' tensors
            
        Returns:
            Embeddings tensor
        """
        if 'text' in inputs and 'image' in inputs:
            # Multi-modal input
            text_emb = self.model.encode_text(inputs['text'])
            image_emb = self.model.encode_image(inputs['image'])
            
            # Return similarity scores
            return self.compute_similarity(text_emb, image_emb)
        
        elif 'text' in inputs:
            return self.model.encode_text(inputs['text'])
        
        elif 'image' in inputs:
            return self.model.encode_image(inputs['image'])
        
        else:
            raise ValueError("Inputs must contain 'text' and/or 'image' keys")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration for CLIP model."""
        return {
            'name': 'CLIPVisionLanguageModel',
            'version': '1.0.0',
            'clip_model': 'ViT-B-32',
            'pretrained_source': 'openai',
            'cache_dir': './models/clip_cache',
            'text_feature_dim': 512,
            'vision_feature_dim': 512,
            'embedding_dim': 512,
            'max_text_length': 77,
            'image_size': 224,
            'batch_size': 32,
            'mixed_precision': True,
            'optimize_memory': True,
            'device': 'auto'
        }
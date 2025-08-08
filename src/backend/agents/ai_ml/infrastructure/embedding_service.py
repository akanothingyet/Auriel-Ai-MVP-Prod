"""
Embedding Service
=================

Unified embedding generation for all content types with cross-modal capabilities.
"""

from typing import Dict, List, Any, Optional, Union, Tuple
import numpy as np
import asyncio
import logging
from abc import ABC, abstractmethod
from pathlib import Path
import torch
import torch.nn.functional as F
from datetime import datetime
from dataclasses import dataclass
import json

# Deep learning imports
try:
    import transformers
    from transformers import AutoTokenizer, AutoModel, CLIPProcessor, CLIPModel
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    import cv2
    import librosa
    CV2_AVAILABLE = True
    LIBROSA_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    LIBROSA_AVAILABLE = False

logger = logging.getLogger(__name__)


@dataclass
class EmbeddingResult:
    """Result of embedding generation."""
    embedding: np.ndarray
    content_type: str
    model_name: str
    dimension: int
    metadata: Optional[Dict[str, Any]] = None


class EmbeddingProvider(ABC):
    """Abstract interface for embedding providers."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""
        pass
    
    @property
    @abstractmethod
    def dimension(self) -> int:
        """Embedding dimension."""
        pass
    
    @property
    @abstractmethod
    def supported_content_types(self) -> List[str]:
        """List of supported content types."""
        pass
    
    @abstractmethod
    async def embed(self, content: Any, content_type: str) -> EmbeddingResult:
        """Generate embedding for content."""
        pass
    
    @abstractmethod
    def is_ready(self) -> bool:
        """Check if provider is ready to use."""
        pass


class CLIPEmbeddingProvider(EmbeddingProvider):
    """CLIP-based multimodal embedding provider."""
    
    def __init__(self, model_name: str = "openai/clip-vit-base-patch32"):
        """Initialize CLIP embedding provider."""
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("Transformers library is required for CLIP embeddings")
        
        self.model_name = model_name
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        try:
            # Load CLIP model and processor
            self.processor = CLIPProcessor.from_pretrained(model_name)
            self.model = CLIPModel.from_pretrained(model_name)
            self.model.to(self.device)
            self.model.eval()
            
            self._ready = True
            logger.info(f"Initialized CLIP model: {model_name}")
            
        except Exception as e:
            logger.error(f"Failed to load CLIP model: {e}")
            self._ready = False
    
    @property
    def name(self) -> str:
        return f"clip-{self.model_name.split('/')[-1]}"
    
    @property
    def dimension(self) -> int:
        return 512  # CLIP embedding dimension
    
    @property
    def supported_content_types(self) -> List[str]:
        return ["text", "image"]
    
    def is_ready(self) -> bool:
        return self._ready
    
    async def embed(self, content: Any, content_type: str) -> EmbeddingResult:
        """Generate CLIP embedding."""
        if not self.is_ready():
            raise RuntimeError("CLIP provider is not ready")
        
        if content_type not in self.supported_content_types:
            raise ValueError(f"Unsupported content type: {content_type}")
        
        try:
            with torch.no_grad():
                if content_type == "text":
                    # Process text
                    inputs = self.processor(text=content, return_tensors="pt", padding=True, truncation=True)
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                    
                    # Get text embeddings
                    text_features = self.model.get_text_features(**inputs)
                    embedding = F.normalize(text_features, p=2, dim=1).cpu().numpy()[0]
                
                elif content_type == "image":
                    # Process image
                    if isinstance(content, str):
                        # Content is image path
                        from PIL import Image
                        image = Image.open(content)
                    elif isinstance(content, np.ndarray):
                        # Content is image array
                        from PIL import Image
                        image = Image.fromarray(content)
                    else:
                        # Assume PIL Image
                        image = content
                    
                    inputs = self.processor(images=image, return_tensors="pt")
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                    
                    # Get image embeddings
                    image_features = self.model.get_image_features(**inputs)
                    embedding = F.normalize(image_features, p=2, dim=1).cpu().numpy()[0]
                
                else:
                    raise ValueError(f"Unsupported content type: {content_type}")
            
            return EmbeddingResult(
                embedding=embedding,
                content_type=content_type,
                model_name=self.model_name,
                dimension=self.dimension
            )
            
        except Exception as e:
            logger.error(f"Failed to generate CLIP embedding: {e}")
            raise


class TextEmbeddingProvider(EmbeddingProvider):
    """Text-specific embedding provider using sentence transformers."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """Initialize text embedding provider."""
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("Transformers library is required for text embeddings")
        
        self.model_name = model_name
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        try:
            # Load sentence transformer model
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name, device=str(self.device))
            
            self._ready = True
            logger.info(f"Initialized text embedding model: {model_name}")
            
        except ImportError:
            # Fallback to basic transformer model
            try:
                self.tokenizer = AutoTokenizer.from_pretrained(f"sentence-transformers/{model_name}")
                self.model = AutoModel.from_pretrained(f"sentence-transformers/{model_name}")
                self.model.to(self.device)
                self.model.eval()
                
                self._ready = True
                logger.info(f"Initialized transformer model: {model_name}")
                
            except Exception as e:
                logger.error(f"Failed to load text model: {e}")
                self._ready = False
        
        except Exception as e:
            logger.error(f"Failed to load sentence transformer: {e}")
            self._ready = False
    
    @property
    def name(self) -> str:
        return f"text-{self.model_name}"
    
    @property
    def dimension(self) -> int:
        return 384  # Common dimension for sentence transformers
    
    @property
    def supported_content_types(self) -> List[str]:
        return ["text"]
    
    def is_ready(self) -> bool:
        return self._ready
    
    async def embed(self, content: Any, content_type: str) -> EmbeddingResult:
        """Generate text embedding."""
        if not self.is_ready():
            raise RuntimeError("Text provider is not ready")
        
        if content_type != "text":
            raise ValueError(f"Unsupported content type: {content_type}")
        
        try:
            text = str(content)
            
            if hasattr(self.model, 'encode'):
                # Using sentence transformers
                embedding = self.model.encode(text)
            else:
                # Using basic transformer
                with torch.no_grad():
                    inputs = self.tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=512)
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                    
                    outputs = self.model(**inputs)
                    # Mean pooling
                    embeddings = outputs.last_hidden_state
                    attention_mask = inputs['attention_mask']
                    
                    masked_embeddings = embeddings * attention_mask.unsqueeze(-1)
                    summed = torch.sum(masked_embeddings, dim=1)
                    counts = torch.sum(attention_mask, dim=1, keepdim=True)
                    embedding = (summed / counts).cpu().numpy()[0]
            
            return EmbeddingResult(
                embedding=embedding,
                content_type=content_type,
                model_name=self.model_name,
                dimension=len(embedding)
            )
            
        except Exception as e:
            logger.error(f"Failed to generate text embedding: {e}")
            raise


class AudioEmbeddingProvider(EmbeddingProvider):
    """Audio embedding provider using audio features."""
    
    def __init__(self):
        """Initialize audio embedding provider."""
        self._ready = LIBROSA_AVAILABLE
        if not self._ready:
            logger.warning("Librosa not available, audio embeddings disabled")
    
    @property
    def name(self) -> str:
        return "audio-mfcc"
    
    @property
    def dimension(self) -> int:
        return 128  # 128-dimensional audio features
    
    @property
    def supported_content_types(self) -> List[str]:
        return ["audio"]
    
    def is_ready(self) -> bool:
        return self._ready
    
    async def embed(self, content: Any, content_type: str) -> EmbeddingResult:
        """Generate audio embedding."""
        if not self.is_ready():
            raise RuntimeError("Audio provider is not ready")
        
        if content_type != "audio":
            raise ValueError(f"Unsupported content type: {content_type}")
        
        try:
            # Load audio file
            if isinstance(content, str):
                # Content is audio file path
                y, sr = librosa.load(content, sr=22050)
            elif isinstance(content, tuple):
                # Content is (audio_data, sample_rate)
                y, sr = content
            else:
                raise ValueError("Audio content must be file path or (data, sr) tuple")
            
            # Extract MFCC features
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            
            # Compute statistical features
            mfcc_mean = np.mean(mfccs, axis=1)
            mfcc_std = np.std(mfccs, axis=1)
            mfcc_min = np.min(mfccs, axis=1)
            mfcc_max = np.max(mfccs, axis=1)
            
            # Extract additional features
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)
            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)
            zero_crossing_rate = librosa.feature.zero_crossing_rate(y)
            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            
            # Combine features
            features = np.concatenate([
                mfcc_mean,  # 13 features
                mfcc_std,   # 13 features
                mfcc_min,   # 13 features
                mfcc_max,   # 13 features
                [np.mean(spectral_centroids)],
                [np.mean(spectral_rolloff)],
                [np.mean(zero_crossing_rate)],
                [tempo]
            ])
            
            # Pad or truncate to fixed dimension
            if len(features) < self.dimension:
                features = np.pad(features, (0, self.dimension - len(features)))
            else:
                features = features[:self.dimension]
            
            return EmbeddingResult(
                embedding=features,
                content_type=content_type,
                model_name="librosa-mfcc",
                dimension=self.dimension
            )
            
        except Exception as e:
            logger.error(f"Failed to generate audio embedding: {e}")
            raise


class PatternEmbeddingProvider(EmbeddingProvider):
    """Pattern-specific embedding provider for content patterns."""
    
    def __init__(self, dimension: int = 256):
        """Initialize pattern embedding provider."""
        self._dimension = dimension
        self._ready = True
    
    @property
    def name(self) -> str:
        return "pattern-features"
    
    @property
    def dimension(self) -> int:
        return self._dimension
    
    @property
    def supported_content_types(self) -> List[str]:
        return ["pattern", "features"]
    
    def is_ready(self) -> bool:
        return self._ready
    
    async def embed(self, content: Any, content_type: str) -> EmbeddingResult:
        """Generate pattern embedding."""
        if content_type not in self.supported_content_types:
            raise ValueError(f"Unsupported content type: {content_type}")
        
        try:
            if isinstance(content, dict):
                # Content is pattern features dictionary
                features = self._extract_pattern_features(content)
            elif isinstance(content, np.ndarray):
                # Content is already a feature vector
                features = content
            else:
                # Try to convert to features
                features = np.array(content)
            
            # Ensure correct dimension
            if len(features) < self.dimension:
                features = np.pad(features, (0, self.dimension - len(features)))
            else:
                features = features[:self.dimension]
            
            # Normalize
            features = features / (np.linalg.norm(features) + 1e-8)
            
            return EmbeddingResult(
                embedding=features,
                content_type=content_type,
                model_name="pattern-features",
                dimension=self.dimension
            )
            
        except Exception as e:
            logger.error(f"Failed to generate pattern embedding: {e}")
            raise
    
    def _extract_pattern_features(self, pattern: Dict[str, Any]) -> np.ndarray:
        """Extract numerical features from pattern dictionary."""
        features = []
        
        # Engagement metrics
        features.extend([
            pattern.get('engagement_score', 0.0),
            pattern.get('viral_score', 0.0),
            pattern.get('success_score', 0.0),
            pattern.get('watch_time', 0.0),
            pattern.get('click_rate', 0.0),
            pattern.get('share_rate', 0.0),
            pattern.get('like_rate', 0.0),
            pattern.get('comment_rate', 0.0)
        ])
        
        # Temporal features
        features.extend([
            pattern.get('duration', 0.0),
            pattern.get('hook_timing', 0.0),
            pattern.get('peak_timing', 0.0),
            pattern.get('fade_timing', 0.0)
        ])
        
        # Content features
        features.extend([
            pattern.get('text_density', 0.0),
            pattern.get('motion_intensity', 0.0),
            pattern.get('color_variance', 0.0),
            pattern.get('audio_energy', 0.0),
            pattern.get('face_presence', 0.0),
            pattern.get('scene_changes', 0.0)
        ])
        
        # Platform features (one-hot encoded)
        platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'facebook']
        platform = pattern.get('platform', '').lower()
        platform_features = [1.0 if platform == p else 0.0 for p in platforms]
        features.extend(platform_features)
        
        # Category features (one-hot encoded)
        categories = ['comedy', 'education', 'entertainment', 'lifestyle', 'music', 'news', 'sports', 'gaming']
        category = pattern.get('category', '').lower()
        category_features = [1.0 if category == c else 0.0 for c in categories]
        features.extend(category_features)
        
        return np.array(features, dtype=np.float32)


class EmbeddingService:
    """Unified embedding service with multiple providers."""
    
    def __init__(self, config_path: Optional[Path] = None):
        """Initialize embedding service."""
        self.providers: Dict[str, EmbeddingProvider] = {}
        self.content_type_mapping: Dict[str, str] = {}
        self.default_dimension = 512
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Initialize providers
        self._init_providers()
        
        logger.info(f"Initialized embedding service with {len(self.providers)} providers")
    
    def _load_config(self, config_path: Optional[Path]) -> Dict[str, Any]:
        """Load embedding service configuration."""
        default_config = {
            "providers": {
                "clip": {
                    "enabled": True,
                    "model_name": "openai/clip-vit-base-patch32",
                    "content_types": ["text", "image"]
                },
                "text": {
                    "enabled": True,
                    "model_name": "all-MiniLM-L6-v2",
                    "content_types": ["text"]
                },
                "audio": {
                    "enabled": True,
                    "content_types": ["audio"]
                },
                "pattern": {
                    "enabled": True,
                    "dimension": 256,
                    "content_types": ["pattern", "features"]
                }
            },
            "content_type_mapping": {
                "text": "clip",
                "image": "clip",
                "audio": "audio",
                "pattern": "pattern",
                "features": "pattern"
            }
        }
        
        if config_path and config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    user_config = json.load(f)
                # Merge configurations
                default_config.update(user_config)
            except Exception as e:
                logger.warning(f"Failed to load config from {config_path}: {e}")
        
        return default_config
    
    def _init_providers(self):
        """Initialize embedding providers based on configuration."""
        provider_config = self.config.get("providers", {})
        
        # Initialize CLIP provider
        if provider_config.get("clip", {}).get("enabled", False):
            try:
                model_name = provider_config["clip"].get("model_name", "openai/clip-vit-base-patch32")
                clip_provider = CLIPEmbeddingProvider(model_name)
                if clip_provider.is_ready():
                    self.providers["clip"] = clip_provider
                    for content_type in clip_provider.supported_content_types:
                        self.content_type_mapping[content_type] = "clip"
            except Exception as e:
                logger.warning(f"Failed to initialize CLIP provider: {e}")
        
        # Initialize text provider
        if provider_config.get("text", {}).get("enabled", False):
            try:
                model_name = provider_config["text"].get("model_name", "all-MiniLM-L6-v2")
                text_provider = TextEmbeddingProvider(model_name)
                if text_provider.is_ready():
                    self.providers["text"] = text_provider
                    # Only map if CLIP is not available
                    if "clip" not in self.providers:
                        self.content_type_mapping["text"] = "text"
            except Exception as e:
                logger.warning(f"Failed to initialize text provider: {e}")
        
        # Initialize audio provider
        if provider_config.get("audio", {}).get("enabled", False):
            try:
                audio_provider = AudioEmbeddingProvider()
                if audio_provider.is_ready():
                    self.providers["audio"] = audio_provider
                    self.content_type_mapping["audio"] = "audio"
            except Exception as e:
                logger.warning(f"Failed to initialize audio provider: {e}")
        
        # Initialize pattern provider
        if provider_config.get("pattern", {}).get("enabled", False):
            try:
                dimension = provider_config["pattern"].get("dimension", 256)
                pattern_provider = PatternEmbeddingProvider(dimension)
                self.providers["pattern"] = pattern_provider
                self.content_type_mapping["pattern"] = "pattern"
                self.content_type_mapping["features"] = "pattern"
            except Exception as e:
                logger.warning(f"Failed to initialize pattern provider: {e}")
        
        # Update content type mapping from config
        config_mapping = self.config.get("content_type_mapping", {})
        for content_type, provider_name in config_mapping.items():
            if provider_name in self.providers:
                self.content_type_mapping[content_type] = provider_name
    
    def get_provider(self, content_type: str) -> Optional[EmbeddingProvider]:
        """Get provider for content type."""
        provider_name = self.content_type_mapping.get(content_type)
        if provider_name:
            return self.providers.get(provider_name)
        return None
    
    async def embed(self, 
                   content: Any, 
                   content_type: str,
                   provider_name: Optional[str] = None) -> EmbeddingResult:
        """
        Generate embedding for content.
        
        Args:
            content: Content to embed
            content_type: Type of content
            provider_name: Specific provider to use (optional)
            
        Returns:
            Embedding result
        """
        # Get provider
        if provider_name:
            provider = self.providers.get(provider_name)
            if not provider:
                raise ValueError(f"Provider not available: {provider_name}")
        else:
            provider = self.get_provider(content_type)
            if not provider:
                raise ValueError(f"No provider available for content type: {content_type}")
        
        # Generate embedding
        result = await provider.embed(content, content_type)
        
        logger.debug(f"Generated {result.dimension}D embedding for {content_type} using {provider.name}")
        
        return result
    
    async def embed_batch(self, 
                         contents: List[Tuple[Any, str]],
                         provider_name: Optional[str] = None) -> List[EmbeddingResult]:
        """
        Generate embeddings for multiple contents.
        
        Args:
            contents: List of (content, content_type) tuples
            provider_name: Specific provider to use (optional)
            
        Returns:
            List of embedding results
        """
        results = []
        
        # Group by content type/provider for efficiency
        grouped = defaultdict(list)
        for i, (content, content_type) in enumerate(contents):
            if provider_name:
                prov = self.providers.get(provider_name)
            else:
                prov = self.get_provider(content_type)
            
            if prov:
                grouped[prov.name].append((i, content, content_type))
        
        # Process each group
        for provider_name, group in grouped.items():
            provider = self.providers[provider_name]
            
            for orig_idx, content, content_type in group:
                try:
                    result = await provider.embed(content, content_type)
                    results.append((orig_idx, result))
                except Exception as e:
                    logger.error(f"Failed to embed content {orig_idx}: {e}")
                    # Create empty result
                    empty_embedding = np.zeros(provider.dimension)
                    results.append((orig_idx, EmbeddingResult(
                        embedding=empty_embedding,
                        content_type=content_type,
                        model_name=provider.name,
                        dimension=provider.dimension,
                        metadata={"error": str(e)}
                    )))
        
        # Sort by original order
        results.sort(key=lambda x: x[0])
        return [result for _, result in results]
    
    def get_unified_dimension(self) -> int:
        """Get unified embedding dimension for cross-modal operations."""
        # Use CLIP dimension if available, otherwise default
        if "clip" in self.providers:
            return self.providers["clip"].dimension
        elif self.providers:
            # Use the largest dimension available
            return max(provider.dimension for provider in self.providers.values())
        else:
            return self.default_dimension
    
    async def project_to_unified_space(self, 
                                     embedding: np.ndarray,
                                     source_provider: str,
                                     target_dimension: Optional[int] = None) -> np.ndarray:
        """
        Project embedding to unified cross-modal space.
        
        Args:
            embedding: Source embedding
            source_provider: Name of source provider
            target_dimension: Target dimension (uses unified if None)
            
        Returns:
            Projected embedding
        """
        if target_dimension is None:
            target_dimension = self.get_unified_dimension()
        
        source_dim = len(embedding)
        
        if source_dim == target_dimension:
            return embedding
        
        # Simple projection strategies
        if source_dim < target_dimension:
            # Pad with zeros
            projected = np.pad(embedding, (0, target_dimension - source_dim))
        else:
            # Truncate or use PCA-like compression
            projected = embedding[:target_dimension]
        
        # Normalize
        norm = np.linalg.norm(projected)
        if norm > 0:
            projected = projected / norm
        
        return projected
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get embedding service statistics."""
        stats = {
            "providers": {},
            "content_type_mapping": self.content_type_mapping,
            "unified_dimension": self.get_unified_dimension()
        }
        
        for name, provider in self.providers.items():
            stats["providers"][name] = {
                "name": provider.name,
                "dimension": provider.dimension,
                "supported_types": provider.supported_content_types,
                "ready": provider.is_ready()
            }
        
        return stats
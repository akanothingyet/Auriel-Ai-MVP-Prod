"""
Feature Vector
==============

Data structures for storing and managing extracted features.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
import numpy as np
import torch
import json
from pathlib import Path


@dataclass
class FeatureMetadata:
    """Metadata for a feature vector."""
    
    # Extractor information
    extractor_name: str
    extractor_version: str
    feature_type: str  # 'visual', 'audio', 'temporal', etc.
    
    # Extraction parameters
    extraction_params: Dict[str, Any] = field(default_factory=dict)
    
    # Source information
    source_id: Optional[str] = None
    source_path: Optional[str] = None
    timestamp: Optional[float] = None  # For temporal features
    frame_number: Optional[int] = None  # For video features
    
    # Additional metadata
    created_at: datetime = field(default_factory=datetime.now)
    tags: List[str] = field(default_factory=list)
    custom_data: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metadata to dictionary."""
        return {
            'extractor_name': self.extractor_name,
            'extractor_version': self.extractor_version,
            'feature_type': self.feature_type,
            'extraction_params': self.extraction_params,
            'source_id': self.source_id,
            'source_path': self.source_path,
            'timestamp': self.timestamp,
            'frame_number': self.frame_number,
            'created_at': self.created_at.isoformat(),
            'tags': self.tags,
            'custom_data': self.custom_data
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FeatureMetadata':
        """Create metadata from dictionary."""
        # Handle datetime conversion
        if 'created_at' in data:
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        
        return cls(**data)


class FeatureVector:
    """Container for feature vectors with metadata."""
    
    def __init__(self, features: Union[np.ndarray, torch.Tensor], 
                 metadata: Optional[FeatureMetadata] = None):
        """
        Initialize feature vector.
        
        Args:
            features: Feature array or tensor
            metadata: Optional metadata
        """
        # Convert to numpy if needed
        if isinstance(features, torch.Tensor):
            features = features.cpu().numpy()
        
        self.features = features
        self.metadata = metadata or FeatureMetadata(
            extractor_name="unknown",
            extractor_version="0.0.0",
            feature_type="unknown"
        )
        
        # Validate shape
        if len(self.features.shape) > 2:
            raise ValueError(
                f"Features must be 1D or 2D, got shape {self.features.shape}"
            )
    
    @property
    def dimension(self) -> int:
        """Get feature dimension."""
        return self.features.shape[-1]
    
    @property
    def shape(self) -> tuple:
        """Get feature shape."""
        return self.features.shape
    
    def normalize(self, norm: str = 'l2') -> 'FeatureVector':
        """
        Normalize features.
        
        Args:
            norm: Normalization type ('l1', 'l2', 'max')
            
        Returns:
            New FeatureVector with normalized features
        """
        if norm == 'l2':
            normalized = self.features / np.linalg.norm(self.features, axis=-1, keepdims=True)
        elif norm == 'l1':
            normalized = self.features / np.abs(self.features).sum(axis=-1, keepdims=True)
        elif norm == 'max':
            normalized = self.features / np.abs(self.features).max(axis=-1, keepdims=True)
        else:
            raise ValueError(f"Unknown normalization: {norm}")
        
        # Update metadata
        new_metadata = FeatureMetadata.from_dict(self.metadata.to_dict())
        new_metadata.extraction_params['normalized'] = norm
        
        return FeatureVector(normalized, new_metadata)
    
    def to_tensor(self) -> torch.Tensor:
        """Convert to PyTorch tensor."""
        return torch.from_numpy(self.features)
    
    def save(self, path: Path) -> None:
        """
        Save feature vector to disk.
        
        Args:
            path: Save path
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save as npz file
        np.savez_compressed(
            path,
            features=self.features,
            metadata=json.dumps(self.metadata.to_dict())
        )
    
    @classmethod
    def load(cls, path: Path) -> 'FeatureVector':
        """
        Load feature vector from disk.
        
        Args:
            path: Load path
            
        Returns:
            FeatureVector object
        """
        path = Path(path)
        
        # Load npz file
        data = np.load(path, allow_pickle=True)
        
        features = data['features']
        metadata_dict = json.loads(str(data['metadata']))
        metadata = FeatureMetadata.from_dict(metadata_dict)
        
        return cls(features, metadata)
    
    def cosine_similarity(self, other: 'FeatureVector') -> float:
        """
        Calculate cosine similarity with another feature vector.
        
        Args:
            other: Another feature vector
            
        Returns:
            Cosine similarity score
        """
        if self.dimension != other.dimension:
            raise ValueError(
                f"Dimension mismatch: {self.dimension} vs {other.dimension}"
            )
        
        # Normalize vectors
        a_norm = self.features / np.linalg.norm(self.features)
        b_norm = other.features / np.linalg.norm(other.features)
        
        # Calculate cosine similarity
        return np.dot(a_norm, b_norm)
    
    def euclidean_distance(self, other: 'FeatureVector') -> float:
        """
        Calculate Euclidean distance to another feature vector.
        
        Args:
            other: Another feature vector
            
        Returns:
            Euclidean distance
        """
        if self.dimension != other.dimension:
            raise ValueError(
                f"Dimension mismatch: {self.dimension} vs {other.dimension}"
            )
        
        return np.linalg.norm(self.features - other.features)
    
    def concatenate(self, other: 'FeatureVector') -> 'FeatureVector':
        """
        Concatenate with another feature vector.
        
        Args:
            other: Another feature vector
            
        Returns:
            New concatenated feature vector
        """
        # Concatenate features
        concat_features = np.concatenate([self.features, other.features], axis=-1)
        
        # Create new metadata
        new_metadata = FeatureMetadata(
            extractor_name=f"{self.metadata.extractor_name}+{other.metadata.extractor_name}",
            extractor_version=f"{self.metadata.extractor_version}+{other.metadata.extractor_version}",
            feature_type="concatenated",
            extraction_params={
                'source_types': [self.metadata.feature_type, other.metadata.feature_type],
                'source_dims': [self.dimension, other.dimension]
            }
        )
        
        return FeatureVector(concat_features, new_metadata)
    
    def reduce_dimension(self, target_dim: int, method: str = 'pca') -> 'FeatureVector':
        """
        Reduce feature dimension.
        
        Args:
            target_dim: Target dimension
            method: Reduction method ('pca', 'random_projection')
            
        Returns:
            New feature vector with reduced dimension
        """
        if target_dim >= self.dimension:
            return self
        
        if method == 'pca':
            from sklearn.decomposition import PCA
            reducer = PCA(n_components=target_dim)
            reduced = reducer.fit_transform(self.features.reshape(1, -1))
        elif method == 'random_projection':
            from sklearn.random_projection import GaussianRandomProjection
            reducer = GaussianRandomProjection(n_components=target_dim)
            reduced = reducer.fit_transform(self.features.reshape(1, -1))
        else:
            raise ValueError(f"Unknown reduction method: {method}")
        
        # Update metadata
        new_metadata = FeatureMetadata.from_dict(self.metadata.to_dict())
        new_metadata.extraction_params['dimension_reduction'] = {
            'method': method,
            'original_dim': self.dimension,
            'target_dim': target_dim
        }
        
        return FeatureVector(reduced.squeeze(), new_metadata)


def create_feature_vector(
    features: Union[np.ndarray, List[float]], 
    extractor_name: str,
    extractor_version: str = "1.0.0",
    feature_type: str = "general",
    **kwargs
) -> FeatureVector:
    """
    Create a feature vector with metadata.
    
    Args:
        features: Feature data as numpy array or list
        extractor_name: Name of the feature extractor
        extractor_version: Version of the extractor
        feature_type: Type of features (visual, audio, etc.)
        **kwargs: Additional metadata fields
        
    Returns:
        FeatureVector instance
    """
    # Convert to numpy array if needed
    if isinstance(features, list):
        features = np.array(features)
    
    # Create metadata
    metadata = FeatureMetadata(
        extractor_name=extractor_name,
        extractor_version=extractor_version,
        feature_type=feature_type,
        **kwargs
    )
    
    return FeatureVector(features, metadata)
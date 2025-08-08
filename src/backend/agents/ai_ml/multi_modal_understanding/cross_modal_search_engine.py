"""
Cross-Modal Search Engine
=========================

Provides advanced text-to-video and video-to-text search capabilities
using CLIP embeddings and semantic similarity matching.
"""

import torch
import torch.nn.functional as F
import numpy as np
from typing import Dict, Any, List, Union, Tuple, Optional, NamedTuple
from dataclasses import dataclass
from pathlib import Path
import json
import logging
from collections import defaultdict
import faiss
from PIL import Image
import cv2

from .clip_vision_language_model import CLIPVisionLanguageModel
from ..core.base_model import BaseIntelligentModel
from ..config.model_config import ModelConfig

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Search result with metadata."""
    content_id: str
    similarity_score: float
    content_type: str  # 'video', 'image', 'text'
    metadata: Dict[str, Any]
    embedding: Optional[torch.Tensor] = None


@dataclass
class ContentItem:
    """Content item with embeddings and metadata."""
    content_id: str
    content_type: str
    embedding: torch.Tensor
    metadata: Dict[str, Any]
    text_description: Optional[str] = None
    file_path: Optional[str] = None


class CrossModalSearchEngine(BaseIntelligentModel):
    """
    Cross-modal search engine for semantic content retrieval.
    
    Features:
    - Text-to-video search with temporal understanding
    - Video-to-text search with scene description
    - Image-to-text and text-to-image search
    - Semantic similarity ranking
    - Fast vector similarity search with FAISS
    - Content clustering and categorization
    """
    
    def __init__(self, config: Optional[ModelConfig] = None, clip_model: Optional[CLIPVisionLanguageModel] = None):
        """
        Initialize cross-modal search engine.
        
        Args:
            config: Model configuration
            clip_model: Pre-initialized CLIP model
        """
        super().__init__(config)
        
        # Initialize CLIP model
        if clip_model is None:
            self.clip_model = CLIPVisionLanguageModel(config)
        else:
            self.clip_model = clip_model
        
        # Search configuration
        self.embedding_dim = self.clip_model.get_embedding_dimension()
        self.similarity_threshold = self.config.get('similarity_threshold', 0.2)
        self.max_results = self.config.get('max_results', 100)
        self.use_faiss = self.config.get('use_faiss', True)
        
        # Content storage
        self.content_items: List[ContentItem] = []
        self.content_index: Dict[str, int] = {}
        self.category_mappings: Dict[str, List[str]] = defaultdict(list)
        
        # FAISS index for fast similarity search
        self.faiss_index = None
        self.faiss_ids = []
        
        # Cache settings
        self.cache_enabled = self.config.get('enable_cache', True)
        self.embedding_cache: Dict[str, torch.Tensor] = {}
        
        logger.info("Cross-Modal Search Engine initialized")
    
    def add_content(self, content_id: str, content_type: str, content_data: Any,
                   metadata: Optional[Dict[str, Any]] = None, 
                   text_description: Optional[str] = None) -> None:
        """
        Add content item to the search index.
        
        Args:
            content_id: Unique identifier for content
            content_type: Type of content ('video', 'image', 'text')
            content_data: Content data (file path, PIL image, text string, etc.)
            metadata: Optional metadata dictionary
            text_description: Optional text description for non-text content
        """
        try:
            # Generate embedding based on content type
            if content_type == 'text':
                embedding = self.clip_model.encode_text(content_data)
            elif content_type == 'image':
                if isinstance(content_data, str):
                    # File path
                    image = Image.open(content_data)
                    embedding = self.clip_model.encode_image([image])
                else:
                    # PIL Image or tensor
                    embedding = self.clip_model.encode_image([content_data])
            elif content_type == 'video':
                # Extract frames and encode
                if isinstance(content_data, str):
                    # File path - extract frames
                    frames = self._extract_video_frames(content_data)
                    embedding = self.clip_model.encode_video_frames(frames)
                    # Use mean pooling for video representation
                    embedding = embedding.mean(dim=0, keepdim=True)
                else:
                    # Pre-extracted frames
                    embedding = self.clip_model.encode_video_frames(content_data)
                    embedding = embedding.mean(dim=0, keepdim=True)
            else:
                raise ValueError(f"Unsupported content type: {content_type}")
            
            # Create content item
            content_item = ContentItem(
                content_id=content_id,
                content_type=content_type,
                embedding=embedding.squeeze(0),  # Remove batch dimension
                metadata=metadata or {},
                text_description=text_description,
                file_path=content_data if isinstance(content_data, str) else None
            )
            
            # Add to storage
            if content_id in self.content_index:
                # Update existing content
                idx = self.content_index[content_id]
                self.content_items[idx] = content_item
            else:
                # Add new content
                self.content_items.append(content_item)
                self.content_index[content_id] = len(self.content_items) - 1
            
            # Update category mappings
            category = metadata.get('category', 'general') if metadata else 'general'
            if content_id not in self.category_mappings[category]:
                self.category_mappings[category].append(content_id)
            
            # Rebuild FAISS index if enabled
            if self.use_faiss:
                self._rebuild_faiss_index()
            
            logger.debug(f"Added content: {content_id} ({content_type})")
            
        except Exception as e:
            logger.error(f"Failed to add content {content_id}: {e}")
            raise
    
    def search_by_text(self, query: str, content_types: Optional[List[str]] = None,
                      top_k: int = 10, category_filter: Optional[str] = None) -> List[SearchResult]:
        """
        Search content by text query.
        
        Args:
            query: Text query string
            content_types: Filter by content types ['video', 'image', 'text']
            top_k: Number of top results to return
            category_filter: Filter by content category
            
        Returns:
            List of search results sorted by similarity
        """
        # Encode query
        query_embedding = self.clip_model.encode_text([query]).squeeze(0)
        
        return self._search_by_embedding(query_embedding, content_types, top_k, category_filter)
    
    def search_by_image(self, query_image: Union[Image.Image, str], 
                       content_types: Optional[List[str]] = None,
                       top_k: int = 10, category_filter: Optional[str] = None) -> List[SearchResult]:
        """
        Search content by image query.
        
        Args:
            query_image: PIL Image or file path
            content_types: Filter by content types
            top_k: Number of top results to return
            category_filter: Filter by content category
            
        Returns:
            List of search results sorted by similarity
        """
        # Load image if file path provided
        if isinstance(query_image, str):
            query_image = Image.open(query_image)
        
        # Encode image
        query_embedding = self.clip_model.encode_image([query_image]).squeeze(0)
        
        return self._search_by_embedding(query_embedding, content_types, top_k, category_filter)
    
    def search_by_video(self, query_video: str, content_types: Optional[List[str]] = None,
                       top_k: int = 10, category_filter: Optional[str] = None) -> List[SearchResult]:
        """
        Search content by video query.
        
        Args:
            query_video: Video file path
            content_types: Filter by content types
            top_k: Number of top results to return
            category_filter: Filter by content category
            
        Returns:
            List of search results sorted by similarity
        """
        # Extract frames and encode
        frames = self._extract_video_frames(query_video)
        frame_embeddings = self.clip_model.encode_video_frames(frames)
        
        # Use mean pooling for video representation
        query_embedding = frame_embeddings.mean(dim=0)
        
        return self._search_by_embedding(query_embedding, content_types, top_k, category_filter)
    
    def _search_by_embedding(self, query_embedding: torch.Tensor, 
                           content_types: Optional[List[str]] = None,
                           top_k: int = 10, category_filter: Optional[str] = None) -> List[SearchResult]:
        """
        Search content by embedding vector.
        
        Args:
            query_embedding: Query embedding tensor
            content_types: Filter by content types
            top_k: Number of top results to return
            category_filter: Filter by content category
            
        Returns:
            List of search results sorted by similarity
        """
        if not self.content_items:
            return []
        
        # Filter content items
        filtered_items = []
        filtered_indices = []
        
        for i, item in enumerate(self.content_items):
            # Apply content type filter
            if content_types and item.content_type not in content_types:
                continue
            
            # Apply category filter
            if category_filter:
                item_categories = [cat for cat, items in self.category_mappings.items() 
                                 if item.content_id in items]
                if category_filter not in item_categories:
                    continue
            
            filtered_items.append(item)
            filtered_indices.append(i)
        
        if not filtered_items:
            return []
        
        # Use FAISS for large-scale search if available
        if self.use_faiss and self.faiss_index is not None and len(filtered_items) > 1000:
            return self._faiss_search(query_embedding, filtered_indices, top_k)
        
        # Compute similarities
        similarities = []
        query_embedding = F.normalize(query_embedding.unsqueeze(0), p=2, dim=-1)
        
        for item in filtered_items:
            item_embedding = F.normalize(item.embedding.unsqueeze(0), p=2, dim=-1)
            similarity = torch.cosine_similarity(query_embedding, item_embedding).item()
            similarities.append(similarity)
        
        # Sort by similarity
        sorted_indices = sorted(range(len(similarities)), 
                              key=lambda i: similarities[i], reverse=True)
        
        # Create search results
        results = []
        for i in sorted_indices[:top_k]:
            item = filtered_items[i]
            similarity = similarities[i]
            
            # Filter by threshold
            if similarity < self.similarity_threshold:
                break
            
            result = SearchResult(
                content_id=item.content_id,
                similarity_score=similarity,
                content_type=item.content_type,
                metadata=item.metadata,
                embedding=item.embedding
            )
            results.append(result)
        
        return results
    
    def get_similar_content(self, content_id: str, top_k: int = 5) -> List[SearchResult]:
        """
        Get content similar to a specific content item.
        
        Args:
            content_id: ID of the reference content
            top_k: Number of similar items to return
            
        Returns:
            List of similar content items
        """
        if content_id not in self.content_index:
            return []
        
        # Get reference embedding
        ref_item = self.content_items[self.content_index[content_id]]
        
        # Search by reference embedding
        results = self._search_by_embedding(ref_item.embedding, top_k=top_k + 1)
        
        # Remove the reference item itself
        results = [r for r in results if r.content_id != content_id]
        
        return results[:top_k]
    
    def cluster_content(self, num_clusters: int = 10, 
                       content_types: Optional[List[str]] = None) -> Dict[int, List[str]]:
        """
        Cluster content items by semantic similarity.
        
        Args:
            num_clusters: Number of clusters to create
            content_types: Filter by content types
            
        Returns:
            Dictionary mapping cluster ID to list of content IDs
        """
        # Filter items
        filtered_items = [item for item in self.content_items 
                         if not content_types or item.content_type in content_types]
        
        if len(filtered_items) < num_clusters:
            # Return each item as its own cluster
            return {i: [item.content_id] for i, item in enumerate(filtered_items)}
        
        # Extract embeddings
        embeddings = torch.stack([item.embedding for item in filtered_items])
        embeddings = embeddings.cpu().numpy()
        
        # Perform K-means clustering
        from sklearn.cluster import KMeans
        kmeans = KMeans(n_clusters=num_clusters, random_state=42)
        cluster_labels = kmeans.fit_predict(embeddings)
        
        # Group content by clusters
        clusters = defaultdict(list)
        for i, label in enumerate(cluster_labels):
            clusters[int(label)].append(filtered_items[i].content_id)
        
        return dict(clusters)
    
    def get_content_statistics(self) -> Dict[str, Any]:
        """Get statistics about indexed content."""
        stats = {
            'total_content': len(self.content_items),
            'content_by_type': defaultdict(int),
            'categories': dict(self.category_mappings),
            'embedding_dimension': self.embedding_dim,
            'faiss_enabled': self.use_faiss,
            'cache_size': len(self.embedding_cache) if self.cache_enabled else 0
        }
        
        for item in self.content_items:
            stats['content_by_type'][item.content_type] += 1
        
        stats['content_by_type'] = dict(stats['content_by_type'])
        
        return stats
    
    def _extract_video_frames(self, video_path: str, max_frames: int = 8) -> torch.Tensor:
        """
        Extract frames from video file.
        
        Args:
            video_path: Path to video file
            max_frames: Maximum number of frames to extract
            
        Returns:
            Tensor of video frames [num_frames, C, H, W]
        """
        try:
            cap = cv2.VideoCapture(video_path)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Calculate frame indices to extract
            if total_frames <= max_frames:
                frame_indices = list(range(total_frames))
            else:
                frame_indices = [int(i * total_frames / max_frames) 
                               for i in range(max_frames)]
            
            frames = []
            current_frame = 0
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                if current_frame in frame_indices:
                    # Convert BGR to RGB
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    # Resize to model input size
                    frame = cv2.resize(frame, (224, 224))
                    # Convert to tensor and normalize
                    frame_tensor = torch.from_numpy(frame).float() / 255.0
                    frame_tensor = frame_tensor.permute(2, 0, 1)  # HWC to CHW
                    frames.append(frame_tensor)
                
                current_frame += 1
                if len(frames) >= max_frames:
                    break
            
            cap.release()
            
            if frames:
                return torch.stack(frames)
            else:
                # Return dummy frame if extraction failed
                return torch.zeros(1, 3, 224, 224)
                
        except Exception as e:
            logger.error(f"Failed to extract frames from {video_path}: {e}")
            return torch.zeros(1, 3, 224, 224)
    
    def _rebuild_faiss_index(self) -> None:
        """Rebuild FAISS index for fast similarity search."""
        if not self.content_items:
            return
        
        try:
            import faiss
            
            # Extract embeddings
            embeddings = torch.stack([item.embedding for item in self.content_items])
            embeddings = embeddings.cpu().numpy().astype('float32')
            
            # Create FAISS index
            if embeddings.shape[0] < 10000:
                # Use flat index for small datasets
                self.faiss_index = faiss.IndexFlatIP(self.embedding_dim)
            else:
                # Use IVF index for large datasets
                nlist = min(100, embeddings.shape[0] // 100)
                quantizer = faiss.IndexFlatIP(self.embedding_dim)
                self.faiss_index = faiss.IndexIVFFlat(quantizer, self.embedding_dim, nlist)
                self.faiss_index.train(embeddings)
            
            # Add embeddings to index
            self.faiss_index.add(embeddings)
            self.faiss_ids = [item.content_id for item in self.content_items]
            
            logger.info(f"FAISS index rebuilt with {len(embeddings)} items")
            
        except ImportError:
            logger.warning("FAISS not available, falling back to brute force search")
            self.use_faiss = False
        except Exception as e:
            logger.error(f"Failed to rebuild FAISS index: {e}")
            self.use_faiss = False
    
    def _faiss_search(self, query_embedding: torch.Tensor, 
                     filtered_indices: List[int], top_k: int) -> List[SearchResult]:
        """
        Perform search using FAISS index.
        
        Args:
            query_embedding: Query embedding tensor
            filtered_indices: Indices of filtered content items
            top_k: Number of top results to return
            
        Returns:
            List of search results
        """
        try:
            # Convert to numpy
            query_np = query_embedding.cpu().numpy().astype('float32').reshape(1, -1)
            
            # Search
            similarities, indices = self.faiss_index.search(query_np, min(top_k * 2, len(filtered_indices)))
            
            # Filter results
            results = []
            for i, (similarity, idx) in enumerate(zip(similarities[0], indices[0])):
                if idx < 0 or idx >= len(self.content_items):
                    continue
                
                # Check if this item passes filters
                if idx not in filtered_indices:
                    continue
                
                if similarity < self.similarity_threshold:
                    break
                
                item = self.content_items[idx]
                result = SearchResult(
                    content_id=item.content_id,
                    similarity_score=float(similarity),
                    content_type=item.content_type,
                    metadata=item.metadata,
                    embedding=item.embedding
                )
                results.append(result)
                
                if len(results) >= top_k:
                    break
            
            return results
            
        except Exception as e:
            logger.error(f"FAISS search failed: {e}")
            # Fallback to brute force
            return self._search_by_embedding(query_embedding, top_k=top_k)
    
    def save_index(self, index_path: str) -> None:
        """Save search index to disk."""
        try:
            index_data = {
                'content_items': [
                    {
                        'content_id': item.content_id,
                        'content_type': item.content_type,
                        'embedding': item.embedding.tolist(),
                        'metadata': item.metadata,
                        'text_description': item.text_description,
                        'file_path': item.file_path
                    }
                    for item in self.content_items
                ],
                'content_index': self.content_index,
                'category_mappings': dict(self.category_mappings),
                'config': self.config
            }
            
            with open(index_path, 'w') as f:
                json.dump(index_data, f, indent=2)
            
            logger.info(f"Search index saved to {index_path}")
            
        except Exception as e:
            logger.error(f"Failed to save index: {e}")
            raise
    
    def load_index(self, index_path: str) -> None:
        """Load search index from disk."""
        try:
            with open(index_path, 'r') as f:
                index_data = json.load(f)
            
            # Reconstruct content items
            self.content_items = []
            for item_data in index_data['content_items']:
                item = ContentItem(
                    content_id=item_data['content_id'],
                    content_type=item_data['content_type'],
                    embedding=torch.tensor(item_data['embedding']),
                    metadata=item_data['metadata'],
                    text_description=item_data.get('text_description'),
                    file_path=item_data.get('file_path')
                )
                self.content_items.append(item)
            
            self.content_index = index_data['content_index']
            self.category_mappings = defaultdict(list, index_data['category_mappings'])
            
            # Rebuild FAISS index
            if self.use_faiss:
                self._rebuild_faiss_index()
            
            logger.info(f"Search index loaded from {index_path}")
            
        except Exception as e:
            logger.error(f"Failed to load index: {e}")
            raise
    
    def forward(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Forward pass for search operations.
        
        Args:
            inputs: Dictionary containing search parameters
            
        Returns:
            Dictionary containing search results
        """
        query = inputs.get('query')
        query_type = inputs.get('query_type', 'text')
        top_k = inputs.get('top_k', 10)
        content_types = inputs.get('content_types')
        category_filter = inputs.get('category_filter')
        
        if query_type == 'text':
            results = self.search_by_text(query, content_types, top_k, category_filter)
        elif query_type == 'image':
            results = self.search_by_image(query, content_types, top_k, category_filter)
        elif query_type == 'video':
            results = self.search_by_video(query, content_types, top_k, category_filter)
        else:
            raise ValueError(f"Unsupported query type: {query_type}")
        
        return {
            'results': [
                {
                    'content_id': r.content_id,
                    'similarity_score': r.similarity_score,
                    'content_type': r.content_type,
                    'metadata': r.metadata
                }
                for r in results
            ],
            'total_results': len(results)
        }
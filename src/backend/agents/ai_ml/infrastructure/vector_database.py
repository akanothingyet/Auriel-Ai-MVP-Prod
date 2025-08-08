"""
Vector Database Infrastructure
==============================

Scalable vector database system for unified embedding storage and cross-modal search.
"""

from typing import Dict, List, Any, Optional, Tuple, Union
import numpy as np
import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
import logging
from dataclasses import dataclass
from abc import ABC, abstractmethod
import threading
from collections import defaultdict
import uuid

# Vector DB backends
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

try:
    import pinecone
    PINECONE_AVAILABLE = True
except ImportError:
    PINECONE_AVAILABLE = False

logger = logging.getLogger(__name__)


@dataclass
class VectorDocument:
    """Standard document format for vector storage."""
    id: str
    content: str
    content_type: str
    embedding: Optional[np.ndarray] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.metadata is None:
            self.metadata = {}


@dataclass
class SearchResult:
    """Search result with similarity score."""
    document: VectorDocument
    similarity: float
    rank: int


class VectorStore(ABC):
    """Abstract interface for vector storage backends."""
    
    @abstractmethod
    async def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to the vector store."""
        pass
    
    @abstractmethod
    async def search(self, 
                    query_embedding: np.ndarray,
                    k: int = 10,
                    filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Search for similar documents."""
        pass
    
    @abstractmethod
    async def get_document(self, doc_id: str) -> Optional[VectorDocument]:
        """Get a specific document by ID."""
        pass
    
    @abstractmethod
    async def delete_document(self, doc_id: str) -> bool:
        """Delete a document."""
        pass
    
    @abstractmethod
    async def update_document(self, document: VectorDocument) -> bool:
        """Update an existing document."""
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        pass


class FAISSVectorStore(VectorStore):
    """FAISS-based vector storage implementation."""
    
    def __init__(self, 
                 dimension: int = 512,
                 index_type: str = "IVF",
                 metric: str = "cosine",
                 storage_path: Optional[Path] = None):
        """
        Initialize FAISS vector store.
        
        Args:
            dimension: Vector dimension
            index_type: FAISS index type (Flat, IVF, HNSW)
            metric: Distance metric (cosine, l2, inner_product)
            storage_path: Path to store index files
        """
        if not FAISS_AVAILABLE:
            raise ImportError("FAISS is required but not available")
        
        self.dimension = dimension
        self.index_type = index_type
        self.metric = metric
        self.storage_path = storage_path or Path("data/vector_db/faiss")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize index
        self.index = self._create_index()
        self.id_map: Dict[int, str] = {}  # Maps index position to document ID
        self.documents: Dict[str, VectorDocument] = {}
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Load existing data
        self._load_index()
    
    def _create_index(self) -> faiss.Index:
        """Create appropriate FAISS index."""
        if self.metric == "cosine":
            # Use inner product with L2 normalized vectors
            if self.index_type == "Flat":
                index = faiss.IndexFlatIP(self.dimension)
            elif self.index_type == "IVF":
                quantizer = faiss.IndexFlatIP(self.dimension)
                index = faiss.IndexIVFFlat(quantizer, self.dimension, 100)  # 100 clusters
            elif self.index_type == "HNSW":
                index = faiss.IndexHNSWFlat(self.dimension, 32)
                index.hnsw.efConstruction = 40
                index.hnsw.efSearch = 16
            else:
                raise ValueError(f"Unsupported index type: {self.index_type}")
        elif self.metric == "l2":
            if self.index_type == "Flat":
                index = faiss.IndexFlatL2(self.dimension)
            elif self.index_type == "IVF":
                quantizer = faiss.IndexFlatL2(self.dimension)
                index = faiss.IndexIVFFlat(quantizer, self.dimension, 100)
            else:
                raise ValueError(f"Unsupported index type for L2: {self.index_type}")
        else:
            raise ValueError(f"Unsupported metric: {self.metric}")
        
        return index
    
    def _normalize_embedding(self, embedding: np.ndarray) -> np.ndarray:
        """Normalize embedding for cosine similarity."""
        if self.metric == "cosine":
            norm = np.linalg.norm(embedding)
            if norm > 0:
                return embedding / norm
        return embedding
    
    async def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to FAISS index."""
        with self.lock:
            try:
                # Prepare embeddings
                embeddings = []
                valid_docs = []
                
                for doc in documents:
                    if doc.embedding is not None:
                        embedding = self._normalize_embedding(doc.embedding.astype(np.float32))
                        embeddings.append(embedding)
                        valid_docs.append(doc)
                
                if not embeddings:
                    return False
                
                # Add to index
                embeddings_array = np.array(embeddings)
                
                # Train index if needed (for IVF)
                if hasattr(self.index, 'is_trained') and not self.index.is_trained:
                    if len(embeddings) >= 100:  # Need minimum samples to train
                        self.index.train(embeddings_array)
                
                start_idx = self.index.ntotal
                self.index.add(embeddings_array)
                
                # Update mappings
                for i, doc in enumerate(valid_docs):
                    idx = start_idx + i
                    self.id_map[idx] = doc.id
                    self.documents[doc.id] = doc
                
                logger.info(f"Added {len(valid_docs)} documents to FAISS index")
                return True
                
            except Exception as e:
                logger.error(f"Failed to add documents to FAISS: {e}")
                return False
    
    async def search(self, 
                    query_embedding: np.ndarray,
                    k: int = 10,
                    filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Search for similar documents using FAISS."""
        with self.lock:
            try:
                # Normalize query
                query_embedding = self._normalize_embedding(query_embedding.astype(np.float32))
                
                # Search
                distances, indices = self.index.search(query_embedding.reshape(1, -1), k * 2)
                
                results = []
                for rank, (dist, idx) in enumerate(zip(distances[0], indices[0])):
                    if idx < 0 or idx >= len(self.id_map):
                        continue
                    
                    doc_id = self.id_map.get(int(idx))
                    if not doc_id or doc_id not in self.documents:
                        continue
                    
                    document = self.documents[doc_id]
                    
                    # Apply filters
                    if filters and not self._match_filters(document, filters):
                        continue
                    
                    # Convert distance to similarity
                    similarity = float(dist) if self.metric == "cosine" else 1.0 / (1.0 + float(dist))
                    
                    results.append(SearchResult(
                        document=document,
                        similarity=similarity,
                        rank=rank
                    ))
                    
                    if len(results) >= k:
                        break
                
                return results
                
            except Exception as e:
                logger.error(f"Search failed: {e}")
                return []
    
    def _match_filters(self, document: VectorDocument, filters: Dict[str, Any]) -> bool:
        """Check if document matches filters."""
        metadata = document.metadata or {}
        
        for key, value in filters.items():
            if key == "content_type" and document.content_type != value:
                return False
            elif key.startswith("metadata."):
                meta_key = key.split(".", 1)[1]
                if metadata.get(meta_key) != value:
                    return False
            elif key == "created_after":
                if document.created_at < value:
                    return False
            elif key == "created_before":
                if document.created_at > value:
                    return False
        
        return True
    
    async def get_document(self, doc_id: str) -> Optional[VectorDocument]:
        """Get document by ID."""
        return self.documents.get(doc_id)
    
    async def delete_document(self, doc_id: str) -> bool:
        """Delete document (mark as deleted)."""
        if doc_id in self.documents:
            del self.documents[doc_id]
            return True
        return False
    
    async def update_document(self, document: VectorDocument) -> bool:
        """Update document metadata."""
        if document.id in self.documents:
            # Keep existing embedding, update metadata
            existing = self.documents[document.id]
            document.embedding = existing.embedding
            self.documents[document.id] = document
            return True
        return False
    
    def _save_index(self):
        """Save FAISS index to disk."""
        try:
            # Save index
            index_path = self.storage_path / "index.faiss"
            faiss.write_index(self.index, str(index_path))
            
            # Save mappings and documents
            data_path = self.storage_path / "data.json"
            with open(data_path, 'w') as f:
                json.dump({
                    'id_map': {str(k): v for k, v in self.id_map.items()},
                    'documents': {
                        doc_id: {
                            'id': doc.id,
                            'content': doc.content,
                            'content_type': doc.content_type,
                            'metadata': doc.metadata,
                            'created_at': doc.created_at.isoformat()
                        }
                        for doc_id, doc in self.documents.items()
                    }
                }, f, indent=2)
            
            logger.info(f"Saved FAISS index with {len(self.documents)} documents")
            
        except Exception as e:
            logger.error(f"Failed to save FAISS index: {e}")
    
    def _load_index(self):
        """Load FAISS index from disk."""
        try:
            index_path = self.storage_path / "index.faiss"
            data_path = self.storage_path / "data.json"
            
            if index_path.exists() and data_path.exists():
                # Load index
                self.index = faiss.read_index(str(index_path))
                
                # Load data
                with open(data_path, 'r') as f:
                    data = json.load(f)
                
                # Restore mappings
                self.id_map = {int(k): v for k, v in data['id_map'].items()}
                
                # Restore documents
                self.documents = {}
                for doc_id, doc_data in data['documents'].items():
                    self.documents[doc_id] = VectorDocument(
                        id=doc_data['id'],
                        content=doc_data['content'],
                        content_type=doc_data['content_type'],
                        metadata=doc_data.get('metadata', {}),
                        created_at=datetime.fromisoformat(doc_data['created_at'])
                    )
                
                logger.info(f"Loaded FAISS index with {len(self.documents)} documents")
        
        except Exception as e:
            logger.warning(f"Failed to load existing index: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get FAISS storage statistics."""
        return {
            'backend': 'faiss',
            'total_documents': len(self.documents),
            'index_size': self.index.ntotal,
            'dimension': self.dimension,
            'index_type': self.index_type,
            'metric': self.metric,
            'is_trained': getattr(self.index, 'is_trained', True)
        }


class ChromaVectorStore(VectorStore):
    """ChromaDB-based vector storage implementation."""
    
    def __init__(self, 
                 collection_name: str = "auriel_vectors",
                 storage_path: Optional[Path] = None):
        """Initialize ChromaDB vector store."""
        if not CHROMA_AVAILABLE:
            raise ImportError("ChromaDB is required but not available")
        
        self.collection_name = collection_name
        self.storage_path = storage_path or Path("data/vector_db/chroma")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path=str(self.storage_path),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
    
    async def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to ChromaDB."""
        try:
            # Prepare data for ChromaDB
            ids = []
            embeddings = []
            metadatas = []
            docs = []
            
            for doc in documents:
                if doc.embedding is not None:
                    ids.append(doc.id)
                    embeddings.append(doc.embedding.tolist())
                    
                    # Combine metadata
                    metadata = {
                        'content_type': doc.content_type,
                        'created_at': doc.created_at.isoformat(),
                        **(doc.metadata or {})
                    }
                    metadatas.append(metadata)
                    docs.append(doc.content)
            
            if not ids:
                return False
            
            # Add to collection
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas,
                documents=docs
            )
            
            logger.info(f"Added {len(ids)} documents to ChromaDB")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add documents to ChromaDB: {e}")
            return False
    
    async def search(self, 
                    query_embedding: np.ndarray,
                    k: int = 10,
                    filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """Search using ChromaDB."""
        try:
            # Build where clause from filters
            where_clause = {}
            if filters:
                for key, value in filters.items():
                    if key in ['content_type', 'created_after', 'created_before']:
                        where_clause[key] = value
                    elif key.startswith('metadata.'):
                        meta_key = key.split('.', 1)[1]
                        where_clause[meta_key] = value
            
            # Search
            results = self.collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=k,
                where=where_clause if where_clause else None
            )
            
            # Format results
            search_results = []
            if results['ids'] and len(results['ids']) > 0:
                for rank, (doc_id, distance, metadata, document) in enumerate(zip(
                    results['ids'][0],
                    results['distances'][0],
                    results['metadatas'][0],
                    results['documents'][0]
                )):
                    # Convert distance to similarity (ChromaDB returns cosine distance)
                    similarity = 1.0 - float(distance)
                    
                    # Recreate document
                    created_at = datetime.fromisoformat(metadata.pop('created_at'))
                    content_type = metadata.pop('content_type')
                    
                    doc = VectorDocument(
                        id=doc_id,
                        content=document,
                        content_type=content_type,
                        metadata=metadata,
                        created_at=created_at
                    )
                    
                    search_results.append(SearchResult(
                        document=doc,
                        similarity=similarity,
                        rank=rank
                    ))
            
            return search_results
            
        except Exception as e:
            logger.error(f"ChromaDB search failed: {e}")
            return []
    
    async def get_document(self, doc_id: str) -> Optional[VectorDocument]:
        """Get document by ID from ChromaDB."""
        try:
            results = self.collection.get(ids=[doc_id], include=['documents', 'metadatas'])
            
            if results['ids']:
                metadata = results['metadatas'][0]
                created_at = datetime.fromisoformat(metadata.pop('created_at'))
                content_type = metadata.pop('content_type')
                
                return VectorDocument(
                    id=doc_id,
                    content=results['documents'][0],
                    content_type=content_type,
                    metadata=metadata,
                    created_at=created_at
                )
        
        except Exception as e:
            logger.error(f"Failed to get document {doc_id}: {e}")
        
        return None
    
    async def delete_document(self, doc_id: str) -> bool:
        """Delete document from ChromaDB."""
        try:
            self.collection.delete(ids=[doc_id])
            return True
        except Exception as e:
            logger.error(f"Failed to delete document {doc_id}: {e}")
            return False
    
    async def update_document(self, document: VectorDocument) -> bool:
        """Update document in ChromaDB."""
        try:
            metadata = {
                'content_type': document.content_type,
                'created_at': document.created_at.isoformat(),
                **(document.metadata or {})
            }
            
            self.collection.update(
                ids=[document.id],
                documents=[document.content],
                metadatas=[metadata]
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to update document {document.id}: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get ChromaDB storage statistics."""
        try:
            count = self.collection.count()
            return {
                'backend': 'chromadb',
                'total_documents': count,
                'collection_name': self.collection_name
            }
        except Exception:
            return {
                'backend': 'chromadb',
                'total_documents': 0,
                'collection_name': self.collection_name
            }


class VectorDatabase:
    """Unified vector database with multiple backend support."""
    
    def __init__(self, 
                 backend: str = "faiss",
                 dimension: int = 512,
                 config: Optional[Dict[str, Any]] = None):
        """
        Initialize vector database.
        
        Args:
            backend: Storage backend (faiss, chroma, pinecone)
            dimension: Vector dimension
            config: Backend-specific configuration
        """
        self.backend = backend
        self.dimension = dimension
        self.config = config or {}
        
        # Initialize storage backend
        if backend == "faiss":
            self.store = FAISSVectorStore(
                dimension=dimension,
                **self.config
            )
        elif backend == "chroma":
            self.store = ChromaVectorStore(**self.config)
        elif backend == "pinecone":
            # TODO: Implement PineconeVectorStore
            raise NotImplementedError("Pinecone backend not yet implemented")
        else:
            raise ValueError(f"Unsupported backend: {backend}")
        
        # Cross-modal search support
        self.content_type_embedders = {}
        
        logger.info(f"Initialized vector database with {backend} backend")
    
    async def add_content(self, 
                         content: Union[str, np.ndarray],
                         content_type: str,
                         content_id: Optional[str] = None,
                         metadata: Optional[Dict[str, Any]] = None,
                         embedding: Optional[np.ndarray] = None) -> str:
        """
        Add content to the vector database.
        
        Args:
            content: Content to add
            content_type: Type of content (text, image, audio, video, pattern)
            content_id: Optional content ID (generated if not provided)
            metadata: Additional metadata
            embedding: Pre-computed embedding (computed if not provided)
            
        Returns:
            Content ID
        """
        if content_id is None:
            content_id = str(uuid.uuid4())
        
        # Convert content to string for storage
        if isinstance(content, np.ndarray):
            content_str = f"Vector data: {content.shape}"
        else:
            content_str = str(content)
        
        # Create document
        document = VectorDocument(
            id=content_id,
            content=content_str,
            content_type=content_type,
            embedding=embedding,
            metadata=metadata
        )
        
        # Add to store
        success = await self.store.add_documents([document])
        
        if success:
            logger.debug(f"Added content {content_id} of type {content_type}")
            return content_id
        else:
            raise RuntimeError(f"Failed to add content {content_id}")
    
    async def search_similar(self, 
                           query: Union[str, np.ndarray],
                           k: int = 10,
                           content_types: Optional[List[str]] = None,
                           threshold: float = 0.5,
                           filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """
        Search for similar content across all modalities.
        
        Args:
            query: Query content or embedding
            k: Number of results to return
            content_types: Filter by content types
            threshold: Minimum similarity threshold
            filters: Additional filters
            
        Returns:
            List of search results
        """
        # If query is not an embedding, we need to embed it
        if isinstance(query, str):
            # TODO: Use appropriate embedder based on content type
            query_embedding = np.random.rand(self.dimension)  # Placeholder
        elif isinstance(query, np.ndarray):
            query_embedding = query
        else:
            raise ValueError("Query must be string or numpy array")
        
        # Apply content type filter
        if content_types:
            if filters is None:
                filters = {}
            # This would need to be handled by the store implementation
            # For now, we'll filter results post-search
        
        # Search
        results = await self.store.search(query_embedding, k * 2, filters)
        
        # Filter results
        filtered_results = []
        for result in results:
            if result.similarity < threshold:
                continue
            
            if content_types and result.document.content_type not in content_types:
                continue
            
            filtered_results.append(result)
            
            if len(filtered_results) >= k:
                break
        
        return filtered_results
    
    async def get_content(self, content_id: str) -> Optional[VectorDocument]:
        """Get content by ID."""
        return await self.store.get_document(content_id)
    
    async def update_content(self, 
                           content_id: str,
                           metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Update content metadata."""
        document = await self.get_content(content_id)
        if document:
            if metadata:
                document.metadata.update(metadata)
            return await self.store.update_document(document)
        return False
    
    async def delete_content(self, content_id: str) -> bool:
        """Delete content from database."""
        return await self.store.delete_document(content_id)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics."""
        stats = self.store.get_stats()
        stats.update({
            'dimension': self.dimension,
            'backend': self.backend
        })
        return stats
    
    async def batch_add_content(self, 
                              contents: List[Tuple[Any, str, Optional[Dict[str, Any]], Optional[np.ndarray]]]) -> List[str]:
        """
        Batch add multiple content items.
        
        Args:
            contents: List of (content, content_type, metadata, embedding) tuples
            
        Returns:
            List of content IDs
        """
        documents = []
        content_ids = []
        
        for content, content_type, metadata, embedding in contents:
            content_id = str(uuid.uuid4())
            content_ids.append(content_id)
            
            # Convert content to string
            if isinstance(content, np.ndarray):
                content_str = f"Vector data: {content.shape}"
            else:
                content_str = str(content)
            
            document = VectorDocument(
                id=content_id,
                content=content_str,
                content_type=content_type,
                embedding=embedding,
                metadata=metadata
            )
            documents.append(document)
        
        success = await self.store.add_documents(documents)
        if success:
            logger.info(f"Batch added {len(content_ids)} content items")
            return content_ids
        else:
            raise RuntimeError("Failed to batch add content")
    
    def save(self):
        """Save database state (for backends that support it)."""
        if hasattr(self.store, '_save_index'):
            self.store._save_index()
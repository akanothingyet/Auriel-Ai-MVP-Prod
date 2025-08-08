"""
Feature Vector Storage and Retrieval System
===========================================

Efficient storage and retrieval of feature vectors with indexing.
"""

import os
import json
import sqlite3
import pickle
from typing import List, Optional, Dict, Any, Tuple, Union
from pathlib import Path
from datetime import datetime
import numpy as np
import faiss
import h5py
from dataclasses import asdict

from .feature_vector import FeatureVector, FeatureMetadata
import logging

logger = logging.getLogger(__name__)


class FeatureStore:
    """Manages storage and retrieval of feature vectors."""
    
    def __init__(self, store_path: Path, 
                 index_type: str = "IVFFlat",
                 similarity_metric: str = "cosine"):
        """
        Initialize feature store.
        
        Args:
            store_path: Path to store directory
            index_type: Type of FAISS index to use
            similarity_metric: Similarity metric ('cosine', 'euclidean')
        """
        self.store_path = Path(store_path)
        self.store_path.mkdir(parents=True, exist_ok=True)
        
        self.index_type = index_type
        self.similarity_metric = similarity_metric
        
        # Paths
        self.db_path = self.store_path / "features.db"
        self.index_path = self.store_path / "feature_index.faiss"
        self.hdf5_path = self.store_path / "feature_vectors.h5"
        
        # Initialize database
        self._init_database()
        
        # Initialize indices
        self.indices = {}  # feature_type -> FAISS index
        self._load_indices()
    
    def _init_database(self):
        """Initialize SQLite database for metadata."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS features (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                feature_id TEXT UNIQUE NOT NULL,
                feature_type TEXT NOT NULL,
                extractor_name TEXT NOT NULL,
                extractor_version TEXT NOT NULL,
                source_id TEXT,
                source_path TEXT,
                timestamp REAL,
                frame_number INTEGER,
                created_at TEXT NOT NULL,
                dimension INTEGER NOT NULL,
                metadata TEXT
            )
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_feature_type 
            ON features(feature_type)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_source_id 
            ON features(source_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_created_at 
            ON features(created_at)
        """)
        
        conn.commit()
        conn.close()
    
    def _load_indices(self):
        """Load existing FAISS indices."""
        if self.index_path.exists():
            try:
                # Load main index
                with open(self.index_path, 'rb') as f:
                    index_data = pickle.load(f)
                    self.indices = index_data
                logger.info(f"Loaded {len(self.indices)} feature indices")
            except Exception as e:
                logger.warning(f"Failed to load indices: {e}")
                self.indices = {}
    
    def _save_indices(self):
        """Save FAISS indices to disk."""
        with open(self.index_path, 'wb') as f:
            pickle.dump(self.indices, f)
    
    def _get_or_create_index(self, feature_type: str, dimension: int) -> faiss.Index:
        """Get or create FAISS index for feature type."""
        if feature_type not in self.indices:
            # Create new index
            if self.similarity_metric == "cosine":
                # Normalize vectors for cosine similarity
                index = faiss.IndexFlatIP(dimension)
            else:
                index = faiss.IndexFlatL2(dimension)
            
            # Wrap with IVF for large-scale search if needed
            if self.index_type == "IVFFlat" and self.similarity_metric == "euclidean":
                nlist = min(100, 4 * int(np.sqrt(1000)))  # Heuristic for nlist
                quantizer = faiss.IndexFlatL2(dimension)
                index = faiss.IndexIVFFlat(quantizer, dimension, nlist)
                index.train(np.random.randn(1000, dimension).astype(np.float32))
            
            self.indices[feature_type] = index
            self._save_indices()
        
        return self.indices[feature_type]
    
    def add(self, feature_vector: FeatureVector, source_id: Optional[str] = None) -> str:
        """
        Add a feature vector to the store.
        
        Args:
            feature_vector: FeatureVector to store
            source_id: Optional source identifier
            
        Returns:
            Feature ID
        """
        # Generate feature ID
        feature_id = f"{feature_vector.metadata.feature_type}_{datetime.now().timestamp()}"
        
        # Store in database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        metadata_json = json.dumps(asdict(feature_vector.metadata))
        
        cursor.execute("""
            INSERT INTO features (
                feature_id, feature_type, extractor_name, extractor_version,
                source_id, source_path, timestamp, frame_number,
                created_at, dimension, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            feature_id,
            feature_vector.metadata.feature_type,
            feature_vector.metadata.extractor_name,
            feature_vector.metadata.extractor_version,
            source_id or feature_vector.metadata.source_id,
            feature_vector.metadata.source_path,
            feature_vector.metadata.timestamp,
            feature_vector.metadata.frame_number,
            feature_vector.metadata.created_at.isoformat(),
            feature_vector.dimension,
            metadata_json
        ))
        
        feature_db_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        # Store vector in HDF5
        with h5py.File(self.hdf5_path, 'a') as f:
            f.create_dataset(
                feature_id,
                data=feature_vector.features,
                compression='gzip'
            )
        
        # Add to FAISS index
        index = self._get_or_create_index(
            feature_vector.metadata.feature_type,
            feature_vector.dimension
        )
        
        # Normalize for cosine similarity
        if self.similarity_metric == "cosine":
            normalized = feature_vector.normalize('l2').features
            index.add(normalized.reshape(1, -1).astype(np.float32))
        else:
            index.add(feature_vector.features.reshape(1, -1).astype(np.float32))
        
        # Save indices periodically
        if feature_db_id % 100 == 0:
            self._save_indices()
        
        logger.debug(f"Added feature {feature_id} to store")
        return feature_id
    
    def get(self, feature_id: str) -> Optional[FeatureVector]:
        """
        Retrieve a feature vector by ID.
        
        Args:
            feature_id: Feature ID
            
        Returns:
            FeatureVector or None if not found
        """
        # Get metadata from database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT metadata FROM features WHERE feature_id = ?
        """, (feature_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return None
        
        # Load metadata
        metadata_dict = json.loads(result[0])
        metadata_dict['created_at'] = datetime.fromisoformat(metadata_dict['created_at'])
        metadata = FeatureMetadata(**metadata_dict)
        
        # Load vector from HDF5
        with h5py.File(self.hdf5_path, 'r') as f:
            if feature_id in f:
                features = f[feature_id][:]
            else:
                return None
        
        return FeatureVector(features, metadata)
    
    def search(self, query_vector: Union[FeatureVector, np.ndarray],
               feature_type: str,
               k: int = 10,
               threshold: Optional[float] = None) -> List[Tuple[str, float]]:
        """
        Search for similar feature vectors.
        
        Args:
            query_vector: Query vector
            feature_type: Type of features to search
            k: Number of results to return
            threshold: Optional similarity threshold
            
        Returns:
            List of (feature_id, similarity_score) tuples
        """
        if feature_type not in self.indices:
            return []
        
        # Get query features
        if isinstance(query_vector, FeatureVector):
            query_features = query_vector.features
        else:
            query_features = query_vector
        
        # Normalize for cosine similarity
        if self.similarity_metric == "cosine":
            query_norm = query_features / np.linalg.norm(query_features)
            query_features = query_norm
        
        # Search in FAISS index
        index = self.indices[feature_type]
        distances, indices = index.search(
            query_features.reshape(1, -1).astype(np.float32), k
        )
        
        # Get feature IDs from database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT feature_id FROM features 
            WHERE feature_type = ? 
            ORDER BY id
        """, (feature_type,))
        
        all_feature_ids = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        # Build results
        results = []
        for idx, dist in zip(indices[0], distances[0]):
            if idx < len(all_feature_ids):
                similarity = float(dist) if self.similarity_metric == "cosine" else 1.0 / (1.0 + float(dist))
                
                if threshold is None or similarity >= threshold:
                    results.append((all_feature_ids[idx], similarity))
        
        return results
    
    def batch_add(self, feature_vectors: List[FeatureVector], 
                  source_ids: Optional[List[str]] = None) -> List[str]:
        """
        Add multiple feature vectors efficiently.
        
        Args:
            feature_vectors: List of feature vectors
            source_ids: Optional list of source IDs
            
        Returns:
            List of feature IDs
        """
        if source_ids is None:
            source_ids = [None] * len(feature_vectors)
        
        feature_ids = []
        
        # Group by feature type for efficient indexing
        by_type = {}
        for fv, source_id in zip(feature_vectors, source_ids):
            feature_type = fv.metadata.feature_type
            if feature_type not in by_type:
                by_type[feature_type] = []
            by_type[feature_type].append((fv, source_id))
        
        # Process each type
        for feature_type, vectors in by_type.items():
            # Add to database in batch
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            batch_data = []
            batch_ids = []
            
            for fv, source_id in vectors:
                feature_id = f"{feature_type}_{datetime.now().timestamp()}"
                batch_ids.append(feature_id)
                
                metadata_json = json.dumps(asdict(fv.metadata))
                
                batch_data.append((
                    feature_id,
                    fv.metadata.feature_type,
                    fv.metadata.extractor_name,
                    fv.metadata.extractor_version,
                    source_id or fv.metadata.source_id,
                    fv.metadata.source_path,
                    fv.metadata.timestamp,
                    fv.metadata.frame_number,
                    fv.metadata.created_at.isoformat(),
                    fv.dimension,
                    metadata_json
                ))
            
            cursor.executemany("""
                INSERT INTO features (
                    feature_id, feature_type, extractor_name, extractor_version,
                    source_id, source_path, timestamp, frame_number,
                    created_at, dimension, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, batch_data)
            
            conn.commit()
            conn.close()
            
            # Add to HDF5 in batch
            with h5py.File(self.hdf5_path, 'a') as f:
                for (fv, _), fid in zip(vectors, batch_ids):
                    f.create_dataset(
                        fid,
                        data=fv.features,
                        compression='gzip'
                    )
            
            # Add to FAISS index in batch
            if vectors:
                dimension = vectors[0][0].dimension
                index = self._get_or_create_index(feature_type, dimension)
                
                # Stack vectors
                if self.similarity_metric == "cosine":
                    vector_array = np.vstack([
                        fv.normalize('l2').features for fv, _ in vectors
                    ]).astype(np.float32)
                else:
                    vector_array = np.vstack([
                        fv.features for fv, _ in vectors
                    ]).astype(np.float32)
                
                index.add(vector_array)
            
            feature_ids.extend(batch_ids)
        
        # Save indices
        self._save_indices()
        
        logger.info(f"Added {len(feature_vectors)} features to store")
        return feature_ids
    
    def query_by_metadata(self, **kwargs) -> List[str]:
        """
        Query features by metadata fields.
        
        Args:
            **kwargs: Metadata field filters
            
        Returns:
            List of feature IDs
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Build query
        conditions = []
        values = []
        
        for field, value in kwargs.items():
            if field in ['feature_type', 'extractor_name', 'source_id']:
                conditions.append(f"{field} = ?")
                values.append(value)
            elif field == 'created_after':
                conditions.append("created_at > ?")
                values.append(value.isoformat() if hasattr(value, 'isoformat') else value)
            elif field == 'created_before':
                conditions.append("created_at < ?")
                values.append(value.isoformat() if hasattr(value, 'isoformat') else value)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        cursor.execute(f"""
            SELECT feature_id FROM features WHERE {where_clause}
        """, values)
        
        feature_ids = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        return feature_ids
    
    def delete(self, feature_id: str):
        """
        Delete a feature vector.
        
        Args:
            feature_id: Feature ID to delete
        """
        # Delete from database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM features WHERE feature_id = ?", (feature_id,))
        conn.commit()
        conn.close()
        
        # Delete from HDF5
        with h5py.File(self.hdf5_path, 'a') as f:
            if feature_id in f:
                del f[feature_id]
        
        logger.info(f"Deleted feature {feature_id}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about the feature store."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Total features
        cursor.execute("SELECT COUNT(*) FROM features")
        total_features = cursor.fetchone()[0]
        
        # Features by type
        cursor.execute("""
            SELECT feature_type, COUNT(*) 
            FROM features 
            GROUP BY feature_type
        """)
        features_by_type = dict(cursor.fetchall())
        
        # Features by extractor
        cursor.execute("""
            SELECT extractor_name, COUNT(*) 
            FROM features 
            GROUP BY extractor_name
        """)
        features_by_extractor = dict(cursor.fetchall())
        
        conn.close()
        
        # Index statistics
        index_stats = {}
        for feature_type, index in self.indices.items():
            index_stats[feature_type] = {
                'num_vectors': index.ntotal,
                'dimension': index.d
            }
        
        return {
            'total_features': total_features,
            'features_by_type': features_by_type,
            'features_by_extractor': features_by_extractor,
            'index_statistics': index_stats,
            'store_size_mb': sum(
                p.stat().st_size for p in self.store_path.glob('*')
            ) / 1024 / 1024
        }
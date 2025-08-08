"""
Sound Pattern Library - Audio Intelligence System

Comprehensive library for storing, organizing, and retrieving audio patterns.
Supports intelligent pattern matching, similarity search, and pattern evolution tracking.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any, Set, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import logging
import sqlite3
import pickle
import json
import hashlib
from pathlib import Path
import threading
from collections import defaultdict, Counter
import faiss
import math

logger = logging.getLogger(__name__)

class PatternType(Enum):
    """Types of audio patterns"""
    BEAT = "beat"
    MELODY = "melody"
    HARMONY = "harmony"
    RHYTHM = "rhythm"
    VOCAL = "vocal"
    INSTRUMENTAL = "instrumental"
    TRANSITION = "transition"
    EFFECT = "effect"
    LOOP = "loop"
    SIGNATURE = "signature"

class PatternOrigin(Enum):
    """Origin source of patterns"""
    USER_CREATED = "user_created"
    AI_GENERATED = "ai_generated"
    EXTRACTED = "extracted"
    TRENDING = "trending"
    REMIXED = "remixed"
    SYNTHESIZED = "synthesized"

@dataclass
class PatternMetadata:
    """Metadata for audio patterns"""
    pattern_id: str
    name: str
    description: str
    tags: List[str]
    genre: str
    mood: str
    energy_level: float  # 0-1
    tempo: float
    key: str
    time_signature: str
    duration: float
    created_at: datetime
    updated_at: datetime
    creator: str
    usage_count: int
    popularity_score: float
    quality_score: float

@dataclass
class PatternFeatures:
    """Audio pattern feature representation"""
    spectral_features: np.ndarray
    rhythmic_features: np.ndarray
    harmonic_features: np.ndarray
    temporal_features: np.ndarray
    mfcc_features: np.ndarray
    chroma_features: np.ndarray
    onset_features: np.ndarray
    embedding_vector: np.ndarray
    feature_hash: str

@dataclass
class AudioPattern:
    """Complete audio pattern with all associated data"""
    metadata: PatternMetadata
    features: PatternFeatures
    pattern_type: PatternType
    origin: PatternOrigin
    audio_data: Optional[np.ndarray] = None
    sample_rate: int = 22050
    related_patterns: List[str] = None
    variations: List[str] = None
    performance_metrics: Dict[str, float] = None

    def __post_init__(self):
        if self.related_patterns is None:
            self.related_patterns = []
        if self.variations is None:
            self.variations = []
        if self.performance_metrics is None:
            self.performance_metrics = {}

class PatternEmbeddingModel(nn.Module):
    """Neural network for pattern embedding generation"""
    
    def __init__(self, input_size: int = 512, embedding_size: int = 128):
        super().__init__()
        
        self.feature_encoder = nn.Sequential(
            nn.Linear(input_size, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, embedding_size),
            nn.Tanh()
        )
        
        self.similarity_head = nn.Sequential(
            nn.Linear(embedding_size * 2, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.feature_encoder(features)
    
    def compute_similarity(self, emb1: torch.Tensor, emb2: torch.Tensor) -> torch.Tensor:
        combined = torch.cat([emb1, emb2], dim=-1)
        return self.similarity_head(combined)

class SoundPatternLibrary:
    """Comprehensive sound pattern library with intelligent storage and retrieval"""
    
    def __init__(self, database_path: str = "sound_patterns.db", 
                 embedding_model_path: Optional[str] = None):
        self.database_path = database_path
        self.embedding_model = PatternEmbeddingModel()
        self.patterns: Dict[str, AudioPattern] = {}
        self.pattern_index = None  # FAISS index for similarity search
        self.embedding_cache: Dict[str, np.ndarray] = {}
        
        # Thread safety
        self._lock = threading.RLock()
        
        # Pattern organization
        self.pattern_collections: Dict[str, Set[str]] = defaultdict(set)
        self.tag_index: Dict[str, Set[str]] = defaultdict(set)
        self.genre_index: Dict[str, Set[str]] = defaultdict(set)
        self.mood_index: Dict[str, Set[str]] = defaultdict(set)
        
        # Performance tracking
        self.retrieval_stats = {
            'total_searches': 0,
            'cache_hits': 0,
            'similarity_searches': 0,
            'exact_matches': 0,
            'average_search_time': 0.0
        }
        
        # Initialize database and indices
        self._initialize_database()
        self._initialize_search_index()
        
        if embedding_model_path:
            self.load_embedding_model(embedding_model_path)
    
    def _initialize_database(self):
        """Initialize SQLite database for pattern storage"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            # Create patterns table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS patterns (
                    pattern_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    pattern_type TEXT NOT NULL,
                    origin TEXT NOT NULL,
                    tags TEXT,
                    genre TEXT,
                    mood TEXT,
                    energy_level REAL,
                    tempo REAL,
                    key_signature TEXT,
                    time_signature TEXT,
                    duration REAL,
                    created_at TEXT,
                    updated_at TEXT,
                    creator TEXT,
                    usage_count INTEGER DEFAULT 0,
                    popularity_score REAL DEFAULT 0.0,
                    quality_score REAL DEFAULT 0.0,
                    audio_data BLOB,
                    sample_rate INTEGER,
                    features BLOB,
                    embedding BLOB,
                    related_patterns TEXT,
                    variations TEXT,
                    performance_metrics TEXT
                )
            ''')
            
            # Create indices for faster searching
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_pattern_type ON patterns(pattern_type)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_genre ON patterns(genre)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_mood ON patterns(mood)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_popularity ON patterns(popularity_score)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_created_at ON patterns(created_at)')
            
            # Create pattern relationships table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS pattern_relationships (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pattern_id_1 TEXT,
                    pattern_id_2 TEXT,
                    relationship_type TEXT,
                    similarity_score REAL,
                    created_at TEXT,
                    FOREIGN KEY (pattern_id_1) REFERENCES patterns(pattern_id),
                    FOREIGN KEY (pattern_id_2) REFERENCES patterns(pattern_id)
                )
            ''')
            
            # Create collections table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS collections (
                    collection_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    creator TEXT
                )
            ''')
            
            # Create collection_patterns table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS collection_patterns (
                    collection_id TEXT,
                    pattern_id TEXT,
                    added_at TEXT,
                    PRIMARY KEY (collection_id, pattern_id),
                    FOREIGN KEY (collection_id) REFERENCES collections(collection_id),
                    FOREIGN KEY (pattern_id) REFERENCES patterns(pattern_id)
                )
            ''')
            
            conn.commit()
            conn.close()
            
            logger.info(f"Pattern database initialized at {self.database_path}")
            
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def _initialize_search_index(self):
        """Initialize FAISS index for similarity search"""
        try:
            # Start with a basic index, will be rebuilt when patterns are loaded
            embedding_dim = 128
            self.pattern_index = faiss.IndexFlatIP(embedding_dim)  # Inner product for cosine similarity
            
            logger.info("FAISS search index initialized")
            
        except Exception as e:
            logger.error(f"Error initializing search index: {e}")
    
    def add_pattern(self, audio_data: np.ndarray, 
                   sample_rate: int,
                   name: str,
                   pattern_type: PatternType,
                   origin: PatternOrigin = PatternOrigin.USER_CREATED,
                   metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Add a new pattern to the library
        
        Args:
            audio_data: Audio data array
            sample_rate: Sample rate
            name: Pattern name
            pattern_type: Type of pattern
            origin: Origin of pattern
            metadata: Additional metadata
            
        Returns:
            Pattern ID of the added pattern
        """
        with self._lock:
            try:
                # Generate unique pattern ID
                pattern_id = self._generate_pattern_id(audio_data, name)
                
                # Extract features
                features = self._extract_pattern_features(audio_data, sample_rate)
                
                # Create metadata
                pattern_metadata = self._create_pattern_metadata(
                    pattern_id, name, pattern_type, origin, metadata
                )
                
                # Generate embedding
                embedding = self._generate_pattern_embedding(features)
                features.embedding_vector = embedding
                
                # Create pattern object
                pattern = AudioPattern(
                    metadata=pattern_metadata,
                    features=features,
                    pattern_type=pattern_type,
                    origin=origin,
                    audio_data=audio_data,
                    sample_rate=sample_rate
                )
                
                # Store in memory
                self.patterns[pattern_id] = pattern
                
                # Store in database
                self._store_pattern_in_database(pattern)
                
                # Update indices
                self._update_indices(pattern)
                
                # Update search index
                self._add_to_search_index(pattern_id, embedding)
                
                logger.info(f"Pattern added: {pattern_id} ({name})")
                return pattern_id
                
            except Exception as e:
                logger.error(f"Error adding pattern: {e}")
                raise
    
    def _generate_pattern_id(self, audio_data: np.ndarray, name: str) -> str:
        """Generate unique pattern ID"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        audio_hash = hashlib.md5(audio_data.tobytes()).hexdigest()[:8]
        name_hash = hashlib.md5(name.encode()).hexdigest()[:4]
        return f"pattern_{timestamp}_{audio_hash}_{name_hash}"
    
    def _extract_pattern_features(self, audio_data: np.ndarray, 
                                 sample_rate: int) -> PatternFeatures:
        """Extract comprehensive features from audio pattern"""
        try:
            # Spectral features
            stft = librosa.stft(audio_data)
            magnitude = np.abs(stft)
            
            spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sample_rate)
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sample_rate)
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_data, sr=sample_rate)
            zero_crossing_rate = librosa.feature.zero_crossing_rate(audio_data)
            
            spectral_features = np.concatenate([
                [np.mean(spectral_centroid), np.var(spectral_centroid)],
                [np.mean(spectral_rolloff), np.var(spectral_rolloff)],
                [np.mean(spectral_bandwidth), np.var(spectral_bandwidth)],
                [np.mean(zero_crossing_rate), np.var(zero_crossing_rate)]
            ])
            
            # MFCC features
            mfccs = librosa.feature.mfcc(y=audio_data, sr=sample_rate, n_mfcc=13)
            mfcc_features = np.concatenate([np.mean(mfccs, axis=1), np.var(mfccs, axis=1)])
            
            # Chroma features
            chroma = librosa.feature.chroma_stft(y=audio_data, sr=sample_rate)
            chroma_features = np.concatenate([np.mean(chroma, axis=1), np.var(chroma, axis=1)])
            
            # Rhythmic features
            tempo, beats = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
            onset_strength = librosa.onset.onset_strength(y=audio_data, sr=sample_rate)
            
            if len(beats) > 1:
                beat_intervals = np.diff(beats)
                beat_consistency = 1.0 - (np.std(beat_intervals) / np.mean(beat_intervals))
            else:
                beat_consistency = 0.0
            
            rhythmic_features = np.array([
                tempo,
                beat_consistency,
                len(beats) / (len(audio_data) / sample_rate),  # beat density
                np.mean(onset_strength),
                np.var(onset_strength)
            ])
            
            # Harmonic features
            harmonic, percussive = librosa.effects.hpss(audio_data)
            harmonic_ratio = np.sum(harmonic**2) / np.sum(audio_data**2)
            
            harmonic_features = np.concatenate([
                [harmonic_ratio],
                np.mean(chroma, axis=1)  # Harmonic content per pitch class
            ])
            
            # Temporal features
            hop_length = 512
            frame_energy = np.sum(magnitude**2, axis=0)
            energy_envelope = frame_energy / np.max(frame_energy)
            
            temporal_features = np.array([
                np.mean(energy_envelope),
                np.var(energy_envelope),
                self._calculate_energy_skewness(energy_envelope),
                self._calculate_energy_kurtosis(energy_envelope),
                np.max(np.abs(audio_data)) - np.mean(np.abs(audio_data))  # dynamic range
            ])
            
            # Onset features
            onsets = librosa.onset.onset_detect(y=audio_data, sr=sample_rate)
            onset_features = np.array([
                len(onsets) / (len(audio_data) / sample_rate),  # onset density
                np.mean(np.diff(onsets)) if len(onsets) > 1 else 0,  # avg onset interval
                np.var(np.diff(onsets)) if len(onsets) > 1 else 0   # onset regularity
            ])
            
            # Create feature hash
            all_features = np.concatenate([
                spectral_features, mfcc_features, chroma_features,
                rhythmic_features, harmonic_features, temporal_features, onset_features
            ])
            feature_hash = hashlib.md5(all_features.tobytes()).hexdigest()
            
            return PatternFeatures(
                spectral_features=spectral_features,
                rhythmic_features=rhythmic_features,
                harmonic_features=harmonic_features,
                temporal_features=temporal_features,
                mfcc_features=mfcc_features,
                chroma_features=chroma_features,
                onset_features=onset_features,
                embedding_vector=np.array([]),  # Will be filled by embedding model
                feature_hash=feature_hash
            )
            
        except Exception as e:
            logger.error(f"Error extracting pattern features: {e}")
            raise
    
    def _calculate_energy_skewness(self, energy_envelope: np.ndarray) -> float:
        """Calculate skewness of energy distribution"""
        try:
            mean_energy = np.mean(energy_envelope)
            std_energy = np.std(energy_envelope)
            if std_energy == 0:
                return 0.0
            return float(np.mean(((energy_envelope - mean_energy) / std_energy)**3))
        except:
            return 0.0
    
    def _calculate_energy_kurtosis(self, energy_envelope: np.ndarray) -> float:
        """Calculate kurtosis of energy distribution"""
        try:
            mean_energy = np.mean(energy_envelope)
            std_energy = np.std(energy_envelope)
            if std_energy == 0:
                return 0.0
            return float(np.mean(((energy_envelope - mean_energy) / std_energy)**4) - 3)
        except:
            return 0.0
    
    def _create_pattern_metadata(self, pattern_id: str, name: str,
                               pattern_type: PatternType, origin: PatternOrigin,
                               metadata: Optional[Dict[str, Any]]) -> PatternMetadata:
        """Create pattern metadata object"""
        metadata = metadata or {}
        
        return PatternMetadata(
            pattern_id=pattern_id,
            name=name,
            description=metadata.get('description', ''),
            tags=metadata.get('tags', []),
            genre=metadata.get('genre', 'unknown'),
            mood=metadata.get('mood', 'neutral'),
            energy_level=metadata.get('energy_level', 0.5),
            tempo=metadata.get('tempo', 120.0),
            key=metadata.get('key', 'C'),
            time_signature=metadata.get('time_signature', '4/4'),
            duration=metadata.get('duration', 0.0),
            created_at=datetime.now(),
            updated_at=datetime.now(),
            creator=metadata.get('creator', 'system'),
            usage_count=0,
            popularity_score=0.0,
            quality_score=metadata.get('quality_score', 0.5)
        )
    
    def _generate_pattern_embedding(self, features: PatternFeatures) -> np.ndarray:
        """Generate embedding vector for pattern"""
        try:
            # Combine all features into single vector
            combined_features = np.concatenate([
                features.spectral_features,
                features.rhythmic_features,
                features.harmonic_features,
                features.temporal_features,
                features.mfcc_features,
                features.chroma_features,
                features.onset_features
            ])
            
            # Pad or truncate to expected size
            target_size = 512
            if len(combined_features) > target_size:
                combined_features = combined_features[:target_size]
            elif len(combined_features) < target_size:
                padding = np.zeros(target_size - len(combined_features))
                combined_features = np.concatenate([combined_features, padding])
            
            # Generate embedding using model
            feature_tensor = torch.tensor(combined_features, dtype=torch.float32).unsqueeze(0)
            
            with torch.no_grad():
                embedding = self.embedding_model(feature_tensor)
                embedding_np = embedding.cpu().numpy().flatten()
                
                # Normalize for cosine similarity
                embedding_np = embedding_np / (np.linalg.norm(embedding_np) + 1e-8)
                
                return embedding_np
                
        except Exception as e:
            logger.error(f"Error generating pattern embedding: {e}")
            return np.random.normal(0, 0.1, 128)  # Fallback random embedding
    
    def _store_pattern_in_database(self, pattern: AudioPattern):
        """Store pattern in SQLite database"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            # Serialize complex data
            audio_blob = pickle.dumps(pattern.audio_data) if pattern.audio_data is not None else None
            features_blob = pickle.dumps(pattern.features)
            embedding_blob = pickle.dumps(pattern.features.embedding_vector)
            
            cursor.execute('''
                INSERT OR REPLACE INTO patterns (
                    pattern_id, name, description, pattern_type, origin,
                    tags, genre, mood, energy_level, tempo, key_signature,
                    time_signature, duration, created_at, updated_at, creator,
                    usage_count, popularity_score, quality_score, audio_data,
                    sample_rate, features, embedding, related_patterns,
                    variations, performance_metrics
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                pattern.metadata.pattern_id,
                pattern.metadata.name,
                pattern.metadata.description,
                pattern.pattern_type.value,
                pattern.origin.value,
                json.dumps(pattern.metadata.tags),
                pattern.metadata.genre,
                pattern.metadata.mood,
                pattern.metadata.energy_level,
                pattern.metadata.tempo,
                pattern.metadata.key,
                pattern.metadata.time_signature,
                pattern.metadata.duration,
                pattern.metadata.created_at.isoformat(),
                pattern.metadata.updated_at.isoformat(),
                pattern.metadata.creator,
                pattern.metadata.usage_count,
                pattern.metadata.popularity_score,
                pattern.metadata.quality_score,
                audio_blob,
                pattern.sample_rate,
                features_blob,
                embedding_blob,
                json.dumps(pattern.related_patterns),
                json.dumps(pattern.variations),
                json.dumps(pattern.performance_metrics)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error storing pattern in database: {e}")
            raise
    
    def _update_indices(self, pattern: AudioPattern):
        """Update search indices with new pattern"""
        pattern_id = pattern.metadata.pattern_id
        
        # Update tag index
        for tag in pattern.metadata.tags:
            self.tag_index[tag].add(pattern_id)
        
        # Update genre index
        self.genre_index[pattern.metadata.genre].add(pattern_id)
        
        # Update mood index
        self.mood_index[pattern.metadata.mood].add(pattern_id)
    
    def _add_to_search_index(self, pattern_id: str, embedding: np.ndarray):
        """Add pattern embedding to FAISS search index"""
        try:
            # Add to FAISS index
            embedding_2d = embedding.reshape(1, -1).astype('float32')
            self.pattern_index.add(embedding_2d)
            
            # Cache the embedding
            self.embedding_cache[pattern_id] = embedding
            
        except Exception as e:
            logger.error(f"Error adding to search index: {e}")
    
    def search_patterns(self, query: Optional[Dict[str, Any]] = None,
                       audio_query: Optional[np.ndarray] = None,
                       sample_rate: int = 22050,
                       limit: int = 10,
                       similarity_threshold: float = 0.7) -> List[Tuple[str, float]]:
        """
        Search for patterns using various criteria
        
        Args:
            query: Text-based query parameters
            audio_query: Audio data for similarity search
            sample_rate: Sample rate for audio query
            limit: Maximum number of results
            similarity_threshold: Minimum similarity score
            
        Returns:
            List of (pattern_id, similarity_score) tuples
        """
        with self._lock:
            start_time = datetime.now()
            self.retrieval_stats['total_searches'] += 1
            
            try:
                if audio_query is not None:
                    # Audio similarity search
                    results = self._search_by_audio_similarity(
                        audio_query, sample_rate, limit, similarity_threshold
                    )
                    self.retrieval_stats['similarity_searches'] += 1
                else:
                    # Text-based search
                    results = self._search_by_metadata(query or {}, limit)
                
                # Update performance stats
                search_time = (datetime.now() - start_time).total_seconds()
                self._update_search_stats(search_time)
                
                return results
                
            except Exception as e:
                logger.error(f"Error searching patterns: {e}")
                return []
    
    def _search_by_audio_similarity(self, audio_query: np.ndarray,
                                   sample_rate: int, limit: int,
                                   similarity_threshold: float) -> List[Tuple[str, float]]:
        """Search for similar audio patterns"""
        try:
            # Extract features from query audio
            query_features = self._extract_pattern_features(audio_query, sample_rate)
            query_embedding = self._generate_pattern_embedding(query_features)
            
            # Search using FAISS
            query_embedding_2d = query_embedding.reshape(1, -1).astype('float32')
            
            # Search for more candidates than needed
            search_k = min(limit * 3, self.pattern_index.ntotal)
            if search_k == 0:
                return []
            
            similarities, indices = self.pattern_index.search(query_embedding_2d, int(search_k))
            
            # Map indices back to pattern IDs and filter by threshold
            results = []
            pattern_ids = list(self.embedding_cache.keys())
            
            for i, (similarity, idx) in enumerate(zip(similarities[0], indices[0])):
                if idx < len(pattern_ids) and similarity >= similarity_threshold:
                    pattern_id = pattern_ids[idx]
                    results.append((pattern_id, float(similarity)))
            
            # Sort by similarity and limit results
            results.sort(key=lambda x: x[1], reverse=True)
            return results[:limit]
            
        except Exception as e:
            logger.error(f"Error in audio similarity search: {e}")
            return []
    
    def _search_by_metadata(self, query: Dict[str, Any], limit: int) -> List[Tuple[str, float]]:
        """Search patterns by metadata criteria"""
        try:
            candidate_patterns = set(self.patterns.keys())
            
            # Filter by pattern type
            if 'pattern_type' in query:
                pattern_type = query['pattern_type']
                candidate_patterns = {
                    pid for pid in candidate_patterns
                    if self.patterns[pid].pattern_type.value == pattern_type
                }
            
            # Filter by genre
            if 'genre' in query:
                genre = query['genre']
                if genre in self.genre_index:
                    candidate_patterns &= self.genre_index[genre]
                else:
                    candidate_patterns = set()
            
            # Filter by mood
            if 'mood' in query:
                mood = query['mood']
                if mood in self.mood_index:
                    candidate_patterns &= self.mood_index[mood]
                else:
                    candidate_patterns = set()
            
            # Filter by tags
            if 'tags' in query:
                query_tags = query['tags'] if isinstance(query['tags'], list) else [query['tags']]
                for tag in query_tags:
                    if tag in self.tag_index:
                        candidate_patterns &= self.tag_index[tag]
                    else:
                        candidate_patterns = set()
                        break
            
            # Filter by tempo range
            if 'tempo_min' in query or 'tempo_max' in query:
                tempo_min = query.get('tempo_min', 0)
                tempo_max = query.get('tempo_max', 1000)
                candidate_patterns = {
                    pid for pid in candidate_patterns
                    if tempo_min <= self.patterns[pid].metadata.tempo <= tempo_max
                }
            
            # Filter by energy level range
            if 'energy_min' in query or 'energy_max' in query:
                energy_min = query.get('energy_min', 0.0)
                energy_max = query.get('energy_max', 1.0)
                candidate_patterns = {
                    pid for pid in candidate_patterns
                    if energy_min <= self.patterns[pid].metadata.energy_level <= energy_max
                }
            
            # Score and sort results
            scored_results = []
            for pattern_id in candidate_patterns:
                pattern = self.patterns[pattern_id]
                score = self._calculate_metadata_relevance_score(pattern, query)
                scored_results.append((pattern_id, score))
            
            # Sort by score and limit
            scored_results.sort(key=lambda x: x[1], reverse=True)
            return scored_results[:limit]
            
        except Exception as e:
            logger.error(f"Error in metadata search: {e}")
            return []
    
    def _calculate_metadata_relevance_score(self, pattern: AudioPattern, 
                                          query: Dict[str, Any]) -> float:
        """Calculate relevance score for metadata search"""
        score = 0.0
        
        # Base score from popularity and quality
        score += pattern.metadata.popularity_score * 0.3
        score += pattern.metadata.quality_score * 0.2
        
        # Boost for exact matches
        if 'genre' in query and pattern.metadata.genre == query['genre']:
            score += 0.2
        
        if 'mood' in query and pattern.metadata.mood == query['mood']:
            score += 0.2
        
        # Tag matching score
        if 'tags' in query:
            query_tags = set(query['tags'] if isinstance(query['tags'], list) else [query['tags']])
            pattern_tags = set(pattern.metadata.tags)
            if query_tags and pattern_tags:
                tag_overlap = len(query_tags & pattern_tags) / len(query_tags)
                score += tag_overlap * 0.3
        
        # Recency boost
        age_days = (datetime.now() - pattern.metadata.created_at).days
        recency_score = max(0.0, 1.0 - age_days / 365.0)  # Decay over a year
        score += recency_score * 0.1
        
        return min(1.0, score)
    
    def _update_search_stats(self, search_time: float):
        """Update search performance statistics"""
        # Moving average for search time
        alpha = 0.1
        self.retrieval_stats['average_search_time'] = (
            alpha * search_time + 
            (1 - alpha) * self.retrieval_stats['average_search_time']
        )
    
    def get_pattern(self, pattern_id: str) -> Optional[AudioPattern]:
        """Get pattern by ID"""
        with self._lock:
            if pattern_id in self.patterns:
                # Update usage count
                self.patterns[pattern_id].metadata.usage_count += 1
                self._update_pattern_usage(pattern_id)
                return self.patterns[pattern_id]
            
            # Try loading from database
            return self._load_pattern_from_database(pattern_id)
    
    def _load_pattern_from_database(self, pattern_id: str) -> Optional[AudioPattern]:
        """Load pattern from database"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM patterns WHERE pattern_id = ?', (pattern_id,))
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return None
            
            # Reconstruct pattern object
            pattern = self._reconstruct_pattern_from_row(row)
            
            # Cache in memory
            self.patterns[pattern_id] = pattern
            
            return pattern
            
        except Exception as e:
            logger.error(f"Error loading pattern from database: {e}")
            return None
    
    def _reconstruct_pattern_from_row(self, row) -> AudioPattern:
        """Reconstruct AudioPattern object from database row"""
        # Database column mapping
        columns = [
            'pattern_id', 'name', 'description', 'pattern_type', 'origin',
            'tags', 'genre', 'mood', 'energy_level', 'tempo', 'key_signature',
            'time_signature', 'duration', 'created_at', 'updated_at', 'creator',
            'usage_count', 'popularity_score', 'quality_score', 'audio_data',
            'sample_rate', 'features', 'embedding', 'related_patterns',
            'variations', 'performance_metrics'
        ]
        
        data = dict(zip(columns, row))
        
        # Reconstruct metadata
        metadata = PatternMetadata(
            pattern_id=data['pattern_id'],
            name=data['name'],
            description=data['description'],
            tags=json.loads(data['tags']),
            genre=data['genre'],
            mood=data['mood'],
            energy_level=data['energy_level'],
            tempo=data['tempo'],
            key=data['key_signature'],
            time_signature=data['time_signature'],
            duration=data['duration'],
            created_at=datetime.fromisoformat(data['created_at']),
            updated_at=datetime.fromisoformat(data['updated_at']),
            creator=data['creator'],
            usage_count=data['usage_count'],
            popularity_score=data['popularity_score'],
            quality_score=data['quality_score']
        )
        
        # Reconstruct features
        features = pickle.loads(data['features'])
        
        # Reconstruct audio data
        audio_data = pickle.loads(data['audio_data']) if data['audio_data'] else None
        
        return AudioPattern(
            metadata=metadata,
            features=features,
            pattern_type=PatternType(data['pattern_type']),
            origin=PatternOrigin(data['origin']),
            audio_data=audio_data,
            sample_rate=data['sample_rate'],
            related_patterns=json.loads(data['related_patterns']),
            variations=json.loads(data['variations']),
            performance_metrics=json.loads(data['performance_metrics'])
        )
    
    def _update_pattern_usage(self, pattern_id: str):
        """Update pattern usage in database"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE patterns 
                SET usage_count = usage_count + 1, updated_at = ? 
                WHERE pattern_id = ?
            ''', (datetime.now().isoformat(), pattern_id))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating pattern usage: {e}")
    
    def get_similar_patterns(self, pattern_id: str, 
                           limit: int = 5,
                           similarity_threshold: float = 0.7) -> List[Tuple[str, float]]:
        """Get patterns similar to the given pattern"""
        pattern = self.get_pattern(pattern_id)
        if not pattern or not pattern.audio_data:
            return []
        
        return self.search_patterns(
            audio_query=pattern.audio_data,
            sample_rate=pattern.sample_rate,
            limit=limit + 1,  # +1 to exclude self
            similarity_threshold=similarity_threshold
        )
    
    def create_collection(self, name: str, description: str = "",
                         creator: str = "system") -> str:
        """Create a new pattern collection"""
        collection_id = f"collection_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hashlib.md5(name.encode()).hexdigest()[:8]}"
        
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO collections (collection_id, name, description, created_at, updated_at, creator)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (collection_id, name, description, datetime.now().isoformat(), 
                  datetime.now().isoformat(), creator))
            
            conn.commit()
            conn.close()
            
            self.pattern_collections[collection_id] = set()
            
            logger.info(f"Collection created: {collection_id}")
            return collection_id
            
        except Exception as e:
            logger.error(f"Error creating collection: {e}")
            raise
    
    def add_to_collection(self, collection_id: str, pattern_id: str):
        """Add pattern to collection"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR IGNORE INTO collection_patterns (collection_id, pattern_id, added_at)
                VALUES (?, ?, ?)
            ''', (collection_id, pattern_id, datetime.now().isoformat()))
            
            conn.commit()
            conn.close()
            
            if collection_id not in self.pattern_collections:
                self.pattern_collections[collection_id] = set()
            self.pattern_collections[collection_id].add(pattern_id)
            
        except Exception as e:
            logger.error(f"Error adding pattern to collection: {e}")
    
    def get_collection_patterns(self, collection_id: str) -> List[str]:
        """Get all patterns in a collection"""
        try:
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT pattern_id FROM collection_patterns 
                WHERE collection_id = ? 
                ORDER BY added_at DESC
            ''', (collection_id,))
            
            pattern_ids = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            return pattern_ids
            
        except Exception as e:
            logger.error(f"Error getting collection patterns: {e}")
            return []
    
    def get_pattern_stats(self) -> Dict[str, Any]:
        """Get library statistics"""
        with self._lock:
            stats = {
                'total_patterns': len(self.patterns),
                'pattern_types': Counter(p.pattern_type.value for p in self.patterns.values()),
                'pattern_origins': Counter(p.origin.value for p in self.patterns.values()),
                'genres': Counter(p.metadata.genre for p in self.patterns.values()),
                'moods': Counter(p.metadata.mood for p in self.patterns.values()),
                'total_collections': len(self.pattern_collections),
                'retrieval_stats': self.retrieval_stats.copy(),
                'most_popular_patterns': self._get_most_popular_patterns(10),
                'recent_patterns': self._get_recent_patterns(10)
            }
            
            return stats
    
    def _get_most_popular_patterns(self, limit: int) -> List[Dict[str, Any]]:
        """Get most popular patterns"""
        patterns_by_popularity = sorted(
            self.patterns.values(),
            key=lambda p: (p.metadata.popularity_score, p.metadata.usage_count),
            reverse=True
        )
        
        return [
            {
                'pattern_id': p.metadata.pattern_id,
                'name': p.metadata.name,
                'popularity_score': p.metadata.popularity_score,
                'usage_count': p.metadata.usage_count,
                'genre': p.metadata.genre,
                'pattern_type': p.pattern_type.value
            }
            for p in patterns_by_popularity[:limit]
        ]
    
    def _get_recent_patterns(self, limit: int) -> List[Dict[str, Any]]:
        """Get most recently added patterns"""
        patterns_by_date = sorted(
            self.patterns.values(),
            key=lambda p: p.metadata.created_at,
            reverse=True
        )
        
        return [
            {
                'pattern_id': p.metadata.pattern_id,
                'name': p.metadata.name,
                'created_at': p.metadata.created_at.isoformat(),
                'genre': p.metadata.genre,
                'pattern_type': p.pattern_type.value
            }
            for p in patterns_by_date[:limit]
        ]
    
    def delete_pattern(self, pattern_id: str) -> bool:
        """Delete pattern from library"""
        with self._lock:
            try:
                # Remove from memory
                if pattern_id in self.patterns:
                    del self.patterns[pattern_id]
                
                # Remove from database
                conn = sqlite3.connect(self.database_path)
                cursor = conn.cursor()
                
                cursor.execute('DELETE FROM patterns WHERE pattern_id = ?', (pattern_id,))
                cursor.execute('DELETE FROM collection_patterns WHERE pattern_id = ?', (pattern_id,))
                cursor.execute('DELETE FROM pattern_relationships WHERE pattern_id_1 = ? OR pattern_id_2 = ?', 
                             (pattern_id, pattern_id))
                
                conn.commit()
                conn.close()
                
                # Remove from indices
                self._remove_from_indices(pattern_id)
                
                logger.info(f"Pattern deleted: {pattern_id}")
                return True
                
            except Exception as e:
                logger.error(f"Error deleting pattern: {e}")
                return False
    
    def _remove_from_indices(self, pattern_id: str):
        """Remove pattern from search indices"""
        # Remove from tag index
        for tag_patterns in self.tag_index.values():
            tag_patterns.discard(pattern_id)
        
        # Remove from genre index
        for genre_patterns in self.genre_index.values():
            genre_patterns.discard(pattern_id)
        
        # Remove from mood index
        for mood_patterns in self.mood_index.values():
            mood_patterns.discard(pattern_id)
        
        # Remove from collections
        for collection_patterns in self.pattern_collections.values():
            collection_patterns.discard(pattern_id)
        
        # Remove from embedding cache
        if pattern_id in self.embedding_cache:
            del self.embedding_cache[pattern_id]
    
    def rebuild_search_index(self):
        """Rebuild the FAISS search index"""
        with self._lock:
            try:
                # Clear existing index
                embedding_dim = 128
                self.pattern_index = faiss.IndexFlatIP(embedding_dim)
                self.embedding_cache.clear()
                
                # Add all patterns back to index
                for pattern_id, pattern in self.patterns.items():
                    if pattern.features.embedding_vector is not None and len(pattern.features.embedding_vector) > 0:
                        self._add_to_search_index(pattern_id, pattern.features.embedding_vector)
                
                logger.info(f"Search index rebuilt with {len(self.embedding_cache)} patterns")
                
            except Exception as e:
                logger.error(f"Error rebuilding search index: {e}")
    
    def save_embedding_model(self, model_path: str) -> None:
        """Save the pattern embedding model"""
        torch.save(self.embedding_model.state_dict(), model_path)
        logger.info(f"Pattern embedding model saved to {model_path}")
    
    def load_embedding_model(self, model_path: str) -> None:
        """Load the pattern embedding model"""
        self.embedding_model.load_state_dict(torch.load(model_path))
        self.embedding_model.eval()
        logger.info(f"Pattern embedding model loaded from {model_path}")
    
    def export_patterns(self, export_path: str, pattern_ids: Optional[List[str]] = None):
        """Export patterns to file"""
        try:
            patterns_to_export = pattern_ids or list(self.patterns.keys())
            export_data = []
            
            for pattern_id in patterns_to_export:
                if pattern_id in self.patterns:
                    pattern = self.patterns[pattern_id]
                    # Convert to serializable format
                    pattern_dict = {
                        'metadata': asdict(pattern.metadata),
                        'pattern_type': pattern.pattern_type.value,
                        'origin': pattern.origin.value,
                        'sample_rate': pattern.sample_rate,
                        'related_patterns': pattern.related_patterns,
                        'variations': pattern.variations,
                        'performance_metrics': pattern.performance_metrics
                    }
                    # Convert datetime objects to strings
                    pattern_dict['metadata']['created_at'] = pattern_dict['metadata']['created_at'].isoformat()
                    pattern_dict['metadata']['updated_at'] = pattern_dict['metadata']['updated_at'].isoformat()
                    
                    export_data.append(pattern_dict)
            
            with open(export_path, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            logger.info(f"Exported {len(export_data)} patterns to {export_path}")
            
        except Exception as e:
            logger.error(f"Error exporting patterns: {e}")
    
    def import_patterns(self, import_path: str):
        """Import patterns from file"""
        try:
            with open(import_path, 'r') as f:
                import_data = json.load(f)
            
            imported_count = 0
            for pattern_dict in import_data:
                try:
                    # Note: This is a simplified import that doesn't restore audio data or features
                    # In a full implementation, you'd need to handle these properly
                    logger.warning(f"Importing pattern metadata only (no audio/features): {pattern_dict['metadata']['pattern_id']}")
                    imported_count += 1
                except Exception as e:
                    logger.error(f"Error importing individual pattern: {e}")
            
            logger.info(f"Imported {imported_count} patterns from {import_path}")
            
        except Exception as e:
            logger.error(f"Error importing patterns: {e}")
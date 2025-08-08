"""
VGGish Feature Extraction Engine - Advanced Audio Analysis Suite
Checkpoint 8.1 Component

Provides deep audio embeddings using Google's VGGish model for semantic audio understanding.
Essential for OpusClip parity - enables advanced audio similarity search, content matching,
and semantic audio analysis using 128-dimensional embeddings.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import librosa
import tensorflow as tf
import tensorflow_hub as hub
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
import asyncio
import pickle
import json
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor
from scipy.spatial.distance import cosine
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

logger = logging.getLogger(__name__)

@dataclass
class AudioEmbedding:
    """Individual audio embedding with metadata"""
    embedding_id: str
    embedding: np.ndarray  # 128-dim VGGish embedding
    start_time: float
    end_time: float
    confidence: float
    audio_features: Dict[str, float]  # Spectral features
    semantic_tags: List[str]  # Detected semantic content
    similarity_score: Optional[float] = None  # For search results

@dataclass
class AudioEmbeddingResult:
    """Comprehensive audio embedding extraction result"""
    audio_id: str
    duration: float
    total_embeddings: int
    temporal_resolution: float  # seconds per embedding
    
    # Embedding data
    embeddings: List[AudioEmbedding]
    global_embedding: np.ndarray  # Averaged embedding for entire audio
    embedding_statistics: Dict[str, float]  # Mean, std, etc.
    
    # Semantic analysis
    semantic_clusters: List[Dict[str, Any]]  # Discovered semantic clusters
    content_coherence: float  # How consistent the content is
    temporal_patterns: Dict[str, Any]  # Patterns over time
    
    # Similarity metrics
    self_similarity_matrix: np.ndarray  # Internal similarity
    embedding_diversity: float  # How diverse the embeddings are
    repetition_score: float  # How repetitive the content is
    
    # Quality metrics
    embedding_quality_score: float
    extraction_confidence: float
    processing_time: float
    model_version: str

class VGGishFeatureExtractor:
    """
    VGGish-based deep audio feature extraction system.
    
    Features:
    - 128-dimensional semantic embeddings
    - Temporal audio understanding
    - Content similarity analysis
    - Semantic clustering
    - Audio pattern recognition
    - Cross-modal compatibility
    """
    
    def __init__(self, 
                 model_path: Optional[str] = None,
                 temporal_resolution: float = 0.96,  # VGGish default
                 embedding_dim: int = 128,
                 enable_semantic_analysis: bool = True,
                 enable_clustering: bool = True):
        """
        Initialize VGGish feature extractor
        
        Args:
            model_path: Path to custom VGGish model (uses TF Hub by default)
            temporal_resolution: Time resolution in seconds per embedding
            embedding_dim: Embedding dimension (128 for VGGish)
            enable_semantic_analysis: Enable semantic content analysis
            enable_clustering: Enable automatic clustering
        """
        self.temporal_resolution = temporal_resolution
        self.embedding_dim = embedding_dim
        self.enable_semantic_analysis = enable_semantic_analysis
        self.enable_clustering = enable_clustering
        self.model_version = "vggish-v1.0"
        
        # Audio parameters (VGGish requirements)
        self.sample_rate = 16000
        self.frame_length = int(0.96 * self.sample_rate)  # ~0.96s
        self.hop_length = int(0.96 * self.sample_rate)   # Non-overlapping
        
        # Model components
        self.model = None
        self.pca_params = None
        self.quantizer = None
        self.scaler = StandardScaler()
        self.clusterer = KMeans(n_clusters=8, random_state=42)
        
        # Semantic analysis
        self.semantic_tags_vocab = []
        self.embedding_cache = {}
        
        # Processing components
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        logger.info(f"VGGish Feature Extractor initialized with {embedding_dim}D embeddings")

    async def initialize(self) -> bool:
        """Initialize VGGish model and preprocessing components"""
        try:
            # Load VGGish model from TensorFlow Hub
            self.model = hub.load('https://tfhub.dev/google/vggish/1')
            
            # Initialize semantic vocabulary
            self._initialize_semantic_vocabulary()
            
            # Load PCA parameters if available
            await self._load_pca_parameters()
            
            logger.info("VGGish model and components loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize VGGish: {e}")
            return False

    def _initialize_semantic_vocabulary(self):
        """Initialize semantic tags vocabulary for content analysis"""
        self.semantic_tags_vocab = [
            # Music-related
            'music', 'instrumental', 'vocals', 'singing', 'acoustic', 'electronic',
            'guitar', 'piano', 'drums', 'bass', 'melody', 'rhythm', 'beat',
            'classical', 'rock', 'pop', 'jazz', 'hip-hop', 'country', 'blues',
            
            # Speech-related
            'speech', 'conversation', 'narration', 'presentation', 'interview',
            'monologue', 'dialogue', 'announcement', 'commentary', 'lecture',
            'whisper', 'shout', 'laughter', 'crying', 'breathing',
            
            # Environmental
            'nature', 'urban', 'indoor', 'outdoor', 'traffic', 'crowd',
            'water', 'wind', 'rain', 'birds', 'animals', 'machinery',
            'appliances', 'footsteps', 'doors', 'background',
            
            # Content characteristics
            'dynamic', 'static', 'rhythmic', 'melodic', 'harmonic', 'percussive',
            'tonal', 'atonal', 'loud', 'quiet', 'clear', 'distorted',
            'reverberant', 'dry', 'compressed', 'natural'
        ]

    async def _load_pca_parameters(self):
        """Load or create PCA parameters for post-processing"""
        try:
            # VGGish uses PCA to reduce from 128 to 128 dims (whitening)
            # This is a placeholder for actual PCA parameters
            self.pca_params = {
                'mean': np.zeros(128),
                'components': np.eye(128),
                'explained_variance_ratio': np.ones(128) / 128
            }
            
        except Exception as e:
            logger.warning(f"Failed to load PCA parameters: {e}")

    async def extract_embeddings(self, 
                                audio_path: Union[str, Path],
                                audio_data: Optional[np.ndarray] = None,
                                enable_temporal_analysis: bool = True,
                                enable_similarity_analysis: bool = True) -> AudioEmbeddingResult:
        """
        Extract VGGish embeddings from audio file or data
        
        Args:
            audio_path: Path to audio file
            audio_data: Pre-loaded audio data (overrides audio_path)
            enable_temporal_analysis: Enable temporal pattern analysis
            enable_similarity_analysis: Enable similarity metrics
            
        Returns:
            AudioEmbeddingResult with comprehensive embedding analysis
        """
        start_time = time.time()
        
        try:
            # Load and preprocess audio
            if audio_data is not None:
                waveform = audio_data
            else:
                waveform, sr = librosa.load(str(audio_path), sr=self.sample_rate, mono=True)
            
            duration = len(waveform) / self.sample_rate
            
            # Extract VGGish embeddings
            embeddings_tensor = self.model(waveform)
            raw_embeddings = embeddings_tensor.numpy()
            
            # Process embeddings into structured format
            embeddings = await self._process_embeddings(raw_embeddings, duration, waveform)
            
            # Calculate global embedding (average)
            if embeddings:
                global_embedding = np.mean([emb.embedding for emb in embeddings], axis=0)
            else:
                global_embedding = np.zeros(self.embedding_dim)
            
            # Embedding statistics
            embedding_statistics = self._calculate_embedding_statistics(embeddings)
            
            # Semantic analysis
            semantic_clusters = []
            content_coherence = 0.8
            temporal_patterns = {}
            
            if self.enable_semantic_analysis and embeddings:
                semantic_clusters, content_coherence, temporal_patterns = await self._analyze_semantic_content(embeddings)
            
            # Similarity analysis
            self_similarity_matrix = np.eye(len(embeddings))
            embedding_diversity = 0.5
            repetition_score = 0.3
            
            if enable_similarity_analysis and len(embeddings) > 1:
                self_similarity_matrix, embedding_diversity, repetition_score = self._analyze_similarity(embeddings)
            
            # Quality assessment
            embedding_quality_score, extraction_confidence = self._assess_embedding_quality(embeddings, waveform)
            
            result = AudioEmbeddingResult(
                audio_id=f"audio_{int(time.time())}" if audio_path is None else str(Path(audio_path).stem),
                duration=duration,
                total_embeddings=len(embeddings),
                temporal_resolution=self.temporal_resolution,
                embeddings=embeddings,
                global_embedding=global_embedding,
                embedding_statistics=embedding_statistics,
                semantic_clusters=semantic_clusters,
                content_coherence=content_coherence,
                temporal_patterns=temporal_patterns,
                self_similarity_matrix=self_similarity_matrix,
                embedding_diversity=embedding_diversity,
                repetition_score=repetition_score,
                embedding_quality_score=embedding_quality_score,
                extraction_confidence=extraction_confidence,
                processing_time=time.time() - start_time,
                model_version=self.model_version
            )
            
            logger.info(f"Embedding extraction completed in {result.processing_time:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Embedding extraction failed: {e}")
            raise

    async def _process_embeddings(self, raw_embeddings: np.ndarray, duration: float, waveform: np.ndarray) -> List[AudioEmbedding]:
        """Process raw VGGish embeddings into structured format"""
        embeddings = []
        
        try:
            n_embeddings = raw_embeddings.shape[0]
            time_per_embedding = duration / n_embeddings if n_embeddings > 0 else duration
            
            for i in range(n_embeddings):
                embedding_vector = raw_embeddings[i]
                start_time = i * time_per_embedding
                end_time = (i + 1) * time_per_embedding
                
                # Extract segment of waveform for this embedding
                start_sample = int(start_time * self.sample_rate)
                end_sample = int(end_time * self.sample_rate)
                segment = waveform[start_sample:end_sample] if end_sample <= len(waveform) else waveform[start_sample:]
                
                # Calculate audio features for this segment
                audio_features = self._extract_segment_features(segment)
                
                # Generate semantic tags
                semantic_tags = self._generate_semantic_tags(embedding_vector, audio_features)
                
                # Calculate confidence
                confidence = self._calculate_embedding_confidence(embedding_vector, audio_features)
                
                embedding = AudioEmbedding(
                    embedding_id=f"emb_{i:04d}",
                    embedding=embedding_vector,
                    start_time=start_time,
                    end_time=end_time,
                    confidence=confidence,
                    audio_features=audio_features,
                    semantic_tags=semantic_tags
                )
                
                embeddings.append(embedding)
            
            logger.info(f"Processed {len(embeddings)} VGGish embeddings")
            return embeddings
            
        except Exception as e:
            logger.error(f"Embedding processing failed: {e}")
            return []

    def _extract_segment_features(self, segment: np.ndarray) -> Dict[str, float]:
        """Extract spectral features from audio segment"""
        try:
            if len(segment) == 0:
                return {}
            
            # Spectral features
            stft = librosa.stft(segment, hop_length=512)
            magnitude = np.abs(stft)
            
            # Energy features
            rms_energy = float(np.sqrt(np.mean(segment ** 2)))
            peak_amplitude = float(np.max(np.abs(segment)))
            
            # Spectral features
            spectral_centroid = float(np.mean(librosa.feature.spectral_centroid(y=segment, sr=self.sample_rate)))
            spectral_rolloff = float(np.mean(librosa.feature.spectral_rolloff(y=segment, sr=self.sample_rate)))
            spectral_bandwidth = float(np.mean(librosa.feature.spectral_bandwidth(y=segment, sr=self.sample_rate)))
            zero_crossing_rate = float(np.mean(librosa.feature.zero_crossing_rate(segment)))
            
            # MFCC features (first few coefficients)
            mfccs = librosa.feature.mfcc(y=segment, sr=self.sample_rate, n_mfcc=13)
            mfcc_mean = [float(np.mean(mfccs[i])) for i in range(min(5, mfccs.shape[0]))]
            
            return {
                'rms_energy': rms_energy,
                'peak_amplitude': peak_amplitude,
                'spectral_centroid': spectral_centroid,
                'spectral_rolloff': spectral_rolloff,
                'spectral_bandwidth': spectral_bandwidth,
                'zero_crossing_rate': zero_crossing_rate,
                'mfcc_0': mfcc_mean[0] if len(mfcc_mean) > 0 else 0.0,
                'mfcc_1': mfcc_mean[1] if len(mfcc_mean) > 1 else 0.0,
                'mfcc_2': mfcc_mean[2] if len(mfcc_mean) > 2 else 0.0,
                'mfcc_3': mfcc_mean[3] if len(mfcc_mean) > 3 else 0.0,
                'mfcc_4': mfcc_mean[4] if len(mfcc_mean) > 4 else 0.0,
            }
            
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            return {}

    def _generate_semantic_tags(self, embedding: np.ndarray, audio_features: Dict[str, float]) -> List[str]:
        """Generate semantic tags based on embedding and audio features"""
        tags = []
        
        try:
            # Simple heuristic-based tagging (would be ML-based in production)
            rms_energy = audio_features.get('rms_energy', 0)
            spectral_centroid = audio_features.get('spectral_centroid', 1000)
            zero_crossing_rate = audio_features.get('zero_crossing_rate', 0.1)
            
            # Energy-based tags
            if rms_energy > 0.1:
                tags.append('loud')
            elif rms_energy < 0.01:
                tags.append('quiet')
            else:
                tags.append('moderate')
            
            # Spectral characteristics
            if spectral_centroid > 3000:
                tags.append('bright')
            elif spectral_centroid < 1000:
                tags.append('dark')
            
            # Temporal characteristics
            if zero_crossing_rate > 0.2:
                tags.append('dynamic')
            elif zero_crossing_rate < 0.05:
                tags.append('static')
            
            # VGGish embedding-based patterns
            # These would be learned patterns in production
            embedding_norm = np.linalg.norm(embedding)
            embedding_std = np.std(embedding)
            
            if embedding_norm > 10:
                tags.append('complex')
            if embedding_std > 2:
                tags.append('diverse')
            
            # Limit to top tags
            return tags[:5]
            
        except Exception as e:
            logger.error(f"Semantic tag generation failed: {e}")
            return ['unknown']

    def _calculate_embedding_confidence(self, embedding: np.ndarray, audio_features: Dict[str, float]) -> float:
        """Calculate confidence score for embedding quality"""
        try:
            # Embedding quality indicators
            embedding_norm = np.linalg.norm(embedding)
            embedding_std = np.std(embedding)
            non_zero_ratio = np.mean(np.abs(embedding) > 0.01)
            
            # Audio quality indicators
            rms_energy = audio_features.get('rms_energy', 0)
            peak_amplitude = audio_features.get('peak_amplitude', 0)
            
            # Combined confidence score
            embedding_confidence = np.clip(embedding_norm / 20.0, 0, 1) * 0.3
            diversity_confidence = np.clip(embedding_std / 3.0, 0, 1) * 0.2
            sparsity_confidence = non_zero_ratio * 0.2
            audio_confidence = min(rms_energy * 10, 1) * 0.3
            
            total_confidence = embedding_confidence + diversity_confidence + sparsity_confidence + audio_confidence
            return float(np.clip(total_confidence, 0, 1))
            
        except Exception as e:
            logger.error(f"Confidence calculation failed: {e}")
            return 0.5

    def _calculate_embedding_statistics(self, embeddings: List[AudioEmbedding]) -> Dict[str, float]:
        """Calculate statistical metrics for embeddings"""
        if not embeddings:
            return {}
        
        try:
            embedding_matrix = np.array([emb.embedding for emb in embeddings])
            confidences = [emb.confidence for emb in embeddings]
            
            return {
                'mean_confidence': float(np.mean(confidences)),
                'std_confidence': float(np.std(confidences)),
                'min_confidence': float(np.min(confidences)),
                'max_confidence': float(np.max(confidences)),
                'embedding_mean_norm': float(np.mean(np.linalg.norm(embedding_matrix, axis=1))),
                'embedding_std_norm': float(np.std(np.linalg.norm(embedding_matrix, axis=1))),
                'embedding_dimension': embedding_matrix.shape[1],
                'total_embeddings': len(embeddings)
            }
            
        except Exception as e:
            logger.error(f"Statistics calculation failed: {e}")
            return {}

    async def _analyze_semantic_content(self, embeddings: List[AudioEmbedding]) -> Tuple[List[Dict[str, Any]], float, Dict[str, Any]]:
        """Analyze semantic content structure and patterns"""
        try:
            if not self.enable_clustering or len(embeddings) < 3:
                return [], 0.8, {}
            
            # Cluster embeddings
            embedding_matrix = np.array([emb.embedding for emb in embeddings])
            cluster_labels = self.clusterer.fit_predict(embedding_matrix)
            
            # Analyze clusters
            clusters = []
            n_clusters = len(set(cluster_labels))
            
            for cluster_id in range(n_clusters):
                cluster_indices = np.where(cluster_labels == cluster_id)[0]
                cluster_embeddings = [embeddings[i] for i in cluster_indices]
                
                # Cluster characteristics
                cluster_duration = sum(emb.end_time - emb.start_time for emb in cluster_embeddings)
                cluster_tags = []
                for emb in cluster_embeddings:
                    cluster_tags.extend(emb.semantic_tags)
                
                # Most common tags
                from collections import Counter
                tag_counts = Counter(cluster_tags)
                top_tags = [tag for tag, count in tag_counts.most_common(5)]
                
                clusters.append({
                    'cluster_id': cluster_id,
                    'size': len(cluster_embeddings),
                    'duration': cluster_duration,
                    'time_ranges': [(emb.start_time, emb.end_time) for emb in cluster_embeddings],
                    'dominant_tags': top_tags,
                    'avg_confidence': np.mean([emb.confidence for emb in cluster_embeddings])
                })
            
            # Content coherence (how well-clustered the content is)
            silhouette_score = 0.8  # Placeholder - would use actual silhouette score
            content_coherence = silhouette_score
            
            # Temporal patterns
            temporal_patterns = {
                'cluster_transitions': len(set(cluster_labels[:-1]) & set(cluster_labels[1:])),
                'dominant_cluster': max(set(cluster_labels), key=list(cluster_labels).count),
                'cluster_distribution': dict(Counter(cluster_labels)),
                'temporal_consistency': content_coherence
            }
            
            return clusters, content_coherence, temporal_patterns
            
        except Exception as e:
            logger.error(f"Semantic analysis failed: {e}")
            return [], 0.5, {}

    def _analyze_similarity(self, embeddings: List[AudioEmbedding]) -> Tuple[np.ndarray, float, float]:
        """Analyze internal similarity patterns"""
        try:
            if len(embeddings) < 2:
                return np.eye(1), 0.5, 0.5
            
            embedding_matrix = np.array([emb.embedding for emb in embeddings])
            n = len(embeddings)
            
            # Calculate similarity matrix
            similarity_matrix = np.zeros((n, n))
            for i in range(n):
                for j in range(n):
                    if i == j:
                        similarity_matrix[i, j] = 1.0
                    else:
                        # Cosine similarity
                        similarity = 1 - cosine(embedding_matrix[i], embedding_matrix[j])
                        similarity_matrix[i, j] = similarity
            
            # Embedding diversity (how different embeddings are)
            upper_triangle = similarity_matrix[np.triu_indices(n, k=1)]
            embedding_diversity = 1 - np.mean(upper_triangle)  # Lower similarity = higher diversity
            
            # Repetition score (how repetitive content is)
            # High repetition = high similarity between consecutive segments
            consecutive_similarities = []
            for i in range(n - 1):
                consecutive_similarities.append(similarity_matrix[i, i + 1])
            
            repetition_score = np.mean(consecutive_similarities) if consecutive_similarities else 0.0
            
            return similarity_matrix, float(embedding_diversity), float(repetition_score)
            
        except Exception as e:
            logger.error(f"Similarity analysis failed: {e}")
            return np.eye(len(embeddings)), 0.5, 0.5

    def _assess_embedding_quality(self, embeddings: List[AudioEmbedding], waveform: np.ndarray) -> Tuple[float, float]:
        """Assess overall quality of extracted embeddings"""
        try:
            if not embeddings:
                return 0.0, 0.0
            
            # Embedding quality metrics
            confidences = [emb.confidence for emb in embeddings]
            avg_confidence = np.mean(confidences)
            confidence_consistency = 1 - np.std(confidences)  # Lower std = more consistent
            
            # Audio quality indicators
            rms_energy = np.sqrt(np.mean(waveform ** 2))
            peak_amplitude = np.max(np.abs(waveform))
            clipping_ratio = np.mean(np.abs(waveform) > 0.95)
            
            # Combined quality score
            embedding_quality = (
                avg_confidence * 0.4 +
                confidence_consistency * 0.3 +
                min(rms_energy * 5, 1) * 0.2 +
                (1 - clipping_ratio) * 0.1
            )
            
            extraction_confidence = avg_confidence
            
            return float(np.clip(embedding_quality, 0, 1)), float(extraction_confidence)
            
        except Exception as e:
            logger.error(f"Quality assessment failed: {e}")
            return 0.5, 0.5

    async def compare_audio_similarity(self, 
                                     embedding_result1: AudioEmbeddingResult,
                                     embedding_result2: AudioEmbeddingResult) -> Dict[str, float]:
        """Compare similarity between two audio files using their embeddings"""
        try:
            # Global embedding similarity
            global_similarity = 1 - cosine(embedding_result1.global_embedding, 
                                         embedding_result2.global_embedding)
            
            # Temporal pattern similarity
            pattern_similarity = self._compare_temporal_patterns(
                embedding_result1.temporal_patterns,
                embedding_result2.temporal_patterns
            )
            
            # Semantic similarity
            semantic_similarity = self._compare_semantic_clusters(
                embedding_result1.semantic_clusters,
                embedding_result2.semantic_clusters
            )
            
            # Duration-adjusted similarity
            duration_ratio = min(embedding_result1.duration, embedding_result2.duration) / \
                           max(embedding_result1.duration, embedding_result2.duration)
            
            # Overall similarity
            overall_similarity = (
                global_similarity * 0.4 +
                pattern_similarity * 0.3 +
                semantic_similarity * 0.2 +
                duration_ratio * 0.1
            )
            
            return {
                'global_similarity': float(global_similarity),
                'pattern_similarity': float(pattern_similarity),
                'semantic_similarity': float(semantic_similarity),
                'duration_ratio': float(duration_ratio),
                'overall_similarity': float(overall_similarity)
            }
            
        except Exception as e:
            logger.error(f"Audio comparison failed: {e}")
            return {'overall_similarity': 0.0}

    def _compare_temporal_patterns(self, patterns1: Dict[str, Any], patterns2: Dict[str, Any]) -> float:
        """Compare temporal patterns between two audio files"""
        if not patterns1 or not patterns2:
            return 0.0
        
        # Simple comparison based on cluster transitions and consistency
        consistency_diff = abs(patterns1.get('temporal_consistency', 0) - 
                             patterns2.get('temporal_consistency', 0))
        transitions_diff = abs(patterns1.get('cluster_transitions', 0) - 
                             patterns2.get('cluster_transitions', 0))
        
        # Normalize differences
        consistency_similarity = 1 - consistency_diff
        transitions_similarity = 1 - min(transitions_diff / 10, 1)  # Normalize by reasonable max
        
        return (consistency_similarity + transitions_similarity) / 2

    def _compare_semantic_clusters(self, clusters1: List[Dict[str, Any]], clusters2: List[Dict[str, Any]]) -> float:
        """Compare semantic clusters between two audio files"""
        if not clusters1 or not clusters2:
            return 0.0
        
        # Compare dominant tags across clusters
        tags1 = set()
        tags2 = set()
        
        for cluster in clusters1:
            tags1.update(cluster.get('dominant_tags', []))
        
        for cluster in clusters2:
            tags2.update(cluster.get('dominant_tags', []))
        
        # Jaccard similarity of tags
        if not tags1 and not tags2:
            return 1.0
        
        intersection = len(tags1.intersection(tags2))
        union = len(tags1.union(tags2))
        
        return intersection / union if union > 0 else 0.0

    async def search_similar_embeddings(self, 
                                      query_embedding: np.ndarray,
                                      embedding_database: List[AudioEmbeddingResult],
                                      top_k: int = 10,
                                      threshold: float = 0.5) -> List[Tuple[AudioEmbeddingResult, float]]:
        """Search for similar audio content in embedding database"""
        try:
            results = []
            
            for audio_result in embedding_database:
                similarity = 1 - cosine(query_embedding, audio_result.global_embedding)
                
                if similarity >= threshold:
                    results.append((audio_result, float(similarity)))
            
            # Sort by similarity and return top-k
            results.sort(key=lambda x: x[1], reverse=True)
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"Similarity search failed: {e}")
            return []

    async def save_embeddings(self, result: AudioEmbeddingResult, output_path: Union[str, Path]):
        """Save embedding results to disk"""
        try:
            output_path = Path(output_path)
            
            # Convert to serializable format
            data = {
                'audio_id': result.audio_id,
                'duration': result.duration,
                'total_embeddings': result.total_embeddings,
                'temporal_resolution': result.temporal_resolution,
                'global_embedding': result.global_embedding.tolist(),
                'embeddings': [
                    {
                        'embedding_id': emb.embedding_id,
                        'embedding': emb.embedding.tolist(),
                        'start_time': emb.start_time,
                        'end_time': emb.end_time,
                        'confidence': emb.confidence,
                        'audio_features': emb.audio_features,
                        'semantic_tags': emb.semantic_tags
                    }
                    for emb in result.embeddings
                ],
                'embedding_statistics': result.embedding_statistics,
                'semantic_clusters': result.semantic_clusters,
                'content_coherence': result.content_coherence,
                'temporal_patterns': result.temporal_patterns,
                'self_similarity_matrix': result.self_similarity_matrix.tolist(),
                'embedding_diversity': result.embedding_diversity,
                'repetition_score': result.repetition_score,
                'embedding_quality_score': result.embedding_quality_score,
                'extraction_confidence': result.extraction_confidence,
                'processing_time': result.processing_time,
                'model_version': result.model_version,
                'timestamp': datetime.now().isoformat()
            }
            
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Embeddings saved to {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to save embeddings: {e}")

    async def load_embeddings(self, input_path: Union[str, Path]) -> AudioEmbeddingResult:
        """Load embedding results from disk"""
        try:
            with open(input_path, 'r') as f:
                data = json.load(f)
            
            # Reconstruct embedding objects
            embeddings = []
            for emb_data in data['embeddings']:
                embedding = AudioEmbedding(
                    embedding_id=emb_data['embedding_id'],
                    embedding=np.array(emb_data['embedding']),
                    start_time=emb_data['start_time'],
                    end_time=emb_data['end_time'],
                    confidence=emb_data['confidence'],
                    audio_features=emb_data['audio_features'],
                    semantic_tags=emb_data['semantic_tags']
                )
                embeddings.append(embedding)
            
            # Reconstruct result object
            result = AudioEmbeddingResult(
                audio_id=data['audio_id'],
                duration=data['duration'],
                total_embeddings=data['total_embeddings'],
                temporal_resolution=data['temporal_resolution'],
                embeddings=embeddings,
                global_embedding=np.array(data['global_embedding']),
                embedding_statistics=data['embedding_statistics'],
                semantic_clusters=data['semantic_clusters'],
                content_coherence=data['content_coherence'],
                temporal_patterns=data['temporal_patterns'],
                self_similarity_matrix=np.array(data['self_similarity_matrix']),
                embedding_diversity=data['embedding_diversity'],
                repetition_score=data['repetition_score'],
                embedding_quality_score=data['embedding_quality_score'],
                extraction_confidence=data['extraction_confidence'],
                processing_time=data['processing_time'],
                model_version=data['model_version']
            )
            
            logger.info(f"Embeddings loaded from {input_path}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to load embeddings: {e}")
            raise

    async def get_extractor_stats(self) -> Dict[str, Any]:
        """Get extractor statistics and performance metrics"""
        return {
            'model_version': self.model_version,
            'embedding_dimension': self.embedding_dim,
            'temporal_resolution': self.temporal_resolution,
            'sample_rate': self.sample_rate,
            'semantic_analysis_enabled': self.enable_semantic_analysis,
            'clustering_enabled': self.enable_clustering,
            'semantic_vocab_size': len(self.semantic_tags_vocab),
            'status': 'ready' if self.model is not None else 'not_initialized'
        }

    async def cleanup(self):
        """Cleanup resources"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)
        logger.info("VGGish Feature Extractor cleaned up")


# Convenience functions for easy integration
async def extract_audio_embeddings(audio_path: Union[str, Path], 
                                  enable_semantic_analysis: bool = True) -> AudioEmbeddingResult:
    """
    Convenience function for VGGish embedding extraction
    
    Args:
        audio_path: Path to audio file
        enable_semantic_analysis: Enable semantic content analysis
        
    Returns:
        AudioEmbeddingResult with comprehensive embedding analysis
    """
    extractor = VGGishFeatureExtractor(enable_semantic_analysis=enable_semantic_analysis)
    
    if not await extractor.initialize():
        raise RuntimeError("Failed to initialize VGGish extractor")
    
    try:
        result = await extractor.extract_embeddings(audio_path=audio_path)
        return result
    finally:
        await extractor.cleanup()

async def compare_audio_files(audio_path1: Union[str, Path], 
                            audio_path2: Union[str, Path]) -> Dict[str, float]:
    """
    Compare similarity between two audio files using VGGish embeddings
    
    Args:
        audio_path1: Path to first audio file
        audio_path2: Path to second audio file
        
    Returns:
        Dictionary with similarity metrics
    """
    extractor = VGGishFeatureExtractor()
    
    if not await extractor.initialize():
        raise RuntimeError("Failed to initialize VGGish extractor")
    
    try:
        result1 = await extractor.extract_embeddings(audio_path=audio_path1)
        result2 = await extractor.extract_embeddings(audio_path=audio_path2)
        
        similarity_metrics = await extractor.compare_audio_similarity(result1, result2)
        return similarity_metrics
        
    finally:
        await extractor.cleanup()

if __name__ == "__main__":
    async def test_vggish_extractor():
        """Test VGGish embedding extraction"""
        import sys
        
        if len(sys.argv) < 2:
            print("Usage: python vggish_feature_extractor.py <audio_file> [<audio_file2>]")
            return
        
        audio_file1 = sys.argv[1]
        
        print(f"Testing VGGish embedding extraction on: {audio_file1}")
        
        try:
            result1 = await extract_audio_embeddings(audio_file1)
            
            print(f"\n=== VGGish Embedding Results ===")
            print(f"Duration: {result1.duration:.2f}s")
            print(f"Total Embeddings: {result1.total_embeddings}")
            print(f"Temporal Resolution: {result1.temporal_resolution:.2f}s")
            print(f"Embedding Quality: {result1.embedding_quality_score:.3f}")
            print(f"Content Coherence: {result1.content_coherence:.3f}")
            print(f"Embedding Diversity: {result1.embedding_diversity:.3f}")
            print(f"Repetition Score: {result1.repetition_score:.3f}")
            
            print(f"\n=== Semantic Clusters ===")
            for cluster in result1.semantic_clusters:
                print(f"Cluster {cluster['cluster_id']}: {cluster['size']} segments, "
                      f"tags: {', '.join(cluster['dominant_tags'][:3])}")
            
            # If second file provided, compare them
            if len(sys.argv) >= 3:
                audio_file2 = sys.argv[2]
                print(f"\nComparing with: {audio_file2}")
                
                similarity = await compare_audio_files(audio_file1, audio_file2)
                print(f"\n=== Similarity Analysis ===")
                for metric, value in similarity.items():
                    print(f"{metric}: {value:.3f}")
            
        except Exception as e:
            print(f"Error: {e}")
    
    # Run test
    import asyncio
    asyncio.run(test_vggish_extractor())
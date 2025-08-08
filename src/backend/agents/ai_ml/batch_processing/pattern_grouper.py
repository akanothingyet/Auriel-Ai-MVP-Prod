"""
Pattern Grouper - Groups similar videos for efficient batch processing
"""

import logging
from typing import List, Dict, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
import numpy as np
from sklearn.cluster import DBSCAN, KMeans
from sklearn.preprocessing import StandardScaler
import torch
import torch.nn.functional as F
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

@dataclass
class VideoSignature:
    """Compact representation of video characteristics"""
    video_path: str
    visual_features: np.ndarray
    audio_features: np.ndarray
    temporal_features: np.ndarray
    metadata: Dict[str, Any]
    content_type: Optional[str] = None
    duration: float = 0.0
    

class PatternGrouper:
    """
    Groups videos based on pattern similarity for efficient batch processing
    and cross-pollination of successful patterns
    """
    
    def __init__(
        self,
        similarity_threshold: float = 0.7,
        min_group_size: int = 2,
        max_group_size: int = 10,
        clustering_method: str = "hybrid"  # kmeans, dbscan, hybrid
    ):
        self.similarity_threshold = similarity_threshold
        self.min_group_size = min_group_size
        self.max_group_size = max_group_size
        self.clustering_method = clustering_method
        
        # Feature extraction cache
        self.feature_cache: Dict[str, VideoSignature] = {}
        
        # Clustering models
        self.scaler = StandardScaler()
        self.clustering_model = None
        
        # Pattern similarity metrics
        self.similarity_weights = {
            'visual': 0.4,
            'audio': 0.3,
            'temporal': 0.2,
            'metadata': 0.1
        }
        
        # Thread pool for parallel feature extraction
        self.thread_pool = ThreadPoolExecutor(max_workers=4)
        
        logger.info(f"Initialized Pattern Grouper with {clustering_method} clustering")
        
    async def group_videos(
        self,
        video_paths: List[str],
        max_groups: Optional[int] = None,
        platform_target: Optional[str] = None
    ) -> Dict[str, List[str]]:
        """
        Group videos based on pattern similarity
        
        Args:
            video_paths: List of video file paths
            max_groups: Maximum number of groups to create
            platform_target: Target platform for optimization
            
        Returns:
            Dictionary mapping group_id to list of video paths
        """
        if len(video_paths) <= self.min_group_size:
            # Too few videos to group
            return {"group_0": video_paths}
            
        # Extract video signatures
        signatures = await self._extract_video_signatures(video_paths)
        
        # Create similarity matrix
        similarity_matrix = self._compute_similarity_matrix(signatures)
        
        # Perform clustering
        if self.clustering_method == "kmeans":
            groups = self._cluster_kmeans(signatures, similarity_matrix, max_groups)
        elif self.clustering_method == "dbscan":
            groups = self._cluster_dbscan(similarity_matrix)
        else:  # hybrid
            groups = self._cluster_hybrid(signatures, similarity_matrix, max_groups)
            
        # Post-process groups
        groups = self._post_process_groups(groups, similarity_matrix)
        
        # Convert to output format
        grouped_videos = {}
        for group_id, video_indices in groups.items():
            grouped_videos[f"group_{group_id}"] = [
                video_paths[idx] for idx in video_indices
            ]
            
        logger.info(f"Grouped {len(video_paths)} videos into {len(grouped_videos)} groups")
        
        return grouped_videos
        
    async def _extract_video_signatures(
        self,
        video_paths: List[str]
    ) -> List[VideoSignature]:
        """Extract signatures for all videos"""
        signatures = []
        
        # Check cache first
        uncached_paths = []
        for path in video_paths:
            if path in self.feature_cache:
                signatures.append(self.feature_cache[path])
            else:
                uncached_paths.append(path)
                
        # Extract features for uncached videos
        if uncached_paths:
            # Use thread pool for parallel extraction
            extraction_tasks = []
            for path in uncached_paths:
                task = asyncio.create_task(
                    self._extract_single_signature(path)
                )
                extraction_tasks.append(task)
                
            new_signatures = await asyncio.gather(*extraction_tasks)
            
            # Cache and add to results
            for sig in new_signatures:
                if sig:
                    self.feature_cache[sig.video_path] = sig
                    signatures.append(sig)
                    
        return signatures
        
    async def _extract_single_signature(self, video_path: str) -> Optional[VideoSignature]:
        """Extract signature for a single video"""
        try:
            # This would use actual feature extractors
            # For now, create mock features
            visual_features = np.random.rand(512)
            audio_features = np.random.rand(256)
            temporal_features = np.random.rand(128)
            
            # Extract metadata
            metadata = {
                'resolution': '1920x1080',
                'fps': 30,
                'codec': 'h264'
            }
            
            signature = VideoSignature(
                video_path=video_path,
                visual_features=visual_features,
                audio_features=audio_features,
                temporal_features=temporal_features,
                metadata=metadata,
                duration=120.0  # Mock duration
            )
            
            return signature
            
        except Exception as e:
            logger.error(f"Error extracting signature for {video_path}: {e}")
            return None
            
    def _compute_similarity_matrix(
        self,
        signatures: List[VideoSignature]
    ) -> np.ndarray:
        """Compute pairwise similarity matrix for all videos"""
        n_videos = len(signatures)
        similarity_matrix = np.zeros((n_videos, n_videos))
        
        for i in range(n_videos):
            for j in range(i, n_videos):
                if i == j:
                    similarity_matrix[i, j] = 1.0
                else:
                    similarity = self._compute_similarity(
                        signatures[i],
                        signatures[j]
                    )
                    similarity_matrix[i, j] = similarity
                    similarity_matrix[j, i] = similarity
                    
        return similarity_matrix
        
    def _compute_similarity(
        self,
        sig1: VideoSignature,
        sig2: VideoSignature
    ) -> float:
        """Compute similarity between two video signatures"""
        # Visual similarity (cosine similarity)
        visual_sim = self._cosine_similarity(
            sig1.visual_features,
            sig2.visual_features
        )
        
        # Audio similarity
        audio_sim = self._cosine_similarity(
            sig1.audio_features,
            sig2.audio_features
        )
        
        # Temporal similarity
        temporal_sim = self._cosine_similarity(
            sig1.temporal_features,
            sig2.temporal_features
        )
        
        # Metadata similarity
        metadata_sim = self._metadata_similarity(
            sig1.metadata,
            sig2.metadata
        )
        
        # Duration similarity
        duration_sim = 1.0 - abs(sig1.duration - sig2.duration) / max(sig1.duration, sig2.duration)
        
        # Weighted combination
        total_similarity = (
            self.similarity_weights['visual'] * visual_sim +
            self.similarity_weights['audio'] * audio_sim +
            self.similarity_weights['temporal'] * temporal_sim +
            self.similarity_weights['metadata'] * metadata_sim * 0.5 +
            0.05 * duration_sim  # Small weight for duration
        )
        
        return total_similarity
        
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Compute cosine similarity between two vectors"""
        dot_product = np.dot(vec1, vec2)
        norm_product = np.linalg.norm(vec1) * np.linalg.norm(vec2)
        
        if norm_product == 0:
            return 0.0
            
        return dot_product / norm_product
        
    def _metadata_similarity(self, meta1: Dict, meta2: Dict) -> float:
        """Compute similarity between metadata"""
        similarity_scores = []
        
        # Resolution similarity
        if 'resolution' in meta1 and 'resolution' in meta2:
            similarity_scores.append(
                1.0 if meta1['resolution'] == meta2['resolution'] else 0.5
            )
            
        # FPS similarity
        if 'fps' in meta1 and 'fps' in meta2:
            fps_diff = abs(meta1['fps'] - meta2['fps'])
            similarity_scores.append(1.0 - min(fps_diff / 30.0, 1.0))
            
        # Codec similarity
        if 'codec' in meta1 and 'codec' in meta2:
            similarity_scores.append(
                1.0 if meta1['codec'] == meta2['codec'] else 0.7
            )
            
        return np.mean(similarity_scores) if similarity_scores else 0.5
        
    def _cluster_kmeans(
        self,
        signatures: List[VideoSignature],
        similarity_matrix: np.ndarray,
        max_groups: Optional[int]
    ) -> Dict[int, List[int]]:
        """Cluster using K-means algorithm"""
        # Combine all features
        all_features = []
        for sig in signatures:
            combined = np.concatenate([
                sig.visual_features,
                sig.audio_features,
                sig.temporal_features
            ])
            all_features.append(combined)
            
        feature_matrix = np.array(all_features)
        
        # Determine optimal k
        if max_groups:
            n_clusters = min(max_groups, len(signatures) // self.min_group_size)
        else:
            n_clusters = self._find_optimal_k(feature_matrix, similarity_matrix)
            
        # Perform clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        labels = kmeans.fit_predict(feature_matrix)
        
        # Group by labels
        groups = {}
        for idx, label in enumerate(labels):
            if label not in groups:
                groups[label] = []
            groups[label].append(idx)
            
        return groups
        
    def _cluster_dbscan(
        self,
        similarity_matrix: np.ndarray
    ) -> Dict[int, List[int]]:
        """Cluster using DBSCAN algorithm"""
        # Convert similarity to distance
        distance_matrix = 1.0 - similarity_matrix
        
        # Perform clustering
        dbscan = DBSCAN(
            eps=1.0 - self.similarity_threshold,
            min_samples=self.min_group_size,
            metric='precomputed'
        )
        labels = dbscan.fit_predict(distance_matrix)
        
        # Group by labels (excluding noise points -1)
        groups = {}
        for idx, label in enumerate(labels):
            if label >= 0:
                if label not in groups:
                    groups[label] = []
                groups[label].append(idx)
            else:
                # Put noise points in individual groups
                groups[f"single_{idx}"] = [idx]
                
        return groups
        
    def _cluster_hybrid(
        self,
        signatures: List[VideoSignature],
        similarity_matrix: np.ndarray,
        max_groups: Optional[int]
    ) -> Dict[int, List[int]]:
        """Hybrid clustering combining multiple methods"""
        # First pass: DBSCAN for natural clusters
        dbscan_groups = self._cluster_dbscan(similarity_matrix)
        
        # Merge single-item groups if similar enough
        merged_groups = self._merge_similar_groups(dbscan_groups, similarity_matrix)
        
        # If we have too many groups, use k-means to consolidate
        if max_groups and len(merged_groups) > max_groups:
            # Get representative for each group
            representatives = []
            group_mapping = []
            
            for group_id, indices in merged_groups.items():
                # Use centroid as representative
                group_features = []
                for idx in indices:
                    sig = signatures[idx]
                    combined = np.concatenate([
                        sig.visual_features,
                        sig.audio_features,
                        sig.temporal_features
                    ])
                    group_features.append(combined)
                    
                centroid = np.mean(group_features, axis=0)
                representatives.append(centroid)
                group_mapping.append((group_id, indices))
                
            # Cluster representatives
            kmeans = KMeans(n_clusters=max_groups, random_state=42)
            meta_labels = kmeans.fit_predict(representatives)
            
            # Reorganize groups
            final_groups = {}
            for meta_label, (original_group, indices) in zip(meta_labels, group_mapping):
                if meta_label not in final_groups:
                    final_groups[meta_label] = []
                final_groups[meta_label].extend(indices)
                
            return final_groups
            
        return merged_groups
        
    def _find_optimal_k(
        self,
        feature_matrix: np.ndarray,
        similarity_matrix: np.ndarray
    ) -> int:
        """Find optimal number of clusters using elbow method"""
        max_k = min(10, len(feature_matrix) // self.min_group_size)
        
        inertias = []
        for k in range(2, max_k + 1):
            kmeans = KMeans(n_clusters=k, random_state=42)
            kmeans.fit(feature_matrix)
            inertias.append(kmeans.inertia_)
            
        # Find elbow point
        if len(inertias) > 2:
            # Calculate second derivative
            second_derivative = np.diff(np.diff(inertias))
            elbow_point = np.argmax(second_derivative) + 2
            return elbow_point
        else:
            return 2
            
    def _merge_similar_groups(
        self,
        groups: Dict[Any, List[int]],
        similarity_matrix: np.ndarray
    ) -> Dict[int, List[int]]:
        """Merge groups that are similar enough"""
        merged_groups = {}
        used_indices = set()
        new_group_id = 0
        
        group_items = list(groups.items())
        
        for i, (group_id1, indices1) in enumerate(group_items):
            if group_id1 in used_indices:
                continue
                
            current_group = list(indices1)
            used_indices.add(group_id1)
            
            # Check similarity with other groups
            for j, (group_id2, indices2) in enumerate(group_items[i+1:], i+1):
                if group_id2 in used_indices:
                    continue
                    
                # Calculate average inter-group similarity
                inter_similarity = self._inter_group_similarity(
                    indices1,
                    indices2,
                    similarity_matrix
                )
                
                if inter_similarity >= self.similarity_threshold:
                    current_group.extend(indices2)
                    used_indices.add(group_id2)
                    
            # Add merged group if size constraints are met
            if len(current_group) <= self.max_group_size:
                merged_groups[new_group_id] = current_group
            else:
                # Split large group
                for chunk_start in range(0, len(current_group), self.max_group_size):
                    chunk = current_group[chunk_start:chunk_start + self.max_group_size]
                    if len(chunk) >= self.min_group_size:
                        merged_groups[new_group_id] = chunk
                        new_group_id += 1
                continue
                
            new_group_id += 1
            
        return merged_groups
        
    def _inter_group_similarity(
        self,
        group1: List[int],
        group2: List[int],
        similarity_matrix: np.ndarray
    ) -> float:
        """Calculate average similarity between two groups"""
        similarities = []
        
        for idx1 in group1:
            for idx2 in group2:
                similarities.append(similarity_matrix[idx1, idx2])
                
        return np.mean(similarities) if similarities else 0.0
        
    def _post_process_groups(
        self,
        groups: Dict[Any, List[int]],
        similarity_matrix: np.ndarray
    ) -> Dict[int, List[int]]:
        """Post-process groups to ensure quality"""
        processed_groups = {}
        ungrouped_indices = []
        
        for group_id, indices in groups.items():
            # Check group size constraints
            if len(indices) < self.min_group_size:
                ungrouped_indices.extend(indices)
            elif len(indices) > self.max_group_size:
                # Split large groups
                for i in range(0, len(indices), self.max_group_size):
                    sub_group = indices[i:i + self.max_group_size]
                    if len(sub_group) >= self.min_group_size:
                        processed_groups[len(processed_groups)] = sub_group
                    else:
                        ungrouped_indices.extend(sub_group)
            else:
                # Check group cohesion
                cohesion = self._calculate_group_cohesion(indices, similarity_matrix)
                if cohesion >= self.similarity_threshold * 0.8:
                    processed_groups[len(processed_groups)] = indices
                else:
                    ungrouped_indices.extend(indices)
                    
        # Handle ungrouped videos
        if ungrouped_indices:
            # Try to assign to existing groups
            for idx in ungrouped_indices:
                best_group = None
                best_similarity = 0.0
                
                for group_id, group_indices in processed_groups.items():
                    if len(group_indices) < self.max_group_size:
                        avg_similarity = np.mean([
                            similarity_matrix[idx, other_idx]
                            for other_idx in group_indices
                        ])
                        
                        if avg_similarity > best_similarity and avg_similarity >= self.similarity_threshold:
                            best_group = group_id
                            best_similarity = avg_similarity
                            
                if best_group is not None:
                    processed_groups[best_group].append(idx)
                else:
                    # Create single-video group
                    processed_groups[len(processed_groups)] = [idx]
                    
        return processed_groups
        
    def _calculate_group_cohesion(
        self,
        indices: List[int],
        similarity_matrix: np.ndarray
    ) -> float:
        """Calculate internal cohesion of a group"""
        if len(indices) < 2:
            return 1.0
            
        similarities = []
        for i in range(len(indices)):
            for j in range(i + 1, len(indices)):
                similarities.append(similarity_matrix[indices[i], indices[j]])
                
        return np.mean(similarities) if similarities else 0.0
        
    def get_group_characteristics(
        self,
        group_videos: List[str],
        signatures: Optional[List[VideoSignature]] = None
    ) -> Dict[str, Any]:
        """Get characteristics of a video group"""
        if not signatures:
            # Extract signatures if not provided
            signatures = []
            for video_path in group_videos:
                if video_path in self.feature_cache:
                    signatures.append(self.feature_cache[video_path])
                    
        if not signatures:
            return {}
            
        # Calculate centroid features
        visual_centroid = np.mean([sig.visual_features for sig in signatures], axis=0)
        audio_centroid = np.mean([sig.audio_features for sig in signatures], axis=0)
        temporal_centroid = np.mean([sig.temporal_features for sig in signatures], axis=0)
        
        # Common metadata
        common_metadata = {}
        for key in signatures[0].metadata:
            values = [sig.metadata.get(key) for sig in signatures]
            if all(v == values[0] for v in values):
                common_metadata[key] = values[0]
                
        # Group statistics
        characteristics = {
            'size': len(signatures),
            'visual_centroid': visual_centroid,
            'audio_centroid': audio_centroid,
            'temporal_centroid': temporal_centroid,
            'common_metadata': common_metadata,
            'avg_duration': np.mean([sig.duration for sig in signatures]),
            'duration_variance': np.var([sig.duration for sig in signatures]),
            'content_types': list(set(sig.content_type for sig in signatures if sig.content_type))
        }
        
        return characteristics
        
    def cleanup(self):
        """Clean up resources"""
        self.thread_pool.shutdown(wait=True)
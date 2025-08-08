"""
Auriel AI - ML Training Data Export System
Comprehensive ML training dataset export with feature engineering support
"""

import json
import asyncio
import numpy as np
import pandas as pd
import h5py
import pickle
from typing import Dict, List, Optional, Union, Any, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import logging
from dataclasses import dataclass, asdict
from enum import Enum
import sqlite3
import psycopg2
from io import BytesIO
import zipfile
import yaml
import joblib
from sklearn.preprocessing import StandardScaler, LabelEncoder, MinMaxScaler
from sklearn.model_selection import train_test_split
import torch
import tensorflow as tf
from PIL import Image
import cv2

from ..core.database.postgres_config import PostgresConfig
from ..core.cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)

class MLExportFormat(Enum):
    """ML-specific export formats"""
    NUMPY = "numpy"
    HDF5 = "hdf5"
    PARQUET = "parquet"
    PICKLE = "pickle"
    TENSORFLOW_RECORD = "tfrecord"
    PYTORCH_DATASET = "pytorch"
    HUGGINGFACE = "huggingface"
    COCO_JSON = "coco"
    YOLO_TXT = "yolo"
    CSV_FEATURES = "csv"

class DataSplitStrategy(Enum):
    """Data splitting strategies for ML training"""
    RANDOM = "random"
    TEMPORAL = "temporal"
    STRATIFIED = "stratified"
    CROSS_VALIDATION = "cv"
    NO_SPLIT = "none"

class FeatureType(Enum):
    """Types of features to extract"""
    VIDEO_FEATURES = "video"
    AUDIO_FEATURES = "audio"
    VISUAL_FEATURES = "visual"
    TEXTUAL_FEATURES = "text"
    ENGAGEMENT_FEATURES = "engagement"
    TEMPORAL_FEATURES = "temporal"
    METADATA_FEATURES = "metadata"

@dataclass
class MLExportRequest:
    """ML training data export request configuration"""
    export_id: str
    model_type: str  # classification, regression, detection, segmentation, etc.
    task_name: str   # emotion_recognition, viral_prediction, content_moderation, etc.
    export_format: MLExportFormat
    feature_types: List[FeatureType]
    target_column: str
    split_strategy: DataSplitStrategy = DataSplitStrategy.RANDOM
    train_ratio: float = 0.8
    val_ratio: float = 0.1
    test_ratio: float = 0.1
    time_range_days: int = 30
    min_samples: int = 100
    max_samples: Optional[int] = None
    include_augmented: bool = False
    normalize_features: bool = True
    encode_labels: bool = True
    include_metadata: bool = True
    random_seed: int = 42
    created_at: datetime = None
    user_id: Optional[str] = None

class MLTrainingDataExporter:
    """
    ML Training Data Exporter for Auriel AI
    Handles feature extraction, preprocessing, and export in ML-ready formats
    """
    
    def __init__(self, postgres_config: PostgresConfig, redis_cache: RedisCache):
        self.postgres_config = postgres_config
        self.redis_cache = redis_cache
        self.export_path = Path("exports/ml_training")
        self.export_path.mkdir(parents=True, exist_ok=True)
        self.feature_cache = {}
        
    async def export_training_data(self, request: MLExportRequest) -> Dict[str, Any]:
        """
        Main function to export ML training data
        """
        try:
            logger.info(f"Starting ML training data export {request.export_id}")
            
            # Validate request
            self._validate_ml_request(request)
            
            # Get time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(days=request.time_range_days)
            
            # Extract features based on request
            features, labels, metadata = await self._extract_ml_features(
                request, start_time, end_time
            )
            
            # Apply preprocessing
            processed_features, processed_labels, encoders = self._preprocess_data(
                features, labels, request
            )
            
            # Split data
            data_splits = self._split_data(
                processed_features, processed_labels, metadata, request
            )
            
            # Export in requested format
            export_paths = await self._export_ml_data(data_splits, encoders, request)
            
            # Create metadata
            export_metadata = {
                "export_id": request.export_id,
                "model_type": request.model_type,
                "task_name": request.task_name,
                "format": request.export_format.value,
                "feature_types": [ft.value for ft in request.feature_types],
                "dataset_info": {
                    "total_samples": len(features),
                    "feature_dimensions": processed_features.shape[1] if hasattr(processed_features, 'shape') else None,
                    "num_classes": len(np.unique(processed_labels)) if processed_labels is not None else None,
                    "train_samples": len(data_splits.get('train', {}).get('features', [])),
                    "val_samples": len(data_splits.get('val', {}).get('features', [])),
                    "test_samples": len(data_splits.get('test', {}).get('features', []))
                },
                "preprocessing": {
                    "normalized": request.normalize_features,
                    "labels_encoded": request.encode_labels,
                    "augmented": request.include_augmented
                },
                "file_paths": export_paths,
                "created_at": datetime.utcnow().isoformat(),
                "time_range": {
                    "start": start_time.isoformat(),
                    "end": end_time.isoformat()
                }
            }
            
            # Cache metadata
            await self.redis_cache.set(
                f"ml_export_metadata:{request.export_id}",
                json.dumps(export_metadata, default=str),
                expire=86400 * 30  # 30 days
            )
            
            logger.info(f"ML training data export {request.export_id} completed")
            return export_metadata
            
        except Exception as e:
            logger.error(f"ML training data export {request.export_id} failed: {str(e)}")
            raise
    
    async def _extract_ml_features(
        self, 
        request: MLExportRequest, 
        start_time: datetime, 
        end_time: datetime
    ) -> Tuple[np.ndarray, np.ndarray, Dict]:
        """Extract features for ML training"""
        
        features_list = []
        labels_list = []
        metadata_list = []
        
        async with self.postgres_config.get_connection() as conn:
            # Get base video data
            videos = await self._get_video_data(conn, start_time, end_time, request)
            
            for video in videos:
                video_features = {}
                
                # Extract different types of features
                for feature_type in request.feature_types:
                    if feature_type == FeatureType.VIDEO_FEATURES:
                        video_features.update(await self._extract_video_features(conn, video['id']))
                    elif feature_type == FeatureType.AUDIO_FEATURES:
                        video_features.update(await self._extract_audio_features(conn, video['id']))
                    elif feature_type == FeatureType.VISUAL_FEATURES:
                        video_features.update(await self._extract_visual_features(conn, video['id']))
                    elif feature_type == FeatureType.TEXTUAL_FEATURES:
                        video_features.update(await self._extract_textual_features(conn, video['id']))
                    elif feature_type == FeatureType.ENGAGEMENT_FEATURES:
                        video_features.update(await self._extract_engagement_features(conn, video['id']))
                    elif feature_type == FeatureType.TEMPORAL_FEATURES:
                        video_features.update(await self._extract_temporal_features(conn, video['id']))
                    elif feature_type == FeatureType.METADATA_FEATURES:
                        video_features.update(await self._extract_metadata_features(conn, video['id']))
                
                # Get target label
                label = await self._get_target_label(conn, video['id'], request.target_column)
                
                if video_features and label is not None:
                    features_list.append(video_features)
                    labels_list.append(label)
                    metadata_list.append({
                        'video_id': video['id'],
                        'title': video.get('title', ''),
                        'platform': video.get('platform', ''),
                        'created_at': video.get('created_at', '')
                    })
        
        # Convert to numpy arrays
        if features_list:
            # Create feature matrix
            feature_names = list(features_list[0].keys())
            features = np.array([[f.get(name, 0) for name in feature_names] for f in features_list])
            labels = np.array(labels_list)
            
            # Handle missing values
            features = np.nan_to_num(features, nan=0.0)
            
            return features, labels, {
                'feature_names': feature_names,
                'samples_metadata': metadata_list
            }
        else:
            raise ValueError("No features extracted - check data availability and time range")
    
    async def _get_video_data(self, conn, start_time: datetime, end_time: datetime, request: MLExportRequest) -> List[Dict]:
        """Get base video data for feature extraction"""
        query = """
        SELECT id, title, platform, duration_seconds, created_at
        FROM videos 
        WHERE created_at BETWEEN %s AND %s
        ORDER BY created_at DESC
        """
        
        if request.max_samples:
            query += f" LIMIT {request.max_samples}"
        
        cursor = await conn.cursor()
        await cursor.execute(query, [start_time, end_time])
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        videos = [dict(zip(columns, row)) for row in rows]
        
        if len(videos) < request.min_samples:
            raise ValueError(f"Insufficient data: found {len(videos)} samples, need at least {request.min_samples}")
        
        return videos
    
    async def _extract_video_features(self, conn, video_id: str) -> Dict[str, float]:
        """Extract video-level features"""
        query = """
        SELECT 
            v.duration_seconds,
            v.fps,
            v.resolution,
            v.filesize,
            COUNT(vs.id) as segment_count,
            AVG(vs.engagement_score) as avg_engagement,
            AVG(sa.viral_potential_score) as avg_viral_potential,
            AVG(ma.motion_intensity) as avg_motion_intensity,
            AVG(ma.camera_shake_score) as avg_camera_shake
        FROM videos v
        LEFT JOIN video_segments vs ON v.id = vs.video_id
        LEFT JOIN scene_analysis sa ON vs.id = sa.segment_id
        LEFT JOIN motion_analysis ma ON v.id = ma.video_id
        WHERE v.id = %s
        GROUP BY v.id, v.duration_seconds, v.fps, v.resolution, v.filesize
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [video_id])
        row = await cursor.fetchone()
        
        if row:
            return {
                'duration_seconds': float(row[0] or 0),
                'fps': float(row[1] or 0),
                'resolution_pixels': float(self._parse_resolution(row[2]) or 0),
                'filesize_mb': float((row[3] or 0) / (1024 * 1024)),
                'segment_count': float(row[4] or 0),
                'avg_engagement_score': float(row[5] or 0),
                'avg_viral_potential': float(row[6] or 0),
                'avg_motion_intensity': float(row[7] or 0),
                'avg_camera_shake': float(row[8] or 0)
            }
        
        return {}
    
    async def _extract_audio_features(self, conn, video_id: str) -> Dict[str, float]:
        """Extract audio-level features"""
        query = """
        SELECT 
            AVG(audio_quality_score) as avg_audio_quality,
            AVG(speech_clarity_score) as avg_speech_clarity,
            AVG(music_match_score) as avg_music_match,
            COUNT(CASE WHEN language_detected IS NOT NULL THEN 1 END) as has_speech,
            AVG(CASE WHEN sentiment_timeline != '[]'::jsonb THEN 
                (sentiment_timeline->0->>'sentiment_score')::float ELSE 0 END) as avg_sentiment
        FROM audio_analysis 
        WHERE video_id = %s
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [video_id])
        row = await cursor.fetchone()
        
        if row:
            return {
                'avg_audio_quality': float(row[0] or 0),
                'avg_speech_clarity': float(row[1] or 0),
                'avg_music_match': float(row[2] or 0),
                'has_speech': float(row[3] or 0),
                'avg_sentiment': float(row[4] or 0)
            }
        
        return {}
    
    async def _extract_visual_features(self, conn, video_id: str) -> Dict[str, float]:
        """Extract visual features from scene analysis"""
        query = """
        SELECT 
            COUNT(DISTINCT scene_type) as scene_variety,
            AVG(detected_faces) as avg_faces,
            COUNT(CASE WHEN lighting_conditions = 'bright' THEN 1 END)::float / COUNT(*) as bright_ratio,
            COUNT(CASE WHEN camera_movement != 'static' THEN 1 END)::float / COUNT(*) as movement_ratio,
            AVG(viral_potential_score) as avg_scene_viral_potential
        FROM scene_analysis sa
        JOIN video_segments vs ON sa.segment_id = vs.id
        WHERE vs.video_id = %s
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [video_id])
        row = await cursor.fetchone()
        
        if row:
            return {
                'scene_variety': float(row[0] or 0),
                'avg_faces_per_scene': float(row[1] or 0),
                'bright_scenes_ratio': float(row[2] or 0),
                'movement_scenes_ratio': float(row[3] or 0),
                'avg_scene_viral_potential': float(row[4] or 0)
            }
        
        return {}
    
    async def _extract_textual_features(self, conn, video_id: str) -> Dict[str, float]:
        """Extract textual features from transcriptions and metadata"""
        query = """
        SELECT 
            COALESCE(jsonb_array_length(aa.keywords_extracted), 0) as keyword_count,
            CASE WHEN aa.transcription_data != '{}'::jsonb THEN 1 ELSE 0 END as has_transcription,
            LENGTH(v.title) as title_length,
            CASE WHEN v.description IS NOT NULL THEN LENGTH(v.description) ELSE 0 END as description_length
        FROM videos v
        LEFT JOIN audio_analysis aa ON v.id = aa.video_id
        WHERE v.id = %s
        LIMIT 1
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [video_id])
        row = await cursor.fetchone()
        
        if row:
            return {
                'keyword_count': float(row[0] or 0),
                'has_transcription': float(row[1] or 0),
                'title_length': float(row[2] or 0),
                'description_length': float(row[3] or 0)
            }
        
        return {}
    
    async def _extract_engagement_features(self, conn, video_id: str) -> Dict[str, float]:
        """Extract engagement-related features"""
        query = """
        SELECT 
            COUNT(*) as total_engagement_events,
            AVG(CASE WHEN metric_type = 'view' THEN value ELSE NULL END) as avg_views,
            AVG(CASE WHEN metric_type = 'like' THEN value ELSE NULL END) as avg_likes,
            AVG(CASE WHEN metric_type = 'share' THEN value ELSE NULL END) as avg_shares,
            AVG(CASE WHEN metric_type = 'comment' THEN value ELSE NULL END) as avg_comments
        FROM engagement_metrics 
        WHERE video_id = %s
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [video_id])
        row = await cursor.fetchone()
        
        if row:
            return {
                'total_engagement_events': float(row[0] or 0),
                'avg_views': float(row[1] or 0),
                'avg_likes': float(row[2] or 0),
                'avg_shares': float(row[3] or 0),
                'avg_comments': float(row[4] or 0)
            }
        
        return {}
    
    async def _extract_temporal_features(self, conn, video_id: str) -> Dict[str, float]:
        """Extract temporal features"""
        query = """
        SELECT 
            EXTRACT(HOUR FROM v.created_at) as hour_of_day,
            EXTRACT(DOW FROM v.created_at) as day_of_week,
            EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - v.created_at))/3600 as hours_since_creation
        FROM videos v
        WHERE v.id = %s
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [video_id])
        row = await cursor.fetchone()
        
        if row:
            return {
                'hour_of_day': float(row[0] or 0),
                'day_of_week': float(row[1] or 0),
                'hours_since_creation': float(row[2] or 0)
            }
        
        return {}
    
    async def _extract_metadata_features(self, conn, video_id: str) -> Dict[str, float]:
        """Extract metadata features"""
        query = """
        SELECT 
            CASE WHEN v.platform = 'youtube' THEN 1 ELSE 0 END as is_youtube,
            CASE WHEN v.platform = 'tiktok' THEN 1 ELSE 0 END as is_tiktok,
            CASE WHEN v.platform = 'instagram' THEN 1 ELSE 0 END as is_instagram,
            COALESCE(cm.safety_score, 0.5) as safety_score,
            CASE WHEN cm.age_rating = 'G' THEN 1 
                 WHEN cm.age_rating = 'PG' THEN 2
                 WHEN cm.age_rating = 'PG-13' THEN 3
                 WHEN cm.age_rating = 'R' THEN 4
                 ELSE 0 END as age_rating_numeric
        FROM videos v
        LEFT JOIN content_moderation cm ON v.id = cm.video_id
        WHERE v.id = %s
        LIMIT 1
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [video_id])
        row = await cursor.fetchone()
        
        if row:
            return {
                'is_youtube': float(row[0] or 0),
                'is_tiktok': float(row[1] or 0),
                'is_instagram': float(row[2] or 0),
                'safety_score': float(row[3] or 0),
                'age_rating_numeric': float(row[4] or 0)
            }
        
        return {}
    
    async def _get_target_label(self, conn, video_id: str, target_column: str) -> Optional[float]:
        """Get target label for supervised learning"""
        
        # Define target label queries for different tasks
        target_queries = {
            'viral_potential': """
                SELECT AVG(viral_potential_score) 
                FROM scene_analysis sa
                JOIN video_segments vs ON sa.segment_id = vs.id
                WHERE vs.video_id = %s
            """,
            'engagement_level': """
                SELECT AVG(value) FROM engagement_metrics 
                WHERE video_id = %s AND metric_type = 'engagement_rate'
            """,
            'safety_score': """
                SELECT safety_score FROM content_moderation 
                WHERE video_id = %s ORDER BY created_at DESC LIMIT 1
            """,
            'quality_score': """
                SELECT AVG(audio_quality_score) FROM audio_analysis 
                WHERE video_id = %s
            """
        }
        
        if target_column in target_queries:
            cursor = await conn.cursor()
            await cursor.execute(target_queries[target_column], [video_id])
            result = await cursor.fetchone()
            return float(result[0]) if result and result[0] is not None else None
        
        return None
    
    def _preprocess_data(
        self, 
        features: np.ndarray, 
        labels: np.ndarray, 
        request: MLExportRequest
    ) -> Tuple[np.ndarray, np.ndarray, Dict]:
        """Preprocess features and labels"""
        
        encoders = {}
        
        # Normalize features if requested
        if request.normalize_features:
            scaler = StandardScaler()
            features = scaler.fit_transform(features)
            encoders['feature_scaler'] = scaler
        
        # Encode labels if requested
        processed_labels = labels
        if request.encode_labels and labels.dtype == 'object':
            label_encoder = LabelEncoder()
            processed_labels = label_encoder.fit_transform(labels)
            encoders['label_encoder'] = label_encoder
        
        return features, processed_labels, encoders
    
    def _split_data(
        self, 
        features: np.ndarray, 
        labels: np.ndarray, 
        metadata: Dict, 
        request: MLExportRequest
    ) -> Dict[str, Dict[str, np.ndarray]]:
        """Split data according to strategy"""
        
        if request.split_strategy == DataSplitStrategy.NO_SPLIT:
            return {
                'full': {
                    'features': features,
                    'labels': labels,
                    'metadata': metadata['samples_metadata']
                }
            }
        
        # Calculate split sizes
        n_samples = len(features)
        if request.split_strategy == DataSplitStrategy.RANDOM:
            # Random split
            X_temp, X_test, y_temp, y_test, meta_temp, meta_test = train_test_split(
                features, labels, metadata['samples_metadata'],
                test_size=request.test_ratio, random_state=request.random_seed
            )
            
            val_size = request.val_ratio / (request.train_ratio + request.val_ratio)
            X_train, X_val, y_train, y_val, meta_train, meta_val = train_test_split(
                X_temp, y_temp, meta_temp,
                test_size=val_size, random_state=request.random_seed
            )
            
        elif request.split_strategy == DataSplitStrategy.TEMPORAL:
            # Split based on time
            sorted_indices = sorted(range(len(metadata['samples_metadata'])), 
                                  key=lambda i: metadata['samples_metadata'][i]['created_at'])
            
            train_end = int(len(sorted_indices) * request.train_ratio)
            val_end = int(len(sorted_indices) * (request.train_ratio + request.val_ratio))
            
            train_idx = sorted_indices[:train_end]
            val_idx = sorted_indices[train_end:val_end]
            test_idx = sorted_indices[val_end:]
            
            X_train, y_train = features[train_idx], labels[train_idx]
            X_val, y_val = features[val_idx], labels[val_idx]
            X_test, y_test = features[test_idx], labels[test_idx]
            
            meta_train = [metadata['samples_metadata'][i] for i in train_idx]
            meta_val = [metadata['samples_metadata'][i] for i in val_idx]
            meta_test = [metadata['samples_metadata'][i] for i in test_idx]
            
        elif request.split_strategy == DataSplitStrategy.STRATIFIED:
            # Stratified split
            X_temp, X_test, y_temp, y_test, meta_temp, meta_test = train_test_split(
                features, labels, metadata['samples_metadata'],
                test_size=request.test_ratio, stratify=labels, random_state=request.random_seed
            )
            
            val_size = request.val_ratio / (request.train_ratio + request.val_ratio)
            X_train, X_val, y_train, y_val, meta_train, meta_val = train_test_split(
                X_temp, y_temp, meta_temp,
                test_size=val_size, stratify=y_temp, random_state=request.random_seed
            )
        
        return {
            'train': {'features': X_train, 'labels': y_train, 'metadata': meta_train},
            'val': {'features': X_val, 'labels': y_val, 'metadata': meta_val},
            'test': {'features': X_test, 'labels': y_test, 'metadata': meta_test}
        }
    
    async def _export_ml_data(
        self, 
        data_splits: Dict, 
        encoders: Dict, 
        request: MLExportRequest
    ) -> Dict[str, str]:
        """Export ML data in requested format"""
        
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        base_filename = f"{request.export_id}_{timestamp}"
        
        export_paths = {}
        
        if request.export_format == MLExportFormat.NUMPY:
            export_paths = await self._export_numpy(data_splits, encoders, base_filename)
        elif request.export_format == MLExportFormat.HDF5:
            export_paths = await self._export_hdf5(data_splits, encoders, base_filename)
        elif request.export_format == MLExportFormat.PARQUET:
            export_paths = await self._export_parquet_ml(data_splits, encoders, base_filename)
        elif request.export_format == MLExportFormat.PICKLE:
            export_paths = await self._export_pickle(data_splits, encoders, base_filename)
        elif request.export_format == MLExportFormat.PYTORCH_DATASET:
            export_paths = await self._export_pytorch(data_splits, encoders, base_filename)
        elif request.export_format == MLExportFormat.CSV_FEATURES:
            export_paths = await self._export_csv_ml(data_splits, encoders, base_filename)
        else:
            raise ValueError(f"Unsupported ML export format: {request.export_format}")
        
        return export_paths
    
    async def _export_numpy(self, data_splits: Dict, encoders: Dict, base_filename: str) -> Dict[str, str]:
        """Export as NumPy arrays"""
        paths = {}
        
        for split_name, split_data in data_splits.items():
            split_dir = self.export_path / f"{base_filename}_{split_name}"
            split_dir.mkdir(exist_ok=True)
            
            # Save features and labels
            features_path = split_dir / "features.npy"
            labels_path = split_dir / "labels.npy"
            
            np.save(features_path, split_data['features'])
            np.save(labels_path, split_data['labels'])
            
            paths[f"{split_name}_features"] = str(features_path)
            paths[f"{split_name}_labels"] = str(labels_path)
            
            # Save metadata
            metadata_path = split_dir / "metadata.json"
            with open(metadata_path, 'w') as f:
                json.dump(split_data['metadata'], f, indent=2, default=str)
            paths[f"{split_name}_metadata"] = str(metadata_path)
        
        # Save encoders
        if encoders:
            encoders_path = self.export_path / f"{base_filename}_encoders.pkl"
            joblib.dump(encoders, encoders_path)
            paths['encoders'] = str(encoders_path)
        
        return paths
    
    async def _export_hdf5(self, data_splits: Dict, encoders: Dict, base_filename: str) -> Dict[str, str]:
        """Export as HDF5 format"""
        hdf5_path = self.export_path / f"{base_filename}.h5"
        
        with h5py.File(hdf5_path, 'w') as f:
            for split_name, split_data in data_splits.items():
                split_group = f.create_group(split_name)
                split_group.create_dataset('features', data=split_data['features'])
                split_group.create_dataset('labels', data=split_data['labels'])
                
                # Store metadata as JSON string
                metadata_str = json.dumps(split_data['metadata'], default=str)
                split_group.attrs['metadata'] = metadata_str
            
            # Store encoders info
            if encoders:
                encoders_group = f.create_group('encoders')
                for name, encoder in encoders.items():
                    # Store encoder parameters as attributes
                    if hasattr(encoder, 'get_params'):
                        params = encoder.get_params()
                        for param_name, param_value in params.items():
                            if isinstance(param_value, (int, float, str, bool)):
                                encoders_group.attrs[f"{name}_{param_name}"] = param_value
        
        return {'hdf5_file': str(hdf5_path)}
    
    async def _export_pickle(self, data_splits: Dict, encoders: Dict, base_filename: str) -> Dict[str, str]:
        """Export as Pickle format"""
        pickle_path = self.export_path / f"{base_filename}.pkl"
        
        export_data = {
            'data_splits': data_splits,
            'encoders': encoders,
            'export_timestamp': datetime.utcnow()
        }
        
        with open(pickle_path, 'wb') as f:
            pickle.dump(export_data, f)
        
        return {'pickle_file': str(pickle_path)}
    
    async def _export_pytorch(self, data_splits: Dict, encoders: Dict, base_filename: str) -> Dict[str, str]:
        """Export as PyTorch dataset format"""
        pytorch_dir = self.export_path / f"{base_filename}_pytorch"
        pytorch_dir.mkdir(exist_ok=True)
        
        paths = {}
        
        for split_name, split_data in data_splits.items():
            # Convert to torch tensors
            features_tensor = torch.tensor(split_data['features'], dtype=torch.float32)
            labels_tensor = torch.tensor(split_data['labels'], dtype=torch.long)
            
            # Save as torch files
            features_path = pytorch_dir / f"{split_name}_features.pt"
            labels_path = pytorch_dir / f"{split_name}_labels.pt"
            
            torch.save(features_tensor, features_path)
            torch.save(labels_tensor, labels_path)
            
            paths[f"{split_name}_features"] = str(features_path)  
            paths[f"{split_name}_labels"] = str(labels_path)
        
        # Save encoders
        if encoders:
            encoders_path = pytorch_dir / "encoders.pkl"
            joblib.dump(encoders, encoders_path)
            paths['encoders'] = str(encoders_path)
        
        return paths
    
    async def _export_parquet_ml(self, data_splits: Dict, encoders: Dict, base_filename: str) -> Dict[str, str]:
        """Export as Parquet format for ML"""
        paths = {}
        
        for split_name, split_data in data_splits.items():
            # Create DataFrame
            features_df = pd.DataFrame(split_data['features'])
            features_df['label'] = split_data['labels']
            
            # Add metadata columns
            for i, meta in enumerate(split_data['metadata']):
                for key, value in meta.items():
                    if i == 0:  # Initialize column
                        features_df[f"meta_{key}"] = None
                    features_df.loc[i, f"meta_{key}"] = value
            
            # Save as Parquet
            parquet_path = self.export_path / f"{base_filename}_{split_name}.parquet"
            features_df.to_parquet(parquet_path, index=False)
            paths[f"{split_name}_parquet"] = str(parquet_path)
        
        return paths
    
    async def _export_csv_ml(self, data_splits: Dict, encoders: Dict, base_filename: str) -> Dict[str, str]:
        """Export as CSV format for ML"""
        paths = {}
        
        for split_name, split_data in data_splits.items():
            # Create DataFrame  
            features_df = pd.DataFrame(split_data['features'])
            features_df['label'] = split_data['labels']
            
            # Save as CSV
            csv_path = self.export_path / f"{base_filename}_{split_name}.csv"
            features_df.to_csv(csv_path, index=False)
            paths[f"{split_name}_csv"] = str(csv_path)
        
        return paths
    
    def _parse_resolution(self, resolution_str: Optional[str]) -> Optional[int]:
        """Parse resolution string to pixel count"""
        if not resolution_str:
            return None
        
        try:
            if 'x' in resolution_str:
                width, height = resolution_str.split('x')
                return int(width) * int(height)
            elif 'p' in resolution_str:
                # e.g., "1080p"
                return int(resolution_str.replace('p', '')) * 16 / 9 * int(resolution_str.replace('p', ''))
        except:
            return None
        
        return None
    
    def _validate_ml_request(self, request: MLExportRequest):
        """Validate ML export request"""
        if not request.export_id:
            raise ValueError("Export ID is required")
        
        if not request.feature_types:
            raise ValueError("At least one feature type must be specified")
        
        if not request.target_column:
            raise ValueError("Target column is required for supervised learning")
        
        if not (0 < request.train_ratio < 1):
            raise ValueError("Train ratio must be between 0 and 1")
        
        if request.train_ratio + request.val_ratio + request.test_ratio != 1.0:
            raise ValueError("Train, validation, and test ratios must sum to 1.0")
    
    async def get_ml_export_status(self, export_id: str) -> Optional[Dict[str, Any]]:
        """Get ML export status and metadata"""
        metadata_str = await self.redis_cache.get(f"ml_export_metadata:{export_id}")
        if metadata_str:
            return json.loads(metadata_str)
        return None
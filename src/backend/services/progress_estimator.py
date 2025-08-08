"""
Progress Estimator Service
=========================

Intelligent time estimation for video processing stages using historical data
"""

import os
import logging
import asyncio
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import numpy as np
from scipy import stats

from backend.database.connection import get_db_connection

logger = logging.getLogger(__name__)


@dataclass
class VideoCharacteristics:
    """Video characteristics for estimation"""
    duration_seconds: float
    file_size_bytes: int
    resolution: Optional[str] = None
    codec: Optional[str] = None
    fps: Optional[float] = None
    bitrate: Optional[int] = None


@dataclass
class StageEstimate:
    """Estimation result for a processing stage"""
    stage_name: str
    estimated_seconds: float
    confidence: float  # 0-1
    min_seconds: float
    max_seconds: float
    based_on_samples: int


@dataclass
class ProcessingEstimate:
    """Complete processing time estimate"""
    total_seconds: float
    confidence: float
    stages: List[StageEstimate]
    estimated_completion: datetime
    factors: Dict[str, float]  # Factors affecting the estimate


class ProgressEstimator:
    """
    Intelligent progress estimation using historical data and ML techniques
    """
    
    def __init__(self):
        self.cache_duration = timedelta(minutes=5)
        self.estimation_cache: Dict[str, Tuple[datetime, ProcessingEstimate]] = {}
        self.confidence_threshold = 0.7
        self.min_samples_for_ml = 10
        
    async def estimate_total_processing_time(
        self,
        video: VideoCharacteristics,
        target_platform: Optional[str] = None,
        processing_options: Optional[Dict[str, Any]] = None
    ) -> ProcessingEstimate:
        """
        Estimate total processing time for a video
        """
        cache_key = f"{video.duration_seconds}_{video.file_size_bytes}_{target_platform}"
        
        # Check cache
        if cache_key in self.estimation_cache:
            cached_time, cached_estimate = self.estimation_cache[cache_key]
            if datetime.now() - cached_time < self.cache_duration:
                return cached_estimate
        
        try:
            async with get_db_connection() as conn:
                # Get all stages
                stages = await conn.fetch(
                    """
                    SELECT stage_name, stage_order, base_duration_seconds,
                           duration_per_minute_video, duration_per_gb_size
                    FROM processing_stages_config
                    ORDER BY stage_order
                    """
                )
                
                stage_estimates = []
                total_seconds = 0.0
                total_confidence = 0.0
                
                for stage in stages:
                    estimate = await self._estimate_stage_duration(
                        conn,
                        stage['stage_name'],
                        video,
                        target_platform,
                        processing_options
                    )
                    
                    stage_estimates.append(estimate)
                    total_seconds += estimate.estimated_seconds
                    total_confidence += estimate.confidence
                
                # Calculate overall confidence
                overall_confidence = total_confidence / len(stages) if stages else 0.0
                
                # Apply complexity factors
                factors = self._calculate_complexity_factors(video, processing_options)
                adjusted_total = total_seconds * factors['total_multiplier']
                
                estimate = ProcessingEstimate(
                    total_seconds=adjusted_total,
                    confidence=overall_confidence,
                    stages=stage_estimates,
                    estimated_completion=datetime.now() + timedelta(seconds=adjusted_total),
                    factors=factors
                )
                
                # Cache the result
                self.estimation_cache[cache_key] = (datetime.now(), estimate)
                
                return estimate
                
        except Exception as e:
            logger.error(f"Failed to estimate processing time: {e}")
            # Return fallback estimate
            return self._get_fallback_estimate(video)
    
    async def _estimate_stage_duration(
        self,
        conn,
        stage_name: str,
        video: VideoCharacteristics,
        target_platform: Optional[str],
        processing_options: Optional[Dict[str, Any]]
    ) -> StageEstimate:
        """
        Estimate duration for a specific stage
        """
        # Get historical data
        historical_data = await conn.fetch(
            """
            SELECT actual_duration_seconds, video_duration_seconds, 
                   video_file_size_bytes, processing_params
            FROM processing_stage_metrics
            WHERE stage_name = $1
                AND success = true
                AND recorded_at > CURRENT_TIMESTAMP - INTERVAL '90 days'
                AND video_duration_seconds BETWEEN $2 * 0.5 AND $2 * 2.0
            ORDER BY recorded_at DESC
            LIMIT 100
            """,
            stage_name,
            video.duration_seconds
        )
        
        if len(historical_data) >= self.min_samples_for_ml:
            # Use ML-based estimation
            return self._ml_estimate_stage(
                stage_name,
                video,
                historical_data,
                target_platform
            )
        else:
            # Use formula-based estimation
            return await self._formula_estimate_stage(
                conn,
                stage_name,
                video,
                historical_data
            )
    
    def _ml_estimate_stage(
        self,
        stage_name: str,
        video: VideoCharacteristics,
        historical_data: List[Dict],
        target_platform: Optional[str]
    ) -> StageEstimate:
        """
        Machine learning based estimation using historical data
        """
        # Extract features and targets
        features = []
        targets = []
        
        for record in historical_data:
            features.append([
                record['video_duration_seconds'],
                record['video_file_size_bytes'] / 1073741824.0,  # Convert to GB
                1.0 if target_platform and record.get('processing_params', {}).get('platform') == target_platform else 0.0
            ])
            targets.append(record['actual_duration_seconds'])
        
        features_array = np.array(features)
        targets_array = np.array(targets)
        
        # Simple linear regression with regularization
        # In production, you might use sklearn or more sophisticated models
        X = np.column_stack([np.ones(len(features)), features_array])
        
        # Calculate coefficients using least squares
        coeffs = np.linalg.lstsq(X, targets_array, rcond=None)[0]
        
        # Predict for current video
        current_features = np.array([
            1.0,  # Intercept
            video.duration_seconds,
            video.file_size_bytes / 1073741824.0,
            1.0 if target_platform else 0.0
        ])
        
        predicted = np.dot(coeffs, current_features)
        
        # Calculate confidence intervals
        residuals = targets_array - np.dot(X, coeffs)
        std_error = np.std(residuals)
        
        # 95% confidence interval
        confidence_multiplier = 1.96
        min_estimate = max(0, predicted - confidence_multiplier * std_error)
        max_estimate = predicted + confidence_multiplier * std_error
        
        # Calculate confidence based on R-squared
        ss_res = np.sum(residuals ** 2)
        ss_tot = np.sum((targets_array - np.mean(targets_array)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        return StageEstimate(
            stage_name=stage_name,
            estimated_seconds=max(1.0, predicted),  # At least 1 second
            confidence=max(0.0, min(1.0, r_squared)),
            min_seconds=max(1.0, min_estimate),
            max_seconds=max_estimate,
            based_on_samples=len(historical_data)
        )
    
    async def _formula_estimate_stage(
        self,
        conn,
        stage_name: str,
        video: VideoCharacteristics,
        historical_data: List[Dict]
    ) -> StageEstimate:
        """
        Formula-based estimation with historical adjustment
        """
        # Get stage configuration
        config = await conn.fetchrow(
            """
            SELECT base_duration_seconds, duration_per_minute_video, 
                   duration_per_gb_size
            FROM processing_stages_config
            WHERE stage_name = $1
            """,
            stage_name
        )
        
        if not config:
            # Default values if config not found
            base_duration = 10.0
            per_minute = 5.0
            per_gb = 2.0
        else:
            base_duration = config['base_duration_seconds']
            per_minute = config['duration_per_minute_video']
            per_gb = config['duration_per_gb_size']
        
        # Calculate base estimate
        estimated = base_duration
        estimated += (video.duration_seconds / 60.0) * per_minute
        estimated += (video.file_size_bytes / 1073741824.0) * per_gb
        
        # Adjust based on historical data if available
        if historical_data:
            actual_durations = [r['actual_duration_seconds'] for r in historical_data]
            historical_avg = np.mean(actual_durations)
            historical_std = np.std(actual_durations)
            
            # Blend formula estimate with historical average
            blend_weight = min(0.7, len(historical_data) / 20.0)
            estimated = estimated * (1 - blend_weight) + historical_avg * blend_weight
            
            confidence = min(1.0, len(historical_data) / 50.0)
            min_estimate = max(1.0, estimated - 2 * historical_std)
            max_estimate = estimated + 2 * historical_std
        else:
            confidence = 0.3  # Low confidence without historical data
            min_estimate = estimated * 0.5
            max_estimate = estimated * 2.0
        
        return StageEstimate(
            stage_name=stage_name,
            estimated_seconds=max(1.0, estimated),
            confidence=confidence,
            min_seconds=min_estimate,
            max_seconds=max_estimate,
            based_on_samples=len(historical_data)
        )
    
    def _calculate_complexity_factors(
        self,
        video: VideoCharacteristics,
        processing_options: Optional[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Calculate complexity factors that affect processing time
        """
        factors = {
            'resolution_factor': 1.0,
            'codec_factor': 1.0,
            'options_factor': 1.0,
            'length_factor': 1.0,
            'total_multiplier': 1.0
        }
        
        # Resolution factor
        if video.resolution:
            resolution_multipliers = {
                '360p': 0.5,
                '480p': 0.7,
                '720p': 1.0,
                '1080p': 1.5,
                '1440p': 2.0,
                '4K': 3.0,
                '8K': 6.0
            }
            factors['resolution_factor'] = resolution_multipliers.get(video.resolution, 1.0)
        
        # Codec factor
        if video.codec:
            codec_multipliers = {
                'h264': 1.0,
                'h265': 1.3,
                'hevc': 1.3,
                'vp9': 1.2,
                'av1': 1.5,
                'prores': 0.8
            }
            factors['codec_factor'] = codec_multipliers.get(video.codec.lower(), 1.0)
        
        # Processing options factor
        if processing_options:
            if processing_options.get('quality', 'standard') == 'high':
                factors['options_factor'] *= 1.5
            if processing_options.get('ai_enhancement', False):
                factors['options_factor'] *= 1.3
            if processing_options.get('multiple_formats', False):
                factors['options_factor'] *= 1.2
        
        # Length factor (longer videos have economies of scale)
        if video.duration_seconds > 600:  # > 10 minutes
            factors['length_factor'] = 0.9
        elif video.duration_seconds > 1800:  # > 30 minutes
            factors['length_factor'] = 0.85
        
        # Calculate total multiplier
        factors['total_multiplier'] = (
            factors['resolution_factor'] *
            factors['codec_factor'] *
            factors['options_factor'] *
            factors['length_factor']
        )
        
        return factors
    
    def _get_fallback_estimate(self, video: VideoCharacteristics) -> ProcessingEstimate:
        """
        Fallback estimation when database is unavailable
        """
        # Simple heuristic: 10 seconds base + 5 seconds per minute of video
        total_seconds = 10.0 + (video.duration_seconds / 60.0) * 5.0
        
        # Add file size factor
        total_seconds += (video.file_size_bytes / 1073741824.0) * 2.0
        
        stages = [
            StageEstimate('upload', total_seconds * 0.15, 0.3, total_seconds * 0.1, total_seconds * 0.2, 0),
            StageEstimate('analyze', total_seconds * 0.25, 0.3, total_seconds * 0.2, total_seconds * 0.3, 0),
            StageEstimate('generate', total_seconds * 0.40, 0.3, total_seconds * 0.3, total_seconds * 0.5, 0),
            StageEstimate('export', total_seconds * 0.20, 0.3, total_seconds * 0.15, total_seconds * 0.25, 0)
        ]
        
        return ProcessingEstimate(
            total_seconds=total_seconds,
            confidence=0.3,
            stages=stages,
            estimated_completion=datetime.now() + timedelta(seconds=total_seconds),
            factors={'total_multiplier': 1.0}
        )
    
    async def update_estimate_accuracy(
        self,
        stage_name: str,
        video: VideoCharacteristics,
        actual_duration: float,
        success: bool = True
    ):
        """
        Record actual duration to improve future estimates
        """
        try:
            async with get_db_connection() as conn:
                await conn.execute(
                    """
                    INSERT INTO processing_stage_metrics
                    (stage_name, video_duration_seconds, video_file_size_bytes,
                     video_resolution, video_codec, actual_duration_seconds, success)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    """,
                    stage_name,
                    video.duration_seconds,
                    video.file_size_bytes,
                    video.resolution,
                    video.codec,
                    actual_duration,
                    success
                )
                
                logger.info(f"Recorded actual duration for {stage_name}: {actual_duration}s")
                
        except Exception as e:
            logger.error(f"Failed to update estimate accuracy: {e}")


# Global estimator instance
_estimator: Optional[ProgressEstimator] = None


def get_progress_estimator() -> ProgressEstimator:
    """Get the global progress estimator instance"""
    global _estimator
    if _estimator is None:
        _estimator = ProgressEstimator()
    return _estimator
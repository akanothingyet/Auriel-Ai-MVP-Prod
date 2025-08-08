"""Secure Intelligent Clip Selection System with Authentication and Authorization.

This module enhances the clip selector with security measures including authentication,
input validation, rate limiting, and resource protection.
"""

import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime
import json
import asyncio
from functools import wraps

from .clip_selector import IntelligentClipSelector, ClipSelectionResult, ClipCandidate
from backend.python.core.security.input_validator import InputValidator
from backend.python.core.security.secure_file_handler import SecureFileHandler
from backend.python.core.security.rate_limiter import RateLimiter
from backend.python.core.security.session_manager import SessionManager
from ....core.filesystem.paths import SafePath
from backend.python.core.logging.logger import get_logger
from ....api.auth import require_auth, require_role, AuthorizationError


class MLRateLimiter:
    """ML-specific rate limiter for resource-intensive operations."""
    
    def __init__(self, max_requests: int = 10, window_seconds: int = 300):
        """Initialize ML rate limiter with lower limits than general API."""
        self.rate_limiter = RateLimiter(max_calls=max_requests, time_window=window_seconds)
        self.gpu_operations = {}  # Track GPU usage per user
        self.max_concurrent_gpu = 2  # Max concurrent GPU operations per user
        
    def check_ml_limit(self, user_id: str, operation_type: str = 'inference') -> bool:
        """Check if user can perform ML operation."""
        # Check general rate limit
        if not self.rate_limiter.check_limit(f"{user_id}:{operation_type}"):
            return False
            
        # Check concurrent GPU operations
        user_gpu_ops = self.gpu_operations.get(user_id, [])
        active_ops = [op for op in user_gpu_ops if op['active']]
        
        if len(active_ops) >= self.max_concurrent_gpu:
            return False
            
        return True
        
    def start_gpu_operation(self, user_id: str, operation_id: str):
        """Track start of GPU operation."""
        if user_id not in self.gpu_operations:
            self.gpu_operations[user_id] = []
            
        self.gpu_operations[user_id].append({
            'id': operation_id,
            'start_time': datetime.now(),
            'active': True
        })
        
    def end_gpu_operation(self, user_id: str, operation_id: str):
        """Mark GPU operation as complete."""
        if user_id in self.gpu_operations:
            for op in self.gpu_operations[user_id]:
                if op['id'] == operation_id:
                    op['active'] = False
                    break


class ResourceLimiter:
    """Resource limiter for ML operations."""
    
    def __init__(self):
        self.max_video_duration = 3600.0  # 1 hour max
        self.max_clips_per_request = 20
        self.max_feature_size = 1000000  # 1M features max
        self.operation_timeout = 300  # 5 minutes timeout
        
    def check_video_duration(self, duration: float) -> bool:
        """Check if video duration is within limits."""
        return 0 < duration <= self.max_video_duration
        
    def check_clip_count(self, count: int) -> bool:
        """Check if requested clip count is within limits."""
        return 0 < count <= self.max_clips_per_request
        
    def check_feature_size(self, features: Dict[str, np.ndarray]) -> bool:
        """Check if feature arrays are within size limits."""
        total_size = sum(arr.size for arr in features.values())
        return total_size <= self.max_feature_size


def require_ml_access(f):
    """Decorator to require ML access permissions."""
    @wraps(f)
    async def wrapper(*args, **kwargs):
        # Extract user from kwargs (injected by auth middleware)
        user = kwargs.get('current_user')
        if not user:
            raise AuthorizationError("Authentication required")
            
        # Check for ML access role
        if 'ml_access' not in user.get('roles', []) and 'admin' not in user.get('roles', []):
            raise AuthorizationError("ML access role required")
            
        return await f(*args, **kwargs)
    return wrapper


class SecureIntelligentClipSelector(IntelligentClipSelector):
    """Secure version of the intelligent clip selector with authentication and protection."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        # Security components
        self.input_validator = InputValidator()
        self.secure_file_handler = SecureFileHandler()
        self.safe_path = SafePath()
        self.ml_rate_limiter = MLRateLimiter()
        self.resource_limiter = ResourceLimiter()
        self.session_manager = SessionManager()
        self.logger = get_logger(__name__)
        
        # Audit logger for security events
        self.audit_logger = get_logger('security.ml_operations')
        
    async def select_clips_secure(self, 
                                video_path: str,
                                video_features: Dict[str, np.ndarray],
                                timestamps: np.ndarray,
                                target_platform: Optional[str] = None,
                                target_duration: Optional[float] = None,
                                selection_criteria: Optional[Dict[str, float]] = None,
                                current_user: Optional[Dict[str, Any]] = None) -> ClipSelectionResult:
        """Secure version of clip selection with authentication and validation.
        
        Args:
            video_path: Path to the video file
            video_features: Extracted video features
            timestamps: Array of timestamps
            target_platform: Optional target platform
            target_duration: Optional target clip duration
            selection_criteria: Optional weights for different criteria
            current_user: Authenticated user information
            
        Returns:
            ClipSelectionResult with selected clips and analysis
        """
        # Require authentication
        if not current_user:
            raise AuthorizationError("Authentication required for clip selection")
            
        user_id = current_user.get('user_id')
        operation_id = f"clip_selection_{user_id}_{datetime.now().timestamp()}"
        
        try:
            # Check ML rate limit
            if not self.ml_rate_limiter.check_ml_limit(user_id, 'clip_selection'):
                self.audit_logger.warning(f"Rate limit exceeded for user {user_id}")
                raise ValueError("ML operation rate limit exceeded. Please try again later.")
                
            # Validate and sanitize inputs
            video_path = await self._validate_video_path(video_path, user_id)
            await self._validate_features(video_features)
            await self._validate_timestamps(timestamps)
            
            if target_platform:
                target_platform = await self._validate_platform(target_platform)
                
            if target_duration:
                target_duration = await self._validate_duration(target_duration)
                
            if selection_criteria:
                selection_criteria = await self._validate_criteria(selection_criteria)
                
            # Check resource limits
            video_duration = float(timestamps[-1] - timestamps[0])
            if not self.resource_limiter.check_video_duration(video_duration):
                raise ValueError(f"Video duration {video_duration}s exceeds maximum allowed")
                
            # Start GPU operation tracking
            self.ml_rate_limiter.start_gpu_operation(user_id, operation_id)
            
            # Log operation start
            self.audit_logger.info(
                f"Clip selection started - User: {user_id}, Video: {video_path}, "
                f"Platform: {target_platform}, Duration: {video_duration}s"
            )
            
            # Run clip selection with timeout
            result = await asyncio.wait_for(
                self._run_selection_async(
                    video_path, video_features, timestamps,
                    target_platform, target_duration, selection_criteria
                ),
                timeout=self.resource_limiter.operation_timeout
            )
            
            # Sanitize result before returning
            result = await self._sanitize_result(result, user_id)
            
            # Log successful completion
            self.audit_logger.info(
                f"Clip selection completed - User: {user_id}, "
                f"Clips selected: {len(result.selected_clips)}, "
                f"Confidence: {result.confidence_score:.2f}"
            )
            
            return result
            
        except asyncio.TimeoutError:
            self.audit_logger.error(f"Clip selection timeout for user {user_id}")
            raise ValueError("Operation timed out. Please try with a shorter video.")
            
        except Exception as e:
            self.audit_logger.error(f"Clip selection error for user {user_id}: {str(e)}")
            raise
            
        finally:
            # End GPU operation tracking
            self.ml_rate_limiter.end_gpu_operation(user_id, operation_id)
            
    async def _validate_video_path(self, video_path: str, user_id: str) -> str:
        """Validate and sanitize video path."""
        # Validate path format
        if not self.input_validator.validate_file_path(video_path):
            raise ValueError("Invalid video path format")
            
        # Use SafePath to prevent directory traversal
        try:
            safe_path = self.safe_path.validate(video_path)
        except Exception as e:
            self.audit_logger.warning(f"Path validation failed for user {user_id}: {video_path}")
            raise ValueError("Invalid video path")
            
        # Check if user has access to this path
        if not await self._check_user_path_access(user_id, safe_path):
            raise AuthorizationError("Access denied to video path")
            
        return safe_path
        
    async def _check_user_path_access(self, user_id: str, path: str) -> bool:
        """Check if user has access to the given path."""
        # In production, this would check against user's allowed directories
        # For now, ensure path is within expected directories
        allowed_prefixes = [
            '/uploads/',
            '/processing/',
            f'/users/{user_id}/'
        ]
        
        return any(path.startswith(prefix) for prefix in allowed_prefixes)
        
    async def _validate_features(self, features: Dict[str, np.ndarray]):
        """Validate feature arrays."""
        if not isinstance(features, dict):
            raise ValueError("Features must be a dictionary")
            
        # Check feature size limits
        if not self.resource_limiter.check_feature_size(features):
            raise ValueError("Feature arrays exceed size limits")
            
        # Validate each feature array
        for key, array in features.items():
            if not isinstance(array, np.ndarray):
                raise ValueError(f"Feature '{key}' must be a numpy array")
                
            # Check for NaN or infinite values
            if np.any(np.isnan(array)) or np.any(np.isinf(array)):
                raise ValueError(f"Feature '{key}' contains invalid values")
                
            # Clip extreme values to prevent overflow
            features[key] = np.clip(array, -1e6, 1e6)
            
    async def _validate_timestamps(self, timestamps: np.ndarray):
        """Validate timestamp array."""
        if not isinstance(timestamps, np.ndarray):
            raise ValueError("Timestamps must be a numpy array")
            
        if len(timestamps) < 2:
            raise ValueError("Insufficient timestamps")
            
        # Check if timestamps are monotonically increasing
        if not np.all(np.diff(timestamps) >= 0):
            raise ValueError("Timestamps must be monotonically increasing")
            
        # Check for reasonable values
        if np.any(timestamps < 0) or np.any(timestamps > 86400):  # 24 hours max
            raise ValueError("Timestamps contain unreasonable values")
            
    async def _validate_platform(self, platform: str) -> str:
        """Validate and sanitize platform parameter."""
        allowed_platforms = [
            'tiktok', 'youtube_shorts', 'instagram_reels', 
            'youtube', 'twitter', 'general'
        ]
        
        platform = platform.lower().strip()
        
        if platform not in allowed_platforms:
            raise ValueError(f"Invalid platform: {platform}")
            
        return platform
        
    async def _validate_duration(self, duration: float) -> float:
        """Validate target duration."""
        if not isinstance(duration, (int, float)):
            raise ValueError("Duration must be a number")
            
        if duration <= 0 or duration > 300:  # 5 minutes max
            raise ValueError("Duration must be between 0 and 300 seconds")
            
        return float(duration)
        
    async def _validate_criteria(self, criteria: Dict[str, float]) -> Dict[str, float]:
        """Validate selection criteria."""
        if not isinstance(criteria, dict):
            raise ValueError("Selection criteria must be a dictionary")
            
        allowed_keys = [
            'hook_strength', 'emotion_intensity', 'story_coherence',
            'pattern_match', 'viral_potential'
        ]
        
        validated = {}
        total_weight = 0.0
        
        for key, weight in criteria.items():
            if key not in allowed_keys:
                continue  # Skip unknown criteria
                
            if not isinstance(weight, (int, float)):
                raise ValueError(f"Weight for '{key}' must be a number")
                
            if weight < 0 or weight > 1:
                raise ValueError(f"Weight for '{key}' must be between 0 and 1")
                
            validated[key] = float(weight)
            total_weight += float(weight)
            
        # Normalize weights to sum to 1
        if total_weight > 0:
            for key in validated:
                validated[key] /= total_weight
                
        return validated
        
    async def _run_selection_async(self, video_path: str,
                                 video_features: Dict[str, np.ndarray],
                                 timestamps: np.ndarray,
                                 target_platform: Optional[str],
                                 target_duration: Optional[float],
                                 selection_criteria: Optional[Dict[str, float]]) -> ClipSelectionResult:
        """Run clip selection asynchronously."""
        # Run in executor to avoid blocking
        loop = asyncio.get_event_loop()
        
        result = await loop.run_in_executor(
            None,
            self.select_clips,
            video_path,
            video_features,
            timestamps,
            target_platform,
            target_duration,
            selection_criteria
        )
        
        return result
        
    async def _sanitize_result(self, result: ClipSelectionResult, user_id: str) -> ClipSelectionResult:
        """Sanitize result to remove sensitive information."""
        # Remove any internal paths or sensitive metadata
        for clip in result.selected_clips:
            # Sanitize metadata
            if 'internal_path' in clip.metadata:
                del clip.metadata['internal_path']
                
            # Add user context
            clip.metadata['processed_for_user'] = user_id
            clip.metadata['processed_at'] = datetime.now().isoformat()
            
        # Sanitize cross-content insights
        if 'model_paths' in result.cross_content_insights:
            del result.cross_content_insights['model_paths']
            
        return result
        
    async def export_selection_data_secure(self, 
                                         result: ClipSelectionResult,
                                         output_path: str,
                                         current_user: Dict[str, Any]):
        """Secure version of export with path validation and permissions."""
        user_id = current_user.get('user_id')
        
        # Validate output path
        output_path = await self._validate_output_path(output_path, user_id)
        
        # Check write permissions
        if not await self._check_write_permission(user_id, output_path):
            raise AuthorizationError("No write permission for output path")
            
        # Sanitize data before export
        export_data = await self._prepare_export_data(result, user_id)
        
        # Use secure file handler for writing
        await self.secure_file_handler.write_json(output_path, export_data)
        
        # Log export
        self.audit_logger.info(
            f"Selection data exported - User: {user_id}, Path: {output_path}, "
            f"Clips: {len(result.selected_clips)}"
        )
        
    async def _validate_output_path(self, output_path: str, user_id: str) -> str:
        """Validate output path for export."""
        # Validate path format
        if not self.input_validator.validate_file_path(output_path):
            raise ValueError("Invalid output path format")
            
        # Ensure .json extension
        if not output_path.endswith('.json'):
            raise ValueError("Output must be a JSON file")
            
        # Use SafePath validation
        try:
            safe_path = self.safe_path.validate(output_path)
        except Exception:
            raise ValueError("Invalid output path")
            
        # Ensure path is in user's output directory
        user_output_dir = f'/outputs/{user_id}/'
        if not safe_path.startswith(user_output_dir):
            # Try to place in user's directory
            import os
            safe_path = os.path.join(user_output_dir, os.path.basename(safe_path))
            
        return safe_path
        
    async def _check_write_permission(self, user_id: str, path: str) -> bool:
        """Check if user has write permission to path."""
        # Check if path is in user's allowed output directories
        allowed_dirs = [
            f'/outputs/{user_id}/',
            f'/exports/{user_id}/',
            '/tmp/exports/'  # Temporary exports
        ]
        
        return any(path.startswith(dir) for dir in allowed_dirs)
        
    async def _prepare_export_data(self, result: ClipSelectionResult, user_id: str) -> Dict[str, Any]:
        """Prepare sanitized export data."""
        export_data = {
            'processing_time': result.processing_time,
            'confidence_score': result.confidence_score,
            'analysis_summary': result.analysis_summary,
            'selected_clips': [],
            'export_metadata': {
                'exported_by': user_id,
                'export_time': datetime.now().isoformat(),
                'version': '1.0'
            }
        }
        
        # Sanitize clip data
        for clip in result.selected_clips:
            clip_data = {
                'start_time': clip.start_time,
                'end_time': clip.end_time,
                'duration': clip.duration,
                'overall_score': clip.overall_score,
                'confidence': clip.confidence,
                'engagement_predictions': {
                    'viral_score': clip.engagement_metrics.viral_score,
                    'completion_rate': clip.engagement_metrics.completion_rate,
                    'like_rate': clip.engagement_metrics.like_rate,
                    'share_rate': clip.engagement_metrics.share_rate
                },
                'optimization_suggestions': clip.optimization_suggestions
            }
            
            # Only include safe metadata
            safe_metadata = {
                'scores': clip.metadata.get('scores', {}),
                'platform_optimization': clip.metadata.get('platform_optimization'),
                'generation_strategy': clip.metadata.get('generation_strategy')
            }
            clip_data['metadata'] = safe_metadata
            
            export_data['selected_clips'].append(clip_data)
            
        return export_data
"""
Progress Event Types for Batch Processing WebSocket Communication

This module defines the event types and data structures used for 
real-time progress communication between the AI processing systems 
and the Directus frontend interface.

Event Types:
- Batch-level events (started, progress, completed, failed, etc.)
- Video-level events (individual video processing status)
- AI system-level events (specific AI system progress)
- Connection management events
"""

from enum import Enum
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional, List
from datetime import datetime

class BatchStatus(Enum):
    """Batch processing status values"""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"

class VideoStatus(Enum):
    """Individual video processing status values"""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

class AISystemStatus(Enum):
    """AI system processing status values"""
    IDLE = "idle"
    INITIALIZING = "initializing"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RESOURCE_WAITING = "resource_waiting"

class ProgressEventType(Enum):
    """WebSocket event types for progress updates"""
    
    # Batch-level events
    BATCH_CREATED = "batch_created"
    BATCH_STARTED = "batch_started" 
    BATCH_PROGRESS = "batch_progress"
    BATCH_COMPLETED = "batch_completed"
    BATCH_FAILED = "batch_failed"
    BATCH_PAUSED = "batch_paused"
    BATCH_RESUMED = "batch_resumed"
    BATCH_CANCELLED = "batch_cancelled"
    
    # Video-level events
    VIDEO_QUEUED = "video_queued"
    VIDEO_STARTED = "video_started"
    VIDEO_PROGRESS = "video_progress"
    VIDEO_COMPLETED = "video_completed"
    VIDEO_FAILED = "video_failed"
    VIDEO_SKIPPED = "video_skipped"
    
    # AI system-level events
    AI_SYSTEM_STARTED = "ai_system_started"
    AI_SYSTEM_PROGRESS = "ai_system_progress"
    AI_SYSTEM_COMPLETED = "ai_system_completed"
    AI_SYSTEM_FAILED = "ai_system_failed"
    AI_SYSTEM_RESOURCE_ALLOCATED = "ai_system_resource_allocated"
    AI_SYSTEM_RESOURCE_RELEASED = "ai_system_resource_released"
    
    # Connection and system events
    CONNECTION_STATUS = "connection_status"
    SYSTEM_STATUS = "system_status"
    ERROR_NOTIFICATION = "error_notification"
    RESOURCE_STATUS = "resource_status"

@dataclass
class BatchProgressData:
    """Data structure for batch progress updates"""
    batch_id: str
    status: BatchStatus
    progress_percentage: float
    total_videos: int
    completed_videos: int
    processing_videos: int
    failed_videos: int
    queued_videos: int
    estimated_completion_time: Optional[datetime] = None
    current_throughput: Optional[float] = None  # videos per minute
    resource_utilization: Optional[Dict[str, float]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['status'] = self.status.value
        if self.estimated_completion_time:
            data['estimated_completion_time'] = self.estimated_completion_time.isoformat()
        return data

@dataclass 
class VideoProgressData:
    """Data structure for individual video progress updates"""
    video_id: str
    batch_id: str
    status: VideoStatus
    progress_percentage: float
    current_ai_system: Optional[str] = None
    completed_ai_systems: Optional[List[str]] = None
    failed_ai_systems: Optional[List[str]] = None
    processing_start_time: Optional[datetime] = None
    estimated_completion_time: Optional[datetime] = None
    error_message: Optional[str] = None
    clips_generated: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['status'] = self.status.value
        if self.processing_start_time:
            data['processing_start_time'] = self.processing_start_time.isoformat()
        if self.estimated_completion_time:
            data['estimated_completion_time'] = self.estimated_completion_time.isoformat()
        return data

@dataclass
class AISystemProgressData:
    """Data structure for AI system-specific progress updates"""
    ai_system_name: str
    video_id: str
    batch_id: str
    status: AISystemStatus
    progress_percentage: float
    processing_step: Optional[str] = None
    resource_usage: Optional[Dict[str, float]] = None
    start_time: Optional[datetime] = None
    estimated_completion_time: Optional[datetime] = None
    error_message: Optional[str] = None
    result_data: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['status'] = self.status.value
        if self.start_time:
            data['start_time'] = self.start_time.isoformat()
        if self.estimated_completion_time:
            data['estimated_completion_time'] = self.estimated_completion_time.isoformat()
        return data

@dataclass
class ConnectionStatusData:
    """Data structure for connection status updates"""
    connection_id: str
    status: str  # 'connected', 'disconnected', 'reconnecting'
    timestamp: datetime
    client_info: Optional[Dict[str, Any]] = None
    server_stats: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data

@dataclass
class SystemStatusData:
    """Data structure for system status updates"""
    active_batches: int
    total_videos_processing: int
    system_load: Dict[str, float]
    resource_utilization: Dict[str, float]
    queue_depth: int
    throughput: float  # videos processed per minute
    error_rate: float  # percentage
    uptime: float  # seconds
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)

@dataclass
class ErrorNotificationData:
    """Data structure for error notifications"""
    error_id: str
    error_type: str
    error_message: str
    batch_id: Optional[str] = None
    video_id: Optional[str] = None
    ai_system: Optional[str] = None
    severity: str = "error"  # 'info', 'warning', 'error', 'critical'
    timestamp: Optional[datetime] = None
    context: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        if self.timestamp:
            data['timestamp'] = self.timestamp.isoformat()
        return data

@dataclass
class ResourceStatusData:
    """Data structure for resource status updates"""
    resource_type: str  # 'gpu', 'cpu', 'memory', 'storage'
    total_capacity: float
    used_capacity: float
    available_capacity: float
    utilization_percentage: float
    allocated_to_batches: Dict[str, float]  # batch_id -> allocated amount
    queue_waiting: int  # number of jobs waiting for this resource
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)

class ProgressEventBuilder:
    """
    Builder class for creating properly formatted progress events
    """
    
    @staticmethod
    def create_batch_event(event_type: ProgressEventType, 
                          batch_data: BatchProgressData,
                          timestamp: Optional[datetime] = None) -> Dict[str, Any]:
        """Create a batch-level progress event"""
        return {
            'type': event_type.value,
            'payload': {
                'event_type': 'batch',
                'data': batch_data.to_dict(),
                'timestamp': (timestamp or datetime.now()).isoformat()
            }
        }
    
    @staticmethod
    def create_video_event(event_type: ProgressEventType,
                          video_data: VideoProgressData,
                          timestamp: Optional[datetime] = None) -> Dict[str, Any]:
        """Create a video-level progress event"""
        return {
            'type': event_type.value,
            'payload': {
                'event_type': 'video',
                'data': video_data.to_dict(),
                'timestamp': (timestamp or datetime.now()).isoformat()
            }
        }
    
    @staticmethod
    def create_ai_system_event(event_type: ProgressEventType,
                              ai_system_data: AISystemProgressData,
                              timestamp: Optional[datetime] = None) -> Dict[str, Any]:
        """Create an AI system-level progress event"""
        return {
            'type': event_type.value,
            'payload': {
                'event_type': 'ai_system',
                'data': ai_system_data.to_dict(),
                'timestamp': (timestamp or datetime.now()).isoformat()
            }
        }
    
    @staticmethod
    def create_connection_event(connection_data: ConnectionStatusData) -> Dict[str, Any]:
        """Create a connection status event"""
        return {
            'type': ProgressEventType.CONNECTION_STATUS.value,
            'payload': {
                'event_type': 'connection',
                'data': connection_data.to_dict(),
                'timestamp': datetime.now().isoformat()
            }
        }
    
    @staticmethod
    def create_system_event(system_data: SystemStatusData) -> Dict[str, Any]:
        """Create a system status event"""
        return {
            'type': ProgressEventType.SYSTEM_STATUS.value,
            'payload': {
                'event_type': 'system',
                'data': system_data.to_dict(),
                'timestamp': datetime.now().isoformat()
            }
        }
    
    @staticmethod
    def create_error_event(error_data: ErrorNotificationData) -> Dict[str, Any]:
        """Create an error notification event"""
        return {
            'type': ProgressEventType.ERROR_NOTIFICATION.value,
            'payload': {
                'event_type': 'error',
                'data': error_data.to_dict(),
                'timestamp': datetime.now().isoformat()
            }
        }
    
    @staticmethod
    def create_resource_event(resource_data: ResourceStatusData) -> Dict[str, Any]:
        """Create a resource status event"""
        return {
            'type': ProgressEventType.RESOURCE_STATUS.value,
            'payload': {
                'event_type': 'resource',
                'data': resource_data.to_dict(),
                'timestamp': datetime.now().isoformat()
            }
        }

# AI System Names (for reference)
AI_SYSTEMS = [
    'intelligent_intake_system',
    'intelligent_clip_selector', 
    'intelligent_face_emotion_system',
    'viral_prediction_engine',
    'content_moderation_system',
    'audio_analysis_system',
    'visual_feature_extractor',
    'temporal_pattern_analyzer',
    'engagement_predictor',
    'trend_detector',
    'success_analyzer',
    'failure_analyzer',
    'anomaly_detector',
    'pattern_recognizer',
    'continuous_learner',
    'performance_monitor',
    'ab_testing_engine',
    'improvement_tracker',
    'model_version_manager',
    'retraining_scheduler',
    'adversarial_detector',
    'input_validator',
    'audit_logger',
    'rate_limiter',
    'encryption_manager',
    'pattern_auth_system',
    'bias_detector',
    'ethics_compliance_checker',
    'privacy_protector',
    'secure_model_deployer',
    'decision_auditor',
    'content_classifier',
    'emotion_analyzer',
    'scene_detector',
    'object_recognizer',
    'text_extractor',
    'speech_analyzer',
    'music_detector',
    'quality_assessor',
    'thumbnail_generator',
    'clip_ranker',
    'platform_optimizer',
    'metadata_enhancer',
    'tag_generator',
    'description_creator',
    'title_optimizer',
    'hashtag_generator',
    'timing_optimizer',
    'format_converter',
    'compression_optimizer',
    'watermark_manager',
    'distribution_router'
]

# Platform-specific configurations
PLATFORM_CONFIGS = {
    'tiktok': {
        'max_duration': 60,
        'aspect_ratio': '9:16',
        'recommended_resolution': '1080x1920',
        'max_file_size': 287 * 1024 * 1024  # 287MB
    },
    'youtube': {
        'max_duration': 60,  # for Shorts
        'aspect_ratio': '9:16',
        'recommended_resolution': '1080x1920',
        'max_file_size': 256 * 1024 * 1024  # 256MB
    },
    'instagram': {
        'max_duration': 90,  # for Reels
        'aspect_ratio': '9:16', 
        'recommended_resolution': '1080x1920',
        'max_file_size': 250 * 1024 * 1024  # 250MB
    }
}

def get_ai_system_display_name(system_name: str) -> str:
    """Get user-friendly display name for AI system"""
    display_names = {
        'intelligent_intake_system': 'Video Intake',
        'intelligent_clip_selector': 'Clip Selection',
        'intelligent_face_emotion_system': 'Emotion Analysis',
        'viral_prediction_engine': 'Viral Prediction',
        'content_moderation_system': 'Content Moderation',
        'audio_analysis_system': 'Audio Analysis',
        'visual_feature_extractor': 'Visual Features',
        'temporal_pattern_analyzer': 'Pattern Analysis',
        'engagement_predictor': 'Engagement Prediction',
        'trend_detector': 'Trend Detection',
        'success_analyzer': 'Success Analysis',
        'failure_analyzer': 'Failure Analysis',
        'anomaly_detector': 'Anomaly Detection',
        'pattern_recognizer': 'Pattern Recognition',
        'continuous_learner': 'Continuous Learning',
        'performance_monitor': 'Performance Monitor',
        'thumbnail_generator': 'Thumbnail Generation',
        'clip_ranker': 'Clip Ranking',
        'platform_optimizer': 'Platform Optimization',
        'metadata_enhancer': 'Metadata Enhancement'
    }
    
    return display_names.get(system_name, system_name.replace('_', ' ').title())

def validate_event_data(event_type: ProgressEventType, data: Dict[str, Any]) -> bool:
    """Validate event data structure"""
    try:
        required_fields = {
            ProgressEventType.BATCH_PROGRESS: ['batch_id', 'status', 'progress_percentage'],
            ProgressEventType.VIDEO_PROGRESS: ['video_id', 'batch_id', 'status', 'progress_percentage'],
            ProgressEventType.AI_SYSTEM_PROGRESS: ['ai_system_name', 'video_id', 'batch_id', 'status']
        }
        
        if event_type in required_fields:
            for field in required_fields[event_type]:
                if field not in data:
                    return False
                    
        return True
        
    except Exception:
        return False
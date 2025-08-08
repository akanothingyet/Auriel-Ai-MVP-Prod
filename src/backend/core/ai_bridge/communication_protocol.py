"""
AI Bridge Communication Protocol
Defines the standardized protocol for communication between Supabase Edge Functions and Python AI models
"""

from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum
import json
import uuid
from datetime import datetime


class AIModelType(Enum):
    """Supported AI model types for bridge communication"""
    PRODUCTION_AI_PROCESSOR = "production_ai_processor"
    VIRAL_INTELLIGENCE_ENGINE = "viral_intelligence_engine"
    PATTERN_RECOGNIZER = "pattern_recognizer"
    INTELLIGENT_AUDIO_SYSTEM = "intelligent_audio_system"
    FACE_EMOTION_SYSTEM = "face_emotion_system"
    INTELLIGENT_CLIP_SELECTOR = "intelligent_clip_selector"
    VIDEO_ANALYZER = "video_analyzer"
    CONTENT_MODERATION = "content_moderation"


class RequestMethod(Enum):
    """Supported AI model methods"""
    # Production AI Processor
    PROCESS_VIDEO_COMPREHENSIVE = "process_video_comprehensive"
    GET_PERFORMANCE_REPORT = "get_performance_report"
    
    # Viral Intelligence
    PREDICT_VIRAL_SUCCESS = "predict_viral_success"
    ANALYZE_VIRAL_PATTERNS = "analyze_viral_patterns"
    
    # Pattern Recognition
    RECOGNIZE_PATTERNS = "recognize_patterns"
    ANALYZE_VISUAL_PATTERNS = "analyze_visual_patterns"
    
    # Audio Intelligence
    ANALYZE_COMPREHENSIVE = "analyze_comprehensive"
    ANALYZE_AUDIO_PATTERNS = "analyze_audio_patterns"
    
    # Clip Selection
    SELECT_CLIPS = "select_clips"
    GENERATE_INTELLIGENT_CLIPS = "generate_intelligent_clips"
    
    # Content Moderation
    MODERATE_CONTENT = "moderate_content"
    DETECT_INAPPROPRIATE_CONTENT = "detect_inappropriate_content"


class ResponseStatus(Enum):
    """Response status codes"""
    SUCCESS = "success"
    ERROR = "error"
    PROCESSING = "processing"
    TIMEOUT = "timeout"
    MODEL_UNAVAILABLE = "model_unavailable"


@dataclass
class AIBridgeRequest:
    """Standardized request structure for AI Bridge communication"""
    request_id: str
    model_type: AIModelType
    method: RequestMethod
    params: Dict[str, Any]
    video_id: Optional[str] = None
    job_id: Optional[str] = None
    priority: int = 5  # 1-10, higher = more priority
    timeout_ms: int = 120000  # 2 minutes default
    retry_count: int = 0
    metadata: Optional[Dict[str, Any]] = None
    created_at: str = ""
    
    def __post_init__(self):
        if not self.request_id:
            self.request_id = str(uuid.uuid4())
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert request to dictionary for JSON serialization"""
        return {
            'request_id': self.request_id,
            'model_type': self.model_type.value,
            'method': self.method.value,
            'params': self.params,
            'video_id': self.video_id,
            'job_id': self.job_id,
            'priority': self.priority,
            'timeout_ms': self.timeout_ms,
            'retry_count': self.retry_count,
            'metadata': self.metadata or {},
            'created_at': self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AIBridgeRequest':
        """Create request from dictionary"""
        return cls(
            request_id=data.get('request_id', str(uuid.uuid4())),
            model_type=AIModelType(data['model_type']),
            method=RequestMethod(data['method']),
            params=data['params'],
            video_id=data.get('video_id'),
            job_id=data.get('job_id'),
            priority=data.get('priority', 5),
            timeout_ms=data.get('timeout_ms', 120000),
            retry_count=data.get('retry_count', 0),
            metadata=data.get('metadata'),
            created_at=data.get('created_at', datetime.utcnow().isoformat())
        )


@dataclass
class AIBridgeResponse:
    """Standardized response structure for AI Bridge communication"""
    request_id: str
    status: ResponseStatus
    data: Optional[Any] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    processing_time_ms: Optional[int] = None
    model_version: Optional[str] = None
    confidence_score: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    completed_at: str = ""
    
    def __post_init__(self):
        if not self.completed_at:
            self.completed_at = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert response to dictionary for JSON serialization"""
        return {
            'request_id': self.request_id,
            'status': self.status.value,
            'data': self.data,
            'error': self.error,
            'error_code': self.error_code,
            'processing_time_ms': self.processing_time_ms,
            'model_version': self.model_version,
            'confidence_score': self.confidence_score,
            'metadata': self.metadata or {},
            'completed_at': self.completed_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AIBridgeResponse':
        """Create response from dictionary"""
        return cls(
            request_id=data['request_id'],
            status=ResponseStatus(data['status']),
            data=data.get('data'),
            error=data.get('error'),
            error_code=data.get('error_code'),
            processing_time_ms=data.get('processing_time_ms'),
            model_version=data.get('model_version'),
            confidence_score=data.get('confidence_score'),
            metadata=data.get('metadata'),
            completed_at=data.get('completed_at', datetime.utcnow().isoformat())
        )


class ProtocolError(Exception):
    """Base exception for protocol errors"""
    def __init__(self, message: str, error_code: str = None):
        super().__init__(message)
        self.error_code = error_code


class ModelUnavailableError(ProtocolError):
    """Raised when requested AI model is unavailable"""
    def __init__(self, model_type: str):
        super().__init__(f"AI model {model_type} is unavailable", "MODEL_UNAVAILABLE")


class TimeoutError(ProtocolError):
    """Raised when request times out"""
    def __init__(self, timeout_ms: int):
        super().__init__(f"Request timed out after {timeout_ms}ms", "TIMEOUT")


class ValidationError(ProtocolError):
    """Raised when request validation fails"""
    def __init__(self, message: str):
        super().__init__(f"Request validation failed: {message}", "VALIDATION_ERROR")


class CommunicationProtocol:
    """AI Bridge Communication Protocol implementation"""
    
    # HTTP status codes for different scenarios
    HTTP_STATUS_CODES = {
        ResponseStatus.SUCCESS: 200,
        ResponseStatus.ERROR: 500,
        ResponseStatus.PROCESSING: 202,
        ResponseStatus.TIMEOUT: 408,
        ResponseStatus.MODEL_UNAVAILABLE: 503
    }
    
    # Default request parameters for different model types
    DEFAULT_PARAMS = {
        AIModelType.PRODUCTION_AI_PROCESSOR: {
            'include_all_stages': True,
            'performance_tracking': True
        },
        AIModelType.VIRAL_INTELLIGENCE_ENGINE: {
            'confidence_threshold': 0.7,
            'include_patterns': True,
            'platform_analysis': ['tiktok', 'youtube', 'instagram']
        },
        AIModelType.PATTERN_RECOGNIZER: {
            'pattern_types': ['visual', 'audio', 'emotional'],
            'confidence_threshold': 0.6
        },
        AIModelType.INTELLIGENT_AUDIO_SYSTEM: {
            'include_trends': True,
            'include_sync_analysis': True
        }
    }
    
    @classmethod
    def create_request(cls, 
                      model_type: AIModelType, 
                      method: RequestMethod, 
                      params: Dict[str, Any],
                      **kwargs) -> AIBridgeRequest:
        """Create a standardized AI Bridge request"""
        
        # Merge with default parameters
        default_params = cls.DEFAULT_PARAMS.get(model_type, {})
        merged_params = {**default_params, **params}
        
        return AIBridgeRequest(
            request_id=str(uuid.uuid4()),
            model_type=model_type,
            method=method,
            params=merged_params,
            **kwargs
        )
    
    @classmethod
    def create_success_response(cls, 
                               request_id: str, 
                               data: Any,
                               **kwargs) -> AIBridgeResponse:
        """Create a successful response"""
        return AIBridgeResponse(
            request_id=request_id,
            status=ResponseStatus.SUCCESS,
            data=data,
            **kwargs
        )
    
    @classmethod
    def create_error_response(cls, 
                             request_id: str, 
                             error: str,
                             error_code: str = None,
                             **kwargs) -> AIBridgeResponse:
        """Create an error response"""
        return AIBridgeResponse(
            request_id=request_id,
            status=ResponseStatus.ERROR,
            error=error,
            error_code=error_code,
            **kwargs
        )
    
    @classmethod
    def validate_request(cls, request: AIBridgeRequest) -> None:
        """Validate an AI Bridge request"""
        if not request.request_id:
            raise ValidationError("request_id is required")
        
        if not request.model_type:
            raise ValidationError("model_type is required")
        
        if not request.method:
            raise ValidationError("method is required")
        
        if not isinstance(request.params, dict):
            raise ValidationError("params must be a dictionary")
        
        # Method-specific validation
        if request.method in [RequestMethod.PROCESS_VIDEO_COMPREHENSIVE, 
                             RequestMethod.PREDICT_VIRAL_SUCCESS,
                             RequestMethod.RECOGNIZE_PATTERNS]:
            if not request.video_id and 'video_id' not in request.params:
                raise ValidationError("video_id is required for video processing methods")
    
    @classmethod
    def serialize_request(cls, request: AIBridgeRequest) -> str:
        """Serialize request to JSON string"""
        try:
            return json.dumps(request.to_dict(), indent=2)
        except Exception as e:
            raise ValidationError(f"Failed to serialize request: {str(e)}")
    
    @classmethod
    def deserialize_request(cls, json_str: str) -> AIBridgeRequest:
        """Deserialize request from JSON string"""
        try:
            data = json.loads(json_str)
            return AIBridgeRequest.from_dict(data)
        except json.JSONDecodeError as e:
            raise ValidationError(f"Invalid JSON in request: {str(e)}")
        except Exception as e:
            raise ValidationError(f"Failed to deserialize request: {str(e)}")
    
    @classmethod
    def serialize_response(cls, response: AIBridgeResponse) -> str:
        """Serialize response to JSON string"""
        try:
            return json.dumps(response.to_dict(), indent=2)
        except Exception as e:
            raise ProtocolError(f"Failed to serialize response: {str(e)}")
    
    @classmethod
    def deserialize_response(cls, json_str: str) -> AIBridgeResponse:
        """Deserialize response from JSON string"""
        try:
            data = json.loads(json_str)
            return AIBridgeResponse.from_dict(data)
        except json.JSONDecodeError as e:
            raise ValidationError(f"Invalid JSON in response: {str(e)}")
        except Exception as e:
            raise ValidationError(f"Failed to deserialize response: {str(e)}")


# Protocol version and compatibility
PROTOCOL_VERSION = "1.0.0"
SUPPORTED_VERSIONS = ["1.0.0"]

# Endpoint specifications
BRIDGE_ENDPOINTS = {
    'health': '/health',
    'process': '/ai-bridge/process',
    'status': '/ai-bridge/status/{job_id}',
    'models': '/ai-bridge/models',
    'metrics': '/ai-bridge/metrics'
}

# WebSocket events for real-time communication
WEBSOCKET_EVENTS = {
    'job_started': 'job_started',
    'job_progress': 'job_progress', 
    'job_completed': 'job_completed',
    'job_failed': 'job_failed',
    'model_status_changed': 'model_status_changed'
}

# Error codes for standardized error handling
ERROR_CODES = {
    'VALIDATION_ERROR': 'VALIDATION_ERROR',
    'MODEL_UNAVAILABLE': 'MODEL_UNAVAILABLE',
    'TIMEOUT': 'TIMEOUT',
    'INSUFFICIENT_RESOURCES': 'INSUFFICIENT_RESOURCES',
    'PROCESSING_ERROR': 'PROCESSING_ERROR',
    'INVALID_PARAMETERS': 'INVALID_PARAMETERS',
    'AUTHENTICATION_ERROR': 'AUTHENTICATION_ERROR',
    'RATE_LIMIT_EXCEEDED': 'RATE_LIMIT_EXCEEDED'
}
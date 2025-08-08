"""
AI Bridge Communication Protocol - Checkpoint 12.1.1
====================================================

Defines the communication protocol between Supabase Edge Functions and Python AI models.
Handles HTTP/WebSocket communication with standardized message formats and error handling.
"""

from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, field, asdict
from enum import Enum
import json
import time
from datetime import datetime
import uuid


class MessageType(Enum):
    """Types of messages in the AI bridge protocol."""
    AI_REQUEST = "ai_request"
    AI_RESPONSE = "ai_response" 
    STATUS_UPDATE = "status_update"
    ERROR = "error"
    HEALTH_CHECK = "health_check"
    JOB_QUEUE = "job_queue"
    STREAM_DATA = "stream_data"


class AIOperationType(Enum):
    """Types of AI operations supported by the bridge."""
    PREDICT_VIRAL_SCORE = "predict_viral_score"
    RECOGNIZE_PATTERNS = "recognize_patterns"
    MODERATE_CONTENT = "moderate_content"
    PROCESS_VIDEO = "process_video"
    GENERATE_THUMBNAILS = "generate_thumbnails"
    EXTRACT_FEATURES = "extract_features"
    ANALYZE_AUDIO = "analyze_audio"
    DETECT_OBJECTS = "detect_objects"
    CLASSIFY_CONTENT = "classify_content"
    BATCH_PROCESS = "batch_process"


class Priority(Enum):
    """Processing priority levels."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class ProcessingMode(Enum):
    """Processing modes for AI operations."""
    SYNC = "sync"          # Immediate response required
    ASYNC = "async"        # Can be queued for later processing
    STREAM = "stream"      # Streaming response with real-time updates


@dataclass
class AIRequestMessage:
    """Standard request message format for AI operations."""
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    operation: AIOperationType = AIOperationType.PREDICT_VIRAL_SCORE
    mode: ProcessingMode = ProcessingMode.SYNC
    priority: Priority = Priority.MEDIUM
    data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    timeout_seconds: Optional[int] = 30
    callback_url: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = asdict(self)
        result['operation'] = self.operation.value
        result['mode'] = self.mode.value
        result['priority'] = self.priority.value
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AIRequestMessage':
        """Create from dictionary."""
        data['operation'] = AIOperationType(data['operation'])
        data['mode'] = ProcessingMode(data['mode'])
        data['priority'] = Priority(data['priority'])
        return cls(**data)


@dataclass
class AIResponseMessage:
    """Standard response message format for AI operations."""
    request_id: str
    success: bool = True
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    error_code: Optional[str] = None
    processing_time_ms: Optional[int] = None
    model_version: Optional[str] = None
    confidence: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AIResponseMessage':
        """Create from dictionary."""
        return cls(**data)


@dataclass
class StatusUpdateMessage:
    """Status update message for long-running operations."""
    request_id: str
    status: str  # "queued", "processing", "completed", "failed"
    progress: Optional[float] = None  # 0.0 to 1.0
    estimated_completion: Optional[str] = None
    current_step: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class ErrorMessage:
    """Standardized error message format."""
    request_id: str
    error_code: str
    error_message: str
    error_type: str  # "validation", "processing", "timeout", "resource", "system"
    retry_after: Optional[int] = None  # Seconds to wait before retry
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


class AIBridgeProtocol:
    """Main protocol handler for AI bridge communication."""
    
    # Standard HTTP status codes
    HTTP_OK = 200
    HTTP_ACCEPTED = 202  # For async operations
    HTTP_BAD_REQUEST = 400
    HTTP_UNAUTHORIZED = 401
    HTTP_FORBIDDEN = 403
    HTTP_NOT_FOUND = 404
    HTTP_TIMEOUT = 408
    HTTP_TOO_MANY_REQUESTS = 429
    HTTP_INTERNAL_ERROR = 500
    HTTP_SERVICE_UNAVAILABLE = 503
    
    # Standard error codes
    ERROR_CODES = {
        "VALIDATION_ERROR": "Invalid request format or parameters",
        "MODEL_NOT_FOUND": "Requested AI model is not available",
        "TIMEOUT_ERROR": "Operation exceeded timeout limit",
        "RESOURCE_EXHAUSTED": "Insufficient resources to process request",
        "PROCESSING_ERROR": "Error occurred during AI processing",
        "QUEUE_FULL": "Job queue is at capacity",
        "UNAUTHORIZED": "Invalid or missing authentication",
        "RATE_LIMITED": "Too many requests from client",
        "SERVICE_UNAVAILABLE": "AI service is temporarily unavailable"
    }
    
    @staticmethod
    def create_request(
        operation: AIOperationType,
        data: Dict[str, Any],
        mode: ProcessingMode = ProcessingMode.SYNC,
        priority: Priority = Priority.MEDIUM,
        timeout_seconds: int = 30,
        **kwargs
    ) -> AIRequestMessage:
        """Create a standardized AI request message."""
        return AIRequestMessage(
            operation=operation,
            data=data,
            mode=mode,
            priority=priority,
            timeout_seconds=timeout_seconds,
            **kwargs
        )
    
    @staticmethod
    def create_response(
        request_id: str,
        data: Dict[str, Any],
        success: bool = True,
        processing_time_ms: Optional[int] = None,
        **kwargs
    ) -> AIResponseMessage:
        """Create a standardized AI response message."""
        return AIResponseMessage(
            request_id=request_id,
            success=success,
            data=data,
            processing_time_ms=processing_time_ms,
            **kwargs
        )
    
    @staticmethod
    def create_error(
        request_id: str,
        error_code: str,
        error_message: str,
        error_type: str = "processing"
    ) -> ErrorMessage:
        """Create a standardized error message."""
        return ErrorMessage(
            request_id=request_id,
            error_code=error_code,
            error_message=error_message,
            error_type=error_type
        )
    
    @staticmethod
    def serialize_message(message: Union[AIRequestMessage, AIResponseMessage, StatusUpdateMessage, ErrorMessage]) -> str:
        """Serialize a message to JSON string."""
        return json.dumps(message.to_dict(), indent=2)
    
    @staticmethod
    def deserialize_request(json_str: str) -> AIRequestMessage:
        """Deserialize JSON string to AIRequestMessage."""
        data = json.loads(json_str)
        return AIRequestMessage.from_dict(data)
    
    @staticmethod
    def deserialize_response(json_str: str) -> AIResponseMessage:
        """Deserialize JSON string to AIResponseMessage."""
        data = json.loads(json_str)
        return AIResponseMessage.from_dict(data)
    
    @staticmethod
    def validate_request(request: AIRequestMessage) -> Optional[str]:
        """Validate a request message and return error if invalid."""
        if not request.request_id:
            return "Missing request_id"
        
        if not isinstance(request.operation, AIOperationType):
            return "Invalid operation type"
        
        if not isinstance(request.mode, ProcessingMode):
            return "Invalid processing mode"
        
        if not isinstance(request.priority, Priority):
            return "Invalid priority level"
        
        if request.timeout_seconds and request.timeout_seconds <= 0:
            return "Timeout must be positive"
        
        if not isinstance(request.data, dict):
            return "Data must be a dictionary"
        
        return None  # Valid


# API Endpoint Specifications
API_ENDPOINTS = {
    "health": {
        "path": "/health",
        "method": "GET",
        "description": "Health check endpoint",
        "response": {"status": "healthy", "timestamp": "ISO-8601"}
    },
    "predict_viral": {
        "path": "/ai/predict-viral",
        "method": "POST", 
        "description": "Predict viral score for content",
        "request_schema": {
            "video_id": "string",
            "platform": "string",
            "content_data": "object"
        }
    },
    "recognize_patterns": {
        "path": "/ai/recognize-patterns",
        "method": "POST",
        "description": "Recognize patterns in content",
        "request_schema": {
            "content_type": "string",
            "content_data": "object",
            "pattern_types": "array"
        }
    },
    "moderate_content": {
        "path": "/ai/moderate-content", 
        "method": "POST",
        "description": "Content moderation analysis",
        "request_schema": {
            "content_type": "string",
            "content_data": "object",
            "moderation_level": "string"
        }
    },
    "process_video": {
        "path": "/ai/process-video",
        "method": "POST",
        "description": "Comprehensive video processing",
        "request_schema": {
            "video_url": "string",
            "processing_options": "object"
        }
    },
    "async_job": {
        "path": "/ai/jobs",
        "method": "POST",
        "description": "Submit async AI job",
        "request_schema": {
            "operation": "string",
            "data": "object",
            "callback_url": "string"
        }
    },
    "job_status": {
        "path": "/ai/jobs/{job_id}",
        "method": "GET",
        "description": "Get job status",
        "response": {
            "job_id": "string",
            "status": "string",
            "progress": "number",
            "result": "object"
        }
    }
}


# WebSocket Event Types
WEBSOCKET_EVENTS = {
    "connect": "Client connected to WebSocket",
    "disconnect": "Client disconnected from WebSocket", 
    "subscribe": "Subscribe to job updates",
    "unsubscribe": "Unsubscribe from job updates",
    "job_update": "Job status/progress update",
    "result": "Final job result",
    "error": "Error occurred",
    "ping": "Keep-alive ping",
    "pong": "Keep-alive pong response"
}
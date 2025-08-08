"""
Database Models
===============

Data models for the Auriel AI system database.
"""

import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from enum import Enum


class JobStatus(Enum):
    """Job status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Priority(Enum):
    """Job priority enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class BaseModel:
    """Base model with common functionality."""
    id: str
    created_at: datetime
    updated_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert model to JSON string."""
        return json.dumps(self.to_dict(), default=str)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        """Create model from dictionary."""
        return cls(**data)
    
    @classmethod
    def from_json(cls, json_str: str):
        """Create model from JSON string."""
        return cls.from_dict(json.loads(json_str))


@dataclass
class JobModel(BaseModel):
    """Job model for tracking processing jobs."""
    status: JobStatus
    priority: Priority
    platform_target: str
    ai_systems: List[str]
    progress: int
    current_stage: str
    video_path: Optional[str]
    metadata: Optional[Dict[str, Any]]
    
    def __init__(
        self,
        id: Optional[str] = None,
        status: JobStatus = JobStatus.PENDING,
        priority: Priority = Priority.MEDIUM,
        platform_target: str = "tiktok",
        ai_systems: Optional[List[str]] = None,
        progress: int = 0,
        current_stage: str = "initialized",
        video_path: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id or str(uuid.uuid4())
        self.status = status
        self.priority = priority
        self.platform_target = platform_target
        self.ai_systems = ai_systems or []
        self.progress = progress
        self.current_stage = current_stage
        self.video_path = video_path
        self.metadata = metadata or {}
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
    
    def update_status(self, status: JobStatus, current_stage: Optional[str] = None):
        """Update job status and stage."""
        self.status = status
        if current_stage:
            self.current_stage = current_stage
        self.updated_at = datetime.now()
    
    def update_progress(self, progress: int, current_stage: Optional[str] = None):
        """Update job progress."""
        self.progress = max(0, min(100, progress))
        if current_stage:
            self.current_stage = current_stage
        self.updated_at = datetime.now()
    
    def add_metadata(self, key: str, value: Any):
        """Add metadata to the job."""
        if self.metadata is None:
            self.metadata = {}
        self.metadata[key] = value
        self.updated_at = datetime.now()
    
    def is_finished(self) -> bool:
        """Check if job is finished."""
        return self.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with enum values."""
        data = super().to_dict()
        data['status'] = self.status.value
        data['priority'] = self.priority.value
        return data


@dataclass
class ResultModel(BaseModel):
    """Result model for storing processing results."""
    job_id: str
    system_type: str
    result_data: Dict[str, Any]
    confidence: float
    processing_time: float
    
    def __init__(
        self,
        job_id: str,
        system_type: str,
        result_data: Dict[str, Any],
        confidence: float = 0.0,
        processing_time: float = 0.0,
        id: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id or str(uuid.uuid4())
        self.job_id = job_id
        self.system_type = system_type
        self.result_data = result_data
        self.confidence = confidence
        self.processing_time = processing_time
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
    
    def get_score(self) -> float:
        """Get the main score from result data."""
        if isinstance(self.result_data, dict):
            return self.result_data.get('score', 0.0)
        return 0.0
    
    def get_recommendations(self) -> List[str]:
        """Get recommendations from result data."""
        if isinstance(self.result_data, dict):
            return self.result_data.get('recommendations', [])
        return []


@dataclass
class SystemMetric:
    """System metric model."""
    system_type: str
    metric_name: str
    metric_value: float
    timestamp: datetime
    
    def __init__(
        self,
        system_type: str,
        metric_name: str,
        metric_value: float,
        timestamp: Optional[datetime] = None
    ):
        self.system_type = system_type
        self.metric_name = metric_name
        self.metric_value = metric_value
        self.timestamp = timestamp or datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'system_type': self.system_type,
            'metric_name': self.metric_name,
            'metric_value': self.metric_value,
            'timestamp': self.timestamp.isoformat()
        }
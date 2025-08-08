"""
Data Consistency Checks Framework (Phase 9.2.2)
Claude #4 - Data Quality Framework

Implements comprehensive consistency checks across related data entities
to ensure data integrity and logical relationships throughout the system.
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Union, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import json
import statistics
from collections import defaultdict, Counter

logger = logging.getLogger(__name__)


class ConsistencyLevel(Enum):
    """Consistency check severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ConsistencyCheckType(Enum):
    """Types of consistency checks"""
    CROSS_TABLE = "cross_table"
    TEMPORAL = "temporal"
    BUSINESS_LOGIC = "business_logic"
    AGGREGATE = "aggregate"
    SEQUENCE = "sequence"
    DEPENDENCY = "dependency"
    COMPLETENESS = "completeness"


@dataclass
class ConsistencyViolation:
    """Represents a consistency violation"""
    check_id: str
    check_name: str
    check_type: ConsistencyCheckType
    severity: ConsistencyLevel
    entity_type: str
    entity_id: str
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[str] = None
    violation_details: Dict[str, Any] = field(default_factory=dict)
    expected_value: Any = None
    actual_value: Any = None
    timestamp: datetime = field(default_factory=datetime.now)
    error_message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "check_id": self.check_id,
            "check_name": self.check_name,
            "check_type": self.check_type.value,
            "severity": self.severity.value,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "related_entity_type": self.related_entity_type,
            "related_entity_id": self.related_entity_id,
            "violation_details": self.violation_details,
            "expected_value": self.expected_value,
            "actual_value": self.actual_value,
            "timestamp": self.timestamp.isoformat(),
            "error_message": self.error_message
        }


@dataclass
class ConsistencyCheckResult:
    """Result of consistency check execution"""
    check_id: str
    check_name: str
    total_entities_checked: int
    violations_found: int
    violations: List[ConsistencyViolation] = field(default_factory=list)
    execution_time_ms: float = 0.0
    success: bool = True
    error_message: str = ""


class ConsistencyCheck:
    """Base class for consistency checks"""
    
    def __init__(self, check_id: str, check_name: str, check_type: ConsistencyCheckType,
                 severity: ConsistencyLevel, description: str = ""):
        self.check_id = check_id
        self.check_name = check_name
        self.check_type = check_type
        self.severity = severity
        self.description = description
        
    async def execute(self, data_context: Dict[str, Any]) -> ConsistencyCheckResult:
        """Execute the consistency check"""
        raise NotImplementedError("Subclasses must implement execute method")


class VideoSegmentConsistencyCheck(ConsistencyCheck):
    """Consistency checks for video segments"""
    
    async def execute(self, data_context: Dict[str, Any]) -> ConsistencyCheckResult:
        """Check video segment consistency"""
        start_time = asyncio.get_event_loop().time()
        violations = []
        
        video_segments = data_context.get("video_segments", [])
        videos = data_context.get("videos", [])
        
        # Create lookup for videos
        video_lookup = {video["id"]: video for video in videos}
        
        for segment in video_segments:
            # Check 1: Video reference exists
            video_id = segment.get("video_id")
            if video_id and video_id not in video_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=self.check_type,
                    severity=ConsistencyLevel.CRITICAL,
                    entity_type="video_segments",
                    entity_id=segment.get("id", "unknown"),
                    related_entity_type="videos",
                    related_entity_id=video_id,
                    error_message=f"Video segment references non-existent video {video_id}"
                ))
            
            # Check 2: Time consistency
            start_time_ms = segment.get("start_time_ms", 0)
            end_time_ms = segment.get("end_time_ms", 0)
            duration_ms = segment.get("duration_ms", 0)
            
            if end_time_ms <= start_time_ms:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.ERROR,
                    entity_type="video_segments",
                    entity_id=segment.get("id", "unknown"),
                    expected_value=f"end_time > start_time",
                    actual_value=f"start={start_time_ms}, end={end_time_ms}",
                    error_message="End time must be greater than start time"
                ))
            
            # Check 3: Duration calculation consistency
            calculated_duration = end_time_ms - start_time_ms
            if abs(duration_ms - calculated_duration) > 1:  # Allow 1ms tolerance
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.WARNING,
                    entity_type="video_segments",
                    entity_id=segment.get("id", "unknown"),
                    expected_value=calculated_duration,
                    actual_value=duration_ms,
                    error_message="Duration field doesn't match calculated duration"
                ))
            
            # Check 4: Video duration bounds
            if video_id in video_lookup:
                video = video_lookup[video_id]
                video_duration = video.get("duration_ms", 0)
                
                if end_time_ms > video_duration:
                    violations.append(ConsistencyViolation(
                        check_id=self.check_id,
                        check_name=self.check_name,
                        check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                        severity=ConsistencyLevel.ERROR,
                        entity_type="video_segments",
                        entity_id=segment.get("id", "unknown"),
                        related_entity_type="videos",
                        related_entity_id=video_id,
                        expected_value=f"<= {video_duration}",
                        actual_value=end_time_ms,
                        error_message="Segment end time exceeds video duration"
                    ))
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        return ConsistencyCheckResult(
            check_id=self.check_id,
            check_name=self.check_name,
            total_entities_checked=len(video_segments),
            violations_found=len(violations),
            violations=violations,
            execution_time_ms=execution_time
        )


class SceneAnalysisConsistencyCheck(ConsistencyCheck):
    """Consistency checks for scene analysis"""
    
    async def execute(self, data_context: Dict[str, Any]) -> ConsistencyCheckResult:
        """Check scene analysis consistency"""
        start_time = asyncio.get_event_loop().time()
        violations = []
        
        scene_analyses = data_context.get("scene_analysis", [])
        video_segments = data_context.get("video_segments", [])
        
        # Create segment lookup
        segment_lookup = {segment["id"]: segment for segment in video_segments}
        
        for scene in scene_analyses:
            segment_id = scene.get("segment_id")
            
            # Check 1: Segment reference exists  
            if segment_id and segment_id not in segment_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.CROSS_TABLE,
                    severity=ConsistencyLevel.CRITICAL,
                    entity_type="scene_analysis",
                    entity_id=scene.get("id", "unknown"),
                    related_entity_type="video_segments",
                    related_entity_id=segment_id,
                    error_message=f"Scene analysis references non-existent segment {segment_id}"
                ))
                continue
                
            # Check 2: Scene number sequence consistency
            scene_number = scene.get("scene_number", 0)
            if scene_number <= 0:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.SEQUENCE,
                    severity=ConsistencyLevel.ERROR,
                    entity_type="scene_analysis",
                    entity_id=scene.get("id", "unknown"),
                    expected_value="> 0",
                    actual_value=scene_number,
                    error_message="Scene number must be positive"
                ))
            
            # Check 3: Face count vs emotion analysis consistency
            detected_faces = scene.get("detected_faces", 0)
            emotion_analysis = scene.get("emotion_analysis", {})
            
            if detected_faces == 0 and emotion_analysis:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.WARNING,
                    entity_type="scene_analysis",
                    entity_id=scene.get("id", "unknown"),
                    expected_value="empty emotions when no faces",
                    actual_value=f"faces=0, emotions={len(emotion_analysis)}",
                    error_message="Emotion analysis present but no faces detected"
                ))
            
            # Check 4: Quality metrics score ranges
            quality_metrics = scene.get("quality_metrics", {})
            for metric_name, value in quality_metrics.items():
                if isinstance(value, (int, float)) and not (0 <= value <= 1):
                    violations.append(ConsistencyViolation(
                        check_id=self.check_id,
                        check_name=self.check_name,
                        check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                        severity=ConsistencyLevel.WARNING,
                        entity_type="scene_analysis",
                        entity_id=scene.get("id", "unknown"),
                        violation_details={"metric": metric_name},
                        expected_value="0.0 - 1.0",
                        actual_value=value,
                        error_message=f"Quality metric {metric_name} outside valid range"
                    ))
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        return ConsistencyCheckResult(
            check_id=self.check_id,
            check_name=self.check_name,
            total_entities_checked=len(scene_analyses),
            violations_found=len(violations),
            violations=violations,
            execution_time_ms=execution_time
        )


class AudioAnalysisConsistencyCheck(ConsistencyCheck):
    """Consistency checks for audio analysis"""
    
    async def execute(self, data_context: Dict[str, Any]) -> ConsistencyCheckResult:
        """Check audio analysis consistency"""
        start_time = asyncio.get_event_loop().time()
        violations = []
        
        audio_analyses = data_context.get("audio_analysis", [])
        videos = data_context.get("videos", [])
        video_segments = data_context.get("video_segments", [])
        
        # Create lookups
        video_lookup = {video["id"]: video for video in videos}
        segment_lookup = {segment["id"]: segment for segment in video_segments}
        
        for audio in audio_analyses:
            video_id = audio.get("video_id")
            segment_id = audio.get("segment_id")
            
            # Check 1: Video reference consistency
            if video_id and video_id not in video_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.CROSS_TABLE,
                    severity=ConsistencyLevel.CRITICAL,
                    entity_type="audio_analysis",
                    entity_id=audio.get("id", "unknown"),
                    related_entity_type="videos",
                    related_entity_id=video_id,
                    error_message=f"Audio analysis references non-existent video {video_id}"
                ))
            
            # Check 2: Segment reference consistency (if provided)
            if segment_id and segment_id not in segment_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.CROSS_TABLE,
                    severity=ConsistencyLevel.ERROR,
                    entity_type="audio_analysis",
                    entity_id=audio.get("id", "unknown"),
                    related_entity_type="video_segments",
                    related_entity_id=segment_id,
                    error_message=f"Audio analysis references non-existent segment {segment_id}"
                ))
            
            # Check 3: Duration consistency
            audio_duration = audio.get("duration_ms", 0)
            analysis_type = audio.get("analysis_type", "")
            
            if analysis_type == "full_video" and video_id in video_lookup:
                video_duration = video_lookup[video_id].get("duration_ms", 0)
                if abs(audio_duration - video_duration) > 1000:  # 1 second tolerance
                    violations.append(ConsistencyViolation(
                        check_id=self.check_id,
                        check_name=self.check_name,
                        check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                        severity=ConsistencyLevel.WARNING,
                        entity_type="audio_analysis",
                        entity_id=audio.get("id", "unknown"),
                        expected_value=video_duration,
                        actual_value=audio_duration,
                        error_message="Full video audio analysis duration doesn't match video duration"
                    ))
            
            elif analysis_type == "segment" and segment_id in segment_lookup:
                segment_duration = segment_lookup[segment_id].get("duration_ms", 0)
                if abs(audio_duration - segment_duration) > 100:  # 100ms tolerance
                    violations.append(ConsistencyViolation(
                        check_id=self.check_id,
                        check_name=self.check_name,
                        check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                        severity=ConsistencyLevel.WARNING,
                        entity_type="audio_analysis",
                        entity_id=audio.get("id", "unknown"),
                        expected_value=segment_duration,
                        actual_value=audio_duration,
                        error_message="Segment audio analysis duration doesn't match segment duration"
                    ))
            
            # Check 4: Audio parameters consistency
            sample_rate = audio.get("sample_rate", 0)
            bit_depth = audio.get("bit_depth", 0)
            channels = audio.get("channels", 0)
            
            # Common audio format combinations
            if sample_rate and bit_depth and channels:
                # Check for impossible combinations
                if sample_rate < 8000 or sample_rate > 192000:
                    violations.append(ConsistencyViolation(
                        check_id=self.check_id,
                        check_name=self.check_name,
                        check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                        severity=ConsistencyLevel.WARNING,
                        entity_type="audio_analysis",
                        entity_id=audio.get("id", "unknown"),
                        expected_value="8000-192000 Hz",
                        actual_value=sample_rate,
                        error_message="Sample rate outside typical range"
                    ))
                
                if bit_depth not in [8, 16, 24, 32]:
                    violations.append(ConsistencyViolation(
                        check_id=self.check_id,
                        check_name=self.check_name,
                        check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                        severity=ConsistencyLevel.WARNING,
                        entity_type="audio_analysis",
                        entity_id=audio.get("id", "unknown"),
                        expected_value="8, 16, 24, or 32 bits",
                        actual_value=bit_depth,
                        error_message="Unusual bit depth"
                    ))
                
                if channels < 1 or channels > 8:
                    violations.append(ConsistencyViolation(
                        check_id=self.check_id,
                        check_name=self.check_name,
                        check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                        severity=ConsistencyLevel.WARNING,
                        entity_type="audio_analysis",
                        entity_id=audio.get("id", "unknown"),
                        expected_value="1-8 channels",
                        actual_value=channels,
                        error_message="Channel count outside typical range"
                    ))
            
            # Check 5: Speech segments vs transcription consistency
            speech_segments = audio.get("speech_segments", [])
            transcription_data = audio.get("transcription_data", {})
            
            if len(speech_segments) > 0 and not transcription_data:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.COMPLETENESS,
                    severity=ConsistencyLevel.WARNING,
                    entity_type="audio_analysis",
                    entity_id=audio.get("id", "unknown"),
                    expected_value="transcription when speech detected",
                    actual_value=f"speech_segments={len(speech_segments)}, transcription=empty",
                    error_message="Speech segments detected but no transcription data"
                ))
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        return ConsistencyCheckResult(
            check_id=self.check_id,
            check_name=self.check_name,
            total_entities_checked=len(audio_analyses),
            violations_found=len(violations),
            violations=violations,
            execution_time_ms=execution_time
        )


class PatternDetectionConsistencyCheck(ConsistencyCheck):
    """Consistency checks for pattern detections"""
    
    async def execute(self, data_context: Dict[str, Any]) -> ConsistencyCheckResult:
        """Check pattern detection consistency"""
        start_time = asyncio.get_event_loop().time()
        violations = []
        
        pattern_detections = data_context.get("pattern_detections", [])
        pattern_library = data_context.get("pattern_library", [])
        videos = data_context.get("videos", [])
        
        # Create lookups
        pattern_lookup = {pattern["id"]: pattern for pattern in pattern_library}
        video_lookup = {video["id"]: video for video in videos}
        
        for detection in pattern_detections:
            video_id = detection.get("video_id")
            pattern_id = detection.get("pattern_id")
            
            # Check 1: Pattern reference exists
            if pattern_id and pattern_id not in pattern_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.CROSS_TABLE,
                    severity=ConsistencyLevel.CRITICAL,
                    entity_type="pattern_detections",
                    entity_id=detection.get("id", "unknown"),
                    related_entity_type="pattern_library",
                    related_entity_id=pattern_id,
                    error_message=f"Detection references non-existent pattern {pattern_id}"
                ))
            
            # Check 2: Video reference exists
            if video_id and video_id not in video_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.CROSS_TABLE,
                    severity=ConsistencyLevel.CRITICAL,
                    entity_type="pattern_detections",
                    entity_id=detection.get("id", "unknown"),
                    related_entity_type="videos",
                    related_entity_id=video_id,
                    error_message=f"Detection references non-existent video {video_id}"
                ))
            
            # Check 3: Timestamp consistency
            start_timestamp = detection.get("start_timestamp_ms", 0)
            end_timestamp = detection.get("end_timestamp_ms", 0)
            
            if end_timestamp < start_timestamp:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.ERROR,
                    entity_type="pattern_detections",
                    entity_id=detection.get("id", "unknown"),
                    expected_value=f"end >= start",
                    actual_value=f"start={start_timestamp}, end={end_timestamp}",
                    error_message="End timestamp must be >= start timestamp"
                ))
            
            # Check 4: Timestamps within video bounds
            if video_id in video_lookup:
                video_duration = video_lookup[video_id].get("duration_ms", 0)
                
                if end_timestamp > video_duration:
                    violations.append(ConsistencyViolation(
                        check_id=self.check_id,
                        check_name=self.check_name,
                        check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                        severity=ConsistencyLevel.ERROR,
                        entity_type="pattern_detections",
                        entity_id=detection.get("id", "unknown"),
                        related_entity_type="videos",
                        related_entity_id=video_id,
                        expected_value=f"<= {video_duration}",
                        actual_value=end_timestamp,
                        error_message="Detection end time exceeds video duration"
                    ))
            
            # Check 5: Confidence score range
            confidence_score = detection.get("confidence_score", 0)
            if not (0 <= confidence_score <= 1):
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.WARNING,
                    entity_type="pattern_detections",
                    entity_id=detection.get("id", "unknown"),
                    expected_value="0.0 - 1.0",
                    actual_value=confidence_score,
                    error_message="Confidence score outside valid range"
                ))
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        return ConsistencyCheckResult(
            check_id=self.check_id,
            check_name=self.check_name,
            total_entities_checked=len(pattern_detections),
            violations_found=len(violations),
            violations=violations,
            execution_time_ms=execution_time
        )


class MLModelConsistencyCheck(ConsistencyCheck):
    """Consistency checks for ML models and related entities"""
    
    async def execute(self, data_context: Dict[str, Any]) -> ConsistencyCheckResult:
        """Check ML model consistency"""
        start_time = asyncio.get_event_loop().time()
        violations = []
        
        ml_models = data_context.get("ml_models", [])
        model_versions = data_context.get("model_versions", [])
        model_deployments = data_context.get("model_deployments", [])
        model_inference_logs = data_context.get("model_inference_logs", [])
        
        # Create lookups
        model_lookup = {model["id"]: model for model in ml_models}
        version_lookup = {version["id"]: version for version in model_versions}
        
        # Check model versions consistency
        for version in model_versions:
            model_id = version.get("model_id")
            
            if model_id and model_id not in model_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.CROSS_TABLE,
                    severity=ConsistencyLevel.CRITICAL,
                    entity_type="model_versions",
                    entity_id=version.get("id", "unknown"),
                    related_entity_type="ml_models",
                    related_entity_id=model_id,
                    error_message=f"Model version references non-existent model {model_id}"
                ))
            
            # Check version number format consistency
            version_number = version.get("version_number", "")
            if version_number and not self._is_valid_version_format(version_number):
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.WARNING,
                    entity_type="model_versions",
                    entity_id=version.get("id", "unknown"),
                    expected_value="semantic version format (e.g., v1.0.0)",
                    actual_value=version_number,
                    error_message="Version number doesn't follow semantic versioning"
                ))
        
        # Check model deployments consistency
        for deployment in model_deployments:
            version_id = deployment.get("version_id")
            
            if version_id and version_id not in version_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.CROSS_TABLE,
                    severity=ConsistencyLevel.CRITICAL,
                    entity_type="model_deployments",
                    entity_id=deployment.get("id", "unknown"),
                    related_entity_type="model_versions",
                    related_entity_id=version_id,
                    error_message=f"Deployment references non-existent version {version_id}"
                ))
            
            # Check status and timestamp consistency
            status = deployment.get("status", "")
            deployed_at = deployment.get("deployed_at")
            
            if status == "active" and not deployed_at:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.COMPLETENESS,
                    severity=ConsistencyLevel.ERROR,
                    entity_type="model_deployments",
                    entity_id=deployment.get("id", "unknown"),
                    expected_value="deployed_at timestamp when active",
                    actual_value=f"status={status}, deployed_at={deployed_at}",
                    error_message="Active deployment missing deployment timestamp"
                ))
        
        # Check inference logs consistency
        for log in model_inference_logs:
            model_id = log.get("model_id")
            
            if model_id and model_id not in model_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.CROSS_TABLE,
                    severity=ConsistencyLevel.ERROR,
                    entity_type="model_inference_logs",
                    entity_id=log.get("id", "unknown"),
                    related_entity_type="ml_models",
                    related_entity_id=model_id,
                    error_message=f"Inference log references non-existent model {model_id}"
                ))
            
            # Check inference time reasonableness
            inference_time_ms = log.get("inference_time_ms", 0)
            if inference_time_ms > 300000:  # 5 minutes seems excessive
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.WARNING,
                    entity_type="model_inference_logs",
                    entity_id=log.get("id", "unknown"),
                    expected_value="< 300000 ms (5 minutes)",
                    actual_value=inference_time_ms,
                    error_message="Inference time seems excessive"
                ))
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        return ConsistencyCheckResult(
            check_id=self.check_id,
            check_name=self.check_name,
            total_entities_checked=len(ml_models) + len(model_versions) + len(model_deployments) + len(model_inference_logs),
            violations_found=len(violations),
            violations=violations,
            execution_time_ms=execution_time
        )
    
    def _is_valid_version_format(self, version: str) -> bool:
        """Check if version follows semantic versioning"""
        import re
        pattern = r"^v?\d+\.\d+\.\d+(-[a-zA-Z0-9]+)?$"
        return bool(re.match(pattern, version))


class ContentPerformanceConsistencyCheck(ConsistencyCheck):
    """Consistency checks for content performance metrics"""
    
    async def execute(self, data_context: Dict[str, Any]) -> ConsistencyCheckResult:
        """Check content performance consistency"""
        start_time = asyncio.get_event_loop().time()
        violations = []
        
        content_performance = data_context.get("content_performance", [])
        videos = data_context.get("videos", [])
        
        # Create video lookup
        video_lookup = {video["id"]: video for video in videos}
        
        for performance in content_performance:
            video_id = performance.get("video_id")
            
            # Check 1: Video reference exists
            if video_id and video_id not in video_lookup:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.CROSS_TABLE,
                    severity=ConsistencyLevel.CRITICAL,
                    entity_type="content_performance",
                    entity_id=performance.get("id", "unknown"),
                    related_entity_type="videos",
                    related_entity_id=video_id,
                    error_message=f"Performance record references non-existent video {video_id}"
                ))
            
            # Check 2: Metrics logical consistency
            views = performance.get("views", 0)
            likes = performance.get("likes", 0)
            shares = performance.get("shares", 0)
            comments = performance.get("comments", 0)
            
            # Engagement metrics shouldn't exceed views
            if likes > views:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.WARNING,
                    entity_type="content_performance",
                    entity_id=performance.get("id", "unknown"),
                    expected_value=f"<= {views} views",
                    actual_value=f"{likes} likes",
                    error_message="Likes exceed views count"
                ))
            
            if shares > views:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.WARNING,
                    entity_type="content_performance",
                    entity_id=performance.get("id", "unknown"),
                    expected_value=f"<= {views} views",
                    actual_value=f"{shares} shares",
                    error_message="Shares exceed views count"
                ))
            
            if comments > views:
                violations.append(ConsistencyViolation(
                    check_id=self.check_id,
                    check_name=self.check_name,
                    check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                    severity=ConsistencyLevel.WARNING,
                    entity_type="content_performance",
                    entity_id=performance.get("id", "unknown"),
                    expected_value=f"<= {views} views",
                    actual_value=f"{comments} comments",
                    error_message="Comments exceed views count"
                ))
            
            # Check 3: Engagement rate calculation
            engagement_rate = performance.get("engagement_rate", 0)
            if views > 0:
                calculated_engagement = (likes + shares + comments) / views
                if abs(engagement_rate - calculated_engagement) > 0.01:  # 1% tolerance
                    violations.append(ConsistencyViolation(
                        check_id=self.check_id,
                        check_name=self.check_name,
                        check_type=ConsistencyCheckType.BUSINESS_LOGIC,
                        severity=ConsistencyLevel.WARNING,
                        entity_type="content_performance",
                        entity_id=performance.get("id", "unknown"),
                        expected_value=calculated_engagement,
                        actual_value=engagement_rate,
                        error_message="Engagement rate doesn't match calculated value"
                    ))
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        return ConsistencyCheckResult(
            check_id=self.check_id,
            check_name=self.check_name,
            total_entities_checked=len(content_performance),
            violations_found=len(violations),
            violations=violations,
            execution_time_ms=execution_time
        )


class ConsistencyCheckOrchestrator:
    """Orchestrates and manages all consistency checks"""
    
    def __init__(self):
        self.checks: List[ConsistencyCheck] = []
        self.execution_history: List[Dict[str, Any]] = []
        self._initialize_default_checks()
    
    def _initialize_default_checks(self):
        """Initialize default consistency checks"""
        
        # Video analysis checks
        self.checks.append(VideoSegmentConsistencyCheck(
            check_id="video_segment_consistency",
            check_name="Video Segment Consistency",
            check_type=ConsistencyCheckType.CROSS_TABLE,
            severity=ConsistencyLevel.ERROR,
            description="Ensures video segments have valid references and time ranges"
        ))
        
        self.checks.append(SceneAnalysisConsistencyCheck(
            check_id="scene_analysis_consistency",
            check_name="Scene Analysis Consistency",
            check_type=ConsistencyCheckType.BUSINESS_LOGIC,
            severity=ConsistencyLevel.WARNING,
            description="Validates scene analysis data consistency"
        ))
        
        self.checks.append(AudioAnalysisConsistencyCheck(
            check_id="audio_analysis_consistency",
            check_name="Audio Analysis Consistency",
            check_type=ConsistencyCheckType.BUSINESS_LOGIC,
            severity=ConsistencyLevel.WARNING,
            description="Ensures audio analysis data consistency"
        ))
        
        # Pattern recognition checks
        self.checks.append(PatternDetectionConsistencyCheck(
            check_id="pattern_detection_consistency", 
            check_name="Pattern Detection Consistency",
            check_type=ConsistencyCheckType.CROSS_TABLE,
            severity=ConsistencyLevel.ERROR,
            description="Validates pattern detection references and timestamps"
        ))
        
        # ML model checks
        self.checks.append(MLModelConsistencyCheck(
            check_id="ml_model_consistency",
            check_name="ML Model Ecosystem Consistency",
            check_type=ConsistencyCheckType.CROSS_TABLE,
            severity=ConsistencyLevel.ERROR,
            description="Ensures ML model, version, and deployment consistency"
        ))
        
        # Content performance checks
        self.checks.append(ContentPerformanceConsistencyCheck(
            check_id="content_performance_consistency",
            check_name="Content Performance Consistency",
            check_type=ConsistencyCheckType.BUSINESS_LOGIC,
            severity=ConsistencyLevel.WARNING,
            description="Validates content performance metrics consistency"
        ))
    
    def add_check(self, check: ConsistencyCheck):
        """Add a custom consistency check"""
        self.checks.append(check)
    
    def remove_check(self, check_id: str):
        """Remove a consistency check by ID"""
        self.checks = [check for check in self.checks if check.check_id != check_id]
    
    async def run_all_checks(self, data_context: Dict[str, Any]) -> Dict[str, Any]:
        """Run all consistency checks"""
        start_time = asyncio.get_event_loop().time()
        
        results = []
        all_violations = []
        
        for check in self.checks:
            try:
                result = await check.execute(data_context)
                results.append(result)
                all_violations.extend(result.violations)
                
                logger.info(f"Consistency check {check.check_id} completed: "
                          f"{result.violations_found} violations found")
                          
            except Exception as e:
                logger.error(f"Error executing consistency check {check.check_id}: {e}")
                results.append(ConsistencyCheckResult(
                    check_id=check.check_id,
                    check_name=check.check_name,
                    total_entities_checked=0,
                    violations_found=0,
                    success=False,
                    error_message=str(e)
                ))
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        # Analyze violations by severity
        violation_summary = self._analyze_violations(all_violations)
        
        summary = {
            "execution_timestamp": datetime.now().isoformat(),
            "total_checks_run": len(self.checks),
            "successful_checks": len([r for r in results if r.success]),
            "failed_checks": len([r for r in results if not r.success]),
            "total_violations": len(all_violations),
            "execution_time_ms": execution_time,
            "violation_summary": violation_summary,
            "check_results": [self._result_to_dict(result) for result in results],
            "violations": [violation.to_dict() for violation in all_violations]
        }
        
        # Store in execution history
        self.execution_history.append(summary)
        
        return summary
    
    async def run_specific_checks(self, check_ids: List[str], 
                                 data_context: Dict[str, Any]) -> Dict[str, Any]:
        """Run specific consistency checks by ID"""
        target_checks = [check for check in self.checks if check.check_id in check_ids]
        
        if not target_checks:
            return {"error": "No matching checks found", "requested_ids": check_ids}
        
        # Temporarily replace checks list
        original_checks = self.checks
        self.checks = target_checks
        
        try:
            result = await self.run_all_checks(data_context)
            result["requested_check_ids"] = check_ids
            return result
        finally:
            self.checks = original_checks
    
    def _analyze_violations(self, violations: List[ConsistencyViolation]) -> Dict[str, Any]:
        """Analyze violations and create summary"""
        if not violations:
            return {
                "by_severity": {},
                "by_entity_type": {},
                "by_check_type": {},
                "most_common_violations": []
            }
        
        # Group by severity
        by_severity = Counter(violation.severity.value for violation in violations)
        
        # Group by entity type
        by_entity_type = Counter(violation.entity_type for violation in violations)
        
        # Group by check type
        by_check_type = Counter(violation.check_type.value for violation in violations)
        
        # Most common violation patterns
        violation_patterns = Counter(
            f"{violation.check_name}:{violation.entity_type}" 
            for violation in violations
        )
        most_common = violation_patterns.most_common(5)
        
        return {
            "by_severity": dict(by_severity),
            "by_entity_type": dict(by_entity_type),
            "by_check_type": dict(by_check_type),
            "most_common_violations": [
                {"pattern": pattern, "count": count} 
                for pattern, count in most_common
            ]
        }
    
    def _result_to_dict(self, result: ConsistencyCheckResult) -> Dict[str, Any]:
        """Convert result to dictionary"""
        return {
            "check_id": result.check_id,
            "check_name": result.check_name,
            "total_entities_checked": result.total_entities_checked,
            "violations_found": result.violations_found,
            "execution_time_ms": result.execution_time_ms,
            "success": result.success,
            "error_message": result.error_message
        }
    
    def get_execution_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent execution history"""
        return self.execution_history[-limit:]
    
    def get_violation_trends(self, time_window_hours: int = 24) -> Dict[str, Any]:
        """Analyze violation trends over time"""
        cutoff_time = datetime.now() - timedelta(hours=time_window_hours)
        
        recent_executions = [
            execution for execution in self.execution_history
            if datetime.fromisoformat(execution["execution_timestamp"]) >= cutoff_time
        ]
        
        if not recent_executions:
            return {"message": "No recent executions found"}
        
        # Calculate trends
        violation_counts = [exec["total_violations"] for exec in recent_executions]
        severity_trends = defaultdict(list)
        
        for execution in recent_executions:
            for severity, count in execution["violation_summary"]["by_severity"].items():
                severity_trends[severity].append(count)
        
        return {
            "time_window_hours": time_window_hours,
            "total_executions": len(recent_executions),
            "avg_violations_per_execution": statistics.mean(violation_counts) if violation_counts else 0,
            "violation_trend": "increasing" if len(violation_counts) >= 2 and violation_counts[-1] > violation_counts[0] else "stable",
            "severity_trends": {
                severity: {
                    "avg_count": statistics.mean(counts) if counts else 0,
                    "trend": "increasing" if len(counts) >= 2 and counts[-1] > counts[0] else "stable"
                }
                for severity, counts in severity_trends.items()
            }
        }


# Global orchestrator instance
_consistency_orchestrator = None

def get_consistency_orchestrator() -> ConsistencyCheckOrchestrator:
    """Get global consistency check orchestrator"""
    global _consistency_orchestrator
    if _consistency_orchestrator is None:
        _consistency_orchestrator = ConsistencyCheckOrchestrator()
    return _consistency_orchestrator


# Convenience functions
async def run_consistency_checks(data_context: Dict[str, Any]) -> Dict[str, Any]:
    """Run all consistency checks with provided data context"""
    orchestrator = get_consistency_orchestrator()
    return await orchestrator.run_all_checks(data_context)


async def run_critical_consistency_checks(data_context: Dict[str, Any]) -> Dict[str, Any]:
    """Run only critical consistency checks"""
    orchestrator = get_consistency_orchestrator()
    critical_check_ids = [
        check.check_id for check in orchestrator.checks 
        if check.severity == ConsistencyLevel.CRITICAL
    ]
    return await orchestrator.run_specific_checks(critical_check_ids, data_context)


def get_consistency_violation_summary() -> Dict[str, Any]:
    """Get summary of recent consistency violations"""
    orchestrator = get_consistency_orchestrator()
    return orchestrator.get_violation_trends(time_window_hours=24)
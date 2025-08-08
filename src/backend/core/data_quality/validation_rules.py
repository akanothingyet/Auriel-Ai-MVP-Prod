"""
Data Validation Rules Framework (Phase 9.2.1)
Claude #4 - Data Quality Framework

Defines comprehensive data validation rules for all database schemas and API inputs
across the Auriel AI MVP system, ensuring data integrity and quality at all levels.
"""

import re
import uuid
from typing import Dict, List, Any, Optional, Union, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json


class ValidationSeverity(Enum):
    """Validation rule severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ValidationType(Enum):
    """Types of validation rules"""
    NOT_NULL = "not_null"
    DATA_TYPE = "data_type"
    RANGE = "range"
    LENGTH = "length"
    FORMAT = "format"
    ENUM = "enum"
    UNIQUE = "unique"
    REFERENCE = "reference"
    CUSTOM = "custom"
    BUSINESS_LOGIC = "business_logic"


@dataclass
class ValidationRule:
    """Individual validation rule definition"""
    rule_id: str
    rule_name: str
    validation_type: ValidationType
    severity: ValidationSeverity
    field_path: str  # dot notation for nested fields, e.g., "user.profile.email"
    parameters: Dict[str, Any] = field(default_factory=dict)
    error_message: str = ""
    description: str = ""
    enabled: bool = True
    custom_validator: Optional[Callable] = None
    
    def __post_init__(self):
        if not self.error_message:
            self.error_message = f"Validation failed for {self.field_path}: {self.rule_name}"


@dataclass
class ValidationSchema:
    """Collection of validation rules for a specific entity/table"""
    schema_name: str
    description: str
    rules: List[ValidationRule] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_rule(self, rule: ValidationRule):
        """Add validation rule to schema"""
        self.rules.append(rule)
        
    def get_rules_by_field(self, field_path: str) -> List[ValidationRule]:
        """Get all rules for a specific field"""
        return [rule for rule in self.rules if rule.field_path == field_path]
        
    def get_rules_by_severity(self, severity: ValidationSeverity) -> List[ValidationRule]:
        """Get all rules of specific severity"""
        return [rule for rule in self.rules if rule.severity == severity]


class ValidationRuleRegistry:
    """Registry for all validation schemas and rules"""
    
    def __init__(self):
        self.schemas: Dict[str, ValidationSchema] = {}
        self._initialize_core_schemas()
    
    def _initialize_core_schemas(self):
        """Initialize validation schemas for core database entities"""
        
        # Video Analysis Collections
        self._setup_video_segments_validation()
        self._setup_scene_analysis_validation()
        self._setup_audio_analysis_validation()
        self._setup_motion_analysis_validation()
        self._setup_content_moderation_validation()
        
        # Pattern Recognition Collections
        self._setup_pattern_library_validation()
        self._setup_pattern_detections_validation()
        self._setup_pattern_combinations_validation()
        self._setup_pattern_learning_validation()
        
        # ML Model Management Collections
        self._setup_ml_models_validation()
        self._setup_model_versions_validation()
        self._setup_model_deployments_validation()
        self._setup_model_experiments_validation()
        self._setup_model_inference_logs_validation()
        self._setup_model_feedback_validation()
        
        # User Feedback and Analytics Collections
        self._setup_user_analytics_validation()
        self._setup_content_performance_validation()
        self._setup_user_preferences_validation()
        self._setup_feedback_surveys_validation()
        
        # Platform Optimization Collections
        self._setup_resource_optimization_validation()
        self._setup_platform_health_metrics_validation()
        self._setup_performance_benchmarks_validation()
        
        # API Input Validation
        self._setup_api_validation_schemas()
    
    def _setup_video_segments_validation(self):
        """Setup validation for video_segments table"""
        schema = ValidationSchema(
            schema_name="video_segments",
            description="Video segment temporal analysis validation"
        )
        
        # Primary key validation
        schema.add_rule(ValidationRule(
            rule_id="vs_id_not_null",
            rule_name="ID Not Null",
            validation_type=ValidationType.NOT_NULL,
            severity=ValidationSeverity.CRITICAL,
            field_path="id",
            error_message="Video segment ID cannot be null"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="vs_id_uuid_format",
            rule_name="ID UUID Format",
            validation_type=ValidationType.FORMAT,
            severity=ValidationSeverity.CRITICAL,
            field_path="id",
            parameters={"pattern": r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"},
            error_message="Video segment ID must be valid UUID format"
        ))
        
        # Foreign key validation
        schema.add_rule(ValidationRule(
            rule_id="vs_video_id_not_null",
            rule_name="Video ID Not Null",
            validation_type=ValidationType.NOT_NULL,
            severity=ValidationSeverity.CRITICAL,
            field_path="video_id",
            error_message="Video ID reference cannot be null"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="vs_video_id_reference",
            rule_name="Video ID Reference Exists",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="video_id",
            parameters={"reference_table": "videos", "reference_field": "id"},
            error_message="Video ID must reference existing video"
        ))
        
        # Time validation
        schema.add_rule(ValidationRule(
            rule_id="vs_segment_number_positive",
            rule_name="Segment Number Positive",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.ERROR,
            field_path="segment_number",
            parameters={"min_value": 1, "max_value": 10000},
            error_message="Segment number must be positive integer between 1 and 10000"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="vs_start_time_non_negative",
            rule_name="Start Time Non-negative",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.ERROR,
            field_path="start_time_ms",
            parameters={"min_value": 0, "max_value": 86400000},  # 24 hours max
            error_message="Start time must be non-negative and within 24 hours"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="vs_end_time_greater_than_start",
            rule_name="End Time Greater Than Start",
            validation_type=ValidationType.BUSINESS_LOGIC,
            severity=ValidationSeverity.ERROR,
            field_path="end_time_ms",
            custom_validator=lambda data: data.get("end_time_ms", 0) > data.get("start_time_ms", 0),
            error_message="End time must be greater than start time"
        ))
        
        # Segment type validation
        schema.add_rule(ValidationRule(
            rule_id="vs_segment_type_enum",
            rule_name="Segment Type Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.ERROR,
            field_path="segment_type",
            parameters={"allowed_values": ["intro", "main_content", "outro", "transition", "highlight"]},
            error_message="Segment type must be one of: intro, main_content, outro, transition, highlight"
        ))
        
        # Engagement score validation
        schema.add_rule(ValidationRule(
            rule_id="vs_engagement_score_range",
            rule_name="Engagement Score Valid Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="engagement_score",
            parameters={"min_value": 0.0, "max_value": 1.0},
            error_message="Engagement score must be between 0.0 and 1.0"
        ))
        
        # JSON field validation
        schema.add_rule(ValidationRule(
            rule_id="vs_content_classification_json",
            rule_name="Content Classification Valid JSON",
            validation_type=ValidationType.FORMAT,
            severity=ValidationSeverity.WARNING,
            field_path="content_classification",
            parameters={"format_type": "json"},
            error_message="Content classification must be valid JSON"
        ))
        
        # File path validation
        schema.add_rule(ValidationRule(
            rule_id="vs_thumbnail_path_length",
            rule_name="Thumbnail Path Length",
            validation_type=ValidationType.LENGTH,
            severity=ValidationSeverity.WARNING,
            field_path="thumbnail_path",
            parameters={"max_length": 500},
            error_message="Thumbnail path must not exceed 500 characters"
        ))
        
        self.schemas["video_segments"] = schema
    
    def _setup_scene_analysis_validation(self):
        """Setup validation for scene_analysis table"""
        schema = ValidationSchema(
            schema_name="scene_analysis",
            description="Scene-level analysis validation"
        )
        
        # Core field validations
        schema.add_rule(ValidationRule(
            rule_id="sa_id_not_null",
            rule_name="ID Not Null",
            validation_type=ValidationType.NOT_NULL,
            severity=ValidationSeverity.CRITICAL,
            field_path="id"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="sa_segment_id_reference",
            rule_name="Segment ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="segment_id",
            parameters={"reference_table": "video_segments", "reference_field": "id"},
            error_message="Segment ID must reference existing video segment"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="sa_scene_type_enum",
            rule_name="Scene Type Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.ERROR,
            field_path="scene_type",
            parameters={"allowed_values": [
                "action", "dialogue", "montage", "establishing", "transition",
                "climax", "resolution", "exposition", "flashback", "dream_sequence"
            ]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="sa_lighting_conditions_enum",
            rule_name="Lighting Conditions Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="lighting_conditions",
            parameters={"allowed_values": ["bright", "dark", "natural", "artificial", "mixed", "unknown"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="sa_detected_faces_range",
            rule_name="Detected Faces Valid Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="detected_faces",
            parameters={"min_value": 0, "max_value": 100},
            error_message="Detected faces count must be between 0 and 100"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="sa_viral_potential_range",
            rule_name="Viral Potential Score Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="viral_potential_score",
            parameters={"min_value": 0.0, "max_value": 1.0}
        ))
        
        self.schemas["scene_analysis"] = schema
    
    def _setup_audio_analysis_validation(self):
        """Setup validation for audio_analysis table"""
        schema = ValidationSchema(
            schema_name="audio_analysis",
            description="Audio analysis validation"
        )
        
        # Core validations
        schema.add_rule(ValidationRule(
            rule_id="aa_video_id_reference",
            rule_name="Video ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="video_id",
            parameters={"reference_table": "videos", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="aa_analysis_type_enum",
            rule_name="Analysis Type Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.ERROR,
            field_path="analysis_type",
            parameters={"allowed_values": ["full_video", "segment", "clip"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="aa_sample_rate_range",
            rule_name="Sample Rate Valid Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="sample_rate",
            parameters={"min_value": 8000, "max_value": 192000},
            error_message="Sample rate must be between 8kHz and 192kHz"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="aa_channels_range",
            rule_name="Audio Channels Valid Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="channels",
            parameters={"min_value": 1, "max_value": 8},
            error_message="Audio channels must be between 1 and 8"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="aa_duration_positive",
            rule_name="Duration Positive",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.ERROR,
            field_path="duration_ms",
            parameters={"min_value": 1, "max_value": 86400000}
        ))
        
        # Quality score validations
        for score_field in ["audio_quality_score", "speech_clarity_score", "music_match_score"]:
            schema.add_rule(ValidationRule(
                rule_id=f"aa_{score_field}_range",
                rule_name=f"{score_field.replace('_', ' ').title()} Range",
                validation_type=ValidationType.RANGE,
                severity=ValidationSeverity.WARNING,
                field_path=score_field,
                parameters={"min_value": 0.0, "max_value": 1.0}
            ))
        
        schema.add_rule(ValidationRule(
            rule_id="aa_language_format",
            rule_name="Language Code Format",
            validation_type=ValidationType.FORMAT,
            severity=ValidationSeverity.WARNING,
            field_path="language_detected",
            parameters={"pattern": r"^[a-z]{2}(-[A-Z]{2})?$"},
            error_message="Language code must be ISO 639-1 format (e.g., 'en', 'en-US')"
        ))
        
        self.schemas["audio_analysis"] = schema
    
    def _setup_motion_analysis_validation(self):
        """Setup validation for motion_analysis table"""
        schema = ValidationSchema(
            schema_name="motion_analysis", 
            description="Motion analysis validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="ma_video_id_reference",
            rule_name="Video ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="video_id",
            parameters={"reference_table": "videos", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ma_frame_range_valid",
            rule_name="Frame Range Valid",
            validation_type=ValidationType.BUSINESS_LOGIC,
            severity=ValidationSeverity.ERROR,
            field_path="frame_end",
            custom_validator=lambda data: data.get("frame_end", 0) > data.get("frame_start", 0),
            error_message="Frame end must be greater than frame start"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ma_fps_range",
            rule_name="FPS Valid Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="fps",
            parameters={"min_value": 1.0, "max_value": 240.0},
            error_message="FPS must be between 1 and 240"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ma_motion_type_enum",
            rule_name="Motion Type Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.ERROR,
            field_path="motion_type",
            parameters={"allowed_values": ["camera", "object", "scene", "composite"]}
        ))
        
        for score_field in ["motion_intensity", "camera_shake_score", "engagement_correlation"]:
            schema.add_rule(ValidationRule(
                rule_id=f"ma_{score_field}_range",
                rule_name=f"{score_field.replace('_', ' ').title()} Range",
                validation_type=ValidationType.RANGE,
                severity=ValidationSeverity.WARNING,
                field_path=score_field,
                parameters={"min_value": 0.0, "max_value": 1.0}
            ))
        
        self.schemas["motion_analysis"] = schema
    
    def _setup_content_moderation_validation(self):
        """Setup validation for content_moderation table"""
        schema = ValidationSchema(
            schema_name="content_moderation",
            description="Content moderation validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="cm_video_id_reference",
            rule_name="Video ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="video_id",
            parameters={"reference_table": "videos", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="cm_moderation_type_enum",
            rule_name="Moderation Type Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.ERROR,
            field_path="moderation_type",
            parameters={"allowed_values": ["automated", "manual", "platform_specific"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="cm_platform_enum",
            rule_name="Platform Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="platform",
            parameters={"allowed_values": ["youtube", "tiktok", "instagram", "general", "facebook", "twitter"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="cm_age_rating_enum",
            rule_name="Age Rating Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="age_rating",
            parameters={"allowed_values": ["G", "PG", "PG-13", "R", "NC-17", "UNRATED"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="cm_moderation_status_enum",
            rule_name="Moderation Status Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.ERROR,
            field_path="moderation_status",
            parameters={"allowed_values": ["pending", "approved", "rejected", "needs_edit", "under_review"]}
        ))
        
        # Safety score validations
        for score_field in ["safety_score", "violence_score", "adult_content_score", 
                           "hate_speech_score", "misinformation_score"]:
            schema.add_rule(ValidationRule(
                rule_id=f"cm_{score_field}_range",
                rule_name=f"{score_field.replace('_', ' ').title()} Range",
                validation_type=ValidationType.RANGE,
                severity=ValidationSeverity.WARNING,
                field_path=score_field,
                parameters={"min_value": 0.0, "max_value": 1.0}
            ))
        
        self.schemas["content_moderation"] = schema
    
    def _setup_pattern_library_validation(self):
        """Setup validation for pattern_library table"""
        schema = ValidationSchema(
            schema_name="pattern_library",
            description="Pattern library validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="pl_pattern_name_not_null",
            rule_name="Pattern Name Not Null",
            validation_type=ValidationType.NOT_NULL,
            severity=ValidationSeverity.ERROR,
            field_path="pattern_name"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pl_pattern_name_length",
            rule_name="Pattern Name Length",
            validation_type=ValidationType.LENGTH,
            severity=ValidationSeverity.WARNING,
            field_path="pattern_name",
            parameters={"min_length": 3, "max_length": 255}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pl_category_enum",
            rule_name="Category Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="category",
            parameters={"allowed_values": [
                "hook", "transition", "call_to_action", "engagement", "storytelling",
                "visual", "audio", "pacing", "emotional", "viral_mechanics"
            ]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pl_effectiveness_score_range",
            rule_name="Effectiveness Score Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="effectiveness_score",
            parameters={"min_value": 0.0, "max_value": 1.0}
        ))
        
        self.schemas["pattern_library"] = schema
    
    def _setup_pattern_detections_validation(self):
        """Setup validation for pattern_detections table"""
        schema = ValidationSchema(
            schema_name="pattern_detections",
            description="Pattern detection validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="pd_video_id_reference",
            rule_name="Video ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="video_id",
            parameters={"reference_table": "videos", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pd_pattern_id_reference",
            rule_name="Pattern ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="pattern_id",
            parameters={"reference_table": "pattern_library", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pd_confidence_score_range",
            rule_name="Confidence Score Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="confidence_score",
            parameters={"min_value": 0.0, "max_value": 1.0}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pd_timestamp_range_valid",
            rule_name="Timestamp Range Valid",
            validation_type=ValidationType.BUSINESS_LOGIC,
            severity=ValidationSeverity.ERROR,
            field_path="end_timestamp_ms",
            custom_validator=lambda data: (
                data.get("end_timestamp_ms", 0) >= data.get("start_timestamp_ms", 0)
            ),
            error_message="End timestamp must be >= start timestamp"
        ))
        
        self.schemas["pattern_detections"] = schema
    
    def _setup_pattern_combinations_validation(self):
        """Setup validation for pattern_combinations table"""
        schema = ValidationSchema(
            schema_name="pattern_combinations",
            description="Pattern combination validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="pc_combination_name_length",
            rule_name="Combination Name Length",
            validation_type=ValidationType.LENGTH,
            severity=ValidationSeverity.WARNING,
            field_path="combination_name",
            parameters={"min_length": 3, "max_length": 255}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pc_effectiveness_score_range",
            rule_name="Effectiveness Score Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="effectiveness_score",
            parameters={"min_value": 0.0, "max_value": 1.0}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pc_usage_count_positive",
            rule_name="Usage Count Non-negative",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="usage_count",
            parameters={"min_value": 0, "max_value": 1000000}
        ))
        
        self.schemas["pattern_combinations"] = schema
    
    def _setup_pattern_learning_validation(self):
        """Setup validation for pattern_learning table"""
        schema = ValidationSchema(
            schema_name="pattern_learning",
            description="Pattern learning validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="ple_pattern_id_reference",
            rule_name="Pattern ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="pattern_id",
            parameters={"reference_table": "pattern_library", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ple_learning_source_enum",
            rule_name="Learning Source Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="learning_source",
            parameters={"allowed_values": ["user_feedback", "performance_metrics", "ai_analysis", "a_b_testing"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ple_confidence_improvement_range",
            rule_name="Confidence Improvement Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="confidence_improvement",
            parameters={"min_value": -1.0, "max_value": 1.0}
        ))
        
        self.schemas["pattern_learning"] = schema
    
    def _setup_ml_models_validation(self):
        """Setup validation for ml_models table"""
        schema = ValidationSchema(
            schema_name="ml_models",
            description="ML models validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="ml_model_name_not_null",
            rule_name="Model Name Not Null",
            validation_type=ValidationType.NOT_NULL,
            severity=ValidationSeverity.ERROR,
            field_path="model_name"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ml_model_name_length",
            rule_name="Model Name Length",
            validation_type=ValidationType.LENGTH,
            severity=ValidationSeverity.WARNING,
            field_path="model_name",
            parameters={"min_length": 3, "max_length": 255}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ml_model_type_enum",
            rule_name="Model Type Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="model_type",
            parameters={"allowed_values": [
                "classification", "regression", "clustering", "neural_network",
                "transformer", "cnn", "rnn", "gan", "autoencoder", "custom"
            ]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ml_framework_enum",
            rule_name="Framework Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="framework",
            parameters={"allowed_values": [
                "tensorflow", "pytorch", "scikit-learn", "keras", "xgboost",
                "lightgbm", "huggingface", "onnx", "custom"
            ]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ml_accuracy_score_range",
            rule_name="Accuracy Score Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="accuracy_score",
            parameters={"min_value": 0.0, "max_value": 1.0}
        ))
        
        self.schemas["ml_models"] = schema
    
    def _setup_model_versions_validation(self):
        """Setup validation for model_versions table"""
        schema = ValidationSchema(
            schema_name="model_versions",
            description="Model versions validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="mv_model_id_reference",
            rule_name="Model ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="model_id",
            parameters={"reference_table": "ml_models", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="mv_version_number_format",
            rule_name="Version Number Format",
            validation_type=ValidationType.FORMAT,
            severity=ValidationSeverity.WARNING,
            field_path="version_number",
            parameters={"pattern": r"^v?\d+\.\d+\.\d+(-[a-zA-Z0-9]+)?$"},
            error_message="Version number must follow semantic versioning (e.g., v1.0.0, 1.2.3-beta)"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="mv_performance_metrics_range",
            rule_name="Performance Metrics Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="performance_metrics.accuracy",
            parameters={"min_value": 0.0, "max_value": 1.0}
        ))
        
        self.schemas["model_versions"] = schema
    
    def _setup_model_deployments_validation(self):
        """Setup validation for model_deployments table"""
        schema = ValidationSchema(
            schema_name="model_deployments",
            description="Model deployments validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="md_version_id_reference",
            rule_name="Version ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="version_id",
            parameters={"reference_table": "model_versions", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="md_environment_enum",
            rule_name="Environment Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.ERROR,
            field_path="environment",
            parameters={"allowed_values": ["development", "staging", "production", "testing"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="md_status_enum",
            rule_name="Status Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.ERROR,
            field_path="status",
            parameters={"allowed_values": ["deploying", "active", "inactive", "failed", "rollback"]}
        ))
        
        self.schemas["model_deployments"] = schema
    
    def _setup_model_experiments_validation(self):
        """Setup validation for model_experiments table"""
        schema = ValidationSchema(
            schema_name="model_experiments",
            description="Model experiments validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="me_model_id_reference",
            rule_name="Model ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="model_id",
            parameters={"reference_table": "ml_models", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="me_experiment_name_length",
            rule_name="Experiment Name Length",
            validation_type=ValidationType.LENGTH,
            severity=ValidationSeverity.WARNING,
            field_path="experiment_name",
            parameters={"min_length": 3, "max_length": 255}
        ))
        
        self.schemas["model_experiments"] = schema
    
    def _setup_model_inference_logs_validation(self):
        """Setup validation for model_inference_logs table"""
        schema = ValidationSchema(
            schema_name="model_inference_logs",
            description="Model inference logs validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="mil_model_id_reference",
            rule_name="Model ID Reference", 
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="model_id",
            parameters={"reference_table": "ml_models", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="mil_inference_time_positive",
            rule_name="Inference Time Positive",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="inference_time_ms",
            parameters={"min_value": 0, "max_value": 3600000}  # Max 1 hour
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="mil_confidence_score_range",
            rule_name="Confidence Score Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="confidence_score",
            parameters={"min_value": 0.0, "max_value": 1.0}
        ))
        
        self.schemas["model_inference_logs"] = schema
    
    def _setup_model_feedback_validation(self):
        """Setup validation for model_feedback table"""
        schema = ValidationSchema(
            schema_name="model_feedback",
            description="Model feedback validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="mf_model_id_reference",
            rule_name="Model ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="model_id",
            parameters={"reference_table": "ml_models", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="mf_feedback_type_enum",
            rule_name="Feedback Type Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="feedback_type",
            parameters={"allowed_values": ["accuracy", "performance", "bias", "fairness", "usability"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="mf_rating_range",
            rule_name="Rating Valid Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="rating",
            parameters={"min_value": 1, "max_value": 5}
        ))
        
        self.schemas["model_feedback"] = schema
    
    def _setup_user_analytics_validation(self):
        """Setup validation for user_analytics table"""
        schema = ValidationSchema(
            schema_name="user_analytics",
            description="User analytics validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="ua_user_id_reference",
            rule_name="User ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="user_id",
            parameters={"reference_table": "users", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ua_event_type_enum",
            rule_name="Event Type Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="event_type",
            parameters={"allowed_values": [
                "login", "logout", "video_upload", "video_analysis", "export",
                "settings_change", "feature_usage", "error", "performance"
            ]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ua_session_duration_positive",
            rule_name="Session Duration Positive",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="session_duration_ms",
            parameters={"min_value": 0, "max_value": 86400000}  # Max 24 hours
        ))
        
        self.schemas["user_analytics"] = schema
    
    def _setup_content_performance_validation(self):
        """Setup validation for content_performance table"""
        schema = ValidationSchema(
            schema_name="content_performance",
            description="Content performance validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="cp_video_id_reference",
            rule_name="Video ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="video_id",
            parameters={"reference_table": "videos", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="cp_platform_enum",
            rule_name="Platform Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="platform",
            parameters={"allowed_values": ["youtube", "tiktok", "instagram", "facebook", "twitter"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="cp_metrics_non_negative",
            rule_name="Metrics Non-negative",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="views",
            parameters={"min_value": 0, "max_value": 1000000000}
        ))
        
        for metric in ["likes", "shares", "comments", "saves"]:
            schema.add_rule(ValidationRule(
                rule_id=f"cp_{metric}_non_negative",
                rule_name=f"{metric.title()} Non-negative",
                validation_type=ValidationType.RANGE,
                severity=ValidationSeverity.WARNING,
                field_path=metric,
                parameters={"min_value": 0, "max_value": 100000000}
            ))
        
        self.schemas["content_performance"] = schema
    
    def _setup_user_preferences_validation(self):
        """Setup validation for user_preferences table"""
        schema = ValidationSchema(
            schema_name="user_preferences",
            description="User preferences validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="up_user_id_reference",
            rule_name="User ID Reference",
            validation_type=ValidationType.REFERENCE,
            severity=ValidationSeverity.CRITICAL,
            field_path="user_id",
            parameters={"reference_table": "users", "reference_field": "id"}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="up_preference_category_enum",
            rule_name="Preference Category Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="preference_category",
            parameters={"allowed_values": [
                "ui_theme", "analysis_settings", "export_format", "notifications",
                "privacy", "performance", "integrations"
            ]}
        ))
        
        self.schemas["user_preferences"] = schema
    
    def _setup_feedback_surveys_validation(self):
        """Setup validation for feedback_surveys table"""
        schema = ValidationSchema(
            schema_name="feedback_surveys",
            description="Feedback surveys validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="fs_survey_name_length",
            rule_name="Survey Name Length",
            validation_type=ValidationType.LENGTH,
            severity=ValidationSeverity.WARNING,
            field_path="survey_name",
            parameters={"min_length": 3, "max_length": 255}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="fs_status_enum",
            rule_name="Status Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="status",
            parameters={"allowed_values": ["draft", "active", "paused", "completed", "archived"]}
        ))
        
        self.schemas["feedback_surveys"] = schema
    
    def _setup_resource_optimization_validation(self):
        """Setup validation for resource_optimization table"""
        schema = ValidationSchema(
            schema_name="resource_optimization",
            description="Resource optimization validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="ro_resource_type_enum",
            rule_name="Resource Type Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="resource_type", 
            parameters={"allowed_values": ["cpu", "memory", "storage", "gpu", "network", "database"]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ro_utilization_range",
            rule_name="Utilization Percentage Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="current_utilization",
            parameters={"min_value": 0.0, "max_value": 100.0}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="ro_optimization_impact_range",
            rule_name="Optimization Impact Range",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="optimization_impact",
            parameters={"min_value": -100.0, "max_value": 100.0}
        ))
        
        self.schemas["resource_optimization"] = schema
    
    def _setup_platform_health_metrics_validation(self):
        """Setup validation for platform_health_metrics table"""
        schema = ValidationSchema(
            schema_name="platform_health_metrics",
            description="Platform health metrics validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="phm_metric_name_not_null",
            rule_name="Metric Name Not Null",
            validation_type=ValidationType.NOT_NULL,
            severity=ValidationSeverity.ERROR,
            field_path="metric_name"
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="phm_metric_category_enum",
            rule_name="Metric Category Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="metric_category",
            parameters={"allowed_values": [
                "performance", "availability", "security", "capacity", 
                "error_rate", "user_experience", "business"
            ]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="phm_value_numeric",
            rule_name="Value Numeric",
            validation_type=ValidationType.DATA_TYPE,
            severity=ValidationSeverity.ERROR,
            field_path="value",
            parameters={"expected_type": "float"}
        ))
        
        self.schemas["platform_health_metrics"] = schema
    
    def _setup_performance_benchmarks_validation(self):
        """Setup validation for performance_benchmarks table"""
        schema = ValidationSchema(
            schema_name="performance_benchmarks",
            description="Performance benchmarks validation"
        )
        
        schema.add_rule(ValidationRule(
            rule_id="pb_benchmark_name_length",
            rule_name="Benchmark Name Length",
            validation_type=ValidationType.LENGTH,
            severity=ValidationSeverity.WARNING,
            field_path="benchmark_name",
            parameters={"min_length": 3, "max_length": 255}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pb_category_enum",
            rule_name="Category Valid Values",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.WARNING,
            field_path="category",
            parameters={"allowed_values": [
                "video_processing", "ml_inference", "database_query", 
                "api_response", "file_upload", "export_generation"
            ]}
        ))
        
        schema.add_rule(ValidationRule(
            rule_id="pb_execution_time_positive",
            rule_name="Execution Time Positive",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.WARNING,
            field_path="execution_time_ms",
            parameters={"min_value": 0, "max_value": 3600000}
        ))
        
        self.schemas["performance_benchmarks"] = schema
    
    def _setup_api_validation_schemas(self):
        """Setup validation schemas for API inputs"""
        
        # Video upload API validation
        video_upload_schema = ValidationSchema(
            schema_name="api_video_upload",
            description="Video upload API input validation"
        )
        
        video_upload_schema.add_rule(ValidationRule(
            rule_id="api_video_file_required",
            rule_name="Video File Required",
            validation_type=ValidationType.NOT_NULL,
            severity=ValidationSeverity.CRITICAL,
            field_path="video_file",
            error_message="Video file is required for upload"
        ))
        
        video_upload_schema.add_rule(ValidationRule(
            rule_id="api_video_file_size",
            rule_name="Video File Size Limit",
            validation_type=ValidationType.RANGE,
            severity=ValidationSeverity.ERROR,
            field_path="video_file.size",
            parameters={"min_value": 1024, "max_value": 2147483648},  # 1KB to 2GB
            error_message="Video file size must be between 1KB and 2GB"
        ))
        
        video_upload_schema.add_rule(ValidationRule(
            rule_id="api_video_format_enum",
            rule_name="Video Format Valid Types",
            validation_type=ValidationType.ENUM,
            severity=ValidationSeverity.ERROR,
            field_path="video_file.content_type",
            parameters={"allowed_values": [
                "video/mp4", "video/avi", "video/mov", "video/wmv", 
                "video/flv", "video/webm", "video/mkv"
            ]},
            error_message="Unsupported video format"
        ))
        
        video_upload_schema.add_rule(ValidationRule(
            rule_id="api_video_title_length",
            rule_name="Video Title Length",
            validation_type=ValidationType.LENGTH,
            severity=ValidationSeverity.WARNING,
            field_path="title",
            parameters={"min_length": 1, "max_length": 255}
        ))
        
        self.schemas["api_video_upload"] = video_upload_schema
        
        # User registration API validation
        user_registration_schema = ValidationSchema(
            schema_name="api_user_registration",
            description="User registration API input validation"
        )
        
        user_registration_schema.add_rule(ValidationRule(
            rule_id="api_email_required",
            rule_name="Email Required",
            validation_type=ValidationType.NOT_NULL,
            severity=ValidationSeverity.CRITICAL,
            field_path="email"
        ))
        
        user_registration_schema.add_rule(ValidationRule(
            rule_id="api_email_format",
            rule_name="Email Format Valid",
            validation_type=ValidationType.FORMAT,
            severity=ValidationSeverity.ERROR,
            field_path="email",
            parameters={"pattern": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"},
            error_message="Invalid email format"
        ))
        
        user_registration_schema.add_rule(ValidationRule(
            rule_id="api_password_complexity",
            rule_name="Password Complexity Requirements",
            validation_type=ValidationType.CUSTOM,
            severity=ValidationSeverity.ERROR,
            field_path="password",
            custom_validator=self._validate_password_complexity,
            error_message="Password must be at least 8 characters with uppercase, lowercase, number, and special character"
        ))
        
        self.schemas["api_user_registration"] = user_registration_schema
    
    def _validate_password_complexity(self, data: Dict[str, Any]) -> bool:
        """Custom validator for password complexity"""
        password = data.get("password", "")
        
        if len(password) < 8:
            return False
            
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
        
        return has_upper and has_lower and has_digit and has_special
    
    def register_schema(self, schema: ValidationSchema):
        """Register a new validation schema"""
        self.schemas[schema.schema_name] = schema
    
    def get_schema(self, schema_name: str) -> Optional[ValidationSchema]:
        """Get validation schema by name"""
        return self.schemas.get(schema_name)
    
    def get_all_schemas(self) -> Dict[str, ValidationSchema]:
        """Get all registered schemas"""
        return self.schemas.copy()
    
    def get_schema_names(self) -> List[str]:
        """Get list of all schema names"""
        return list(self.schemas.keys())
    
    def validate_schema_completeness(self) -> Dict[str, Any]:
        """Validate that all required schemas are defined"""
        required_schemas = [
            # Video Analysis Collections
            "video_segments", "scene_analysis", "audio_analysis", 
            "motion_analysis", "content_moderation",
            
            # Pattern Recognition Collections
            "pattern_library", "pattern_detections", "pattern_combinations", "pattern_learning",
            
            # ML Model Management Collections
            "ml_models", "model_versions", "model_deployments", 
            "model_experiments", "model_inference_logs", "model_feedback",
            
            # User Feedback and Analytics Collections
            "user_analytics", "content_performance", "user_preferences", "feedback_surveys",
            
            # Platform Optimization Collections
            "resource_optimization", "platform_health_metrics", "performance_benchmarks",
            
            # API Validations
            "api_video_upload", "api_user_registration"
        ]
        
        missing_schemas = [name for name in required_schemas if name not in self.schemas]
        
        schema_stats = {}
        for name, schema in self.schemas.items():
            schema_stats[name] = {
                "total_rules": len(schema.rules),
                "critical_rules": len(schema.get_rules_by_severity(ValidationSeverity.CRITICAL)),
                "error_rules": len(schema.get_rules_by_severity(ValidationSeverity.ERROR)),
                "warning_rules": len(schema.get_rules_by_severity(ValidationSeverity.WARNING)),
                "info_rules": len(schema.get_rules_by_severity(ValidationSeverity.INFO))
            }
        
        return {
            "total_schemas": len(self.schemas),
            "required_schemas": len(required_schemas),
            "missing_schemas": missing_schemas,
            "schema_coverage": (len(self.schemas) / len(required_schemas)) * 100,
            "schema_statistics": schema_stats,
            "validation_completeness": len(missing_schemas) == 0
        }


# Global registry instance
_validation_registry = None

def get_validation_registry() -> ValidationRuleRegistry:
    """Get global validation rule registry"""
    global _validation_registry
    if _validation_registry is None:
        _validation_registry = ValidationRuleRegistry()
    return _validation_registry


# Convenience functions for common validation operations
def get_validation_rules_for_table(table_name: str) -> List[ValidationRule]:
    """Get all validation rules for a specific database table"""
    registry = get_validation_registry()
    schema = registry.get_schema(table_name)
    return schema.rules if schema else []


def get_critical_validation_rules() -> Dict[str, List[ValidationRule]]:
    """Get all critical validation rules grouped by schema"""
    registry = get_validation_registry()
    critical_rules = {}
    
    for schema_name, schema in registry.get_all_schemas().items():
        critical = schema.get_rules_by_severity(ValidationSeverity.CRITICAL)
        if critical:
            critical_rules[schema_name] = critical
    
    return critical_rules


def validate_schema_definition_completeness() -> Dict[str, Any]:
    """Validate that all required validation schemas are properly defined"""
    registry = get_validation_registry()
    return registry.validate_schema_completeness()
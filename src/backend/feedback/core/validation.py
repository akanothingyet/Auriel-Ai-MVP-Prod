"""
Validation utilities for feedback system inputs.
"""

import re
from typing import Any, Dict, List, Optional
from datetime import datetime
import json


def validate_rating(rating: int) -> None:
    """Validate a rating value.
    
    Args:
        rating: Rating value to validate
        
    Raises:
        ValueError: If rating is invalid
    """
    if not isinstance(rating, int):
        raise ValueError(f"Rating must be an integer, got {type(rating).__name__}")
    
    if rating < 1 or rating > 10:
        raise ValueError(f"Rating must be between 1 and 10, got {rating}")


def validate_video_clip_id(video_clip_id: str) -> None:
    """Validate a video clip ID.
    
    Args:
        video_clip_id: Video clip ID to validate
        
    Raises:
        ValueError: If ID is invalid
    """
    if not isinstance(video_clip_id, str):
        raise ValueError(f"Video clip ID must be a string, got {type(video_clip_id).__name__}")
    
    if not video_clip_id.strip():
        raise ValueError("Video clip ID cannot be empty")
    
    # Validate UUID format (basic check)
    uuid_pattern = re.compile(
        r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
        re.IGNORECASE
    )
    if not uuid_pattern.match(video_clip_id):
        raise ValueError(f"Invalid video clip ID format: {video_clip_id}")


def validate_platform(platform: str) -> None:
    """Validate a platform name.
    
    Args:
        platform: Platform name to validate
        
    Raises:
        ValueError: If platform is invalid
    """
    valid_platforms = {
        'youtube', 'tiktok', 'instagram', 'twitter', 'facebook',
        'twitch', 'reddit', 'snapchat', 'linkedin', 'custom'
    }
    
    if not isinstance(platform, str):
        raise ValueError(f"Platform must be a string, got {type(platform).__name__}")
    
    platform_lower = platform.lower()
    if platform_lower not in valid_platforms:
        raise ValueError(
            f"Invalid platform: {platform}. "
            f"Valid platforms: {', '.join(sorted(valid_platforms))}"
        )


def validate_metric_type(metric_type: str) -> None:
    """Validate a metric type.
    
    Args:
        metric_type: Metric type to validate
        
    Raises:
        ValueError: If metric type is invalid
    """
    valid_metric_types = {
        'views', 'likes', 'dislikes', 'shares', 'comments',
        'saves', 'impressions', 'reach', 'engagement_rate',
        'watch_time', 'completion_rate', 'click_through_rate',
        'conversion_rate', 'follower_growth', 'custom'
    }
    
    if not isinstance(metric_type, str):
        raise ValueError(f"Metric type must be a string, got {type(metric_type).__name__}")
    
    if metric_type.lower() not in valid_metric_types:
        raise ValueError(
            f"Invalid metric type: {metric_type}. "
            f"Valid types: {', '.join(sorted(valid_metric_types))}"
        )


def validate_metrics_dict(metrics: Dict[str, Any]) -> None:
    """Validate a metrics dictionary.
    
    Args:
        metrics: Dictionary of metrics to validate
        
    Raises:
        ValueError: If metrics are invalid
    """
    if not isinstance(metrics, dict):
        raise ValueError(f"Metrics must be a dictionary, got {type(metrics).__name__}")
    
    for key, value in metrics.items():
        if not isinstance(key, str):
            raise ValueError(f"Metric keys must be strings, got {type(key).__name__}")
        
        if not isinstance(value, (int, float)):
            raise ValueError(
                f"Metric values must be numeric, got {type(value).__name__} for key '{key}'"
            )
        
        if value < 0:
            raise ValueError(f"Metric values must be non-negative, got {value} for key '{key}'")


def validate_csv_data(data: List[Dict[str, Any]], required_fields: List[str]) -> None:
    """Validate CSV import data.
    
    Args:
        data: List of dictionaries from CSV
        required_fields: List of required field names
        
    Raises:
        ValueError: If data is invalid
    """
    if not isinstance(data, list):
        raise ValueError(f"CSV data must be a list, got {type(data).__name__}")
    
    if not data:
        raise ValueError("CSV data cannot be empty")
    
    for i, row in enumerate(data):
        if not isinstance(row, dict):
            raise ValueError(f"Row {i} must be a dictionary, got {type(row).__name__}")
        
        # Check required fields
        missing_fields = set(required_fields) - set(row.keys())
        if missing_fields:
            raise ValueError(
                f"Row {i} missing required fields: {', '.join(missing_fields)}"
            )


def validate_json_schema(data: Any, schema: Dict[str, Any]) -> None:
    """Validate JSON data against a simple schema.
    
    Args:
        data: JSON data to validate
        schema: Schema definition
        
    Raises:
        ValueError: If data doesn't match schema
    """
    # This is a simplified schema validator
    # For production, consider using jsonschema library
    
    if 'type' in schema:
        expected_type = schema['type']
        if expected_type == 'object' and not isinstance(data, dict):
            raise ValueError(f"Expected object, got {type(data).__name__}")
        elif expected_type == 'array' and not isinstance(data, list):
            raise ValueError(f"Expected array, got {type(data).__name__}")
        elif expected_type == 'string' and not isinstance(data, str):
            raise ValueError(f"Expected string, got {type(data).__name__}")
        elif expected_type == 'number' and not isinstance(data, (int, float)):
            raise ValueError(f"Expected number, got {type(data).__name__}")
    
    if 'required' in schema and isinstance(data, dict):
        missing = set(schema['required']) - set(data.keys())
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")
    
    if 'properties' in schema and isinstance(data, dict):
        for key, value in data.items():
            if key in schema['properties']:
                validate_json_schema(value, schema['properties'][key])


def sanitize_input(value: str) -> str:
    """Sanitize string input to prevent injection attacks.
    
    Args:
        value: Input string to sanitize
        
    Returns:
        Sanitized string
    """
    if not isinstance(value, str):
        return str(value)
    
    # Remove control characters and excessive whitespace
    value = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', value)
    value = ' '.join(value.split())
    
    # Limit length
    max_length = 10000
    if len(value) > max_length:
        value = value[:max_length]
    
    return value


def validate_date_range(start_date: datetime, end_date: datetime) -> None:
    """Validate a date range.
    
    Args:
        start_date: Start date
        end_date: End date
        
    Raises:
        ValueError: If date range is invalid
    """
    if not isinstance(start_date, datetime):
        raise ValueError(f"Start date must be datetime, got {type(start_date).__name__}")
    
    if not isinstance(end_date, datetime):
        raise ValueError(f"End date must be datetime, got {type(end_date).__name__}")
    
    if start_date > end_date:
        raise ValueError("Start date must be before or equal to end date")
    
    # Check for reasonable date range (e.g., not more than 5 years)
    max_days = 365 * 5
    if (end_date - start_date).days > max_days:
        raise ValueError(f"Date range cannot exceed {max_days} days")
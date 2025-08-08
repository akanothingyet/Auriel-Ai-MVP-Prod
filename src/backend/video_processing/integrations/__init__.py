"""
Video Processing Integrations
============================

Integration layer for the video processing pipeline that connects all components
including the Visual Learning System, providing seamless workflow orchestration
and enhanced video analysis capabilities.
"""

from .visual_learning_integration import (
    VisualLearningVideoIntegration,
    process_video_with_visual_learning
)
from .pipeline_orchestrator import (
    PipelineOrchestrator,
    ProcessingMode,
    ProcessingPriority,
    pipeline_orchestrator,
    process_video,
    get_processing_status,
    get_pipeline_health
)

__all__ = [
    # Visual Learning Integration
    'VisualLearningVideoIntegration',
    'process_video_with_visual_learning',
    
    # Pipeline Orchestrator
    'PipelineOrchestrator',
    'ProcessingMode',
    'ProcessingPriority',
    'pipeline_orchestrator',
    'process_video',
    'get_processing_status',
    'get_pipeline_health'
]

# Integration metadata
INTEGRATION_VERSION = "1.0.0"
SUPPORTED_PLATFORMS = ["tiktok", "instagram", "youtube", "general"]
SUPPORTED_FORMATS = ["mp4", "avi", "mov", "mkv", "webm", "wmv", "flv", "m4v"]

def get_integration_info():
    """Get information about the video processing integrations."""
    return {
        "version": INTEGRATION_VERSION,
        "supported_platforms": SUPPORTED_PLATFORMS,
        "supported_formats": SUPPORTED_FORMATS,
        "features": [
            "Visual Learning System integration",
            "Cross-platform video optimization",
            "Real-time performance prediction",
            "Automated visual enhancement",
            "Batch processing support",
            "Pipeline orchestration",
            "Health monitoring",
            "Progress tracking"
        ],
        "components": [
            "VisualLearningVideoIntegration",
            "PipelineOrchestrator",
            "Visual Learning API endpoints"
        ]
    }
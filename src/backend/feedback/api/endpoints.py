"""
API endpoints for feedback system.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging
from fastapi import APIRouter, HTTPException, Query, Body, Depends
from pydantic import BaseModel, Field, validator
from uuid import UUID

from ..input.rating_interface import RatingInterface
from ..input.multi_metric_forms import MultiMetricForms
from ..input.bulk_import import BulkPerformanceImporter
from ..input.manual_entry import ManualEntryInterface
from ..input.data_importers import CSVImporter, JSONImporter
from ..api.webhook_receivers import WebhookManager, WebhookProvider
from ..processing.realtime_pipeline import AsyncFeedbackProcessor
from ..analytics.trend_analysis import TrendAnalyzer
from ..analytics.outlier_detection import OutlierDetector
from ..triggers.learning_triggers import LearningTriggerManager
from ..integration.learning_integration import FeedbackLearningIntegration

logger = logging.getLogger(__name__)

# Create router
feedback_router = APIRouter(prefix="/api/feedback", tags=["feedback"])

# Initialize components
rating_interface = RatingInterface()
multi_metric_forms = MultiMetricForms()
bulk_importer = BulkPerformanceImporter()
manual_entry = ManualEntryInterface()
webhook_manager = WebhookManager()
async_processor = AsyncFeedbackProcessor()
trend_analyzer = TrendAnalyzer()
outlier_detector = OutlierDetector()
trigger_manager = LearningTriggerManager()
learning_integration = FeedbackLearningIntegration()


# Pydantic models for API
class RatingSubmission(BaseModel):
    """Rating submission model."""
    video_clip_id: UUID
    rating: int = Field(..., ge=1, le=10)
    user_id: Optional[str] = None
    comments: Optional[str] = None
    tags: Optional[List[str]] = None


class MultiMetricSubmission(BaseModel):
    """Multi-metric feedback submission."""
    video_clip_id: UUID
    template_name: str
    metrics: Dict[str, float]
    user_id: Optional[str] = None
    comments: Optional[str] = None
    tags: Optional[List[str]] = None
    custom_fields: Optional[Dict[str, Any]] = None


class PerformanceMetricData(BaseModel):
    """Performance metric data."""
    video_clip_id: UUID
    platform: str
    metrics: Dict[str, float]
    recorded_at: Optional[datetime] = None


class BulkImportRequest(BaseModel):
    """Bulk import request."""
    data: List[PerformanceMetricData]
    job_type: str = "api_import"
    validate_clips: bool = True


class WebhookRegistration(BaseModel):
    """Webhook registration request."""
    endpoint: str
    provider: str = "custom"
    secret: Optional[str] = None
    
    @validator('provider')
    def validate_provider(cls, v):
        valid_providers = [p.value for p in WebhookProvider]
        if v not in valid_providers:
            raise ValueError(f"Provider must be one of: {valid_providers}")
        return v


class ManualMetricEntry(BaseModel):
    """Manual metric entry."""
    video_clip_id: UUID
    platform: str
    metric_type: str
    value: float = Field(..., ge=0)
    recorded_at: Optional[datetime] = None
    normalize: bool = True


class TriggerRequest(BaseModel):
    """Manual trigger request."""
    reason: str
    user_id: Optional[str] = None
    force_retrain: bool = False


# Rating endpoints
@feedback_router.post("/ratings/submit")
async def submit_rating(rating: RatingSubmission) -> Dict[str, Any]:
    """Submit a quick rating for a video clip."""
    try:
        result = rating_interface.submit_rating(
            video_clip_id=str(rating.video_clip_id),
            rating=rating.rating,
            user_id=rating.user_id,
            comments=rating.comments,
            tags=rating.tags
        )
        
        # Process asynchronously
        await async_processor.process_feedback({
            'video_clip_id': str(rating.video_clip_id),
            'rating': rating.rating,
            'type': 'quick_rating'
        })
        
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Rating submission failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@feedback_router.get("/ratings/{video_clip_id}/average")
async def get_average_rating(video_clip_id: UUID) -> Dict[str, Any]:
    """Get average rating for a video clip."""
    try:
        avg_rating = rating_interface.get_average_rating(str(video_clip_id))
        distribution = rating_interface.get_rating_distribution(str(video_clip_id))
        
        return {
            'video_clip_id': str(video_clip_id),
            'average_rating': avg_rating,
            'rating_distribution': distribution,
            'total_ratings': sum(distribution.values()) if distribution else 0
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Multi-metric feedback endpoints
@feedback_router.post("/metrics/submit")
async def submit_multi_metrics(submission: MultiMetricSubmission) -> Dict[str, Any]:
    """Submit multi-metric feedback."""
    try:
        result = multi_metric_forms.submit_multi_metric_feedback(
            video_clip_id=str(submission.video_clip_id),
            template_name=submission.template_name,
            metrics=submission.metrics,
            user_id=submission.user_id,
            comments=submission.comments,
            tags=submission.tags,
            custom_fields=submission.custom_fields
        )
        
        # Process asynchronously
        await async_processor.process_feedback({
            'video_clip_id': str(submission.video_clip_id),
            'template': submission.template_name,
            'metrics': submission.metrics,
            'type': 'multi_metric'
        })
        
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@feedback_router.get("/metrics/templates")
async def list_metric_templates() -> Dict[str, Any]:
    """List available metric form templates."""
    templates = multi_metric_forms.list_templates()
    template_details = []
    
    for name in templates:
        template = multi_metric_forms.get_template(name)
        if template:
            template_details.append({
                'name': name,
                'metrics': [
                    {
                        'name': m['name'],
                        'type': m['type'],
                        'required': m['required'],
                        'description': m['description']
                    }
                    for m in template.metrics
                ]
            })
    
    return {
        'templates': template_details,
        'count': len(template_details)
    }


# Performance data endpoints
@feedback_router.post("/performance/import")
async def bulk_import_performance(request: BulkImportRequest) -> Dict[str, Any]:
    """Bulk import performance data."""
    try:
        # Convert to expected format
        import_data = [
            {
                'video_clip_id': str(item.video_clip_id),
                'platform': item.platform,
                'metrics': item.metrics,
                'recorded_at': item.recorded_at
            }
            for item in request.data
        ]
        
        result = bulk_importer.import_performance_data(
            import_data,
            job_type=request.job_type,
            validate_clips=request.validate_clips
        )
        
        # Process metrics asynchronously
        for item in import_data:
            for metric_type, value in item['metrics'].items():
                await async_processor.process_metric({
                    'video_clip_id': item['video_clip_id'],
                    'platform': item['platform'],
                    'metric_type': metric_type,
                    'value': value
                })
        
        return result
    except Exception as e:
        logger.error(f"Bulk import failed: {e}")
        raise HTTPException(status_code=500, detail="Import failed")


@feedback_router.get("/performance/import/{job_id}")
async def get_import_status(job_id: str) -> Dict[str, Any]:
    """Get status of an import job."""
    status = bulk_importer.get_import_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Import job not found")
    return status


@feedback_router.post("/performance/manual")
async def add_manual_metric(entry: ManualMetricEntry) -> Dict[str, Any]:
    """Manually add a performance metric."""
    try:
        result = manual_entry.add_performance_metric(
            video_clip_id=str(entry.video_clip_id),
            platform=entry.platform,
            metric_type=entry.metric_type,
            value=entry.value,
            recorded_at=entry.recorded_at,
            normalize=entry.normalize
        )
        
        # Process asynchronously
        await async_processor.process_metric({
            'video_clip_id': str(entry.video_clip_id),
            'platform': entry.platform,
            'metric_type': entry.metric_type,
            'value': entry.value,
            'metric_id': result.get('metric_id')
        })
        
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@feedback_router.get("/performance/{video_clip_id}")
async def get_video_metrics(
    video_clip_id: UUID,
    platform: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None)
) -> Dict[str, Any]:
    """Get all metrics for a video clip."""
    try:
        metrics = manual_entry.get_video_metrics(
            str(video_clip_id),
            platform,
            start_date,
            end_date
        )
        return {
            'video_clip_id': str(video_clip_id),
            'metrics': metrics,
            'count': len(metrics)
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Webhook endpoints
@feedback_router.post("/webhooks/register")
async def register_webhook(registration: WebhookRegistration) -> Dict[str, Any]:
    """Register a webhook endpoint."""
    try:
        webhook_url = webhook_manager.register_webhook(
            registration.endpoint,
            WebhookProvider(registration.provider),
            registration.secret
        )
        return {
            'status': 'registered',
            'webhook_url': webhook_url,
            'endpoint': registration.endpoint
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@feedback_router.get("/webhooks")
async def list_webhooks() -> Dict[str, Any]:
    """List all registered webhooks."""
    webhooks = webhook_manager.list_webhooks()
    return {
        'webhooks': webhooks,
        'count': len(webhooks)
    }


@feedback_router.post("/webhooks/{endpoint}")
async def process_webhook(
    endpoint: str,
    payload: Dict[str, Any] = Body(...),
    headers: Dict[str, str] = {}
) -> Dict[str, Any]:
    """Process incoming webhook data."""
    result = webhook_manager.process_webhook(endpoint, payload, headers)
    if result['status'] == 'error':
        raise HTTPException(status_code=400, detail=result['error'])
    return result


# Analytics endpoints
@feedback_router.get("/analytics/trends")
async def analyze_trends(
    platform: Optional[str] = Query(None),
    min_samples: int = Query(30, ge=10),
    time_window_days: int = Query(30, ge=1, le=365)
) -> Dict[str, Any]:
    """Analyze trending metrics."""
    try:
        trends = trend_analyzer.identify_trending_metrics(
            platform=platform,
            min_samples=min_samples,
            time_window_days=time_window_days
        )
        return {
            'trending_metrics': trends,
            'count': len(trends),
            'time_window_days': time_window_days
        }
    except Exception as e:
        logger.error(f"Trend analysis failed: {e}")
        raise HTTPException(status_code=500, detail="Analysis failed")


@feedback_router.get("/analytics/outliers/{platform}/{metric_type}")
async def detect_outliers(
    platform: str,
    metric_type: str,
    time_window_days: int = Query(30, ge=1, le=365)
) -> Dict[str, Any]:
    """Detect outliers in metrics."""
    try:
        analysis = outlier_detector.analyze_metric_outliers(
            platform=platform,
            metric_type=metric_type,
            time_window_days=time_window_days
        )
        return analysis
    except Exception as e:
        logger.error(f"Outlier detection failed: {e}")
        raise HTTPException(status_code=500, detail="Analysis failed")


# Learning trigger endpoints
@feedback_router.post("/triggers/manual")
async def trigger_manual_learning(request: TriggerRequest) -> Dict[str, Any]:
    """Manually trigger learning cycle."""
    try:
        # Fire manual trigger
        job_id = trigger_manager.manual_trigger(
            reason=request.reason,
            user_id=request.user_id
        )
        
        # Trigger learning integration
        learning_result = learning_integration.trigger_learning_cycle(
            trigger_reason=f"Manual: {request.reason}",
            force_retrain=request.force_retrain
        )
        
        return {
            'job_id': job_id,
            'status': 'triggered',
            'learning_result': learning_result
        }
    except Exception as e:
        logger.error(f"Manual trigger failed: {e}")
        raise HTTPException(status_code=500, detail="Trigger failed")


@feedback_router.get("/triggers/history")
async def get_trigger_history(
    trigger_name: Optional[str] = Query(None),
    days_back: int = Query(30, ge=1, le=365)
) -> Dict[str, Any]:
    """Get learning trigger history."""
    try:
        history = trigger_manager.get_trigger_history(
            trigger_name=trigger_name,
            days_back=days_back
        )
        return {
            'trigger_events': history,
            'count': len(history),
            'days_back': days_back
        }
    except Exception as e:
        logger.error(f"Failed to get trigger history: {e}")
        raise HTTPException(status_code=500, detail="Query failed")


# Learning insights endpoint
@feedback_router.get("/insights/learning")
async def get_learning_insights(
    time_window_days: int = Query(30, ge=1, le=365)
) -> Dict[str, Any]:
    """Get insights about learning from feedback."""
    try:
        insights = learning_integration.get_learning_insights(
            time_window_days=time_window_days
        )
        return insights
    except Exception as e:
        logger.error(f"Failed to get learning insights: {e}")
        raise HTTPException(status_code=500, detail="Analysis failed")


# Processing metrics endpoint
@feedback_router.get("/metrics/processing")
async def get_processing_metrics() -> Dict[str, Any]:
    """Get real-time processing metrics."""
    return async_processor.processor.get_metrics()


# Startup and shutdown events
async def startup_event():
    """Initialize async components on startup."""
    await async_processor.start()
    logger.info("Feedback API started")


async def shutdown_event():
    """Cleanup on shutdown."""
    await async_processor.stop()
    logger.info("Feedback API shutdown")
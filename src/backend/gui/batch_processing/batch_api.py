"""
Batch Processing API for GUI Integration
Cross-platform API layer for batch processing functionality
"""

from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
import asyncio
import logging
from typing import List, Dict, Optional, Any
from pathlib import Path
import uuid
from datetime import datetime
import json

# Import batch processing components
from backend.agents.ai_ml.batch_processing import IntelligentBatchProcessor

logger = logging.getLogger(__name__)

# Create blueprint
batch_api = Blueprint('batch_api', __name__)

# Global batch processor instance
batch_processor = None


def init_batch_processor(app):
    """Initialize batch processor with app config"""
    global batch_processor
    
    config = {
        'max_parallel_jobs': app.config.get('BATCH_MAX_PARALLEL', 4),
        'gpu_memory_fraction': app.config.get('BATCH_GPU_FRACTION', 0.8),
        'enable_cross_learning': app.config.get('BATCH_CROSS_LEARNING', True),
        'cache_size_gb': app.config.get('BATCH_CACHE_SIZE_GB', 10)
    }
    
    batch_processor = IntelligentBatchProcessor(**config)
    logger.info("Initialized batch processor with config: %s", config)


@batch_api.route('/batch/submit', methods=['POST'])
async def submit_batch():
    """
    Submit a batch of videos for processing
    
    Expected JSON payload:
    {
        "videos": ["path1", "path2", ...],
        "platform_target": "tiktok|youtube|instagram|general",
        "optimization_profile": "balanced|quality|speed",
        "priority": 0.0-1.0 (optional)
    }
    """
    try:
        data = request.get_json()
        
        # Validate input
        if not data or 'videos' not in data:
            return jsonify({'error': 'No videos provided'}), 400
            
        videos = data['videos']
        if not isinstance(videos, list) or len(videos) == 0:
            return jsonify({'error': 'Invalid video list'}), 400
            
        # Extract parameters
        platform_target = data.get('platform_target', 'general')
        optimization_profile = data.get('optimization_profile', 'balanced')
        priority = data.get('priority')
        
        # Validate video paths exist
        valid_videos = []
        for video_path in videos:
            if Path(video_path).exists():
                valid_videos.append(video_path)
            else:
                logger.warning(f"Video not found: {video_path}")
                
        if not valid_videos:
            return jsonify({'error': 'No valid video files found'}), 400
            
        # Submit batch
        batch_id = await batch_processor.submit_batch(
            valid_videos,
            platform_target=platform_target,
            optimization_profile=optimization_profile,
            priority_override=priority
        )
        
        return jsonify({
            'batch_id': batch_id,
            'status': 'submitted',
            'video_count': len(valid_videos),
            'platform_target': platform_target,
            'optimization_profile': optimization_profile
        }), 202
        
    except Exception as e:
        logger.error(f"Error submitting batch: {e}")
        return jsonify({'error': str(e)}), 500


@batch_api.route('/batch/status/<batch_id>', methods=['GET'])
async def get_batch_status(batch_id):
    """Get status of a batch processing job"""
    try:
        status = await batch_processor.get_batch_status(batch_id)
        
        if status is None:
            return jsonify({'error': 'Batch not found'}), 404
            
        return jsonify(status), 200
        
    except Exception as e:
        logger.error(f"Error getting batch status: {e}")
        return jsonify({'error': str(e)}), 500


@batch_api.route('/batch/list', methods=['GET'])
def list_batches():
    """List all batch jobs"""
    try:
        # Get active batches
        active_batches = []
        for job_id, job in batch_processor.active_jobs.items():
            active_batches.append({
                'id': job_id,
                'status': job.status,
                'progress': job.progress,
                'video_count': len(job.videos),
                'created_at': job.created_at.isoformat(),
                'platform_target': job.platform_target
            })
            
        # Get completed batches (last 10)
        completed_batches = []
        for job in batch_processor.completed_jobs[-10:]:
            completed_batches.append({
                'id': job.id,
                'status': job.status,
                'video_count': len(job.videos),
                'created_at': job.created_at.isoformat(),
                'platform_target': job.platform_target,
                'processing_time': job.results.get('processing_time', 0)
            })
            
        return jsonify({
            'active': active_batches,
            'completed': completed_batches,
            'queued': len(batch_processor.processing_queue)
        }), 200
        
    except Exception as e:
        logger.error(f"Error listing batches: {e}")
        return jsonify({'error': str(e)}), 500


@batch_api.route('/batch/cancel/<batch_id>', methods=['POST'])
async def cancel_batch(batch_id):
    """Cancel a batch processing job"""
    try:
        cancelled = await batch_processor.cancel_batch(batch_id)
        
        if not cancelled:
            return jsonify({'error': 'Batch not found or already completed'}), 404
            
        return jsonify({
            'batch_id': batch_id,
            'status': 'cancelled'
        }), 200
        
    except Exception as e:
        logger.error(f"Error cancelling batch: {e}")
        return jsonify({'error': str(e)}), 500


@batch_api.route('/batch/results/<batch_id>', methods=['GET'])
async def get_batch_results(batch_id):
    """Get detailed results for a completed batch"""
    try:
        status = await batch_processor.get_batch_status(batch_id)
        
        if status is None:
            return jsonify({'error': 'Batch not found'}), 404
            
        if status['status'] != 'completed':
            return jsonify({'error': 'Batch not completed'}), 400
            
        # Get detailed results
        results = status.get('results', {})
        
        # Format video results
        video_results = []
        for result in results.get('video_results', []):
            video_results.append({
                'video_path': result.video_path,
                'success_score': result.success_score,
                'patterns_detected': result.patterns_detected,
                'optimization_applied': result.optimization_applied,
                'processing_time': result.processing_time,
                'shared_insights': result.shared_insights
            })
            
        return jsonify({
            'batch_id': batch_id,
            'video_results': video_results,
            'batch_insights': results.get('batch_insights', {}),
            'processing_time': results.get('processing_time', 0),
            'shared_patterns': results.get('shared_patterns', [])
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting batch results: {e}")
        return jsonify({'error': str(e)}), 500


@batch_api.route('/batch/stats', methods=['GET'])
def get_batch_stats():
    """Get batch processing statistics"""
    try:
        # Get resource stats
        resource_stats = batch_processor.resource_optimizer.get_resource_stats()
        
        # Get cache stats
        cache_stats = batch_processor.cache_manager.get_cache_stats()
        
        # Get scheduler stats
        scheduler_stats = batch_processor.scheduler.get_scheduling_stats()
        
        # Get learning summary
        learning_summary = batch_processor.batch_learner.get_learning_summary()
        
        return jsonify({
            'resources': resource_stats,
            'cache': cache_stats,
            'scheduler': scheduler_stats,
            'learning': learning_summary,
            'active_jobs': len(batch_processor.active_jobs),
            'queued_jobs': len(batch_processor.processing_queue),
            'completed_jobs': len(batch_processor.completed_jobs)
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting batch stats: {e}")
        return jsonify({'error': str(e)}), 500


@batch_api.route('/batch/recommendations/<platform>', methods=['GET'])
def get_platform_recommendations(platform):
    """Get platform-specific recommendations based on learning"""
    try:
        content_type = request.args.get('content_type')
        
        recommendations = batch_processor.batch_learner.get_platform_recommendations(
            platform,
            content_type
        )
        
        return jsonify({
            'platform': platform,
            'content_type': content_type,
            'recommendations': recommendations
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        return jsonify({'error': str(e)}), 500


@batch_api.route('/batch/upload', methods=['POST'])
def upload_batch_videos():
    """
    Handle batch video uploads
    Returns list of uploaded file paths
    """
    try:
        if 'videos' not in request.files:
            return jsonify({'error': 'No videos provided'}), 400
            
        videos = request.files.getlist('videos')
        if not videos:
            return jsonify({'error': 'No videos selected'}), 400
            
        # Get upload directory
        upload_dir = Path(current_app.config['UPLOAD_FOLDER']) / 'batch' / str(uuid.uuid4())
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        uploaded_paths = []
        
        for video in videos:
            if video and allowed_file(video.filename):
                filename = secure_filename(video.filename)
                filepath = upload_dir / filename
                video.save(str(filepath))
                uploaded_paths.append(str(filepath))
                logger.info(f"Uploaded batch video: {filepath}")
            else:
                logger.warning(f"Invalid file: {video.filename}")
                
        if not uploaded_paths:
            return jsonify({'error': 'No valid videos uploaded'}), 400
            
        return jsonify({
            'uploaded_count': len(uploaded_paths),
            'video_paths': uploaded_paths,
            'batch_folder': str(upload_dir)
        }), 200
        
    except Exception as e:
        logger.error(f"Error uploading batch videos: {e}")
        return jsonify({'error': str(e)}), 500


@batch_api.route('/batch/series/detect', methods=['POST'])
async def detect_series():
    """
    Detect if videos form a series
    
    Expected JSON payload:
    {
        "videos": ["path1", "path2", ...]
    }
    """
    try:
        data = request.get_json()
        videos = data.get('videos', [])
        
        if not videos:
            return jsonify({'error': 'No videos provided'}), 400
            
        # Detect series
        series_info = await batch_processor.series_detector.detect_series(videos)
        
        return jsonify(series_info), 200
        
    except Exception as e:
        logger.error(f"Error detecting series: {e}")
        return jsonify({'error': str(e)}), 500


def allowed_file(filename):
    """Check if file extension is allowed"""
    if not filename:
        return False
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


# WebSocket support for real-time updates
async def send_batch_update(batch_id: str, update_type: str, data: Dict[str, Any]):
    """Send real-time update via WebSocket"""
    # This would integrate with Socket.IO or similar
    # For now, it's a placeholder
    logger.debug(f"Batch update for {batch_id}: {update_type} - {data}")


# Export the blueprint and initialization function
__all__ = ['batch_api', 'init_batch_processor']
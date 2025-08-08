"""
Master Production GUI - Checkpoint 1.17
=======================================

Unified production interface that consolidates all 16 AI intelligence systems
with cross-platform support for Linux, Windows, macOS, and mobile.
"""

import asyncio
import logging
import os
import sys
import json
import uuid
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from werkzeug.utils import secure_filename
import threading

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from backend.agents.ai_ml.orchestration.ai_orchestration_engine import (
    AIOrchestrationEngine,
    ProcessingRequest,
    ProcessingResult,
    AISystemType,
    ProcessingPriority
)
from backend.core.platform.detector import PlatformDetector
from backend.core.security.audit_logger import get_audit_logger

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask app setup
app = Flask(__name__)
app.config['SECRET_KEY'] = 'auriel-ai-master-interface'
CORS(app, origins=["*"])
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Configuration
app.config['UPLOAD_FOLDER'] = str(project_root / 'data' / 'uploads')
app.config['PROCESSED_FOLDER'] = str(project_root / 'data' / 'processed')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024 * 1024  # 5GB max file size
app.config['ALLOWED_EXTENSIONS'] = {'mp4', 'avi', 'mov', 'mkv', 'wmv', 'flv', 'webm', 'm4v', '3gp'}

# Ensure folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

# Initialize core components
platform_detector = PlatformDetector()
audit_logger = get_audit_logger()
orchestration_engine = AIOrchestrationEngine()

# Global state
active_jobs: Dict[str, Dict[str, Any]] = {}
connected_clients: Dict[str, str] = {}  # socket_id -> job_id mapping

logger.info(f"Master GUI initialized on {platform_detector.current_platform.value}")


def allowed_file(filename: str) -> bool:
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def get_default_ai_systems() -> List[AISystemType]:
    """Get default AI systems for processing."""
    return [
        AISystemType.INTAKE,
        AISystemType.CLIP_SELECTION,
        AISystemType.FACE_EMOTION,
        AISystemType.TRANSCRIPTION,
        AISystemType.PATTERN_RECOGNITION,
        AISystemType.AUDIO_INTELLIGENCE,
        AISystemType.VISUAL_LEARNING,
        AISystemType.QUALITY_PREDICTION,
        AISystemType.PLATFORM_INTELLIGENCE,
        AISystemType.VIRAL_INTELLIGENCE
    ]


@app.route('/')
def index():
    """Main page with platform detection."""
    platform_info = {
        'platform': platform_detector.current_platform.value,
        'system': platform_detector.get_system_info(),
        'capabilities': platform_detector.get_capabilities()
    }
    return render_template('master_interface.html', platform_info=platform_info)


@app.route('/api/status')
def api_status():
    """Get system status."""
    try:
        system_status = orchestration_engine.get_system_status()
        performance_metrics = orchestration_engine.get_performance_metrics()
        
        return jsonify({
            'success': True,
            'system_status': system_status,
            'performance_metrics': performance_metrics,
            'active_jobs': len(active_jobs),
            'platform': platform_detector.current_platform.value
        })
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/upload', methods=['POST'])
def upload_video():
    """Handle video upload with enhanced validation."""
    try:
        if 'video' not in request.files:
            return jsonify({'success': False, 'error': 'No video file provided'}), 400
        
        file = request.files['video']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'File type not supported'}), 400
        
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Get processing configuration
        platform_target = request.form.get('platform_target', 'tiktok')
        priority = request.form.get('priority', 'medium')
        ai_systems = request.form.getlist('ai_systems') or [system.value for system in get_default_ai_systems()]
        
        # Save file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_filename = f"{timestamp}_{job_id}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        # Create processing request
        processing_request = ProcessingRequest(
            request_id=job_id,
            video_path=filepath,
            platform_target=platform_target,
            priority=ProcessingPriority(priority),
            systems_required=[AISystemType(system) for system in ai_systems],
            user_preferences=json.loads(request.form.get('user_preferences', '{}')),
            processing_config=json.loads(request.form.get('processing_config', '{}')),
            timestamp=datetime.now()
        )
        
        # Initialize job tracking
        active_jobs[job_id] = {
            'id': job_id,
            'filename': filename,
            'filepath': filepath,
            'platform_target': platform_target,
            'priority': priority,
            'ai_systems': ai_systems,
            'status': 'uploaded',
            'progress': 0,
            'current_stage': 'Uploaded',
            'created_at': datetime.now().isoformat(),
            'request': processing_request
        }
        
        # Log upload
        audit_logger.log_upload(job_id, filename, platform_target)
        
        # Start processing in background
        threading.Thread(
            target=process_video_async,
            args=(job_id, processing_request),
            daemon=True
        ).start()
        
        return jsonify({
            'success': True,
            'job_id': job_id,
            'filename': filename,
            'platform_target': platform_target,
            'ai_systems': ai_systems,
            'message': 'Video uploaded and processing started'
        })
        
    except Exception as e:
        logger.error(f"Error uploading video: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/job/<job_id>')
def get_job_status(job_id: str):
    """Get job status and results."""
    try:
        if job_id not in active_jobs:
            return jsonify({'success': False, 'error': 'Job not found'}), 404
        
        job = active_jobs[job_id]
        
        # Get cached result if available
        if job['status'] == 'completed' and hasattr(orchestration_engine, 'results_cache'):
            cached_result = orchestration_engine.results_cache.get(job_id)
            if cached_result:
                job['result'] = {
                    'overall_viral_score': cached_result.overall_viral_score,
                    'platform_scores': cached_result.platform_scores,
                    'optimization_recommendations': cached_result.optimization_recommendations,
                    'processing_time': cached_result.processing_time,
                    'success': cached_result.success
                }
        
        return jsonify({
            'success': True,
            'job': job
        })
        
    except Exception as e:
        logger.error(f"Error getting job status: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/jobs')
def get_all_jobs():
    """Get all active jobs."""
    try:
        return jsonify({
            'success': True,
            'jobs': list(active_jobs.values()),
            'total': len(active_jobs)
        })
        
    except Exception as e:
        logger.error(f"Error getting all jobs: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/job/<job_id>/cancel', methods=['POST'])
def cancel_job(job_id: str):
    """Cancel a processing job."""
    try:
        if job_id not in active_jobs:
            return jsonify({'success': False, 'error': 'Job not found'}), 404
        
        job = active_jobs[job_id]
        if job['status'] in ['completed', 'error', 'cancelled']:
            return jsonify({'success': False, 'error': 'Job already finished'}), 400
        
        job['status'] = 'cancelled'
        job['cancelled_at'] = datetime.now().isoformat()
        
        # Emit update via WebSocket
        socketio.emit('job_update', {
            'job_id': job_id,
            'status': 'cancelled',
            'message': 'Job cancelled by user'
        }, room=job_id)
        
        audit_logger.log_cancellation(job_id)
        
        return jsonify({
            'success': True,
            'message': 'Job cancelled successfully'
        })
        
    except Exception as e:
        logger.error(f"Error cancelling job: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/download/<job_id>/<filename>')
def download_file(job_id: str, filename: str):
    """Download processed file."""
    try:
        if job_id not in active_jobs:
            return jsonify({'success': False, 'error': 'Job not found'}), 404
        
        job = active_jobs[job_id]
        if job['status'] != 'completed':
            return jsonify({'success': False, 'error': 'Job not completed'}), 400
        
        file_path = os.path.join(app.config['PROCESSED_FOLDER'], filename)
        if not os.path.exists(file_path):
            return jsonify({'success': False, 'error': 'File not found'}), 404
        
        return send_file(file_path, as_attachment=True)
        
    except Exception as e:
        logger.error(f"Error downloading file: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


def process_video_async(job_id: str, processing_request: ProcessingRequest):
    """Process video asynchronously using the orchestration engine."""
    try:
        job = active_jobs[job_id]
        
        # Update job status
        job['status'] = 'processing'
        job['progress'] = 5
        job['current_stage'] = 'Initializing AI systems...'
        job['processing_started_at'] = datetime.now().isoformat()
        
        # Emit initial update
        socketio.emit('job_update', {
            'job_id': job_id,
            'status': 'processing',
            'progress': 5,
            'current_stage': 'Initializing AI systems...'
        }, room=job_id)
        
        # Process with orchestration engine
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            result = loop.run_until_complete(
                orchestration_engine.process_video(processing_request)
            )
            
            # Update job with results
            job['status'] = 'completed' if result.success else 'error'
            job['progress'] = 100
            job['current_stage'] = 'Completed' if result.success else 'Error'
            job['completed_at'] = datetime.now().isoformat()
            job['processing_time'] = result.processing_time
            
            if result.success:
                job['result'] = {
                    'overall_viral_score': result.overall_viral_score,
                    'platform_scores': result.platform_scores,
                    'optimization_recommendations': result.optimization_recommendations,
                    'error_messages': result.error_messages
                }
            else:
                job['error_messages'] = result.error_messages
            
            # Emit final update
            socketio.emit('job_update', {
                'job_id': job_id,
                'status': job['status'],
                'progress': 100,
                'current_stage': job['current_stage'],
                'result': job.get('result'),
                'error_messages': job.get('error_messages', [])
            }, room=job_id)
            
            audit_logger.log_completion(job_id, result.success, result.processing_time)
            
        finally:
            loop.close()
            
    except Exception as e:
        logger.error(f"Error processing video {job_id}: {e}")
        
        # Update job with error
        job['status'] = 'error'
        job['progress'] = 0
        job['current_stage'] = 'Error'
        job['error'] = str(e)
        job['error_at'] = datetime.now().isoformat()
        
        # Emit error update
        socketio.emit('job_update', {
            'job_id': job_id,
            'status': 'error',
            'progress': 0,
            'current_stage': 'Error',
            'error': str(e)
        }, room=job_id)
        
        audit_logger.log_error(job_id, str(e))


# WebSocket event handlers
@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    logger.info(f"Client connected: {request.sid}")
    emit('connected', {'message': 'Connected to Auriel AI Master Interface'})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    logger.info(f"Client disconnected: {request.sid}")
    # Remove from connected clients
    if request.sid in connected_clients:
        del connected_clients[request.sid]


@socketio.on('join_job')
def handle_join_job(data):
    """Handle client joining a job room for updates."""
    job_id = data.get('job_id')
    if job_id and job_id in active_jobs:
        join_room(job_id)
        connected_clients[request.sid] = job_id
        logger.info(f"Client {request.sid} joined job {job_id}")
        emit('joined_job', {'job_id': job_id, 'message': 'Joined job room'})
    else:
        emit('error', {'message': 'Invalid job ID'})


@socketio.on('leave_job')
def handle_leave_job(data):
    """Handle client leaving a job room."""
    job_id = data.get('job_id')
    if job_id:
        leave_room(job_id)
        if request.sid in connected_clients:
            del connected_clients[request.sid]
        logger.info(f"Client {request.sid} left job {job_id}")
        emit('left_job', {'job_id': job_id, 'message': 'Left job room'})


@socketio.on('get_system_status')
def handle_get_system_status():
    """Handle system status request."""
    try:
        system_status = orchestration_engine.get_system_status()
        performance_metrics = orchestration_engine.get_performance_metrics()
        
        emit('system_status', {
            'system_status': system_status,
            'performance_metrics': performance_metrics,
            'active_jobs': len(active_jobs),
            'platform': platform_detector.current_platform.value
        })
        
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        emit('error', {'message': str(e)})


# Template context processors
@app.context_processor
def inject_platform_info():
    """Inject platform information into templates."""
    return {
        'platform': platform_detector.current_platform.value,
        'system_info': platform_detector.get_system_info(),
        'capabilities': platform_detector.get_capabilities()
    }


# Error handlers
@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({'success': False, 'error': 'Not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {error}")
    return jsonify({'success': False, 'error': 'Internal server error'}), 500


# Health check endpoint
@app.route('/health')
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'platform': platform_detector.current_platform.value,
        'ai_systems_available': len([s for s in orchestration_engine.get_system_status().values() if s['available']]),
        'active_jobs': len(active_jobs)
    })


if __name__ == '__main__':
    try:
        # Get platform-specific configuration
        platform = platform_detector.current_platform
        
        # Configure based on platform
        if platform.value == 'windows':
            # Windows-specific optimizations
            host = '0.0.0.0'
            port = 5005  # Changed from 5000 to avoid conflicts
        elif platform.value == 'macos':
            # macOS-specific optimizations
            host = '0.0.0.0'
            port = 5005  # Changed from 5000 to avoid AirPlay conflict
        elif platform.value == 'linux':
            # Linux-specific optimizations
            host = '0.0.0.0'
            port = 5005  # Changed from 5000 to avoid conflicts
        else:
            # Default configuration
            host = '0.0.0.0'
            port = 5005  # Changed from 5000 to avoid conflicts
        
        logger.info(f"Starting Auriel AI Master Interface on {platform.value}")
        logger.info(f"Available AI systems: {len(orchestration_engine.get_system_status())}")
        
        # Start the application
        socketio.run(
            app,
            host=host,
            port=port,
            debug=False,
            use_reloader=False,
            log_output=True,
            allow_unsafe_werkzeug=True  # Allow development server for testing
        )
        
    except KeyboardInterrupt:
        logger.info("Shutting down gracefully...")
    except Exception as e:
        logger.error(f"Error starting application: {e}")
    finally:
        # Cleanup
        if 'orchestration_engine' in locals():
            orchestration_engine.cleanup()
        logger.info("Application shutdown complete")
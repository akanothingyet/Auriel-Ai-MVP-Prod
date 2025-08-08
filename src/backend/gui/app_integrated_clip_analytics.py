"""
Integrated Clip Performance Analytics Application

Integrates the ClipPerformanceAnalytics system with the existing video processing pipeline.
Provides a unified interface for video processing with comprehensive analytics.
"""

import logging
import os
import sys
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import threading
import uuid

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import werkzeug.utils

# Import analytics components
try:
    from agents.ai_ml.clip_performance_analytics.clip_performance_analytics_engine import (
        ClipPerformanceAnalyticsEngine, PerformanceAnalyticsConfig
    )
    from agents.ai_ml.clip_performance_analytics.performance_metrics_tracker import PerformanceMetricsTracker
    from gui.clip_performance_analytics_dashboard import ClipPerformanceAnalyticsDashboard
except ImportError as e:
    print(f"Import error: {e}")
    ClipPerformanceAnalyticsEngine = None
    PerformanceMetricsTracker = None
    ClipPerformanceAnalyticsDashboard = None

# Security components
try:
    from agents.ai_ml.security.pattern_input_validator import PatternInputValidator
    from agents.ai_ml.security.pattern_rate_limiter import PatternRateLimiter
except ImportError:
    PatternInputValidator = None
    PatternRateLimiter = None

class IntegratedClipAnalyticsApp:
    """
    Integrated application combining video processing with clip performance analytics
    
    Features:
    - Video upload and processing
    - Real-time performance analytics
    - Cross-platform compatibility
    - Comprehensive dashboard
    - Export capabilities
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.logger = logging.getLogger(__name__)
        self.config = config or {}
        
        # Initialize Flask app
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = self.config.get('secret_key', 'integrated-clip-analytics')
        self.app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size
        
        # Enable CORS
        CORS(self.app, origins=['*'])
        
        # Initialize SocketIO
        self.socketio = SocketIO(self.app, cors_allowed_origins="*", async_mode='threading')
        
        # Initialize analytics components
        self._init_analytics_components()
        
        # Initialize security components
        self._init_security_components()
        
        # Processing state
        self.processing_jobs = {}
        self.processed_clips = {}
        
        # File storage
        self.upload_dir = Path(self.config.get('upload_dir', 'uploads'))
        self.output_dir = Path(self.config.get('output_dir', 'processed'))
        self.upload_dir.mkdir(exist_ok=True)
        self.output_dir.mkdir(exist_ok=True)
        
        # Setup routes
        self._setup_routes()
        self._setup_socketio_events()
        
        self.logger.info("IntegratedClipAnalyticsApp initialized")
    
    def _init_analytics_components(self):
        """Initialize analytics components"""
        try:
            if ClipPerformanceAnalyticsEngine:
                # Configure analytics engine
                analytics_config = PerformanceAnalyticsConfig(
                    enable_real_time_tracking=True,
                    platforms=['tiktok', 'instagram', 'youtube', 'twitter'],
                    enable_comparative_analysis=True,
                    enable_trend_analysis=True
                )
                
                self.analytics_engine = ClipPerformanceAnalyticsEngine(analytics_config)
                
                # Initialize metrics tracker
                self.metrics_tracker = PerformanceMetricsTracker()
                
                # Initialize dashboard
                self.dashboard = ClipPerformanceAnalyticsDashboard({
                    'analytics_engine': self.analytics_engine
                })
                
                self.logger.info("Analytics components initialized successfully")
            else:
                self.analytics_engine = None
                self.metrics_tracker = None
                self.dashboard = None
                self.logger.warning("Analytics components not available - running in demo mode")
        except Exception as e:
            self.logger.error(f"Failed to initialize analytics components: {e}")
            self.analytics_engine = None
            self.metrics_tracker = None
            self.dashboard = None
    
    def _init_security_components(self):
        """Initialize security components"""
        try:
            if PatternInputValidator and PatternRateLimiter:
                self.input_validator = PatternInputValidator()
                self.rate_limiter = PatternRateLimiter()
                self.logger.info("Security components initialized")
            else:
                self.input_validator = None
                self.rate_limiter = None
                self.logger.warning("Security components not available")
        except Exception as e:
            self.logger.error(f"Failed to initialize security components: {e}")
            self.input_validator = None
            self.rate_limiter = None
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def index():
            """Main application page"""
            return render_template('integrated_clip_analytics.html')
        
        @self.app.route('/upload', methods=['POST'])
        def upload_video():
            """Handle video upload"""
            try:
                # Security check
                if self.rate_limiter and not self.rate_limiter.check_rate_limit(request.remote_addr):
                    return jsonify({
                        'success': False,
                        'error': 'Rate limit exceeded'
                    }), 429
                
                # Check file
                if 'video' not in request.files:
                    return jsonify({
                        'success': False,
                        'error': 'No video file provided'
                    }), 400
                
                file = request.files['video']
                if file.filename == '':
                    return jsonify({
                        'success': False,
                        'error': 'No file selected'
                    }), 400
                
                # Validate file
                if self.input_validator:
                    validation_result = self.input_validator.validate_file(file)
                    if not validation_result['is_valid']:
                        return jsonify({
                            'success': False,
                            'error': validation_result['error']
                        }), 400
                
                # Generate unique job ID
                job_id = str(uuid.uuid4())
                
                # Save file
                filename = werkzeug.utils.secure_filename(file.filename)
                file_path = self.upload_dir / f"{job_id}_{filename}"
                file.save(file_path)
                
                # Get additional parameters
                target_platform = request.form.get('target_platform', 'tiktok')
                optimization_level = request.form.get('optimization_level', 'moderate')
                
                # Start processing
                self._start_video_processing(job_id, file_path, {
                    'target_platform': target_platform,
                    'optimization_level': optimization_level,
                    'original_filename': filename
                })
                
                return jsonify({
                    'success': True,
                    'job_id': job_id,
                    'message': 'Video uploaded and processing started'
                })
                
            except Exception as e:
                self.logger.error(f"Upload error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/status/<job_id>')
        def get_processing_status(job_id):
            """Get processing status for a job"""
            try:
                if job_id not in self.processing_jobs:
                    return jsonify({
                        'success': False,
                        'error': 'Job not found'
                    }), 404
                
                job = self.processing_jobs[job_id]
                return jsonify({
                    'success': True,
                    'job_id': job_id,
                    'status': job['status'],
                    'progress': job['progress'],
                    'current_stage': job['current_stage'],
                    'analytics_data': job.get('analytics_data', {}),
                    'clips_generated': job.get('clips_generated', 0),
                    'estimated_time_remaining': job.get('estimated_time_remaining', 0)
                })
                
            except Exception as e:
                self.logger.error(f"Status error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/results/<job_id>')
        def get_results(job_id):
            """Get processing results"""
            try:
                if job_id not in self.processing_jobs:
                    return jsonify({
                        'success': False,
                        'error': 'Job not found'
                    }), 404
                
                job = self.processing_jobs[job_id]
                if job['status'] != 'completed':
                    return jsonify({
                        'success': False,
                        'error': 'Job not completed yet'
                    }), 400
                
                return jsonify({
                    'success': True,
                    'job_id': job_id,
                    'results': job['results'],
                    'analytics_summary': job.get('analytics_summary', {}),
                    'clips': job.get('clips', []),
                    'performance_metrics': job.get('performance_metrics', {})
                })
                
            except Exception as e:
                self.logger.error(f"Results error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/analytics/dashboard')
        def analytics_dashboard():
            """Analytics dashboard page"""
            return render_template('analytics_dashboard.html')
        
        @self.app.route('/api/analytics/summary')
        def get_analytics_summary():
            """Get comprehensive analytics summary"""
            try:
                if self.analytics_engine:
                    summary = self.analytics_engine.get_analytics_summary()
                else:
                    summary = self._get_demo_summary()
                
                return jsonify({
                    'success': True,
                    'data': summary,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Analytics summary error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/analytics/clip/<clip_id>')
        def get_clip_analytics(clip_id):
            """Get detailed analytics for a specific clip"""
            try:
                if self.analytics_engine:
                    clip_data = self.analytics_engine.get_clip_performance(clip_id)
                    if clip_data:
                        result = {
                            'clip_id': clip_data.clip_id,
                            'viral_score': clip_data.viral_score,
                            'pattern_correlation': clip_data.pattern_correlation,
                            'platform_metrics': clip_data.platform_metrics,
                            'engagement_prediction': clip_data.engagement_prediction,
                            'quality_measurements': clip_data.quality_measurements,
                            'improvement_suggestions': clip_data.improvement_suggestions,
                            'confidence_score': clip_data.confidence_score,
                            'timestamp': clip_data.timestamp.isoformat()
                        }
                    else:
                        result = None
                else:
                    result = self._get_demo_clip_data(clip_id)
                
                return jsonify({
                    'success': True,
                    'data': result,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Clip analytics error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/analytics/export')
        def export_analytics():
            """Export analytics data"""
            try:
                format_type = request.args.get('format', 'json')
                time_window = request.args.get('time_window', 24, type=int)
                
                if self.analytics_engine:
                    export_data = self.analytics_engine.export_analytics_data(format_type)
                else:
                    export_data = json.dumps({
                        'export_timestamp': datetime.now().isoformat(),
                        'time_window_hours': time_window,
                        'summary': self._get_demo_summary()
                    }, indent=2)
                
                return jsonify({
                    'success': True,
                    'data': export_data,
                    'format': format_type,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Export error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/jobs')
        def get_all_jobs():
            """Get all processing jobs"""
            try:
                jobs = []
                for job_id, job in self.processing_jobs.items():
                    jobs.append({
                        'job_id': job_id,
                        'status': job['status'],
                        'progress': job['progress'],
                        'filename': job.get('filename', 'unknown'),
                        'created_at': job.get('created_at', datetime.now().isoformat()),
                        'clips_generated': job.get('clips_generated', 0)
                    })
                
                return jsonify({
                    'success': True,
                    'jobs': jobs,
                    'total_jobs': len(jobs)
                })
            except Exception as e:
                self.logger.error(f"Jobs error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/health')
        def health_check():
            """Health check endpoint"""
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'analytics_engine_available': self.analytics_engine is not None,
                'active_jobs': len([j for j in self.processing_jobs.values() if j['status'] == 'processing']),
                'total_jobs': len(self.processing_jobs)
            })
    
    def _setup_socketio_events(self):
        """Setup SocketIO events"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection"""
            self.logger.info(f"Client connected: {request.sid}")
            
            # Send initial status
            emit('status_update', {
                'type': 'connected',
                'message': 'Connected to analytics server',
                'timestamp': datetime.now().isoformat()
            })
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection"""
            self.logger.info(f"Client disconnected: {request.sid}")
        
        @self.socketio.on('subscribe_job')
        def handle_subscribe_job(data):
            """Subscribe to job updates"""
            job_id = data.get('job_id')
            if job_id:
                self.logger.info(f"Client {request.sid} subscribed to job {job_id}")
        
        @self.socketio.on('get_analytics_update')
        def handle_get_analytics_update():
            """Get real-time analytics update"""
            try:
                if self.analytics_engine:
                    summary = self.analytics_engine.get_analytics_summary()
                else:
                    summary = self._get_demo_summary()
                
                emit('analytics_update', {
                    'type': 'real_time_update',
                    'data': summary,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Analytics update error: {e}")
                emit('error', {'message': str(e)})
    
    def _start_video_processing(self, job_id: str, file_path: Path, params: Dict[str, Any]):
        """Start video processing in background thread"""
        
        # Initialize job
        self.processing_jobs[job_id] = {
            'status': 'processing',
            'progress': 0,
            'current_stage': 'initializing',
            'created_at': datetime.now().isoformat(),
            'filename': params.get('original_filename', 'unknown'),
            'clips_generated': 0,
            'analytics_data': {}
        }
        
        def process_video():
            """Process video and generate analytics"""
            try:
                job = self.processing_jobs[job_id]
                
                # Stage 1: Video Analysis
                job['current_stage'] = 'analyzing'
                job['progress'] = 20
                self._emit_job_update(job_id, job)
                
                # Simulate video analysis
                time.sleep(2)
                
                # Extract video features (mock data)
                video_features = self._extract_video_features(file_path)
                
                # Stage 2: Clip Generation
                job['current_stage'] = 'generating_clips'
                job['progress'] = 40
                self._emit_job_update(job_id, job)
                
                # Generate clips (mock)
                clips = self._generate_clips(video_features, params)
                job['clips_generated'] = len(clips)
                
                # Stage 3: Analytics Processing
                job['current_stage'] = 'analyzing_performance'
                job['progress'] = 60
                self._emit_job_update(job_id, job)
                
                # Process each clip through analytics
                analytics_results = []
                for i, clip in enumerate(clips):
                    clip_analytics = self._process_clip_analytics(clip, params)
                    analytics_results.append(clip_analytics)
                    
                    # Update progress
                    job['progress'] = 60 + (i + 1) * 30 / len(clips)
                    self._emit_job_update(job_id, job)
                
                # Stage 4: Finalization
                job['current_stage'] = 'finalizing'
                job['progress'] = 95
                self._emit_job_update(job_id, job)
                
                # Compile results
                results = {
                    'clips': clips,
                    'analytics': analytics_results,
                    'summary': self._compile_analytics_summary(analytics_results),
                    'recommendations': self._generate_recommendations(analytics_results)
                }
                
                # Complete job
                job['status'] = 'completed'
                job['progress'] = 100
                job['current_stage'] = 'completed'
                job['results'] = results
                job['analytics_summary'] = results['summary']
                job['clips'] = clips
                job['performance_metrics'] = self._calculate_performance_metrics(analytics_results)
                
                self._emit_job_update(job_id, job)
                
                self.logger.info(f"Video processing completed for job {job_id}")
                
            except Exception as e:
                self.logger.error(f"Video processing error for job {job_id}: {e}")
                job = self.processing_jobs[job_id]
                job['status'] = 'failed'
                job['error'] = str(e)
                self._emit_job_update(job_id, job)
        
        # Start processing in background thread
        thread = threading.Thread(target=process_video, daemon=True)
        thread.start()
    
    def _extract_video_features(self, file_path: Path) -> Dict[str, Any]:
        """Extract video features (mock implementation)"""
        return {
            'duration': 45.0,
            'resolution': '1920x1080',
            'frame_rate': 30,
            'file_size': file_path.stat().st_size,
            'format': file_path.suffix.lower(),
            'has_audio': True,
            'scene_count': 8,
            'motion_intensity': 0.7,
            'color_variance': 0.6,
            'audio_energy': 0.8
        }
    
    def _generate_clips(self, video_features: Dict[str, Any], params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate clips from video (mock implementation)"""
        clips = []
        
        # Generate 3-5 clips based on video features
        num_clips = min(5, max(3, int(video_features['duration'] / 10)))
        
        for i in range(num_clips):
            clip = {
                'id': f"clip_{i+1}",
                'start_time': i * 10,
                'duration': 30,
                'platform_optimized': params.get('target_platform', 'tiktok'),
                'features': {
                    'has_hook': i < 2,  # First 2 clips have hooks
                    'emotion_peak': 0.6 + (i * 0.1),
                    'story_arc': 0.5 + (i * 0.15),
                    'visual_appeal': 0.7 + (i * 0.05),
                    'audio_quality': 0.8
                }
            }
            clips.append(clip)
        
        return clips
    
    def _process_clip_analytics(self, clip: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
        """Process clip through analytics engine"""
        try:
            # Prepare clip data for analytics
            clip_data = {
                'id': clip['id'],
                'technical_specs': {
                    'duration': clip['duration'],
                    'resolution': '1920x1080',
                    'frame_rate': 30,
                    'format': 'mp4'
                },
                'content_analysis': {
                    'hook_strength': clip['features']['has_hook'] * 0.8,
                    'story_completeness': clip['features']['story_arc'],
                    'visual_appeal': clip['features']['visual_appeal'],
                    'audio_quality': clip['features']['audio_quality']
                },
                'target_platform': params.get('target_platform', 'tiktok'),
                'metadata': {
                    'clip_index': clip['id'],
                    'optimization_level': params.get('optimization_level', 'moderate')
                }
            }
            
            # Process through analytics engine
            if self.analytics_engine:
                performance_data = self.analytics_engine.analyze_clip_performance(clip_data)
                
                # Track metrics
                if self.metrics_tracker:
                    self.metrics_tracker.track_clip_performance(
                        clip['id'], 
                        {
                            'viral_score': performance_data.viral_score,
                            'pattern_correlation': performance_data.pattern_correlation,
                            'platform_metrics': performance_data.platform_metrics,
                            'engagement_prediction': performance_data.engagement_prediction,
                            'quality_measurements': performance_data.quality_measurements,
                            'confidence_score': performance_data.confidence_score
                        },
                        2.5  # Mock processing time
                    )
                
                return {
                    'clip_id': clip['id'],
                    'viral_score': performance_data.viral_score,
                    'pattern_correlation': performance_data.pattern_correlation,
                    'platform_metrics': performance_data.platform_metrics,
                    'engagement_prediction': performance_data.engagement_prediction,
                    'quality_measurements': performance_data.quality_measurements,
                    'improvement_suggestions': performance_data.improvement_suggestions,
                    'confidence_score': performance_data.confidence_score
                }
            else:
                # Mock analytics results
                return {
                    'clip_id': clip['id'],
                    'viral_score': 0.6 + (hash(clip['id']) % 40) / 100,
                    'platform_metrics': {
                        'tiktok': {'optimization_score': 0.75},
                        'instagram': {'optimization_score': 0.68},
                        'youtube': {'optimization_score': 0.71},
                        'twitter': {'optimization_score': 0.69}
                    },
                    'engagement_prediction': {
                        'retention': 0.7,
                        'shares': 0.6,
                        'comments': 0.5,
                        'overall': 0.65
                    },
                    'improvement_suggestions': [
                        'Enhance hook strength',
                        'Optimize for target platform'
                    ],
                    'confidence_score': 0.8
                }
        except Exception as e:
            self.logger.error(f"Clip analytics error: {e}")
            return {
                'clip_id': clip['id'],
                'viral_score': 0.5,
                'error': str(e)
            }
    
    def _compile_analytics_summary(self, analytics_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compile analytics summary from results"""
        if not analytics_results:
            return {}
        
        viral_scores = [r['viral_score'] for r in analytics_results if 'viral_score' in r]
        confidence_scores = [r['confidence_score'] for r in analytics_results if 'confidence_score' in r]
        
        return {
            'total_clips': len(analytics_results),
            'avg_viral_score': sum(viral_scores) / len(viral_scores) if viral_scores else 0,
            'avg_confidence': sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0,
            'best_clip': max(analytics_results, key=lambda x: x.get('viral_score', 0))['clip_id'],
            'platform_performance': self._calculate_platform_performance(analytics_results)
        }
    
    def _calculate_platform_performance(self, analytics_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate platform performance summary"""
        platform_scores = {}
        
        for result in analytics_results:
            platform_metrics = result.get('platform_metrics', {})
            for platform, metrics in platform_metrics.items():
                if platform not in platform_scores:
                    platform_scores[platform] = []
                if isinstance(metrics, dict):
                    platform_scores[platform].append(metrics.get('optimization_score', 0))
        
        platform_performance = {}
        for platform, scores in platform_scores.items():
            if scores:
                platform_performance[platform] = {
                    'mean_score': sum(scores) / len(scores),
                    'clips_analyzed': len(scores)
                }
        
        return platform_performance
    
    def _generate_recommendations(self, analytics_results: List[Dict[str, Any]]) -> List[str]:
        """Generate overall recommendations"""
        recommendations = []
        
        # Analyze common improvement suggestions
        all_suggestions = []
        for result in analytics_results:
            all_suggestions.extend(result.get('improvement_suggestions', []))
        
        # Count suggestion frequency
        suggestion_counts = {}
        for suggestion in all_suggestions:
            suggestion_counts[suggestion] = suggestion_counts.get(suggestion, 0) + 1
        
        # Add top recommendations
        sorted_suggestions = sorted(suggestion_counts.items(), key=lambda x: x[1], reverse=True)
        for suggestion, count in sorted_suggestions[:5]:
            recommendations.append(f"{suggestion} (affects {count} clips)")
        
        return recommendations
    
    def _calculate_performance_metrics(self, analytics_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate overall performance metrics"""
        viral_scores = [r['viral_score'] for r in analytics_results if 'viral_score' in r]
        
        if not viral_scores:
            return {}
        
        return {
            'mean_viral_score': sum(viral_scores) / len(viral_scores),
            'min_viral_score': min(viral_scores),
            'max_viral_score': max(viral_scores),
            'clips_above_threshold': len([s for s in viral_scores if s > 0.7]),
            'performance_distribution': {
                'excellent': len([s for s in viral_scores if s >= 0.9]),
                'good': len([s for s in viral_scores if 0.7 <= s < 0.9]),
                'moderate': len([s for s in viral_scores if 0.5 <= s < 0.7]),
                'poor': len([s for s in viral_scores if s < 0.5])
            }
        }
    
    def _emit_job_update(self, job_id: str, job: Dict[str, Any]):
        """Emit job update to connected clients"""
        self.socketio.emit('job_update', {
            'job_id': job_id,
            'status': job['status'],
            'progress': job['progress'],
            'current_stage': job['current_stage'],
            'clips_generated': job.get('clips_generated', 0),
            'timestamp': datetime.now().isoformat()
        })
    
    def _get_demo_summary(self) -> Dict[str, Any]:
        """Get demo analytics summary"""
        return {
            'total_clips': 25,
            'avg_viral_score': 0.73,
            'avg_processing_time': 8.5,
            'platform_performance': {
                'tiktok': {'mean_score': 0.78, 'clips_analyzed': 8},
                'instagram': {'mean_score': 0.71, 'clips_analyzed': 6},
                'youtube': {'mean_score': 0.69, 'clips_analyzed': 7},
                'twitter': {'mean_score': 0.74, 'clips_analyzed': 4}
            },
            'viral_score_distribution': {
                'distribution': {
                    'excellent': 6,
                    'good': 12,
                    'moderate': 5,
                    'poor': 2
                }
            }
        }
    
    def _get_demo_clip_data(self, clip_id: str) -> Dict[str, Any]:
        """Get demo clip data"""
        return {
            'clip_id': clip_id,
            'viral_score': 0.75,
            'platform_metrics': {
                'tiktok': {'optimization_score': 0.8},
                'instagram': {'optimization_score': 0.7},
                'youtube': {'optimization_score': 0.75},
                'twitter': {'optimization_score': 0.72}
            },
            'engagement_prediction': {
                'retention': 0.78,
                'shares': 0.65,
                'comments': 0.58,
                'overall': 0.67
            },
            'improvement_suggestions': [
                'Enhance hook strength for better engagement',
                'Optimize aspect ratio for TikTok',
                'Add more visual effects for Instagram'
            ],
            'confidence_score': 0.82,
            'timestamp': datetime.now().isoformat()
        }
    
    def run(self, host='0.0.0.0', port=5000, debug=False):
        """Run the integrated application"""
        self.logger.info(f"Starting Integrated Clip Analytics App on {host}:{port}")
        
        try:
            self.socketio.run(
                self.app,
                host=host,
                port=port,
                debug=debug,
                use_reloader=False
            )
        except Exception as e:
            self.logger.error(f"Failed to start application: {e}")
            raise

# Create HTML template
INTEGRATED_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Integrated Clip Analytics</title>
    <script src="https://cdn.socket.io/4.0.0/socket.io.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        
        .header {
            text-align: center;
            margin-bottom: 40px;
        }
        
        .upload-section {
            background: rgba(255, 255, 255, 0.1);
            padding: 30px;
            border-radius: 15px;
            margin-bottom: 30px;
            backdrop-filter: blur(10px);
        }
        
        .upload-area {
            border: 2px dashed rgba(255, 255, 255, 0.5);
            border-radius: 10px;
            padding: 40px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .upload-area:hover {
            border-color: rgba(255, 255, 255, 0.8);
            background: rgba(255, 255, 255, 0.05);
        }
        
        .upload-area.dragover {
            border-color: #4CAF50;
            background: rgba(76, 175, 80, 0.1);
        }
        
        .form-group {
            margin: 20px 0;
        }
        
        .form-group label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
        }
        
        .form-group select, .form-group input {
            width: 100%;
            padding: 10px;
            border: none;
            border-radius: 5px;
            background: rgba(255, 255, 255, 0.2);
            color: white;
        }
        
        .form-group select option {
            background: #333;
            color: white;
        }
        
        .btn {
            padding: 12px 24px;
            background: #4CAF50;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
            transition: background 0.3s;
        }
        
        .btn:hover {
            background: #45a049;
        }
        
        .jobs-section {
            background: rgba(255, 255, 255, 0.1);
            padding: 30px;
            border-radius: 15px;
            margin-bottom: 30px;
            backdrop-filter: blur(10px);
        }
        
        .job-card {
            background: rgba(255, 255, 255, 0.1);
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 15px;
            border-left: 4px solid #4CAF50;
        }
        
        .job-card.processing {
            border-left-color: #FF9800;
        }
        
        .job-card.failed {
            border-left-color: #F44336;
        }
        
        .progress-bar {
            width: 100%;
            height: 8px;
            background: rgba(255, 255, 255, 0.2);
            border-radius: 4px;
            overflow: hidden;
            margin: 10px 0;
        }
        
        .progress-fill {
            height: 100%;
            background: #4CAF50;
            transition: width 0.3s ease;
        }
        
        .analytics-section {
            background: rgba(255, 255, 255, 0.1);
            padding: 30px;
            border-radius: 15px;
            backdrop-filter: blur(10px);
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: rgba(255, 255, 255, 0.1);
            padding: 20px;
            border-radius: 10px;
            text-align: center;
        }
        
        .stat-value {
            font-size: 2em;
            font-weight: bold;
            color: #4CAF50;
        }
        
        .hidden {
            display: none;
        }
        
        @media (max-width: 768px) {
            .stats-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎬 Integrated Clip Analytics</h1>
            <p>Upload videos and get comprehensive performance analytics</p>
        </div>
        
        <div class="upload-section">
            <h2>Upload Video</h2>
            <div class="upload-area" id="uploadArea">
                <div>
                    <h3>📁 Drop your video here or click to browse</h3>
                    <p>Supported formats: MP4, MOV, AVI (Max 500MB)</p>
                </div>
                <input type="file" id="videoInput" accept="video/*" style="display: none;">
            </div>
            
            <div class="form-group">
                <label for="targetPlatform">Target Platform:</label>
                <select id="targetPlatform">
                    <option value="tiktok">TikTok</option>
                    <option value="instagram">Instagram</option>
                    <option value="youtube">YouTube</option>
                    <option value="twitter">Twitter</option>
                </select>
            </div>
            
            <div class="form-group">
                <label for="optimizationLevel">Optimization Level:</label>
                <select id="optimizationLevel">
                    <option value="conservative">Conservative</option>
                    <option value="moderate" selected>Moderate</option>
                    <option value="aggressive">Aggressive</option>
                </select>
            </div>
            
            <button class="btn" id="uploadBtn" onclick="uploadVideo()">Upload & Analyze</button>
        </div>
        
        <div class="jobs-section">
            <h2>Processing Jobs</h2>
            <div id="jobsList">
                <p>No jobs yet. Upload a video to get started!</p>
            </div>
        </div>
        
        <div class="analytics-section">
            <h2>Analytics Summary</h2>
            <div class="stats-grid">
                <div class="stat-card">
                    <h3>Total Clips</h3>
                    <div class="stat-value" id="totalClips">0</div>
                </div>
                <div class="stat-card">
                    <h3>Avg Viral Score</h3>
                    <div class="stat-value" id="avgViralScore">0.00</div>
                </div>
                <div class="stat-card">
                    <h3>Processing Time</h3>
                    <div class="stat-value" id="avgProcessingTime">0.0s</div>
                </div>
                <div class="stat-card">
                    <h3>Active Jobs</h3>
                    <div class="stat-value" id="activeJobs">0</div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        // Initialize Socket.IO
        const socket = io();
        
        // Global variables
        let currentJobs = {};
        
        // Socket event handlers
        socket.on('connect', () => {
            console.log('Connected to server');
            loadAnalyticsSummary();
            loadAllJobs();
        });
        
        socket.on('job_update', (data) => {
            updateJobDisplay(data);
        });
        
        socket.on('analytics_update', (data) => {
            updateAnalyticsSummary(data.data);
        });
        
        // Upload area event handlers
        const uploadArea = document.getElementById('uploadArea');
        const videoInput = document.getElementById('videoInput');
        
        uploadArea.addEventListener('click', () => {
            videoInput.click();
        });
        
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });
        
        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('dragover');
        });
        
        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFileUpload(files[0]);
            }
        });
        
        videoInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFileUpload(e.target.files[0]);
            }
        });
        
        function handleFileUpload(file) {
            const formData = new FormData();
            formData.append('video', file);
            formData.append('target_platform', document.getElementById('targetPlatform').value);
            formData.append('optimization_level', document.getElementById('optimizationLevel').value);
            
            fetch('/upload', {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    console.log('Upload successful:', data);
                    // Add job to display
                    addJobToDisplay(data.job_id, file.name);
                    // Subscribe to job updates
                    socket.emit('subscribe_job', {job_id: data.job_id});
                } else {
                    alert('Upload failed: ' + data.error);
                }
            })
            .catch(error => {
                console.error('Upload error:', error);
                alert('Upload failed: ' + error.message);
            });
        }
        
        function uploadVideo() {
            const fileInput = document.getElementById('videoInput');
            if (fileInput.files.length === 0) {
                alert('Please select a video file');
                return;
            }
            
            handleFileUpload(fileInput.files[0]);
        }
        
        function addJobToDisplay(jobId, filename) {
            const jobsList = document.getElementById('jobsList');
            
            // Clear "no jobs" message
            if (jobsList.innerHTML.includes('No jobs yet')) {
                jobsList.innerHTML = '';
            }
            
            const jobCard = document.createElement('div');
            jobCard.className = 'job-card processing';
            jobCard.id = 'job-' + jobId;
            jobCard.innerHTML = `
                <h3>${filename}</h3>
                <p>Status: <span class="job-status">Processing</span></p>
                <p>Stage: <span class="job-stage">Initializing</span></p>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: 0%"></div>
                </div>
                <p>Progress: <span class="job-progress">0%</span></p>
                <p>Clips: <span class="job-clips">0</span></p>
            `;
            
            jobsList.appendChild(jobCard);
            currentJobs[jobId] = {filename, status: 'processing'};
        }
        
        function updateJobDisplay(data) {
            const jobCard = document.getElementById('job-' + data.job_id);
            if (!jobCard) return;
            
            // Update status
            jobCard.querySelector('.job-status').textContent = data.status;
            jobCard.querySelector('.job-stage').textContent = data.current_stage;
            jobCard.querySelector('.job-progress').textContent = data.progress + '%';
            jobCard.querySelector('.job-clips').textContent = data.clips_generated;
            
            // Update progress bar
            jobCard.querySelector('.progress-fill').style.width = data.progress + '%';
            
            // Update job card class
            jobCard.className = 'job-card ' + data.status;
            
            // If completed, add results link
            if (data.status === 'completed') {
                const resultsBtn = document.createElement('button');
                resultsBtn.className = 'btn';
                resultsBtn.textContent = 'View Results';
                resultsBtn.onclick = () => viewResults(data.job_id);
                jobCard.appendChild(resultsBtn);
            }
            
            // Update analytics
            if (data.status === 'completed') {
                loadAnalyticsSummary();
            }
        }
        
        function viewResults(jobId) {
            fetch(`/results/${jobId}`)
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        console.log('Results:', data);
                        // Display results in a modal or new page
                        displayResults(data);
                    } else {
                        alert('Failed to load results: ' + data.error);
                    }
                })
                .catch(error => {
                    console.error('Results error:', error);
                    alert('Failed to load results: ' + error.message);
                });
        }
        
        function displayResults(data) {
            // Simple results display - could be enhanced with a modal
            const resultsWindow = window.open('', '_blank', 'width=800,height=600');
            resultsWindow.document.write(`
                <html>
                <head><title>Results - ${data.job_id}</title></head>
                <body style="font-family: Arial, sans-serif; padding: 20px; background: #f5f5f5;">
                    <h1>Analysis Results</h1>
                    <h2>Summary</h2>
                    <p><strong>Total Clips:</strong> ${data.analytics_summary.total_clips}</p>
                    <p><strong>Average Viral Score:</strong> ${data.analytics_summary.avg_viral_score.toFixed(2)}</p>
                    <p><strong>Best Clip:</strong> ${data.analytics_summary.best_clip}</p>
                    
                    <h2>Clips</h2>
                    ${data.clips.map(clip => `
                        <div style="background: white; padding: 15px; margin: 10px 0; border-radius: 5px; border-left: 4px solid #4CAF50;">
                            <h3>${clip.id}</h3>
                            <p><strong>Duration:</strong> ${clip.duration}s</p>
                            <p><strong>Platform:</strong> ${clip.platform_optimized}</p>
                        </div>
                    `).join('')}
                    
                    <h2>Recommendations</h2>
                    <ul>
                        ${data.results.recommendations.map(rec => `<li>${rec}</li>`).join('')}
                    </ul>
                </body>
                </html>
            `);
        }
        
        function loadAnalyticsSummary() {
            fetch('/api/analytics/summary')
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        updateAnalyticsSummary(data.data);
                    }
                })
                .catch(error => {
                    console.error('Analytics summary error:', error);
                });
        }
        
        function updateAnalyticsSummary(data) {
            document.getElementById('totalClips').textContent = data.total_clips || 0;
            document.getElementById('avgViralScore').textContent = 
                data.avg_viral_score ? data.avg_viral_score.toFixed(2) : '0.00';
            document.getElementById('avgProcessingTime').textContent = 
                data.avg_processing_time ? data.avg_processing_time.toFixed(1) + 's' : '0.0s';
            
            // Count active jobs
            const activeJobsCount = Object.values(currentJobs).filter(job => job.status === 'processing').length;
            document.getElementById('activeJobs').textContent = activeJobsCount;
        }
        
        function loadAllJobs() {
            fetch('/api/jobs')
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        // Update current jobs tracking
                        data.jobs.forEach(job => {
                            currentJobs[job.job_id] = job;
                        });
                    }
                })
                .catch(error => {
                    console.error('Jobs loading error:', error);
                });
        }
        
        // Auto-refresh analytics every 30 seconds
        setInterval(loadAnalyticsSummary, 30000);
    </script>
</body>
</html>
'''

# Create templates directory and save template
def create_integrated_template():
    """Create the integrated template file"""
    templates_dir = Path(__file__).parent / 'templates'
    templates_dir.mkdir(exist_ok=True)
    
    template_path = templates_dir / 'integrated_clip_analytics.html'
    with open(template_path, 'w') as f:
        f.write(INTEGRATED_TEMPLATE)

# Create the template when module is imported
create_integrated_template()

if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Run integrated app
    app = IntegratedClipAnalyticsApp()
    app.run(debug=True)
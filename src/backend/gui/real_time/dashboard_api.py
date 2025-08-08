"""
Real-time dashboard API for cross-platform GUI.
"""

from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_cors import CORS
import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

from ...agents.ai_ml.real_time_learning.real_time_learning_engine import RealTimeLearningEngine
from ...agents.ai_ml.real_time_learning.adaptive_processor import AdaptiveProcessor
from ...python.core.security.session_manager import SessionManager
from ...python.core.security.rate_limiter import RateLimiter


class RealTimeDashboardAPI:
    """
    Flask API for real-time performance dashboard.
    
    Features:
    - Cross-platform web interface
    - Real-time metric visualization
    - Processing control endpoints
    - Mobile-responsive design
    """
    
    def __init__(self, host: str = '0.0.0.0', port: int = 5001):
        """Initialize dashboard API."""
        self.host = host
        self.port = port
        
        # Flask app
        self.app = Flask(
            __name__,
            template_folder=str(Path(__file__).parent / 'templates'),
            static_folder=str(Path(__file__).parent / 'static')
        )
        
        # Enable CORS for cross-platform access
        CORS(self.app, resources={
            r"/api/*": {
                "origins": ["*"],
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"]
            }
        })
        
        # Components
        self.learning_engine = RealTimeLearningEngine()
        self.adaptive_processor = AdaptiveProcessor()
        self.session_manager = SessionManager()
        self.rate_limiter = RateLimiter(max_calls=100, time_window=60)
        
        # Register routes
        self._register_routes()
        
        # Logger
        self.logger = logging.getLogger(__name__)
    
    def _register_routes(self):
        """Register all API routes."""
        # Main dashboard routes
        self.app.route('/')(self.dashboard)
        self.app.route('/mobile')(self.mobile_dashboard)
        
        # API routes
        self.app.route('/api/status')(self.get_status)
        self.app.route('/api/sessions', methods=['GET'])(self.get_sessions)
        self.app.route('/api/sessions', methods=['POST'])(self.create_session)
        self.app.route('/api/sessions/<session_id>', methods=['GET'])(self.get_session)
        self.app.route('/api/sessions/<session_id>', methods=['DELETE'])(self.stop_session)
        
        # Metrics routes
        self.app.route('/api/metrics/<session_id>')(self.get_metrics)
        self.app.route('/api/metrics/<session_id>/history')(self.get_metric_history)
        
        # Control routes
        self.app.route('/api/control/adapt', methods=['POST'])(self.force_adaptation)
        self.app.route('/api/control/optimize', methods=['POST'])(self.optimize_parameters)
        self.app.route('/api/control/mode', methods=['PUT'])(self.set_optimization_mode)
        
        # Analytics routes
        self.app.route('/api/analytics/patterns')(self.get_patterns)
        self.app.route('/api/analytics/trends')(self.get_trends)
        self.app.route('/api/analytics/anomalies')(self.get_anomalies)
        self.app.route('/api/analytics/report/<session_id>')(self.get_session_report)
        
        # PWA routes
        self.app.route('/manifest.json')(self.serve_manifest)
        self.app.route('/service-worker.js')(self.serve_service_worker)
        
        # Static files
        self.app.route('/static/<path:path>')(self.serve_static)
    
    def dashboard(self):
        """Serve main dashboard."""
        return render_template('real_time_dashboard.html')
    
    def mobile_dashboard(self):
        """Serve mobile-optimized dashboard."""
        return render_template('mobile_dashboard.html')
    
    def get_status(self):
        """Get system status."""
        try:
            engine_stats = self.learning_engine.get_statistics()
            processor_report = self.adaptive_processor.get_adaptation_report()
            
            return jsonify({
                'status': 'online',
                'timestamp': datetime.utcnow().isoformat(),
                'engine': engine_stats,
                'processor': processor_report,
                'server': {
                    'version': '1.0.0',
                    'uptime': self._get_uptime()
                }
            })
        except Exception as e:
            self.logger.error(f"Status error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def get_sessions(self):
        """Get all active sessions."""
        try:
            sessions = []
            
            # Get sessions from adaptive processor
            for session_id, state in self.adaptive_processor.active_processing.items():
                sessions.append({
                    'session_id': session_id,
                    'video_id': state.video_id,
                    'progress': (state.current_frame / state.total_frames * 100) if state.total_frames > 0 else 0,
                    'stage': state.processing_stage,
                    'elapsed_time': state.elapsed_time,
                    'performance': state.performance_metrics.to_dict()
                })
            
            return jsonify({
                'sessions': sessions,
                'total': len(sessions)
            })
        except Exception as e:
            self.logger.error(f"Get sessions error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def create_session(self):
        """Create new processing session."""
        try:
            data = request.get_json()
            
            # Validate input
            video_id = data.get('video_id')
            if not video_id:
                return jsonify({'error': 'video_id required'}), 400
            
            # Register with learning engine
            session_id = self.learning_engine.register_video_processing(
                video_id=video_id,
                initial_params=data.get('params', {})
            )
            
            # Register with adaptive processor
            self.adaptive_processor.register_processing(
                video_id=video_id,
                total_frames=data.get('total_frames', 0),
                initial_params=data.get('params', {})
            )
            
            return jsonify({
                'session_id': session_id,
                'status': 'created'
            })
        except Exception as e:
            self.logger.error(f"Create session error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def get_session(self, session_id: str):
        """Get session details."""
        try:
            report = self.adaptive_processor.get_adaptation_report(session_id)
            
            if not report:
                return jsonify({'error': 'Session not found'}), 404
            
            return jsonify(report)
        except Exception as e:
            self.logger.error(f"Get session error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def stop_session(self, session_id: str):
        """Stop processing session."""
        try:
            self.adaptive_processor.complete_processing(session_id)
            
            return jsonify({
                'session_id': session_id,
                'status': 'stopped'
            })
        except Exception as e:
            self.logger.error(f"Stop session error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def get_metrics(self, session_id: str):
        """Get current metrics for session."""
        try:
            if session_id not in self.adaptive_processor.active_processing:
                return jsonify({'error': 'Session not found'}), 404
            
            state = self.adaptive_processor.active_processing[session_id]
            
            return jsonify({
                'session_id': session_id,
                'metrics': state.performance_metrics.to_dict(),
                'quality': state.quality_metrics,
                'timestamp': datetime.utcnow().isoformat()
            })
        except Exception as e:
            self.logger.error(f"Get metrics error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def get_metric_history(self, session_id: str):
        """Get metric history for session."""
        try:
            # Get from learning engine's metric buffer
            history = []
            
            # Filter metric buffer for session
            with self.learning_engine.update_lock:
                for entry in self.learning_engine.metric_buffer:
                    if entry.get('session_id') == session_id:
                        history.append({
                            'timestamp': entry['timestamp'].isoformat(),
                            'metrics': entry['metrics']
                        })
            
            return jsonify({
                'session_id': session_id,
                'history': history[-100:],  # Last 100 entries
                'count': len(history)
            })
        except Exception as e:
            self.logger.error(f"Get metric history error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def force_adaptation(self):
        """Force parameter adaptation."""
        try:
            data = request.get_json()
            session_id = data.get('session_id')
            
            if not session_id:
                return jsonify({'error': 'session_id required'}), 400
            
            # Force adaptation
            new_params = self.adaptive_processor.adapt_parameters(session_id, force=True)
            
            if new_params:
                return jsonify({
                    'status': 'adapted',
                    'new_params': new_params
                })
            else:
                return jsonify({
                    'status': 'no_changes',
                    'message': 'No adaptations needed'
                })
        except Exception as e:
            self.logger.error(f"Force adaptation error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def optimize_parameters(self):
        """Optimize processing parameters."""
        try:
            data = request.get_json()
            session_id = data.get('session_id')
            
            if not session_id:
                return jsonify({'error': 'session_id required'}), 400
            
            # Get dynamic adjustments
            adjustments = self.adaptive_processor.get_dynamic_adjustments(session_id)
            
            return jsonify({
                'session_id': session_id,
                'optimized_params': adjustments
            })
        except Exception as e:
            self.logger.error(f"Optimize parameters error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def set_optimization_mode(self):
        """Set optimization mode."""
        try:
            data = request.get_json()
            mode = data.get('mode')
            
            valid_modes = ['quality', 'speed', 'balanced', 'adaptive']
            if mode not in valid_modes:
                return jsonify({'error': f'Invalid mode. Must be one of: {valid_modes}'}), 400
            
            # Update optimizer mode
            from ...agents.ai_ml.real_time_learning.live_optimizer import OptimizationMode
            self.adaptive_processor.live_optimizer.mode = OptimizationMode(mode)
            
            return jsonify({
                'status': 'updated',
                'mode': mode
            })
        except Exception as e:
            self.logger.error(f"Set optimization mode error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def get_patterns(self):
        """Get detected patterns."""
        try:
            patterns = []
            
            # Get patterns from streaming learner
            learner = self.adaptive_processor.streaming_learner
            for pattern in list(learner.active_patterns.values())[:20]:
                patterns.append({
                    'id': pattern.pattern_id,
                    'type': pattern.pattern_type,
                    'confidence': pattern.confidence,
                    'occurrences': pattern.occurrence_count,
                    'first_seen': pattern.first_seen.isoformat(),
                    'last_seen': pattern.last_seen.isoformat()
                })
            
            return jsonify({
                'patterns': patterns,
                'total': len(learner.active_patterns),
                'emerging': list(learner.emerging_patterns)[:10]
            })
        except Exception as e:
            self.logger.error(f"Get patterns error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def get_trends(self):
        """Get identified trends."""
        try:
            trends = []
            
            # Get trends from streaming learner
            learner = self.adaptive_processor.streaming_learner
            for trend in list(learner.active_trends.values())[:20]:
                trends.append({
                    'id': trend.trend_id,
                    'type': trend.trend_type,
                    'direction': trend.direction,
                    'strength': trend.strength,
                    'current_value': trend.current_value,
                    'predicted_value': trend.predicted_value,
                    'confidence': trend.confidence
                })
            
            return jsonify({
                'trends': trends,
                'total': len(learner.active_trends)
            })
        except Exception as e:
            self.logger.error(f"Get trends error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def get_anomalies(self):
        """Get detected anomalies."""
        try:
            anomalies = []
            
            # Get anomalies from streaming learner
            learner = self.adaptive_processor.streaming_learner
            for anomaly in list(learner.anomaly_buffer)[-20:]:
                anomalies.append({
                    'timestamp': anomaly['timestamp'].isoformat(),
                    'severity': anomaly['severity'],
                    'reconstruction_error': anomaly['reconstruction_error'],
                    'threshold': anomaly['threshold']
                })
            
            return jsonify({
                'anomalies': anomalies,
                'total': len(learner.anomaly_buffer)
            })
        except Exception as e:
            self.logger.error(f"Get anomalies error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def get_session_report(self, session_id: str):
        """Get comprehensive session report."""
        try:
            # Get adaptation report
            adaptation_report = self.adaptive_processor.get_adaptation_report(session_id)
            
            if not adaptation_report:
                return jsonify({'error': 'Session not found'}), 404
            
            # Add learning statistics
            learning_stats = self.learning_engine.get_statistics()
            
            # Combine reports
            report = {
                'session': adaptation_report,
                'learning': learning_stats,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            return jsonify(report)
        except Exception as e:
            self.logger.error(f"Get session report error: {e}")
            return jsonify({'error': str(e)}), 500
    
    def serve_manifest(self):
        """Serve PWA manifest."""
        manifest = {
            "name": "Auriel AI Real-Time Dashboard",
            "short_name": "Auriel RT",
            "description": "Real-time performance monitoring for video processing",
            "start_url": "/",
            "display": "standalone",
            "background_color": "#1a1a1a",
            "theme_color": "#00d4ff",
            "icons": [
                {
                    "src": "/static/icon-192.png",
                    "sizes": "192x192",
                    "type": "image/png"
                },
                {
                    "src": "/static/icon-512.png",
                    "sizes": "512x512",
                    "type": "image/png"
                }
            ]
        }
        
        return jsonify(manifest)
    
    def serve_service_worker(self):
        """Serve service worker for PWA."""
        return send_from_directory(
            str(Path(__file__).parent / 'mobile'),
            'service_worker.js',
            mimetype='application/javascript'
        )
    
    def serve_static(self, path):
        """Serve static files."""
        return send_from_directory(
            str(Path(__file__).parent / 'static'),
            path
        )
    
    def _get_uptime(self) -> float:
        """Get server uptime in seconds."""
        # Simplified - in production, track actual start time
        return 0.0
    
    def run(self):
        """Run the dashboard API."""
        # Start components
        self.learning_engine.start()
        
        # Run Flask app
        self.app.run(
            host=self.host,
            port=self.port,
            debug=False,
            threaded=True
        )
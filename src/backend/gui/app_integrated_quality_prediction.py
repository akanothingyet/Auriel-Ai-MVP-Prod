"""
Quality Prediction GUI Integration
=================================

Cross-platform GUI for the Quality Prediction System (Checkpoint 1.13).
Provides real-time quality assessment, improvement suggestions, and confidence analysis.
"""

import os
import sys
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import threading
import uuid

# Flask imports
from flask import Flask, render_template, request, jsonify, session, send_from_directory
from flask_socketio import SocketIO, emit, join_room, leave_room
import secrets

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Quality prediction imports
from agents.ai_ml.quality_prediction.quality_prediction_engine import QualityPredictionEngine
from agents.ai_ml.quality_prediction.security.secure_quality_predictor import SecureQualityPredictor
from core.gpu.manager import GPUManager

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Global components
quality_engine = None
secure_predictor = None
gpu_manager = None


def initialize_quality_prediction():
    """Initialize quality prediction components."""
    global quality_engine, secure_predictor, gpu_manager
    
    try:
        # Initialize GPU manager
        gpu_manager = GPUManager()
        logger.info(f"GPU Available: {gpu_manager.is_available()}")
        
        # Initialize quality prediction engine
        config = {
            'success_predictor': {
                'input_dim': 512,
                'hidden_dims': [512, 256, 128],
                'learning_rate': 1e-4
            },
            'platform_predictor': {
                'input_dim': 512,
                'platform_embedding_dim': 64,
                'hidden_dims': [512, 256, 128]
            },
            'confidence_level': 0.95,
            'min_samples': 10,
            'min_impact_threshold': 0.1
        }
        
        quality_engine = QualityPredictionEngine(config, gpu_manager)
        
        # Initialize secure wrapper
        secure_predictor = SecureQualityPredictor(
            quality_engine,
            max_requests_per_minute=100,
            max_requests_per_hour=2000,
            enable_adversarial_detection=True
        )
        
        logger.info("Quality prediction system initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize quality prediction system: {e}")
        raise


@app.route('/')
def index():
    """Main quality prediction interface."""
    return render_template('quality_prediction.html')


@app.route('/api/predict_quality', methods=['POST'])
def predict_quality():
    """API endpoint for quality prediction."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        video_features = data.get('video_features', {})
        platform = data.get('platform', 'general')
        client_id = session.get('client_id')
        
        # Generate client ID if not exists
        if not client_id:
            client_id = str(uuid.uuid4())
            session['client_id'] = client_id
            
        # Perform secure prediction
        result = secure_predictor.secure_predict_quality(
            video_features=video_features,
            platform=platform,
            client_id=client_id,
            include_suggestions=True,
            include_confidence=True
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in quality prediction API: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/batch_predict_quality', methods=['POST'])
def batch_predict_quality():
    """API endpoint for batch quality prediction."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        video_list = data.get('video_list', [])
        platform = data.get('platform', 'general')
        client_id = session.get('client_id')
        
        # Generate client ID if not exists
        if not client_id:
            client_id = str(uuid.uuid4())
            session['client_id'] = client_id
            
        # Perform secure batch prediction
        results = secure_predictor.secure_batch_predict_quality(
            video_list=video_list,
            platform=platform,
            client_id=client_id,
            max_workers=4
        )
        
        return jsonify({'results': results})
        
    except Exception as e:
        logger.error(f"Error in batch quality prediction API: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/compare_platforms', methods=['POST'])
def compare_platforms():
    """API endpoint for platform comparison."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        video_features = data.get('video_features', {})
        platforms = data.get('platforms', ['tiktok', 'youtube', 'instagram'])
        
        # Perform platform comparison
        comparison_result = quality_engine.compare_platforms(
            video_features=video_features,
            platforms=platforms
        )
        
        return jsonify(comparison_result)
        
    except Exception as e:
        logger.error(f"Error in platform comparison API: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/system_health')
def system_health():
    """API endpoint for system health check."""
    try:
        health_status = quality_engine.get_system_health()
        security_metrics = secure_predictor.get_security_metrics()
        
        return jsonify({
            'system_health': health_status,
            'security_metrics': security_metrics
        })
        
    except Exception as e:
        logger.error(f"Error getting system health: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/performance_metrics')
def performance_metrics():
    """API endpoint for performance metrics."""
    try:
        metrics = quality_engine.get_performance_metrics()
        return jsonify(metrics)
        
    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        return jsonify({'error': str(e)}), 500


@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    client_id = str(uuid.uuid4())
    session['client_id'] = client_id
    join_room(client_id)
    
    emit('connected', {
        'client_id': client_id,
        'timestamp': datetime.now().isoformat()
    })
    
    logger.info(f"Client {client_id} connected")


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    client_id = session.get('client_id')
    if client_id:
        leave_room(client_id)
        logger.info(f"Client {client_id} disconnected")


@socketio.on('real_time_prediction')
def handle_real_time_prediction(data):
    """Handle real-time prediction requests."""
    try:
        client_id = session.get('client_id')
        video_features = data.get('video_features', {})
        platform = data.get('platform', 'general')
        
        # Perform prediction
        result = secure_predictor.secure_predict_quality(
            video_features=video_features,
            platform=platform,
            client_id=client_id,
            include_suggestions=True,
            include_confidence=True
        )
        
        # Emit result to client
        emit('prediction_result', result, room=client_id)
        
    except Exception as e:
        logger.error(f"Error in real-time prediction: {e}")
        emit('prediction_error', {'error': str(e)}, room=session.get('client_id'))


@socketio.on('feature_update')
def handle_feature_update(data):
    """Handle real-time feature updates."""
    try:
        client_id = session.get('client_id')
        updated_features = data.get('features', {})
        platform = data.get('platform', 'general')
        
        # Perform quick prediction
        result = secure_predictor.secure_predict_quality(
            video_features=updated_features,
            platform=platform,
            client_id=client_id,
            include_suggestions=False,  # Skip suggestions for real-time updates
            include_confidence=False
        )
        
        # Emit lightweight result
        emit('feature_update_result', {
            'success_probability': result.get('overall_assessment', {}).get('overall_score', 0.5),
            'quality_level': result.get('overall_assessment', {}).get('quality_level', 'unknown'),
            'platform_optimization': result.get('platform_prediction', {}).get('optimization_score', 0.5),
            'timestamp': datetime.now().isoformat()
        }, room=client_id)
        
    except Exception as e:
        logger.error(f"Error in feature update: {e}")
        emit('feature_update_error', {'error': str(e)}, room=session.get('client_id'))


def generate_demo_data():
    """Generate demo data for testing."""
    return {
        'video_features': {
            'hook_strength': 0.7,
            'visual_quality': 0.8,
            'audio_quality': 0.6,
            'engagement_triggers': 0.5,
            'content_quality': 0.7,
            'technical_quality': 0.8,
            'duration': 45,
            'aspect_ratio': '9:16',
            'story_coherence': 0.6,
            'emotional_peaks': 0.7,
            'trending_elements': 0.4,
            'shareability_score': 0.6,
            'platform_optimization': {
                'tiktok': {
                    'format_compliance': 0.9,
                    'duration_optimization': 0.8,
                    'aspect_ratio_score': 1.0,
                    'algorithm_alignment': 0.6
                },
                'youtube': {
                    'format_compliance': 0.6,
                    'duration_optimization': 0.3,
                    'aspect_ratio_score': 0.4,
                    'algorithm_alignment': 0.5
                },
                'instagram': {
                    'format_compliance': 0.8,
                    'duration_optimization': 0.9,
                    'aspect_ratio_score': 1.0,
                    'algorithm_alignment': 0.7
                }
            }
        },
        'platforms': ['tiktok', 'youtube', 'instagram'],
        'demo_mode': True
    }


@app.route('/api/demo_data')
def get_demo_data():
    """Get demo data for testing."""
    return jsonify(generate_demo_data())


@app.route('/api/demo_prediction', methods=['POST'])
def demo_prediction():
    """Demo prediction endpoint."""
    try:
        data = request.get_json()
        platform = data.get('platform', 'tiktok')
        demo_data = generate_demo_data()
        
        # Modify demo data based on platform
        if platform == 'youtube':
            demo_data['video_features']['duration'] = 180
            demo_data['video_features']['aspect_ratio'] = '16:9'
        elif platform == 'instagram':
            demo_data['video_features']['duration'] = 30
            demo_data['video_features']['aspect_ratio'] = '1:1'
            
        # Generate demo prediction
        demo_result = {
            'timestamp': datetime.now().isoformat(),
            'platform': platform,
            'from_cache': False,
            'demo_mode': True,
            'success_prediction': {
                'success_probability': 0.75,
                'success_category': 'medium-high',
                'confidence': 0.8,
                'factor_scores': {
                    'content_quality': 0.7,
                    'viral_patterns': 0.6,
                    'platform_alignment': 0.8,
                    'emotional_engagement': 0.7,
                    'technical_quality': 0.8,
                    'timing_optimization': 0.6,
                    'trend_alignment': 0.4
                }
            },
            'platform_prediction': {
                'platform': platform,
                'success_probability': 0.8,
                'success_category': 'high',
                'confidence': 0.85,
                'optimization_score': 0.8,
                'recommendations': [
                    {
                        'category': 'trending',
                        'priority': 'medium',
                        'message': f'Add trending elements for {platform}',
                        'current_score': 0.4
                    },
                    {
                        'category': 'engagement',
                        'priority': 'high',
                        'message': 'Strengthen engagement triggers',
                        'current_score': 0.5
                    }
                ]
            },
            'overall_assessment': {
                'overall_score': 0.77,
                'quality_level': 'good',
                'recommendation': 'Good quality with some optimization opportunities',
                'confidence_rating': 'high'
            },
            'quality_breakdown': {
                'content_quality': 0.7,
                'technical_quality': 0.8,
                'engagement_potential': 0.6,
                'platform_alignment': 0.8,
                'viral_potential': 0.5,
                'production_value': 0.7
            }
        }
        
        return jsonify(demo_result)
        
    except Exception as e:
        logger.error(f"Error in demo prediction: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    try:
        # Initialize quality prediction system
        initialize_quality_prediction()
        
        # Start the application
        port = int(os.environ.get('PORT', 5000))
        debug = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
        
        logger.info(f"Starting Quality Prediction GUI on port {port}")
        socketio.run(app, host='0.0.0.0', port=port, debug=debug)
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        sys.exit(1)
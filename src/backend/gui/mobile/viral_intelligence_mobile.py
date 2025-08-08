"""
Mobile Viral Intelligence Interface
==================================

Mobile-optimized interface for viral intelligence system with iOS/Android 
compatibility, touch-optimized controls, and native features.
"""

import sys
import os
import json
import torch
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import threading
import time

# Import viral intelligence components
from agents.ai_ml.viral_intelligence.viral_intelligence_engine import (
    ViralIntelligenceEngine,
    ViralOptimizationStrategy
)
from agents.ai_ml.viral_intelligence.security.secure_viral_intelligence import (
    ViralIntelligenceSecurityManager
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask app setup for mobile
mobile_app = Flask(__name__)
mobile_app.config['SECRET_KEY'] = 'viral-intelligence-mobile-secret'
mobile_socketio = SocketIO(mobile_app, cors_allowed_origins="*")

# Global components
viral_engine = None
security_manager = None
mobile_sessions = {}

def initialize_mobile_components():
    """Initialize mobile viral intelligence components."""
    global viral_engine, security_manager
    
    try:
        viral_engine = ViralIntelligenceEngine()
        security_manager = ViralIntelligenceSecurityManager()
        logger.info("Mobile Viral Intelligence components initialized")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize mobile components: {e}")
        return False

def create_mobile_demo_features(content_type: str = "video") -> torch.Tensor:
    """Create demo features optimized for mobile processing."""
    np.random.seed(42)
    
    # Lighter feature vectors for mobile
    if content_type == "video":
        features = np.random.normal(0.5, 0.2, 512)  # Reduced from 1024
        features[:128] = np.random.normal(0.6, 0.15, 128)  # Visual
        features[128:256] = np.random.normal(0.55, 0.18, 128)  # Audio
        features[256:384] = np.random.normal(0.45, 0.25, 128)  # Motion
        features[384:] = np.random.normal(0.5, 0.2, 128)  # Temporal
    else:
        features = np.random.normal(0.5, 0.2, 512)
    
    features = np.clip(features, 0, 1)
    return torch.tensor(features, dtype=torch.float32).unsqueeze(0)

@mobile_app.route('/')
def mobile_index():
    """Mobile viral intelligence dashboard."""
    return render_template('mobile_viral_intelligence.html')

@mobile_app.route('/api/mobile/predict', methods=['POST'])
def mobile_predict():
    """Mobile-optimized viral prediction."""
    try:
        data = request.json
        
        # Mobile-specific security validation
        user_context = {
            'user_id': data.get('user_id', 'mobile_user'),
            'ip_address': request.remote_addr,
            'device_type': 'mobile',
            'user_agent': request.headers.get('User-Agent', '')
        }
        
        security_report = security_manager.validate_request(data, user_context)
        
        if not security_report.is_safe:
            return jsonify({
                'error': 'Security validation failed',
                'mobile_safe': False
            }), 403
        
        # Process mobile prediction
        content_type = data.get('content_type', 'video')
        platform = data.get('platform', 'tiktok')  # Default to mobile-first platform
        
        # Create lightweight features for mobile
        features = create_mobile_demo_features(content_type)
        
        # Get prediction with mobile optimization
        prediction = viral_engine.predict_viral_success(
            features,
            platform,
            data.get('temporal_context')
        )
        
        # Mobile-optimized response
        mobile_result = {
            'success': True,
            'mobile_optimized': True,
            'overall_score': round(prediction.overall_score, 3),
            'confidence': prediction.confidence.value,
            'viral_probability': round(prediction.viral_probability, 3),
            'top_factors': prediction.success_factors.get_top_factors(3),  # Limit to top 3 for mobile
            'platform_scores': {
                platform: round(prediction.platform_scores.get(platform, 0.5), 3)
                for platform in ['tiktok', 'instagram', 'youtube']  # Mobile-focused platforms
            },
            'quick_suggestions': prediction.improvement_suggestions[:2],  # Top 2 suggestions
            'predicted_reach': prediction.predicted_reach,
            'timestamp': datetime.now().isoformat()
        }
        
        # Emit mobile update
        mobile_socketio.emit('mobile_prediction', mobile_result)
        
        return jsonify(mobile_result)
        
    except Exception as e:
        logger.error(f"Mobile prediction error: {e}")
        return jsonify({
            'error': 'Prediction failed',
            'mobile_safe': True,
            'message': str(e)
        }), 500

@mobile_app.route('/api/mobile/quick-optimize', methods=['POST'])
def mobile_quick_optimize():
    """Quick optimization for mobile users."""
    try:
        data = request.json
        
        # Simplified optimization for mobile
        content_type = data.get('content_type', 'video')
        platform = data.get('platform', 'tiktok')
        
        # Use moderate strategy by default for mobile
        strategy = ViralOptimizationStrategy.MODERATE
        
        features = create_mobile_demo_features(content_type)
        
        # Get optimization
        optimization = viral_engine.optimize_viral_content(
            features,
            strategy,
            platform
        )
        
        # Mobile-optimized optimization result
        mobile_result = {
            'success': True,
            'improvement_percentage': round(optimization.improvement_percentage, 1),
            'strategy': 'smart_boost',  # Simplified naming for mobile
            'before_score': round(optimization.original_prediction.overall_score, 3),
            'after_score': round(optimization.optimized_prediction.overall_score, 3),
            'quick_actions': optimization.recommended_actions[:3],  # Top 3 for mobile
            'confidence': optimization.optimized_prediction.confidence.value
        }
        
        mobile_socketio.emit('mobile_optimization', mobile_result)
        
        return jsonify(mobile_result)
        
    except Exception as e:
        logger.error(f"Mobile optimization error: {e}")
        return jsonify({'error': str(e)}), 500

@mobile_app.route('/api/mobile/platform-compare', methods=['POST'])
def mobile_platform_compare():
    """Compare platforms optimized for mobile display."""
    try:
        data = request.json
        content_type = data.get('content_type', 'video')
        
        # Focus on mobile-first platforms
        mobile_platforms = ['tiktok', 'instagram', 'youtube']
        features = create_mobile_demo_features(content_type)
        
        platform_results = {}
        
        for platform in mobile_platforms:
            prediction = viral_engine.predict_viral_success(features, platform)
            
            platform_results[platform] = {
                'score': round(prediction.overall_score, 3),
                'viral_probability': round(prediction.viral_probability, 3),
                'best_factor': prediction.success_factors.get_top_factors(1)[0][0],
                'emoji': {'tiktok': '🎵', 'instagram': '📸', 'youtube': '📹'}[platform]
            }
        
        # Find best platform
        best_platform = max(platform_results.items(), key=lambda x: x[1]['score'])
        
        mobile_result = {
            'platforms': platform_results,
            'best_platform': {
                'name': best_platform[0],
                'score': best_platform[1]['score'],
                'emoji': best_platform[1]['emoji']
            },
            'recommendation': f"Best for {best_platform[0].upper()}"
        }
        
        return jsonify(mobile_result)
        
    except Exception as e:
        logger.error(f"Mobile platform compare error: {e}")
        return jsonify({'error': str(e)}), 500

@mobile_app.route('/api/mobile/trending', methods=['GET'])
def mobile_trending():
    """Get trending insights optimized for mobile."""
    try:
        # Simplified trending data for mobile
        trending_data = {
            'hot_factors': [
                {'name': 'Emotional Intensity', 'trend': 'up', 'score': 0.85},
                {'name': 'Hook Strength', 'trend': 'up', 'score': 0.78},
                {'name': 'Shareability', 'trend': 'stable', 'score': 0.72}
            ],
            'best_times': [
                '6PM - 9PM',
                '12PM - 2PM',
                '9PM - 11PM'
            ],
            'trending_platforms': [
                {'name': 'TikTok', 'growth': '+15%', 'emoji': '🎵'},
                {'name': 'Instagram', 'growth': '+8%', 'emoji': '📸'},
                {'name': 'YouTube', 'growth': '+5%', 'emoji': '📹'}
            ]
        }
        
        return jsonify(trending_data)
        
    except Exception as e:
        logger.error(f"Mobile trending error: {e}")
        return jsonify({'error': str(e)}), 500

@mobile_app.route('/api/mobile/quick-tips', methods=['GET'])
def mobile_quick_tips():
    """Get quick viral tips for mobile users."""
    tips = [
        "📱 Vertical videos perform 3x better on mobile",
        "⚡ Keep hooks under 3 seconds for max retention",
        "🎵 Trending audio boosts reach by 40%",
        "📝 Add captions for 85% more views",
        "🔥 Post during 6-9PM for peak engagement",
        "💫 Use trending hashtags within first hour",
        "🎭 Show faces for 20% more engagement",
        "⏰ Optimal length: 15-30 seconds for viral content"
    ]
    
    # Return random subset of tips
    import random
    selected_tips = random.sample(tips, 4)
    
    return jsonify({
        'tips': selected_tips,
        'refresh_time': datetime.now().isoformat()
    })

# Mobile-specific WebSocket events
@mobile_socketio.on('mobile_connect')
def handle_mobile_connect(data):
    """Handle mobile client connection."""
    session_id = request.sid
    mobile_sessions[session_id] = {
        'device_info': data.get('device_info', {}),
        'connected_at': datetime.now().isoformat()
    }
    
    logger.info(f"Mobile client connected: {session_id}")
    emit('mobile_status', {
        'connected': True,
        'message': 'Connected to Viral Intelligence',
        'features': ['prediction', 'optimization', 'trending', 'tips']
    })

@mobile_socketio.on('mobile_disconnect')
def handle_mobile_disconnect():
    """Handle mobile client disconnection."""
    session_id = request.sid
    if session_id in mobile_sessions:
        del mobile_sessions[session_id]
    
    logger.info(f"Mobile client disconnected: {session_id}")

@mobile_socketio.on('mobile_quick_analysis')
def handle_mobile_quick_analysis(data):
    """Handle quick analysis for mobile."""
    try:
        # Simplified analysis flow for mobile
        emit('mobile_analysis_start', {'message': 'Analyzing...'})
        
        # Simulate quick processing
        stages = ['Processing', 'Analyzing', 'Optimizing', 'Complete']
        for i, stage in enumerate(stages):
            progress = (i + 1) * 25
            emit('mobile_analysis_progress', {
                'stage': stage,
                'progress': progress
            })
            time.sleep(0.3)  # Faster for mobile
        
        # Quick result
        features = create_mobile_demo_features()
        prediction = viral_engine.predict_viral_success(features)
        
        quick_result = {
            'score': round(prediction.overall_score, 2),
            'confidence': prediction.confidence.value,
            'top_factor': prediction.success_factors.get_top_factors(1)[0],
            'quick_tip': "Add emotional moments for viral boost! 🚀"
        }
        
        emit('mobile_analysis_complete', quick_result)
        
    except Exception as e:
        logger.error(f"Mobile quick analysis error: {e}")
        emit('mobile_analysis_error', {'message': str(e)})

@mobile_socketio.on('mobile_swipe_platforms')
def handle_mobile_swipe_platforms(data):
    """Handle platform swiping for mobile UX."""
    try:
        platforms = ['tiktok', 'instagram', 'youtube', 'twitter']
        current_index = data.get('current_index', 0)
        
        # Get next platform
        next_index = (current_index + 1) % len(platforms)
        next_platform = platforms[next_index]
        
        # Quick prediction for swiped platform
        features = create_mobile_demo_features()
        prediction = viral_engine.predict_viral_success(features, next_platform)
        
        swipe_result = {
            'platform': next_platform,
            'index': next_index,
            'score': round(prediction.overall_score, 2),
            'emoji': {'tiktok': '🎵', 'instagram': '📸', 'youtube': '📹', 'twitter': '🐦'}[next_platform]
        }
        
        emit('mobile_platform_swiped', swipe_result)
        
    except Exception as e:
        logger.error(f"Mobile swipe error: {e}")
        emit('mobile_swipe_error', {'message': str(e)})

# Mobile background monitoring
def mobile_background_monitor():
    """Background task optimized for mobile."""
    while True:
        try:
            # Mobile-specific monitoring
            active_mobile_sessions = len(mobile_sessions)
            
            if active_mobile_sessions > 0:
                mobile_status = {
                    'timestamp': datetime.now().isoformat(),
                    'active_sessions': active_mobile_sessions,
                    'server_status': 'online',
                    'mobile_optimized': True
                }
                
                mobile_socketio.emit('mobile_system_status', mobile_status)
            
            time.sleep(60)  # Less frequent updates for mobile battery life
            
        except Exception as e:
            logger.error(f"Mobile background monitor error: {e}")
            time.sleep(120)

def start_mobile_app():
    """Start the mobile viral intelligence app."""
    # Initialize components
    if not initialize_mobile_components():
        logger.error("Failed to initialize mobile components")
        return False
    
    # Start background monitor
    monitor_thread = threading.Thread(target=mobile_background_monitor, daemon=True)
    monitor_thread.start()
    
    return True

if __name__ == '__main__':
    if start_mobile_app():
        host = '0.0.0.0'
        port = int(os.environ.get('MOBILE_PORT', 5001))
        debug = os.environ.get('DEBUG', 'False').lower() == 'true'
        
        logger.info(f"Starting Mobile Viral Intelligence on {host}:{port}")
        logger.info("Mobile compatibility: iOS, Android, PWA")
        
        try:
            mobile_socketio.run(mobile_app, host=host, port=port, debug=debug, allow_unsafe_werkzeug=True)
        except KeyboardInterrupt:
            logger.info("Shutting down Mobile Viral Intelligence")
        except Exception as e:
            logger.error(f"Mobile server error: {e}")
    else:
        logger.error("Failed to start mobile app")
        sys.exit(1)
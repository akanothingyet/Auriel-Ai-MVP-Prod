"""
Viral Intelligence GUI Application - Cross-Platform
=================================================

Desktop GUI interface for viral intelligence system with Windows/macOS/Linux 
compatibility, responsive design, and real-time updates.
"""

import sys
import os
import asyncio
import json
import numpy as np
import torch
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import asdict
import logging

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_socketio import SocketIO, emit
import threading
import time

# Import viral intelligence components
from agents.ai_ml.viral_intelligence.viral_intelligence_engine import (
    ViralIntelligenceEngine,
    ViralPrediction,
    ViralOptimizationResult,
    ViralOptimizationStrategy,
    ViralPredictionConfidence
)
from agents.ai_ml.viral_intelligence.security.secure_viral_intelligence import (
    ViralIntelligenceSecurityManager,
    ThreatLevel,
    SecurityAction
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask app setup
app = Flask(__name__)
app.config['SECRET_KEY'] = 'viral-intelligence-secret-key'
socketio = SocketIO(app, cors_allowed_origins="*")

# Global components
viral_intelligence_engine = None
security_manager = None
processing_status = {'active': False, 'current_job': None}
job_queue = []
results_cache = {}

def initialize_components():
    """Initialize viral intelligence components."""
    global viral_intelligence_engine, security_manager
    
    try:
        # Initialize viral intelligence engine
        viral_intelligence_engine = ViralIntelligenceEngine()
        logger.info("Viral Intelligence Engine initialized")
        
        # Initialize security manager
        security_manager = ViralIntelligenceSecurityManager()
        logger.info("Security Manager initialized")
        
        return True
    except Exception as e:
        logger.error(f"Failed to initialize components: {e}")
        return False

def create_demo_features(content_type: str = "video") -> torch.Tensor:
    """Create demo features for testing."""
    np.random.seed(42)  # For reproducible demo
    
    # Generate realistic feature vectors
    if content_type == "video":
        # Video features: visual + audio + motion
        features = np.random.normal(0.5, 0.2, 1024)
        features[:256] = np.random.normal(0.6, 0.15, 256)  # Visual features
        features[256:512] = np.random.normal(0.55, 0.18, 256)  # Audio features
        features[512:768] = np.random.normal(0.45, 0.25, 256)  # Motion features
        features[768:] = np.random.normal(0.5, 0.2, 256)  # Temporal features
    else:
        features = np.random.normal(0.5, 0.2, 1024)
    
    # Ensure features are in valid range
    features = np.clip(features, 0, 1)
    
    return torch.tensor(features, dtype=torch.float32).unsqueeze(0)

@app.route('/')
def index():
    """Main viral intelligence dashboard."""
    return render_template('viral_intelligence_dashboard.html')

@app.route('/api/predict', methods=['POST'])
def predict_viral_success():
    """Predict viral success for content."""
    try:
        data = request.json
        
        # Security validation
        user_context = {
            'user_id': data.get('user_id', 'anonymous'),
            'ip_address': request.remote_addr
        }
        
        security_report = security_manager.validate_request(data, user_context)
        
        if not security_report.is_safe:
            return jsonify({
                'error': 'Security validation failed',
                'threats': [threat.threat_type for threat in security_report.threats_detected],
                'action': security_report.action_taken.value
            }), 403
        
        # Process prediction request
        content_type = data.get('content_type', 'video')
        platform_context = data.get('platform', 'general')
        
        # Create features (in production, this would be from actual content)
        if 'features' in data:
            features = torch.tensor(data['features'], dtype=torch.float32).unsqueeze(0)
        else:
            features = create_demo_features(content_type)
        
        # Get prediction
        prediction = viral_intelligence_engine.predict_viral_success(
            features,
            platform_context,
            data.get('temporal_context')
        )
        
        # Store result
        job_id = f"prediction_{int(time.time() * 1000)}"
        results_cache[job_id] = prediction
        
        # Convert to serializable format
        result = {
            'job_id': job_id,
            'overall_score': prediction.overall_score,
            'confidence': prediction.confidence.value,
            'viral_probability': prediction.viral_probability,
            'success_factors': {
                'novelty_score': prediction.success_factors.novelty_score,
                'emotional_intensity': prediction.success_factors.emotional_intensity,
                'shareability': prediction.success_factors.shareability,
                'timing_perfection': prediction.success_factors.timing_perfection,
                'hook_strength': prediction.success_factors.hook_strength,
                'memetic_potential': prediction.success_factors.memetic_potential,
                'platform_alignment': prediction.success_factors.platform_alignment,
                'trend_alignment': prediction.success_factors.trend_alignment,
                'content_quality': prediction.success_factors.content_quality,
                'engagement_prediction': prediction.success_factors.engagement_prediction
            },
            'predicted_reach': prediction.predicted_reach,
            'predicted_engagement': prediction.predicted_engagement,
            'time_to_viral': prediction.time_to_viral,
            'peak_viral_window': prediction.peak_viral_window,
            'viral_moments_count': len(prediction.viral_moments),
            'platform_scores': prediction.platform_scores,
            'risk_assessment': prediction.risk_assessment,
            'optimization_opportunities': prediction.optimization_opportunities,
            'improvement_suggestions': prediction.improvement_suggestions,
            'predicted_trajectory': prediction.predicted_trajectory,
            'timestamp': datetime.now().isoformat()
        }
        
        # Emit real-time update
        socketio.emit('prediction_complete', result)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/optimize', methods=['POST'])
def optimize_viral_content():
    """Optimize content for viral success."""
    try:
        data = request.json
        
        # Security validation
        user_context = {
            'user_id': data.get('user_id', 'anonymous'),
            'ip_address': request.remote_addr
        }
        
        security_report = security_manager.validate_request(data, user_context)
        
        if not security_report.is_safe:
            return jsonify({
                'error': 'Security validation failed',
                'action': security_report.action_taken.value
            }), 403
        
        # Process optimization request
        content_type = data.get('content_type', 'video')
        platform_context = data.get('platform', 'general')
        strategy = ViralOptimizationStrategy(data.get('strategy', 'moderate'))
        
        # Create features
        if 'features' in data:
            features = torch.tensor(data['features'], dtype=torch.float32).unsqueeze(0)
        else:
            features = create_demo_features(content_type)
        
        # Get optimization
        optimization = viral_intelligence_engine.optimize_viral_content(
            features,
            strategy,
            platform_context
        )
        
        # Store result
        job_id = f"optimization_{int(time.time() * 1000)}"
        results_cache[job_id] = optimization
        
        # Convert to serializable format
        result = {
            'job_id': job_id,
            'improvement_percentage': optimization.improvement_percentage,
            'optimization_strategy': optimization.optimization_strategy.value,
            'applied_modifications': optimization.applied_modifications,
            'confidence_interval': optimization.confidence_interval,
            'success_probability': optimization.success_probability,
            'recommended_actions': optimization.recommended_actions,
            'original_prediction': {
                'overall_score': optimization.original_prediction.overall_score,
                'confidence': optimization.original_prediction.confidence.value,
                'viral_probability': optimization.original_prediction.viral_probability
            },
            'optimized_prediction': {
                'overall_score': optimization.optimized_prediction.overall_score,
                'confidence': optimization.optimized_prediction.confidence.value,
                'viral_probability': optimization.optimized_prediction.viral_probability
            },
            'a_b_variants': optimization.a_b_variants,
            'timestamp': datetime.now().isoformat()
        }
        
        # Emit real-time update
        socketio.emit('optimization_complete', result)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Optimization error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/intelligence-report', methods=['GET'])
def get_intelligence_report():
    """Get comprehensive intelligence report."""
    try:
        report = viral_intelligence_engine.get_intelligence_report()
        security_metrics = security_manager.get_security_metrics()
        
        # Combine reports
        combined_report = {
            'intelligence': report,
            'security': security_metrics,
            'system_health': {
                'components_status': 'operational',
                'last_update': datetime.now().isoformat(),
                'active_jobs': len(job_queue),
                'cached_results': len(results_cache)
            }
        }
        
        return jsonify(combined_report)
        
    except Exception as e:
        logger.error(f"Intelligence report error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/ab-test', methods=['POST'])
def create_ab_test():
    """Create A/B test for viral optimization."""
    try:
        data = request.json
        
        # Security validation
        user_context = {
            'user_id': data.get('user_id', 'anonymous'),
            'ip_address': request.remote_addr
        }
        
        security_report = security_manager.validate_request(data, user_context)
        
        if not security_report.is_safe:
            return jsonify({
                'error': 'Security validation failed'
            }), 403
        
        # Create A/B test variants
        features = create_demo_features(data.get('content_type', 'video'))
        
        variants = []
        strategies = [
            ViralOptimizationStrategy.CONSERVATIVE,
            ViralOptimizationStrategy.MODERATE,
            ViralOptimizationStrategy.AGGRESSIVE
        ]
        
        for i, strategy in enumerate(strategies):
            optimization = viral_intelligence_engine.optimize_viral_content(
                features,
                strategy,
                data.get('platform', 'general')
            )
            
            variants.append({
                'variant_id': f'variant_{i+1}',
                'strategy': strategy.value,
                'overall_score': optimization.optimized_prediction.overall_score,
                'improvement_percentage': optimization.improvement_percentage,
                'confidence': optimization.optimized_prediction.confidence.value,
                'recommended_actions': optimization.recommended_actions[:3]  # Top 3
            })
        
        # Store A/B test
        ab_test_id = f"ab_test_{int(time.time() * 1000)}"
        ab_test_result = {
            'test_id': ab_test_id,
            'variants': variants,
            'recommended_variant': max(variants, key=lambda x: x['overall_score']),
            'created_at': datetime.now().isoformat()
        }
        
        results_cache[ab_test_id] = ab_test_result
        
        return jsonify(ab_test_result)
        
    except Exception as e:
        logger.error(f"A/B test error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/trends', methods=['GET'])
def get_viral_trends():
    """Get current viral trends and insights."""
    try:
        # Get intelligence report
        report = viral_intelligence_engine.get_intelligence_report()
        
        # Extract trends
        trends = {
            'trending_factors': report.get('viral_trends', {}).get('trending_factors', {}),
            'platform_performance': report.get('platform_insights', {}),
            'optimization_trends': report.get('optimization_effectiveness', {}),
            'future_predictions': report.get('future_predictions', {}),
            'recommendations': report.get('recommendations', [])
        }
        
        return jsonify(trends)
        
    except Exception as e:
        logger.error(f"Trends error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/platform-analysis', methods=['POST'])
def analyze_platform_performance():
    """Analyze performance across platforms."""
    try:
        data = request.json
        platform = data.get('platform', 'tiktok')
        
        # Create platform-specific analysis
        features = create_demo_features(data.get('content_type', 'video'))
        
        # Get predictions for different platforms
        platforms = ['tiktok', 'instagram', 'youtube', 'twitter']
        analysis = {}
        
        for p in platforms:
            prediction = viral_intelligence_engine.predict_viral_success(
                features,
                p
            )
            
            analysis[p] = {
                'overall_score': prediction.overall_score,
                'platform_score': prediction.platform_scores.get(p, 0.5),
                'viral_probability': prediction.viral_probability,
                'top_factors': prediction.success_factors.get_top_factors(3),
                'optimization_opportunities': prediction.optimization_opportunities[:3]
            }
        
        # Find best platform
        best_platform = max(analysis.items(), key=lambda x: x[1]['overall_score'])
        
        result = {
            'platform_analysis': analysis,
            'best_platform': {
                'name': best_platform[0],
                'score': best_platform[1]['overall_score']
            },
            'recommendations': [
                f"Optimize for {best_platform[0]} with score {best_platform[1]['overall_score']:.2f}",
                "Consider cross-platform strategy for maximum reach",
                "Focus on platform-specific viral factors"
            ]
        }
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Platform analysis error: {e}")
        return jsonify({'error': str(e)}), 500

@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    logger.info(f"Client connected: {request.sid}")
    emit('status', {'message': 'Connected to Viral Intelligence System'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    logger.info(f"Client disconnected: {request.sid}")

@socketio.on('real_time_analysis')
def handle_real_time_analysis(data):
    """Handle real-time analysis requests."""
    try:
        # Simulate real-time analysis
        for i in range(5):
            progress = (i + 1) * 20
            emit('analysis_progress', {
                'progress': progress,
                'stage': ['Feature Extraction', 'Pattern Analysis', 'Viral Scoring', 'Optimization', 'Complete'][i],
                'timestamp': datetime.now().isoformat()
            })
            time.sleep(0.5)
        
        # Send final result
        features = create_demo_features()
        prediction = viral_intelligence_engine.predict_viral_success(features)
        
        emit('real_time_result', {
            'overall_score': prediction.overall_score,
            'confidence': prediction.confidence.value,
            'viral_probability': prediction.viral_probability,
            'top_factors': prediction.success_factors.get_top_factors(5)
        })
        
    except Exception as e:
        logger.error(f"Real-time analysis error: {e}")
        emit('error', {'message': str(e)})

# Background task for system monitoring
def background_monitor():
    """Background task for system monitoring."""
    while True:
        try:
            # Get system metrics
            if viral_intelligence_engine:
                report = viral_intelligence_engine.get_intelligence_report()
                security_metrics = security_manager.get_security_metrics()
                
                # Emit system status
                socketio.emit('system_status', {
                    'timestamp': datetime.now().isoformat(),
                    'predictions_count': report['system_status']['total_predictions'],
                    'accuracy': report['system_status']['average_accuracy'],
                    'security_status': 'secure' if security_metrics['threat_rate'] < 0.1 else 'monitoring',
                    'active_connections': len(socketio.server.manager.rooms.get('/', {}))
                })
            
            time.sleep(30)  # Update every 30 seconds
            
        except Exception as e:
            logger.error(f"Background monitor error: {e}")
            time.sleep(60)  # Wait longer on error

if __name__ == '__main__':
    # Initialize components
    if not initialize_components():
        logger.error("Failed to initialize components")
        sys.exit(1)
    
    # Start background monitor
    monitor_thread = threading.Thread(target=background_monitor, daemon=True)
    monitor_thread.start()
    
    # Determine host and port
    host = '0.0.0.0'
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('DEBUG', 'False').lower() == 'true'
    
    logger.info(f"Starting Viral Intelligence GUI on {host}:{port}")
    logger.info("Cross-platform compatibility: Windows, macOS, Linux")
    
    # Run the application
    try:
        socketio.run(app, host=host, port=port, debug=debug, allow_unsafe_werkzeug=True)
    except KeyboardInterrupt:
        logger.info("Shutting down Viral Intelligence GUI")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)
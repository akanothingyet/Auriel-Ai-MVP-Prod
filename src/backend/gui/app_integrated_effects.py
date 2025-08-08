"""
Integrated Effects GUI Application
==================================

GUI application with intelligent effects system integration.
Provides cross-platform interface for effect selection and application.
"""

from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import os
import sys
from pathlib import Path
from datetime import datetime
import json
import uuid
from werkzeug.utils import secure_filename
import threading
import time
import logging

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

app = Flask(__name__)
CORS(app)

# Configuration
app.config['UPLOAD_FOLDER'] = str(project_root / 'data' / 'uploads')
app.config['PROCESSED_FOLDER'] = str(project_root / 'data' / 'processed')
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024 * 1024  # 2GB max file size
app.config['ALLOWED_EXTENSIONS'] = {'mp4', 'avi', 'mov', 'mkv', 'wmv', 'flv', 'webm'}

# Ensure folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to import effects components
effects_available = False
effect_selector = None
security_manager = None
intensity_optimizer = None
timing_analyzer = None

try:
    from backend.agents.ai_ml.intelligent_effects.intelligent_effect_selector import (
        IntelligentEffectSelector, SelectionCriteria, SelectionStrategy
    )
    from backend.agents.ai_ml.intelligent_effects.secure_effects_manager import (
        SecureEffectsManager, RateLimitConfig
    )
    from backend.agents.ai_ml.intelligent_effects.effect_intensity_optimizer import (
        EffectIntensityOptimizer, OptimizationObjective
    )
    from backend.agents.ai_ml.intelligent_effects.effect_timing_analyzer import (
        EffectTimingAnalyzer, TimingStrategy
    )
    from backend.agents.ai_ml.intelligent_effects.effect_engagement_mapper import (
        EffectType, EffectApplication, EngagementMetrics
    )
    
    # Initialize components
    effect_selector = IntelligentEffectSelector()
    security_manager = SecureEffectsManager()
    intensity_optimizer = EffectIntensityOptimizer()
    timing_analyzer = EffectTimingAnalyzer()
    
    effects_available = True
    logger.info("Intelligent effects components loaded successfully!")
    
except Exception as e:
    logger.warning(f"Effects components not available: {e}")
    logger.info("Running in demo mode with simulated effects processing")

# Store processing jobs and effects data
processing_jobs = {}
effect_presets = {}
user_sessions = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def get_user_session(request):
    """Get or create user session"""
    user_id = request.headers.get('X-User-ID', 'anonymous')
    source_ip = request.environ.get('REMOTE_ADDR', '127.0.0.1')
    
    if user_id not in user_sessions:
        user_sessions[user_id] = {
            'created': datetime.now(),
            'requests': 0,
            'effects_applied': 0,
            'last_activity': datetime.now()
        }
    
    user_sessions[user_id]['last_activity'] = datetime.now()
    user_sessions[user_id]['requests'] += 1
    
    return user_id, source_ip

@app.route('/')
def index():
    """Main application page"""
    return render_template('effects_interface.html')

@app.route('/api/effects/available')
def get_available_effects():
    """Get list of available effects"""
    if not effects_available:
        return jsonify({
            'available': False,
            'message': 'Effects system not available',
            'demo_effects': [
                {'type': 'color_filter', 'name': 'Color Filter', 'description': 'Apply color filters'},
                {'type': 'brightness', 'name': 'Brightness', 'description': 'Adjust brightness'},
                {'type': 'contrast', 'name': 'Contrast', 'description': 'Adjust contrast'},
                {'type': 'blur', 'name': 'Blur', 'description': 'Apply blur effect'},
                {'type': 'zoom', 'name': 'Zoom', 'description': 'Zoom effects'}
            ]
        })
    
    effects_list = []
    for effect_type in EffectType:
        effects_list.append({
            'type': effect_type.value,
            'name': effect_type.value.replace('_', ' ').title(),
            'description': f'Apply {effect_type.value.replace("_", " ")} effect',
            'category': _get_effect_category(effect_type)
        })
    
    return jsonify({
        'available': True,
        'effects': effects_list,
        'strategies': [strategy.value for strategy in SelectionStrategy],
        'optimization_objectives': [obj.value for obj in OptimizationObjective],
        'timing_strategies': [strategy.value for strategy in TimingStrategy]
    })

def _get_effect_category(effect_type):
    """Categorize effects for UI organization"""
    color_effects = [EffectType.COLOR_FILTER, EffectType.BRIGHTNESS, EffectType.CONTRAST, 
                    EffectType.SATURATION, EffectType.VIGNETTE]
    motion_effects = [EffectType.ZOOM, EffectType.SHAKE, EffectType.SPEED_UP, 
                     EffectType.SLOW_MOTION, EffectType.REVERSE]
    filter_effects = [EffectType.BLUR, EffectType.SHARPEN]
    transition_effects = [EffectType.TRANSITION, EffectType.MIRROR, EffectType.ROTATE]
    
    if effect_type in color_effects:
        return 'color'
    elif effect_type in motion_effects:
        return 'motion'
    elif effect_type in filter_effects:
        return 'filter'
    elif effect_type in transition_effects:
        return 'transition'
    else:
        return 'other'

@app.route('/api/effects/recommend', methods=['POST'])
def recommend_effects():
    """Get effect recommendations based on content"""
    user_id, source_ip = get_user_session(request)
    
    try:
        data = request.get_json()
        
        # Extract criteria
        content_type = data.get('content_type', 'other')
        platform = data.get('platform', 'youtube')
        strategy = data.get('strategy', 'balanced')
        duration = data.get('duration', 30.0)
        target_audience = data.get('target_audience')
        performance_priority = data.get('performance_priority', 'balanced')
        
        if not effects_available:
            # Return demo recommendations
            return jsonify({
                'success': True,
                'demo_mode': True,
                'recommendations': [
                    {
                        'effect_type': 'color_filter',
                        'confidence_score': 0.85,
                        'reasoning': ['Demo: Popular for ' + content_type + ' content'],
                        'optimal_parameters': {'intensity': 0.7, 'duration': 3.0},
                        'predicted_engagement': 0.75
                    },
                    {
                        'effect_type': 'brightness',
                        'confidence_score': 0.72,
                        'reasoning': ['Demo: Enhances visual appeal'],
                        'optimal_parameters': {'intensity': 0.5, 'duration': 5.0},
                        'predicted_engagement': 0.68
                    }
                ]
            })
        
        # Create selection criteria
        criteria = SelectionCriteria(
            content_type=content_type,
            platform=platform,
            target_audience=target_audience,
            duration=duration,
            performance_priority=performance_priority,
            strategy=SelectionStrategy(strategy)
        )
        
        # Get recommendations
        recommendations = effect_selector.select_effects(criteria, num_recommendations=5)
        
        # Convert to JSON-serializable format
        recommendations_data = []
        for rec in recommendations:
            rec_data = {
                'effect_type': rec.effect_type.value,
                'confidence_score': rec.confidence_score,
                'reasoning': rec.reasoning,
                'optimal_parameters': rec.optimal_parameters,
                'timing_suggestion': rec.timing_suggestion,
                'predicted_engagement': {
                    'viral_score': rec.predicted_engagement.viral_score,
                    'retention_rate': rec.predicted_engagement.retention_rate,
                    'completion_rate': rec.predicted_engagement.completion_rate,
                    'platform_engagement': rec.predicted_engagement.platform_engagement
                },
                'alternatives': [
                    {
                        'effect_type': alt.effect_type.value,
                        'confidence_score': alt.confidence_score,
                        'reasoning': alt.reasoning
                    }
                    for alt in rec.alternatives
                ]
            }
            recommendations_data.append(rec_data)
        
        return jsonify({
            'success': True,
            'recommendations': recommendations_data,
            'criteria': {
                'content_type': content_type,
                'platform': platform,
                'strategy': strategy,
                'duration': duration
            }
        })
        
    except Exception as e:
        logger.error(f"Error generating recommendations: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/effects/optimize', methods=['POST'])
def optimize_effect():
    """Optimize effect parameters"""
    user_id, source_ip = get_user_session(request)
    
    try:
        data = request.get_json()
        
        effect_type_str = data.get('effect_type')
        content_type = data.get('content_type', 'other')
        platform = data.get('platform', 'youtube')
        duration = data.get('duration', 30.0)
        objective = data.get('objective', 'balanced')
        
        if not effects_available:
            # Return demo optimization
            return jsonify({
                'success': True,
                'demo_mode': True,
                'optimization': {
                    'optimal_intensity': 0.7,
                    'predicted_performance': 0.75,
                    'confidence_score': 0.8,
                    'reasoning': ['Demo: Optimal for ' + content_type + ' on ' + platform]
                }
            })
        
        # Validate effect type
        try:
            effect_type = EffectType(effect_type_str)
        except ValueError:
            return jsonify({
                'success': False,
                'error': f'Invalid effect type: {effect_type_str}'
            }), 400
        
        # Create sample effect application
        effect_app = EffectApplication(
            effect_type=effect_type,
            intensity=0.5,  # Starting point
            start_time=0.0,
            duration=duration,
            parameters={},
            platform=platform,
            content_type=content_type
        )
        
        # Create context
        context = {
            'platform': platform,
            'content_type': content_type,
            'duration': duration,
            'target_age_normalized': 0.5,
            'energy_level': 0.6,
            'visual_complexity': 0.5,
            'audio_intensity': 0.5
        }
        
        # Optimize intensity
        optimization_result = intensity_optimizer.optimize_intensity(
            effect_app, context, OptimizationObjective(objective)
        )
        
        return jsonify({
            'success': True,
            'optimization': {
                'optimal_intensity': optimization_result.optimal_intensity,
                'predicted_performance': optimization_result.predicted_performance,
                'confidence_score': optimization_result.confidence_score,
                'reasoning': optimization_result.reasoning,
                'performance_curve': {
                    'intensities': optimization_result.tested_intensities,
                    'performances': optimization_result.performance_curve
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error optimizing effect: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/effects/timing', methods=['POST'])
def analyze_timing():
    """Analyze optimal timing for effects"""
    user_id, source_ip = get_user_session(request)
    
    try:
        data = request.get_json()
        
        effect_type_str = data.get('effect_type')
        content_type = data.get('content_type', 'other')
        platform = data.get('platform', 'youtube')
        duration = data.get('duration', 30.0)
        strategy = data.get('timing_strategy', 'adaptive')
        
        if not effects_available:
            # Return demo timing analysis
            return jsonify({
                'success': True,
                'demo_mode': True,
                'timing_analysis': {
                    'recommended_points': [
                        {
                            'start_time': 5.0,
                            'duration': 3.0,
                            'confidence': 0.8,
                            'reasoning': 'Demo: Optimal engagement point'
                        },
                        {
                            'start_time': 15.0,
                            'duration': 2.5,
                            'confidence': 0.7,
                            'reasoning': 'Demo: Mid-video attention boost'
                        }
                    ],
                    'strategy': 'peak_moments',
                    'confidence': 0.75
                }
            })
        
        # Validate inputs
        try:
            effect_type = EffectType(effect_type_str)
            timing_strategy = TimingStrategy(strategy)
        except ValueError as e:
            return jsonify({
                'success': False,
                'error': f'Invalid input: {e}'
            }), 400
        
        # Create mock video data for analysis
        video_data = {
            'duration': duration,
            'engagement_timeline': [
                {'time': i * 0.5, 'score': 0.5 + 0.3 * (i % 10) / 10}
                for i in range(int(duration * 2))
            ],
            'audio_features': {
                'beats': [i * 0.5 for i in range(int(duration * 2))],
                'tempo': 120
            },
            'visual_features': {
                'scene_changes': [
                    {'time': 10.0, 'strength': 0.8},
                    {'time': 20.0, 'strength': 0.6}
                ]
            }
        }
        
        context = {
            'platform': platform,
            'content_type': content_type,
            'duration': duration
        }
        
        # Analyze timing
        timing_analysis = timing_analyzer.analyze_timing(
            video_data, effect_type, context, timing_strategy
        )
        
        # Convert to JSON-serializable format
        timing_points = []
        for point in timing_analysis.recommended_points:
            timing_points.append({
                'start_time': point.start_time,
                'duration': point.duration,
                'confidence': point.confidence,
                'reasoning': point.reasoning,
                'sync_type': point.sync_type,
                'intensity_modifier': point.intensity_modifier
            })
        
        return jsonify({
            'success': True,
            'timing_analysis': {
                'recommended_points': timing_points,
                'strategy': timing_analysis.strategy.value,
                'overall_confidence': timing_analysis.overall_confidence,
                'insights': timing_analysis.timing_insights,
                'alternatives': timing_analysis.alternative_strategies
            }
        })
        
    except Exception as e:
        logger.error(f"Error analyzing timing: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/effects/apply', methods=['POST'])
def apply_effect():
    """Apply effect to video with security validation"""
    user_id, source_ip = get_user_session(request)
    
    try:
        data = request.get_json()
        
        # Extract effect parameters
        effect_type_str = data.get('effect_type')
        intensity = float(data.get('intensity', 0.7))
        start_time = float(data.get('start_time', 0.0))
        duration = float(data.get('duration', 5.0))
        parameters = data.get('parameters', {})
        platform = data.get('platform', 'youtube')
        content_type = data.get('content_type', 'other')
        
        if not effects_available:
            # Simulate effect application
            job_id = str(uuid.uuid4())
            processing_jobs[job_id] = {
                'status': 'completed',
                'progress': 100,
                'result': {
                    'success': True,
                    'demo_mode': True,
                    'effect_applied': effect_type_str,
                    'output_path': 'demo_output.mp4'
                }
            }
            return jsonify({
                'success': True,
                'demo_mode': True,
                'job_id': job_id,
                'message': 'Demo: Effect would be applied'
            })
        
        # Validate effect type
        try:
            effect_type = EffectType(effect_type_str)
        except ValueError:
            return jsonify({
                'success': False,
                'error': f'Invalid effect type: {effect_type_str}'
            }), 400
        
        # Create effect application
        effect_app = EffectApplication(
            effect_type=effect_type,
            intensity=intensity,
            start_time=start_time,
            duration=duration,
            parameters=parameters,
            platform=platform,
            content_type=content_type
        )
        
        # Security validation
        is_secure, security_message, sanitized_effect = security_manager.secure_effect_request(
            effect_app, user_id, source_ip
        )
        
        if not is_secure:
            return jsonify({
                'success': False,
                'error': f'Security validation failed: {security_message}'
            }), 403
        
        # Create processing job
        job_id = str(uuid.uuid4())
        processing_jobs[job_id] = {
            'status': 'processing',
            'progress': 0,
            'effect': sanitized_effect,
            'user_id': user_id,
            'start_time': time.time()
        }
        
        # Start background processing
        threading.Thread(
            target=process_effect_application,
            args=(job_id, sanitized_effect)
        ).start()
        
        user_sessions[user_id]['effects_applied'] += 1
        
        return jsonify({
            'success': True,
            'job_id': job_id,
            'message': 'Effect application started',
            'estimated_time': duration * 2  # Rough estimate
        })
        
    except Exception as e:
        logger.error(f"Error applying effect: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def process_effect_application(job_id, effect):
    """Background effect processing"""
    try:
        job = processing_jobs[job_id]
        
        # Simulate processing stages
        stages = [
            "Preparing effect parameters",
            "Loading video data",
            "Applying effect",
            "Rendering output",
            "Finalizing"
        ]
        
        for i, stage in enumerate(stages):
            job['current_stage'] = stage
            job['progress'] = int((i + 1) * 20)
            time.sleep(1)  # Simulate processing time
        
        # Complete processing
        job['status'] = 'completed'
        job['progress'] = 100
        job['result'] = {
            'success': True,
            'effect_applied': effect.effect_type.value,
            'output_path': f'processed_{job_id}.mp4',
            'processing_time': time.time() - job['start_time']
        }
        
        logger.info(f"Effect processing completed for job {job_id}")
        
    except Exception as e:
        logger.error(f"Error processing effect {job_id}: {e}")
        processing_jobs[job_id]['status'] = 'failed'
        processing_jobs[job_id]['error'] = str(e)

@app.route('/api/effects/job/<job_id>')
def get_job_status(job_id):
    """Get effect processing job status"""
    if job_id not in processing_jobs:
        return jsonify({
            'success': False,
            'error': 'Job not found'
        }), 404
    
    job = processing_jobs[job_id]
    return jsonify({
        'success': True,
        'job': {
            'id': job_id,
            'status': job['status'],
            'progress': job['progress'],
            'current_stage': job.get('current_stage', ''),
            'result': job.get('result'),
            'error': job.get('error')
        }
    })

@app.route('/api/effects/presets')
def get_effect_presets():
    """Get saved effect presets"""
    presets = [
        {
            'id': 'cinematic',
            'name': 'Cinematic',
            'description': 'Professional cinematic look',
            'effects': [
                {'type': 'color_filter', 'intensity': 0.6},
                {'type': 'vignette', 'intensity': 0.4},
                {'type': 'contrast', 'intensity': 0.5}
            ]
        },
        {
            'id': 'vibrant',
            'name': 'Vibrant',
            'description': 'High-energy colorful style',
            'effects': [
                {'type': 'saturation', 'intensity': 0.8},
                {'type': 'brightness', 'intensity': 0.3},
                {'type': 'contrast', 'intensity': 0.6}
            ]
        },
        {
            'id': 'retro',
            'name': 'Retro',
            'description': 'Vintage nostalgic feel',
            'effects': [
                {'type': 'color_filter', 'intensity': 0.7},
                {'type': 'vignette', 'intensity': 0.6},
                {'type': 'blur', 'intensity': 0.2}
            ]
        }
    ]
    
    return jsonify({
        'success': True,
        'presets': presets
    })

@app.route('/api/effects/insights')
def get_effect_insights():
    """Get effect performance insights"""
    user_id, source_ip = get_user_session(request)
    
    if not effects_available:
        return jsonify({
            'success': True,
            'demo_mode': True,
            'insights': {
                'trending_effects': ['color_filter', 'zoom', 'transition'],
                'platform_recommendations': {
                    'tiktok': ['speed_up', 'reverse', 'color_filter'],
                    'youtube': ['brightness', 'contrast', 'audio_filter'],
                    'instagram': ['saturation', 'vignette', 'color_filter']
                },
                'performance_tips': [
                    'Color filters work well for lifestyle content',
                    'Motion effects increase engagement on TikTok',
                    'Subtle effects perform better on YouTube'
                ]
            }
        })
    
    try:
        # Get insights from effect selector
        sample_criteria = SelectionCriteria(
            content_type='vlog',
            platform='youtube',
            strategy=SelectionStrategy.BALANCED
        )
        
        insights = effect_selector.get_selection_insights(sample_criteria)
        
        return jsonify({
            'success': True,
            'insights': insights
        })
        
    except Exception as e:
        logger.error(f"Error getting insights: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/security/status')
def get_security_status():
    """Get security system status"""
    if not effects_available or not security_manager:
        return jsonify({
            'success': True,
            'demo_mode': True,
            'status': 'Security system in demo mode'
        })
    
    try:
        status = security_manager.get_security_status()
        return jsonify({
            'success': True,
            'security_status': status
        })
    except Exception as e:
        logger.error(f"Error getting security status: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# Template for effects interface
effects_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Intelligent Effects Engine</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background: #1a1a1a;
            color: #ffffff;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        .header {
            text-align: center;
            margin-bottom: 40px;
        }
        .effects-panel {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 20px;
            margin-bottom: 30px;
        }
        .panel {
            background: #2d2d2d;
            border-radius: 10px;
            padding: 20px;
            border: 1px solid #444;
        }
        .panel h3 {
            margin-top: 0;
            color: #4a9eff;
        }
        .effect-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
            gap: 10px;
            margin-top: 15px;
        }
        .effect-card {
            background: #3a3a3a;
            border-radius: 8px;
            padding: 15px;
            text-align: center;
            cursor: pointer;
            transition: all 0.2s;
            border: 2px solid transparent;
        }
        .effect-card:hover {
            background: #4a4a4a;
            border-color: #4a9eff;
        }
        .effect-card.selected {
            border-color: #4a9eff;
            background: #2a4a6a;
        }
        .controls {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin: 15px 0;
        }
        .control-group {
            margin: 10px 0;
        }
        .control-group label {
            display: block;
            margin-bottom: 5px;
            font-weight: 500;
        }
        .control-group input, .control-group select {
            width: 100%;
            padding: 8px;
            border-radius: 5px;
            border: 1px solid #555;
            background: #3a3a3a;
            color: #fff;
        }
        .btn {
            background: #4a9eff;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            transition: background 0.2s;
        }
        .btn:hover {
            background: #357abd;
        }
        .btn:disabled {
            background: #666;
            cursor: not-allowed;
        }
        .recommendations {
            margin-top: 20px;
        }
        .recommendation {
            background: #2a4a2a;
            border-radius: 8px;
            padding: 15px;
            margin: 10px 0;
            border-left: 4px solid #4a9eff;
        }
        .confidence-bar {
            height: 4px;
            background: #333;
            border-radius: 2px;
            margin: 8px 0;
        }
        .confidence-fill {
            height: 100%;
            background: #4a9eff;
            border-radius: 2px;
            transition: width 0.3s;
        }
        .progress-bar {
            background: #333;
            border-radius: 10px;
            overflow: hidden;
            margin: 10px 0;
        }
        .progress-fill {
            height: 20px;
            background: linear-gradient(90deg, #4a9eff, #357abd);
            transition: width 0.3s;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 12px;
            font-weight: bold;
        }
        .status {
            padding: 10px;
            border-radius: 5px;
            margin: 10px 0;
            text-align: center;
        }
        .status.success { background: #2a4a2a; }
        .status.error { background: #4a2a2a; }
        .status.info { background: #2a3a4a; }
        .mobile-responsive {
            display: block;
        }
        @media (max-width: 768px) {
            .effects-panel {
                grid-template-columns: 1fr;
            }
            .controls {
                grid-template-columns: 1fr;
            }
            body {
                padding: 10px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎬 Intelligent Effects Engine</h1>
            <p>AI-powered video effects that learn what engages your audience</p>
        </div>

        <div class="effects-panel">
            <div class="panel">
                <h3>📊 Content Analysis</h3>
                <div class="control-group">
                    <label>Content Type</label>
                    <select id="contentType">
                        <option value="vlog">Vlog</option>
                        <option value="gaming">Gaming</option>
                        <option value="tutorial">Tutorial</option>
                        <option value="music">Music</option>
                        <option value="comedy">Comedy</option>
                        <option value="educational">Educational</option>
                        <option value="other">Other</option>
                    </select>
                </div>
                <div class="control-group">
                    <label>Platform</label>
                    <select id="platform">
                        <option value="youtube">YouTube</option>
                        <option value="tiktok">TikTok</option>
                        <option value="instagram">Instagram</option>
                        <option value="facebook">Facebook</option>
                    </select>
                </div>
                <div class="control-group">
                    <label>Strategy</label>
                    <select id="strategy">
                        <option value="balanced">Balanced</option>
                        <option value="conservative">Conservative</option>
                        <option value="aggressive">Aggressive</option>
                        <option value="experimental">Experimental</option>
                        <option value="platform_optimized">Platform Optimized</option>
                    </select>
                </div>
                <button class="btn" onclick="getRecommendations()">Get AI Recommendations</button>
            </div>

            <div class="panel">
                <h3>🎨 Available Effects</h3>
                <div id="effectsGrid" class="effect-grid">
                    <!-- Effects will be loaded here -->
                </div>
                <div class="controls">
                    <div class="control-group">
                        <label>Intensity</label>
                        <input type="range" id="intensity" min="0" max="1" step="0.1" value="0.7">
                        <span id="intensityValue">0.7</span>
                    </div>
                    <div class="control-group">
                        <label>Duration (seconds)</label>
                        <input type="number" id="duration" min="0.5" max="60" step="0.5" value="5">
                    </div>
                </div>
                <button class="btn" onclick="optimizeEffect()" id="optimizeBtn" disabled>Optimize Parameters</button>
            </div>

            <div class="panel">
                <h3>⏰ Timing Analysis</h3>
                <div class="control-group">
                    <label>Timing Strategy</label>
                    <select id="timingStrategy">
                        <option value="adaptive">AI Adaptive</option>
                        <option value="peak_moments">Peak Moments</option>
                        <option value="beat_sync">Beat Sync</option>
                        <option value="transition_points">Transition Points</option>
                        <option value="emotional_peaks">Emotional Peaks</option>
                    </select>
                </div>
                <button class="btn" onclick="analyzeTiming()" id="timingBtn" disabled>Analyze Timing</button>
                <div id="timingResults"></div>
            </div>
        </div>

        <div class="panel">
            <h3>🤖 AI Recommendations</h3>
            <div id="recommendations">
                <p>Select your content type and platform above to get personalized effect recommendations.</p>
            </div>
        </div>

        <div class="panel">
            <h3>🎬 Apply Effects</h3>
            <div id="applicationStatus"></div>
            <button class="btn" onclick="applyEffect()" id="applyBtn" disabled>Apply Selected Effect</button>
            <div id="processingStatus"></div>
        </div>
    </div>

    <script>
        let selectedEffect = null;
        let availableEffects = [];
        let currentJob = null;

        // Initialize the application
        document.addEventListener('DOMContentLoaded', function() {
            loadAvailableEffects();
            setupEventListeners();
        });

        function setupEventListeners() {
            document.getElementById('intensity').addEventListener('input', function() {
                document.getElementById('intensityValue').textContent = this.value;
            });
        }

        async function loadAvailableEffects() {
            try {
                const response = await fetch('/api/effects/available');
                const data = await response.json();
                
                if (data.available) {
                    availableEffects = data.effects;
                    renderEffectsGrid(data.effects);
                } else {
                    availableEffects = data.demo_effects;
                    renderEffectsGrid(data.demo_effects);
                    showStatus('Running in demo mode', 'info');
                }
            } catch (error) {
                console.error('Error loading effects:', error);
                showStatus('Error loading effects: ' + error.message, 'error');
            }
        }

        function renderEffectsGrid(effects) {
            const grid = document.getElementById('effectsGrid');
            grid.innerHTML = '';
            
            effects.forEach(effect => {
                const card = document.createElement('div');
                card.className = 'effect-card';
                card.onclick = () => selectEffect(effect);
                card.innerHTML = `
                    <div><strong>${effect.name}</strong></div>
                    <div style="font-size: 12px; color: #ccc;">${effect.description}</div>
                `;
                grid.appendChild(card);
            });
        }

        function selectEffect(effect) {
            selectedEffect = effect;
            
            // Update UI
            document.querySelectorAll('.effect-card').forEach(card => {
                card.classList.remove('selected');
            });
            event.target.closest('.effect-card').classList.add('selected');
            
            // Enable buttons
            document.getElementById('optimizeBtn').disabled = false;
            document.getElementById('timingBtn').disabled = false;
            document.getElementById('applyBtn').disabled = false;
            
            showStatus(`Selected: ${effect.name}`, 'success');
        }

        async function getRecommendations() {
            try {
                const contentType = document.getElementById('contentType').value;
                const platform = document.getElementById('platform').value;
                const strategy = document.getElementById('strategy').value;
                
                const response = await fetch('/api/effects/recommend', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        content_type: contentType,
                        platform: platform,
                        strategy: strategy,
                        duration: 30.0
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    renderRecommendations(data.recommendations);
                } else {
                    showStatus('Error getting recommendations: ' + data.error, 'error');
                }
            } catch (error) {
                console.error('Error getting recommendations:', error);
                showStatus('Error getting recommendations: ' + error.message, 'error');
            }
        }

        function renderRecommendations(recommendations) {
            const container = document.getElementById('recommendations');
            container.innerHTML = '';
            
            recommendations.forEach((rec, index) => {
                const div = document.createElement('div');
                div.className = 'recommendation';
                div.innerHTML = `
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <strong>#${index + 1}: ${rec.effect_type.replace('_', ' ').toUpperCase()}</strong>
                        <span style="font-size: 12px;">Confidence: ${(rec.confidence_score * 100).toFixed(1)}%</span>
                    </div>
                    <div class="confidence-bar">
                        <div class="confidence-fill" style="width: ${rec.confidence_score * 100}%"></div>
                    </div>
                    <div style="font-size: 14px; color: #ccc;">
                        ${rec.reasoning.join(', ')}
                    </div>
                    <div style="margin-top: 8px; font-size: 12px;">
                        Optimal Intensity: ${rec.optimal_parameters.intensity.toFixed(2)} | 
                        Predicted Engagement: ${(rec.predicted_engagement.viral_score * 100).toFixed(1)}%
                    </div>
                `;
                div.onclick = () => selectRecommendedEffect(rec);
                div.style.cursor = 'pointer';
                container.appendChild(div);
            });
        }

        function selectRecommendedEffect(rec) {
            // Find and select the effect
            const effect = availableEffects.find(e => e.type === rec.effect_type);
            if (effect) {
                selectEffect(effect);
                
                // Update parameters
                document.getElementById('intensity').value = rec.optimal_parameters.intensity;
                document.getElementById('intensityValue').textContent = rec.optimal_parameters.intensity.toFixed(1);
                document.getElementById('duration').value = rec.optimal_parameters.duration || 5;
            }
        }

        async function optimizeEffect() {
            if (!selectedEffect) return;
            
            try {
                const contentType = document.getElementById('contentType').value;
                const platform = document.getElementById('platform').value;
                
                const response = await fetch('/api/effects/optimize', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        effect_type: selectedEffect.type,
                        content_type: contentType,
                        platform: platform,
                        duration: parseFloat(document.getElementById('duration').value),
                        objective: 'balanced'
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    const opt = data.optimization;
                    document.getElementById('intensity').value = opt.optimal_intensity;
                    document.getElementById('intensityValue').textContent = opt.optimal_intensity.toFixed(2);
                    
                    showStatus(`Optimized! Predicted performance: ${(opt.predicted_performance * 100).toFixed(1)}%`, 'success');
                } else {
                    showStatus('Optimization error: ' + data.error, 'error');
                }
            } catch (error) {
                console.error('Error optimizing effect:', error);
                showStatus('Optimization error: ' + error.message, 'error');
            }
        }

        async function analyzeTiming() {
            if (!selectedEffect) return;
            
            try {
                const contentType = document.getElementById('contentType').value;
                const platform = document.getElementById('platform').value;
                const strategy = document.getElementById('timingStrategy').value;
                
                const response = await fetch('/api/effects/timing', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        effect_type: selectedEffect.type,
                        content_type: contentType,
                        platform: platform,
                        duration: 30.0,
                        timing_strategy: strategy
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    renderTimingResults(data.timing_analysis);
                } else {
                    showStatus('Timing analysis error: ' + data.error, 'error');
                }
            } catch (error) {
                console.error('Error analyzing timing:', error);
                showStatus('Timing analysis error: ' + error.message, 'error');
            }
        }

        function renderTimingResults(analysis) {
            const container = document.getElementById('timingResults');
            container.innerHTML = `
                <h4>Recommended Timing Points</h4>
                <div style="font-size: 12px; color: #ccc;">Strategy: ${analysis.strategy}</div>
            `;
            
            analysis.recommended_points.forEach((point, index) => {
                const div = document.createElement('div');
                div.style.cssText = 'background: #3a3a3a; padding: 8px; margin: 5px 0; border-radius: 5px; font-size: 12px;';
                div.innerHTML = `
                    <strong>Point ${index + 1}:</strong> ${point.start_time.toFixed(1)}s - ${(point.start_time + point.duration).toFixed(1)}s<br>
                    <span style="color: #ccc;">${point.reasoning}</span>
                `;
                container.appendChild(div);
            });
        }

        async function applyEffect() {
            if (!selectedEffect) return;
            
            try {
                const response = await fetch('/api/effects/apply', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-User-ID': 'demo-user-' + Math.random().toString(36).substr(2, 9)
                    },
                    body: JSON.stringify({
                        effect_type: selectedEffect.type,
                        intensity: parseFloat(document.getElementById('intensity').value),
                        start_time: 0.0,
                        duration: parseFloat(document.getElementById('duration').value),
                        platform: document.getElementById('platform').value,
                        content_type: document.getElementById('contentType').value,
                        parameters: {}
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    currentJob = data.job_id;
                    showStatus('Effect application started!', 'success');
                    monitorProcessing(data.job_id);
                } else {
                    showStatus('Application error: ' + data.error, 'error');
                }
            } catch (error) {
                console.error('Error applying effect:', error);
                showStatus('Application error: ' + error.message, 'error');
            }
        }

        async function monitorProcessing(jobId) {
            const statusContainer = document.getElementById('processingStatus');
            
            const checkStatus = async () => {
                try {
                    const response = await fetch(`/api/effects/job/${jobId}`);
                    const data = await response.json();
                    
                    if (data.success) {
                        const job = data.job;
                        
                        statusContainer.innerHTML = `
                            <div style="margin: 10px 0;">
                                <div>Status: ${job.status}</div>
                                <div>Stage: ${job.current_stage || 'Processing...'}</div>
                                <div class="progress-bar">
                                    <div class="progress-fill" style="width: ${job.progress}%">
                                        ${job.progress}%
                                    </div>
                                </div>
                            </div>
                        `;
                        
                        if (job.status === 'completed') {
                            showStatus('Effect applied successfully!', 'success');
                            return;
                        } else if (job.status === 'failed') {
                            showStatus('Effect application failed: ' + (job.error || 'Unknown error'), 'error');
                            return;
                        }
                        
                        // Continue monitoring
                        setTimeout(checkStatus, 1000);
                    }
                } catch (error) {
                    console.error('Error checking job status:', error);
                    showStatus('Error monitoring job: ' + error.message, 'error');
                }
            };
            
            checkStatus();
        }

        function showStatus(message, type) {
            const existingStatus = document.querySelector('.status');
            if (existingStatus) {
                existingStatus.remove();
            }
            
            const status = document.createElement('div');
            status.className = `status ${type}`;
            status.textContent = message;
            
            document.getElementById('applicationStatus').appendChild(status);
            
            // Auto-remove after 5 seconds for non-error messages
            if (type !== 'error') {
                setTimeout(() => {
                    if (status.parentNode) {
                        status.remove();
                    }
                }, 5000);
            }
        }
    </script>
</body>
</html>
"""

# Save the template
with open(str(project_root / 'src' / 'gui' / 'templates' / 'effects_interface.html'), 'w') as f:
    f.write(effects_template)

if __name__ == '__main__':
    logger.info("Starting Intelligent Effects GUI...")
    app.run(debug=True, host='0.0.0.0', port=5001)
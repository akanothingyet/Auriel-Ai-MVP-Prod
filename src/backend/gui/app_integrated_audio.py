"""
Audio Intelligence System - Cross-Platform GUI Interface

Web-based interface for the Audio Intelligence System with real-time analysis,
platform optimization, and comprehensive audio insights display.
"""

import os
import sys
import json
import logging
import traceback
from datetime import datetime
from typing import Dict, List, Optional, Any
import numpy as np
import librosa
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import tempfile

# Add the source directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../'))

try:
    from agents.ai_ml.audio_intelligence.intelligent_audio_system import (
        IntelligentAudioSystem, AudioIntelligenceConfig
    )
    from agents.ai_ml.audio_intelligence.security.secure_audio_intelligence import (
        SecureAudioIntelligence
    )
except ImportError as e:
    logging.warning(f"Could not import audio intelligence components: {e}")
    # Create mock components for GUI testing
    class MockIntelligentAudioSystem:
        def __init__(self, config=None):
            self.config = config
        
        def analyze_audio(self, audio_data, sample_rate, platform='tiktok', audio_id=None):
            return type('MockResult', (), {
                'audio_id': audio_id or 'mock_audio',
                'platform': platform,
                'overall_score': 0.75,
                'viral_potential': 0.68,
                'engagement_prediction': 0.72,
                'music_trends': [],
                'voice_patterns': [],
                'sound_effects': [],
                'silence_patterns': [],
                'optimizations': [],
                'enhancement_suggestions': [
                    'Increase tempo for better TikTok engagement',
                    'Add more dynamic range',
                    'Consider adding strategic pauses'
                ],
                'platform_compatibility': {
                    'tiktok': 0.75,
                    'youtube': 0.65,
                    'instagram': 0.70
                },
                'audio_quality_score': 0.80,
                'processing_time': 2.5,
                'confidence_level': 0.85,
                'analyzed_at': datetime.now(),
                'audio_duration': 30.0,
                'sample_rate': sample_rate
            })()
    
    class MockSecureAudioIntelligence:
        def __init__(self):
            pass
        
        def secure_audio_analysis(self, audio_data, sample_rate, client_id):
            return {
                'success': True,
                'sanitized_data': audio_data,
                'security_status': 'validated'
            }
    
    IntelligentAudioSystem = MockIntelligentAudioSystem
    SecureAudioIntelligence = MockSecureAudioIntelligence

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global instances
try:
    config = AudioIntelligenceConfig(parallel_processing=True, cache_results=True)
except:
    config = None

audio_system = IntelligentAudioSystem(config)
secure_system = SecureAudioIntelligence()

# Supported audio formats
ALLOWED_EXTENSIONS = {'wav', 'mp3', 'flac', 'm4a', 'aac', 'ogg'}

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Main audio intelligence dashboard"""
    return render_template('audio_intelligence.html')

@app.route('/api/upload_audio', methods=['POST'])
def upload_audio():
    """Upload and analyze audio file"""
    try:
        if 'audio_file' not in request.files:
            return jsonify({'error': 'No audio file provided'}), 400
        
        file = request.files['audio_file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Unsupported file format'}), 400
        
        # Get analysis parameters
        platform = request.form.get('platform', 'tiktok')
        client_id = request.form.get('client_id', 'web_client')
        
        # Save uploaded file temporarily
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        try:
            # Load audio file
            audio_data, sample_rate = librosa.load(filepath, sr=None)
            
            # Security validation
            security_result = secure_system.secure_audio_analysis(
                audio_data=audio_data,
                sample_rate=sample_rate,
                client_id=client_id
            )
            
            if not security_result.get('success', False):
                return jsonify({
                    'error': 'Security validation failed',
                    'details': security_result.get('error', 'Unknown security error')
                }), 400
            
            # Audio intelligence analysis
            analysis_result = audio_system.analyze_audio(
                audio_data=security_result['sanitized_data'],
                sample_rate=sample_rate,
                platform=platform,
                audio_id=filename
            )
            
            # Convert result to JSON-serializable format
            result_data = {
                'audio_id': analysis_result.audio_id,
                'platform': analysis_result.platform,
                'overall_score': float(analysis_result.overall_score),
                'viral_potential': float(analysis_result.viral_potential),
                'engagement_prediction': float(analysis_result.engagement_prediction),
                'audio_quality_score': float(analysis_result.audio_quality_score),
                'processing_time': float(analysis_result.processing_time),
                'confidence_level': float(analysis_result.confidence_level),
                'audio_duration': float(analysis_result.audio_duration),
                'sample_rate': int(analysis_result.sample_rate),
                'analyzed_at': analysis_result.analyzed_at.isoformat(),
                'enhancement_suggestions': analysis_result.enhancement_suggestions,
                'platform_compatibility': {
                    k: float(v) for k, v in analysis_result.platform_compatibility.items()
                },
                'music_trends': [
                    {
                        'pattern_type': pattern.pattern_type,
                        'confidence': float(pattern.confidence),
                        'virality_score': float(pattern.virality_score),
                        'trend_lifecycle': pattern.trend_lifecycle
                    } for pattern in analysis_result.music_trends
                ],
                'voice_patterns': [
                    {
                        'pattern_type': pattern.pattern_type,
                        'confidence': float(pattern.confidence),
                        'engagement_score': float(pattern.engagement_score)
                    } for pattern in analysis_result.voice_patterns
                ],
                'sound_effects': [
                    {
                        'effect_type': pattern.effect_type,
                        'confidence': float(pattern.confidence),
                        'impact_score': float(pattern.impact_score),
                        'viral_potential': float(pattern.viral_potential)
                    } for pattern in analysis_result.sound_effects
                ],
                'silence_patterns': [
                    {
                        'silence_type': pattern.silence_type,
                        'duration': float(pattern.duration),
                        'impact_score': float(pattern.impact_score),
                        'timing_effectiveness': float(pattern.timing_effectiveness)
                    } for pattern in analysis_result.silence_patterns
                ],
                'optimizations': [
                    {
                        'optimization_type': opt.optimization_type,
                        'current_value': float(opt.current_value),
                        'recommended_value': float(opt.recommended_value),
                        'impact_prediction': float(opt.impact_prediction),
                        'implementation_priority': opt.implementation_priority,
                        'reasoning': opt.reasoning
                    } for opt in analysis_result.optimizations
                ]
            }
            
            return jsonify({
                'success': True,
                'analysis': result_data
            })
            
        finally:
            # Clean up temporary file
            if os.path.exists(filepath):
                os.remove(filepath)
                
    except Exception as e:
        logger.error(f"Error processing audio upload: {e}")
        logger.error(traceback.format_exc())
        return jsonify({
            'error': 'Processing failed',
            'details': str(e)
        }), 500

@app.route('/api/analyze_url_audio', methods=['POST'])
def analyze_url_audio():
    """Analyze audio from URL"""
    try:
        data = request.get_json()
        audio_url = data.get('url')
        platform = data.get('platform', 'tiktok')
        
        if not audio_url:
            return jsonify({'error': 'No URL provided'}), 400
        
        # For demo purposes, return mock analysis
        # In production, you would download and analyze the audio from URL
        mock_result = {
            'audio_id': f'url_audio_{int(datetime.now().timestamp())}',
            'platform': platform,
            'overall_score': 0.72,
            'viral_potential': 0.68,
            'engagement_prediction': 0.75,
            'audio_quality_score': 0.85,
            'processing_time': 1.8,
            'confidence_level': 0.80,
            'audio_duration': 45.0,
            'sample_rate': 44100,
            'analyzed_at': datetime.now().isoformat(),
            'enhancement_suggestions': [
                'URL-based analysis: Consider optimizing for ' + platform,
                'Audio quality is good for the selected platform',
                'Consider adding more dynamic elements'
            ],
            'platform_compatibility': {
                'tiktok': 0.72,
                'youtube': 0.78,
                'instagram': 0.70
            }
        }
        
        return jsonify({
            'success': True,
            'analysis': mock_result
        })
        
    except Exception as e:
        logger.error(f"Error analyzing URL audio: {e}")
        return jsonify({
            'error': 'URL analysis failed',
            'details': str(e)
        }), 500

@app.route('/api/platform_preferences')
def get_platform_preferences():
    """Get platform-specific audio preferences"""
    try:
        preferences = {
            'tiktok': {
                'name': 'TikTok',
                'optimal_duration': '15-30 seconds',
                'tempo_range': '120-150 BPM',
                'energy_level': 'High (0.6-0.9)',
                'characteristics': [
                    'Fast-paced, energetic audio',
                    'Strong beat drops and hooks',
                    'Trending sounds and effects',
                    'Quick engagement within 3 seconds'
                ],
                'tips': [
                    'Use punchy, attention-grabbing intros',
                    'Maintain high energy throughout',
                    'Consider trending audio clips',
                    'Keep silence minimal'
                ]
            },
            'youtube': {
                'name': 'YouTube',
                'optimal_duration': '1-5 minutes',
                'tempo_range': '80-130 BPM',
                'energy_level': 'Medium (0.4-0.7)',
                'characteristics': [
                    'Clear, professional audio quality',
                    'Balanced music-to-voice ratio',
                    'Longer narrative structure',
                    'Strategic use of silence'
                ],
                'tips': [
                    'Prioritize audio clarity',
                    'Balance background music with voice',
                    'Use ambient sounds for atmosphere',
                    'Allow for natural pacing'
                ]
            },
            'instagram': {
                'name': 'Instagram',
                'optimal_duration': '30-60 seconds',
                'tempo_range': '100-140 BPM',
                'energy_level': 'Medium-High (0.5-0.8)',
                'characteristics': [
                    'Aesthetically pleasing audio',
                    'Moderate energy with style',
                    'Visual-audio synchronization',
                    'Lifestyle-focused sounds'
                ],
                'tips': [
                    'Match audio to visual aesthetics',
                    'Use moderate energy levels',
                    'Consider lifestyle and mood',
                    'Balance trendy with timeless'
                ]
            }
        }
        
        return jsonify(preferences)
        
    except Exception as e:
        logger.error(f"Error getting platform preferences: {e}")
        return jsonify({'error': 'Failed to get preferences'}), 500

@app.route('/api/audio_trends')
def get_audio_trends():
    """Get current audio trends and insights"""
    try:
        trends = {
            'trending_elements': [
                {
                    'name': 'High-Energy Drops',
                    'platforms': ['tiktok', 'instagram'],
                    'popularity': 0.85,
                    'description': 'Sudden energy increases for dramatic effect'
                },
                {
                    'name': 'Vocal Hooks',
                    'platforms': ['tiktok', 'youtube'],
                    'popularity': 0.92,
                    'description': 'Catchy vocal phrases that stick in memory'
                },
                {
                    'name': 'Ambient Layering',
                    'platforms': ['youtube', 'instagram'],
                    'popularity': 0.78,
                    'description': 'Multiple audio layers for depth and atmosphere'
                },
                {
                    'name': 'Silence for Impact',
                    'platforms': ['youtube'],
                    'popularity': 0.73,
                    'description': 'Strategic pauses for dramatic emphasis'
                }
            ],
            'hot_genres': [
                {'name': 'Electronic/EDM', 'growth': '+15%', 'platforms': ['tiktok', 'instagram']},
                {'name': 'Lo-fi Hip-hop', 'growth': '+8%', 'platforms': ['youtube', 'instagram']},
                {'name': 'Acoustic Pop', 'growth': '+12%', 'platforms': ['youtube', 'instagram']},
                {'name': 'Trap/Hip-hop', 'growth': '+22%', 'platforms': ['tiktok']}
            ],
            'technical_trends': [
                {'trend': 'Increased dynamic range', 'adoption': '67%'},
                {'trend': 'Higher compression ratios', 'adoption': '54%'},
                {'trend': 'Stereo width optimization', 'adoption': '43%'},
                {'trend': 'AI-generated harmonies', 'adoption': '28%'}
            ]
        }
        
        return jsonify(trends)
        
    except Exception as e:
        logger.error(f"Error getting audio trends: {e}")
        return jsonify({'error': 'Failed to get trends'}), 500

@app.route('/api/optimization_suggestions', methods=['POST'])
def get_optimization_suggestions():
    """Get optimization suggestions for specific audio characteristics"""
    try:
        data = request.get_json()
        platform = data.get('platform', 'tiktok')
        current_metrics = data.get('metrics', {})
        
        suggestions = []
        
        # Tempo optimization
        tempo = current_metrics.get('tempo', 120)
        if platform == 'tiktok' and tempo < 120:
            suggestions.append({
                'type': 'tempo',
                'priority': 'high',
                'current': tempo,
                'recommended': 135,
                'reason': 'Increase tempo for better TikTok engagement',
                'impact': 0.8
            })
        elif platform == 'youtube' and tempo > 140:
            suggestions.append({
                'type': 'tempo',
                'priority': 'medium',
                'current': tempo,
                'recommended': 120,
                'reason': 'Moderate tempo works better for YouTube storytelling',
                'impact': 0.6
            })
        
        # Energy optimization
        energy = current_metrics.get('energy', 0.5)
        if platform == 'tiktok' and energy < 0.6:
            suggestions.append({
                'type': 'energy',
                'priority': 'high',
                'current': energy,
                'recommended': 0.75,
                'reason': 'Increase energy level for TikTok\'s fast-paced format',
                'impact': 0.9
            })
        
        # Vocal prominence
        vocal_prominence = current_metrics.get('vocal_prominence', 0.5)
        if platform == 'youtube' and vocal_prominence < 0.7:
            suggestions.append({
                'type': 'vocal_prominence',
                'priority': 'medium',
                'current': vocal_prominence,
                'recommended': 0.8,
                'reason': 'YouTube favors clear vocal content',
                'impact': 0.7
            })
        
        # Add general suggestions if no specific metrics provided
        if not suggestions:
            platform_suggestions = {
                'tiktok': [
                    {'type': 'general', 'priority': 'high', 'reason': 'Add strong hook in first 3 seconds', 'impact': 0.85},
                    {'type': 'general', 'priority': 'medium', 'reason': 'Use trending sound effects', 'impact': 0.75}
                ],
                'youtube': [
                    {'type': 'general', 'priority': 'high', 'reason': 'Ensure consistent audio quality', 'impact': 0.80},
                    {'type': 'general', 'priority': 'medium', 'reason': 'Balance music and narration', 'impact': 0.70}
                ],
                'instagram': [
                    {'type': 'general', 'priority': 'high', 'reason': 'Match audio aesthetic to visual style', 'impact': 0.75},
                    {'type': 'general', 'priority': 'medium', 'reason': 'Use moderate energy levels', 'impact': 0.65}
                ]
            }
            suggestions = platform_suggestions.get(platform, [])
        
        return jsonify({
            'suggestions': suggestions,
            'platform': platform
        })
        
    except Exception as e:
        logger.error(f"Error getting optimization suggestions: {e}")
        return jsonify({'error': 'Failed to get suggestions'}), 500

@app.route('/api/security_status')
def get_security_status():
    """Get security system status and metrics"""
    try:
        # Mock security metrics for demo
        status = {
            'system_status': 'operational',
            'total_requests': 1247,
            'blocked_requests': 12,
            'security_score': 0.95,
            'last_threat_detected': '2 hours ago',
            'active_sessions': 8,
            'threat_levels': {
                'none': 1180,
                'low': 55,
                'medium': 10,
                'high': 2,
                'critical': 0
            },
            'recent_activity': [
                {'time': '10:30 AM', 'event': 'Audio analysis completed', 'client': 'web_client_001'},
                {'time': '10:28 AM', 'event': 'Security validation passed', 'client': 'mobile_app_042'},
                {'time': '10:25 AM', 'event': 'Rate limit warning', 'client': 'api_client_123'}
            ]
        }
        
        return jsonify(status)
        
    except Exception as e:
        logger.error(f"Error getting security status: {e}")
        return jsonify({'error': 'Failed to get security status'}), 500

@app.errorhandler(413)
def too_large(e):
    """Handle file too large error"""
    return jsonify({'error': 'File too large. Maximum size is 100MB.'}), 413

@app.errorhandler(404)
def not_found(e):
    """Handle not found error"""
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(e):
    """Handle internal server error"""
    logger.error(f"Internal server error: {e}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    templates_dir = os.path.join(os.path.dirname(__file__), 'templates')
    os.makedirs(templates_dir, exist_ok=True)
    
    # Run the Flask app
    app.run(debug=True, host='0.0.0.0', port=5003)
"""
Web Interface with Real-Time Caption Generation

Modern web interface for caption generation with live updates, WebSocket support,
and responsive design optimized for all devices.
"""

from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit, join_room, leave_room
import asyncio
import threading
from typing import List, Dict, Any, Optional
import json
import logging
from datetime import datetime
import uuid
import os

from ...agents.ai_ml.caption_generation.caption_generation_intelligence import (
    CaptionGenerationIntelligence,
    CaptionVariation
)

logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = 'auriel-ai-caption-generation-secret'

# Initialize SocketIO for real-time features
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Initialize caption generation engine
caption_engine = CaptionGenerationIntelligence()

# Store active sessions and their data
active_sessions = {}
generation_queue = {}


@app.route('/')
def index():
    """Main caption generation interface"""
    session_id = str(uuid.uuid4())
    session['session_id'] = session_id
    
    return render_template('caption_interface.html', session_id=session_id)


@app.route('/api/platforms')
def get_platforms():
    """Get available platforms"""
    platforms = ['tiktok', 'youtube', 'instagram']
    return jsonify({'platforms': platforms})


@app.route('/api/hook-patterns/<platform>')
def get_hook_patterns(platform):
    """Get hook patterns for platform"""
    patterns = caption_engine.hook_database.get_best_patterns_for_platform(platform, 10)
    
    pattern_data = []
    for pattern in patterns:
        pattern_data.append({
            'pattern': pattern.pattern,
            'category': pattern.category,
            'success_rate': pattern.success_rate,
            'engagement_multiplier': pattern.engagement_multiplier,
            'examples': pattern.examples[:2],
            'sentiment': pattern.sentiment
        })
    
    return jsonify({'patterns': pattern_data})


@app.route('/api/generate', methods=['POST'])
def generate_captions():
    """Generate captions endpoint"""
    try:
        data = request.json
        transcript = data.get('transcript', '').strip()
        platforms = data.get('platforms', ['tiktok'])
        content_type = data.get('content_type', 'general')
        variations_count = data.get('variations_count', 5)
        session_id = session.get('session_id')
        
        if not transcript:
            return jsonify({'error': 'Transcript is required'}), 400
            
        if not session_id:
            return jsonify({'error': 'Invalid session'}), 400
            
        # Store generation request
        generation_id = str(uuid.uuid4())
        generation_queue[generation_id] = {
            'session_id': session_id,
            'transcript': transcript,
            'platforms': platforms,
            'content_type': content_type,
            'variations_count': variations_count,
            'status': 'queued',
            'created_at': datetime.now()
        }
        
        # Start generation in background
        thread = threading.Thread(
            target=generate_captions_async, 
            args=(generation_id,)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'generation_id': generation_id,
            'status': 'started',
            'message': 'Caption generation started'
        })
        
    except Exception as e:
        logger.error(f"Caption generation error: {e}")
        return jsonify({'error': str(e)}), 500


def generate_captions_async(generation_id: str):
    """Async caption generation worker"""
    try:
        if generation_id not in generation_queue:
            return
            
        request_data = generation_queue[generation_id]
        session_id = request_data['session_id']
        
        # Update status
        request_data['status'] = 'generating'
        socketio.emit('generation_status', {
            'generation_id': generation_id,
            'status': 'generating',
            'message': 'Analyzing transcript and generating captions...'
        }, room=session_id)
        
        # Prepare video analysis
        video_analysis = {
            'transcript': request_data['transcript'],
            'key_moments': [],
            'sentiment': {},
            'hooks': {}
        }
        
        # Run caption generation
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        variations = loop.run_until_complete(
            caption_engine.generate_captions(
                video_analysis=video_analysis,
                target_platforms=request_data['platforms'],
                content_type=request_data['content_type'],
                variations_per_platform=request_data['variations_count']
            )
        )
        
        loop.close()
        
        # Convert variations to serializable format
        serializable_variations = {}
        for platform, platform_variations in variations.items():
            serializable_variations[platform] = []
            for variation in platform_variations:
                serializable_variations[platform].append({
                    'id': str(uuid.uuid4()),
                    'text': variation.text,
                    'platform': variation.platform,
                    'hook_type': variation.hook_type,
                    'engagement_score': variation.engagement_score,
                    'virality_score': variation.virality_score,
                    'hook_strength': variation.hook_strength,
                    'platform_optimization_score': variation.platform_optimization_score,
                    'length': variation.length,
                    'emoji_positions': variation.emoji_positions,
                    'overall_score': (
                        variation.engagement_score * 0.3 +
                        variation.virality_score * 0.3 +
                        variation.hook_strength * 0.2 +
                        variation.platform_optimization_score * 0.2
                    )
                })
                
        # Store results
        active_sessions[session_id] = {
            'variations': serializable_variations,
            'transcript': request_data['transcript'],
            'platforms': request_data['platforms'],
            'content_type': request_data['content_type'],
            'generated_at': datetime.now()
        }
        
        # Update status and send results
        request_data['status'] = 'completed'
        request_data['results'] = serializable_variations
        
        total_variations = sum(len(v) for v in serializable_variations.values())
        
        socketio.emit('generation_complete', {
            'generation_id': generation_id,
            'variations': serializable_variations,
            'total_count': total_variations,
            'message': f'Generated {total_variations} caption variations!'
        }, room=session_id)
        
    except Exception as e:
        logger.error(f"Async generation error: {e}")
        
        # Send error to client
        socketio.emit('generation_error', {
            'generation_id': generation_id,
            'error': str(e),
            'message': 'Caption generation failed'
        }, room=session_id)
        
        # Update status
        if generation_id in generation_queue:
            generation_queue[generation_id]['status'] = 'failed'
            generation_queue[generation_id]['error'] = str(e)


@app.route('/api/analytics/<platform>')
def get_analytics(platform):
    """Get analytics for platform"""
    try:
        analytics = caption_engine.get_caption_analytics(platform)
        return jsonify(analytics)
    except Exception as e:
        logger.error(f"Analytics error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ab-test', methods=['POST'])
def create_ab_test():
    """Create A/B test from variations"""
    try:
        data = request.json
        session_id = session.get('session_id')
        platform = data.get('platform')
        variation_ids = data.get('variation_ids', [])
        
        if not session_id or session_id not in active_sessions:
            return jsonify({'error': 'No active session'}), 400
            
        session_data = active_sessions[session_id]
        platform_variations = session_data['variations'].get(platform, [])
        
        # Find selected variations
        selected_variations = [
            var for var in platform_variations 
            if var['id'] in variation_ids
        ]
        
        if len(selected_variations) < 3:
            return jsonify({'error': 'Need at least 3 variations for A/B test'}), 400
            
        # Convert back to CaptionVariation objects for AB test creation
        caption_variations = []
        for var_data in selected_variations:
            caption_var = CaptionVariation(
                text=var_data['text'],
                platform=var_data['platform'],
                hook_type=var_data['hook_type'],
                engagement_score=var_data['engagement_score'],
                virality_score=var_data['virality_score'],
                emoji_positions=var_data['emoji_positions'],
                length=var_data['length'],
                hook_strength=var_data['hook_strength'],
                platform_optimization_score=var_data['platform_optimization_score']
            )
            caption_variations.append(caption_var)
            
        # Create AB test
        test_parameters = {
            'platform': platform,
            'content_type': session_data['content_type'],
            'test_duration': '7d'
        }
        
        test_result = caption_engine.create_ab_test_variations(
            caption_variations, 
            test_parameters
        )
        
        # Convert test result to serializable format
        serializable_test = {
            'test_id': test_result['test_id'],
            'test_groups': {}
        }
        
        for group_name, variations in test_result['test_groups'].items():
            serializable_test['test_groups'][group_name] = []
            for variation in variations:
                serializable_test['test_groups'][group_name].append({
                    'text': variation.text,
                    'platform': variation.platform,
                    'hook_type': variation.hook_type,
                    'engagement_score': variation.engagement_score,
                    'virality_score': variation.virality_score
                })
                
        return jsonify({
            'test_result': serializable_test,
            'message': 'A/B test created successfully'
        })
        
    except Exception as e:
        logger.error(f"A/B test creation error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/export', methods=['POST'])
def export_captions():
    """Export captions in various formats"""
    try:
        data = request.json
        session_id = session.get('session_id')
        export_format = data.get('format', 'json')
        platform = data.get('platform')
        variation_ids = data.get('variation_ids', [])
        
        if not session_id or session_id not in active_sessions:
            return jsonify({'error': 'No active session'}), 400
            
        session_data = active_sessions[session_id]
        
        if platform:
            variations = session_data['variations'].get(platform, [])
        else:
            # Export all platforms
            variations = []
            for platform_vars in session_data['variations'].values():
                variations.extend(platform_vars)
                
        # Filter by selected IDs if provided
        if variation_ids:
            variations = [var for var in variations if var['id'] in variation_ids]
            
        if export_format == 'json':
            return jsonify({
                'captions': variations,
                'metadata': {
                    'exported_at': datetime.now().isoformat(),
                    'transcript': session_data['transcript'],
                    'platforms': session_data['platforms'],
                    'content_type': session_data['content_type']
                }
            })
            
        elif export_format == 'csv':
            # CSV format
            csv_lines = ['Platform,Hook Type,Engagement Score,Virality Score,Length,Caption']
            for var in variations:
                csv_line = f"{var['platform']},{var['hook_type']},{var['engagement_score']:.2f},{var['virality_score']:.2f},{var['length']},\"{var['text'].replace('\"', '\"\"')}\""
                csv_lines.append(csv_line)
                
            return jsonify({
                'csv_content': '\n'.join(csv_lines),
                'filename': f"captions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            })
            
        elif export_format == 'text':
            # Simple text format
            text_lines = []
            for var in variations:
                text_lines.append(f"[{var['platform'].upper()}] {var['text']}")
                
            return jsonify({
                'text_content': '\n\n'.join(text_lines),
                'filename': f"captions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            })
            
        else:
            return jsonify({'error': 'Unsupported export format'}), 400
            
    except Exception as e:
        logger.error(f"Export error: {e}")
        return jsonify({'error': str(e)}), 500


@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    session_id = session.get('session_id')
    if session_id:
        join_room(session_id)
        emit('connected', {'session_id': session_id})
        logger.info(f"Client connected: {session_id}")


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    session_id = session.get('session_id')
    if session_id:
        leave_room(session_id)
        logger.info(f"Client disconnected: {session_id}")


@socketio.on('get_suggestions')
def handle_get_suggestions(data):
    """Handle real-time hook suggestions"""
    try:
        partial_text = data.get('text', '')
        platform = data.get('platform', 'tiktok')
        
        # Get hook patterns for platform
        patterns = caption_engine.hook_database.get_best_patterns_for_platform(platform, 5)
        
        # Filter patterns based on partial text
        suggestions = []
        for pattern in patterns:
            if len(partial_text) < 10:  # Only suggest for short text
                suggestions.append({
                    'pattern': pattern.pattern,
                    'category': pattern.category,
                    'success_rate': pattern.success_rate,
                    'example': pattern.examples[0] if pattern.examples else pattern.pattern
                })
                
        emit('suggestions_update', {'suggestions': suggestions})
        
    except Exception as e:
        logger.error(f"Suggestions error: {e}")
        emit('suggestions_error', {'error': str(e)})


@socketio.on('validate_caption')
def handle_validate_caption(data):
    """Handle real-time caption validation"""
    try:
        caption_text = data.get('text', '')
        platform = data.get('platform', 'tiktok')
        
        # Simple validation
        validation_results = {
            'length_check': {
                'valid': True,
                'message': '',
                'optimal_range': None
            },
            'hook_check': {
                'has_hook': False,
                'hook_type': None,
                'strength': 0.0
            },
            'engagement_check': {
                'score': 0.0,
                'factors': []
            },
            'platform_check': {
                'optimized': False,
                'suggestions': []
            }
        }
        
        # Length validation
        platform_configs = {
            'tiktok': {'min': 50, 'max': 150, 'optimal': (80, 120)},
            'youtube': {'min': 30, 'max': 100, 'optimal': (50, 80)},
            'instagram': {'min': 40, 'max': 125, 'optimal': (60, 100)}
        }
        
        config = platform_configs.get(platform, platform_configs['tiktok'])
        text_length = len(caption_text)
        
        if text_length < config['min']:
            validation_results['length_check']['valid'] = False
            validation_results['length_check']['message'] = f"Too short for {platform} (min {config['min']} chars)"
        elif text_length > config['max']:
            validation_results['length_check']['valid'] = False
            validation_results['length_check']['message'] = f"Too long for {platform} (max {config['max']} chars)"
        else:
            validation_results['length_check']['message'] = f"Good length for {platform}"
            
        validation_results['length_check']['optimal_range'] = config['optimal']
        
        # Hook detection
        hook_words = ['did you know', 'what if', 'why does', 'stop', 'everyone', 'this will', 'you won\'t']
        text_lower = caption_text.lower()
        
        for hook_word in hook_words:
            if hook_word in text_lower:
                validation_results['hook_check']['has_hook'] = True
                validation_results['hook_check']['hook_type'] = 'question' if '?' in hook_word else 'statement'
                validation_results['hook_check']['strength'] = 0.8
                break
                
        # Engagement factors
        engagement_factors = []
        engagement_score = 0.5
        
        if '?' in caption_text:
            engagement_factors.append('Contains question')
            engagement_score += 0.1
            
        cta_words = ['comment', 'share', 'follow', 'like', 'subscribe']
        if any(word in text_lower for word in cta_words):
            engagement_factors.append('Has call-to-action')
            engagement_score += 0.1
            
        emotional_words = ['amazing', 'incredible', 'shocking', 'secret']
        if any(word in text_lower for word in emotional_words):
            engagement_factors.append('Uses emotional language')
            engagement_score += 0.1
            
        validation_results['engagement_check']['score'] = min(1.0, engagement_score)
        validation_results['engagement_check']['factors'] = engagement_factors
        
        # Platform optimization
        platform_suggestions = []
        if platform == 'tiktok' and not validation_results['hook_check']['has_hook']:
            platform_suggestions.append('Add a strong opening hook for TikTok')
            
        if platform == 'youtube' and 'learn' not in text_lower and 'how' not in text_lower:
            platform_suggestions.append('Consider educational angle for YouTube')
            
        validation_results['platform_check']['suggestions'] = platform_suggestions
        validation_results['platform_check']['optimized'] = len(platform_suggestions) == 0
        
        emit('validation_results', validation_results)
        
    except Exception as e:
        logger.error(f"Validation error: {e}")
        emit('validation_error', {'error': str(e)})


# Create templates directory if it doesn't exist
templates_dir = os.path.join(os.path.dirname(__file__), 'templates')
os.makedirs(templates_dir, exist_ok=True)

# Create the HTML template
template_content = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Auriel AI - Caption Generation Studio</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: #0A0A0A;
            color: white;
            line-height: 1.6;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            text-align: center;
            margin-bottom: 30px;
        }
        
        .header h1 {
            font-size: 2.5rem;
            font-weight: 700;
            background: linear-gradient(135deg, #8B5CF6 0%, #A78BFA 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }
        
        .header p {
            color: #A1A1AA;
            font-size: 1.1rem;
        }
        
        .main-layout {
            display: grid;
            grid-template-columns: 1fr 2fr 1fr;
            gap: 20px;
            min-height: 600px;
        }
        
        .panel {
            background: #1F1F1F;
            border-radius: 12px;
            padding: 20px;
            border: 1px solid #374151;
        }
        
        .panel h2 {
            color: #8B5CF6;
            font-size: 1.2rem;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        /* Left Panel - Input */
        .input-section textarea {
            width: 100%;
            background: #2A2A2A;
            border: 1px solid #374151;
            border-radius: 8px;
            padding: 15px;
            color: white;
            font-size: 14px;
            resize: vertical;
            min-height: 120px;
        }
        
        .platform-selector {
            margin: 15px 0;
        }
        
        .platform-buttons {
            display: flex;
            gap: 8px;
            margin-bottom: 15px;
        }
        
        .platform-btn {
            padding: 8px 16px;
            background: #2A2A2A;
            border: 1px solid #374151;
            border-radius: 6px;
            color: white;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .platform-btn.active {
            background: #8B5CF6;
            border-color: #8B5CF6;
        }
        
        .generate-btn {
            width: 100%;
            background: linear-gradient(135deg, #8B5CF6 0%, #A78BFA 100%);
            border: none;
            border-radius: 8px;
            padding: 12px 20px;
            color: white;
            font-weight: 600;
            cursor: pointer;
            margin-top: 15px;
            transition: all 0.2s;
        }
        
        .generate-btn:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(139, 92, 246, 0.3);
        }
        
        .generate-btn:disabled {
            background: #374151;
            cursor: not-allowed;
            transform: none;
            box-shadow: none;
        }
        
        /* Center Panel - Results */
        .caption-grid {
            display: flex;
            flex-direction: column;
            gap: 15px;
            max-height: 500px;
            overflow-y: auto;
        }
        
        .caption-card {
            background: #2A2A2A;
            border: 1px solid #374151;
            border-radius: 10px;
            padding: 15px;
            position: relative;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .caption-card:hover {
            border-color: #8B5CF6;
            transform: translateY(-2px);
        }
        
        .caption-card.selected {
            border-color: #8B5CF6;
            background: linear-gradient(135deg, rgba(139, 92, 246, 0.1) 0%, rgba(167, 139, 250, 0.1) 100%);
        }
        
        .caption-header {
            display: flex;
            justify-content: between;
            align-items: center;
            margin-bottom: 10px;
        }
        
        .platform-badge {
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 10px;
            font-weight: 600;
            text-transform: uppercase;
        }
        
        .platform-badge.tiktok { background: #FE2C55; }
        .platform-badge.youtube { background: #FF0000; }
        .platform-badge.instagram { background: #E4405F; }
        
        .caption-scores {
            display: flex;
            gap: 10px;
            font-size: 12px;
            color: #A1A1AA;
        }
        
        .caption-text {
            font-size: 14px;
            line-height: 1.5;
            margin: 10px 0;
        }
        
        .caption-footer {
            display: flex;
            justify-content: between;
            align-items: center;
            margin-top: 10px;
            padding-top: 10px;
            border-top: 1px solid #374151;
        }
        
        .caption-actions {
            display: flex;
            gap: 5px;
        }
        
        .action-btn {
            padding: 4px 8px;
            background: #374151;
            border: none;
            border-radius: 4px;
            color: white;
            font-size: 12px;
            cursor: pointer;
        }
        
        .action-btn:hover {
            background: #8B5CF6;
        }
        
        /* Right Panel - Analytics */
        .analytics-section {
            font-size: 14px;
        }
        
        .metric {
            display: flex;
            justify-content: between;
            padding: 8px 0;
            border-bottom: 1px solid #374151;
        }
        
        .metric:last-child {
            border-bottom: none;
        }
        
        .metric-value {
            font-weight: 600;
            color: #8B5CF6;
        }
        
        .suggestions-list {
            margin-top: 15px;
        }
        
        .suggestion-item {
            background: #2A2A2A;
            border-radius: 6px;
            padding: 10px;
            margin-bottom: 8px;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .suggestion-item:hover {
            background: #374151;
        }
        
        .suggestion-pattern {
            font-weight: 500;
            margin-bottom: 4px;
        }
        
        .suggestion-meta {
            font-size: 12px;
            color: #A1A1AA;
        }
        
        /* Status and Notifications */
        .status-bar {
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: #1F1F1F;
            border: 1px solid #374151;
            border-radius: 8px;
            padding: 12px 16px;
            display: none;
        }
        
        .status-bar.show {
            display: block;
        }
        
        .loading {
            display: inline-block;
            width: 16px;
            height: 16px;
            border: 2px solid #374151;
            border-top: 2px solid #8B5CF6;
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        /* Responsive Design */
        @media (max-width: 1200px) {
            .main-layout {
                grid-template-columns: 1fr;
                gap: 15px;
            }
        }
        
        @media (max-width: 768px) {
            .container {
                padding: 15px;
            }
            
            .header h1 {
                font-size: 2rem;
            }
            
            .platform-buttons {
                flex-direction: column;
            }
        }
        
        .empty-state {
            text-align: center;
            padding: 40px 20px;
            color: #A1A1AA;
        }
        
        .empty-state i {
            font-size: 48px;
            margin-bottom: 16px;
            color: #374151;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Caption Generation Studio</h1>
            <p>Create viral captions with AI-powered hook optimization</p>
        </div>
        
        <div class="main-layout">
            <!-- Left Panel: Input -->
            <div class="panel">
                <h2><i class="fas fa-edit"></i> Input</h2>
                
                <div class="input-section">
                    <label>Video Transcript:</label>
                    <textarea id="transcript" placeholder="Paste your video transcript here..."></textarea>
                </div>
                
                <div class="platform-selector">
                    <label>Target Platforms:</label>
                    <div class="platform-buttons">
                        <button class="platform-btn active" data-platform="tiktok">TikTok</button>
                        <button class="platform-btn" data-platform="youtube">YouTube</button>
                        <button class="platform-btn" data-platform="instagram">Instagram</button>
                    </div>
                </div>
                
                <div class="settings">
                    <label>Content Type:</label>
                    <select id="content-type" style="width: 100%; background: #2A2A2A; border: 1px solid #374151; border-radius: 6px; padding: 8px; color: white;">
                        <option value="general">General</option>
                        <option value="educational">Educational</option>
                        <option value="entertainment">Entertainment</option>
                        <option value="business">Business</option>
                        <option value="lifestyle">Lifestyle</option>
                    </select>
                </div>
                
                <button class="generate-btn" id="generate-btn">
                    <i class="fas fa-rocket"></i> Generate Captions
                </button>
            </div>
            
            <!-- Center Panel: Results -->
            <div class="panel">
                <h2><i class="fas fa-list"></i> Generated Captions</h2>
                
                <div class="caption-grid" id="caption-grid">
                    <div class="empty-state">
                        <i class="fas fa-magic"></i>
                        <h3>No captions generated yet</h3>
                        <p>Add a transcript and click Generate to get started</p>
                    </div>
                </div>
            </div>
            
            <!-- Right Panel: Analytics -->
            <div class="panel">
                <h2><i class="fas fa-chart-line"></i> Analytics</h2>
                
                <div class="analytics-section" id="analytics">
                    <div class="metric">
                        <span>Avg Engagement:</span>
                        <span class="metric-value" id="avg-engagement">-</span>
                    </div>
                    <div class="metric">
                        <span>Avg Virality:</span>
                        <span class="metric-value" id="avg-virality">-</span>
                    </div>
                    <div class="metric">
                        <span>Best Hook Type:</span>
                        <span class="metric-value" id="best-hook">-</span>
                    </div>
                    <div class="metric">
                        <span>Avg Length:</span>
                        <span class="metric-value" id="avg-length">-</span>
                    </div>
                </div>
                
                <div class="suggestions-section">
                    <h3 style="color: #8B5CF6; margin: 20px 0 10px 0;">
                        <i class="fas fa-lightbulb"></i> Hook Suggestions
                    </h3>
                    <div class="suggestions-list" id="suggestions">
                        <!-- Suggestions will be loaded here -->
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <div class="status-bar" id="status-bar">
        <span id="status-text">Ready</span>
    </div>
    
    <script>
        // Initialize SocketIO
        const socket = io();
        
        // State
        let currentPlatform = 'tiktok';
        let selectedPlatforms = ['tiktok'];
        let currentVariations = {};
        let selectedVariations = [];
        
        // DOM Elements
        const transcriptInput = document.getElementById('transcript');
        const generateBtn = document.getElementById('generate-btn');
        const captionGrid = document.getElementById('caption-grid');
        const statusBar = document.getElementById('status-bar');
        const statusText = document.getElementById('status-text');
        
        // Platform Selection
        document.querySelectorAll('.platform-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const platform = btn.dataset.platform;
                
                if (btn.classList.contains('active')) {
                    // If only one platform selected, don't allow deselection
                    if (selectedPlatforms.length > 1) {
                        btn.classList.remove('active');
                        selectedPlatforms = selectedPlatforms.filter(p => p !== platform);
                    }
                } else {
                    btn.classList.add('active');
                    selectedPlatforms.push(platform);
                }
                
                currentPlatform = selectedPlatforms[0];
                updateDisplay();
                loadHookSuggestions(currentPlatform);
            });
        });
        
        // Generate Captions
        generateBtn.addEventListener('click', async () => {
            const transcript = transcriptInput.value.trim();
            if (!transcript) {
                showStatus('Please enter a transcript first', 'error');
                return;
            }
            
            generateBtn.disabled = true;
            generateBtn.innerHTML = '<div class="loading"></div> Generating...';
            
            try {
                const response = await fetch('/api/generate', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        transcript: transcript,
                        platforms: selectedPlatforms,
                        content_type: document.getElementById('content-type').value,
                        variations_count: 5
                    })
                });
                
                const result = await response.json();
                
                if (result.error) {
                    throw new Error(result.error);
                }
                
                showStatus('Generation started...', 'info');
                
            } catch (error) {
                showStatus('Generation failed: ' + error.message, 'error');
                resetGenerateButton();
            }
        });
        
        // Socket Events
        socket.on('connected', (data) => {
            console.log('Connected to server:', data.session_id);
            loadHookSuggestions(currentPlatform);
        });
        
        socket.on('generation_complete', (data) => {
            currentVariations = data.variations;
            updateDisplay();
            updateAnalytics();
            showStatus(`Generated ${data.total_count} captions!`, 'success');
            resetGenerateButton();
        });
        
        socket.on('generation_error', (data) => {
            showStatus('Generation failed: ' + data.error, 'error');
            resetGenerateButton();
        });
        
        // Update Display
        function updateDisplay() {
            const variations = currentVariations[currentPlatform] || [];
            
            if (variations.length === 0) {
                captionGrid.innerHTML = `
                    <div class="empty-state">
                        <i class="fas fa-magic"></i>
                        <h3>No captions for ${currentPlatform}</h3>
                        <p>Generate captions or select a different platform</p>
                    </div>
                `;
                return;
            }
            
            captionGrid.innerHTML = '';
            
            variations.forEach(variation => {
                const card = createCaptionCard(variation);
                captionGrid.appendChild(card);
            });
        }
        
        // Create Caption Card
        function createCaptionCard(variation) {
            const card = document.createElement('div');
            card.className = 'caption-card';
            card.dataset.id = variation.id;
            
            const overallScore = (variation.overall_score * 100).toFixed(0);
            const engagementScore = (variation.engagement_score * 100).toFixed(0);
            const viralityScore = (variation.virality_score * 100).toFixed(0);
            
            card.innerHTML = `
                <div class="caption-header">
                    <span class="platform-badge ${variation.platform}">${variation.platform.toUpperCase()}</span>
                    <div class="caption-scores">
                        <span>Overall: ${overallScore}%</span>
                        <span>📈 ${engagementScore}%</span>
                        <span>🚀 ${viralityScore}%</span>
                    </div>
                </div>
                <div class="caption-text">${variation.text}</div>
                <div class="caption-footer">
                    <div class="caption-meta">
                        <span>${variation.hook_type.replace('_', ' ')}</span> • 
                        <span>${variation.length} chars</span>
                    </div>
                    <div class="caption-actions">
                        <button class="action-btn" onclick="copyCaption('${variation.id}')">
                            <i class="fas fa-copy"></i>
                        </button>
                        <button class="action-btn" onclick="selectCaption('${variation.id}')">
                            <i class="fas fa-check"></i>
                        </button>
                    </div>
                </div>
            `;
            
            card.addEventListener('click', () => {
                card.classList.toggle('selected');
                toggleVariationSelection(variation.id);
            });
            
            return card;
        }
        
        // Caption Actions
        function copyCaption(id) {
            const variation = findVariationById(id);
            if (variation) {
                navigator.clipboard.writeText(variation.text);
                showStatus('Caption copied to clipboard!', 'success');
            }
        }
        
        function selectCaption(id) {
            const card = document.querySelector(`[data-id="${id}"]`);
            card.classList.toggle('selected');
            toggleVariationSelection(id);
        }
        
        function toggleVariationSelection(id) {
            if (selectedVariations.includes(id)) {
                selectedVariations = selectedVariations.filter(vid => vid !== id);
            } else {
                selectedVariations.push(id);
            }
            
            showStatus(`${selectedVariations.length} captions selected`, 'info');
        }
        
        // Utility Functions
        function findVariationById(id) {
            for (const platform in currentVariations) {
                const variation = currentVariations[platform].find(v => v.id === id);
                if (variation) return variation;
            }
            return null;
        }
        
        function resetGenerateButton() {
            generateBtn.disabled = false;
            generateBtn.innerHTML = '<i class="fas fa-rocket"></i> Generate Captions';
        }
        
        function showStatus(message, type = 'info') {
            statusText.textContent = message;
            statusBar.className = `status-bar show ${type}`;
            
            setTimeout(() => {
                statusBar.classList.remove('show');
            }, 3000);
        }
        
        // Load Hook Suggestions
        async function loadHookSuggestions(platform) {
            try {
                const response = await fetch(`/api/hook-patterns/${platform}`);
                const data = await response.json();
                
                const suggestionsContainer = document.getElementById('suggestions');
                suggestionsContainer.innerHTML = '';
                
                data.patterns.forEach(pattern => {
                    const item = document.createElement('div');
                    item.className = 'suggestion-item';
                    item.innerHTML = `
                        <div class="suggestion-pattern">${pattern.pattern}</div>
                        <div class="suggestion-meta">
                            ${pattern.category} • ${(pattern.success_rate * 100).toFixed(0)}% success rate
                        </div>
                    `;
                    
                    item.addEventListener('click', () => {
                        applyHookPattern(pattern);
                    });
                    
                    suggestionsContainer.appendChild(item);
                });
                
            } catch (error) {
                console.error('Failed to load suggestions:', error);
            }
        }
        
        function applyHookPattern(pattern) {
            const currentText = transcriptInput.value;
            const suggestion = `${pattern.examples[0] || pattern.pattern}\n\n${currentText}`;
            transcriptInput.value = suggestion;
            showStatus(`Applied ${pattern.category} hook pattern`, 'success');
        }
        
        // Update Analytics
        function updateAnalytics() {
            const allVariations = Object.values(currentVariations).flat();
            
            if (allVariations.length === 0) return;
            
            const avgEngagement = allVariations.reduce((sum, v) => sum + v.engagement_score, 0) / allVariations.length;
            const avgVirality = allVariations.reduce((sum, v) => sum + v.virality_score, 0) / allVariations.length;
            const avgLength = allVariations.reduce((sum, v) => sum + v.length, 0) / allVariations.length;
            
            // Find most common hook type
            const hookTypes = {};
            allVariations.forEach(v => {
                hookTypes[v.hook_type] = (hookTypes[v.hook_type] || 0) + 1;
            });
            const bestHookType = Object.keys(hookTypes).reduce((a, b) => 
                hookTypes[a] > hookTypes[b] ? a : b
            );
            
            document.getElementById('avg-engagement').textContent = (avgEngagement * 100).toFixed(0) + '%';
            document.getElementById('avg-virality').textContent = (avgVirality * 100).toFixed(0) + '%';
            document.getElementById('best-hook').textContent = bestHookType.replace('_', ' ');
            document.getElementById('avg-length').textContent = Math.round(avgLength) + ' chars';
        }
        
        // Initialize
        loadHookSuggestions(currentPlatform);
    </script>
</body>
</html>'''

# Write the template file
template_path = os.path.join(templates_dir, 'caption_interface.html')
with open(template_path, 'w', encoding='utf-8') as f:
    f.write(template_content)


def run_web_interface(host='localhost', port=5000, debug=False):
    """Run the web interface server"""
    try:
        logger.info(f"Starting Caption Generation Web Interface on {host}:{port}")
        socketio.run(app, host=host, port=port, debug=debug)
    except Exception as e:
        logger.error(f"Failed to start web interface: {e}")
        raise


if __name__ == "__main__":
    run_web_interface(debug=True)
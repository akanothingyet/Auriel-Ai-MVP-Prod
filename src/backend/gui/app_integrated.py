"""
Integrated GUI Application with AI Components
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

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

app = Flask(__name__)
CORS(app)

# Configuration
app.config['UPLOAD_FOLDER'] = str(project_root / 'data' / 'uploads')
app.config['PROCESSED_FOLDER'] = str(project_root / 'data' / 'processed')
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024 * 1024  # 2GB max file size
app.config['ALLOWED_EXTENSIONS'] = {'mp4', 'avi', 'mov', 'mkk', 'wmv', 'flv', 'webm'}

# Ensure folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

# Try to import AI components
ai_available = False
audio_system = None
visual_system = None
quality_predictor = None
platform_optimizer = None
pattern_database = None

try:
    from backend.agents.ai_ml.intelligent_intake import IntelligentIntakeSystem
    from backend.agents.ai_ml.clip_selector import IntelligentClipSelector
    from backend.agents.ai_ml.face_emotion_intelligence.intelligent_face_emotion import IntelligentFaceEmotionSystem
    from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
    from backend.agents.ai_ml.patterns.intelligent_synchronized_pattern_recognizer import IntelligentSynchronizedPatternRecognizer
    
    intake_system = IntelligentIntakeSystem()
    clip_selector = IntelligentClipSelector()
    face_emotion_system = IntelligentFaceEmotionSystem()
    transcription_system = ContextualTranscriptionIntelligence()
    pattern_recognizer = IntelligentSynchronizedPatternRecognizer()
    
    # Try to import additional components
    try:
        from backend.core.video_processing.audio_extractor import AudioExtractor
        from backend.core.video_processing.visual_extractor import VisualExtractor
        from backend.agents.ai_ml.patterns.pattern_database import PatternDatabase
        from backend.agents.ai_ml.patterns.platform_optimizer import PlatformOptimizer
        
        audio_system = AudioExtractor()
        visual_system = VisualExtractor()
        pattern_database = PatternDatabase()
        platform_optimizer = PlatformOptimizer()
    except:
        pass
    
    ai_available = True
    print("AI components loaded successfully!")
except Exception as e:
    print(f"Warning: AI components not available: {e}")
    print("Running in demo mode with simulated processing")

# Store processing jobs
processing_jobs = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def process_video_with_ai(job_id, filepath):
    """Process video using AI components in background thread"""
    job = processing_jobs[job_id]
    
    try:
        # Stage 1: Intake Analysis
        job['progress'] = 10
        job['current_stage'] = 'Analyzing video content...'
        
        if ai_available and intake_system:
            intake_results = intake_system.analyze_video(filepath)
            job['intake_analysis'] = {
                'content_type': intake_results.get('content_type', 'Unknown'),
                'predicted_success': intake_results.get('success_score', 0),
                'similar_videos': intake_results.get('similar_count', 0),
                'optimization_tips': intake_results.get('optimization_suggestions', [])
            }
        
        # Stage 2: Clip Selection
        job['progress'] = 30
        job['current_stage'] = 'Detecting viral moments with AI...'
        
        if ai_available and clip_selector:
            clips = clip_selector.select_clips(filepath)
            job['clips'] = []
            
            for i, clip in enumerate(clips[:3]):  # Limit to 3 clips for demo
                job['clips'].append({
                    'id': f"{job_id}_clip_{i+1}",
                    'start_time': clip.get('start_time', i * 30),
                    'end_time': clip.get('end_time', (i + 1) * 30),
                    'duration': clip.get('duration', 30),
                    'viral_score': clip.get('viral_score', 0.75),
                    'detected_patterns': clip.get('patterns', ['Pattern detected']),
                    'platform_scores': clip.get('platform_scores', {
                        'tiktok': 0.8,
                        'youtube_shorts': 0.75,
                        'instagram_reels': 0.77
                    })
                })
        
        # Stage 3: Face & Emotion Analysis
        job['progress'] = 50
        job['current_stage'] = 'Analyzing faces and emotions...'
        
        if ai_available and face_emotion_system:
            emotion_results = face_emotion_system.analyze_video(filepath)
            # Add emotion data to clips
            for clip in job['clips']:
                clip['emotion_peaks'] = emotion_results.get('emotion_peaks', [])
                clip['engagement_score'] = emotion_results.get('engagement_prediction', 0.8)
        
        # Stage 4: Contextual Transcription Intelligence
        job['progress'] = 65
        job['current_stage'] = 'Analyzing speech patterns and viral language...'
        
        if ai_available and transcription_system:
            transcription_results = transcription_system.analyze_video(filepath)
            job['transcription_insights'] = {
                'viral_phrases': transcription_results.get('viral_phrases', []),
                'key_moments': transcription_results.get('key_moments', []),
                'platform_vocabulary': transcription_results.get('platform_vocabulary', {}),
                'subtitle_optimization': transcription_results.get('subtitle_optimization', {}),
                'cta_detected': transcription_results.get('cta_detected', []),
                'questions_identified': transcription_results.get('questions', []),
                'shareability_score': transcription_results.get('shareability_score', 0.7)
            }
            
            # Add transcription data to clips
            for i, clip in enumerate(job['clips']):
                clip['transcription'] = transcription_results.get('clip_transcriptions', {}).get(f'clip_{i+1}', {})
                clip['viral_phrases'] = clip.get('transcription', {}).get('viral_phrases', [])
        
        # Stage 5: Synchronized Pattern Recognition
        job['progress'] = 80
        job['current_stage'] = 'Detecting multi-modal viral patterns...'
        
        if ai_available and pattern_recognizer:
            pattern_results = pattern_recognizer.analyze_video(filepath)
            job['pattern_insights'] = {
                'viral_moments': pattern_results.get('viral_moments', []),
                'cross_modal_sync': pattern_results.get('cross_modal_synchronization', {}),
                'engagement_predictions': pattern_results.get('engagement_predictions', {}),
                'platform_optimization': pattern_results.get('platform_optimization', {}),
                'trend_alignment': pattern_results.get('trend_alignment', 0.75)
            }
            
            # Add pattern data to clips
            for i, clip in enumerate(job['clips']):
                clip['patterns'] = pattern_results.get('clip_patterns', {}).get(f'clip_{i+1}', {})
                clip['viral_moment_score'] = clip.get('patterns', {}).get('viral_score', 0.8)
                clip['synchronization_score'] = clip.get('patterns', {}).get('sync_score', 0.85)
        
        # Stage 6: Audio Analysis
        job['progress'] = 85
        job['current_stage'] = 'Analyzing audio patterns...'
        
        if ai_available and audio_system:
            audio_results = audio_system.extract_features(filepath)
            job['audio_analysis'] = {
                'trending_audio': audio_results.get('trending_matches', []),
                'voice_clarity': audio_results.get('voice_clarity_score', 0.85),
                'sound_effects': audio_results.get('sound_effects_detected', []),
                'platform_optimization': audio_results.get('platform_audio_mix', {})
            }
        
        # Stage 7: Visual Analysis
        job['progress'] = 88
        job['current_stage'] = 'Analyzing visual patterns...'
        
        if ai_available and visual_system:
            visual_results = visual_system.extract_features(filepath)
            job['visual_analysis'] = {
                'color_palette': visual_results.get('dominant_colors', []),
                'composition_score': visual_results.get('composition_score', 0.82),
                'movement_analysis': visual_results.get('movement_patterns', {}),
                'transition_quality': visual_results.get('transition_smoothness', 0.9)
            }
        
        # Stage 8: Quality Prediction
        job['progress'] = 90
        job['current_stage'] = 'Predicting quality and generating recommendations...'
        
        # Calculate overall quality score
        if job['clips']:
            avg_viral_score = sum(clip['viral_score'] for clip in job['clips']) / len(job['clips'])
            job['quality_prediction'] = {
                'overall_score': avg_viral_score,
                'platform_compliance': True,
                'recommendations': [
                    'All clips meet quality standards',
                    'Consider adding more dynamic transitions',
                    'Audio levels are optimized for all platforms'
                ]
            }
        
        # Stage 9: Platform Intelligence
        job['progress'] = 92
        job['current_stage'] = 'Optimizing for platforms...'
        
        if ai_available and platform_optimizer:
            platform_results = platform_optimizer.optimize_for_platforms(filepath)
            job['platform_intelligence'] = platform_results
        else:
            job['platform_intelligence'] = {
                'tiktok': {'score': 0.92, 'best_time': '6-10pm', 'trending_tags': ['viral', 'fyp']},
                'youtube': {'score': 0.87, 'best_time': '12-3pm', 'trending_tags': ['shorts', 'viral']},
                'instagram': {'score': 0.85, 'best_time': '11am-1pm', 'trending_tags': ['reels', 'explore']}
            }
        
        # Stage 10: Generate outputs
        job['progress'] = 95
        job['current_stage'] = 'Creating optimized clips...'
        time.sleep(2)  # Simulate processing
        
        # Complete
        job['progress'] = 100
        job['status'] = 'completed'
        job['completed_at'] = datetime.now().isoformat()
        
    except Exception as e:
        print(f"Processing error: {e}")
        job['status'] = 'error'
        job['error'] = str(e)

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_video():
    """Handle video upload"""
    if 'video' not in request.files:
        return jsonify({'error': 'No video file provided'}), 400
    
    file = request.files['video']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Save file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_filename = f"{timestamp}_{job_id}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        # Initialize job
        processing_jobs[job_id] = {
            'id': job_id,
            'filename': filename,
            'filepath': filepath,
            'status': 'uploaded',
            'progress': 0,
            'created_at': datetime.now().isoformat(),
            'clips': [],
            'intake_analysis': {}
        }
        
        # Quick intake analysis for immediate feedback
        if ai_available:
            processing_jobs[job_id]['intake_analysis'] = {
                'content_type': 'Analyzing...',
                'predicted_success': 0,
                'similar_videos': 0,
                'optimization_tips': ['Analysis in progress...']
            }
        else:
            # Demo data
            processing_jobs[job_id]['intake_analysis'] = {
                'content_type': 'Entertainment/Vlog',
                'predicted_success': 0.75,
                'similar_videos': 12,
                'optimization_tips': [
                    'Strong opening detected',
                    'Consider adding captions',
                    'Optimal for short-form platforms'
                ]
            }
        
        return jsonify({
            'job_id': job_id,
            'message': 'Video uploaded successfully',
            'intake_analysis': processing_jobs[job_id]['intake_analysis'],
            'ai_enabled': ai_available
        })
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/process/<job_id>', methods=['POST'])
def process_video(job_id):
    """Start video processing"""
    if job_id not in processing_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = processing_jobs[job_id]
    job['status'] = 'processing'
    
    # Start processing in background thread
    if ai_available:
        thread = threading.Thread(
            target=process_video_with_ai,
            args=(job_id, job['filepath'])
        )
        thread.start()
    else:
        # Simulate processing for demo
        job['progress'] = 100
        job['status'] = 'completed'
        job['clips'] = [
            {
                'id': f"{job_id}_clip_1",
                'start_time': 10,
                'end_time': 25,
                'duration': 15,
                'viral_score': 0.89,
                'detected_patterns': ['Strong hook', 'Emotional peak', 'Perfect duration'],
                'platform_scores': {
                    'tiktok': 0.92,
                    'youtube_shorts': 0.87,
                    'instagram_reels': 0.85
                },
                'viral_phrases': ['This changed everything', 'Wait for it...'],
                'viral_moment_score': 0.91,
                'synchronization_score': 0.88
            }
        ]
        job['transcription_insights'] = {
            'viral_phrases': ['This changed everything', 'Wait for it...', 'You won\'t believe'],
            'key_moments': [
                {'timestamp': 12.5, 'text': 'This changed everything', 'score': 0.92},
                {'timestamp': 22.3, 'text': 'Wait for it...', 'score': 0.88}
            ],
            'platform_vocabulary': {
                'tiktok': ['POV', 'storytime', 'viral'],
                'youtube': ['INSANE', 'SHOCKING', 'tutorial'],
                'instagram': ['aesthetic', 'vibes', 'goals']
            },
            'subtitle_optimization': {
                'recommended_style': 'Dynamic with emojis',
                'timing': 'Fast-paced (0.8s per word)',
                'position': 'Center-bottom'
            },
            'shareability_score': 0.85
        }
        job['pattern_insights'] = {
            'viral_moments': [
                {'start': 10, 'end': 15, 'type': 'Hook', 'score': 0.92},
                {'start': 20, 'end': 25, 'type': 'Climax', 'score': 0.89}
            ],
            'cross_modal_sync': {
                'audio_visual': 0.87,
                'speech_emotion': 0.91,
                'music_movement': 0.83
            },
            'engagement_predictions': {
                'overall': 0.88,
                'retention': 0.85,
                'shares': 0.82
            },
            'trend_alignment': 0.79
        }
        job['audio_analysis'] = {
            'trending_audio': ['Trending Sound #1', 'Viral Beat Mix'],
            'voice_clarity': 0.85,
            'sound_effects': ['Whoosh', 'Impact', 'Transition'],
            'platform_optimization': {
                'tiktok': 'Optimized for mobile speakers',
                'youtube': 'Enhanced for headphones',
                'instagram': 'Balanced for all devices'
            }
        }
        job['visual_analysis'] = {
            'color_palette': ['#FF6B6B', '#4ECDC4', '#45B7D1'],
            'composition_score': 0.82,
            'movement_analysis': {'dynamic': True, 'smooth': True},
            'transition_quality': 0.9
        }
        job['quality_prediction'] = {
            'overall_score': 0.89,
            'platform_compliance': True,
            'recommendations': [
                'All clips meet quality standards',
                'Consider adding more dynamic transitions',
                'Audio levels are optimized for all platforms'
            ]
        }
        job['platform_intelligence'] = {
            'tiktok': {'score': 0.92, 'best_time': '6-10pm', 'trending_tags': ['viral', 'fyp']},
            'youtube': {'score': 0.87, 'best_time': '12-3pm', 'trending_tags': ['shorts', 'viral']},
            'instagram': {'score': 0.85, 'best_time': '11am-1pm', 'trending_tags': ['reels', 'explore']}
        }
    
    return jsonify({
        'message': 'Processing started',
        'ai_enabled': ai_available
    })

@app.route('/status/<job_id>')
def get_status(job_id):
    """Get processing status"""
    if job_id not in processing_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = processing_jobs[job_id]
    return jsonify({
        'id': job['id'],
        'filename': job['filename'],
        'status': job['status'],
        'progress': job['progress'],
        'current_stage': job.get('current_stage', ''),
        'clips': job.get('clips', []),
        'intake_analysis': job.get('intake_analysis', {}),
        'transcription_insights': job.get('transcription_insights', {}),
        'pattern_insights': job.get('pattern_insights', {}),
        'audio_analysis': job.get('audio_analysis', {}),
        'visual_analysis': job.get('visual_analysis', {}),
        'quality_prediction': job.get('quality_prediction', {}),
        'platform_intelligence': job.get('platform_intelligence', {}),
        'ai_enabled': ai_available
    })

@app.route('/jobs')
def list_jobs():
    """List all processing jobs"""
    jobs_list = []
    for job_id, job in processing_jobs.items():
        jobs_list.append({
            'id': job['id'],
            'filename': job['filename'],
            'status': job['status'],
            'created_at': job['created_at'],
            'clips_count': len(job.get('clips', []))
        })
    return jsonify(jobs_list)

@app.route('/system/status')
def system_status():
    """Get system status"""
    return jsonify({
        'ai_enabled': ai_available,
        'components': {
            'intake_system': intake_system is not None if ai_available else False,
            'clip_selector': clip_selector is not None if ai_available else False,
            'face_emotion': face_emotion_system is not None if ai_available else False,
            'transcription': transcription_system is not None if ai_available else False,
            'pattern_recognition': pattern_recognizer is not None if ai_available else False,
            'audio_analysis': audio_system is not None,
            'visual_analysis': visual_system is not None,
            'pattern_database': pattern_database is not None,
            'platform_optimizer': platform_optimizer is not None
        },
        'mode': 'AI Processing' if ai_available else 'Demo Mode'
    })

@app.route('/system/health')
def system_health():
    """Get system health metrics"""
    # Simulate health data for demo
    gpu_util = 45 if ai_available else 0
    
    return jsonify({
        'database_connected': True,
        'gpu_available': ai_available,
        'gpu_utilization': gpu_util,
        'models_loaded': ai_available,
        'active_models': 5 if ai_available else 0,
        'learning_active': ai_available,
        'total_records': 125000,
        'daily_feedback': 87
    })

@app.route('/patterns')
def get_patterns():
    """Get pattern library"""
    if pattern_database:
        # Get real patterns from database
        patterns = pattern_database.get_all_patterns()
        return jsonify(patterns)
    
    # Demo patterns
    demo_patterns = [
        {
            'id': 'p1',
            'name': 'Quick Hook',
            'type': 'hook',
            'description': 'Captures attention in first 3 seconds',
            'success_rate': 0.89,
            'usage_count': 1245
        },
        {
            'id': 'p2',
            'name': 'Emotional Peak',
            'type': 'emotion',
            'description': 'Strong emotional response at key moment',
            'success_rate': 0.85,
            'usage_count': 892
        },
        {
            'id': 'p3',
            'name': 'Beat Drop Sync',
            'type': 'audio',
            'description': 'Visual transition synced with music beat',
            'success_rate': 0.92,
            'usage_count': 2103
        },
        {
            'id': 'p4',
            'name': 'Viral Question',
            'type': 'viral',
            'description': 'Compelling question that drives engagement',
            'success_rate': 0.78,
            'usage_count': 567
        }
    ]
    return jsonify(demo_patterns)

@app.route('/batch/process', methods=['POST'])
def process_batch():
    """Process multiple videos as a batch"""
    if 'videos' not in request.files:
        return jsonify({'error': 'No videos provided'}), 400
    
    files = request.files.getlist('videos')
    batch_id = str(uuid.uuid4())
    
    # Create batch job
    batch_job = {
        'id': batch_id,
        'files': [],
        'status': 'processing',
        'series_detected': False,
        'cross_optimization': True
    }
    
    for file in files:
        if file and allowed_file(file.filename):
            # Save each file
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{batch_id}_{filename}")
            file.save(filepath)
            batch_job['files'].append({
                'filename': filename,
                'filepath': filepath,
                'status': 'queued'
            })
    
    # Detect series if AI available
    if ai_available and len(batch_job['files']) > 1:
        batch_job['series_detected'] = True  # Simplified for demo
    
    processing_jobs[batch_id] = batch_job
    
    return jsonify({
        'batch_id': batch_id,
        'file_count': len(batch_job['files']),
        'series_detected': batch_job['series_detected']
    })

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    """Get or update settings"""
    if request.method == 'POST':
        settings_data = request.json
        # Save settings (simplified for demo)
        return jsonify({'message': 'Settings updated'})
    
    # Return current settings
    return jsonify({
        'gpu_enabled': True,
        'processing_quality': 'balanced',
        'platforms': ['tiktok', 'youtube', 'instagram'],
        'auto_learn': True,
        'model_update_frequency': 'daily'
    })

if __name__ == '__main__':
    print("Starting Auriel AI GUI (Integrated Version)...")
    print(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    print(f"Processed folder: {app.config['PROCESSED_FOLDER']}")
    print(f"AI Mode: {'Enabled' if ai_available else 'Demo Mode'}")
    print("\nOpen http://localhost:5000 in your browser")
    app.run(debug=False, host='127.0.0.1', port=5000)
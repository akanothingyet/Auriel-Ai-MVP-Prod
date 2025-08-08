"""
Enhanced Integrated GUI Application with Batch Processing
"""

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory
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
import asyncio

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

# Batch processing configuration
app.config['BATCH_MAX_PARALLEL'] = 4
app.config['BATCH_GPU_FRACTION'] = 0.8
app.config['BATCH_CROSS_LEARNING'] = True
app.config['BATCH_CACHE_SIZE_GB'] = 10

# Ensure folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

# Import batch processing API
from backend.gui.batch_processing.batch_api import batch_api, init_batch_processor

# Register batch API blueprint
app.register_blueprint(batch_api, url_prefix='/api')

# Initialize batch processor
init_batch_processor(app)

# Try to import AI components
ai_available = False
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
    
    ai_available = True
    print("AI components loaded successfully!")
except Exception as e:
    print(f"Warning: AI components not available: {e}")
    print("Running in demo mode with simulated processing")

# Store processing jobs (for single video processing)
processing_jobs = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route('/')
def index():
    """Main application page with tabs for single and batch processing"""
    return render_template('index_with_batch.html')

@app.route('/batch')
def batch_interface():
    """Batch processing interface"""
    return send_from_directory('batch_processing', 'batch_interface.html')

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle single file upload"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_filename = f"{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        
        file.save(filepath)
        
        # Create job
        job_id = str(uuid.uuid4())
        processing_jobs[job_id] = {
            'id': job_id,
            'filename': unique_filename,
            'original_filename': filename,
            'filepath': filepath,
            'status': 'queued',
            'progress': 0,
            'created_at': datetime.now().isoformat(),
            'results': {}
        }
        
        # Start processing in background
        thread = threading.Thread(target=process_video_background, args=(job_id,))
        thread.start()
        
        return jsonify({
            'job_id': job_id,
            'filename': unique_filename,
            'status': 'queued'
        }), 202
    
    return jsonify({'error': 'Invalid file type'}), 400

def process_video_background(job_id):
    """Process video in background (single video processing)"""
    job = processing_jobs[job_id]
    
    try:
        job['status'] = 'processing'
        job['progress'] = 0
        
        if ai_available:
            # Use actual AI processing
            process_with_ai(job_id, job['filepath'])
        else:
            # Simulate processing
            simulate_processing(job_id)
            
        job['status'] = 'completed'
        job['progress'] = 100
        
    except Exception as e:
        job['status'] = 'failed'
        job['error'] = str(e)
        print(f"Error processing job {job_id}: {e}")

def process_with_ai(job_id, filepath):
    """Process video using AI components"""
    job = processing_jobs[job_id]
    
    # Stage 1: Intake Analysis
    job['progress'] = 10
    job['current_stage'] = 'Analyzing video content...'
    
    if intake_system:
        intake_results = intake_system.analyze_video(filepath)
        job['intake_analysis'] = {
            'content_type': intake_results.get('content_type', 'Unknown'),
            'predicted_success': intake_results.get('success_score', 0),
            'similar_videos': intake_results.get('similar_count', 0),
            'optimization_tips': intake_results.get('optimization_suggestions', [])
        }
    
    # Continue with other stages...
    # (Rest of the processing logic remains the same)

def simulate_processing(job_id):
    """Simulate processing for demo mode"""
    job = processing_jobs[job_id]
    stages = [
        (10, 'Analyzing video content...'),
        (30, 'Selecting best clips...'),
        (50, 'Analyzing faces and emotions...'),
        (70, 'Processing transcription...'),
        (90, 'Recognizing patterns...'),
        (100, 'Finalizing results...')
    ]
    
    for progress, stage in stages:
        job['progress'] = progress
        job['current_stage'] = stage
        time.sleep(2)  # Simulate processing time
    
    # Generate demo results
    job['results'] = generate_demo_results()

def generate_demo_results():
    """Generate demo results for testing"""
    return {
        'intake_analysis': {
            'content_type': 'Tutorial',
            'predicted_success': 0.85,
            'similar_videos': 42,
            'optimization_tips': [
                'Add hook in first 3 seconds',
                'Optimize for TikTok aspect ratio',
                'Include trending audio'
            ]
        },
        'clips': [
            {
                'start_time': 0,
                'end_time': 15,
                'score': 0.92,
                'viral_potential': 0.88,
                'patterns': ['strong_hook', 'emotional_peak'],
                'transcription': {
                    'viral_phrases': ['game-changing', 'you won\'t believe'],
                    'key_moments': [{'time': 3, 'type': 'hook', 'score': 0.9}]
                },
                'pattern_insights': {
                    'cross_modal_sync': 0.85,
                    'viral_moments': [{'start': 5, 'end': 8, 'score': 0.91}]
                }
            }
        ],
        'overall_metrics': {
            'average_success_score': 0.87,
            'total_clips': 5,
            'processing_time': 45.2
        }
    }

@app.route('/api/status/<job_id>')
def get_status(job_id):
    """Get processing status for single video"""
    if job_id in processing_jobs:
        job = processing_jobs[job_id]
        return jsonify({
            'id': job['id'],
            'status': job['status'],
            'progress': job['progress'],
            'current_stage': job.get('current_stage', ''),
            'results': job.get('results', {}) if job['status'] == 'completed' else {}
        })
    
    return jsonify({'error': 'Job not found'}), 404

@app.route('/api/results/<job_id>')
def get_results(job_id):
    """Get full results for completed job"""
    if job_id in processing_jobs:
        job = processing_jobs[job_id]
        if job['status'] == 'completed':
            return jsonify(job['results'])
        else:
            return jsonify({'error': 'Job not completed'}), 400
    
    return jsonify({'error': 'Job not found'}), 404

@app.route('/api/download/<job_id>/<clip_index>')
def download_clip(job_id, clip_index):
    """Download a specific clip"""
    # This would generate and return the actual video clip
    # For now, return a placeholder response
    return jsonify({'message': 'Download functionality not yet implemented'}), 501

@app.route('/api/system/stats')
def system_stats():
    """Get system statistics including batch processing"""
    try:
        # Get batch processing stats
        from backend.gui.batch_processing.batch_api import batch_processor
        
        batch_stats = batch_processor.get_batch_stats() if batch_processor else {}
        
        # Combine with single processing stats
        single_stats = {
            'active_jobs': len([j for j in processing_jobs.values() if j['status'] == 'processing']),
            'completed_jobs': len([j for j in processing_jobs.values() if j['status'] == 'completed']),
            'failed_jobs': len([j for j in processing_jobs.values() if j['status'] == 'failed'])
        }
        
        return jsonify({
            'single_processing': single_stats,
            'batch_processing': batch_stats,
            'ai_available': ai_available,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Health check endpoint
@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'ai_available': ai_available,
        'timestamp': datetime.now().isoformat()
    })

# Error handlers
@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({'error': 'File too large. Maximum size is 2GB.'}), 413

@app.errorhandler(500)
def internal_server_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Run with async support
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)
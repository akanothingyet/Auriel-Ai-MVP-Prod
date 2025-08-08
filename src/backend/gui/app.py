"""
Basic GUI Application for Auriel AI MVP
This provides a web-based interface for testing the video processing pipeline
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

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# Try to import the processing modules, but continue if they don't exist yet
try:
    from backend.core.video_processor import VideoProcessor
    video_processor = VideoProcessor()
except ImportError:
    print("Warning: VideoProcessor not available yet")
    video_processor = None

try:
    from backend.agents.ai_ml.intelligent_intake import IntelligentIntakeSystem
    intake_system = IntelligentIntakeSystem()
except ImportError:
    print("Warning: IntelligentIntakeSystem not available yet")
    intake_system = None

try:
    from backend.agents.ai_ml.clip_selector import IntelligentClipSelector
    clip_selector = IntelligentClipSelector()
except ImportError:
    print("Warning: IntelligentClipSelector not available yet")
    clip_selector = None

try:
    from backend.agents.ai_ml.face_emotion_intelligence.intelligent_face_emotion import IntelligentFaceEmotionSystem
    face_emotion_system = IntelligentFaceEmotionSystem()
except ImportError:
    print("Warning: IntelligentFaceEmotionSystem not available yet")
    face_emotion_system = None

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

# Store processing jobs
processing_jobs = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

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
            'clips': []
        }
        
        # Start intelligent intake analysis
        if intake_system:
            try:
                intake_results = intake_system.analyze_video(filepath)
                processing_jobs[job_id]['intake_analysis'] = {
                    'content_type': intake_results.get('content_type', 'Unknown'),
                    'predicted_success': intake_results.get('success_score', 0),
                    'similar_videos': intake_results.get('similar_count', 0),
                    'optimization_tips': intake_results.get('tips', [])
                }
            except Exception as e:
                print(f"Intake analysis error: {e}")
                processing_jobs[job_id]['intake_analysis'] = {'error': str(e)}
        else:
            # Mock data for demo
            processing_jobs[job_id]['intake_analysis'] = {
                'content_type': 'Entertainment/Vlog',
                'predicted_success': 0.75,
                'similar_videos': 12,
                'optimization_tips': [
                    'Strong opening detected',
                    'Consider adding captions for accessibility',
                    'Optimal length for platform engagement'
                ]
            }
        
        return jsonify({
            'job_id': job_id,
            'message': 'Video uploaded successfully',
            'intake_analysis': processing_jobs[job_id].get('intake_analysis', {})
        })
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/process/<job_id>', methods=['POST'])
def process_video(job_id):
    """Start video processing"""
    if job_id not in processing_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = processing_jobs[job_id]
    job['status'] = 'processing'
    job['progress'] = 10
    
    try:
        # Simulate processing stages (in real implementation, this would be async)
        # Stage 1: Extract frames
        job['progress'] = 20
        job['current_stage'] = 'Extracting frames and analyzing content...'
        
        # Stage 2: Detect clips
        job['progress'] = 40
        job['current_stage'] = 'Detecting viral moments with AI...'
        
        # Stage 3: Analyze emotions
        job['progress'] = 60
        job['current_stage'] = 'Analyzing faces and emotions...'
        
        # Stage 4: Generate clips
        job['progress'] = 80
        job['current_stage'] = 'Creating optimized clips...'
        
        # For now, create mock results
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
                }
            },
            {
                'id': f"{job_id}_clip_2",
                'start_time': 45,
                'end_time': 75,
                'duration': 30,
                'viral_score': 0.76,
                'detected_patterns': ['Story arc', 'Visual interest', 'Trending audio'],
                'platform_scores': {
                    'tiktok': 0.72,
                    'youtube_shorts': 0.80,
                    'instagram_reels': 0.78
                }
            }
        ]
        
        job['progress'] = 100
        job['status'] = 'completed'
        job['completed_at'] = datetime.now().isoformat()
        
        return jsonify({
            'message': 'Processing completed',
            'clips': job['clips']
        })
        
    except Exception as e:
        job['status'] = 'error'
        job['error'] = str(e)
        return jsonify({'error': str(e)}), 500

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
        'intake_analysis': job.get('intake_analysis', {})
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

@app.route('/download/<job_id>/<clip_id>')
def download_clip(job_id, clip_id):
    """Download a processed clip"""
    # In real implementation, this would serve the actual processed video file
    # For now, return a placeholder response
    return jsonify({
        'message': 'Download endpoint - would serve processed clip',
        'job_id': job_id,
        'clip_id': clip_id
    })

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1', help='Host to bind to')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    args = parser.parse_args()
    
    print("Starting Auriel AI GUI...")
    print(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    print(f"Processed folder: {app.config['PROCESSED_FOLDER']}")
    print(f"\nOpen http://{args.host}:{args.port} in your browser")
    
    # Allow external connections if host is 0.0.0.0
    if args.host == '0.0.0.0':
        import socket
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        print(f"Also accessible at http://{local_ip}:{args.port} from other devices")
    
    app.run(debug=args.debug, host=args.host, port=args.port)
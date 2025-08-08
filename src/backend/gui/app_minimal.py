"""
Minimal GUI Application for Auriel AI MVP - Works without AI components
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
        
        # Initialize job with mock data
        processing_jobs[job_id] = {
            'id': job_id,
            'filename': filename,
            'filepath': filepath,
            'status': 'uploaded',
            'progress': 0,
            'created_at': datetime.now().isoformat(),
            'clips': [],
            'intake_analysis': {
                'content_type': 'Entertainment/Vlog',
                'predicted_success': 0.75,
                'similar_videos': 12,
                'optimization_tips': [
                    'Strong opening detected',
                    'Consider adding captions for accessibility',
                    'Optimal length for platform engagement'
                ]
            }
        }
        
        return jsonify({
            'job_id': job_id,
            'message': 'Video uploaded successfully',
            'intake_analysis': processing_jobs[job_id]['intake_analysis']
        })
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/process/<job_id>', methods=['POST'])
def process_video(job_id):
    """Start video processing (simulated)"""
    if job_id not in processing_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = processing_jobs[job_id]
    job['status'] = 'processing'
    
    # Simulate processing with mock results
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
        'current_stage': 'Processing video...' if job['status'] == 'processing' else '',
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
    return jsonify({
        'message': 'Download endpoint - would serve processed clip',
        'job_id': job_id,
        'clip_id': clip_id
    })

if __name__ == '__main__':
    print("Starting Auriel AI GUI (Minimal Version)...")
    print(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    print(f"Processed folder: {app.config['PROCESSED_FOLDER']}")
    print("\nOpen http://localhost:5000 in your browser")
    print("This is a demo version with simulated AI processing")
    app.run(debug=False, host='127.0.0.1', port=5000)
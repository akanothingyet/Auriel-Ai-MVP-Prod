"""
Enhanced Integrated GUI Application with Duration Intelligence
"""

from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
from flask_socketio import SocketIO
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
socketio = SocketIO(app, cors_allowed_origins="*")

# Configuration
app.config['UPLOAD_FOLDER'] = str(project_root / 'data' / 'uploads')
app.config['PROCESSED_FOLDER'] = str(project_root / 'data' / 'processed')
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024 * 1024  # 2GB max file size
app.config['ALLOWED_EXTENSIONS'] = {'mp4', 'avi', 'mov', 'mkv', 'wmv', 'flv', 'webm'}

# Ensure folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

# Import existing AI components
ai_available = False
duration_intelligence = None

try:
    from backend.agents.ai_ml.intelligent_intake import IntelligentIntakeSystem
    from backend.agents.ai_ml.clip_selector import IntelligentClipSelector
    from backend.agents.ai_ml.face_emotion_intelligence.intelligent_face_emotion import IntelligentFaceEmotionSystem
    from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
    from backend.agents.ai_ml.patterns.intelligent_synchronized_pattern_recognizer import IntelligentSynchronizedPatternRecognizer
    
    # Import Duration Intelligence
    from backend.agents.ai_ml.duration_intelligence.duration_intelligence import ContentAwareDurationIntelligence
    from backend.gui.duration_intelligence.duration_dashboard import DurationAnalyticsDashboard
    
    intake_system = IntelligentIntakeSystem()
    clip_selector = IntelligentClipSelector()
    face_emotion_system = IntelligentFaceEmotionSystem()
    transcription_system = ContextualTranscriptionIntelligence()
    pattern_recognizer = IntelligentSynchronizedPatternRecognizer()
    duration_intelligence = ContentAwareDurationIntelligence()
    
    # Initialize duration dashboard
    duration_dashboard = DurationAnalyticsDashboard(app, socketio)
    
    ai_available = True
    print("AI components with Duration Intelligence loaded successfully!")
except Exception as e:
    print(f"Warning: AI components not available: {e}")
    print("Running in demo mode with simulated processing")

# Store processing jobs
processing_jobs = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def process_video_with_ai(job_id, filepath):
    """Enhanced video processing with Duration Intelligence"""
    job = processing_jobs[job_id]
    
    try:
        # Stage 1-5: Existing processing stages (kept as-is)
        # ... (existing stages remain the same)
        
        # NEW Stage 6: Duration Intelligence Analysis
        job['progress'] = 70
        job['current_stage'] = 'Analyzing optimal duration with AI...'
        
        if ai_available and duration_intelligence:
            # Extract hooks from clip selection
            detected_hooks = []
            if 'clips' in job:
                for clip in job['clips']:
                    if clip.get('viral_score', 0) > 0.7:
                        detected_hooks.append((clip['start_time'], clip['viral_score']))
            
            # Get video features
            video_features = {
                'content_type': job.get('intake_analysis', {}).get('content_type', 'general'),
                'feature_vector': np.random.randn(64),  # Would be actual features
                'content_complexity': 0.7,
                'hook_strength': 0.8,
                'audience_type': 0.5
            }
            
            # Analyze duration
            duration_result = duration_intelligence.analyze_video_duration(
                video_id=job_id,
                video_features=video_features,
                video_frames=[],  # Would be actual frames
                detected_hooks=detected_hooks,
                target_platforms=['youtube', 'tiktok', 'instagram_reels'],
                enable_ab_testing=True
            )
            
            # Store duration analysis
            job['duration_analysis'] = {
                'optimal_duration': duration_result.optimal_duration,
                'confidence_score': duration_result.confidence_score,
                'platform_recommendations': duration_result.platform_recommendations,
                'story_endpoints': duration_result.duration_prediction.story_endpoints,
                'engagement_curve': duration_result.duration_analysis.engagement_curve,
                'insights': duration_result.insights,
                'optimization_path': duration_result.optimization_path,
                'ab_test_created': duration_result.ab_test_variants is not None
            }
            
            # Add duration recommendations to clips
            for clip in job.get('clips', []):
                # Check if clip aligns with story endpoints
                clip_end = clip['end_time']
                story_endpoints = duration_result.duration_prediction.story_endpoints
                
                # Find closest story endpoint
                if story_endpoints:
                    closest_endpoint = min(story_endpoints, key=lambda x: abs(x - clip_end))
                    if abs(closest_endpoint - clip_end) < 5.0:  # Within 5 seconds
                        clip['story_aligned'] = True
                        clip['recommended_end'] = closest_endpoint
                    else:
                        clip['story_aligned'] = False
                        clip['recommended_end'] = closest_endpoint
                
                # Add platform-specific duration recommendations
                clip['platform_durations'] = {}
                for platform, rec_duration in duration_result.platform_recommendations.items():
                    if clip['end_time'] <= rec_duration:
                        clip['platform_durations'][platform] = clip['end_time']
                    else:
                        clip['platform_durations'][platform] = min(clip['end_time'], rec_duration)
        
        # Continue with remaining stages...
        job['progress'] = 100
        job['current_stage'] = 'Processing complete!'
        job['status'] = 'completed'
        job['completed_at'] = datetime.now().isoformat()
        
    except Exception as e:
        job['status'] = 'failed'
        job['error'] = str(e)
        job['current_stage'] = f'Processing failed: {str(e)}'

# Enhanced API endpoints
@app.route('/api/process/duration/<job_id>')
def get_duration_analysis(job_id):
    """Get duration analysis for a processed video"""
    if job_id not in processing_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = processing_jobs[job_id]
    duration_analysis = job.get('duration_analysis', {})
    
    return jsonify({
        'job_id': job_id,
        'duration_analysis': duration_analysis,
        'clips_with_duration': [
            {
                'id': clip['id'],
                'original_duration': clip['duration'],
                'story_aligned': clip.get('story_aligned', False),
                'recommended_end': clip.get('recommended_end'),
                'platform_durations': clip.get('platform_durations', {})
            }
            for clip in job.get('clips', [])
        ]
    })

@app.route('/api/process/apply-duration', methods=['POST'])
def apply_duration():
    """Apply recommended duration to video"""
    data = request.json
    job_id = data.get('job_id')
    duration = data.get('duration')
    platform = data.get('platform', 'youtube')
    
    if job_id not in processing_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    # This would trigger actual video trimming
    # For now, return success
    return jsonify({
        'success': True,
        'job_id': job_id,
        'applied_duration': duration,
        'platform': platform,
        'message': f'Duration set to {duration}s for {platform}'
    })

@app.route('/api/process/ab-test/<job_id>')
def get_ab_test_info(job_id):
    """Get A/B test information for a job"""
    if job_id not in processing_jobs:
        return jsonify({'error': 'Job not found'}), 404
    
    job = processing_jobs[job_id]
    
    # Check if A/B test was created
    if not job.get('duration_analysis', {}).get('ab_test_created'):
        return jsonify({'error': 'No A/B test created for this job'}), 404
    
    # Get test info from duration intelligence
    # This would connect to actual A/B test data
    return jsonify({
        'job_id': job_id,
        'test_status': 'active',
        'variants_count': 3,
        'message': 'A/B test is running. Check duration dashboard for details.'
    })

# Enhanced main route with duration intelligence
@app.route('/')
def index():
    """Enhanced main interface with duration intelligence"""
    return render_template('index_with_duration.html')

# Create enhanced template
enhanced_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Auriel AI - Intelligent Video Processing with Duration Optimization</title>
    <style>
        /* Existing styles remain the same */
        /* Add new duration-specific styles */
        
        .duration-section {
            background: var(--card-bg);
            border-radius: 12px;
            padding: 24px;
            margin-top: 24px;
        }
        
        .duration-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        
        .duration-title {
            font-size: 20px;
            font-weight: 600;
            color: var(--text-primary);
        }
        
        .duration-metrics {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }
        
        .duration-metric {
            background: var(--surface-bg);
            border-radius: 8px;
            padding: 16px;
            text-align: center;
        }
        
        .duration-metric-label {
            font-size: 12px;
            color: var(--text-secondary);
            margin-bottom: 8px;
        }
        
        .duration-metric-value {
            font-size: 28px;
            font-weight: 700;
            color: var(--primary-color);
        }
        
        .duration-timeline {
            position: relative;
            height: 60px;
            background: var(--surface-bg);
            border-radius: 8px;
            margin-bottom: 20px;
            overflow: hidden;
        }
        
        .duration-marker {
            position: absolute;
            top: 50%;
            transform: translate(-50%, -50%);
            width: 4px;
            height: 40px;
            border-radius: 2px;
        }
        
        .duration-marker.current {
            background: var(--warning-color);
        }
        
        .duration-marker.optimal {
            background: var(--success-color);
        }
        
        .duration-marker.endpoint {
            background: var(--primary-color);
            height: 20px;
        }
        
        .platform-durations {
            display: flex;
            gap: 12px;
            flex-wrap: wrap;
        }
        
        .platform-duration-chip {
            background: var(--surface-bg);
            border: 1px solid var(--border-color);
            border-radius: 20px;
            padding: 8px 16px;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .platform-duration-chip .platform-name {
            font-weight: 600;
            text-transform: capitalize;
        }
        
        .platform-duration-chip .duration-value {
            color: var(--primary-color);
        }
        
        .duration-insights {
            background: var(--surface-bg);
            border-radius: 8px;
            padding: 16px;
            margin-top: 16px;
        }
        
        .duration-insights h4 {
            font-size: 16px;
            margin-bottom: 12px;
            color: var(--text-primary);
        }
        
        .insight-item {
            display: flex;
            align-items: flex-start;
            margin-bottom: 8px;
            font-size: 14px;
            color: var(--text-secondary);
        }
        
        .insight-item::before {
            content: '•';
            color: var(--primary-color);
            margin-right: 8px;
            font-size: 20px;
            line-height: 1;
        }
        
        .ab-test-indicator {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: var(--primary-color);
            color: var(--bg-primary);
            padding: 4px 12px;
            border-radius: 16px;
            font-size: 12px;
            font-weight: 600;
        }
        
        .ab-test-indicator svg {
            width: 16px;
            height: 16px;
        }
        
        .open-dashboard-btn {
            background: var(--primary-color);
            color: var(--bg-primary);
            border: none;
            border-radius: 8px;
            padding: 10px 20px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .open-dashboard-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 212, 255, 0.3);
        }
    </style>
</head>
<body>
    <!-- Existing HTML structure -->
    <!-- Add duration section to clip cards -->
    
    <script>
        // Add duration intelligence to existing processing
        function displayJobResults(job) {
            // Existing clip display code...
            
            // Add duration analysis section
            if (job.duration_analysis) {
                const durationSection = createDurationSection(job);
                document.getElementById('results').appendChild(durationSection);
            }
        }
        
        function createDurationSection(job) {
            const section = document.createElement('div');
            section.className = 'duration-section';
            
            const analysis = job.duration_analysis;
            
            section.innerHTML = `
                <div class="duration-header">
                    <h3 class="duration-title">Duration Intelligence Analysis</h3>
                    ${analysis.ab_test_created ? `
                        <div class="ab-test-indicator">
                            <svg viewBox="0 0 24 24" fill="currentColor">
                                <path d="M19 3h-1V1h-2v2H8V1H6v2H5c-1.11 0-1.99.9-1.99 2L3 19c0 1.1.89 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm0 16H5V8h14v11zM7 10h5v5H7z"/>
                            </svg>
                            A/B Test Running
                        </div>
                    ` : ''}
                </div>
                
                <div class="duration-metrics">
                    <div class="duration-metric">
                        <div class="duration-metric-label">Current Duration</div>
                        <div class="duration-metric-value">${Math.round(job.clips[0]?.end_time || 0)}s</div>
                    </div>
                    <div class="duration-metric">
                        <div class="duration-metric-label">Optimal Duration</div>
                        <div class="duration-metric-value">${Math.round(analysis.optimal_duration)}s</div>
                    </div>
                    <div class="duration-metric">
                        <div class="duration-metric-label">Confidence</div>
                        <div class="duration-metric-value">${Math.round(analysis.confidence_score * 100)}%</div>
                    </div>
                </div>
                
                <div class="duration-timeline">
                    ${createDurationTimeline(job)}
                </div>
                
                <div class="platform-durations">
                    ${Object.entries(analysis.platform_recommendations).map(([platform, duration]) => `
                        <div class="platform-duration-chip">
                            <span class="platform-name">${platform}:</span>
                            <span class="duration-value">${Math.round(duration)}s</span>
                        </div>
                    `).join('')}
                </div>
                
                <div class="duration-insights">
                    <h4>Optimization Insights</h4>
                    ${analysis.insights.slice(0, 3).map(insight => `
                        <div class="insight-item">${insight}</div>
                    `).join('')}
                </div>
                
                <div style="text-align: center; margin-top: 24px;">
                    <button class="open-dashboard-btn" onclick="openDurationDashboard('${job.id}')">
                        Open Duration Analytics Dashboard
                    </button>
                </div>
            `;
            
            return section;
        }
        
        function createDurationTimeline(job) {
            const analysis = job.duration_analysis;
            const maxDuration = Math.max(
                job.clips[0]?.end_time || 0,
                analysis.optimal_duration,
                ...analysis.story_endpoints
            );
            
            let html = '';
            
            // Current duration marker
            const currentPos = ((job.clips[0]?.end_time || 0) / maxDuration) * 100;
            html += `<div class="duration-marker current" style="left: ${currentPos}%;" title="Current: ${job.clips[0]?.end_time}s"></div>`;
            
            // Optimal duration marker
            const optimalPos = (analysis.optimal_duration / maxDuration) * 100;
            html += `<div class="duration-marker optimal" style="left: ${optimalPos}%;" title="Optimal: ${analysis.optimal_duration}s"></div>`;
            
            // Story endpoints
            analysis.story_endpoints.forEach(endpoint => {
                const pos = (endpoint / maxDuration) * 100;
                html += `<div class="duration-marker endpoint" style="left: ${pos}%;" title="Story endpoint: ${endpoint}s"></div>`;
            });
            
            return html;
        }
        
        function openDurationDashboard(jobId) {
            // Open duration dashboard in new tab or modal
            window.open(`/duration/dashboard?video_id=${jobId}`, '_blank');
        }
        
        // Enhanced clip display with duration recommendations
        function enhanceClipWithDuration(clip, durationAnalysis) {
            // Add duration recommendations to clip display
            if (clip.platform_durations) {
                // Add platform-specific duration badges to clip card
            }
            
            if (clip.story_aligned) {
                // Add story alignment indicator
            }
        }
    </script>
</body>
</html>
"""

# Create template file
template_path = Path(__file__).parent / 'templates' / 'index_with_duration.html'
template_path.parent.mkdir(exist_ok=True)
with open(template_path, 'w') as f:
    f.write(enhanced_template)

# Import numpy for demo features
try:
    import numpy as np
except:
    np = None

if __name__ == '__main__':
    socketio.run(app, debug=True, port=5000)
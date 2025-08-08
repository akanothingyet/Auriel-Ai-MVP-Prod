"""Real-Time Duration Analytics Dashboard.

Provides real-time monitoring and analytics for duration optimization,
A/B testing, and performance tracking across platforms.
"""

from flask import Flask, render_template_string, jsonify, request
from flask_socketio import SocketIO, emit
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import threading
import time
import numpy as np

from .duration_components import DurationUIComponents, DurationAnalyticsAPI


class DurationAnalyticsDashboard:
    """Real-time duration analytics dashboard."""
    
    def __init__(self, app: Flask, socketio: SocketIO):
        self.app = app
        self.socketio = socketio
        self.components = DurationUIComponents()
        self.api = DurationAnalyticsAPI()
        
        # Active monitoring sessions
        self.monitoring_sessions: Dict[str, Dict[str, Any]] = {}
        
        # Register routes
        self._register_routes()
        self._register_socket_events()
        
    def _register_routes(self):
        """Register dashboard routes."""
        
        @self.app.route('/duration/dashboard')
        def duration_dashboard():
            """Main duration analytics dashboard."""
            return render_template_string(self._get_dashboard_template())
            
        @self.app.route('/duration/api/analysis/<video_id>')
        def get_duration_analysis(video_id: str):
            """Get duration analysis for a video."""
            analysis = self.api.get_duration_analysis(video_id)
            return jsonify(analysis)
            
        @self.app.route('/duration/api/ab-test/<test_id>')
        def get_ab_test_status(test_id: str):
            """Get A/B test status."""
            status = self.api.get_ab_test_status(test_id)
            return jsonify(status)
            
        @self.app.route('/duration/api/recommendations', methods=['POST'])
        def get_duration_recommendations():
            """Get duration recommendations."""
            data = request.json
            
            # This would call the actual duration intelligence system
            recommendations = {
                'content_type': data.get('content_type', 'general'),
                'platform': data.get('platform', 'youtube'),
                'recommended_duration': 300.0,
                'confidence': 0.8,
                'tips': [
                    "Include complete step-by-step instructions",
                    "8-12 minutes good for mid-roll ads",
                    "Use end screens in last 20 seconds"
                ]
            }
            
            return jsonify(recommendations)
            
        @self.app.route('/duration/api/export/<video_id>')
        def export_duration_report(video_id: str):
            """Export duration analysis report."""
            analysis = self.api.get_duration_analysis(video_id)
            
            report = {
                'generated_at': datetime.now().isoformat(),
                'video_id': video_id,
                'analysis': analysis,
                'export_format': 'json'
            }
            
            return jsonify(report)
            
    def _register_socket_events(self):
        """Register WebSocket events."""
        
        @self.socketio.on('connect', namespace='/duration')
        def handle_connect():
            """Handle client connection."""
            emit('connected', {'status': 'connected'})
            
        @self.socketio.on('start_monitoring', namespace='/duration')
        def handle_start_monitoring(data):
            """Start monitoring a video processing."""
            video_id = data.get('video_id')
            session_id = data.get('session_id')
            
            # Create monitoring session
            self.monitoring_sessions[session_id] = {
                'video_id': video_id,
                'start_time': datetime.now(),
                'status': 'active'
            }
            
            # Start monitoring thread
            thread = threading.Thread(
                target=self._monitor_duration_optimization,
                args=(session_id, video_id)
            )
            thread.daemon = True
            thread.start()
            
            emit('monitoring_started', {'session_id': session_id})
            
        @self.socketio.on('stop_monitoring', namespace='/duration')
        def handle_stop_monitoring(data):
            """Stop monitoring a session."""
            session_id = data.get('session_id')
            
            if session_id in self.monitoring_sessions:
                self.monitoring_sessions[session_id]['status'] = 'stopped'
                
            emit('monitoring_stopped', {'session_id': session_id})
            
        @self.socketio.on('apply_duration', namespace='/duration')
        def handle_apply_duration(data):
            """Apply selected duration to video."""
            video_id = data.get('video_id')
            duration = data.get('duration')
            
            # This would trigger actual video trimming
            result = {
                'status': 'success',
                'video_id': video_id,
                'applied_duration': duration,
                'message': f'Duration set to {duration}s'
            }
            
            emit('duration_applied', result)
            
    def _monitor_duration_optimization(self, session_id: str, video_id: str):
        """Monitor duration optimization in real-time."""
        
        while self.monitoring_sessions.get(session_id, {}).get('status') == 'active':
            # Simulate real-time updates
            update = {
                'session_id': session_id,
                'video_id': video_id,
                'timestamp': datetime.now().isoformat(),
                'metrics': {
                    'processing_progress': np.random.uniform(0, 100),
                    'confidence_score': np.random.uniform(0.7, 0.95),
                    'estimated_optimal_duration': 300 + np.random.uniform(-50, 50),
                    'engagement_prediction': np.random.uniform(0.6, 0.9)
                },
                'ab_test_updates': {
                    'variant_performances': {
                        'variant_1': np.random.uniform(0.7, 0.85),
                        'variant_2': np.random.uniform(0.75, 0.9),
                        'variant_3': np.random.uniform(0.65, 0.8)
                    }
                }
            }
            
            self.socketio.emit(
                'duration_update',
                update,
                namespace='/duration',
                room=session_id
            )
            
            time.sleep(2)  # Update every 2 seconds
            
    def _get_dashboard_template(self) -> str:
        """Get dashboard HTML template."""
        
        template = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Duration Analytics Dashboard - Auriel AI</title>
            <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
            <style>
                :root {
                    --bg-primary: #0a0a0a;
                    --card-bg: #1a1a1a;
                    --surface-bg: #2a2a2a;
                    --text-primary: #ffffff;
                    --text-secondary: #aaaaaa;
                    --primary-color: #00d4ff;
                    --success-color: #4caf50;
                    --warning-color: #ff9800;
                    --error-color: #f44336;
                    --border-color: #333333;
                }
                
                * {
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }
                
                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: var(--bg-primary);
                    color: var(--text-primary);
                    line-height: 1.6;
                }
                
                .dashboard-container {
                    max-width: 1400px;
                    margin: 0 auto;
                    padding: 20px;
                }
                
                .dashboard-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 30px;
                    padding: 20px;
                    background: var(--card-bg);
                    border-radius: 12px;
                }
                
                .dashboard-title {
                    font-size: 28px;
                    font-weight: 700;
                    background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%);
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                }
                
                .connection-status {
                    display: flex;
                    align-items: center;
                    gap: 10px;
                }
                
                .status-indicator {
                    width: 12px;
                    height: 12px;
                    border-radius: 50%;
                    background: var(--error-color);
                }
                
                .status-indicator.connected {
                    background: var(--success-color);
                }
                
                .dashboard-grid {
                    display: grid;
                    grid-template-columns: 1fr 1fr;
                    gap: 20px;
                    margin-bottom: 30px;
                }
                
                .full-width {
                    grid-column: 1 / -1;
                }
                
                .metric-cards {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                    gap: 15px;
                    margin-bottom: 30px;
                }
                
                .metric-card {
                    background: var(--card-bg);
                    border-radius: 12px;
                    padding: 20px;
                    text-align: center;
                }
                
                .metric-label {
                    font-size: 14px;
                    color: var(--text-secondary);
                    margin-bottom: 8px;
                }
                
                .metric-value {
                    font-size: 32px;
                    font-weight: 700;
                    color: var(--primary-color);
                }
                
                .metric-unit {
                    font-size: 16px;
                    color: var(--text-secondary);
                    font-weight: 400;
                }
                
                .video-selector {
                    background: var(--card-bg);
                    border-radius: 12px;
                    padding: 20px;
                    margin-bottom: 30px;
                }
                
                .selector-input {
                    width: 100%;
                    padding: 12px 16px;
                    background: var(--surface-bg);
                    border: 2px solid var(--border-color);
                    border-radius: 8px;
                    color: var(--text-primary);
                    font-size: 16px;
                    margin-bottom: 15px;
                }
                
                .selector-input:focus {
                    outline: none;
                    border-color: var(--primary-color);
                }
                
                .analyze-btn {
                    padding: 12px 24px;
                    background: var(--primary-color);
                    color: #000;
                    border: none;
                    border-radius: 8px;
                    font-size: 16px;
                    font-weight: 600;
                    cursor: pointer;
                    transition: all 0.3s ease;
                }
                
                .analyze-btn:hover {
                    transform: translateY(-2px);
                    box-shadow: 0 4px 12px rgba(0, 212, 255, 0.3);
                }
                
                #durationTimeline,
                #engagementCurve,
                #abTestVariants,
                #durationInsights {
                    min-height: 300px;
                }
                
                .loading {
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    height: 300px;
                    color: var(--text-secondary);
                }
                
                @media (max-width: 768px) {
                    .dashboard-grid {
                        grid-template-columns: 1fr;
                    }
                    
                    .dashboard-header {
                        flex-direction: column;
                        gap: 20px;
                        text-align: center;
                    }
                    
                    .metric-cards {
                        grid-template-columns: 1fr;
                    }
                }
            </style>
        </head>
        <body>
            <div class="dashboard-container">
                <div class="dashboard-header">
                    <h1 class="dashboard-title">Duration Analytics Dashboard</h1>
                    <div class="connection-status">
                        <div class="status-indicator" id="connectionIndicator"></div>
                        <span id="connectionText">Connecting...</span>
                    </div>
                </div>
                
                <div class="video-selector">
                    <input type="text" 
                           class="selector-input" 
                           id="videoIdInput" 
                           placeholder="Enter video ID or select from processing queue">
                    <button class="analyze-btn" onclick="analyzeVideo()">
                        Analyze Duration
                    </button>
                </div>
                
                <div class="metric-cards" id="metricsContainer">
                    <div class="metric-card">
                        <div class="metric-label">Current Duration</div>
                        <div class="metric-value">
                            <span id="currentDuration">--</span>
                            <span class="metric-unit">s</span>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-label">Optimal Duration</div>
                        <div class="metric-value">
                            <span id="optimalDuration">--</span>
                            <span class="metric-unit">s</span>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-label">Confidence</div>
                        <div class="metric-value">
                            <span id="confidenceScore">--</span>
                            <span class="metric-unit">%</span>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-label">Engagement Pred.</div>
                        <div class="metric-value">
                            <span id="engagementPred">--</span>
                            <span class="metric-unit">%</span>
                        </div>
                    </div>
                </div>
                
                <div class="dashboard-grid">
                    <div class="full-width" id="durationTimeline">
                        <div class="loading">Select a video to see duration timeline</div>
                    </div>
                    
                    <div id="engagementCurve">
                        <div class="loading">Select a video to see engagement curve</div>
                    </div>
                    
                    <div id="abTestVariants">
                        <div class="loading">Select a video to see A/B test variants</div>
                    </div>
                    
                    <div class="full-width" id="durationInsights">
                        <div class="loading">Select a video to see insights</div>
                    </div>
                </div>
            </div>
            
            <script>
                // Initialize WebSocket connection
                const socket = io('/duration');
                let currentVideoId = null;
                let currentSessionId = null;
                let isMobile = window.innerWidth <= 768;
                
                // Connection handling
                socket.on('connect', () => {
                    console.log('Connected to duration analytics');
                    document.getElementById('connectionIndicator').classList.add('connected');
                    document.getElementById('connectionText').textContent = 'Connected';
                });
                
                socket.on('disconnect', () => {
                    console.log('Disconnected from duration analytics');
                    document.getElementById('connectionIndicator').classList.remove('connected');
                    document.getElementById('connectionText').textContent = 'Disconnected';
                });
                
                // Real-time updates
                socket.on('duration_update', (data) => {
                    if (data.video_id === currentVideoId) {
                        updateMetrics(data.metrics);
                        updateABTestResults(data.ab_test_updates);
                    }
                });
                
                // Analyze video
                async function analyzeVideo() {
                    const videoId = document.getElementById('videoIdInput').value;
                    if (!videoId) {
                        alert('Please enter a video ID');
                        return;
                    }
                    
                    currentVideoId = videoId;
                    currentSessionId = 'session_' + Date.now();
                    
                    // Start monitoring
                    socket.emit('start_monitoring', {
                        video_id: videoId,
                        session_id: currentSessionId
                    });
                    
                    // Fetch analysis
                    try {
                        const response = await fetch(`/duration/api/analysis/${videoId}`);
                        const analysis = await response.json();
                        
                        displayAnalysis(analysis);
                    } catch (error) {
                        console.error('Failed to fetch analysis:', error);
                    }
                }
                
                // Display analysis results
                function displayAnalysis(analysis) {
                    // Update metrics
                    document.getElementById('currentDuration').textContent = 
                        Math.round(analysis.current_duration);
                    document.getElementById('optimalDuration').textContent = 
                        Math.round(analysis.optimal_duration);
                    document.getElementById('confidenceScore').textContent = 
                        Math.round(analysis.confidence_score * 100);
                    document.getElementById('engagementPred').textContent = 
                        Math.round(analysis.engagement_curve.reduce((a, b) => a + b) / 
                        analysis.engagement_curve.length * 100);
                    
                    // Timeline component
                    document.getElementById('durationTimeline').innerHTML = 
                        `{{ components.duration_timeline_component(
                            analysis.current_duration,
                            analysis.optimal_duration,
                            analysis.story_endpoints,
                            analysis.platform_recommendations,
                            isMobile
                        ) | safe }}`;
                    
                    // Engagement curve
                    document.getElementById('engagementCurve').innerHTML = 
                        `{{ components.engagement_curve_chart(
                            analysis.engagement_curve,
                            analysis.optimal_duration,
                            isMobile
                        ) | safe }}`;
                    
                    // Insights panel
                    document.getElementById('durationInsights').innerHTML = 
                        `{{ components.duration_insights_panel(
                            analysis.insights,
                            analysis.optimization_path,
                            analysis.confidence_score,
                            isMobile
                        ) | safe }}`;
                    
                    // Load A/B test if available
                    loadABTest(analysis.video_id);
                }
                
                // Load A/B test data
                async function loadABTest(videoId) {
                    try {
                        const response = await fetch(`/duration/api/ab-test/test_${videoId}`);
                        const testData = await response.json();
                        
                        document.getElementById('abTestVariants').innerHTML = 
                            `{{ components.ab_test_variants_card(
                                testData.variants,
                                testData.current_results,
                                isMobile
                            ) | safe }}`;
                    } catch (error) {
                        console.log('No A/B test found for video');
                    }
                }
                
                // Update metrics in real-time
                function updateMetrics(metrics) {
                    if (metrics.confidence_score) {
                        document.getElementById('confidenceScore').textContent = 
                            Math.round(metrics.confidence_score * 100);
                    }
                    if (metrics.engagement_prediction) {
                        document.getElementById('engagementPred').textContent = 
                            Math.round(metrics.engagement_prediction * 100);
                    }
                }
                
                // Update A/B test results
                function updateABTestResults(updates) {
                    if (updates && updates.variant_performances) {
                        // Update variant performance displays
                        Object.entries(updates.variant_performances).forEach(([variantId, perf]) => {
                            const metricElements = document.querySelectorAll(
                                `[data-variant-id="${variantId}"] .metric-value`
                            );
                            // Update performance metrics
                        });
                    }
                }
                
                // Event listeners
                window.addEventListener('exportDurationVariant', (event) => {
                    const { variantId, duration } = event.detail;
                    socket.emit('apply_duration', {
                        video_id: currentVideoId,
                        duration: parseFloat(duration)
                    });
                });
                
                window.addEventListener('applyDurationOptimization', () => {
                    // Apply the optimal duration
                    const optimalDuration = document.getElementById('optimalDuration').textContent;
                    socket.emit('apply_duration', {
                        video_id: currentVideoId,
                        duration: parseFloat(optimalDuration)
                    });
                });
                
                window.addEventListener('exportDurationReport', async () => {
                    try {
                        const response = await fetch(`/duration/api/export/${currentVideoId}`);
                        const report = await response.json();
                        
                        // Download report
                        const blob = new Blob([JSON.stringify(report, null, 2)], 
                            { type: 'application/json' });
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url;
                        a.download = `duration_report_${currentVideoId}_${Date.now()}.json`;
                        a.click();
                        URL.revokeObjectURL(url);
                    } catch (error) {
                        console.error('Failed to export report:', error);
                    }
                });
                
                // Handle resize
                window.addEventListener('resize', () => {
                    const wasM   obile = isMobile;
                    isMobile = window.innerWidth <= 768;
                    
                    if (wasM   obile !== isMobile && currentVideoId) {
                        analyzeVideo(); // Refresh with new layout
                    }
                });
                
                // Clean up on unload
                window.addEventListener('beforeunload', () => {
                    if (currentSessionId) {
                        socket.emit('stop_monitoring', {
                            session_id: currentSessionId
                        });
                    }
                });
            </script>
        </body>
        </html>
        """
        
        # Process template with components
        template = template.replace(
            '{{ components.duration_timeline_component(',
            'DurationUIComponents.duration_timeline_component('
        )
        template = template.replace(
            '{{ components.engagement_curve_chart(',
            'DurationUIComponents.engagement_curve_chart('
        )
        template = template.replace(
            '{{ components.duration_insights_panel(',
            'DurationUIComponents.duration_insights_panel('
        )
        template = template.replace(
            '{{ components.ab_test_variants_card(',
            'DurationUIComponents.ab_test_variants_card('
        )
        template = template.replace(' | safe }}', ')')
        
        return template
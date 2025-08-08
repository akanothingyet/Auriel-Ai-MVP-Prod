"""
Clip Performance Analytics Dashboard

Unified cross-platform web-based dashboard for comprehensive clip performance analytics.
Consolidates all analytics components into a single interface.
"""

import logging
import os
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_cors import CORS
import threading
from pathlib import Path

# Import analytics components
try:
    from ..agents.ai_ml.clip_performance_analytics.clip_performance_analytics_engine import (
        ClipPerformanceAnalyticsEngine, PerformanceAnalyticsConfig
    )
    from ..agents.ai_ml.clip_performance_analytics.analytics_dashboard import AnalyticsDashboard
except ImportError:
    # Fallback for testing
    ClipPerformanceAnalyticsEngine = None
    AnalyticsDashboard = None

class ClipPerformanceAnalyticsDashboard:
    """
    Unified cross-platform analytics dashboard
    
    Features:
    - Real-time performance monitoring
    - Cross-platform compatibility (Linux, Windows, macOS, mobile)
    - Comprehensive analytics visualization
    - A/B testing results
    - Platform comparison tools
    - Export capabilities
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.logger = logging.getLogger(__name__)
        self.config = config or {}
        
        # Initialize Flask app
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = self.config.get('secret_key', 'clip-analytics-secret')
        
        # Enable CORS for cross-platform access
        CORS(self.app, origins=['*'])
        
        # Initialize SocketIO for real-time updates
        self.socketio = SocketIO(self.app, cors_allowed_origins="*", async_mode='threading')
        
        # Initialize analytics engine
        if ClipPerformanceAnalyticsEngine:
            analytics_config = PerformanceAnalyticsConfig(
                enable_real_time_tracking=True,
                platforms=['tiktok', 'instagram', 'youtube', 'twitter']
            )
            self.analytics_engine = ClipPerformanceAnalyticsEngine(analytics_config)
        else:
            self.analytics_engine = None
            self.logger.warning("Analytics engine not available - using demo data")
        
        # Initialize dashboard
        self.dashboard = AnalyticsDashboard() if AnalyticsDashboard else None
        
        # Active connections
        self.active_connections = set()
        
        # Demo data for testing
        self.demo_data = self._generate_demo_data()
        
        # Setup routes
        self._setup_routes()
        self._setup_socketio_events()
        
        # Start background tasks
        self._start_background_tasks()
        
        self.logger.info("ClipPerformanceAnalyticsDashboard initialized")
    
    def _generate_demo_data(self) -> Dict[str, Any]:
        """Generate demo data for testing"""
        return {
            'summary': {
                'total_clips': 150,
                'avg_viral_score': 0.72,
                'avg_processing_time': 12.5,
                'platform_performance': {
                    'tiktok': {'mean_score': 0.78, 'clips_analyzed': 45},
                    'instagram': {'mean_score': 0.71, 'clips_analyzed': 38},
                    'youtube': {'mean_score': 0.69, 'clips_analyzed': 42},
                    'twitter': {'mean_score': 0.74, 'clips_analyzed': 25}
                }
            },
            'trends': {
                'viral_score_trend': {'direction': 'improving', 'slope': 0.05},
                'processing_time_trend': {'direction': 'faster', 'slope': -0.8}
            },
            'recent_clips': [
                {
                    'id': 'clip_001',
                    'viral_score': 0.85,
                    'platform_scores': {'tiktok': 0.9, 'instagram': 0.8, 'youtube': 0.7, 'twitter': 0.85},
                    'timestamp': datetime.now().isoformat()
                },
                {
                    'id': 'clip_002',
                    'viral_score': 0.72,
                    'platform_scores': {'tiktok': 0.75, 'instagram': 0.7, 'youtube': 0.8, 'twitter': 0.65},
                    'timestamp': (datetime.now() - timedelta(hours=2)).isoformat()
                }
            ]
        }
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def index():
            """Main dashboard page"""
            return render_template('clip_performance_analytics_dashboard.html')
        
        @self.app.route('/api/analytics/summary')
        def get_analytics_summary():
            """Get analytics summary"""
            try:
                if self.analytics_engine:
                    summary = self.analytics_engine.get_analytics_summary()
                else:
                    summary = self.demo_data['summary']
                
                return jsonify({
                    'success': True,
                    'data': summary,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Failed to get analytics summary: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/analytics/trends')
        def get_performance_trends():
            """Get performance trends"""
            try:
                time_window = request.args.get('time_window', 24, type=int)
                
                if self.analytics_engine:
                    trends = self.analytics_engine.get_performance_trends(time_window)
                else:
                    trends = self.demo_data['trends']
                
                return jsonify({
                    'success': True,
                    'data': trends,
                    'time_window': time_window,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Failed to get performance trends: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/analytics/clips')
        def get_recent_clips():
            """Get recent clips performance"""
            try:
                limit = request.args.get('limit', 20, type=int)
                
                if self.analytics_engine:
                    # Get recent clips from analytics engine
                    clips = list(self.analytics_engine._analytics_history)[-limit:]
                    clip_data = [
                        {
                            'id': clip.clip_id,
                            'viral_score': clip.viral_score,
                            'platform_scores': clip.platform_metrics,
                            'timestamp': clip.timestamp.isoformat(),
                            'confidence': clip.confidence_score
                        }
                        for clip in clips
                    ]
                else:
                    clip_data = self.demo_data['recent_clips']
                
                return jsonify({
                    'success': True,
                    'data': clip_data,
                    'count': len(clip_data),
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Failed to get recent clips: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/analytics/clip/<clip_id>')
        def get_clip_details(clip_id):
            """Get detailed analytics for a specific clip"""
            try:
                if self.analytics_engine:
                    clip_data = self.analytics_engine.get_clip_performance(clip_id)
                    if clip_data:
                        result = {
                            'id': clip_data.clip_id,
                            'viral_score': clip_data.viral_score,
                            'pattern_correlation': clip_data.pattern_correlation,
                            'platform_metrics': clip_data.platform_metrics,
                            'engagement_prediction': clip_data.engagement_prediction,
                            'quality_measurements': clip_data.quality_measurements,
                            'improvement_suggestions': clip_data.improvement_suggestions,
                            'confidence_score': clip_data.confidence_score,
                            'timestamp': clip_data.timestamp.isoformat()
                        }
                    else:
                        result = None
                else:
                    # Demo data
                    result = {
                        'id': clip_id,
                        'viral_score': 0.75,
                        'platform_metrics': {'tiktok': 0.8, 'instagram': 0.7, 'youtube': 0.75, 'twitter': 0.72},
                        'improvement_suggestions': ['Enhance hook strength', 'Optimize for TikTok platform'],
                        'timestamp': datetime.now().isoformat()
                    }
                
                return jsonify({
                    'success': True,
                    'data': result,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Failed to get clip details: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/analytics/platform/<platform>')
        def get_platform_performance(platform):
            """Get platform-specific performance metrics"""
            try:
                time_window = request.args.get('time_window', 24, type=int)
                
                if self.analytics_engine:
                    # Get platform performance from analytics engine
                    platform_data = self.analytics_engine.get_performance_trends(time_window)
                    # Extract platform-specific data
                    result = platform_data.get('platform_trends', {}).get(platform, {})
                else:
                    # Demo data
                    result = {
                        'mean': 0.75,
                        'trend': 'up',
                        'clips_analyzed': 25,
                        'top_quartile': 0.9,
                        'bottom_quartile': 0.6
                    }
                
                return jsonify({
                    'success': True,
                    'data': result,
                    'platform': platform,
                    'time_window': time_window,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Failed to get platform performance: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/analytics/compare')
        def compare_clips():
            """Compare multiple clips"""
            try:
                clip_ids = request.args.getlist('clip_ids')
                
                if not clip_ids:
                    return jsonify({
                        'success': False,
                        'error': 'No clip IDs provided'
                    }), 400
                
                if self.analytics_engine:
                    comparison = self.analytics_engine.get_comparative_analysis(clip_ids)
                else:
                    # Demo comparison data
                    comparison = {
                        'total_clips': len(clip_ids),
                        'viral_score_stats': {
                            'mean': 0.72,
                            'std': 0.15,
                            'min': 0.45,
                            'max': 0.91
                        },
                        'best_performer': {
                            'clip_id': clip_ids[0],
                            'viral_score': 0.91
                        },
                        'improvement_opportunities': [
                            'Focus on hook strength improvement',
                            'Optimize for platform-specific requirements'
                        ]
                    }
                
                return jsonify({
                    'success': True,
                    'data': comparison,
                    'clip_ids': clip_ids,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Failed to compare clips: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/analytics/export')
        def export_analytics():
            """Export analytics data"""
            try:
                format_type = request.args.get('format', 'json')
                time_window = request.args.get('time_window', 24, type=int)
                
                if self.analytics_engine:
                    export_data = self.analytics_engine.export_analytics_data(format_type)
                else:
                    # Demo export data
                    export_data = json.dumps({
                        'export_timestamp': datetime.now().isoformat(),
                        'time_window_hours': time_window,
                        'summary': self.demo_data['summary'],
                        'trends': self.demo_data['trends']
                    }, indent=2)
                
                return jsonify({
                    'success': True,
                    'data': export_data,
                    'format': format_type,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Failed to export analytics: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/analytics/dashboard')
        def get_dashboard_data():
            """Get comprehensive dashboard data"""
            try:
                if self.analytics_engine and self.dashboard:
                    dashboard_data = self.dashboard.generate_dashboard_data(self.analytics_engine)
                else:
                    # Demo dashboard data
                    dashboard_data = {
                        'timestamp': datetime.now().isoformat(),
                        'summary': self.demo_data['summary'],
                        'trends': self.demo_data['trends'],
                        'charts': {
                            'viral_score_distribution': {
                                'type': 'pie',
                                'data': {
                                    'labels': ['Excellent', 'Good', 'Moderate', 'Poor'],
                                    'values': [45, 62, 28, 15]
                                }
                            },
                            'platform_performance': {
                                'type': 'bar',
                                'data': {
                                    'labels': ['TikTok', 'Instagram', 'YouTube', 'Twitter'],
                                    'values': [0.78, 0.71, 0.69, 0.74]
                                }
                            }
                        }
                    }
                
                return jsonify({
                    'success': True,
                    'data': dashboard_data,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                self.logger.error(f"Failed to get dashboard data: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/health')
        def health_check():
            """Health check endpoint"""
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'analytics_engine_available': self.analytics_engine is not None,
                'active_connections': len(self.active_connections)
            })
    
    def _setup_socketio_events(self):
        """Setup SocketIO events for real-time updates"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection"""
            self.active_connections.add(request.sid)
            self.logger.info(f"Client connected: {request.sid}")
            
            # Send initial data
            emit('analytics_update', {
                'type': 'initial_data',
                'data': self.demo_data['summary'],
                'timestamp': datetime.now().isoformat()
            })
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection"""
            self.active_connections.discard(request.sid)
            self.logger.info(f"Client disconnected: {request.sid}")
        
        @self.socketio.on('subscribe_analytics')
        def handle_subscribe_analytics(data):
            """Handle analytics subscription"""
            room = data.get('room', 'analytics')
            join_room(room)
            self.logger.info(f"Client {request.sid} subscribed to {room}")
        
        @self.socketio.on('unsubscribe_analytics')
        def handle_unsubscribe_analytics(data):
            """Handle analytics unsubscription"""
            room = data.get('room', 'analytics')
            leave_room(room)
            self.logger.info(f"Client {request.sid} unsubscribed from {room}")
    
    def _start_background_tasks(self):
        """Start background tasks for real-time updates"""
        
        def send_real_time_updates():
            """Send real-time analytics updates"""
            while True:
                try:
                    if self.active_connections:
                        # Get latest analytics data
                        if self.analytics_engine:
                            summary = self.analytics_engine.get_analytics_summary()
                        else:
                            summary = self.demo_data['summary']
                        
                        # Emit update to all connected clients
                        self.socketio.emit('analytics_update', {
                            'type': 'real_time_update',
                            'data': summary,
                            'timestamp': datetime.now().isoformat()
                        }, room='analytics')
                    
                    time.sleep(30)  # Update every 30 seconds
                    
                except Exception as e:
                    self.logger.error(f"Error in real-time updates: {e}")
                    time.sleep(60)  # Wait 1 minute before retrying
        
        # Start real-time updates in background thread
        update_thread = threading.Thread(target=send_real_time_updates, daemon=True)
        update_thread.start()
    
    def run(self, host='0.0.0.0', port=5000, debug=False):
        """Run the dashboard server"""
        self.logger.info(f"Starting Clip Performance Analytics Dashboard on {host}:{port}")
        
        try:
            self.socketio.run(
                self.app,
                host=host,
                port=port,
                debug=debug,
                use_reloader=False  # Disable reloader to prevent duplicate background tasks
            )
        except Exception as e:
            self.logger.error(f"Failed to start dashboard: {e}")
            raise
    
    def analyze_clip(self, clip_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a clip and return performance data"""
        try:
            if self.analytics_engine:
                performance_data = self.analytics_engine.analyze_clip_performance(clip_data)
                
                # Emit real-time update
                if self.active_connections:
                    self.socketio.emit('new_clip_analysis', {
                        'type': 'new_clip',
                        'data': {
                            'clip_id': performance_data.clip_id,
                            'viral_score': performance_data.viral_score,
                            'platform_metrics': performance_data.platform_metrics,
                            'timestamp': performance_data.timestamp.isoformat()
                        }
                    }, room='analytics')
                
                return {
                    'success': True,
                    'clip_id': performance_data.clip_id,
                    'viral_score': performance_data.viral_score,
                    'analysis_complete': True
                }
            else:
                return {
                    'success': False,
                    'error': 'Analytics engine not available'
                }
        except Exception as e:
            self.logger.error(f"Failed to analyze clip: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_cross_platform_status(self) -> Dict[str, Any]:
        """Get cross-platform compatibility status"""
        return {
            'platforms_supported': ['Linux', 'Windows', 'macOS', 'Mobile'],
            'web_interface': True,
            'responsive_design': True,
            'offline_capability': False,
            'real_time_updates': True,
            'export_formats': ['json'],
            'api_available': True
        }

# Template for the dashboard HTML
DASHBOARD_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Clip Performance Analytics Dashboard</title>
    <script src="https://cdn.socket.io/4.0.0/socket.io.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Arial', sans-serif;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: white;
            min-height: 100vh;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            text-align: center;
            margin-bottom: 30px;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: rgba(255, 255, 255, 0.1);
            padding: 20px;
            border-radius: 10px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .stat-value {
            font-size: 2em;
            font-weight: bold;
            color: #4CAF50;
        }
        
        .chart-container {
            background: rgba(255, 255, 255, 0.1);
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            backdrop-filter: blur(10px);
        }
        
        .clips-table {
            width: 100%;
            border-collapse: collapse;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            overflow: hidden;
        }
        
        .clips-table th, .clips-table td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .clips-table th {
            background: rgba(255, 255, 255, 0.2);
            font-weight: bold;
        }
        
        .viral-score {
            padding: 4px 8px;
            border-radius: 4px;
            font-weight: bold;
        }
        
        .viral-excellent { background: #4CAF50; }
        .viral-good { background: #2196F3; }
        .viral-moderate { background: #FF9800; }
        .viral-poor { background: #F44336; }
        
        .status-indicator {
            display: inline-block;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-right: 5px;
        }
        
        .status-online { background: #4CAF50; }
        .status-updating { background: #FF9800; }
        
        @media (max-width: 768px) {
            .stats-grid {
                grid-template-columns: 1fr;
            }
            
            .clips-table {
                font-size: 0.9em;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎬 Clip Performance Analytics Dashboard</h1>
            <p>Real-time performance monitoring and insights</p>
            <p><span class="status-indicator status-online"></span> <span id="connectionStatus">Connected</span></p>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <h3>Total Clips</h3>
                <div class="stat-value" id="totalClips">-</div>
            </div>
            <div class="stat-card">
                <h3>Avg Viral Score</h3>
                <div class="stat-value" id="avgViralScore">-</div>
            </div>
            <div class="stat-card">
                <h3>Processing Time</h3>
                <div class="stat-value" id="avgProcessingTime">-</div>
            </div>
            <div class="stat-card">
                <h3>Best Platform</h3>
                <div class="stat-value" id="bestPlatform">-</div>
            </div>
        </div>
        
        <div class="chart-container">
            <h3>Platform Performance</h3>
            <canvas id="platformChart" width="400" height="200"></canvas>
        </div>
        
        <div class="chart-container">
            <h3>Viral Score Distribution</h3>
            <canvas id="viralChart" width="400" height="200"></canvas>
        </div>
        
        <div class="chart-container">
            <h3>Recent Clips</h3>
            <table class="clips-table">
                <thead>
                    <tr>
                        <th>Clip ID</th>
                        <th>Viral Score</th>
                        <th>Best Platform</th>
                        <th>Timestamp</th>
                    </tr>
                </thead>
                <tbody id="recentClips">
                    <tr>
                        <td colspan="4">Loading...</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>
    
    <script>
        // Initialize Socket.IO connection
        const socket = io();
        
        // Connection status
        socket.on('connect', () => {
            document.getElementById('connectionStatus').textContent = 'Connected';
            document.querySelector('.status-indicator').className = 'status-indicator status-online';
            socket.emit('subscribe_analytics', {room: 'analytics'});
        });
        
        socket.on('disconnect', () => {
            document.getElementById('connectionStatus').textContent = 'Disconnected';
            document.querySelector('.status-indicator').className = 'status-indicator status-offline';
        });
        
        // Analytics updates
        socket.on('analytics_update', (data) => {
            updateDashboard(data.data);
        });
        
        socket.on('new_clip_analysis', (data) => {
            addNewClipToTable(data.data);
        });
        
        // Initialize charts
        let platformChart, viralChart;
        
        function initCharts() {
            // Platform Performance Chart
            const platformCtx = document.getElementById('platformChart').getContext('2d');
            platformChart = new Chart(platformCtx, {
                type: 'bar',
                data: {
                    labels: ['TikTok', 'Instagram', 'YouTube', 'Twitter'],
                    datasets: [{
                        label: 'Performance Score',
                        data: [0, 0, 0, 0],
                        backgroundColor: ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0']
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            labels: {
                                color: 'white'
                            }
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 1,
                            ticks: {
                                color: 'white'
                            },
                            grid: {
                                color: 'rgba(255, 255, 255, 0.2)'
                            }
                        },
                        x: {
                            ticks: {
                                color: 'white'
                            },
                            grid: {
                                color: 'rgba(255, 255, 255, 0.2)'
                            }
                        }
                    }
                }
            });
            
            // Viral Score Distribution Chart
            const viralCtx = document.getElementById('viralChart').getContext('2d');
            viralChart = new Chart(viralCtx, {
                type: 'pie',
                data: {
                    labels: ['Excellent', 'Good', 'Moderate', 'Poor'],
                    datasets: [{
                        data: [0, 0, 0, 0],
                        backgroundColor: ['#4CAF50', '#2196F3', '#FF9800', '#F44336']
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            labels: {
                                color: 'white'
                            }
                        }
                    }
                }
            });
        }
        
        function updateDashboard(data) {
            // Update stats
            document.getElementById('totalClips').textContent = data.total_clips || 0;
            document.getElementById('avgViralScore').textContent = 
                data.avg_viral_score ? data.avg_viral_score.toFixed(2) : '-';
            document.getElementById('avgProcessingTime').textContent = 
                data.avg_processing_time ? data.avg_processing_time.toFixed(1) + 's' : '-';
            
            // Update best platform
            if (data.platform_performance) {
                const bestPlatform = Object.entries(data.platform_performance)
                    .sort(([,a], [,b]) => b.mean_score - a.mean_score)[0];
                document.getElementById('bestPlatform').textContent = 
                    bestPlatform ? bestPlatform[0] : '-';
                
                // Update platform chart
                const platformData = [];
                const platformLabels = [];
                Object.entries(data.platform_performance).forEach(([platform, metrics]) => {
                    platformLabels.push(platform);
                    platformData.push(metrics.mean_score);
                });
                
                if (platformChart) {
                    platformChart.data.labels = platformLabels;
                    platformChart.data.datasets[0].data = platformData;
                    platformChart.update();
                }
            }
        }
        
        function addNewClipToTable(clipData) {
            const tbody = document.getElementById('recentClips');
            
            // Create new row
            const row = document.createElement('tr');
            
            // Get viral score class
            let viralClass = 'viral-poor';
            if (clipData.viral_score >= 0.9) viralClass = 'viral-excellent';
            else if (clipData.viral_score >= 0.7) viralClass = 'viral-good';
            else if (clipData.viral_score >= 0.5) viralClass = 'viral-moderate';
            
            // Find best platform
            let bestPlatform = 'N/A';
            if (clipData.platform_metrics) {
                bestPlatform = Object.entries(clipData.platform_metrics)
                    .sort(([,a], [,b]) => b - a)[0][0];
            }
            
            row.innerHTML = `
                <td>${clipData.clip_id}</td>
                <td><span class="viral-score ${viralClass}">${clipData.viral_score.toFixed(2)}</span></td>
                <td>${bestPlatform}</td>
                <td>${new Date(clipData.timestamp).toLocaleString()}</td>
            `;
            
            // Add to top of table
            tbody.insertBefore(row, tbody.firstChild);
            
            // Keep only last 10 rows
            while (tbody.children.length > 10) {
                tbody.removeChild(tbody.lastChild);
            }
        }
        
        // Load initial data
        function loadInitialData() {
            fetch('/api/analytics/dashboard')
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        updateDashboard(data.data.summary);
                    }
                });
            
            // Load recent clips
            fetch('/api/analytics/clips')
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        const tbody = document.getElementById('recentClips');
                        tbody.innerHTML = '';
                        data.data.forEach(clip => {
                            addNewClipToTable(clip);
                        });
                    }
                });
        }
        
        // Initialize
        window.onload = function() {
            initCharts();
            loadInitialData();
        };
    </script>
</body>
</html>
'''

# Create templates directory and save template
def create_dashboard_template():
    """Create the dashboard template file"""
    templates_dir = Path(__file__).parent / 'templates'
    templates_dir.mkdir(exist_ok=True)
    
    template_path = templates_dir / 'clip_performance_analytics_dashboard.html'
    with open(template_path, 'w') as f:
        f.write(DASHBOARD_TEMPLATE)

# Create the template when module is imported
create_dashboard_template()

if __name__ == '__main__':
    # Run dashboard for testing
    dashboard = ClipPerformanceAnalyticsDashboard()
    dashboard.run(debug=True)
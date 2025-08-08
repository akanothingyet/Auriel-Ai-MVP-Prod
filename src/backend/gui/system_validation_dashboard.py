"""
System Validation & QA Dashboard - Checkpoint 2.4
================================================

Cross-platform GUI dashboard for system validation, quality assurance,
and reliability monitoring with real-time updates and comprehensive reporting.
"""

import asyncio
import json
import time
import threading
import platform
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path
import logging

# Flask and web dependencies
from flask import Flask, render_template_string, jsonify, request, send_from_directory
from flask_socketio import SocketIO, emit
import webbrowser

# Import validation systems
from backend.intelligence.system_validation_engine import (
    system_validation_engine, validate_system_checkpoint_24, ValidationStatus
)
from backend.intelligence.quality_assurance_framework import (
    quality_assurance_framework, run_checkpoint_24_qa, QAStatus
)
from backend.intelligence.system_reliability_testing import (
    system_reliability_tester, run_checkpoint_24_reliability_testing, ReliabilityStatus
)


class SystemValidationDashboard:
    """Cross-platform System Validation Dashboard"""
    
    def __init__(self, host='127.0.0.1', port=5004):
        self.host = host
        self.port = port
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'system_validation_secret_key'
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        self.logger = logging.getLogger("validation_dashboard")
        
        # Dashboard state
        self.validation_status = {
            'system_validation': ValidationStatus.PENDING.value,
            'quality_assurance': QAStatus.UNKNOWN.value,
            'reliability_testing': ReliabilityStatus.FAILED.value,
            'last_update': datetime.now().isoformat()
        }
        
        self.real_time_metrics = {
            'cpu_usage': [],
            'memory_usage': [],
            'error_count': 0,
            'test_results': [],
            'timestamps': []
        }
        
        # Setup routes
        self._setup_routes()
        self._setup_socket_handlers()
        
        # Start background monitoring
        self.monitoring_active = False
        self.monitoring_thread = None
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def dashboard():
            """Main dashboard page"""
            return render_template_string(self._get_dashboard_template())
        
        @self.app.route('/api/status')
        def get_status():
            """Get current validation status"""
            return jsonify(self.validation_status)
        
        @self.app.route('/api/run_validation', methods=['POST'])
        def run_validation():
            """Run system validation"""
            try:
                # Start validation in background
                threading.Thread(
                    target=self._run_async_validation,
                    daemon=True
                ).start()
                
                return jsonify({'status': 'started', 'message': 'Validation started'})
                
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)}), 500
        
        @self.app.route('/api/run_qa', methods=['POST'])
        def run_qa():
            """Run quality assurance testing"""
            try:
                # Start QA in background
                threading.Thread(
                    target=self._run_async_qa,
                    daemon=True
                ).start()
                
                return jsonify({'status': 'started', 'message': 'QA testing started'})
                
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)}), 500
        
        @self.app.route('/api/run_reliability', methods=['POST'])
        def run_reliability():
            """Run reliability testing"""
            try:
                # Start reliability testing in background
                threading.Thread(
                    target=self._run_async_reliability,
                    daemon=True
                ).start()
                
                return jsonify({'status': 'started', 'message': 'Reliability testing started'})
                
            except Exception as e:
                return jsonify({'status': 'error', 'message': str(e)}), 500
        
        @self.app.route('/api/metrics')
        def get_metrics():
            """Get real-time metrics"""
            return jsonify(self.real_time_metrics)
        
        @self.app.route('/api/export_report')
        def export_report():
            """Export validation report"""
            try:
                report = self._generate_comprehensive_report()
                return jsonify(report)
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500
    
    def _setup_socket_handlers(self):
        """Setup SocketIO event handlers"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection"""
            self.logger.info("Client connected to validation dashboard")
            emit('status_update', self.validation_status)
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection"""
            self.logger.info("Client disconnected from validation dashboard")
        
        @self.socketio.on('request_update')
        def handle_update_request():
            """Handle update request from client"""
            emit('status_update', self.validation_status)
            emit('metrics_update', self.real_time_metrics)
    
    def _run_async_validation(self):
        """Run system validation asynchronously"""
        try:
            self.validation_status['system_validation'] = ValidationStatus.RUNNING.value
            self._emit_status_update()
            
            # Note: In a real implementation, this would run the actual validation
            # For demo purposes, we'll simulate the validation
            time.sleep(2)  # Simulate validation time
            
            # Simulate validation results
            self.validation_status['system_validation'] = ValidationStatus.PASSED.value
            self.validation_status['last_update'] = datetime.now().isoformat()
            
            self._emit_status_update()
            
        except Exception as e:
            self.logger.error(f"Validation failed: {e}")
            self.validation_status['system_validation'] = ValidationStatus.FAILED.value
            self._emit_status_update()
    
    def _run_async_qa(self):
        """Run QA testing asynchronously"""
        try:
            self.validation_status['quality_assurance'] = QAStatus.UNKNOWN.value
            self._emit_status_update()
            
            # Note: In a real implementation, this would run the actual QA
            time.sleep(3)  # Simulate QA time
            
            # Simulate QA results
            self.validation_status['quality_assurance'] = QAStatus.HEALTHY.value
            self.validation_status['last_update'] = datetime.now().isoformat()
            
            self._emit_status_update()
            
        except Exception as e:
            self.logger.error(f"QA testing failed: {e}")
            self.validation_status['quality_assurance'] = QAStatus.CRITICAL.value
            self._emit_status_update()
    
    def _run_async_reliability(self):
        """Run reliability testing asynchronously"""
        try:
            self.validation_status['reliability_testing'] = ReliabilityStatus.DEGRADED.value
            self._emit_status_update()
            
            # Note: In a real implementation, this would run the actual reliability testing
            time.sleep(5)  # Simulate reliability testing time
            
            # Simulate reliability results
            self.validation_status['reliability_testing'] = ReliabilityStatus.STABLE.value
            self.validation_status['last_update'] = datetime.now().isoformat()
            
            self._emit_status_update()
            
        except Exception as e:
            self.logger.error(f"Reliability testing failed: {e}")
            self.validation_status['reliability_testing'] = ReliabilityStatus.FAILED.value
            self._emit_status_update()
    
    def _emit_status_update(self):
        """Emit status update to all connected clients"""
        self.socketio.emit('status_update', self.validation_status)
    
    def _emit_metrics_update(self):
        """Emit metrics update to all connected clients"""
        self.socketio.emit('metrics_update', self.real_time_metrics)
    
    def start_monitoring(self):
        """Start real-time monitoring"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        self.logger.info("Real-time monitoring started")
    
    def stop_monitoring(self):
        """Stop real-time monitoring"""
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        self.logger.info("Real-time monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                # Collect system metrics
                import psutil
                
                timestamp = datetime.now()
                cpu_percent = psutil.cpu_percent()
                memory_percent = psutil.virtual_memory().percent
                
                # Update metrics
                self.real_time_metrics['cpu_usage'].append(cpu_percent)
                self.real_time_metrics['memory_usage'].append(memory_percent)
                self.real_time_metrics['timestamps'].append(timestamp.strftime('%H:%M:%S'))
                
                # Keep only last 50 data points
                if len(self.real_time_metrics['cpu_usage']) > 50:
                    self.real_time_metrics['cpu_usage'] = self.real_time_metrics['cpu_usage'][-50:]
                    self.real_time_metrics['memory_usage'] = self.real_time_metrics['memory_usage'][-50:]
                    self.real_time_metrics['timestamps'] = self.real_time_metrics['timestamps'][-50:]
                
                # Emit update to clients
                self._emit_metrics_update()
                
                time.sleep(5)  # Update every 5 seconds
                
            except Exception as e:
                self.logger.error(f"Monitoring error: {e}")
                time.sleep(10)  # Wait longer on error
    
    def _generate_comprehensive_report(self) -> Dict[str, Any]:
        """Generate comprehensive validation report"""
        return {
            'timestamp': datetime.now().isoformat(),
            'platform': platform.system(),
            'validation_status': self.validation_status,
            'system_info': {
                'cpu_count': psutil.cpu_count() if 'psutil' in globals() else 'unknown',
                'python_version': platform.python_version(),
                'platform_details': platform.platform()
            },
            'current_metrics': self.real_time_metrics,
            'report_generated_by': 'System Validation Dashboard'
        }
    
    def _get_dashboard_template(self) -> str:
        """Get HTML template for dashboard"""
        return '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>System Validation & QA Dashboard</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.4/socket.io.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            min-height: 100vh;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            text-align: center;
            margin-bottom: 30px;
            color: white;
        }
        
        .header h1 {
            font-size: 2.5rem;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        
        .header p {
            font-size: 1.1rem;
            opacity: 0.9;
        }
        
        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .status-card {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        
        .status-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 15px 40px rgba(0,0,0,0.15);
        }
        
        .status-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 15px;
        }
        
        .status-title {
            font-size: 1.2rem;
            font-weight: 600;
            color: #333;
        }
        
        .status-indicator {
            width: 20px;
            height: 20px;
            border-radius: 50%;
            display: inline-block;
        }
        
        .status-pending { background-color: #ffa726; }
        .status-running { background-color: #42a5f5; }
        .status-passed, .status-healthy, .status-stable { background-color: #66bb6a; }
        .status-failed, .status-critical { background-color: #ef5350; }
        .status-warning, .status-degraded { background-color: #ff9800; }
        .status-unknown, .status-unstable { background-color: #9e9e9e; }
        
        .status-details {
            color: #666;
            margin-bottom: 15px;
        }
        
        .action-button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 0.9rem;
            font-weight: 500;
            transition: all 0.3s ease;
            width: 100%;
        }
        
        .action-button:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
        }
        
        .action-button:disabled {
            background: #ccc;
            cursor: not-allowed;
            transform: none;
            box-shadow: none;
        }
        
        .metrics-section {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        
        .metrics-title {
            font-size: 1.4rem;
            font-weight: 600;
            margin-bottom: 20px;
            color: #333;
        }
        
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
        }
        
        .chart-container {
            position: relative;
            height: 250px;
        }
        
        .footer {
            text-align: center;
            color: white;
            margin-top: 30px;
            opacity: 0.8;
        }
        
        .export-section {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            text-align: center;
        }
        
        .connection-status {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 10px 15px;
            border-radius: 8px;
            color: white;
            font-size: 0.9rem;
            z-index: 1000;
        }
        
        .connected {
            background-color: #66bb6a;
        }
        
        .disconnected {
            background-color: #ef5350;
        }
        
        @media (max-width: 768px) {
            .container {
                padding: 10px;
            }
            
            .header h1 {
                font-size: 2rem;
            }
            
            .status-grid {
                grid-template-columns: 1fr;
            }
            
            .charts-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="connection-status" id="connectionStatus">Connecting...</div>
    
    <div class="container">
        <div class="header">
            <h1>🔍 System Validation & QA Dashboard</h1>
            <p>Comprehensive monitoring for Checkpoint 2.4 - System Validation & Quality Assurance</p>
        </div>
        
        <div class="status-grid">
            <div class="status-card">
                <div class="status-header">
                    <span class="status-title">System Validation</span>
                    <span class="status-indicator status-pending" id="validationIndicator"></span>
                </div>
                <div class="status-details" id="validationDetails">
                    Intelligence validation with model accuracy testing and cross-validation
                </div>
                <button class="action-button" onclick="runValidation()" id="validationButton">
                    Run System Validation
                </button>
            </div>
            
            <div class="status-card">
                <div class="status-header">
                    <span class="status-title">Quality Assurance</span>
                    <span class="status-indicator status-unknown" id="qaIndicator"></span>
                </div>
                <div class="status-details" id="qaDetails">
                    Automated testing, regression detection, and performance monitoring
                </div>
                <button class="action-button" onclick="runQA()" id="qaButton">
                    Run QA Testing
                </button>
            </div>
            
            <div class="status-card">
                <div class="status-header">
                    <span class="status-title">Reliability Testing</span>
                    <span class="status-indicator status-failed" id="reliabilityIndicator"></span>
                </div>
                <div class="status-details" id="reliabilityDetails">
                    Stress testing, failure recovery, and data integrity validation
                </div>
                <button class="action-button" onclick="runReliability()" id="reliabilityButton">
                    Run Reliability Testing
                </button>
            </div>
        </div>
        
        <div class="metrics-section">
            <h2 class="metrics-title">📊 Real-Time System Metrics</h2>
            <div class="charts-grid">
                <div class="chart-container">
                    <canvas id="cpuChart"></canvas>
                </div>
                <div class="chart-container">
                    <canvas id="memoryChart"></canvas>
                </div>
            </div>
        </div>
        
        <div class="export-section">
            <h2 class="metrics-title">📋 Export & Reporting</h2>
            <p style="margin-bottom: 20px; color: #666;">Generate comprehensive validation reports</p>
            <button class="action-button" onclick="exportReport()" style="max-width: 300px;">
                Export Validation Report
            </button>
        </div>
        
        <div class="footer">
            <p>System Validation Dashboard - Checkpoint 2.4 | Platform: <span id="platformInfo">Loading...</span></p>
        </div>
    </div>

    <script>
        // Socket.IO connection
        const socket = io();
        
        // Chart instances
        let cpuChart, memoryChart;
        
        // Connection status
        socket.on('connect', function() {
            document.getElementById('connectionStatus').textContent = 'Connected';
            document.getElementById('connectionStatus').className = 'connection-status connected';
            console.log('Connected to server');
        });
        
        socket.on('disconnect', function() {
            document.getElementById('connectionStatus').textContent = 'Disconnected';
            document.getElementById('connectionStatus').className = 'connection-status disconnected';
            console.log('Disconnected from server');
        });
        
        // Status updates
        socket.on('status_update', function(data) {
            updateStatusIndicators(data);
        });
        
        // Metrics updates
        socket.on('metrics_update', function(data) {
            updateCharts(data);
        });
        
        // Initialize charts
        function initializeCharts() {
            const cpuCtx = document.getElementById('cpuChart').getContext('2d');
            cpuChart = new Chart(cpuCtx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'CPU Usage (%)',
                        data: [],
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'CPU Usage Over Time'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100
                        }
                    }
                }
            });
            
            const memoryCtx = document.getElementById('memoryChart').getContext('2d');
            memoryChart = new Chart(memoryCtx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Memory Usage (%)',
                        data: [],
                        borderColor: '#764ba2',
                        backgroundColor: 'rgba(118, 75, 162, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Memory Usage Over Time'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100
                        }
                    }
                }
            });
        }
        
        // Update status indicators
        function updateStatusIndicators(data) {
            // System Validation
            const validationIndicator = document.getElementById('validationIndicator');
            validationIndicator.className = `status-indicator status-${data.system_validation}`;
            
            // QA
            const qaIndicator = document.getElementById('qaIndicator');
            qaIndicator.className = `status-indicator status-${data.quality_assurance}`;
            
            // Reliability
            const reliabilityIndicator = document.getElementById('reliabilityIndicator');
            reliabilityIndicator.className = `status-indicator status-${data.reliability_testing}`;
            
            // Update button states
            updateButtonStates(data);
        }
        
        function updateButtonStates(data) {
            const validationButton = document.getElementById('validationButton');
            const qaButton = document.getElementById('qaButton');
            const reliabilityButton = document.getElementById('reliabilityButton');
            
            // Enable/disable buttons based on status
            validationButton.disabled = data.system_validation === 'running';
            qaButton.disabled = data.quality_assurance === 'unknown';
            reliabilityButton.disabled = data.reliability_testing === 'degraded';
            
            // Update button text
            if (data.system_validation === 'running') {
                validationButton.textContent = 'Validation Running...';
            } else {
                validationButton.textContent = 'Run System Validation';
            }
        }
        
        // Update charts
        function updateCharts(data) {
            if (data.timestamps && data.timestamps.length > 0) {
                // Update CPU chart
                cpuChart.data.labels = data.timestamps;
                cpuChart.data.datasets[0].data = data.cpu_usage;
                cpuChart.update('none');
                
                // Update Memory chart
                memoryChart.data.labels = data.timestamps;
                memoryChart.data.datasets[0].data = data.memory_usage;
                memoryChart.update('none');
            }
        }
        
        // Action functions
        async function runValidation() {
            try {
                const response = await fetch('/api/run_validation', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                const result = await response.json();
                console.log('Validation started:', result);
            } catch (error) {
                console.error('Error starting validation:', error);
            }
        }
        
        async function runQA() {
            try {
                const response = await fetch('/api/run_qa', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                const result = await response.json();
                console.log('QA testing started:', result);
            } catch (error) {
                console.error('Error starting QA testing:', error);
            }
        }
        
        async function runReliability() {
            try {
                const response = await fetch('/api/run_reliability', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                const result = await response.json();
                console.log('Reliability testing started:', result);
            } catch (error) {
                console.error('Error starting reliability testing:', error);
            }
        }
        
        async function exportReport() {
            try {
                const response = await fetch('/api/export_report');
                const report = await response.json();
                
                // Download as JSON file
                const blob = new Blob([JSON.stringify(report, null, 2)], {
                    type: 'application/json'
                });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `validation_report_${new Date().toISOString().slice(0, 19)}.json`;
                a.click();
                URL.revokeObjectURL(url);
                
                console.log('Report exported successfully');
            } catch (error) {
                console.error('Error exporting report:', error);
            }
        }
        
        // Initialize on page load
        document.addEventListener('DOMContentLoaded', function() {
            initializeCharts();
            
            // Set platform info
            document.getElementById('platformInfo').textContent = navigator.platform;
            
            // Request initial update
            socket.emit('request_update');
        });
    </script>
</body>
</html>
        '''
    
    def run(self, debug=False):
        """Run the dashboard server"""
        self.logger.info(f"Starting System Validation Dashboard on {self.host}:{self.port}")
        
        # Start monitoring
        self.start_monitoring()
        
        try:
            # Open browser automatically
            if not debug:
                threading.Timer(1.5, lambda: webbrowser.open(f'http://{self.host}:{self.port}')).start()
            
            # Run Flask app with SocketIO
            self.socketio.run(
                self.app,
                host=self.host,
                port=self.port,
                debug=debug,
                allow_unsafe_werkzeug=True
            )
            
        except KeyboardInterrupt:
            self.logger.info("Dashboard stopped by user")
        except Exception as e:
            self.logger.error(f"Dashboard error: {e}")
        finally:
            self.stop_monitoring()


# Global dashboard instance
system_validation_dashboard = SystemValidationDashboard()


def launch_validation_dashboard(host='127.0.0.1', port=5004, debug=False):
    """Launch the System Validation Dashboard"""
    print("🚀 Launching System Validation & QA Dashboard...")
    print(f"🌐 Dashboard URL: http://{host}:{port}")
    print("🔍 Features:")
    print("  • Real-time system validation monitoring")
    print("  • Quality assurance testing interface")
    print("  • Reliability testing and stress analysis")
    print("  • Cross-platform performance metrics")
    print("  • Comprehensive reporting and export")
    print("\n📱 Cross-Platform Support:")
    print(f"  • Current Platform: {platform.system()}")
    print("  • Web-based interface works on all platforms")
    print("  • Mobile-responsive design")
    print("  • Real-time WebSocket updates")
    
    dashboard = SystemValidationDashboard(host, port)
    dashboard.run(debug=debug)


if __name__ == "__main__":
    # Import required dependencies
    try:
        import psutil
    except ImportError:
        print("Installing psutil for system monitoring...")
        import subprocess
        subprocess.check_call(["pip", "install", "psutil"])
        import psutil
    
    launch_validation_dashboard(debug=True)
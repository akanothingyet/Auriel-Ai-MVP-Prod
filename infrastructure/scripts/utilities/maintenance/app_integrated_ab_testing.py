"""
Cross-Platform A/B Testing Management Interface
Advanced GUI for managing A/B tests with real-time monitoring and analytics
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import uuid

from flask import Flask, request, jsonify, render_template_string
from flask_socketio import SocketIO, emit
from werkzeug.serving import run_simple
import threading

# Import A/B testing components
from backend.intelligence.ab_testing_engine import ab_testing_engine, TestType, TestStatus
from backend.intelligence.ab_test_scheduler import automated_test_manager
from backend.intelligence.ab_security_manager import ab_security_manager
from backend.intelligence.ab_pipeline_integration import ab_pipeline_orchestrator
from backend.intelligence.ab_model_testing import model_comparator, feature_ablation_tester

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ABTestingGUI:
    """Main GUI class for A/B testing management"""
    
    def __init__(self, port=5006):
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'ab_testing_secret_key'
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        self.port = port
        self.running = False
        
        # Initialize components
        self.setup_routes()
        self.setup_websocket_events()
        
        # Start background services
        self.start_background_services()
    
    def setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def index():
            return render_template_string(self.get_main_template())
        
        @self.app.route('/api/tests', methods=['GET'])
        def get_tests():
            """Get all tests"""
            try:
                include_history = request.args.get('include_history', 'false').lower() == 'true'
                tests = ab_testing_engine.list_tests(include_history=include_history)
                return jsonify({"success": True, "tests": tests})
            except Exception as e:
                logger.error(f"Error getting tests: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/tests', methods=['POST'])
        def create_test():
            """Create a new test"""
            try:
                data = request.get_json()
                
                # Security validation
                security_context = self.get_security_context()
                validation = ab_security_manager.validate_request(
                    data, security_context['source_ip'], 
                    security_context['user_id'], 'test_creation'
                )
                
                if not validation['valid']:
                    return jsonify({"success": False, "error": "Security validation failed"})
                
                # Create test
                test_id = ab_testing_engine.create_test(
                    name=data['name'],
                    description=data.get('description', ''),
                    test_type=TestType(data['test_type']),
                    base_config=data.get('base_config', {}),
                    variant_count=data.get('variant_count', 2),
                    confidence_level=data.get('confidence_level', 0.95),
                    minimum_sample_size=data.get('minimum_sample_size', 100)
                )
                
                return jsonify({"success": True, "test_id": test_id})
            except Exception as e:
                logger.error(f"Error creating test: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/tests/<test_id>/start', methods=['POST'])
        def start_test(test_id):
            """Start a test"""
            try:
                success = ab_testing_engine.start_test(test_id)
                return jsonify({"success": success})
            except Exception as e:
                logger.error(f"Error starting test: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/tests/<test_id>/results', methods=['POST'])
        def add_test_result(test_id):
            """Add result to test"""
            try:
                data = request.get_json()
                
                # Security validation
                security_context = self.get_security_context()
                validation = ab_security_manager.validate_request(
                    data, security_context['source_ip'], 
                    security_context['user_id'], 'data_upload'
                )
                
                if not validation['valid']:
                    return jsonify({"success": False, "error": "Security validation failed"})
                
                success = ab_testing_engine.add_result(
                    test_id, data['variant_id'], data['result']
                )
                
                return jsonify({"success": success})
            except Exception as e:
                logger.error(f"Error adding result: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/tests/<test_id>/analyze', methods=['GET'])
        def analyze_test(test_id):
            """Analyze test results"""
            try:
                results = ab_testing_engine.analyze_test(test_id)
                return jsonify({"success": True, "results": results})
            except Exception as e:
                logger.error(f"Error analyzing test: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/tests/<test_id>/complete', methods=['POST'])
        def complete_test(test_id):
            """Complete a test"""
            try:
                success = ab_testing_engine.complete_test(test_id)
                return jsonify({"success": success})
            except Exception as e:
                logger.error(f"Error completing test: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/scheduled-tests', methods=['GET'])
        def get_scheduled_tests():
            """Get scheduled tests"""
            try:
                tests = automated_test_manager.scheduler.get_scheduled_tests()
                return jsonify({"success": True, "tests": tests})
            except Exception as e:
                logger.error(f"Error getting scheduled tests: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/scheduled-tests', methods=['POST'])
        def schedule_test():
            """Schedule a new test"""
            try:
                data = request.get_json()
                
                # Security validation
                security_context = self.get_security_context()
                validation = ab_security_manager.validate_request(
                    data, security_context['source_ip'], 
                    security_context['user_id'], 'test_creation'
                )
                
                if not validation['valid']:
                    return jsonify({"success": False, "error": "Security validation failed"})
                
                from backend.intelligence.ab_test_scheduler import ScheduleType
                
                schedule_id = automated_test_manager.scheduler.schedule_test(
                    test_config=data['test_config'],
                    schedule_type=ScheduleType(data['schedule_type']),
                    scheduled_time=datetime.fromisoformat(data['scheduled_time']) if data.get('scheduled_time') else None,
                    priority=data.get('priority', 5),
                    max_executions=data.get('max_executions', 1)
                )
                
                return jsonify({"success": True, "schedule_id": schedule_id})
            except Exception as e:
                logger.error(f"Error scheduling test: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/pipeline-tests', methods=['GET'])
        def get_pipeline_tests():
            """Get pipeline tests"""
            try:
                stage = request.args.get('stage')
                result = asyncio.run(ab_pipeline_orchestrator.list_pipeline_tests(stage))
                return jsonify(result)
            except Exception as e:
                logger.error(f"Error getting pipeline tests: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/pipeline-tests', methods=['POST'])
        def create_pipeline_test():
            """Create pipeline test"""
            try:
                data = request.get_json()
                
                # Security validation
                security_context = self.get_security_context()
                validation = ab_security_manager.validate_request(
                    data, security_context['source_ip'], 
                    security_context['user_id'], 'test_creation'
                )
                
                if not validation['valid']:
                    return jsonify({"success": False, "error": "Security validation failed"})
                
                result = asyncio.run(ab_pipeline_orchestrator.create_pipeline_test(
                    data, security_context
                ))
                return jsonify(result)
            except Exception as e:
                logger.error(f"Error creating pipeline test: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/security/status', methods=['GET'])
        def get_security_status():
            """Get security status"""
            try:
                status = ab_security_manager.get_security_status()
                return jsonify({"success": True, "status": status})
            except Exception as e:
                logger.error(f"Error getting security status: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/model-comparison', methods=['POST'])
        def run_model_comparison():
            """Run model comparison"""
            try:
                data = request.get_json()
                
                # Security validation
                security_context = self.get_security_context()
                validation = ab_security_manager.validate_request(
                    data, security_context['source_ip'], 
                    security_context['user_id'], 'analysis'
                )
                
                if not validation['valid']:
                    return jsonify({"success": False, "error": "Security validation failed"})
                
                # Mock model comparison for demo
                results = {
                    "comparison_id": f"comp_{int(datetime.now().timestamp())}",
                    "models": data.get('models', []),
                    "results": "Model comparison completed successfully"
                }
                
                return jsonify({"success": True, "results": results})
            except Exception as e:
                logger.error(f"Error running model comparison: {e}")
                return jsonify({"success": False, "error": str(e)})
        
        @self.app.route('/api/status', methods=['GET'])
        def get_system_status():
            """Get overall system status"""
            try:
                status = {
                    "ab_engine": {
                        "active_tests": len(ab_testing_engine.active_tests),
                        "completed_tests": len(ab_testing_engine.test_history)
                    },
                    "scheduler": automated_test_manager.get_automation_status(),
                    "security": ab_security_manager.get_security_status(),
                    "pipeline": ab_pipeline_orchestrator.get_orchestrator_status()
                }
                return jsonify({"success": True, "status": status})
            except Exception as e:
                logger.error(f"Error getting system status: {e}")
                return jsonify({"success": False, "error": str(e)})
    
    def setup_websocket_events(self):
        """Setup WebSocket events for real-time updates"""
        
        @self.socketio.on('connect')
        def handle_connect():
            logger.info(f"Client connected: {request.sid}")
            emit('connected', {'message': 'Connected to A/B Testing server'})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            logger.info(f"Client disconnected: {request.sid}")
        
        @self.socketio.on('subscribe_test_updates')
        def handle_subscribe(data):
            """Subscribe to test updates"""
            test_id = data.get('test_id')
            if test_id:
                logger.info(f"Client {request.sid} subscribed to test {test_id}")
                emit('subscribed', {'test_id': test_id})
        
        @self.socketio.on('get_live_status')
        def handle_live_status():
            """Get live status updates"""
            try:
                status = {
                    "timestamp": datetime.now().isoformat(),
                    "active_tests": len(ab_testing_engine.active_tests),
                    "scheduled_tests": len(automated_test_manager.scheduler.scheduled_tests),
                    "security_events": len(ab_security_manager.audit_logger.security_events)
                }
                emit('live_status', status)
            except Exception as e:
                logger.error(f"Error getting live status: {e}")
                emit('error', {'message': str(e)})
    
    def start_background_services(self):
        """Start background services"""
        try:
            # Initialize pipeline orchestrator
            ab_pipeline_orchestrator.initialize()
            
            # Start automated test manager
            automated_test_manager.start()
            
            # Start background status updates
            self.start_status_updates()
            
        except Exception as e:
            logger.error(f"Error starting background services: {e}")
    
    def start_status_updates(self):
        """Start background status updates"""
        def update_status():
            while self.running:
                try:
                    # Emit status updates every 5 seconds
                    status = {
                        "timestamp": datetime.now().isoformat(),
                        "active_tests": len(ab_testing_engine.active_tests),
                        "scheduled_tests": len(automated_test_manager.scheduler.scheduled_tests),
                        "security_events": len(ab_security_manager.audit_logger.security_events)
                    }
                    self.socketio.emit('status_update', status)
                    
                    # Sleep for 5 seconds
                    import time
                    time.sleep(5)
                except Exception as e:
                    logger.error(f"Error in status updates: {e}")
                    import time
                    time.sleep(10)
        
        # Start in background thread
        status_thread = threading.Thread(target=update_status)
        status_thread.daemon = True
        status_thread.start()
    
    def get_security_context(self) -> Dict[str, Any]:
        """Get security context for current request"""
        return {
            "source_ip": request.remote_addr or "127.0.0.1",
            "user_id": request.headers.get('X-User-ID'),
            "user_agent": request.headers.get('User-Agent', ''),
            "timestamp": datetime.now().isoformat()
        }
    
    def get_main_template(self) -> str:
        """Get the main HTML template"""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Auriel AI - A/B Testing Management</title>
    <script src="https://cdn.socket.io/4.0.0/socket.io.min.js"></script>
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
            background: rgba(255, 255, 255, 0.95);
            padding: 20px;
            border-radius: 15px;
            margin-bottom: 30px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            backdrop-filter: blur(10px);
        }
        
        .header h1 {
            color: #2c3e50;
            font-size: 2.5em;
            margin-bottom: 10px;
            text-align: center;
        }
        
        .header p {
            color: #7f8c8d;
            font-size: 1.2em;
            text-align: center;
        }
        
        .dashboard {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .card {
            background: rgba(255, 255, 255, 0.95);
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            backdrop-filter: blur(10px);
            transition: transform 0.3s ease;
        }
        
        .card:hover {
            transform: translateY(-5px);
        }
        
        .card h3 {
            color: #2c3e50;
            margin-bottom: 15px;
            font-size: 1.5em;
        }
        
        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .status-item {
            text-align: center;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 10px;
            border: 2px solid #e9ecef;
        }
        
        .status-value {
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
        }
        
        .status-label {
            font-size: 0.9em;
            color: #6c757d;
            margin-top: 5px;
        }
        
        .btn {
            background: linear-gradient(45deg, #667eea, #764ba2);
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 1em;
            transition: all 0.3s ease;
            margin: 5px;
        }
        
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        }
        
        .btn-secondary {
            background: linear-gradient(45deg, #95a5a6, #7f8c8d);
        }
        
        .btn-danger {
            background: linear-gradient(45deg, #e74c3c, #c0392b);
        }
        
        .btn-success {
            background: linear-gradient(45deg, #27ae60, #2ecc71);
        }
        
        .form-group {
            margin-bottom: 15px;
        }
        
        .form-group label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
            color: #2c3e50;
        }
        
        .form-control {
            width: 100%;
            padding: 10px;
            border: 2px solid #e9ecef;
            border-radius: 8px;
            font-size: 1em;
        }
        
        .form-control:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
        
        .test-list {
            max-height: 400px;
            overflow-y: auto;
        }
        
        .test-item {
            padding: 15px;
            margin-bottom: 10px;
            background: #f8f9fa;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }
        
        .test-item h4 {
            color: #2c3e50;
            margin-bottom: 5px;
        }
        
        .test-item p {
            color: #6c757d;
            margin-bottom: 5px;
        }
        
        .test-status {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.8em;
            font-weight: bold;
            text-transform: uppercase;
        }
        
        .test-status.running {
            background: #d4edda;
            color: #155724;
        }
        
        .test-status.completed {
            background: #d1ecf1;
            color: #0c5460;
        }
        
        .test-status.created {
            background: #fff3cd;
            color: #856404;
        }
        
        .connection-status {
            position: fixed;
            top: 10px;
            right: 10px;
            padding: 10px 15px;
            border-radius: 8px;
            font-weight: bold;
            z-index: 1000;
        }
        
        .connected {
            background: #d4edda;
            color: #155724;
        }
        
        .disconnected {
            background: #f8d7da;
            color: #721c24;
        }
        
        .chart-container {
            position: relative;
            height: 300px;
            margin-top: 20px;
        }
        
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.5);
        }
        
        .modal-content {
            background: white;
            margin: 5% auto;
            padding: 30px;
            border-radius: 15px;
            width: 90%;
            max-width: 600px;
            max-height: 80vh;
            overflow-y: auto;
        }
        
        .close {
            color: #aaa;
            float: right;
            font-size: 28px;
            font-weight: bold;
            cursor: pointer;
        }
        
        .close:hover {
            color: black;
        }
        
        @media (max-width: 768px) {
            .container {
                padding: 10px;
            }
            
            .dashboard {
                grid-template-columns: 1fr;
            }
            
            .header h1 {
                font-size: 2em;
            }
            
            .status-grid {
                grid-template-columns: repeat(2, 1fr);
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🧪 A/B Testing Management</h1>
            <p>Advanced testing framework for viral content optimization</p>
        </div>
        
        <div class="connection-status" id="connectionStatus">
            <span id="statusText">Connecting...</span>
        </div>
        
        <div class="dashboard">
            <div class="card">
                <h3>📊 System Status</h3>
                <div class="status-grid">
                    <div class="status-item">
                        <div class="status-value" id="activeTests">-</div>
                        <div class="status-label">Active Tests</div>
                    </div>
                    <div class="status-item">
                        <div class="status-value" id="scheduledTests">-</div>
                        <div class="status-label">Scheduled</div>
                    </div>
                    <div class="status-item">
                        <div class="status-value" id="securityEvents">-</div>
                        <div class="status-label">Security Events</div>
                    </div>
                    <div class="status-item">
                        <div class="status-value" id="completedTests">-</div>
                        <div class="status-label">Completed</div>
                    </div>
                </div>
                <button class="btn" onclick="refreshStatus()">🔄 Refresh Status</button>
            </div>
            
            <div class="card">
                <h3>🆕 Create New Test</h3>
                <form id="createTestForm">
                    <div class="form-group">
                        <label for="testName">Test Name</label>
                        <input type="text" id="testName" class="form-control" required>
                    </div>
                    <div class="form-group">
                        <label for="testType">Test Type</label>
                        <select id="testType" class="form-control" required>
                            <option value="content_variant">Content Variant</option>
                            <option value="model_comparison">Model Comparison</option>
                            <option value="feature_ablation">Feature Ablation</option>
                            <option value="parameter_optimization">Parameter Optimization</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label for="variantCount">Variant Count</label>
                        <input type="number" id="variantCount" class="form-control" min="2" max="10" value="2">
                    </div>
                    <div class="form-group">
                        <label for="testDescription">Description</label>
                        <textarea id="testDescription" class="form-control" rows="3"></textarea>
                    </div>
                    <button type="submit" class="btn btn-success">🚀 Create Test</button>
                </form>
            </div>
            
            <div class="card">
                <h3>📋 Active Tests</h3>
                <div class="test-list" id="testList">
                    <p>Loading tests...</p>
                </div>
                <button class="btn" onclick="loadTests()">🔄 Refresh Tests</button>
            </div>
            
            <div class="card">
                <h3>📈 Test Analytics</h3>
                <div class="chart-container">
                    <canvas id="testChart"></canvas>
                </div>
            </div>
        </div>
        
        <div class="dashboard">
            <div class="card">
                <h3>⏰ Scheduled Tests</h3>
                <div class="test-list" id="scheduledTestList">
                    <p>Loading scheduled tests...</p>
                </div>
                <button class="btn" onclick="loadScheduledTests()">🔄 Refresh Scheduled</button>
            </div>
            
            <div class="card">
                <h3>🔒 Security Status</h3>
                <div id="securityStatus">
                    <p>Loading security status...</p>
                </div>
                <button class="btn" onclick="loadSecurityStatus()">🔄 Refresh Security</button>
            </div>
        </div>
    </div>
    
    <!-- Test Details Modal -->
    <div id="testModal" class="modal">
        <div class="modal-content">
            <span class="close" onclick="closeModal()">&times;</span>
            <div id="testDetails"></div>
        </div>
    </div>
    
    <script>
        // Initialize Socket.IO
        const socket = io();
        let testChart = null;
        
        // Connection status
        socket.on('connect', function() {
            document.getElementById('connectionStatus').className = 'connection-status connected';
            document.getElementById('statusText').textContent = 'Connected';
        });
        
        socket.on('disconnect', function() {
            document.getElementById('connectionStatus').className = 'connection-status disconnected';
            document.getElementById('statusText').textContent = 'Disconnected';
        });
        
        // Live status updates
        socket.on('status_update', function(data) {
            document.getElementById('activeTests').textContent = data.active_tests;
            document.getElementById('scheduledTests').textContent = data.scheduled_tests;
            document.getElementById('securityEvents').textContent = data.security_events;
        });
        
        // Initialize page
        document.addEventListener('DOMContentLoaded', function() {
            loadTests();
            loadScheduledTests();
            loadSecurityStatus();
            loadSystemStatus();
            initializeChart();
            
            // Create test form
            document.getElementById('createTestForm').addEventListener('submit', function(e) {
                e.preventDefault();
                createTest();
            });
            
            // Refresh data every 30 seconds
            setInterval(function() {
                loadTests();
                loadSystemStatus();
            }, 30000);
        });
        
        // Load tests
        async function loadTests() {
            try {
                const response = await fetch('/api/tests');
                const data = await response.json();
                
                if (data.success) {
                    displayTests(data.tests);
                } else {
                    console.error('Error loading tests:', data.error);
                }
            } catch (error) {
                console.error('Error loading tests:', error);
            }
        }
        
        // Display tests
        function displayTests(tests) {
            const testList = document.getElementById('testList');
            
            if (tests.length === 0) {
                testList.innerHTML = '<p>No tests available</p>';
                return;
            }
            
            testList.innerHTML = tests.map(test => `
                <div class="test-item">
                    <h4>${test.name}</h4>
                    <p>Status: <span class="test-status ${test.status}">${test.status}</span></p>
                    <p>Created: ${new Date(test.created_at).toLocaleString()}</p>
                    <p>Progress: ${test.progress}%</p>
                    <button class="btn btn-secondary" onclick="viewTest('${test.test_id}')">View Details</button>
                    ${test.status === 'created' ? `<button class="btn btn-success" onclick="startTest('${test.test_id}')">Start</button>` : ''}
                    ${test.status === 'running' ? `<button class="btn btn-danger" onclick="completeTest('${test.test_id}')">Complete</button>` : ''}
                </div>
            `).join('');
        }
        
        // Create test
        async function createTest() {
            try {
                const formData = {
                    name: document.getElementById('testName').value,
                    description: document.getElementById('testDescription').value,
                    test_type: document.getElementById('testType').value,
                    variant_count: parseInt(document.getElementById('variantCount').value),
                    base_config: {
                        test_parameter: 1.0,
                        optimization_level: 0.8
                    }
                };
                
                const response = await fetch('/api/tests', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(formData)
                });
                
                const data = await response.json();
                
                if (data.success) {
                    alert('Test created successfully!');
                    document.getElementById('createTestForm').reset();
                    loadTests();
                } else {
                    alert('Error creating test: ' + data.error);
                }
            } catch (error) {
                console.error('Error creating test:', error);
                alert('Error creating test: ' + error.message);
            }
        }
        
        // Start test
        async function startTest(testId) {
            try {
                const response = await fetch(`/api/tests/${testId}/start`, {
                    method: 'POST'
                });
                
                const data = await response.json();
                
                if (data.success) {
                    alert('Test started successfully!');
                    loadTests();
                } else {
                    alert('Error starting test: ' + data.error);
                }
            } catch (error) {
                console.error('Error starting test:', error);
                alert('Error starting test: ' + error.message);
            }
        }
        
        // Complete test
        async function completeTest(testId) {
            try {
                const response = await fetch(`/api/tests/${testId}/complete`, {
                    method: 'POST'
                });
                
                const data = await response.json();
                
                if (data.success) {
                    alert('Test completed successfully!');
                    loadTests();
                } else {
                    alert('Error completing test: ' + data.error);
                }
            } catch (error) {
                console.error('Error completing test:', error);
                alert('Error completing test: ' + error.message);
            }
        }
        
        // View test details
        async function viewTest(testId) {
            try {
                const response = await fetch(`/api/tests/${testId}/analyze`);
                const data = await response.json();
                
                if (data.success) {
                    displayTestDetails(data.results);
                } else {
                    alert('Error loading test details: ' + data.error);
                }
            } catch (error) {
                console.error('Error loading test details:', error);
                alert('Error loading test details: ' + error.message);
            }
        }
        
        // Display test details
        function displayTestDetails(results) {
            const testDetails = document.getElementById('testDetails');
            
            testDetails.innerHTML = `
                <h2>Test Results: ${results.test_name}</h2>
                <p><strong>Status:</strong> ${results.status}</p>
                <p><strong>Test ID:</strong> ${results.test_id}</p>
                
                <h3>Variants</h3>
                ${results.variants ? results.variants.map(variant => `
                    <div style="margin-bottom: 15px; padding: 10px; background: #f8f9fa; border-radius: 5px;">
                        <strong>${variant.name}</strong><br>
                        Sample Size: ${variant.sample_size}<br>
                        ${variant.metrics ? Object.entries(variant.metrics).map(([key, value]) => 
                            `${key}: ${typeof value === 'number' ? value.toFixed(4) : value}`
                        ).join('<br>') : 'No metrics available'}
                    </div>
                `).join('') : 'No variants available'}
                
                <h3>Comparisons</h3>
                ${results.comparisons ? results.comparisons.map(comparison => `
                    <div style="margin-bottom: 15px; padding: 10px; background: #f8f9fa; border-radius: 5px;">
                        <strong>${comparison.variant_a} vs ${comparison.variant_b}</strong><br>
                        P-value: ${comparison.statistical_test.p_value ? comparison.statistical_test.p_value.toFixed(4) : 'N/A'}<br>
                        Significant: ${comparison.statistical_test.significant ? 'Yes' : 'No'}<br>
                        Effect Size: ${comparison.statistical_test.effect_size ? comparison.statistical_test.effect_size.toFixed(4) : 'N/A'}
                    </div>
                `).join('') : 'No comparisons available'}
                
                <h3>Recommendations</h3>
                ${results.recommendations ? results.recommendations.map(rec => `
                    <div style="margin-bottom: 10px; padding: 10px; background: #d4edda; border-radius: 5px;">
                        <strong>${rec.type}:</strong> ${rec.variant}<br>
                        Performance: ${rec.mean_performance ? rec.mean_performance.toFixed(4) : 'N/A'}<br>
                        Confidence: ${rec.confidence}
                    </div>
                `).join('') : 'No recommendations available'}
            `;
            
            document.getElementById('testModal').style.display = 'block';
        }
        
        // Load scheduled tests
        async function loadScheduledTests() {
            try {
                const response = await fetch('/api/scheduled-tests');
                const data = await response.json();
                
                if (data.success) {
                    displayScheduledTests(data.tests);
                } else {
                    console.error('Error loading scheduled tests:', data.error);
                }
            } catch (error) {
                console.error('Error loading scheduled tests:', error);
            }
        }
        
        // Display scheduled tests
        function displayScheduledTests(tests) {
            const scheduledTestList = document.getElementById('scheduledTestList');
            
            if (tests.length === 0) {
                scheduledTestList.innerHTML = '<p>No scheduled tests</p>';
                return;
            }
            
            scheduledTestList.innerHTML = tests.map(test => `
                <div class="test-item">
                    <h4>${test.name}</h4>
                    <p>Type: ${test.schedule_type}</p>
                    <p>Scheduled: ${new Date(test.scheduled_time).toLocaleString()}</p>
                    <p>Executions: ${test.execution_count}/${test.max_executions}</p>
                    <p>Priority: ${test.priority}</p>
                </div>
            `).join('');
        }
        
        // Load security status
        async function loadSecurityStatus() {
            try {
                const response = await fetch('/api/security/status');
                const data = await response.json();
                
                if (data.success) {
                    displaySecurityStatus(data.status);
                } else {
                    console.error('Error loading security status:', data.error);
                }
            } catch (error) {
                console.error('Error loading security status:', error);
            }
        }
        
        // Display security status
        function displaySecurityStatus(status) {
            const securityStatus = document.getElementById('securityStatus');
            
            securityStatus.innerHTML = `
                <div class="status-grid">
                    <div class="status-item">
                        <div class="status-value">${status.security_enabled ? '✅' : '❌'}</div>
                        <div class="status-label">Security Enabled</div>
                    </div>
                    <div class="status-item">
                        <div class="status-value">${status.blocked_ips || 0}</div>
                        <div class="status-label">Blocked IPs</div>
                    </div>
                    <div class="status-item">
                        <div class="status-value">${status.active_api_keys || 0}</div>
                        <div class="status-label">API Keys</div>
                    </div>
                    <div class="status-item">
                        <div class="status-value">${status.recent_events || 0}</div>
                        <div class="status-label">Recent Events</div>
                    </div>
                </div>
            `;
        }
        
        // Load system status
        async function loadSystemStatus() {
            try {
                const response = await fetch('/api/status');
                const data = await response.json();
                
                if (data.success) {
                    document.getElementById('completedTests').textContent = data.status.ab_engine.completed_tests;
                }
            } catch (error) {
                console.error('Error loading system status:', error);
            }
        }
        
        // Initialize chart
        function initializeChart() {
            const ctx = document.getElementById('testChart').getContext('2d');
            testChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                    datasets: [{
                        label: 'Tests Created',
                        data: [2, 4, 3, 5, 2, 3, 4],
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        tension: 0.4
                    }, {
                        label: 'Tests Completed',
                        data: [1, 3, 2, 4, 1, 2, 3],
                        borderColor: '#764ba2',
                        backgroundColor: 'rgba(118, 75, 162, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'top',
                        },
                        title: {
                            display: true,
                            text: 'Test Activity Over Time'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }
        
        // Utility functions
        function refreshStatus() {
            loadTests();
            loadSystemStatus();
            loadSecurityStatus();
        }
        
        function closeModal() {
            document.getElementById('testModal').style.display = 'none';
        }
        
        // Close modal when clicking outside
        window.onclick = function(event) {
            const modal = document.getElementById('testModal');
            if (event.target === modal) {
                modal.style.display = 'none';
            }
        }
    </script>
</body>
</html>
        """
    
    def run(self):
        """Run the GUI application"""
        try:
            self.running = True
            logger.info(f"Starting A/B Testing GUI on port {self.port}")
            
            # Use SocketIO's run method for better WebSocket support
            self.socketio.run(
                self.app,
                host='0.0.0.0',
                port=self.port,
                debug=False,
                allow_unsafe_werkzeug=True
            )
        except Exception as e:
            logger.error(f"Error running GUI: {e}")
        finally:
            self.running = False
            
            # Cleanup
            try:
                automated_test_manager.stop()
                ab_pipeline_orchestrator.shutdown()
            except Exception as e:
                logger.error(f"Error during cleanup: {e}")

if __name__ == '__main__':
    # Create and run the GUI
    gui = ABTestingGUI()
    gui.run()
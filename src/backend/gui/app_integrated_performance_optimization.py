"""
Performance Optimization GUI - Checkpoint 2.3
=============================================

Cross-platform GUI interface for the Performance Optimization Engine
with real-time monitoring, adaptive controls, and native platform integration.
"""

import logging
import json
import asyncio
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_socketio import SocketIO, emit
import numpy as np

# Performance optimization imports
try:
    from backend.agents.ai_ml.performance_optimization.performance_optimization_engine import PerformanceOptimizationEngine
    from backend.agents.ai_ml.performance_optimization.security.secure_performance_optimizer import SecurePerformanceOptimizer
    PERFORMANCE_OPTIMIZATION_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Performance optimization not available: {e}")
    PERFORMANCE_OPTIMIZATION_AVAILABLE = False

# Platform detection
try:
    from backend.core.platform.detector import PlatformDetector
    platform_detector = PlatformDetector()
    CURRENT_PLATFORM = platform_detector.current_platform.value
except ImportError:
    import platform
    CURRENT_PLATFORM = platform.system().lower()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask app configuration
app = Flask(__name__)
app.config['SECRET_KEY'] = 'performance_optimization_secret_key_2025'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Global components
performance_engine = None
security_optimizer = None
monitoring_thread = None
is_monitoring = False


def initialize_performance_optimization():
    """Initialize performance optimization components."""
    global performance_engine, security_optimizer
    
    try:
        if PERFORMANCE_OPTIMIZATION_AVAILABLE:
            # Initialize security first
            security_optimizer = SecurePerformanceOptimizer()
            
            # Initialize performance engine
            performance_engine = PerformanceOptimizationEngine()
            
            # Start the engine
            if performance_engine.start_optimization():
                logger.info("Performance Optimization Engine started successfully")
            else:
                logger.error("Failed to start Performance Optimization Engine")
            
            return True
        else:
            logger.warning("Performance optimization components not available")
            return False
            
    except Exception as e:
        logger.error(f"Error initializing performance optimization: {e}")
        return False


def start_monitoring():
    """Start background monitoring thread."""
    global monitoring_thread, is_monitoring
    
    if not is_monitoring:
        is_monitoring = True
        monitoring_thread = threading.Thread(target=monitoring_loop, daemon=True)
        monitoring_thread.start()
        logger.info("Performance monitoring started")


def monitoring_loop():
    """Background monitoring loop for real-time updates."""
    global is_monitoring
    
    while is_monitoring:
        try:
            if performance_engine:
                # Get current performance data
                performance_data = performance_engine.get_current_performance()
                
                # Get optimization history
                optimization_history = performance_engine.get_optimization_history()
                
                # Get bottleneck analysis
                bottleneck_analysis = performance_engine.get_bottleneck_analysis()
                
                # Get security status
                security_status = {}
                if security_optimizer:
                    security_status = security_optimizer.get_security_status()
                
                # Emit real-time updates
                socketio.emit('performance_update', {
                    'performance': performance_data,
                    'optimizations': optimization_history[-10:],  # Last 10 optimizations
                    'bottlenecks': bottleneck_analysis[-5:],  # Last 5 bottlenecks
                    'security': security_status,
                    'timestamp': datetime.now().isoformat()
                })
            
            # Update every 5 seconds
            time.sleep(5)
            
        except Exception as e:
            logger.error(f"Error in monitoring loop: {e}")
            time.sleep(10)


@app.route('/')
def index():
    """Main performance optimization dashboard."""
    try:
        # Get initial data
        initial_data = {
            'platform': CURRENT_PLATFORM,
            'available': PERFORMANCE_OPTIMIZATION_AVAILABLE,
            'engine_status': 'stopped'
        }
        
        if performance_engine:
            initial_data.update({
                'engine_status': 'running' if performance_engine.is_running else 'stopped',
                'performance': performance_engine.get_current_performance(),
                'forecast': performance_engine.get_performance_forecast(24)
            })
        
        return render_template('performance_optimization_dashboard.html', 
                             initial_data=json.dumps(initial_data))
        
    except Exception as e:
        logger.error(f"Error loading dashboard: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/performance/status')
def get_performance_status():
    """Get current performance status."""
    try:
        if not performance_engine:
            return jsonify({'error': 'Performance engine not available'}), 503
        
        # Validate request (if security is enabled)
        if security_optimizer:
            api_key = request.headers.get('X-API-Key', 'default_key')
            source_ip = request.remote_addr
            
            auth_success, session_token = security_optimizer.authenticate_request(
                api_key, None, source_ip
            )
            
            if not auth_success:
                return jsonify({'error': 'Authentication failed'}), 401
            
            # Check rate limits
            rate_ok, rate_msg = security_optimizer.check_rate_limit(source_ip, 'monitoring')
            if not rate_ok:
                return jsonify({'error': rate_msg}), 429
        
        # Get comprehensive status
        status_data = {
            'current_performance': performance_engine.get_current_performance(),
            'optimization_history': performance_engine.get_optimization_history(),
            'bottleneck_analysis': performance_engine.get_bottleneck_analysis(),
            'strategy': performance_engine.current_strategy.value,
            'is_running': performance_engine.is_running
        }
        
        return jsonify(status_data)
        
    except Exception as e:
        logger.error(f"Error getting performance status: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/performance/forecast')
def get_performance_forecast():
    """Get performance forecast."""
    try:
        if not performance_engine:
            return jsonify({'error': 'Performance engine not available'}), 503
        
        hours_ahead = int(request.args.get('hours', 24))
        
        forecast = performance_engine.get_performance_forecast(hours_ahead)
        
        return jsonify(forecast)
        
    except Exception as e:
        logger.error(f"Error getting forecast: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/performance/optimization', methods=['POST'])
def control_optimization():
    """Start or stop performance optimization."""
    try:
        if not performance_engine:
            return jsonify({'error': 'Performance engine not available'}), 503
        
        data = request.get_json()
        action = data.get('action', 'start')
        
        # Validate request
        if security_optimizer:
            api_key = request.headers.get('X-API-Key', 'default_key')
            source_ip = request.remote_addr
            
            auth_success, session_token = security_optimizer.authenticate_request(
                api_key, None, source_ip
            )
            
            if not auth_success:
                return jsonify({'error': 'Authentication failed'}), 401
            
            # Validate input
            input_valid, input_msg = security_optimizer.validate_input(
                data, f"{action}_optimization", source_ip
            )
            
            if not input_valid:
                return jsonify({'error': input_msg}), 400
            
            # Check rate limits
            rate_ok, rate_msg = security_optimizer.check_rate_limit(source_ip, 'optimization')
            if not rate_ok:
                return jsonify({'error': rate_msg}), 429
        
        # Execute action
        if action == 'start':
            success = performance_engine.start_optimization()
            start_monitoring()  # Start real-time monitoring
        elif action == 'stop':
            success = performance_engine.stop_optimization()
        else:
            return jsonify({'error': 'Invalid action'}), 400
        
        return jsonify({
            'success': success,
            'action': action,
            'status': 'running' if success and action == 'start' else 'stopped'
        })
        
    except Exception as e:
        logger.error(f"Error controlling optimization: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/performance/strategy', methods=['POST'])
def set_optimization_strategy():
    """Set optimization strategy."""
    try:
        if not performance_engine:
            return jsonify({'error': 'Performance engine not available'}), 503
        
        data = request.get_json()
        strategy = data.get('strategy')
        
        if not strategy:
            return jsonify({'error': 'Strategy is required'}), 400
        
        # Validate and set strategy
        from backend.agents.ai_ml.performance_optimization.performance_optimization_engine import OptimizationStrategy
        
        try:
            strategy_enum = OptimizationStrategy(strategy)
            success = performance_engine.set_optimization_strategy(strategy_enum)
            
            return jsonify({
                'success': success,
                'strategy': strategy
            })
            
        except ValueError:
            return jsonify({'error': 'Invalid strategy'}), 400
        
    except Exception as e:
        logger.error(f"Error setting strategy: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/performance/resources')
def get_resource_status():
    """Get detailed resource status."""
    try:
        if not performance_engine:
            return jsonify({'error': 'Performance engine not available'}), 503
        
        # Get resource monitor data
        resource_data = {}
        
        if hasattr(performance_engine, 'resource_monitor') and performance_engine.resource_monitor:
            resource_data = {
                'system_info': performance_engine.resource_monitor.get_system_info(),
                'resource_history': performance_engine.resource_monitor.get_resource_history(60),
                'current_usage': {
                    'cpu': performance_engine.resource_monitor.get_cpu_usage(),
                    'memory': performance_engine.resource_monitor.get_memory_usage(),
                    'gpu': performance_engine.resource_monitor.get_gpu_usage(),
                    'disk_io': performance_engine.resource_monitor.get_disk_io(),
                    'network_io': performance_engine.resource_monitor.get_network_io()
                }
            }
        
        # Get dynamic allocator status
        allocator_data = {}
        if hasattr(performance_engine, 'dynamic_allocator') and performance_engine.dynamic_allocator:
            allocator_data = performance_engine.dynamic_allocator.get_allocation_status()
        
        # Get load balancer status
        load_balancer_data = {}
        if hasattr(performance_engine, 'load_balancer') and performance_engine.load_balancer:
            load_balancer_data = performance_engine.load_balancer.get_load_balancer_status()
        
        # Get cache statistics
        cache_data = {}
        if hasattr(performance_engine, 'intelligent_cache') and performance_engine.intelligent_cache:
            cache_data = performance_engine.intelligent_cache.get_cache_stats()
        
        return jsonify({
            'resources': resource_data,
            'allocation': allocator_data,
            'load_balancer': load_balancer_data,
            'cache': cache_data,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error getting resource status: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/performance/patterns')
def get_usage_patterns():
    """Get learned usage patterns."""
    try:
        if not performance_engine:
            return jsonify({'error': 'Performance engine not available'}), 503
        
        patterns_data = {}
        
        # Get usage patterns
        if hasattr(performance_engine, 'usage_learner') and performance_engine.usage_learner:
            patterns_data = performance_engine.usage_learner.get_learned_patterns()
        
        return jsonify(patterns_data)
        
    except Exception as e:
        logger.error(f"Error getting usage patterns: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/security/status')
def get_security_status():
    """Get security status."""
    try:
        if not security_optimizer:
            return jsonify({'error': 'Security system not available'}), 503
        
        status = security_optimizer.get_security_status()
        events = security_optimizer.get_security_events(50)
        anomalies = security_optimizer.detect_anomalies()
        
        return jsonify({
            'status': status,
            'recent_events': events,
            'anomalies': anomalies
        })
        
    except Exception as e:
        logger.error(f"Error getting security status: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/platform/info')
def get_platform_info():
    """Get platform-specific information."""
    try:
        import psutil
        
        platform_info = {
            'platform': CURRENT_PLATFORM,
            'cpu_count': psutil.cpu_count(),
            'cpu_count_logical': psutil.cpu_count(logical=True),
            'memory_total': psutil.virtual_memory().total / (1024**3),  # GB
            'available_features': {
                'performance_optimization': PERFORMANCE_OPTIMIZATION_AVAILABLE,
                'gpu_monitoring': True,  # Simplified
                'security_validation': security_optimizer is not None
            }
        }
        
        # Platform-specific features
        if CURRENT_PLATFORM == 'windows':
            platform_info['windows_features'] = {
                'wmi_monitoring': True,
                'performance_counters': True
            }
        elif CURRENT_PLATFORM == 'darwin':
            platform_info['macos_features'] = {
                'metal_monitoring': True,
                'system_profiler': True
            }
        elif CURRENT_PLATFORM == 'linux':
            platform_info['linux_features'] = {
                'nvidia_smi': True,
                'proc_monitoring': True
            }
        
        return jsonify(platform_info)
        
    except Exception as e:
        logger.error(f"Error getting platform info: {e}")
        return jsonify({'error': str(e)}), 500


# WebSocket events for real-time communication
@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    try:
        logger.info(f"Client connected: {request.sid}")
        
        # Send initial data
        if performance_engine:
            emit('performance_update', {
                'performance': performance_engine.get_current_performance(),
                'timestamp': datetime.now().isoformat()
            })
        
    except Exception as e:
        logger.error(f"Error handling connection: {e}")


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    logger.info(f"Client disconnected: {request.sid}")


@socketio.on('request_update')
def handle_update_request():
    """Handle manual update request."""
    try:
        if performance_engine:
            emit('performance_update', {
                'performance': performance_engine.get_current_performance(),
                'optimizations': performance_engine.get_optimization_history(),
                'timestamp': datetime.now().isoformat()
            })
        
    except Exception as e:
        logger.error(f"Error handling update request: {e}")


# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500


def cleanup_performance_optimization():
    """Clean up performance optimization components."""
    global is_monitoring, performance_engine, security_optimizer
    
    try:
        logger.info("Cleaning up performance optimization...")
        
        # Stop monitoring
        is_monitoring = False
        
        # Clean up components
        if performance_engine:
            performance_engine.cleanup()
        
        if security_optimizer:
            security_optimizer.cleanup()
        
        logger.info("Performance optimization cleanup completed")
        
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")


if __name__ == '__main__':
    try:
        # Initialize performance optimization
        if initialize_performance_optimization():
            logger.info("Performance Optimization GUI initialized successfully")
        else:
            logger.warning("Performance Optimization GUI running in limited mode")
        
        # Start the Flask-SocketIO app
        logger.info(f"Starting Performance Optimization GUI on {CURRENT_PLATFORM}")
        socketio.run(app, host='0.0.0.0', port=5005, debug=False)
        
    except KeyboardInterrupt:
        logger.info("Shutting down Performance Optimization GUI...")
    except Exception as e:
        logger.error(f"Error running Performance Optimization GUI: {e}")
    finally:
        cleanup_performance_optimization()
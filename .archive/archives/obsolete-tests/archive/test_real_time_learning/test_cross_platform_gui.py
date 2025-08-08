"""
Tests for cross-platform GUI components.
"""

import pytest
import json
import asyncio
import websockets
from unittest.mock import Mock, patch, AsyncMock
from flask import Flask
from flask.testing import FlaskClient

from backend.gui.real_time.websocket_server import RealTimeWebSocketServer
from backend.gui.real_time.dashboard_api import RealTimeDashboardAPI


class TestWebSocketServer:
    """Test cases for WebSocket server."""
    
    @pytest.fixture
    def ws_server(self):
        """Create WebSocket server instance."""
        return RealTimeWebSocketServer(port=8766)  # Different port for testing
    
    @pytest.mark.asyncio
    async def test_server_initialization(self, ws_server):
        """Test server initialization."""
        assert ws_server.port == 8766
        assert ws_server.host == '0.0.0.0'
        assert len(ws_server.clients) == 0
        assert not ws_server.running
    
    @pytest.mark.asyncio
    async def test_client_connection(self, ws_server):
        """Test client connection handling."""
        # Mock WebSocket
        mock_ws = AsyncMock()
        mock_ws.request_headers = {'User-Agent': 'Mozilla/5.0'}
        mock_ws.send = AsyncMock()
        
        # Test client info extraction
        client_info = ws_server._extract_client_info(mock_ws, '/')
        assert client_info['platform'] == 'web'
        
        # Test with mobile user agent
        mock_ws.request_headers = {'User-Agent': 'Mozilla/5.0 iPhone'}
        client_info = ws_server._extract_client_info(mock_ws, '/')
        assert client_info['platform'] == 'mobile'
        
        # Test with desktop user agent
        mock_ws.request_headers = {'User-Agent': 'Electron/1.0'}
        client_info = ws_server._extract_client_info(mock_ws, '/')
        assert client_info['platform'] == 'desktop'
    
    def test_message_optimization(self, ws_server):
        """Test mobile message optimization."""
        # Original message
        message = {
            'type': 'metrics_update',
            'data': {
                'timestamp': 1234567890.123456,
                'fps': 30.123456789,
                'cpu_usage': 65.987654321,
                'gpu_usage': 45.123456789,
                'active_sessions': 5,
                'average_improvement': 0.123456789
            }
        }
        
        # Optimize for mobile
        mobile_msg = ws_server._optimize_for_mobile(message)
        
        # Check optimization
        assert mobile_msg['type'] == 'metrics_update'
        data = mobile_msg['data']
        
        # Check precision reduction
        assert 'timestamp' in data
        assert 'active_sessions' in data
        assert 'average_improvement' in data
        
        # Non-essential fields removed
        assert 'fps' not in data
        assert 'cpu_usage' not in data
    
    def test_platform_features(self, ws_server):
        """Test platform-specific features."""
        desktop_features = ws_server._get_platform_features('desktop')
        assert 'advanced_controls' in desktop_features
        assert 'trends' in desktop_features
        
        mobile_features = ws_server._get_platform_features('mobile')
        assert 'mobile_optimized' in mobile_features
        assert 'touch_controls' in mobile_features
        
        web_features = ws_server._get_platform_features('web')
        assert 'responsive_ui' in web_features
    
    @pytest.mark.asyncio
    async def test_subscription_handling(self, ws_server):
        """Test subscription management."""
        mock_ws = AsyncMock()
        
        # Register client
        ws_server.clients.add(mock_ws)
        ws_server.client_sessions[mock_ws] = {
            'id': 'test_client',
            'subscriptions': set()
        }
        
        # Test subscription
        await ws_server._handle_subscription(mock_ws, {
            'channels': ['metrics', 'adaptations']
        })
        
        session = ws_server.client_sessions[mock_ws]
        assert 'metrics' in session['subscriptions']
        assert 'adaptations' in session['subscriptions']
        assert mock_ws in ws_server.subscriptions['metrics']
    
    def test_rate_limiting(self, ws_server):
        """Test rate limiting."""
        client_id = "test_client"
        
        # Should allow initial requests
        for i in range(50):
            assert ws_server.rate_limiter.is_allowed(client_id)
        
        # Should eventually block
        blocked = False
        for i in range(100):
            if not ws_server.rate_limiter.is_allowed(client_id):
                blocked = True
                break
        
        assert blocked
    
    def test_security_stats(self, ws_server):
        """Test security statistics."""
        # Initial stats
        assert ws_server.stats['total_connections'] == 0
        assert ws_server.stats['active_connections'] == 0
        assert ws_server.stats['messages_sent'] == 0
        
        # Simulate activity
        ws_server.stats['total_connections'] = 10
        ws_server.stats['messages_sent'] = 100
        ws_server.stats['errors'] = 2
        
        # Check platform distribution
        ws_server.client_sessions[Mock()] = {'platform': 'mobile'}
        ws_server.client_sessions[Mock()] = {'platform': 'desktop'}
        ws_server.client_sessions[Mock()] = {'platform': 'web'}
        
        distribution = ws_server._get_platform_distribution()
        assert distribution['mobile'] == 1
        assert distribution['desktop'] == 1
        assert distribution['web'] == 1


class TestDashboardAPI:
    """Test cases for Dashboard API."""
    
    @pytest.fixture
    def api(self):
        """Create API instance."""
        return RealTimeDashboardAPI(port=5002)  # Different port for testing
    
    @pytest.fixture
    def client(self, api) -> FlaskClient:
        """Create test client."""
        api.app.config['TESTING'] = True
        return api.app.test_client()
    
    def test_api_initialization(self, api):
        """Test API initialization."""
        assert api.port == 5002
        assert api.app is not None
        assert api.learning_engine is not None
        assert api.adaptive_processor is not None
    
    def test_cors_headers(self, client):
        """Test CORS configuration."""
        response = client.options('/api/status')
        assert response.status_code == 200
        assert 'Access-Control-Allow-Origin' in response.headers
    
    def test_status_endpoint(self, client):
        """Test status endpoint."""
        response = client.get('/api/status')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['status'] == 'online'
        assert 'timestamp' in data
        assert 'engine' in data
        assert 'processor' in data
    
    def test_session_creation(self, client):
        """Test session creation."""
        # Missing video_id
        response = client.post('/api/sessions', json={})
        assert response.status_code == 400
        
        # Valid request
        response = client.post('/api/sessions', json={
            'video_id': 'test_video_123',
            'total_frames': 1000,
            'params': {
                'fps': 30,
                'resolution': [1920, 1080]
            }
        })
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'session_id' in data
        assert data['status'] == 'created'
    
    def test_metrics_endpoint(self, client):
        """Test metrics retrieval."""
        # Non-existent session
        response = client.get('/api/metrics/invalid_session')
        assert response.status_code == 404
        
        # Would need to create session first in real test
    
    def test_control_endpoints(self, client):
        """Test control endpoints."""
        # Test optimization mode
        response = client.put('/api/control/mode', json={'mode': 'quality'})
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['status'] == 'updated'
        assert data['mode'] == 'quality'
        
        # Invalid mode
        response = client.put('/api/control/mode', json={'mode': 'invalid'})
        assert response.status_code == 400
    
    def test_analytics_endpoints(self, client):
        """Test analytics endpoints."""
        # Get patterns
        response = client.get('/api/analytics/patterns')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'patterns' in data
        assert 'total' in data
        assert 'emerging' in data
        
        # Get trends
        response = client.get('/api/analytics/trends')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'trends' in data
        
        # Get anomalies
        response = client.get('/api/analytics/anomalies')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'anomalies' in data
    
    def test_pwa_endpoints(self, client):
        """Test PWA-specific endpoints."""
        # Manifest
        response = client.get('/manifest.json')
        assert response.status_code == 200
        
        manifest = json.loads(response.data)
        assert manifest['name'] == 'Auriel AI Real-Time Dashboard'
        assert manifest['short_name'] == 'Auriel RT'
        assert 'icons' in manifest
        
        # Service worker
        response = client.get('/service-worker.js')
        # Would be 404 unless file exists
    
    def test_mobile_dashboard(self, client):
        """Test mobile dashboard route."""
        response = client.get('/mobile')
        assert response.status_code == 200
        # Would check HTML content in real test
    
    def test_error_handling(self, client):
        """Test error handling."""
        # Force adaptation without session
        response = client.post('/api/control/adapt', json={})
        assert response.status_code == 400
        
        data = json.loads(response.data)
        assert 'error' in data


class TestCrossPlatformIntegration:
    """Test cross-platform integration."""
    
    def test_platform_detection_accuracy(self):
        """Test accurate platform detection."""
        server = RealTimeWebSocketServer()
        
        # Test various user agents
        user_agents = {
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64)': 'web',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15)': 'web',
            'Mozilla/5.0 (Linux; Android 10; SM-G960U)': 'mobile',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 14_0)': 'mobile',
            'Mozilla/5.0 Electron/10.0.0': 'desktop'
        }
        
        for ua, expected_platform in user_agents.items():
            mock_ws = Mock()
            mock_ws.request_headers = {'User-Agent': ua}
            info = server._extract_client_info(mock_ws, '/')
            assert info['platform'] == expected_platform
    
    def test_responsive_data_formatting(self):
        """Test data formatting for different platforms."""
        server = RealTimeWebSocketServer()
        
        # Large dataset
        large_data = {
            'type': 'metrics_update',
            'data': {f'metric_{i}': i * 0.123456789 for i in range(100)}
        }
        
        # Mobile optimization should reduce size
        mobile_data = server._optimize_for_mobile(large_data)
        
        # Check size reduction
        original_size = len(json.dumps(large_data))
        mobile_size = len(json.dumps(mobile_data))
        assert mobile_size < original_size
    
    @pytest.mark.asyncio
    async def test_concurrent_platform_connections(self):
        """Test handling concurrent connections from different platforms."""
        server = RealTimeWebSocketServer()
        
        # Mock different platform clients
        clients = []
        for platform in ['web', 'mobile', 'desktop']:
            mock_ws = AsyncMock()
            mock_ws.request_headers = {
                'User-Agent': f'Test-{platform}'
            }
            mock_ws.send = AsyncMock()
            
            server.clients.add(mock_ws)
            server.client_sessions[mock_ws] = {
                'id': f'{platform}_client',
                'platform': platform,
                'subscriptions': {'metrics'}
            }
            server.subscriptions['metrics'].add(mock_ws)
            clients.append(mock_ws)
        
        # Broadcast message
        message = {
            'type': 'metrics_update',
            'data': {'fps': 30.123, 'cpu': 65.456}
        }
        
        await server._broadcast_to_clients(server.subscriptions['metrics'], message)
        
        # Check each client received appropriate message
        for client in clients:
            assert client.send.called
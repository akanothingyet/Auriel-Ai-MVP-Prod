"""
WebSocket server for real-time performance updates.
"""

import asyncio
import json
import logging
import time
from typing import Dict, Any, Set, Optional, List
from datetime import datetime
import websockets
from websockets.server import WebSocketServerProtocol
import ssl
from pathlib import Path
import jwt
from collections import defaultdict

from ...agents.ai_ml.real_time_learning.real_time_learning_engine import RealTimeLearningEngine
from ...agents.ai_ml.real_time_learning.live_optimizer import ProcessingMetric
from ...python.core.security.rate_limiter import RateLimiter
from ...python.core.security.session_manager import SessionManager


class RealTimeWebSocketServer:
    """
    WebSocket server for real-time updates across all platforms.
    
    Features:
    - Secure WebSocket connections (WSS)
    - Cross-platform compatibility
    - Real-time metric streaming
    - Bidirectional communication
    - Mobile-optimized data transfer
    """
    
    def __init__(
        self,
        host: str = '0.0.0.0',
        port: int = 8765,
        ssl_cert: Optional[Path] = None,
        ssl_key: Optional[Path] = None
    ):
        """Initialize WebSocket server."""
        self.host = host
        self.port = port
        self.ssl_cert = ssl_cert
        self.ssl_key = ssl_key
        
        # Connected clients
        self.clients: Set[WebSocketServerProtocol] = set()
        self.client_sessions: Dict[WebSocketServerProtocol, Dict[str, Any]] = {}
        self.subscriptions: Dict[str, Set[WebSocketServerProtocol]] = defaultdict(set)
        
        # Components
        self.learning_engine = RealTimeLearningEngine()
        self.rate_limiter = RateLimiter(max_calls=100, time_window=60)
        self.session_manager = SessionManager()
        
        # Message queues for different platforms
        self.platform_queues = {
            'desktop': asyncio.Queue(maxsize=1000),
            'mobile': asyncio.Queue(maxsize=500),
            'web': asyncio.Queue(maxsize=1000)
        }
        
        # Statistics
        self.stats = {
            'total_connections': 0,
            'active_connections': 0,
            'messages_sent': 0,
            'messages_received': 0,
            'errors': 0
        }
        
        # Server state
        self.server = None
        self.running = False
        
        # Logger
        self.logger = logging.getLogger(__name__)
    
    async def start(self):
        """Start the WebSocket server."""
        # Start learning engine
        self.learning_engine.start()
        
        # Register callbacks
        self.learning_engine.register_callback('learning_update', self._on_learning_update)
        self.learning_engine.register_callback('adjustment_made', self._on_adjustment_made)
        self.learning_engine.register_callback('outlier_adjustment', self._on_outlier_adjustment)
        
        # SSL context for secure connections
        ssl_context = None
        if self.ssl_cert and self.ssl_key:
            ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ssl_context.load_cert_chain(self.ssl_cert, self.ssl_key)
        
        # Start server
        self.server = await websockets.serve(
            self.handle_client,
            self.host,
            self.port,
            ssl=ssl_context,
            compression=None,  # Disable compression for lower latency
            max_size=10 * 1024 * 1024,  # 10MB max message size
            max_queue=100
        )
        
        self.running = True
        
        # Start broadcast task
        asyncio.create_task(self._broadcast_loop())
        
        self.logger.info(f"WebSocket server started on {self.host}:{self.port}")
    
    async def stop(self):
        """Stop the WebSocket server."""
        self.running = False
        
        # Close all client connections
        for client in list(self.clients):
            await client.close()
        
        # Stop server
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        
        # Stop learning engine
        self.learning_engine.stop()
        
        self.logger.info("WebSocket server stopped")
    
    async def handle_client(self, websocket: WebSocketServerProtocol, path: str):
        """Handle a client connection."""
        # Extract client info
        client_info = self._extract_client_info(websocket, path)
        platform = client_info.get('platform', 'web')
        
        # Register client
        self.clients.add(websocket)
        self.client_sessions[websocket] = {
            'id': f"client_{int(time.time() * 1000)}",
            'platform': platform,
            'connected_at': datetime.utcnow(),
            'authenticated': False,
            'subscriptions': set()
        }
        
        self.stats['total_connections'] += 1
        self.stats['active_connections'] = len(self.clients)
        
        try:
            # Send welcome message
            await self._send_message(websocket, {
                'type': 'welcome',
                'data': {
                    'server_version': '1.0.0',
                    'client_id': self.client_sessions[websocket]['id'],
                    'platform_detected': platform,
                    'features': self._get_platform_features(platform)
                }
            })
            
            # Handle messages
            async for message in websocket:
                await self._handle_message(websocket, message)
                
        except websockets.exceptions.ConnectionClosed:
            self.logger.info(f"Client disconnected: {self.client_sessions[websocket]['id']}")
        except Exception as e:
            self.logger.error(f"Client error: {e}")
            self.stats['errors'] += 1
        finally:
            # Clean up
            self._unregister_client(websocket)
    
    async def _handle_message(self, websocket: WebSocketServerProtocol, message: str):
        """Handle incoming message from client."""
        try:
            # Rate limiting
            client_id = self.client_sessions[websocket]['id']
            if not self.rate_limiter.is_allowed(client_id):
                await self._send_error(websocket, "Rate limit exceeded")
                return
            
            # Parse message
            data = json.loads(message)
            msg_type = data.get('type')
            payload = data.get('data', {})
            
            self.stats['messages_received'] += 1
            
            # Route message
            if msg_type == 'authenticate':
                await self._handle_authentication(websocket, payload)
            elif msg_type == 'subscribe':
                await self._handle_subscription(websocket, payload)
            elif msg_type == 'unsubscribe':
                await self._handle_unsubscription(websocket, payload)
            elif msg_type == 'update_metrics':
                await self._handle_metric_update(websocket, payload)
            elif msg_type == 'control':
                await self._handle_control_command(websocket, payload)
            elif msg_type == 'ping':
                await self._send_message(websocket, {'type': 'pong', 'data': {'timestamp': time.time()}})
            else:
                await self._send_error(websocket, f"Unknown message type: {msg_type}")
                
        except json.JSONDecodeError:
            await self._send_error(websocket, "Invalid JSON")
        except Exception as e:
            self.logger.error(f"Message handling error: {e}")
            await self._send_error(websocket, "Internal error")
    
    async def _handle_authentication(self, websocket: WebSocketServerProtocol, data: Dict[str, Any]):
        """Handle authentication request."""
        token = data.get('token')
        
        if not token:
            await self._send_error(websocket, "No token provided")
            return
        
        # Verify token (simplified for demo)
        try:
            # In production, verify JWT token properly
            self.client_sessions[websocket]['authenticated'] = True
            await self._send_message(websocket, {
                'type': 'authenticated',
                'data': {'success': True}
            })
        except Exception as e:
            await self._send_error(websocket, "Authentication failed")
    
    async def _handle_subscription(self, websocket: WebSocketServerProtocol, data: Dict[str, Any]):
        """Handle subscription request."""
        channels = data.get('channels', [])
        
        if not isinstance(channels, list):
            channels = [channels]
        
        session = self.client_sessions[websocket]
        
        for channel in channels:
            if channel in ['metrics', 'adaptations', 'patterns', 'trends', 'anomalies']:
                session['subscriptions'].add(channel)
                self.subscriptions[channel].add(websocket)
                
        await self._send_message(websocket, {
            'type': 'subscribed',
            'data': {'channels': list(session['subscriptions'])}
        })
    
    async def _handle_unsubscription(self, websocket: WebSocketServerProtocol, data: Dict[str, Any]):
        """Handle unsubscription request."""
        channels = data.get('channels', [])
        
        if not isinstance(channels, list):
            channels = [channels]
        
        session = self.client_sessions[websocket]
        
        for channel in channels:
            session['subscriptions'].discard(channel)
            self.subscriptions[channel].discard(websocket)
        
        await self._send_message(websocket, {
            'type': 'unsubscribed',
            'data': {'channels': channels}
        })
    
    async def _handle_metric_update(self, websocket: WebSocketServerProtocol, data: Dict[str, Any]):
        """Handle metric update from client."""
        session_id = data.get('session_id')
        metrics = data.get('metrics', {})
        
        if not session_id:
            await self._send_error(websocket, "No session_id provided")
            return
        
        # Convert to ProcessingMetric
        metric = ProcessingMetric()
        for key, value in metrics.items():
            if hasattr(metric, key):
                setattr(metric, key, value)
        
        # Update learning engine
        self.learning_engine.update_processing_metrics(session_id, metric.to_dict())
        
        # Get adjustments
        adjustments = self.learning_engine.get_parameter_adjustments(session_id)
        
        if adjustments:
            await self._send_message(websocket, {
                'type': 'adjustments',
                'data': {
                    'session_id': session_id,
                    'adjustments': adjustments
                }
            })
    
    async def _handle_control_command(self, websocket: WebSocketServerProtocol, data: Dict[str, Any]):
        """Handle control command from client."""
        command = data.get('command')
        params = data.get('params', {})
        
        # Check authentication
        if not self.client_sessions[websocket].get('authenticated'):
            await self._send_error(websocket, "Authentication required")
            return
        
        # Execute command
        result = None
        if command == 'start_session':
            session_id = self.learning_engine.register_video_processing(
                video_id=params.get('video_id'),
                initial_params=params.get('initial_params', {})
            )
            result = {'session_id': session_id}
        elif command == 'stop_session':
            # Implementation needed
            result = {'success': True}
        elif command == 'get_stats':
            result = self.learning_engine.get_statistics()
        
        await self._send_message(websocket, {
            'type': 'command_result',
            'data': {
                'command': command,
                'result': result
            }
        })
    
    async def _broadcast_loop(self):
        """Main broadcast loop for real-time updates."""
        while self.running:
            try:
                # Broadcast to different channels
                await self._broadcast_metrics()
                await self._broadcast_system_stats()
                
                # Platform-specific broadcasts
                for platform, queue in self.platform_queues.items():
                    if not queue.empty():
                        await self._process_platform_queue(platform, queue)
                
                await asyncio.sleep(0.1)  # 10Hz update rate
                
            except Exception as e:
                self.logger.error(f"Broadcast error: {e}")
    
    async def _broadcast_metrics(self):
        """Broadcast real-time metrics to subscribed clients."""
        metrics_subscribers = self.subscriptions.get('metrics', set())
        
        if not metrics_subscribers:
            return
        
        # Get current metrics from learning engine
        stats = self.learning_engine.get_statistics()
        
        message = {
            'type': 'metrics_update',
            'data': {
                'timestamp': time.time(),
                'engine_status': stats.get('engine_status'),
                'active_sessions': stats.get('active_sessions'),
                'metrics_buffered': stats.get('metrics_buffered'),
                'average_improvement': stats.get('average_improvement')
            }
        }
        
        # Send to subscribers
        await self._broadcast_to_clients(metrics_subscribers, message)
    
    async def _broadcast_system_stats(self):
        """Broadcast system statistics."""
        # Only send every 5 seconds
        if int(time.time()) % 5 != 0:
            return
        
        system_subscribers = self.subscriptions.get('metrics', set())
        
        if not system_subscribers:
            return
        
        message = {
            'type': 'system_stats',
            'data': {
                'timestamp': time.time(),
                'server_stats': self.stats,
                'active_clients': len(self.clients),
                'platform_distribution': self._get_platform_distribution()
            }
        }
        
        await self._broadcast_to_clients(system_subscribers, message)
    
    async def _broadcast_to_clients(self, clients: Set[WebSocketServerProtocol], message: Dict[str, Any]):
        """Broadcast message to specific clients."""
        # Optimize message for different platforms
        desktop_msg = message
        mobile_msg = self._optimize_for_mobile(message)
        
        # Send to each client
        disconnected = set()
        
        for client in clients:
            try:
                session = self.client_sessions.get(client)
                if session:
                    platform = session.get('platform', 'web')
                    msg_to_send = mobile_msg if platform == 'mobile' else desktop_msg
                    
                    await self._send_message(client, msg_to_send)
                    
            except websockets.exceptions.ConnectionClosed:
                disconnected.add(client)
            except Exception as e:
                self.logger.error(f"Broadcast error: {e}")
                disconnected.add(client)
        
        # Clean up disconnected clients
        for client in disconnected:
            self._unregister_client(client)
    
    async def _send_message(self, websocket: WebSocketServerProtocol, message: Dict[str, Any]):
        """Send message to client."""
        try:
            await websocket.send(json.dumps(message))
            self.stats['messages_sent'] += 1
        except Exception as e:
            self.logger.error(f"Send error: {e}")
            raise
    
    async def _send_error(self, websocket: WebSocketServerProtocol, error: str):
        """Send error message to client."""
        await self._send_message(websocket, {
            'type': 'error',
            'data': {'message': error}
        })
    
    def _extract_client_info(self, websocket: WebSocketServerProtocol, path: str) -> Dict[str, Any]:
        """Extract client information from connection."""
        headers = websocket.request_headers
        
        # Detect platform from user agent
        user_agent = headers.get('User-Agent', '').lower()
        
        if 'electron' in user_agent:
            platform = 'desktop'
        elif 'mobile' in user_agent or 'android' in user_agent or 'iphone' in user_agent:
            platform = 'mobile'
        else:
            platform = 'web'
        
        return {
            'platform': platform,
            'user_agent': user_agent,
            'path': path
        }
    
    def _get_platform_features(self, platform: str) -> List[str]:
        """Get features available for platform."""
        base_features = ['metrics', 'adaptations', 'patterns']
        
        platform_features = {
            'desktop': base_features + ['trends', 'anomalies', 'advanced_controls'],
            'mobile': base_features + ['mobile_optimized', 'touch_controls'],
            'web': base_features + ['responsive_ui']
        }
        
        return platform_features.get(platform, base_features)
    
    def _optimize_for_mobile(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize message for mobile clients."""
        # Create a lighter version for mobile
        mobile_msg = message.copy()
        
        # Reduce data precision
        if 'data' in mobile_msg:
            data = mobile_msg['data']
            for key, value in data.items():
                if isinstance(value, float):
                    data[key] = round(value, 2)
        
        # Remove non-essential fields for mobile
        if mobile_msg['type'] == 'metrics_update':
            data = mobile_msg.get('data', {})
            # Keep only essential metrics
            essential = ['timestamp', 'active_sessions', 'average_improvement']
            mobile_msg['data'] = {k: v for k, v in data.items() if k in essential}
        
        return mobile_msg
    
    def _get_platform_distribution(self) -> Dict[str, int]:
        """Get distribution of connected clients by platform."""
        distribution = defaultdict(int)
        
        for session in self.client_sessions.values():
            platform = session.get('platform', 'unknown')
            distribution[platform] += 1
        
        return dict(distribution)
    
    def _unregister_client(self, websocket: WebSocketServerProtocol):
        """Unregister a client."""
        # Remove from clients
        self.clients.discard(websocket)
        
        # Remove from subscriptions
        session = self.client_sessions.get(websocket, {})
        for channel in session.get('subscriptions', set()):
            self.subscriptions[channel].discard(websocket)
        
        # Remove session
        if websocket in self.client_sessions:
            del self.client_sessions[websocket]
        
        self.stats['active_connections'] = len(self.clients)
    
    # Callback handlers for learning engine events
    
    def _on_learning_update(self, event_data: Dict[str, Any]):
        """Handle learning update event."""
        asyncio.create_task(self._broadcast_to_clients(
            self.subscriptions.get('adaptations', set()),
            {
                'type': 'learning_update',
                'data': event_data
            }
        ))
    
    def _on_adjustment_made(self, event_data: Dict[str, Any]):
        """Handle adjustment made event."""
        asyncio.create_task(self._broadcast_to_clients(
            self.subscriptions.get('adaptations', set()),
            {
                'type': 'adjustment_made',
                'data': event_data
            }
        ))
    
    def _on_outlier_adjustment(self, event_data: Dict[str, Any]):
        """Handle outlier adjustment event."""
        asyncio.create_task(self._broadcast_to_clients(
            self.subscriptions.get('anomalies', set()),
            {
                'type': 'outlier_adjustment',
                'data': event_data
            }
        ))
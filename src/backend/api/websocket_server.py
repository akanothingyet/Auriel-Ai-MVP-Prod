"""
WebSocket server for real-time video processing updates
Provides Socket.IO support for better browser compatibility and auto-reconnect
"""

import os
import asyncio
import logging
from typing import Dict, Optional, Set, Any
from datetime import datetime
import json

import socketio
import redis.asyncio as aioredis
from fastapi import FastAPI, HTTPException
from jose import jwt, JWTError

from backend.api.auth import SECRET_KEY, ALGORITHM
from backend.api.websocket_handlers import WebSocketHandlers

logger = logging.getLogger(__name__)


class WebSocketServer:
    """WebSocket server for real-time updates"""
    
    def __init__(self, app: FastAPI, redis_url: Optional[str] = None):
        self.app = app
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379")
        
        # Initialize Socket.IO with Redis adapter for scalability
        self.sio = socketio.AsyncServer(
            async_mode='asgi',
            cors_allowed_origins='*',  # Configure based on your needs
            logger=True,
            engineio_logger=False
        )
        
        # Wrap FastAPI app with Socket.IO
        self.socket_app = socketio.ASGIApp(self.sio, app)
        
        # Connection tracking
        self.connections: Dict[str, Set[str]] = {}  # user_id -> set of session IDs
        self.room_connections: Dict[str, Set[str]] = {}  # room -> set of session IDs
        
        # Initialize handlers
        self.handlers = WebSocketHandlers(self)
        
        # Redis connection for pub/sub
        self.redis: Optional[aioredis.Redis] = None
        self.pubsub_task: Optional[asyncio.Task] = None
        
        # Register event handlers
        self._register_handlers()
        
        logger.info("WebSocket server initialized")
    
    async def initialize_redis(self):
        """Initialize Redis connection for pub/sub"""
        try:
            self.redis = aioredis.from_url(self.redis_url, decode_responses=True)
            
            # Start pub/sub listener
            self.pubsub_task = asyncio.create_task(self._redis_pubsub_listener())
            
            logger.info("Redis connection established for WebSocket pub/sub")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            # Continue without Redis (single-server mode)
    
    async def shutdown(self):
        """Clean shutdown of WebSocket server"""
        if self.pubsub_task:
            self.pubsub_task.cancel()
            
        if self.redis:
            await self.redis.close()
    
    def _register_handlers(self):
        """Register Socket.IO event handlers"""
        
        @self.sio.event
        async def connect(sid, environ, auth):
            """Handle new WebSocket connection"""
            logger.info(f"WebSocket connection attempt: {sid}")
            
            # Extract and verify JWT token from auth
            if not auth or 'token' not in auth:
                logger.warning(f"Connection rejected - no auth token: {sid}")
                return False
            
            try:
                # Verify JWT token
                payload = jwt.decode(auth['token'], SECRET_KEY, algorithms=[ALGORITHM])
                user_id = payload.get('sub')
                
                if not user_id:
                    logger.warning(f"Connection rejected - invalid token: {sid}")
                    return False
                
                # Store connection info
                await self.sio.save_session(sid, {
                    'user_id': user_id,
                    'username': payload.get('username', 'unknown'),
                    'roles': payload.get('roles', []),
                    'connected_at': datetime.utcnow().isoformat()
                })
                
                # Track connection
                if user_id not in self.connections:
                    self.connections[user_id] = set()
                self.connections[user_id].add(sid)
                
                # Join user's personal room
                await self.sio.enter_room(sid, f"user:{user_id}")
                
                # Send connection success
                await self.sio.emit('connected', {
                    'message': 'Connected to WebSocket server',
                    'user_id': user_id,
                    'session_id': sid
                }, room=sid)
                
                logger.info(f"WebSocket connected: {sid} (user: {user_id})")
                return True
                
            except JWTError as e:
                logger.warning(f"Connection rejected - JWT error: {e}")
                return False
            except Exception as e:
                logger.error(f"Connection error: {e}")
                return False
        
        @self.sio.event
        async def disconnect(sid):
            """Handle WebSocket disconnection"""
            session = await self.sio.get_session(sid)
            
            if session:
                user_id = session.get('user_id')
                
                # Remove from connection tracking
                if user_id and user_id in self.connections:
                    self.connections[user_id].discard(sid)
                    if not self.connections[user_id]:
                        del self.connections[user_id]
                
                # Remove from all rooms
                for room in list(self.room_connections.keys()):
                    if sid in self.room_connections[room]:
                        self.room_connections[room].discard(sid)
                        if not self.room_connections[room]:
                            del self.room_connections[room]
                
                logger.info(f"WebSocket disconnected: {sid} (user: {user_id})")
        
        @self.sio.event
        async def join_room(sid, data):
            """Join a specific room for updates"""
            session = await self.sio.get_session(sid)
            if not session:
                return {'error': 'Not authenticated'}
            
            room = data.get('room')
            if not room:
                return {'error': 'Room name required'}
            
            # Validate room access (e.g., check if user has access to this video)
            if room.startswith('video:'):
                video_id = room.split(':', 1)[1]
                # TODO: Check if user has access to this video
            
            # Join room
            await self.sio.enter_room(sid, room)
            
            # Track room connection
            if room not in self.room_connections:
                self.room_connections[room] = set()
            self.room_connections[room].add(sid)
            
            logger.info(f"Session {sid} joined room: {room}")
            
            return {'success': True, 'room': room}
        
        @self.sio.event
        async def leave_room(sid, data):
            """Leave a specific room"""
            room = data.get('room')
            if not room:
                return {'error': 'Room name required'}
            
            await self.sio.leave_room(sid, room)
            
            # Update room tracking
            if room in self.room_connections:
                self.room_connections[room].discard(sid)
                if not self.room_connections[room]:
                    del self.room_connections[room]
            
            logger.info(f"Session {sid} left room: {room}")
            
            return {'success': True, 'room': room}
        
        @self.sio.event
        async def ping(sid):
            """Handle ping for connection keep-alive"""
            await self.sio.emit('pong', {'timestamp': datetime.utcnow().isoformat()}, room=sid)
        
        # Register custom handlers
        self.handlers.register_handlers(self.sio)
    
    async def emit_progress(self, video_id: str, progress_data: Dict[str, Any]):
        """Emit video processing progress update"""
        room = f"video:{video_id}"
        
        # Add timestamp
        progress_data['timestamp'] = datetime.utcnow().isoformat()
        
        # Emit to room
        await self.sio.emit('video_progress', progress_data, room=room)
        
        # Also publish to Redis for multi-server setup
        if self.redis:
            await self.redis.publish('video_progress', json.dumps({
                'room': room,
                'data': progress_data
            }))
        
        logger.debug(f"Emitted progress for video {video_id}: {progress_data['status']} - {progress_data['progress_percent']}%")
    
    async def emit_to_user(self, user_id: str, event: str, data: Dict[str, Any]):
        """Emit event to specific user"""
        room = f"user:{user_id}"
        
        # Add timestamp
        data['timestamp'] = datetime.utcnow().isoformat()
        
        await self.sio.emit(event, data, room=room)
        
        # Also publish to Redis
        if self.redis:
            await self.redis.publish('user_event', json.dumps({
                'user_id': user_id,
                'event': event,
                'data': data
            }))
    
    async def broadcast(self, event: str, data: Dict[str, Any], room: Optional[str] = None):
        """Broadcast event to all connected clients or specific room"""
        data['timestamp'] = datetime.utcnow().isoformat()
        
        if room:
            await self.sio.emit(event, data, room=room)
        else:
            await self.sio.emit(event, data)
        
        # Publish to Redis
        if self.redis:
            await self.redis.publish('broadcast', json.dumps({
                'event': event,
                'data': data,
                'room': room
            }))
    
    async def _redis_pubsub_listener(self):
        """Listen for Redis pub/sub messages for multi-server coordination"""
        pubsub = None
        try:
            # Create separate connection for pub/sub
            redis_client = aioredis.from_url(self.redis_url, decode_responses=True)
            pubsub = redis_client.pubsub()
            
            # Subscribe to channels
            await pubsub.subscribe(
                'video_progress',
                'user_event', 
                'broadcast'
            )
            
            logger.info("Redis pub/sub listener started")
            
            # Listen for messages
            while True:
                try:
                    message = await pubsub.get_message(ignore_subscribe_messages=True)
                    
                    if message:
                        channel = message['channel']
                        data = json.loads(message['data'])
                        
                        # Handle different message types
                        if channel == 'video_progress':
                            await self.sio.emit('video_progress', data['data'], room=data['room'])
                        
                        elif channel == 'user_event':
                            room = f"user:{data['user_id']}"
                            await self.sio.emit(data['event'], data['data'], room=room)
                        
                        elif channel == 'broadcast':
                            if data.get('room'):
                                await self.sio.emit(data['event'], data['data'], room=data['room'])
                            else:
                                await self.sio.emit(data['event'], data['data'])
                    
                    await asyncio.sleep(0.01)  # Small delay to prevent tight loop
                
                except Exception as e:
                    logger.error(f"Error in pub/sub listener: {e}")
                    await asyncio.sleep(1)
                    
        except Exception as e:
            logger.error(f"Redis pub/sub listener crashed: {e}")
        finally:
            if pubsub:
                await pubsub.close()
    
    def get_app(self):
        """Get the Socket.IO wrapped FastAPI app"""
        return self.socket_app


# Global WebSocket server instance
websocket_server: Optional[WebSocketServer] = None


def initialize_websocket_server(app: FastAPI) -> WebSocketServer:
    """Initialize the global WebSocket server"""
    global websocket_server
    
    if websocket_server is None:
        websocket_server = WebSocketServer(app)
        
        # Add startup/shutdown handlers
        @app.on_event("startup")
        async def startup_websocket():
            await websocket_server.initialize_redis()
        
        @app.on_event("shutdown")
        async def shutdown_websocket():
            await websocket_server.shutdown()
    
    return websocket_server


def get_websocket_server() -> Optional[WebSocketServer]:
    """Get the global WebSocket server instance"""
    return websocket_server
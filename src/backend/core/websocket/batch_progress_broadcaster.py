"""
Simplified Progress Broadcasting System for FastAPI Integration
============================================================

Real-time WebSocket-based progress updates for video processing pipeline.

Features:
- WebSocket connection management
- Real-time progress broadcasting
- FastAPI integration
- Async/await pattern
"""

import asyncio
import json
import logging
from typing import Dict, Set, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass
from fastapi import WebSocket
import weakref

logger = logging.getLogger(__name__)

class ProgressEventType:
    """Event types for progress updates"""
    UPLOAD_STARTED = "upload_started"
    UPLOAD_PROGRESS = "upload_progress"
    UPLOAD_COMPLETED = "upload_completed"
    UPLOAD_FAILED = "upload_failed"
    JOB_STARTED = "job_started"
    JOB_PROGRESS = "job_progress"
    JOB_COMPLETED = "job_completed"
    JOB_FAILED = "job_failed"
    STAGE_STARTED = "stage_started"
    STAGE_PROGRESS = "stage_progress"
    STAGE_COMPLETED = "stage_completed"

@dataclass
class ProgressUpdate:
    """Data structure for progress updates"""
    event_type: str
    session_id: str
    timestamp: datetime
    data: Dict[str, Any]

class BatchProgressBroadcaster:
    """
    Simplified WebSocket broadcasting system for FastAPI integration
    """
    
    def __init__(self):
        """Initialize the broadcaster"""
        # Connection management using weak references to avoid memory leaks
        self.connections: Dict[str, weakref.ReferenceType] = {}
        self.subscriptions: Dict[str, Set[str]] = {}  # session_id -> set of connection_ids
        self.connection_lock = asyncio.Lock()
        
        # Statistics
        self.stats = {
            'total_connections': 0,
            'active_connections': 0,
            'messages_sent': 0,
            'errors': 0,
            'start_time': datetime.now()
        }
    
    async def subscribe(self, websocket: WebSocket, session_id: str):
        """Subscribe a WebSocket connection to session updates"""
        connection_id = f"{id(websocket)}"
        
        async with self.connection_lock:
            # Store weak reference to websocket
            self.connections[connection_id] = weakref.ref(websocket)
            
            # Add to subscriptions
            if session_id not in self.subscriptions:
                self.subscriptions[session_id] = set()
            self.subscriptions[session_id].add(connection_id)
            
            self.stats['total_connections'] += 1
            self.stats['active_connections'] = len(self.connections)
        
        logger.info(f"WebSocket subscribed to session {session_id}")
    
    async def unsubscribe(self, websocket: WebSocket, session_id: str):
        """Unsubscribe a WebSocket connection from session updates"""
        connection_id = f"{id(websocket)}"
        
        async with self.connection_lock:
            # Remove from connections
            if connection_id in self.connections:
                del self.connections[connection_id]
            
            # Remove from subscriptions
            if session_id in self.subscriptions:
                self.subscriptions[session_id].discard(connection_id)
                if not self.subscriptions[session_id]:
                    del self.subscriptions[session_id]
            
            self.stats['active_connections'] = len(self.connections)
        
        logger.info(f"WebSocket unsubscribed from session {session_id}")
    
    async def broadcast_progress(self, session_id: str, event_type: str, data: Dict[str, Any]):
        """Broadcast progress update to all subscribers of a session"""
        if session_id not in self.subscriptions:
            return
        
        message = {
            'type': event_type,
            'session_id': session_id,
            'timestamp': datetime.now().isoformat(),
            'data': data
        }
        
        # Get all connections for this session
        connection_ids = list(self.subscriptions[session_id])
        dead_connections = []
        
        for connection_id in connection_ids:
            if connection_id not in self.connections:
                dead_connections.append(connection_id)
                continue
            
            websocket_ref = self.connections[connection_id]
            websocket = websocket_ref()
            
            if websocket is None:
                dead_connections.append(connection_id)
                continue
            
            try:
                await websocket.send_json(message)
                self.stats['messages_sent'] += 1
            except Exception as e:
                logger.error(f"Error sending message to WebSocket: {e}")
                dead_connections.append(connection_id)
        
        # Clean up dead connections
        if dead_connections:
            async with self.connection_lock:
                for connection_id in dead_connections:
                    if connection_id in self.connections:
                        del self.connections[connection_id]
                    self.subscriptions[session_id].discard(connection_id)
                
                if not self.subscriptions[session_id]:
                    del self.subscriptions[session_id]
                
                self.stats['active_connections'] = len(self.connections)
    
    async def broadcast_to_all(self, event_type: str, data: Dict[str, Any]):
        """Broadcast message to all connected WebSockets"""
        message = {
            'type': event_type,
            'timestamp': datetime.now().isoformat(),
            'data': data
        }
        
        dead_connections = []
        
        for connection_id, websocket_ref in list(self.connections.items()):
            websocket = websocket_ref()
            
            if websocket is None:
                dead_connections.append(connection_id)
                continue
            
            try:
                await websocket.send_json(message)
                self.stats['messages_sent'] += 1
            except Exception as e:
                logger.error(f"Error broadcasting to WebSocket: {e}")
                dead_connections.append(connection_id)
        
        # Clean up dead connections
        if dead_connections:
            async with self.connection_lock:
                for connection_id in dead_connections:
                    if connection_id in self.connections:
                        del self.connections[connection_id]
                    
                    # Remove from all subscriptions
                    for session_id in list(self.subscriptions.keys()):
                        self.subscriptions[session_id].discard(connection_id)
                        if not self.subscriptions[session_id]:
                            del self.subscriptions[session_id]
                
                self.stats['active_connections'] = len(self.connections)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get broadcaster statistics"""
        return {
            **self.stats,
            'active_connections': len(self.connections),
            'active_sessions': len(self.subscriptions),
            'uptime_seconds': (datetime.now() - self.stats['start_time']).total_seconds()
        }


# Global instance
_progress_broadcaster = None

def get_progress_broadcaster() -> BatchProgressBroadcaster:
    """Get the global progress broadcaster instance"""
    global _progress_broadcaster
    if _progress_broadcaster is None:
        _progress_broadcaster = BatchProgressBroadcaster()
    return _progress_broadcaster
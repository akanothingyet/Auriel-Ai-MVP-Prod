"""
WebSocket event handlers for video processing
Handles custom events and business logic for real-time updates
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
import asyncio

import socketio

logger = logging.getLogger(__name__)


class WebSocketHandlers:
    """Custom WebSocket event handlers"""
    
    def __init__(self, websocket_server):
        self.ws_server = websocket_server
        self.active_subscriptions: Dict[str, Dict[str, Any]] = {}  # sid -> subscriptions
    
    def register_handlers(self, sio: socketio.AsyncServer):
        """Register custom Socket.IO event handlers"""
        
        @sio.event
        async def subscribe_video_progress(sid, data):
            """Subscribe to video processing progress updates"""
            session = await sio.get_session(sid)
            if not session:
                return {'error': 'Not authenticated'}
            
            video_id = data.get('video_id')
            if not video_id:
                return {'error': 'video_id required'}
            
            # Join video room
            room = f"video:{video_id}"
            await sio.enter_room(sid, room)
            
            # Track subscription
            if sid not in self.active_subscriptions:
                self.active_subscriptions[sid] = {}
            
            self.active_subscriptions[sid][video_id] = {
                'subscribed_at': datetime.utcnow().isoformat(),
                'room': room
            }
            
            # Send current status if available
            # from backend.core.video_processor import VideoProcessor
            # TODO: Get video processor instance properly
            # For now, just acknowledge subscription
            
            logger.info(f"Session {sid} subscribed to video {video_id}")
            
            return {
                'success': True,
                'video_id': video_id,
                'message': 'Subscribed to video progress updates'
            }
        
        @sio.event
        async def unsubscribe_video_progress(sid, data):
            """Unsubscribe from video processing progress updates"""
            video_id = data.get('video_id')
            if not video_id:
                return {'error': 'video_id required'}
            
            # Leave video room
            room = f"video:{video_id}"
            await sio.leave_room(sid, room)
            
            # Remove subscription tracking
            if sid in self.active_subscriptions and video_id in self.active_subscriptions[sid]:
                del self.active_subscriptions[sid][video_id]
            
            logger.info(f"Session {sid} unsubscribed from video {video_id}")
            
            return {
                'success': True,
                'video_id': video_id,
                'message': 'Unsubscribed from video progress updates'
            }
        
        @sio.event
        async def get_active_jobs(sid, data):
            """Get list of active video processing jobs for the user"""
            session = await sio.get_session(sid)
            if not session:
                return {'error': 'Not authenticated'}
            
            user_id = session.get('user_id')
            
            # TODO: Query active jobs from video processor or database
            # For now, return mock data
            active_jobs = []
            
            return {
                'success': True,
                'jobs': active_jobs,
                'count': len(active_jobs)
            }
        
        @sio.event
        async def cancel_processing(sid, data):
            """Cancel a video processing job"""
            session = await sio.get_session(sid)
            if not session:
                return {'error': 'Not authenticated'}
            
            video_id = data.get('video_id')
            if not video_id:
                return {'error': 'video_id required'}
            
            # TODO: Implement job cancellation logic
            # This would interact with the video processor to cancel the job
            
            # Emit cancellation event
            await self.ws_server.emit_progress(video_id, {
                'video_id': video_id,
                'status': 'cancelled',
                'progress_percent': 0,
                'current_step': 'Processing cancelled by user',
                'cancelled_by': session.get('username', 'unknown')
            })
            
            logger.info(f"Processing cancelled for video {video_id} by {session.get('username')}")
            
            return {
                'success': True,
                'video_id': video_id,
                'message': 'Processing cancelled'
            }
        
        @sio.event
        async def request_clip_preview(sid, data):
            """Request preview generation for a specific clip"""
            session = await sio.get_session(sid)
            if not session:
                return {'error': 'Not authenticated'}
            
            video_id = data.get('video_id')
            clip_id = data.get('clip_id')
            
            if not video_id or not clip_id:
                return {'error': 'video_id and clip_id required'}
            
            # TODO: Trigger preview generation
            # This would interact with the video processor
            
            # For now, acknowledge request
            await sio.emit('clip_preview_started', {
                'video_id': video_id,
                'clip_id': clip_id,
                'message': 'Preview generation started'
            }, room=sid)
            
            return {
                'success': True,
                'video_id': video_id,
                'clip_id': clip_id,
                'message': 'Preview generation requested'
            }
        
        @sio.event
        async def batch_operation(sid, data):
            """Handle batch operations on multiple videos/clips"""
            session = await sio.get_session(sid)
            if not session:
                return {'error': 'Not authenticated'}
            
            operation = data.get('operation')  # 'export', 'delete', 'process'
            items = data.get('items', [])  # List of video/clip IDs
            options = data.get('options', {})
            
            if not operation or not items:
                return {'error': 'operation and items required'}
            
            # Create batch job ID
            import uuid
            batch_id = str(uuid.uuid4())
            
            # Emit batch started event
            await self.ws_server.emit_to_user(session.get('user_id'), 'batch_started', {
                'batch_id': batch_id,
                'operation': operation,
                'total_items': len(items),
                'status': 'started'
            })
            
            # TODO: Process batch operation
            # This would be handled by a background task
            
            logger.info(f"Batch operation {operation} started: {batch_id} ({len(items)} items)")
            
            return {
                'success': True,
                'batch_id': batch_id,
                'operation': operation,
                'items_count': len(items),
                'message': f'Batch {operation} started'
            }
        
        @sio.event
        async def get_system_status(sid, data):
            """Get current system status and performance metrics"""
            session = await sio.get_session(sid)
            if not session:
                return {'error': 'Not authenticated'}
            
            # Check if user has admin role
            roles = session.get('roles', [])
            if 'admin' not in roles:
                return {'error': 'Admin access required'}
            
            # TODO: Gather actual system metrics
            status = {
                'status': 'operational',
                'active_connections': len(self.ws_server.connections),
                'active_rooms': len(self.ws_server.room_connections),
                'processing_queue': 0,  # TODO: Get from video processor
                'system_load': 0.65,
                'memory_usage': 0.45,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            return {
                'success': True,
                'system': status
            }
        
        @sio.event
        async def heartbeat(sid, data):
            """Handle heartbeat to keep connection alive"""
            # Update last activity timestamp
            session = await sio.get_session(sid)
            if session:
                session['last_heartbeat'] = datetime.utcnow().isoformat()
                await sio.save_session(sid, session)
            
            # Send heartbeat response
            await sio.emit('heartbeat_ack', {
                'timestamp': datetime.utcnow().isoformat()
            }, room=sid)
            
            return {'success': True}


class VideoProcessingEventEmitter:
    """Helper class to emit video processing events from the video processor"""
    
    def __init__(self):
        self._ws_server = None
    
    def set_websocket_server(self, ws_server):
        """Set the WebSocket server instance"""
        self._ws_server = ws_server
    
    async def emit_progress(self, video_id: str, status: str, progress_percent: float, 
                          current_step: str, **kwargs):
        """Emit video processing progress update"""
        if not self._ws_server:
            logger.warning("WebSocket server not initialized - skipping progress update")
            return
        
        progress_data = {
            'video_id': video_id,
            'status': status,
            'progress_percent': progress_percent,
            'current_step': current_step,
            **kwargs
        }
        
        await self._ws_server.emit_progress(video_id, progress_data)
    
    async def emit_completed(self, video_id: str, result: Dict[str, Any]):
        """Emit video processing completion event"""
        if not self._ws_server:
            return
        
        await self._ws_server.emit_progress(video_id, {
            'video_id': video_id,
            'status': 'completed',
            'progress_percent': 100,
            'current_step': 'Processing completed',
            'result': result
        })
        
        # Also emit a separate completion event
        await self._ws_server.broadcast('video_completed', {
            'video_id': video_id,
            'result': result
        }, room=f"video:{video_id}")
    
    async def emit_error(self, video_id: str, error: str, details: Optional[Dict] = None):
        """Emit video processing error event"""
        if not self._ws_server:
            return
        
        await self._ws_server.emit_progress(video_id, {
            'video_id': video_id,
            'status': 'failed',
            'progress_percent': 0,
            'current_step': 'Processing failed',
            'error': error,
            'details': details or {}
        })
    
    async def emit_clip_ready(self, video_id: str, clip_info: Dict[str, Any]):
        """Emit event when a clip is ready"""
        if not self._ws_server:
            return
        
        await self._ws_server.broadcast('clip_ready', {
            'video_id': video_id,
            'clip': clip_info
        }, room=f"video:{video_id}")
    
    async def emit_batch_update(self, batch_id: str, progress: int, total: int, 
                               current_item: Optional[str] = None):
        """Emit batch operation progress update"""
        if not self._ws_server:
            return
        
        await self._ws_server.broadcast('batch_progress', {
            'batch_id': batch_id,
            'progress': progress,
            'total': total,
            'percent': (progress / total * 100) if total > 0 else 0,
            'current_item': current_item
        })


# Global event emitter instance
event_emitter = VideoProcessingEventEmitter()
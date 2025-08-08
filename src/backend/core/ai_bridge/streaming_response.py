"""
Streaming Response System - Checkpoint 12.2.2
==============================================

Real-time streaming response system for AI processing with WebSocket connections,
partial result delivery, and client-side result aggregation support.
"""

import asyncio
import logging
import json
import time
import uuid
import websockets
from typing import Dict, Any, Optional, List, Callable, Set, Union, AsyncGenerator
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum
import threading
from collections import defaultdict
import weakref

logger = logging.getLogger(__name__)


class MessageType(Enum):
    """WebSocket message types."""
    PROGRESS_UPDATE = "progress_update"
    PARTIAL_RESULT = "partial_result"
    CHUNK_COMPLETED = "chunk_completed"
    JOB_STATUS = "job_status"
    ERROR = "error"
    HEARTBEAT = "heartbeat"
    SUBSCRIPTION = "subscription"
    UNSUBSCRIPTION = "unsubscription"
    AGGREGATED_RESULT = "aggregated_result"
    FINAL_RESULT = "final_result"


class JobStatus(Enum):
    """Job processing status."""
    QUEUED = "queued"
    STARTING = "starting"
    ANALYZING = "analyzing"
    CHUNKING = "chunking"
    PROCESSING = "processing"
    AGGREGATING = "aggregating"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class StreamingMessage:
    """WebSocket streaming message."""
    message_id: str
    message_type: MessageType
    job_id: str
    timestamp: str
    data: Dict[str, Any]
    client_id: Optional[str] = None
    
    def __post_init__(self):
        if not self.message_id:
            self.message_id = str(uuid.uuid4())
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = asdict(self)
        result['message_type'] = self.message_type.value
        return result
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict())


@dataclass
class ProgressUpdate:
    """Progress update information."""
    progress_percent: float
    current_stage: str
    stage_progress: float
    completed_chunks: int
    total_chunks: int
    estimated_time_remaining_seconds: Optional[int] = None
    current_chunk_id: Optional[str] = None
    processing_rate_chunks_per_second: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class PartialResult:
    """Partial result from AI processing."""
    chunk_id: str
    chunk_index: int
    processing_time_ms: int
    result_data: Dict[str, Any]
    confidence_score: Optional[float] = None
    quality_metrics: Optional[Dict[str, float]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class ClientConnection:
    """Represents a WebSocket client connection."""
    
    def __init__(self, websocket, client_id: str):
        self.websocket = websocket
        self.client_id = client_id
        self.connected_at = datetime.utcnow()
        self.subscriptions: Set[str] = set()  # Job IDs this client is subscribed to
        self.last_heartbeat = datetime.utcnow()
        self.message_count = 0
        self.is_active = True
    
    async def send_message(self, message: StreamingMessage):
        """Send message to client."""
        try:
            await self.websocket.send(message.to_json())
            self.message_count += 1
            logger.debug(f"Sent message to client {self.client_id}: {message.message_type.value}")
        except Exception as e:
            logger.error(f"Failed to send message to client {self.client_id}: {e}")
            self.is_active = False
            raise
    
    def subscribe_to_job(self, job_id: str):
        """Subscribe client to job updates."""
        self.subscriptions.add(job_id)
        logger.info(f"Client {self.client_id} subscribed to job {job_id}")
    
    def unsubscribe_from_job(self, job_id: str):
        """Unsubscribe client from job updates."""
        self.subscriptions.discard(job_id)
        logger.info(f"Client {self.client_id} unsubscribed from job {job_id}")
    
    def is_subscribed_to_job(self, job_id: str) -> bool:
        """Check if client is subscribed to job."""
        return job_id in self.subscriptions


class StreamingServer:
    """WebSocket server for streaming AI processing results."""
    
    def __init__(self, host: str = "localhost", port: int = 8765):
        self.host = host
        self.port = port
        self.clients: Dict[str, ClientConnection] = {}
        self.job_subscribers: Dict[str, Set[str]] = defaultdict(set)  # job_id -> client_ids
        self.server = None
        self.running = False
        self.heartbeat_task = None
        
        # Message buffering for disconnected clients
        self.message_buffer: Dict[str, List[StreamingMessage]] = defaultdict(list)
        self.max_buffer_size = 100
        
        # Statistics
        self.stats = {
            'total_connections': 0,
            'active_connections': 0,
            'messages_sent': 0,
            'failed_sends': 0,
            'jobs_streamed': 0
        }
        
        logger.info(f"Streaming server initialized on {host}:{port}")
    
    async def start(self):
        """Start the WebSocket server."""
        if self.running:
            return
        
        logger.info(f"Starting streaming server on {self.host}:{self.port}")
        
        self.server = await websockets.serve(
            self.handle_client_connection,
            self.host,
            self.port,
            ping_interval=30,
            ping_timeout=10
        )
        
        self.running = True
        
        # Start heartbeat task
        self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        
        logger.info("Streaming server started successfully")
    
    async def stop(self):
        """Stop the WebSocket server."""
        if not self.running:
            return
        
        logger.info("Stopping streaming server")
        
        self.running = False
        
        # Cancel heartbeat task
        if self.heartbeat_task:
            self.heartbeat_task.cancel()
            try:
                await self.heartbeat_task
            except asyncio.CancelledError:
                pass
        
        # Close all client connections
        for client in list(self.clients.values()):
            try:
                await client.websocket.close()
            except Exception:
                pass
        
        self.clients.clear()
        
        # Stop server
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        
        logger.info("Streaming server stopped")
    
    async def handle_client_connection(self, websocket, path):
        """Handle new client connection."""
        client_id = str(uuid.uuid4())
        client = ClientConnection(websocket, client_id)
        
        self.clients[client_id] = client
        self.stats['total_connections'] += 1
        self.stats['active_connections'] += 1
        
        logger.info(f"New client connected: {client_id}")
        
        try:
            # Send welcome message
            welcome_message = StreamingMessage(
                message_id=str(uuid.uuid4()),
                message_type=MessageType.JOB_STATUS,
                job_id="system",
                timestamp=datetime.utcnow().isoformat(),
                data={
                    'status': 'connected',
                    'client_id': client_id,
                    'server_info': {
                        'version': '1.0.0',
                        'supported_features': ['streaming', 'partial_results', 'progress_tracking']
                    }
                },
                client_id=client_id
            )
            
            await client.send_message(welcome_message)
            
            # Handle incoming messages
            async for message in websocket:
                try:
                    await self._handle_client_message(client, message)
                except Exception as e:
                    logger.error(f"Error handling message from client {client_id}: {e}")
                    error_message = StreamingMessage(
                        message_id=str(uuid.uuid4()),
                        message_type=MessageType.ERROR,
                        job_id="system",
                        timestamp=datetime.utcnow().isoformat(),
                        data={'error': str(e)},
                        client_id=client_id
                    )
                    await client.send_message(error_message)
        
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Client {client_id} disconnected")
        except Exception as e:
            logger.error(f"Error handling client {client_id}: {e}")
        finally:
            # Cleanup client
            if client_id in self.clients:
                del self.clients[client_id]
                self.stats['active_connections'] -= 1
            
            # Remove from job subscriptions
            for job_id, subscribers in self.job_subscribers.items():
                subscribers.discard(client_id)
    
    async def _handle_client_message(self, client: ClientConnection, message: str):
        """Handle message from client."""
        try:
            data = json.loads(message)
            message_type = data.get('type')
            
            if message_type == 'subscribe':
                job_id = data.get('job_id')
                if job_id:
                    client.subscribe_to_job(job_id)
                    self.job_subscribers[job_id].add(client.client_id)
                    
                    # Send buffered messages if any
                    await self._send_buffered_messages(client, job_id)
            
            elif message_type == 'unsubscribe':
                job_id = data.get('job_id')
                if job_id:
                    client.unsubscribe_from_job(job_id)
                    self.job_subscribers[job_id].discard(client.client_id)
            
            elif message_type == 'heartbeat':
                client.last_heartbeat = datetime.utcnow()
                # Echo heartbeat back
                heartbeat_message = StreamingMessage(
                    message_id=str(uuid.uuid4()),
                    message_type=MessageType.HEARTBEAT,
                    job_id="system",
                    timestamp=datetime.utcnow().isoformat(),
                    data={'pong': True},
                    client_id=client.client_id
                )
                await client.send_message(heartbeat_message)
            
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON from client {client.client_id}")
        except Exception as e:
            logger.error(f"Error processing client message: {e}")
    
    async def _send_buffered_messages(self, client: ClientConnection, job_id: str):
        """Send buffered messages to newly subscribed client."""
        buffered_messages = self.message_buffer.get(job_id, [])
        
        for message in buffered_messages:
            try:
                await client.send_message(message)
            except Exception as e:
                logger.error(f"Failed to send buffered message: {e}")
                break
    
    async def _heartbeat_loop(self):
        """Send periodic heartbeats and check client health."""
        while self.running:
            try:
                current_time = datetime.utcnow()
                disconnected_clients = []
                
                for client_id, client in self.clients.items():
                    # Check if client is stale (no heartbeat for 2 minutes)
                    if (current_time - client.last_heartbeat).total_seconds() > 120:
                        disconnected_clients.append(client_id)
                        continue
                    
                    # Send heartbeat
                    try:
                        heartbeat_message = StreamingMessage(
                            message_id=str(uuid.uuid4()),
                            message_type=MessageType.HEARTBEAT,
                            job_id="system",
                            timestamp=current_time.isoformat(),
                            data={'ping': True}
                        )
                        await client.send_message(heartbeat_message)
                    except Exception:
                        disconnected_clients.append(client_id)
                
                # Remove disconnected clients
                for client_id in disconnected_clients:
                    if client_id in self.clients:
                        logger.info(f"Removing stale client: {client_id}")
                        del self.clients[client_id]
                        self.stats['active_connections'] -= 1
                
                await asyncio.sleep(30)  # Heartbeat every 30 seconds
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}")
                await asyncio.sleep(5)
    
    async def broadcast_to_job_subscribers(self, job_id: str, message: StreamingMessage):
        """Broadcast message to all subscribers of a job."""
        if job_id not in self.job_subscribers:
            # Buffer message for future subscribers
            self._buffer_message(job_id, message)
            return
        
        subscribers = self.job_subscribers[job_id].copy()
        failed_clients = []
        
        for client_id in subscribers:
            client = self.clients.get(client_id)
            if not client or not client.is_active:
                failed_clients.append(client_id)
                continue
            
            try:
                await client.send_message(message)
                self.stats['messages_sent'] += 1
            except Exception as e:
                logger.error(f"Failed to send message to client {client_id}: {e}")
                failed_clients.append(client_id)
                self.stats['failed_sends'] += 1
        
        # Remove failed clients
        for client_id in failed_clients:
            if client_id in self.clients:
                del self.clients[client_id]
                self.stats['active_connections'] -= 1
            self.job_subscribers[job_id].discard(client_id)
        
        # Buffer message for future subscribers
        self._buffer_message(job_id, message)
    
    def _buffer_message(self, job_id: str, message: StreamingMessage):
        """Buffer message for future subscribers."""
        buffer = self.message_buffer[job_id]
        buffer.append(message)
        
        # Keep only recent messages
        if len(buffer) > self.max_buffer_size:
            self.message_buffer[job_id] = buffer[-self.max_buffer_size:]
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics."""
        return {
            **self.stats,
            'active_jobs': len(self.job_subscribers),
            'total_subscriptions': sum(len(subs) for subs in self.job_subscribers.values()),
            'buffer_size': sum(len(msgs) for msgs in self.message_buffer.values())
        }


class StreamingResultHandler:
    """Handles streaming of AI processing results."""
    
    def __init__(self, streaming_server: StreamingServer):
        self.streaming_server = streaming_server
        self.active_jobs: Dict[str, Dict[str, Any]] = {}
        
        # Result aggregation
        self.partial_results: Dict[str, List[PartialResult]] = defaultdict(list)
        self.progress_trackers: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Streaming result handler initialized")
    
    async def start_job_streaming(self, job_id: str, job_info: Dict[str, Any]):
        """Start streaming for a new job."""
        self.active_jobs[job_id] = {
            'job_id': job_id,
            'started_at': datetime.utcnow().isoformat(),
            'status': JobStatus.STARTING,
            'total_chunks': job_info.get('total_chunks', 0),
            'completed_chunks': 0,
            'progress_percent': 0.0,
            **job_info
        }
        
        self.progress_trackers[job_id] = {
            'start_time': time.time(),
            'stage_start_time': time.time(),
            'completed_chunks': 0,
            'total_chunks': job_info.get('total_chunks', 0)
        }
        
        # Send job started message
        message = StreamingMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.JOB_STATUS,
            job_id=job_id,
            timestamp=datetime.utcnow().isoformat(),
            data={
                'status': JobStatus.STARTING.value,
                'job_info': job_info
            }
        )
        
        await self.streaming_server.broadcast_to_job_subscribers(job_id, message)
        self.streaming_server.stats['jobs_streamed'] += 1
        
        logger.info(f"Started streaming for job {job_id}")
    
    async def update_progress(self, 
                            job_id: str, 
                            progress_percent: float, 
                            stage: str,
                            **kwargs):
        """Update job progress."""
        if job_id not in self.active_jobs:
            return
        
        job_info = self.active_jobs[job_id]
        tracker = self.progress_trackers[job_id]
        
        job_info['progress_percent'] = progress_percent
        job_info['current_stage'] = stage
        
        # Calculate processing rate and ETA
        current_time = time.time()
        elapsed_time = current_time - tracker['start_time']
        
        processing_rate = None
        eta_seconds = None
        
        if tracker['completed_chunks'] > 0 and elapsed_time > 0:
            processing_rate = tracker['completed_chunks'] / elapsed_time
            if processing_rate > 0:
                remaining_chunks = tracker['total_chunks'] - tracker['completed_chunks']
                eta_seconds = int(remaining_chunks / processing_rate)
        
        progress_update = ProgressUpdate(
            progress_percent=progress_percent,
            current_stage=stage,
            stage_progress=kwargs.get('stage_progress', 0.0),
            completed_chunks=tracker['completed_chunks'],
            total_chunks=tracker['total_chunks'],
            estimated_time_remaining_seconds=eta_seconds,
            current_chunk_id=kwargs.get('current_chunk_id'),
            processing_rate_chunks_per_second=processing_rate
        )
        
        message = StreamingMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.PROGRESS_UPDATE,
            job_id=job_id,
            timestamp=datetime.utcnow().isoformat(),
            data=progress_update.to_dict()
        )
        
        await self.streaming_server.broadcast_to_job_subscribers(job_id, message)
    
    async def send_partial_result(self, 
                                job_id: str, 
                                chunk_id: str, 
                                chunk_index: int,
                                result_data: Dict[str, Any],
                                processing_time_ms: int,
                                **kwargs):
        """Send partial result from chunk processing."""
        if job_id not in self.active_jobs:
            return
        
        partial_result = PartialResult(
            chunk_id=chunk_id,
            chunk_index=chunk_index,
            processing_time_ms=processing_time_ms,
            result_data=result_data,
            confidence_score=kwargs.get('confidence_score'),
            quality_metrics=kwargs.get('quality_metrics')
        )
        
        # Store for aggregation
        self.partial_results[job_id].append(partial_result)
        
        # Update progress tracking
        tracker = self.progress_trackers[job_id]
        tracker['completed_chunks'] += 1
        
        # Send partial result message
        message = StreamingMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.PARTIAL_RESULT,
            job_id=job_id,
            timestamp=datetime.utcnow().isoformat(),
            data=partial_result.to_dict()
        )
        
        await self.streaming_server.broadcast_to_job_subscribers(job_id, message)
        
        # Send chunk completed message
        chunk_message = StreamingMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.CHUNK_COMPLETED,
            job_id=job_id,
            timestamp=datetime.utcnow().isoformat(),
            data={
                'chunk_id': chunk_id,
                'chunk_index': chunk_index,
                'completed_chunks': tracker['completed_chunks'],
                'total_chunks': tracker['total_chunks']
            }
        )
        
        await self.streaming_server.broadcast_to_job_subscribers(job_id, chunk_message)
    
    async def send_aggregated_result(self, job_id: str, aggregated_data: Dict[str, Any]):
        """Send aggregated intermediate result."""
        if job_id not in self.active_jobs:
            return
        
        message = StreamingMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.AGGREGATED_RESULT,
            job_id=job_id,
            timestamp=datetime.utcnow().isoformat(),
            data={
                'aggregated_result': aggregated_data,
                'partial_results_count': len(self.partial_results.get(job_id, [])),
                'aggregation_timestamp': datetime.utcnow().isoformat()
            }
        )
        
        await self.streaming_server.broadcast_to_job_subscribers(job_id, message)
    
    async def complete_job(self, job_id: str, final_result: Dict[str, Any]):
        """Complete job and send final result."""
        if job_id not in self.active_jobs:
            return
        
        job_info = self.active_jobs[job_id]
        job_info['status'] = JobStatus.COMPLETED
        job_info['completed_at'] = datetime.utcnow().isoformat()
        job_info['progress_percent'] = 100.0
        
        # Calculate total processing time
        tracker = self.progress_trackers[job_id]
        total_time = time.time() - tracker['start_time']
        
        message = StreamingMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.FINAL_RESULT,
            job_id=job_id,
            timestamp=datetime.utcnow().isoformat(),
            data={
                'final_result': final_result,
                'job_summary': {
                    'total_processing_time_seconds': total_time,
                    'total_chunks': tracker['total_chunks'],
                    'completed_chunks': tracker['completed_chunks'],
                    'success_rate': tracker['completed_chunks'] / max(1, tracker['total_chunks'])
                },
                'partial_results_count': len(self.partial_results.get(job_id, []))
            }
        )
        
        await self.streaming_server.broadcast_to_job_subscribers(job_id, message)
        
        # Cleanup job data
        self._cleanup_job(job_id)
        
        logger.info(f"Job {job_id} completed in {total_time:.2f}s")
    
    async def fail_job(self, job_id: str, error: str, partial_results: bool = False):
        """Mark job as failed and send error."""
        if job_id not in self.active_jobs:
            return
        
        job_info = self.active_jobs[job_id]
        job_info['status'] = JobStatus.FAILED
        job_info['error'] = error
        job_info['failed_at'] = datetime.utcnow().isoformat()
        
        error_data = {
            'error': error,
            'job_id': job_id,
            'failed_at': job_info['failed_at']
        }
        
        # Include partial results if available
        if partial_results and job_id in self.partial_results:
            error_data['partial_results'] = [
                result.to_dict() for result in self.partial_results[job_id]
            ]
        
        message = StreamingMessage(
            message_id=str(uuid.uuid4()),
            message_type=MessageType.ERROR,
            job_id=job_id,
            timestamp=datetime.utcnow().isoformat(),
            data=error_data
        )
        
        await self.streaming_server.broadcast_to_job_subscribers(job_id, message)
        
        # Cleanup job data
        self._cleanup_job(job_id)
        
        logger.error(f"Job {job_id} failed: {error}")
    
    def _cleanup_job(self, job_id: str):
        """Clean up job data."""
        self.active_jobs.pop(job_id, None)
        self.partial_results.pop(job_id, None)
        self.progress_trackers.pop(job_id, None)
    
    def get_active_jobs(self) -> Dict[str, Dict[str, Any]]:
        """Get information about active jobs."""
        return self.active_jobs.copy()
    
    def get_job_partial_results(self, job_id: str) -> List[Dict[str, Any]]:
        """Get partial results for a job."""
        results = self.partial_results.get(job_id, [])
        return [result.to_dict() for result in results]


# Integration with chunked processor
class StreamingChunkedProcessor:
    """Chunked processor with streaming support."""
    
    def __init__(self, 
                 streaming_handler: StreamingResultHandler,
                 max_concurrent_chunks: int = 4):
        self.streaming_handler = streaming_handler
        self.max_concurrent_chunks = max_concurrent_chunks
        
        from .chunked_processor import ChunkedVideoProcessor
        self.processor = ChunkedVideoProcessor(
            max_concurrent_chunks=max_concurrent_chunks
        )
    
    async def process_video_with_streaming(self,
                                         video_id: str,
                                         video_path: str,
                                         processing_function: Callable,
                                         **kwargs) -> Dict[str, Any]:
        """Process video with real-time streaming."""
        
        job_id = f"video_{video_id}_{int(time.time())}"
        
        # Custom progress callback for streaming
        async def streaming_progress_callback(progress: float, stage: str):
            await self.streaming_handler.update_progress(
                job_id=job_id,
                progress_percent=progress * 100,
                stage=stage
            )
        
        # Custom processing function wrapper
        original_function = processing_function
        
        async def streaming_processing_wrapper(**proc_kwargs):
            # Execute original function
            if asyncio.iscoroutinefunction(original_function):
                result = await original_function(**proc_kwargs)
            else:
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(None, lambda: original_function(**proc_kwargs))
            
            # Send partial result
            chunk_info = proc_kwargs.get('chunk_info', {})
            if chunk_info:
                await self.streaming_handler.send_partial_result(
                    job_id=job_id,
                    chunk_id=chunk_info.get('chunk_id', 'unknown'),
                    chunk_index=chunk_info.get('chunk_index', 0),
                    result_data=result,
                    processing_time_ms=proc_kwargs.get('processing_time_ms', 0)
                )
            
            return result
        
        try:
            # Start job streaming
            await self.streaming_handler.start_job_streaming(job_id, {
                'video_id': video_id,
                'video_path': video_path,
                'processing_type': 'chunked_video_processing'
            })
            
            # Process video with streaming callbacks
            result = await self.processor.process_video(
                video_id=video_id,
                video_path=video_path,
                processing_function=streaming_processing_wrapper,
                progress_callback=streaming_progress_callback,
                **kwargs
            )
            
            # Send final result
            if result.get('success', False):
                await self.streaming_handler.complete_job(job_id, result)
            else:
                await self.streaming_handler.fail_job(
                    job_id, 
                    result.get('error', 'Unknown error'),
                    partial_results=True
                )
            
            return result
            
        except Exception as e:
            await self.streaming_handler.fail_job(job_id, str(e), partial_results=True)
            raise


# Utility functions
async def create_streaming_system(host: str = "localhost", port: int = 8765) -> tuple:
    """Create and start streaming system components."""
    server = StreamingServer(host, port)
    await server.start()
    
    handler = StreamingResultHandler(server)
    processor = StreamingChunkedProcessor(handler)
    
    return server, handler, processor


async def process_video_with_streaming(video_path: str,
                                     processing_function: Callable,
                                     streaming_host: str = "localhost",
                                     streaming_port: int = 8765,
                                     **kwargs) -> Dict[str, Any]:
    """
    Convenience function to process video with streaming.
    
    Args:
        video_path: Path to video file
        processing_function: AI processing function
        streaming_host: WebSocket server host
        streaming_port: WebSocket server port
        **kwargs: Additional processing arguments
    
    Returns:
        Processing result dictionary
    """
    
    server, handler, processor = await create_streaming_system(streaming_host, streaming_port)
    
    try:
        import hashlib
        video_id = hashlib.md5(video_path.encode()).hexdigest()[:16]
        
        result = await processor.process_video_with_streaming(
            video_id=video_id,
            video_path=video_path,
            processing_function=processing_function,
            **kwargs
        )
        
        return result
        
    finally:
        await server.stop()
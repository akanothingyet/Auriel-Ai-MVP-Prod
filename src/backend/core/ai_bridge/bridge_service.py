"""
AI Bridge Service - Checkpoint 12.1.2
=====================================

HTTP/WebSocket bridge service that connects Edge Functions to Python AI models.
Handles request routing, load balancing, and real-time communication.
"""

import asyncio
import logging
import time
import json
import traceback
from typing import Dict, Any, Optional, List, Callable, Set
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import threading
from dataclasses import asdict

import tornado.web
import tornado.websocket
import tornado.ioloop
import tornado.httpserver
from tornado.concurrent import run_on_executor
import redis.asyncio as redis

from .protocol import (
    AIBridgeProtocol, AIRequestMessage, AIResponseMessage, 
    StatusUpdateMessage, ErrorMessage, AIOperationType,
    ProcessingMode, Priority
)

logger = logging.getLogger(__name__)


class AIBridgeHandler(tornado.web.RequestHandler):
    """Base handler for AI bridge HTTP requests."""
    
    def set_default_headers(self):
        """Set CORS headers."""
        self.set_header("Access-Control-Allow-Origin", "*")
        self.set_header("Access-Control-Allow-Headers", 
                       "authorization, x-client-info, apikey, content-type")
        self.set_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.set_header("Content-Type", "application/json")
    
    def options(self):
        """Handle preflight OPTIONS requests."""
        self.set_status(200)
        self.finish()
    
    def write_error(self, status_code: int, **kwargs):
        """Custom error response format."""
        error_message = "Internal server error"
        if "exc_info" in kwargs:
            error_message = str(kwargs["exc_info"][1])
        
        error_response = {
            "error": error_message,
            "status_code": status_code,
            "timestamp": datetime.utcnow().isoformat()
        }
        self.write(error_response)


class HealthHandler(AIBridgeHandler):
    """Health check endpoint."""
    
    async def get(self):
        """Return service health status."""
        health_data = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "models_loaded": len(self.application.model_manager.loaded_models),
            "active_connections": len(self.application.websocket_connections),
            "queue_size": await self.application.job_queue.get_queue_size()
        }
        self.write(health_data)


class AIProcessingHandler(AIBridgeHandler):
    """Main AI processing endpoint."""
    
    executor = ThreadPoolExecutor(max_workers=20)
    
    async def post(self):
        """Handle AI processing requests."""
        start_time = time.time()
        request_data = None
        
        try:
            # Parse request
            request_data = json.loads(self.request.body)
            ai_request = AIRequestMessage.from_dict(request_data)
            
            # Validate request
            validation_error = AIBridgeProtocol.validate_request(ai_request)
            if validation_error:
                error_msg = ErrorMessage(
                    request_id=ai_request.request_id,
                    error_code="VALIDATION_ERROR", 
                    error_message=validation_error,
                    error_type="validation"
                )
                self.set_status(400)
                self.write(error_msg.to_dict())
                return
            
            # Route based on processing mode
            if ai_request.mode == ProcessingMode.ASYNC:
                # Queue for async processing
                job_id = await self.application.job_queue.enqueue_job(ai_request)
                response = AIResponseMessage(
                    request_id=ai_request.request_id,
                    success=True,
                    data={"job_id": job_id, "status": "queued"}
                )
                self.set_status(202)  # Accepted
                self.write(response.to_dict())
                
            elif ai_request.mode == ProcessingMode.STREAM:
                # Handle streaming via WebSocket (redirect to WS endpoint)
                response = AIResponseMessage(
                    request_id=ai_request.request_id,
                    success=True,
                    data={
                        "message": "Use WebSocket endpoint for streaming",
                        "websocket_url": f"ws://localhost:8765/ws?request_id={ai_request.request_id}"
                    }
                )
                self.write(response.to_dict())
                
            else:
                # Synchronous processing
                result = await self.process_ai_request(ai_request)
                processing_time = int((time.time() - start_time) * 1000)
                
                response = AIResponseMessage(
                    request_id=ai_request.request_id,
                    success=True,
                    data=result,
                    processing_time_ms=processing_time
                )
                self.write(response.to_dict())
                
        except json.JSONDecodeError:
            error_msg = ErrorMessage(
                request_id=request_data.get("request_id", "unknown") if request_data else "unknown",
                error_code="VALIDATION_ERROR",
                error_message="Invalid JSON format",
                error_type="validation"
            )
            self.set_status(400)
            self.write(error_msg.to_dict())
            
        except Exception as e:
            logger.error(f"Error processing AI request: {e}", exc_info=True)
            error_msg = ErrorMessage(
                request_id=request_data.get("request_id", "unknown") if request_data else "unknown",
                error_code="PROCESSING_ERROR",
                error_message=str(e),
                error_type="processing"
            )
            self.set_status(500)
            self.write(error_msg.to_dict())
    
    @run_on_executor
    def process_ai_request(self, request: AIRequestMessage) -> Dict[str, Any]:
        """Process AI request synchronously in thread pool."""
        try:
            # Route to appropriate AI model
            model_manager = self.application.model_manager
            
            if request.operation == AIOperationType.PREDICT_VIRAL_SCORE:
                return model_manager.predict_viral_score(request.data)
                
            elif request.operation == AIOperationType.RECOGNIZE_PATTERNS:
                return model_manager.recognize_patterns(request.data)
                
            elif request.operation == AIOperationType.MODERATE_CONTENT:
                return model_manager.moderate_content(request.data)
                
            elif request.operation == AIOperationType.PROCESS_VIDEO:
                return model_manager.process_video(request.data)
                
            else:
                raise ValueError(f"Unsupported operation: {request.operation}")
                
        except Exception as e:
            logger.error(f"Error in AI processing: {e}", exc_info=True)
            raise


class JobStatusHandler(AIBridgeHandler):
    """Handler for checking async job status."""
    
    async def get(self, job_id: str):
        """Get status of async job."""
        try:
            job_status = await self.application.job_queue.get_job_status(job_id)
            if job_status:
                self.write(job_status)
            else:
                self.set_status(404)
                self.write({"error": "Job not found"})
                
        except Exception as e:
            logger.error(f"Error getting job status: {e}")
            self.set_status(500)
            self.write({"error": str(e)})


class AIWebSocketHandler(tornado.websocket.WebSocketHandler):
    """WebSocket handler for real-time AI communication."""
    
    def check_origin(self, origin):
        """Allow all origins for development."""
        return True
    
    def open(self):
        """Handle WebSocket connection."""
        self.request_id = self.get_argument("request_id", None)
        logger.info(f"WebSocket connection opened for request: {self.request_id}")
        
        # Add to active connections
        self.application.websocket_connections.add(self)
        
        # Send welcome message
        welcome_msg = {
            "type": "connect",
            "message": "WebSocket connected",
            "request_id": self.request_id,
            "timestamp": datetime.utcnow().isoformat()
        }
        self.write_message(json.dumps(welcome_msg))
    
    def on_close(self):
        """Handle WebSocket disconnection."""
        logger.info(f"WebSocket connection closed for request: {self.request_id}")
        self.application.websocket_connections.discard(self)
    
    async def on_message(self, message):
        """Handle incoming WebSocket messages."""
        try:
            data = json.loads(message)
            msg_type = data.get("type")
            
            if msg_type == "ai_request":
                # Process streaming AI request
                ai_request = AIRequestMessage.from_dict(data["request"])
                ai_request.mode = ProcessingMode.STREAM
                
                # Start streaming processing
                asyncio.create_task(self.process_streaming_request(ai_request))
                
            elif msg_type == "ping":
                # Respond to ping with pong
                pong_msg = {
                    "type": "pong",
                    "timestamp": datetime.utcnow().isoformat()
                }
                self.write_message(json.dumps(pong_msg))
            
        except Exception as e:
            logger.error(f"Error handling WebSocket message: {e}")
            error_msg = {
                "type": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
            self.write_message(json.dumps(error_msg))
    
    async def process_streaming_request(self, request: AIRequestMessage):
        """Process AI request with streaming updates."""
        try:
            # Send processing started message
            start_msg = {
                "type": "status_update",
                "request_id": request.request_id,
                "status": "processing",
                "progress": 0.0,
                "timestamp": datetime.utcnow().isoformat()
            }
            self.write_message(json.dumps(start_msg))
            
            # Process in thread pool with progress updates
            def progress_callback(progress: float, step: str):
                update_msg = {
                    "type": "status_update",
                    "request_id": request.request_id,
                    "status": "processing",
                    "progress": progress,
                    "current_step": step,
                    "timestamp": datetime.utcnow().isoformat()
                }
                asyncio.create_task(self.safe_write_message(json.dumps(update_msg)))
            
            # Execute AI processing with progress callbacks
            result = await asyncio.get_event_loop().run_in_executor(
                None, 
                self.application.model_manager.process_with_progress,
                request, 
                progress_callback
            )
            
            # Send final result
            result_msg = {
                "type": "result",
                "request_id": request.request_id,
                "success": True,
                "data": result,
                "timestamp": datetime.utcnow().isoformat()
            }
            self.write_message(json.dumps(result_msg))
            
        except Exception as e:
            logger.error(f"Error in streaming processing: {e}")
            error_msg = {
                "type": "error",
                "request_id": request.request_id,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
            self.write_message(json.dumps(error_msg))
    
    async def safe_write_message(self, message: str):
        """Safely write message to WebSocket."""
        try:
            if not self.ws_connection or self.ws_connection.is_closing():
                return
            self.write_message(message)
        except Exception as e:
            logger.error(f"Error writing WebSocket message: {e}")


class AIBridgeService:
    """Main AI Bridge Service that orchestrates the HTTP/WebSocket server."""
    
    def __init__(self, 
                 host: str = "localhost", 
                 port: int = 8765, 
                 redis_url: str = "redis://localhost:6379"):
        self.host = host
        self.port = port
        self.redis_url = redis_url
        
        # Initialize components
        self.app = None
        self.server = None
        self.redis_client = None
        self.websocket_connections: Set[AIWebSocketHandler] = set()
        
        # Initialize thread pool for CPU-bound tasks
        self.executor = ThreadPoolExecutor(max_workers=20)
        
    async def initialize(self):
        """Initialize all service components."""
        try:
            # Initialize Redis connection
            self.redis_client = redis.from_url(self.redis_url)
            await self.redis_client.ping()
            logger.info("Connected to Redis")
            
            # Import and initialize other components
            from .job_queue import AsyncJobQueue
            from .model_manager import ModelManager
            
            # Initialize job queue
            self.job_queue = AsyncJobQueue(self.redis_client)
            await self.job_queue.initialize()
            
            # Initialize model manager
            self.model_manager = ModelManager()
            await self.model_manager.initialize()
            
            # Create Tornado application
            self.app = tornado.web.Application([
                (r"/health", HealthHandler),
                (r"/ai/process", AIProcessingHandler),
                (r"/ai/jobs/([^/]+)", JobStatusHandler),
                (r"/ws", AIWebSocketHandler),
            ])
            
            # Add references to components
            self.app.job_queue = self.job_queue
            self.app.model_manager = self.model_manager
            self.app.websocket_connections = self.websocket_connections
            
            # Create HTTP server
            self.server = tornado.httpserver.HTTPServer(self.app)
            self.server.listen(self.port, self.host)
            
            logger.info(f"AI Bridge Service started on {self.host}:{self.port}")
            
        except Exception as e:
            logger.error(f"Failed to initialize AI Bridge Service: {e}")
            raise
    
    async def start(self):
        """Start the bridge service."""
        await self.initialize()
        
        # Start background tasks
        asyncio.create_task(self.job_queue.start_workers())
        asyncio.create_task(self.periodic_health_check())
        
        logger.info("AI Bridge Service is running...")
        
        # Start the event loop
        await asyncio.Event().wait()  # Run forever
    
    async def stop(self):
        """Stop the bridge service."""
        logger.info("Stopping AI Bridge Service...")
        
        # Close WebSocket connections
        for ws in self.websocket_connections.copy():
            ws.close()
        
        # Stop job queue workers
        if hasattr(self, 'job_queue'):
            await self.job_queue.stop_workers()
        
        # Close Redis connection
        if self.redis_client:
            await self.redis_client.close()
        
        # Stop HTTP server
        if self.server:
            self.server.stop()
        
        # Shutdown executor
        self.executor.shutdown(wait=True)
        
        logger.info("AI Bridge Service stopped")
    
    async def periodic_health_check(self):
        """Periodic health check for system monitoring."""
        while True:
            try:
                # Check Redis connection
                await self.redis_client.ping()
                
                # Check model manager health
                model_health = await self.model_manager.health_check()
                
                # Check job queue health
                queue_health = await self.job_queue.health_check()
                
                # Log health status
                logger.info(f"Health check - Models: {model_health}, Queue: {queue_health}")
                
            except Exception as e:
                logger.error(f"Health check failed: {e}")
            
            # Wait 30 seconds before next check
            await asyncio.sleep(30)


# CLI entry point
async def main():
    """Main entry point for the bridge service."""
    import argparse
    
    parser = argparse.ArgumentParser(description="AI Bridge Service")
    parser.add_argument("--host", default="localhost", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8765, help="Port to bind to")
    parser.add_argument("--redis-url", default="redis://localhost:6379", help="Redis URL")
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create and start service
    service = AIBridgeService(
        host=args.host,
        port=args.port, 
        redis_url=args.redis_url
    )
    
    try:
        await service.start()
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
    finally:
        await service.stop()


if __name__ == "__main__":
    asyncio.run(main())
"""
Platform Intelligence API
=========================

Cross-platform RESTful API with WebSocket support, integration endpoints,
and batch processing capabilities for the platform intelligence system.
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
import asyncio
import json
import logging
import hashlib
import time
import uuid
from contextlib import asynccontextmanager
from collections import defaultdict, deque
import threading
import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from intelligent_platform_profiles import IntelligentPlatformProfiles, Platform, SystemStatus
from security_manager import PlatformIntelligenceSecurityManager
from algorithm_understanding import Platform as PlatformEnum
from ..config.model_config import ModelConfig

logger = logging.getLogger(__name__)

# Initialize global instances
config = ModelConfig()
intelligence_system = IntelligentPlatformProfiles(config)
security_manager = PlatformIntelligenceSecurityManager(config)
security = HTTPBearer()

# WebSocket connection manager
class ConnectionManager:
    """Manages WebSocket connections."""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.client_subscriptions: Dict[str, List[str]] = defaultdict(list)
        self.connection_stats = {
            'total_connections': 0,
            'active_connections': 0,
            'messages_sent': 0,
            'messages_received': 0
        }
    
    async def connect(self, websocket: WebSocket, client_id: str):
        """Connect a WebSocket client."""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.connection_stats['total_connections'] += 1
        self.connection_stats['active_connections'] += 1
        
        # Send welcome message
        await self.send_personal_message({
            'type': 'connection_established',
            'client_id': client_id,
            'timestamp': datetime.now().isoformat()
        }, client_id)
        
        logger.info(f"WebSocket client {client_id} connected")
    
    def disconnect(self, client_id: str):
        """Disconnect a WebSocket client."""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            self.connection_stats['active_connections'] -= 1
            
            # Remove subscriptions
            if client_id in self.client_subscriptions:
                del self.client_subscriptions[client_id]
                
            logger.info(f"WebSocket client {client_id} disconnected")
    
    async def send_personal_message(self, message: dict, client_id: str):
        """Send message to specific client."""
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_text(json.dumps(message))
                self.connection_stats['messages_sent'] += 1
            except Exception as e:
                logger.error(f"Error sending message to {client_id}: {str(e)}")
                self.disconnect(client_id)
    
    async def broadcast(self, message: dict, event_type: str = None):
        """Broadcast message to all connected clients."""
        disconnected_clients = []
        
        for client_id, websocket in self.active_connections.items():
            # Check if client is subscribed to this event type
            if event_type and event_type not in self.client_subscriptions[client_id]:
                continue
            
            try:
                await websocket.send_text(json.dumps(message))
                self.connection_stats['messages_sent'] += 1
            except Exception as e:
                logger.error(f"Error broadcasting to {client_id}: {str(e)}")
                disconnected_clients.append(client_id)
        
        # Clean up disconnected clients
        for client_id in disconnected_clients:
            self.disconnect(client_id)
    
    def subscribe(self, client_id: str, event_types: List[str]):
        """Subscribe client to event types."""
        self.client_subscriptions[client_id].extend(event_types)
        logger.info(f"Client {client_id} subscribed to {event_types}")
    
    def unsubscribe(self, client_id: str, event_types: List[str]):
        """Unsubscribe client from event types."""
        for event_type in event_types:
            if event_type in self.client_subscriptions[client_id]:
                self.client_subscriptions[client_id].remove(event_type)
        logger.info(f"Client {client_id} unsubscribed from {event_types}")

# Global connection manager
connection_manager = ConnectionManager()

# Background task queue
class BackgroundTaskQueue:
    """Manages background tasks."""
    
    def __init__(self):
        self.tasks = deque()
        self.running_tasks = {}
        self.task_history = deque(maxlen=1000)
        self.worker_thread = None
        self.is_running = False
    
    def add_task(self, task_type: str, task_data: dict, priority: int = 0):
        """Add task to queue."""
        task_id = str(uuid.uuid4())
        task = {
            'id': task_id,
            'type': task_type,
            'data': task_data,
            'priority': priority,
            'created_at': datetime.now(),
            'status': 'queued'
        }
        
        self.tasks.append(task)
        self.task_history.append(task)
        
        # Sort by priority
        self.tasks = deque(sorted(self.tasks, key=lambda x: x['priority'], reverse=True))
        
        logger.info(f"Added task {task_id} of type {task_type}")
        return task_id
    
    def start_worker(self):
        """Start background worker thread."""
        if not self.is_running:
            self.is_running = True
            self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
            self.worker_thread.start()
            logger.info("Background task worker started")
    
    def stop_worker(self):
        """Stop background worker thread."""
        self.is_running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)
            logger.info("Background task worker stopped")
    
    def _worker_loop(self):
        """Background worker loop."""
        while self.is_running:
            try:
                if self.tasks:
                    task = self.tasks.popleft()
                    self._process_task(task)
                else:
                    time.sleep(1)
            except Exception as e:
                logger.error(f"Error in background worker: {str(e)}")
                time.sleep(5)
    
    def _process_task(self, task: dict):
        """Process a single task."""
        task_id = task['id']
        task_type = task['type']
        
        try:
            task['status'] = 'processing'
            task['started_at'] = datetime.now()
            self.running_tasks[task_id] = task
            
            logger.info(f"Processing task {task_id} of type {task_type}")
            
            # Process based on task type
            if task_type == 'batch_analysis':
                self._process_batch_analysis(task)
            elif task_type == 'trend_prediction':
                self._process_trend_prediction(task)
            elif task_type == 'optimization_generation':
                self._process_optimization_generation(task)
            elif task_type == 'security_scan':
                self._process_security_scan(task)
            else:
                logger.warning(f"Unknown task type: {task_type}")
            
            task['status'] = 'completed'
            task['completed_at'] = datetime.now()
            
            # Notify via WebSocket
            asyncio.create_task(connection_manager.broadcast({
                'type': 'task_completed',
                'task_id': task_id,
                'task_type': task_type,
                'timestamp': datetime.now().isoformat()
            }, 'task_updates'))
            
        except Exception as e:
            task['status'] = 'failed'
            task['error'] = str(e)
            task['failed_at'] = datetime.now()
            logger.error(f"Task {task_id} failed: {str(e)}")
            
            # Notify via WebSocket
            asyncio.create_task(connection_manager.broadcast({
                'type': 'task_failed',
                'task_id': task_id,
                'task_type': task_type,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }, 'task_updates'))
        
        finally:
            if task_id in self.running_tasks:
                del self.running_tasks[task_id]
    
    def _process_batch_analysis(self, task: dict):
        """Process batch analysis task."""
        data = task['data']
        content_data = data.get('content_data', {})
        platforms = data.get('platforms', list(Platform))
        
        # Perform batch analysis
        result = intelligence_system.batch_analyze_platforms(
            content_data, platforms, data.get('user_context')
        )
        
        task['result'] = result
        logger.info(f"Batch analysis completed for task {task['id']}")
    
    def _process_trend_prediction(self, task: dict):
        """Process trend prediction task."""
        data = task['data']
        platform = Platform(data.get('platform', 'tiktok'))
        content_data = data.get('content_data', {})
        
        # Perform trend prediction
        result = intelligence_system.predict_content_performance(platform, content_data)
        
        task['result'] = result
        logger.info(f"Trend prediction completed for task {task['id']}")
    
    def _process_optimization_generation(self, task: dict):
        """Process optimization generation task."""
        data = task['data']
        platform = Platform(data.get('platform', 'tiktok'))
        content_data = data.get('content_data', {})
        
        # Generate optimization recommendations
        result = intelligence_system.get_optimization_recommendations(platform, content_data)
        
        task['result'] = [rec.__dict__ for rec in result]
        logger.info(f"Optimization generation completed for task {task['id']}")
    
    def _process_security_scan(self, task: dict):
        """Process security scan task."""
        data = task['data']
        
        # Perform security scan
        result = security_manager.generate_security_report()
        
        task['result'] = result
        logger.info(f"Security scan completed for task {task['id']}")

# Global task queue
task_queue = BackgroundTaskQueue()

# Pydantic models
class ContentAnalysisRequest(BaseModel):
    """Content analysis request model."""
    content_data: Dict[str, Any]
    platform: str
    analysis_type: str = "complete"
    include_recommendations: bool = True
    user_context: Optional[Dict[str, Any]] = None

class BatchAnalysisRequest(BaseModel):
    """Batch analysis request model."""
    content_data: Dict[str, Any]
    platforms: List[str]
    analysis_type: str = "complete"
    include_recommendations: bool = True
    user_context: Optional[Dict[str, Any]] = None

class OptimizationRequest(BaseModel):
    """Optimization request model."""
    platform: str
    content_data: Dict[str, Any]
    optimization_targets: List[str] = ["engagement", "reach"]
    user_context: Optional[Dict[str, Any]] = None

class TrendPredictionRequest(BaseModel):
    """Trend prediction request model."""
    platform: str
    content_data: Dict[str, Any]
    prediction_horizon: int = 7  # days
    user_context: Optional[Dict[str, Any]] = None

class WebSocketSubscription(BaseModel):
    """WebSocket subscription model."""
    event_types: List[str]
    client_id: str

class BackgroundTaskRequest(BaseModel):
    """Background task request model."""
    task_type: str
    task_data: Dict[str, Any]
    priority: int = 0

# API Response models
class APIResponse(BaseModel):
    """Standard API response model."""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    processing_time: Optional[float] = None

class AnalysisResponse(APIResponse):
    """Analysis response model."""
    analysis_id: str
    platform: str
    recommendations: Optional[List[Dict[str, Any]]] = None

class BatchAnalysisResponse(APIResponse):
    """Batch analysis response model."""
    batch_id: str
    platforms_analyzed: int
    successful_analyses: int
    failed_analyses: int
    cross_platform_insights: Optional[Dict[str, Any]] = None

class SystemStatusResponse(APIResponse):
    """System status response model."""
    status: str
    uptime_hours: float
    system_stats: Dict[str, Any]
    component_status: Dict[str, str]

# Authentication
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current user from token."""
    # For demo purposes, we'll use a simple token validation
    # In production, implement proper JWT validation
    token = credentials.credentials
    
    if not token or len(token) < 10:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials"
        )
    
    # Mock user data
    return {
        "user_id": hashlib.md5(token.encode()).hexdigest()[:8],
        "username": "api_user",
        "permissions": ["read", "write", "admin"]
    }

# Rate limiting
class RateLimiter:
    """Rate limiter for API endpoints."""
    
    def __init__(self):
        self.requests = defaultdict(list)
        self.limits = {
            'default': {'requests': 100, 'window': 3600},  # 100 requests per hour
            'analysis': {'requests': 50, 'window': 3600},   # 50 analysis requests per hour
            'batch': {'requests': 10, 'window': 3600},      # 10 batch requests per hour
        }
    
    def is_allowed(self, client_id: str, endpoint_type: str = 'default') -> bool:
        """Check if request is allowed."""
        now = time.time()
        limit_config = self.limits.get(endpoint_type, self.limits['default'])
        
        # Clean old requests
        cutoff_time = now - limit_config['window']
        self.requests[client_id] = [
            req_time for req_time in self.requests[client_id]
            if req_time > cutoff_time
        ]
        
        # Check limit
        if len(self.requests[client_id]) >= limit_config['requests']:
            return False
        
        # Add current request
        self.requests[client_id].append(now)
        return True

rate_limiter = RateLimiter()

# Rate limiting dependency
async def check_rate_limit(
    client_id: str = None,
    endpoint_type: str = 'default',
    current_user: dict = Depends(get_current_user)
):
    """Check rate limit for endpoint."""
    if not client_id:
        client_id = current_user['user_id']
    
    if not rate_limiter.is_allowed(client_id, endpoint_type):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded"
        )

# Application lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Platform Intelligence API")
    task_queue.start_worker()
    
    yield
    
    # Shutdown
    logger.info("Shutting down Platform Intelligence API")
    task_queue.stop_worker()

# FastAPI app
app = FastAPI(
    title="Platform Intelligence API",
    description="AI-powered platform intelligence for content optimization",
    version="1.0.0",
    lifespan=lifespan
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Platform Intelligence API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "analysis": "/api/v1/analysis",
            "batch": "/api/v1/batch",
            "optimization": "/api/v1/optimization",
            "trends": "/api/v1/trends",
            "system": "/api/v1/system",
            "websocket": "/ws"
        }
    }

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    system_status = intelligence_system.get_system_status()
    
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "system_status": system_status['status'],
        "uptime_hours": system_status['uptime_hours'],
        "version": "1.0.0"
    }

# Analysis endpoints
@app.post("/api/v1/analysis", response_model=AnalysisResponse)
async def analyze_content(
    request: ContentAnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    _: None = Depends(lambda: check_rate_limit(endpoint_type='analysis'))
):
    """Analyze content for specific platform."""
    start_time = time.time()
    
    try:
        # Validate platform
        if request.platform not in [p.value for p in Platform]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid platform: {request.platform}"
            )
        
        platform = Platform(request.platform)
        
        # Add user context
        user_context = request.user_context or {}
        user_context.update({
            'user_id': current_user['user_id'],
            'client_id': current_user['user_id'],
            'timestamp': datetime.now().isoformat()
        })
        
        # Perform analysis
        result = intelligence_system.analyze_platform(
            platform, request.content_data, user_context
        )
        
        processing_time = time.time() - start_time
        
        if result['success']:
            analysis_id = str(uuid.uuid4())
            
            # Send WebSocket notification
            background_tasks.add_task(
                connection_manager.broadcast,
                {
                    'type': 'analysis_completed',
                    'analysis_id': analysis_id,
                    'platform': request.platform,
                    'user_id': current_user['user_id'],
                    'timestamp': datetime.now().isoformat()
                },
                'analysis_updates'
            )
            
            return AnalysisResponse(
                success=True,
                data=result['analysis'],
                analysis_id=analysis_id,
                platform=request.platform,
                recommendations=result.get('recommendations', []),
                processing_time=processing_time
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=result.get('error', 'Analysis failed')
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analysis error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.post("/api/v1/analysis/batch", response_model=BatchAnalysisResponse)
async def batch_analyze_content(
    request: BatchAnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    _: None = Depends(lambda: check_rate_limit(endpoint_type='batch'))
):
    """Batch analyze content across multiple platforms."""
    start_time = time.time()
    
    try:
        # Validate platforms
        valid_platforms = [p.value for p in Platform]
        invalid_platforms = [p for p in request.platforms if p not in valid_platforms]
        
        if invalid_platforms:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid platforms: {invalid_platforms}"
            )
        
        platforms = [Platform(p) for p in request.platforms]
        
        # Add user context
        user_context = request.user_context or {}
        user_context.update({
            'user_id': current_user['user_id'],
            'client_id': current_user['user_id'],
            'timestamp': datetime.now().isoformat()
        })
        
        # Perform batch analysis
        result = intelligence_system.batch_analyze_platforms(
            request.content_data, platforms, user_context
        )
        
        processing_time = time.time() - start_time
        
        if result['success']:
            batch_id = str(uuid.uuid4())
            
            # Send WebSocket notification
            background_tasks.add_task(
                connection_manager.broadcast,
                {
                    'type': 'batch_analysis_completed',
                    'batch_id': batch_id,
                    'platforms_analyzed': result['platforms_analyzed'],
                    'user_id': current_user['user_id'],
                    'timestamp': datetime.now().isoformat()
                },
                'analysis_updates'
            )
            
            return BatchAnalysisResponse(
                success=True,
                data=result['batch_results'],
                batch_id=batch_id,
                platforms_analyzed=result['platforms_analyzed'],
                successful_analyses=result['successful_analyses'],
                failed_analyses=result['platforms_analyzed'] - result['successful_analyses'],
                cross_platform_insights=result.get('cross_platform_analysis'),
                processing_time=processing_time
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=result.get('error', 'Batch analysis failed')
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch analysis error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

# Optimization endpoints
@app.post("/api/v1/optimization")
async def get_optimization_recommendations(
    request: OptimizationRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    _: None = Depends(lambda: check_rate_limit(endpoint_type='analysis'))
):
    """Get optimization recommendations for platform."""
    start_time = time.time()
    
    try:
        # Validate platform
        if request.platform not in [p.value for p in Platform]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid platform: {request.platform}"
            )
        
        platform = Platform(request.platform)
        
        # Get recommendations
        recommendations = intelligence_system.get_optimization_recommendations(
            platform, request.content_data
        )
        
        processing_time = time.time() - start_time
        
        # Convert recommendations to dict format
        recommendations_data = [
            {
                'recommendation_id': rec.recommendation_id,
                'platform': rec.platform.value,
                'type': rec.recommendation_type,
                'title': rec.title,
                'description': rec.description,
                'priority': rec.priority,
                'confidence': rec.confidence,
                'expected_impact': rec.expected_impact,
                'implementation_steps': rec.implementation_steps,
                'success_metrics': rec.success_metrics,
                'risk_factors': rec.risk_factors,
                'timestamp': rec.timestamp.isoformat()
            }
            for rec in recommendations
        ]
        
        # Send WebSocket notification
        background_tasks.add_task(
            connection_manager.broadcast,
            {
                'type': 'optimization_generated',
                'platform': request.platform,
                'recommendations_count': len(recommendations),
                'user_id': current_user['user_id'],
                'timestamp': datetime.now().isoformat()
            },
            'optimization_updates'
        )
        
        return APIResponse(
            success=True,
            data={
                'platform': request.platform,
                'recommendations': recommendations_data,
                'optimization_targets': request.optimization_targets
            },
            processing_time=processing_time
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Optimization error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

# Trend prediction endpoints
@app.post("/api/v1/trends/predict")
async def predict_trends(
    request: TrendPredictionRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    _: None = Depends(lambda: check_rate_limit(endpoint_type='analysis'))
):
    """Predict content performance trends."""
    start_time = time.time()
    
    try:
        # Validate platform
        if request.platform not in [p.value for p in Platform]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid platform: {request.platform}"
            )
        
        platform = Platform(request.platform)
        
        # Predict performance
        prediction = intelligence_system.predict_content_performance(
            platform, request.content_data
        )
        
        processing_time = time.time() - start_time
        
        # Send WebSocket notification
        background_tasks.add_task(
            connection_manager.broadcast,
            {
                'type': 'trend_prediction_completed',
                'platform': request.platform,
                'prediction_horizon': request.prediction_horizon,
                'user_id': current_user['user_id'],
                'timestamp': datetime.now().isoformat()
            },
            'trend_updates'
        )
        
        return APIResponse(
            success=True,
            data={
                'platform': request.platform,
                'prediction': prediction,
                'prediction_horizon': request.prediction_horizon
            },
            processing_time=processing_time
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Trend prediction error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

# System endpoints
@app.get("/api/v1/system/status", response_model=SystemStatusResponse)
async def get_system_status(
    current_user: dict = Depends(get_current_user)
):
    """Get system status."""
    try:
        system_status = intelligence_system.get_system_status()
        
        return SystemStatusResponse(
            success=True,
            data=system_status,
            status=system_status['status'],
            uptime_hours=system_status['uptime_hours'],
            system_stats=system_status['system_stats'],
            component_status=system_status['component_status']
        )
    
    except Exception as e:
        logger.error(f"System status error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/api/v1/system/metrics")
async def get_system_metrics(
    current_user: dict = Depends(get_current_user)
):
    """Get system performance metrics."""
    try:
        system_status = intelligence_system.get_system_status()
        
        return APIResponse(
            success=True,
            data={
                'performance_metrics': system_status.get('performance_metrics', {}),
                'security_status': system_status.get('security_status', {}),
                'learning_progress': system_status.get('learning_progress', {}),
                'connection_stats': connection_manager.connection_stats,
                'task_queue_stats': {
                    'queued_tasks': len(task_queue.tasks),
                    'running_tasks': len(task_queue.running_tasks),
                    'completed_tasks': len(task_queue.task_history)
                }
            }
        )
    
    except Exception as e:
        logger.error(f"System metrics error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

# Background task endpoints
@app.post("/api/v1/tasks/submit")
async def submit_background_task(
    request: BackgroundTaskRequest,
    current_user: dict = Depends(get_current_user),
    _: None = Depends(lambda: check_rate_limit(endpoint_type='batch'))
):
    """Submit background task."""
    try:
        # Add user context to task data
        request.task_data['user_context'] = {
            'user_id': current_user['user_id'],
            'timestamp': datetime.now().isoformat()
        }
        
        task_id = task_queue.add_task(
            request.task_type, 
            request.task_data, 
            request.priority
        )
        
        return APIResponse(
            success=True,
            data={
                'task_id': task_id,
                'task_type': request.task_type,
                'status': 'queued',
                'queue_position': len(task_queue.tasks)
            }
        )
    
    except Exception as e:
        logger.error(f"Task submission error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/api/v1/tasks/{task_id}")
async def get_task_status(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get task status."""
    try:
        # Check running tasks
        if task_id in task_queue.running_tasks:
            task = task_queue.running_tasks[task_id]
            return APIResponse(
                success=True,
                data={
                    'task_id': task_id,
                    'status': task['status'],
                    'task_type': task['type'],
                    'created_at': task['created_at'].isoformat(),
                    'started_at': task.get('started_at', datetime.now()).isoformat()
                }
            )
        
        # Check task history
        for task in task_queue.task_history:
            if task['id'] == task_id:
                return APIResponse(
                    success=True,
                    data={
                        'task_id': task_id,
                        'status': task['status'],
                        'task_type': task['type'],
                        'created_at': task['created_at'].isoformat(),
                        'started_at': task.get('started_at', datetime.now()).isoformat(),
                        'completed_at': task.get('completed_at', datetime.now()).isoformat(),
                        'result': task.get('result'),
                        'error': task.get('error')
                    }
                )
        
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Task status error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

# WebSocket endpoint
@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket endpoint for real-time communication."""
    await connection_manager.connect(websocket, client_id)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            connection_manager.connection_stats['messages_received'] += 1
            
            try:
                message = json.loads(data)
                message_type = message.get('type')
                
                if message_type == 'subscribe':
                    event_types = message.get('event_types', [])
                    connection_manager.subscribe(client_id, event_types)
                    
                    await connection_manager.send_personal_message({
                        'type': 'subscription_confirmed',
                        'event_types': event_types,
                        'timestamp': datetime.now().isoformat()
                    }, client_id)
                
                elif message_type == 'unsubscribe':
                    event_types = message.get('event_types', [])
                    connection_manager.unsubscribe(client_id, event_types)
                    
                    await connection_manager.send_personal_message({
                        'type': 'unsubscription_confirmed',
                        'event_types': event_types,
                        'timestamp': datetime.now().isoformat()
                    }, client_id)
                
                elif message_type == 'ping':
                    await connection_manager.send_personal_message({
                        'type': 'pong',
                        'timestamp': datetime.now().isoformat()
                    }, client_id)
                
                else:
                    await connection_manager.send_personal_message({
                        'type': 'error',
                        'message': f'Unknown message type: {message_type}',
                        'timestamp': datetime.now().isoformat()
                    }, client_id)
                    
            except json.JSONDecodeError:
                await connection_manager.send_personal_message({
                    'type': 'error',
                    'message': 'Invalid JSON format',
                    'timestamp': datetime.now().isoformat()
                }, client_id)
                
    except WebSocketDisconnect:
        connection_manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"WebSocket error for client {client_id}: {str(e)}")
        connection_manager.disconnect(client_id)

# Integration endpoints
@app.post("/api/v1/integration/webhook")
async def handle_webhook(
    request: dict,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Handle webhook from external platforms."""
    try:
        webhook_type = request.get('type')
        webhook_data = request.get('data', {})
        
        # Process webhook based on type
        if webhook_type == 'platform_update':
            # Handle platform algorithm updates
            platform = webhook_data.get('platform')
            update_data = webhook_data.get('update_data', {})
            
            # Add to background processing
            task_id = task_queue.add_task(
                'platform_update_processing',
                {
                    'platform': platform,
                    'update_data': update_data,
                    'webhook_timestamp': datetime.now().isoformat()
                },
                priority=1
            )
            
            return APIResponse(
                success=True,
                data={
                    'webhook_type': webhook_type,
                    'task_id': task_id,
                    'processed': True
                }
            )
        
        elif webhook_type == 'content_performance':
            # Handle content performance updates
            content_id = webhook_data.get('content_id')
            performance_data = webhook_data.get('performance_data', {})
            
            # Store performance data for learning
            task_id = task_queue.add_task(
                'performance_data_processing',
                {
                    'content_id': content_id,
                    'performance_data': performance_data,
                    'webhook_timestamp': datetime.now().isoformat()
                },
                priority=2
            )
            
            return APIResponse(
                success=True,
                data={
                    'webhook_type': webhook_type,
                    'task_id': task_id,
                    'processed': True
                }
            )
        
        else:
            return APIResponse(
                success=False,
                error=f"Unknown webhook type: {webhook_type}"
            )
    
    except Exception as e:
        logger.error(f"Webhook processing error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/api/v1/integration/platforms")
async def get_supported_platforms(
    current_user: dict = Depends(get_current_user)
):
    """Get list of supported platforms."""
    try:
        platforms = []
        
        for platform in Platform:
            platform_profile = intelligence_system.get_platform_profile(platform)
            
            platforms.append({
                'platform': platform.value,
                'name': platform.value.title(),
                'supported_features': [
                    'content_analysis',
                    'trend_prediction',
                    'optimization_recommendations',
                    'performance_tracking'
                ],
                'api_endpoints': {
                    'analysis': f"/api/v1/analysis?platform={platform.value}",
                    'optimization': f"/api/v1/optimization?platform={platform.value}",
                    'trends': f"/api/v1/trends/predict?platform={platform.value}"
                },
                'last_updated': platform_profile.get('last_updated', datetime.now().isoformat()),
                'status': 'active'
            })
        
        return APIResponse(
            success=True,
            data={
                'platforms': platforms,
                'total_platforms': len(platforms)
            }
        )
    
    except Exception as e:
        logger.error(f"Platform listing error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

# Export endpoints
@app.get("/api/v1/export/intelligence")
async def export_intelligence_data(
    format: str = "json",
    platforms: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Export intelligence data."""
    try:
        # Parse platforms
        if platforms:
            platform_list = [Platform(p.strip()) for p in platforms.split(',')]
        else:
            platform_list = list(Platform)
        
        # Generate export data
        export_data = {
            'export_timestamp': datetime.now().isoformat(),
            'exported_by': current_user['user_id'],
            'format': format,
            'platforms': [p.value for p in platform_list],
            'system_status': intelligence_system.get_system_status(),
            'platform_profiles': {
                platform.value: intelligence_system.get_platform_profile(platform)
                for platform in platform_list
            }
        }
        
        if format == "json":
            return APIResponse(
                success=True,
                data=export_data
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported export format: {format}"
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "platform_intelligence_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
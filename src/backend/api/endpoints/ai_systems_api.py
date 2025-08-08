"""
AI Systems API - FastAPI endpoints for AI orchestration dashboard
Provides REST API interface for the enhanced AI systems monitoring
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse
from typing import Dict, List, Any, Optional
import json
import asyncio
import logging
from datetime import datetime

from ...services.ai_orchestrator_service import (
    get_orchestrator_service,
    orchestrator_service_context,
    AIOrchestatorService
)

logger = logging.getLogger(__name__)

# Create API router
router = APIRouter(prefix="/api/ai-systems", tags=["AI Systems"])

# WebSocket connections for real-time updates
active_connections: List[Any] = []

@router.get("/overview")
async def get_systems_overview():
    """Get comprehensive AI systems overview"""
    try:
        async with orchestrator_service_context() as service:
            overview = await service.get_systems_overview()
            return {
                "success": True,
                "data": overview,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error getting systems overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/systems/{system_id}")
async def get_system_details(system_id: str):
    """Get detailed information about a specific AI system"""
    try:
        async with orchestrator_service_context() as service:
            if not service.client:
                raise HTTPException(status_code=503, detail="Orchestrator not connected")
            
            details = await service.client.get_system_details(system_id)
            return {
                "success": True,
                "data": details,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error getting system details for {system_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/systems/{system_id}/control")
async def control_system(system_id: str, action: str, config: Optional[Dict[str, Any]] = None):
    """Control an AI system (start, stop, restart, configure)"""
    try:
        async with orchestrator_service_context() as service:
            kwargs = config or {}
            result = await service.control_system(system_id, action, **kwargs)
            return {
                "success": True,
                "data": result,
                "message": f"Action '{action}' executed on system '{system_id}'",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error controlling system {system_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/training")
async def get_training_dashboard():
    """Get model training dashboard data"""
    try:
        async with orchestrator_service_context() as service:
            training_data = await service.get_training_dashboard()
            return {
                "success": True,
                "data": training_data,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error getting training dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/training/start")
async def start_training_job(system_id: str, config: Dict[str, Any]):
    """Start a new model training job"""
    try:
        async with orchestrator_service_context() as service:
            job_id = await service.start_training_job(system_id, config)
            return {
                "success": True,
                "data": {"job_id": job_id},
                "message": f"Training job started for system '{system_id}'",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error starting training job: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/training/{job_id}/control")
async def control_training_job(job_id: str, action: str):
    """Control a training job (pause, resume, stop, cancel)"""
    try:
        async with orchestrator_service_context() as service:
            result = await service.control_training_job(job_id, action)
            return {
                "success": True,
                "data": result,
                "message": f"Action '{action}' executed on training job '{job_id}'",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error controlling training job {job_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/batch")
async def get_batch_dashboard():
    """Get batch processing dashboard data"""
    try:
        async with orchestrator_service_context() as service:
            batch_data = await service.get_batch_dashboard()
            return {
                "success": True,
                "data": batch_data,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error getting batch dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch/create")
async def create_batch_job(
    name: str, 
    systems: List[str], 
    items: List[Dict[str, Any]], 
    priority: str = "medium"
):
    """Create a new batch processing job"""
    try:
        async with orchestrator_service_context() as service:
            job_id = await service.create_batch_job(name, systems, items, priority)
            return {
                "success": True,
                "data": {"job_id": job_id},
                "message": f"Batch job '{name}' created successfully",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error creating batch job: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch/{job_id}/control")
async def control_batch_job(job_id: str, action: str):
    """Control a batch job (pause, resume, cancel)"""
    try:
        async with orchestrator_service_context() as service:
            result = await service.control_batch_job(job_id, action)
            return {
                "success": True,
                "data": result,
                "message": f"Action '{action}' executed on batch job '{job_id}'",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error controlling batch job {job_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/monitoring")
async def get_monitoring_dashboard():
    """Get real-time monitoring dashboard data"""
    try:
        async with orchestrator_service_context() as service:
            # Get performance metrics
            performance = await service.get_performance_dashboard()
            
            # Get alerts
            alerts = await service.get_alerts_dashboard()
            
            # Combine monitoring data
            monitoring_data = {
                "performance": performance,
                "alerts": alerts,
                "system_health": {
                    "total_systems": len(service.systems_cache),
                    "healthy_systems": len([s for s in service.systems_cache if s.status != 'error']),
                    "error_systems": len([s for s in service.systems_cache if s.status == 'error']),
                    "avg_cpu_usage": sum(getattr(s, 'cpu_usage', 0) for s in service.systems_cache) / len(service.systems_cache) if service.systems_cache else 0,
                    "avg_gpu_usage": sum(s.gpu_usage for s in service.systems_cache) / len(service.systems_cache) if service.systems_cache else 0,
                    "avg_memory_usage": sum(s.memory_usage for s in service.systems_cache) / len(service.systems_cache) if service.systems_cache else 0
                }
            }
            
            return {
                "success": True,
                "data": monitoring_data,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error getting monitoring dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/alerts")
async def get_alerts(filter_type: Optional[str] = None):
    """Get system alerts with optional filtering"""
    try:
        async with orchestrator_service_context() as service:
            alerts_data = await service.get_alerts_dashboard(filter_type)
            return {
                "success": True,
                "data": alerts_data,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error getting alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/performance")
async def get_performance_metrics():
    """Get detailed performance metrics"""
    try:
        async with orchestrator_service_context() as service:
            performance = await service.get_performance_dashboard()
            return {
                "success": True,
                "data": performance,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """Comprehensive health check for AI systems"""
    try:
        async with orchestrator_service_context() as service:
            health = await service.health_check()
            return {
                "success": True,
                "data": health,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error during health check: {e}")
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@router.post("/restart-all")
async def restart_all_systems():
    """Restart all AI systems (emergency action)"""
    try:
        async with orchestrator_service_context() as service:
            # This would restart all systems - implement carefully
            results = []
            for system in service.systems_cache:
                try:
                    result = await service.control_system(system.system_id, "restart")
                    results.append({
                        "system_id": system.system_id,
                        "status": "success",
                        "result": result
                    })
                except Exception as e:
                    results.append({
                        "system_id": system.system_id,
                        "status": "error",
                        "error": str(e)
                    })
            
            return {
                "success": True,
                "data": {"restart_results": results},
                "message": "System restart initiated for all AI systems",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error restarting all systems: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/export/config")
async def export_system_config():
    """Export current system configuration"""
    try:
        async with orchestrator_service_context() as service:
            config_data = {
                "systems": [
                    {
                        "id": s.system_id,
                        "name": s.name,
                        "status": s.status,
                        "performance": s.performance,
                        "configuration": {
                            "gpu_usage": s.gpu_usage,
                            "memory_usage": s.memory_usage,
                            "queue_size": s.queue_size
                        }
                    }
                    for s in service.systems_cache
                ],
                "export_timestamp": datetime.now().isoformat(),
                "total_systems": len(service.systems_cache)
            }
            
            return {
                "success": True,
                "data": config_data,
                "message": "System configuration exported successfully",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error exporting config: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Real-time streaming endpoint
@router.get("/stream/metrics")
async def stream_metrics():
    """Stream real-time metrics data"""
    async def generate_metrics():
        """Generate real-time metrics stream"""
        try:
            service = get_orchestrator_service()
            if not service.is_connected:
                await service.start()
            
            while True:
                try:
                    # Get current metrics
                    systems_data = await service.get_systems_overview()
                    performance_data = await service.get_performance_dashboard()
                    alerts_data = await service.get_alerts_dashboard()
                    
                    stream_data = {
                        "type": "metrics_update",
                        "timestamp": datetime.now().isoformat(),
                        "data": {
                            "systems": systems_data,
                            "performance": performance_data,
                            "alerts": alerts_data
                        }
                    }
                    
                    yield f"data: {json.dumps(stream_data)}\n\n"
                    
                    # Wait before next update
                    await asyncio.sleep(5)  # Update every 5 seconds
                    
                except Exception as e:
                    error_data = {
                        "type": "error",
                        "timestamp": datetime.now().isoformat(),
                        "error": str(e)
                    }
                    yield f"data: {json.dumps(error_data)}\n\n"
                    await asyncio.sleep(10)  # Wait longer on error
                    
        except Exception as e:
            logger.error(f"Streaming error: {e}")
    
    return StreamingResponse(
        generate_metrics(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream"
        }
    )

# Batch operations
@router.post("/batch/daily-training")
async def start_daily_training_batch():
    """Start the daily model training batch job"""
    try:
        async with orchestrator_service_context() as service:
            # Define daily training systems
            training_systems = [
                "viral-intelligence",
                "quality-prediction", 
                "face-emotion",
                "clip-selection",
                "pattern-recognition"
            ]
            
            # Create training configuration
            training_config = {
                "name": "Daily Model Training Batch",
                "systems": training_systems,
                "priority": "high",
                "schedule": "daily",
                "auto_deploy": True
            }
            
            results = []
            for system_id in training_systems:
                try:
                    job_id = await service.start_training_job(system_id, {
                        "epochs": 50,
                        "batch_size": 32,
                        "learning_rate": 0.001,
                        "validation_split": 0.2
                    })
                    results.append({
                        "system_id": system_id,
                        "job_id": job_id,
                        "status": "started"
                    })
                except Exception as e:
                    results.append({
                        "system_id": system_id,
                        "status": "error",
                        "error": str(e)
                    })
            
            return {
                "success": True,
                "data": {
                    "batch_config": training_config,
                    "training_results": results
                },
                "message": "Daily training batch initiated",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error starting daily training batch: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Advanced AI features
@router.post("/models/deploy")
async def deploy_model_version(system_id: str, model_version: str, traffic_percentage: int = 100):
    """Deploy a new model version with traffic splitting"""
    try:
        async with orchestrator_service_context() as service:
            deployment_config = {
                "model_version": model_version,
                "traffic_percentage": traffic_percentage,
                "rollback_threshold": 0.05,  # 5% error rate threshold
                "monitoring_window": "1h"
            }
            
            result = await service.control_system(system_id, "deploy_model", **deployment_config)
            
            return {
                "success": True,
                "data": result,
                "message": f"Model version {model_version} deployed to system {system_id} with {traffic_percentage}% traffic",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error deploying model version: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ab-test/create")
async def create_ab_test(
    system_id: str, 
    test_name: str,
    model_a: str, 
    model_b: str, 
    traffic_split: int = 50,
    duration_hours: int = 24
):
    """Create A/B test for model comparison"""
    try:
        async with orchestrator_service_context() as service:
            ab_test_config = {
                "test_name": test_name,
                "model_a": model_a,
                "model_b": model_b,
                "traffic_split": traffic_split,
                "duration_hours": duration_hours,
                "metrics": ["accuracy", "response_time", "user_satisfaction"]
            }
            
            result = await service.control_system(system_id, "create_ab_test", **ab_test_config)
            
            return {
                "success": True,
                "data": result,
                "message": f"A/B test '{test_name}' created for system {system_id}",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"Error creating A/B test: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Include router in main application
def get_ai_systems_router() -> APIRouter:
    """Get the AI systems API router"""
    return router
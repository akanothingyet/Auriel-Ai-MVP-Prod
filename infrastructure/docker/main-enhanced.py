#!/usr/bin/env python3
"""
Enhanced AI Video Processor Service with Automatic AI Systems Initialization
Production-ready video processing with all 52 AI systems
"""

import asyncio
import logging
import os
import sys
import json
import time
from contextlib import asynccontextmanager
from typing import Dict, List, Optional
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global variable for AI systems coordinator
ai_coordinator = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events"""
    global ai_coordinator
    
    logger.info("Starting Enhanced AI Orchestrator...")
    
    # Check if AI systems are already initialized
    status_file = Path("/app/ai_systems_status.json")
    
    if status_file.exists():
        try:
            with open(status_file, 'r') as f:
                status_data = json.load(f)
                if status_data.get('initialized', False):
                    logger.info("AI systems already initialized from previous run")
                    # Import the enhanced coordinator
                    from ai_systems_enhanced import enhanced_coordinator
                    ai_coordinator = enhanced_coordinator
                    logger.info(f"Loaded {status_data['status']['active_systems']} active AI systems")
        except Exception as e:
            logger.error(f"Failed to load previous AI systems state: {e}")
    
    # If not initialized, the startup script will handle it
    if ai_coordinator is None:
        logger.info("AI systems will be initialized by startup script...")
    
    yield
    
    # Cleanup
    logger.info("Shutting down AI Orchestrator...")

# Create FastAPI app with lifespan
app = FastAPI(
    title="Auriel AI Orchestrator",
    description="Enhanced AI Video Processing with 52 AI Systems",
    version="2.0.0",
    lifespan=lifespan
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and mount the AI orchestration API
try:
    from ai_orchestration_api import app as ai_orchestration_app
    app.mount("/ai", ai_orchestration_app)
    logger.info("AI orchestration API mounted at /ai")
except Exception as e:
    logger.error(f"Failed to mount AI orchestration API: {e}")

# Models
class SystemStatus(BaseModel):
    initialized: bool
    total_systems: int
    active_systems: int
    availability_percentage: float
    systems_by_category: Dict
    initialization_time: Optional[float] = None

class InitializationRequest(BaseModel):
    force_reinit: bool = Field(default=False, description="Force reinitialization even if already initialized")

# Endpoints
@app.get("/health")
async def health_check():
    """Enhanced health check that includes AI systems status"""
    global ai_coordinator
    
    health_status = {
        "status": "healthy",
        "service": "ai-orchestrator",
        "version": "2.0.0",
        "ai_systems": {
            "initialized": False,
            "total_systems": 52,
            "active_systems": 0
        }
    }
    
    # Check AI systems status
    status_file = Path("/app/ai_systems_status.json")
    if status_file.exists():
        try:
            with open(status_file, 'r') as f:
                status_data = json.load(f)
                if status_data.get('initialized', False):
                    health_status["ai_systems"] = {
                        "initialized": True,
                        "total_systems": status_data['status']['total_systems'],
                        "active_systems": status_data['status']['active_systems'],
                        "availability_percentage": status_data['status']['availability_percentage']
                    }
                    
                    # Mark as degraded if less than 80% systems are active
                    if status_data['status']['availability_percentage'] < 80:
                        health_status["status"] = "degraded"
        except Exception as e:
            logger.error(f"Failed to read AI systems status: {e}")
            health_status["status"] = "degraded"
    else:
        health_status["status"] = "degraded"
        health_status["message"] = "AI systems not initialized"
    
    return health_status

@app.get("/ai/systems/status", response_model=SystemStatus)
async def get_ai_systems_status():
    """Get detailed AI systems status"""
    status_file = Path("/app/ai_systems_status.json")
    
    if not status_file.exists():
        raise HTTPException(status_code=503, detail="AI systems not initialized")
    
    try:
        with open(status_file, 'r') as f:
            status_data = json.load(f)
            
        return SystemStatus(
            initialized=status_data.get('initialized', False),
            total_systems=status_data['status']['total_systems'],
            active_systems=status_data['status']['active_systems'],
            availability_percentage=status_data['status']['availability_percentage'],
            systems_by_category=status_data['status']['systems_by_category'],
            initialization_time=status_data.get('timestamp')
        )
    except Exception as e:
        logger.error(f"Failed to read AI systems status: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve AI systems status")

@app.post("/ai/systems/initialize")
async def initialize_ai_systems(request: InitializationRequest, background_tasks: BackgroundTasks):
    """Manually trigger AI systems initialization"""
    global ai_coordinator
    
    # Check if already initialized
    if not request.force_reinit:
        status_file = Path("/app/ai_systems_status.json")
        if status_file.exists():
            try:
                with open(status_file, 'r') as f:
                    status_data = json.load(f)
                    if status_data.get('initialized', False):
                        return {
                            "status": "already_initialized",
                            "message": "AI systems are already initialized",
                            "active_systems": status_data['status']['active_systems'],
                            "total_systems": status_data['status']['total_systems']
                        }
            except:
                pass
    
    # Run initialization in background
    background_tasks.add_task(run_initialization)
    
    return {
        "status": "initializing",
        "message": "AI systems initialization started in background"
    }

async def run_initialization():
    """Run AI systems initialization"""
    global ai_coordinator
    
    try:
        logger.info("Starting manual AI systems initialization...")
        
        # Import and initialize
        from ai_systems_enhanced import enhanced_coordinator
        
        init_result = await enhanced_coordinator.initialize_all_systems()
        
        if init_result['success']:
            ai_coordinator = enhanced_coordinator
            logger.info(f"Successfully initialized {init_result['initialized_count']} AI systems")
            
            # Save status
            status = enhanced_coordinator.get_system_status()
            with open('/app/ai_systems_status.json', 'w') as f:
                json.dump({
                    'initialized': True,
                    'timestamp': time.time(),
                    'status': status,
                    'init_result': init_result
                }, f, indent=2)
        else:
            logger.error(f"Failed to initialize some AI systems: {init_result['failed_systems']}")
            
    except Exception as e:
        logger.error(f"AI systems initialization failed: {e}")

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Auriel AI Orchestrator",
        "version": "2.0.0",
        "description": "Enhanced AI Video Processing with 52 AI Systems",
        "endpoints": {
            "health": "/health",
            "ai_systems_status": "/ai/systems/status",
            "initialize_ai": "/ai/systems/initialize",
            "ai_orchestration": "/ai/orchestration/*",
            "process_video": "/ai/process"
        }
    }

if __name__ == "__main__":
    port = int(os.getenv("AI_ORCHESTRATOR_PORT", "8000"))
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info",
        access_log=True
    )
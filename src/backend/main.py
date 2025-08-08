"""
Auriel AI FastAPI Server
========================

Main application entry point providing:
- REST API endpoints for video processing
- WebSocket connections for real-time updates  
- Integration with AI core systems
- Health monitoring and metrics

Run with: uvicorn src.backend.main:app --reload --port 7777
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import logging
import sys
from pathlib import Path

# Add src directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

# Import AI core systems (Note: imports will be updated once modules are properly structured)
try:
    # These imports will need to be updated once the modules are properly migrated
    # from ..ai_core.production.whisper.shared_whisper_service import get_shared_whisper_service
    # from ..ai_core.production.subtitles.subtitle_intelligence_engine import create_subtitle_intelligence_engine
    get_shared_whisper_service = None
    create_subtitle_intelligence_engine = None
except ImportError:
    get_shared_whisper_service = None
    create_subtitle_intelligence_engine = None

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app instance
app = FastAPI(
    title="Auriel AI API",
    description="Professional video intelligence platform",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global AI services
whisper_service = None
subtitle_engine = None

@app.on_event("startup")
async def startup_event():
    """Initialize AI services on startup"""
    global whisper_service, subtitle_engine
    
    logger.info("🚀 Starting Auriel AI server...")
    
    # Initialize shared Whisper service (placeholder until imports are fixed)
    if get_shared_whisper_service:
        whisper_service = get_shared_whisper_service()
        whisper_service.initialize(model_size="base")
    
    # Initialize subtitle engine (placeholder until imports are fixed)  
    if create_subtitle_intelligence_engine:
        subtitle_engine = create_subtitle_intelligence_engine()
    
    logger.info("✅ Auriel AI server ready")

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Auriel AI - Video Intelligence Platform",
        "version": "2.0.0",
        "status": "operational"
    }

@app.get("/health")
async def health_check():
    """System health check"""
    return {
        "status": "healthy",
        "systems": {
            "whisper": whisper_service.get_status() if whisper_service else {"available": False},
            "subtitle_engine": {"available": subtitle_engine is not None},
        },
        "version": "2.0.0"
    }

# API routes will be added here as the system grows
# For now, we have the basic structure in place

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=7777,
        reload=True,
        log_level="info"
    )
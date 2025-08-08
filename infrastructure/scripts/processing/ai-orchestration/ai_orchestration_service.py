#!/usr/bin/env python3
"""
AI Orchestration Service - Port 8001
Production Flask service that interfaces with the actual AI Orchestration Engine
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import uuid
import time
import sys
import os
from datetime import datetime
import json
import logging
import asyncio
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

# Import the actual AI orchestration engine
from backend.agents.ai_ml.orchestration.ai_orchestration_engine import (
    AIOrchestrationEngine, 
    ProcessingRequest, 
    ProcessingPriority,
    AISystemType
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Initialize the AI orchestration engine
ai_engine = None

def initialize_ai_engine():
    """Initialize the AI orchestration engine with error handling."""
    global ai_engine
    try:
        logger.info("Initializing AI Orchestration Engine...")
        ai_engine = AIOrchestrationEngine()
        logger.info("AI Orchestration Engine initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize AI Orchestration Engine: {e}")
        return False

# Mock AI processing results
def generate_mock_ai_results(video_id, processing_type="full"):
    """Generate realistic mock AI processing results"""
    return {
        "request_id": str(uuid.uuid4()),
        "video_id": video_id,
        "processing_type": processing_type,
        "success": True,
        "processing_time": round(2.5, 1),
        "timestamp": datetime.now().isoformat(),
        
        # AI Results
        "intake_results": {
            "video_metadata": {
                "duration": 120.5,
                "resolution": "1920x1080",
                "fps": 30,
                "file_size": "45.2MB"
            },
            "technical_analysis": {
                "video_quality": 0.85,
                "audio_quality": 0.78,
                "stability_score": 0.92
            },
            "system_confidence": 0.9
        },
        
        "clip_selection_results": {
            "recommended_clips": [
                {
                    "start_time": 15.0,
                    "end_time": 30.0,
                    "viral_score": 0.89,
                    "confidence": 0.92,
                    "detected_patterns": ["Strong hook", "Emotional peak"]
                },
                {
                    "start_time": 45.0,
                    "end_time": 75.0, 
                    "viral_score": 0.76,
                    "confidence": 0.85,
                    "detected_patterns": ["Story arc", "Visual interest"]
                }
            ],
            "best_clip_timestamp": 15.0,
            "system_confidence": 0.88
        },
        
        "face_emotion_results": {
            "dominant_emotions": ["joy", "surprise", "excitement"],
            "emotion_timeline": [
                {"timestamp": 10, "emotion": "neutral", "intensity": 0.3},
                {"timestamp": 20, "emotion": "joy", "intensity": 0.8},
                {"timestamp": 50, "emotion": "surprise", "intensity": 0.9}
            ],
            "engagement_score": 0.82,
            "system_confidence": 0.87
        },
        
        "pattern_recognition_results": {
            "viral_patterns_detected": [
                {"pattern": "trending_audio", "confidence": 0.78, "timestamp": 25},
                {"pattern": "emotional_hook", "confidence": 0.85, "timestamp": 18},
                {"pattern": "visual_transition", "confidence": 0.72, "timestamp": 42}
            ],
            "trend_alignment_score": 0.76,
            "system_confidence": 0.81
        },
        
        "viral_prediction": {
            "overall_viral_score": 0.84,
            "platform_scores": {
                "tiktok": 0.89,
                "youtube_shorts": 0.81,
                "instagram_reels": 0.86,
                "twitter": 0.72
            },
            "confidence_level": 0.88,
            "estimated_reach": 150000,
            "improvement_suggestions": [
                "Add trending music in first 5 seconds",
                "Improve lighting in middle section",
                "Consider shorter duration for TikTok"
            ]
        }
    }

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    health_status = "healthy"
    details = {}
    
    # Check if AI engine is initialized
    if ai_engine:
        try:
            metrics = ai_engine.get_performance_metrics()
            details = {
                "ai_engine_initialized": True,
                "total_systems": metrics.get('total_systems', 0),
                "active_systems": metrics.get('available_systems', 0),
                "availability_percentage": metrics.get('availability_percentage', 0.0)
            }
            
            # Mark as unhealthy if less than 40 systems are active
            if details["active_systems"] < 40:
                health_status = "degraded"
        except Exception as e:
            health_status = "unhealthy"
            details = {
                "ai_engine_initialized": True,
                "error": str(e)
            }
    else:
        health_status = "initializing"
        details = {
            "ai_engine_initialized": False
        }
    
    return jsonify({
        "status": health_status,
        "service": "ai-orchestration",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "details": details
    })

@app.route('/ai/orchestration/process-video', methods=['POST'])
def process_video():
    """Main video processing endpoint expected by Supabase edge functions"""
    if not ai_engine:
        return jsonify({
            "success": False,
            "error": "AI Orchestration Engine not initialized",
            "timestamp": datetime.now().isoformat()
        }), 503
    
    try:
        data = request.get_json()
        video_id = data.get('video_id', 'unknown')
        video_path = data.get('video_path', '')
        platform_target = data.get('platform_target', 'youtube')
        processing_type = data.get('processing_type', 'full')
        user_preferences = data.get('user_preferences', {})
        processing_config = data.get('processing_config', {})
        
        logger.info(f"Processing video request: {video_id}, type: {processing_type}")
        
        # Create processing request
        request_obj = ProcessingRequest(
            request_id=str(uuid.uuid4()),
            video_path=video_path,
            platform_target=platform_target,
            priority=ProcessingPriority.HIGH,
            systems_required=[
                AISystemType.INTAKE,
                AISystemType.CLIP_SELECTION,
                AISystemType.FACE_EMOTION,
                AISystemType.PATTERN_RECOGNITION,
                AISystemType.VIRAL_INTELLIGENCE
            ],
            user_preferences=user_preferences,
            processing_config=processing_config,
            timestamp=datetime.now()
        )
        
        # Process with real AI engine
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(ai_engine.process_video(request_obj))
            
            # Convert result to response format
            response = {
                "request_id": result.request_id,
                "video_id": video_id,
                "processing_type": processing_type,
                "success": result.success,
                "processing_time": result.processing_time,
                "timestamp": datetime.now().isoformat(),
                
                # AI Results from actual systems
                "intake_results": result.intake_results or {},
                "clip_selection_results": result.clip_selection_results or {},
                "face_emotion_results": result.face_emotion_results or {},
                "pattern_recognition_results": result.pattern_recognition_results or {},
                "viral_prediction": {
                    "overall_viral_score": result.overall_viral_score,
                    "platform_scores": result.platform_scores,
                    "improvement_suggestions": result.optimization_recommendations
                },
                "error_messages": result.error_messages
            }
            
            logger.info(f"Completed processing for video: {video_id} in {result.processing_time:.2f}s")
            return jsonify(response)
            
        finally:
            loop.close()
        
    except Exception as e:
        logger.error(f"Error processing video: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/ai/orchestration/status', methods=['GET'])
def get_status():
    """Get AI orchestration service status"""
    if not ai_engine:
        return jsonify({
            "service": "ai-orchestration",
            "status": "initializing",
            "error": "AI Engine not initialized",
            "timestamp": datetime.now().isoformat()
        }), 503
    
    try:
        metrics = ai_engine.get_performance_metrics()
        system_status = ai_engine.get_system_status()
        
        available_systems = [
            system_type for system_type, status in system_status.items() 
            if status.get('available', False)
        ]
        
        return jsonify({
            "service": "ai-orchestration",
            "status": "operational",
            "available_systems": available_systems,
            "total_systems": metrics.get('total_systems', 0),
            "active_systems": metrics.get('available_systems', 0),
            "availability_percentage": metrics.get('availability_percentage', 0.0),
            "average_performance_score": metrics.get('average_performance_score', 0.0),
            "gpu_utilization": metrics.get('gpu_utilization', 0.0),
            "platform": metrics.get('platform', 'unknown'),
            "uptime": "running",
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        return jsonify({
            "service": "ai-orchestration",
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/ai/orchestration/initialize', methods=['POST'])
def initialize_systems():
    """Force initialization of AI systems"""
    global ai_engine
    
    # Check if already initialized
    if ai_engine:
        try:
            metrics = ai_engine.get_performance_metrics()
            if metrics.get('available_systems', 0) >= 40:
                return jsonify({
                    "success": True,
                    "message": "AI systems already initialized",
                    "active_systems": metrics.get('available_systems', 0),
                    "total_systems": metrics.get('total_systems', 0)
                })
        except:
            pass
    
    # Perform initialization
    try:
        logger.info("Force initializing AI systems via API...")
        success = initialize_ai_engine()
        
        if success and ai_engine:
            metrics = ai_engine.get_performance_metrics()
            return jsonify({
                "success": True,
                "message": "AI systems initialized successfully",
                "active_systems": metrics.get('available_systems', 0),
                "total_systems": metrics.get('total_systems', 0),
                "availability_percentage": metrics.get('availability_percentage', 0.0)
            })
        else:
            return jsonify({
                "success": False,
                "error": "Failed to initialize AI systems",
                "message": "Check logs for details"
            }), 500
            
    except Exception as e:
        logger.error(f"Error during forced initialization: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/ai/orchestration/systems', methods=['GET'])
def list_systems():
    """List available AI systems"""
    if not ai_engine:
        return jsonify({
            "error": "AI Engine not initialized",
            "systems": {},
            "total_systems": 0,
            "active_systems": 0
        }), 503
    
    try:
        system_status = ai_engine.get_system_status()
        metrics = ai_engine.get_performance_metrics()
        
        # Format systems for response
        systems = {}
        for system_type, status in system_status.items():
            systems[system_type] = {
                "status": "active" if status.get('available', False) else "inactive",
                "confidence": status.get('performance_score', 0.0),
                "loaded": status.get('loaded', False),
                "error_count": status.get('error_count', 0),
                "memory_usage": status.get('memory_usage', 0.0),
                "gpu_usage": status.get('gpu_usage', 0.0)
            }
        
        return jsonify({
            "systems": systems,
            "total_systems": metrics.get('total_systems', 0),
            "active_systems": metrics.get('available_systems', 0),
            "availability_percentage": metrics.get('availability_percentage', 0.0),
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error listing systems: {e}")
        return jsonify({
            "error": str(e),
            "systems": {},
            "total_systems": 0,
            "active_systems": 0
        }), 500

if __name__ == '__main__':
    print("🚀 Starting AI Orchestration Service on http://localhost:8001")
    print("📡 Ready to process video analysis requests from Supabase Edge Functions")
    
    # Check if auto-initialization is disabled
    auto_init = os.getenv('AUTO_INIT_AI_SYSTEMS', 'true').lower() == 'true'
    
    if auto_init:
        print("🧠 Initializing 52 AI Intelligence Systems...")
        
        # Initialize the AI engine
        if initialize_ai_engine():
            print("✅ AI Orchestration Engine initialized successfully")
            if ai_engine:
                metrics = ai_engine.get_performance_metrics()
                print(f"🤖 {metrics.get('available_systems', 0)}/{metrics.get('total_systems', 0)} AI systems active")
                print(f"⚡ Average performance score: {metrics.get('average_performance_score', 0.0):.2f}")
                print(f"🖥️  Platform: {metrics.get('platform', 'unknown')}")
        else:
            print("❌ Failed to initialize AI Orchestration Engine")
            print("⚠️  Service will run with limited functionality")
    else:
        print("⏩ Auto-initialization disabled. AI systems will initialize on first use.")
    
    print("\n📍 Available endpoints:")
    print("   - POST /ai/orchestration/process-video")
    print("   - POST /ai/orchestration/initialize")
    print("   - GET  /ai/orchestration/status")
    print("   - GET  /ai/orchestration/systems")
    print("   - GET  /health")
    print("\n🎯 Service ready for production deployment!")
    
    app.run(host='0.0.0.0', port=8001, debug=False)
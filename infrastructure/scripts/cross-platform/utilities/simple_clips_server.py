"""
Simple API server for testing clips endpoints without complex dependencies
"""

import os
import sys
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import httpx
from typing import Dict, Any, List, Optional

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

app = FastAPI(
    title="Simple Clips API Server",
    description="Test server for clips endpoints",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "simple-clips-api",
        "version": "1.0.0"
    }

@app.get("/api/clips/{video_id}")
async def get_clips_for_video(video_id: str):
    """Get all clips for a specific video"""
    try:
        # Return dummy data for testing since no clips exist in DB
        clips = [{
            "id": f"clip-{video_id}-1",
            "title": "Test Clip 1",
            "description": "This is a test clip",
            "startTime": 10.0,
            "endTime": 25.0,
            "duration": 15.0,
            "viralScore": 85,
            "engagement": {
                "views": 1000,
                "likes": 50,
                "shares": 10,
                "comments": 5
            },
            "platforms": {
                "tiktok": {"score": 85, "optimal": True, "reason": "Great hook and pacing"},
                "instagram": {"score": 80, "optimal": False, "reason": "Good content but could be shorter"},
                "youtube": {"score": 75, "optimal": False, "reason": "Needs more context"},
                "twitter": {"score": 70, "optimal": False, "reason": "Too long for Twitter"}
            },
            "aiInsights": {
                "hook_strength": 90,
                "emotional_impact": 85,
                "trend_alignment": 80,
                "audio_quality": 95,
                "visual_appeal": 88,
                "pacing_score": 92
            },
            "thumbnailUrl": f"/api/thumbnail/clip-{video_id}-1",
            "selected": False,
            "tags": ["funny", "trending", "ai-generated"],
            "moments": [],
            "recommended_hashtags": ["#funny", "#trending", "#viral"],
            "optimal_posting_time": "7:00 PM - 9:00 PM",
            "target_audience": ["Gen Z", "Millennials"],
            "ai_generated": True,
            "confidence_score": 0.85,
            "created_at": "2025-01-31T10:00:00Z"
        }]
        
        analytics = {
            "total_clips": 1,
            "avg_viral_score": 85,
            "best_platform": "TikTok",
            "estimated_reach": 1000,
            "optimal_duration": 15.0,
            "trending_elements": ["funny", "trending", "ai-generated"]
        }
        
        return JSONResponse(content={
            "success": True,
            "data": {
                "clips": clips,
                "analytics": analytics,
                "total_clips": len(clips),
                "video_id": video_id
            }
        })
        
    except Exception as e:
        print(f"Error fetching clips for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch clips: {str(e)}")

@app.get("/api/clips/recent")
async def get_recent_clips(limit: int = Query(default=20, le=50)):
    """Get recent clips from all users"""
    try:
        clips = [{
            "id": "recent-clip-1",
            "title": "Recent Viral Clip",
            "duration": 12.5,
            "viralScore": 92,
            "engagement": {
                "views": 5000,
                "likes": 250,
                "shares": 50,
                "comments": 25
            },
            "aiInsights": {
                "hook_strength": 95,
                "emotional_impact": 90,
                "trend_alignment": 88
            },
            "tags": ["trending", "viral", "ai-generated"],
            "created_at": "2025-01-31"
        }]
        
        return JSONResponse(content={
            "success": True,
            "data": {
                "clips": clips,
                "total_clips": len(clips)
            }
        })
        
    except Exception as e:
        print(f"Error fetching recent clips: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch recent clips: {str(e)}")

if __name__ == "__main__":
    print("Starting Simple Clips API Server on port 8000...")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )


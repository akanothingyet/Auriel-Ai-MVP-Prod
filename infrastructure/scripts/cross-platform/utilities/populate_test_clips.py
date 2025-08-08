#!/usr/bin/env python3
"""
Simple script to populate database with test clips for development
"""

import asyncio
import asyncpg
import json
import random
from datetime import datetime, timedelta
import uuid

# Database connection details
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'auriel_ai_db',
    'user': 'postgres',
    'password': 'AurielDB2024!'
}

async def populate_test_data():
    """Populate database with test clips"""
    
    print("Connecting to database...")
    conn = await asyncpg.connect(**DB_CONFIG)
    
    try:
        # Use test IDs since users/teams tables don't exist
        user_id = str(uuid.uuid4())
        team_id = str(uuid.uuid4())
        
        # Create a test video
        video_id = str(uuid.uuid4())
        await conn.execute("""
            INSERT INTO videos (
                id, title, description, file_path, file_size, duration,
                resolution, fps, format, user_id, team_id, processing_status,
                created_at, updated_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
        """, 
            video_id,
            "Sample Marketing Video",
            "Product demo with multiple engaging segments",
            "/uploads/sample-video.mp4",
            52428800,  # 50MB
            180.5,     # 3 minutes
            "1920x1080",
            30.0,
            "mp4",
            user_id,
            team_id,
            "completed",
            datetime.now(),
            datetime.now()
        )
        
        print(f"Created video: {video_id}")
        
        # Create multiple test clips
        clip_segments = [
            {"start": 5.0, "end": 15.0, "title": "Hook - Attention Grabber", "viral_score": 0.92},
            {"start": 20.0, "end": 35.0, "title": "Product Reveal", "viral_score": 0.85},
            {"start": 45.0, "end": 60.0, "title": "Key Features Demo", "viral_score": 0.78},
            {"start": 65.0, "end": 80.0, "title": "Customer Testimonial", "viral_score": 0.88},
            {"start": 90.0, "end": 105.0, "title": "Problem Solution Fit", "viral_score": 0.83},
            {"start": 120.0, "end": 135.0, "title": "Call to Action", "viral_score": 0.75},
            {"start": 140.0, "end": 155.0, "title": "Behind the Scenes", "viral_score": 0.70},
            {"start": 160.0, "end": 175.0, "title": "Final Message", "viral_score": 0.80}
        ]
        
        clips_created = 0
        for segment in clip_segments:
            clip_id = str(uuid.uuid4())
            
            # AI metadata
            ai_metadata = {
                "confidence": segment["viral_score"],
                "viral_score": segment["viral_score"],
                "engagement_prediction": random.uniform(0.6, 0.95),
                "platform_scores": {
                    "tiktok": random.uniform(0.7, 0.95),
                    "youtube_shorts": random.uniform(0.65, 0.90),
                    "instagram_reels": random.uniform(0.7, 0.92)
                },
                "detected_elements": [
                    "engaging_hook" if segment["viral_score"] > 0.8 else "standard_content",
                    "clear_message",
                    "visual_appeal"
                ],
                "optimization_suggestions": [
                    "Add trending audio for TikTok",
                    "Include captions for accessibility",
                    "Optimize thumbnail for clicks"
                ]
            }
            
            await conn.execute("""
                INSERT INTO video_clips (
                    id, video_id, name, start_time, end_time,
                    ai_confidence_score, viral_prediction_score, 
                    platform_optimizations, metadata,
                    created_at, updated_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            """,
                clip_id,
                video_id,
                segment["title"],
                segment["start"],
                segment["end"],
                segment["viral_score"],
                segment["viral_score"],
                json.dumps(ai_metadata["platform_scores"]),
                json.dumps(ai_metadata),
                datetime.now(),
                datetime.now()
            )
            
            clips_created += 1
            print(f"Created clip: {segment['title']} (Score: {segment['viral_score']})")
        
        print(f"\nSuccessfully created {clips_created} test clips!")
        
        # Query to verify
        clip_count = await conn.fetchval("SELECT COUNT(*) FROM video_clips")
        print(f"Total clips in database: {clip_count}")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        await conn.close()
        print("Database connection closed")

if __name__ == "__main__":
    asyncio.run(populate_test_data())
#!/usr/bin/env python3
"""
Process Uploaded Video Script
Automates the video processing workflow after uploading to Directus
"""

import requests
import json
import sys
import time

# Configuration - Use environment variables with fallbacks
DIRECTUS_URL = os.getenv('DIRECTUS_URL', "http://localhost:8055")
AI_ORCHESTRATION_URL = os.getenv('AI_ORCHESTRATOR_URL', os.getenv('AI_BRIDGE_URL', "http://localhost:8001"))
DIRECTUS_EMAIL = "os.getenv('LEGACY_ADMIN_EMAIL')"
DIRECTUS_PASSWORD = os.getenv("LEGACY_ADMIN_PASSWORD")

def get_directus_token():
    """Get authentication token from Directus"""
    response = requests.post(f"{DIRECTUS_URL}/auth/login", json={
        "email": DIRECTUS_EMAIL,
        "password": DIRECTUS_PASSWORD
    })
    if response.status_code == 200:
        return response.json()["data"]["access_token"]
    else:
        raise Exception(f"Failed to authenticate: {response.text}")

def create_video_record(token, file_id, title, filename, file_size_mb):
    """Create video record in Directus"""
    headers = {"Authorization": f"Bearer {token}"}
    
    video_data = {
        "title": title,
        "original_filename": filename,
        "storage_path": f"/uploads/{filename}",
        "file_size_mb": file_size_mb,
        "status": "uploaded"
    }
    
    response = requests.post(f"{DIRECTUS_URL}/items/videos", 
                           json=video_data, headers=headers)
    
    if response.status_code == 200:
        return response.json()["data"]["id"]
    else:
        raise Exception(f"Failed to create video record: {response.text}")

def trigger_ai_processing(video_id, video_path):
    """Trigger AI processing for the video"""
    processing_data = {
        "video_id": video_id,
        "video_path": video_path,
        "platform_target": "youtube",
        "systems_required": [
            "clip_selection", 
            "face_emotion", 
            "pattern_recognition",
            "viral_intelligence"
        ],
        "processing_config": {
            "enable_progress_tracking": True,
            "platforms": ["youtube", "tiktok", "instagram"]
        }
    }
    
    response = requests.post(f"{AI_ORCHESTRATION_URL}/ai/orchestration/process-video",
                           json=processing_data)
    
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Failed to trigger AI processing: {response.text}")

def update_video_with_results(token, video_id, ai_results):
    """Update video record with AI processing results"""
    headers = {"Authorization": f"Bearer {token}"}
    
    update_data = {
        "status": "processing_complete",
        "viral_score": ai_results.get("overall_viral_score", 0),
        "clips_generated": len(ai_results.get("clip_selection_results", {}).get("recommended_clips", [])),
        "processing_completed_at": ai_results.get("timestamp")
    }
    
    response = requests.patch(f"{DIRECTUS_URL}/items/videos/{video_id}",
                            json=update_data, headers=headers)
    
    return response.status_code == 200

def main():
    if len(sys.argv) != 5:
        print("Usage: python process_uploaded_video.py <file_id> <title> <filename> <file_size_mb>")
        print("Example: python process_uploaded_video.py abc123 'My Video' 'video.mp4' 25.5")
        sys.exit(1)
    
    file_id, title, filename, file_size_mb = sys.argv[1:5]
    file_size_mb = float(file_size_mb)
    
    try:
        print("🔐 Getting authentication token...")
        token = get_directus_token()
        
        print("📝 Creating video record...")
        video_id = create_video_record(token, file_id, title, filename, file_size_mb)
        print(f"✅ Video record created: {video_id}")
        
        print("🤖 Triggering AI processing...")
        ai_results = trigger_ai_processing(video_id, f"/uploads/{filename}")
        print(f"✅ AI processing complete!")
        print(f"   🎯 Viral Score: {ai_results.get('overall_viral_score', 'N/A')}")
        print(f"   🎬 Clips Generated: {len(ai_results.get('clip_selection_results', {}).get('recommended_clips', []))}")
        
        print("💾 Updating video record with results...")
        update_video_with_results(token, video_id, ai_results)
        
        print("\n🎉 PROCESSING COMPLETE!")
        print(f"   📹 Video ID: {video_id}")
        print(f"   🏆 Viral Score: {ai_results.get('overall_viral_score', 'N/A')}")
        print(f"   📊 Platform Scores:")
        for platform, score in ai_results.get('platform_scores', {}).items():
            print(f"      {platform}: {score}")
        
        print(f"\n📋 View results at: {DIRECTUS_URL}/admin/content/videos/{video_id}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
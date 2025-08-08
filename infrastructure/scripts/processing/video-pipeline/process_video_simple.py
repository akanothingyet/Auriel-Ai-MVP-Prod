#!/usr/bin/env python3
"""
Simple Video Processing Script for Auriel AI
Processes uploaded videos with interactive prompts
"""

import requests
import json
import sys
import os

# Add path for service discovery
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.core.service_discovery import get_directus_url, get_ai_orchestrator_url

# Configuration - Use environment variables with fallbacks
DIRECTUS_URL = os.getenv('DIRECTUS_URL', get_directus_url())
AI_ORCHESTRATION_URL = os.getenv('AI_ORCHESTRATOR_URL', os.getenv('AI_BRIDGE_URL', get_ai_orchestrator_url()))
DIRECTUS_EMAIL = "os.getenv('LEGACY_ADMIN_EMAIL')"
DIRECTUS_PASSWORD = os.getenv("LEGACY_ADMIN_PASSWORD")

def get_directus_token():
    """Get authentication token from Directus"""
    try:
        response = requests.post(f"{DIRECTUS_URL}/auth/login", json={
            "email": DIRECTUS_EMAIL,
            "password": DIRECTUS_PASSWORD
        })
        if response.status_code == 200:
            return response.json()["data"]["access_token"]
        else:
            print(f"❌ Authentication failed: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Connection error: {e}")
        return None

def create_video_record(token, file_id, title, filename, file_size_mb):
    """Create video record in Directus"""
    headers = {"Authorization": f"Bearer {token}"}
    
    video_data = {
        "title": title,
        "original_filename": filename,
        "storage_path": f"/uploads/{filename}",
        "file_size_mb": file_size_mb,
        "status": "uploading"
    }
    
    try:
        response = requests.post(f"{DIRECTUS_URL}/items/videos", 
                               json=video_data, headers=headers)
        
        if response.status_code == 200:
            return response.json()["data"]["id"]
        else:
            print(f"❌ Failed to create video record: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error creating video record: {e}")
        return None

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
    
    try:
        response = requests.post(f"{AI_ORCHESTRATION_URL}/ai/orchestration/process-video",
                               json=processing_data)
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ AI processing failed: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error triggering AI processing: {e}")
        return None

def update_video_with_results(token, video_id, ai_results):
    """Update video record with AI processing results"""
    headers = {"Authorization": f"Bearer {token}"}
    
    update_data = {
        "status": "processing_complete",
        "viral_score": ai_results.get("overall_viral_score", 0),
        "clips_generated": len(ai_results.get("clip_selection_results", {}).get("recommended_clips", [])),
        "processing_completed_at": ai_results.get("timestamp")
    }
    
    try:
        response = requests.patch(f"{DIRECTUS_URL}/items/videos/{video_id}",
                                json=update_data, headers=headers)
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error updating video record: {e}")
        return False

def main():
    print("🎬 Auriel AI Video Processing")
    print("=" * 40)
    
    # Get inputs interactively or from command line
    if len(sys.argv) == 5:
        # Command line arguments
        file_id, title, filename, file_size_mb = sys.argv[1:5]
        file_size_mb = float(file_size_mb)
    else:
        # Interactive mode
        print("Enter the following information:")
        file_id = input("📁 File ID: ").strip()
        title = input("📝 Video Title: ").strip()
        filename = input("🎥 Filename: ").strip()
        file_size_mb = float(input("📊 File Size (MB): ").strip())
    
    print(f"\n📋 Processing Details:")
    print(f"   File ID: {file_id}")
    print(f"   Title: {title}")
    print(f"   Filename: {filename}")
    print(f"   Size: {file_size_mb} MB")
    
    try:
        print("\n🔐 Getting authentication token...")
        token = get_directus_token()
        if not token:
            return
        
        print("✅ Authentication successful!")
        
        print("\n📝 Creating video record...")
        video_id = create_video_record(token, file_id, title, filename, file_size_mb)
        if not video_id:
            return
            
        print(f"✅ Video record created: {video_id}")
        
        print("\n🤖 Triggering AI processing...")
        ai_results = trigger_ai_processing(video_id, f"/uploads/{filename}")
        if not ai_results:
            return
            
        print("✅ AI processing complete!")
        
        print("\n💾 Updating video record with results...")
        if update_video_with_results(token, video_id, ai_results):
            print("✅ Video record updated!")
        
        # Display results
        print("\n" + "=" * 50)
        print("🎉 PROCESSING COMPLETE!")
        print("=" * 50)
        print(f"📹 Video ID: {video_id}")
        print(f"🏆 Overall Viral Score: {ai_results.get('overall_viral_score', 'N/A')}")
        
        clips = ai_results.get('clip_selection_results', {}).get('recommended_clips', [])
        print(f"🎬 Clips Generated: {len(clips)}")
        
        if clips:
            print("\n📊 Recommended Clips:")
            for i, clip in enumerate(clips, 1):
                print(f"   Clip {i}: {clip['start_time']}s - {clip['end_time']}s (Score: {clip['viral_score']})")
        
        platform_scores = ai_results.get('platform_scores', {})
        if platform_scores:
            print("\n📱 Platform Scores:")
            for platform, score in platform_scores.items():
                print(f"   {platform.replace('_', ' ').title()}: {score}")
        
        print(f"\n📋 View full results at: {DIRECTUS_URL}/admin/content/videos/{video_id}")
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    main()
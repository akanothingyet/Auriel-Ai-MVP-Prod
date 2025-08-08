#!/usr/bin/env python3
"""
Deploy Edge Function to Supabase using direct API calls
"""
import requests
import json
import os

def deploy_edge_function():
    project_id = os.getenv('SUPABASE_PROJECT_ID')
    personal_token = os.getenv('SUPABASE_PERSONAL_TOKEN')
    
    if not project_id or not personal_token:
        raise ValueError("SUPABASE_PROJECT_ID and SUPABASE_PERSONAL_TOKEN must be set in environment variables")
    
    # Read the function code
    with open('supabase/functions/process-video/index.ts', 'r') as f:
        function_code = f.read()
    
    # Deploy via API
    url = f"https://api.supabase.com/v1/projects/{project_id}/functions"
    headers = {
        "Authorization": f"Bearer {personal_token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "slug": "process-video",
        "source": function_code,
        "verify_jwt": False
    }
    
    response = requests.post(url, headers=headers, json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
    
    return response.status_code == 200

if __name__ == "__main__":
    success = deploy_edge_function()
    if success:
        print("✅ Edge function deployed successfully!")
    else:
        print("❌ Deployment failed")
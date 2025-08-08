#!/usr/bin/env python3
"""
Debug Upload Test - Minimal FastAPI server to test upload
"""

import os
import sys
from pathlib import Path

# Setup paths
project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "backend"))

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
import uvicorn

app = FastAPI()

@app.post("/debug-upload")
async def debug_upload(
    file: UploadFile = File(...),
    user_id: str = Form(None)
):
    """Debug upload endpoint to test what's happening"""
    try:
        print(f"Received file: {file.filename}")
        print(f"Content type: {file.content_type}")
        print(f"User ID: {user_id}")
        
        # Read file content
        content = await file.read()
        print(f"File size: {len(content)} bytes")
        
        # Save to uploads directory
        uploads_dir = "uploads"
        os.makedirs(uploads_dir, exist_ok=True)
        
        file_path = os.path.join(uploads_dir, f"debug_{file.filename}")
        with open(file_path, 'wb') as f:
            f.write(content)
        
        print(f"Saved file to: {file_path}")
        
        return {
            "success": True,
            "filename": file.filename,
            "size": len(content),
            "saved_to": file_path,
            "user_id": user_id
        }
        
    except Exception as e:
        print(f"Error in debug upload: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002, log_level="info")
# Auriel AI - Quick Start Guide

## 🚀 Immediate Working Solution

This guide gets you up and running with a working video upload server in under 2 minutes.

## Prerequisites

Make sure you have Python 3.8+ installed:
```bash
python --version
```

## Option 1: Automatic Launcher (Recommended)

The launcher will try the full server first, then fall back to the simple server if there are dependency issues.

```bash
# 1. Navigate to the project directory
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

# 2. Install minimal dependencies
pip install fastapi uvicorn python-multipart

# 3. Run the launcher
python start_server.py
```

## Option 2: Simple Server (Guaranteed to Work)

If you want to skip dependency checking and go straight to the working server:

```bash
# 1. Navigate to the project directory
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

# 2. Install minimal dependencies
pip install fastapi uvicorn python-multipart

# 3. Run the simple server directly
python simple_server.py
```

## Option 3: Full Server (If All Dependencies Available)

To run the full featured server with all modules:

```bash
# 1. Navigate to the project directory
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

# 2. Add project to Python path and run
set PYTHONPATH=%PYTHONPATH%;.
python backend/api/main.py
```

## 🌐 Accessing the Server

Once any server starts successfully, you'll see:

```
🚀 Starting Auriel AI Server...
🌐 Server available at: http://localhost:8000
📄 Upload page: http://localhost:8000/upload
🔧 API docs: http://localhost:8000/docs
```

## 📹 Testing Video Upload

### Using the Web Interface

1. **Open your browser** and go to: `http://localhost:8000/upload`
2. **Click the upload area** or drag & drop a video file
3. **Click "Upload Video"** button
4. **Check the result** - you should see:
   - ✅ Upload successful message
   - Upload ID
   - File information
   - Storage location

### Using the API Directly

Test with curl:
```bash
curl -X POST "http://localhost:8000/api/v1/storage/upload/direct" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@your_video.mp4"
```

### Expected Response

Successful upload returns:
```json
{
  "success": true,
  "upload_id": "upload_a1b2c3d4e5f6",
  "filename": "your_video.mp4",
  "storage_path": "20250202_143022_upload_a1b2c3d4e5f6_your_video.mp4",
  "file_size": 15728640,
  "message": "File uploaded successfully"
}
```

## 🔍 Verification Steps

### 1. Check Server Health
```bash
curl http://localhost:8000/health
```

Should return:
```json
{
  "status": "healthy",
  "timestamp": "2025-02-02T14:30:22.123456",
  "upload_directory": "C:\\...\\uploads",
  "uploads_count": 0
}
```

### 2. Check File Storage
- Files are saved to: `uploads/` directory in the project root
- Each file gets a unique timestamp and ID

### 3. List Uploads
```bash
curl http://localhost:8000/uploads
```

## 🐛 Troubleshooting

### "No module named 'backend'" Error

**Solution 1:** Use the launcher script
```bash
python start_server.py
```

**Solution 2:** Set Python path manually
```bash
# Windows
set PYTHONPATH=%PYTHONPATH%;.
python backend/api/main.py

# Linux/Mac
export PYTHONPATH=$PYTHONPATH:.
python backend/api/main.py
```

**Solution 3:** Use the simple server
```bash
python simple_server.py
```

### Import Errors for Complex Dependencies

The simple server avoids complex dependencies. Use it for immediate testing:
```bash
python simple_server.py
```

### "[object Object]" Error in Frontend

This has been fixed in the updated template. The error handling now shows proper error messages instead of object representations.

### Port Already in Use

If port 8000 is busy, kill the existing process or use a different port:

```bash
# Kill existing process (Windows)
netstat -ano | findstr :8000
taskkill /PID <PID_NUMBER> /F

# Use different port
uvicorn simple_server:app --port 8001
```

### File Upload Fails

1. **Check file type** - Only video files are allowed: .mp4, .avi, .mov, .mkv, .webm, .flv, .wmv
2. **Check file size** - Default limit is 10GB
3. **Check permissions** - Make sure the uploads directory is writable
4. **Check logs** - Server will show detailed error messages

## 📁 File Structure

```
uploads/                          # Created automatically
├── 20250202_143022_upload_a1b2c3d4e5f6_video1.mp4
└── 20250202_143025_upload_b2c3d4e5f6a1_video2.mov

simple_server.py                  # Minimal working server
start_server.py                   # Smart launcher
backend/api/main.py              # Full featured server
backend/gui/templates/index.html  # Web interface
```

## 🔧 Next Steps

Once you have uploads working:

1. **Test with various video formats** (.mp4, .mov, .avi, etc.)
2. **Check the uploads directory** to see stored files
3. **Use the API docs** at `http://localhost:8000/docs` to explore endpoints
4. **Build additional features** on top of the working upload system

## 💡 Development Tips

- **Simple server** is perfect for initial development and testing
- **Full server** includes all AI processing features (when dependencies are met)
- **Launcher script** automatically chooses the best option
- **Error handling** now shows clear messages instead of object dumps
- **CORS is enabled** for frontend development

## 🆘 Getting Help

If you're still having issues:

1. **Check the console output** for specific error messages
2. **Verify Python version** is 3.8 or higher
3. **Try the simple server** first: `python simple_server.py`
4. **Check file permissions** in the project directory
5. **Make sure ports are available** (8000 by default)

The simple server should work immediately with minimal dependencies!
# 🚀 Auriel AI - Command Reference Sheet

## 📁 Navigation
```bash
# Go to project root
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

# Go to MCP server
cd mcp-server

# Go to migration folder
cd migration
```

## 🧪 Testing Commands
```bash
# Test MCP connection (run from project root)
python test_simple_connection.py

# Test AI integration (requires numpy)
python test_ai_windows.py

# Add test training video
python add_test_video.py
```

## 📹 Video Upload Commands
```bash
# Upload single video for processing
python upload_video.py

# Upload viral/training video with metrics
python upload_training_video.py

# Batch upload from folder
python batch_upload_videos.py
```

## 🔧 Configuration Commands
```bash
# Update Supabase credentials
cd migration
python update_config.py

# View current credentials
notepad mcp-server\.env
```

## 📦 Installation Commands
```bash
# Install all AI systems (52 total)
pip install -r requirements_ai_complete.txt

# Install minimal dependencies
pip install numpy pandas scikit-learn

# Install specific AI category
pip install librosa soundfile  # Audio
pip install opencv-python yolox  # Video
pip install transformers diffusers  # AI models
```

## 🗄️ SQL Commands (Run in Supabase SQL Editor)
```sql
-- Check training videos
SELECT * FROM training_videos;

-- Check learned patterns
SELECT * FROM learned_patterns;

-- View viral content
SELECT * FROM training_videos 
WHERE viral_score > 70 
ORDER BY viral_score DESC;

-- Update viral scores
UPDATE training_videos 
SET viral_score = 85 
WHERE id = 'your-video-id';

-- Create test user (if needed)
INSERT INTO users (id, email) 
VALUES ('123e4567-e89b-12d3-a456-426614174000', 'test@example.com');
```

## 🔍 Debug Commands
```bash
# Clear Python cache
for /d /r . %d in (__pycache__) do @if exist "%d" rd /s /q "%d"

# Check MCP server directly
cd mcp-server
node server.js

# View error logs
type mcp-server\error.log 2>nul || echo "No error log"
```

## 📊 Supabase Dashboard URLs
```
# Replace PROJECT_ID with your actual project ID
https://supabase.com/dashboard/project/ryaslcbcnlufyrrszusg/editor
https://supabase.com/dashboard/project/ryaslcbcnlufyrrszusg/storage
https://supabase.com/dashboard/project/ryaslcbcnlufyrrszusg/settings/api
```

## 🎯 Common Tasks

### Upload Your First Video
```bash
python upload_video.py
# Enter: C:\path\to\your\video.mp4
# Platforms: tiktok,instagram,youtube
```

### Add Viral Training Content
```bash
python upload_training_video.py
# URL: https://www.tiktok.com/@user/video/123
# Platform: 1 (TikTok)
# Views: 1000000
# Likes: 100000
# Shares: 20000
```

### Check System Status
```bash
python test_simple_connection.py
# Should show training videos and patterns
```

### Install AI for Video Processing
```bash
# Minimal for testing
pip install opencv-python numpy transformers

# Full installation
pip install -r requirements_ai_complete.txt
```

## 📝 Important IDs & Values
```
Test User ID: 123e4567-e89b-12d3-a456-426614174000
Supabase URL: https://ryaslcbcnlufyrrszusg.supabase.co
Project Root: C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp
```

## 🆘 Troubleshooting
```bash
# Connection failed
1. Check mcp-server\.env has correct credentials
2. Remove trailing / from SUPABASE_URL
3. Ensure service key is correct

# Import errors
1. Clear __pycache__ folders
2. Check Python path: python --version
3. Install missing module: pip install [module]

# Database errors
1. Check table exists in Supabase
2. Verify user exists (for foreign keys)
3. Check column names match
```

## 🚀 Quick Start Sequence
```bash
1. cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
2. python test_simple_connection.py  # Verify connection
3. python upload_training_video.py   # Add viral content
4. python upload_video.py           # Upload for processing
5. pip install -r requirements_ai_complete.txt  # Install AI
```

Save this for quick reference!

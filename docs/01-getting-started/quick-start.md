# 5-Minute Quick Start Guide

Get Auriel AI up and running quickly with this streamlined guide.

## Prerequisites Check

Before starting, ensure you have:
- ✅ Docker Desktop installed and running
- ✅ Python 3.11+ installed
- ✅ Node.js 20+ installed
- ✅ 16GB+ RAM available
- ✅ 50GB+ free disk space

> **Need help installing?** See the [complete installation guide](installation.md).

## Step 1: Get the Code (30 seconds)

```bash
# Clone the repository
git clone https://github.com/your-org/auriel-ai-mvp.git
cd auriel-ai-mvp
```

## Step 2: Run Setup (2 minutes)

The setup script automatically configures everything:

### macOS (Recommended)
```bash
chmod +x setup_auriel_ai_macos.sh
./setup_auriel_ai_macos.sh
```

### Linux
```bash
chmod +x setup_auriel_ai_linux.sh
./setup_auriel_ai_linux.sh
```

### Windows
```powershell
.\setup_auriel_ai_windows.ps1
```

**What the setup does:**
- 🔧 Installs Python dependencies
- 🐳 Builds Docker containers
- 📊 Sets up PostgreSQL database
- ⚡ Configures Redis cache
- 🎛️ Initializes Directus CMS
- 🤖 Prepares 52 AI systems
- 👤 Creates admin user

## Step 3: Start the System (30 seconds)

```bash
./start_auriel_ai.sh
```

Wait for all services to start (you'll see health checks pass).

## Step 4: Access the Dashboard (10 seconds)

Open your browser and go to:
**http://localhost:8055/admin**

### Default Login Credentials
- **Email**: `admin@auriel.ai`
- **Password**: `AurielAI2024!`

> **Security Note**: Change these credentials after first login!

## Step 5: Process Your First Video (2 minutes)

### Option A: Use the Web Interface
1. In Directus, click **"Files"** in the sidebar
2. Drag and drop a video file (MP4, MOV, AVI supported)
3. Wait for upload to complete
4. Go to **"Content"** → **"Videos"** 
5. Click **"Generate Clips"** on your uploaded video

### Option B: Use the Command Line
```bash
# Process a test video
python generate_clips_consistent.py

# Or process your own video
python upload_video.py /path/to/your/video.mp4
```

### What Happens During Processing
- 🎥 **Video Analysis** - AI systems analyze content, audio, and visuals
- 🧠 **Viral Prediction** - Algorithms identify the most engaging segments  
- ✂️ **Clip Generation** - Creates optimized clips for each platform
- 📊 **Scoring** - Assigns viral potential scores to each clip
- 📱 **Format Optimization** - Optimizes for TikTok, YouTube Shorts, Instagram, etc.

## Step 6: View Your Clips

### In the Dashboard
1. Navigate to **"Content"** → **"Clips"**
2. Browse generated clips with viral scores
3. Preview clips directly in the interface
4. Download clips for your preferred platform

### Expected Results
Each video generates:
- **3-8 clips** automatically selected by AI
- **Viral scores** from 0-100 for each clip
- **Platform-optimized versions** (9:16 vertical, 16:9 horizontal, 1:1 square)
- **Subtitles** and **closed captions** included
- **Metadata** with engagement predictions

## Success! You're Ready

### Your System Includes
- ✅ **52 AI Systems** - All active and processing
- ✅ **Multi-Platform Export** - TikTok, YouTube, Instagram ready
- ✅ **Admin Dashboard** - Full content management
- ✅ **API Access** - Ready for integrations
- ✅ **Real-time Processing** - Live progress updates

### Service URLs
- **Directus Admin**: http://localhost:8055/admin
- **API Endpoint**: http://localhost:8055/api
- **Health Monitor**: http://localhost:3001/health
- **Database**: postgresql://localhost:5432/auriel_ai_db

## Quick Health Check

Verify everything is working:

```bash
# Check Docker containers
docker ps

# Expected services:
# ✅ auriel-postgres  
# ✅ auriel-redis     
# ✅ auriel-directus  
# ✅ auriel-mcp       

# Test API connection
curl http://localhost:8055/server/health

# Test MCP server
curl http://localhost:3001/health
```

## Troubleshooting

### Services Won't Start
```bash
# Check Docker is running
docker --version

# Restart services
docker-compose down
docker-compose up -d

# Check logs
docker-compose logs -f
```

### Can't Access Dashboard
1. Verify URL: http://localhost:8055/admin
2. Check if port 8055 is available: `lsof -i :8055`
3. Try different browser or incognito mode
4. Check Directus logs: `docker-compose logs directus`

### Video Processing Fails
1. Verify video format is supported (MP4, MOV, AVI, WEBM)
2. Check file size < 500MB
3. Ensure FFmpeg is installed: `ffmpeg -version`
4. Check available disk space (need 5x video size free)

## What's Next?

Now that Auriel AI is running:

### Immediate Next Steps
1. **[Change Default Passwords](../02-guides/deployment.md#security-setup)** - Secure your installation
2. **[Configure API Keys](../02-guides/deployment.md#api-configuration)** - Enable all AI features
3. **[Process More Videos](../02-guides/development.md#video-processing)** - Try different content types

### Learn More
- **[Complete User Guide](../02-guides/README.md)** - Detailed usage instructions
- **[API Documentation](../03-api/README.md)** - Integrate with your applications
- **[System Architecture](../04-architecture/README.md)** - Understand how it works
- **[Deployment Guide](../02-guides/deployment.md)** - Production deployment

### Get Support
- **[Troubleshooting Guide](../02-guides/troubleshooting.md)** - Common issues and solutions
- **[GitHub Issues](https://github.com/your-org/auriel-ai-mvp/issues)** - Report bugs
- **[Community Discussions](https://github.com/your-org/auriel-ai-mvp/discussions)** - Ask questions

---

**🎉 Congratulations! You now have a complete AI video processing system running locally.**

**Ready to dive deeper?** → [User Guides](../02-guides/README.md)
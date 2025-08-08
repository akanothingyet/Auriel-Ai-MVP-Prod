# Getting Started with Auriel AI

Welcome to Auriel AI, a comprehensive AI-powered video processing platform that automatically generates viral clips optimized for social media platforms.

## Quick Navigation

- **[Installation Guide](installation.md)** - Complete setup instructions for all platforms
- **[Quick Start Guide](quick-start.md)** - Get up and running in 5 minutes  
- **[System Requirements](requirements.md)** - Hardware and software requirements

## What is Auriel AI?

Auriel AI uses 52 integrated AI systems to analyze, process, and optimize video content for maximum engagement across multiple social media platforms including TikTok, YouTube Shorts, Instagram Reels, Twitter, and LinkedIn.

### Key Features

- **52 AI Systems** - Advanced video analysis, pattern recognition, and content optimization
- **Multi-Platform Support** - Optimized exports for all major social platforms
- **Viral Prediction** - 85%+ accuracy in predicting viral potential
- **Fast Processing** - Generate clips in under 5 minutes
- **Team Collaboration** - Real-time collaboration and review workflows
- **Continuous Learning** - Improves predictions based on performance data

## Prerequisites

### System Requirements
- **Operating System**: macOS (Apple Silicon recommended), Linux, or Windows
- **RAM**: 16GB minimum, 32GB recommended
- **Storage**: 50GB free space
- **CPU**: 8+ cores recommended

### Software Requirements
- Docker Desktop
- Python 3.11 or higher
- Node.js 20 or higher
- FFmpeg (for video processing)
- Git

## ⚡ Quick Start (5 Minutes)

### Step 1: Clone the Repository
```bash
git clone https://github.com/your-org/auriel-ai-mvp.git
cd auriel-ai-mvp
```

### Step 2: Run the Setup Script

#### macOS (Recommended)
```bash
chmod +x setup_auriel_ai_macos.sh
./setup_auriel_ai_macos.sh
```

#### Linux
```bash
chmod +x setup_auriel_ai_linux.sh
./setup_auriel_ai_linux.sh
```

#### Windows
```powershell
.\setup_auriel_ai_windows.ps1
```

The setup script will automatically:
- ✅ Install required dependencies
- ✅ Set up Docker containers
- ✅ Configure environment variables
- ✅ Initialize the database
- ✅ Create default admin user

### Step 3: Start the System
```bash
./start_auriel_ai.sh
```

### Step 4: Access the Dashboard
Open your browser and navigate to:
- **URL**: http://localhost:8055/admin
- **Email**: ${LEGACY_ADMIN_EMAIL}
- **Password**: ${LEGACY_ADMIN_PASSWORD}

### Step 5: Process Your First Video
```bash
# Generate viral clips from a video
python generate_clips_consistent.py
```

## 🎯 What You Get

After setup, you'll have:
- ✅ **Directus CMS** - Content management interface
- ✅ **PostgreSQL Database** - Data storage
- ✅ **Redis Cache** - Performance optimization
- ✅ **MCP Server** - AI coordination
- ✅ **52 AI Systems** - Ready for video processing
- ✅ **Admin Dashboard** - Visual interface

## 📹 First Video Processing

### Upload a Video
1. Navigate to the Directus admin panel
2. Click on "Files" in the sidebar
3. Drag and drop your video file
4. Wait for upload completion

### Generate Clips
```bash
# Process the uploaded video
python generate_clips_consistent.py

# Or process a specific video
python upload_video.py /path/to/your/video.mp4
```

### View Results
1. Go to "Content" → "Clips" in Directus
2. View generated clips with viral scores
3. Download clips for each platform

## 🔧 Configuration

### Environment Variables
Key configuration is stored in `.env`:
```env
# Database
POSTGRES_PASSWORD=${APP_SECRET}
POSTGRES_DB=auriel_ai_db

# Redis
REDIS_PASSWORD=AurielRedis2024

# Directus
DIRECTUS_ADMIN_EMAIL=${LEGACY_ADMIN_EMAIL}
DIRECTUS_ADMIN_PASSWORD=${LEGACY_ADMIN_PASSWORD}

# API Keys (add your own)
OPENAI_API_KEY=your-key-here
```

### Video Processing Settings
Default settings (1080x1920 vertical format):
- **Quality**: 80
- **CRF**: 23
- **Preset**: medium
- **Bitrate**: 2000k video / 128k audio
- **FPS**: 30

## 🚦 Health Check

Verify all services are running:
```bash
# Check Docker containers
docker ps

# Test database connection
python test_simple_connection.py

# Check MCP server
curl http://localhost:3001/health
```

Expected output:
- ✅ auriel-postgres (healthy)
- ✅ auriel-redis (healthy)
- ✅ auriel-directus (healthy)
- ✅ auriel-mcp (healthy)

## 🆘 Troubleshooting

### Services Won't Start
```bash
# Reset and restart
docker-compose down
docker-compose up -d

# Check logs
docker-compose logs -f
```

### Can't Access Directus
1. Verify Docker is running: `docker ps`
2. Check Directus logs: `docker-compose logs directus`
3. Ensure port 8055 is not in use

### Video Processing Fails
1. Check FFmpeg: `ffmpeg -version`
2. Verify Python dependencies: `pip list`
3. Check available disk space

### Database Connection Issues
```bash
# Test connection
psql postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}

# Reset database (caution: deletes data)
./reset_database.sh
```

## 📚 Next Steps

Now that you have Auriel AI running:

1. **Explore the Dashboard** - Familiarize yourself with Directus
2. **Process Videos** - Try different video types
3. **Customize Settings** - Adjust viral scoring parameters
4. **Read Architecture Docs** - Understand the system design
5. **Join Development** - Contribute to the project

## Need Help?

- Common issues: See [Troubleshooting](../02-guides/troubleshooting.md)
- Development: See [Development Guide](../02-guides/development.md)  
- API: See [API Reference](../03-api/reference.md)
- Architecture: See [System Design](../04-architecture/system-design.md)

## Next Steps

After completing the getting started guides, explore:

- **[User Guides](../02-guides/README.md)** - Detailed usage instructions
- **[API Documentation](../03-api/README.md)** - Complete API reference
- **[System Architecture](../04-architecture/README.md)** - Technical architecture overview
- **[Operations Guide](../05-operations/README.md)** - Production operations

---

**Ready to get started?** → [Installation Guide](installation.md)
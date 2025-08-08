# 🤝 AURIEL AI - FRIEND HANDOFF GUIDE

## 👋 **Welcome to the Auriel AI Project!**

You're taking over a **fully functional AI-powered video processing system** that generates viral clips for social media platforms. Everything is documented, tested, and ready to run on your MacBook Pro M4 Max.

---

## 🚀 **INSTANT SETUP (5 MINUTES)**

### **Step 1: Run the Setup Script**
```bash
# Make executable and run
chmod +x setup_auriel_ai_macos.sh
./setup_auriel_ai_macos.sh
```

**This script automatically installs:**
- ✅ Homebrew (if needed)
- ✅ Docker Desktop for Apple Silicon
- ✅ Python 3.11 + dependencies
- ✅ Node.js 20 + MCP CLI
- ✅ FFmpeg for video processing
- ✅ PostgreSQL and Redis
- ✅ All project dependencies

### **Step 2: Start the System**
```bash
./start_auriel_ai.sh
```

### **Step 3: Access the Interface**
```
URL: http://localhost:8055/admin
Email: ${LEGACY_ADMIN_EMAIL}
Password: ${LEGACY_ADMIN_PASSWORD}
```

**That's it! The system is running. 🎉**

---

## 🎬 **WHAT YOU'VE INHERITED**

### **✅ Complete Video Processing Pipeline**
- **Uploads** videos through Directus CMS
- **Analyzes** content with 52 AI systems
- **Generates** clips optimized for each platform
- **Exports** finished clips to file library
- **Guarantees** consistent quality parameters

### **✅ Supported Platforms (All 1080x1920 Vertical)**
- 🎵 **TikTok** - Optimized for viral engagement
- 📺 **YouTube Shorts** - Perfect for YouTube's algorithm
- 📸 **Instagram Reels** - Ideal for Instagram feed
- 🐦 **Twitter** - Vertical video preference
- 💼 **LinkedIn** - Professional video content

### **✅ Consistent Processing System**
- **Fixed parameters** prevent quality variations
- **Guaranteed 9:16 aspect ratio** for all platforms
- **Identical encoding settings** every time
- **Viral score analysis** for each clip
- **Metadata tracking** for all processing

---

## 🏗️ **SYSTEM ARCHITECTURE**

### **Core Components**
```
📦 Docker Containers:
├── 🐘 PostgreSQL Database (user data, clips, processing jobs)
├── 🔴 Redis Cache (session management, caching)
├── 🎯 Directus CMS (admin interface, file management)
└── 🤖 MCP Server (AI processing coordination)

📁 File Structure:
├── .env (configuration - already set up)
├── docker-compose.yml (services definition)
├── src/ (core processing code)
├── directus/ (CMS extensions and flows)
├── uploads/ (video files and clips)
└── scripts/ (utility scripts)
```

### **Technology Stack**
- **Backend:** Python 3.11, Node.js 20
- **Database:** PostgreSQL 15 with Redis cache
- **CMS:** Directus 10.8.3 (headless CMS)
- **Video Processing:** FFmpeg with fixed parameters
- **AI Coordination:** MCP (Model Context Protocol)
- **Containers:** Docker with Apple Silicon optimization

---

## 🎮 **HOW TO USE THE SYSTEM**

### **Method 1: Upload and Process (Recommended)**
1. **Open Directus:** http://localhost:8055/admin
2. **Go to Files:** Click "Files" in sidebar
3. **Upload Video:** Drag and drop your video file
4. **Run Processing:** Execute `python generate_clips_consistent.py`
5. **View Results:** Check "Content" → "Clips" for generated clips

### **Method 2: Automated Processing (Advanced)**
1. **Upload video** to Directus Files
2. **Directus Flow** automatically triggers processing
3. **AI systems** analyze and generate clips
4. **Clips appear** in file library automatically

### **Method 3: API Integration (Developer)**
```bash
# Process video via API
curl -X POST http://localhost:8055/video-processing-complete/process-video \
  -H "Authorization: Bearer {token}" \
  -d '{"file_id": "video-uuid", "platforms": ["tiktok", "youtube", "instagram"]}'
```

---

## 📊 **CURRENT STATE & DATA**

### **✅ What's Already Working**
- **Source Video:** 105.6 MB golf video uploaded and processed
- **Generated Clips:** 3 clips with 86.7% average viral score
- **Database:** Fully configured with all collections
- **Processing Scripts:** Tested and working
- **HTML Interfaces:** Ready for immediate clip viewing

### **📁 Existing Files in System**
```
Original Video:
- File: "I Tried to Hit a Hole-in-One at an Iowa Bar.mp4"
- Size: 105.6 MB
- ID: fad278b8-5fc2-420a-adf8-2844ffe43424

Generated Clips (Latest):
- TikTok: 11.4 MB, 87% viral score
- YouTube: 10.1 MB, 92% viral score  
- Instagram: 5.2 MB, 81% viral score
```

### **🔧 Processing Configuration**
```
FIXED PARAMETERS (Never Change):
- Quality: 80
- CRF: 23
- Preset: medium
- Codec: h264
- Resolution: 1080x1920 (all platforms)
- Bitrate: 2000k video / 128k audio
- Framerate: 30fps
```

---

## 🔄 **DAILY WORKFLOW**

### **Morning Startup**
```bash
./start_auriel_ai.sh
```

### **Process New Videos**
1. Upload to Directus Files
2. Run: `python generate_clips_consistent.py`
3. Review clips in admin interface
4. Download clips for social media

### **Evening Shutdown (Optional)**
```bash
./stop_auriel_ai.sh
```

---

## 🛠️ **DEVELOPMENT TOOLS**

### **Quick Commands**
```bash
# Start everything
./start_auriel_ai.sh

# Stop everything  
./stop_auriel_ai.sh

# View logs
./view_logs.sh

# Reset database
./reset_database.sh

# Generate clips
python generate_clips_consistent.py
```

### **Access Points**
- **Directus Admin:** http://localhost:8055/admin
- **Database:** postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}
- **Redis:** redis://localhost:6379 (password: AurielRedis2024)
- **MCP Server:** http://localhost:3001/health

### **File Locations**
- **Uploads:** `./uploads/`
- **Clips:** Available in Directus Files collection
- **Logs:** `docker-compose logs -f`
- **Config:** `.env` file

---

## 🎯 **NEXT DEVELOPMENT PRIORITIES**

### **Immediate (This Week)**
1. **Test complete workflow** with new videos
2. **Customize clip parameters** for specific content
3. **Add social media API integration** for auto-posting
4. **Implement user authentication** system

### **Short Term (This Month)**
1. **Scale AI processing** with cloud GPUs
2. **Add more platforms** (Snapchat, LinkedIn, etc.)
3. **Implement A/B testing** for viral optimization
4. **Build analytics dashboard** for performance tracking

### **Long Term (Next Quarter)**
1. **Multi-user support** with role-based access
2. **Real-time processing** with websocket updates
3. **Advanced AI models** for content analysis
4. **Enterprise features** for agencies/brands

---

## 🆘 **TROUBLESHOOTING**

### **Services Won't Start**
```bash
# Check Docker is running
docker info

# Restart everything
docker-compose down
docker-compose up -d

# Check logs
docker-compose logs
```

### **Can't Access Directus**
```bash
# Verify service is running
docker-compose ps directus

# Check logs
docker-compose logs directus

# Restart Directus
docker-compose restart directus
```

### **Video Processing Fails**
```bash
# Check FFmpeg installation
ffmpeg -version

# Verify Python dependencies
pip3 list | grep requests

# Run with debug
python generate_clips_consistent.py --verbose
```

### **Database Issues**
```bash
# Reset database
./reset_database.sh

# Connect directly
psql postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}
```

---

## 📚 **DOCUMENTATION**

### **Essential Files**
- `README_MACOS_SETUP.md` - Complete setup guide
- `DIRECTUS_COMPLETE_SYSTEM_BREAKDOWN.md` - System overview
- `AURIEL_CONSISTENT_PROCESSING_SOLUTION.md` - Technical details
- `QUICK_START_TOMORROW.md` - Daily startup guide

### **Code Documentation**
- `src/core/video_processing/consistent_config.py` - Processing configuration
- `directus/extensions/` - Custom Directus extensions
- `generate_clips_consistent.py` - Main processing script

### **HTML Interfaces**
- `view-generated-clips.html` - View clips with playback
- `clip-preview.html` - Original clip preview
- `complete-workflow-demo.html` - Interactive workflow demo

---

## 🎉 **YOU'RE READY TO GO!**

### **✅ Everything is Set Up**
- **System is documented** and tested
- **Scripts are working** and verified
- **Configuration is locked** for consistency
- **Examples are provided** for every feature

### **🚀 Your First Session**
1. **Run:** `./setup_auriel_ai_macos.sh`
2. **Start:** `./start_auriel_ai.sh`
3. **Access:** http://localhost:8055/admin
4. **Test:** Upload a video and generate clips
5. **Celebrate:** You're now running a full AI video processing pipeline!

### **📞 Support**
- **Documentation:** Read the markdown files in the project
- **Logs:** Use `./view_logs.sh` to debug issues
- **Reset:** Use `./reset_database.sh` to start fresh
- **Configuration:** All settings in `.env` file

**Welcome to the Auriel AI team! The future of viral content creation is in your hands. 🎬✨**

---

*Created with ❤️ for seamless project handoff. Happy coding! 🚀*
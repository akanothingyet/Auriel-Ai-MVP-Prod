# 🎯 DIRECTUS COMPLETE SYSTEM BREAKDOWN
*Everything you need to get Auriel AI running again tomorrow*

---

## 🔐 **LOGIN INFORMATION**

### **Directus Admin Access**
```
URL: http://localhost:8055/admin
Email: ${LEGACY_ADMIN_EMAIL}
Password: ${LEGACY_ADMIN_PASSWORD}
```

### **Database Access**
```
Host: localhost
Port: 5432
Database: auriel_ai_db
Username: postgres
Password: ${APP_SECRET}
```

### **API Endpoints**
```
Directus API: http://localhost:8055
Files Access: http://localhost:8055/assets/{file_id}
Admin Panel: http://localhost:8055/admin
```

---

## 🚀 **STARTUP SEQUENCE**

### **1. Start Docker Services**
```bash
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
docker-compose up -d
```

### **2. Verify Services Running**
```bash
docker-compose ps
```
Should show:
- `postgres` (database)
- `directus` (CMS)
- `redis` (cache)

### **3. Access Directus**
- Open browser: `http://localhost:8055/admin`
- Login with credentials above
- Should see dashboard with collections

---

## 📊 **DATABASE COLLECTIONS STRUCTURE**

### **Core Collections Created**

#### **1. Videos Collection**
```
Purpose: Main video records
Key Fields:
- id (UUID, Primary Key)
- title (Text)
- original_filename (Text)
- storage_path (Text)
- file_size_mb (Float)
- status (Text: uploaded, processing, completed)
- source_file_id (UUID, Links to Files)
- processing_config (JSON)
- consistency_hash (Text)
- clips_generated (Integer)
- viral_score (Float)
```

#### **2. Clips Collection**
```
Purpose: Generated video clips
Key Fields:
- id (UUID, Primary Key)
- video_id (UUID, Links to Videos)
- platform (Text: tiktok, youtube, instagram, twitter, linkedin)
- start_time (Float)
- end_time (Float)
- duration_seconds (Float)
- title (Text)
- description (Text)
- viral_score (Float)
- storage_url (Text)
- export_file_id (UUID, Links to Files)
- processing_metadata (JSON)
```

#### **3. Video Processing Jobs Collection**
```
Purpose: Track processing status
Key Fields:
- id (UUID, Primary Key)
- video_id (UUID, Links to Videos)
- status (Text: running, completed, failed)
- started_at (DateTime)
- completed_at (DateTime)
- progress_percentage (Integer)
- results (JSON)
```

#### **4. AI Systems Registry Collection**
```
Purpose: Track 52 AI systems
Key Fields:
- id (UUID, Primary Key)
- system_name (Text)
- system_type (Text)
- status (Text: active, inactive)
- processing_config (JSON)
```

---

## 🎬 **FILES IN DIRECTUS**

### **Current Video Files**
```
Original Video:
- ID: fad278b8-5fc2-420a-adf8-2844ffe43424
- Name: I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4
- Size: 105.6 MB
- URL: http://localhost:8055/assets/fad278b8-5fc2-420a-adf8-2844ffe43424
```

### **Generated Clips (Latest Set)**
```
TikTok Clip:
- ID: d50e4199-18ae-4672-a333-6a269b888f9e
- Name: AI-Generated TikTok Clip (TIKTOK) - Consistent
- Size: 11.4 MB
- Resolution: 1080x1920
- URL: http://localhost:8055/assets/d50e4199-18ae-4672-a333-6a269b888f9e

YouTube Clip:
- ID: 652a963c-9e59-4a24-a23e-137dc3041002
- Name: AI-Generated YouTube Clip (YOUTUBE) - Consistent
- Size: 10.1 MB
- Resolution: 1080x1920
- URL: http://localhost:8055/assets/652a963c-9e59-4a24-a23e-137dc3041002

Instagram Clip:
- ID: 2022abe1-3c15-435b-b167-5d9232591953
- Name: AI-Generated Instagram Clip (INSTAGRAM) - Consistent
- Size: 5.2 MB
- Resolution: 1080x1920
- URL: http://localhost:8055/assets/2022abe1-3c15-435b-b167-5d9232591953
```

---

## ⚙️ **FLOW SYSTEMS CREATED**

### **1. Auriel AI Consistent Video Processing Flow**
```
Location: directus/flows/auriel_consistent_video_processing.json
Status: Created (needs installation)
Trigger: File upload (video files > 1MB)

Operations Chain:
1. Initialize Consistent Processing
2. Create Video Record with Fixed Config
3. AI Analysis with Fixed Parameters
4. Generate Clips with Consistent Settings
5. Save Clips to Collection
6. Update Video Completion Status
7. Log Completion

Fixed Parameters Applied:
- Quality: 80
- CRF: 23
- Preset: medium
- Codec: h264
- All platforms: 1080x1920 (9:16)
```

### **How to Install Flow:**
```bash
# Method 1: Import via Directus Admin
1. Go to Settings > Flows
2. Click "Create Flow"
3. Import from JSON file
4. Activate flow

# Method 2: API Import
curl -X POST http://localhost:8055/flows \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d @directus/flows/auriel_consistent_video_processing.json
```

---

## 🔧 **EXTENSIONS CREATED**

### **1. Clip Export Endpoint**
```
Location: directus/extensions/endpoints/clip-export/
Purpose: Export clips to file library with FFmpeg
Status: Created (needs installation)

Endpoints:
- POST /clip-export/export
- GET /clip-export/history/:clip_id
- POST /clip-export/bulk-export

Features:
- FFmpeg integration
- Consistent parameters
- File library integration
- Metadata preservation
```

### **2. Video Processing Complete Endpoint**
```
Location: directus/extensions/endpoints/video-processing-complete/
Purpose: Complete workflow from upload to clips
Status: Created (needs installation)

Endpoints:
- POST /video-processing-complete/process-video
- GET /video-processing-complete/status/:file_id
- POST /video-processing-complete/trigger/:file_id

Features:
- End-to-end processing
- Consistent AI analysis
- Auto-export to file library
```

### **3. Auriel Consistent Processor Operation**
```
Location: directus/extensions/operations/auriel-consistent-processor/
Purpose: Custom operation for flows
Status: Created (needs installation)

Features:
- Fixed parameters guaranteed
- Platform-specific optimization
- Validation built-in
- Error handling
```

### **4. Clip Preview Display**
```
Location: directus/extensions/displays/clip-preview/
Purpose: Video playback in admin interface
Status: Created (needs installation)

Features:
- Direct video playback
- Timeline visualization
- Export controls
- Platform badges
```

### **5. Clip Viewer Interface**
```
Location: directus/extensions/interfaces/clip-viewer/
Purpose: Advanced clip editing interface
Status: Created (needs installation)

Features:
- Professional video player
- Timeline controls
- Clip region visualization
- Export functionality
```

---

## 🎯 **CONSISTENT PROCESSING CONFIGURATION**

### **Fixed Parameters (NEVER CHANGE)**
```
Video Quality: 80
Video Format: mp4
Video Codec: h264
Video Preset: medium
Video CRF: 23
Video Bitrate: 2000k
Audio Bitrate: 128k
Framerate: 30
Keyframe Interval: 60

Platform Resolutions (ALL 9:16):
- TikTok: 1080x1920
- YouTube: 1080x1920 (Shorts focus)
- Instagram: 1080x1920
- Twitter: 1080x1920
- LinkedIn: 1080x1920
```

### **Environment Variables**
```
Location: .env file
Key Variables:
AURIEL_VIDEO_QUALITY=80
AURIEL_VIDEO_CRF=23
AURIEL_VIDEO_PRESET=medium
AURIEL_TIKTOK_RESOLUTION=1080:1920
AURIEL_YOUTUBE_RESOLUTION=1080:1920
AURIEL_INSTAGRAM_RESOLUTION=1080:1920
AURIEL_TWITTER_RESOLUTION=1080:1920
AURIEL_LINKEDIN_RESOLUTION=1080:1920
```

---

## 🔨 **WORKING SCRIPTS**

### **1. Consistent Clip Generator**
```
File: generate_clips_consistent.py
Purpose: Generate clips with fixed parameters
Status: WORKING ✓

How to run:
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
python generate_clips_consistent.py

Results:
- Downloads source video from Directus
- Generates 3 clips with consistent parameters
- Uploads clips back to Directus file library
- All clips use identical processing settings
```

### **2. Original Clip Generator**
```
File: generate_clips_simple.py
Purpose: Basic clip generation
Status: Working

How to run:
python generate_clips_simple.py
```

### **3. HTML Preview Interfaces**
```
Files:
- clip-preview.html (original clips preview)
- view-generated-clips.html (latest clips with download)
- complete-workflow-demo.html (interactive demo)

How to use:
Double-click any HTML file to open in browser
All clips viewable with direct playback
```

---

## 📁 **FILE STRUCTURE**

### **Key Directories**
```
📁 auriel-ai-mvp/
├── .env                                    # Environment configuration
├── docker-compose.yml                     # Docker services
├── generate_clips_consistent.py           # Working script ✓
├── *.html                                 # Preview interfaces
├── directus/
│   ├── extensions/                        # Custom extensions
│   ├── flows/                            # Processing flows
│   └── schema/                           # Database schemas
├── src/core/video_processing/
│   └── consistent_config.py              # Configuration module
└── temp_consistent/                      # Temporary files (auto-cleanup)
```

---

## 🎮 **HOW TO GET EVERYTHING RUNNING TOMORROW**

### **Step 1: Start Services**
```bash
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
docker-compose up -d
```

### **Step 2: Verify Access**
```
1. Open browser: http://localhost:8055/admin
2. Login: ${LEGACY_ADMIN_EMAIL} / ${LEGACY_ADMIN_PASSWORD}
3. Check Files collection for existing videos
4. Check Clips collection for generated clips
```

### **Step 3: Generate New Clips (Optional)**
```bash
python generate_clips_consistent.py
```

### **Step 4: View Clips**
```
Option 1: Double-click view-generated-clips.html
Option 2: Go to Directus Files collection
Option 3: Use direct URLs from file IDs above
```

### **Step 5: Install Extensions (If Needed)**
```
1. Copy extensions to Docker container:
   docker cp directus/extensions/ directus-container:/directus/extensions/

2. Restart Directus:
   docker-compose restart directus

3. Check Extensions in Settings > Extensions
```

---

## 🔍 **TROUBLESHOOTING GUIDE**

### **If Services Won't Start**
```bash
# Check what's running
docker-compose ps

# Restart everything
docker-compose down
docker-compose up -d

# Check logs
docker-compose logs directus
```

### **If Can't Login to Directus**
```
1. Verify URL: http://localhost:8055/admin
2. Try credentials again: ${LEGACY_ADMIN_EMAIL} / ${LEGACY_ADMIN_PASSWORD}
3. Check Docker logs: docker-compose logs directus
4. Restart if needed: docker-compose restart directus
```

### **If Files Missing**
```
1. Check Files collection in Directus admin
2. Look for video ID: fad278b8-5fc2-420a-adf8-2844ffe43424
3. Re-run generator script if needed
4. Check temp_consistent/ folder for generated files
```

### **If Extensions Not Working**
```
1. Extensions need manual installation in Docker
2. Use working Python scripts instead
3. HTML interfaces work independently
4. API endpoints need extension installation
```

---

## 📊 **CURRENT STATUS SUMMARY**

### **✅ WORKING RIGHT NOW**
- Directus CMS with admin access
- Database with all collections
- Source video uploaded and accessible
- 3 sets of generated clips in file library
- Consistent processing with fixed parameters
- HTML preview interfaces
- Python generation scripts

### **⏳ NEEDS INSTALLATION**
- Directus extensions (manual Docker copy needed)
- Automated flows (can be imported via admin)
- Custom operations (part of extensions)

### **🎯 IMMEDIATE NEXT STEPS**
1. Start Docker services
2. Login to Directus admin
3. Verify files are accessible
4. Run generation script if needed
5. Use HTML interfaces to view clips

---

## 💾 **BACKUP INFORMATION**

### **Critical Files to Never Delete**
```
- .env (environment configuration)
- docker-compose.yml (service definitions)
- generate_clips_consistent.py (working script)
- directus/extensions/ (all custom extensions)
- src/core/video_processing/consistent_config.py (configuration)
```

### **Regenerable Files**
```
- temp_clips/ (auto-cleanup)
- temp_consistent/ (auto-cleanup)
- Generated clip files (can regenerate)
- HTML preview files (static)
```

---

## 🎬 **FINAL NOTES**

### **Everything You Need is Ready**
- **Directus:** Fully configured with collections
- **Database:** Populated with video and clip data
- **Files:** Source video and generated clips available
- **Scripts:** Working clip generation with consistent parameters
- **Previews:** HTML interfaces for immediate viewing
- **Configuration:** Fixed parameters preventing inconsistency

### **Tomorrow's Workflow**
1. Start Docker: `docker-compose up -d`
2. Access Directus: Login with provided credentials
3. View clips: Use HTML interfaces or Directus admin
4. Generate more: Run Python script if needed
5. Everything works exactly as it did today

**🎯 The entire Auriel AI video processing system is documented, configured, and ready to resume exactly where you left off!**
# 🚀 Video Workflow Deployment Guide

This guide will help you deploy the new Video Workflow components that support your Team Video Upload SOP.

## 📋 What Was Built

### 1. Database Collections
- **video_clips** - Stores generated clips with viral scores and platform optimization
- **video_processing_jobs** - Tracks processing through all 52 AI systems
- **ai_systems_registry** - Registry of all 52 AI systems with configuration
- **system_processing_logs** - Detailed logs of each system's processing
- Enhanced **videos** table with workflow fields

### 2. Directus Extensions
- **Video Processing Trigger Endpoint** - API for starting and monitoring processing
- **Video Workflow Dashboard Module** - Main SOP interface
- **Clips Viewer Component** - Review and export clips

### 3. Updated SOP
- Streamlined 6-step process
- Correct login credentials
- Real-time processing monitoring
- Built-in clip playback and export

## 🛠️ Deployment Steps

### Step 1: Apply Database Schema

1. **Connect to your PostgreSQL database:**
   ```bash
   psql -h localhost -U ${MINIO_ROOT_USER} -d auriel_ai_db
   ```

2. **Run the installation script:**
   ```sql
   \i 'C:/Users/Tony/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp/scripts/install-video-workflow.sql'
   ```

3. **Verify tables were created:**
   ```sql
   \dt video_clips
   \dt video_processing_jobs
   \dt ai_systems_registry
   \dt system_processing_logs
   ```

### Step 2: Install Directus Extensions

1. **Copy extensions to Directus container:**
   ```bash
   # The extensions are already in the correct directory
   # Just restart Directus to load them
   docker-compose restart directus
   ```

2. **Verify extensions loaded:**
   - Check Directus logs: `docker-compose logs directus`
   - Look for "Extension loaded" messages

### Step 3: Configure Permissions

1. **Log into Directus admin:**
   - URL: `http://localhost:8055/admin`
   - Email: `${LEGACY_ADMIN_EMAIL}`
   - Password: `${LEGACY_ADMIN_PASSWORD}`

2. **Go to Settings > Roles & Permissions**

3. **For the Administrator role, ensure access to:**
   - `videos` - Full CRUD access
   - `video_clips` - Full CRUD access
   - `video_processing_jobs` - Full CRUD access
   - `ai_systems_registry` - Read access
   - `system_processing_logs` - Read access

4. **For regular users, grant:**
   - `videos` - Create, Read, Update
   - `video_clips` - Read, Update (for ratings/feedback)
   - `video_processing_jobs` - Read

### Step 4: Test the Video Processing Endpoint

1. **Verify the AI orchestration service is running:**
   ```bash
   curl http://localhost:8001/health
   ```

2. **Test the video processing endpoint:**
   ```bash
   curl -X POST http://localhost:8055/video-processing-trigger/trigger-processing \
     -H "Content-Type: application/json" \
     -d '{"video_id": 1, "processing_config": {"platforms": ["youtube"]}}'
   ```

### Step 5: Verify the Video Workflow Dashboard

1. **In Directus admin, check the left sidebar for "Video Workflow"**

2. **Click on it to access the dashboard**

3. **You should see:**
   - Upload new video button
   - List of videos (empty initially)
   - Filter options
   - SOP guide button

## 🔧 Configuration

### Environment Variables

Ensure these are set in your `.env` file:

```env
# AI Orchestration Service
AI_ORCHESTRATION_URL=http://ai-orchestration:8001

# Directus Configuration (already configured)
ADMIN_EMAIL=${LEGACY_ADMIN_EMAIL}
ADMIN_PASSWORD=${LEGACY_ADMIN_PASSWORD}
```

### AI Systems Configuration

The 52 AI systems are pre-configured in the `ai_systems_registry` table:

- **Core Analysis Systems (1-15)**: Video intake, scene segmentation, object detection
- **Pattern Recognition Systems (16-30)**: Viral patterns, engagement prediction, platform optimization
- **Advanced Analysis Systems (31-45)**: Content moderation, quality assessment, enhancement
- **Clip Generation Systems (46-52)**: Intelligent clip selection, timing optimization

## 🧪 Testing

### Test 1: Upload and Process a Video

1. **Access Video Workflow dashboard**
2. **Click "Upload New Video"**
3. **Upload a test video file**
4. **Verify:**
   - Upload completes successfully
   - Processing starts automatically
   - Progress is shown in real-time
   - Clips are generated and displayed

### Test 2: View and Export Clips

1. **After processing completes, click "View Clips"**
2. **Verify:**
   - Clips are displayed with viral scores
   - Video player works
   - Platform scores are shown
   - Download buttons work
   - Rating system functions

### Test 3: API Endpoints

```bash
# Check processing status
curl http://localhost:8055/video-processing-trigger/status/1

# Get clips for a video
curl http://localhost:8055/video-processing-trigger/clips/1

# Rate a clip
curl -X PATCH http://localhost:8055/video-processing-trigger/clips/1/feedback \
  -H "Content-Type: application/json" \
  -d '{"rating": 5, "feedback": "Great clip!"}'
```

## 🚨 Troubleshooting

### Common Issues

1. **Extensions not loading:**
   - Check Directus logs: `docker-compose logs directus`
   - Ensure extensions directory is mounted correctly
   - Restart Directus: `docker-compose restart directus`

2. **Database connection errors:**
   - Verify PostgreSQL is running: `docker-compose ps postgres`
   - Check connection credentials in `.env`
   - Run the schema installation script again

3. **AI processing fails:**
   - Check AI orchestration service: `curl http://localhost:8001/health`
   - Verify video file paths are correct
   - Check logs: `docker-compose logs ai-orchestration`

4. **Video Workflow module not visible:**
   - Check user permissions in Directus admin
   - Ensure the module extension is loaded
   - Clear browser cache and refresh

### Logs to Check

```bash
# Directus logs
docker-compose logs directus

# AI orchestration logs
docker-compose logs ai-orchestration

# Database logs
docker-compose logs postgres

# All services
docker-compose logs -f
```

## 📊 Monitoring

### Health Checks

The system includes several health check endpoints:

- **Directus:** `http://localhost:8055/server/health`
- **AI Orchestration:** `http://localhost:8001/health`
- **PostgreSQL:** Check with `docker-compose ps postgres`

### Performance Monitoring

Use the built-in dashboard to monitor:

- Processing times per video
- Success rates of AI systems
- Viral score distributions
- User engagement with clips

## 🎯 Next Steps

1. **Train your team** on the new SOP process
2. **Upload test videos** to verify everything works
3. **Monitor performance** and adjust AI system configurations
4. **Collect user feedback** to improve the workflow
5. **Scale up** processing capacity as needed

---

*Deployment completed successfully! Your team can now use the streamlined Video Upload SOP.*
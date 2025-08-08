# 📊 Auriel AI Operations Guide

This guide covers the day-to-day operation of the Auriel AI platform, including video processing workflows, team collaboration, and system maintenance.

## 📋 Table of Contents

1. [Team Training](#team-training)
2. [Daily Operations](#daily-operations)
3. [Video Processing Workflows](#video-processing-workflows)
4. [Clip Generation & Management](#clip-generation--management)
5. [Team Collaboration](#team-collaboration)
6. [System Maintenance](#system-maintenance)
7. [Performance Monitoring](#performance-monitoring)

## 🎓 Team Training

### Comprehensive Training Program
Get your team up to speed with our complete training materials designed for different skill levels and roles.

**Quick Access**:
- [Training Overview](training/README.md) - Start here for complete program
- [Video Tutorials](training/video-tutorials/README.md) - Interactive learning series
- [Quick Reference Cards](training/quick-reference/) - Printable reference materials
- [Training FAQ](training/faq-training.md) - Common questions answered
- [Getting Help](training/getting-help.md) - Support resources

### Training Tracks by Role

**Content Creators & Editors**:
- Foundation Series (Week 1): System basics and first upload
- Operations Series (Week 2): Video workflows and clip generation
- Content Creator Track: Platform optimization and viral strategies
- **Estimated Time**: 15-20 hours over 2-3 weeks

**Team Managers & Leads**:
- Foundation + Operations Series (Weeks 1-2)
- Management Track: Team workflows and performance analytics
- Advanced Series: System administration basics
- **Estimated Time**: 25-30 hours over 3-4 weeks

**System Administrators**:
- Complete Foundation through Advanced Series
- Technical deep-dives and troubleshooting
- Performance optimization and scaling
- **Estimated Time**: 40-50 hours over 4-6 weeks

**Developers & Integrators**:
- Developer Track: API integration and custom development
- System architecture and advanced troubleshooting
- Performance tuning and optimization
- **Estimated Time**: 20-25 hours over 2-3 weeks

### Quick Training Setup
```bash
# Set up training environment
./scripts/setup-training-environment.sh

# Verify installation
./scripts/verify-training-setup.sh

# Access training dashboard
open http://localhost:3000/training
```

### Training Support
- **Live Chat**: Available in training platform during business hours
- **Email Support**: training@auriel-ai.com (24-hour response)
- **Community Forum**: community.auriel-ai.com
- **Phone Support**: 1-800-AURIEL-1 for urgent issues

### Certification Program
- **Level 1 Operator**: Basic operations and collaboration
- **Level 2 Specialist**: Advanced workflows and optimization
- **Level 3 Expert**: System administration and custom development

[📚 Start Training Program →](training/README.md)

## 🌅 Daily Operations

### Morning Startup Checklist

1. **Start Services**
   ```bash
   ./start_auriel_ai.sh
   ```

2. **Verify Health**
   ```bash
   docker-compose ps
   curl http://localhost:3001/health
   ```

3. **Check Queue**
   - Review pending processing jobs
   - Clear any failed jobs from previous day
   - Monitor Redis queue status

4. **Review Metrics**
   - Check overnight processing results
   - Review system performance logs
   - Verify storage capacity

### Evening Shutdown (Optional)

```bash
# Gracefully stop services
./stop_auriel_ai.sh

# Or keep running 24/7 for scheduled jobs
```

## 📹 Video Processing Workflows

### Standard Processing Workflow

```mermaid
graph LR
    A[Upload Video] --> B[AI Analysis]
    B --> C[Generate Clips]
    C --> D[Quality Check]
    D --> E[Platform Optimization]
    E --> F[Export & Deliver]
```

### 1. Single Video Processing

**Manual Upload & Process**
```bash
# Upload video to system
python upload_video.py /path/to/video.mp4

# Process with default settings
python generate_clips_consistent.py
```

**Via Directus Dashboard**
1. Navigate to http://localhost:8055/admin
2. Go to Files → Upload
3. Drag and drop video file
4. Video automatically queued for processing

### 2. Batch Processing

**Folder Upload**
```bash
# Process entire folder
python batch_upload_videos.py /videos/new_content/

# With specific platforms
python batch_upload_videos.py /videos/ --platforms tiktok,instagram
```

**Scheduled Processing**
```python
# Set up cron job for automated processing
0 2 * * * cd /auriel-ai && python process_pending_videos.py
```

### 3. Training Video Upload

For improving AI models with known viral content:
```bash
python upload_training_video.py \
  --file /path/to/viral_video.mp4 \
  --views 1000000 \
  --likes 50000 \
  --platform tiktok
```

## 🎬 Clip Generation & Management

### Clip Generation Parameters

**Fixed Parameters (Consistency)**
```python
CLIP_CONFIG = {
    "resolution": "1080x1920",  # 9:16 vertical
    "fps": 30,
    "quality": 80,
    "crf": 23,
    "preset": "medium",
    "video_bitrate": "2000k",
    "audio_bitrate": "128k"
}
```

### Platform-Specific Optimization

**TikTok**
- Duration: 15-60 seconds
- Focus on hooks (first 3 seconds)
- Trending audio detection
- Hashtag recommendations

**YouTube Shorts**
- Duration: Up to 60 seconds
- Thumbnail optimization
- SEO-friendly titles
- Description templates

**Instagram Reels**
- Duration: 15-90 seconds
- Cover image selection
- Caption generation
- Story format options

### Clip Management

**View Generated Clips**
1. Directus: Content → Clips
2. Filter by platform, date, or viral score
3. Preview clips directly in browser

**Bulk Operations**
```bash
# Export clips for specific date range
python export_clips.py --start 2024-01-01 --end 2024-01-31

# Delete old clips
python cleanup_clips.py --older-than 30

# Re-process clips with new parameters
python reprocess_clips.py --video-id [uuid]
```

## 👥 Team Collaboration

### User Roles

**Admin**
- Full system access
- User management
- System configuration
- All video operations

**Editor**
- Upload videos
- Generate clips
- Export content
- View analytics

**Viewer**
- View clips
- Download exports
- Read-only access

### Collaboration Workflow

1. **Content Upload**
   - Team member uploads raw footage
   - System notifies editors

2. **Review & Approval**
   - AI generates clip suggestions
   - Editor reviews and adjusts
   - Manager approves final clips

3. **Distribution**
   - Export clips to platforms
   - Track performance
   - Share analytics

### Sharing & Permissions

```bash
# Create team workspace
python create_team.py --name "Marketing Team"

# Add user to team
python add_team_member.py --email user@example.com --team marketing

# Set video permissions
python set_permissions.py --video-id [uuid] --team marketing --access edit
```

## 🔧 System Maintenance

### Daily Maintenance

**1. Clear Temporary Files**
```bash
# Remove processing artifacts
find ./temp -type f -mtime +1 -delete

# Clean export cache
rm -rf ./exports/temp/*
```

**2. Database Optimization**
```bash
# Run daily vacuum
docker exec auriel-postgres psql -U postgres -d auriel_ai_db \
  -c "VACUUM ANALYZE;"
```

**3. Log Rotation**
```bash
# Rotate logs daily
logrotate /etc/logrotate.d/auriel-ai

# Or manually
mv logs/auriel.log logs/auriel.log.$(date +%Y%m%d)
touch logs/auriel.log
```

### Weekly Maintenance

**1. Full System Backup**
```bash
./backup_auriel_ai.sh --full
```

**2. Performance Analysis**
```bash
# Generate performance report
python generate_weekly_report.py

# Check slow queries
docker exec auriel-postgres psql -U postgres -d auriel_ai_db \
  -c "SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;"
```

**3. Storage Cleanup**
```bash
# Remove old clips
python cleanup_old_content.py --days 30

# Optimize storage
python optimize_storage.py
```

### Monthly Maintenance

**1. Security Updates**
```bash
# Update dependencies
pip install --upgrade -r requirements.txt
cd mcp-server && npm update

# Update Docker images
docker-compose pull
docker-compose up -d
```

**2. AI Model Updates**
```bash
# Check for model updates
python check_model_updates.py

# Update models
python update_ai_models.py
```

## 📊 Performance Monitoring

### Key Metrics

**System Health**
- CPU usage < 80%
- Memory usage < 85%
- Disk I/O < 1000 IOPS
- Network latency < 100ms

**Processing Performance**
- Video processing time < 5 minutes
- Clip generation < 30 seconds/clip
- AI analysis < 2 minutes
- Export time < 1 minute

### Monitoring Commands

```bash
# Real-time monitoring
docker stats

# Service-specific metrics
curl http://localhost:8055/server/info
curl http://localhost:3001/metrics

# Database performance
docker exec auriel-postgres psql -U postgres -d auriel_ai_db \
  -c "SELECT * FROM pg_stat_database WHERE datname = 'auriel_ai_db';"
```

### Alert Configuration

```yaml
# alerts.yml
alerts:
  - name: high_cpu_usage
    condition: cpu > 90
    duration: 5m
    action: email
    
  - name: low_disk_space
    condition: disk_free < 10GB
    action: slack
    
  - name: processing_queue_backup
    condition: queue_size > 100
    action: pagerduty
```

## 📈 Reporting

### Daily Reports
```bash
# Generate daily summary
python generate_daily_report.py --email team@example.com
```

### Performance Analytics
- Videos processed
- Clips generated
- Platform distribution
- Viral score averages
- Processing times

### Export Reports
```bash
# Export analytics to CSV
python export_analytics.py --format csv --period last_30_days

# Generate PDF report
python generate_pdf_report.py --month 2024-01
```

## 🚨 Incident Response

### Common Issues

**1. Processing Stuck**
```bash
# Check job status
python check_job_status.py

# Reset stuck job
python reset_job.py --job-id [uuid]

# Clear entire queue
redis-cli -a AurielRedis2024 FLUSHDB
```

**2. Storage Full**
```bash
# Emergency cleanup
python emergency_cleanup.py --free-space 10GB

# Archive old content
python archive_old_content.py --destination /backup/
```

**3. Service Crash**
```bash
# Restart crashed service
docker-compose restart [service-name]

# Full system recovery
./restart_auriel_ai.sh --force
```

## 📚 Related Documentation

- [Video Processing Guide](video-processing.md)
- [Team Workflows](team-workflows.md)
- [Maintenance Procedures](maintenance.md)
- [Troubleshooting Guide](../01-getting-started/troubleshooting.md)

---

**Pro Tip**: Set up monitoring dashboards for real-time visibility into system operations.
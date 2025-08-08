# Daily Operations Quick Reference Card

## System Health Check (Morning Routine)

### 1. Service Status Check
```bash
# Check all services
docker-compose ps

# Expected: All services "Up" and healthy
# Directus: http://localhost:8055/admin
# API: http://localhost:8000/health
# Frontend: http://localhost:3000
```

### 2. Queue Status
```bash
# Check processing queue
curl http://localhost:8000/api/v1/processing/queue/status

# Expected: Active jobs < 10, No stuck jobs > 10min
```

### 3. Resource Monitoring
```bash
# System resources
docker stats --no-stream
free -h
df -h

# Expected: CPU < 80%, Memory < 85%, Disk > 10GB free
```

## Video Processing Workflow

### Upload Video
1. **Drag & Drop**: Files → Upload area
2. **Set Platform**: TikTok/Instagram/YouTube
3. **Processing Options**: Enable AI analysis
4. **Monitor**: Watch progress bar

### Generate Clips
1. **Wait**: Processing to complete (~2-5 minutes)
2. **Review**: AI-suggested clips
3. **Adjust**: Clip boundaries if needed
4. **Select**: Best clips for export

### Export & Download
1. **Choose Platform**: Preset optimization
2. **Quality Settings**: 1080p recommended
3. **Batch Select**: Multiple clips
4. **Download**: ZIP file with all clips

## Common Commands

### Restart Services
```bash
# Restart specific service
docker-compose restart [service-name]

# Restart all services
docker-compose down && docker-compose up -d

# Full system restart
./scripts/restart-system.sh
```

### Clear Cache
```bash
# Clear Redis cache
redis-cli FLUSHALL

# Clear temp files
rm -rf ./temp/*

# Clear processed videos older than 7 days
find ./processed -type f -mtime +7 -delete
```

### Check Logs
```bash
# API logs
docker logs auriel-ai-api --tail=50

# Processing logs
docker logs auriel-ai-worker --tail=50

# Database logs
docker logs auriel-postgres --tail=50
```

## Troubleshooting Quick Fixes

### Video Upload Fails
- Check file size < 2GB
- Verify format: MP4, MOV, AVI, MKV
- Clear browser cache
- Try different browser

### Processing Stuck
```bash
# Check job status
curl http://localhost:8000/api/v1/processing/jobs

# Cancel stuck job
curl -X DELETE http://localhost:8000/api/v1/processing/jobs/{job_id}

# Restart processing service
docker-compose restart auriel-ai-worker
```

### Dashboard Not Loading
- Check internet connection
- Verify service status: `docker-compose ps`
- Clear browser cache and cookies
- Check browser console for errors

### Out of Disk Space
```bash
# Emergency cleanup
docker system prune -f
rm -rf ./temp/*
rm -rf ./logs/*.log.old

# Archive old content
tar -czf archive-$(date +%Y%m%d).tar.gz ./processed/
rm -rf ./processed/*
```

## Performance Optimization

### High CPU Usage
- Reduce concurrent processing jobs
- Lower video quality settings
- Enable GPU processing if available
- Scale processing workers

### Memory Issues
```bash
# Clear memory cache
sync && echo 3 > /proc/sys/vm/drop_caches

# Restart memory-intensive services
docker-compose restart auriel-ai-worker
docker-compose restart auriel-postgres
```

### Slow Processing
- Check GPU availability: `nvidia-smi`
- Monitor disk I/O: `iotop`
- Verify network speed
- Check AI model loading times

## Team Collaboration

### Share Project
1. **Projects** → Select project
2. **Share** → Add team member email
3. **Set Permissions**: View/Edit/Admin
4. **Send Invitation**: Automatic email

### Review Workflow
1. **Notifications**: Check for review requests
2. **Open Project**: Click notification link
3. **Review Clips**: Use preview player
4. **Approve/Reject**: Add comments if needed
5. **Notify Creator**: Automatic update

### Real-time Collaboration
- **Live Updates**: Changes sync automatically
- **Comment System**: Add feedback on clips
- **Version Control**: Track changes and revisions
- **Activity Feed**: See team member actions

## Safety & Security

### Daily Security Check
```bash
# Check for unauthorized access
tail -50 /var/log/auth.log

# Verify API keys haven't been compromised
grep "401 Unauthorized" logs/api.log

# Check disk encryption status
lsblk -f
```

### Backup Verification
```bash
# Verify last backup
ls -la ./backups/ | head -5

# Test backup restore (dry run)
./scripts/test-backup-restore.sh --dry-run
```

### Update Check
```bash
# Check for system updates
git fetch origin
git status

# Check security updates
apt list --upgradable | grep -i security
```

## Emergency Contacts

### System Issues
- **System Admin**: ext. 101
- **Database Issues**: ext. 102  
- **Network Problems**: ext. 103

### Processing Issues
- **AI Systems**: ext. 201
- **Video Processing**: ext. 202
- **Performance**: ext. 203

### User Support
- **Account Issues**: ext. 301
- **Training**: ext. 302
- **General Help**: ext. 300

## Key Performance Indicators

### Daily Targets
- **Videos Processed**: > 50/day
- **Processing Success Rate**: > 95%
- **Average Processing Time**: < 5 minutes
- **System Uptime**: > 99%

### Quality Metrics
- **Clip Accuracy**: > 90%
- **User Satisfaction**: > 4.5/5
- **Export Success Rate**: > 98%
- **Platform Optimization Score**: > 85%

---

**Print this card and keep it handy for daily operations!**

📞 **Emergency**: Call ext. 911 for critical system failures
🔧 **Support**: Visit /admin/support for detailed help
📊 **Monitoring**: Dashboard at http://localhost:3001
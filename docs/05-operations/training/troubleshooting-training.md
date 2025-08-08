# Training Troubleshooting Guide

## Common Training Issues

### Cannot Access Training Platform

**Issue**: Unable to log into training.auriel-ai.com or receiving login errors.

**Symptoms**:
- "Invalid credentials" error
- Page won't load
- Timeout errors
- Redirect loops

**Troubleshooting Steps**:

1. **Check Login Credentials**
   ```
   ✓ Verify email address (check spelling)
   ✓ Ensure password is correct (case-sensitive)
   ✓ Try password reset if unsure
   ✓ Check for account activation email
   ```

2. **Browser Issues**
   ```bash
   # Clear browser cache and cookies
   # Chrome: Settings > Privacy > Clear browsing data
   # Firefox: Settings > Privacy > Clear Data
   # Safari: Safari > Clear History
   
   # Try incognito/private browsing mode
   # Disable browser extensions temporarily
   # Try different browser (Chrome recommended)
   ```

3. **Network Connectivity**
   ```bash
   # Test basic connectivity
   ping training.auriel-ai.com
   
   # Check DNS resolution
   nslookup training.auriel-ai.com
   
   # Try from different network (mobile hotspot)
   ```

4. **Firewall/Proxy Issues**
   ```
   ✓ Check corporate firewall settings
   ✓ Verify proxy configuration
   ✓ Contact IT department if on corporate network
   ✓ Try from personal network
   ```

**Solution**:
If none of the above work, contact training@auriel-ai.com with:
- Your registered email address
- Browser and version
- Operating system
- Error message screenshots

---

### Video Player Not Working

**Issue**: Training videos won't play, load slowly, or have playback issues.

**Symptoms**:
- Black screen with loading spinner
- Audio but no video
- Frequent buffering
- Poor video quality

**Troubleshooting Steps**:

1. **Browser Compatibility Check**
   ```
   Supported Browsers:
   ✓ Chrome 90+ (Recommended)
   ✓ Firefox 88+
   ✓ Safari 14+
   ✓ Edge 90+
   ```

2. **Check Internet Speed**
   ```bash
   # Minimum requirements:
   # - 5 Mbps for HD video
   # - 2 Mbps for standard quality
   # - 1 Mbps for mobile quality
   
   # Test speed at speedtest.net
   # Switch to lower quality if needed
   ```

3. **Video Player Settings**
   ```
   ✓ Enable JavaScript in browser
   ✓ Allow autoplay (if desired)
   ✓ Update browser to latest version
   ✓ Clear browser cache
   ✓ Disable ad blockers for training site
   ```

4. **Hardware Acceleration**
   ```
   Chrome: Settings > Advanced > System > Hardware acceleration
   Firefox: Settings > General > Performance > Hardware acceleration
   ```

**Quick Fixes**:
```bash
# Refresh page (F5 or Ctrl+R)
# Try different video quality setting
# Switch to audio-only mode if available
# Download video for offline viewing (if option available)
```

---

### Training Environment Setup Issues

**Issue**: Cannot set up or access the hands-on training environment.

**Symptoms**:
- Docker containers won't start
- Services not responding
- Permission errors
- Port conflicts

**Prerequisites Check**:
```bash
# Verify system requirements
docker --version    # Should be 20.10+
docker-compose --version  # Should be 1.29+
node --version     # Should be 16+
python --version   # Should be 3.8+

# Check available resources
df -h              # Need 10GB+ free space
free -h            # Need 8GB+ RAM
```

**Common Solutions**:

1. **Docker Issues**
   ```bash
   # Restart Docker service
   sudo systemctl restart docker
   
   # Fix permissions (Linux)
   sudo usermod -aG docker $USER
   newgrp docker
   
   # Clean up Docker
   docker system prune -a
   ```

2. **Port Conflicts**
   ```bash
   # Check what's using ports 3000, 8000, 8055, 5432, 6379
   netstat -tulpn | grep -E ":3000|:8000|:8055|:5432|:6379"
   
   # Kill conflicting processes
   sudo lsof -ti:3000 | xargs kill -9
   ```

3. **Environment Setup**
   ```bash
   # Run setup script
   ./scripts/setup-training-environment.sh
   
   # Verify services are running
   docker-compose ps
   
   # Check service health
   curl http://localhost:8000/health
   curl http://localhost:3000
   ```

4. **Reset Environment**
   ```bash
   # Complete reset
   ./scripts/reset-training-environment.sh
   
   # Or manual reset
   docker-compose down -v
   docker system prune -f
   ./scripts/setup-training-environment.sh
   ```

---

### Progress Not Saving

**Issue**: Training progress is lost or not being tracked properly.

**Symptoms**:
- Completed modules show as incomplete
- Bookmarks disappear
- Quiz scores not recorded
- Certificates not generating

**Troubleshooting Steps**:

1. **Browser Settings**
   ```
   ✓ Enable cookies for training.auriel-ai.com
   ✓ Disable private/incognito mode
   ✓ Allow local storage
   ✓ Don't clear cookies between sessions
   ```

2. **Account Verification**
   ```
   ✓ Ensure you're logged into correct account
   ✓ Check if account is properly activated
   ✓ Verify training access is still valid
   ```

3. **Session Management**
   ```bash
   # Stay logged in during training sessions
   # Don't close browser tabs abruptly
   # Complete modules fully before moving on
   # Click "Save Progress" buttons when available
   ```

4. **Manual Sync**
   ```
   # Force sync progress
   Settings > Account > Sync Progress
   
   # Export progress before troubleshooting
   Settings > Account > Export Progress
   ```

---

### Interactive Exercises Not Working

**Issue**: Hands-on exercises, quizzes, or interactive elements not functioning.

**Symptoms**:
- Buttons not responding
- Forms not submitting
- Code exercises not running
- Drag-and-drop not working

**Solutions**:

1. **JavaScript Issues**
   ```
   ✓ Enable JavaScript in browser
   ✓ Disable ad blockers for training site
   ✓ Allow pop-ups from training.auriel-ai.com
   ✓ Check browser console for errors (F12)
   ```

2. **Browser Compatibility**
   ```
   # Use recommended browsers
   # Update to latest version
   # Try in incognito mode
   # Clear cache and cookies
   ```

3. **Exercise-Specific Issues**
   ```bash
   # Code exercises
   - Check that training environment is running
   - Verify API endpoints are accessible
   - Look for syntax errors in code
   
   # Interactive elements
   - Ensure WebGL is enabled (for 3D elements)
   - Check that microphone access is granted (for voice exercises)
   - Verify camera access for video exercises
   ```

---

### Slow Loading or Performance Issues

**Issue**: Training platform loads slowly or becomes unresponsive.

**Symptoms**:
- Long page load times
- Videos buffer frequently
- Interface feels sluggish
- Timeouts during interactions

**Optimization Steps**:

1. **Network Optimization**
   ```bash
   # Test connection speed
   speedtest-cli
   
   # Use wired connection if possible
   # Close bandwidth-heavy applications
   # Pause cloud syncing (Dropbox, Google Drive)
   ```

2. **Browser Optimization**
   ```
   ✓ Close unnecessary tabs
   ✓ Disable unused extensions
   ✓ Clear cache regularly
   ✓ Restart browser periodically
   ```

3. **System Resources**
   ```bash
   # Check system resources
   top
   htop  # If available
   
   # Close unnecessary applications
   # Ensure adequate RAM (8GB+ recommended)
   # Check disk space (10GB+ free recommended)
   ```

4. **Training Platform Settings**
   ```
   # Reduce video quality
   Settings > Video Quality > Standard or Low
   
   # Disable auto-play
   Settings > Playback > Manual start
   
   # Enable text-only mode
   Settings > Accessibility > Reduced graphics
   ```

---

### Certificate Generation Issues

**Issue**: Completion certificates not generating or downloading.

**Symptoms**:
- "Generate Certificate" button not working
- PDF downloads are corrupted
- Certificates missing required information
- Sharing links not working

**Solutions**:

1. **Completion Verification**
   ```
   ✓ Ensure all required modules are completed
   ✓ Check that quizzes meet minimum score
   ✓ Verify practical exercises are submitted
   ✓ Complete final assessment if required
   ```

2. **Browser Settings**
   ```
   ✓ Allow PDF downloads
   ✓ Disable popup blockers for training site
   ✓ Enable JavaScript
   ✓ Clear browser cache
   ```

3. **Manual Certificate Request**
   ```
   Email training@auriel-ai.com with:
   - Your full name
   - Training account email
   - Course completed
   - Completion date
   - Request for manual certificate generation
   ```

---

### Mobile App Issues

**Issue**: Problems with the mobile training app.

**Symptoms**:
- App crashes or won't start
- Videos won't play on mobile
- Sync issues between mobile and web
- Download failures

**Mobile Troubleshooting**:

1. **App Updates**
   ```
   ✓ Update app to latest version
   ✓ Check app store for updates
   ✓ Restart device after update
   ✓ Clear app cache/data if needed
   ```

2. **Device Requirements**
   ```
   iOS: 13.0+
   Android: 8.0+ (API level 26+)
   RAM: 3GB+ recommended
   Storage: 2GB+ available
   ```

3. **Network Settings**
   ```
   ✓ Allow app to use cellular data
   ✓ Connect to stable WiFi for downloads
   ✓ Check mobile data restrictions
   ✓ Try airplane mode toggle
   ```

4. **Sync Issues**
   ```
   # Force sync
   Settings > Account > Sync Now
   
   # Re-login to account
   Settings > Account > Sign Out > Sign In
   ```

---

## Getting Additional Help

### Before Contacting Support

**Gather Information**:
- Operating system and version
- Browser type and version
- Training course/module having issues
- Exact error messages
- Screenshots of problems
- Steps you've already tried

**Create Support Request**:
Email training@auriel-ai.com with:
```
Subject: Training Issue - [Brief Description]

Account Information:
- Email: your-email@example.com
- Training Course: [Course Name]
- Module: [Module Name]

Problem Description:
[Detailed description of the issue]

System Information:
- OS: [Windows 10, macOS 12, Ubuntu 20.04, etc.]
- Browser: [Chrome 95, Firefox 92, etc.]
- Internet Speed: [From speedtest.net]

Steps Tried:
[List troubleshooting steps already attempted]

Screenshots:
[Attach relevant screenshots]
```

### Support Channels

**Training Support**: training@auriel-ai.com
- Response time: 24 hours
- Best for: Account, progress, content issues

**Technical Support**: tech-support@auriel-ai.com
- Response time: 4 hours (business hours)
- Best for: Technical, environment, integration issues

**Live Chat**: Available in training platform
- Hours: 9 AM - 6 PM EST, Monday-Friday
- Best for: Quick questions, immediate help

**Community Forum**: community.auriel-ai.com
- Available: 24/7
- Best for: Peer support, sharing solutions

**Phone Support**: 1-800-AURIEL-1
- Hours: Business hours only
- Best for: Urgent training issues

### Emergency Procedures

**If Training Deadline is Approaching**:
1. Document all issues immediately
2. Contact training@auriel-ai.com with "URGENT" in subject
3. Call phone support during business hours
4. Request deadline extension if needed

**If Critical Training Environment Issues**:
1. Try reset procedures above
2. Switch to video-only learning temporarily
3. Use alternative training environment if available
4. Contact tech-support@auriel-ai.com immediately

---

**Remember**: Most training issues can be resolved quickly with the steps above. Don't hesitate to reach out for help - we want you to succeed!
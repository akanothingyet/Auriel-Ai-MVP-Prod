# Directus Extensions Deployment Guide

## Overview
This guide explains how to deploy the Phase 2 custom extensions to your Directus instance.

## Extensions

### 1. Video Preview Interface
- **Type**: Interface Extension
- **Location**: `phase2/video-preview-interface/`
- **Purpose**: Enhanced video preview with frame-by-frame navigation and analysis overlays

### 2. AI Analysis Dashboard
- **Type**: Module Extension  
- **Location**: `phase2/ai-analysis-dashboard/`
- **Purpose**: Real-time dashboard monitoring all 52 AI intelligence systems

## Deployment Methods

### Method 1: Using Directus CLI (Recommended)

```bash
# Navigate to your Directus project root
cd /path/to/your/directus

# Install extensions
npx directus extension add ./path/to/video-preview-interface
npx directus extension add ./path/to/ai-analysis-dashboard

# Restart Directus
npx directus start
```

### Method 2: Manual Deployment

1. **Copy extension folders** to Directus extensions directory:
   ```bash
   # Video Preview Interface
   cp -r phase2/video-preview-interface /path/to/directus/extensions/interfaces/
   
   # AI Analysis Dashboard
   cp -r phase2/ai-analysis-dashboard /path/to/directus/extensions/modules/
   ```

2. **Restart Directus** to load the extensions:
   ```bash
   # Using PM2
   pm2 restart directus
   
   # Using systemd
   sudo systemctl restart directus
   
   # Using Docker
   docker-compose restart directus
   ```

### Method 3: Using Directus Extensions SDK

```bash
# Build extensions
cd phase2/video-preview-interface
npm run build

cd ../ai-analysis-dashboard  
npm run build

# Extensions will be built to dist/ folders
# Copy dist contents to Directus extensions directory
```

## Configuration

### Video Preview Interface

1. Navigate to Settings > Data Model
2. Select a collection with video files (e.g., `video_projects`)
3. Edit the video file field
4. Change Interface to "Auriel Video Preview"
5. Configure options:
   - Enable frame navigation
   - Show analysis overlays
   - Set default playback speed

### AI Analysis Dashboard

1. After deployment, find "AI Analysis Dashboard" in the main menu
2. Click to access the dashboard
3. Configure refresh intervals and metrics display

## Verification

### Check Extensions are Loaded

```bash
# Via API
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8055/extensions

# Check logs
tail -f /path/to/directus/logs/directus.log
```

### Troubleshooting

1. **Extensions not appearing**:
   - Clear Directus cache: `npx directus database cache:clear`
   - Check file permissions
   - Verify Node.js version compatibility

2. **Errors on load**:
   - Check browser console for errors
   - Verify all dependencies are included
   - Check Directus version compatibility

3. **Performance issues**:
   - Adjust refresh intervals in dashboard
   - Check database query performance
   - Monitor WebSocket connections

## Usage

### Video Preview Interface
- Upload a video to any configured collection
- Click the video field to see enhanced preview
- Use controls for:
  - Frame-by-frame navigation (< >)
  - View pattern detections overlay
  - Export specific frames
  - Jump to video segments

### AI Analysis Dashboard
- Access from main Directus menu
- View real-time metrics:
  - Videos analyzed count
  - Pattern detection rates
  - Model performance
  - System health status
- Filter by:
  - Time period
  - Intelligence system
  - Performance thresholds

## Development

To modify extensions:

```bash
# Set up development environment
cd phase2/video-preview-interface
npm install
npm run dev

# Make changes to index.js
# Test in local Directus instance
# Build for production
npm run build
```

## Support

For issues or questions:
- Check Directus logs for errors
- Review browser console output
- Ensure all Phase 2 collections are properly configured
- Verify MCP server is running for data access
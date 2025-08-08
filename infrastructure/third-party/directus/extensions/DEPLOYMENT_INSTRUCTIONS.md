# Directus Extensions Deployment Instructions

## Extensions Created

1. **Video Preview Interface** (Interface Extension)
   - Location: `phase2/video-preview-interface`
   - Features: Frame-by-frame video navigation with analysis overlays
   - Type: Interface for video file fields

2. **AI Analysis Dashboard** (Module Extension)
   - Location: `phase2/ai-analysis-dashboard`
   - Features: Real-time dashboard for all 52 AI systems
   - Type: Dashboard module accessible from main menu

## Manual Deployment

If automatic deployment failed, follow these steps:

1. Package the extensions:
   ```bash
   cd phase2/video-preview-interface
   npm install --production
   tar -czf video-preview-interface.tar.gz index.js package.json node_modules/
   
   cd ../ai-analysis-dashboard
   npm install --production
   tar -czf ai-analysis-dashboard.tar.gz index.js package.json node_modules/
   ```

2. Copy to Directus extensions directory:
   ```bash
   # Video Preview Interface
   mkdir -p /path/to/directus/extensions/interfaces/video-preview-interface
   cd /path/to/directus/extensions/interfaces/video-preview-interface
   tar -xzf /path/to/video-preview-interface.tar.gz
   
   # AI Analysis Dashboard
   mkdir -p /path/to/directus/extensions/modules/ai-analysis-dashboard
   cd /path/to/directus/extensions/modules/ai-analysis-dashboard
   tar -xzf /path/to/ai-analysis-dashboard.tar.gz
   ```

3. Restart Directus:
   ```bash
   pm2 restart directus
   # or
   systemctl restart directus
   ```

## Usage

### Video Preview Interface
1. Go to any collection with video files
2. Edit the field settings
3. Change interface to "Auriel Video Preview"
4. Save and use the enhanced video preview

### AI Analysis Dashboard
1. Look for "AI Analysis Dashboard" in the main Directus menu
2. Click to access the real-time dashboard
3. Monitor all 52 AI systems and pattern performance

## Troubleshooting

- If extensions don't appear, check Directus logs
- Ensure Node.js version compatibility
- Clear Directus cache: `npx directus cache clear`
- Check file permissions in extensions directory

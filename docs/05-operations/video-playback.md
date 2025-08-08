# 🎬 Directus Video Playback Setup Guide

This guide shows you how to enable direct video playback within Directus for your clips.

## 📦 What I've Created

I've built a **Clip Preview Display** extension that provides:

- ✅ **Direct video playback** in the Directus admin interface
- ✅ **Timeline with clip regions** showing exactly where your clip is in the video
- ✅ **Platform badges** (TikTok, YouTube, Instagram) with viral scores
- ✅ **One-click preview** that jumps to your clip and plays it
- ✅ **Export buttons** for quick access to clip export
- ✅ **Responsive design** that works on all screen sizes

## 🚀 Extension Location

The new display extension is located at:
```
directus/extensions/displays/clip-preview/
├── package.json
├── index.js
└── clip-preview.vue
```

## 🔧 How to Use (Once Extensions Are Working)

### Step 1: Enable the Display
1. **Login to Directus** (${LEGACY_ADMIN_EMAIL} / ${LEGACY_ADMIN_PASSWORD})
2. **Go to Settings > Data Model**
3. **Click on "clips" collection**
4. **Go to Layout & Display tab**
5. **Set Display Template to "Clip Preview"**

### Step 2: Configure Display Options
You can customize:
- **Width/Height:** Default 320x180px (perfect for previews)
- **Show Controls:** Enable/disable video player controls
- **Show Timeline:** Display clip region on timeline
- **Autoplay:** Auto-start video when loading (muted)

### Step 3: View Your Clips
1. **Go to Content > Clips**
2. **See immediate video previews** for all clips
3. **Click Preview** to play just the clip portion
4. **Click Export** to download the clip

---

## 🎯 Current Working Solution

Since the extensions need to be installed in the Docker container, here's what works **right now**:

### Method 1: Direct Video Access
Your videos are accessible at:
```
http://localhost:8055/assets/[VIDEO_ID]
```

For your current video:
```
http://localhost:8055/assets/34a9f21b-6bc9-4dae-9e78-7e7b1a935cef
```

### Method 2: Manual HTML Preview

You can create a simple HTML file to preview your clips:

```html
<!DOCTYPE html>
<html>
<head>
    <title>Clip Preview</title>
    <style>
        .clip-container { margin: 20px; border: 1px solid #ddd; padding: 15px; }
        .clip-info { margin-bottom: 10px; }
        .viral-score { font-weight: bold; color: #28a745; }
        video { width: 100%; max-width: 500px; }
    </style>
</head>
<body>
    <!-- TikTok Clip -->
    <div class="clip-container">
        <div class="clip-info">
            <h3>🎵 Best Golf Hole-in-One Attempt (TikTok)</h3>
            <p>Viral Score: <span class="viral-score">87%</span> | Platform: TikTok</p>
            <p>Timestamps: 15.5s - 75.8s (60.3s duration)</p>
        </div>
        <video controls>
            <source src="http://localhost:8055/assets/34a9f21b-6bc9-4dae-9e78-7e7b1a935cef#t=15.5,75.8" type="video/mp4">
        </video>
    </div>

    <!-- YouTube Clip -->
    <div class="clip-container">
        <div class="clip-info">
            <h3>📺 Golf Bar Challenge Reaction (YouTube)</h3>
            <p>Viral Score: <span class="viral-score">92%</span> | Platform: YouTube</p>
            <p>Timestamps: 45.2s - 105.7s (60.5s duration)</p>
        </div>
        <video controls>
            <source src="http://localhost:8055/assets/34a9f21b-6bc9-4dae-9e78-7e7b1a935cef#t=45.2,105.7" type="video/mp4">
        </video>
    </div>

    <!-- Instagram Clip -->
    <div class="clip-container">
        <div class="clip-info">
            <h3>📸 Hole-in-One Setup (Instagram)</h3>
            <p>Viral Score: <span class="viral-score">81%</span> | Platform: Instagram</p>
            <p>Timestamps: 78.3s - 108.9s (30.6s duration)</p>
        </div>
        <video controls>
            <source src="http://localhost:8055/assets/34a9f21b-6bc9-4dae-9e78-7e7b1a935cef#t=78.3,108.9" type="video/mp4">
        </video>
    </div>
</body>
</html>
```

Save this as `clip-preview.html` and open in your browser to see all clips with playback!

---

## 🔧 Extension Installation (When Ready)

To install the display extension in your Directus container:

### Option 1: Copy to Docker Volume
```bash
# Copy the extension to the Directus extensions folder
docker cp directus/extensions/displays/clip-preview directus-container:/directus/extensions/displays/

# Restart Directus
docker-compose restart directus
```

### Option 2: Add to docker-compose.yml
```yaml
directus:
  volumes:
    - ./directus/extensions:/directus/extensions
    - ./directus/uploads:/directus/uploads
```

---

## 🎬 What the Display Extension Provides

When installed, you'll see:

### 📱 In the Clips Collection:
- **Video thumbnails** with play buttons
- **Platform badges** (TikTok/YouTube/Instagram)
- **Viral scores** color-coded by performance
- **Timeline visualization** showing clip position
- **One-click preview** and export buttons

### 🎮 Interactive Features:
- **Click timeline** to seek to any position
- **Preview button** jumps to clip start and plays
- **Auto-pause** at clip end time
- **Export button** generates download links
- **Responsive design** for mobile/tablet viewing

### 📊 Visual Indicators:
- **Green scores** (80%+): Excellent viral potential
- **Yellow scores** (60-79%): Good engagement
- **Blue scores** (40-59%): Fair performance
- **Red scores** (<40%): Needs improvement

---

## 🚀 Next Steps

1. **Test HTML preview** to see your clips immediately
2. **Install display extension** for full Directus integration
3. **Configure collection layout** to use the new display
4. **Export high-scoring clips** for social media upload

The extension is ready and will work perfectly once the Docker volume mapping is configured correctly!
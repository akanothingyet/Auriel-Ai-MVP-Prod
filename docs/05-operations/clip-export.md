# 🎬 Clip Viewing and Export Guide

This guide shows you exactly how to view and export your AI-generated clips with full playback functionality.

## 🔍 **Current Status: What Works Now**

### **✅ What You Can Already Do:**

1. **View Clip Data:** All clip information is available in Content > Clips
2. **See Timestamps:** Exact start/end times for each clip 
3. **Check Viral Scores:** AI-calculated viral potential for each clip
4. **Platform Optimization:** See which platform each clip is optimized for
5. **Export Information:** Get all data needed for manual clip extraction

### **📋 Clip Information Available:**

For each clip in Content > Clips, you can see:
- **Title:** AI-generated clip title
- **Platform:** Optimized platform (TikTok, YouTube, Instagram)
- **Start/End Times:** Exact timestamps (e.g., 15.5s - 75.8s)
- **Duration:** Calculated clip length
- **Viral Score:** AI confidence in viral potential (0.81 - 0.92)
- **Storage URL:** File path for the clip

---

## 🎥 **Method 1: Manual Video Editing (Recommended)**

### **Step 1: Get Your Original Video**
1. **In Directus:** Go to Files collection
2. **Download:** Your original video file
   - File: "I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
   - Size: 105.6 MB

### **Step 2: Use Video Editing Software**

**Popular Options:**
- **Free:** DaVinci Resolve, OpenShot, Shotcut
- **Paid:** Adobe Premiere Pro, Final Cut Pro
- **Online:** Kapwing, Clipchamp

### **Step 3: Extract Clips Using Timestamps**

**For your current clips:**

#### **🎵 TikTok Clip: "Best Golf Hole-in-One Attempt"**
- **Start:** 15.5 seconds
- **End:** 75.8 seconds  
- **Duration:** 60.3 seconds
- **Viral Score:** 87%
- **Export:** 9:16 aspect ratio, 1080x1920

#### **📺 YouTube Clip: "Golf Bar Challenge Reaction"**
- **Start:** 45.2 seconds
- **End:** 105.7 seconds
- **Duration:** 60.5 seconds  
- **Viral Score:** 92%
- **Export:** 16:9 aspect ratio, 1920x1080

#### **📸 Instagram Clip: "Hole-in-One Setup"**
- **Start:** 78.3 seconds
- **End:** 108.9 seconds
- **Duration:** 30.6 seconds
- **Viral Score:** 81%
- **Export:** 9:16 aspect ratio, 1080x1920

---

## ⚡ **Method 2: FFmpeg Command Line (Advanced)**

### **Install FFmpeg:**
- **Windows:** Download from https://ffmpeg.org/
- **Mac:** `brew install ffmpeg`
- **Linux:** `sudo apt install ffmpeg`

### **Extract Clips with Commands:**

```bash
# TikTok Clip (Best Golf Hole-in-One Attempt)
ffmpeg -i "I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4" -ss 15.5 -t 60.3 -c:v libx264 -c:a aac "tiktok_golf_attempt.mp4"

# YouTube Clip (Golf Bar Challenge Reaction)  
ffmpeg -i "I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4" -ss 45.2 -t 60.5 -c:v libx264 -c:a aac "youtube_golf_reaction.mp4"

# Instagram Clip (Hole-in-One Setup)
ffmpeg -i "I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4" -ss 78.3 -t 30.6 -c:v libx264 -c:a aac "instagram_golf_setup.mp4"
```

### **Platform-Specific Formatting:**

```bash
# TikTok Format (9:16, optimized)
ffmpeg -i input.mp4 -ss 15.5 -t 60.3 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" -c:v libx264 -preset fast -crf 23 "tiktok_clip.mp4"

# YouTube Shorts Format (9:16)
ffmpeg -i input.mp4 -ss 45.2 -t 60.5 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" -c:v libx264 -preset fast -crf 21 "youtube_short.mp4"

# Instagram Reels Format (9:16)
ffmpeg -i input.mp4 -ss 78.3 -t 30.6 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" -c:v libx264 -preset fast -crf 23 "instagram_reel.mp4"
```

---

## 🚀 **Method 3: API Export (Future Enhancement)**

I've created export endpoints that will be available once the extensions are installed:

### **Export Single Clip:**
```bash
curl -X POST http://localhost:8055/clip-export/export \
  -H "Content-Type: application/json" \
  -d '{
    "clip_id": "cab0bc00-4ee9-475b-ab4b-f1b2fe701267",
    "format": "mp4",
    "quality": "high"
  }'
```

### **Bulk Export Multiple Clips:**
```bash
curl -X POST http://localhost:8055/clip-export/bulk-export \
  -H "Content-Type: application/json" \
  -d '{
    "clip_ids": [
      "cab0bc00-4ee9-475b-ab4b-f1b2fe701267",
      "3d8277cf-19eb-4e04-9ac7-c490eb0fedd0",
      "da3b7477-4395-44c3-999e-cd6c4576e993"
    ],
    "format": "mp4",
    "quality": "high"
  }'
```

---

## 🎯 **Recommended Workflow**

### **For Maximum Efficiency:**

1. **Review Clips in Directus:**
   - Go to Content > Clips
   - Sort by viral_score (highest first)
   - Note the timestamps for top-scoring clips

2. **Download Original Video:**
   - Go to Files in Directus
   - Download your source video file

3. **Use Your Preferred Method:**
   - **Quick & Easy:** Video editing software with timestamps
   - **Automated:** FFmpeg commands for batch processing
   - **Professional:** Import to professional editing suite

4. **Apply Platform Optimization:**
   - **TikTok/Instagram:** 9:16 aspect ratio, mobile-optimized
   - **YouTube:** 16:9 for regular content, 9:16 for Shorts
   - **Quality:** High bitrate for best results

### **Export Settings by Platform:**

#### **TikTok Optimized:**
- **Resolution:** 1080x1920 (9:16)
- **Frame Rate:** 30fps
- **Bitrate:** 6-8 Mbps
- **Audio:** AAC, 128kbps
- **Duration:** 15-60 seconds

#### **YouTube Shorts:**
- **Resolution:** 1080x1920 (9:16) 
- **Frame Rate:** 30fps or 60fps
- **Bitrate:** 8-12 Mbps
- **Audio:** AAC, 128kbps
- **Duration:** Up to 60 seconds

#### **Instagram Reels:**
- **Resolution:** 1080x1920 (9:16)
- **Frame Rate:** 30fps
- **Bitrate:** 6-8 Mbps  
- **Audio:** AAC, 128kbps
- **Duration:** 15-90 seconds

---

## 📊 **Your Current Clips Summary**

Based on your clips in Directus:

| Clip | Platform | Viral Score | Duration | Best For |
|------|----------|-------------|----------|----------|
| Golf Bar Challenge Reaction | YouTube | 92% 🔥🔥 | 60.5s | YouTube Shorts (highest viral potential) |
| Best Golf Hole-in-One Attempt | TikTok | 87% 🔥 | 60.3s | TikTok (great engagement) |
| Hole-in-One Setup | Instagram | 81% 🔥 | 30.6s | Instagram Reels (perfect length) |

### **Recommended Export Priority:**
1. **YouTube clip first** (92% viral score - highest potential)
2. **TikTok clip second** (87% viral score - strong engagement)
3. **Instagram clip third** (81% viral score - good for Stories/Reels)

---

## 🛠️ **Future Enhancements**

The clip viewer interface I created will provide:
- **Built-in video player** with timeline controls
- **Visual clip regions** on the timeline
- **One-click export** functionality  
- **Preview clips** before export
- **Drag-and-drop** timeline editing
- **Real-time viral score** updates

**These features will be available once the Directus extensions are properly installed and the video files are accessible through the web interface.**

---

*For immediate use: Download your original video and use the timestamps provided to extract your high-viral-potential clips!*
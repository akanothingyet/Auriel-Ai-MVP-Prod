# 🎬 Auriel AI Video Upload & Processing SOP
## Complete Step-by-Step Guide for Team Members

---

## 📋 **OVERVIEW**
This guide will walk you through uploading a video and triggering our AI system to automatically create viral-optimized shorts for TikTok, YouTube, and Instagram.

### **What This Process Does:**
1. User logs into Directus CMS
2. Upload a video in file library
3. Video details are automatically logged and processed
4. User triggers video processing/analysis for clip generation
5. 52 AI models/systems analyze the video and generate viral clips
6. Generated clips are stored in Content > Clips with playback and timeline features
7. User can review, rate, and export finalized video clips

### **Time Required:** 2-3 minutes (+ 3-5 minutes processing time)
### **Technical Skill Level:** Beginner (No coding required)

---

## 🚀 **BEFORE YOU START**

### **What You'll Need:**
- [ ] Your video file (MP4, MOV, AVI, or WebM format)
- [ ] Video title and description
- [ ] Access to the Auriel AI system
- [ ] About 2-3 minutes of time

### **System Requirements:**
- [ ] Internet connection
- [ ] Web browser (Chrome, Firefox, Safari, or Edge)
- [ ] Video file under 5GB

---

## 📖 **STEP-BY-STEP INSTRUCTIONS**

### **STEP 1: Access the Auriel AI Dashboard**

1. **Open your web browser**
2. **Navigate to:** `http://localhost:8055/admin`
3. **Login with these credentials:**
   - **Email:** `${LEGACY_ADMIN_EMAIL}`
   - **Password:** `${LEGACY_ADMIN_PASSWORD}`
4. **Click "Sign In"**

> 💡 **Tip:** Bookmark this page for easy access in the future!

---

### **STEP 2: Access the Video Management Interface**

1. **In the left sidebar, click "Content"**
   - This will expand to show all content collections

2. **Click on "Videos"**
   - This shows all your uploaded videos and their processing status
   - You can see upload status, processing progress, and results

---

### **STEP 3: Upload Your Video**

1. **Click the "+" button to create a new video record**

2. **Fill in the video information:**
   - **Title:** Enter a descriptive title for your video
   - **Original Filename:** The name of your video file (e.g., "my-video.mp4")
   - **Storage Path:** The path where your video will be stored (e.g., "/uploads/my-video.mp4")
   - **File Size MB:** Size of your video file in megabytes

3. **Set the Status to "uploaded"**

4. **Click "Save" to create the video record**

5. **Upload your actual video file:**
   - Go to "Files" in the left sidebar
   - Click "+" to upload your video file
   - This will store the file that your video record points to

> 💡 **Note:** The video record and file upload are separate steps in Directus, but this gives you full control over the process.

---

### **STEP 4: Trigger and Monitor AI Processing**

1. **Trigger processing through the API:**
   - Use the endpoint: `http://localhost:8055/video-processing-trigger/trigger-processing`
   - Send a POST request with your video ID
   - Or ask the tech team to set up automatic processing

2. **Monitor processing status:**
   - Go to "Content" > "Video Processing Jobs" to see job status
   - Check "Content" > "Videos" to see overall video status
   - Processing typically takes 3-5 minutes

3. **The system will run through multiple AI analysis phases:**
   - Video intake and preprocessing
   - Scene segmentation and analysis  
   - Pattern recognition and viral scoring
   - Clip generation and optimization

---

### **STEP 5: Review Generated Clips**

1. **Navigate to the Clips collection:**
   - In the left sidebar, click "Content"
   - Click on "Clips" to see all generated clips

2. **In the Clips collection, you'll see:**
   - **All generated clips** from your video
   - **Start and end timestamps** for each clip
   - **Viral scores** for each clip (0.0 - 1.0 scale)
   - **Platform optimization** (TikTok, YouTube, Instagram, etc.)
   - **Duration** and **file storage information**

3. **Filter clips by:**
   - **Video ID** to see clips from a specific video
   - **Platform** to see clips optimized for specific platforms  
   - **Viral Score** to see the highest-scoring clips first

---

### **STEP 6: Export Your Clips**

1. **Note the clip information:**
   - **Storage URL** field shows where the clip file is stored
   - **Start Time** and **End Time** show the exact timestamps
   - **Platform** shows which platform it's optimized for

2. **Access clip files:**
   - Use the **Storage URL** to download individual clips
   - Or use the timestamps with video editing software
   - **Thumbnail URL** provides preview images

3. **Export for specific platforms:**
   - Filter by platform (TikTok, Instagram, YouTube)
   - Use the highest viral score clips first
   - Check the **Export Settings** field for platform-specific recommendations

---

## 📊 **UNDERSTANDING YOUR RESULTS**

### **Viral Scores Explained:**
- **0.9 - 1.0:** 🔥 Extremely viral potential - Post immediately!
- **0.7 - 0.89:** ⭐ High viral potential - Great content
- **0.5 - 0.69:** 👍 Good potential - Consider minor edits
- **0.3 - 0.49:** ⚠️ Moderate potential - May need improvements
- **0.0 - 0.29:** 🔄 Low potential - Consider major revisions

### **Platform Scores:**
- **TikTok:** Optimized for short, catchy content
- **YouTube Shorts:** Balanced content with good retention
- **Instagram Reels:** Visual-first with engagement hooks
- **Twitter:** News-worthy or trending content

### **What You Get:**
1. **Recommended Clips** with start/end timestamps
2. **Confidence Scores** for each clip recommendation  
3. **Viral Patterns Detected** (trending audio, emotional hooks, etc.)
4. **Improvement Suggestions** for better performance
5. **Emotion Analysis** showing audience engagement points

---

## 🔧 **TROUBLESHOOTING**

### **Common Issues & Solutions:**

#### **❌ "Login Failed"**
- **Solution:** Double-check email and password
- Email: `${LEGACY_ADMIN_EMAIL}`
- Password: `${LEGACY_ADMIN_PASSWORD}`
- Make sure caps lock is off
- Try refreshing the page

#### **❌ "Content Collections Not Visible"**
- **Solution:** 
  - Check that your user role has access to the Content section
  - Contact admin to ensure proper permissions for Videos and Clips collections
  - Make sure you're logged in with the correct credentials

#### **❌ "File Upload Failed"**
- **Solution:** Check file size (must be under 5GB)
- Ensure file format is supported (MP4, MOV, AVI, WebM)
- Check internet connection
- Try refreshing the page and uploading again

#### **❌ "AI Processing Stuck or Failed"**
- **Solution:** 
  - Wait a few minutes - processing can take 3-5 minutes
  - Check that the AI orchestration service is running (ask tech team)
  - Try clicking "Refresh" in the dashboard
  - If still stuck, contact tech support with the video ID

#### **❌ "No Clips Generated"**
- **Solution:** 
  - Check if the video is long enough (minimum 30 seconds recommended)
  - Ensure the video has clear audio and visual content
  - Check the processing logs for any errors
  - Contact tech team if the issue persists

---

## 📞 **GETTING HELP**

### **Who to Contact:**
- **Technical Issues:** Contact the development team
- **Login Problems:** Ask admin to reset your credentials  
- **AI Processing Issues:** Check with system administrator
- **Video Format Questions:** Consult the media team

### **Information to Provide When Asking for Help:**
1. What step you were on
2. The exact error message (screenshot if possible)
3. Your video file details (size, format, name)
4. The Video Record ID (if you got that far)

---

## ✅ **QUICK CHECKLIST**

Before starting, make sure you have:
- [ ] Video file ready (under 5GB, MP4/MOV/AVI/WebM)
- [ ] Video title prepared
- [ ] Access to the admin panel (`${LEGACY_ADMIN_EMAIL}` / `${LEGACY_ADMIN_PASSWORD}`)
- [ ] 2-3 minutes for upload + 3-5 minutes for processing

During the process:
- [ ] Successfully logged into Directus admin panel
- [ ] Accessed Content > Videos collection
- [ ] Created new video record with file information
- [ ] Uploaded video file through Files section
- [ ] Triggered AI processing (via API or tech team)
- [ ] Monitored processing in Video Processing Jobs
- [ ] Reviewed generated clips in Clips collection
- [ ] Noted clip storage URLs and viral scores for export

---

## 🎯 **SUCCESS METRICS**

After completion, you should have:
- ✅ Original video uploaded and automatically processed
- ✅ AI analysis completed by all 52 systems with detailed viral scores
- ✅ 3-10 recommended clips with precise timestamps and durations
- ✅ Platform-specific optimization scores (TikTok, YouTube, Instagram)
- ✅ AI-detected viral patterns and engagement predictions
- ✅ Ready-to-download clips for immediate social media posting
- ✅ Video playback interface with timeline and rating system

---

## 📈 **NEXT STEPS AFTER PROCESSING**

1. **Rate Your Clips:** Give 1-5 star ratings to help improve AI recommendations
2. **Download Best Clips:** Export clips with highest viral scores first
3. **Schedule Posts:** Use platform scores to prioritize posting strategy
4. **Track Performance:** Monitor real-world performance vs AI predictions
5. **Upload More Videos:** Use learnings to optimize future content

---

*This SOP was created for Auriel AI Video Processing System v1.0*  
*Last Updated: July 26, 2025*  
*For technical support, contact the development team*
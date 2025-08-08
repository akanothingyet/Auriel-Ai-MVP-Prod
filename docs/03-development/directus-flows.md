This file has been moved to docs/03-development/directus-flows.md
- **Purpose:** Audit successful processing completion

#### **Step 2: Update Video to Completed**
- **Operation Type:** Item Update
- **Collection:** `videos`
- **Action:** Updates the source video record:
  - Status: "completed"
  - Processing completed timestamp
  - Clips generated count
  - Final viral score
- **Purpose:** Mark video as fully processed and ready for use

---

## 🎬 **Flow 3: Clip Generation Tracking**

**Trigger:** When a new clip is created in the `clips` collection

### **Step-by-Step Process:**

#### **Step 1: Log Clip Created**
- **Operation Type:** Log
- **Action:** Records each clip generation
- **Message:** "Clip created: {clip_title} (Platform: {platform}) - Viral Score: {viral_score} - Duration: {duration}s"
- **Purpose:** Track individual clip generation with key metrics

---

## 🔍 **Activity Tracking & Logging**

### **Comprehensive Logging System:**

1. **Video Upload Events**
   - Logs when videos are uploaded
   - Tracks video title, ID, and timestamp

2. **Processing Job Creation**
   - Records processing job initiation
   - Links video to processing job for tracking

3. **AI Processing Start**
   - Logs when 52 AI systems begin analysis
   - Includes job ID for correlation

4. **Processing Completion**
   - Records successful completion
   - Includes metrics like clips generated

5. **Individual Clip Creation**
   - Tracks each clip as it's generated
   - Records viral scores and platform optimization

### **Status Progression Tracking:**

```
Video Created → Processing → AI Analysis → Clips Generated → Completed
      ↓              ↓           ↓             ↓            ↓
   Log Upload    Update Status  Webhook Call  Log Clips   Update Final
```

### **Data Relationships Maintained:**

- Videos ↔ Processing Jobs (one-to-many)
- Videos ↔ Clips (one-to-many) 
- Processing Jobs ↔ System Logs (one-to-many)
- All events linked by video ID for complete traceability

---

## 🎯 **Workflow Benefits**

### **Automation:**
- ✅ **Zero Manual Intervention** - Everything happens automatically after video upload
- ✅ **Error Recovery** - Webhook failures can be retried
- ✅ **Status Tracking** - Real-time status updates throughout process

### **Visibility:**
- ✅ **Complete Audit Trail** - Every step is logged with timestamps
- ✅ **Performance Metrics** - Track processing times and success rates
- ✅ **Progress Monitoring** - See exactly where each video is in the pipeline

### **Integration:**
- ✅ **AI Service Integration** - Direct webhook calls to orchestration service
- ✅ **Database Consistency** - All status updates reflected in real-time
- ✅ **Event-Driven Architecture** - Reactive system responds to data changes

---

## 📊 **Monitoring Your Workflows**

### **In Directus Admin:**

1. **Go to Settings > Flows** to see all workflows
2. **View Activity Logs** in Settings > Flows > [Flow Name] > Activity
3. **Monitor Processing Jobs** in Content > Video Processing Jobs
4. **Track Video Status** in Content > Videos
5. **Review Generated Clips** in Content > Clips

### **Log Analysis:**

All workflow activities are logged with structured messages that include:
- Timestamps
- Video/Job IDs for correlation  
- Status transitions
- Performance metrics
- Error details (if any)

---

## 🚨 **Error Handling**

### **Built-in Resilience:**

- **Webhook Failures:** AI processing webhook will log errors if the service is unavailable
- **Database Errors:** Item creation/update failures are logged for investigation
- **Status Consistency:** Video status reflects current processing state
- **Retry Logic:** Processing can be manually retriggered if needed

### **Troubleshooting:**

1. Check Flow Activity logs for operation failures
2. Verify AI orchestration service is running
3. Review video processing job status for detailed error information
4. Check webhook endpoint connectivity

---

## 🔧 **How to Access Your Flows**

1. **Login to Directus:** `http://localhost:8055/admin`
2. **Navigate to:** Settings > Flows
3. **You'll see your three active flows:**
   - 🎬 Video Processing Workflow
   - ✅ Processing Completion Workflow  
   - 🎬 Clip Generation Tracking

**Each flow can be viewed, edited, and monitored for activity and performance.**

---

*These flows provide complete automation of your video processing SOP with comprehensive logging and tracking throughout the entire workflow.*
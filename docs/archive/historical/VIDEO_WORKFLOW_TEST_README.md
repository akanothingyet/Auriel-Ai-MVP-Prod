# Video Workflow Test Scripts

This directory contains comprehensive test scripts to simulate the complete video processing workflow and populate the database with test clips for Auriel AI.

## 🎯 Purpose

These scripts help verify that the system can work end-to-end by:
1. Simulating video upload and processing
2. Generating realistic AI-analyzed clips with metadata
3. Populating the database with test data
4. Testing API endpoints for data retrieval
5. Validating the complete workflow

## 📁 Files Overview

### Main Scripts

1. **`simulate_video_workflow_and_populate_db.py`** - Complete workflow simulation
   - Creates teams, users, videos, and clips
   - Simulates AI analysis results
   - Populates all database tables
   - Generates realistic metadata

2. **`quick_test_video_workflow.py`** - Quick test runner
   - Tests multiple database configurations
   - Runs workflow simulation
   - Performs database queries
   - Saves results to JSON

3. **`test_api_with_populated_data.py`** - API endpoint testing
   - Tests various API endpoints
   - Uses populated data for realistic testing
   - Measures response times
   - Generates comprehensive reports

### Support Files

4. **`requirements_test_scripts.txt`** - Python dependencies
5. **`VIDEO_WORKFLOW_TEST_README.md`** - This documentation

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements_test_scripts.txt
```

### 2. Configure Database

Make sure your PostgreSQL database is running. The scripts will try these configurations:
- **Local PostgreSQL**: `localhost:5432/auriel_ai` (postgres/password)
- **Docker PostgreSQL**: `localhost:5432/postgres` (postgres/postgres) 
- **Supabase Local**: `localhost:54322/postgres` (postgres/postgres)

### 3. Run Quick Test

```bash
python quick_test_video_workflow.py
```

This will:
- Test database connectivity
- Run the complete workflow simulation
- Generate 5 sample videos with 3-8 clips each
- Create AI analysis results
- Test database queries

### 4. Test API Endpoints

```bash
python test_api_with_populated_data.py
```

This will:
- Use the populated data to test API endpoints
- Check video, clip, and processing endpoints
- Generate a comprehensive test report

## 📊 What Gets Created

### Database Tables Populated

- **`teams`** - Test content teams
- **`team_members`** - Team user accounts
- **`videos`** - Sample videos with metadata
- **`video_clips`** - AI-generated clips with viral scores
- **`analysis_results`** - AI analysis results (face detection, sentiment, etc.)
- **`processing_queue`** - Simulated processing jobs
- **`export_jobs`** - Sample export tasks

### Sample Data Generated

- **5 Videos** with realistic titles and descriptions
- **15-40 Clips** with AI confidence scores and viral predictions
- **25+ Analysis Results** covering face detection, sentiment, transcription
- **Complete Processing History** showing workflow steps

## 🔧 Configuration

### Environment Variables

```bash
# Database Configuration
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=auriel_ai
export DB_USER=postgres
export DB_PASSWORD=password

# API Configuration
export API_BASE_URL=http://localhost:8000
```

### Custom Database Config

Edit the scripts directly to change database configuration:

```python
db_config = {
    'host': 'your-host',
    'port': 5432,
    'database': 'your-database',
    'user': 'your-user',
    'password': 'your-password'
}
```

## 📈 Sample Output

### Successful Run

```
🎬 Auriel AI Video Processing Workflow Simulation
=====================================================
✅ Connected to Local PostgreSQL (Default)
📋 Step 1: Creating test team and user...
✅ Created team: Test Content Team
✅ Created team member: editor
🎥 Step 2: Creating sample videos...
✅ Created video: Epic Mountain Adventure Vlog
✅ Created video: Quick Cooking Tutorial - 5 Minute Pasta
...
🤖 Step 3: Processing videos and generating clips...
✅ Created clip: Viral Moment - Peak Excitement (15.2s - 28.7s)
✅ Created clip: Funny Reaction (45.1s - 58.3s)
...
🔍 Step 4: Testing API endpoints...
📊 Step 5: Generating database statistics...
🎉 Simulation completed successfully!
📈 Created: 5 videos, 23 clips
```

### Database Statistics

```
📊 Database Statistics:
   • Teams: 1
   • Videos: 5  
   • Video Clips: 23
   • Analysis Results: 25
   • Processing Queue: 25
   • Export Jobs: 7
```

## 🧪 API Testing Results

The API testing script will show results like:

```
🧪 API Testing with Populated Data
==================================================
✅ Retrieved sample data:
   • Videos: 5
   • Clips: 23
   • Processing Jobs: 25

📊 TEST RESULTS SUMMARY
==================================================
✅ Tests Passed: 8
❌ Tests Failed: 4
📈 Success Rate: 66.7%

📋 Video Endpoints:
   ✅ Get Video Info (200)
   ❌ List User Videos (404)
   ✅ Get Video Analytics (200)
```

## 🔍 Troubleshooting

### Database Connection Issues

1. **Check PostgreSQL is running:**
   ```bash
   # For local PostgreSQL
   pg_ctl status
   
   # For Docker
   docker ps | grep postgres
   ```

2. **Verify database exists:**
   ```bash
   psql -h localhost -U postgres -l
   ```

3. **Test connection manually:**
   ```bash
   psql -h localhost -U postgres -d auriel_ai
   ```

### API Connection Issues

1. **Check API server is running:**
   ```bash
   curl http://localhost:8000/health
   ```

2. **Verify port configuration:**
   - Default: `http://localhost:8000`
   - Update `API_BASE_URL` if different

### Permission Issues

1. **Database permissions:**
   ```sql
   GRANT ALL PRIVILEGES ON DATABASE auriel_ai TO postgres;
   ```

2. **Table permissions:**
   ```sql
   GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
   ```

## 📋 Next Steps After Running Tests

1. **Verify Database Content:**
   ```sql
   SELECT v.title, COUNT(vc.id) as clips 
   FROM videos v 
   LEFT JOIN video_clips vc ON v.id = vc.video_id 
   GROUP BY v.id, v.title;
   ```

2. **Test Frontend Integration:**
   - Use the generated clip IDs in your UI
   - Test video browsing and clip selection
   - Verify export functionality

3. **API Development:**
   - Implement missing endpoints shown as failed
   - Add authentication if needed
   - Test with real frontend requests

4. **Production Preparation:**
   - Replace test data with real content
   - Configure production database
   - Set up proper authentication

## 🎯 Understanding the Generated Data

### Video Clips Structure

Each generated clip includes:
- **Viral Score**: 0.60-0.98 (higher = more viral potential)
- **AI Confidence**: 0.75-0.95 (AI's confidence in the clip)
- **Engagement Prediction**: Expected views, likes, shares
- **Platform Scores**: Tailored scores for TikTok, YouTube, Instagram
- **Tags**: Content categorization (viral, funny, informative, etc.)
- **Time Segments**: Non-overlapping video segments

### AI Analysis Results

Generated analysis includes:
- **Face Detection**: Face positions and emotions
- **Sentiment Analysis**: Overall sentiment and timeline
- **Viral Scoring**: Probability and engagement factors
- **Object Detection**: Detected objects and positions
- **Transcription**: Mock transcript with keywords

This realistic data structure helps test the complete AI workflow without requiring actual AI models to be running.

## 🤝 Contributing

To extend these test scripts:

1. **Add new AI analysis types** in `create_ai_analysis_results()`
2. **Create additional clip scenarios** in `create_video_clips()`
3. **Add more API endpoints** in `test_api_with_populated_data.py`
4. **Extend database schema** as needed for new features

## 📝 Notes

- Scripts are designed to be idempotent (safe to run multiple times)
- Test data is clearly marked with "Test" prefixes
- All UUIDs are properly generated
- Timestamps are realistic and varied
- Viral scores and confidence values are statistically distributed

These scripts provide a solid foundation for testing and developing the Auriel AI video processing workflow!
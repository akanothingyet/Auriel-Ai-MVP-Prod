# 🧪 Auriel AI Video Processing - Testing Guide
## Comprehensive Testing Roadmap from Basic to Production

### **PHASE 1: Basic System Validation** ⭐ START HERE

#### **1.1 Environment Health Check**
```bash
# Check if core services are running
docker ps | grep -E "(directus|postgres|redis)"
curl -f http://localhost:8055/server/health
python3 -c "import psycopg2; print('Database OK')"
python3 -c "import redis; print('Redis OK')"
```

#### **1.2 Database Schema Validation**
```bash
# Navigate to project directory
cd /path/to/auriel-ai-mvp

# Check if batch processing tables exist
python3 -c "
import psycopg2
conn = psycopg2.connect(host='localhost', database='auriel_ai', user='postgres', password='password')
cur = conn.cursor()
cur.execute(\"SELECT table_name FROM information_schema.tables WHERE table_name IN ('batch_processing_jobs', 'video_processing_jobs', 'clips')\")
tables = cur.fetchall()
print(f'Found tables: {tables}')
assert len(tables) == 3, f'Missing tables! Found: {tables}'
print('✅ Database schema validated')
"
```

#### **1.3 Basic File Structure Check**
```bash
# Verify key files were created
echo "Checking core files..."
test -f "src/core/monitoring/resource_monitor.py" && echo "✅ Resource monitor exists"
test -f "tests/batch_processing/integration/complete_workflow_test.py" && echo "✅ Integration tests exist"
test -f "directus/extensions/interfaces/system-health/system-health-dashboard.vue" && echo "✅ Health dashboard exists"
test -f "config/optimization/auto_scaling_config.yaml" && echo "✅ Auto-scaling config exists"
```

### **PHASE 2: Component Testing** 🔧

#### **2.1 Test Individual Components**
```bash
# Test resource monitor (standalone)
cd src/core/monitoring
python3 -c "
from resource_monitor import ResourceMonitor
monitor = ResourceMonitor()
print('✅ Resource monitor can be imported')
metrics = monitor.collect_system_metrics()
print(f'✅ System metrics collected: CPU {metrics.cpu_percent if metrics else \"N/A\"}%')
"

# Test database integration
cd tests/database
python3 -c "
import sys
sys.path.append('../../src')
# Basic database connection test
import psycopg2
try:
    conn = psycopg2.connect(host='localhost', database='auriel_ai', user='postgres', password='password')
    print('✅ Database connection successful')
    conn.close()
except Exception as e:
    print(f'❌ Database connection failed: {e}')
"
```

#### **2.2 Test Directus Extensions**
```bash
# Check if Directus can load our extensions
curl -H "Authorization: Bearer YOUR_DIRECTUS_TOKEN" \
  http://localhost:8055/interfaces

# Look for our system-health interface in the response
# Should see: "system-health-dashboard"
```

### **PHASE 3: Integration Testing** 🔗

#### **3.1 Run Basic Integration Tests**
```bash
cd tests/batch_processing/integration

# Set test environment variables
export TEST_DB_HOST=localhost
export TEST_DB_NAME=auriel_ai_test  # Use test database!
export TEST_REDIS_DB=1  # Use test Redis DB

# Run the integration test suite
python3 complete_workflow_test.py

# Expected output:
# ✅ Test environment setup completed
# ✅ Single video workflow test completed
# ✅ Batch workflow test completed
# Success Rate: 95.0%+
```

#### **3.2 Test System Health Dashboard**
```bash
# Start resource monitoring
cd src/core/monitoring
python3 resource_monitor.py &
MONITOR_PID=$!

# Give it 30 seconds to collect metrics
sleep 30

# Check if metrics are being collected
python3 -c "
import redis
r = redis.Redis(host='localhost', port=6379, db=0)
latest = r.get('latest_metrics')
if latest:
    print('✅ Resource metrics being collected')
    print(f'Latest: {latest.decode()[:100]}...')
else:
    print('❌ No metrics found')
"

# Stop monitoring
kill $MONITOR_PID
```

### **PHASE 4: Load Testing** 📈

#### **4.1 Simple Load Test**
```bash
cd tests/batch_processing/performance

# Run light load test (3 concurrent batches)
python3 -c "
import asyncio
from load_testing_suite import LoadTestConfig, ConcurrentBatchLoadTester

async def simple_load_test():
    config = LoadTestConfig(
        max_concurrent_batches=3,
        test_duration_minutes=5,  # Short test
        videos_per_batch=2
    )
    
    tester = ConcurrentBatchLoadTester(config)
    await tester.setup_test_environment()
    
    try:
        results = await tester.run_concurrent_load_test()
        report = tester.generate_performance_report(results)
        
        print(f'✅ Load test completed')
        print(f'Success Rate: {report[\"test_summary\"][\"success_rate_percent\"]:.1f}%')
        print(f'Avg Response Time: {report[\"performance_metrics\"][\"average_response_time_ms\"]:.1f}ms')
        
    finally:
        await tester.cleanup_test_environment()

asyncio.run(simple_load_test())
"
```

#### **4.2 Error Recovery Testing**
```bash
cd tests/batch_processing/error_scenarios

# Test basic error recovery
python3 -c "
import asyncio
from failure_recovery_test import FailureRecoveryTester

async def test_recovery():
    tester = FailureRecoveryTester()
    await tester.setup_test_environment()
    
    try:
        # Test just one error scenario
        network_scenario = [s for s in tester.error_scenarios if 'Network Timeout' in s.name][0]
        result = await tester.test_error_scenario(network_scenario)
        
        print(f'✅ Error scenario tested: {network_scenario.name}')
        print(f'Recovery successful: {result.recovery_successful}')
        print(f'Recovery time: {result.recovery_time_seconds:.1f}s')
        
    finally:
        await tester.cleanup_test_environment()

asyncio.run(test_recovery())
"
```

### **PHASE 5: End-to-End Testing** 🎯

#### **5.1 Full Workflow Test with Mock Videos**
```bash
# Create test videos directory
mkdir -p test_videos
cd test_videos

# Create mock video files (for testing - not real videos)
dd if=/dev/zero of=test_video_1.mp4 bs=1M count=10  # 10MB mock file
dd if=/dev/zero of=test_video_2.mp4 bs=1M count=15  # 15MB mock file
dd if=/dev/zero of=test_video_3.mp4 bs=1M count=20  # 20MB mock file

echo "✅ Created 3 mock video files for testing"
ls -lh *.mp4
```

#### **5.2 Test Upload Interface**
```bash
# Test if upload endpoint exists
curl -X POST http://localhost:8055/batch-upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "videos": [
      {"filename": "test_video_1.mp4", "size": 10485760},
      {"filename": "test_video_2.mp4", "size": 15728640}
    ]
  }'

# Expected: JSON response with batch_id
```

#### **5.3 Monitor System Health**
```bash
# Check system health endpoint
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8055/system-health/metrics

# Should return JSON with CPU, memory, GPU metrics
```

### **PHASE 6: Production Readiness** 🚀

#### **6.1 Performance Benchmarks**
```bash
# Run comprehensive load test
cd tests/batch_processing/performance
python3 load_testing_suite.py

# This will run multiple load levels:
# - 3 concurrent batches (10 min)
# - 5 concurrent batches (15 min)  
# - 10 concurrent batches (20 min)

# Look for:
# ✅ Success rates >90%
# ✅ Response times <2000ms
# ✅ No resource exhaustion
```

#### **6.2 Stress Testing**
```bash
# Test system limits
cd tests/batch_processing/error_scenarios
python3 failure_recovery_test.py

# This tests all 9 error scenarios:
# Network timeouts, DB failures, resource exhaustion, etc.
# Look for >80% recovery success rate
```

### **PHASE 7: User Interface Testing** 🖥️

#### **7.1 Dashboard Access**
1. Open browser to `http://localhost:8055/admin`
2. Login to Directus with: `${LEGACY_ADMIN_EMAIL}` / `${LEGACY_ADMIN_PASSWORD}`
3. Look for "System Health Dashboard" interface
4. Verify real-time metrics are updating

#### **7.2 Video Upload Workflow Testing**
```bash
# Test complete video upload workflow
1. Navigate to Files in Directus admin
2. Upload a test video file
3. Note the File ID from the uploaded file
4. Run the processing script:
   python3 process_video_simple.py
5. Enter file details when prompted
6. Verify AI processing completes successfully
```

#### **7.3 Video Clips Viewer Testing**
```bash
# Test the clips viewing interface
1. Navigate to Videos collection in Directus
2. Find your processed video record
3. Look for generated clips data
4. Verify viral scores and timestamps are displayed
5. Test clip preview functionality (if available)
6. Test download/export features
```

#### **7.4 Custom Modules Verification**
```bash
# Check if custom modules are loading
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8055/extensions

# Expected: Should show video-clips-viewer in interfaces
# Look for: "video-clips-viewer" in the response
```

### **PHASE 7.5: End-to-End User Journey Testing** 🎯

#### **7.5.1 Complete Workflow Test**
```bash
# Test the complete user journey
echo "Testing complete video processing workflow..."

# Step 1: Upload video
echo "1. Upload video via Directus Files interface"
# Manual step - upload through admin interface

# Step 2: Process video  
echo "2. Process video with AI"
python3 process_video_simple.py FILE_ID "Test Video" "test.mp4" 25.0

# Step 3: View results
echo "3. View results in admin interface"
# Manual step - check Videos collection

# Step 4: Export clips
echo "4. Export clip information"
# Manual step - use clips viewer interface

# Success criteria:
# - Video uploads successfully
# - AI processing completes without errors
# - Viral scores are generated
# - Clips are viewable in interface
# - Export functionality works
```

#### **7.5.2 Non-Technical User Experience Test**
```bash
# Simulate non-technical user workflow
1. Give test user only the SOP document
2. Time how long complete workflow takes
3. Note any confusion points or errors
4. Verify they can successfully:
   - Upload a video
   - Trigger processing
   - View results
   - Export clip information

# Success criteria:
# - Complete workflow in <10 minutes
# - No technical errors encountered
# - Clear understanding of results
# - Successful clip export
```

### **PHASE 8: Integration with Real AI Systems** 🤖

#### **8.1 AI Systems Health Check**
```bash
# Check if AI systems are accessible
python3 -c "
# Test AI orchestration engine
import sys
sys.path.append('src/agents/ai_ml/orchestration')
from ai_orchestration_engine import AIOrchestrationEngine

engine = AIOrchestrationEngine()
print('✅ AI Orchestration Engine loaded')

# Test batch coordinator
from batch_coordinator import BatchCoordinator
coordinator = BatchCoordinator()
print('✅ Batch Coordinator loaded')
"
```

## 🚨 **TROUBLESHOOTING COMMON ISSUES**

### **Module Loading Issues**
```bash
# Custom modules not appearing in admin
1. Check if extensions are mounted correctly:
   docker exec auriel-directus ls -la /directus/extensions/
   
2. Restart Directus to reload extensions:
   docker restart auriel-directus
   
3. Check extension logs:
   docker-compose logs directus | grep -i extension
   
4. Verify module format is correct:
   # Modules should export with: export default { ... }
   # Not: import { defineModule } from '@directus/extensions-sdk'
```

### **Video Processing Issues**
```bash
# Script fails with authentication errors
1. Check if Directus is running:
   curl http://localhost:8055/server/health
   
2. Verify credentials in script:
   # Email: ${LEGACY_ADMIN_EMAIL}
   # Password: ${LEGACY_ADMIN_PASSWORD}
   
3. Check AI orchestration service:
   curl http://localhost:8001/health
   
4. Use correct Python command:
   # Linux/WSL: python3
   # Windows: python
```

### **Video Clips Not Showing**  
```bash
# Clips data exists but not visible in interface
1. Check if clips were created:
   curl -H "Authorization: Bearer TOKEN" \
     "http://localhost:8055/items/clips"
     
2. Verify clips viewer interface is installed:
   curl -H "Authorization: Bearer TOKEN" \
     "http://localhost:8055/extensions" | grep video-clips
     
3. Check collection display template:
   # Should use video-clips-viewer interface
```

### **Database Issues**
```bash
# Create test database
createdb auriel_ai_test
psql auriel_ai_test < directus/schema/phase2/04_batch_processing_migration.sql
```

### **Permission Issues**
```bash
# Fix file permissions
chmod +x scripts/*.py
chmod +x tests/batch_processing/**/*.py
```

### **Missing Dependencies**
```bash
# Install Python dependencies
pip install pytest asyncio aiohttp psycopg2-extras redis numpy matplotlib pandas
pip install GPUtil psutil Chart.js  # For monitoring
pip install requests  # For processing scripts
```

### **Docker Issues**
```bash
# Restart services
docker-compose down
docker-compose up -d postgres redis directus

# Check service health
docker-compose ps
curl http://localhost:8055/server/health
curl http://localhost:8001/health
```

## 📊 **EXPECTED TEST RESULTS**

### **Success Criteria:**
- ✅ **Basic Tests**: 100% pass rate
- ✅ **Integration Tests**: >95% success rate  
- ✅ **Load Tests**: Handle 5+ concurrent batches
- ✅ **Error Recovery**: >80% recovery success
- ✅ **Response Times**: <2000ms average
- ✅ **Resource Usage**: <90% CPU/Memory peak
- ✅ **UI Responsiveness**: <500ms dashboard load

### **Performance Targets:**
- **Throughput**: 5+ batches per minute
- **Concurrent Videos**: 3-10 videos simultaneously
- **AI Systems**: All 52 systems processing correctly
- **Error Rate**: <5% failed batches
- **Recovery Time**: <120 seconds average

## 📝 **TESTING CHECKLIST**

- [ ] Phase 1: Basic validation completed
- [ ] Phase 2: Components working individually  
- [ ] Phase 3: Integration tests passing
- [ ] Phase 4: Load tests successful
- [ ] Phase 5: End-to-end workflow validated
- [ ] Phase 6: Production benchmarks met
- [ ] Phase 7: UI functioning correctly
- [ ] Phase 8: AI systems integrated

## 🎯 **NEXT STEPS AFTER TESTING**

1. **Fix any issues found during testing**
2. **Optimize performance bottlenecks**
3. **Configure production environment**
4. **Set up monitoring and alerting**
5. **Deploy to staging environment**
6. **Conduct user acceptance testing**
7. **Deploy to production**

---

**💡 TIP**: Start with Phase 1-3 for basic validation, then progress through phases as each succeeds. Don't skip the basic tests - they'll save you hours of debugging later!
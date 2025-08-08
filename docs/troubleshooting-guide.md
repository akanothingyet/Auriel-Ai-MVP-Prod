# Auriel AI MVP Troubleshooting Guide

## Overview

This comprehensive troubleshooting guide covers common issues, error messages, diagnostic procedures, and solutions for the Auriel AI MVP platform. Use this guide to quickly identify and resolve problems across all system components.

## Table of Contents

1. [Quick Diagnostic Checklist](#quick-diagnostic-checklist)
2. [Installation & Setup Issues](#installation--setup-issues)
3. [Authentication & API Problems](#authentication--api-problems)
4. [Video Upload & Processing Issues](#video-upload--processing-issues)
5. [Performance & Scaling Problems](#performance--scaling-problems)
6. [Database & Storage Issues](#database--storage-issues)
7. [Real-time Features Problems](#real-time-features-problems)
8. [ML Model & AI Issues](#ml-model--ai-issues)
9. [Integration & Webhook Problems](#integration--webhook-problems)
10. [Environment-Specific Issues](#environment-specific-issues)
11. [Error Code Reference](#error-code-reference)
12. [Log Analysis & Monitoring](#log-analysis--monitoring)
13. [Contact Support](#contact-support)

---

## Quick Diagnostic Checklist

Before diving into specific issues, run through this quick checklist:

### System Health Check
```bash
# Check all services status
curl -f http://localhost:8000/health || echo "API server down"
curl -f http://localhost:54321/health || echo "Supabase down"  
curl -f http://localhost:8055/server/health || echo "Directus down"
docker ps | grep -E "(redis|postgres)" || echo "Database services down"

# Check disk space
df -h | grep -E "(/$|/var)" | awk '$5 > 80 {print "Low disk space: " $0}'

# Check memory usage
free -m | awk 'NR==2{printf "Memory: %s/%sMB (%.2f%%)\n", $3, $2, $3*100/$2}'

# Check API connectivity
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/health
```

### Environment Variables Check
```bash
# Verify required environment variables
required_vars=(
  "AURIEL_AI_API_KEY"
  "DATABASE_URL" 
  "SUPABASE_URL"
  "SUPABASE_ANON_KEY"
  "DIRECTUS_URL"
  "REDIS_URL"
)

for var in "${required_vars[@]}"; do
  if [ -z "${!var}" ]; then
    echo "❌ Missing: $var"
  else
    echo "✅ Set: $var"
  fi
done
```

### Network Connectivity Test
```bash
# Test external connectivity
curl -Is https://api.openai.com/v1/models | head -1
curl -Is https://huggingface.co | head -1

# Test internal services
nc -zv localhost 5432 # PostgreSQL
nc -zv localhost 6379 # Redis
nc -zv localhost 8000 # API Server
```

---

## Installation & Setup Issues

### Issue: Docker Services Not Starting

**Symptoms**:
- `docker-compose up` fails
- Services exit immediately
- Port binding errors

**Diagnosis**:
```bash
# Check Docker daemon
docker info

# Check docker-compose logs
docker-compose logs -f

# Check port conflicts
netstat -tulpn | grep -E ":5432|:6379|:8000|:8055"

# Verify docker-compose file
docker-compose config
```

**Solutions**:

1. **Port Conflicts**:
```bash
# Kill processes using required ports
sudo lsof -ti:5432 | xargs kill -9
sudo lsof -ti:6379 | xargs kill -9

# Or change ports in docker-compose.yml
ports:
  - "5433:5432"  # Use 5433 instead of 5432
```

2. **Permission Issues**:
```bash
# Fix Docker permissions
sudo usermod -aG docker $USER
newgrp docker

# Fix file permissions
sudo chown -R $USER:$USER ./data
chmod 755 ./data
```

3. **Resource Limits**:
```bash
# Increase Docker resources
# Docker Desktop: Settings > Resources > Advanced
# Linux: Edit /etc/docker/daemon.json
{
  "default-ulimits": {
    "memlock": {"hard": -1, "soft": -1}
  }
}
```

### Issue: Python Dependencies Installation Failed

**Symptoms**:
- `pip install` errors
- Module import errors
- Version conflicts

**Diagnosis**:
```bash
# Check Python version
python --version  # Should be 3.8+

# Check pip version
pip --version

# Check virtual environment
which python
echo $VIRTUAL_ENV

# Test problematic packages
pip install torch --dry-run
```

**Solutions**:

1. **Virtual Environment Setup**:
```bash
# Create clean virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows

# Upgrade pip
pip install --upgrade pip setuptools wheel
```

2. **Dependency Conflicts**:
```bash
# Install with specific versions
pip install -r requirements-lock.txt

# Or use conda for complex dependencies
conda create -n auriel-ai python=3.9
conda activate auriel-ai
conda install pytorch torchvision -c pytorch
pip install -r requirements.txt
```

3. **System Dependencies**:
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y \
  build-essential \
  libpq-dev \
  libffi-dev \
  libssl-dev \
  python3-dev

# macOS
brew install postgresql libffi openssl
export LDFLAGS="-L$(brew --prefix openssl)/lib"
export CPPFLAGS="-I$(brew --prefix openssl)/include"
```

---

## Authentication & API Problems

### Issue: API Authentication Failed

**Error Messages**:
- `401 Unauthorized`
- `Invalid API key`
- `Token expired`

**Diagnosis**:
```python
import requests

# Test API key
response = requests.get(
    "http://localhost:8000/api/v1/auth/verify",
    headers={"X-API-Key": "your-api-key"}
)
print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")

# Test JWT token
import jwt
token = "your-jwt-token"
try:
    decoded = jwt.decode(token, options={"verify_signature": False})
    print(f"Token payload: {decoded}")
    print(f"Expires: {decoded.get('exp')}")
except Exception as e:
    print(f"Token decode error: {e}")
```

**Solutions**:

1. **API Key Issues**:
```bash
# Generate new API key
curl -X POST http://localhost:8000/api/v1/auth/api-keys \
  -H "Authorization: Bearer admin-token" \
  -d '{"name": "test-key", "permissions": ["video:read", "video:upload"]}'

# Verify API key format
echo "Key length: ${#AURIEL_AI_API_KEY}"
echo "Key prefix: ${AURIEL_AI_API_KEY:0:8}"
```

2. **JWT Token Issues**:
```javascript
// Refresh expired token
const refreshToken = async () => {
  const response = await fetch('/api/v1/auth/refresh', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${refreshToken}`
    }
  });
  
  const { access_token } = await response.json();
  localStorage.setItem('auth_token', access_token);
};
```

3. **Environment Configuration**:
```bash
# Check authentication configuration
grep -E "(AUTH|JWT|API_KEY)" .env

# Verify Supabase configuration
curl "${SUPABASE_URL}/auth/v1/settings" \
  -H "apikey: ${SUPABASE_ANON_KEY}"
```

### Issue: Rate Limiting Triggered

**Error Messages**:
- `429 Too Many Requests`
- `Rate limit exceeded`

**Diagnosis**:
```python
import time
import requests

def test_rate_limits():
    for i in range(20):
        response = requests.get(
            "http://localhost:8000/api/v1/videos",
            headers={"Authorization": "Bearer token"}
        )
        print(f"Request {i+1}: {response.status_code}")
        
        if response.status_code == 429:
            retry_after = response.headers.get('Retry-After')
            print(f"Rate limited. Retry after: {retry_after} seconds")
            break
            
        time.sleep(0.1)
```

**Solutions**:

1. **Implement Exponential Backoff**:
```python
import time
import random

def make_request_with_backoff(func, max_retries=5):
    for attempt in range(max_retries):
        try:
            return func()
        except RateLimitError as e:
            if attempt == max_retries - 1:
                raise
            
            wait_time = (2 ** attempt) + random.uniform(0, 1)
            print(f"Rate limited. Waiting {wait_time:.2f} seconds...")
            time.sleep(wait_time)
```

2. **Configure Rate Limits**:
```yaml
# config/rate_limits.yaml
rate_limits:
  default: 100/minute
  upload: 10/minute
  batch: 5/minute
  
user_tiers:
  free: 
    default: 20/minute
    upload: 2/minute
  pro:
    default: 500/minute
    upload: 50/minute
```

---

## Video Upload & Processing Issues

### Issue: Video Upload Fails

**Error Messages**:
- `File too large`
- `Unsupported format`
- `Upload timeout`

**Diagnosis**:
```python
import os
from pathlib import Path

def diagnose_video_file(file_path):
    file_path = Path(file_path)
    
    # Check file exists
    if not file_path.exists():
        return f"File not found: {file_path}"
    
    # Check file size
    size_mb = file_path.stat().st_size / (1024 * 1024)
    print(f"File size: {size_mb:.2f} MB")
    
    # Check file extension
    ext = file_path.suffix.lower()
    supported_formats = ['.mp4', '.mov', '.avi', '.mkv', '.webm']
    if ext not in supported_formats:
        return f"Unsupported format: {ext}"
    
    # Check file integrity
    try:
        import cv2
        cap = cv2.VideoCapture(str(file_path))
        if not cap.isOpened():
            return "File appears corrupted"
        
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        duration = frame_count / fps if fps > 0 else 0
        
        print(f"Video info: {frame_count} frames, {fps:.2f} FPS, {duration:.2f}s")
        cap.release()
        
    except ImportError:
        print("OpenCV not available for detailed analysis")
    
    return "File appears valid"

# Usage
print(diagnose_video_file("path/to/video.mp4"))
```

**Solutions**:

1. **File Size Issues**:
```bash
# Compress video before upload
ffmpeg -i input.mp4 -c:v libx264 -crf 23 -c:a aac -b:a 128k compressed.mp4

# Or increase upload limits
# In nginx.conf:
client_max_body_size 10G;

# In API configuration:
MAX_UPLOAD_SIZE = 10 * 1024 * 1024 * 1024  # 10GB
```

2. **Format Conversion**:
```bash
# Convert to supported format
ffmpeg -i input.mov -c:v libx264 -c:a aac output.mp4

# Batch conversion
for file in *.mov; do
  ffmpeg -i "$file" -c:v libx264 -c:a aac "${file%.*}.mp4"
done
```

3. **Upload Timeout Issues**:
```python
# Implement chunked upload
def upload_large_video(client, file_path, chunk_size=10*1024*1024):
    file_size = os.path.getsize(file_path)
    chunks = (file_size + chunk_size - 1) // chunk_size
    
    # Initialize upload
    upload_session = client.videos.init_chunked_upload(
        filename=os.path.basename(file_path),
        total_size=file_size,
        chunks=chunks
    )
    
    # Upload chunks
    with open(file_path, 'rb') as f:
        for i in range(chunks):
            chunk_data = f.read(chunk_size)
            client.videos.upload_chunk(
                session_id=upload_session.id,
                chunk_index=i,
                data=chunk_data
            )
            print(f"Uploaded chunk {i+1}/{chunks}")
    
    # Finalize upload
    return client.videos.finalize_upload(upload_session.id)
```

### Issue: Video Processing Stuck

**Symptoms**:
- Processing job stays in "processing" state
- No progress updates
- Processing takes too long

**Diagnosis**:
```bash
# Check processing queue
curl http://localhost:8000/api/v1/processing/queue/status

# Check specific job
curl http://localhost:8000/api/v1/processing/jobs/{job_id}/details

# Check system resources
top -p $(pgrep -d',' python)
nvidia-smi  # If using GPU

# Check logs
docker logs auriel-ai-api | grep "job_id"
tail -f logs/processing.log | grep "ERROR\|WARN"
```

**Solutions**:

1. **Restart Stuck Jobs**:
```python
# Cancel and restart job
client.processing.cancel_job(job_id)
new_job = client.videos.reprocess(video_id, processing_options)
```

2. **Resource Issues**:
```bash
# Check disk space
df -h /tmp /var/lib/docker

# Clear processing cache
rm -rf /tmp/auriel-ai-*
docker system prune -f

# Scale processing workers
docker-compose up --scale worker=4
```

3. **Memory Issues**:
```yaml
# docker-compose.yml
services:
  worker:
    deploy:
      resources:
        limits:
          memory: 8G
        reservations:
          memory: 4G
```

---

## Performance & Scaling Problems

### Issue: Slow API Response Times

**Symptoms**:
- API calls take >5 seconds
- Timeouts on video analysis
- Dashboard loads slowly

**Diagnosis**:
```python
import time
import requests

def benchmark_api_endpoints():
    endpoints = [
        '/api/v1/videos',
        '/api/v1/analytics/summary',
        '/api/v1/patterns',
        '/api/v1/models'
    ]
    
    for endpoint in endpoints:
        start_time = time.time()
        response = requests.get(f"http://localhost:8000{endpoint}")
        end_time = time.time()
        
        print(f"{endpoint}: {end_time - start_time:.2f}s ({response.status_code})")

benchmark_api_endpoints()
```

**Solutions**:

1. **Database Optimization**:
```sql
-- Check slow queries
SELECT query, mean_time, calls 
FROM pg_stat_statements 
ORDER BY mean_time DESC 
LIMIT 10;

-- Add missing indexes
CREATE INDEX CONCURRENTLY idx_videos_upload_date ON videos(upload_date);
CREATE INDEX CONCURRENTLY idx_analytics_video_timestamp ON analytics_events(video_id, timestamp);

-- Update table statistics
ANALYZE videos;
ANALYZE analytics_events;
```

2. **Caching Implementation**:
```python
from redis import Redis
import json

redis_client = Redis(host='localhost', port=6379, db=0)

def cached_video_analysis(video_id, ttl=300):
    cache_key = f"analysis:{video_id}"
    
    # Try cache first
    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)
    
    # Compute and cache
    analysis = compute_video_analysis(video_id)
    redis_client.setex(cache_key, ttl, json.dumps(analysis))
    
    return analysis
```

3. **Connection Pooling**:
```python
# Database connection pooling
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True,
    pool_recycle=3600
)
```

### Issue: Memory Leaks

**Symptoms**:
- Memory usage continuously grows
- Out of memory errors
- Container restarts

**Diagnosis**:
```bash
# Monitor memory usage
watch -n 5 'free -m && docker stats --no-stream'

# Check for memory leaks in Python
pip install memory-profiler
python -m memory_profiler your_script.py

# Analyze heap usage
python -c "
import gc
import psutil
process = psutil.Process()
print(f'Memory: {process.memory_info().rss / 1024 / 1024:.2f} MB')
print(f'Objects: {len(gc.get_objects())}')
"
```

**Solutions**:

1. **Memory Management**:
```python
import gc
import torch

def process_video_with_cleanup(video_path):
    try:
        # Process video
        result = analyze_video(video_path)
        
        # Explicit cleanup
        torch.cuda.empty_cache()  # Clear GPU memory
        gc.collect()              # Force garbage collection
        
        return result
    finally:
        # Ensure cleanup happens
        if 'large_tensor' in locals():
            del large_tensor
        gc.collect()
```

2. **Resource Limits**:
```yaml
# docker-compose.yml
services:
  api:
    deploy:
      resources:
        limits:
          memory: 4G
          cpus: '2.0'
        reservations:
          memory: 2G
          cpus: '1.0'
```

---

## Database & Storage Issues

### Issue: Database Connection Errors

**Error Messages**:
- `connection refused`
- `too many connections`
- `database does not exist`

**Diagnosis**:
```bash
# Test PostgreSQL connection
psql -h localhost -p 5432 -U postgres -d auriel_ai_mvp -c "SELECT version();"

# Check connection count
psql -h localhost -p 5432 -U postgres -d auriel_ai_mvp -c "
SELECT count(*) as connection_count 
FROM pg_stat_activity 
WHERE state = 'active';"

# Check database exists
psql -h localhost -p 5432 -U postgres -l | grep auriel
```

**Solutions**:

1. **Connection Pool Configuration**:
```python
# SQLAlchemy configuration
DATABASE_CONFIG = {
    'pool_size': 10,
    'max_overflow': 20,
    'pool_timeout': 30,
    'pool_pre_ping': True,
    'pool_recycle': 3600
}

engine = create_engine(DATABASE_URL, **DATABASE_CONFIG)
```

2. **PostgreSQL Configuration**:
```bash
# Edit postgresql.conf
max_connections = 200
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 4MB

# Edit pg_hba.conf for authentication
host auriel_ai_mvp auriel_user 0.0.0.0/0 md5

# Restart PostgreSQL
sudo systemctl restart postgresql
```

3. **Connection Cleanup**:
```python
def cleanup_idle_connections():
    # Kill idle connections
    query = """
    SELECT pg_terminate_backend(pid)
    FROM pg_stat_activity 
    WHERE state = 'idle' 
    AND state_change < now() - interval '5 minutes'
    AND pid <> pg_backend_pid()
    """
    
    with engine.connect() as conn:
        conn.execute(query)
```

### Issue: Redis Connection Problems

**Error Messages**:
- `Redis connection failed`
- `READONLY You can't write against a read only replica`

**Diagnosis**:
```bash
# Test Redis connection
redis-cli ping

# Check Redis info
redis-cli info replication

# Test Redis cluster
redis-cli cluster info
```

**Solutions**:

1. **Redis Configuration**:
```bash
# redis.conf
bind 0.0.0.0
port 6379
maxmemory 2gb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
```

2. **Redis Sentinel Setup**:
```python
from redis.sentinel import Sentinel

sentinel = Sentinel([
    ('localhost', 26379),
    ('localhost', 26380),
    ('localhost', 26381)
])

# Get master connection
master = sentinel.master_for('mymaster', socket_timeout=0.1)

# Get slave connection for reads
slave = sentinel.slave_for('mymaster', socket_timeout=0.1)
```

---

## Real-time Features Problems

### Issue: WebSocket Connection Drops

**Symptoms**:
- Frequent disconnections
- Messages not received
- Connection timeouts

**Diagnosis**:
```javascript
// WebSocket diagnostics
const ws = new WebSocket('ws://localhost:8000/ws');

ws.onopen = () => console.log('Connected');
ws.onclose = (event) => console.log('Disconnected:', event.code, event.reason);
ws.onerror = (error) => console.error('WebSocket error:', error);

// Test connection stability
let messageCount = 0;
setInterval(() => {
  if (ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({type: 'ping', id: messageCount++}));
  }
}, 30000);
```

**Solutions**:

1. **Connection Management**:
```javascript
class ReconnectingWebSocket {
  constructor(url) {
    this.url = url;
    this.reconnectInterval = 1000;
    this.maxReconnectInterval = 30000;
    this.reconnectDecay = 1.5;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 50;
    
    this.connect();
  }
  
  connect() {
    this.ws = new WebSocket(this.url);
    
    this.ws.onopen = () => {
      console.log('WebSocket connected');
      this.reconnectAttempts = 0;
      this.reconnectInterval = 1000;
    };
    
    this.ws.onclose = () => {
      console.log('WebSocket disconnected');
      this.reconnect();
    };
    
    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
  }
  
  reconnect() {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++;
      
      setTimeout(() => {
        console.log(`Reconnecting... (${this.reconnectAttempts})`);
        this.connect();
      }, this.reconnectInterval);
      
      this.reconnectInterval *= this.reconnectDecay;
      this.reconnectInterval = Math.min(this.reconnectInterval, this.maxReconnectInterval);
    }
  }
}
```

2. **Server Configuration**:
```python
# WebSocket server configuration
WEBSOCKET_CONFIG = {
    'ping_interval': 20,
    'ping_timeout': 10,
    'close_timeout': 10,
    'max_size': 1024 * 1024,
    'max_queue': 32
}

# Heartbeat implementation
async def heartbeat_handler(websocket):
    try:
        async for message in websocket:
            if message == 'ping':
                await websocket.send('pong')
    except websockets.exceptions.ConnectionClosed:
        pass
```

---

## ML Model & AI Issues

### Issue: Model Loading Failures

**Error Messages**:
- `Model not found`
- `CUDA out of memory`
- `Model architecture mismatch`

**Diagnosis**:
```python
import torch
import psutil

def diagnose_model_loading():
    # Check GPU availability
    print(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU count: {torch.cuda.device_count()}")
        print(f"Current device: {torch.cuda.current_device()}")
        
        for i in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(i)
            print(f"GPU {i}: {props.name}, Memory: {props.total_memory / 1e9:.1f}GB")
    
    # Check system memory
    memory = psutil.virtual_memory()
    print(f"System memory: {memory.total / 1e9:.1f}GB available, {memory.available / 1e9:.1f}GB free")
    
    # Check model files
    import os
    model_dir = "./models"
    if os.path.exists(model_dir):
        for file in os.listdir(model_dir):
            size = os.path.getsize(os.path.join(model_dir, file)) / 1e6
            print(f"Model file: {file}, Size: {size:.1f}MB")
    
diagnose_model_loading()
```

**Solutions**:

1. **Memory Management**:
```python
# Load model with memory optimization
def load_model_optimized(model_path):
    # Clear GPU cache
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    
    # Load model on CPU first if GPU memory is limited
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    
    if device == 'cuda':
        # Check available GPU memory
        total_memory = torch.cuda.get_device_properties(0).total_memory
        reserved_memory = torch.cuda.memory_reserved(0)
        available_memory = total_memory - reserved_memory
        
        if available_memory < 2e9:  # Less than 2GB
            print("Low GPU memory, loading on CPU")
            device = 'cpu'
    
    model = torch.load(model_path, map_location=device)
    
    if device == 'cuda':
        model = model.cuda()
    
    return model
```

2. **Model Caching**:
```python
from functools import lru_cache

@lru_cache(maxsize=3)
def get_cached_model(model_name):
    model_path = f"./models/{model_name}.pth"
    return load_model_optimized(model_path)

# Use smaller batch sizes for inference
def batch_inference(model, inputs, batch_size=8):
    results = []
    
    for i in range(0, len(inputs), batch_size):
        batch = inputs[i:i+batch_size]
        with torch.no_grad():
            batch_results = model(batch)
        results.extend(batch_results)
        
        # Clear cache between batches
        torch.cuda.empty_cache()
    
    return results
```

### Issue: Poor Model Performance

**Symptoms**:
- Low accuracy scores
- Inconsistent predictions
- High false positive rates

**Diagnosis**:
```python
def evaluate_model_performance(model, test_data):
    from sklearn.metrics import accuracy_score, precision_recall_fscore_support
    
    predictions = []
    true_labels = []
    
    for batch in test_data:
        with torch.no_grad():
            outputs = model(batch['input'])
            preds = torch.argmax(outputs, dim=1)
            
        predictions.extend(preds.cpu().numpy())
        true_labels.extend(batch['labels'].numpy())
    
    accuracy = accuracy_score(true_labels, predictions)
    precision, recall, f1, _ = precision_recall_fscore_support(
        true_labels, predictions, average='weighted'
    )
    
    print(f"Accuracy: {accuracy:.3f}")
    print(f"Precision: {precision:.3f}")
    print(f"Recall: {recall:.3f}")
    print(f"F1-score: {f1:.3f}")
    
    return {
        'accuracy': accuracy,
        'precision': precision, 
        'recall': recall,
        'f1': f1
    }
```

**Solutions**:

1. **Model Retraining**:
```python
def retrain_model_with_new_data(model, new_training_data):
    # Fine-tune existing model
    optimizer = torch.optim.Adam(model.parameters(), lr=0.0001)
    criterion = torch.nn.CrossEntropyLoss()
    
    model.train()
    for epoch in range(10):
        total_loss = 0
        
        for batch in new_training_data:
            optimizer.zero_grad()
            
            outputs = model(batch['input'])
            loss = criterion(outputs, batch['labels'])
            
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
        
        print(f"Epoch {epoch+1}, Loss: {total_loss/len(new_training_data):.4f}")
    
    # Save updated model
    torch.save(model.state_dict(), 'models/updated_model.pth')
```

2. **Ensemble Methods**:
```python
class ModelEnsemble:
    def __init__(self, models):
        self.models = models
    
    def predict(self, input_data):
        predictions = []
        
        for model in self.models:
            with torch.no_grad():
                pred = model(input_data)
            predictions.append(pred)
        
        # Average predictions
        ensemble_pred = torch.mean(torch.stack(predictions), dim=0)
        return ensemble_pred
    
    def predict_with_confidence(self, input_data):
        predictions = []
        
        for model in self.models:
            with torch.no_grad():
                pred = torch.softmax(model(input_data), dim=1)
            predictions.append(pred)
        
        # Calculate mean and std
        stacked_preds = torch.stack(predictions)
        mean_pred = torch.mean(stacked_preds, dim=0)
        confidence = 1 - torch.std(stacked_preds, dim=0).mean(dim=1)
        
        return mean_pred, confidence
```

---

## Integration & Webhook Problems

### Issue: Webhook Delivery Failures

**Error Messages**:
- `Webhook delivery failed`
- `Connection timeout`
- `Invalid signature`

**Diagnosis**:
```python
import hmac
import hashlib
import requests

def test_webhook_endpoint(webhook_url, secret):
    # Test payload
    payload = {
        'event_type': 'processing.completed',
        'video_id': 'test-uuid',
        'timestamp': '2024-01-24T10:00:00Z'
    }
    
    # Generate signature
    payload_bytes = json.dumps(payload).encode()
    signature = hmac.new(
        secret.encode(),
        payload_bytes,
        hashlib.sha256
    ).hexdigest()
    
    headers = {
        'Content-Type': 'application/json',
        'X-Auriel-Signature': f'sha256={signature}'
    }
    
    try:
        response = requests.post(
            webhook_url,
            json=payload,
            headers=headers,
            timeout=30
        )
        
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        
        return response.status_code == 200
        
    except requests.exceptions.Timeout:
        print("Webhook timeout")
        return False
    except requests.exceptions.ConnectionError:
        print("Connection error")
        return False

# Test webhook
is_working = test_webhook_endpoint('https://your-app.com/webhook', 'your-secret')
```

**Solutions**:

1. **Webhook Retry Logic**:
```python
import asyncio
import aiohttp

class WebhookDelivery:
    def __init__(self):
        self.max_retries = 5
        self.retry_delays = [1, 2, 4, 8, 16]  # Exponential backoff
    
    async def deliver_webhook(self, url, payload, headers):
        for attempt in range(self.max_retries):
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        url, 
                        json=payload, 
                        headers=headers,
                        timeout=aiohttp.ClientTimeout(total=30)
                    ) as response:
                        
                        if response.status == 200:
                            return True
                        
                        print(f"Webhook failed with status {response.status}")
                        
            except asyncio.TimeoutError:
                print(f"Webhook timeout (attempt {attempt + 1})")
            except aiohttp.ClientError as e:
                print(f"Webhook error: {e} (attempt {attempt + 1})")
            
            if attempt < len(self.retry_delays):
                await asyncio.sleep(self.retry_delays[attempt])
        
        return False
```

2. **Webhook Verification**:
```python
def verify_webhook_signature(payload, signature, secret):
    if not signature:
        return False
    
    # Extract signature from header
    if signature.startswith('sha256='):
        signature = signature[7:]
    
    # Calculate expected signature
    expected_signature = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    # Constant-time comparison
    return hmac.compare_digest(signature, expected_signature)

# Usage in webhook handler
@app.route('/webhook', methods=['POST'])
def handle_webhook():
    payload = request.get_data()
    signature = request.headers.get('X-Auriel-Signature')
    
    if not verify_webhook_signature(payload, signature, WEBHOOK_SECRET):
        return jsonify({'error': 'Invalid signature'}), 401
    
    # Process webhook
    data = request.json
    process_webhook_event(data)
    
    return jsonify({'status': 'success'})
```

---

## Environment-Specific Issues

### Development Environment

**Common Issues**:
- Hot reload not working
- Environment variables not loading
- Docker volume mounting issues

**Solutions**:
```bash
# Hot reload for Python
pip install watchdog
export FLASK_ENV=development
export FLASK_DEBUG=1

# Environment variables
source .env.development
export $(cat .env.development | xargs)

# Docker volume issues
docker-compose down -v  # Remove volumes
docker-compose up --build
```

### Production Environment

**Common Issues**:
- SSL certificate problems
- Load balancer configuration
- Database connection pooling

**Solutions**:
```bash
# SSL certificate renewal
certbot renew --nginx

# Nginx load balancing
upstream auriel_api {
    server api1:8000 weight=3;
    server api2:8000 weight=2;
    server api3:8000 backup;
}

# Database connection pooling
export DB_POOL_SIZE=20
export DB_MAX_OVERFLOW=30
```

### Docker Environment

**Common Issues**:
- Container memory limits
- Network connectivity
- Volume permissions

**Solutions**:
```yaml
# docker-compose.yml
version: '3.8'
services:
  api:
    deploy:
      resources:
        limits:
          memory: 4G
        reservations:
          memory: 2G
    networks:
      - auriel-network
    volumes:
      - ./data:/app/data:Z  # SELinux compatibility

networks:
  auriel-network:
    driver: bridge
```

---

## Error Code Reference

### HTTP Status Codes

| Code | Meaning | Common Causes | Solution |
|------|---------|---------------|----------|
| 400 | Bad Request | Invalid JSON, missing parameters | Validate request format |
| 401 | Unauthorized | Invalid API key, expired token | Check authentication |
| 403 | Forbidden | Insufficient permissions | Verify user roles |
| 404 | Not Found | Invalid endpoint, missing resource | Check URL and resource ID |
| 429 | Rate Limited | Too many requests | Implement backoff |
| 500 | Internal Error | Server bug, database error | Check logs |
| 502 | Bad Gateway | Service unavailable | Check service health |
| 503 | Service Unavailable | Maintenance mode | Wait for service |
| 504 | Gateway Timeout | Processing timeout | Check long-running operations |

### Application Error Codes

| Code | Description | Troubleshooting |
|------|-------------|----------------|
| `AUTH_001` | Invalid API key format | Regenerate API key |
| `AUTH_002` | Token expired | Refresh authentication token |
| `UPLOAD_001` | File too large | Compress or split file |
| `UPLOAD_002` | Unsupported format | Convert to supported format |
| `PROC_001` | Processing queue full | Retry later or increase capacity |
| `PROC_002` | Insufficient resources | Check system resources |
| `ML_001` | Model not loaded | Restart ML service |
| `ML_002` | GPU memory error | Reduce batch size |
| `DB_001` | Connection timeout | Check database connectivity |
| `DB_002` | Query timeout | Optimize slow queries |

---

## Log Analysis & Monitoring

### Log Locations
```bash
# Application logs
tail -f logs/auriel-ai.log
tail -f logs/processing.log
tail -f logs/ml-inference.log

# Docker logs  
docker logs auriel-ai-api
docker logs auriel-ai-worker

# System logs
journalctl -u auriel-ai -f
```

### Log Analysis Commands
```bash
# Find errors in last hour
grep -i error logs/auriel-ai.log | grep "$(date '+%Y-%m-%d %H')"

# Count error types
grep -i error logs/auriel-ai.log | cut -d' ' -f4- | sort | uniq -c | sort -nr

# Monitor real-time errors
tail -f logs/auriel-ai.log | grep --color=always -i error

# Extract processing statistics
grep "Processing completed" logs/processing.log | \
  sed 's/.*duration: \([0-9.]*\)ms.*/\1/' | \
  awk '{sum+=$1; count++} END {print "Avg: " sum/count "ms"}'
```

### Monitoring Dashboards

**Grafana Queries**:
```promql
# API response time
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Error rate
rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])

# Processing queue size
auriel_processing_queue_size

# Memory usage
process_resident_memory_bytes / 1024 / 1024
```

---

## Contact Support

### Before Contacting Support

1. **Gather Information**:
   - Error messages and stack traces
   - System configuration and environment
   - Steps to reproduce the issue
   - Relevant log files

2. **Run Diagnostics**:
   ```bash
   # Generate diagnostic report
   ./scripts/generate-diagnostic-report.sh
   
   # System information
   uname -a
   docker version
   docker-compose version
   python --version
   
   # Service status
   systemctl status auriel-ai
   docker ps -a
   ```

3. **Check Known Issues**:
   - Review this troubleshooting guide
   - Check GitHub issues
   - Search community forums

### Support Channels

- **GitHub Issues**: [github.com/auriel-ai/issues](https://github.com/auriel-ai/issues)
- **Discord Community**: [discord.gg/auriel-ai](https://discord.gg/auriel-ai)
- **Email Support**: support@auriel-ai.com
- **Documentation**: [docs.auriel-ai.com](https://docs.auriel-ai.com)

### Emergency Contacts

For production outages or critical issues:
- **Phone**: +1-555-AURIEL-1
- **Emergency Email**: emergency@auriel-ai.com
- **Status Page**: [status.auriel-ai.com](https://status.auriel-ai.com)

---

*This troubleshooting guide is regularly updated based on user feedback and common issues. Last updated: January 2024*
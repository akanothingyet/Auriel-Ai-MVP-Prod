# Auriel AI MVP Integration Tutorials

## Overview

This guide provides step-by-step tutorials for integrating with the Auriel AI MVP platform, covering common use cases, SDKs, and best practices for developers.

## Table of Contents

1. [Quick Start Guide](#quick-start-guide)
2. [Authentication & Setup](#authentication--setup)
3. [Video Upload & Processing](#video-upload--processing)
4. [Real-time Integration](#real-time-integration)
5. [Batch Processing](#batch-processing)
6. [Platform Integrations](#platform-integrations)
7. [Custom AI Models](#custom-ai-models)
8. [Webhook Integration](#webhook-integration)
9. [Frontend Integration](#frontend-integration)
10. [Mobile App Integration](#mobile-app-integration)

---

## Quick Start Guide

### Prerequisites
- Node.js 16+ or Python 3.8+
- Valid Auriel AI API key
- Video files for testing

### 1. Installation

**Python**:
```bash
pip install auriel-ai-sdk
```

**Node.js**:
```bash
npm install @auriel-ai/sdk
```

### 2. Basic Setup

**Python**:
```python
from auriel_ai import AurielClient

# Initialize client
client = AurielClient(
    api_key="your-api-key",
    base_url="https://api.auriel-ai.com/v1"
)

# Test connection
user_info = client.auth.get_user_info()
print(f"Connected as: {user_info.username}")
```

**JavaScript**:
```javascript
import { AurielAI } from '@auriel-ai/sdk';

// Initialize client
const client = new AurielAI({
  apiKey: 'your-api-key',
  baseUrl: 'https://api.auriel-ai.com/v1'
});

// Test connection
const userInfo = await client.auth.getUserInfo();
console.log(`Connected as: ${userInfo.username}`);
```

### 3. Upload Your First Video

**Python**:
```python
# Upload and process video
result = client.videos.upload(
    file_path="path/to/video.mp4",
    title="My First Video",
    description="Testing Auriel AI integration",
    processing_options={
        "analyze_engagement": True,
        "detect_faces": True,
        "generate_clips": True,
        "target_platform": "youtube"
    }
)

print(f"Video uploaded! Job ID: {result.job_id}")
print(f"Video ID: {result.video_id}")
```

**JavaScript**:
```javascript
// Upload video (browser)
const fileInput = document.getElementById('video-upload');
const file = fileInput.files[0];

const result = await client.videos.upload({
  file: file,
  title: 'My First Video',
  description: 'Testing Auriel AI integration',
  processingOptions: {
    analyzeEngagement: true,
    detectFaces: true,
    generateClips: true,
    targetPlatform: 'youtube'
  }
});

console.log(`Video uploaded! Job ID: ${result.jobId}`);
```

---

## Authentication & Setup

### API Key Authentication

**Getting Your API Key**:
1. Sign up at [Auriel AI Dashboard](https://dashboard.auriel-ai.com)
2. Navigate to Settings > API Keys
3. Generate a new API key with appropriate permissions

**Environment Setup**:
```bash
# .env file
AURIEL_AI_API_KEY=your-api-key-here
AURIEL_AI_BASE_URL=https://api.auriel-ai.com/v1
```

### JWT Token Authentication

For web applications, use JWT tokens for user-specific operations:

```javascript
// Exchange API key for JWT token
const authResponse = await fetch('/api/v1/auth/token', {
  method: 'POST',
  headers: {
    'X-API-Key': process.env.AURIEL_AI_API_KEY,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    user_id: 'user-uuid',
    permissions: ['video:read', 'video:upload', 'analytics:read']
  })
});

const { token } = await authResponse.json();

// Use JWT token for subsequent requests
const client = new AurielAI({
  jwtToken: token,
  baseUrl: process.env.AURIEL_AI_BASE_URL
});
```

### Rate Limiting & Quotas

Implement proper rate limiting handling:

```python
from auriel_ai.exceptions import RateLimitError
import time

def upload_with_retry(client, file_path, max_retries=3):
    for attempt in range(max_retries):
        try:
            return client.videos.upload(file_path=file_path)
        except RateLimitError as e:
            if attempt < max_retries - 1:
                wait_time = e.retry_after or 60
                print(f"Rate limited. Waiting {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                raise
```

---

## Video Upload & Processing

### Single Video Processing

**Complete Processing Pipeline**:
```python
import asyncio

async def process_video_complete(client, video_path):
    # Step 1: Upload video
    upload_result = await client.videos.upload_async(
        file_path=video_path,
        title="Tutorial Video",
        processing_options={
            "analyze_audio": True,
            "detect_faces": True,
            "extract_clips": True,
            "analyze_patterns": True,
            "optimize_for_platform": "youtube"
        }
    )
    
    print(f"Upload completed. Job ID: {upload_result.job_id}")
    
    # Step 2: Monitor processing
    async for update in client.processing.stream_updates(upload_result.job_id):
        print(f"Stage: {update.stage}, Progress: {update.progress}%")
        
        if update.status == "completed":
            break
        elif update.status == "failed":
            print(f"Processing failed: {update.error}")
            return None
    
    # Step 3: Get results
    results = await client.videos.get_analysis(upload_result.video_id)
    
    return {
        'video_id': upload_result.video_id,
        'engagement_score': results.engagement_score,
        'viral_potential': results.viral_potential,
        'recommended_clips': results.clips,
        'optimization_suggestions': results.suggestions
    }

# Usage
result = asyncio.run(process_video_complete(client, "video.mp4"))
print(f"Engagement score: {result['engagement_score']}")
```

### Custom Processing Options

**Advanced Configuration**:
```javascript
const processingOptions = {
  // Audio Analysis
  analyzeAudio: {
    enabled: true,
    detectMusic: true,
    speechToText: true,
    emotionInSpeech: true
  },
  
  // Visual Analysis
  visualAnalysis: {
    detectFaces: true,
    analyzeEmotions: true,
    objectDetection: true,
    sceneSegmentation: true
  },
  
  // Platform Optimization  
  platformOptimization: {
    targetPlatform: 'youtube',
    aspectRatio: '16:9',
    maxDuration: 600, // 10 minutes
    generateThumbnails: 5
  },
  
  // Clip Generation
  clipGeneration: {
    enabled: true,
    maxClips: 3,
    targetDuration: 60,
    includeHooks: true,
    maintainNarrative: true
  },
  
  // Quality Settings
  quality: {
    priority: 'high', // 'low', 'medium', 'high'
    aiModels: ['engagement-v2', 'viral-patterns-v3'],
    customThresholds: {
      faceConfidence: 0.8,
      emotionConfidence: 0.7
    }
  }
};

const result = await client.videos.upload({
  file: videoFile,
  processingOptions: processingOptions
});
```

---

## Real-time Integration

### WebSocket Connection

**Setting up Real-time Updates**:
```javascript
class AurielRealtimeClient {
  constructor(apiKey) {
    this.apiKey = apiKey;
    this.ws = null;
    this.subscribers = new Map();
  }
  
  connect() {
    this.ws = new WebSocket(`wss://api.auriel-ai.com/ws?token=${this.apiKey}`);
    
    this.ws.onopen = () => {
      console.log('Connected to Auriel AI WebSocket');
    };
    
    this.ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      this.handleMessage(data);
    };
    
    this.ws.onclose = () => {
      console.log('WebSocket connection closed');
      // Implement reconnection logic
      setTimeout(() => this.connect(), 5000);
    };
  }
  
  subscribeToProcessing(jobId, callback) {
    this.subscribers.set(jobId, callback);
    
    this.ws.send(JSON.stringify({
      action: 'subscribe',
      type: 'processing',
      job_id: jobId
    }));
  }
  
  handleMessage(data) {
    if (data.type === 'processing_update') {
      const callback = this.subscribers.get(data.job_id);
      if (callback) {
        callback(data);
      }
    }
  }
}

// Usage
const realtimeClient = new AurielRealtimeClient('your-api-key');
realtimeClient.connect();

// Subscribe to processing updates
realtimeClient.subscribeToProcessing(jobId, (update) => {
  console.log(`Processing ${update.progress}% complete`);
  
  // Update UI
  document.getElementById('progress-bar').style.width = `${update.progress}%`;
  document.getElementById('current-stage').textContent = update.stage;
});
```

### Server-Sent Events (Alternative)

```python
import sseclient
import requests

def stream_processing_updates(api_key, job_id):
    headers = {'Authorization': f'Bearer {api_key}'}
    url = f'https://api.auriel-ai.com/v1/processing/stream/{job_id}'
    
    response = requests.get(url, headers=headers, stream=True)
    client = sseclient.SSEClient(response)
    
    for event in client.events():
        data = json.loads(event.data)
        yield data

# Usage
for update in stream_processing_updates(api_key, job_id):
    print(f"Stage: {update['stage']}, Progress: {update['progress']}%")
    
    if update['status'] == 'completed':
        print("Processing completed!")
        break
```

---

## Batch Processing

### Bulk Video Upload

**Processing Multiple Videos**:
```python
import concurrent.futures
from pathlib import Path

class BatchProcessor:
    def __init__(self, client, max_workers=5):
        self.client = client
        self.max_workers = max_workers
    
    def process_directory(self, directory_path, processing_options=None):
        video_files = list(Path(directory_path).glob('*.mp4'))
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all upload tasks
            future_to_file = {
                executor.submit(self.process_single_video, file, processing_options): file
                for file in video_files
            }
            
            results = []
            for future in concurrent.futures.as_completed(future_to_file):
                file = future_to_file[future]
                try:
                    result = future.result()
                    results.append({
                        'file': str(file),
                        'success': True,
                        'video_id': result.video_id,
                        'job_id': result.job_id
                    })
                except Exception as e:
                    results.append({
                        'file': str(file),
                        'success': False,
                        'error': str(e)
                    })
            
            return results
    
    def process_single_video(self, file_path, processing_options):
        return self.client.videos.upload(
            file_path=str(file_path),
            title=file_path.stem,
            processing_options=processing_options or {}
        )

# Usage
batch_processor = BatchProcessor(client)
results = batch_processor.process_directory(
    './videos',
    processing_options={
        'analyze_engagement': True,
        'generate_clips': True,
        'target_platform': 'youtube'
    }
)

# Print results
for result in results:
    if result['success']:
        print(f"✓ {result['file']} -> Video ID: {result['video_id']}")
    else:
        print(f"✗ {result['file']} -> Error: {result['error']}")
```

### Batch Job Management

```javascript
class BatchJobManager {
  constructor(client) {
    this.client = client;
  }
  
  async createBatchJob(videoIds, processingOptions) {
    const batchJob = await this.client.batch.create({
      name: `Batch ${new Date().toISOString()}`,
      videoIds: videoIds,
      processingOptions: processingOptions,
      priority: 'medium'
    });
    
    return batchJob;
  }
  
  async monitorBatchJob(batchJobId) {
    return new Promise((resolve, reject) => {
      const checkStatus = async () => {
        try {
          const status = await this.client.batch.getStatus(batchJobId);
          
          console.log(`Batch progress: ${status.progress.completed}/${status.progress.total}`);
          
          if (status.status === 'completed') {
            resolve(status);
          } else if (status.status === 'failed') {
            reject(new Error('Batch job failed'));
          } else {
            // Check again in 30 seconds
            setTimeout(checkStatus, 30000);
          }
        } catch (error) {
          reject(error);
        }
      };
      
      checkStatus();
    });
  }
}

// Usage
const batchManager = new BatchJobManager(client);

const videoIds = ['uuid-1', 'uuid-2', 'uuid-3'];
const batchJob = await batchManager.createBatchJob(videoIds, {
  analyzeEngagement: true,
  generateClips: true
});

const results = await batchManager.monitorBatchJob(batchJob.id);
console.log('Batch processing completed:', results);
```

---

## Platform Integrations

### YouTube Integration

**Automated YouTube Upload**:
```python
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

class YouTubeIntegration:
    def __init__(self, auriel_client, youtube_credentials):
        self.auriel_client = auriel_client
        self.youtube = build('youtube', 'v3', credentials=youtube_credentials)
    
    def process_and_upload(self, video_path, metadata):
        # Process with Auriel AI
        auriel_result = self.auriel_client.videos.upload(
            file_path=video_path,
            processing_options={
                'optimize_for_platform': 'youtube',
                'generate_clips': True,
                'analyze_engagement': True
            }
        )
        
        # Wait for processing
        analysis = self.auriel_client.processing.wait_for_completion(
            auriel_result.job_id
        )
        
        # Get optimized video
        optimized_video = self.auriel_client.videos.get_optimized(
            auriel_result.video_id,
            platform='youtube'
        )
        
        # Upload to YouTube with AI-generated metadata
        youtube_metadata = {
            'snippet': {
                'title': metadata['title'],
                'description': self.generate_description(analysis),
                'tags': analysis.suggested_tags,
                'categoryId': '22'  # People & Blogs
            },
            'status': {
                'privacyStatus': 'public'
            }
        }
        
        # Upload video
        upload_response = self.youtube.videos().insert(
            part=','.join(youtube_metadata.keys()),
            body=youtube_metadata,
            media_body=optimized_video.file_path
        ).execute()
        
        return {
            'youtube_id': upload_response['id'],
            'auriel_analysis': analysis,
            'upload_url': f"https://www.youtube.com/watch?v={upload_response['id']}"
        }
    
    def generate_description(self, analysis):
        description = f"Engagement Score: {analysis.engagement_score:.2f}\n\n"
        description += "Key Highlights:\n"
        
        for highlight in analysis.highlights:
            description += f"• {highlight.description} ({highlight.timestamp})\n"
        
        return description

# Usage
youtube_integration = YouTubeIntegration(auriel_client, youtube_creds)
result = youtube_integration.process_and_upload('video.mp4', {
    'title': 'My Optimized Video'
})
```

### TikTok Integration

**TikTok-Optimized Processing**:
```javascript
class TikTokOptimizer {
  constructor(aurielClient) {
    this.client = aurielClient;
  }
  
  async optimizeForTikTok(videoFile) {
    const result = await this.client.videos.upload({
      file: videoFile,
      processingOptions: {
        targetPlatform: 'tiktok',
        aspectRatio: '9:16',
        maxDuration: 60,
        enhanceVerticalVideo: true,
        addSubtitles: true,
        boostEngagement: true,
        detectTrends: true
      }
    });
    
    // Wait for processing
    await this.client.processing.waitForCompletion(result.jobId);
    
    // Get TikTok-specific analysis
    const analysis = await this.client.videos.getAnalysis(result.videoId);
    
    return {
      optimizedVideo: analysis.optimizedVideoUrl,
      hashtags: analysis.suggestedHashtags,
      bestPostingTime: analysis.optimalPostingTime,
      viralPotential: analysis.viralScore,
      captions: analysis.generatedCaptions
    };
  }
  
  async generateTikTokContent(videoFile) {
    const optimization = await this.optimizeForTikTok(videoFile);
    
    // Generate multiple TikTok versions
    const versions = await Promise.all([
      this.generateVersion(videoFile, 'hook-focused'),
      this.generateVersion(videoFile, 'trending-sound'),
      this.generateVersion(videoFile, 'story-arc')
    ]);
    
    return {
      primary: optimization,
      alternatives: versions
    };
  }
  
  async generateVersion(videoFile, strategy) {
    return await this.client.videos.generateVariation({
      videoId: videoFile.id,
      strategy: strategy,
      platform: 'tiktok'
    });
  }
}
```

---

## Custom AI Models

### Training Custom Models

**Model Training Integration**:
```python
from auriel_ai.ml import ModelTrainer, Dataset

class CustomModelTrainer:
    def __init__(self, auriel_client):
        self.client = auriel_client
        self.trainer = ModelTrainer(client)
    
    def train_engagement_model(self, training_data):
        # Prepare dataset
        dataset = Dataset.from_videos(
            video_ids=training_data['video_ids'],
            labels=training_data['engagement_scores'],
            features=['visual_features', 'audio_features', 'metadata']
        )
        
        # Configure training
        training_config = {
            'model_type': 'engagement_predictor',
            'architecture': 'transformer',
            'hyperparameters': {
                'learning_rate': 0.001,
                'batch_size': 32,
                'epochs': 100,
                'dropout': 0.2
            },
            'validation_split': 0.2,
            'early_stopping': True
        }
        
        # Start training
        training_job = self.trainer.start_training(
            dataset=dataset,
            config=training_config,
            name="Custom Engagement Model v1"
        )
        
        # Monitor training
        for update in self.trainer.stream_training_progress(training_job.id):
            print(f"Epoch {update.epoch}: Loss={update.loss:.4f}, "
                  f"Val_Accuracy={update.val_accuracy:.4f}")
            
            if update.status == 'completed':
                break
        
        return training_job
    
    def deploy_model(self, model_id, deployment_config):
        deployment = self.client.models.deploy(
            model_id=model_id,
            config=deployment_config
        )
        
        return deployment

# Usage
trainer = CustomModelTrainer(auriel_client)

# Prepare training data
training_data = {
    'video_ids': ['uuid-1', 'uuid-2', 'uuid-3'],
    'engagement_scores': [0.85, 0.62, 0.93]
}

# Train model
model = trainer.train_engagement_model(training_data)

# Deploy model
deployment = trainer.deploy_model(model.id, {
    'environment': 'production',
    'auto_scaling': True,
    'max_instances': 10
})
```

### Using Custom Models

```javascript
// Use custom model for predictions
const customModel = await client.models.get('custom-engagement-v1');

const prediction = await customModel.predict({
  videoId: 'uuid-string',
  features: {
    duration: 120,
    resolution: '1920x1080',
    hasMusic: true,
    faceCount: 2
  }
});

console.log(`Predicted engagement: ${prediction.engagementScore}`);
console.log(`Confidence: ${prediction.confidence}`);
```

---

## Webhook Integration

### Setting up Webhooks

**Webhook Configuration**:
```python
from flask import Flask, request, jsonify
import hmac
import hashlib

app = Flask(__name__)

@app.route('/webhooks/auriel-ai', methods=['POST'])
def handle_auriel_webhook():
    # Verify webhook signature
    signature = request.headers.get('X-Auriel-Signature')
    payload = request.get_data()
    
    if not verify_signature(payload, signature):
        return jsonify({'error': 'Invalid signature'}), 401
    
    data = request.json
    event_type = data.get('event_type')
    
    # Handle different event types
    if event_type == 'processing.completed':
        handle_processing_completed(data)
    elif event_type == 'processing.failed':
        handle_processing_failed(data)
    elif event_type == 'analytics.updated':
        handle_analytics_updated(data)
    
    return jsonify({'status': 'success'})

def verify_signature(payload, signature):
    webhook_secret = os.environ.get('AURIEL_WEBHOOK_SECRET')
    expected_signature = hmac.new(
        webhook_secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(f'sha256={expected_signature}', signature)

def handle_processing_completed(data):
    video_id = data['video_id']
    job_id = data['job_id']
    
    # Fetch results
    results = auriel_client.videos.get_analysis(video_id)
    
    # Send notification
    send_notification(
        f"Video processing completed! Engagement score: {results.engagement_score}"
    )
    
    # Update database
    update_video_status(video_id, 'completed', results)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
```

### Webhook Event Types

```javascript
// Register webhooks
const webhook = await client.webhooks.create({
  url: 'https://your-domain.com/webhooks/auriel-ai',
  events: [
    'processing.started',
    'processing.progress',
    'processing.completed',
    'processing.failed',
    'analytics.updated',
    'model.deployed',
    'quota.warning'
  ],
  secret: 'your-webhook-secret'
});

// Handle webhook events
const eventHandlers = {
  'processing.completed': async (data) => {
    const { video_id, job_id, results } = data;
    
    // Update UI
    updateVideoCard(video_id, {
      status: 'completed',
      engagementScore: results.engagement_score,
      viralPotential: results.viral_potential
    });
    
    // Trigger next action
    if (results.viral_potential > 0.8) {
      await schedulePromotion(video_id);
    }
  },
  
  'analytics.updated': async (data) => {
    const { video_id, metrics } = data;
    
    // Update analytics dashboard
    updateAnalyticsDashboard(video_id, metrics);
    
    // Check for alerts
    if (metrics.engagement_rate < 0.02) {
      sendLowEngagementAlert(video_id);
    }
  }
};
```

---

## Frontend Integration

### React Integration

**React Hook for Auriel AI**:
```jsx
import { useState, useEffect, useCallback } from 'react';
import { AurielAI } from '@auriel-ai/sdk';

export const useAurielAI = (apiKey) => {
  const [client, setClient] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  
  useEffect(() => {
    const aurielClient = new AurielAI({ apiKey });
    setClient(aurielClient);
    setIsConnected(true);
  }, [apiKey]);
  
  const uploadVideo = useCallback(async (file, options = {}) => {
    if (!client) throw new Error('Client not initialized');
    
    return await client.videos.upload({
      file,
      ...options
    });
  }, [client]);
  
  const getVideoAnalysis = useCallback(async (videoId) => {
    if (!client) throw new Error('Client not initialized');
    
    return await client.videos.getAnalysis(videoId);
  }, [client]);
  
  return {
    client,
    isConnected,
    uploadVideo,
    getVideoAnalysis
  };
};

// Video Upload Component
export const VideoUploader = ({ onUploadComplete }) => {
  const { uploadVideo } = useAurielAI(process.env.REACT_APP_AURIEL_API_KEY);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  
  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    
    setUploading(true);
    setProgress(0);
    
    try {
      const result = await uploadVideo(file, {
        title: file.name,
        processingOptions: {
          analyzeEngagement: true,
          generateClips: true,
          targetPlatform: 'youtube'
        },
        onProgress: (progressEvent) => {
          setProgress(Math.round((progressEvent.loaded / progressEvent.total) * 100));
        }
      });
      
      onUploadComplete(result);
    } catch (error) {
      console.error('Upload failed:', error);
    } finally {
      setUploading(false);
      setProgress(0);
    }
  };
  
  return (
    <div className="video-uploader">
      <input
        type="file"
        accept="video/*"
        onChange={handleFileUpload}
        disabled={uploading}
      />
      
      {uploading && (
        <div className="progress-bar">
          <div 
            className="progress-fill" 
            style={{ width: `${progress}%` }}
          />
          <span>{progress}%</span>
        </div>
      )}
    </div>
  );
};
```

### Vue.js Integration

```vue
<template>
  <div class="auriel-integration">
    <video-uploader @upload-complete="handleUploadComplete" />
    <processing-status v-if="processingJob" :job-id="processingJob.id" />
    <video-analysis v-if="analysisResults" :results="analysisResults" />
  </div>
</template>

<script>
import { AurielAI } from '@auriel-ai/sdk';

export default {
  name: 'AurielIntegration',
  data() {
    return {
      client: null,
      processingJob: null,
      analysisResults: null
    };
  },
  
  async created() {
    this.client = new AurielAI({
      apiKey: process.env.VUE_APP_AURIEL_API_KEY
    });
  },
  
  methods: {
    async handleUploadComplete(result) {
      this.processingJob = result;
      
      // Monitor processing
      const analysis = await this.client.processing.waitForCompletion(result.jobId);
      this.analysisResults = analysis;
      this.processingJob = null;
    }
  }
};
</script>
```

---

## Mobile App Integration

### React Native Integration

**React Native SDK Usage**:
```jsx
import React, { useState } from 'react';
import { View, Button, Text, Alert } from 'react-native';
import { AurielAI } from '@auriel-ai/react-native-sdk';
import { launchImageLibrary } from 'react-native-image-picker';

const VideoProcessor = () => {
  const [client] = useState(() => new AurielAI({
    apiKey: 'your-api-key'
  }));
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);
  
  const selectAndProcessVideo = () => {
    launchImageLibrary(
      {
        mediaType: 'video',
        videoQuality: 'high',
        maxWidth: 1920,
        maxHeight: 1080
      },
      async (response) => {
        if (response.didCancel || response.error) return;
        
        const videoUri = response.assets[0].uri;
        
        setProcessing(true);
        
        try {
          const uploadResult = await client.videos.uploadFromUri({
            uri: videoUri,
            processingOptions: {
              analyzeEngagement: true,
              optimizeForMobile: true,
              generateThumbnails: true
            }
          });
          
          // Monitor processing with real-time updates
          client.processing.subscribe(uploadResult.jobId, (update) => {
            console.log(`Processing: ${update.progress}%`);
          });
          
          const analysis = await client.processing.waitForCompletion(uploadResult.jobId);
          setResult(analysis);
          
        } catch (error) {
          Alert.alert('Error', 'Processing failed: ' + error.message);
        } finally {
          setProcessing(false);
        }
      }
    );
  };
  
  return (
    <View style={{ padding: 20 }}>
      <Button
        title={processing ? "Processing..." : "Select Video"}
        onPress={selectAndProcessVideo}
        disabled={processing}
      />
      
      {result && (
        <View style={{ marginTop: 20 }}>
          <Text>Engagement Score: {result.engagementScore}</Text>
          <Text>Viral Potential: {result.viralPotential}</Text>
          <Text>Recommended Clips: {result.clips.length}</Text>
        </View>
      )}
    </View>
  );
};

export default VideoProcessor;
```

### Flutter Integration

```dart
import 'package:auriel_ai/auriel_ai.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

class VideoProcessorWidget extends StatefulWidget {
  @override
  _VideoProcessorWidgetState createState() => _VideoProcessorWidgetState();
}

class _VideoProcessorWidgetState extends State<VideoProcessorWidget> {
  final AurielAI _client = AurielAI(apiKey: 'your-api-key');
  bool _processing = false;
  VideoAnalysis? _result;
  
  Future<void> _selectAndProcessVideo() async {
    final ImagePicker picker = ImagePicker();
    final XFile? video = await picker.pickVideo(source: ImageSource.gallery);
    
    if (video == null) return;
    
    setState(() => _processing = true);
    
    try {
      final uploadResult = await _client.videos.upload(
        filePath: video.path,
        processingOptions: ProcessingOptions(
          analyzeEngagement: true,
          optimizeForMobile: true,
          generateThumbnails: true,
        ),
      );
      
      // Stream processing updates
      await for (final update in _client.processing.streamUpdates(uploadResult.jobId)) {
        print('Processing: ${update.progress}%');
        
        if (update.status == ProcessingStatus.completed) {
          final analysis = await _client.videos.getAnalysis(uploadResult.videoId);
          setState(() => _result = analysis);
          break;
        }
      }
      
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Processing failed: $e')),
      );
    } finally {
      setState(() => _processing = false);
    }
  }
  
  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        ElevatedButton(
          onPressed: _processing ? null : _selectAndProcessVideo,
          child: Text(_processing ? 'Processing...' : 'Select Video'),
        ),
        
        if (_result != null) ...[
          SizedBox(height: 20),
          Card(
            child: Padding(
              padding: EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Engagement Score: ${_result!.engagementScore}'),
                  Text('Viral Potential: ${_result!.viralPotential}'),
                  Text('Recommended Clips: ${_result!.clips.length}'),
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }
}
```

---

## Best Practices

### Error Handling

```python
from auriel_ai.exceptions import (
    AurielAPIError,
    RateLimitError,
    ValidationError,
    ProcessingError
)

def robust_video_processing(client, video_path):
    try:
        result = client.videos.upload(file_path=video_path)
        return result
        
    except ValidationError as e:
        print(f"Validation error: {e.message}")
        print(f"Field: {e.field}, Expected: {e.expected}")
        return None
        
    except RateLimitError as e:
        print(f"Rate limited. Retry after: {e.retry_after} seconds")
        time.sleep(e.retry_after)
        return robust_video_processing(client, video_path)
        
    except ProcessingError as e:
        print(f"Processing failed: {e.message}")
        print(f"Stage: {e.stage}, Error code: {e.error_code}")
        return None
        
    except AurielAPIError as e:
        print(f"API error: {e.message}")
        print(f"Status code: {e.status_code}")
        return None
```

### Performance Optimization

```javascript
// Implement request caching
class CachedAurielClient {
  constructor(apiKey) {
    this.client = new AurielAI({ apiKey });
    this.cache = new Map();
  }
  
  async getVideoAnalysis(videoId, ttl = 300000) { // 5 minutes TTL
    const cacheKey = `analysis_${videoId}`;
    const cached = this.cache.get(cacheKey);
    
    if (cached && Date.now() - cached.timestamp < ttl) {
      return cached.data;
    }
    
    const analysis = await this.client.videos.getAnalysis(videoId);
    
    this.cache.set(cacheKey, {
      data: analysis,
      timestamp: Date.now()
    });
    
    return analysis;
  }
}

// Use connection pooling for Node.js
const https = require('https');

const client = new AurielAI({
  apiKey: 'your-api-key',
  httpAgent: new https.Agent({
    keepAlive: true,
    maxSockets: 10
  })
});
```

### Security Best Practices

```python
import os
from cryptography.fernet import Fernet

class SecureAurielClient:
    def __init__(self, encrypted_api_key):
        # Decrypt API key at runtime
        key = os.environ.get('ENCRYPTION_KEY').encode()
        fernet = Fernet(key)
        api_key = fernet.decrypt(encrypted_api_key.encode()).decode()
        
        self.client = AurielClient(api_key=api_key)
    
    def upload_video_secure(self, file_path, user_id=None):
        # Validate user permissions
        if user_id and not self.validate_user_permissions(user_id):
            raise PermissionError("User not authorized for video upload")
        
        # Validate file
        if not self.validate_video_file(file_path):
            raise ValueError("Invalid video file")
        
        return self.client.videos.upload(file_path=file_path)
    
    def validate_video_file(self, file_path):
        # Check file size, format, etc.
        max_size = 5 * 1024 * 1024 * 1024  # 5GB
        allowed_formats = ['.mp4', '.mov', '.avi']
        
        file_size = os.path.getsize(file_path)
        file_ext = os.path.splitext(file_path)[1].lower()
        
        return file_size <= max_size and file_ext in allowed_formats
```

---

This comprehensive integration tutorial covers the most common use cases and provides practical examples for integrating with the Auriel AI MVP platform. For additional support, please refer to the API reference documentation or contact our support team.

---

*Last updated: January 2024*
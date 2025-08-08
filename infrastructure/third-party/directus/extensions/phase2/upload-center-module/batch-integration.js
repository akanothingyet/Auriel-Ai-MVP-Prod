/**
 * Batch Integration Bridge for Upload Center Module
 * 
 * Connects upload completion to AI batch processing system
 * Implements automatic batch job creation and AI processing trigger
 */

class BatchIntegrationBridge {
  constructor(directusApi, supabaseClient) {
    this.api = directusApi;
    this.supabase = supabaseClient;
    this.batchJobs = new Map(); // Track active batch jobs
    this.processingQueue = new Map(); // Track processing videos
    
    // Configuration
    this.config = {
      supabaseUrl: process.env.SUPABASE_URL || 'https://your-project.supabase.co',
      supabaseKey: process.env.SUPABASE_ANON_KEY || 'your-anon-key',
      aiOrchestratorUrl: process.env.AI_BRIDGE_URL || process.env.AI_ORCHESTRATOR_URL || 'http://ai-orchestration:8001',
      defaultAISystems: [
        'intake',
        'clip_selection', 
        'face_emotion',
        'pattern_recognition',
        'viral_intelligence',
        'quality_prediction',
        'platform_intelligence',
        'audio_intelligence',
        'transcription'
      ],
      maxConcurrentVideos: 3,
      batchProcessingEnabled: true
    };
  }

  /**
   * Main entry point: Process uploaded videos through batch system
   * @param {Array} uploadedVideos - Array of uploaded video objects
   * @param {Object} batchSettings - Batch processing configuration
   * @param {string} userId - User ID for tracking
   * @returns {Promise<Object>} Batch job details
   */
  async processBatchUpload(uploadedVideos, batchSettings, userId = null) {
    try {
      console.log(`[BatchBridge] Processing batch of ${uploadedVideos.length} videos`);
      
      // Step 1: Create batch job in database
      const batchJob = await this.createBatchJob(uploadedVideos, batchSettings, userId);
      
      // Step 2: Create individual video processing jobs
      const videoJobs = await this.createVideoProcessingJobs(batchJob.id, uploadedVideos, batchSettings);
      
      // Step 3: Start AI processing for each video
      const processingResults = await this.triggerAIProcessing(videoJobs, batchSettings);
      
      // Step 4: Set up progress monitoring
      this.setupProgressMonitoring(batchJob.id);
      
      return {
        success: true,
        batchJobId: batchJob.id,
        totalVideos: uploadedVideos.length,
        videoJobs: videoJobs,
        processingResults: processingResults,
        message: `Batch processing started for ${uploadedVideos.length} videos`
      };
      
    } catch (error) {
      console.error('[BatchBridge] Batch processing failed:', error);
      return {
        success: false,
        error: error.message,
        message: 'Batch processing initialization failed'
      };
    }
  }

  /**
   * Create batch processing job in database using existing create_batch_job function
   */
  async createBatchJob(uploadedVideos, batchSettings, userId) {
    try {
      const batchName = batchSettings.batchName || 
        `Batch_${new Date().toISOString().slice(0, 19).replace(/[-:]/g, '')}`;
      
      const videoIds = uploadedVideos.map(video => video.id || video.file_id);
      
      const aiSystemsConfig = {
        systems_enabled: batchSettings.aiOptions || this.config.defaultAISystems,
        platform_targets: batchSettings.platforms || ['youtube'],
        priority: batchSettings.priority || 'normal',
        concurrent_limit: batchSettings.concurrentLimit || this.config.maxConcurrentVideos,
        enable_real_time_updates: batchSettings.enableRealTimeUpdates !== false,
        processing_options: {
          auto_clip: batchSettings.aiOptions?.autoClip !== false,
          face_detection: batchSettings.aiOptions?.faceDetection !== false,
          transcription: batchSettings.aiOptions?.transcription !== false,
          pattern_analysis: batchSettings.aiOptions?.patternAnalysis !== false,
          audio_intelligence: batchSettings.aiOptions?.audioIntelligence !== false,
          quality_prediction: batchSettings.aiOptions?.qualityPrediction !== false,
          platform_optimization: batchSettings.aiOptions?.platformOptimization !== false,
          viral_intelligence: batchSettings.aiOptions?.viralIntelligence !== false
        }
      };

      // Call the existing create_batch_job database function
      const result = await this.api.query(`
        SELECT create_batch_job(
          $1::VARCHAR,
          $2::UUID[],
          $3::JSONB,
          $4::INTEGER
        ) as batch_id
      `, [batchName, videoIds, JSON.stringify(aiSystemsConfig), userId]);

      const batchId = result[0].batch_id;
      
      // Store batch job for tracking
      this.batchJobs.set(batchId, {
        id: batchId,
        name: batchName,
        videoIds: videoIds,
        totalVideos: videoIds.length,
        settings: batchSettings,
        createdAt: new Date(),
        status: 'queued'
      });

      console.log(`[BatchBridge] Created batch job: ${batchId}`);
      return { id: batchId, name: batchName };
      
    } catch (error) {
      console.error('[BatchBridge] Failed to create batch job:', error);
      throw new Error(`Batch job creation failed: ${error.message}`);
    }
  }

  /**
   * Create individual video processing jobs for the batch
   */
  async createVideoProcessingJobs(batchJobId, uploadedVideos, batchSettings) {
    try {
      const videoJobs = [];
      
      for (let i = 0; i < uploadedVideos.length; i++) {
        const video = uploadedVideos[i];
        
        // Get the video processing job that was created by create_batch_job function
        const jobQuery = await this.api.query(`
          SELECT id, video_id, job_name, processing_order
          FROM video_processing_jobs 
          WHERE batch_job_id = $1 AND processing_order = $2
        `, [batchJobId, i + 1]);
        
        if (jobQuery.length > 0) {
          const job = jobQuery[0];
          videoJobs.push({
            jobId: job.id,
            videoId: job.video_id,
            jobName: job.job_name,
            processingOrder: job.processing_order,
            filePath: video.filename_download || video.file_path,
            title: video.title || video.name,
            status: 'queued'
          });
        }
      }
      
      console.log(`[BatchBridge] Created ${videoJobs.length} video processing jobs`);
      return videoJobs;
      
    } catch (error) {
      console.error('[BatchBridge] Failed to create video processing jobs:', error);
      throw new Error(`Video processing jobs creation failed: ${error.message}`);
    }
  }

  /**
   * Trigger AI processing for batch videos using existing process-video Edge Function
   */
  async triggerAIProcessing(videoJobs, batchSettings) {
    try {
      const processingResults = [];
      const concurrentLimit = batchSettings.concurrentLimit || this.config.maxConcurrentVideos;
      
      // Process videos in concurrent batches
      for (let i = 0; i < videoJobs.length; i += concurrentLimit) {
        const batch = videoJobs.slice(i, i + concurrentLimit);
        const batchPromises = batch.map(job => this.processVideoJob(job, batchSettings));
        
        const batchResults = await Promise.allSettled(batchPromises);
        processingResults.push(...batchResults);
        
        // Small delay between batches to prevent overwhelming the system
        if (i + concurrentLimit < videoJobs.length) {
          await new Promise(resolve => setTimeout(resolve, 1000));
        }
      }
      
      console.log(`[BatchBridge] Triggered AI processing for ${processingResults.length} videos`);
      return processingResults;
      
    } catch (error) {
      console.error('[BatchBridge] Failed to trigger AI processing:', error);
      throw new Error(`AI processing trigger failed: ${error.message}`);
    }
  }

  /**
   * Process individual video job through AI systems
   */
  async processVideoJob(videoJob, batchSettings) {
    try {
      console.log(`[BatchBridge] Processing video job: ${videoJob.jobId}`);
      
      // Update job status to processing
      await this.updateVideoJobStatus(videoJob.jobId, 'processing');
      
      // Prepare processing request for Supabase Edge Function
      const processingRequest = {
        video_id: videoJob.videoId,
        video_path: videoJob.filePath,
        platform_target: batchSettings.platforms?.[0] || 'youtube',
        priority: batchSettings.priority || 'normal',
        systems_required: this.config.defaultAISystems,
        user_preferences: {
          user_id: batchSettings.userId,
          batch_job_id: videoJob.jobId,
          platforms: batchSettings.platforms
        },
        processing_config: {
          enable_progress_tracking: batchSettings.enableRealTimeUpdates !== false,
          platforms: batchSettings.platforms || ['youtube'],
          auto_clip: batchSettings.aiOptions?.autoClip !== false,
          face_detection: batchSettings.aiOptions?.faceDetection !== false,
          transcription: batchSettings.aiOptions?.transcription !== false,
          pattern_analysis: batchSettings.aiOptions?.patternAnalysis !== false,
          audio_intelligence: batchSettings.aiOptions?.audioIntelligence !== false,
          quality_prediction: batchSettings.aiOptions?.qualityPrediction !== false,
          platform_optimization: batchSettings.aiOptions?.platformOptimization !== false,
          viral_intelligence: batchSettings.aiOptions?.viralIntelligence !== false
        }
      };

      // Call existing Supabase Edge Function
      const response = await fetch(`${this.config.supabaseUrl}/functions/v1/process-video`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${this.config.supabaseKey}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(processingRequest)
      });

      if (!response.ok) {
        throw new Error(`AI processing failed: ${response.statusText}`);
      }

      const result = await response.json();
      
      // Update job status based on result
      const finalStatus = result.status === 'completed' && result.ai_results ? 'completed' : 'failed';
      await this.updateVideoJobStatus(videoJob.jobId, finalStatus);
      
      // Store AI results if successful
      if (finalStatus === 'completed') {
        await this.storeAIResults(videoJob.jobId, result.ai_results);
      }
      
      console.log(`[BatchBridge] Video job ${videoJob.jobId} ${finalStatus}`);
      return {
        jobId: videoJob.jobId,
        videoId: videoJob.videoId,
        status: finalStatus,
        result: result
      };
      
    } catch (error) {
      console.error(`[BatchBridge] Video job ${videoJob.jobId} failed:`, error);
      
      // Update job status to failed
      await this.updateVideoJobStatus(videoJob.jobId, 'failed', error.message);
      
      return {
        jobId: videoJob.jobId,
        videoId: videoJob.videoId,
        status: 'failed',
        error: error.message
      };
    }
  }

  /**
   * Update video processing job status
   */
  async updateVideoJobStatus(jobId, status, errorMessage = null) {
    try {
      const updateData = {
        job_status: status,
        updated_at: new Date().toISOString()
      };
      
      if (status === 'processing') {
        updateData.started_at = new Date().toISOString();
      } else if (status === 'completed' || status === 'failed') {
        updateData.completed_at = new Date().toISOString();
        if (errorMessage) {
          updateData.error_message = errorMessage;
        }
      }

      await this.api.patch(`/items/video_processing_jobs/${jobId}`, updateData);
      
    } catch (error) {
      console.error(`[BatchBridge] Failed to update job status for ${jobId}:`, error);
    }
  }

  /**
   * Store AI processing results
   */
  async storeAIResults(jobId, aiResults) {
    try {
      // Store results in appropriate collections based on existing schema
      const promises = [];
      
      // Store clip recommendations
      if (aiResults.system_results?.clip_recommendations?.clips) {
        promises.push(
          this.api.post('/items/clips', {
            video_processing_job_id: jobId,
            clips_data: aiResults.system_results.clip_recommendations.clips,
            viral_score: aiResults.overall_viral_score,
            platform_scores: aiResults.platform_scores
          })
        );
      }
      
      // Store viral analysis
      if (aiResults.overall_viral_score) {
        promises.push(
          this.api.post('/items/viral_analysis', {
            video_processing_job_id: jobId,
            viral_score: aiResults.overall_viral_score,
            platform_scores: aiResults.platform_scores,
            confidence_score: aiResults.confidence_score,
            improvement_opportunities: aiResults.top_improvement_opportunities
          })
        );
      }
      
      // Store transcription results
      if (aiResults.system_results?.transcription) {
        promises.push(
          this.api.post('/items/transcriptions', {
            video_processing_job_id: jobId,
            transcript_text: aiResults.system_results.transcription.transcript,
            confidence_score: aiResults.system_results.transcription.confidence,
            language_detected: aiResults.system_results.transcription.language
          })
        );
      }
      
      await Promise.allSettled(promises);
      console.log(`[BatchBridge] Stored AI results for job ${jobId}`);
      
    } catch (error) {
      console.error(`[BatchBridge] Failed to store AI results for ${jobId}:`, error);
    }
  }

  /**
   * Set up real-time progress monitoring for batch job
   */
  setupProgressMonitoring(batchJobId) {
    if (!this.config.batchProcessingEnabled) return;
    
    // Set up periodic progress checks
    const progressInterval = setInterval(async () => {
      try {
        const progressData = await this.getBatchProgress(batchJobId);
        
        // Emit progress update event (for WebSocket broadcasting)
        this.emitProgressUpdate(batchJobId, progressData);
        
        // Stop monitoring if batch is complete
        if (progressData.status === 'completed' || progressData.status === 'failed') {
          clearInterval(progressInterval);
          this.batchJobs.delete(batchJobId);
        }
        
      } catch (error) {
        console.error('[BatchBridge] Progress monitoring error:', error);
      }
    }, 5000); // Check every 5 seconds
    
    // Store interval for cleanup
    if (this.batchJobs.has(batchJobId)) {
      this.batchJobs.get(batchJobId).progressInterval = progressInterval;
    }
  }

  /**
   * Get current batch progress
   */
  async getBatchProgress(batchJobId) {
    try {
      const result = await this.api.query(`
        SELECT 
          bpj.*,
          (
            SELECT COUNT(*) FROM video_processing_jobs vpj 
            WHERE vpj.batch_job_id = bpj.id AND vpj.job_status = 'completed'
          ) as completed_videos,
          (
            SELECT COUNT(*) FROM video_processing_jobs vpj 
            WHERE vpj.batch_job_id = bpj.id AND vpj.job_status = 'failed'
          ) as failed_videos,
          (
            SELECT COUNT(*) FROM video_processing_jobs vpj 
            WHERE vpj.batch_job_id = bpj.id AND vpj.job_status = 'processing'
          ) as processing_videos
        FROM batch_processing_jobs bpj
        WHERE bpj.id = $1
      `, [batchJobId]);
      
      if (result.length === 0) {
        throw new Error(`Batch job ${batchJobId} not found`);
      }
      
      return result[0];
      
    } catch (error) {
      console.error('[BatchBridge] Failed to get batch progress:', error);
      throw error;
    }
  }

  /**
   * Emit progress update event for real-time monitoring
   */
  emitProgressUpdate(batchJobId, progressData) {
    // This would integrate with WebSocket system for real-time updates
    // For now, just log the progress
    console.log(`[BatchBridge] Progress update for ${batchJobId}:`, {
      totalVideos: progressData.total_videos,
      completedVideos: progressData.completed_videos,
      failedVideos: progressData.failed_videos,
      processingVideos: progressData.processing_videos,
      overallProgress: progressData.current_progress_percent
    });
    
    // Future: Emit to WebSocket clients
    // this.websocketManager.broadcast(`batch_progress_${batchJobId}`, progressData);
  }

  /**
   * Get batch processing status for monitoring interface
   */
  async getBatchStatus(batchJobId) {
    try {
      const progressData = await this.getBatchProgress(batchJobId);
      
      // Get individual video job details
      const videoJobs = await this.api.query(`
        SELECT vpj.*, v.title as video_title
        FROM video_processing_jobs vpj
        LEFT JOIN videos v ON vpj.video_id = v.id
        WHERE vpj.batch_job_id = $1
        ORDER BY vpj.processing_order
      `, [batchJobId]);
      
      return {
        batchJob: progressData,
        videoJobs: videoJobs,
        summary: {
          totalVideos: progressData.total_videos,
          completedVideos: progressData.completed_videos,
          failedVideos: progressData.failed_videos,
          processingVideos: progressData.processing_videos,
          pendingVideos: progressData.total_videos - progressData.completed_videos - progressData.failed_videos - progressData.processing_videos,
          overallProgress: progressData.current_progress_percent,
          estimatedTimeRemaining: this.calculateEstimatedTime(progressData)
        }
      };
      
    } catch (error) {
      console.error('[BatchBridge] Failed to get batch status:', error);
      throw error;
    }
  }

  /**
   * Calculate estimated time remaining for batch processing
   */
  calculateEstimatedTime(progressData) {
    if (progressData.completed_videos === 0) return 'Calculating...';
    
    const startTime = new Date(progressData.created_at);
    const currentTime = new Date();
    const elapsedMinutes = (currentTime - startTime) / (1000 * 60);
    
    const avgTimePerVideo = elapsedMinutes / progressData.completed_videos;
    const remainingVideos = progressData.total_videos - progressData.completed_videos - progressData.failed_videos;
    const estimatedMinutes = Math.ceil(remainingVideos * avgTimePerVideo);
    
    if (estimatedMinutes < 60) {
      return `${estimatedMinutes}m`;
    } else {
      const hours = Math.floor(estimatedMinutes / 60);
      const minutes = estimatedMinutes % 60;
      return `${hours}h ${minutes}m`;
    }
  }

  /**
   * Cleanup resources
   */
  cleanup() {
    // Clear all progress monitoring intervals
    for (const [batchId, batchJob] of this.batchJobs) {
      if (batchJob.progressInterval) {
        clearInterval(batchJob.progressInterval);
      }
    }
    
    this.batchJobs.clear();
    this.processingQueue.clear();
    
    console.log('[BatchBridge] Cleanup completed');
  }
}

export default BatchIntegrationBridge;
/**
 * AI System Connector for Upload Center Module
 * 
 * Direct interface to AI Orchestration Engine for batch processing
 * Handles communication with all 52 AI intelligence systems
 */

class AISystemConnector {
  constructor(config = {}) {
    this.config = {
      aiOrchestratorUrl: config.aiOrchestratorUrl || process.env.AI_BRIDGE_URL || process.env.AI_ORCHESTRATOR_URL || 'http://ai-orchestration:8001',
      timeout: config.timeout || 300000, // 5 minutes timeout
      retryAttempts: config.retryAttempts || 3,
      retryDelay: config.retryDelay || 5000, // 5 seconds
      enableProgressTracking: config.enableProgressTracking !== false,
      maxConcurrentJobs: config.maxConcurrentJobs || 3,
      // Map AI options to system types
      systemMapping: {
        autoClip: ['intake', 'clip_selection'],
        faceDetection: ['face_emotion'],
        transcription: ['transcription'],
        patternAnalysis: ['pattern_recognition'],
        audioIntelligence: ['audio_intelligence'],
        qualityPrediction: ['quality_prediction'],
        platformOptimization: ['platform_intelligence'],
        viralIntelligence: ['viral_intelligence'],
        visualLearning: ['visual_learning'],
        intelligentEffects: ['intelligent_effects'],
        durationIntelligence: ['duration_intelligence'],
        batchProcessing: ['batch_processing'],
        realTimeLearning: ['real_time_learning'],
        performanceOptimization: ['performance_optimization']
      }
    };
    
    this.activeJobs = new Map();
    this.systemStatus = new Map();
    this.jobQueue = [];
    this.processing = false;
  }

  /**
   * Get available AI systems status
   */
  async getSystemStatus() {
    try {
      const response = await this.makeRequest('/ai/orchestration/status', 'GET');
      
      if (response.success) {
        this.systemStatus.clear();
        Object.entries(response.systems).forEach(([systemName, status]) => {
          this.systemStatus.set(systemName, status);
        });
        
        return {
          success: true,
          totalSystems: Object.keys(response.systems).length,
          availableSystems: Object.values(response.systems).filter(s => s.available).length,
          systemDetails: response.systems,
          performanceMetrics: response.performance_metrics
        };
      }
      
      throw new Error('Failed to get system status');
      
    } catch (error) {
      console.error('[AIConnector] Failed to get system status:', error);
      return {
        success: false,
        error: error.message,
        totalSystems: 0,
        availableSystems: 0
      };
    }
  }

  /**
   * Process video through AI orchestration engine
   */
  async processVideo(videoData, processingConfig) {
    const jobId = this.generateJobId();
    
    try {
      console.log(`[AIConnector] Starting AI processing for job ${jobId}`);
      
      // Prepare processing request
      const processingRequest = this.buildProcessingRequest(videoData, processingConfig, jobId);
      
      // Add to active jobs tracking
      this.activeJobs.set(jobId, {
        id: jobId,
        videoId: videoData.videoId,
        startTime: new Date(),
        status: 'processing',
        progress: 0,
        systemsCompleted: 0,
        totalSystems: processingRequest.systems_required.length
      });

      // Make processing request to AI Orchestration Engine
      const response = await this.makeRequest('/ai/orchestration/process-video', 'POST', processingRequest);
      
      if (response.success) {
        // Update job status
        this.updateJobStatus(jobId, 'completed', 100);
        
        return {
          success: true,
          jobId: jobId,
          processingTime: response.processing_time,
          systemsProcessed: response.systems_used?.length || 0,
          results: this.formatAIResults(response),
          performanceMetrics: response.performance_metrics
        };
      } else {
        throw new Error(response.error_messages?.join(', ') || 'AI processing failed');
      }
      
    } catch (error) {
      console.error(`[AIConnector] Job ${jobId} failed:`, error);
      
      // Update job status to failed
      this.updateJobStatus(jobId, 'failed', null, error.message);
      
      return {
        success: false,
        jobId: jobId,
        error: error.message,
        systemsProcessed: 0
      };
    } finally {
      // Clean up completed job after delay
      setTimeout(() => {
        this.activeJobs.delete(jobId);
      }, 60000); // Keep for 1 minute for status queries
    }
  }

  /**
   * Process multiple videos concurrently
   */
  async processBatch(videosData, batchConfig) {
    try {
      console.log(`[AIConnector] Processing batch of ${videosData.length} videos`);
      
      const batchId = this.generateJobId();
      const maxConcurrent = batchConfig.concurrentLimit || this.config.maxConcurrentJobs;
      const results = [];
      
      // Process videos in concurrent batches
      for (let i = 0; i < videosData.length; i += maxConcurrent) {
        const batch = videosData.slice(i, i + maxConcurrent);
        
        // Create processing promises for current batch
        const batchPromises = batch.map(videoData => 
          this.processVideo(videoData, batchConfig)
        );
        
        // Wait for current batch to complete
        const batchResults = await Promise.allSettled(batchPromises);
        results.push(...batchResults);
        
        // Small delay between batches to prevent overwhelming the system
        if (i + maxConcurrent < videosData.length) {
          await this.delay(2000);
        }
      }
      
      // Process results
      const successful = results.filter(r => r.status === 'fulfilled' && r.value.success);
      const failed = results.filter(r => r.status === 'rejected' || !r.value.success);
      
      return {
        success: true,
        batchId: batchId,
        totalVideos: videosData.length,
        successfulVideos: successful.length,
        failedVideos: failed.length,
        results: results.map(r => r.status === 'fulfilled' ? r.value : { success: false, error: r.reason }),
        summary: this.generateBatchSummary(results)
      };
      
    } catch (error) {
      console.error('[AIConnector] Batch processing failed:', error);
      return {
        success: false,
        error: error.message,
        totalVideos: videosData.length,
        successfulVideos: 0,
        failedVideos: videosData.length
      };
    }
  }

  /**
   * Build processing request for AI Orchestration Engine
   */
  buildProcessingRequest(videoData, processingConfig, jobId) {
    // Determine required systems based on AI options
    const requiredSystems = this.determineRequiredSystems(processingConfig.aiOptions || {});
    
    return {
      request_id: jobId,
      video_path: videoData.filePath || videoData.video_path,
      platform_target: processingConfig.platforms?.[0] || 'youtube',
      priority: this.mapPriority(processingConfig.priority || 'normal'),
      systems_required: requiredSystems,
      user_preferences: {
        user_id: processingConfig.userId,
        platforms: processingConfig.platforms || ['youtube'],
        audience_type: processingConfig.audienceType || 'general',
        content_category: processingConfig.contentCategory || 'general'
      },
      processing_config: {
        enable_progress_tracking: this.config.enableProgressTracking,
        target_duration: processingConfig.targetDuration || 30.0,
        viral_optimization: processingConfig.viralOptimization !== false,
        quality_threshold: processingConfig.qualityThreshold || 0.7,
        max_clips: processingConfig.maxClips || 5,
        engagement_focus: processingConfig.engagementFocus || 'high',
        platforms: processingConfig.platforms || ['youtube'],
        detailed_analysis: processingConfig.detailedAnalysis !== false,
        performance_monitoring: true,
        batch_processing: processingConfig.batchProcessing || false
      }
    };
  }

  /**
   * Determine required AI systems based on processing options
   */
  determineRequiredSystems(aiOptions) {
    const systems = new Set();
    
    // Always include core systems
    systems.add('intake');
    
    // Add systems based on options
    Object.entries(aiOptions).forEach(([option, enabled]) => {
      if (enabled && this.config.systemMapping[option]) {
        this.config.systemMapping[option].forEach(system => systems.add(system));
      }
    });
    
    // Ensure we have minimum essential systems
    const essentialSystems = ['clip_selection', 'quality_prediction', 'viral_intelligence'];
    essentialSystems.forEach(system => systems.add(system));
    
    return Array.from(systems);
  }

  /**
   * Map priority levels to AI orchestration engine format
   */
  mapPriority(priority) {
    const priorityMap = {
      'low': 'LOW',
      'normal': 'MEDIUM',
      'high': 'HIGH',
      'critical': 'CRITICAL'
    };
    
    return priorityMap[priority] || 'MEDIUM';
  }

  /**
   * Format AI results for frontend consumption
   */
  formatAIResults(response) {
    return {
      // Overall scores
      overallViralScore: response.overall_viral_score || 0,
      platformScores: response.platform_scores || {},
      processingTime: response.processing_time || 0,
      
      // System-specific results
      systemResults: {
        intake: this.formatSystemResult(response.intake_results, 'intake'),
        clipSelection: this.formatSystemResult(response.clip_selection_results, 'clip_selection'),
        faceEmotion: this.formatSystemResult(response.face_emotion_results, 'face_emotion'),
        transcription: this.formatSystemResult(response.transcription_results, 'transcription'),
        patternRecognition: this.formatSystemResult(response.pattern_recognition_results, 'pattern_recognition'),
        audioIntelligence: this.formatSystemResult(response.audio_intelligence_results, 'audio_intelligence'),
        visualLearning: this.formatSystemResult(response.visual_learning_results, 'visual_learning'),
        qualityPrediction: this.formatSystemResult(response.quality_prediction_results, 'quality_prediction'),
        platformIntelligence: this.formatSystemResult(response.platform_intelligence_results, 'platform_intelligence'),
        viralIntelligence: this.formatSystemResult(response.viral_intelligence_results, 'viral_intelligence')
      },
      
      // Recommendations and insights
      optimizationRecommendations: response.optimization_recommendations || [],
      errorMessages: response.error_messages || [],
      
      // Performance metrics
      performanceMetrics: {
        systemsProcessed: this.countProcessedSystems(response),
        totalProcessingTime: response.processing_time || 0,
        averageSystemTime: this.calculateAverageSystemTime(response),
        successRate: this.calculateSuccessRate(response)
      }
    };
  }

  /**
   * Format individual system result
   */
  formatSystemResult(result, systemType) {
    if (!result) return null;
    
    return {
      systemType: systemType,
      success: !!result,
      confidence: result.confidence || 0.7,
      processingTime: result.processing_time || 0,
      data: result,
      // Extract key metrics based on system type
      keyMetrics: this.extractKeyMetrics(result, systemType)
    };
  }

  /**
   * Extract key metrics from system results
   */
  extractKeyMetrics(result, systemType) {
    if (!result) return {};
    
    switch (systemType) {
      case 'clip_selection':
        return {
          clipsCount: result.clips?.length || 0,
          bestClipScore: Math.max(...(result.clips?.map(c => c.score) || [0])),
          averageClipScore: this.calculateAverage(result.clips?.map(c => c.score) || [])
        };
        
      case 'face_emotion':
        return {
          emotionsDetected: Object.keys(result.emotions || {}).length,
          dominantEmotion: this.getDominantEmotion(result.emotions || {}),
          engagementScore: result.engagement_score || 0
        };
        
      case 'viral_intelligence':
        return {
          viralScore: result.viral_score || 0,
          trendAlignment: result.trend_alignment || 0,
          viralFactors: result.factors?.length || 0
        };
        
      case 'quality_prediction':
        return {
          overallScore: result.overall_score || 0,
          technicalScore: result.technical_score || 0,
          contentScore: result.content_score || 0
        };
        
      case 'audio_intelligence':
        return {
          audioQuality: result.audio_quality_score || 0,
          viralPotential: result.viral_potential || 0,
          enhancementSuggestions: result.enhancement_suggestions?.length || 0
        };
        
      default:
        return {
          score: result.score || result.confidence || 0,
          dataSize: Object.keys(result).length
        };
    }
  }

  /**
   * Get job status for monitoring
   */
  getJobStatus(jobId) {
    return this.activeJobs.get(jobId) || null;
  }

  /**
   * Get all active jobs status
   */
  getAllActiveJobs() {
    return Array.from(this.activeJobs.values());
  }

  /**
   * Update job status
   */
  updateJobStatus(jobId, status, progress = null, error = null) {
    const job = this.activeJobs.get(jobId);
    if (job) {
      job.status = status;
      job.lastUpdated = new Date();
      
      if (progress !== null) {
        job.progress = progress;
      }
      
      if (error) {
        job.error = error;
      }
      
      if (status === 'completed' || status === 'failed') {
        job.endTime = new Date();
        job.totalTime = job.endTime - job.startTime;
      }
    }
  }

  /**
   * Generate batch summary from results
   */
  generateBatchSummary(results) {
    const successful = results.filter(r => r.status === 'fulfilled' && r.value.success);
    const failed = results.filter(r => r.status === 'rejected' || !r.value.success);
    
    const totalProcessingTime = successful.reduce((sum, r) => 
      sum + (r.value.processingTime || 0), 0
    );
    
    const avgViralScore = successful.length > 0 
      ? successful.reduce((sum, r) => sum + (r.value.results?.overallViralScore || 0), 0) / successful.length
      : 0;
    
    return {
      totalVideos: results.length,
      successfulVideos: successful.length,
      failedVideos: failed.length,
      successRate: (successful.length / results.length) * 100,
      totalProcessingTime: totalProcessingTime,
      averageProcessingTime: successful.length > 0 ? totalProcessingTime / successful.length : 0,
      averageViralScore: avgViralScore,
      topRecommendations: this.aggregateRecommendations(successful)
    };
  }

  /**
   * Aggregate recommendations across all videos
   */
  aggregateRecommendations(successfulResults) {
    const allRecommendations = [];
    
    successfulResults.forEach(result => {
      if (result.value.results?.optimizationRecommendations) {
        allRecommendations.push(...result.value.results.optimizationRecommendations);
      }
    });
    
    // Count frequency and return top 5
    const recommendationCounts = {};
    allRecommendations.forEach(rec => {
      recommendationCounts[rec] = (recommendationCounts[rec] || 0) + 1;
    });
    
    return Object.entries(recommendationCounts)
      .sort(([,a], [,b]) => b - a)
      .slice(0, 5)
      .map(([rec, count]) => ({ recommendation: rec, frequency: count }));
  }

  /**
   * Utility methods
   */
  generateJobId() {
    return `job_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  async delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  calculateAverage(numbers) {
    return numbers.length > 0 ? numbers.reduce((sum, n) => sum + n, 0) / numbers.length : 0;
  }

  getDominantEmotion(emotions) {
    return Object.entries(emotions).reduce((a, b) => emotions[a] > emotions[b] ? a : b, 'neutral');
  }

  countProcessedSystems(response) {
    const systemFields = [
      'intake_results', 'clip_selection_results', 'face_emotion_results',
      'transcription_results', 'pattern_recognition_results', 'audio_intelligence_results',
      'visual_learning_results', 'quality_prediction_results', 'platform_intelligence_results',
      'viral_intelligence_results'
    ];
    
    return systemFields.filter(field => response[field]).length;
  }

  calculateAverageSystemTime(response) {
    const systemCount = this.countProcessedSystems(response);
    return systemCount > 0 ? (response.processing_time || 0) / systemCount : 0;
  }

  calculateSuccessRate(response) {
    const totalSystems = response.systems_required?.length || 10;
    const successfulSystems = this.countProcessedSystems(response);
    return (successfulSystems / totalSystems) * 100;
  }

  /**
   * Make HTTP request to AI Orchestration Engine
   */
  async makeRequest(endpoint, method = 'GET', data = null) {
    const url = `${this.config.aiOrchestratorUrl}${endpoint}`;
    
    for (let attempt = 1; attempt <= this.config.retryAttempts; attempt++) {
      try {
        const requestOptions = {
          method: method,
          headers: {
            'Content-Type': 'application/json',
          },
          timeout: this.config.timeout
        };
        
        if (data) {
          requestOptions.body = JSON.stringify(data);
        }
        
        const response = await fetch(url, requestOptions);
        
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        return await response.json();
        
      } catch (error) {
        console.error(`[AIConnector] Request attempt ${attempt} failed:`, error);
        
        if (attempt === this.config.retryAttempts) {
          throw error;
        }
        
        // Wait before retry
        await this.delay(this.config.retryDelay * attempt);
      }
    }
  }

  /**
   * Health check for AI systems
   */
  async healthCheck() {
    try {
      const response = await this.makeRequest('/health', 'GET');
      return {
        success: true,
        status: 'healthy',
        timestamp: new Date().toISOString(),
        details: response
      };
    } catch (error) {
      return {
        success: false,
        status: 'unhealthy',
        timestamp: new Date().toISOString(),
        error: error.message
      };
    }
  }

  /**
   * Cleanup resources
   */
  cleanup() {
    this.activeJobs.clear();
    this.systemStatus.clear();
    this.jobQueue = [];
    console.log('[AIConnector] Cleanup completed');
  }
}

export default AISystemConnector;
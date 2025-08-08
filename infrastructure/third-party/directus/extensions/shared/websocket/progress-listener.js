/**
 * Progress Listener for Batch Processing Updates
 * Client-side listener for real-time batch and video processing progress
 * 
 * Features:
 * - Event-driven progress updates
 * - Data transformation and normalization
 * - Automatic reconnection and error handling
 * - Extensible event handling system
 * - Performance optimized for high-frequency updates
 */

import { getWebSocketConnection } from './connection-manager.js';

/**
 * Progress event types matching server-side definitions
 */
export const ProgressEventTypes = {
  // Batch events
  BATCH_CREATED: 'batch_created',
  BATCH_STARTED: 'batch_started',
  BATCH_PROGRESS: 'batch_progress', 
  BATCH_COMPLETED: 'batch_completed',
  BATCH_FAILED: 'batch_failed',
  BATCH_PAUSED: 'batch_paused',
  BATCH_RESUMED: 'batch_resumed',
  BATCH_CANCELLED: 'batch_cancelled',
  
  // Video events
  VIDEO_QUEUED: 'video_queued',
  VIDEO_STARTED: 'video_started',
  VIDEO_PROGRESS: 'video_progress',
  VIDEO_COMPLETED: 'video_completed',
  VIDEO_FAILED: 'video_failed',
  VIDEO_SKIPPED: 'video_skipped',
  
  // AI system events
  AI_SYSTEM_STARTED: 'ai_system_started',
  AI_SYSTEM_PROGRESS: 'ai_system_progress',
  AI_SYSTEM_COMPLETED: 'ai_system_completed',
  AI_SYSTEM_FAILED: 'ai_system_failed',
  
  // System events
  CONNECTION_STATUS: 'connection_status',
  SYSTEM_STATUS: 'system_status',
  ERROR_NOTIFICATION: 'error_notification',
  RESOURCE_STATUS: 'resource_status'
};

/**
 * Progress Listener Class
 */
export class ProgressListener extends EventTarget {
  constructor(options = {}) {
    super();
    
    this.options = {
      endpoint: 'batch-progress',
      autoConnect: true,
      bufferSize: 100,
      dedupWindow: 1000, // ms
      ...options
    };
    
    // Connection management
    this.connection = null;
    this.isInitialized = false;
    
    // Event handling
    this.eventHandlers = new Map();
    this.eventBuffer = [];
    this.lastEventTimes = new Map(); // For deduplication
    
    // State tracking
    this.state = {
      batches: new Map(),
      videos: new Map(),
      aiSystems: new Map(),
      systemStatus: null,
      connectionStatus: 'disconnected'
    };
    
    // Performance tracking
    this.stats = {
      eventsReceived: 0,
      eventsProcessed: 0,
      eventsDropped: 0,
      startTime: new Date()
    };
    
    if (this.options.autoConnect) {
      this.initialize();
    }
  }
  
  /**
   * Initialize the progress listener
   */
  async initialize() {
    if (this.isInitialized) {
      return;
    }
    
    try {
      console.log('[ProgressListener] Initializing...');
      
      // Get WebSocket connection
      this.connection = await getWebSocketConnection(this.options.endpoint, {
        heartbeatInterval: 30000,
        maxReconnectAttempts: 10
      });
      
      // Setup connection event handlers
      this.setupConnectionHandlers();
      
      // Subscribe to all progress events
      this.subscribeToProgressEvents();
      
      this.isInitialized = true;
      console.log('[ProgressListener] Initialized successfully');
      
    } catch (error) {
      console.error('[ProgressListener] Initialization failed:', error);
      throw error;
    }
  }
  
  /**
   * Setup connection event handlers
   */
  setupConnectionHandlers() {
    this.connection.addEventListener('connected', () => {
      this.state.connectionStatus = 'connected';
      this.dispatchEvent(new CustomEvent('connection:connected'));
    });
    
    this.connection.addEventListener('disconnected', () => {
      this.state.connectionStatus = 'disconnected';
      this.dispatchEvent(new CustomEvent('connection:disconnected'));
    });
    
    this.connection.addEventListener('reconnecting', (event) => {
      this.state.connectionStatus = 'reconnecting';
      this.dispatchEvent(new CustomEvent('connection:reconnecting', {
        detail: event.detail
      }));
    });
    
    this.connection.addEventListener('error', (event) => {
      console.error('[ProgressListener] Connection error:', event.detail);
      this.dispatchEvent(new CustomEvent('connection:error', {
        detail: event.detail
      }));
    });
    
    this.connection.addEventListener('message', (event) => {
      this.handleMessage(event.detail.message);
    });
  }
  
  /**
   * Subscribe to all progress event types
   */
  subscribeToProgressEvents() {
    const eventTypes = Object.values(ProgressEventTypes);
    
    for (const eventType of eventTypes) {
      this.connection.subscribe(eventType, (payload) => {
        this.handleProgressEvent(eventType, payload);
      });
    }
  }
  
  /**
   * Handle incoming progress events
   */
  handleProgressEvent(eventType, payload) {
    try {
      this.stats.eventsReceived++;
      
      // Check for duplicate events within dedup window
      if (this.isDuplicateEvent(eventType, payload)) {
        this.stats.eventsDropped++;
        return;
      }
      
      // Process the event
      this.processProgressEvent(eventType, payload);
      
      // Update last event time for deduplication
      this.updateLastEventTime(eventType, payload);
      
      // Buffer the event
      this.bufferEvent(eventType, payload);
      
      this.stats.eventsProcessed++;
      
    } catch (error) {
      console.error('[ProgressListener] Error handling progress event:', error);
    }
  }
  
  /**
   * Process progress event and update state
   */
  processProgressEvent(eventType, payload) {
    const timestamp = new Date();
    
    switch (eventType) {
      case ProgressEventTypes.BATCH_PROGRESS:
      case ProgressEventTypes.BATCH_STARTED:
      case ProgressEventTypes.BATCH_COMPLETED:
      case ProgressEventTypes.BATCH_FAILED:
      case ProgressEventTypes.BATCH_PAUSED:
      case ProgressEventTypes.BATCH_RESUMED:
      case ProgressEventTypes.BATCH_CANCELLED:
        this.handleBatchEvent(eventType, payload, timestamp);
        break;
        
      case ProgressEventTypes.VIDEO_PROGRESS:
      case ProgressEventTypes.VIDEO_STARTED:
      case ProgressEventTypes.VIDEO_COMPLETED:
      case ProgressEventTypes.VIDEO_FAILED:
        this.handleVideoEvent(eventType, payload, timestamp);
        break;
        
      case ProgressEventTypes.AI_SYSTEM_STARTED:
      case ProgressEventTypes.AI_SYSTEM_PROGRESS:
      case ProgressEventTypes.AI_SYSTEM_COMPLETED:
      case ProgressEventTypes.AI_SYSTEM_FAILED:
        this.handleAISystemEvent(eventType, payload, timestamp);
        break;
        
      case ProgressEventTypes.SYSTEM_STATUS:
        this.handleSystemStatusEvent(payload, timestamp);
        break;
        
      case ProgressEventTypes.CONNECTION_STATUS:
        this.handleConnectionStatusEvent(payload, timestamp);
        break;
        
      case ProgressEventTypes.ERROR_NOTIFICATION:
        this.handleErrorEvent(payload, timestamp);
        break;
    }
    
    // Dispatch custom event for listeners
    this.dispatchEvent(new CustomEvent(eventType, {
      detail: { payload, timestamp }
    }));
  }
  
  /**
   * Handle batch-level events
   */
  handleBatchEvent(eventType, payload, timestamp) {
    const batchId = payload.batchId || payload.batch_id;
    if (!batchId) return;
    
    // Get or create batch state
    let batchState = this.state.batches.get(batchId) || {
      id: batchId,
      status: 'unknown',
      progress: 0,
      videos: new Map(),
      createdAt: timestamp,
      updatedAt: timestamp
    };
    
    // Update batch state based on event type
    switch (eventType) {
      case ProgressEventTypes.BATCH_STARTED:
        batchState.status = 'processing';
        batchState.startedAt = timestamp;
        break;
        
      case ProgressEventTypes.BATCH_PROGRESS:
        batchState.status = payload.status || 'processing';
        batchState.progress = payload.progress || payload.progress_percentage || 0;
        batchState.videoCount = payload.videoCount || payload.total_videos || 0;
        batchState.completedVideos = payload.completedVideos || payload.completed_videos || 0;
        batchState.processingVideos = payload.processingVideos || payload.processing_videos || 0;
        batchState.failedVideos = payload.failedVideos || payload.failed_videos || 0;
        
        // Handle individual video updates within batch
        if (payload.processingDetails || payload.video_updates) {
          const videoUpdates = payload.processingDetails || payload.video_updates || [];
          for (const videoUpdate of videoUpdates) {
            this.updateVideoInBatch(batchId, videoUpdate, timestamp);
          }
        }
        break;
        
      case ProgressEventTypes.BATCH_COMPLETED:
        batchState.status = 'completed';
        batchState.progress = 100;
        batchState.completedAt = timestamp;
        break;
        
      case ProgressEventTypes.BATCH_FAILED:
        batchState.status = 'failed';
        batchState.errorMessage = payload.error_message || payload.errorMessage;
        batchState.failedAt = timestamp;
        break;
        
      case ProgressEventTypes.BATCH_PAUSED:
        batchState.status = 'paused';
        batchState.pausedAt = timestamp;
        break;
        
      case ProgressEventTypes.BATCH_RESUMED:
        batchState.status = 'processing';
        batchState.resumedAt = timestamp;
        break;
        
      case ProgressEventTypes.BATCH_CANCELLED:
        batchState.status = 'cancelled';
        batchState.cancelledAt = timestamp;
        break;
    }
    
    batchState.updatedAt = timestamp;
    this.state.batches.set(batchId, batchState);
    
    // Dispatch batch-specific event
    this.dispatchEvent(new CustomEvent('batch:updated', {
      detail: { batchId, batchState, eventType }
    }));
  }
  
  /**
   * Handle video-level events
   */
  handleVideoEvent(eventType, payload, timestamp) {
    const videoId = payload.videoId || payload.video_id;
    const batchId = payload.batchId || payload.batch_id;
    if (!videoId) return;
    
    // Get or create video state
    let videoState = this.state.videos.get(videoId) || {
      id: videoId,
      batchId: batchId,
      status: 'unknown',
      progress: 0,
      createdAt: timestamp,
      updatedAt: timestamp
    };
    
    // Update video state
    switch (eventType) {
      case ProgressEventTypes.VIDEO_STARTED:
        videoState.status = 'processing';
        videoState.startedAt = timestamp;
        break;
        
      case ProgressEventTypes.VIDEO_PROGRESS:
        videoState.status = payload.status || 'processing';
        videoState.progress = payload.progress || payload.progress_percentage || 0;
        videoState.currentAISystem = payload.currentAiSystem || payload.current_ai_system;
        videoState.completedAISystems = payload.completedAiSystems || payload.completed_ai_systems || [];
        break;
        
      case ProgressEventTypes.VIDEO_COMPLETED:
        videoState.status = 'completed';
        videoState.progress = 100;
        videoState.completedAt = timestamp;
        videoState.clipsGenerated = payload.clipsGenerated || payload.clips_generated || 0;
        break;
        
      case ProgressEventTypes.VIDEO_FAILED:
        videoState.status = 'failed';
        videoState.errorMessage = payload.errorMessage || payload.error_message;
        videoState.failedAt = timestamp;
        break;
    }
    
    videoState.updatedAt = timestamp;
    this.state.videos.set(videoId, videoState);
    
    // Also update video in batch state if applicable
    if (batchId) {
      this.updateVideoInBatch(batchId, videoState, timestamp);
    }
    
    // Dispatch video-specific event
    this.dispatchEvent(new CustomEvent('video:updated', {
      detail: { videoId, videoState, eventType }
    }));
  }
  
  /**
   * Handle AI system-level events
   */
  handleAISystemEvent(eventType, payload, timestamp) {
    const aiSystemName = payload.aiSystemName || payload.ai_system_name;
    const videoId = payload.videoId || payload.video_id;
    const batchId = payload.batchId || payload.batch_id;
    
    if (!aiSystemName || !videoId) return;
    
    const systemKey = `${aiSystemName}:${videoId}`;
    
    // Get or create AI system state
    let systemState = this.state.aiSystems.get(systemKey) || {
      aiSystemName,
      videoId,
      batchId,
      status: 'unknown',
      progress: 0,
      createdAt: timestamp,
      updatedAt: timestamp
    };
    
    // Update system state
    switch (eventType) {
      case ProgressEventTypes.AI_SYSTEM_STARTED:
        systemState.status = 'processing';
        systemState.startedAt = timestamp;
        break;
        
      case ProgressEventTypes.AI_SYSTEM_PROGRESS:
        systemState.status = payload.status || 'processing';
        systemState.progress = payload.progress || payload.progress_percentage || 0;
        systemState.processingStep = payload.processingStep || payload.processing_step;
        break;
        
      case ProgressEventTypes.AI_SYSTEM_COMPLETED:
        systemState.status = 'completed';
        systemState.progress = 100;
        systemState.completedAt = timestamp;
        systemState.resultData = payload.resultData || payload.result_data;
        break;
        
      case ProgressEventTypes.AI_SYSTEM_FAILED:
        systemState.status = 'failed';
        systemState.errorMessage = payload.errorMessage || payload.error_message;
        systemState.failedAt = timestamp;
        break;
    }
    
    systemState.updatedAt = timestamp;
    this.state.aiSystems.set(systemKey, systemState);
    
    // Dispatch AI system-specific event
    this.dispatchEvent(new CustomEvent('ai_system:updated', {
      detail: { aiSystemName, videoId, systemState, eventType }
    }));
  }
  
  /**
   * Handle system status events
   */
  handleSystemStatusEvent(payload, timestamp) {
    this.state.systemStatus = {
      ...payload,
      updatedAt: timestamp
    };
    
    this.dispatchEvent(new CustomEvent('system:status_updated', {
      detail: { systemStatus: this.state.systemStatus }
    }));
  }
  
  /**
   * Handle connection status events
   */
  handleConnectionStatusEvent(payload, timestamp) {
    this.state.connectionStatus = payload.status || 'unknown';
    
    this.dispatchEvent(new CustomEvent('connection:status_updated', {
      detail: { status: this.state.connectionStatus, payload }
    }));
  }
  
  /**
   * Handle error events
   */
  handleErrorEvent(payload, timestamp) {
    const error = {
      ...payload,
      timestamp
    };
    
    this.dispatchEvent(new CustomEvent('error:notification', {
      detail: { error }
    }));
  }
  
  /**
   * Update video within batch state
   */
  updateVideoInBatch(batchId, videoData, timestamp) {
    const batchState = this.state.batches.get(batchId);
    if (batchState) {
      batchState.videos.set(videoData.id || videoData.videoId || videoData.video_id, {
        ...videoData,
        updatedAt: timestamp
      });
      batchState.updatedAt = timestamp;
    }
  }
  
  /**
   * Check if event is duplicate within dedup window
   */
  isDuplicateEvent(eventType, payload) {
    const key = this.getEventKey(eventType, payload);
    const lastTime = this.lastEventTimes.get(key);
    
    if (lastTime && (Date.now() - lastTime) < this.options.dedupWindow) {
      return true;
    }
    
    return false;
  }
  
  /**
   * Update last event time for deduplication
   */
  updateLastEventTime(eventType, payload) {
    const key = this.getEventKey(eventType, payload);
    this.lastEventTimes.set(key, Date.now());
  }
  
  /**
   * Get unique key for event deduplication
   */
  getEventKey(eventType, payload) {
    const id = payload.batchId || payload.batch_id || 
              payload.videoId || payload.video_id ||
              payload.aiSystemName || payload.ai_system_name ||
              'system';
    return `${eventType}:${id}`;
  }
  
  /**
   * Buffer event for replay/history
   */
  bufferEvent(eventType, payload) {
    const event = {
      type: eventType,
      payload,
      timestamp: new Date()
    };
    
    this.eventBuffer.push(event);
    
    // Trim buffer if too large
    if (this.eventBuffer.length > this.options.bufferSize) {
      this.eventBuffer.shift();
    }
  }
  
  /**
   * Get current state
   */
  getState() {
    return {
      batches: Object.fromEntries(this.state.batches),
      videos: Object.fromEntries(this.state.videos),
      aiSystems: Object.fromEntries(this.state.aiSystems),
      systemStatus: this.state.systemStatus,
      connectionStatus: this.state.connectionStatus
    };
  }
  
  /**
   * Get specific batch state
   */
  getBatchState(batchId) {
    return this.state.batches.get(batchId);
  }
  
  /**
   * Get specific video state
   */
  getVideoState(videoId) {
    return this.state.videos.get(videoId);
  }
  
  /**
   * Get videos for specific batch
   */
  getVideosForBatch(batchId) {
    const videos = [];
    for (const video of this.state.videos.values()) {
      if (video.batchId === batchId) {
        videos.push(video);
      }
    }
    return videos;
  }
  
  /**
   * Get AI systems for specific video
   */
  getAISystemsForVideo(videoId) {
    const systems = [];
    for (const [key, system] of this.state.aiSystems) {
      if (system.videoId === videoId) {
        systems.push(system);
      }
    }
    return systems;
  }
  
  /**
   * Get event buffer (for history/replay)
   */
  getEventBuffer() {
    return [...this.eventBuffer];
  }
  
  /**
   * Get statistics
   */
  getStats() {
    return {
      ...this.stats,
      uptime: Date.now() - this.stats.startTime.getTime(),
      bufferSize: this.eventBuffer.length,
      stateSize: {
        batches: this.state.batches.size,
        videos: this.state.videos.size,
        aiSystems: this.state.aiSystems.size
      }
    };
  }
  
  /**
   * Cleanup resources
   */
  destroy() {
    if (this.connection) {
      this.connection.disconnect();
      this.connection = null;
    }
    
    this.eventHandlers.clear();
    this.eventBuffer = [];
    this.lastEventTimes.clear();
    this.state.batches.clear();
    this.state.videos.clear();
    this.state.aiSystems.clear();
    
    this.isInitialized = false;
  }
}

// Global singleton instance
let progressListenerInstance = null;

/**
 * Get global progress listener instance
 */
export function getProgressListener(options = {}) {
  if (!progressListenerInstance) {
    progressListenerInstance = new ProgressListener(options);
  }
  return progressListenerInstance;
}

/**
 * Destroy global progress listener
 */
export function destroyProgressListener() {
  if (progressListenerInstance) {
    progressListenerInstance.destroy();
    progressListenerInstance = null;
  }
}

export default ProgressListener;
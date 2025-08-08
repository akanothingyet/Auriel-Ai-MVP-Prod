<template>
  <div class="video-progress-card" :class="[video.status, { 'compact': compact }]">
    <!-- Video Header -->
    <div class="video-header">
      <div class="video-thumbnail" v-if="!compact && video.thumbnail">
        <img 
          :src="getThumbnailUrl(video.thumbnail)" 
          :alt="video.title || 'Video thumbnail'"
          @error="onThumbnailError"
        />
        <div class="video-overlay">
          <div class="video-duration" v-if="video.duration">
            {{ formatDuration(video.duration) }}
          </div>
          <div class="video-status-badge" :class="video.status">
            <v-icon size="small">{{ getStatusIcon(video.status) }}</v-icon>
          </div>
        </div>
      </div>
      
      <div class="video-info">
        <h4 class="video-title">
          {{ video.title || `Video #${video.id}` }}
        </h4>
        
        <div class="video-meta">
          <v-chip 
            :color="getStatusColor(video.status)" 
            size="small"
            class="status-chip"
          >
            <v-icon left size="small">{{ getStatusIcon(video.status) }}</v-icon>
            {{ video.status }}
          </v-chip>
          
          <span class="meta-separator">•</span>
          <span class="processing-time" v-if="video.processing_start_time">
            {{ formatProcessingTime(video.processing_start_time) }}
          </span>
          
          <span class="meta-separator" v-if="video.clips_generated">•</span>
          <span class="clips-count" v-if="video.clips_generated">
            {{ video.clips_generated }} clips
          </span>
        </div>
      </div>
      
      <div class="video-actions" v-if="!compact">
        <video-actions-menu 
          :video="video"
          @view-details="$emit('view-details', video)"
          @retry="$emit('retry', video)"
          @cancel="$emit('cancel', video)"
        />
      </div>
    </div>

    <!-- Progress Section -->
    <div class="progress-section" v-if="showProgress">
      <div class="progress-header">
        <div class="progress-info">
          <span class="progress-percentage">{{ Math.round(video.progress || 0) }}%</span>
          <span class="progress-eta" v-if="video.estimated_completion_time">
            ETA: {{ formatETA(video.estimated_completion_time) }}
          </span>
        </div>
        
        <div class="current-system" v-if="video.current_ai_system">
          <ai-system-chip 
            :system="{ name: video.current_ai_system }"
            size="x-small"
            :show-progress="true"
          />
        </div>
      </div>

      <v-progress-linear 
        :model-value="video.progress || 0"
        :color="getProgressColor(video.status)"
        height="6"
        rounded
        class="video-progress-bar"
        :striped="video.status === 'processing'"
        :active="video.status === 'processing'"
      />
    </div>

    <!-- AI Systems Pipeline -->
    <div class="ai-pipeline-section" v-if="!compact && (video.completed_ai_systems || video.failed_ai_systems || video.current_ai_system)">
      <div class="pipeline-header">
        <v-icon size="small" color="primary">smart_toy</v-icon>
        <span class="section-label">AI Processing Pipeline</span>
      </div>
      
      <ai-systems-pipeline
        :completed="video.completed_ai_systems || []"
        :current="video.current_ai_system"
        :failed="video.failed_ai_systems || []"
        :compact="true"
      />
    </div>

    <!-- Error Details -->
    <div class="error-section" v-if="video.status === 'failed' && video.error_message">
      <div class="error-header">
        <v-icon size="small" color="red">error</v-icon>
        <span class="section-label error">Error Details</span>
      </div>
      
      <div class="error-content">
        <p class="error-message">{{ video.error_message }}</p>
        
        <div class="error-actions" v-if="!compact">
          <v-btn 
            size="small" 
            color="primary" 
            variant="outlined"
            @click="$emit('retry', video)"
          >
            <v-icon left size="small">refresh</v-icon>
            Retry
          </v-btn>
          
          <v-btn 
            size="small" 
            color="grey" 
            variant="text"
            @click="$emit('view-logs', video)"
          >
            <v-icon left size="small">article</v-icon>
            View Logs
          </v-btn>
        </div>
      </div>
    </div>

    <!-- Results Preview -->
    <div class="results-section" v-if="video.status === 'completed' && video.clips_generated && !compact">
      <div class="results-header">
        <v-icon size="small" color="green">check_circle</v-icon>
        <span class="section-label">Results</span>
      </div>
      
      <div class="results-content">
        <div class="results-stats">
          <div class="stat-item">
            <v-icon size="small" color="blue">content_cut</v-icon>
            <span>{{ video.clips_generated }} clips generated</span>
          </div>
          
          <div class="stat-item" v-if="video.viral_score">
            <v-icon size="small" color="orange">trending_up</v-icon>
            <span>{{ Math.round(video.viral_score * 100) }}% viral potential</span>
          </div>
        </div>
        
        <div class="results-actions">
          <v-btn 
            size="small" 
            color="primary"
            @click="$emit('view-clips', video)"
          >
            <v-icon left size="small">play_arrow</v-icon>
            View Clips
          </v-btn>
        </div>
      </div>
    </div>

    <!-- Loading Indicator -->
    <div class="loading-overlay" v-if="video.status === 'processing' && showLoadingOverlay">
      <v-progress-circular 
        indeterminate 
        size="20" 
        width="2"
        color="primary"
      />
    </div>
  </div>
</template>

<script>
import { formatDistanceToNow, format } from 'date-fns';

export default {
  name: 'VideoProgress',
  
  props: {
    video: {
      type: Object,
      required: true
    },
    compact: {
      type: Boolean,
      default: false
    },
    showProgress: {
      type: Boolean,
      default: true
    },
    showLoadingOverlay: {
      type: Boolean,
      default: false
    }
  },
  
  emits: [
    'view-details',
    'retry',
    'cancel',
    'view-logs',
    'view-clips'
  ],
  
  methods: {
    getStatusColor(status) {
      const colors = {
        'queued': 'grey',
        'processing': 'orange',
        'completed': 'green',
        'failed': 'red',
        'skipped': 'blue-grey'
      };
      return colors[status] || 'grey';
    },
    
    getStatusIcon(status) {
      const icons = {
        'queued': 'schedule',
        'processing': 'autorenew',
        'completed': 'check_circle',
        'failed': 'error',
        'skipped': 'skip_next'
      };
      return icons[status] || 'help';
    },
    
    getProgressColor(status) {
      if (status === 'failed') return 'red';
      if (status === 'completed') return 'green';
      return 'primary';
    },
    
    getThumbnailUrl(fileId) {
      if (!fileId) return null;
      return `/assets/${fileId}?width=120&height=68&fit=cover&quality=80`;
    },
    
    onThumbnailError(event) {
      // Hide broken image
      event.target.style.display = 'none';
    },
    
    formatDuration(seconds) {
      if (!seconds) return '0:00';
      const mins = Math.floor(seconds / 60);
      const secs = Math.floor(seconds % 60);
      return `${mins}:${secs.toString().padStart(2, '0')}`;
    },
    
    formatProcessingTime(startTime) {
      if (!startTime) return '';
      try {
        return formatDistanceToNow(new Date(startTime), { addSuffix: true });
      } catch {
        return '';
      }
    },
    
    formatETA(etaTime) {
      if (!etaTime) return '';
      try {
        return formatDistanceToNow(new Date(etaTime), { addSuffix: true });
      } catch {
        return '';
      }
    }
  }
};
</script>

<style scoped>
.video-progress-card {
  background: var(--background-page);
  border: 1px solid var(--border-normal);
  border-radius: 8px;
  padding: 16px;
  transition: all 0.2s ease;
  position: relative;
  min-height: 80px;
}

.video-progress-card:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.video-progress-card.compact {
  padding: 12px;
  min-height: 60px;
}

.video-progress-card.processing {
  border-left: 3px solid #ff9800;
}

.video-progress-card.completed {
  border-left: 3px solid #4caf50;
}

.video-progress-card.failed {
  border-left: 3px solid #f44336;
}

.video-progress-card.queued {
  border-left: 3px solid #9e9e9e;
}

/* Header */
.video-header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}

.video-thumbnail {
  position: relative;
  width: 60px;
  height: 34px;
  border-radius: 4px;
  overflow: hidden;
  background: var(--background-subdued);
  flex-shrink: 0;
}

.video-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.video-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(to bottom, transparent, rgba(0,0,0,0.6));
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  padding: 4px;
}

.video-duration {
  background: rgba(0, 0, 0, 0.8);
  color: white;
  font-size: 10px;
  padding: 1px 4px;
  border-radius: 2px;
}

.video-status-badge {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.video-status-badge.processing {
  background: #ff9800;
}

.video-status-badge.completed {
  background: #4caf50;
}

.video-status-badge.failed {
  background: #f44336;
}

.video-info {
  flex: 1;
  min-width: 0;
}

.video-title {
  font-size: 14px;
  font-weight: 500;
  margin: 0 0 4px 0;
  line-height: 1.3;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.video-meta {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--foreground-subdued);
  flex-wrap: wrap;
}

.status-chip {
  font-size: 10px !important;
  height: 18px !important;
}

.meta-separator {
  margin: 0 2px;
}

/* Progress Section */
.progress-section {
  margin-bottom: 12px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.progress-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.progress-percentage {
  font-size: 12px;
  font-weight: 600;
  color: var(--foreground);
}

.progress-eta {
  font-size: 10px;
  color: var(--foreground-subdued);
}

.current-system {
  font-size: 10px;
}

.video-progress-bar {
  margin-bottom: 4px;
}

/* AI Pipeline Section */
.ai-pipeline-section {
  margin-bottom: 12px;
}

.pipeline-header {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 6px;
}

.section-label {
  font-size: 11px;
  font-weight: 500;
  color: var(--foreground-subdued);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.section-label.error {
  color: #f44336;
}

/* Error Section */
.error-section {
  margin-bottom: 12px;
  padding: 8px;
  background: rgba(244, 67, 54, 0.05);
  border: 1px solid rgba(244, 67, 54, 0.2);
  border-radius: 4px;
}

.error-header {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 6px;
}

.error-message {
  font-size: 12px;
  color: var(--foreground);
  margin: 0 0 8px 0;
  line-height: 1.4;
}

.error-actions {
  display: flex;
  gap: 8px;
}

/* Results Section */
.results-section {
  margin-bottom: 12px;
  padding: 8px;
  background: rgba(76, 175, 80, 0.05);
  border: 1px solid rgba(76, 175, 80, 0.2);
  border-radius: 4px;
}

.results-header {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 6px;
}

.results-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.results-stats {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--foreground-subdued);
}

/* Loading Overlay */
.loading-overlay {
  position: absolute;
  top: 8px;
  right: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 50%;
}

/* Animations */
@keyframes processing-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.video-progress-card.processing .video-progress-bar {
  animation: processing-pulse 2s infinite;
}

/* Responsive */
@media (max-width: 768px) {
  .video-header {
    flex-wrap: wrap;
  }
  
  .video-actions {
    width: 100%;
    margin-top: 8px;
  }
  
  .progress-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  
  .results-content {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
}

/* Compact mode adjustments */
.video-progress-card.compact .video-header {
  margin-bottom: 8px;
}

.video-progress-card.compact .video-title {
  font-size: 13px;
}

.video-progress-card.compact .video-meta {
  font-size: 10px;
}

.video-progress-card.compact .progress-section {
  margin-bottom: 8px;
}
</style>
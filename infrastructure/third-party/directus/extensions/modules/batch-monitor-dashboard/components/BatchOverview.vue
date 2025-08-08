<template>
  <div class="batch-overview-card" :class="[batch.status, { 'has-errors': hasErrors }]" @click="$emit('click')">
    <!-- Batch Header -->
    <div class="batch-header">
      <div class="batch-info">
        <h3 class="batch-title">
          {{ batch.name || `Batch #${batch.id}` }}
          <v-chip 
            :color="getStatusColor(batch.status)" 
            size="small" 
            class="batch-status-chip"
          >
            <v-icon left size="small">{{ getStatusIcon(batch.status) }}</v-icon>
            {{ batch.status }}
          </v-chip>
        </h3>
        
        <div class="batch-meta">
          <span class="batch-date">{{ formatDate(batch.created_at) }}</span>
          <span class="batch-separator">•</span>
          <span class="video-count">{{ batch.video_count || 0 }} videos</span>
          <span v-if="batch.estimated_completion_time" class="batch-separator">•</span>
          <span v-if="batch.estimated_completion_time" class="estimated-time">
            ETA: {{ formatEstimatedTime(batch.estimated_completion_time) }}
          </span>
        </div>
      </div>
      
      <div class="batch-actions" @click.stop>
        <batch-actions-menu 
          :batch="batch"
          @pause="$emit('pause')"
          @resume="$emit('resume')"
          @cancel="$emit('cancel')"
          @view-details="$emit('click')"
        />
      </div>
    </div>

    <!-- Progress Section -->
    <div class="progress-section">
      <div class="progress-header">
        <div class="progress-info">
          <span class="progress-percentage">{{ Math.round(batch.progress || 0) }}%</span>
          <span class="progress-details">
            {{ getProcessedCount(batch) }}/{{ batch.video_count || 0 }} videos completed
          </span>
        </div>
        
        <div class="throughput-info" v-if="batch.current_throughput">
          <v-icon size="small" color="grey">speed</v-icon>
          <span>{{ batch.current_throughput.toFixed(1) }} videos/min</span>
        </div>
      </div>

      <v-progress-linear 
        :model-value="batch.progress || 0"
        :color="getProgressColor(batch.status)"
        height="8"
        rounded
        class="batch-progress-bar"
      >
        <template v-slot:default="{ value }">
          <div class="progress-segments" v-if="batch.video_count > 1">
            <div 
              v-for="(video, index) in getVideoSegments(batch)"
              :key="index"
              class="progress-segment"
              :class="video.status"
              :style="{ width: `${100 / batch.video_count}%` }"
              :title="getVideoTooltip(video)"
            ></div>
          </div>
        </template>
      </v-progress-linear>
    </div>

    <!-- Video Status Grid -->
    <div class="video-status-section" v-if="batch.videos && batch.videos.length > 0">
      <div class="video-status-header">
        <span class="section-label">Videos</span>
        <div class="status-counts">
          <div class="status-count processing" v-if="getVideoCount(batch, 'processing') > 0">
            <v-icon size="small" color="orange">autorenew</v-icon>
            <span>{{ getVideoCount(batch, 'processing') }}</span>
          </div>
          <div class="status-count completed" v-if="getVideoCount(batch, 'completed') > 0">
            <v-icon size="small" color="green">check_circle</v-icon>
            <span>{{ getVideoCount(batch, 'completed') }}</span>
          </div>
          <div class="status-count failed" v-if="getVideoCount(batch, 'failed') > 0">
            <v-icon size="small" color="red">error</v-icon>
            <span>{{ getVideoCount(batch, 'failed') }}</span>
          </div>
        </div>
      </div>

      <div class="video-grid">
        <video-status-indicator
          v-for="video in batch.videos.slice(0, maxVisibleVideos)"
          :key="video.id"
          :video="video"
          :show-details="false"
          @click="$emit('video-clicked', video)"
        />
        
        <div v-if="batch.videos.length > maxVisibleVideos" class="more-videos-indicator">
          <v-chip size="small" color="grey lighten-2">
            +{{ batch.videos.length - maxVisibleVideos }} more
          </v-chip>
        </div>
      </div>
    </div>

    <!-- Current AI Systems -->
    <div class="ai-systems-section" v-if="getCurrentAISystems(batch).length > 0">
      <div class="ai-systems-header">
        <v-icon size="small" color="primary">smart_toy</v-icon>
        <span class="section-label">Currently Processing</span>
      </div>
      
      <div class="ai-systems-list">
        <ai-system-chip
          v-for="system in getCurrentAISystems(batch).slice(0, 3)"
          :key="system.name"
          :system="system"
          size="small"
        />
        
        <v-chip 
          v-if="getCurrentAISystems(batch).length > 3"
          size="small" 
          color="grey lighten-2"
        >
          +{{ getCurrentAISystems(batch).length - 3 }} more
        </v-chip>
      </div>
    </div>

    <!-- Resource Utilization -->
    <div class="resource-section" v-if="batch.resource_utilization">
      <div class="resource-header">
        <v-icon size="small" color="blue">memory</v-icon>
        <span class="section-label">Resource Usage</span>
      </div>
      
      <resource-usage-mini
        :utilization="batch.resource_utilization"
        :compact="true"
      />
    </div>

    <!-- Error Summary -->
    <div class="error-section" v-if="hasErrors" @click.stop>
      <error-summary
        :batch="batch"
        :compact="true"
        @view-errors="$emit('view-errors', batch)"
      />
    </div>
  </div>
</template>

<script>
import { formatDistanceToNow, format } from 'date-fns';

export default {
  name: 'BatchOverview',
  
  props: {
    batch: {
      type: Object,
      required: true
    },
    maxVisibleVideos: {
      type: Number,
      default: 8
    },
    showDetails: {
      type: Boolean,
      default: true
    }
  },
  
  emits: [
    'click',
    'pause', 
    'resume',
    'cancel',
    'video-clicked',
    'view-errors'
  ],
  
  computed: {
    hasErrors() {
      return this.batch.status === 'failed' || 
             this.getVideoCount(this.batch, 'failed') > 0;
    }
  },
  
  methods: {
    getStatusColor(status) {
      const colors = {
        'queued': 'grey',
        'processing': 'orange',
        'completed': 'green', 
        'failed': 'red',
        'paused': 'blue',
        'cancelled': 'grey darken-2'
      };
      return colors[status] || 'grey';
    },
    
    getStatusIcon(status) {
      const icons = {
        'queued': 'schedule',
        'processing': 'autorenew',
        'completed': 'check_circle',
        'failed': 'error',
        'paused': 'pause_circle',
        'cancelled': 'cancel'
      };
      return icons[status] || 'help';
    },
    
    getProgressColor(status) {
      if (status === 'failed') return 'red';
      if (status === 'completed') return 'green';
      if (status === 'paused') return 'blue';
      return 'primary';
    },
    
    getProcessedCount(batch) {
      if (!batch.videos) return batch.completed_videos || 0;
      return batch.videos.filter(v => v.status === 'completed').length;
    },
    
    getVideoCount(batch, status) {
      if (!batch.videos) {
        switch (status) {
          case 'processing': return batch.processing_videos || 0;
          case 'completed': return batch.completed_videos || 0;
          case 'failed': return batch.failed_videos || 0;
          case 'queued': return batch.queued_videos || 0;
          default: return 0;
        }
      }
      return batch.videos.filter(v => v.status === status).length;
    },
    
    getVideoSegments(batch) {
      if (!batch.videos) {
        // Create dummy segments based on counts
        const segments = [];
        const total = batch.video_count || 0;
        const completed = batch.completed_videos || 0;
        const processing = batch.processing_videos || 0;
        const failed = batch.failed_videos || 0;
        const queued = total - completed - processing - failed;
        
        for (let i = 0; i < completed; i++) segments.push({ status: 'completed' });
        for (let i = 0; i < processing; i++) segments.push({ status: 'processing' });
        for (let i = 0; i < failed; i++) segments.push({ status: 'failed' });
        for (let i = 0; i < queued; i++) segments.push({ status: 'queued' });
        
        return segments;
      }
      
      return batch.videos;
    },
    
    getVideoTooltip(video) {
      if (video.title) {
        return `${video.title} - ${video.status}`;
      }
      return `Video ${video.id || 'Unknown'} - ${video.status}`;
    },
    
    getCurrentAISystems(batch) {
      if (!batch.videos) return [];
      
      const systems = [];
      for (const video of batch.videos) {
        if (video.status === 'processing' && video.current_ai_system) {
          systems.push({
            name: video.current_ai_system,
            videoId: video.id,
            displayName: this.getAISystemDisplayName(video.current_ai_system)
          });
        }
      }
      
      // Remove duplicates and return unique systems
      const uniqueSystems = systems.filter((system, index, self) => 
        index === self.findIndex(s => s.name === system.name)
      );
      
      return uniqueSystems;
    },
    
    getAISystemDisplayName(systemName) {
      const displayNames = {
        'intelligent_intake_system': 'Video Intake',
        'intelligent_clip_selector': 'Clip Selection',
        'intelligent_face_emotion_system': 'Emotion Analysis',
        'viral_prediction_engine': 'Viral Prediction',
        'content_moderation_system': 'Content Moderation',
        'audio_analysis_system': 'Audio Analysis',
        'visual_feature_extractor': 'Visual Features',
        'temporal_pattern_analyzer': 'Pattern Analysis',
        'engagement_predictor': 'Engagement Prediction',
        'trend_detector': 'Trend Detection'
      };
      
      return displayNames[systemName] || systemName.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    },
    
    formatDate(dateString) {
      if (!dateString) return '';
      try {
        return format(new Date(dateString), 'MMM d, HH:mm');
      } catch {
        return '';
      }
    },
    
    formatEstimatedTime(timeString) {
      if (!timeString) return '';
      try {
        return formatDistanceToNow(new Date(timeString), { addSuffix: true });
      } catch {
        return '';
      }
    }
  }
};
</script>

<style scoped>
.batch-overview-card {
  background: var(--background-page);
  border: 1px solid var(--border-normal);
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.batch-overview-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  border-color: var(--primary);
}

.batch-overview-card.processing {
  border-left: 4px solid #ff9800;
}

.batch-overview-card.completed {
  border-left: 4px solid #4caf50;
}

.batch-overview-card.failed,
.batch-overview-card.has-errors {
  border-left: 4px solid #f44336;
}

.batch-overview-card.paused {
  border-left: 4px solid #2196f3;
}

.batch-overview-card.cancelled {
  border-left: 4px solid #616161;
  opacity: 0.8;
}

/* Header */
.batch-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.batch-title {
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 4px 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.batch-status-chip {
  font-size: 11px !important;
  height: 20px !important;
}

.batch-meta {
  font-size: 12px;
  color: var(--foreground-subdued);
  display: flex;
  align-items: center;
  gap: 4px;
}

.batch-separator {
  margin: 0 4px;
}

/* Progress Section */
.progress-section {
  margin-bottom: 16px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.progress-percentage {
  font-weight: 600;
  font-size: 14px;
  color: var(--foreground);
}

.progress-details {
  font-size: 12px;
  color: var(--foreground-subdued);
  margin-left: 8px;
}

.throughput-info {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--foreground-subdued);
}

.batch-progress-bar {
  position: relative;
  margin-bottom: 4px;
}

.progress-segments {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  display: flex;
  border-radius: 4px;
  overflow: hidden;
}

.progress-segment {
  height: 100%;
  border-right: 1px solid rgba(255, 255, 255, 0.3);
}

.progress-segment:last-child {
  border-right: none;
}

.progress-segment.completed {
  background: rgba(76, 175, 80, 0.8);
}

.progress-segment.processing {
  background: rgba(255, 152, 0, 0.8);
  animation: pulse 2s infinite;
}

.progress-segment.failed {
  background: rgba(244, 67, 54, 0.8);
}

.progress-segment.queued {
  background: rgba(158, 158, 158, 0.4);
}

/* Video Status Section */
.video-status-section {
  margin-bottom: 16px;
}

.video-status-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.section-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--foreground-subdued);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.status-counts {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-count {
  display: flex;
  align-items: center;
  gap: 2px;
  font-size: 11px;
  color: var(--foreground-subdued);
}

.video-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}

.more-videos-indicator {
  margin-left: 4px;
}

/* AI Systems Section */
.ai-systems-section {
  margin-bottom: 12px;
}

.ai-systems-header {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 6px;
}

.ai-systems-list {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}

/* Resource Section */
.resource-section {
  margin-bottom: 12px;
}

.resource-header {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 6px;
}

/* Error Section */
.error-section {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border-subdued);
}

/* Animations */
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

/* Responsive */
@media (max-width: 768px) {
  .batch-overview-card {
    padding: 16px;
  }
  
  .batch-header {
    flex-direction: column;
    gap: 8px;
  }
  
  .progress-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  
  .video-status-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
}
</style>
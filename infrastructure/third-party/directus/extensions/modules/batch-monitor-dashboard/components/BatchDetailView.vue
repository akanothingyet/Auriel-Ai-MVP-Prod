<template>
  <div class="batch-detail-view">
    <!-- Header -->
    <div class="detail-header">
      <div class="header-nav">
        <v-btn
          @click="$emit('back')"
          icon
          size="small"
          color="grey"
        >
          <v-icon>arrow_back</v-icon>
        </v-btn>
        
        <div class="header-breadcrumb">
          <span class="breadcrumb-item" @click="$emit('back')">Batch Monitor</span>
          <v-icon size="small" color="grey">chevron_right</v-icon>
          <span class="breadcrumb-current">{{ batch.name || `Batch #${batch.id}` }}</span>
        </div>
      </div>
      
      <div class="header-actions">
        <batch-actions-menu
          :batch="batch"
          :detailed="true"
          @pause="$emit('pause', batch)"
          @resume="$emit('resume', batch)"
          @cancel="$emit('cancel', batch)"
          @export="$emit('export', batch)"
          @refresh="$emit('refresh')"
        />
      </div>
    </div>

    <!-- Batch Summary -->
    <div class="batch-summary">
      <div class="summary-cards">
        <div class="summary-card status">
          <div class="card-icon">
            <v-icon :color="getStatusColor(batch.status)" size="32">
              {{ getStatusIcon(batch.status) }}
            </v-icon>
          </div>
          <div class="card-content">
            <div class="card-label">Status</div>
            <div class="card-value">{{ batch.status }}</div>
            <div class="card-meta" v-if="batch.updated_at">
              Updated {{ formatRelativeTime(batch.updated_at) }}
            </div>
          </div>
        </div>
        
        <div class="summary-card progress">
          <div class="card-icon">
            <v-progress-circular
              :model-value="batch.progress || 0"
              :color="getProgressColor(batch.status)"
              size="32"
              width="3"
            >
              <span class="progress-text">{{ Math.round(batch.progress || 0) }}%</span>
            </v-progress-circular>
          </div>
          <div class="card-content">
            <div class="card-label">Progress</div>
            <div class="card-value">
              {{ getProcessedCount(batch) }}/{{ batch.video_count || 0 }} videos
            </div>
            <div class="card-meta" v-if="batch.estimated_completion_time">
              ETA: {{ formatRelativeTime(batch.estimated_completion_time) }}
            </div>
          </div>
        </div>
        
        <div class="summary-card duration">
          <div class="card-icon">
            <v-icon color="blue" size="32">schedule</v-icon>
          </div>
          <div class="card-content">
            <div class="card-label">Duration</div>
            <div class="card-value">{{ formatDuration(batch) }}</div>
            <div class="card-meta" v-if="batch.current_throughput">
              {{ batch.current_throughput.toFixed(1) }} videos/min
            </div>
          </div>
        </div>
        
        <div class="summary-card results">
          <div class="card-icon">
            <v-icon color="green" size="32">content_cut</v-icon>
          </div>
          <div class="card-content">
            <div class="card-label">Generated Clips</div>
            <div class="card-value">{{ getTotalClips(batch) }}</div>
            <div class="card-meta" v-if="getAverageViralScore(batch)">
              {{ getAverageViralScore(batch) }}% avg viral score
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Main Content -->
    <div class="detail-content">
      <!-- Video Processing List -->
      <div class="content-section videos-section">
        <div class="section-header">
          <h3>Video Processing Status</h3>
          <div class="section-controls">
            <v-select
              v-model="videoStatusFilter"
              :items="videoStatusOptions"
              label="Filter by Status"
              density="compact"
              variant="outlined"
              hide-details
              clearable
              style="min-width: 150px;"
            />
            
            <v-btn
              @click="refreshVideos"
              :loading="loadingVideos"
              color="primary"
              variant="outlined"
              size="small"
            >
              <v-icon left size="small">refresh</v-icon>
              Refresh
            </v-btn>
          </div>
        </div>
        
        <div class="videos-list">
          <video-progress
            v-for="video in filteredVideos"
            :key="video.id"
            :video="video"
            :show-progress="true"
            @view-details="viewVideoDetails"
            @retry="retryVideo"
            @cancel="cancelVideo"
            @view-clips="viewVideoClips"
          />
        </div>
        
        <div v-if="filteredVideos.length === 0" class="empty-state">
          <v-icon size="48" color="grey lighten-2">videocam_off</v-icon>
          <p>No videos match your current filter</p>
        </div>
      </div>

      <!-- AI Systems Status -->
      <div class="content-section ai-systems-section">
        <div class="section-header">
          <h3>AI Systems Activity</h3>
          <div class="section-controls">
            <v-btn
              @click="viewAllAISystems"
              color="primary"
              variant="outlined"
              size="small"
            >
              <v-icon left size="small">smart_toy</v-icon>
              View All Systems
            </v-btn>
          </div>
        </div>
        
        <ai-systems-pipeline
          :batch="batch"
          :compact="false"
          @system-details="viewSystemDetails"
        />
      </div>

      <!-- Progress Timeline -->
      <div class="content-section timeline-section">
        <div class="section-header">
          <h3>Processing Timeline</h3>
          <div class="section-controls">
            <v-btn-toggle
              v-model="timelineView"
              color="primary"
              variant="outlined"
              density="compact"
            >
              <v-btn value="overview" size="small">Overview</v-btn>
              <v-btn value="detailed" size="small">Detailed</v-btn>
            </v-btn-toggle>
          </div>
        </div>
        
        <batch-timeline
          :batch="batch"
          :view-mode="timelineView"
          :height="timelineView === 'detailed' ? '300px' : '150px'"
          @timeline-event-click="onTimelineEventClick"
        />
      </div>

      <!-- Resource Usage -->
      <div class="content-section resources-section" v-if="batch.resource_utilization">
        <div class="section-header">
          <h3>Resource Utilization</h3>
        </div>
        
        <resource-usage-dashboard
          :utilization="batch.resource_utilization"
          :historical-data="resourceHistory"
          @view-details="viewResourceDetails"
        />
      </div>

      <!-- Error Log -->
      <div class="content-section errors-section" v-if="hasErrors">
        <div class="section-header">
          <h3>Errors & Issues</h3>
          <div class="section-controls">
            <v-chip :color="getErrorSeverityColor('high')" size="small">
              {{ getErrorCount('high') }} High
            </v-chip>
            <v-chip :color="getErrorSeverityColor('medium')" size="small">
              {{ getErrorCount('medium') }} Medium
            </v-chip>
            <v-chip :color="getErrorSeverityColor('low')" size="small">
              {{ getErrorCount('low') }} Low
            </v-chip>
          </div>
        </div>
        
        <error-log
          :batch="batch"
          :compact="false"
          @error-details="viewErrorDetails"
          @retry-failed="retryFailedVideos"
        />
      </div>
    </div>

    <!-- Loading Overlay -->
    <div v-if="loading" class="loading-overlay">
      <v-progress-circular indeterminate size="64" color="primary" />
      <p>Loading batch details...</p>
    </div>
  </div>
</template>

<script>
import { formatDistanceToNow, format, differenceInMilliseconds } from 'date-fns';

export default {
  name: 'BatchDetailView',
  
  props: {
    batch: {
      type: Object,
      required: true
    },
    loading: {
      type: Boolean,
      default: false
    },
    loadingVideos: {
      type: Boolean,
      default: false
    }
  },
  
  emits: [
    'back',
    'pause',
    'resume', 
    'cancel',
    'export',
    'refresh',
    'video-details',
    'video-retry',
    'video-cancel',
    'video-clips',
    'ai-systems-view',
    'system-details',
    'timeline-event-click',
    'resource-details',
    'error-details',
    'retry-failed'
  ],
  
  data() {
    return {
      videoStatusFilter: null,
      timelineView: 'overview',
      resourceHistory: [],
      
      videoStatusOptions: [
        { title: 'All Videos', value: null },
        { title: 'Processing', value: 'processing' },
        { title: 'Completed', value: 'completed' },
        { title: 'Failed', value: 'failed' },  
        { title: 'Queued', value: 'queued' }
      ]
    };
  },
  
  computed: {
    filteredVideos() {
      if (!this.batch.videos) return [];
      
      let videos = [...this.batch.videos];
      
      if (this.videoStatusFilter) {
        videos = videos.filter(video => video.status === this.videoStatusFilter);
      }
      
      return videos.sort((a, b) => {
        // Sort by status priority, then by updated time
        const statusPriority = {
          'processing': 0,
          'failed': 1,
          'queued': 2,
          'completed': 3
        };
        
        const aPriority = statusPriority[a.status] || 999;
        const bPriority = statusPriority[b.status] || 999;
        
        if (aPriority !== bPriority) {
          return aPriority - bPriority;
        }
        
        return new Date(b.updated_at || 0) - new Date(a.updated_at || 0);
      });
    },
    
    hasErrors() {
      return this.batch.status === 'failed' || 
             (this.batch.videos && this.batch.videos.some(v => v.status === 'failed'));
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
        'cancelled': 'grey'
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
    
    getTotalClips(batch) {
      if (!batch.videos) return 0;
      return batch.videos.reduce((total, video) => {
        return total + (video.clips_generated || 0);
      }, 0);
    },
    
    getAverageViralScore(batch) {
      if (!batch.videos) return null;
      
      const scoresWithValues = batch.videos
        .map(v => v.viral_score)
        .filter(score => score !== null && score !== undefined);
      
      if (scoresWithValues.length === 0) return null;
      
      const average = scoresWithValues.reduce((sum, score) => sum + score, 0) / scoresWithValues.length;
      return Math.round(average * 100);
    },
    
    formatDuration(batch) {
      if (batch.created_at && batch.completed_at) {
        const duration = differenceInMilliseconds(
          new Date(batch.completed_at), 
          new Date(batch.created_at)
        );
        return this.formatMilliseconds(duration);
      } else if (batch.created_at && batch.status === 'processing') {
        const duration = differenceInMilliseconds(
          new Date(), 
          new Date(batch.created_at)
        );
        return this.formatMilliseconds(duration);
      }
      return 'Unknown';
    },
    
    formatMilliseconds(ms) {
      const seconds = Math.floor(ms / 1000);
      const minutes = Math.floor(seconds / 60);
      const hours = Math.floor(minutes / 60);
      
      if (hours > 0) {
        return `${hours}h ${minutes % 60}m`;
      } else if (minutes > 0) {
        return `${minutes}m ${seconds % 60}s`;
      } else {
        return `${seconds}s`;
      }
    },
    
    formatRelativeTime(dateString) {
      if (!dateString) return '';
      try {
        return formatDistanceToNow(new Date(dateString), { addSuffix: true });
      } catch {
        return '';
      }
    },
    
    getErrorCount(severity) {
      if (!this.batch.videos) return 0;
      
      return this.batch.videos.filter(video => {
        if (video.status !== 'failed') return false;
        
        // This would need to be expanded based on actual error data structure
        const errorSeverity = video.error_severity || 'medium';
        return errorSeverity === severity;
      }).length;
    },
    
    getErrorSeverityColor(severity) {
      const colors = {
        'high': 'red',
        'medium': 'orange',
        'low': 'yellow'
      };
      return colors[severity] || 'grey';
    },
    
    refreshVideos() {
      this.$emit('refresh');
    },
    
    viewVideoDetails(video) {
      this.$emit('video-details', video);
    },
    
    retryVideo(video) {
      this.$emit('video-retry', video);
    },
    
    cancelVideo(video) {
      this.$emit('video-cancel', video);
    },
    
    viewVideoClips(video) {
      this.$emit('video-clips', video);
    },
    
    viewAllAISystems() {
      this.$emit('ai-systems-view');
    },
    
    viewSystemDetails(system) {
      this.$emit('system-details', system);
    },
    
    onTimelineEventClick(event) {
      this.$emit('timeline-event-click', event);
    },
    
    viewResourceDetails() {
      this.$emit('resource-details');
    },
    
    viewErrorDetails(error) {
      this.$emit('error-details', error);
    },
    
    retryFailedVideos() {
      this.$emit('retry-failed');
    }
  }
};
</script>

<style scoped>
.batch-detail-view {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
  position: relative;
}

/* Header */
.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-subdued);
}

.header-nav {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-breadcrumb {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 14px;
}

.breadcrumb-item {
  color: var(--foreground-subdued);
  cursor: pointer;
  transition: color 0.2s ease;
}

.breadcrumb-item:hover {
  color: var(--primary);
}

.breadcrumb-current {
  color: var(--foreground);
  font-weight: 500;
}

/* Batch Summary */
.batch-summary {
  margin-bottom: 32px;
}

.summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
}

.summary-card {
  background: var(--background-page);
  border: 1px solid var(--border-normal);
  border-radius: 8px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  transition: all 0.2s ease;
}

.summary-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.summary-card.status {
  border-left: 4px solid var(--primary);
}

.summary-card.progress {
  border-left: 4px solid #ff9800;
}

.summary-card.duration {
  border-left: 4px solid #2196f3;
}

.summary-card.results {
  border-left: 4px solid #4caf50;
}

.card-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.1);
}

.progress-text {
  font-size: 10px;
  font-weight: 600;
}

.card-content {
  flex: 1;
}

.card-label {
  font-size: 11px;
  color: var(--foreground-subdued);
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 4px;
}

.card-value {
  font-size: 18px;
  font-weight: 600;
  color: var(--foreground);
  line-height: 1.2;
}

.card-meta {
  font-size: 11px;
  color: var(--foreground-subdued);
  margin-top: 4px;
}

/* Content Sections */
.detail-content {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.content-section {
  background: var(--background-page);
  border: 1px solid var(--border-normal);
  border-radius: 8px;
  padding: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-subdued);
}

.section-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--foreground);
}

.section-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* Videos List */
.videos-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* Empty State */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  text-align: center;
}

.empty-state p {
  margin: 12px 0 0 0;
  color: var(--foreground-subdued);
}

/* Loading Overlay */
.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.9);
  z-index: 10;
}

.loading-overlay p {
  margin: 16px 0 0 0;
  color: var(--foreground-subdued);
}

/* Responsive */
@media (max-width: 768px) {
  .batch-detail-view {
    padding: 16px;
  }
  
  .detail-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }
  
  .summary-cards {
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 12px;
  }
  
  .summary-card {
    padding: 16px;
  }
  
  .section-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  
  .section-controls {
    width: 100%;
    justify-content: flex-end;
  }
  
  .content-section {
    padding: 16px;
  }
}

@media (max-width: 480px) {
  .summary-cards {
    grid-template-columns: 1fr;
  }
  
  .card-icon {
    width: 40px;
    height: 40px;
  }
  
  .card-value {
    font-size: 16px;
  }
  
  .header-breadcrumb {
    font-size: 12px;
  }
}
</style>
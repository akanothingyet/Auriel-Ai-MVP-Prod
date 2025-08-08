<template>
  <div 
    class="clip-grid-item" 
    :class="{ 'selected': selected, 'has-analytics': showAnalytics }"
    @click="$emit('click')"
  >
    <!-- Clip Thumbnail/Video -->
    <div class="clip-media" @mouseenter="onMouseEnter" @mouseleave="onMouseLeave">
      <video
        v-if="shouldShowVideo"
        ref="videoElement"
        :src="getVideoUrl(clip)"
        :poster="getThumbnailUrl(clip)"
        muted
        loop
        @loadedmetadata="onVideoLoaded"
        @error="onVideoError"
      />
      
      <img
        v-else
        :src="getThumbnailUrl(clip)"
        :alt="clip.title || 'Video clip'"
        @error="onImageError"
      />
      
      <!-- Media Overlay -->
      <div class="media-overlay">
        <!-- Duration -->
        <div class="duration-badge">
          {{ formatDuration(clip.duration) }}
        </div>
        
        <!-- Platform Badge -->
        <div class="platform-badge" :class="clip.platform">
          <v-icon size="small">{{ getPlatformIcon(clip.platform) }}</v-icon>
          <span>{{ getPlatformName(clip.platform) }}</span>
        </div>
        
        <!-- Play Button -->
        <div class="play-button" @click.stop="$emit('play')">
          <v-icon size="large" color="white">play_arrow</v-icon>
        </div>
        
        <!-- Selection Checkbox -->
        <div class="selection-checkbox" @click.stop="$emit('toggle-select')">
          <v-checkbox
            :model-value="selected"
            color="primary"
            hide-details
            density="compact"
          />
        </div>
        
        <!-- Download Button -->
        <div class="download-button" @click.stop="$emit('download')">
          <v-btn
            icon
            size="small"
            color="white"
            variant="text"
          >
            <v-icon size="small">download</v-icon>
          </v-btn>
        </div>
      </div>
      
      <!-- Loading State -->
      <div v-if="videoLoading" class="video-loading">
        <v-progress-circular indeterminate size="32" color="white" />
      </div>
    </div>
    
    <!-- Clip Info -->
    <div class="clip-info">
      <div class="clip-title">
        {{ clip.title || `Clip ${clip.id}` }}
      </div>
      
      <div class="clip-meta">
        <span class="created-date">{{ formatDate(clip.created_at) }}</span>
        <span class="file-size" v-if="clip.file_size">{{ formatFileSize(clip.file_size) }}</span>
      </div>
      
      <!-- Analytics Section -->
      <div class="clip-analytics" v-if="showAnalytics && clip.viral_score !== null">
        <div class="viral-score">
          <div class="score-label">Viral Score</div>
          <div class="score-value" :class="getScoreClass(clip.viral_score)">
            {{ Math.round(clip.viral_score * 100) }}%
          </div>
        </div>
        
        <div class="analytics-details" v-if="clip.analysis_results">
          <div class="metric" v-if="clip.analysis_results.engagement_score">
            <v-icon size="small" color="blue">favorite</v-icon>
            <span>{{ Math.round(clip.analysis_results.engagement_score * 100) }}%</span>
          </div>
          
          <div class="metric" v-if="clip.analysis_results.emotion_score">
            <v-icon size="small" color="orange">sentiment_satisfied</v-icon>
            <span>{{ Math.round(clip.analysis_results.emotion_score * 100) }}%</span>
          </div>
          
          <div class="metric" v-if="clip.analysis_results.trending_potential">
            <v-icon size="small" color="green">trending_up</v-icon>
            <span>{{ Math.round(clip.analysis_results.trending_potential * 100) }}%</span>
          </div>
        </div>
      </div>
      
      <!-- Tags -->
      <div class="clip-tags" v-if="clip.tags && clip.tags.length > 0">
        <v-chip
          v-for="tag in clip.tags.slice(0, 3)"
          :key="tag"
          size="x-small"
          color="grey"
          variant="outlined"
        >
          {{ tag }}
        </v-chip>
        <span v-if="clip.tags.length > 3" class="more-tags">
          +{{ clip.tags.length - 3 }} more
        </span>
      </div>
    </div>
  </div>
</template>

<script>
import { format } from 'date-fns';

export default {
  name: 'ClipGridItem',
  
  props: {
    clip: {
      type: Object,
      required: true
    },
    selected: {
      type: Boolean,
      default: false
    },
    showAnalytics: {
      type: Boolean,
      default: true
    },
    autoPlay: {
      type: Boolean,
      default: false
    }
  },
  
  emits: ['click', 'play', 'download', 'toggle-select'],
  
  data() {
    return {
      isHovered: false,
      videoLoading: false,
      videoError: false,
      imageError: false
    };
  },
  
  computed: {
    shouldShowVideo() {
      return this.autoPlay && this.isHovered && !this.videoError;
    }
  },
  
  methods: {
    onMouseEnter() {
      this.isHovered = true;
      if (this.autoPlay && this.$refs.videoElement) {
        this.playVideo();
      }
    },
    
    onMouseLeave() {
      this.isHovered = false;
      if (this.$refs.videoElement) {
        this.pauseVideo();
      }
    },
    
    async playVideo() {
      try {
        if (this.$refs.videoElement) {
          this.videoLoading = true;
          await this.$refs.videoElement.play();
        }
      } catch (error) {
        console.error('Video play failed:', error);
      } finally {
        this.videoLoading = false;
      }
    },
    
    pauseVideo() {
      try {
        if (this.$refs.videoElement) {
          this.$refs.videoElement.pause();
          this.$refs.videoElement.currentTime = 0;
        }
      } catch (error) {
        console.error('Video pause failed:', error);
      }
    },
    
    onVideoLoaded() {
      this.videoLoading = false;
    },
    
    onVideoError() {
      this.videoError = true;
      this.videoLoading = false;
    },
    
    onImageError() {
      this.imageError = true;
    },
    
    getVideoUrl(clip) {
      if (!clip.file_id) return null;
      return `/assets/${clip.file_id}`;
    },
    
    getThumbnailUrl(clip) {
      if (this.imageError) {
        return '/images/video-placeholder.png'; // Fallback image
      }
      
      if (clip.thumbnail_id) {
        return `/assets/${clip.thumbnail_id}?width=300&height=400&fit=cover&quality=80`;
      } else if (clip.file_id) {
        // Generate thumbnail from video
        return `/assets/${clip.file_id}?width=300&height=400&fit=cover&quality=80&format=jpg`;
      }
      
      return '/images/video-placeholder.png';
    },
    
    formatDuration(seconds) {
      if (!seconds) return '0:00';
      const mins = Math.floor(seconds / 60);
      const secs = Math.floor(seconds % 60);
      return `${mins}:${secs.toString().padStart(2, '0')}`;
    },
    
    formatDate(dateString) {
      if (!dateString) return '';
      try {
        return format(new Date(dateString), 'MMM d');
      } catch {
        return '';
      }
    },
    
    formatFileSize(bytes) {
      if (!bytes) return '';
      const sizes = ['B', 'KB', 'MB', 'GB'];
      const i = Math.floor(Math.log(bytes) / Math.log(1024));
      return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${sizes[i]}`;
    },
    
    getScoreClass(score) {
      const percentage = score * 100;
      if (percentage >= 80) return 'score-excellent';
      if (percentage >= 60) return 'score-good';
      if (percentage >= 40) return 'score-average';
      return 'score-poor';
    },
    
    getPlatformIcon(platform) {
      const icons = {
        'tiktok': 'music_note',
        'youtube': 'smart_display',
        'instagram': 'photo_camera',
        'twitter': 'alternate_email',
        'linkedin': 'business'
      };
      return icons[platform] || 'video_library';
    },
    
    getPlatformName(platform) {
      const names = {
        'tiktok': 'TikTok',
        'youtube': 'YouTube',
        'instagram': 'Instagram',
        'twitter': 'Twitter',
        'linkedin': 'LinkedIn'
      };
      return names[platform] || platform;
    }
  }
};
</script>

<style scoped>
.clip-grid-item {
  background: var(--background-page);
  border: 1px solid var(--border-normal);
  border-radius: 12px;
  overflow: hidden;
  transition: all 0.3s ease;
  cursor: pointer;
  position: relative;
}

.clip-grid-item:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  border-color: var(--primary);
}

.clip-grid-item.selected {
  border-color: var(--primary);
  box-shadow: 0 0 0 2px rgba(var(--primary-rgb), 0.2);
}

/* Media Section */
.clip-media {
  position: relative;
  width: 100%;
  aspect-ratio: 9/16; /* Vertical video aspect ratio */
  overflow: hidden;
  background: var(--background-subdued);
}

.clip-media video,
.clip-media img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s ease;
}

.clip-grid-item:hover .clip-media video,
.clip-grid-item:hover .clip-media img {
  transform: scale(1.05);
}

/* Media Overlay */
.media-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(
    to bottom,
    rgba(0, 0, 0, 0.1) 0%,
    transparent 30%,
    transparent 70%,
    rgba(0, 0, 0, 0.8) 100%
  );
  opacity: 0;
  transition: opacity 0.3s ease;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 8px;
}

.clip-grid-item:hover .media-overlay {
  opacity: 1;
}

.duration-badge {
  position: absolute;
  top: 8px;
  right: 8px;
  background: rgba(0, 0, 0, 0.8);
  color: white;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 500;
}

.platform-badge {
  position: absolute;
  bottom: 8px;
  left: 8px;
  background: rgba(0, 0, 0, 0.8);
  color: white;
  padding: 4px 8px;
  border-radius: 12px;
  font-size: 10px;
  display: flex;
  align-items: center;
  gap: 4px;
}

.platform-badge.tiktok {
  background: rgba(255, 0, 80, 0.9);
}

.platform-badge.youtube {
  background: rgba(255, 0, 0, 0.9);
}

.platform-badge.instagram {
  background: linear-gradient(45deg, #f09433 0%, #e6683c 25%, #dc2743 50%, #cc2366 75%, #bc1888 100%);
}

.play-button {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 48px;
  height: 48px;
  background: rgba(0, 0, 0, 0.7);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
}

.play-button:hover {
  background: rgba(0, 0, 0, 0.9);
  transform: translate(-50%, -50%) scale(1.1);
}

.selection-checkbox {
  position: absolute;
  top: 8px;
  left: 8px;
}

.download-button {
  position: absolute;
  bottom: 8px;
  right: 8px;
}

.video-loading {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
}

/* Clip Info */
.clip-info {
  padding: 12px;
}

.clip-title {
  font-weight: 600;
  font-size: 14px;
  color: var(--foreground);
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.clip-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  color: var(--foreground-subdued);
  margin-bottom: 8px;
}

/* Analytics */
.clip-analytics {
  margin-bottom: 8px;
}

.viral-score {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.score-label {
  font-size: 11px;
  color: var(--foreground-subdued);
  font-weight: 500;
}

.score-value {
  font-size: 14px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
}

.score-excellent {
  background: #e8f5e8;
  color: #2e7d32;
}

.score-good {
  background: #fff3e0;
  color: #f57c00;
}

.score-average {
  background: #fef7cd;
  color: #f9a825;
}

.score-poor {
  background: #ffebee;
  color: #d32f2f;
}

.analytics-details {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.metric {
  display: flex;
  align-items: center;
  gap: 2px;
  font-size: 10px;
  color: var(--foreground-subdued);
}

/* Tags */
.clip-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}

.more-tags {
  font-size: 10px;
  color: var(--foreground-subdued);
  font-style: italic;
}

/* Responsive */
@media (max-width: 768px) {
  .clip-media {
    aspect-ratio: 16/9; /* Landscape on mobile for better viewing */
  }
  
  .clip-info {
    padding: 8px;
  }
  
  .clip-title {
    font-size: 13px;
  }
  
  .play-button {
    width: 40px;
    height: 40px;
  }
}

/* Animation for auto-play loading */
@keyframes videoFadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.clip-media video {
  animation: videoFadeIn 0.3s ease-in-out;
}
</style>
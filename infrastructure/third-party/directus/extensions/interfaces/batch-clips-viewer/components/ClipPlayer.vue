<template>
  <div class="clip-player" :class="{ 'fullscreen': isFullscreen }">
    <!-- Video Player -->
    <div class="player-container" ref="playerContainer">
      <video
        ref="videoElement"
        :src="getVideoUrl(clip)"
        :poster="getThumbnailUrl(clip)"
        @loadedmetadata="onVideoLoaded"
        @timeupdate="onTimeUpdate"
        @ended="onVideoEnded"
        @play="onPlay"
        @pause="onPause"
        @click="togglePlayPause"
      />
      
      <!-- Player Controls Overlay -->
      <div class="player-overlay" :class="{ 'visible': showControls }">
        <!-- Top Bar -->
        <div class="player-top-bar">
          <div class="player-title">
            {{ clip.title || `Clip ${clip.id}` }}
          </div>
          
          <div class="player-top-actions">
            <v-btn
              @click="$emit('download')"
              icon
              size="small"
              color="white"
              variant="text"
            >
              <v-icon>download</v-icon>
            </v-btn>
            
            <v-btn
              @click="toggleFullscreen"
              icon
              size="small"
              color="white"
              variant="text"
            >
              <v-icon>{{ isFullscreen ? 'fullscreen_exit' : 'fullscreen' }}</v-icon>
            </v-btn>
            
            <v-btn
              @click="$emit('close')"
              icon
              size="small"
              color="white"
              variant="text"
            >
              <v-icon>close</v-icon>
            </v-btn>
          </div>
        </div>
        
        <!-- Center Play Button -->
        <div class="player-center" @click="togglePlayPause">
          <div v-if="showCenterPlay" class="center-play-button">
            <v-icon size="64" color="white">{{ isPlaying ? 'pause' : 'play_arrow' }}</v-icon>
          </div>
        </div>
        
        <!-- Bottom Controls -->
        <div class="player-bottom-bar">
          <div class="player-controls">
            <!-- Play/Pause -->
            <v-btn
              @click="togglePlayPause"
              icon
              size="small"
              color="white"
              variant="text"
            >
              <v-icon>{{ isPlaying ? 'pause' : 'play_arrow' }}</v-icon>
            </v-btn>
            
            <!-- Progress Bar -->
            <div class="progress-container">
              <v-slider
                v-model="currentTime"
                :max="duration"
                color="white"
                track-color="rgba(255,255,255,0.3)"
                thumb-color="white"
                hide-details
                @update:model-value="seekTo"
              />
              
              <div class="time-display">
                <span>{{ formatTime(currentTime) }}</span>
                <span>/</span>
                <span>{{ formatTime(duration) }}</span>
              </div>
            </div>
            
            <!-- Volume -->
            <div class="volume-control">
              <v-btn
                @click="toggleMute"
                icon
                size="small"
                color="white"
                variant="text"
              >
                <v-icon>{{ isMuted ? 'volume_off' : 'volume_up' }}</v-icon>
              </v-btn>
              
              <v-slider
                v-model="volume"
                :max="1"
                :step="0.1"
                color="white"
                track-color="rgba(255,255,255,0.3)"
                thumb-color="white"
                hide-details
                style="width: 80px;"
                @update:model-value="setVolume"
              />
            </div>
            
            <!-- Speed Control -->
            <div class="speed-control">
              <v-menu>
                <template v-slot:activator="{ props }">
                  <v-btn
                    v-bind="props"
                    size="small"
                    color="white"
                    variant="text"
                  >
                    {{ playbackRate }}x
                  </v-btn>
                </template>
                
                <v-list>
                  <v-list-item
                    v-for="rate in playbackRates"
                    :key="rate"
                    @click="setPlaybackRate(rate)"
                  >
                    <v-list-item-title>{{ rate }}x</v-list-item-title>
                  </v-list-item>
                </v-list>
              </v-menu>
            </div>
          </div>
        </div>
        
        <!-- Navigation Arrows -->
        <div class="player-navigation" v-if="hasMultipleClips">
          <v-btn
            @click="$emit('previous')"
            icon
            size="large"
            color="white"
            variant="text"
            class="nav-button nav-previous"
          >
            <v-icon size="32">chevron_left</v-icon>
          </v-btn>
          
          <v-btn
            @click="$emit('next')"
            icon
            size="large"
            color="white"
            variant="text"
            class="nav-button nav-next"
          >
            <v-icon size="32">chevron_right</v-icon>
          </v-btn>
        </div>
      </div>
      
      <!-- Loading State -->
      <div v-if="loading" class="player-loading">
        <v-progress-circular indeterminate size="64" color="white" />
        <p>Loading video...</p>
      </div>
      
      <!-- Error State -->
      <div v-if="error" class="player-error">
        <v-icon size="64" color="red">error</v-icon>
        <p>Failed to load video</p>
        <v-btn @click="retryLoad" color="primary">
          <v-icon left>refresh</v-icon>
          Retry
        </v-btn>
      </div>
    </div>
    
    <!-- Analytics Panel -->
    <div class="analytics-panel" v-if="showAnalytics && clip.analysis_results">
      <div class="panel-header">
        <h3>Clip Analytics</h3>
        <v-btn
          @click="toggleAnalytics"
          icon
          size="small"
          color="grey"
        >
          <v-icon>{{ analyticsExpanded ? 'expand_less' : 'expand_more' }}</v-icon>
        </v-btn>
      </div>
      
      <div class="panel-content" v-if="analyticsExpanded">
        <!-- Viral Score -->
        <div class="analytics-section">
          <div class="section-title">Viral Potential</div>
          <div class="viral-score-display">
            <v-progress-circular
              :model-value="(clip.viral_score || 0) * 100"
              :color="getScoreColor(clip.viral_score)"
              size="80"
              width="8"
            >
              <span class="score-text">{{ Math.round((clip.viral_score || 0) * 100) }}%</span>
            </v-progress-circular>
          </div>
        </div>
        
        <!-- Detailed Metrics -->
        <div class="analytics-section">
          <div class="section-title">Detailed Analysis</div>
          <div class="metrics-grid">
            <div class="metric-item" v-if="clip.analysis_results.engagement_score">
              <div class="metric-label">Engagement</div>
              <div class="metric-value">{{ Math.round(clip.analysis_results.engagement_score * 100) }}%</div>
              <v-progress-linear
                :model-value="clip.analysis_results.engagement_score * 100"
                color="blue"
                height="4"
              />
            </div>
            
            <div class="metric-item" v-if="clip.analysis_results.emotion_score">
              <div class="metric-label">Emotion</div>
              <div class="metric-value">{{ Math.round(clip.analysis_results.emotion_score * 100) }}%</div>
              <v-progress-linear
                :model-value="clip.analysis_results.emotion_score * 100"
                color="orange"
                height="4"
              />
            </div>
            
            <div class="metric-item" v-if="clip.analysis_results.trending_potential">
              <div class="metric-label">Trending</div>
              <div class="metric-value">{{ Math.round(clip.analysis_results.trending_potential * 100) }}%</div>
              <v-progress-linear
                :model-value="clip.analysis_results.trending_potential * 100"
                color="green"
                height="4"
              />
            </div>
            
            <div class="metric-item" v-if="clip.analysis_results.quality_score">
              <div class="metric-label">Quality</div>
              <div class="metric-value">{{ Math.round(clip.analysis_results.quality_score * 100) }}%</div>
              <v-progress-linear
                :model-value="clip.analysis_results.quality_score * 100"
                color="purple"
                height="4"
              />
            </div>
          </div>
        </div>
        
        <!-- Platform Optimization -->
        <div class="analytics-section" v-if="clip.platform_optimization">
          <div class="section-title">Platform Optimization</div>
          <div class="platform-scores">
            <div
              v-for="(score, platform) in clip.platform_optimization"
              :key="platform"
              class="platform-score"
            >
              <div class="platform-icon">
                <v-icon>{{ getPlatformIcon(platform) }}</v-icon>
              </div>
              <div class="platform-name">{{ getPlatformName(platform) }}</div>
              <div class="platform-value">{{ Math.round(score * 100) }}%</div>
            </div>
          </div>
        </div>
        
        <!-- Tags and Keywords -->
        <div class="analytics-section" v-if="clip.tags && clip.tags.length > 0">
          <div class="section-title">Tags & Keywords</div>
          <div class="tags-container">
            <v-chip
              v-for="tag in clip.tags"
              :key="tag"
              size="small"
              color="primary"
              variant="outlined"
            >
              {{ tag }}
            </v-chip>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ClipPlayer',
  
  props: {
    clip: {
      type: Object,
      required: true
    },
    showAnalytics: {
      type: Boolean,
      default: true
    },
    hasMultipleClips: {
      type: Boolean,
      default: false
    },
    autoPlay: {
      type: Boolean,
      default: true
    }
  },
  
  emits: ['close', 'next', 'previous', 'download'],
  
  data() {
    return {
      isPlaying: false,
      currentTime: 0,
      duration: 0,
      volume: 1,
      isMuted: false,
      playbackRate: 1,
      isFullscreen: false,
      showControls: true,
      showCenterPlay: false,
      analyticsExpanded: true,
      loading: false,
      error: false,
      
      controlsTimeout: null,
      playbackRates: [0.25, 0.5, 0.75, 1, 1.25, 1.5, 2]
    };
  },
  
  mounted() {
    this.setupPlayer();
    this.setupKeyboardControls();
    
    if (this.autoPlay) {
      this.play();
    }
  },
  
  beforeUnmount() {
    this.cleanup();
  },
  
  methods: {
    setupPlayer() {
      const video = this.$refs.videoElement;
      if (video) {
        video.volume = this.volume;
        video.playbackRate = this.playbackRate;
      }
      
      // Setup mouse/touch events for controls
      const container = this.$refs.playerContainer;
      if (container) {
        container.addEventListener('mousemove', this.showControlsTemporarily);
        container.addEventListener('mouseleave', this.hideControls);
        container.addEventListener('touchstart', this.showControlsTemporarily);
      }
    },
    
    setupKeyboardControls() {
      document.addEventListener('keydown', this.handleKeyPress);
    },
    
    cleanup() {
      document.removeEventListener('keydown', this.handleKeyPress);
      
      if (this.controlsTimeout) {
        clearTimeout(this.controlsTimeout);
      }
      
      const container = this.$refs.playerContainer;
      if (container) {
        container.removeEventListener('mousemove', this.showControlsTemporarily);
        container.removeEventListener('mouseleave', this.hideControls);
        container.removeEventListener('touchstart', this.showControlsTemporarily);
      }
    },
    
    handleKeyPress(event) {
      switch (event.code) {
        case 'Space':
          event.preventDefault();
          this.togglePlayPause();
          break;
        case 'ArrowLeft':
          event.preventDefault();
          this.seekBy(-10);
          break;
        case 'ArrowRight':
          event.preventDefault();
          this.seekBy(10);
          break;
        case 'ArrowUp':
          event.preventDefault();
          this.adjustVolume(0.1);
          break;
        case 'ArrowDown':
          event.preventDefault();
          this.adjustVolume(-0.1);
          break;
        case 'KeyF':
          event.preventDefault();
          this.toggleFullscreen();
          break;
        case 'KeyM':
          event.preventDefault();
          this.toggleMute();
          break;
        case 'Escape':
          if (this.isFullscreen) {
            this.exitFullscreen();
          } else {
            this.$emit('close');
          }
          break;
      }
    },
    
    async togglePlayPause() {
      const video = this.$refs.videoElement;
      if (!video) return;
      
      try {
        if (this.isPlaying) {
          video.pause();
        } else {
          await video.play();
        }
      } catch (error) {
        console.error('Play/pause failed:', error);
        this.error = true;
      }
    },
    
    async play() {
      const video = this.$refs.videoElement;
      if (!video) return;
      
      try {
        this.loading = true;
        await video.play();
        this.error = false;
      } catch (error) {
        console.error('Play failed:', error);
        this.error = true;
      } finally {
        this.loading = false;
      }
    },
    
    pause() {
      const video = this.$refs.videoElement;
      if (video) {
        video.pause();
      }
    },
    
    seekTo(time) {
      const video = this.$refs.videoElement;
      if (video) {
        video.currentTime = time;
      }
    },
    
    seekBy(seconds) {
      const video = this.$refs.videoElement;
      if (video) {
        video.currentTime = Math.max(0, Math.min(video.duration, video.currentTime + seconds));
      }
    },
    
    setVolume(volume) {
      const video = this.$refs.videoElement;
      if (video) {
        video.volume = volume;
        this.volume = volume;
        this.isMuted = volume === 0;
      }
    },
    
    adjustVolume(delta) {
      const newVolume = Math.max(0, Math.min(1, this.volume + delta));
      this.setVolume(newVolume);
    },
    
    toggleMute() {
      const video = this.$refs.videoElement;
      if (video) {
        if (this.isMuted) {
          video.volume = this.volume;
          this.isMuted = false;
        } else {
          video.volume = 0;
          this.isMuted = true;
        }
      }
    },
    
    setPlaybackRate(rate) {
      const video = this.$refs.videoElement;
      if (video) {
        video.playbackRate = rate;
        this.playbackRate = rate;
      }
    },
    
    async toggleFullscreen() {
      const container = this.$refs.playerContainer;
      if (!container) return;
      
      try {
        if (!document.fullscreenElement) {
          await container.requestFullscreen();
        } else {
          await document.exitFullscreen();
        }
      } catch (error) {
        console.error('Fullscreen failed:', error);
      }
    },
    
    async exitFullscreen() {
      try {
        if (document.fullscreenElement) {
          await document.exitFullscreen();
        }
      } catch (error) {
        console.error('Exit fullscreen failed:', error);
      }
    },
    
    showControlsTemporarily() {
      this.showControls = true;
      
      if (this.controlsTimeout) {
        clearTimeout(this.controlsTimeout);
      }
      
      this.controlsTimeout = setTimeout(() => {
        if (this.isPlaying) {
          this.showControls = false;
        }
      }, 3000);
    },
    
    hideControls() {
      if (this.isPlaying) {
        this.showControls = false;
      }
    },
    
    toggleAnalytics() {
      this.analyticsExpanded = !this.analyticsExpanded;
    },
    
    retryLoad() {
      this.error = false;
      this.loading = true;
      
      const video = this.$refs.videoElement;
      if (video) {
        video.load();
      }
    },
    
    // Event handlers
    onVideoLoaded(event) {
      this.duration = event.target.duration;
      this.loading = false;
      
      // Listen for fullscreen changes
      document.addEventListener('fullscreenchange', this.onFullscreenChange);
    },
    
    onTimeUpdate(event) {
      this.currentTime = event.target.currentTime;
    },
    
    onPlay() {
      this.isPlaying = true;
      this.showCenterPlay = false;
    },
    
    onPause() {
      this.isPlaying = false;
      this.showCenterPlay = true;
      this.showControls = true;
    },
    
    onVideoEnded() {
      this.isPlaying = false;
      this.showCenterPlay = true;
      this.showControls = true;
    },
    
    onFullscreenChange() {
      this.isFullscreen = !!document.fullscreenElement;
    },
    
    // Utility methods
    getVideoUrl(clip) {
      if (!clip.file_id) return null;
      return `/assets/${clip.file_id}`;
    },
    
    getThumbnailUrl(clip) {
      if (clip.thumbnail_id) {
        return `/assets/${clip.thumbnail_id}?width=800&height=600&fit=cover&quality=90`;
      } else if (clip.file_id) {
        return `/assets/${clip.file_id}?width=800&height=600&fit=cover&quality=90&format=jpg`;
      }
      return null;
    },
    
    formatTime(seconds) {
      if (!seconds) return '0:00';
      const mins = Math.floor(seconds / 60);
      const secs = Math.floor(seconds % 60);
      return `${mins}:${secs.toString().padStart(2, '0')}`;
    },
    
    getScoreColor(score) {
      const percentage = (score || 0) * 100;
      if (percentage >= 80) return 'green';
      if (percentage >= 60) return 'orange';
      if (percentage >= 40) return 'yellow';
      return 'red';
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
.clip-player {
  display: flex;
  height: 100vh;
  background: #000;
  color: white;
}

.clip-player.fullscreen {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 9999;
}

/* Player Container */
.player-container {
  flex: 1;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}

.player-container video {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

/* Player Overlay */
.player-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(
    to bottom,
    rgba(0, 0, 0, 0.7) 0%,
    transparent 20%,
    transparent 80%,
    rgba(0, 0, 0, 0.7) 100%
  );
  opacity: 0;
  transition: opacity 0.3s ease;
  pointer-events: none;
}

.player-overlay.visible {
  opacity: 1;
  pointer-events: auto;
}

/* Top Bar */
.player-top-bar {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  padding: 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.player-title {
  font-size: 18px;
  font-weight: 600;
}

.player-top-actions {
  display: flex;
  gap: 8px;
}

/* Center Play Button */
.player-center {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  cursor: pointer;
}

.center-play-button {
  width: 80px;
  height: 80px;
  background: rgba(0, 0, 0, 0.7);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
}

.center-play-button:hover {
  background: rgba(0, 0, 0, 0.9);
  transform: scale(1.1);
}

/* Bottom Controls */
.player-bottom-bar {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 20px;
}

.player-controls {
  display: flex;
  align-items: center;
  gap: 16px;
}

.progress-container {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 12px;
}

.time-display {
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
}

.volume-control,
.speed-control {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Navigation */
.player-navigation {
  position: absolute;
  top: 50%;
  left: 20px;
  right: 20px;
  transform: translateY(-50%);
  display: flex;
  justify-content: space-between;
  pointer-events: none;
}

.nav-button {
  pointer-events: auto;
  background: rgba(0, 0, 0, 0.5) !important;
  transition: all 0.2s ease;
}

.nav-button:hover {
  background: rgba(0, 0, 0, 0.8) !important;
  transform: scale(1.1);
}

/* Loading and Error States */
.player-loading,
.player-error {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
}

.player-loading p,
.player-error p {
  margin-top: 16px;
  color: white;
}

/* Analytics Panel */
.analytics-panel {
  width: 300px;
  background: var(--background-page);
  color: var(--foreground);
  border-left: 1px solid var(--border-normal);
  overflow-y: auto;
}

.panel-header {
  padding: 16px;
  border-bottom: 1px solid var(--border-subdued);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.panel-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}

.panel-content {
  padding: 16px;
}

.analytics-section {
  margin-bottom: 24px;
}

.section-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--foreground-subdued);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 12px;
}

.viral-score-display {
  display: flex;
  justify-content: center;
  margin-bottom: 16px;
}

.score-text {
  font-size: 18px;
  font-weight: 700;
}

.metrics-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.metric-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.metric-label {
  font-size: 11px;
  color: var(--foreground-subdued);
  font-weight: 500;
}

.metric-value {
  font-size: 14px;
  font-weight: 600;
  color: var(--foreground);
}

.platform-scores {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.platform-score {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  background: var(--background-subdued);
  border-radius: 6px;
}

.platform-icon {
  width: 24px;
  display: flex;
  justify-content: center;
}

.platform-name {
  flex: 1;
  font-size: 12px;
}

.platform-value {
  font-size: 12px;
  font-weight: 600;
}

.tags-container {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

/* Responsive */
@media (max-width: 768px) {
  .clip-player {
    flex-direction: column;
  }
  
  .analytics-panel {
    width: 100%;
    height: 300px;
  }
  
  .player-top-bar,
  .player-bottom-bar {
    padding: 12px;
  }
  
  .player-title {
    font-size: 14px;
  }
  
  .player-controls {
    gap: 8px;
  }
  
  .volume-control {
    display: none; /* Hide on mobile */
  }
}

/* Hide controls when not hovering/active */
.player-container:not(:hover) .player-overlay:not(.visible) {
  opacity: 0;
}
</style>
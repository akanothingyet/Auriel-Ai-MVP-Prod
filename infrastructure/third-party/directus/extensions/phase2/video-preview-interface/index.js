/**
 * Video Preview Interface Extension for Directus
 * Provides inline video preview capabilities for Auriel AI
 */

export default {
  id: 'auriel-video-preview',
  name: 'Auriel Video Preview',
  icon: 'videocam',
  description: 'Preview videos with frame-by-frame navigation and analysis overlays',
  component: {
    template: `
      <div class="auriel-video-preview">
        <div class="video-container" v-if="videoUrl">
          <video 
            ref="videoPlayer"
            :src="videoUrl"
            @loadedmetadata="onVideoLoaded"
            @timeupdate="onTimeUpdate"
            controls
            class="video-player"
          >
          </video>
          
          <div class="video-controls">
            <v-btn icon small @click="previousFrame" :disabled="!isLoaded">
              <v-icon>skip_previous</v-icon>
            </v-btn>
            <v-btn icon small @click="togglePlay">
              <v-icon>{{ isPlaying ? 'pause' : 'play_arrow' }}</v-icon>
            </v-btn>
            <v-btn icon small @click="nextFrame" :disabled="!isLoaded">
              <v-icon>skip_next</v-icon>
            </v-btn>
            
            <div class="time-display">
              {{ formatTime(currentTime) }} / {{ formatTime(duration) }}
            </div>
            
            <v-slider
              v-model="currentTime"
              :max="duration"
              :step="0.001"
              @change="seekTo"
              class="timeline-slider"
              hide-details
            ></v-slider>
          </div>
          
          <div class="frame-info" v-if="isLoaded">
            <v-chip small>Frame: {{ currentFrame }} / {{ totalFrames }}</v-chip>
            <v-chip small>FPS: {{ fps }}</v-chip>
            <v-chip small color="primary" v-if="currentSegment">
              {{ currentSegment.segment_type }}
            </v-chip>
          </div>
          
          <div class="analysis-overlays" v-if="showOverlays">
            <div 
              v-for="detection in activeDetections" 
              :key="detection.id"
              class="detection-overlay"
              :style="getOverlayStyle(detection)"
            >
              <v-tooltip top>
                <template v-slot:activator="{ on }">
                  <v-chip 
                    v-on="on" 
                    small 
                    :color="getPatternColor(detection.confidence_score)"
                  >
                    {{ detection.pattern.pattern_code }}
                  </v-chip>
                </template>
                <span>
                  {{ detection.pattern.pattern_name }}
                  <br>
                  Confidence: {{ (detection.confidence_score * 100).toFixed(1) }}%
                </span>
              </v-tooltip>
            </div>
          </div>
        </div>
        
        <div class="preview-actions">
          <v-btn small @click="captureFrame" :disabled="!isLoaded">
            <v-icon left>photo_camera</v-icon>
            Capture Frame
          </v-btn>
          <v-btn small @click="toggleOverlays" :disabled="!hasAnalysis">
            <v-icon left>{{ showOverlays ? 'visibility_off' : 'visibility' }}</v-icon>
            {{ showOverlays ? 'Hide' : 'Show' }} Analysis
          </v-btn>
          <v-btn small @click="exportClip" :disabled="!hasSelection">
            <v-icon left>content_cut</v-icon>
            Export Clip
          </v-btn>
        </div>
        
        <div class="segment-timeline" v-if="segments.length > 0">
          <h4>Video Segments</h4>
          <div class="timeline">
            <div
              v-for="segment in segments"
              :key="segment.id"
              class="segment-block"
              :style="getSegmentStyle(segment)"
              @click="jumpToSegment(segment)"
              :class="{ active: isSegmentActive(segment) }"
            >
              <v-tooltip top>
                <template v-slot:activator="{ on }">
                  <div v-on="on" class="segment-inner">
                    {{ segment.segment_number }}
                  </div>
                </template>
                <span>
                  {{ segment.segment_type }}
                  <br>
                  {{ formatTime(segment.start_time_ms / 1000) }} - 
                  {{ formatTime(segment.end_time_ms / 1000) }}
                  <br>
                  Engagement: {{ (segment.engagement_score * 100).toFixed(0) }}%
                </span>
              </v-tooltip>
            </div>
          </div>
        </div>
      </div>
    `,
    
    props: {
      value: {
        type: String,
        default: null
      },
      field: {
        type: Object,
        default: () => ({})
      },
      collection: {
        type: String,
        default: null
      },
      primaryKey: {
        type: [String, Number],
        default: null
      }
    },
    
    data() {
      return {
        videoUrl: null,
        isLoaded: false,
        isPlaying: false,
        currentTime: 0,
        duration: 0,
        fps: 30,
        currentFrame: 0,
        totalFrames: 0,
        showOverlays: true,
        segments: [],
        detections: [],
        currentSegment: null,
        hasSelection: false
      };
    },
    
    computed: {
      hasAnalysis() {
        return this.detections.length > 0;
      },
      
      activeDetections() {
        const currentMs = this.currentTime * 1000;
        return this.detections.filter(d => 
          currentMs >= d.start_time_ms && currentMs <= d.end_time_ms
        );
      }
    },
    
    async mounted() {
      if (this.value) {
        await this.loadVideo();
        await this.loadAnalysisData();
      }
    },
    
    methods: {
      async loadVideo() {
        try {
          // Get video URL from file ID
          const response = await this.$api.get(`/files/${this.value}`);
          this.videoUrl = `/assets/${response.data.data.id}`;
        } catch (error) {
          console.error('Failed to load video:', error);
        }
      },
      
      async loadAnalysisData() {
        if (this.collection === 'video_projects' && this.primaryKey) {
          try {
            // Load segments
            const segmentsResponse = await this.$api.get('/items/video_segments', {
              params: {
                filter: {
                  video_project_id: { _eq: this.primaryKey }
                },
                sort: 'segment_number'
              }
            });
            this.segments = segmentsResponse.data.data || [];
            
            // Load pattern detections
            const detectionsResponse = await this.$api.get('/items/pattern_detections', {
              params: {
                filter: {
                  video_project_id: { _eq: this.primaryKey }
                },
                fields: '*,pattern.*'
              }
            });
            this.detections = detectionsResponse.data.data || [];
          } catch (error) {
            console.error('Failed to load analysis data:', error);
          }
        }
      },
      
      onVideoLoaded() {
        this.isLoaded = true;
        this.duration = this.$refs.videoPlayer.duration;
        this.totalFrames = Math.floor(this.duration * this.fps);
      },
      
      onTimeUpdate() {
        this.currentTime = this.$refs.videoPlayer.currentTime;
        this.currentFrame = Math.floor(this.currentTime * this.fps);
        this.updateCurrentSegment();
      },
      
      updateCurrentSegment() {
        const currentMs = this.currentTime * 1000;
        this.currentSegment = this.segments.find(s => 
          currentMs >= s.start_time_ms && currentMs <= s.end_time_ms
        );
      },
      
      togglePlay() {
        if (this.isPlaying) {
          this.$refs.videoPlayer.pause();
        } else {
          this.$refs.videoPlayer.play();
        }
        this.isPlaying = !this.isPlaying;
      },
      
      previousFrame() {
        this.currentTime = Math.max(0, this.currentTime - (1 / this.fps));
        this.$refs.videoPlayer.currentTime = this.currentTime;
      },
      
      nextFrame() {
        this.currentTime = Math.min(this.duration, this.currentTime + (1 / this.fps));
        this.$refs.videoPlayer.currentTime = this.currentTime;
      },
      
      seekTo(time) {
        this.$refs.videoPlayer.currentTime = time;
      },
      
      formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        const ms = Math.floor((seconds % 1) * 1000);
        return `${mins}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(3, '0')}`;
      },
      
      getSegmentStyle(segment) {
        const startPercent = (segment.start_time_ms / 1000 / this.duration) * 100;
        const widthPercent = ((segment.end_time_ms - segment.start_time_ms) / 1000 / this.duration) * 100;
        
        return {
          left: `${startPercent}%`,
          width: `${widthPercent}%`,
          backgroundColor: this.getSegmentColor(segment.segment_type)
        };
      },
      
      getSegmentColor(type) {
        const colors = {
          intro: '#3B82F6',
          main_content: '#10B981',
          outro: '#F59E0B',
          transition: '#8B5CF6',
          highlight: '#EF4444'
        };
        return colors[type] || '#6B7280';
      },
      
      getPatternColor(confidence) {
        if (confidence >= 0.9) return 'success';
        if (confidence >= 0.7) return 'warning';
        return 'info';
      },
      
      getOverlayStyle(detection) {
        // Position overlay based on detection timing
        const progress = (this.currentTime * 1000 - detection.start_time_ms) / 
                        (detection.end_time_ms - detection.start_time_ms);
        
        return {
          position: 'absolute',
          top: '10px',
          left: `${10 + (progress * 80)}%`,
          transform: 'translateX(-50%)'
        };
      },
      
      isSegmentActive(segment) {
        return this.currentSegment && this.currentSegment.id === segment.id;
      },
      
      jumpToSegment(segment) {
        this.seekTo(segment.start_time_ms / 1000);
      },
      
      toggleOverlays() {
        this.showOverlays = !this.showOverlays;
      },
      
      async captureFrame() {
        const canvas = document.createElement('canvas');
        const video = this.$refs.videoPlayer;
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0);
        
        canvas.toBlob(async (blob) => {
          // Upload frame as new file
          const formData = new FormData();
          formData.append('file', blob, `frame_${this.currentFrame}.png`);
          
          try {
            const response = await this.$api.post('/files', formData);
            this.$notify({
              title: 'Frame Captured',
              text: `Frame ${this.currentFrame} saved successfully`,
              type: 'success'
            });
          } catch (error) {
            this.$notify({
              title: 'Error',
              text: 'Failed to capture frame',
              type: 'error'
            });
          }
        });
      },
      
      exportClip() {
        // Implement clip export functionality
        this.$notify({
          title: 'Export Clip',
          text: 'Clip export functionality coming soon',
          type: 'info'
        });
      }
    }
  },
  
  types: ['file']
};
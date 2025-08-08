/**
 * Enhanced Video Preview Interface Extension for Directus
 * Provides live video preview for both long-form and short-form content with side-by-side comparison
 */

export default {
  id: 'auriel-video-preview-enhanced',
  name: 'Auriel Enhanced Video Preview',
  icon: 'videocam',
  description: 'Live video preview with long-form and short-form clips comparison, timeline editing, and AI analysis overlays',
  component: {
    template: `
      <div class="auriel-video-preview-enhanced">
        <!-- View Mode Selector -->
        <div class="view-controls">
          <v-btn-toggle v-model="viewMode" mandatory>
            <v-btn value="single">Single View</v-btn>
            <v-btn value="comparison">Side-by-Side</v-btn>
            <v-btn value="timeline">Timeline View</v-btn>
          </v-btn-toggle>
          
          <v-spacer></v-spacer>
          
          <v-btn small @click="toggleLiveEditing" :color="liveEditingMode ? 'primary' : ''">
            <v-icon left>edit</v-icon>
            Live Editing
          </v-btn>
        </div>

        <!-- Single Video View -->
        <div class="video-container single-view" v-if="viewMode === 'single' && videoUrl">
          <div class="video-header">
            <h3>{{ isShowingClip ? 'Short Clip Preview' : 'Long-form Video' }}</h3>
            <v-btn small @click="switchVideoType" v-if="hasClips">
              <v-icon left>swap_horiz</v-icon>
              Switch to {{ isShowingClip ? 'Long-form' : 'Clips' }}
            </v-btn>
          </div>
          
          <video 
            ref="videoPlayer"
            :src="currentVideoUrl"
            @loadedmetadata="onVideoLoaded"
            @timeupdate="onTimeUpdate"
            @play="onPlay"
            @pause="onPause"
            controls
            class="video-player"
          >
          </video>
        </div>

        <!-- Side-by-Side Comparison View -->
        <div class="comparison-view" v-if="viewMode === 'comparison' && videoUrl && hasClips">
          <div class="video-pair">
            <div class="video-side long-form">
              <h4>Long-form Video</h4>
              <video 
                ref="longFormPlayer"
                :src="videoUrl"
                @loadedmetadata="onLongFormLoaded"
                @timeupdate="onLongFormTimeUpdate"
                controls
                class="video-player-small"
              >
              </video>
              <div class="video-info">
                <v-chip small>{{ formatTime(longFormCurrentTime) }} / {{ formatTime(longFormDuration) }}</v-chip>
                <v-chip small color="blue">Original</v-chip>
              </div>
            </div>
            
            <div class="video-side short-form">
              <h4>Selected Clip {{ currentClipIndex + 1 }}/{{ clips.length }}</h4>
              <video 
                ref="shortFormPlayer"
                :src="currentClipUrl"
                @loadedmetadata="onShortFormLoaded"
                @timeupdate="onShortFormTimeUpdate"
                controls
                class="video-player-small"
              >
              </video>
              <div class="video-info">
                <v-chip small>{{ formatTime(shortFormCurrentTime) }} / {{ formatTime(shortFormDuration) }}</v-chip>
                <v-chip small :color="getViralScoreColor(currentClip?.viral_score)">{{ (currentClip?.viral_score * 100 || 0).toFixed(0) }}% Viral</v-chip>
              </div>
              
              <div class="clip-selector">
                <v-btn icon small @click="previousClip" :disabled="currentClipIndex <= 0">
                  <v-icon>chevron_left</v-icon>
                </v-btn>
                <span>{{ currentClipIndex + 1 }}/{{ clips.length }}</span>
                <v-btn icon small @click="nextClip" :disabled="currentClipIndex >= clips.length - 1">
                  <v-icon>chevron_right</v-icon>
                </v-btn>
              </div>
            </div>
          </div>
        </div>

        <!-- Timeline View -->
        <div class="timeline-view" v-if="viewMode === 'timeline' && videoUrl">
          <div class="timeline-header">
            <h4>Timeline Editor</h4>
            <v-btn small @click="syncPlayback" :disabled="!isLoaded">
              <v-icon left>sync</v-icon>
              Sync Playback
            </v-btn>
          </div>
          
          <video 
            ref="timelinePlayer"
            :src="videoUrl"
            @loadedmetadata="onTimelineLoaded"
            @timeupdate="onTimelineUpdate"
            controls
            class="timeline-video"
          >
          </video>
          
          <div class="clips-timeline" v-if="clips.length > 0">
            <div class="timeline-track">
              <div class="timeline-ruler">
                <div 
                  v-for="mark in timelineMarks" 
                  :key="mark.time"
                  class="time-mark"
                  :style="{ left: (mark.time / longFormDuration * 100) + '%' }"
                >
                  {{ formatTime(mark.time) }}
                </div>
              </div>
              
              <div class="clips-track">
                <div 
                  v-for="(clip, index) in clips"
                  :key="clip.id || index"
                  class="clip-segment"
                  :class="{ active: currentClipIndex === index, selected: selectedClipIndex === index }"
                  :style="getClipTimelineStyle(clip)"
                  @click="selectClip(index)"
                  @dblclick="jumpToClipStart(clip)"
                >
                  <div class="clip-content">
                    <span class="clip-number">{{ index + 1 }}</span>
                    <span class="clip-score">{{ (clip.viral_score * 100 || 0).toFixed(0) }}%</span>
                  </div>
                  
                  <v-tooltip top>
                    <template v-slot:activator="{ on }">
                      <div v-on="on" class="clip-tooltip-target"></div>
                    </template>
                    <div>
                      <strong>Clip {{ index + 1 }}</strong><br>
                      Duration: {{ formatTime(clip.duration || 30) }}<br>
                      Viral Score: {{ (clip.viral_score * 100 || 0).toFixed(1) }}%<br>
                      Engagement: {{ (clip.engagement_score * 100 || 0).toFixed(1) }}%<br>
                      Platform: {{ clip.platform_optimization ? Object.keys(clip.platform_optimization)[0] : 'General' }}
                    </div>
                  </v-tooltip>
                </div>
              </div>
            </div>
          </div>
        </div>
          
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
        // View state
        viewMode: 'single',
        liveEditingMode: false,
        isShowingClip: false,
        
        // Video URLs and data
        videoUrl: null,
        clips: [],
        currentClipIndex: 0,
        selectedClipIndex: -1,
        
        // Long-form video state
        isLoaded: false,
        isPlaying: false,
        currentTime: 0,
        duration: 0,
        longFormCurrentTime: 0,
        longFormDuration: 0,
        
        // Short-form video state
        shortFormCurrentTime: 0,
        shortFormDuration: 0,
        
        // Timeline state
        timelineMarks: [],
        syncedPlayback: false,
        
        // Frame and analysis data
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
      
      hasClips() {
        return this.clips.length > 0;
      },
      
      currentClip() {
        return this.clips[this.currentClipIndex] || null;
      },
      
      currentVideoUrl() {
        return this.isShowingClip ? this.currentClipUrl : this.videoUrl;
      },
      
      currentClipUrl() {
        const clip = this.currentClip;
        if (!clip || !this.videoUrl) return null;
        
        // Generate clip URL with time parameters
        const baseUrl = this.videoUrl;
        const start = clip.start_time || 0;
        const end = clip.end_time || clip.start_time + (clip.duration || 30);
        return `${baseUrl}#t=${start},${end}`;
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
          
          // Load associated clips
          await this.loadClips();
          
          // Generate timeline marks
          this.generateTimelineMarks();
        } catch (error) {
          console.error('Failed to load video:', error);
        }
      },
      
      async loadClips() {
        if (this.collection === 'video_projects' && this.primaryKey) {
          try {
            const clipsResponse = await this.$api.get('/items/video_clips', {
              params: {
                filter: {
                  video_project_id: { _eq: this.primaryKey }
                },
                sort: 'start_time'
              }
            });
            this.clips = clipsResponse.data.data || [];
            
            // If no clips in database, try to get from AI analysis results
            if (this.clips.length === 0) {
              await this.loadAIGeneratedClips();
            }
          } catch (error) {
            console.error('Failed to load clips:', error);
          }
        }
      },
      
      async loadAIGeneratedClips() {
        try {
          // Check for AI-generated clips in analysis results
          const analysisResponse = await this.$api.get('/items/analysis_results', {
            params: {
              filter: {
                video_project_id: { _eq: this.primaryKey },
                analysis_type: { _eq: 'clip_selection' }
              },
              sort: '-created_at',
              limit: 1
            }
          });
          
          if (analysisResponse.data.data.length > 0) {
            const analysisResult = analysisResponse.data.data[0];
            if (analysisResult.result_data && analysisResult.result_data.selected_clips) {
              this.clips = analysisResult.result_data.selected_clips.map((clip, index) => ({
                id: `ai-clip-${index}`,
                name: `AI Clip ${index + 1}`,
                start_time: clip.start_time || 0,
                end_time: clip.end_time || (clip.start_time + (clip.duration || 30)),
                duration: clip.duration || 30,
                viral_score: clip.viral_score || 0,
                engagement_score: clip.engagement_score || 0,
                quality_score: clip.quality_score || 0,
                platform_optimization: clip.platform_optimization || {},
                clip_type: clip.clip_type || 'standard',
                confidence: clip.confidence || 0,
                metadata: clip.metadata || {}
              }));
            }
          }
        } catch (error) {
          console.error('Failed to load AI-generated clips:', error);
        }
      },
      
      generateTimelineMarks() {
        if (!this.longFormDuration && !this.duration) return;
        
        const totalDuration = this.longFormDuration || this.duration;
        const marks = [];
        
        // Generate marks every 30 seconds for videos longer than 2 minutes
        const interval = totalDuration > 120 ? 30 : 10;
        
        for (let time = 0; time <= totalDuration; time += interval) {
          marks.push({ time });
        }
        
        this.timelineMarks = marks;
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
      
      onLongFormLoaded() {
        this.longFormDuration = this.$refs.longFormPlayer.duration;
        this.generateTimelineMarks();
      },
      
      onShortFormLoaded() {
        this.shortFormDuration = this.$refs.shortFormPlayer.duration;
      },
      
      onTimelineLoaded() {
        this.longFormDuration = this.$refs.timelinePlayer.duration;
        this.generateTimelineMarks();
      },
      
      onTimeUpdate() {
        this.currentTime = this.$refs.videoPlayer.currentTime;
        this.currentFrame = Math.floor(this.currentTime * this.fps);
        this.updateCurrentSegment();
      },
      
      onLongFormTimeUpdate() {
        this.longFormCurrentTime = this.$refs.longFormPlayer.currentTime;
        if (this.syncedPlayback && this.$refs.shortFormPlayer) {
          // Sync short form player if within clip bounds
          this.syncShortFormPlayback();
        }
      },
      
      onShortFormTimeUpdate() {
        this.shortFormCurrentTime = this.$refs.shortFormPlayer.currentTime;
      },
      
      onTimelineUpdate() {
        this.longFormCurrentTime = this.$refs.timelinePlayer.currentTime;
        this.highlightActiveClip();
      },
      
      onPlay() {
        this.isPlaying = true;
      },
      
      onPause() {
        this.isPlaying = false;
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
        const clip = this.selectedClipIndex >= 0 ? this.clips[this.selectedClipIndex] : this.currentClip;
        if (!clip) {
          this.$notify({
            title: 'No Clip Selected',
            text: 'Please select a clip to export',
            type: 'warning'
          });
          return;
        }
        
        // Call the AI processing pipeline to generate the actual clip file
        this.generateClipFile(clip);
      },
      
      async generateClipFile(clip) {
        try {
          const response = await this.$api.post('/flows/trigger/generate-video-clip', {
            video_project_id: this.primaryKey,
            clip_data: {
              start_time: clip.start_time,
              end_time: clip.end_time,
              duration: clip.duration,
              name: clip.name || `Clip ${this.clips.indexOf(clip) + 1}`
            }
          });
          
          this.$notify({
            title: 'Clip Export Started',
            text: 'Your clip is being generated. You will be notified when ready.',
            type: 'success'
          });
        } catch (error) {
          this.$notify({
            title: 'Export Failed',
            text: 'Failed to start clip generation process',
            type: 'error'
          });
        }
      },
      
      // New methods for enhanced functionality
      switchVideoType() {
        this.isShowingClip = !this.isShowingClip;
        if (this.isShowingClip && this.clips.length === 0) {
          this.$notify({
            title: 'No Clips Available',
            text: 'No clips have been generated for this video yet',
            type: 'warning'
          });
          this.isShowingClip = false;
        }
      },
      
      previousClip() {
        if (this.currentClipIndex > 0) {
          this.currentClipIndex--;
        }
      },
      
      nextClip() {
        if (this.currentClipIndex < this.clips.length - 1) {
          this.currentClipIndex++;
        }
      },
      
      selectClip(index) {
        this.selectedClipIndex = index;
        this.currentClipIndex = index;
      },
      
      jumpToClipStart(clip) {
        if (this.$refs.timelinePlayer) {
          this.$refs.timelinePlayer.currentTime = clip.start_time || 0;
        }
        if (this.$refs.longFormPlayer) {
          this.$refs.longFormPlayer.currentTime = clip.start_time || 0;
        }
      },
      
      syncPlayback() {
        this.syncedPlayback = !this.syncedPlayback;
        if (this.syncedPlayback) {
          this.syncShortFormPlayback();
        }
      },
      
      syncShortFormPlayback() {
        const currentClip = this.currentClip;
        if (!currentClip || !this.$refs.shortFormPlayer) return;
        
        const longFormTime = this.longFormCurrentTime;
        const clipStart = currentClip.start_time || 0;
        const clipEnd = currentClip.end_time || (clipStart + (currentClip.duration || 30));
        
        if (longFormTime >= clipStart && longFormTime <= clipEnd) {
          const relativeTime = longFormTime - clipStart;
          this.$refs.shortFormPlayer.currentTime = relativeTime;
        }
      },
      
      highlightActiveClip() {
        const currentTime = this.longFormCurrentTime;
        for (let i = 0; i < this.clips.length; i++) {
          const clip = this.clips[i];
          const start = clip.start_time || 0;
          const end = clip.end_time || (start + (clip.duration || 30));
          
          if (currentTime >= start && currentTime <= end) {
            this.currentClipIndex = i;
            break;
          }
        }
      },
      
      toggleLiveEditing() {
        this.liveEditingMode = !this.liveEditingMode;
        if (this.liveEditingMode) {
          this.$notify({
            title: 'Live Editing Enabled',
            text: 'You can now make real-time edits to clips',
            type: 'info'
          });
        }
      },
      
      getViralScoreColor(score) {
        if (!score) return 'grey';
        if (score >= 0.8) return 'success';
        if (score >= 0.6) return 'warning';
        return 'error';
      },
      
      getClipTimelineStyle(clip) {
        const totalDuration = this.longFormDuration || 300; // fallback to 5 minutes
        const startPercent = ((clip.start_time || 0) / totalDuration) * 100;
        const widthPercent = ((clip.duration || 30) / totalDuration) * 100;
        
        return {
          left: `${startPercent}%`,
          width: `${Math.max(widthPercent, 2)}%`, // Minimum 2% width for visibility
          backgroundColor: this.getViralScoreColor(clip.viral_score)
        };
      }
    }
  },
  
  types: ['file'],
  
  // CSS styles for the enhanced interface
  styles: `
    .auriel-video-preview-enhanced {
      padding: 16px;
      background: #f8f9fa;
      border-radius: 8px;
    }
    
    .view-controls {
      display: flex;
      align-items: center;
      margin-bottom: 16px;
      padding: 12px;
      background: white;
      border-radius: 6px;
      box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .video-container.single-view {
      background: white;
      border-radius: 8px;
      padding: 16px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    .video-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
    }
    
    .comparison-view {
      background: white;
      border-radius: 8px;
      padding: 16px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    .video-pair {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
    }
    
    .video-side {
      display: flex;
      flex-direction: column;
    }
    
    .video-player {
      width: 100%;
      max-height: 400px;
      border-radius: 6px;
    }
    
    .video-player-small {
      width: 100%;
      max-height: 250px;
      border-radius: 6px;
    }
    
    .timeline-video {
      width: 100%;
      max-height: 300px;
      border-radius: 6px;
      margin-bottom: 16px;
    }
    
    .video-info {
      display: flex;
      gap: 8px;
      margin-top: 8px;
    }
    
    .clip-selector {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      margin-top: 12px;
    }
    
    .timeline-view {
      background: white;
      border-radius: 8px;
      padding: 16px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    .timeline-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 16px;
    }
    
    .clips-timeline {
      margin-top: 20px;
    }
    
    .timeline-track {
      position: relative;
      height: 80px;
      background: #f5f5f5;
      border-radius: 4px;
      border: 1px solid #ddd;
    }
    
    .timeline-ruler {
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 20px;
      background: #e9ecef;
      border-bottom: 1px solid #ddd;
    }
    
    .time-mark {
      position: absolute;
      top: 0;
      height: 20px;
      font-size: 10px;
      color: #666;
      transform: translateX(-50%);
      padding: 2px 4px;
    }
    
    .clips-track {
      position: absolute;
      top: 20px;
      left: 0;
      right: 0;
      height: 60px;
    }
    
    .clip-segment {
      position: absolute;
      height: 50px;
      border-radius: 4px;
      border: 2px solid transparent;
      margin: 5px 0;
      cursor: pointer;
      transition: all 0.2s ease;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    
    .clip-segment:hover {
      border-color: #007bff;
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(0,123,255,0.3);
    }
    
    .clip-segment.active {
      border-color: #28a745;
      border-width: 3px;
    }
    
    .clip-segment.selected {
      border-color: #ffc107;
      border-width: 3px;
    }
    
    .clip-content {
      display: flex;
      flex-direction: column;
      align-items: center;
      color: white;
      font-weight: bold;
      text-shadow: 1px 1px 2px rgba(0,0,0,0.7);
    }
    
    .clip-number {
      font-size: 14px;
    }
    
    .clip-score {
      font-size: 10px;
    }
    
    .clip-tooltip-target {
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
    }
  `
};
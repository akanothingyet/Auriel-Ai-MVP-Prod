/**
 * Visual Video Editor Interface Extension for Directus
 * Enhanced video editing interface with visual editor integration
 */

export default {
  id: 'visual-video-editor',
  name: 'Visual Video Editor',
  icon: 'videocam',
  description: 'Interactive video editor with live visual editing capabilities',
  component: {
    template: `
      <div class="visual-video-editor">
        <!-- Editor Mode Toggle -->
        <div class="editor-controls">
          <v-btn-toggle v-model="editorMode" mandatory>
            <v-btn value="view">
              <v-icon left>visibility</v-icon>
              View
            </v-btn>
            <v-btn value="edit">
              <v-icon left>edit</v-icon>
              Visual Edit
            </v-btn>
            <v-btn value="timeline">
              <v-icon left>timeline</v-icon>
              Timeline
            </v-btn>
          </v-btn-toggle>
          
          <v-spacer></v-spacer>
          
          <v-btn small @click="openInExternalEditor" v-if="externalEditorUrl">
            <v-icon left>open_in_new</v-icon>
            Open in Dashboard
          </v-btn>
        </div>

        <!-- Visual Editing Overlay -->
        <div class="video-container" :class="{ 'editing-active': editorMode === 'edit' }">
          <!-- Video Player with Editing Capabilities -->
          <div class="video-player-wrapper">
            <video 
              ref="videoPlayer"
              :src="videoUrl"
              @loadedmetadata="onVideoLoaded"
              @timeupdate="onTimeUpdate"
              controls
              class="video-player"
              :data-directus="getVideoDirectusAttr()"
            >
            </video>
            
            <!-- Visual Editing Overlays -->
            <div class="editing-overlays" v-if="editorMode === 'edit'">
              <!-- Editable Title Overlay -->
              <div 
                class="editable-overlay title-overlay"
                :data-directus="getTitleDirectusAttr()"
                @click="handleEditClick"
              >
                <div class="overlay-content">
                  <v-icon>title</v-icon>
                  <span>{{ videoData.title || 'Click to edit title' }}</span>
                </div>
              </div>
              
              <!-- Editable Description Overlay -->
              <div 
                class="editable-overlay description-overlay"
                :data-directus="getDescriptionDirectusAttr()"
                @click="handleEditClick"
              >
                <div class="overlay-content">
                  <v-icon>description</v-icon>
                  <span>{{ videoData.description || 'Click to edit description' }}</span>
                </div>
              </div>
              
              <!-- Platform Settings Overlay -->
              <div 
                class="editable-overlay platform-overlay"
                :data-directus="getPlatformDirectusAttr()"
                @click="handleEditClick"
              >
                <div class="overlay-content">
                  <v-icon>apps</v-icon>
                  <span>Platform: {{ videoData.platform || 'Select platform' }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Timeline View with Editable Segments -->
          <div class="timeline-container" v-if="editorMode === 'timeline'">
            <div class="timeline-header">
              <h3>Video Timeline</h3>
              <div class="timeline-controls">
                <v-btn small @click="addSegment">
                  <v-icon left>add</v-icon>
                  Add Segment
                </v-btn>
                <v-btn small @click="syncTimeline">
                  <v-icon left>sync</v-icon>
                  Sync
                </v-btn>
              </div>
            </div>
            
            <div class="timeline-track">
              <div class="timeline-ruler">
                <div 
                  v-for="mark in timelineMarks" 
                  :key="mark.time"
                  class="time-mark"
                  :style="{ left: (mark.time / duration * 100) + '%' }"
                >
                  {{ formatTime(mark.time) }}
                </div>
              </div>
              
              <div class="segments-track">
                <div 
                  v-for="(segment, index) in segments"
                  :key="segment.id || index"
                  class="segment-block editable-segment"
                  :style="getSegmentStyle(segment)"
                  :data-directus="getSegmentDirectusAttr(segment.id)"
                  @click="selectSegment(index)"
                  @dblclick="editSegment(segment)"
                >
                  <div class="segment-content">
                    <span class="segment-number">{{ index + 1 }}</span>
                    <span class="segment-type">{{ segment.segment_type }}</span>
                  </div>
                  
                  <!-- Segment editing handles -->
                  <div class="segment-handles" v-if="selectedSegmentIndex === index">
                    <div class="handle handle-start" @mousedown="startResize($event, segment, 'start')"></div>
                    <div class="handle handle-end" @mousedown="startResize($event, segment, 'end')"></div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Clips Management with Visual Editing -->
          <div class="clips-container" v-if="clips.length > 0">
            <div class="clips-header">
              <h3>Generated Clips</h3>
              <v-btn small @click="generateNewClip">
                <v-icon left>content_cut</v-icon>
                Generate Clip
              </v-btn>
            </div>
            
            <div class="clips-grid">
              <div 
                v-for="(clip, index) in clips"
                :key="clip.id || index"
                class="clip-card editable-clip"
                :class="{ selected: selectedClipIndex === index }"
                @click="selectClip(index)"
              >
                <div class="clip-preview">
                  <video 
                    :src="getClipUrl(clip)"
                    class="clip-video"
                    muted
                    preload="metadata"
                  >
                  </video>
                </div>
                
                <div class="clip-info">
                  <div 
                    class="clip-name editable-field"
                    :data-directus="getClipNameDirectusAttr(clip.id)"
                    @click.stop="handleEditClick"
                  >
                    {{ clip.clip_name || 'Untitled Clip' }}
                  </div>
                  
                  <div class="clip-metrics">
                    <div 
                      class="viral-score editable-field"
                      :data-directus="getClipScoreDirectusAttr(clip.id)"
                      @click.stop="handleEditClick"
                    >
                      <v-icon small>trending_up</v-icon>
                      {{ (clip.viral_score * 100 || 0).toFixed(0) }}%
                    </div>
                    
                    <div class="clip-duration">
                      <v-icon small>schedule</v-icon>
                      {{ formatTime(clip.duration || 30) }}
                    </div>
                  </div>
                </div>
                
                <div class="clip-actions">
                  <v-btn icon small @click.stop="previewClip(clip)">
                    <v-icon>play_arrow</v-icon>
                  </v-btn>
                  <v-btn icon small @click.stop="editClip(clip)">
                    <v-icon>edit</v-icon>
                  </v-btn>
                  <v-btn icon small @click.stop="deleteClip(clip.id)">
                    <v-icon>delete</v-icon>
                  </v-btn>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- AI Analysis Panel with Visual Editing -->
        <v-expansion-panels class="analysis-panel" v-if="analysisResults.length > 0">
          <v-expansion-panel>
            <v-expansion-panel-header>
              <div class="panel-header">
                <v-icon left>psychology</v-icon>
                AI Analysis Results
                <v-spacer></v-spacer>
                <v-chip small :color="getOverallScoreColor()">
                  {{ overallScore }}/100
                </v-chip>
              </div>
            </v-expansion-panel-header>
            <v-expansion-panel-content>
              <div class="analysis-grid">
                <div 
                  v-for="analysis in analysisResults"
                  :key="analysis.id"
                  class="analysis-item"
                >
                  <div class="analysis-header">
                    <div 
                      class="analysis-type editable-field"
                      :data-directus="getAnalysisTypeDirectusAttr(analysis.id)"
                      @click="handleEditClick"
                    >
                      {{ analysis.analysis_type }}
                    </div>
                    <div 
                      class="confidence-score editable-field"
                      :data-directus="getAnalysisConfidenceDirectusAttr(analysis.id)"
                      @click="handleEditClick"
                    >
                      {{ (analysis.confidence_score || 0).toFixed(1) }}%
                    </div>
                  </div>
                  
                  <div class="analysis-results">
                    <div 
                      class="results-content editable-field"
                      :data-directus="getAnalysisResultsDirectusAttr(analysis.id)"
                      @click="handleEditClick"
                    >
                      {{ JSON.stringify(analysis.results, null, 2) }}
                    </div>
                  </div>
                </div>
              </div>
            </v-expansion-panel-content>
          </v-expansion-panel>
        </v-expansion-panels>

        <!-- Status Bar -->
        <div class="status-bar">
          <div class="status-item">
            <v-icon small>info</v-icon>
            Mode: {{ editorMode }}
          </div>
          <div class="status-item" v-if="currentTime">
            <v-icon small>schedule</v-icon>
            {{ formatTime(currentTime) }} / {{ formatTime(duration) }}
          </div>
          <div class="status-item" v-if="visualEditingActive">
            <v-icon small color="success">check_circle</v-icon>
            Visual Editing Active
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
        editorMode: 'view',
        videoUrl: null,
        videoData: {},
        currentTime: 0,
        duration: 0,
        segments: [],
        clips: [],
        analysisResults: [],
        selectedSegmentIndex: -1,
        selectedClipIndex: -1,
        timelineMarks: [],
        visualEditingActive: false,
        resizing: null
      };
    },
    
    computed: {
      externalEditorUrl() {
        return this.field.meta?.external_editor_url || 'http://localhost:3000/editor';
      },
      
      overallScore() {
        if (this.analysisResults.length === 0) return 0;
        const sum = this.analysisResults.reduce((acc, result) => acc + (result.confidence_score || 0), 0);
        return Math.round(sum / this.analysisResults.length);
      }
    },
    
    async mounted() {
      if (this.value) {
        await this.loadVideoData();
        await this.loadRelatedData();
        this.initializeVisualEditing();
      }
    },
    
    methods: {
      async loadVideoData() {
        try {
          // Load video file data
          const videoResponse = await this.$api.get(`/files/${this.value}`);
          this.videoUrl = `/assets/${videoResponse.data.data.id}`;
          
          // Load video project data if we're in video_projects collection
          if (this.collection === 'video_projects' && this.primaryKey) {
            const projectResponse = await this.$api.get(`/items/video_projects/${this.primaryKey}`);
            this.videoData = projectResponse.data.data;
          }
        } catch (error) {
          console.error('Failed to load video data:', error);
        }
      },
      
      async loadRelatedData() {
        if (this.collection === 'video_projects' && this.primaryKey) {
          try {
            // Load segments
            const segmentsResponse = await this.$api.get('/items/video_segments', {
              params: {
                filter: { video_project_id: { _eq: this.primaryKey } },
                sort: 'segment_number'
              }
            });
            this.segments = segmentsResponse.data.data || [];
            
            // Load clips
            const clipsResponse = await this.$api.get('/items/generated_clips', {
              params: {
                filter: { video_project_id: { _eq: this.primaryKey } },
                sort: 'start_time'
              }
            });
            this.clips = clipsResponse.data.data || [];
            
            // Load analysis results
            const analysisResponse = await this.$api.get('/items/ai_analysis', {
              params: {
                filter: { video_project_id: { _eq: this.primaryKey } }
              }
            });
            this.analysisResults = analysisResponse.data.data || [];
          } catch (error) {
            console.error('Failed to load related data:', error);
          }
        }
      },
      
      initializeVisualEditing() {
        // Initialize visual editing when in edit mode
        if (this.editorMode === 'edit') {
          this.visualEditingActive = true;
          // Trigger visual editor initialization
          this.$nextTick(() => {
            if (window.directusVisualEditor) {
              window.directusVisualEditor.refresh();
            }
          });
        }
      },
      
      // Directus attribute generators
      getVideoDirectusAttr() {
        return this.createDirectusAttr('video_projects', 'video_file');
      },
      
      getTitleDirectusAttr() {
        return this.createDirectusAttr('video_projects', 'title');
      },
      
      getDescriptionDirectusAttr() {
        return this.createDirectusAttr('video_projects', 'description');
      },
      
      getPlatformDirectusAttr() {
        return this.createDirectusAttr('video_projects', 'platform');
      },
      
      getSegmentDirectusAttr(segmentId) {
        return this.createDirectusAttr('video_segments', 'segment_type', segmentId);
      },
      
      getClipNameDirectusAttr(clipId) {
        return this.createDirectusAttr('generated_clips', 'clip_name', clipId);
      },
      
      getClipScoreDirectusAttr(clipId) {
        return this.createDirectusAttr('generated_clips', 'viral_score', clipId);
      },
      
      getAnalysisTypeDirectusAttr(analysisId) {
        return this.createDirectusAttr('ai_analysis', 'analysis_type', analysisId);
      },
      
      getAnalysisConfidenceDirectusAttr(analysisId) {
        return this.createDirectusAttr('ai_analysis', 'confidence_score', analysisId);
      },
      
      getAnalysisResultsDirectusAttr(analysisId) {
        return this.createDirectusAttr('ai_analysis', 'results', analysisId);
      },
      
      createDirectusAttr(collection, field, itemId = null) {
        const id = itemId || this.primaryKey;
        return \`\${collection}:\${id}:\${field}:drawer\`;
      },
      
      // Event handlers
      onVideoLoaded() {
        this.duration = this.$refs.videoPlayer.duration;
        this.generateTimelineMarks();
      },
      
      onTimeUpdate() {
        this.currentTime = this.$refs.videoPlayer.currentTime;
      },
      
      handleEditClick(event) {
        // Handle clicks on editable elements
        if (this.editorMode === 'edit') {
          event.stopPropagation();
          // Visual editor will handle the actual editing
        }
      },
      
      selectSegment(index) {
        this.selectedSegmentIndex = index;
      },
      
      selectClip(index) {
        this.selectedClipIndex = index;
      },
      
      // Utility methods
      formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        return \`\${mins}:\${secs.toString().padStart(2, '0')}\`;
      },
      
      getSegmentStyle(segment) {
        const startPercent = (segment.start_time_ms / 1000 / this.duration) * 100;
        const widthPercent = ((segment.end_time_ms - segment.start_time_ms) / 1000 / this.duration) * 100;
        
        return {
          left: \`\${startPercent}%\`,
          width: \`\${widthPercent}%\`,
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
      
      getOverallScoreColor() {
        if (this.overallScore >= 80) return 'success';
        if (this.overallScore >= 60) return 'warning';
        return 'error';
      },
      
      generateTimelineMarks() {
        const marks = [];
        const interval = this.duration > 120 ? 30 : 10;
        
        for (let time = 0; time <= this.duration; time += interval) {
          marks.push({ time });
        }
        
        this.timelineMarks = marks;
      },
      
      getClipUrl(clip) {
        if (!clip || !this.videoUrl) return null;
        const start = clip.start_time || 0;
        const end = clip.end_time || clip.start_time + (clip.duration || 30);
        return \`\${this.videoUrl}#t=\${start},\${end}\`;
      },
      
      // Action methods
      openInExternalEditor() {
        const url = \`\${this.externalEditorUrl}?video=\${this.primaryKey}\`;
        window.open(url, '_blank');
      },
      
      async addSegment() {
        // Add new segment at current time
        const newSegment = {
          video_project_id: this.primaryKey,
          start_time_ms: this.currentTime * 1000,
          end_time_ms: (this.currentTime + 30) * 1000,
          segment_type: 'main_content',
          segment_number: this.segments.length + 1
        };
        
        try {
          const response = await this.$api.post('/items/video_segments', newSegment);
          this.segments.push(response.data.data);
        } catch (error) {
          console.error('Failed to add segment:', error);
        }
      },
      
      async generateNewClip() {
        // Generate new clip from current time
        const clipData = {
          video_project_id: this.primaryKey,
          start_time: this.currentTime,
          end_time: this.currentTime + 30,
          duration: 30,
          clip_name: \`Clip \${this.clips.length + 1}\`
        };
        
        try {
          const response = await this.$api.post('/items/generated_clips', clipData);
          this.clips.push(response.data.data);
        } catch (error) {
          console.error('Failed to generate clip:', error);
        }
      },
      
      previewClip(clip) {
        if (this.$refs.videoPlayer) {
          this.$refs.videoPlayer.currentTime = clip.start_time || 0;
          this.$refs.videoPlayer.play();
        }
      },
      
      editClip(clip) {
        // Switch to edit mode for this clip
        this.editorMode = 'edit';
        this.selectedClipIndex = this.clips.findIndex(c => c.id === clip.id);
      },
      
      async deleteClip(clipId) {
        try {
          await this.$api.delete(\`/items/generated_clips/\${clipId}\`);
          this.clips = this.clips.filter(c => c.id !== clipId);
        } catch (error) {
          console.error('Failed to delete clip:', error);
        }
      },
      
      syncTimeline() {
        // Sync timeline with video player
        this.generateTimelineMarks();
        this.$forceUpdate();
      }
    },
    
    watch: {
      editorMode(newMode) {
        if (newMode === 'edit') {
          this.initializeVisualEditing();
        } else {
          this.visualEditingActive = false;
        }
      }
    }
  },
  
  types: ['file']
};
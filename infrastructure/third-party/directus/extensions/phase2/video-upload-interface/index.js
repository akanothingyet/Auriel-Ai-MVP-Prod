/**
 * Video Upload Interface for Directus
 * Provides drag-and-drop video upload with preview and metadata extraction
 */

export default {
  id: 'auriel-video-upload',
  name: 'Auriel Video Upload',
  icon: 'cloud_upload',
  description: 'Enhanced video upload with drag-and-drop, preview, and automatic metadata extraction',
  component: {
    template: `
      <div class="auriel-video-upload">
        <!-- Upload Area -->
        <div 
          class="upload-area"
          :class="{ 
            'drag-over': isDragging,
            'has-video': hasVideo 
          }"
          @drop="handleDrop"
          @dragover="handleDragOver"
          @dragleave="handleDragLeave"
          @click="openFileDialog"
        >
          <input
            ref="fileInput"
            type="file"
            accept="video/*"
            @change="handleFileSelect"
            style="display: none"
          />
          
          <div v-if="!hasVideo" class="upload-prompt">
            <v-icon size="64" color="primary">cloud_upload</v-icon>
            <h3>Drop video here or click to browse</h3>
            <p class="text-caption">
              Supported formats: MP4, MOV, AVI, WebM (Max: {{ maxSizeGB }}GB)
            </p>
          </div>
          
          <div v-else class="video-preview">
            <video 
              ref="videoPreview"
              :src="previewUrl"
              @loadedmetadata="extractMetadata"
              controls
              style="max-width: 100%; max-height: 400px;"
            />
          </div>
        </div>
        
        <!-- Upload Progress -->
        <v-progress-linear
          v-if="isUploading"
          :value="uploadProgress"
          height="25"
          striped
          color="primary"
        >
          <template v-slot:default="{ value }">
            <strong>{{ Math.ceil(value) }}%</strong>
          </template>
        </v-progress-linear>
        
        <!-- Video Metadata -->
        <v-card v-if="metadata" class="mt-4">
          <v-card-title>Video Information</v-card-title>
          <v-card-text>
            <v-row>
              <v-col cols="12" sm="6">
                <v-text-field
                  v-model="projectData.title"
                  label="Video Title"
                  required
                  :rules="[v => !!v || 'Title is required']"
                />
              </v-col>
              <v-col cols="12" sm="6">
                <v-select
                  v-model="projectData.status"
                  :items="statusOptions"
                  label="Status"
                />
              </v-col>
            </v-row>
            
            <v-row>
              <v-col cols="12">
                <v-textarea
                  v-model="projectData.description"
                  label="Description"
                  rows="3"
                />
              </v-col>
            </v-row>
            
            <v-row>
              <v-col cols="12" sm="4">
                <v-text-field
                  :value="formatDuration(metadata.duration)"
                  label="Duration"
                  readonly
                  prepend-icon="timer"
                />
              </v-col>
              <v-col cols="12" sm="4">
                <v-text-field
                  :value="metadata.resolution"
                  label="Resolution"
                  readonly
                  prepend-icon="aspect_ratio"
                />
              </v-col>
              <v-col cols="12" sm="4">
                <v-text-field
                  :value="formatFileSize(metadata.size)"
                  label="File Size"
                  readonly
                  prepend-icon="storage"
                />
              </v-col>
            </v-row>
            
            <v-row>
              <v-col cols="12">
                <v-chip-group
                  v-model="projectData.target_platforms"
                  multiple
                  column
                >
                  <v-chip
                    v-for="platform in platformOptions"
                    :key="platform.value"
                    :value="platform.value"
                    filter
                    outlined
                  >
                    <v-icon left small>{{ platform.icon }}</v-icon>
                    {{ platform.text }}
                  </v-chip>
                </v-chip-group>
              </v-col>
            </v-row>
          </v-card-text>
          
          <v-card-actions>
            <v-spacer></v-spacer>
            <v-btn text @click="cancelUpload">Cancel</v-btn>
            <v-btn 
              color="primary" 
              @click="startUpload"
              :loading="isUploading"
              :disabled="!isValid"
            >
              <v-icon left>cloud_upload</v-icon>
              Upload & Analyze
            </v-btn>
          </v-card-actions>
        </v-card>
        
        <!-- Processing Options -->
        <v-expansion-panels v-if="hasVideo" class="mt-4">
          <v-expansion-panel>
            <v-expansion-panel-header>
              Processing Options
            </v-expansion-panel-header>
            <v-expansion-panel-content>
              <v-row>
                <v-col cols="12">
                  <v-checkbox
                    v-model="processingOptions.autoAnalyze"
                    label="Automatically start AI analysis after upload"
                  />
                </v-col>
              </v-row>
              
              <v-row>
                <v-col cols="12">
                  <div class="text-subtitle-2 mb-2">AI Analysis Types</div>
                  <v-checkbox
                    v-model="processingOptions.sceneDetection"
                    label="Scene Detection"
                    hint="Identify scene changes and transitions"
                    persistent-hint
                  />
                  <v-checkbox
                    v-model="processingOptions.patternRecognition"
                    label="Pattern Recognition"
                    hint="Detect viral patterns and engagement hooks"
                    persistent-hint
                  />
                  <v-checkbox
                    v-model="processingOptions.audioAnalysis"
                    label="Audio Analysis"
                    hint="Analyze music, speech, and sound effects"
                    persistent-hint
                  />
                  <v-checkbox
                    v-model="processingOptions.contentModeration"
                    label="Content Moderation"
                    hint="Check for inappropriate content"
                    persistent-hint
                  />
                </v-col>
              </v-row>
              
              <v-row>
                <v-col cols="12" sm="6">
                  <v-select
                    v-model="processingOptions.priority"
                    :items="priorityOptions"
                    label="Processing Priority"
                  />
                </v-col>
                <v-col cols="12" sm="6">
                  <v-text-field
                    v-model.number="processingOptions.maxClips"
                    label="Max Clips to Generate"
                    type="number"
                    min="1"
                    max="50"
                  />
                </v-col>
              </v-row>
            </v-expansion-panel-content>
          </v-expansion-panel>
        </v-expansion-panels>
      </div>
    `,
    
    props: {
      value: {
        type: [String, Object],
        default: null
      },
      collection: {
        type: String,
        default: 'video_projects'
      }
    },
    
    data() {
      return {
        isDragging: false,
        isUploading: false,
        uploadProgress: 0,
        previewUrl: null,
        metadata: null,
        projectData: {
          title: '',
          description: '',
          status: 'processing',
          target_platforms: []
        },
        processingOptions: {
          autoAnalyze: true,
          sceneDetection: true,
          patternRecognition: true,
          audioAnalysis: true,
          contentModeration: true,
          priority: 'normal',
          maxClips: 10
        },
        maxSizeGB: 2,
        statusOptions: [
          { text: 'Processing', value: 'processing' },
          { text: 'Active', value: 'active' },
          { text: 'Archived', value: 'archived' }
        ],
        platformOptions: [
          { text: 'TikTok', value: 'tiktok', icon: 'video_library' },
          { text: 'YouTube Shorts', value: 'youtube_shorts', icon: 'play_circle' },
          { text: 'Instagram Reels', value: 'instagram_reels', icon: 'camera_alt' },
          { text: 'Twitter', value: 'twitter', icon: 'tag' }
        ],
        priorityOptions: [
          { text: 'Low', value: 'low' },
          { text: 'Normal', value: 'normal' },
          { text: 'High', value: 'high' }
        ],
        currentFile: null
      };
    },
    
    computed: {
      hasVideo() {
        return !!this.previewUrl;
      },
      
      isValid() {
        return this.projectData.title && this.hasVideo && !this.isUploading;
      }
    },
    
    methods: {
      handleDragOver(e) {
        e.preventDefault();
        this.isDragging = true;
      },
      
      handleDragLeave(e) {
        e.preventDefault();
        this.isDragging = false;
      },
      
      handleDrop(e) {
        e.preventDefault();
        this.isDragging = false;
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
          this.processFile(files[0]);
        }
      },
      
      openFileDialog() {
        this.$refs.fileInput.click();
      },
      
      handleFileSelect(e) {
        const files = e.target.files;
        if (files.length > 0) {
          this.processFile(files[0]);
        }
      },
      
      processFile(file) {
        // Validate file type
        if (!file.type.startsWith('video/')) {
          this.$notify({
            title: 'Invalid File',
            text: 'Please select a video file',
            type: 'error'
          });
          return;
        }
        
        // Validate file size
        const maxSize = this.maxSizeGB * 1024 * 1024 * 1024;
        if (file.size > maxSize) {
          this.$notify({
            title: 'File Too Large',
            text: `Maximum file size is ${this.maxSizeGB}GB`,
            type: 'error'
          });
          return;
        }
        
        this.currentFile = file;
        this.previewUrl = URL.createObjectURL(file);
        this.projectData.title = file.name.replace(/\.[^/.]+$/, '');
      },
      
      extractMetadata() {
        const video = this.$refs.videoPreview;
        this.metadata = {
          duration: video.duration,
          width: video.videoWidth,
          height: video.videoHeight,
          resolution: `${video.videoWidth}x${video.videoHeight}`,
          size: this.currentFile.size,
          type: this.currentFile.type,
          fps: 30 // Would need MediaInfo API for accurate FPS
        };
      },
      
      formatDuration(seconds) {
        const h = Math.floor(seconds / 3600);
        const m = Math.floor((seconds % 3600) / 60);
        const s = Math.floor(seconds % 60);
        
        if (h > 0) {
          return `${h}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
        }
        return `${m}:${s.toString().padStart(2, '0')}`;
      },
      
      formatFileSize(bytes) {
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        if (bytes === 0) return '0 Bytes';
        const i = Math.floor(Math.log(bytes) / Math.log(1024));
        return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i];
      },
      
      async startUpload() {
        if (!this.isValid) return;
        
        this.isUploading = true;
        this.uploadProgress = 0;
        
        try {
          // Upload video file
          const formData = new FormData();
          formData.append('file', this.currentFile);
          formData.append('folder', 'videos');
          
          const fileResponse = await this.$api.post('/files', formData, {
            onUploadProgress: (progressEvent) => {
              this.uploadProgress = Math.round(
                (progressEvent.loaded * 100) / progressEvent.total
              );
            }
          });
          
          const fileId = fileResponse.data.data.id;
          
          // Create video project
          const projectResponse = await this.$api.post('/items/video_projects', {
            title: this.projectData.title,
            description: this.projectData.description,
            status: this.projectData.status,
            source_file: fileId,
            duration_ms: Math.floor(this.metadata.duration * 1000),
            resolution_width: this.metadata.width,
            resolution_height: this.metadata.height,
            file_size_bytes: this.metadata.size,
            target_platforms: this.projectData.target_platforms,
            processing_config: {
              auto_analyze: this.processingOptions.autoAnalyze,
              scene_detection: this.processingOptions.sceneDetection,
              pattern_recognition: this.processingOptions.patternRecognition,
              audio_analysis: this.processingOptions.audioAnalysis,
              content_moderation: this.processingOptions.contentModeration,
              priority: this.processingOptions.priority,
              max_clips: this.processingOptions.maxClips
            }
          });
          
          this.$emit('input', projectResponse.data.data.id);
          
          // Start processing if auto-analyze is enabled
          if (this.processingOptions.autoAnalyze) {
            await this.startProcessing(projectResponse.data.data.id);
          }
          
          this.$notify({
            title: 'Upload Complete',
            text: 'Video uploaded successfully!',
            type: 'success'
          });
          
          // Reset form
          this.resetForm();
          
        } catch (error) {
          console.error('Upload failed:', error);
          this.$notify({
            title: 'Upload Failed',
            text: error.message || 'Failed to upload video',
            type: 'error'
          });
        } finally {
          this.isUploading = false;
        }
      },
      
      async startProcessing(projectId) {
        try {
          const processingTypes = [];
          if (this.processingOptions.sceneDetection) processingTypes.push('scene_detection');
          if (this.processingOptions.patternRecognition) processingTypes.push('pattern_recognition');
          if (this.processingOptions.audioAnalysis) processingTypes.push('audio_analysis');
          if (this.processingOptions.contentModeration) processingTypes.push('content_moderation');
          
          // Create processing job
          await this.$api.post('/items/processing_jobs', {
            video_project_id: projectId,
            job_type: 'ai_processing',
            priority: this.processingOptions.priority,
            status: 'queued',
            configuration: {
              processing_types: processingTypes,
              max_clips: this.processingOptions.maxClips
            }
          });
          
          this.$notify({
            title: 'Processing Started',
            text: 'AI analysis has been queued',
            type: 'info'
          });
        } catch (error) {
          console.error('Failed to start processing:', error);
        }
      },
      
      cancelUpload() {
        this.resetForm();
      },
      
      resetForm() {
        this.previewUrl = null;
        this.metadata = null;
        this.currentFile = null;
        this.projectData = {
          title: '',
          description: '',
          status: 'processing',
          target_platforms: []
        };
        if (this.$refs.fileInput) {
          this.$refs.fileInput.value = '';
        }
      }
    },
    
    beforeDestroy() {
      if (this.previewUrl) {
        URL.revokeObjectURL(this.previewUrl);
      }
    }
  },
  
  types: ['uuid', 'string']
};
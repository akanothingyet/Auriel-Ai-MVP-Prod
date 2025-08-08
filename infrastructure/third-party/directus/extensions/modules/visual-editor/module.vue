<template>
  <private-view title="Visual Editor">
    <template #headline>
      <v-breadcrumb :items="breadcrumb" />
    </template>

    <template #title-outer:prepend>
      <v-button class="header-icon" rounded icon secondary disabled>
        <v-icon name="brush" />
      </v-button>
    </template>

    <template #actions>
      <v-button 
        v-if="currentProject" 
        @click="saveChanges" 
        :loading="saving"
        icon 
        rounded
      >
        <v-icon name="save" />
      </v-button>
    </template>

    <template #navigation>
      <v-list nav>
        <v-list-item 
          v-for="page in pages" 
          :key="page.id"
          :active="activePage === page.id"
          @click="activePage = page.id"
        >
          <v-list-item-icon>
            <v-icon :name="page.icon" />
          </v-list-item-icon>
          <v-list-item-content>
            <v-text-overflow :text="page.name" />
          </v-list-item-content>
        </v-list-item>
      </v-list>
    </template>

    <div class="visual-editor-container">
      <!-- Project Selector -->
      <div v-if="activePage === 'projects'" class="page-content">
        <div class="header-section">
          <h2>Select a Video Project</h2>
          <v-button @click="createNewProject" icon rounded>
            <v-icon name="add" />
          </v-button>
        </div>
        
        <div class="projects-grid">
          <div 
            v-for="project in projects" 
            :key="project.id"
            class="project-card"
            @click="selectProject(project)"
          >
            <div class="project-thumbnail">
              <img 
                v-if="project.thumbnail_url" 
                :src="project.thumbnail_url" 
                :alt="project.title"
              />
              <v-icon v-else name="videocam" x-large />
            </div>
            <div class="project-info">
              <h3>{{ project.title }}</h3>
              <p>{{ project.description }}</p>
              <div class="project-meta">
                <v-chip small>{{ project.status }}</v-chip>
                <span>{{ formatDate(project.created_at) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Video Editor -->
      <div v-if="activePage === 'editor' && currentProject" class="page-content">
        <div class="editor-header">
          <h2>{{ currentProject.title }}</h2>
          <div class="editor-actions">
            <v-button @click="processVideo" :loading="processing">
              <v-icon name="play_arrow" left />
              Process Video
            </v-button>
            <v-button @click="exportClips" secondary>
              <v-icon name="download" left />
              Export Clips
            </v-button>
          </div>
        </div>

        <div class="editor-workspace">
          <!-- Video Player -->
          <div class="video-section">
            <div class="video-player">
              <video 
                ref="videoPlayer"
                :src="currentVideo?.url"
                controls
                @timeupdate="updateTimeline"
              />
            </div>
            
            <!-- Timeline -->
            <div class="timeline-container">
              <div class="timeline-ruler">
                <div 
                  v-for="marker in timelineMarkers" 
                  :key="marker"
                  class="time-marker"
                  :style="{ left: `${(marker / videoDuration) * 100}%` }"
                >
                  {{ formatTime(marker) }}
                </div>
              </div>
              
              <div class="timeline-track">
                <div 
                  v-for="segment in videoSegments" 
                  :key="segment.id"
                  class="segment"
                  :class="{ selected: segment.is_selected }"
                  :style="{
                    left: `${(segment.start_time / videoDuration) * 100}%`,
                    width: `${((segment.end_time - segment.start_time) / videoDuration) * 100}%`
                  }"
                  @click="toggleSegmentSelection(segment)"
                >
                  <div class="segment-info">
                    <span class="segment-name">{{ segment.clip_name }}</span>
                    <span class="viral-score">{{ segment.viral_score }}%</span>
                  </div>
                </div>
              </div>
              
              <div class="playhead" :style="{ left: `${playheadPosition}%` }" />
            </div>
          </div>

          <!-- Clips Panel -->
          <div class="clips-panel">
            <h3>AI-Generated Clips</h3>
            
            <div class="clips-filters">
              <v-select
                v-model="platformFilter"
                :items="platforms"
                placeholder="All Platforms"
                @input="filterClips"
              />
              <v-slider
                v-model="minViralScore"
                :min="0"
                :max="100"
                :step="5"
                label="Min Viral Score"
                @input="filterClips"
              />
            </div>
            
            <div class="clips-list">
              <div 
                v-for="clip in filteredClips" 
                :key="clip.id"
                class="clip-item"
                :class="{ selected: clip.is_selected }"
              >
                <div class="clip-thumbnail">
                  <img :src="clip.thumbnail_url" :alt="clip.clip_name" />
                  <div class="clip-duration">
                    {{ formatDuration(clip.end_time - clip.start_time) }}
                  </div>
                </div>
                
                <div class="clip-details">
                  <h4>{{ clip.clip_name }}</h4>
                  <div class="clip-meta">
                    <v-chip 
                      small 
                      :color="getViralScoreColor(clip.viral_score)"
                    >
                      {{ clip.viral_score }}% viral
                    </v-chip>
                    <v-chip small outlined>
                      {{ clip.platform_optimization }}
                    </v-chip>
                  </div>
                  <p class="clip-metrics">
                    Engagement: {{ clip.engagement_prediction }}%
                  </p>
                </div>
                
                <div class="clip-actions">
                  <v-checkbox
                    v-model="clip.is_selected"
                    @change="updateClipSelection(clip)"
                  />
                  <v-button 
                    @click="playClip(clip)" 
                    icon 
                    x-small
                  >
                    <v-icon name="play_arrow" />
                  </v-button>
                  <v-button 
                    @click="editClip(clip)" 
                    icon 
                    x-small
                  >
                    <v-icon name="edit" />
                  </v-button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Batch Processing -->
      <div v-if="activePage === 'batch'" class="page-content">
        <h2>Batch Processing</h2>
        
        <div class="batch-upload">
          <div 
            class="batch-dropzone"
            :class="{ dragging: batchDragging }"
            @drop="handleBatchDrop"
            @dragover.prevent="batchDragging = true"
            @dragleave.prevent="batchDragging = false"
          >
            <v-icon name="cloud_upload" x-large />
            <h3>Drop Multiple Videos Here</h3>
            <p>Process multiple videos at once</p>
          </div>
        </div>
        
        <div v-if="batchQueue.length > 0" class="batch-queue">
          <h3>Processing Queue</h3>
          <div class="queue-list">
            <div 
              v-for="item in batchQueue" 
              :key="item.id"
              class="queue-item"
            >
              <div class="queue-info">
                <v-icon name="movie" />
                <span>{{ item.name }}</span>
                <v-chip small :color="getStatusColor(item.status)">
                  {{ item.status }}
                </v-chip>
              </div>
              <v-progress-linear 
                v-if="item.status === 'processing'"
                :value="item.progress" 
              />
            </div>
          </div>
        </div>
      </div>

      <!-- Settings -->
      <div v-if="activePage === 'settings'" class="page-content">
        <h2>Visual Editor Settings</h2>
        
        <div class="settings-section">
          <h3>Processing Defaults</h3>
          <div class="settings-grid">
            <v-input
              v-model="settings.defaultClipLength"
              type="number"
              placeholder="Default Clip Length (seconds)"
            />
            <v-select
              v-model="settings.defaultPlatform"
              :items="platforms"
              placeholder="Default Platform"
            />
            <v-slider
              v-model="settings.minViralScore"
              :min="0"
              :max="100"
              :step="5"
              label="Minimum Viral Score"
            />
          </div>
        </div>
        
        <div class="settings-section">
          <h3>Export Settings</h3>
          <div class="settings-grid">
            <v-select
              v-model="settings.exportFormat"
              :items="exportFormats"
              placeholder="Export Format"
            />
            <v-select
              v-model="settings.exportQuality"
              :items="qualityOptions"
              placeholder="Export Quality"
            />
          </div>
        </div>
        
        <v-button @click="saveSettings" :loading="savingSettings">
          Save Settings
        </v-button>
      </div>
    </div>
  </private-view>
</template>

<script>
import { ref, computed, onMounted } from 'vue';
import { useStores, useApi } from '@directus/extensions-sdk';

export default {
  setup() {
    const { useNotificationsStore } = useStores();
    const notifications = useNotificationsStore();
    const api = useApi();

    // State
    const activePage = ref('projects');
    const projects = ref([]);
    const currentProject = ref(null);
    const currentVideo = ref(null);
    const videoSegments = ref([]);
    const filteredClips = ref([]);
    const processing = ref(false);
    const saving = ref(false);
    const batchQueue = ref([]);
    const batchDragging = ref(false);
    const videoDuration = ref(0);
    const playheadPosition = ref(0);
    const platformFilter = ref('all');
    const minViralScore = ref(70);
    const savingSettings = ref(false);

    // Pages
    const pages = [
      { id: 'projects', name: 'Projects', icon: 'folder' },
      { id: 'editor', name: 'Editor', icon: 'edit' },
      { id: 'batch', name: 'Batch Process', icon: 'queue' },
      { id: 'settings', name: 'Settings', icon: 'settings' }
    ];

    // Options
    const platforms = [
      { text: 'All Platforms', value: 'all' },
      { text: 'YouTube', value: 'youtube' },
      { text: 'TikTok', value: 'tiktok' },
      { text: 'Instagram', value: 'instagram' },
      { text: 'Twitter', value: 'twitter' }
    ];

    const exportFormats = [
      { text: 'MP4', value: 'mp4' },
      { text: 'MOV', value: 'mov' },
      { text: 'WebM', value: 'webm' }
    ];

    const qualityOptions = [
      { text: '4K', value: '2160p' },
      { text: '1080p', value: '1080p' },
      { text: '720p', value: '720p' }
    ];

    // Settings
    const settings = ref({
      defaultClipLength: 30,
      defaultPlatform: 'youtube',
      minViralScore: 70,
      exportFormat: 'mp4',
      exportQuality: '1080p'
    });

    // Computed
    const breadcrumb = computed(() => [
      {
        name: 'Visual Editor',
        to: '/visual-editor',
      },
    ]);

    const timelineMarkers = computed(() => {
      const markers = [];
      const step = Math.ceil(videoDuration.value / 10);
      for (let i = 0; i <= videoDuration.value; i += step) {
        markers.push(i);
      }
      return markers;
    });

    // Methods
    const loadProjects = async () => {
      try {
        const response = await api.get('/items/video_projects');
        projects.value = response.data.data;
      } catch (error) {
        notifications.add({
          title: 'Error loading projects',
          type: 'error'
        });
      }
    };

    const selectProject = async (project) => {
      currentProject.value = project;
      activePage.value = 'editor';
      await loadProjectData(project.id);
    };

    const loadProjectData = async (projectId) => {
      try {
        // Load video
        const videoResponse = await api.get(`/items/videos?filter[project_id][_eq]=${projectId}`);
        if (videoResponse.data.data.length > 0) {
          currentVideo.value = videoResponse.data.data[0];
          videoDuration.value = currentVideo.value.duration || 0;
        }

        // Load segments
        const segmentsResponse = await api.get(`/items/video_segments?filter[project_id][_eq]=${projectId}`);
        videoSegments.value = segmentsResponse.data.data;
        filteredClips.value = [...videoSegments.value];
      } catch (error) {
        notifications.add({
          title: 'Error loading project data',
          type: 'error'
        });
      }
    };

    const createNewProject = () => {
      // Navigate to create project form
      window.location.href = '/admin/content/video_projects/+';
    };

    const processVideo = async () => {
      processing.value = true;
      try {
        await api.post('/custom/video-processing-trigger', {
          project_id: currentProject.value.id,
          video_id: currentVideo.value.id
        });

        notifications.add({
          title: 'Processing started',
          text: 'Video is being processed. You will be notified when complete.',
          type: 'success'
        });

        // Start polling for updates
        pollProcessingStatus();
      } catch (error) {
        notifications.add({
          title: 'Processing failed',
          type: 'error'
        });
      } finally {
        processing.value = false;
      }
    };

    const pollProcessingStatus = () => {
      const interval = setInterval(async () => {
        try {
          const response = await api.get(`/items/videos/${currentVideo.value.id}`);
          const video = response.data.data;
          
          if (video.status === 'completed') {
            clearInterval(interval);
            await loadProjectData(currentProject.value.id);
            notifications.add({
              title: 'Processing complete',
              text: 'Video has been processed successfully',
              type: 'success'
            });
          } else if (video.status === 'failed') {
            clearInterval(interval);
            notifications.add({
              title: 'Processing failed',
              type: 'error'
            });
          }
        } catch (error) {
          clearInterval(interval);
        }
      }, 5000);
    };

    const exportClips = async () => {
      const selectedClips = videoSegments.value.filter(clip => clip.is_selected);
      
      if (selectedClips.length === 0) {
        notifications.add({
          title: 'No clips selected',
          text: 'Please select clips to export',
          type: 'warning'
        });
        return;
      }

      try {
        const response = await api.post('/custom/batch-export', {
          project_id: currentProject.value.id,
          clips: selectedClips.map(clip => clip.id)
        });

        notifications.add({
          title: 'Export started',
          text: `Exporting ${selectedClips.length} clips`,
          type: 'success'
        });
      } catch (error) {
        notifications.add({
          title: 'Export failed',
          type: 'error'
        });
      }
    };

    const toggleSegmentSelection = (segment) => {
      segment.is_selected = !segment.is_selected;
      updateClipSelection(segment);
    };

    const updateClipSelection = async (clip) => {
      try {
        await api.patch(`/items/video_segments/${clip.id}`, {
          is_selected: clip.is_selected
        });
      } catch (error) {
        notifications.add({
          title: 'Failed to update selection',
          type: 'error'
        });
      }
    };

    const playClip = (clip) => {
      const video = $refs.videoPlayer;
      if (video) {
        video.currentTime = clip.start_time;
        video.play();
        
        // Stop at end of clip
        const stopPlayback = setInterval(() => {
          if (video.currentTime >= clip.end_time) {
            video.pause();
            clearInterval(stopPlayback);
          }
        }, 100);
      }
    };

    const editClip = (clip) => {
      // Navigate to clip editor
      window.location.href = `/admin/content/video_segments/${clip.id}`;
    };

    const updateTimeline = (event) => {
      const video = event.target;
      playheadPosition.value = (video.currentTime / video.duration) * 100;
    };

    const filterClips = () => {
      filteredClips.value = videoSegments.value.filter(clip => {
        const platformMatch = platformFilter.value === 'all' || 
                            clip.platform_optimization === platformFilter.value;
        const scoreMatch = clip.viral_score >= minViralScore.value;
        return platformMatch && scoreMatch;
      });
    };

    const handleBatchDrop = async (event) => {
      event.preventDefault();
      batchDragging.value = false;
      
      const files = Array.from(event.dataTransfer.files);
      const videoFiles = files.filter(file => {
        const ext = file.name.toLowerCase().split('.').pop();
        return ['mp4', 'mov', 'avi', 'webm', 'mkv'].includes(ext);
      });

      for (const file of videoFiles) {
        const queueItem = {
          id: Date.now() + Math.random(),
          name: file.name,
          file: file,
          status: 'queued',
          progress: 0
        };
        
        batchQueue.value.push(queueItem);
        await uploadAndProcessFile(queueItem);
      }
    };

    const uploadAndProcessFile = async (queueItem) => {
      queueItem.status = 'uploading';
      
      const formData = new FormData();
      formData.append('file', queueItem.file);
      
      try {
        const response = await api.post('/files', formData, {
          onUploadProgress: (progressEvent) => {
            queueItem.progress = Math.round(
              (progressEvent.loaded * 100) / progressEvent.total
            );
          }
        });
        
        queueItem.status = 'processing';
        
        // Create project and trigger processing
        const projectResponse = await api.post('/items/video_projects', {
          title: queueItem.name,
          status: 'processing'
        });
        
        await api.post('/custom/video-processing-trigger', {
          project_id: projectResponse.data.data.id,
          video_id: response.data.data.id
        });
        
        queueItem.status = 'completed';
        
      } catch (error) {
        queueItem.status = 'failed';
        notifications.add({
          title: `Failed to process ${queueItem.name}`,
          type: 'error'
        });
      }
    };

    const saveSettings = async () => {
      savingSettings.value = true;
      try {
        await api.patch('/settings', {
          custom_css: `
            /* Visual Editor Custom Settings */
            :root {
              --visual-editor-default-clip-length: ${settings.value.defaultClipLength};
              --visual-editor-default-platform: ${settings.value.defaultPlatform};
              --visual-editor-min-viral-score: ${settings.value.minViralScore};
              --visual-editor-export-format: ${settings.value.exportFormat};
              --visual-editor-export-quality: ${settings.value.exportQuality};
            }
          `
        });
        
        notifications.add({
          title: 'Settings saved',
          type: 'success'
        });
      } catch (error) {
        notifications.add({
          title: 'Failed to save settings',
          type: 'error'
        });
      } finally {
        savingSettings.value = false;
      }
    };

    const saveChanges = async () => {
      saving.value = true;
      try {
        // Save any pending changes
        notifications.add({
          title: 'Changes saved',
          type: 'success'
        });
      } catch (error) {
        notifications.add({
          title: 'Failed to save changes',
          type: 'error'
        });
      } finally {
        saving.value = false;
      }
    };

    // Utility functions
    const formatDate = (date) => {
      return new Date(date).toLocaleDateString();
    };

    const formatTime = (seconds) => {
      const mins = Math.floor(seconds / 60);
      const secs = Math.floor(seconds % 60);
      return `${mins}:${secs.toString().padStart(2, '0')}`;
    };

    const formatDuration = (seconds) => {
      return formatTime(seconds);
    };

    const getViralScoreColor = (score) => {
      if (score >= 80) return 'success';
      if (score >= 60) return 'warning';
      return 'danger';
    };

    const getStatusColor = (status) => {
      const colors = {
        queued: 'grey',
        uploading: 'info',
        processing: 'warning',
        completed: 'success',
        failed: 'danger'
      };
      return colors[status] || 'grey';
    };

    // Lifecycle
    onMounted(() => {
      loadProjects();
    });

    return {
      // State
      activePage,
      projects,
      currentProject,
      currentVideo,
      videoSegments,
      filteredClips,
      processing,
      saving,
      batchQueue,
      batchDragging,
      videoDuration,
      playheadPosition,
      platformFilter,
      minViralScore,
      savingSettings,
      settings,
      
      // Data
      pages,
      platforms,
      exportFormats,
      qualityOptions,
      breadcrumb,
      timelineMarkers,
      
      // Methods
      selectProject,
      createNewProject,
      processVideo,
      exportClips,
      toggleSegmentSelection,
      updateClipSelection,
      playClip,
      editClip,
      updateTimeline,
      filterClips,
      handleBatchDrop,
      saveSettings,
      saveChanges,
      
      // Utils
      formatDate,
      formatTime,
      formatDuration,
      getViralScoreColor,
      getStatusColor
    };
  }
};
</script>

<style scoped>
.visual-editor-container {
  height: calc(100vh - var(--header-bar-height) - 2 * var(--content-padding));
  display: flex;
  flex-direction: column;
}

.page-content {
  flex: 1;
  padding: var(--content-padding);
  overflow-y: auto;
}

/* Projects Page */
.header-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.projects-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 24px;
}

.project-card {
  background: var(--background-normal);
  border: 2px solid var(--border-normal);
  border-radius: var(--border-radius);
  cursor: pointer;
  transition: all 0.2s;
  overflow: hidden;
}

.project-card:hover {
  border-color: var(--primary);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.project-thumbnail {
  height: 180px;
  background: var(--background-subdued);
  display: flex;
  align-items: center;
  justify-content: center;
}

.project-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.project-info {
  padding: 16px;
}

.project-info h3 {
  margin: 0 0 8px 0;
  font-size: 18px;
}

.project-info p {
  margin: 0 0 12px 0;
  color: var(--foreground-subdued);
  font-size: 14px;
}

.project-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: var(--foreground-subdued);
}

/* Editor Page */
.editor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.editor-actions {
  display: flex;
  gap: 12px;
}

.editor-workspace {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 24px;
  height: calc(100% - 80px);
}

.video-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.video-player {
  background: #000;
  border-radius: var(--border-radius);
  overflow: hidden;
  flex: 1;
}

.video-player video {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.timeline-container {
  position: relative;
  height: 120px;
  background: var(--background-subdued);
  border-radius: var(--border-radius);
  padding: 16px;
}

.timeline-ruler {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 30px;
  border-bottom: 1px solid var(--border-normal);
}

.time-marker {
  position: absolute;
  font-size: 10px;
  color: var(--foreground-subdued);
  transform: translateX(-50%);
}

.timeline-track {
  position: absolute;
  top: 40px;
  left: 16px;
  right: 16px;
  height: 60px;
  background: var(--background-normal);
  border-radius: 4px;
}

.segment {
  position: absolute;
  height: 100%;
  background: var(--primary-25);
  border: 2px solid var(--primary);
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
  overflow: hidden;
}

.segment:hover {
  background: var(--primary-50);
  z-index: 1;
}

.segment.selected {
  background: var(--primary);
  color: white;
}

.segment-info {
  padding: 4px 8px;
  font-size: 11px;
  display: flex;
  flex-direction: column;
}

.segment-name {
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.viral-score {
  opacity: 0.8;
}

.playhead {
  position: absolute;
  top: 30px;
  bottom: 0;
  width: 2px;
  background: var(--danger);
  pointer-events: none;
  z-index: 10;
}

/* Clips Panel */
.clips-panel {
  background: var(--background-normal);
  border-radius: var(--border-radius);
  padding: 24px;
  overflow-y: auto;
}

.clips-panel h3 {
  margin: 0 0 16px 0;
}

.clips-filters {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 24px;
}

.clips-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.clip-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  background: var(--background-page);
  border: 1px solid var(--border-normal);
  border-radius: var(--border-radius);
  transition: all 0.2s;
}

.clip-item:hover {
  border-color: var(--primary);
}

.clip-item.selected {
  border-color: var(--primary);
  background: var(--primary-10);
}

.clip-thumbnail {
  position: relative;
  width: 120px;
  height: 67px;
  background: var(--background-subdued);
  border-radius: 4px;
  overflow: hidden;
  flex-shrink: 0;
}

.clip-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.clip-duration {
  position: absolute;
  bottom: 4px;
  right: 4px;
  background: rgba(0, 0, 0, 0.8);
  color: white;
  padding: 2px 6px;
  border-radius: 2px;
  font-size: 11px;
}

.clip-details {
  flex: 1;
}

.clip-details h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
}

.clip-meta {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.clip-metrics {
  font-size: 12px;
  color: var(--foreground-subdued);
  margin: 0;
}

.clip-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Batch Processing */
.batch-upload {
  margin-bottom: 32px;
}

.batch-dropzone {
  height: 300px;
  border: 3px dashed var(--border-normal);
  border-radius: var(--border-radius);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  transition: all 0.2s;
  cursor: pointer;
}

.batch-dropzone.dragging {
  border-color: var(--primary);
  background: var(--primary-10);
}

.batch-dropzone h3 {
  margin: 16px 0 8px 0;
}

.batch-dropzone p {
  color: var(--foreground-subdued);
}

.batch-queue {
  background: var(--background-normal);
  border-radius: var(--border-radius);
  padding: 24px;
}

.queue-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 16px;
}

.queue-item {
  padding: 16px;
  background: var(--background-page);
  border-radius: var(--border-radius);
  border: 1px solid var(--border-normal);
}

.queue-info {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

/* Settings */
.settings-section {
  background: var(--background-normal);
  border-radius: var(--border-radius);
  padding: 24px;
  margin-bottom: 24px;
}

.settings-section h3 {
  margin: 0 0 16px 0;
}

.settings-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 16px;
}

/* Responsive */
@media (max-width: 1200px) {
  .editor-workspace {
    grid-template-columns: 1fr;
  }
  
  .clips-panel {
    height: 400px;
  }
}
</style>
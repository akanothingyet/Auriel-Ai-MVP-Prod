<template>
    <private-view title="Video Workflow">
        <template #headline><v-icon name="video_library" left />Video Processing Workflow</template>
        <template #title-outer:prepend>
            <v-button class="header-icon" rounded icon secondary disabled>
                <v-icon name="video_library" />
            </v-button>
        </template>

        <template #actions>
            <v-button icon="upload_file" @click="showUploadDialog = true">
                Upload New Video
            </v-button>
            <v-button icon="refresh" @click="refreshData" :loading="loading">
                Refresh
            </v-button>
            <v-button icon="help" @click="showSopGuide = true">
                SOP Guide
            </v-button>
        </template>

    <div class="video-workflow-dashboard">
        <div class="dashboard-subtitle">
            Complete SOP for video upload, AI processing, and clip generation
        </div>

        <!-- Video List -->
        <div class="videos-section">
            <div class="section-header">
                <h2>Recent Videos</h2>
                <v-select 
                    v-model="statusFilter" 
                    :items="statusOptions"
                    placeholder="Filter by status"
                    class="status-filter"
                />
            </div>

            <div v-if="loading" class="loading-state">
                <v-progress-circular indeterminate />
                <p>Loading videos...</p>
            </div>

            <div v-else-if="filteredVideos.length === 0" class="empty-state">
                <v-icon name="video_library" large />
                <h3>No videos found</h3>
                <p>Upload your first video to get started with AI processing</p>
                <v-button @click="showUploadDialog = true">Upload Video</v-button>
            </div>

            <div v-else class="videos-grid">
                <div 
                    v-for="video in filteredVideos" 
                    :key="video.video_id"
                    class="video-card"
                    :class="{ 'processing': video.job_status === 'processing' }"
                >
                    <!-- Video Info -->
                    <div class="video-info">
                        <h3 class="video-title">{{ video.title || 'Untitled Video' }}</h3>
                        <p class="video-filename">{{ video.original_filename }}</p>
                        <p class="video-size">{{ video.file_size_mb }}MB</p>
                    </div>

                    <!-- Status Badge -->
                    <div class="status-section">
                        <v-badge 
                            :text="getStatusText(video)" 
                            :color="getStatusColor(video)"
                        />
                        <div v-if="video.job_status === 'processing'" class="progress-info">
                            <v-progress-linear 
                                :value="video.progress_percentage || 0" 
                                height="4"
                                rounded
                            />
                            <p class="current-step">{{ video.current_step }}</p>
                        </div>
                    </div>

                    <!-- Results -->
                    <div v-if="video.processing_complete" class="results-section">
                        <div class="metrics">
                            <div class="metric">
                                <span class="metric-label">Clips Generated:</span>
                                <span class="metric-value">{{ video.clips_available || 0 }}</span>
                            </div>
                            <div class="metric" v-if="video.highest_clip_viral_score">
                                <span class="metric-label">Best Viral Score:</span>
                                <span class="metric-value viral-score">
                                    {{ (video.highest_clip_viral_score * 100).toFixed(1) }}%
                                </span>
                            </div>
                        </div>
                        <v-button 
                            v-if="video.clips_available > 0"
                            @click="viewClips(video.video_id)"
                            icon="play_circle"
                            small
                        >
                            View Clips
                        </v-button>
                    </div>

                    <!-- Actions -->
                    <div class="video-actions">
                        <v-button 
                            v-if="!video.processing_complete && video.job_status !== 'processing'"
                            @click="triggerProcessing(video.video_id)"
                            icon="smart_toy"
                            small
                            :loading="processingVideo === video.video_id"
                        >
                            Start AI Processing
                        </v-button>
                        <v-button 
                            @click="viewDetails(video.video_id)"
                            icon="info"
                            small
                            secondary
                        >
                            Details
                        </v-button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Upload Dialog -->
        <v-dialog v-model="showUploadDialog" persistent>
            <v-card>
                <v-card-title>Upload New Video</v-card-title>
                <v-card-text>
                    <v-form v-model="uploadFormValid">
                        <v-input 
                            v-model="uploadForm.title"
                            label="Video Title"
                            required
                            :rules="[required]"
                        />
                        <v-file-input 
                            v-model="uploadForm.file"
                            label="Video File"
                            accept="video/*"
                            required
                            :rules="[required, fileSize]"
                        />
                        <v-textarea 
                            v-model="uploadForm.description"
                            label="Description (optional)"
                        />
                    </v-form>
                </v-card-text>
                <v-card-actions>
                    <v-button @click="showUploadDialog = false" secondary>
                        Cancel
                    </v-button>
                    <v-button 
                        @click="uploadVideo" 
                        :disabled="!uploadFormValid"
                        :loading="uploading"
                    >
                        Upload & Process
                    </v-button>
                </v-card-actions>
            </v-card>
        </v-dialog>

        <!-- Clips Viewer Dialog -->
        <v-dialog v-model="showClipsDialog" max-width="1200px">
            <clips-viewer 
                v-if="selectedVideoId"
                :video-id="selectedVideoId"
                @close="showClipsDialog = false"
            />
        </v-dialog>

        <!-- SOP Guide Dialog -->
        <v-dialog v-model="showSopGuide" max-width="800px">
            <v-card>
                <v-card-title>Video Processing SOP Guide</v-card-title>
                <v-card-text class="sop-content">
                    <div class="sop-step">
                        <h3>Step 1: Upload Video</h3>
                        <p>Click "Upload New Video" and select your video file. Provide a descriptive title.</p>
                    </div>
                    <div class="sop-step">
                        <h3>Step 2: Automatic Processing</h3>
                        <p>Our 52 AI systems will analyze your video for viral potential and generate optimized clips.</p>
                    </div>
                    <div class="sop-step">
                        <h3>Step 3: Review Clips</h3>
                        <p>Once processing is complete, review the generated clips with viral scores and platform recommendations.</p>
                    </div>
                    <div class="sop-step">
                        <h3>Step 4: Export & Share</h3>
                        <p>Export your favorite clips for posting on TikTok, YouTube Shorts, Instagram Reels, and more.</p>
                    </div>
                </v-card-text>
                <v-card-actions>
                    <v-button @click="showSopGuide = false">Close</v-button>
                </v-card-actions>
            </v-card>
        </v-dialog>
    </div>
    </private-view>
</template>

<script>
import ClipsViewer from './components/ClipsViewer.vue';

export default {
    name: 'VideoWorkflowDashboard',
    components: {
        ClipsViewer
    },
    data() {
        return {
            loading: false,
            videos: [],
            processingVideo: null,
            
            // Dialogs
            showUploadDialog: false,
            showClipsDialog: false,
            showSopGuide: false,
            selectedVideoId: null,
            
            // Upload form
            uploadFormValid: false,
            uploading: false,
            uploadForm: {
                title: '',
                file: null,
                description: ''
            },
            
            // Filters
            statusFilter: null,
            statusOptions: [
                { text: 'All Videos', value: null },
                { text: 'Uploaded', value: 'uploaded' },
                { text: 'Processing', value: 'processing' },
                { text: 'Complete', value: 'complete' },
                { text: 'Failed', value: 'failed' }
            ]
        };
    },
    computed: {
        filteredVideos() {
            if (!this.statusFilter) return this.videos;
            
            return this.videos.filter(video => {
                switch (this.statusFilter) {
                    case 'uploaded':
                        return !video.processing_triggered_at;
                    case 'processing':
                        return video.job_status === 'processing';
                    case 'complete':
                        return video.processing_complete;
                    case 'failed':
                        return video.job_status === 'failed' || video.processing_status === 'failed';
                    default:
                        return true;
                }
            });
        }
    },
    mounted() {
        this.loadVideos();
        
        // Auto-refresh every 30 seconds for processing videos
        this.autoRefreshInterval = setInterval(() => {
            const hasProcessingVideos = this.videos.some(v => v.job_status === 'processing');
            if (hasProcessingVideos) {
                this.loadVideos();
            }
        }, 30000);
    },
    beforeDestroy() {
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
        }
    },
    methods: {
        async loadVideos() {
            this.loading = true;
            try {
                const response = await this.$api.get('/video-workflow-status');
                this.videos = response.data || [];
            } catch (error) {
                this.$notify({
                    type: 'error',
                    title: 'Error loading videos',
                    text: error.message
                });
            } finally {
                this.loading = false;
            }
        },
        
        async refreshData() {
            await this.loadVideos();
            this.$notify({
                type: 'success',
                title: 'Data refreshed'
            });
        },
        
        async uploadVideo() {
            if (!this.uploadFormValid) return;
            
            this.uploading = true;
            try {
                // First upload the file
                const formData = new FormData();
                formData.append('file', this.uploadForm.file);
                formData.append('title', this.uploadForm.title);
                
                const uploadResponse = await this.$api.post('/files', formData, {
                    headers: { 'Content-Type': 'multipart/form-data' }
                });
                
                const fileId = uploadResponse.data.id;
                
                // Create video record
                const videoData = {
                    title: this.uploadForm.title,
                    description: this.uploadForm.description,
                    original_filename: this.uploadForm.file.name,
                    storage_path: `/uploads/${this.uploadForm.file.name}`,
                    file_size_mb: (this.uploadForm.file.size / (1024 * 1024)).toFixed(2),
                    upload_status: 'uploaded',
                    status: 'uploaded'
                };
                
                const videoResponse = await this.$api.post('/items/videos', videoData);
                const videoId = videoResponse.data.id;
                
                // Trigger processing automatically
                await this.triggerProcessing(videoId);
                
                // Close dialog and refresh
                this.showUploadDialog = false;
                this.uploadForm = { title: '', file: null, description: '' };
                await this.loadVideos();
                
                this.$notify({
                    type: 'success',
                    title: 'Video uploaded successfully',
                    text: 'AI processing has been started automatically'
                });
                
            } catch (error) {
                this.$notify({
                    type: 'error',
                    title: 'Upload failed',
                    text: error.message
                });
            } finally {
                this.uploading = false;
            }
        },
        
        async triggerProcessing(videoId) {
            this.processingVideo = videoId;
            try {
                await this.$api.post('/video-processing-trigger/trigger-processing', {
                    video_id: videoId,
                    processing_config: {
                        platforms: ['youtube', 'tiktok', 'instagram'],
                        enable_progress_tracking: true
                    }
                });
                
                this.$notify({
                    type: 'success',
                    title: 'Processing started',
                    text: 'AI systems are now analyzing your video'
                });
                
                await this.loadVideos();
                
            } catch (error) {
                this.$notify({
                    type: 'error',
                    title: 'Failed to start processing',
                    text: error.message
                });
            } finally {
                this.processingVideo = null;
            }
        },
        
        viewClips(videoId) {
            this.selectedVideoId = videoId;
            this.showClipsDialog = true;
        },
        
        viewDetails(videoId) {
            this.$router.push(`/content/videos/${videoId}`);
        },
        
        getStatusText(video) {
            if (video.job_status === 'processing') return 'Processing';
            if (video.processing_complete) return 'Complete';
            if (video.job_status === 'failed') return 'Failed';
            if (video.processing_triggered_at) return 'Queued';
            return 'Uploaded';
        },
        
        getStatusColor(video) {
            if (video.job_status === 'processing') return 'blue';
            if (video.processing_complete) return 'green';
            if (video.job_status === 'failed') return 'red';
            if (video.processing_triggered_at) return 'orange';
            return 'gray';
        },
        
        // Form validation rules
        required(value) {
            return !!value || 'This field is required';
        },
        
        fileSize(file) {
            if (!file) return true;
            const maxSize = 5 * 1024 * 1024 * 1024; // 5GB in bytes
            return file.size <= maxSize || 'File size must be less than 5GB';
        }
    }
};
</script>

<style scoped>
.video-workflow-dashboard {
    padding: 20px;
    max-width: 1400px;
    margin: 0 auto;
}

.dashboard-header {
    margin-bottom: 30px;
    text-align: center;
}

.dashboard-title {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    font-size: 28px;
    font-weight: bold;
    margin-bottom: 10px;
}

.dashboard-subtitle {
    color: var(--foreground-subdued);
    font-size: 16px;
}

.quick-actions {
    display: flex;
    gap: 12px;
    margin-bottom: 30px;
    justify-content: center;
}

.videos-section {
    margin-top: 20px;
}

.section-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
}

.status-filter {
    min-width: 200px;
}

.loading-state, .empty-state {
    text-align: center;
    padding: 60px 20px;
}

.empty-state h3 {
    margin: 20px 0 10px 0;
}

.videos-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
    gap: 20px;
}

.video-card {
    background: var(--background-normal);
    border: 1px solid var(--border-normal);
    border-radius: 8px;
    padding: 20px;
    transition: all 0.2s ease;
}

.video-card:hover {
    border-color: var(--primary);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.video-card.processing {
    border-color: var(--blue);
    background: rgba(var(--blue-rgb), 0.05);
}

.video-info {
    margin-bottom: 15px;
}

.video-title {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 8px;
}

.video-filename {
    color: var(--foreground-subdued);
    font-size: 14px;
    margin-bottom: 4px;
}

.video-size {
    color: var(--foreground-subdued);
    font-size: 12px;
}

.status-section {
    margin-bottom: 15px;
}

.progress-info {
    margin-top: 10px;
}

.current-step {
    font-size: 12px;
    color: var(--foreground-subdued);
    margin-top: 4px;
}

.results-section {
    margin-bottom: 15px;
}

.metrics {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-bottom: 12px;
}

.metric {
    display: flex;
    justify-content: space-between;
    font-size: 14px;
}

.metric-label {
    color: var(--foreground-subdued);
}

.metric-value {
    font-weight: 600;
}

.viral-score {
    color: var(--success);
}

.video-actions {
    display: flex;
    gap: 8px;
}

.sop-content {
    max-height: 400px;
    overflow-y: auto;
}

.sop-step {
    margin-bottom: 20px;
    padding-bottom: 15px;
    border-bottom: 1px solid var(--border-subdued);
}

.sop-step:last-child {
    border-bottom: none;
}

.sop-step h3 {
    color: var(--primary);
    margin-bottom: 8px;
}
</style>
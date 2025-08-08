<template>
    <div class="clip-viewer-interface">
        <div v-if="!videoData" class="no-video">
            <v-icon name="movie" size="large" />
            <p>No video data available</p>
        </div>
        
        <div v-else class="clip-preview-container">
            <!-- Video Player -->
            <div class="video-player-section">
                <video 
                    ref="videoPlayer"
                    :src="videoSource"
                    controls
                    preload="metadata"
                    class="clip-video-player"
                    @loadeddata="onVideoLoaded"
                    @timeupdate="onTimeUpdate"
                >
                    Your browser does not support the video tag.
                </video>
                
                <!-- Timeline Controls -->
                <div class="timeline-controls">
                    <div class="timeline-wrapper">
                        <div class="timeline" ref="timeline" @click="seekToPosition">
                            <div class="timeline-track"></div>
                            <div 
                                class="timeline-clip-region" 
                                :style="clipRegionStyle"
                            ></div>
                            <div 
                                class="timeline-playhead" 
                                :style="playheadStyle"
                            ></div>
                        </div>
                    </div>
                    
                    <div class="time-display">
                        <span class="current-time">{{ formatTime(currentTime) }}</span>
                        <span class="separator">/</span>
                        <span class="duration">{{ formatTime(videoDuration) }}</span>
                    </div>
                </div>
                
                <!-- Clip Information -->
                <div class="clip-info">
                    <div class="clip-details">
                        <h3>{{ clipData.title || 'Untitled Clip' }}</h3>
                        <p class="clip-description">{{ clipData.description }}</p>
                        
                        <div class="clip-metrics">
                            <div class="metric">
                                <span class="label">Platform:</span>
                                <v-chip :color="getPlatformColor(clipData.platform)" small>
                                    {{ clipData.platform?.toUpperCase() }}
                                </v-chip>
                            </div>
                            
                            <div class="metric">
                                <span class="label">Viral Score:</span>
                                <div class="viral-score">
                                    <span class="score-value" :class="getScoreClass(clipData.viral_score)">
                                        {{ (clipData.viral_score * 100).toFixed(1) }}%
                                    </span>
                                    <v-progress-linear 
                                        :value="clipData.viral_score * 100"
                                        :color="getScoreColor(clipData.viral_score)"
                                        height="4"
                                        rounded
                                    />
                                </div>
                            </div>
                            
                            <div class="metric">
                                <span class="label">Duration:</span>
                                <span class="value">{{ formatTime(clipData.duration_seconds) }}</span>
                            </div>
                            
                            <div class="metric">
                                <span class="label">Timestamps:</span>
                                <span class="value">
                                    {{ formatTime(clipData.start_time) }} - {{ formatTime(clipData.end_time) }}
                                </span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Export Controls -->
            <div class="export-section">
                <h4>Export Options</h4>
                
                <div class="export-controls">
                    <div class="export-options">
                        <v-select 
                            v-model="exportFormat"
                            :items="formatOptions"
                            label="Export Format"
                            class="format-select"
                        />
                        
                        <v-select 
                            v-model="exportQuality"
                            :items="qualityOptions"
                            label="Quality"
                            class="quality-select"
                        />
                    </div>
                    
                    <div class="export-actions">
                        <v-button 
                            @click="previewClip"
                            icon="play_arrow"
                            class="preview-btn"
                        >
                            Preview Clip
                        </v-button>
                        
                        <v-button 
                            @click="exportClip"
                            icon="download"
                            :loading="exporting"
                            class="export-btn"
                        >
                            Export Clip
                        </v-button>
                        
                        <v-button 
                            @click="shareClip"
                            icon="share"
                            class="share-btn"
                        >
                            Share
                        </v-button>
                    </div>
                </div>
                
                <!-- Export Status -->
                <div v-if="exportStatus" class="export-status">
                    <v-alert :type="exportStatus.type">
                        {{ exportStatus.message }}
                    </v-alert>
                </div>
            </div>
        </div>
    </div>
</template>

<script>
export default {
    name: 'ClipViewer',
    props: {
        value: {
            type: Object,
            default: () => ({})
        },
        collection: String,
        field: String,
        primaryKey: String
    },
    data() {
        return {
            currentTime: 0,
            videoDuration: 0,
            isLoaded: false,
            exporting: false,
            exportFormat: 'mp4',
            exportQuality: 'high',
            exportStatus: null,
            
            formatOptions: [
                { text: 'MP4', value: 'mp4' },
                { text: 'WebM', value: 'webm' },
                { text: 'MOV', value: 'mov' }
            ],
            
            qualityOptions: [
                { text: 'High (1080p)', value: 'high' },
                { text: 'Medium (720p)', value: 'medium' },
                { text: 'Low (480p)', value: 'low' }
            ]
        };
    },
    computed: {
        videoData() {
            // Get video data from the clips collection context
            return this.value?.video_data || null;
        },
        
        clipData() {
            // Get clip data from current record
            return this.value || {};
        },
        
        videoSource() {
            // Use the original video file for playback
            if (this.videoData?.storage_path) {
                return `/assets/${this.videoData.id}`;
            }
            // Fallback to a demo video or placeholder
            return '/assets/demo-video.mp4';
        },
        
        clipRegionStyle() {
            if (!this.videoDuration || !this.clipData.start_time) return {};
            
            const startPercent = (this.clipData.start_time / this.videoDuration) * 100;
            const endPercent = (this.clipData.end_time / this.videoDuration) * 100;
            const width = endPercent - startPercent;
            
            return {
                left: `${startPercent}%`,
                width: `${width}%`
            };
        },
        
        playheadStyle() {
            if (!this.videoDuration) return {};
            
            const percent = (this.currentTime / this.videoDuration) * 100;
            return {
                left: `${percent}%`
            };
        }
    },
    methods: {
        onVideoLoaded() {
            const video = this.$refs.videoPlayer;
            this.videoDuration = video.duration;
            this.isLoaded = true;
        },
        
        onTimeUpdate() {
            const video = this.$refs.videoPlayer;
            this.currentTime = video.currentTime;
        },
        
        seekToPosition(event) {
            const timeline = this.$refs.timeline;
            const rect = timeline.getBoundingClientRect();
            const percent = (event.clientX - rect.left) / rect.width;
            const time = percent * this.videoDuration;
            
            this.$refs.videoPlayer.currentTime = time;
        },
        
        previewClip() {
            const video = this.$refs.videoPlayer;
            video.currentTime = this.clipData.start_time;
            video.play();
            
            // Stop at end time
            const checkTime = () => {
                if (video.currentTime >= this.clipData.end_time) {
                    video.pause();
                } else {
                    requestAnimationFrame(checkTime);
                }
            };
            checkTime();
        },
        
        async exportClip() {
            this.exporting = true;
            this.exportStatus = null;
            
            try {
                // Call the export API
                const response = await this.$api.post('/clip-export/export', {
                    clip_id: this.primaryKey,
                    format: this.exportFormat,
                    quality: this.exportQuality,
                    start_time: this.clipData.start_time,
                    end_time: this.clipData.end_time
                });
                
                if (response.data.success) {
                    // Download the exported file
                    const downloadUrl = response.data.download_url;
                    this.downloadFile(downloadUrl, `${this.clipData.title}.${this.exportFormat}`);
                    
                    this.exportStatus = {
                        type: 'success',
                        message: 'Clip exported successfully!'
                    };
                } else {
                    throw new Error(response.data.message || 'Export failed');
                }
                
            } catch (error) {
                this.exportStatus = {
                    type: 'error',
                    message: `Export failed: ${error.message}`
                };
            } finally {
                this.exporting = false;
            }
        },
        
        shareClip() {
            const shareData = {
                title: this.clipData.title || 'Video Clip',
                text: `Check out this ${this.clipData.platform} clip with ${(this.clipData.viral_score * 100).toFixed(1)}% viral score!`,
                url: window.location.href
            };
            
            if (navigator.share) {
                navigator.share(shareData);
            } else {
                // Fallback to clipboard
                const text = `${shareData.title}\\n${shareData.text}\\n${shareData.url}`;
                navigator.clipboard.writeText(text).then(() => {
                    this.exportStatus = {
                        type: 'success',
                        message: 'Share link copied to clipboard!'
                    };
                });
            }
        },
        
        downloadFile(url, filename) {
            const link = document.createElement('a');
            link.href = url;
            link.download = filename;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        },
        
        formatTime(seconds) {
            if (!seconds) return '0:00';
            const mins = Math.floor(seconds / 60);
            const secs = Math.floor(seconds % 60);
            return `${mins}:${secs.toString().padStart(2, '0')}`;
        },
        
        getPlatformColor(platform) {
            const colors = {
                tiktok: 'black',
                youtube: 'red',
                instagram: 'purple',
                twitter: 'blue'
            };
            return colors[platform] || 'gray';
        },
        
        getScoreClass(score) {
            if (score >= 0.8) return 'score-excellent';
            if (score >= 0.6) return 'score-good';
            if (score >= 0.4) return 'score-fair';
            return 'score-poor';
        },
        
        getScoreColor(score) {
            if (score >= 0.8) return 'success';
            if (score >= 0.6) return 'warning';
            return 'danger';
        }
    }
};
</script>

<style scoped>
.clip-viewer-interface {
    width: 100%;
    max-width: 1200px;
}

.no-video {
    text-align: center;
    padding: 60px 20px;
    color: var(--foreground-subdued);
}

.clip-preview-container {
    display: grid;
    grid-template-columns: 2fr 1fr;
    gap: 30px;
    margin-top: 20px;
}

.video-player-section {
    background: var(--background-normal);
    border-radius: 8px;
    padding: 20px;
    border: 1px solid var(--border-normal);
}

.clip-video-player {
    width: 100%;
    max-height: 400px;
    border-radius: 6px;
    background: #000;
}

.timeline-controls {
    margin-top: 15px;
}

.timeline-wrapper {
    margin-bottom: 10px;
}

.timeline {
    position: relative;
    height: 8px;
    background: var(--background-subdued);
    border-radius: 4px;
    cursor: pointer;
}

.timeline-track {
    width: 100%;
    height: 100%;
    background: var(--background-subdued);
    border-radius: 4px;
}

.timeline-clip-region {
    position: absolute;
    top: 0;
    height: 100%;
    background: var(--primary);
    border-radius: 4px;
    opacity: 0.7;
}

.timeline-playhead {
    position: absolute;
    top: -2px;
    width: 12px;
    height: 12px;
    background: var(--primary);
    border-radius: 50%;
    transform: translateX(-50%);
    cursor: pointer;
}

.time-display {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 14px;
    color: var(--foreground-subdued);
}

.clip-info {
    margin-top: 20px;
}

.clip-details h3 {
    margin-bottom: 8px;
}

.clip-description {
    color: var(--foreground-subdued);
    margin-bottom: 20px;
}

.clip-metrics {
    display: grid;
    gap: 15px;
}

.metric {
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.metric .label {
    font-weight: 600;
    color: var(--foreground-subdued);
}

.viral-score {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 4px;
    min-width: 100px;
}

.score-value {
    font-weight: bold;
    font-size: 16px;
}

.score-excellent { color: var(--success); }
.score-good { color: var(--warning); }
.score-fair { color: var(--primary); }
.score-poor { color: var(--danger); }

.export-section {
    background: var(--background-normal);
    border-radius: 8px;
    padding: 20px;
    border: 1px solid var(--border-normal);
}

.export-section h4 {
    margin-bottom: 20px;
    color: var(--foreground-normal);
}

.export-options {
    display: grid;
    gap: 15px;
    margin-bottom: 20px;
}

.export-actions {
    display: grid;
    gap: 10px;
}

.export-status {
    margin-top: 15px;
}

@media (max-width: 768px) {
    .clip-preview-container {
        grid-template-columns: 1fr;
    }
}
</style>
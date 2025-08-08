<template>
    <div class="clip-preview-display" v-if="clipData">
        <!-- Video Preview -->
        <div class="video-container" :style="containerStyle">
            <video 
                ref="videoPlayer"
                :src="videoSource"
                :controls="options.show_controls"
                :autoplay="options.autoplay"
                :muted="options.autoplay"
                preload="metadata"
                class="clip-video"
                @loadeddata="onVideoLoaded"
                @timeupdate="onTimeUpdate"
                @click="togglePlayPause"
            >
                <source :src="videoSource" type="video/mp4">
                Your browser does not support video playback.
            </video>
            
            <!-- Clip Overlay Info -->
            <div class="clip-overlay" v-if="!options.show_controls">
                <div class="clip-info-overlay">
                    <div class="platform-badge" :class="`platform-${clipData.platform}`">
                        {{ clipData.platform?.toUpperCase() }}
                    </div>
                    <div class="viral-score-badge" :class="getScoreClass(clipData.viral_score)">
                        {{ (clipData.viral_score * 100).toFixed(0) }}%
                    </div>
                </div>
                <div class="play-button" v-if="!isPlaying" @click="playClip">
                    <v-icon name="play_arrow" size="large" />
                </div>
            </div>
        </div>
        
        <!-- Timeline (if enabled) -->
        <div v-if="options.show_timeline && videoDuration > 0" class="timeline-container">
            <div class="timeline" ref="timeline" @click="seekToPosition">
                <div class="timeline-track"></div>
                <div 
                    class="timeline-clip-region" 
                    :style="clipRegionStyle"
                    :title="`Clip: ${formatTime(clipData.start_time)} - ${formatTime(clipData.end_time)}`"
                ></div>
                <div 
                    class="timeline-playhead" 
                    :style="playheadStyle"
                ></div>
            </div>
            <div class="timeline-info">
                <span class="time-current">{{ formatTime(currentTime) }}</span>
                <span class="time-separator">/</span>
                <span class="time-duration">{{ formatTime(videoDuration) }}</span>
                <span class="clip-duration">({{ formatTime(clipData.duration_seconds) }} clip)</span>
            </div>
        </div>
        
        <!-- Quick Actions -->
        <div class="quick-actions">
            <v-button 
                @click="previewClip" 
                size="small" 
                icon="visibility"
                :disabled="!videoLoaded"
            >
                Preview
            </v-button>
            <v-button 
                @click="exportClip" 
                size="small" 
                icon="download"
            >
                Export
            </v-button>
        </div>
    </div>
    
    <!-- No Data State -->
    <div v-else class="no-clip-data">
        <v-icon name="movie_off" />
        <span>No clip data</span>
    </div>
</template>

<script>
export default {
    name: 'ClipPreviewDisplay',
    props: {
        value: {
            type: [Object, String],
            default: null
        },
        options: {
            type: Object,
            default: () => ({
                width: 320,
                height: 180,
                show_controls: true,
                show_timeline: true,
                autoplay: false
            })
        },
        collection: String,
        field: String
    },
    data() {
        return {
            currentTime: 0,
            videoDuration: 0,
            videoLoaded: false,
            isPlaying: false
        };
    },
    computed: {
        clipData() {
            // Handle both direct clip objects and references
            if (typeof this.value === 'string') {
                // If it's a UUID reference, we'd need to fetch the clip data
                return null;
            }
            return this.value || null;
        },
        
        videoSource() {
            if (!this.clipData?.video_id) return null;
            
            // Use the original video file for playback
            return `/assets/${this.clipData.video_id}`;
        },
        
        containerStyle() {
            return {
                width: `${this.options.width}px`,
                height: `${this.options.height}px`,
                maxWidth: '100%'
            };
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
                left: `${Math.min(percent, 100)}%`
            };
        }
    },
    methods: {
        onVideoLoaded() {
            const video = this.$refs.videoPlayer;
            if (video) {
                this.videoDuration = video.duration;
                this.videoLoaded = true;
                
                // Set initial position to clip start
                if (this.clipData?.start_time) {
                    video.currentTime = this.clipData.start_time;
                }
            }
        },
        
        onTimeUpdate() {
            const video = this.$refs.videoPlayer;
            if (video) {
                this.currentTime = video.currentTime;
                this.isPlaying = !video.paused;
                
                // Auto-pause at clip end if showing specific clip
                if (this.clipData?.end_time && this.currentTime >= this.clipData.end_time) {
                    video.pause();
                    this.isPlaying = false;
                }
            }
        },
        
        togglePlayPause() {
            const video = this.$refs.videoPlayer;
            if (video) {
                if (video.paused) {
                    this.playClip();
                } else {
                    video.pause();
                }
            }
        },
        
        playClip() {
            const video = this.$refs.videoPlayer;
            if (video && this.clipData) {
                // Start from clip beginning
                video.currentTime = this.clipData.start_time || 0;
                video.play();
                this.isPlaying = true;
            }
        },
        
        previewClip() {
            this.playClip();
        },
        
        seekToPosition(event) {
            if (!this.options.show_timeline) return;
            
            const timeline = this.$refs.timeline;
            const rect = timeline.getBoundingClientRect();
            const percent = (event.clientX - rect.left) / rect.width;
            const time = percent * this.videoDuration;
            
            const video = this.$refs.videoPlayer;
            if (video) {
                video.currentTime = Math.max(0, Math.min(time, this.videoDuration));
            }
        },
        
        exportClip() {
            // Emit event or call export API
            this.$emit('export-clip', this.clipData);
            
            // For now, show a simple notification
            this.$notify({
                title: 'Export Requested',
                text: `Clip "${this.clipData.title}" export requested`,
                type: 'info'
            });
        },
        
        formatTime(seconds) {
            if (!seconds && seconds !== 0) return '0:00';
            const mins = Math.floor(seconds / 60);
            const secs = Math.floor(seconds % 60);
            return `${mins}:${secs.toString().padStart(2, '0')}`;
        },
        
        getScoreClass(score) {
            if (score >= 0.8) return 'score-excellent';
            if (score >= 0.6) return 'score-good';
            if (score >= 0.4) return 'score-fair';
            return 'score-poor';
        }
    }
};
</script>

<style scoped>
.clip-preview-display {
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.video-container {
    position: relative;
    border-radius: 6px;
    overflow: hidden;
    background: #000;
}

.clip-video {
    width: 100%;
    height: 100%;
    object-fit: cover;
    cursor: pointer;
}

.clip-overlay {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 8px;
    background: linear-gradient(transparent 60%, rgba(0,0,0,0.3));
    pointer-events: none;
}

.clip-info-overlay {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    pointer-events: auto;
}

.platform-badge {
    padding: 2px 6px;
    border-radius: 3px;
    font-size: 10px;
    font-weight: bold;
    color: white;
    text-shadow: 0 1px 2px rgba(0,0,0,0.5);
}

.platform-tiktok { background: rgba(0,0,0,0.8); }
.platform-youtube { background: rgba(255,0,0,0.8); }
.platform-instagram { background: rgba(131,58,180,0.8); }
.platform-twitter { background: rgba(29,161,242,0.8); }

.viral-score-badge {
    padding: 2px 6px;
    border-radius: 3px;
    font-size: 10px;
    font-weight: bold;
    color: white;
    text-shadow: 0 1px 2px rgba(0,0,0,0.5);
}

.score-excellent { background: rgba(34,197,94,0.8); }
.score-good { background: rgba(251,191,36,0.8); }
.score-fair { background: rgba(59,130,246,0.8); }
.score-poor { background: rgba(239,68,68,0.8); }

.play-button {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 40px;
    height: 40px;
    border-radius: 50%;
    background: rgba(255,255,255,0.9);
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    pointer-events: auto;
    transition: all 0.2s ease;
}

.play-button:hover {
    background: white;
    transform: translate(-50%, -50%) scale(1.1);
}

.timeline-container {
    display: flex;
    flex-direction: column;
    gap: 4px;
}

.timeline {
    position: relative;
    height: 4px;
    background: var(--background-subdued);
    border-radius: 2px;
    cursor: pointer;
}

.timeline-track {
    width: 100%;
    height: 100%;
    background: var(--background-subdued);
    border-radius: 2px;
}

.timeline-clip-region {
    position: absolute;
    top: 0;
    height: 100%;
    background: var(--primary);
    border-radius: 2px;
    opacity: 0.7;
}

.timeline-playhead {
    position: absolute;
    top: -2px;
    width: 8px;
    height: 8px;
    background: var(--primary);
    border-radius: 50%;
    transform: translateX(-50%);
    border: 1px solid white;
}

.timeline-info {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 11px;
    color: var(--foreground-subdued);
}

.clip-duration {
    margin-left: auto;
    font-weight: 500;
}

.quick-actions {
    display: flex;
    gap: 6px;
}

.no-clip-data {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 20px;
    color: var(--foreground-subdued);
    background: var(--background-subdued);
    border-radius: 6px;
    font-size: 14px;
}
</style>
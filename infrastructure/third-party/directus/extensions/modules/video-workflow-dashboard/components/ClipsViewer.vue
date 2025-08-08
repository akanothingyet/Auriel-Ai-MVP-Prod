<template>
    <v-card class="clips-viewer">
        <v-card-title class="clips-header">
            <div class="header-content">
                <h2>Generated Clips</h2>
                <div class="header-actions">
                    <v-select 
                        v-model="platformFilter"
                        :items="platformOptions"
                        placeholder="Filter by platform"
                        class="platform-filter"
                    />
                    <v-button @click="exportSelected" :disabled="selectedClips.length === 0">
                        Export Selected ({{ selectedClips.length }})
                    </v-button>
                    <v-button @click="$emit('close')" icon="close" />
                </div>
            </div>
        </v-card-title>

        <v-card-text class="clips-content">
            <div v-if="loading" class="loading-state">
                <v-progress-circular indeterminate />
                <p>Loading clips...</p>
            </div>

            <div v-else-if="filteredClips.length === 0" class="empty-state">
                <v-icon name="movie" large />
                <h3>No clips found</h3>
                <p>No clips match your current filters</p>
            </div>

            <div v-else class="clips-grid">
                <div 
                    v-for="clip in filteredClips" 
                    :key="clip.id"
                    class="clip-card"
                    :class="{ 'selected': selectedClips.includes(clip.id) }"
                >
                    <!-- Selection checkbox -->
                    <v-checkbox 
                        :model-value="selectedClips.includes(clip.id)"
                        @update:model-value="toggleClipSelection(clip.id)"
                        class="clip-checkbox"
                    />

                    <!-- Clip preview -->
                    <div class="clip-preview" @click="playClip(clip)">
                        <div class="preview-placeholder">
                            <v-icon name="play_circle" size="large" />
                            <div class="duration-badge">
                                {{ formatDuration(clip.duration) }}
                            </div>
                        </div>
                    </div>

                    <!-- Clip info -->
                    <div class="clip-info">
                        <h4 class="clip-title">{{ clip.title || `Clip ${clip.id}` }}</h4>
                        <p class="clip-timing">
                            {{ formatTime(clip.start_time) }} - {{ formatTime(clip.end_time) }}
                        </p>
                    </div>

                    <!-- Viral score -->
                    <div class="viral-score-section">
                        <div class="viral-score-main">
                            <span class="score-label">Viral Score</span>
                            <div class="score-value" :class="getScoreClass(clip.viral_score)">
                                {{ (clip.viral_score * 100).toFixed(1) }}%
                            </div>
                        </div>
                        <v-progress-linear 
                            :value="clip.viral_score * 100"
                            :color="getScoreColor(clip.viral_score)"
                            height="4"
                            rounded
                        />
                    </div>

                    <!-- Platform scores -->
                    <div class="platform-scores">
                        <div class="platform-score" v-if="clip.tiktok_score">
                            <span class="platform-label">TikTok</span>
                            <span class="platform-value">{{ (clip.tiktok_score * 100).toFixed(0) }}%</span>
                        </div>
                        <div class="platform-score" v-if="clip.youtube_score">
                            <span class="platform-label">YouTube</span>
                            <span class="platform-value">{{ (clip.youtube_score * 100).toFixed(0) }}%</span>
                        </div>
                        <div class="platform-score" v-if="clip.instagram_score">
                            <span class="platform-label">Instagram</span>
                            <span class="platform-value">{{ (clip.instagram_score * 100).toFixed(0) }}%</span>
                        </div>
                    </div>

                    <!-- Detected patterns -->
                    <div v-if="clip.detected_patterns" class="patterns-section">
                        <div class="patterns-header">
                            <v-icon name="auto_awesome" size="small" />
                            <span>AI Patterns</span>
                        </div>
                        <div class="patterns-list">
                            <v-chip 
                                v-for="pattern in getTopPatterns(clip.detected_patterns)"
                                :key="pattern"
                                size="small"
                                class="pattern-chip"
                            >
                                {{ pattern }}
                            </v-chip>
                        </div>
                    </div>

                    <!-- User rating -->
                    <div class="rating-section">
                        <span class="rating-label">Your Rating:</span>
                        <div class="rating-stars">
                            <v-icon 
                                v-for="star in 5" 
                                :key="star"
                                :name="star <= (clip.user_rating || 0) ? 'star' : 'star_border'"
                                size="small"
                                class="rating-star"
                                :class="{ 'active': star <= (clip.user_rating || 0) }"
                                @click="rateClip(clip.id, star)"
                            />
                        </div>
                    </div>

                    <!-- Action buttons -->
                    <div class="clip-actions">
                        <v-button @click="playClip(clip)" icon="play_arrow" small>
                            Play
                        </v-button>
                        <v-button @click="downloadClip(clip)" icon="download" small secondary>
                            Download
                        </v-button>
                        <v-button @click="shareClip(clip)" icon="share" small secondary>
                            Share
                        </v-button>
                    </div>
                </div>
            </div>
        </v-card-text>

        <!-- Video player modal -->
        <v-dialog v-model="showPlayer" max-width="800px">
            <v-card v-if="selectedClip">
                <v-card-title>
                    {{ selectedClip.title || `Clip ${selectedClip.id}` }}
                    <v-spacer />
                    <v-button @click="showPlayer = false" icon="close" />
                </v-card-title>
                <v-card-text>
                    <div class="video-player-container">
                        <video 
                            v-if="selectedClip.clip_file_path"
                            :src="getVideoUrl(selectedClip.clip_file_path)"
                            controls
                            class="video-player"
                        />
                        <div v-else class="video-placeholder">
                            <v-icon name="movie" large />
                            <p>Video file not available</p>
                        </div>
                    </div>
                    <div class="player-info">
                        <p><strong>Duration:</strong> {{ formatDuration(selectedClip.duration) }}</p>
                        <p><strong>Viral Score:</strong> {{ (selectedClip.viral_score * 100).toFixed(1) }}%</p>
                        <p><strong>File Size:</strong> {{ formatFileSize(selectedClip.file_size) }}</p>
                    </div>
                </v-card-text>
            </v-card>
        </v-dialog>
    </v-card>
</template>

<script>
export default {
    name: 'ClipsViewer',
    props: {
        videoId: {
            type: [String, Number],
            required: true
        }
    },
    data() {
        return {
            clips: [],
            loading: false,
            selectedClips: [],
            selectedClip: null,
            showPlayer: false,
            platformFilter: null,
            platformOptions: [
                { text: 'All Platforms', value: null },
                { text: 'TikTok Optimized', value: 'tiktok' },
                { text: 'YouTube Optimized', value: 'youtube' },
                { text: 'Instagram Optimized', value: 'instagram' },
                { text: 'High Viral Score', value: 'viral' }
            ]
        };
    },
    computed: {
        filteredClips() {
            if (!this.platformFilter) return this.clips;
            
            return this.clips.filter(clip => {
                switch (this.platformFilter) {
                    case 'tiktok':
                        return clip.tiktok_score && clip.tiktok_score > 0.6;
                    case 'youtube':
                        return clip.youtube_score && clip.youtube_score > 0.6;
                    case 'instagram':
                        return clip.instagram_score && clip.instagram_score > 0.6;
                    case 'viral':
                        return clip.viral_score > 0.7;
                    default:
                        return true;
                }
            });
        }
    },
    mounted() {
        this.loadClips();
    },
    methods: {
        async loadClips() {
            this.loading = true;
            try {
                const response = await this.$api.get(`/video-processing-trigger/clips/${this.videoId}`);
                this.clips = response.data.clips || [];
            } catch (error) {
                this.$notify({
                    type: 'error',
                    title: 'Error loading clips',
                    text: error.message
                });
            } finally {
                this.loading = false;
            }
        },
        
        toggleClipSelection(clipId) {
            const index = this.selectedClips.indexOf(clipId);
            if (index > -1) {
                this.selectedClips.splice(index, 1);
            } else {
                this.selectedClips.push(clipId);
            }
        },
        
        async rateClip(clipId, rating) {
            try {
                await this.$api.patch(`/video-processing-trigger/clips/${clipId}/feedback`, {
                    rating: rating
                });
                
                // Update local data
                const clip = this.clips.find(c => c.id === clipId);
                if (clip) {
                    clip.user_rating = rating;
                }
                
                this.$notify({
                    type: 'success',
                    title: 'Rating saved'
                });
            } catch (error) {
                this.$notify({
                    type: 'error',
                    title: 'Failed to save rating',
                    text: error.message
                });
            }
        },
        
        playClip(clip) {
            this.selectedClip = clip;
            this.showPlayer = true;
        },
        
        async downloadClip(clip) {
            if (!clip.clip_file_path) {
                this.$notify({
                    type: 'warning',
                    title: 'File not available',
                    text: 'Clip file has not been generated yet'
                });
                return;
            }
            
            try {
                const url = this.getVideoUrl(clip.clip_file_path);
                const link = document.createElement('a');
                link.href = url;
                link.download = `clip_${clip.id}.mp4`;
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                
                this.$notify({
                    type: 'success',
                    title: 'Download started'
                });
            } catch (error) {
                this.$notify({
                    type: 'error',
                    title: 'Download failed',
                    text: error.message
                });
            }
        },
        
        shareClip(clip) {
            const shareData = {
                title: clip.title || `Clip ${clip.id}`,
                text: `Check out this AI-generated video clip with ${(clip.viral_score * 100).toFixed(1)}% viral score!`,
                url: window.location.href
            };
            
            if (navigator.share) {
                navigator.share(shareData);
            } else {
                // Fallback to clipboard
                navigator.clipboard.writeText(`${shareData.title}\n${shareData.text}\n${shareData.url}`);
                this.$notify({
                    type: 'success',
                    title: 'Link copied to clipboard'
                });
            }
        },
        
        async exportSelected() {
            if (this.selectedClips.length === 0) return;
            
            try {
                // This would integrate with your export system
                this.$notify({
                    type: 'info',
                    title: 'Export started',
                    text: `Exporting ${this.selectedClips.length} clips...`
                });
                
                // Implement actual export logic here
                
            } catch (error) {
                this.$notify({
                    type: 'error',
                    title: 'Export failed',
                    text: error.message
                });
            }
        },
        
        getVideoUrl(filePath) {
            // Adjust this based on your file serving setup
            return `/assets/${filePath}`;
        },
        
        getTopPatterns(patterns) {
            if (!patterns || !Array.isArray(patterns)) return [];
            return patterns.slice(0, 3); // Show top 3 patterns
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
        },
        
        formatTime(seconds) {
            const mins = Math.floor(seconds / 60);
            const secs = Math.floor(seconds % 60);
            return `${mins}:${secs.toString().padStart(2, '0')}`;
        },
        
        formatDuration(seconds) {
            if (!seconds) return '0:00';
            return this.formatTime(seconds);
        },
        
        formatFileSize(bytes) {
            if (!bytes) return 'Unknown';
            const MB = bytes / (1024 * 1024);
            return `${MB.toFixed(1)} MB`;
        }
    }
};
</script>

<style scoped>
.clips-viewer {
    width: 100%;
    max-height: 80vh;
}

.clips-header {
    border-bottom: 1px solid var(--border-normal);
    padding: 20px 24px;
}

.header-content {
    display: flex;
    align-items: center;
    justify-content: space-between;
    width: 100%;
}

.header-actions {
    display: flex;
    align-items: center;
    gap: 12px;
}

.platform-filter {
    min-width: 180px;
}

.clips-content {
    padding: 20px;
    max-height: 60vh;
    overflow-y: auto;
}

.loading-state, .empty-state {
    text-align: center;
    padding: 40px 20px;
}

.clips-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 20px;
}

.clip-card {
    background: var(--background-normal);
    border: 1px solid var(--border-normal);
    border-radius: 8px;
    padding: 16px;
    transition: all 0.2s ease;
    position: relative;
}

.clip-card:hover {
    border-color: var(--primary);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.clip-card.selected {
    border-color: var(--primary);
    background: rgba(var(--primary-rgb), 0.05);
}

.clip-checkbox {
    position: absolute;
    top: 8px;
    right: 8px;
}

.clip-preview {
    background: var(--background-subdued);
    border-radius: 6px;
    height: 120px;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    margin-bottom: 12px;
    position: relative;
    overflow: hidden;
}

.clip-preview:hover {
    background: var(--background-normal-alt);
}

.preview-placeholder {
    text-align: center;
    color: var(--foreground-subdued);
}

.duration-badge {
    position: absolute;
    bottom: 8px;
    right: 8px;
    background: rgba(0, 0, 0, 0.7);
    color: white;
    padding: 2px 6px;
    border-radius: 4px;
    font-size: 12px;
}

.clip-info {
    margin-bottom: 12px;
}

.clip-title {
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 4px;
}

.clip-timing {
    color: var(--foreground-subdued);
    font-size: 12px;
}

.viral-score-section {
    margin-bottom: 12px;
}

.viral-score-main {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 4px;
}

.score-label {
    font-size: 12px;
    color: var(--foreground-subdued);
}

.score-value {
    font-weight: bold;
    font-size: 16px;
}

.score-excellent { color: var(--success); }
.score-good { color: var(--warning); }
.score-fair { color: var(--primary); }
.score-poor { color: var(--danger); }

.platform-scores {
    display: flex;
    justify-content: space-between;
    margin-bottom: 12px;
    gap: 8px;
}

.platform-score {
    text-align: center;
    flex: 1;
}

.platform-label {
    display: block;
    font-size: 10px;
    color: var(--foreground-subdued);
    margin-bottom: 2px;
}

.platform-value {
    font-weight: 600;
    font-size: 12px;
}

.patterns-section {
    margin-bottom: 12px;
}

.patterns-header {
    display: flex;
    align-items: center;
    gap: 4px;
    margin-bottom: 6px;
    font-size: 12px;
    color: var(--foreground-subdued);
}

.patterns-list {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
}

.pattern-chip {
    font-size: 10px;
}

.rating-section {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 12px;
}

.rating-label {
    font-size: 12px;
    color: var(--foreground-subdued);
}

.rating-stars {
    display: flex;
    gap: 2px;
}

.rating-star {
    cursor: pointer;
    color: var(--foreground-subdued);
    transition: color 0.2s ease;
}

.rating-star:hover,
.rating-star.active {
    color: var(--warning);
}

.clip-actions {
    display: flex;
    gap: 6px;
}

.video-player-container {
    margin-bottom: 16px;
}

.video-player {
    width: 100%;
    max-height: 400px;
    border-radius: 6px;
}

.video-placeholder {
    background: var(--background-subdued);
    height: 300px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    border-radius: 6px;
    color: var(--foreground-subdued);
}

.player-info {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px;
    font-size: 14px;
}
</style>
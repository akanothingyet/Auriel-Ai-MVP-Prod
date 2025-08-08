<template>
	<div class="video-clips-viewer">
		<div v-if="!clipsData || clipsData.length === 0" class="no-clips">
			<v-icon name="movie" size="48" />
			<p>No video clips generated yet</p>
		</div>
		
		<div v-else class="clips-grid">
			<div 
				v-for="(clip, index) in displayedClips" 
				:key="index"
				class="clip-card"
			>
				<div class="clip-header">
					<h3>Clip {{ index + 1 }}</h3>
					<div class="clip-score">
						<v-badge :value="getViralScore(clip)" color="primary">
							{{ Math.round(getViralScore(clip) * 100) }}%
						</v-badge>
					</div>
				</div>
				
				<div class="clip-info">
					<div class="timing">
						<v-icon name="access_time" size="16" />
						<span>{{ formatTime(clip.start_time) }} - {{ formatTime(clip.end_time) }}</span>
						<span class="duration">({{ getDuration(clip) }}s)</span>
					</div>
					
					<div class="confidence">
						<v-icon name="psychology" size="16" />
						<span>Confidence: {{ Math.round(clip.confidence * 100) }}%</span>
					</div>
				</div>
				
				<!-- Video Preview (if enabled) -->
				<div v-if="showPreview && clip.preview_url" class="clip-preview">
					<video 
						:src="clip.preview_url"
						controls
						preload="metadata"
						class="preview-video"
						@loadedmetadata="onVideoLoaded"
					>
						Your browser does not support video playback.
					</video>
				</div>
				
				<!-- Placeholder for clips without preview -->
				<div v-else-if="showPreview" class="clip-placeholder">
					<v-icon name="movie_creation" size="48" />
					<p>Preview not available</p>
					<small>Use timestamps to create clip: {{ formatTime(clip.start_time) }} - {{ formatTime(clip.end_time) }}</small>
				</div>
				
				<!-- Platform Recommendations -->
				<div v-if="clip.platform_scores" class="platform-scores">
					<h4>Platform Recommendations:</h4>
					<div class="platform-grid">
						<div 
							v-for="(score, platform) in clip.platform_scores" 
							:key="platform"
							class="platform-score"
						>
							<span class="platform-name">{{ formatPlatformName(platform) }}</span>
							<v-progress-linear 
								:value="score * 100" 
								:color="getScoreColor(score)"
								height="8"
							/>
							<span class="score-value">{{ Math.round(score * 100) }}%</span>
						</div>
					</div>
				</div>
				
				<!-- Viral Patterns Detected -->
				<div v-if="clip.detected_patterns" class="detected-patterns">
					<h4>Viral Patterns:</h4>
					<div class="patterns-list">
						<v-chip 
							v-for="pattern in clip.detected_patterns" 
							:key="pattern"
							size="small"
							color="success"
							class="pattern-chip"
						>
							{{ pattern }}
						</v-chip>
					</div>
				</div>
				
				<!-- Action Buttons -->
				<div class="clip-actions">
					<v-button 
						v-if="showDownloadButton"
						@click="downloadClip(clip, index)"
						secondary
						small
					>
						<v-icon name="download" left />
						Download
					</v-button>
					
					<v-button 
						@click="copyTimestamps(clip)"
						secondary
						small
					>
						<v-icon name="content_copy" left />
						Copy Times
					</v-button>
					
					<v-button 
						@click="shareClip(clip)"
						secondary
						small
					>
						<v-icon name="share" left />
						Share
					</v-button>
				</div>
			</div>
		</div>
		
		<!-- Show More Button -->
		<div v-if="clipsData && clipsData.length > maxClipsToShow" class="show-more">
			<v-button @click="showAllClips = !showAllClips" secondary>
				{{ showAllClips ? 'Show Less' : `Show ${clipsData.length - maxClipsToShow} More Clips` }}
			</v-button>
		</div>
		
		<!-- Summary Stats -->
		<div v-if="clipsData && clipsData.length > 0" class="clips-summary">
			<div class="summary-card">
				<h4>Clip Analysis Summary</h4>
				<div class="summary-stats">
					<div class="stat">
						<span class="stat-label">Total Clips:</span>
						<span class="stat-value">{{ clipsData.length }}</span>
					</div>
					<div class="stat">
						<span class="stat-label">Avg Viral Score:</span>
						<span class="stat-value">{{ Math.round(getAverageViralScore() * 100) }}%</span>
					</div>
					<div class="stat">
						<span class="stat-label">Best Platform:</span>
						<span class="stat-value">{{ getBestPlatform() }}</span>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>

<script>
export default {
	props: {
		value: {
			type: [Object, Array, String],
			default: null,
		},
		showPreview: {
			type: Boolean,
			default: true,
		},
		showDownloadButton: {
			type: Boolean,
			default: true,
		},
		maxClipsToShow: {
			type: Number,
			default: 10,
		},
	},
	
	data() {
		return {
			showAllClips: false,
		};
	},
	
	computed: {
		clipsData() {
			if (!this.value) return [];
			
			// Handle different data formats
			if (Array.isArray(this.value)) {
				return this.value;
			}
			
			if (typeof this.value === 'string') {
				try {
					const parsed = JSON.parse(this.value);
					return Array.isArray(parsed) ? parsed : [];
				} catch {
					return [];
				}
			}
			
			if (this.value.clips) {
				return this.value.clips;
			}
			
			return [];
		},
		
		displayedClips() {
			if (this.showAllClips) {
				return this.clipsData;
			}
			return this.clipsData.slice(0, this.maxClipsToShow);
		},
	},
	
	methods: {
		getViralScore(clip) {
			return clip.viral_score || clip.score || 0;
		},
		
		formatTime(seconds) {
			const mins = Math.floor(seconds / 60);
			const secs = Math.floor(seconds % 60);
			return `${mins}:${secs.toString().padStart(2, '0')}`;
		},
		
		getDuration(clip) {
			return Math.round((clip.end_time || 0) - (clip.start_time || 0));
		},
		
		formatPlatformName(platform) {
			return platform.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
		},
		
		getScoreColor(score) {
			if (score >= 0.8) return 'success';
			if (score >= 0.6) return 'warning';
			return 'danger';
		},
		
		getAverageViralScore() {
			if (!this.clipsData.length) return 0;
			const total = this.clipsData.reduce((sum, clip) => sum + this.getViralScore(clip), 0);
			return total / this.clipsData.length;
		},
		
		getBestPlatform() {
			if (!this.clipsData.length) return 'N/A';
			
			const platformTotals = {};
			let platformCounts = {};
			
			this.clipsData.forEach(clip => {
				if (clip.platform_scores) {
					Object.entries(clip.platform_scores).forEach(([platform, score]) => {
						platformTotals[platform] = (platformTotals[platform] || 0) + score;
						platformCounts[platform] = (platformCounts[platform] || 0) + 1;
					});
				}
			});
			
			let bestPlatform = 'N/A';
			let bestScore = 0;
			
			Object.entries(platformTotals).forEach(([platform, total]) => {
				const avgScore = total / platformCounts[platform];
				if (avgScore > bestScore) {
					bestScore = avgScore;
					bestPlatform = platform;
				}
			});
			
			return this.formatPlatformName(bestPlatform);
		},
		
		async downloadClip(clip, index) {
			// Create a simple text file with clip information
			const clipInfo = {
				clip_number: index + 1,
				start_time: clip.start_time,
				end_time: clip.end_time,
				duration: this.getDuration(clip),
				viral_score: this.getViralScore(clip),
				confidence: clip.confidence,
				detected_patterns: clip.detected_patterns || [],
				platform_scores: clip.platform_scores || {},
				instructions: `Use these timestamps to extract the clip from your original video:
Start: ${this.formatTime(clip.start_time)}
End: ${this.formatTime(clip.end_time)}
Duration: ${this.getDuration(clip)} seconds`
			};
			
			const blob = new Blob([JSON.stringify(clipInfo, null, 2)], { 
				type: 'application/json' 
			});
			
			const url = URL.createObjectURL(blob);
			const a = document.createElement('a');
			a.href = url;
			a.download = `clip_${index + 1}_info.json`;
			document.body.appendChild(a);
			a.click();
			document.body.removeChild(a);
			URL.revokeObjectURL(url);
			
			this.$notify({
				title: 'Clip Info Downloaded',
				text: `Clip ${index + 1} information saved. Use the timestamps to extract your video clip.`,
				type: 'success'
			});
		},
		
		async copyTimestamps(clip) {
			const timestamps = `${this.formatTime(clip.start_time)} - ${this.formatTime(clip.end_time)}`;
			
			try {
				await navigator.clipboard.writeText(timestamps);
				this.$notify({
					title: 'Timestamps Copied',
					text: `Copied: ${timestamps}`,
					type: 'success'
				});
			} catch {
				// Fallback for older browsers
				const textArea = document.createElement('textarea');
				textArea.value = timestamps;
				document.body.appendChild(textArea);
				textArea.select();
				document.execCommand('copy');
				document.body.removeChild(textArea);
				
				this.$notify({
					title: 'Timestamps Copied',
					text: `Copied: ${timestamps}`,
					type: 'success'
				});
			}
		},
		
		shareClip(clip) {
			const shareData = {
				title: `AI-Generated Viral Clip`,
				text: `Check out this viral clip suggestion: ${this.formatTime(clip.start_time)} - ${this.formatTime(clip.end_time)} (${Math.round(this.getViralScore(clip) * 100)}% viral score)`,
			};
			
			if (navigator.share) {
				navigator.share(shareData);
			} else {
				this.copyTimestamps(clip);
			}
		},
		
		onVideoLoaded(event) {
			// Set video to start at the clip's start time if available
			const video = event.target;
			const clipCard = video.closest('.clip-card');
			// Could implement seeking to start time here if we had full video URL
		},
	},
};
</script>

<style scoped>
.video-clips-viewer {
	padding: 20px;
}

.no-clips {
	text-align: center;
	padding: 40px 20px;
	color: var(--theme--foreground-subdued);
}

.clips-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
	gap: 20px;
	margin-bottom: 20px;
}

.clip-card {
	border: 1px solid var(--theme--border-color);
	border-radius: 8px;
	padding: 16px;
	background: var(--theme--background);
	transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.clip-card:hover {
	transform: translateY(-2px);
	box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.clip-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 12px;
}

.clip-header h3 {
	margin: 0;
	font-size: 18px;
	font-weight: 600;
}

.clip-info {
	margin-bottom: 16px;
}

.clip-info > div {
	display: flex;
	align-items: center;
	gap: 8px;
	margin-bottom: 8px;
	font-size: 14px;
	color: var(--theme--foreground-subdued);
}

.duration {
	font-weight: 500;
	color: var(--theme--primary);
}

.clip-preview {
	margin-bottom: 16px;
}

.preview-video {
	width: 100%;
	height: 200px;
	border-radius: 4px;
	background: #000;
}

.clip-placeholder {
	display: flex;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	height: 200px;
	background: var(--theme--background-accent);
	border-radius: 4px;
	margin-bottom: 16px;
	text-align: center;
	color: var(--theme--foreground-subdued);
}

.platform-scores {
	margin-bottom: 16px;
}

.platform-scores h4 {
	margin: 0 0 8px 0;
	font-size: 14px;
	font-weight: 600;
}

.platform-grid {
	display: grid;
	gap: 8px;
}

.platform-score {
	display: grid;
	grid-template-columns: 100px 1fr 40px;
	align-items: center;
	gap: 8px;
	font-size: 12px;
}

.platform-name {
	font-weight: 500;
}

.score-value {
	text-align: right;
	font-weight: 600;
}

.detected-patterns {
	margin-bottom: 16px;
}

.detected-patterns h4 {
	margin: 0 0 8px 0;
	font-size: 14px;
	font-weight: 600;
}

.patterns-list {
	display: flex;
	flex-wrap: wrap;
	gap: 4px;
}

.pattern-chip {
	font-size: 11px;
}

.clip-actions {
	display: flex;
	gap: 8px;
	flex-wrap: wrap;
}

.show-more {
	text-align: center;
	margin: 20px 0;
}

.clips-summary {
	margin-top: 20px;
	padding-top: 20px;
	border-top: 1px solid var(--theme--border-color);
}

.summary-card {
	background: var(--theme--background-accent);
	padding: 16px;
	border-radius: 8px;
}

.summary-card h4 {
	margin: 0 0 12px 0;
	font-size: 16px;
	font-weight: 600;
}

.summary-stats {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
	gap: 16px;
}

.stat {
	display: flex;
	flex-direction: column;
}

.stat-label {
	font-size: 12px;
	color: var(--theme--foreground-subdued);
	margin-bottom: 4px;
}

.stat-value {
	font-size: 18px;
	font-weight: 600;
	color: var(--theme--primary);
}

@media (max-width: 768px) {
	.clips-grid {
		grid-template-columns: 1fr;
	}
	
	.platform-score {
		grid-template-columns: 80px 1fr 35px;
		font-size: 11px;
	}
	
	.clip-actions {
		justify-content: center;
	}
}
</style>
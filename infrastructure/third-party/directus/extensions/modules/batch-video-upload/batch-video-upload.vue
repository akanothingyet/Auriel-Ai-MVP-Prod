<template>
	<private-view title="Batch Video Upload">
		<template #headline>
			<v-breadcrumb :items="[{ name: t('batch_video_processing'), to: '/batch-video-upload' }]" />
		</template>

		<template #title-outer:prepend>
			<v-button class="header-icon" rounded icon secondary disabled>
				<v-icon name="video_library" />
			</v-button>
		</template>

		<template #actions>
			<v-button
				v-if="uploadedFiles.length > 0 && !isProcessing"
				@click="startBatchProcessing"
				:loading="isStartingBatch"
				icon="play_arrow"
				kind="primary"
			>
				Process {{ uploadedFiles.length }} Videos
			</v-button>
			
			<v-button
				v-if="uploadedFiles.length > 0"
				@click="clearAllFiles"
				icon="clear"
				secondary
			>
				Clear All
			</v-button>
		</template>

		<div class="batch-upload-container">
			<!-- Upload Progress Banner -->
			<div v-if="isProcessing" class="processing-banner">
				<div class="banner-content">
					<v-icon name="auto_awesome" class="processing-icon" />
					<div class="banner-text">
						<h3>AI Processing in Progress</h3>
						<p>{{ currentBatch?.name || 'Batch' }} • {{ processingProgress?.processed || 0 }}/{{ processingProgress?.total || 0 }} videos completed</p>
					</div>
					<div class="banner-actions">
						<v-button @click="viewProgress" icon="visibility" secondary small>
							View Progress
						</v-button>
					</div>
				</div>
				<div class="progress-bar">
					<div 
						class="progress-fill" 
						:style="{ width: `${(processingProgress?.processed / processingProgress?.total * 100) || 0}%` }"
					></div>
				</div>
			</div>

			<!-- Upload Area -->
			<div class="upload-section">
				<div class="upload-header">
					<h2>Upload Videos for AI Processing</h2>
					<p>Drag and drop your videos here or click to browse. All 52 AI systems will analyze each video automatically.</p>
				</div>

				<!-- Drag and Drop Zone -->
				<div 
					class="drop-zone"
					:class="{
						'drag-over': isDragOver,
						'has-files': uploadedFiles.length > 0,
						'processing': isProcessing
					}"
					@drop="handleDrop"
					@dragover="handleDragOver"
					@dragenter="handleDragEnter"
					@dragleave="handleDragLeave"
					@click="openFilePicker"
				>
					<input
						ref="fileInput"
						type="file"
						multiple
						accept="video/*"
						@change="handleFileSelect"
						style="display: none"
					/>

					<div class="drop-zone-content" v-if="uploadedFiles.length === 0">
						<v-icon name="video_library" class="drop-icon" />
						<h3>Drop your videos here</h3>
						<p>Or <span class="browse-link">click to browse</span></p>
						<div class="supported-formats">
							<small>Supports: MP4, MOV, AVI, MKV (Max 2GB per file)</small>
						</div>
					</div>

					<!-- File List -->
					<div v-else class="file-list">
						<div class="list-header">
							<h3>{{ uploadedFiles.length }} Video{{ uploadedFiles.length > 1 ? 's' : '' }} Ready</h3>
							<p>Click "Process Videos" to start AI analysis</p>
						</div>
						
						<div class="files-grid">
							<div 
								v-for="(file, index) in uploadedFiles" 
								:key="file.id"
								class="file-item"
								:class="{ 'processing': file.processing, 'completed': file.completed, 'error': file.error }"
							>
								<!-- Video Thumbnail -->
								<div class="file-thumbnail">
									<video 
										v-if="file.previewUrl" 
										:src="file.previewUrl" 
										@loadedmetadata="updateVideoDuration(file, $event)"
										muted
									></video>
									<v-icon v-else name="video_file" />
									
									<div class="file-overlay">
										<v-icon 
											v-if="file.processing" 
											name="autorenew" 
											class="spinning" 
										/>
										<v-icon 
											v-else-if="file.completed" 
											name="check_circle" 
											class="success" 
										/>
										<v-icon 
											v-else-if="file.error" 
											name="error" 
											class="error" 
										/>
									</div>
								</div>

								<!-- File Info -->
								<div class="file-info">
									<div class="file-name" :title="file.name">
										{{ file.name }}
									</div>
									<div class="file-details">
										<span class="file-size">{{ formatFileSize(file.size) }}</span>
										<span v-if="file.duration" class="file-duration">{{ formatDuration(file.duration) }}</span>
										<span v-if="file.resolution" class="file-resolution">{{ file.resolution }}</span>
									</div>
									<div v-if="file.processing" class="processing-status">
										<div class="processing-text">Processing...</div>
										<div class="ai-systems-status">
											{{ file.completedSystems || 0 }}/52 AI systems complete
										</div>
									</div>
									<div v-else-if="file.completed" class="completed-status">
										<div class="completed-text">✅ Processing Complete</div>
										<div class="clips-generated">{{ file.clipsGenerated || 0 }} clips generated</div>
									</div>
									<div v-else-if="file.error" class="error-status">
										<div class="error-text">❌ Processing Failed</div>
										<div class="error-message">{{ file.errorMessage }}</div>
									</div>
								</div>

								<!-- File Actions -->
								<div class="file-actions">
									<v-button
										v-if="!file.processing && !isProcessing"
										@click="removeFile(index)"
										icon="close"
										small
										secondary
										v-tooltip="'Remove file'"
									/>
									<v-button
										v-if="file.completed"
										@click="viewResults(file)"
										icon="visibility"
										small
										secondary
										v-tooltip="'View results'"
									/>
									<v-button
										v-if="file.error"
										@click="retryFile(file)"
										icon="refresh"
										small
										secondary
										v-tooltip="'Retry processing'"
									/>
								</div>
							</div>
						</div>

						<!-- Add More Files -->
						<div class="add-more-zone" @click="openFilePicker">
							<v-icon name="add" />
							<span>Add more videos</span>
						</div>
					</div>
				</div>

				<!-- Upload Tips -->
				<div class="upload-tips">
					<h4>💡 Upload Tips</h4>
					<ul>
						<li><strong>Best Quality:</strong> Use MP4 format with H.264 encoding</li>
						<li><strong>Optimal Size:</strong> 1080p resolution, 30fps recommended</li>
						<li><strong>File Limits:</strong> Maximum 2GB per file, up to 10 files per batch</li>
						<li><strong>Processing Time:</strong> Typically 2-5 minutes per video depending on length</li>
					</ul>
				</div>
			</div>

			<!-- AI Systems Overview -->
			<div v-if="uploadedFiles.length > 0" class="ai-systems-preview">
				<h3>AI Analysis Pipeline</h3>
				<p>Each video will be processed through all {{ aiSystems.length }} AI systems:</p>
				
				<div class="ai-systems-grid">
					<div 
						v-for="system in aiSystems" 
						:key="system.id"
						class="ai-system-card"
						:class="{ 'active': system.active, 'processing': system.processing }"
					>
						<v-icon :name="system.icon" />
						<div class="system-info">
							<div class="system-name">{{ system.name }}</div>
							<div class="system-description">{{ system.description }}</div>
						</div>
						<div v-if="system.processing" class="system-status">
							<v-icon name="autorenew" class="spinning" />
						</div>
						<div v-else-if="system.completed" class="system-status">
							<v-icon name="check_circle" class="success" />
						</div>
					</div>
				</div>
			</div>

			<!-- Recent Batches -->
			<div v-if="recentBatches.length > 0" class="recent-batches">
				<h3>Recent Batches</h3>
				<div class="batches-list">
					<div 
						v-for="batch in recentBatches" 
						:key="batch.id"
						class="batch-item"
						@click="viewBatch(batch)"
					>
						<div class="batch-info">
							<div class="batch-name">{{ batch.name }}</div>
							<div class="batch-details">
								{{ batch.videoCount }} videos • {{ formatDate(batch.createdAt) }}
							</div>
						</div>
						<div class="batch-status" :class="batch.status">
							<v-icon :name="getBatchStatusIcon(batch.status)" />
							<span>{{ batch.status.charAt(0).toUpperCase() + batch.status.slice(1) }}</span>
						</div>
						<div class="batch-actions">
							<v-button
								@click.stop="viewBatch(batch)"
								icon="visibility"
								small
								secondary
							/>
							<v-button
								v-if="batch.status === 'completed'"
								@click.stop="downloadBatch(batch)"
								icon="download"
								small
								secondary
							/>
						</div>
					</div>
				</div>
			</div>
		</div>
	</private-view>
</template>

<script>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useApi, useNotificationsStore, useRouter } from '@directus/extensions-sdk';
import { t } from '@directus/extensions-sdk';

export default {
	setup() {
		const api = useApi();
		const notificationsStore = useNotificationsStore();
		const router = useRouter();

		// Reactive state
		const uploadedFiles = ref([]);
		const isDragOver = ref(false);
		const isProcessing = ref(false);
		const isStartingBatch = ref(false);
		const fileInput = ref(null);
		const currentBatch = ref(null);
		const processingProgress = ref({ processed: 0, total: 0 });
		const recentBatches = ref([]);
		
		// AI Systems data
		const aiSystems = ref([
			{ id: 'face_emotion', name: 'Face & Emotion Analysis', description: 'Detects faces and emotions', icon: 'face', active: true },
			{ id: 'clip_selection', name: 'Intelligent Clip Selection', description: 'Identifies best moments', icon: 'content_cut', active: true },
			{ id: 'video_processing', name: 'Video Enhancement', description: 'Optimizes video quality', icon: 'tune', active: true },
			{ id: 'pattern_recognition', name: 'Pattern Recognition', description: 'Identifies trends and patterns', icon: 'pattern', active: true },
			{ id: 'orchestration', name: 'AI Orchestration', description: 'Coordinates all AI systems', icon: 'hub', active: true },
			// Add more AI systems as needed - showing 5 of 52
		]);

		// File handling methods
		const handleDrop = (event) => {
			event.preventDefault();
			isDragOver.value = false;
			
			const files = Array.from(event.dataTransfer.files);
			addFiles(files);
		};

		const handleDragOver = (event) => {
			event.preventDefault();
		};

		const handleDragEnter = (event) => {
			event.preventDefault();
			isDragOver.value = true;
		};

		const handleDragLeave = (event) => {
			event.preventDefault();
			// Only remove drag over if we're actually leaving the drop zone
			if (!event.currentTarget.contains(event.relatedTarget)) {
				isDragOver.value = false;
			}
		};

		const openFilePicker = () => {
			if (isProcessing.value) return;
			fileInput.value?.click();
		};

		const handleFileSelect = (event) => {
			const files = Array.from(event.target.files);
			addFiles(files);
			// Clear the input so the same file can be selected again
			event.target.value = '';
		};

		const addFiles = (files) => {
			const videoFiles = files.filter(file => file.type.startsWith('video/'));
			
			if (videoFiles.length !== files.length) {
				notificationsStore.add({
					title: 'Invalid Files',
					text: 'Only video files are supported',
					type: 'warning'
				});
			}

			// Check file size limit (2GB)
			const maxSize = 2 * 1024 * 1024 * 1024; // 2GB in bytes
			const validFiles = videoFiles.filter(file => {
				if (file.size > maxSize) {
					notificationsStore.add({
						title: 'File Too Large',
						text: `${file.name} exceeds 2GB limit`,
						type: 'warning'
					});
					return false;
				}
				return true;
			});

			// Check batch size limit (10 files total)
			const totalFiles = uploadedFiles.value.length + validFiles.length;
			if (totalFiles > 10) {
				notificationsStore.add({
					title: 'Batch Size Limit',
					text: 'Maximum 10 videos per batch',
					type: 'warning'
				});
				return;
			}

			// Process valid files
			validFiles.forEach(file => {
				const fileObj = {
					id: Date.now() + Math.random(),
					name: file.name,
					size: file.size,
					file: file,
					previewUrl: URL.createObjectURL(file),
					processing: false,
					completed: false,
					error: false,
					completedSystems: 0,
					clipsGenerated: 0,
					duration: null,
					resolution: null
				};

				// Try to get video metadata
				const video = document.createElement('video');
				video.preload = 'metadata';
				video.onloadedmetadata = () => {
					fileObj.duration = video.duration;
					fileObj.resolution = `${video.videoWidth}x${video.videoHeight}`;
				};
				video.src = fileObj.previewUrl;

				uploadedFiles.value.push(fileObj);
			});
		};

		const removeFile = (index) => {
			const file = uploadedFiles.value[index];
			if (file.previewUrl) {
				URL.revokeObjectURL(file.previewUrl);
			}
			uploadedFiles.value.splice(index, 1);
		};

		const clearAllFiles = () => {
			uploadedFiles.value.forEach(file => {
				if (file.previewUrl) {
					URL.revokeObjectURL(file.previewUrl);
				}
			});
			uploadedFiles.value = [];
		};

		const updateVideoDuration = (file, event) => {
			const video = event.target;
			if (video.duration && !isNaN(video.duration)) {
				file.duration = video.duration;
				file.resolution = `${video.videoWidth}x${video.videoHeight}`;
			}
		};

		// Batch processing methods
		const startBatchProcessing = async () => {
			if (uploadedFiles.value.length === 0) return;

			isStartingBatch.value = true;

			try {
				// First, upload all files to Directus
				const uploadedFileRecords = [];
				
				for (const file of uploadedFiles.value) {
					const formData = new FormData();
					formData.append('file', file.file);
					formData.append('title', file.name);
					formData.append('storage', 'local');

					const response = await api.post('/files', formData, {
						headers: {
							'Content-Type': 'multipart/form-data'
						}
					});

					uploadedFileRecords.push({
						...file,
						directusId: response.data.data.id,
						directusFile: response.data.data
					});
				}

				// Create batch processing job
				const batchData = {
					name: `Batch ${new Date().toLocaleDateString()} ${new Date().toLocaleTimeString()}`,
					video_files: uploadedFileRecords.map(f => f.directusId),
					total_videos: uploadedFileRecords.length,
					status: 'processing',
					created_at: new Date().toISOString()
				};

				const batchResponse = await api.post('/items/batch_processing_jobs', batchData);
				const batchId = batchResponse.data.data.id;

				currentBatch.value = {
					id: batchId,
					name: batchData.name,
					...batchData
				};

				// Update uploaded files with batch info
				uploadedFiles.value = uploadedFileRecords.map(file => ({
					...file,
					processing: true,
					batchId: batchId
				}));

				isProcessing.value = true;
				processingProgress.value = { processed: 0, total: uploadedFiles.value.length };

				// Start monitoring progress
				startProgressMonitoring(batchId);

				// Trigger AI processing via our batch integration
				await api.post('/batch-processing/start', {
					batch_id: batchId,
					video_files: uploadedFileRecords.map(f => ({
						id: f.directusId,
						filename: f.name,
						size: f.size,
						duration: f.duration,
						resolution: f.resolution
					}))
				});

				notificationsStore.add({
					title: 'Batch Processing Started',
					text: `Processing ${uploadedFiles.value.length} videos through all AI systems`,
					type: 'success'
				});

			} catch (error) {
				console.error('Failed to start batch processing:', error);
				notificationsStore.add({
					title: 'Processing Failed',
					text: 'Failed to start batch processing. Please try again.',
					type: 'error'
				});
			} finally {
				isStartingBatch.value = false;
			}
		};

		let progressInterval = null;

		const startProgressMonitoring = (batchId) => {
			progressInterval = setInterval(async () => {
				try {
					// Get batch progress
					const batchResponse = await api.get(`/items/batch_processing_jobs/${batchId}`);
					const batch = batchResponse.data.data;

					// Get video processing status
					const videosResponse = await api.get('/items/video_processing_jobs', {
						params: {
							filter: { batch_id: { _eq: batchId } },
							fields: ['*']
						}
					});

					const videoJobs = videosResponse.data.data;
					
					// Update progress
					const completedVideos = videoJobs.filter(job => job.status === 'completed').length;
					const failedVideos = videoJobs.filter(job => job.status === 'failed').length;
					
					processingProgress.value = {
						processed: completedVideos + failedVideos,
						total: videoJobs.length
					};

					// Update individual file status
					uploadedFiles.value.forEach(file => {
						const videoJob = videoJobs.find(job => 
							job.filename === file.name
						);

						if (videoJob) {
							if (videoJob.status === 'completed') {
								file.processing = false;
								file.completed = true;
								file.completedSystems = 52; // All systems completed
								
								// Get clips count
								api.get('/items/clips', {
									params: {
										filter: { video_id: { _eq: videoJob.id } },
										aggregate: { count: '*' }
									}
								}).then(response => {
									file.clipsGenerated = response.data.data[0].count;
								});

							} else if (videoJob.status === 'failed') {
								file.processing = false;
								file.error = true;
								file.errorMessage = videoJob.error_message || 'Processing failed';
							} else if (videoJob.status === 'processing') {
								// Count completed AI systems
								if (videoJob.ai_systems_status) {
									const aiStatus = JSON.parse(videoJob.ai_systems_status);
									const completed = Object.values(aiStatus).filter(status => status === 'completed').length;
									file.completedSystems = completed;
								}
							}
						}
					});

					// Check if batch is complete
					if (batch.status === 'completed' || batch.status === 'failed') {
						stopProgressMonitoring();
						isProcessing.value = false;

						if (batch.status === 'completed') {
							notificationsStore.add({
								title: 'Batch Processing Complete',
								text: `Successfully processed ${completedVideos} videos`,
								type: 'success'
							});
						} else {
							notificationsStore.add({
								title: 'Batch Processing Failed',
								text: `Processing failed for some videos`,
								type: 'warning'
							});
						}

						// Refresh recent batches
						loadRecentBatches();
					}

				} catch (error) {
					console.error('Error monitoring progress:', error);
				}
			}, 5000); // Check every 5 seconds
		};

		const stopProgressMonitoring = () => {
			if (progressInterval) {
				clearInterval(progressInterval);
				progressInterval = null;
			}
		};

		// Navigation methods
		const viewProgress = () => {
			if (currentBatch.value) {
				router.push(`/batch-monitor-dashboard?batch=${currentBatch.value.id}`);
			}
		};

		const viewResults = (file) => {
			if (file.batchId) {
				router.push(`/batch-clips-viewer?batch=${file.batchId}&video=${file.directusId}`);
			}
		};

		const viewBatch = (batch) => {
			router.push(`/batch-monitor-dashboard?batch=${batch.id}`);
		};

		const downloadBatch = async (batch) => {
			try {
				const response = await api.post(`/batch-export`, {
					batch_id: batch.id
				});

				if (response.data.download_url) {
					window.open(response.data.download_url, '_blank');
				}
			} catch (error) {
				notificationsStore.add({
					title: 'Download Failed',
					text: 'Failed to start batch export',
					type: 'error'
				});
			}
		};

		const retryFile = async (file) => {
			// Implement retry logic
			file.processing = true;
			file.error = false;
			file.completedSystems = 0;

			try {
				await api.post('/batch-processing/retry-video', {
					batch_id: file.batchId,
					video_id: file.directusId
				});
			} catch (error) {
				file.processing = false;
				file.error = true;
				file.errorMessage = 'Retry failed';
			}
		};

		// Utility methods
		const formatFileSize = (bytes) => {
			if (bytes === 0) return '0 B';
			const k = 1024;
			const sizes = ['B', 'KB', 'MB', 'GB'];
			const i = Math.floor(Math.log(bytes) / Math.log(k));
			return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
		};

		const formatDuration = (seconds) => {
			if (!seconds) return '';
			const mins = Math.floor(seconds / 60);
			const secs = Math.floor(seconds % 60);
			return `${mins}:${secs.toString().padStart(2, '0')}`;
		};

		const formatDate = (date) => {
			return new Date(date).toLocaleDateString();
		};

		const getBatchStatusIcon = (status) => {
			switch (status) {
				case 'completed': return 'check_circle';
				case 'processing': return 'autorenew';
				case 'failed': return 'error';
				default: return 'help';
			}
		};

		// Load recent batches
		const loadRecentBatches = async () => {
			try {
				const response = await api.get('/items/batch_processing_jobs', {
					params: {
						sort: ['-created_at'],
						limit: 5,
						fields: ['id', 'name', 'total_videos', 'status', 'created_at']
					}
				});

				recentBatches.value = response.data.data.map(batch => ({
					...batch,
					videoCount: batch.total_videos
				}));
			} catch (error) {
				console.error('Failed to load recent batches:', error);
			}
		};

		// Lifecycle
		onMounted(() => {
			loadRecentBatches();
		});

		onUnmounted(() => {
			stopProgressMonitoring();
			// Clean up preview URLs
			uploadedFiles.value.forEach(file => {
				if (file.previewUrl) {
					URL.revokeObjectURL(file.previewUrl);
				}
			});
		});

		return {
			// Reactive data
			uploadedFiles,
			isDragOver,
			isProcessing,
			isStartingBatch,
			fileInput,
			currentBatch,
			processingProgress,
			recentBatches,
			aiSystems,

			// Methods
			handleDrop,
			handleDragOver,
			handleDragEnter,
			handleDragLeave,
			openFilePicker,
			handleFileSelect,
			removeFile,
			clearAllFiles,
			updateVideoDuration,
			startBatchProcessing,
			viewProgress,
			viewResults,
			viewBatch,
			downloadBatch,
			retryFile,
			formatFileSize,
			formatDuration,
			formatDate,
			getBatchStatusIcon,

			// Computed
			t
		};
	}
};
</script>

<style scoped>
.batch-upload-container {
	max-width: 1200px;
	margin: 0 auto;
	padding: 24px;
}

.processing-banner {
	background: linear-gradient(135deg, var(--primary), var(--primary-alt));
	color: white;
	border-radius: 12px;
	margin-bottom: 32px;
	overflow: hidden;
	box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.banner-content {
	display: flex;
	align-items: center;
	padding: 20px 24px;
	gap: 16px;
}

.processing-icon {
	font-size: 32px;
	animation: pulse 2s infinite;
}

@keyframes pulse {
	0%, 100% { opacity: 1; }
	50% { opacity: 0.7; }
}

.banner-text {
	flex: 1;
}

.banner-text h3 {
	margin: 0 0 4px 0;
	font-size: 18px;
	font-weight: 600;
}

.banner-text p {
	margin: 0;
	opacity: 0.9;
	font-size: 14px;
}

.progress-bar {
	height: 4px;
	background: rgba(255, 255, 255, 0.2);
}

.progress-fill {
	height: 100%;
	background: white;
	transition: width 0.3s ease;
	box-shadow: 0 0 8px rgba(255, 255, 255, 0.5);
}

.upload-section {
	background: var(--background-normal);
	border-radius: 12px;
	padding: 32px;
	margin-bottom: 32px;
	box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.upload-header {
	text-align: center;
	margin-bottom: 32px;
}

.upload-header h2 {
	margin: 0 0 8px 0;
	font-size: 24px;
	font-weight: 600;
	color: var(--foreground-normal);
}

.upload-header p {
	margin: 0;
	color: var(--foreground-subdued);
	font-size: 16px;
	line-height: 1.5;
}

.drop-zone {
	border: 2px dashed var(--border-normal);
	border-radius: 12px;
	padding: 48px 24px;
	text-align: center;
	cursor: pointer;
	transition: all 0.3s ease;
	background: var(--background-page);
	min-height: 200px;
	display: flex;
	align-items: center;
	justify-content: center;
}

.drop-zone:hover {
	border-color: var(--primary);
	background: var(--background-subdued);
}

.drop-zone.drag-over {
	border-color: var(--primary);
	background: var(--primary-alt);
	border-style: solid;
	transform: scale(1.02);
}

.drop-zone.processing {
	cursor: not-allowed;
	opacity: 0.7;
}

.drop-zone-content {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 16px;
}

.drop-icon {
	font-size: 48px;
	color: var(--primary);
	margin-bottom: 8px;
}

.drop-zone h3 {
	margin: 0;
	font-size: 20px;
	font-weight: 600;
	color: var(--foreground-normal);
}

.drop-zone p {
	margin: 0;
	font-size: 16px;
	color: var(--foreground-subdued);
}

.browse-link {
	color: var(--primary);
	font-weight: 500;
}

.supported-formats {
	margin-top: 12px;
	color: var(--foreground-subdued);
}

.file-list {
	width: 100%;
}

.list-header {
	text-align: center;
	margin-bottom: 24px;
}

.list-header h3 {
	margin: 0 0 4px 0;
	font-size: 18px;
	font-weight: 600;
}

.list-header p {
	margin: 0;
	color: var(--foreground-subdued);
}

.files-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
	gap: 16px;
	margin-bottom: 24px;
}

.file-item {
	background: var(--background-subdued);
	border-radius: 8px;
	padding: 16px;
	border: 1px solid var(--border-subdued);
	transition: all 0.3s ease;
	position: relative;
}

.file-item:hover {
	border-color: var(--primary);
	box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.file-item.processing {
	border-color: var(--warning);
	background: rgba(var(--warning-rgb), 0.05);
}

.file-item.completed {
	border-color: var(--success);
	background: rgba(var(--success-rgb), 0.05);
}

.file-item.error {
	border-color: var(--danger);
	background: rgba(var(--danger-rgb), 0.05);
}

.file-thumbnail {
	position: relative;
	width: 100%;
	height: 120px;
	background: var(--background-normal);
	border-radius: 6px;
	overflow: hidden;
	margin-bottom: 12px;
	display: flex;
	align-items: center;
	justify-content: center;
}

.file-thumbnail video {
	width: 100%;
	height: 100%;
	object-fit: cover;
}

.file-thumbnail .v-icon {
	font-size: 32px;
	color: var(--foreground-subdued);
}

.file-overlay {
	position: absolute;
	top: 8px;
	right: 8px;
	width: 24px;
	height: 24px;
	border-radius: 50%;
	background: rgba(0, 0, 0, 0.7);
	display: flex;
	align-items: center;
	justify-content: center;
}

.file-overlay .v-icon {
	font-size: 16px;
	color: white;
}

.file-overlay .spinning {
	animation: spin 1s linear infinite;
}

.file-overlay .success {
	color: var(--success);
}

.file-overlay .error {
	color: var(--danger);
}

@keyframes spin {
	from { transform: rotate(0deg); }
	to { transform: rotate(360deg); }
}

.file-info {
	flex: 1;
}

.file-name {
	font-weight: 600;
	margin-bottom: 4px;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.file-details {
	display: flex;
	gap: 8px;
	font-size: 12px;
	color: var(--foreground-subdued);
	margin-bottom: 8px;
}

.file-details span {
	background: var(--background-normal);
	padding: 2px 6px;
	border-radius: 4px;
}

.processing-status,
.completed-status,
.error-status {
	font-size: 12px;
}

.processing-text,
.completed-text,
.error-text {
	font-weight: 500;
	margin-bottom: 2px;
}

.processing-text {
	color: var(--warning);
}

.completed-text {
	color: var(--success);
}

.error-text {
	color: var(--danger);
}

.ai-systems-status,
.clips-generated,
.error-message {
	color: var(--foreground-subdued);
	font-size: 11px;
}

.file-actions {
	position: absolute;
	top: 12px;
	right: 12px;
	display: flex;
	gap: 4px;
}

.add-more-zone {
	border: 1px dashed var(--border-normal);
	border-radius: 8px;
	padding: 20px;
	text-align: center;
	cursor: pointer;
	transition: all 0.3s ease;
	color: var(--foreground-subdued);
}

.add-more-zone:hover {
	border-color: var(--primary);
	color: var(--primary);
	background: var(--background-subdued);
}

.upload-tips {
	background: var(--background-subdued);
	border-radius: 8px;
	padding: 20px;
	margin-top: 32px;
}

.upload-tips h4 {
	margin: 0 0 12px 0;
	font-size: 16px;
	color: var(--foreground-normal);
}

.upload-tips ul {
	margin: 0;
	padding-left: 20px;
	line-height: 1.6;
}

.upload-tips li {
	margin-bottom: 4px;
	color: var(--foreground-subdued);
}

.ai-systems-preview {
	background: var(--background-normal);
	border-radius: 12px;
	padding: 24px;
	margin-bottom: 32px;
}

.ai-systems-preview h3 {
	margin: 0 0 8px 0;
	font-size: 18px;
	font-weight: 600;
}

.ai-systems-preview p {
	margin: 0 0 20px 0;
	color: var(--foreground-subdued);
}

.ai-systems-grid {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
	gap: 12px;
}

.ai-system-card {
	display: flex;
	align-items: center;
	gap: 12px;
	padding: 12px;
	background: var(--background-subdued);
	border-radius: 6px;
	border: 1px solid var(--border-subdued);
	transition: all 0.3s ease;
}

.ai-system-card.active {
	border-color: var(--primary);
}

.ai-system-card.processing {
	border-color: var(--warning);
	background: rgba(var(--warning-rgb), 0.05);
}

.system-info {
	flex: 1;
}

.system-name {
	font-weight: 500;
	font-size: 13px;
	margin-bottom: 2px;
}

.system-description {
	font-size: 11px;
	color: var(--foreground-subdued);
}

.system-status .v-icon {
	font-size: 16px;
}

.recent-batches {
	background: var(--background-normal);
	border-radius: 12px;
	padding: 24px;
}

.recent-batches h3 {
	margin: 0 0 16px 0;
	font-size: 18px;
	font-weight: 600;
}

.batches-list {
	display: flex;
	flex-direction: column;
	gap: 12px;
}

.batch-item {
	display: flex;
	align-items: center;
	gap: 16px;
	padding: 16px;
	background: var(--background-subdued);
	border-radius: 8px;
	cursor: pointer;
	transition: all 0.3s ease;
}

.batch-item:hover {
	background: var(--background-page);
	box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.batch-info {
	flex: 1;
}

.batch-name {
	font-weight: 500;
	margin-bottom: 2px;
}

.batch-details {
	font-size: 12px;
	color: var(--foreground-subdued);
}

.batch-status {
	display: flex;
	align-items: center;
	gap: 6px;
	font-size: 12px;
	font-weight: 500;
	padding: 4px 8px;
	border-radius: 12px;
	text-transform: uppercase;
}

.batch-status.completed {
	background: rgba(var(--success-rgb), 0.1);
	color: var(--success);
}

.batch-status.processing {
	background: rgba(var(--warning-rgb), 0.1);
	color: var(--warning);
}

.batch-status.failed {
	background: rgba(var(--danger-rgb), 0.1);
	color: var(--danger);
}

.batch-actions {
	display: flex;
	gap: 4px;
}

@media (max-width: 768px) {
	.batch-upload-container {
		padding: 16px;
	}
	
	.upload-section {
		padding: 20px;
	}
	
	.files-grid {
		grid-template-columns: 1fr;
	}
	
	.ai-systems-grid {
		grid-template-columns: 1fr;
	}
	
	.banner-content {
		flex-direction: column;
		text-align: center;
		gap: 12px;
	}
}
</style>
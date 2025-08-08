/**
 * Batch Processing API Endpoints for Directus
 * Handles batch video processing requests and progress monitoring
 */

export default (router, { services, database, getSchema }) => {
	const { ItemsService } = services;

	// Start batch processing
	router.post('/start', async (req, res) => {
		try {
			const { batch_id, video_files } = req.body;

			if (!batch_id || !video_files || !Array.isArray(video_files)) {
				return res.status(400).json({
					error: 'Missing required parameters: batch_id, video_files'
				});
			}

			const schema = await getSchema();

			// Create video processing jobs for each file
			const videoJobsService = new ItemsService('video_processing_jobs', {
				schema,
				accountability: req.accountability
			});

			const videoJobs = await Promise.all(
				video_files.map(async (video, index) => {
					return await videoJobsService.createOne({
						id: `${batch_id}_video_${index}`,
						batch_id: batch_id,
						filename: video.filename,
						file_id: video.id,
						status: 'queued',
						ai_systems_status: JSON.stringify({
							face_emotion: 'pending',
							clip_selection: 'pending',
							video_processing: 'pending',
							pattern_recognition: 'pending',
							orchestration: 'pending'
						}),
						created_at: new Date(),
						updated_at: new Date()
					});
				})
			);

			// Trigger AI processing (this would call your Python orchestration system)
			try {
				// In a real implementation, you would:
				// 1. Call your AI orchestration engine
				// 2. Pass the batch and video information
				// 3. Let it handle the processing pipeline

				console.log(`Starting AI processing for batch ${batch_id} with ${video_files.length} videos`);
				
				// For now, we'll simulate the start of processing
				// In production, this would be something like:
				// await triggerAIProcessing(batch_id, video_files);
				
				// Simulate processing by updating status after a delay
				setTimeout(async () => {
					await simulateProcessing(batch_id, video_files, schema, req.accountability);
				}, 2000);

			} catch (aiError) {
				console.error('AI processing trigger failed:', aiError);
				
				// Update batch status to failed
				const batchService = new ItemsService('batch_processing_jobs', {
					schema,
					accountability: req.accountability
				});
				
				await batchService.updateOne(batch_id, {
					status: 'failed',
					error_message: 'Failed to start AI processing',
					updated_at: new Date()
				});

				return res.status(500).json({
					error: 'Failed to start AI processing',
					details: aiError.message
				});
			}

			res.json({
				success: true,
				message: 'Batch processing started successfully',
				batch_id: batch_id,
				video_jobs: videoJobs.length
			});

		} catch (error) {
			console.error('Batch processing start error:', error);
			res.status(500).json({
				error: 'Failed to start batch processing',
				details: error.message
			});
		}
	});

	// Get batch processing status
	router.get('/status/:batch_id', async (req, res) => {
		try {
			const { batch_id } = req.params;
			const schema = await getSchema();

			// Get batch info
			const batchService = new ItemsService('batch_processing_jobs', {
				schema,
				accountability: req.accountability
			});

			const batch = await batchService.readOne(batch_id);

			// Get video processing jobs
			const videoJobsService = new ItemsService('video_processing_jobs', {
				schema,
				accountability: req.accountability
			});

			const videoJobs = await videoJobsService.readByQuery({
				filter: { batch_id: { _eq: batch_id } }
			});

			// Calculate progress
			const totalVideos = videoJobs.length;
			const completedVideos = videoJobs.filter(job => job.status === 'completed').length;
			const failedVideos = videoJobs.filter(job => job.status === 'failed').length;
			const processingVideos = videoJobs.filter(job => job.status === 'processing').length;

			res.json({
				batch,
				progress: {
					total: totalVideos,
					completed: completedVideos,
					failed: failedVideos,
					processing: processingVideos,
					percentage: totalVideos > 0 ? (completedVideos / totalVideos) * 100 : 0
				},
				video_jobs: videoJobs
			});

		} catch (error) {
			console.error('Status check error:', error);
			res.status(500).json({
				error: 'Failed to get batch status',
				details: error.message
			});
		}
	});

	// Retry failed video
	router.post('/retry-video', async (req, res) => {
		try {
			const { batch_id, video_id } = req.body;
			const schema = await getSchema();

			const videoJobsService = new ItemsService('video_processing_jobs', {
				schema,
				accountability: req.accountability
			});

			// Find the video job
			const videoJobs = await videoJobsService.readByQuery({
				filter: { 
					batch_id: { _eq: batch_id },
					file_id: { _eq: video_id }
				}
			});

			if (videoJobs.length === 0) {
				return res.status(404).json({
					error: 'Video job not found'
				});
			}

			const videoJob = videoJobs[0];

			// Reset the job status
			await videoJobsService.updateOne(videoJob.id, {
				status: 'queued',
				error_message: null,
				ai_systems_status: JSON.stringify({
					face_emotion: 'pending',
					clip_selection: 'pending',
					video_processing: 'pending',
					pattern_recognition: 'pending',
					orchestration: 'pending'
				}),
				updated_at: new Date()
			});

			// Trigger retry processing
			setTimeout(async () => {
				await simulateVideoProcessing(videoJob.id, schema, req.accountability);
			}, 1000);

			res.json({
				success: true,
				message: 'Video retry started'
			});

		} catch (error) {
			console.error('Retry video error:', error);
			res.status(500).json({
				error: 'Failed to retry video processing',
				details: error.message
			});
		}
	});

	// Cancel batch processing
	router.post('/cancel/:batch_id', async (req, res) => {
		try {
			const { batch_id } = req.params;
			const schema = await getSchema();

			// Update batch status
			const batchService = new ItemsService('batch_processing_jobs', {
				schema,
				accountability: req.accountability
			});

			await batchService.updateOne(batch_id, {
				status: 'cancelled',
				updated_at: new Date()
			});

			// Update video jobs
			const videoJobsService = new ItemsService('video_processing_jobs', {
				schema,
				accountability: req.accountability
			});

			const videoJobs = await videoJobsService.readByQuery({
				filter: { batch_id: { _eq: batch_id } }
			});

			// Cancel processing videos
			for (const job of videoJobs) {
				if (job.status === 'processing' || job.status === 'queued') {
					await videoJobsService.updateOne(job.id, {
						status: 'cancelled',
						updated_at: new Date()
					});
				}
			}

			res.json({
				success: true,
				message: 'Batch processing cancelled'
			});

		} catch (error) {
			console.error('Cancel batch error:', error);
			res.status(500).json({
				error: 'Failed to cancel batch processing',
				details: error.message
			});
		}
	});

	// Get system health for monitoring
	router.get('/system-health', async (req, res) => {
		try {
			// This would integrate with your resource monitoring system
			// For now, return mock data
			res.json({
				status: 'healthy',
				ai_systems: {
					face_emotion: { status: 'online', queue_length: 2, avg_processing_time: 45 },
					clip_selection: { status: 'online', queue_length: 1, avg_processing_time: 32 },
					video_processing: { status: 'online', queue_length: 0, avg_processing_time: 78 },
					pattern_recognition: { status: 'online', queue_length: 3, avg_processing_time: 56 },
					orchestration: { status: 'online', queue_length: 1, avg_processing_time: 12 }
				},
				resources: {
					cpu_percent: 65.4,
					memory_percent: 72.1,
					gpu_utilization: [78.5, 82.3],
					active_batches: 2
				},
				performance: {
					avg_batch_processing_time: 180, // seconds
					success_rate: 94.2,
					total_videos_processed_today: 147
				}
			});

		} catch (error) {
			console.error('System health error:', error);
			res.status(500).json({
				error: 'Failed to get system health',
				details: error.message
			});
		}
	});
};

// Simulation functions for testing
async function simulateProcessing(batch_id, video_files, schema, accountability) {
	const { ItemsService } = require('@directus/api').services;
	
	const batchService = new ItemsService('batch_processing_jobs', {
		schema,
		accountability
	});

	const videoJobsService = new ItemsService('video_processing_jobs', {
		schema,
		accountability
	});

	const clipsService = new ItemsService('clips', {
		schema,
		accountability
	});

	try {
		// Get all video jobs for this batch
		const videoJobs = await videoJobsService.readByQuery({
			filter: { batch_id: { _eq: batch_id } }
		});

		// Process each video with simulated delay
		for (let i = 0; i < videoJobs.length; i++) {
			const job = videoJobs[i];
			
			// Start processing
			await videoJobsService.updateOne(job.id, {
				status: 'processing',
				updated_at: new Date()
			});

			// Simulate AI systems processing (5-15 seconds per system)
			const aiSystems = ['face_emotion', 'clip_selection', 'video_processing', 'pattern_recognition', 'orchestration'];
			const aiStatus = {};

			for (const system of aiSystems) {
				// Random processing time between 2-8 seconds
				const processingTime = Math.random() * 6000 + 2000;
				
				await new Promise(resolve => setTimeout(resolve, processingTime));
				
				// 95% success rate for simulation
				const success = Math.random() > 0.05;
				aiStatus[system] = success ? 'completed' : 'failed';

				// Update AI systems status
				await videoJobsService.updateOne(job.id, {
					ai_systems_status: JSON.stringify(aiStatus),
					updated_at: new Date()
				});
			}

			// Check if all systems completed successfully
			const allCompleted = Object.values(aiStatus).every(status => status === 'completed');
			
			if (allCompleted) {
				// Generate mock clips
				const clipCount = Math.floor(Math.random() * 4) + 2; // 2-5 clips
				
				for (let c = 0; c < clipCount; c++) {
					await clipsService.createOne({
						id: `${job.id}_clip_${c}`,
						video_id: job.id,
						batch_id: batch_id,
						filename: `${job.filename.replace('.mp4', '')}_clip_${c + 1}.mp4`,
						start_time: Math.random() * 120, // Random start time
						end_time: Math.random() * 30 + 15, // 15-45 second clips
						duration: Math.random() * 30 + 15,
						viral_score: Math.random() * 0.4 + 0.6, // 0.6-1.0
						platform: ['tiktok', 'youtube', 'instagram'][c % 3],
						created_at: new Date()
					});
				}

				await videoJobsService.updateOne(job.id, {
					status: 'completed',
					clips_generated: clipCount,
					updated_at: new Date()
				});
			} else {
				await videoJobsService.updateOne(job.id, {
					status: 'failed',
					error_message: 'One or more AI systems failed to process the video',
					updated_at: new Date()
				});
			}
		}

		// Update batch completion
		const finalVideoJobs = await videoJobsService.readByQuery({
			filter: { batch_id: { _eq: batch_id } }
		});

		const completedCount = finalVideoJobs.filter(job => job.status === 'completed').length;
		const failedCount = finalVideoJobs.filter(job => job.status === 'failed').length;

		await batchService.updateOne(batch_id, {
			status: failedCount === 0 ? 'completed' : 'partially_completed',
			processed_videos: completedCount,
			failed_videos: failedCount,
			updated_at: new Date()
		});

		console.log(`Batch ${batch_id} processing completed: ${completedCount} successful, ${failedCount} failed`);

	} catch (error) {
		console.error('Simulation error:', error);
		
		// Mark batch as failed
		await batchService.updateOne(batch_id, {
			status: 'failed',
			error_message: 'Processing simulation failed',
			updated_at: new Date()
		});
	}
}

async function simulateVideoProcessing(job_id, schema, accountability) {
	const { ItemsService } = require('@directus/api').services;
	
	const videoJobsService = new ItemsService('video_processing_jobs', {
		schema,
		accountability
	});

	const clipsService = new ItemsService('clips', {
		schema,
		accountability
	});

	try {
		const job = await videoJobsService.readOne(job_id);

		// Start processing
		await videoJobsService.updateOne(job_id, {
			status: 'processing',
			updated_at: new Date()
		});

		// Simulate processing time (10-30 seconds)
		const processingTime = Math.random() * 20000 + 10000;
		await new Promise(resolve => setTimeout(resolve, processingTime));

		// 90% success rate for retries
		const success = Math.random() > 0.1;

		if (success) {
			// Generate clips
			const clipCount = Math.floor(Math.random() * 4) + 2;
			
			for (let c = 0; c < clipCount; c++) {
				await clipsService.createOne({
					id: `${job_id}_clip_${c}`,
					video_id: job_id,
					batch_id: job.batch_id,
					filename: `${job.filename.replace('.mp4', '')}_retry_clip_${c + 1}.mp4`,
					start_time: Math.random() * 120,
					end_time: Math.random() * 30 + 15,
					duration: Math.random() * 30 + 15,
					viral_score: Math.random() * 0.4 + 0.6,
					platform: ['tiktok', 'youtube', 'instagram'][c % 3],
					created_at: new Date()
				});
			}

			await videoJobsService.updateOne(job_id, {
				status: 'completed',
				clips_generated: clipCount,
				ai_systems_status: JSON.stringify({
					face_emotion: 'completed',
					clip_selection: 'completed',
					video_processing: 'completed',
					pattern_recognition: 'completed',
					orchestration: 'completed'
				}),
				updated_at: new Date()
			});
		} else {
			await videoJobsService.updateOne(job_id, {
				status: 'failed',
				error_message: 'Retry processing failed',
				updated_at: new Date()
			});
		}

	} catch (error) {
		console.error('Video retry simulation error:', error);
		
		await videoJobsService.updateOne(job_id, {
			status: 'failed',
			error_message: 'Retry simulation failed',
			updated_at: new Date()
		});
	}
}
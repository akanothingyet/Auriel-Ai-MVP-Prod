// Video Processing Trigger Endpoint
// Handles triggering the 52 AI systems for video processing

export default (router, { services, exceptions, database, logger }) => {
    const { ItemsService } = services;
    const { InvalidPayloadException, ForbiddenException } = exceptions;

    // Trigger video processing for the full AI pipeline
    router.post('/trigger-processing', async (req, res) => {
        try {
            const { video_id, processing_config = {} } = req.body;

            if (!video_id) {
                throw new InvalidPayloadException('video_id is required');
            }

            // Get video details
            const videosService = new ItemsService('videos', { database, schema: req.schema });
            const video = await videosService.readOne(video_id);

            if (!video) {
                throw new InvalidPayloadException('Video not found');
            }

            // Create processing job
            const jobsService = new ItemsService('video_processing_jobs', { database, schema: req.schema });
            
            const defaultConfig = {
                platforms: ['youtube', 'tiktok', 'instagram'],
                enable_progress_tracking: true,
                max_clips: 10,
                min_clip_duration: 15,
                max_clip_duration: 90,
                quality_threshold: 0.7
            };

            const jobData = {
                video_id: video_id,
                job_type: 'full_analysis',
                systems_requested: await getAllActiveSystemNames(database),
                platforms_target: processing_config.platforms || defaultConfig.platforms,
                processing_config: { ...defaultConfig, ...processing_config },
                status: 'pending',
                progress_percentage: 0,
                current_step: 'Initializing AI systems...',
                started_at: new Date()
            };

            const job = await jobsService.createOne(jobData);

            // Update video status
            await videosService.updateOne(video_id, {
                status: 'processing',
                processing_triggered_at: new Date(),
                upload_status: 'processing'
            });

            // Trigger the AI orchestration service
            try {
                await triggerAIOrchestration(video, job, processing_config);
                logger.info(`Processing triggered for video ${video_id}, job ${job.id}`);
            } catch (orchestrationError) {
                logger.error('Failed to trigger AI orchestration:', orchestrationError);
                
                // Update job status to failed
                await jobsService.updateOne(job.id, {
                    status: 'failed',
                    error_message: orchestrationError.message,
                    completed_at: new Date()
                });

                // Update video status
                await videosService.updateOne(video_id, {
                    status: 'failed',
                    upload_status: 'failed'
                });

                throw orchestrationError;
            }

            res.json({
                success: true,
                job_id: job.id,
                message: 'Video processing started successfully',
                estimated_time_minutes: 5,
                systems_count: jobData.systems_requested.length
            });

        } catch (error) {
            logger.error('Video processing trigger error:', error);
            res.status(400).json({
                success: false,
                error: error.message
            });
        }
    });

    // Get processing status for a video
    router.get('/status/:video_id', async (req, res) => {
        try {
            const { video_id } = req.params;

            // Use the view we created for complete status
            const result = await database.raw(`
                SELECT * FROM video_workflow_status 
                WHERE video_id = ?
            `, [video_id]);

            if (result.rows.length === 0) {
                throw new InvalidPayloadException('Video not found');
            }

            const status = result.rows[0];
            
            // Get clips for this video
            const clipsService = new ItemsService('video_clips', { database, schema: req.schema });
            const clips = await clipsService.readByQuery({
                filter: { video_id: { _eq: video_id } },
                sort: ['-viral_score'],
                limit: -1
            });

            res.json({
                success: true,
                video: status,
                clips: clips,
                total_clips: clips.length,
                processing_complete: status.job_status === 'completed' || status.processing_status === 'processing_complete'
            });

        } catch (error) {
            logger.error('Status check error:', error);
            res.status(400).json({
                success: false,
                error: error.message
            });
        }
    });

    // Get all available clips for a video with filtering options
    router.get('/clips/:video_id', async (req, res) => {
        try {
            const { video_id } = req.params;
            const { 
                min_viral_score = 0.5, 
                platform = null, 
                limit = 20,
                sort = '-viral_score'
            } = req.query;

            const clipsService = new ItemsService('video_clips', { database, schema: req.schema });
            
            let filter = { video_id: { _eq: video_id } };
            
            // Add viral score filter
            if (min_viral_score > 0) {
                filter.viral_score = { _gte: parseFloat(min_viral_score) };
            }

            // Add platform-specific scoring
            if (platform) {
                const platformScoreField = `${platform}_score`;
                filter[platformScoreField] = { _gte: 0.5 };
            }

            const clips = await clipsService.readByQuery({
                filter: filter,
                sort: [sort],
                limit: parseInt(limit)
            });

            res.json({
                success: true,
                clips: clips,
                total: clips.length,
                filters_applied: {
                    min_viral_score: min_viral_score,
                    platform: platform
                }
            });

        } catch (error) {
            logger.error('Clips retrieval error:', error);
            res.status(400).json({
                success: false,
                error: error.message
            });
        }
    });

    // Update clip rating and feedback
    router.patch('/clips/:clip_id/feedback', async (req, res) => {
        try {
            const { clip_id } = req.params;
            const { rating, feedback } = req.body;

            const clipsService = new ItemsService('video_clips', { database, schema: req.schema });
            
            const updateData = {};
            if (rating !== undefined) {
                if (rating < 1 || rating > 5) {
                    throw new InvalidPayloadException('Rating must be between 1 and 5');
                }
                updateData.user_rating = rating;
            }
            
            if (feedback !== undefined) {
                updateData.user_feedback = feedback;
            }

            updateData.updated_at = new Date();

            await clipsService.updateOne(clip_id, updateData);

            res.json({
                success: true,
                message: 'Clip feedback updated successfully'
            });

        } catch (error) {
            logger.error('Clip feedback error:', error);
            res.status(400).json({
                success: false,
                error: error.message
            });
        }
    });

    // Helper function to get all active AI system names
    async function getAllActiveSystemNames(database) {
        const result = await database.raw(`
            SELECT system_name 
            FROM ai_systems_registry 
            WHERE is_active = true 
            ORDER BY processing_order
        `);
        
        return result.rows.map(row => row.system_name);
    }

    // Helper function to trigger AI orchestration service
    async function triggerAIOrchestration(video, job, config) {
        const fetch = (await import('node-fetch')).default;
        
        const orchestrationUrl = process.env.AI_ORCHESTRATION_URL || 'http://ai-orchestration:8001';
        const endpoint = `${orchestrationUrl}/ai/orchestration/process-video`;
        
        const payload = {
            video_id: video.id,
            video_path: video.storage_path || video.file_path,
            job_id: job.id,
            platform_target: config.platforms?.[0] || 'youtube',
            systems_required: job.systems_requested,
            processing_config: job.processing_config
        };

        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`AI Orchestration failed: ${response.status} - ${errorText}`);
        }

        return await response.json();
    }
};
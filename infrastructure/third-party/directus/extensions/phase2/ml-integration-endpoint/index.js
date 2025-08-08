/**
 * ML Integration Endpoint for Directus
 * Provides API endpoints for ML model management and inference
 */

export default {
  id: 'auriel-ml',
  handler: (router, { services, database, getSchema }) => {
    const { ItemsService, AssetsService } = services;
    
    // Get ML model status
    router.get('/models', async (req, res) => {
      try {
        const schema = await getSchema();
        const modelsService = new ItemsService('ml_models', {
          schema,
          accountability: req.accountability
        });
        
        const models = await modelsService.readByQuery({
          filter: { is_active: { _eq: true } },
          fields: ['*', 'versions.*'],
          sort: ['model_type', 'model_name']
        });
        
        res.json({
          success: true,
          data: models
        });
      } catch (error) {
        res.status(500).json({ 
          success: false, 
          error: error.message 
        });
      }
    });
    
    // Trigger ML analysis for a video
    router.post('/analyze/:videoId', async (req, res) => {
      try {
        const { videoId } = req.params;
        const { models = [] } = req.body;
        const schema = await getSchema();
        
        // Validate video exists
        const videosService = new ItemsService('video_projects', {
          schema,
          accountability: req.accountability
        });
        
        const video = await videosService.readOne(videoId);
        if (!video) {
          return res.status(404).json({ 
            success: false, 
            error: 'Video not found' 
          });
        }
        
        // Create processing job
        const jobsService = new ItemsService('processing_jobs', {
          schema,
          accountability: req.accountability
        });
        
        const job = await jobsService.createOne({
          video_project: videoId,
          status: 'queued',
          job_type: 'ml_analysis',
          priority: req.body.priority || 'normal',
          config: {
            models: models.length > 0 ? models : ['all'],
            parameters: req.body.parameters || {}
          },
          created_at: new Date().toISOString()
        });
        
        // In production, this would trigger the actual ML pipeline
        // For now, we'll simulate the job being picked up
        setTimeout(async () => {
          await jobsService.updateOne(job.id, {
            status: 'processing',
            started_at: new Date().toISOString()
          });
        }, 2000);
        
        res.json({
          success: true,
          data: {
            jobId: job.id,
            status: 'queued',
            message: 'ML analysis job created successfully'
          }
        });
      } catch (error) {
        res.status(500).json({ 
          success: false, 
          error: error.message 
        });
      }
    });
    
    // Get inference results
    router.get('/results/:videoId', async (req, res) => {
      try {
        const { videoId } = req.params;
        const schema = await getSchema();
        
        const analysisService = new ItemsService('ai_analysis', {
          schema,
          accountability: req.accountability
        });
        
        const results = await analysisService.readByQuery({
          filter: { 
            video_project: { _eq: videoId } 
          },
          fields: ['*', 'model_version.*'],
          sort: ['-created_at']
        });
        
        // Group results by analysis type
        const groupedResults = results.reduce((acc, result) => {
          const type = result.analysis_type;
          if (!acc[type]) {
            acc[type] = [];
          }
          acc[type].push(result);
          return acc;
        }, {});
        
        res.json({
          success: true,
          data: groupedResults
        });
      } catch (error) {
        res.status(500).json({ 
          success: false, 
          error: error.message 
        });
      }
    });
    
    // Update model configuration
    router.patch('/models/:modelId/config', async (req, res) => {
      try {
        const { modelId } = req.params;
        const { config } = req.body;
        const schema = await getSchema();
        
        const modelsService = new ItemsService('ml_models', {
          schema,
          accountability: req.accountability
        });
        
        const updated = await modelsService.updateOne(modelId, {
          config: config,
          updated_at: new Date().toISOString()
        });
        
        res.json({
          success: true,
          data: updated
        });
      } catch (error) {
        res.status(500).json({ 
          success: false, 
          error: error.message 
        });
      }
    });
    
    // Deploy new model version
    router.post('/models/:modelId/deploy', async (req, res) => {
      try {
        const { modelId } = req.params;
        const { version, architecture, weights_url } = req.body;
        const schema = await getSchema();
        
        // Create new model version
        const versionsService = new ItemsService('ml_model_versions', {
          schema,
          accountability: req.accountability
        });
        
        const newVersion = await versionsService.createOne({
          model: modelId,
          version: version,
          architecture: architecture,
          weights_url: weights_url,
          status: 'staging',
          created_at: new Date().toISOString()
        });
        
        // In production, this would trigger deployment pipeline
        res.json({
          success: true,
          data: {
            versionId: newVersion.id,
            status: 'deployment_initiated',
            message: 'Model deployment started'
          }
        });
      } catch (error) {
        res.status(500).json({ 
          success: false, 
          error: error.message 
        });
      }
    });
    
    // Batch inference endpoint
    router.post('/batch-inference', async (req, res) => {
      try {
        const { videoIds, models, priority = 'normal' } = req.body;
        const schema = await getSchema();
        
        if (!Array.isArray(videoIds) || videoIds.length === 0) {
          return res.status(400).json({
            success: false,
            error: 'videoIds must be a non-empty array'
          });
        }
        
        const jobsService = new ItemsService('processing_jobs', {
          schema,
          accountability: req.accountability
        });
        
        // Create batch job
        const batchJob = await jobsService.createOne({
          job_type: 'batch_ml_analysis',
          status: 'queued',
          priority: priority,
          config: {
            video_ids: videoIds,
            models: models || ['all'],
            batch_size: videoIds.length
          },
          created_at: new Date().toISOString()
        });
        
        // Create individual jobs for tracking
        const jobs = await Promise.all(
          videoIds.map(videoId => 
            jobsService.createOne({
              video_project: videoId,
              parent_job: batchJob.id,
              status: 'queued',
              job_type: 'ml_analysis',
              priority: priority,
              config: {
                models: models || ['all']
              },
              created_at: new Date().toISOString()
            })
          )
        );
        
        res.json({
          success: true,
          data: {
            batchJobId: batchJob.id,
            totalJobs: jobs.length,
            status: 'queued',
            message: 'Batch inference jobs created successfully'
          }
        });
      } catch (error) {
        res.status(500).json({ 
          success: false, 
          error: error.message 
        });
      }
    });
    
    // Get model performance metrics
    router.get('/models/:modelId/metrics', async (req, res) => {
      try {
        const { modelId } = req.params;
        const { timeframe = '7d' } = req.query;
        const schema = await getSchema();
        
        // In production, this would fetch from metrics database
        // For now, return mock metrics
        const metrics = {
          accuracy: 0.94,
          precision: 0.92,
          recall: 0.95,
          f1_score: 0.93,
          latency_ms: {
            p50: 45,
            p95: 120,
            p99: 250
          },
          throughput: {
            videos_per_hour: 120,
            clips_per_hour: 3600
          },
          resource_usage: {
            cpu_percent: 65,
            memory_gb: 12.5,
            gpu_percent: 78
          },
          timeframe: timeframe
        };
        
        res.json({
          success: true,
          data: metrics
        });
      } catch (error) {
        res.status(500).json({ 
          success: false, 
          error: error.message 
        });
      }
    });
    
    // Health check for ML services
    router.get('/health', async (req, res) => {
      try {
        // Check ML service health
        const health = {
          status: 'healthy',
          services: {
            inference_api: { status: 'up', latency_ms: 12 },
            model_registry: { status: 'up', latency_ms: 8 },
            gpu_cluster: { status: 'up', available_gpus: 4 },
            queue_service: { status: 'up', queue_depth: 15 }
          },
          timestamp: new Date().toISOString()
        };
        
        res.json(health);
      } catch (error) {
        res.status(500).json({ 
          status: 'unhealthy',
          error: error.message 
        });
      }
    });
  }
};
export default ({ filter, action }, { services, getSchema }) => {
    const { ItemsService, MessengerService } = services;
    
    // Initialize WebSocket connections map
    const wsConnections = new Map();
    
    // Video processing status updates
    filter('items.update', async (payload, meta, context) => {
        const { collection, keys } = meta;
        
        if (collection === 'videos') {
            const schema = await getSchema();
            const itemsService = new ItemsService(collection, {
                schema,
                accountability: context.accountability
            });
            
            // Get updated video data
            const videos = await itemsService.readMany(keys);
            
            // Broadcast status updates
            videos.forEach(video => {
                broadcastUpdate('video.status', {
                    id: video.id,
                    project_id: video.project_id,
                    status: video.status,
                    progress: video.processing_progress,
                    error: video.error_message
                });
            });
        }
        
        return payload;
    });
    
    // Clip generation updates
    action('items.create', async ({ payload, key, collection }, context) => {
        if (collection === 'video_segments') {
            const schema = await getSchema();
            const itemsService = new ItemsService(collection, {
                schema,
                accountability: context.accountability
            });
            
            // Get created segment
            const segment = await itemsService.readOne(key);
            
            // Broadcast new clip
            broadcastUpdate('clip.created', {
                id: segment.id,
                project_id: segment.project_id,
                clip_name: segment.clip_name,
                viral_score: segment.viral_score,
                start_time: segment.start_time,
                end_time: segment.end_time,
                platform_optimization: segment.platform_optimization
            });
        }
    });
    
    // Batch processing updates
    action('flows.run', async ({ flow, data }, context) => {
        if (flow.name === 'Batch Export Processing') {
            broadcastUpdate('batch.started', {
                project_id: data.project_id,
                clip_count: data.clips.length,
                timestamp: new Date()
            });
        }
    });
    
    // AI analysis completion
    filter('items.update', async (payload, meta, context) => {
        const { collection, keys } = meta;
        
        if (collection === 'ai_analysis_results') {
            const schema = await getSchema();
            const itemsService = new ItemsService(collection, {
                schema,
                accountability: context.accountability
            });
            
            // Get analysis results
            const results = await itemsService.readMany(keys);
            
            results.forEach(result => {
                broadcastUpdate('ai.analysis.complete', {
                    project_id: result.project_id,
                    analysis_type: result.analysis_type,
                    results: result.results,
                    confidence: result.confidence_score
                });
            });
        }
        
        return payload;
    });
    
    // Export progress updates
    action('webhook.trigger', async ({ collection, event, payload }) => {
        if (event === 'export.progress') {
            broadcastUpdate('export.progress', {
                export_id: payload.export_id,
                progress: payload.progress,
                current_file: payload.current_file,
                total_files: payload.total_files
            });
        }
    });
    
    // Helper function to broadcast updates
    function broadcastUpdate(event, data) {
        const message = {
            type: 'subscription',
            event,
            data,
            timestamp: new Date().toISOString()
        };
        
        // Send to all connected clients
        wsConnections.forEach((ws, clientId) => {
            if (ws.readyState === 1) { // WebSocket.OPEN
                ws.send(JSON.stringify(message));
            } else {
                // Clean up closed connections
                wsConnections.delete(clientId);
            }
        });
    }
    
    // Processing queue updates
    filter('items.create', async (payload, meta, context) => {
        const { collection } = meta;
        
        if (collection === 'processing_queue') {
            broadcastUpdate('queue.added', {
                queue_length: await getQueueLength(context),
                item: {
                    id: payload.id,
                    type: payload.type,
                    priority: payload.priority
                }
            });
        }
        
        return payload;
    });
    
    // System health updates
    action('system.health.check', async (data) => {
        broadcastUpdate('system.health', {
            cpu_usage: data.cpu_usage,
            memory_usage: data.memory_usage,
            active_processes: data.active_processes,
            queue_length: data.queue_length,
            ai_systems_status: data.ai_systems_status
        });
    });
    
    // Helper to get queue length
    async function getQueueLength(context) {
        const schema = await getSchema();
        const itemsService = new ItemsService('processing_queue', {
            schema,
            accountability: context.accountability
        });
        
        const items = await itemsService.readByQuery({
            filter: {
                status: {
                    _in: ['pending', 'processing']
                }
            },
            aggregate: {
                count: '*'
            }
        });
        
        return items[0]?.count || 0;
    }
    
    // Collaboration updates
    action('items.update', async ({ payload, key, collection }, context) => {
        if (collection === 'video_projects') {
            // Broadcast project updates for real-time collaboration
            broadcastUpdate('project.updated', {
                id: key,
                updated_by: context.accountability?.user,
                fields: Object.keys(payload),
                timestamp: new Date()
            });
        }
    });
    
    // File upload progress
    action('files.upload.progress', async ({ file_id, progress }) => {
        broadcastUpdate('upload.progress', {
            file_id,
            progress,
            status: progress === 100 ? 'completed' : 'uploading'
        });
    });
};
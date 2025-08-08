// Clip Export Endpoint
// Handles exporting video clips in various formats and saving to file library

import { exec } from 'child_process';
import path from 'path';
import fs from 'fs';
import { v4 as uuidv4 } from 'uuid';

export default (router, { services, exceptions, database, logger }) => {
    const { ItemsService, FilesService } = services;
    const { InvalidPayloadException, ForbiddenException } = exceptions;

    // Export a clip in specified format and save to file library
    router.post('/export', async (req, res) => {
        try {
            const { 
                clip_id, 
                format = 'mp4', 
                quality = 'high',
                start_time,
                end_time,
                save_to_library = true
            } = req.body;

            if (!clip_id) {
                throw new InvalidPayloadException('clip_id is required');
            }

            // Get clip details
            const clipsService = new ItemsService('clips', { database, schema: req.schema });
            const clip = await clipsService.readOne(clip_id);

            if (!clip) {
                throw new InvalidPayloadException('Clip not found');
            }

            // Get source video file from files collection
            const filesService = new FilesService({ database, schema: req.schema });
            
            // Find the source video file
            const files = await filesService.readByQuery({
                filter: {
                    filename_download: {
                        _contains: "Iowa Bar"
                    },
                    type: {
                        _starts_with: "video/"
                    }
                },
                limit: 1
            });

            if (!files || files.length === 0) {
                throw new InvalidPayloadException('Source video file not found in file library');
            }

            const sourceFile = files[0];
            const sourceFilePath = path.join(process.env.STORAGE_LOCATIONS || './uploads', sourceFile.filename_disk);

            // Generate clip file details
            const clipFileName = `${clip.title?.toLowerCase().replace(/[^a-z0-9]/g, '_') || 'clip'}_${clip.platform}_${Date.now()}.${format}`;
            const clipFileId = uuidv4();
            const clipFilePath = path.join(process.env.STORAGE_LOCATIONS || './uploads', `${clipFileId}.${format}`);

            // Quality settings
            const qualitySettings = {
                high: { scale: '1920:1080', crf: '18', preset: 'medium' },
                medium: { scale: '1280:720', crf: '23', preset: 'fast' },
                low: { scale: '854:480', crf: '28', preset: 'fast' }
            };

            const settings = qualitySettings[quality] || qualitySettings.medium;
            const actualStartTime = start_time || clip.start_time;
            const actualEndTime = end_time || clip.end_time;
            const duration = actualEndTime - actualStartTime;

            // FFmpeg command for clip extraction
            const ffmpegCommand = [
                'ffmpeg',
                '-i', `"${sourceFilePath}"`,
                '-ss', actualStartTime.toString(),
                '-t', duration.toString(),
                '-vf', `scale=${settings.scale}:force_original_aspect_ratio=decrease`,
                '-c:v', 'libx264',
                '-preset', settings.preset,
                '-crf', settings.crf,
                '-c:a', 'aac',
                '-b:a', '128k',
                '-movflags', '+faststart',
                '-y',
                `"${clipFilePath}"`
            ].join(' ');

            logger.info(`Executing FFmpeg command: ${ffmpegCommand}`);

            // Execute FFmpeg command
            const ffmpegResult = await new Promise((resolve, reject) => {
                exec(ffmpegCommand, { timeout: 300000 }, (error, stdout, stderr) => {
                    if (error) {
                        logger.error(`FFmpeg error: ${error.message}`);
                        logger.error(`FFmpeg stderr: ${stderr}`);
                        reject(error);
                    } else {
                        logger.info(`FFmpeg completed successfully`);
                        logger.info(`FFmpeg stdout: ${stdout}`);
                        resolve({ stdout, stderr });
                    }
                });
            });

            if (save_to_library && fs.existsSync(clipFilePath)) {
                // Get file stats
                const stats = fs.statSync(clipFilePath);
                
                // Create file record in Directus
                const newFile = await filesService.createOne({
                    id: clipFileId,
                    storage: 'local',
                    filename_disk: `${clipFileId}.${format}`,
                    filename_download: clipFileName,
                    title: `${clip.title} (${clip.platform.toUpperCase()})`,
                    type: `video/${format}`,
                    filesize: stats.size,
                    folder: null,
                    description: `AI-generated clip: ${clip.description || ''}`,
                    tags: [clip.platform, 'ai-generated', 'clip', 'viral-content'],
                    metadata: {
                        clip_id: clip_id,
                        source_video_id: sourceFile.id,
                        start_time: actualStartTime,
                        end_time: actualEndTime,
                        duration: duration,
                        viral_score: clip.viral_score,
                        platform: clip.platform,
                        quality: quality,
                        generated_at: new Date().toISOString()
                    }
                });

                // Update clip record with file reference
                await clipsService.updateOne(clip_id, {
                    export_file_id: clipFileId,
                    storage_url: `/assets/${clipFileId}`,
                    export_settings: {
                        format: format,
                        quality: quality,
                        resolution: settings.scale,
                        exported_at: new Date().toISOString()
                    }
                });

                logger.info(`Clip exported and saved to file library: ${clipFileId}`);

                res.json({
                    success: true,
                    message: 'Clip exported successfully and saved to file library',
                    clip_file: {
                        id: clipFileId,
                        filename: clipFileName,
                        download_url: `/assets/${clipFileId}`,
                        size_mb: (stats.size / 1024 / 1024).toFixed(2),
                        duration: duration,
                        quality: quality
                    },
                    clip_data: {
                        clip_id: clip_id,
                        title: clip.title,
                        platform: clip.platform,
                        viral_score: clip.viral_score,
                        start_time: actualStartTime,
                        end_time: actualEndTime
                    },
                    ffmpeg_result: {
                        command: ffmpegCommand,
                        success: true
                    }
                });
            } else {
                // File creation failed
                throw new Error('Failed to create clip file');
            }

        } catch (error) {
            logger.error('Clip export error:', error);
            res.status(500).json({
                success: false,
                error: error.message,
                details: error.stack
            });
        }
    });

    // Get export history for a clip
    router.get('/history/:clip_id', async (req, res) => {
        try {
            const { clip_id } = req.params;

            // In a full implementation, this would return export history from a logs table
            res.json({
                success: true,
                clip_id: clip_id,
                export_history: [],
                message: 'Export history feature coming soon'
            });

        } catch (error) {
            logger.error('Export history error:', error);
            res.status(400).json({
                success: false,
                error: error.message
            });
        }
    });

    // Bulk export multiple clips
    router.post('/bulk-export', async (req, res) => {
        try {
            const { clip_ids, format = 'mp4', quality = 'high' } = req.body;

            if (!clip_ids || !Array.isArray(clip_ids) || clip_ids.length === 0) {
                throw new InvalidPayloadException('clip_ids array is required');
            }

            const clipsService = new ItemsService('clips', { database, schema: req.schema });
            const clips = await clipsService.readMany(clip_ids);

            const exportJobs = clips.map(clip => ({
                clip_id: clip.id,
                title: clip.title,
                platform: clip.platform,
                duration: clip.duration_seconds,
                viral_score: clip.viral_score,
                export_filename: `${clip.title || 'clip'}_${clip.platform}.${format}`,
                start_time: clip.start_time,
                end_time: clip.end_time
            }));

            logger.info(`Bulk export requested for ${clip_ids.length} clips`);

            res.json({
                success: true,
                message: `Bulk export prepared for ${clip_ids.length} clips`,
                clips: exportJobs,
                instructions: {
                    description: 'Use the individual clip timestamps to extract from the original video files',
                    recommended_workflow: [
                        '1. Download original video files',
                        '2. Use video editing software or FFmpeg',
                        '3. Extract each clip using the provided timestamps',
                        '4. Export in the specified format and quality'
                    ]
                }
            });

        } catch (error) {
            logger.error('Bulk export error:', error);
            res.status(400).json({
                success: false,
                error: error.message
            });
        }
    });

    // Helper function to format timestamps for video editors
    function formatTimestamp(seconds) {
        const hrs = Math.floor(seconds / 3600);
        const mins = Math.floor((seconds % 3600) / 60);
        const secs = Math.floor(seconds % 60);
        const ms = Math.floor((seconds % 1) * 1000);
        
        return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(3, '0')}`;
    }
};
/**
 * Directus Batch Export Endpoint
 * Provides comprehensive export functionality for batch processed video clips
 * with organized folder structure and platform-specific formatting
 */

const path = require('path');
const fs = require('fs').promises;
const JSZip = require('jszip');
const ExportTracker = require('./utils/export-tracker');
const FolderOrganizer = require('./exporters/folder-organizer');
const PlatformFormatter = require('./exporters/platform-formatter');
const ZipCreator = require('./exporters/zip-creator');

module.exports = function registerEndpoint(router, { services, exceptions, database, logger }) {
    const { ItemsService, FilesService } = services;
    const { ServiceUnavailableException, ForbiddenException } = exceptions;

    // Initialize export components
    const exportTracker = new ExportTracker(database, logger);
    const folderOrganizer = new FolderOrganizer(logger);
    const platformFormatter = new PlatformFormatter(logger);
    const zipCreator = new ZipCreator(logger);

    /**
     * GET /batch-export/status/:batchId
     * Get export status for a specific batch
     */
    router.get('/status/:batchId', async (req, res) => {
        try {
            const { batchId } = req.params;
            const { accountability } = req;

            // Check user permissions
            if (!accountability?.user) {
                throw new ForbiddenException('Authentication required');
            }

            const exportStatus = await exportTracker.getExportStatus(batchId, accountability.user);
            
            res.json({
                success: true,
                data: exportStatus
            });
        } catch (error) {
            logger.error('Export status error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    });

    /**
     * POST /batch-export/create/:batchId
     * Create a new export for a batch with specified configuration
     */
    router.post('/create/:batchId', async (req, res) => {
        try {
            const { batchId } = req.params;
            const { accountability } = req;
            const exportConfig = req.body || {};

            // Check user permissions
            if (!accountability?.user) {
                throw new ForbiddenException('Authentication required');
            }

            // Validate batch exists and user has access
            const batchService = new ItemsService('batch_processing_jobs', {
                accountability,
                schema: req.schema
            });

            const batch = await batchService.readOne(batchId);
            if (!batch) {
                return res.status(404).json({
                    success: false,
                    error: 'Batch not found'
                });
            }

            // Check if batch is completed
            if (batch.status !== 'completed') {
                return res.status(400).json({
                    success: false,
                    error: 'Batch must be completed before export'
                });
            }

            // Create export configuration with defaults
            const finalConfig = {
                includeMetadata: exportConfig.includeMetadata !== false,
                platformSeparation: exportConfig.platformSeparation !== false,
                quality: exportConfig.quality || 'original',
                format: exportConfig.format || 'zip',
                includeAnalytics: exportConfig.includeAnalytics !== false,
                folderStructure: exportConfig.folderStructure || 'platform',
                includeOriginals: exportConfig.includeOriginals || false,
                ...exportConfig
            };

            // Start export process
            const exportId = await exportTracker.createExport(batchId, accountability.user, finalConfig);
            
            // Process export asynchronously
            processExportAsync(exportId, batchId, finalConfig, accountability, req.schema)
                .catch(error => {
                    logger.error(`Export ${exportId} failed:`, error);
                    exportTracker.updateExportStatus(exportId, 'failed', { error: error.message });
                });

            res.json({
                success: true,
                data: {
                    exportId,
                    status: 'processing',
                    message: 'Export started successfully'
                }
            });

        } catch (error) {
            logger.error('Export creation error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    });

    /**
     * GET /batch-export/download/:exportId
     * Download completed export
     */
    router.get('/download/:exportId', async (req, res) => {
        try {
            const { exportId } = req.params;
            const { accountability } = req;

            if (!accountability?.user) {
                throw new ForbiddenException('Authentication required');
            }

            const exportData = await exportTracker.getExportById(exportId, accountability.user);
            
            if (!exportData) {
                return res.status(404).json({
                    success: false,
                    error: 'Export not found'
                });
            }

            if (exportData.status !== 'completed') {
                return res.status(400).json({
                    success: false,
                    error: 'Export not ready for download'
                });
            }

            // Stream the file
            const filePath = exportData.file_path;
            const stat = await fs.stat(filePath);
            
            res.setHeader('Content-Type', 'application/zip');
            res.setHeader('Content-Length', stat.size);
            res.setHeader('Content-Disposition', `attachment; filename="${exportData.filename}"`);
            
            const fileStream = require('fs').createReadStream(filePath);
            fileStream.pipe(res);

            // Update download count
            await exportTracker.incrementDownloadCount(exportId);

        } catch (error) {
            logger.error('Export download error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    });

    /**
     * GET /batch-export/history/:batchId
     * Get export history for a batch
     */
    router.get('/history/:batchId', async (req, res) => {
        try {
            const { batchId } = req.params;
            const { accountability } = req;

            if (!accountability?.user) {
                throw new ForbiddenException('Authentication required');
            }

            const history = await exportTracker.getExportHistory(batchId, accountability.user);
            
            res.json({
                success: true,
                data: history
            });

        } catch (error) {
            logger.error('Export history error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    });

    /**
     * DELETE /batch-export/:exportId
     * Delete an export
     */
    router.delete('/:exportId', async (req, res) => {
        try {
            const { exportId } = req.params;
            const { accountability } = req;

            if (!accountability?.user) {
                throw new ForbiddenException('Authentication required');
            }

            const result = await exportTracker.deleteExport(exportId, accountability.user);
            
            res.json({
                success: true,
                data: result
            });

        } catch (error) {
            logger.error('Export deletion error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    });

    /**
     * Process export asynchronously
     */
    async function processExportAsync(exportId, batchId, config, accountability, schema) {
        try {
            // Update status to processing
            await exportTracker.updateExportStatus(exportId, 'processing', {
                step: 'initializing',
                progress: 0
            });

            // Get batch clips data
            const clipsService = new ItemsService('clips', { accountability, schema });
            const analyticsService = new ItemsService('analysis_results', { accountability, schema });
            
            // Fetch all clips for this batch
            const clips = await clipsService.readByQuery({
                filter: { batch_id: { _eq: batchId } },
                fields: ['*', 'video_file.*', 'analysis_results.*']
            });

            if (!clips || clips.length === 0) {
                throw new Error('No clips found for batch');
            }

            await exportTracker.updateExportStatus(exportId, 'processing', {
                step: 'organizing',
                progress: 20,
                totalClips: clips.length
            });

            // Organize clips by platform
            const organizedClips = await folderOrganizer.organizeClips(clips, config);

            await exportTracker.updateExportStatus(exportId, 'processing', {
                step: 'formatting',
                progress: 40
            });

            // Apply platform-specific formatting
            const formattedClips = await platformFormatter.formatClips(organizedClips, config);

            await exportTracker.updateExportStatus(exportId, 'processing', {
                step: 'creating_archive',
                progress: 60
            });

            // Create ZIP archive
            const exportPath = await zipCreator.createArchive(formattedClips, config, {
                batchId,
                exportId,
                onProgress: async (progress) => {
                    await exportTracker.updateExportStatus(exportId, 'processing', {
                        step: 'creating_archive',
                        progress: 60 + (progress * 0.3)
                    });
                }
            });

            await exportTracker.updateExportStatus(exportId, 'processing', {
                step: 'finalizing',
                progress: 95
            });

            // Calculate final statistics
            const stats = await calculateExportStats(formattedClips, exportPath);

            // Complete export
            await exportTracker.updateExportStatus(exportId, 'completed', {
                filePath: exportPath,
                stats,
                progress: 100,
                completedAt: new Date()
            });

            logger.info(`Export ${exportId} completed successfully`);

        } catch (error) {
            logger.error(`Export ${exportId} failed:`, error);
            await exportTracker.updateExportStatus(exportId, 'failed', {
                error: error.message,
                failedAt: new Date()
            });
            throw error;
        }
    }

    /**
     * Calculate export statistics
     */
    async function calculateExportStats(formattedClips, exportPath) {
        try {
            const stat = await fs.stat(exportPath);
            
            let totalClips = 0;
            const platformStats = {};
            
            Object.keys(formattedClips).forEach(platform => {
                const clips = formattedClips[platform];
                totalClips += clips.length;
                platformStats[platform] = {
                    count: clips.length,
                    totalDuration: clips.reduce((sum, clip) => sum + (clip.duration || 0), 0)
                };
            });

            return {
                totalClips,
                platformStats,
                fileSize: stat.size,
                platforms: Object.keys(formattedClips)
            };
        } catch (error) {
            logger.error('Stats calculation error:', error);
            return { error: 'Failed to calculate stats' };
        }
    }
};
/**
 * Export Tracker Utility
 * Manages export job creation, progress tracking, and history
 */

const { v4: uuidv4 } = require('uuid');
const path = require('path');

class ExportTracker {
    constructor(database, logger) {
        this.database = database;
        this.logger = logger;
        this.tableName = 'batch_export_results';
    }

    /**
     * Create a new export job
     */
    async createExport(batchId, userId, config) {
        try {
            const exportId = uuidv4();
            const exportData = {
                id: exportId,
                batch_id: batchId,
                user_created: userId,
                status: 'initializing',
                export_config: JSON.stringify(config),
                created_at: new Date(),
                progress: 0,
                metadata: JSON.stringify({
                    step: 'initializing',
                    startedAt: new Date()
                })
            };

            await this.database(this.tableName).insert(exportData);
            
            this.logger.info(`Export ${exportId} created for batch ${batchId}`);
            return exportId;

        } catch (error) {
            this.logger.error('Failed to create export:', error);
            throw new Error('Failed to create export job');
        }
    }

    /**
     * Update export status and progress
     */
    async updateExportStatus(exportId, status, metadata = {}) {
        try {
            const updateData = {
                status,
                updated_at: new Date(),
                metadata: JSON.stringify(metadata)
            };

            // Add progress if provided
            if (metadata.progress !== undefined) {
                updateData.progress = metadata.progress;
            }

            // Add file path if provided
            if (metadata.filePath) {
                updateData.file_path = metadata.filePath;
                updateData.filename = path.basename(metadata.filePath);
            }

            // Add stats if provided
            if (metadata.stats) {
                updateData.export_stats = JSON.stringify(metadata.stats);
            }

            // Add completion timestamp
            if (status === 'completed') {
                updateData.completed_at = new Date();
            }

            // Add failure timestamp and error
            if (status === 'failed') {
                updateData.failed_at = new Date();
                if (metadata.error) {
                    updateData.error_message = metadata.error;
                }
            }

            const updated = await this.database(this.tableName)
                .where('id', exportId)
                .update(updateData);

            this.logger.info(`Export ${exportId} status updated to ${status}`);
            return updated;

        } catch (error) {
            this.logger.error(`Failed to update export ${exportId}:`, error);
            throw error;
        }
    }

    /**
     * Get export status by ID
     */
    async getExportById(exportId, userId) {
        try {
            const exportData = await this.database(this.tableName)
                .where('id', exportId)
                .where('user_created', userId)
                .first();

            if (!exportData) {
                return null;
            }

            return this.formatExportData(exportData);

        } catch (error) {
            this.logger.error(`Failed to get export ${exportId}:`, error);
            throw error;
        }
    }

    /**
     * Get export status for a batch
     */
    async getExportStatus(batchId, userId) {
        try {
            const exports = await this.database(this.tableName)
                .where('batch_id', batchId)
                .where('user_created', userId)
                .orderBy('created_at', 'desc');

            return exports.map(exp => this.formatExportData(exp));

        } catch (error) {
            this.logger.error(`Failed to get export status for batch ${batchId}:`, error);
            throw error;
        }
    }

    /**
     * Get export history for a batch
     */
    async getExportHistory(batchId, userId) {
        try {
            const exports = await this.database(this.tableName)
                .where('batch_id', batchId)
                .where('user_created', userId)
                .orderBy('created_at', 'desc')
                .limit(50); // Limit to recent exports

            return exports.map(exp => this.formatExportData(exp));

        } catch (error) {
            this.logger.error(`Failed to get export history for batch ${batchId}:`, error);
            throw error;
        }
    }

    /**
     * Increment download count
     */
    async incrementDownloadCount(exportId) {
        try {
            await this.database(this.tableName)
                .where('id', exportId)
                .increment('download_count', 1)
                .update('last_downloaded_at', new Date());

            this.logger.info(`Download count incremented for export ${exportId}`);

        } catch (error) {
            this.logger.error(`Failed to increment download count for export ${exportId}:`, error);
        }
    }

    /**
     * Delete an export
     */
    async deleteExport(exportId, userId) {
        try {
            // Get export data first to clean up files
            const exportData = await this.getExportById(exportId, userId);
            
            if (!exportData) {
                throw new Error('Export not found');
            }

            // Delete the file if it exists
            if (exportData.file_path) {
                try {
                    const fs = require('fs').promises;
                    await fs.unlink(exportData.file_path);
                    this.logger.info(`Deleted export file: ${exportData.file_path}`);
                } catch (fileError) {
                    this.logger.warn(`Failed to delete export file: ${fileError.message}`);
                }
            }

            // Delete from database
            const deleted = await this.database(this.tableName)
                .where('id', exportId)
                .where('user_created', userId)
                .del();

            if (deleted === 0) {
                throw new Error('Export not found or access denied');
            }

            this.logger.info(`Export ${exportId} deleted successfully`);
            return { success: true, message: 'Export deleted successfully' };

        } catch (error) {
            this.logger.error(`Failed to delete export ${exportId}:`, error);
            throw error;
        }
    }

    /**
     * Clean up old exports (call periodically)
     */
    async cleanupOldExports(daysOld = 30) {
        try {
            const cutoffDate = new Date();
            cutoffDate.setDate(cutoffDate.getDate() - daysOld);

            const oldExports = await this.database(this.tableName)
                .where('created_at', '<', cutoffDate)
                .whereIn('status', ['completed', 'failed']);

            const fs = require('fs').promises;
            let deletedFiles = 0;
            let deletedRecords = 0;

            for (const exp of oldExports) {
                // Delete file if it exists
                if (exp.file_path) {
                    try {
                        await fs.unlink(exp.file_path);
                        deletedFiles++;
                    } catch (fileError) {
                        this.logger.warn(`Failed to delete old export file: ${fileError.message}`);
                    }
                }
            }

            // Delete records
            deletedRecords = await this.database(this.tableName)
                .where('created_at', '<', cutoffDate)
                .whereIn('status', ['completed', 'failed'])
                .del();

            this.logger.info(`Cleanup completed: ${deletedRecords} records, ${deletedFiles} files deleted`);
            return { deletedRecords, deletedFiles };

        } catch (error) {
            this.logger.error('Export cleanup failed:', error);
            throw error;
        }
    }

    /**
     * Format export data for API response
     */
    formatExportData(exportData) {
        return {
            id: exportData.id,
            batchId: exportData.batch_id,
            status: exportData.status,
            progress: exportData.progress || 0,
            filename: exportData.filename,
            filePath: exportData.file_path,
            fileSize: exportData.file_size,
            createdAt: exportData.created_at,
            updatedAt: exportData.updated_at,
            completedAt: exportData.completed_at,
            failedAt: exportData.failed_at,
            lastDownloadedAt: exportData.last_downloaded_at,
            downloadCount: exportData.download_count || 0,
            errorMessage: exportData.error_message,
            exportConfig: this.parseJSON(exportData.export_config),
            metadata: this.parseJSON(exportData.metadata),
            exportStats: this.parseJSON(exportData.export_stats)
        };
    }

    /**
     * Safely parse JSON string
     */
    parseJSON(jsonString) {
        try {
            return jsonString ? JSON.parse(jsonString) : null;
        } catch (error) {
            this.logger.warn('Failed to parse JSON:', error);
            return null;
        }
    }

    /**
     * Get export statistics for dashboard
     */
    async getExportStatistics(userId, timeframe = '7d') {
        try {
            const timeframeDate = new Date();
            switch (timeframe) {
                case '1d':
                    timeframeDate.setDate(timeframeDate.getDate() - 1);
                    break;
                case '7d':
                    timeframeDate.setDate(timeframeDate.getDate() - 7);
                    break;
                case '30d':
                    timeframeDate.setDate(timeframeDate.getDate() - 30);
                    break;
                default:
                    timeframeDate.setDate(timeframeDate.getDate() - 7);
            }

            const stats = await this.database(this.tableName)
                .where('user_created', userId)
                .where('created_at', '>=', timeframeDate)
                .select('status')
                .count('* as count')
                .groupBy('status');

            const totalExports = stats.reduce((sum, stat) => sum + parseInt(stat.count), 0);
            
            return {
                timeframe,
                totalExports,
                statusBreakdown: stats.reduce((acc, stat) => {
                    acc[stat.status] = parseInt(stat.count);
                    return acc;
                }, {}),
                completionRate: totalExports > 0 ? 
                    ((stats.find(s => s.status === 'completed')?.count || 0) / totalExports * 100).toFixed(2) + '%' : 
                    '0%'
            };

        } catch (error) {
            this.logger.error('Failed to get export statistics:', error);
            throw error;
        }
    }
}

module.exports = ExportTracker;
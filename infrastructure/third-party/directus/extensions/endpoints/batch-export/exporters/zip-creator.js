/**
 * ZIP Creator
 * Creates organized ZIP archives for batch exports with proper folder structure
 */

const JSZip = require('jszip');
const fs = require('fs').promises;
const path = require('path');
const stream = require('stream');
const { promisify } = require('util');

class ZipCreator {
    constructor(logger) {
        this.logger = logger;
        this.tempDir = process.env.TEMP_DIR || './data/processing/temp/exports';
        this.maxRetries = 3;
        this.compressionLevel = 6; // Balance between speed and compression
    }

    /**
     * Create ZIP archive from formatted clips
     */
    async createArchive(formattedClips, config, options = {}) {
        try {
            const { batchId, exportId, onProgress } = options;
            this.logger.info(`Creating ZIP archive for export ${exportId}`);

            // Ensure temp directory exists
            await this.ensureTempDirectory();

            // Create ZIP instance
            const zip = new JSZip();
            
            // Add clips to ZIP with organized structure
            await this.addClipsToZip(zip, formattedClips, config, onProgress);

            // Add additional files
            if (config.includeMetadata) {
                await this.addMetadataFiles(zip, formattedClips, config);
            }

            // Generate ZIP file
            const zipPath = path.join(this.tempDir, `batch_export_${exportId}_${Date.now()}.zip`);
            await this.generateZipFile(zip, zipPath, onProgress);

            this.logger.info(`ZIP archive created successfully: ${zipPath}`);
            return zipPath;

        } catch (error) {
            this.logger.error('Failed to create ZIP archive:', error);
            throw new Error(`ZIP creation failed: ${error.message}`);
        }
    }

    /**
     * Add clips to ZIP with organized folder structure
     */
    async addClipsToZip(zip, formattedClips, config, onProgress) {
        let processedCount = 0;
        const totalClips = this.getTotalClipCount(formattedClips);

        for (const [categoryName, categoryData] of Object.entries(formattedClips)) {
            this.logger.info(`Processing category: ${categoryName}`);
            
            // Create category folder
            const categoryFolder = zip.folder(this.sanitizeFolderName(categoryName));
            
            // Process clips in this category
            for (const clip of categoryData.formattedClips || []) {
                try {
                    await this.addSingleClipToZip(categoryFolder, clip, config);
                    processedCount++;
                    
                    if (onProgress) {
                        const progress = (processedCount / totalClips) * 0.8; // Reserve 20% for ZIP generation
                        await onProgress(progress);
                    }
                } catch (error) {
                    this.logger.error(`Failed to add clip ${clip.originalClip.id} to ZIP:`, error);
                    // Continue with other clips
                }
            }

            // Add category-specific files
            await this.addCategoryFiles(categoryFolder, categoryData, config);
        }

        this.logger.info(`Added ${processedCount} clips to ZIP`);
    }

    /**
     * Add a single clip to the ZIP archive
     */
    async addSingleClipToZip(categoryFolder, clip, config) {
        try {
            const clipFolder = this.shouldCreateClipSubfolders(config) 
                ? categoryFolder.folder(this.sanitizeFilename(clip.formattedFilename.replace(/\.[^/.]+$/, "")))
                : categoryFolder;

            // Add main video file
            await this.addVideoFile(clipFolder, clip, config);

            // Add metadata file if requested
            if (config.includeMetadata) {
                await this.addClipMetadata(clipFolder, clip);
            }

            // Add thumbnail if available
            if (clip.originalClip.thumbnail_path && config.includeThumbnails) {
                await this.addThumbnail(clipFolder, clip);
            }

            // Add original file if requested
            if (config.includeOriginals && clip.originalClip.original_file_path) {
                await this.addOriginalFile(clipFolder, clip);
            }

        } catch (error) {
            this.logger.error(`Failed to add clip ${clip.originalClip.id}:`, error);
            throw error;
        }
    }

    /**
     * Add video file to ZIP
     */
    async addVideoFile(folder, clip, config) {
        const videoPath = clip.filePath;
        if (!videoPath) {
            throw new Error(`No video file path for clip ${clip.originalClip.id}`);
        }

        try {
            // Check if file exists
            await fs.access(videoPath);
            
            // Read file and add to ZIP
            const videoData = await fs.readFile(videoPath);
            folder.file(clip.formattedFilename, videoData, {
                compression: this.getCompressionMethod(config),
                compressionOptions: {
                    level: this.compressionLevel
                }
            });

            this.logger.debug(`Added video file: ${clip.formattedFilename}`);

        } catch (error) {
            this.logger.error(`Failed to add video file ${videoPath}:`, error);
            
            // Add placeholder file with error information
            const errorInfo = {
                error: 'Video file not accessible',
                originalPath: videoPath,
                clipId: clip.originalClip.id,
                timestamp: new Date().toISOString()
            };
            
            folder.file(
                `ERROR_${clip.formattedFilename.replace(/\.[^/.]+$/, '.json')}`,
                JSON.stringify(errorInfo, null, 2)
            );
        }
    }

    /**
     * Add clip metadata file
     */
    async addClipMetadata(folder, clip) {
        const metadataFilename = `${clip.formattedFilename.replace(/\.[^/.]+$/, '')}_metadata.json`;
        
        const metadata = {
            ...clip.metadata,
            exportInfo: {
                exportedAt: new Date().toISOString(),
                originalFilename: clip.originalFilename,
                formattedFilename: clip.formattedFilename,
                platform: clip.platform,
                optimizations: clip.optimizations,
                platformEnhancements: clip.platformEnhancements
            }
        };

        folder.file(metadataFilename, JSON.stringify(metadata, null, 2));
        this.logger.debug(`Added metadata file: ${metadataFilename}`);
    }

    /**
     * Add thumbnail file
     */
    async addThumbnail(folder, clip) {
        const thumbnailPath = clip.originalClip.thumbnail_path;
        
        try {
            await fs.access(thumbnailPath);
            const thumbnailData = await fs.readFile(thumbnailPath);
            const thumbnailExt = path.extname(thumbnailPath) || '.jpg';
            const thumbnailFilename = `${clip.formattedFilename.replace(/\.[^/.]+$/, '')}_thumbnail${thumbnailExt}`;
            
            folder.file(thumbnailFilename, thumbnailData);
            this.logger.debug(`Added thumbnail: ${thumbnailFilename}`);

        } catch (error) {
            this.logger.warn(`Failed to add thumbnail for clip ${clip.originalClip.id}:`, error);
        }
    }

    /**
     * Add original file
     */
    async addOriginalFile(folder, clip) {
        const originalPath = clip.originalClip.original_file_path;
        
        try {
            await fs.access(originalPath);
            const originalData = await fs.readFile(originalPath);
            const originalFilename = `ORIGINAL_${clip.originalFilename}`;
            
            folder.file(originalFilename, originalData);
            this.logger.debug(`Added original file: ${originalFilename}`);

        } catch (error) {
            this.logger.warn(`Failed to add original file for clip ${clip.originalClip.id}:`, error);
        }
    }

    /**
     * Add category-specific files
     */
    async addCategoryFiles(categoryFolder, categoryData, config) {
        try {
            // Add additional files specific to this category
            if (categoryData.additionalFiles) {
                for (const file of categoryData.additionalFiles) {
                    categoryFolder.file(file.filename, file.content);
                    this.logger.debug(`Added category file: ${file.filename}`);
                }
            }

            // Add category summary
            const summaryContent = this.generateCategorySummary(categoryData);
            categoryFolder.file('CATEGORY_INFO.txt', summaryContent);

        } catch (error) {
            this.logger.error(`Failed to add category files:`, error);
        }
    }

    /**
     * Add global metadata files to ZIP root
     */
    async addMetadataFiles(zip, formattedClips, config) {
        try {
            // Create export summary
            const exportSummary = this.generateExportSummary(formattedClips, config);
            zip.file('EXPORT_SUMMARY.json', JSON.stringify(exportSummary, null, 2));

            // Create README file
            const readmeContent = this.generateGlobalReadme(formattedClips, config);
            zip.file('README.txt', readmeContent);

            // Create file index
            const fileIndex = this.generateFileIndex(formattedClips);
            zip.file('FILE_INDEX.csv', fileIndex);

            // Create platform distribution chart
            const platformStats = this.generatePlatformStats(formattedClips);
            zip.file('PLATFORM_STATS.json', JSON.stringify(platformStats, null, 2));

            this.logger.info('Added global metadata files to ZIP');

        } catch (error) {
            this.logger.error('Failed to add metadata files:', error);
        }
    }

    /**
     * Generate the actual ZIP file
     */
    async generateZipFile(zip, outputPath, onProgress) {
        try {
            this.logger.info(`Generating ZIP file: ${outputPath}`);

            const zipStream = zip.generateNodeStream({
                type: 'nodebuffer',
                compression: 'DEFLATE',
                compressionOptions: {
                    level: this.compressionLevel
                }
            });

            const writeStream = require('fs').createWriteStream(outputPath);
            
            return new Promise((resolve, reject) => {
                let totalBytes = 0;
                let writtenBytes = 0;

                zipStream.on('data', (chunk) => {
                    writtenBytes += chunk.length;
                    writeStream.write(chunk);
                    
                    if (onProgress && totalBytes > 0) {
                        const progress = 0.8 + (writtenBytes / totalBytes) * 0.2; // Complete the remaining 20%
                        onProgress(progress).catch(() => {}); // Ignore progress errors
                    }
                });

                zipStream.on('end', () => {
                    writeStream.end();
                    resolve(outputPath);
                });

                zipStream.on('error', (error) => {
                    writeStream.destroy();
                    reject(error);
                });

                writeStream.on('error', (error) => {
                    reject(error);
                });

                writeStream.on('finish', () => {
                    this.logger.info(`ZIP file generated successfully: ${outputPath}`);
                });
            });

        } catch (error) {
            this.logger.error('ZIP generation failed:', error);
            throw error;
        }
    }

    /**
     * Helper methods
     */

    async ensureTempDirectory() {
        try {
            await fs.mkdir(this.tempDir, { recursive: true });
        } catch (error) {
            this.logger.error('Failed to create temp directory:', error);
            throw error;
        }
    }

    getTotalClipCount(formattedClips) {
        return Object.values(formattedClips).reduce((total, category) => {
            return total + (category.formattedClips?.length || 0);
        }, 0);
    }

    sanitizeFolderName(name) {
        return name.replace(/[<>:"/\\|?*]/g, '_').replace(/\s+/g, '_');
    }

    sanitizeFilename(filename) {
        return filename.replace(/[<>:"/\\|?*]/g, '_');
    }

    shouldCreateClipSubfolders(config) {
        return config.createClipSubfolders === true;
    }

    getCompressionMethod(config) {
        if (config.compression === 'none') return 'STORE';
        if (config.compression === 'maximum') return 'DEFLATE';
        return 'DEFLATE'; // Default
    }

    generateCategorySummary(categoryData) {
        const clipCount = categoryData.formattedClips?.length || 0;
        const platform = categoryData.platform || 'Mixed';
        
        return `Category: ${categoryData.name || 'Unknown'}
Platform: ${platform}
Total Clips: ${clipCount}
Generated: ${new Date().toISOString()}

Clips:
${(categoryData.formattedClips || []).map((clip, index) => 
    `${index + 1}. ${clip.formattedFilename} (Viral Score: ${clip.metadata?.viralScore || 'N/A'})`
).join('\n')}`;
    }

    generateExportSummary(formattedClips, config) {
        const totalClips = this.getTotalClipCount(formattedClips);
        const categories = Object.keys(formattedClips).length;
        
        return {
            exportInfo: {
                generatedAt: new Date().toISOString(),
                totalClips: totalClips,
                totalCategories: categories,
                configuration: config
            },
            categoryBreakdown: Object.entries(formattedClips).map(([name, data]) => ({
                categoryName: name,
                platform: data.platform,
                clipCount: data.formattedClips?.length || 0,
                hasMetadata: !!data.metadata,
                hasAdditionalFiles: !!(data.additionalFiles?.length)
            })),
            statistics: this.calculateExportStatistics(formattedClips)
        };
    }

    generateGlobalReadme(formattedClips, config) {
        const totalClips = this.getTotalClipCount(formattedClips);
        
        return `# Batch Video Export

## Export Summary
- Total Clips: ${totalClips}
- Categories: ${Object.keys(formattedClips).length}
- Generated: ${new Date().toISOString()}

## Folder Structure
${Object.keys(formattedClips).map(category => `- ${category}/`).join('\n')}

## Configuration
- Include Metadata: ${config.includeMetadata ? 'Yes' : 'No'}
- Platform Separation: ${config.platformSeparation ? 'Yes' : 'No'}
- Quality: ${config.quality || 'Original'}
- Format: ${config.format || 'ZIP'}

## Usage Instructions
1. Extract the ZIP file to your desired location
2. Each folder contains clips optimized for specific platforms
3. Check metadata files for upload recommendations
4. Review platform-specific guidelines in each folder

## File Types
- MP4: Video clips ready for upload
- JSON: Metadata and analytics information
- TXT: Platform-specific instructions and hashtags
- CSV: File index for easy reference

## Support
For questions about this export, refer to the Auriel AI dashboard or documentation.`;
    }

    generateFileIndex(formattedClips) {
        const headers = 'Category,Filename,Platform,Viral Score,Duration,File Size,Created At\n';
        
        const rows = [];
        for (const [categoryName, categoryData] of Object.entries(formattedClips)) {
            for (const clip of categoryData.formattedClips || []) {
                rows.push([
                    categoryName,
                    clip.formattedFilename,
                    clip.platform || 'Unknown',
                    clip.metadata?.viralScore || 'N/A',
                    clip.duration || 'N/A',
                    clip.fileSize || 'N/A',
                    clip.originalClip.created_at || 'N/A'
                ].join(','));
            }
        }

        return headers + rows.join('\n');
    }

    generatePlatformStats(formattedClips) {
        const stats = {};
        
        for (const [categoryName, categoryData] of Object.entries(formattedClips)) {
            const platform = categoryData.platform || 'Unknown';
            
            if (!stats[platform]) {
                stats[platform] = {
                    clipCount: 0,
                    categories: [],
                    totalDuration: 0,
                    averageViralScore: 0,
                    viralScores: []
                };
            }

            stats[platform].clipCount += categoryData.formattedClips?.length || 0;
            stats[platform].categories.push(categoryName);
            
            for (const clip of categoryData.formattedClips || []) {
                stats[platform].totalDuration += clip.duration || 0;
                const viralScore = clip.metadata?.viralScore || 0;
                stats[platform].viralScores.push(viralScore);
            }
        }

        // Calculate averages
        for (const platform of Object.keys(stats)) {
            const scores = stats[platform].viralScores;
            stats[platform].averageViralScore = scores.length > 0 
                ? Math.round(scores.reduce((sum, score) => sum + score, 0) / scores.length)
                : 0;
            delete stats[platform].viralScores; // Remove raw scores from output
        }

        return {
            generatedAt: new Date().toISOString(),
            totalPlatforms: Object.keys(stats).length,
            platformBreakdown: stats
        };
    }

    calculateExportStatistics(formattedClips) {
        let totalDuration = 0;
        let totalFileSize = 0;
        const viralScores = [];
        const platforms = new Set();

        for (const categoryData of Object.values(formattedClips)) {
            for (const clip of categoryData.formattedClips || []) {
                totalDuration += clip.duration || 0;
                totalFileSize += clip.fileSize || 0;
                viralScores.push(clip.metadata?.viralScore || 0);
                platforms.add(clip.platform);
            }
        }

        return {
            totalDuration: Math.round(totalDuration),
            totalFileSize: totalFileSize,
            averageViralScore: viralScores.length > 0 
                ? Math.round(viralScores.reduce((sum, score) => sum + score, 0) / viralScores.length)
                : 0,
            uniquePlatforms: Array.from(platforms),
            highViralClips: viralScores.filter(score => score >= 80).length
        };
    }

    /**
     * Clean up temporary files
     */
    async cleanup(filePath) {
        try {
            await fs.unlink(filePath);
            this.logger.info(`Cleaned up temporary file: ${filePath}`);
        } catch (error) {
            this.logger.warn(`Failed to cleanup file ${filePath}:`, error);
        }
    }
}

module.exports = ZipCreator;
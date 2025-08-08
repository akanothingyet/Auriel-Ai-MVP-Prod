/**
 * Platform Formatter
 * Applies platform-specific formatting and metadata to video clips
 */

const path = require('path');
const fs = require('fs').promises;

class PlatformFormatter {
    constructor(logger) {
        this.logger = logger;

        // Platform-specific formatting configurations
        this.platformConfigs = {
            tiktok: {
                preferredFormats: ['mp4'],
                maxFileSize: 287 * 1024 * 1024, // 287MB
                maxDuration: 180, // 3 minutes
                aspectRatio: '9:16',
                resolutions: ['1080x1920', '720x1280'],
                frameRate: 30,
                bitrate: '1000k',
                audioCodec: 'aac',
                videoCodec: 'h264',
                metadataFields: ['title', 'description', 'hashtags', 'trending_score', 'viral_potential']
            },
            youtube: {
                preferredFormats: ['mp4', 'mov'],
                maxFileSize: 2 * 1024 * 1024 * 1024, // 2GB
                maxDuration: 3600, // 1 hour
                aspectRatio: '16:9',
                resolutions: ['1920x1080', '1280x720', '720x1280'], // Include shorts
                frameRate: 60,
                bitrate: '2000k',
                audioCodec: 'aac',
                videoCodec: 'h264',
                metadataFields: ['title', 'description', 'tags', 'category', 'thumbnail', 'seo_keywords']
            },
            instagram: {
                preferredFormats: ['mp4'],
                maxFileSize: 100 * 1024 * 1024, // 100MB
                maxDuration: 90, // 1.5 minutes for reels
                aspectRatio: ['1:1', '9:16'],
                resolutions: ['1080x1080', '1080x1920'],
                frameRate: 30,
                bitrate: '1500k',
                audioCodec: 'aac',
                videoCodec: 'h264',
                metadataFields: ['caption', 'hashtags', 'location', 'engagement_prediction']
            },
            twitter: {
                preferredFormats: ['mp4'],
                maxFileSize: 512 * 1024 * 1024, // 512MB
                maxDuration: 140, // 2 minutes 20 seconds
                aspectRatio: '16:9',
                resolutions: ['1280x720', '1920x1080'],
                frameRate: 30,
                bitrate: '1000k',
                audioCodec: 'aac',
                videoCodec: 'h264',
                metadataFields: ['tweet_text', 'hashtags', 'mentions', 'thread_potential']
            },
            linkedin: {
                preferredFormats: ['mp4'],
                maxFileSize: 200 * 1024 * 1024, // 200MB
                maxDuration: 600, // 10 minutes
                aspectRatio: '16:9',
                resolutions: ['1920x1080', '1280x720'],
                frameRate: 30,
                bitrate: '1500k',
                audioCodec: 'aac',
                videoCodec: 'h264',
                metadataFields: ['professional_title', 'industry_tags', 'company_mention', 'skill_tags']
            }
        };
    }

    /**
     * Format clips according to platform specifications
     */
    async formatClips(organizedClips, config) {
        try {
            this.logger.info('Starting platform-specific formatting');
            
            const formattedClips = {};

            for (const [categoryName, categoryData] of Object.entries(organizedClips)) {
                this.logger.info(`Formatting category: ${categoryName}`);
                
                formattedClips[categoryName] = {
                    ...categoryData,
                    formattedClips: [],
                    metadata: await this.generateCategoryMetadata(categoryData, config)
                };

                // Format clips within the category
                for (const clip of categoryData.clips || []) {
                    const formattedClip = await this.formatSingleClip(clip, categoryData, config);
                    formattedClips[categoryName].formattedClips.push(formattedClip);
                }

                // Generate additional platform-specific files
                if (config.includeMetadata) {
                    formattedClips[categoryName].additionalFiles = await this.generateAdditionalFiles(
                        categoryData, 
                        formattedClips[categoryName].formattedClips, 
                        config
                    );
                }
            }

            this.logger.info('Platform formatting completed');
            return formattedClips;

        } catch (error) {
            this.logger.error('Platform formatting failed:', error);
            throw new Error('Failed to format clips for platforms');
        }
    }

    /**
     * Format a single clip according to platform requirements
     */
    async formatSingleClip(clip, categoryData, config) {
        try {
            const platform = this.determinePlatform(categoryData, clip);
            const platformConfig = this.platformConfigs[platform] || this.platformConfigs.youtube;

            const formattedClip = {
                originalClip: clip,
                platform: platform,
                platformConfig: platformConfig,
                
                // File information
                originalFilename: this.getOriginalFilename(clip),
                formattedFilename: await this.generateFormattedFilename(clip, platform, config),
                filePath: clip.file_path || clip.video_file?.filename_download,
                fileSize: clip.file_size || clip.video_file?.filesize,
                
                // Video specifications
                duration: clip.duration,
                resolution: this.getOptimalResolution(clip, platformConfig),
                aspectRatio: this.calculateAspectRatio(clip),
                frameRate: clip.frame_rate || platformConfig.frameRate,
                bitrate: clip.bitrate || platformConfig.bitrate,
                
                // Content metadata
                metadata: await this.generateClipMetadata(clip, platform, platformConfig),
                
                // Platform-specific optimization recommendations
                optimizations: await this.generateOptimizationRecommendations(clip, platform, platformConfig),
                
                // Export specifications
                exportSpecs: {
                    format: this.selectOptimalFormat(clip, platformConfig),
                    quality: config.quality || 'high',
                    includeAudio: config.includeAudio !== false,
                    compression: this.calculateCompressionSettings(clip, platformConfig)
                }
            };

            // Add platform-specific enhancements
            formattedClip.platformEnhancements = await this.generatePlatformEnhancements(
                clip, 
                platform, 
                formattedClip
            );

            return formattedClip;

        } catch (error) {
            this.logger.error(`Failed to format clip ${clip.id}:`, error);
            return {
                originalClip: clip,
                error: error.message,
                fallback: true
            };
        }
    }

    /**
     * Generate formatted filename for platform optimization
     */
    async generateFormattedFilename(clip, platform, config) {
        try {
            const baseTitle = this.sanitizeFilename(
                clip.title || 
                clip.generated_title || 
                `clip_${clip.id}` || 
                'untitled'
            );

            const timestamp = new Date().toISOString().split('T')[0]; // YYYY-MM-DD
            const viralScore = this.getViralScore(clip);
            const duration = Math.round(clip.duration || 0);

            // Platform-specific filename patterns
            switch (platform) {
                case 'tiktok':
                    return `TikTok_${baseTitle}_${viralScore}score_${duration}s_${timestamp}.mp4`;
                
                case 'youtube':
                    const isShort = duration <= 60 && this.calculateAspectRatio(clip) < 1;
                    const prefix = isShort ? 'YTShorts' : 'YouTube';
                    return `${prefix}_${baseTitle}_${timestamp}.mp4`;
                
                case 'instagram':
                    const aspectRatio = this.calculateAspectRatio(clip);
                    let igType = 'Feed';
                    if (aspectRatio < 1) {
                        igType = duration <= 15 ? 'Story' : duration <= 90 ? 'Reel' : 'IGTV';
                    }
                    return `IG${igType}_${baseTitle}_${timestamp}.mp4`;
                
                case 'twitter':
                    return `Twitter_${baseTitle}_${duration}s_${timestamp}.mp4`;
                
                case 'linkedin':
                    return `LinkedIn_${baseTitle}_Professional_${timestamp}.mp4`;
                
                default:
                    return `${platform}_${baseTitle}_${timestamp}.mp4`;
            }

        } catch (error) {
            this.logger.warn(`Failed to generate formatted filename for clip ${clip.id}:`, error);
            return `${platform}_clip_${clip.id}_${Date.now()}.mp4`;
        }
    }

    /**
     * Generate comprehensive metadata for a clip
     */
    async generateClipMetadata(clip, platform, platformConfig) {
        try {
            const baseMetadata = {
                // Basic information
                clipId: clip.id,
                originalTitle: clip.title || clip.generated_title,
                duration: clip.duration,
                createdAt: clip.created_at,
                processedAt: new Date().toISOString(),
                
                // Analysis results
                viralScore: this.getViralScore(clip),
                engagementScore: this.getEngagementScore(clip),
                qualityScore: this.getQualityScore(clip),
                
                // Technical specifications
                resolution: `${clip.width || 'unknown'}x${clip.height || 'unknown'}`,
                aspectRatio: this.calculateAspectRatio(clip),
                fileSize: clip.file_size || clip.video_file?.filesize,
                format: this.getFileFormat(clip)
            };

            // Add platform-specific metadata
            const platformMetadata = await this.generatePlatformSpecificMetadata(clip, platform, platformConfig);
            
            return {
                ...baseMetadata,
                platform: {
                    name: platform,
                    specific: platformMetadata
                }
            };

        } catch (error) {
            this.logger.error(`Failed to generate metadata for clip ${clip.id}:`, error);
            return { error: error.message };
        }
    }

    /**
     * Generate platform-specific metadata
     */
    async generatePlatformSpecificMetadata(clip, platform, platformConfig) {
        const analysis = clip.analysis_results || {};
        const metadata = {};

        // Include only relevant fields for the platform
        for (const field of platformConfig.metadataFields || []) {
            switch (field) {
                case 'title':
                    metadata.title = this.generatePlatformTitle(clip, platform);
                    break;
                case 'description':
                    metadata.description = this.generatePlatformDescription(clip, platform);
                    break;
                case 'hashtags':
                    metadata.hashtags = this.generatePlatformHashtags(clip, platform);
                    break;
                case 'tags':
                    metadata.tags = this.generatePlatformTags(clip, platform);
                    break;
                case 'caption':
                    metadata.caption = this.generatePlatformCaption(clip, platform);
                    break;
                case 'trending_score':
                    metadata.trendingScore = analysis.trending_score || 0;
                    break;
                case 'viral_potential':
                    metadata.viralPotential = this.categorizeViralPotential(this.getViralScore(clip));
                    break;
                case 'seo_keywords':
                    metadata.seoKeywords = this.generateSEOKeywords(clip, platform);
                    break;
                case 'engagement_prediction':
                    metadata.engagementPrediction = this.predictEngagement(clip, platform);
                    break;
            }
        }

        return metadata;
    }

    /**
     * Generate platform-specific optimizations
     */
    async generateOptimizationRecommendations(clip, platform, platformConfig) {
        const recommendations = [];
        const aspectRatio = this.calculateAspectRatio(clip);
        const duration = clip.duration || 0;
        const fileSize = clip.file_size || 0;

        // Check aspect ratio optimization
        if (platform === 'tiktok' && aspectRatio > 1) {
            recommendations.push({
                type: 'aspect_ratio',
                severity: 'high',
                message: 'Consider cropping to 9:16 vertical format for optimal TikTok performance',
                suggestion: 'Crop video to vertical orientation'
            });
        }

        // Check duration optimization
        if (duration > platformConfig.maxDuration) {
            recommendations.push({
                type: 'duration',
                severity: 'high',
                message: `Video exceeds ${platform} maximum duration of ${platformConfig.maxDuration}s`,
                suggestion: `Trim video to ${platformConfig.maxDuration} seconds or less`
            });
        }

        // Check file size optimization
        if (fileSize > platformConfig.maxFileSize) {
            recommendations.push({
                type: 'file_size',
                severity: 'medium',
                message: `File size exceeds ${platform} recommended maximum`,
                suggestion: 'Consider reducing video quality or compression'
            });
        }

        // Platform-specific content recommendations
        const viralScore = this.getViralScore(clip);
        if (platform === 'tiktok' && viralScore >= 80) {
            recommendations.push({
                type: 'content',
                severity: 'low',
                message: 'High viral potential detected',
                suggestion: 'Consider posting during peak hours and using trending hashtags'
            });
        }

        return recommendations;
    }

    /**
     * Generate additional platform-specific files
     */
    async generateAdditionalFiles(categoryData, formattedClips, config) {
        const additionalFiles = [];

        try {
            // Generate metadata JSON file
            const metadataFile = {
                filename: 'batch_metadata.json',
                content: JSON.stringify({
                    category: categoryData,
                    clips: formattedClips.map(clip => ({
                        id: clip.originalClip.id,
                        filename: clip.formattedFilename,
                        metadata: clip.metadata,
                        platformEnhancements: clip.platformEnhancements
                    })),
                    generatedAt: new Date().toISOString(),
                    totalClips: formattedClips.length
                }, null, 2),
                type: 'metadata'
            };
            additionalFiles.push(metadataFile);

            // Generate platform-specific README
            const readmeFile = {
                filename: 'README.txt',
                content: this.generateReadmeContent(categoryData, formattedClips, config),
                type: 'documentation'
            };
            additionalFiles.push(readmeFile);

            // Generate hashtags file for social media platforms
            if (this.needsHashtagsFile(categoryData.platform)) {
                const hashtagsFile = {
                    filename: 'suggested_hashtags.txt',
                    content: this.generateHashtagsFile(formattedClips),
                    type: 'hashtags'
                };
                additionalFiles.push(hashtagsFile);
            }

            // Generate upload schedule suggestions
            const scheduleFile = {
                filename: 'upload_schedule_suggestions.json',
                content: JSON.stringify(this.generateUploadSchedule(formattedClips, categoryData.platform), null, 2),
                type: 'schedule'
            };
            additionalFiles.push(scheduleFile);

        } catch (error) {
            this.logger.error('Failed to generate additional files:', error);
        }

        return additionalFiles;
    }

    /**
     * Helper methods
     */
    
    determinePlatform(categoryData, clip) {
        return categoryData.platform || 
               clip.target_platform?.toLowerCase() || 
               'youtube';
    }

    calculateAspectRatio(clip) {
        const width = clip.width || clip.video_width || 1920;
        const height = clip.height || clip.video_height || 1080;
        return width / height;
    }

    getViralScore(clip) {
        return clip.viral_score || 
               clip.analysis_results?.viral_score || 
               0;
    }

    getEngagementScore(clip) {
        return clip.engagement_score || 
               clip.analysis_results?.engagement_score || 
               0;
    }

    getQualityScore(clip) {
        return clip.quality_score || 
               clip.analysis_results?.quality_score || 
               0;
    }

    sanitizeFilename(filename) {
        return filename
            .replace(/[^a-zA-Z0-9\s\-_]/g, '')
            .replace(/\s+/g, '_')
            .substring(0, 50);
    }

    getOriginalFilename(clip) {
        return clip.filename || 
               clip.video_file?.filename_download || 
               clip.file_path?.split('/').pop() || 
               `clip_${clip.id}`;
    }

    getOptimalResolution(clip, platformConfig) {
        const currentResolution = `${clip.width || 1920}x${clip.height || 1080}`;
        const availableResolutions = platformConfig.resolutions || ['1920x1080'];
        
        // Return the first matching resolution or the first available
        return availableResolutions.includes(currentResolution) 
            ? currentResolution 
            : availableResolutions[0];
    }

    selectOptimalFormat(clip, platformConfig) {
        const currentFormat = this.getFileFormat(clip);
        const preferredFormats = platformConfig.preferredFormats || ['mp4'];
        
        return preferredFormats.includes(currentFormat) 
            ? currentFormat 
            : preferredFormats[0];
    }

    getFileFormat(clip) {
        const filename = this.getOriginalFilename(clip);
        const extension = path.extname(filename).toLowerCase().replace('.', '');
        return extension || 'mp4';
    }

    calculateCompressionSettings(clip, platformConfig) {
        return {
            quality: 'high',
            bitrate: platformConfig.bitrate,
            audioCodec: platformConfig.audioCodec,
            videoCodec: platformConfig.videoCodec
        };
    }

    generatePlatformTitle(clip, platform) {
        const baseTitle = clip.title || clip.generated_title || 'Untitled';
        const maxLength = platform === 'twitter' ? 100 : 255;
        return baseTitle.substring(0, maxLength);
    }

    generatePlatformDescription(clip, platform) {
        const baseDescription = clip.description || clip.ai_description || '';
        const maxLength = platform === 'twitter' ? 280 : 2000;
        return baseDescription.substring(0, maxLength);
    }

    generatePlatformHashtags(clip, platform) {
        const analysis = clip.analysis_results || {};
        let hashtags = analysis.suggested_hashtags || analysis.hashtags || [];
        
        // Platform-specific hashtag limits
        const maxHashtags = {
            tiktok: 20,
            instagram: 30,
            twitter: 10,
            linkedin: 5,
            youtube: 15
        };
        
        const limit = maxHashtags[platform] || 10;
        return hashtags.slice(0, limit);
    }

    generatePlatformTags(clip, platform) {
        return this.generatePlatformHashtags(clip, platform);
    }

    generatePlatformCaption(clip, platform) {
        return this.generatePlatformDescription(clip, platform);
    }

    categorizeViralPotential(score) {
        if (score >= 90) return 'Extremely High';
        if (score >= 80) return 'High';
        if (score >= 70) return 'Good';
        if (score >= 60) return 'Moderate';
        return 'Low';
    }

    generateSEOKeywords(clip, platform) {
        const analysis = clip.analysis_results || {};
        return analysis.seo_keywords || analysis.keywords || [];
    }

    predictEngagement(clip, platform) {
        const viralScore = this.getViralScore(clip);
        const engagementScore = this.getEngagementScore(clip);
        const combined = (viralScore * 0.6) + (engagementScore * 100 * 0.4);
        
        return {
            score: Math.round(combined),
            category: this.categorizeViralPotential(combined),
            confidence: 'medium'
        };
    }

    generateReadmeContent(categoryData, formattedClips, config) {
        return `# Batch Export - ${categoryData.platform || 'Mixed Platforms'}

## Export Information
- Generated: ${new Date().toISOString()}
- Total Clips: ${formattedClips.length}
- Category: ${categoryData.platform || 'Multiple'}

## Platform Optimization
${formattedClips.map(clip => 
    `- ${clip.formattedFilename}: ${clip.platformEnhancements?.summary || 'Standard optimization'}`
).join('\n')}

## Usage Instructions
1. Review each clip's metadata for optimal posting times
2. Check hashtag suggestions in suggested_hashtags.txt
3. Follow platform-specific recommendations in metadata
4. Use upload schedule suggestions for maximum engagement

## Support
For questions about this export, refer to the batch processing dashboard.`;
    }

    needsHashtagsFile(platform) {
        return ['tiktok', 'instagram', 'twitter'].includes(platform);
    }

    generateHashtagsFile(formattedClips) {
        const allHashtags = new Set();
        
        formattedClips.forEach(clip => {
            const hashtags = clip.metadata?.platform?.specific?.hashtags || [];
            hashtags.forEach(tag => allHashtags.add(tag));
        });

        return Array.from(allHashtags).join('\n');
    }

    generateUploadSchedule(formattedClips, platform) {
        const schedule = {
            platform: platform,
            recommendations: [],
            timezone: 'UTC',
            generatedAt: new Date().toISOString()
        };

        // Platform-specific optimal posting times
        const optimalTimes = {
            tiktok: ['19:00', '20:00', '21:00'],
            instagram: ['11:00', '13:00', '17:00'],
            twitter: ['09:00', '12:00', '15:00'],
            youtube: ['14:00', '16:00', '20:00'],
            linkedin: ['09:00', '12:00', '17:00']
        };

        const times = optimalTimes[platform] || optimalTimes.youtube;
        
        formattedClips.forEach((clip, index) => {
            const timeIndex = index % times.length;
            schedule.recommendations.push({
                filename: clip.formattedFilename,
                suggestedTime: times[timeIndex],
                viralScore: clip.metadata?.viralScore || 0,
                priority: clip.metadata?.viralScore >= 80 ? 'high' : 'normal'
            });
        });

        return schedule;
    }

    generatePlatformEnhancements(clip, platform, formattedClip) {
        return {
            platform: platform,
            optimized: true,
            enhancements: formattedClip.optimizations || [],
            summary: `Optimized for ${platform} with ${formattedClip.optimizations?.length || 0} recommendations`,
            readyForUpload: (formattedClip.optimizations?.filter(opt => opt.severity === 'high') || []).length === 0
        };
    }
}

module.exports = PlatformFormatter;
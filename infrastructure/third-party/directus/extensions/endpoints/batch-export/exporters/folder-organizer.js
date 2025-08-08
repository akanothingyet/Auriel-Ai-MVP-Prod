/**
 * Folder Organizer
 * Organizes video clips into structured folder hierarchy by platform and content type
 */

const path = require('path');

class FolderOrganizer {
    constructor(logger) {
        this.logger = logger;
        
        // Platform-specific folder structures
        this.platformStructures = {
            tiktok: {
                name: 'TikTok',
                folders: ['Vertical_9-16', 'Trending_Content', 'Hashtag_Ready'],
                aspectRatio: '9:16',
                maxDuration: 180,
                preferredFormats: ['mp4', 'mov']
            },
            youtube: {
                name: 'YouTube',
                folders: ['Shorts_Vertical', 'Standard_Horizontal', 'Thumbnails'],
                aspectRatio: '16:9',
                maxDuration: 3600,
                preferredFormats: ['mp4', 'mov', 'avi']
            },
            instagram: {
                name: 'Instagram',
                folders: ['Stories_9-16', 'Reels_9-16', 'Feed_1-1', 'IGTV_9-16'],
                aspectRatio: '1:1',
                maxDuration: 90,
                preferredFormats: ['mp4', 'mov']
            },
            twitter: {
                name: 'Twitter',
                folders: ['Video_Tweets', 'Thread_Content'],
                aspectRatio: '16:9',
                maxDuration: 140,
                preferredFormats: ['mp4', 'mov']
            },
            linkedin: {
                name: 'LinkedIn',
                folders: ['Professional_Content', 'Company_Updates'],
                aspectRatio: '16:9',
                maxDuration: 600,
                preferredFormats: ['mp4', 'mov']
            }
        };

        // Content type classifications
        this.contentTypes = {
            viral: 'High_Viral_Potential',
            engaging: 'High_Engagement',
            trending: 'Trending_Topics',
            educational: 'Educational_Content',
            entertainment: 'Entertainment',
            promotional: 'Promotional_Content',
            news: 'News_Updates',
            lifestyle: 'Lifestyle_Content'
        };
    }

    /**
     * Organize clips into structured folder hierarchy
     */
    async organizeClips(clips, config) {
        try {
            this.logger.info(`Organizing ${clips.length} clips with structure: ${config.folderStructure}`);

            let organizedClips = {};

            switch (config.folderStructure) {
                case 'platform':
                    organizedClips = await this.organizeByPlatform(clips, config);
                    break;
                case 'content_type':
                    organizedClips = await this.organizeByContentType(clips, config);
                    break;
                case 'viral_score':
                    organizedClips = await this.organizeByViralScore(clips, config);
                    break;
                case 'date':
                    organizedClips = await this.organizeByDate(clips, config);
                    break;
                case 'hybrid':
                    organizedClips = await this.organizeHybrid(clips, config);
                    break;
                default:
                    organizedClips = await this.organizeByPlatform(clips, config);
            }

            this.logger.info(`Organization complete. ${Object.keys(organizedClips).length} categories created`);
            return organizedClips;

        } catch (error) {
            this.logger.error('Clip organization failed:', error);
            throw new Error('Failed to organize clips');
        }
    }

    /**
     * Organize clips by target platform
     */
    async organizeByPlatform(clips, config) {
        const organized = {};

        for (const clip of clips) {
            const platform = this.determinePlatform(clip);
            const platformName = this.platformStructures[platform]?.name || platform;

            if (!organized[platformName]) {
                organized[platformName] = {
                    platform: platform,
                    structure: this.platformStructures[platform],
                    clips: [],
                    subfolders: {}
                };
            }

            // Organize into subfolders based on content characteristics
            const subfolder = this.determineSubfolder(clip, platform);
            
            if (!organized[platformName].subfolders[subfolder]) {
                organized[platformName].subfolders[subfolder] = [];
            }

            organized[platformName].clips.push(clip);
            organized[platformName].subfolders[subfolder].push(clip);
        }

        return organized;
    }

    /**
     * Organize clips by content type
     */
    async organizeByContentType(clips, config) {
        const organized = {};

        for (const clip of clips) {
            const contentType = this.determineContentType(clip);
            const contentTypeName = this.contentTypes[contentType] || 'Other_Content';

            if (!organized[contentTypeName]) {
                organized[contentTypeName] = {
                    contentType: contentType,
                    clips: [],
                    platforms: {}
                };
            }

            organized[contentTypeName].clips.push(clip);

            // Sub-organize by platform within content type
            const platform = this.determinePlatform(clip);
            if (!organized[contentTypeName].platforms[platform]) {
                organized[contentTypeName].platforms[platform] = [];
            }
            organized[contentTypeName].platforms[platform].push(clip);
        }

        return organized;
    }

    /**
     * Organize clips by viral score ranges
     */
    async organizeByViralScore(clips, config) {
        const organized = {};
        
        const scoreRanges = [
            { min: 90, max: 100, name: 'Extremely_Viral_90-100' },
            { min: 80, max: 89, name: 'High_Viral_80-89' },
            { min: 70, max: 79, name: 'Good_Viral_70-79' },
            { min: 60, max: 69, name: 'Moderate_Viral_60-69' },
            { min: 0, max: 59, name: 'Low_Viral_0-59' }
        ];

        for (const clip of clips) {
            const viralScore = this.getViralScore(clip);
            const scoreRange = scoreRanges.find(range => viralScore >= range.min && viralScore <= range.max);
            const rangeName = scoreRange ? scoreRange.name : 'Unknown_Score';

            if (!organized[rangeName]) {
                organized[rangeName] = {
                    scoreRange: scoreRange,
                    clips: [],
                    platforms: {}
                };
            }

            organized[rangeName].clips.push(clip);

            // Sub-organize by platform within score range
            const platform = this.determinePlatform(clip);
            if (!organized[rangeName].platforms[platform]) {
                organized[rangeName].platforms[platform] = [];
            }
            organized[rangeName].platforms[platform].push(clip);
        }

        return organized;
    }

    /**
     * Organize clips by creation date
     */
    async organizeByDate(clips, config) {
        const organized = {};

        for (const clip of clips) {
            const date = new Date(clip.created_at || clip.date_created);
            const dateStr = date.toISOString().split('T')[0]; // YYYY-MM-DD format
            const folderName = `Date_${dateStr}`;

            if (!organized[folderName]) {
                organized[folderName] = {
                    date: dateStr,
                    clips: [],
                    platforms: {}
                };
            }

            organized[folderName].clips.push(clip);

            // Sub-organize by platform within date
            const platform = this.determinePlatform(clip);
            if (!organized[folderName].platforms[platform]) {
                organized[folderName].platforms[platform] = [];
            }
            organized[folderName].platforms[platform].push(clip);
        }

        return organized;
    }

    /**
     * Hybrid organization combining multiple criteria
     */
    async organizeHybrid(clips, config) {
        const organized = {};

        for (const clip of clips) {
            const platform = this.determinePlatform(clip);
            const contentType = this.determineContentType(clip);
            const viralScore = this.getViralScore(clip);
            
            // Create hierarchical structure: Platform > Content Type > Viral Range
            const platformName = this.platformStructures[platform]?.name || platform;
            const contentTypeName = this.contentTypes[contentType] || 'Other';
            const viralRange = this.getViralRange(viralScore);

            const folderPath = `${platformName}/${contentTypeName}/${viralRange}`;

            if (!organized[folderPath]) {
                organized[folderPath] = {
                    platform: platform,
                    contentType: contentType,
                    viralRange: viralRange,
                    clips: []
                };
            }

            organized[folderPath].clips.push(clip);
        }

        return organized;
    }

    /**
     * Determine target platform for a clip
     */
    determinePlatform(clip) {
        // Check if platform is explicitly set
        if (clip.target_platform) {
            return clip.target_platform.toLowerCase();
        }

        // Infer platform from clip characteristics
        const aspectRatio = this.calculateAspectRatio(clip);
        const duration = clip.duration || 0;

        // TikTok: Vertical short videos
        if (aspectRatio < 1 && duration <= 180) {
            return 'tiktok';
        }

        // Instagram: Square or vertical, short videos
        if ((aspectRatio <= 1.1 && aspectRatio >= 0.9) || (aspectRatio < 1 && duration <= 90)) {
            return 'instagram';
        }

        // YouTube: Horizontal or very long videos
        if (aspectRatio > 1.5 || duration > 300) {
            return 'youtube';
        }

        // Twitter: Short horizontal videos
        if (aspectRatio > 1 && duration <= 140) {
            return 'twitter';
        }

        // Default to YouTube for unclassified content
        return 'youtube';
    }

    /**
     * Determine content type for a clip
     */
    determineContentType(clip) {
        // Check if content type is explicitly set
        if (clip.content_type) {
            return clip.content_type.toLowerCase();
        }

        // Infer from analysis results
        const analysis = clip.analysis_results || {};
        
        // Check viral score for viral content
        const viralScore = this.getViralScore(clip);
        if (viralScore >= 85) {
            return 'viral';
        }

        // Check engagement metrics
        if (analysis.engagement_score >= 0.8) {
            return 'engaging';
        }

        // Check for trending indicators
        if (analysis.trending_score >= 0.7 || (analysis.hashtags && analysis.hashtags.some(tag => tag.trending))) {
            return 'trending';
        }

        // Check content categories
        if (analysis.content_category) {
            const category = analysis.content_category.toLowerCase();
            if (category.includes('education') || category.includes('tutorial')) {
                return 'educational';
            }
            if (category.includes('entertainment') || category.includes('comedy')) {
                return 'entertainment';
            }
            if (category.includes('promotion') || category.includes('ad')) {
                return 'promotional';
            }
            if (category.includes('news') || category.includes('current')) {
                return 'news';
            }
            if (category.includes('lifestyle') || category.includes('vlog')) {
                return 'lifestyle';
            }
        }

        return 'general';
    }

    /**
     * Determine subfolder within platform organization
     */
    determineSubfolder(clip, platform) {
        const platformStruct = this.platformStructures[platform];
        if (!platformStruct || !platformStruct.folders) {
            return 'General';
        }

        const aspectRatio = this.calculateAspectRatio(clip);
        const viralScore = this.getViralScore(clip);

        switch (platform) {
            case 'tiktok':
                if (viralScore >= 80) return 'Trending_Content';
                if (clip.analysis_results?.hashtags?.length > 0) return 'Hashtag_Ready';
                return 'Vertical_9-16';

            case 'youtube':
                if (aspectRatio < 1) return 'Shorts_Vertical';
                if (clip.thumbnail_path) return 'Thumbnails';
                return 'Standard_Horizontal';

            case 'instagram':
                if (aspectRatio < 1) {
                    if (clip.duration <= 15) return 'Stories_9-16';
                    if (clip.duration <= 90) return 'Reels_9-16';
                    return 'IGTV_9-16';
                }
                return 'Feed_1-1';

            case 'twitter':
                if (clip.analysis_results?.thread_worthy) return 'Thread_Content';
                return 'Video_Tweets';

            case 'linkedin':
                if (clip.content_type === 'promotional') return 'Company_Updates';
                return 'Professional_Content';

            default:
                return platformStruct.folders[0] || 'General';
        }
    }

    /**
     * Calculate aspect ratio from clip dimensions
     */
    calculateAspectRatio(clip) {
        try {
            const width = clip.width || clip.video_width || 1920;
            const height = clip.height || clip.video_height || 1080;
            return width / height;
        } catch (error) {
            return 16 / 9; // Default aspect ratio
        }
    }

    /**
     * Get viral score from clip analysis
     */
    getViralScore(clip) {
        try {
            if (clip.viral_score !== undefined) {
                return clip.viral_score;
            }
            
            if (clip.analysis_results?.viral_score !== undefined) {
                return clip.analysis_results.viral_score;
            }

            // Calculate from other metrics if viral score not available
            const analysis = clip.analysis_results || {};
            const engagement = analysis.engagement_score || 0;
            const trending = analysis.trending_score || 0;
            const quality = analysis.quality_score || 0;

            return Math.round((engagement * 0.4 + trending * 0.4 + quality * 0.2) * 100);
        } catch (error) {
            return 0;
        }
    }

    /**
     * Get viral score range name
     */
    getViralRange(score) {
        if (score >= 90) return 'Extremely_Viral_90-100';
        if (score >= 80) return 'High_Viral_80-89';
        if (score >= 70) return 'Good_Viral_70-79';
        if (score >= 60) return 'Moderate_Viral_60-69';
        return 'Low_Viral_0-59';
    }

    /**
     * Get organization summary for logging
     */
    getOrganizationSummary(organizedClips) {
        const summary = {
            totalCategories: Object.keys(organizedClips).length,
            categoryBreakdown: {},
            totalClips: 0
        };

        Object.entries(organizedClips).forEach(([category, data]) => {
            const clipCount = data.clips ? data.clips.length : 0;
            summary.categoryBreakdown[category] = clipCount;
            summary.totalClips += clipCount;
        });

        return summary;
    }

    /**
     * Validate organization structure
     */
    validateOrganization(organizedClips, originalClips) {
        let totalOrganizedClips = 0;
        
        Object.values(organizedClips).forEach(category => {
            if (category.clips) {
                totalOrganizedClips += category.clips.length;
            }
        });

        const isValid = totalOrganizedClips === originalClips.length;
        
        if (!isValid) {
            this.logger.warn(`Organization validation failed: ${totalOrganizedClips} organized vs ${originalClips.length} original clips`);
        }

        return {
            isValid,
            originalCount: originalClips.length,
            organizedCount: totalOrganizedClips,
            categories: Object.keys(organizedClips).length
        };
    }
}

module.exports = FolderOrganizer;
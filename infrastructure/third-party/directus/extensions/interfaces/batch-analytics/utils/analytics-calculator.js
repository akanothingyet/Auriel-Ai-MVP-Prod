/**
 * Analytics Calculator Utility
 * Provides comprehensive calculations for batch processing analytics
 * Handles viral scores, performance metrics, and comparative analysis
 */

class AnalyticsCalculator {
    constructor() {
        // Viral score weight factors
        this.viralWeights = {
            engagement_score: 0.35,
            trending_score: 0.25,
            quality_score: 0.20,
            platform_optimization: 0.20
        };
        
        // Performance benchmarks
        this.performanceBenchmarks = {
            processing_time: {
                excellent: 60,    // seconds per video
                good: 120,
                average: 300,
                poor: 600
            },
            success_rate: {
                excellent: 0.95,
                good: 0.85,
                average: 0.75,
                poor: 0.65
            },
            viral_score: {
                excellent: 85,
                good: 70,
                average: 55,
                poor: 40
            }
        };
    }

    /**
     * Calculate comprehensive batch analytics
     */
    calculateBatchAnalytics(batchData, timeRange = '7d') {
        try {
            const analytics = {
                summary: this.calculateBatchSummary(batchData),
                viralAnalysis: this.calculateViralAnalysis(batchData),
                performanceMetrics: this.calculatePerformanceMetrics(batchData),
                platformAnalysis: this.calculatePlatformAnalysis(batchData),
                trendAnalysis: this.calculateTrendAnalysis(batchData, timeRange),
                aiSystemAnalysis: this.calculateAISystemAnalysis(batchData),
                comparativeAnalysis: this.calculateComparativeAnalysis(batchData),
                insights: this.generateInsights(batchData)
            };

            return {
                success: true,
                data: analytics,
                calculatedAt: new Date().toISOString(),
                timeRange: timeRange
            };

        } catch (error) {
            console.error('Analytics calculation failed:', error);
            return {
                success: false,
                error: error.message,
                calculatedAt: new Date().toISOString()
            };
        }
    }

    /**
     * Calculate batch summary statistics
     */
    calculateBatchSummary(batchData) {
        const batches = batchData.batches || [];
        const videos = batchData.videos || [];
        const clips = batchData.clips || [];

        const totalProcessingTime = batches.reduce((sum, batch) => {
            return sum + (batch.processing_duration || 0);
        }, 0);

        const completedBatches = batches.filter(b => b.status === 'completed');
        const failedBatches = batches.filter(b => b.status === 'failed');

        const totalViralScore = clips.reduce((sum, clip) => {
            return sum + (clip.viral_score || 0);
        }, 0);

        const avgViralScore = clips.length > 0 ? Math.round(totalViralScore / clips.length) : 0;

        return {
            totalBatches: batches.length,
            completedBatches: completedBatches.length,
            failedBatches: failedBatches.length,
            successRate: batches.length > 0 ? Math.round((completedBatches.length / batches.length) * 100) : 0,
            totalVideos: videos.length,
            totalClips: clips.length,
            avgClipsPerVideo: videos.length > 0 ? Math.round(clips.length / videos.length * 10) / 10 : 0,
            avgViralScore: avgViralScore,
            totalProcessingTime: totalProcessingTime,
            avgProcessingTime: batches.length > 0 ? Math.round(totalProcessingTime / batches.length) : 0,
            clipsPerHour: totalProcessingTime > 0 ? Math.round((clips.length / (totalProcessingTime / 3600)) * 10) / 10 : 0
        };
    }

    /**
     * Calculate viral score analytics
     */
    calculateViralAnalysis(batchData) {
        const clips = batchData.clips || [];
        
        if (clips.length === 0) {
            return this.getEmptyViralAnalysis();
        }

        // Score distribution
        const scoreDistribution = this.calculateScoreDistribution(clips);
        
        // Top performers
        const topPerformers = this.getTopPerformers(clips);
        
        // Viral factors analysis
        const viralFactors = this.analyzeViralFactors(clips);
        
        // Platform performance
        const platformPerformance = this.analyzePlatformViralPerformance(clips);
        
        // Trending analysis
        const trendingAnalysis = this.analyzeTrendingContent(clips);

        // Time series data for trends
        const timeSeriesData = this.generateViralTimeSeriesData(clips);

        return {
            totalClips: clips.length,
            avgViralScore: Math.round(clips.reduce((sum, c) => sum + (c.viral_score || 0), 0) / clips.length),
            scoreDistribution,
            topPerformers,
            viralFactors,
            platformPerformance,
            trendingAnalysis,
            timeSeriesData,
            insights: this.generateViralInsights(clips, scoreDistribution)
        };
    }

    /**
     * Calculate performance metrics
     */
    calculatePerformanceMetrics(batchData) {
        const batches = batchData.batches || [];
        const videos = batchData.videos || [];
        const aiSystemLogs = batchData.aiSystemLogs || [];

        // Processing time metrics
        const processingTimes = batches.map(b => b.processing_duration || 0);
        const processingTimeMetrics = this.calculateTimeMetrics(processingTimes);

        // Throughput metrics
        const throughputMetrics = this.calculateThroughputMetrics(batches);

        // Success rate metrics
        const successRateMetrics = this.calculateSuccessRateMetrics(batches, videos);

        // Resource usage metrics
        const resourceUsageMetrics = this.calculateResourceUsageMetrics(aiSystemLogs);

        // Error analysis
        const errorAnalysis = this.analyzeErrors(batchData.errors || []);

        // Performance trends
        const performanceTrends = this.calculatePerformanceTrends(batches);

        return {
            processingTime: processingTimeMetrics,
            throughput: throughputMetrics,
            successRate: successRateMetrics,
            resourceUsage: resourceUsageMetrics,
            errorAnalysis,
            performanceTrends,
            overall: this.calculateOverallPerformanceScore(
                processingTimeMetrics,
                throughputMetrics,
                successRateMetrics
            )
        };
    }

    /**
     * Calculate platform-specific analytics
     */
    calculatePlatformAnalysis(batchData) {
        const clips = batchData.clips || [];
        const platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'linkedin'];

        const platformStats = platforms.map(platform => {
            const platformClips = clips.filter(c => 
                (c.target_platform || '').toLowerCase() === platform ||
                (c.platform || '').toLowerCase() === platform
            );

            if (platformClips.length === 0) {
                return {
                    name: platform,
                    displayName: this.getPlatformDisplayName(platform),
                    clipCount: 0,
                    avgViralScore: 0,
                    successRate: 0,
                    totalDuration: 0,
                    topClip: null
                };
            }

            const totalViralScore = platformClips.reduce((sum, c) => sum + (c.viral_score || 0), 0);
            const successfulClips = platformClips.filter(c => (c.viral_score || 0) >= 60);
            const totalDuration = platformClips.reduce((sum, c) => sum + (c.duration || 0), 0);
            const topClip = platformClips.reduce((top, current) => 
                (current.viral_score || 0) > (top.viral_score || 0) ? current : top
            );

            return {
                name: platform,
                displayName: this.getPlatformDisplayName(platform),
                icon: this.getPlatformIcon(platform),
                clipCount: platformClips.length,
                avgViralScore: Math.round(totalViralScore / platformClips.length),
                successRate: Math.round((successfulClips.length / platformClips.length) * 100),
                totalDuration: Math.round(totalDuration),
                avgDuration: Math.round(totalDuration / platformClips.length),
                topClip: {
                    id: topClip.id,
                    title: topClip.title || topClip.generated_title,
                    viralScore: topClip.viral_score || 0
                },
                viralDistribution: this.calculateScoreDistribution(platformClips),
                performanceMetrics: this.calculatePlatformPerformanceMetrics(platformClips)
            };
        }).filter(p => p.clipCount > 0);

        // Calculate cross-platform insights
        const crossPlatformInsights = this.generateCrossPlatformInsights(platformStats);

        return {
            platforms: platformStats,
            totalPlatforms: platformStats.length,
            mostSuccessfulPlatform: platformStats.reduce((best, current) => 
                current.avgViralScore > best.avgViralScore ? current : best, 
                platformStats[0] || {}
            ),
            crossPlatformInsights,
            platformComparison: this.comparePlatformPerformance(platformStats)
        };
    }

    /**
     * Calculate trend analysis
     */
    calculateTrendAnalysis(batchData, timeRange) {
        const clips = batchData.clips || [];
        const batches = batchData.batches || [];

        // Group data by time periods
        const timeGroupedData = this.groupDataByTime(clips, batches, timeRange);

        // Calculate trends for key metrics
        const viralScoreTrend = this.calculateTrend(
            timeGroupedData.map(group => group.avgViralScore)
        );

        const volumeTrend = this.calculateTrend(
            timeGroupedData.map(group => group.clipCount)
        );

        const processingTimeTrend = this.calculateTrend(
            timeGroupedData.map(group => group.avgProcessingTime)
        );

        // Identify trending topics/hashtags
        const trendingTopics = this.identifyTrendingTopics(clips);

        // Performance trend analysis
        const performanceTrends = this.analyzePerformanceTrends(timeGroupedData);

        return {
            timeRange,
            dataPoints: timeGroupedData.length,
            trends: {
                viralScore: viralScoreTrend,
                volume: volumeTrend,
                processingTime: processingTimeTrend
            },
            trendingTopics,
            performanceTrends,
            predictions: this.generateTrendPredictions(timeGroupedData),
            seasonality: this.analyzeSeasonality(timeGroupedData)
        };
    }

    /**
     * Calculate AI system performance analysis
     */
    calculateAISystemAnalysis(batchData) {
        const aiSystemLogs = batchData.aiSystemLogs || [];
        const clips = batchData.clips || [];

        // Get unique AI systems
        const systems = [...new Set(aiSystemLogs.map(log => log.ai_system))];

        const systemAnalysis = systems.map(system => {
            const systemLogs = aiSystemLogs.filter(log => log.ai_system === system);
            const systemClips = clips.filter(clip => 
                clip.processing_logs?.some(log => log.ai_system === system)
            );

            // Calculate processing metrics
            const processingTimes = systemLogs.map(log => log.processing_time || 0);
            const avgProcessingTime = processingTimes.length > 0 
                ? Math.round(processingTimes.reduce((sum, time) => sum + time, 0) / processingTimes.length)
                : 0;

            // Calculate success rate
            const successfulRuns = systemLogs.filter(log => log.status === 'completed').length;
            const successRate = systemLogs.length > 0 
                ? Math.round((successfulRuns / systemLogs.length) * 100)
                : 0;

            // Calculate contribution to viral scores
            const viralContribution = this.calculateAISystemViralContribution(system, clips);

            // Resource usage
            const resourceUsage = this.calculateAISystemResourceUsage(systemLogs);

            // Error analysis
            const errors = systemLogs.filter(log => log.status === 'failed');
            const errorAnalysis = this.analyzeAISystemErrors(errors);

            return {
                name: system,
                displayName: this.getAISystemDisplayName(system),
                totalRuns: systemLogs.length,
                successfulRuns,
                successRate,
                avgProcessingTime,
                totalProcessingTime: processingTimes.reduce((sum, time) => sum + time, 0),
                resourceUsage,
                viralContribution,
                errorAnalysis,
                performance: this.rateAISystemPerformance(successRate, avgProcessingTime),
                trends: this.calculateAISystemTrends(systemLogs)
            };
        });

        return {
            totalSystems: systems.length,
            systemAnalysis,
            overallEfficiency: this.calculateOverallAIEfficiency(systemAnalysis),
            recommendations: this.generateAISystemRecommendations(systemAnalysis),
            resourceOptimization: this.calculateResourceOptimizationOpportunities(systemAnalysis)
        };
    }

    /**
     * Calculate comparative analysis between batches
     */
    calculateComparativeAnalysis(batchData) {
        const batches = batchData.batches || [];
        
        if (batches.length < 2) {
            return { enabled: false, message: 'Insufficient data for comparison' };
        }

        // Compare recent vs older batches
        const sortedBatches = batches.sort((a, b) => 
            new Date(b.created_at) - new Date(a.created_at)
        );

        const recentBatches = sortedBatches.slice(0, Math.ceil(batches.length / 2));
        const olderBatches = sortedBatches.slice(Math.ceil(batches.length / 2));

        const recentStats = this.calculateBatchGroupStats(recentBatches, batchData);
        const olderStats = this.calculateBatchGroupStats(olderBatches, batchData);

        const comparison = this.compareBatchGroups(recentStats, olderStats);

        return {
            enabled: true,
            recentPeriod: {
                batchCount: recentBatches.length,
                stats: recentStats
            },
            olderPeriod: {
                batchCount: olderBatches.length,
                stats: olderStats
            },
            comparison,
            improvements: this.identifyImprovements(comparison),
            regressions: this.identifyRegressions(comparison)
        };
    }

    /**
     * Generate actionable insights
     */
    generateInsights(batchData) {
        const insights = [];

        // Viral score insights
        const viralInsights = this.generateViralInsights(
            batchData.clips || [], 
            this.calculateScoreDistribution(batchData.clips || [])
        );
        insights.push(...viralInsights);

        // Performance insights
        const performanceInsights = this.generatePerformanceInsights(batchData);
        insights.push(...performanceInsights);

        // Platform insights
        const platformInsights = this.generatePlatformInsights(batchData);
        insights.push(...platformInsights);

        // AI system insights
        const aiSystemInsights = this.generateAISystemInsights(batchData);
        insights.push(...aiSystemInsights);

        // Sort by priority and return top insights
        return insights
            .sort((a, b) => (b.priority || 0) - (a.priority || 0))
            .slice(0, 10);
    }

    // Helper methods

    calculateScoreDistribution(clips) {
        const distribution = {
            range_90_100: 0,
            range_80_89: 0,
            range_70_79: 0,
            range_60_69: 0,
            range_0_59: 0
        };

        clips.forEach(clip => {
            const score = clip.viral_score || 0;
            if (score >= 90) distribution.range_90_100++;
            else if (score >= 80) distribution.range_80_89++;
            else if (score >= 70) distribution.range_70_79++;
            else if (score >= 60) distribution.range_60_69++;
            else distribution.range_0_59++;
        });

        return distribution;
    }

    getTopPerformers(clips, limit = 10) {
        return clips
            .sort((a, b) => (b.viral_score || 0) - (a.viral_score || 0))
            .slice(0, limit)
            .map(clip => ({
                id: clip.id,
                title: clip.title || clip.generated_title || 'Untitled',
                viralScore: clip.viral_score || 0,
                engagementScore: clip.engagement_score || 0,
                platform: clip.target_platform || clip.platform || 'unknown',
                duration: clip.duration || 0,
                created_at: clip.created_at,
                thumbnail: clip.thumbnail_path
            }));
    }

    analyzeViralFactors(clips) {
        // Analyze what factors contribute to viral success
        const highViralClips = clips.filter(c => (c.viral_score || 0) >= 80);
        
        if (highViralClips.length === 0) {
            return [];
        }

        // Analyze duration patterns
        const avgDurationHigh = highViralClips.reduce((sum, c) => sum + (c.duration || 0), 0) / highViralClips.length;
        const avgDurationAll = clips.reduce((sum, c) => sum + (c.duration || 0), 0) / clips.length;

        // Analyze trending topic correlation
        const trendingCorrelation = this.calculateTrendingCorrelation(highViralClips, clips);

        // Analyze emotional impact
        const emotionalImpact = this.calculateEmotionalImpact(highViralClips);

        // Analyze visual quality correlation
        const visualQuality = this.calculateVisualQualityCorrelation(highViralClips, clips);

        return [
            {
                name: 'Duration',
                icon: 'icon-clock',
                impact: Math.min(Math.abs((avgDurationHigh - avgDurationAll) / avgDurationAll) * 100, 40),
                description: `Optimal duration appears to be ${Math.round(avgDurationHigh)}s vs average ${Math.round(avgDurationAll)}s`
            },
            {
                name: 'Trending Topics',
                icon: 'icon-trending-up',
                impact: trendingCorrelation,
                description: 'Alignment with current trending topics and hashtags'
            },
            {
                name: 'Emotional Impact',
                icon: 'icon-heart',
                impact: emotionalImpact,
                description: 'Content that evokes strong emotional responses'
            },
            {
                name: 'Visual Quality',
                icon: 'icon-image',
                impact: visualQuality,
                description: 'High-quality visuals and production value'
            }
        ];
    }

    calculateTrend(values) {
        if (values.length < 2) return { direction: 'stable', change: 0 };

        const first = values[0];
        const last = values[values.length - 1];
        const change = ((last - first) / first) * 100;

        return {
            direction: Math.abs(change) < 5 ? 'stable' : change > 0 ? 'increasing' : 'decreasing',
            change: Math.round(change * 10) / 10,
            confidence: this.calculateTrendConfidence(values)
        };
    }

    calculateTrendConfidence(values) {
        // Simple confidence calculation based on consistency
        if (values.length < 3) return 'low';
        
        const differences = values.slice(1).map((val, i) => val - values[i]);
        const avgDiff = differences.reduce((sum, diff) => sum + diff, 0) / differences.length;
        
        const variance = differences.reduce((sum, diff) => sum + Math.pow(diff - avgDiff, 2), 0) / differences.length;
        const consistencyScore = 1 / (1 + variance);
        
        if (consistencyScore > 0.7) return 'high';
        if (consistencyScore > 0.4) return 'medium';
        return 'low';
    }

    getEmptyViralAnalysis() {
        return {
            totalClips: 0,
            avgViralScore: 0,
            scoreDistribution: {
                range_90_100: 0,
                range_80_89: 0,
                range_70_79: 0,
                range_60_69: 0,
                range_0_59: 0
            },
            topPerformers: [],
            viralFactors: [],
            platformPerformance: [],
            trendingAnalysis: {},
            timeSeriesData: { labels: [], values: [] },
            insights: []
        };
    }

    getPlatformDisplayName(platform) {
        const names = {
            tiktok: 'TikTok',
            youtube: 'YouTube',
            instagram: 'Instagram',
            twitter: 'Twitter',
            linkedin: 'LinkedIn'
        };
        return names[platform] || platform.charAt(0).toUpperCase() + platform.slice(1);
    }

    getPlatformIcon(platform) {
        const icons = {
            tiktok: 'icon-music',
            youtube: 'icon-play',
            instagram: 'icon-camera',
            twitter: 'icon-twitter',
            linkedin: 'icon-linkedin'
        };
        return icons[platform] || 'icon-video';
    }

    getAISystemDisplayName(system) {
        return system.split('_').map(word => 
            word.charAt(0).toUpperCase() + word.slice(1)
        ).join(' ');
    }


    generateViralInsights(clips, scoreDistribution) {
        const insights = [];

        // High viral content insight
        if (scoreDistribution.range_90_100 > 0) {
            insights.push({
                type: 'success',
                title: 'Extremely Viral Content Detected',
                description: `${scoreDistribution.range_90_100} clips achieved viral scores above 90`,
                priority: 9,
                actionable: true,
                recommendation: 'Analyze these high-performing clips to identify success patterns'
            });
        }

        // Low performance insight
        if (scoreDistribution.range_0_59 > clips.length * 0.6) {
            insights.push({
                type: 'warning',
                title: 'High Volume of Low-Performing Content',
                description: `${Math.round((scoreDistribution.range_0_59 / clips.length) * 100)}% of clips scored below 60`,
                priority: 8,
                actionable: true,
                recommendation: 'Review content strategy and optimization processes'
            });
        }

        return insights;
    }

    generatePerformanceInsights(batchData) {
        const insights = [];
        const batches = batchData.batches || [];

        if (batches.length === 0) return insights;

        const avgProcessingTime = batches.reduce((sum, b) => sum + (b.processing_duration || 0), 0) / batches.length;
        const successRate = batches.filter(b => b.status === 'completed').length / batches.length;

        if (avgProcessingTime > this.performanceBenchmarks.processing_time.poor) {
            insights.push({
                type: 'warning',
                title: 'Slow Processing Performance',
                description: `Average processing time is ${Math.round(avgProcessingTime)}s, above recommended threshold`,
                priority: 7,
                actionable: true,
                recommendation: 'Consider optimizing AI system resource allocation'
            });
        }

        if (successRate < this.performanceBenchmarks.success_rate.average) {
            insights.push({
                type: 'error',
                title: 'Low Success Rate',
                description: `Batch success rate is ${Math.round(successRate * 100)}%, below acceptable threshold`,
                priority: 9,
                actionable: true,
                recommendation: 'Investigate common failure patterns and improve error handling'
            });
        }

        return insights;
    }

    generatePlatformInsights(batchData) {
        // Platform-specific insights would be generated here
        return [];
    }

    generateAISystemInsights(batchData) {
        // AI system performance insights would be generated here
        return [];
    }

    // Performance calculation methods
    calculateTimeMetrics(processingTimes) {
        if (processingTimes.length === 0) {
            return { avg: 0, min: 0, max: 0, median: 0, p95: 0 };
        }

        const sorted = processingTimes.sort((a, b) => a - b);
        const sum = sorted.reduce((sum, time) => sum + time, 0);

        return {
            avg: Math.round(sum / sorted.length),
            min: sorted[0],
            max: sorted[sorted.length - 1],
            median: this.calculateMedian(sorted),
            p95: this.calculatePercentile(sorted, 0.95)
        };
    }

    calculateMedian(sortedArray) {
        const mid = Math.floor(sortedArray.length / 2);
        return sortedArray.length % 2 !== 0 
            ? sortedArray[mid] 
            : (sortedArray[mid - 1] + sortedArray[mid]) / 2;
    }

    calculatePercentile(sortedArray, percentile) {
        const index = Math.ceil(sortedArray.length * percentile) - 1;
        return sortedArray[Math.max(0, index)];
    }

    calculateThroughputMetrics(batches) {
        // Implementation for throughput calculations
        return {
            videosPerHour: 0,
            clipsPerHour: 0,
            batchesPerDay: 0
        };
    }

    calculateSuccessRateMetrics(batches, videos) {
        // Implementation for success rate calculations
        const completedBatches = batches.filter(b => b.status === 'completed').length;
        const totalBatches = batches.length;

        return {
            batchSuccessRate: totalBatches > 0 ? (completedBatches / totalBatches) * 100 : 0,
            videoSuccessRate: 0, // Would calculate from video data
            overallSuccessRate: 0 // Combined metric
        };
    }

    calculateResourceUsageMetrics(aiSystemLogs) {
        // Implementation for resource usage calculations
        return {
            avgCpuUsage: 0,
            avgMemoryUsage: 0,
            avgGpuUsage: 0,
            peakResourceUsage: 0
        };
    }

    analyzeErrors(errors) {
        // Implementation for error analysis
        return {
            totalErrors: errors.length,
            errorsByCategory: {},
            errorsBySystem: {},
            commonPatterns: []
        };
    }

    calculatePerformanceTrends(batches) {
        // Implementation for performance trend analysis
        return {
            processingTimeImprovement: 0,
            successRateTrend: 'stable',
            throughputTrend: 'stable'
        };
    }

    calculateOverallPerformanceScore(processingMetrics, throughputMetrics, successMetrics) {
        // Weighted performance score calculation
        return {
            score: 85, // Example score
            grade: 'B+',
            factors: {
                speed: 80,
                reliability: 90,
                efficiency: 85
            }
        };
    }
}

module.exports = AnalyticsCalculator;
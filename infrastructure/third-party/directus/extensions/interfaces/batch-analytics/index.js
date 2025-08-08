/**
 * Batch Analytics Dashboard Interface
 * Comprehensive analytics and reporting interface for batch processing results
 * Displays viral potential, performance metrics, and AI system analytics
 */

export default {
    id: 'batch-analytics',
    name: 'Batch Analytics Dashboard',
    description: 'Comprehensive analytics and reporting for batch processing results',
    icon: 'analytics',
    component: {
        template: `
            <div class="batch-analytics-dashboard" v-loading="loading">
                <!-- Dashboard Header -->
                <div class="analytics-header">
                    <div class="header-stats">
                        <div class="stat-card">
                            <div class="stat-value">{{ batchSummary.totalBatches || 0 }}</div>
                            <div class="stat-label">Total Batches</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">{{ batchSummary.totalVideos || 0 }}</div>
                            <div class="stat-label">Videos Processed</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">{{ batchSummary.totalClips || 0 }}</div>
                            <div class="stat-label">Clips Generated</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">{{ batchSummary.avgViralScore || 0 }}%</div>
                            <div class="stat-label">Avg Viral Score</div>
                        </div>
                    </div>
                    
                    <div class="analytics-controls">
                        <div class="time-filter">
                            <label>Time Range:</label>
                            <select v-model="selectedTimeRange" @change="refreshAnalytics">
                                <option value="24h">Last 24 Hours</option>
                                <option value="7d">Last 7 Days</option>
                                <option value="30d">Last 30 Days</option>
                                <option value="90d">Last 90 Days</option>
                                <option value="all">All Time</option>
                            </select>
                        </div>
                        
                        <div class="export-controls">
                            <button @click="exportReport" :disabled="loading" class="export-btn">
                                <i class="icon-download"></i>
                                Export Report
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Analytics Content -->
                <div class="analytics-content">
                    <!-- Viral Score Analytics -->
                    <div class="analytics-section">
                        <div class="section-header">
                            <h3>Viral Potential Analysis</h3>
                            <div class="section-controls">
                                <button @click="refreshViralAnalytics" class="refresh-btn">
                                    <i class="icon-refresh"></i>
                                </button>
                            </div>
                        </div>
                        <ViralScoreAnalytics 
                            :data="viralAnalytics" 
                            :loading="viralAnalyticsLoading"
                            @drill-down="onViralDrillDown"
                        />
                    </div>

                    <!-- Performance Metrics -->
                    <div class="analytics-section">
                        <div class="section-header">
                            <h3>Performance Metrics</h3>
                            <div class="section-controls">
                                <select v-model="performanceMetric" @change="refreshPerformanceMetrics">
                                    <option value="processing_time">Processing Time</option>
                                    <option value="throughput">Throughput</option>
                                    <option value="success_rate">Success Rate</option>
                                    <option value="resource_usage">Resource Usage</option>
                                </select>
                            </div>
                        </div>
                        <PerformanceMetrics 
                            :data="performanceMetrics" 
                            :metric="performanceMetric"
                            :loading="performanceMetricsLoading"
                            @metric-selected="onMetricSelected"
                        />
                    </div>

                    <!-- AI Systems Report -->
                    <div class="analytics-section">
                        <div class="section-header">
                            <h3>AI Systems Performance</h3>
                            <div class="section-controls">
                                <div class="system-filter">
                                    <select v-model="selectedAISystem" @change="refreshAISystemsReport">
                                        <option value="all">All Systems</option>
                                        <option v-for="system in aiSystems" :key="system.id" :value="system.id">
                                            {{ system.name }}
                                        </option>
                                    </select>
                                </div>
                            </div>
                        </div>
                        <AISystemsReport 
                            :data="aiSystemsReport" 
                            :selectedSystem="selectedAISystem"
                            :loading="aiSystemsReportLoading"
                            @system-selected="onAISystemSelected"
                        />
                    </div>

                    <!-- Platform Distribution -->
                    <div class="analytics-section">
                        <div class="section-header">
                            <h3>Platform Distribution</h3>
                        </div>
                        <PlatformDistribution 
                            :data="platformDistribution" 
                            :loading="platformDistributionLoading"
                            @platform-selected="onPlatformSelected"
                        />
                    </div>

                    <!-- Comparative Analysis -->
                    <div class="analytics-section" v-if="comparativeAnalysis.enabled">
                        <div class="section-header">
                            <h3>Batch Comparison</h3>
                            <div class="section-controls">
                                <button @click="configureBatchComparison" class="config-btn">
                                    Configure Comparison
                                </button>
                            </div>
                        </div>
                        <ComparativeAnalysis 
                            :data="comparativeAnalysis.data" 
                            :loading="comparativeAnalysisLoading"
                            @comparison-updated="onComparisonUpdated"
                        />
                    </div>

                    <!-- Trending Insights -->
                    <div class="analytics-section">
                        <div class="section-header">
                            <h3>Trending Insights</h3>
                        </div>
                        <TrendingInsights 
                            :data="trendingInsights" 
                            :loading="trendingInsightsLoading"
                            @insight-selected="onInsightSelected"
                        />
                    </div>
                </div>

                <!-- Analytics Modals -->
                <div v-if="showDrillDownModal" class="modal-overlay" @click="closeDrillDownModal">
                    <div class="drill-down-modal" @click.stop>
                        <div class="modal-header">
                            <h3>{{ drillDownData.title }}</h3>
                            <button @click="closeDrillDownModal" class="close-btn">&times;</button>
                        </div>
                        <div class="modal-content">
                            <component 
                                :is="drillDownComponent" 
                                :data="drillDownData" 
                                @close="closeDrillDownModal"
                            />
                        </div>
                    </div>
                </div>

                <!-- Export Progress -->
                <div v-if="exportProgress.active" class="export-progress-overlay">
                    <div class="export-progress-modal">
                        <h3>Exporting Analytics Report</h3>
                        <div class="progress-bar">
                            <div class="progress-fill" :style="{ width: exportProgress.percentage + '%' }"></div>
                        </div>
                        <p>{{ exportProgress.status }}</p>
                        <button @click="cancelExport" class="cancel-btn">Cancel</button>
                    </div>
                </div>
            </div>
        `,
        
        props: {
            value: {
                type: [Object, Array],
                default: null
            }
        },

        data() {
            return {
                loading: false,
                selectedTimeRange: '7d',
                performanceMetric: 'processing_time',
                selectedAISystem: 'all',
                
                // Analytics data
                batchSummary: {},
                viralAnalytics: {},
                performanceMetrics: {},
                aiSystemsReport: {},
                platformDistribution: {},
                comparativeAnalysis: { enabled: false, data: {} },
                trendingInsights: {},
                
                // Loading states
                viralAnalyticsLoading: false,
                performanceMetricsLoading: false,
                aiSystemsReportLoading: false,
                platformDistributionLoading: false,
                comparativeAnalysisLoading: false,
                trendingInsightsLoading: false,
                
                // UI state
                showDrillDownModal: false,
                drillDownData: {},
                drillDownComponent: null,
                
                // Export state
                exportProgress: {
                    active: false,
                    percentage: 0,
                    status: ''
                },
                
                // Configuration
                aiSystems: [],
                refreshInterval: null
            };
        },

        async mounted() {
            await this.initializeAnalytics();
            this.startAutoRefresh();
        },

        beforeDestroy() {
            if (this.refreshInterval) {
                clearInterval(this.refreshInterval);
            }
        },

        methods: {
            async initializeAnalytics() {
                this.loading = true;
                
                try {
                    // Initialize all analytics components
                    await Promise.all([
                        this.loadBatchSummary(),
                        this.loadAISystems(),
                        this.refreshAllAnalytics()
                    ]);
                } catch (error) {
                    console.error('Failed to initialize analytics:', error);
                    this.$notify.error('Failed to load analytics data');
                } finally {
                    this.loading = false;
                }
            },

            async loadBatchSummary() {
                try {
                    const response = await this.$api.get('/batch-analytics/summary', {
                        params: { timeRange: this.selectedTimeRange }
                    });
                    this.batchSummary = response.data;
                } catch (error) {
                    console.error('Failed to load batch summary:', error);
                }
            },

            async loadAISystems() {
                try {
                    const response = await this.$api.get('/batch-analytics/ai-systems');
                    this.aiSystems = response.data;
                } catch (error) {
                    console.error('Failed to load AI systems:', error);
                }
            },

            async refreshAnalytics() {
                await Promise.all([
                    this.loadBatchSummary(),
                    this.refreshAllAnalytics()
                ]);
            },

            async refreshAllAnalytics() {
                await Promise.all([
                    this.refreshViralAnalytics(),
                    this.refreshPerformanceMetrics(),
                    this.refreshAISystemsReport(),
                    this.refreshPlatformDistribution(),
                    this.refreshTrendingInsights()
                ]);
            },

            async refreshViralAnalytics() {
                this.viralAnalyticsLoading = true;
                try {
                    const response = await this.$api.get('/batch-analytics/viral-analysis', {
                        params: { timeRange: this.selectedTimeRange }
                    });
                    this.viralAnalytics = response.data;
                } catch (error) {
                    console.error('Failed to refresh viral analytics:', error);
                } finally {
                    this.viralAnalyticsLoading = false;
                }
            },

            async refreshPerformanceMetrics() {
                this.performanceMetricsLoading = true;
                try {
                    const response = await this.$api.get('/batch-analytics/performance-metrics', {
                        params: { 
                            timeRange: this.selectedTimeRange,
                            metric: this.performanceMetric 
                        }
                    });
                    this.performanceMetrics = response.data;
                } catch (error) {
                    console.error('Failed to refresh performance metrics:', error);
                } finally {
                    this.performanceMetricsLoading = false;
                }
            },

            async refreshAISystemsReport() {
                this.aiSystemsReportLoading = true;
                try {
                    const response = await this.$api.get('/batch-analytics/ai-systems-report', {
                        params: { 
                            timeRange: this.selectedTimeRange,
                            system: this.selectedAISystem 
                        }
                    });
                    this.aiSystemsReport = response.data;
                } catch (error) {
                    console.error('Failed to refresh AI systems report:', error);
                } finally {
                    this.aiSystemsReportLoading = false;
                }
            },

            async refreshPlatformDistribution() {
                this.platformDistributionLoading = true;
                try {
                    const response = await this.$api.get('/batch-analytics/platform-distribution', {
                        params: { timeRange: this.selectedTimeRange }
                    });
                    this.platformDistribution = response.data;
                } catch (error) {
                    console.error('Failed to refresh platform distribution:', error);
                } finally {
                    this.platformDistributionLoading = false;
                }
            },

            async refreshTrendingInsights() {
                this.trendingInsightsLoading = true;
                try {
                    const response = await this.$api.get('/batch-analytics/trending-insights', {
                        params: { timeRange: this.selectedTimeRange }
                    });
                    this.trendingInsights = response.data;
                } catch (error) {
                    console.error('Failed to refresh trending insights:', error);
                } finally {
                    this.trendingInsightsLoading = false;
                }
            },

            async exportReport() {
                this.exportProgress.active = true;
                this.exportProgress.percentage = 0;
                this.exportProgress.status = 'Preparing report...';

                try {
                    // Start export process
                    const response = await this.$api.post('/batch-analytics/export-report', {
                        timeRange: this.selectedTimeRange,
                        includeCharts: true,
                        format: 'comprehensive'
                    });

                    const exportId = response.data.exportId;
                    
                    // Poll for progress
                    await this.pollExportProgress(exportId);
                    
                } catch (error) {
                    console.error('Export failed:', error);
                    this.$notify.error('Failed to export report');
                } finally {
                    this.exportProgress.active = false;
                }
            },

            async pollExportProgress(exportId) {
                const pollInterval = setInterval(async () => {
                    try {
                        const response = await this.$api.get(\`/batch-analytics/export-status/\${exportId}\`);
                        const status = response.data;
                        
                        this.exportProgress.percentage = status.progress || 0;
                        this.exportProgress.status = status.status || 'Processing...';
                        
                        if (status.completed) {
                            clearInterval(pollInterval);
                            this.downloadExportedReport(status.downloadUrl);
                            this.exportProgress.active = false;
                        } else if (status.failed) {
                            clearInterval(pollInterval);
                            throw new Error(status.error || 'Export failed');
                        }
                        
                    } catch (error) {
                        clearInterval(pollInterval);
                        throw error;
                    }
                }, 2000);
            },

            downloadExportedReport(downloadUrl) {
                const link = document.createElement('a');
                link.href = downloadUrl;
                link.download = \`batch-analytics-report-\${new Date().toISOString().split('T')[0]}.pdf\`;
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                
                this.$notify.success('Report downloaded successfully');
            },

            cancelExport() {
                this.exportProgress.active = false;
                // Cancel export API call would go here
            },

            startAutoRefresh() {
                // Refresh every 5 minutes
                this.refreshInterval = setInterval(() => {
                    this.refreshAnalytics();
                }, 5 * 60 * 1000);
            },

            // Event handlers
            onViralDrillDown(data) {
                this.drillDownData = {
                    title: 'Viral Score Analysis',
                    ...data
                };
                this.drillDownComponent = 'ViralScoreDrillDown';
                this.showDrillDownModal = true;
            },

            onMetricSelected(metric) {
                this.performanceMetric = metric;
                this.refreshPerformanceMetrics();
            },

            onAISystemSelected(systemId) {
                this.selectedAISystem = systemId;
                this.refreshAISystemsReport();
            },

            onPlatformSelected(platform) {
                // Filter analytics by platform
                console.log('Platform selected:', platform);
            },

            async configureBatchComparison() {
                // Open batch comparison configuration modal
                console.log('Configure batch comparison');
            },

            onComparisonUpdated(comparisonData) {
                this.comparativeAnalysis.data = comparisonData;
            },

            onInsightSelected(insight) {
                console.log('Insight selected:', insight);
            },

            closeDrillDownModal() {
                this.showDrillDownModal = false;
                this.drillDownData = {};
                this.drillDownComponent = null;
            }
        },

        components: {
            ViralScoreAnalytics: () => import('./components/ViralScoreAnalytics.vue'),
            PerformanceMetrics: () => import('./components/PerformanceMetrics.vue'),
            AISystemsReport: () => import('./components/AISystemsReport.vue'),
            PlatformDistribution: () => import('./components/PlatformDistribution.vue'),
            ComparativeAnalysis: () => import('./components/ComparativeAnalysis.vue'),
            TrendingInsights: () => import('./components/TrendingInsights.vue')
        }
    }
};
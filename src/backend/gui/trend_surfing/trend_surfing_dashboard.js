/**
 * Real-Time Trend Surfing Dashboard JavaScript
 * Advanced interactive dashboard for trend detection and viral moment hijacking
 */

class TrendSurfingDashboard {
    constructor() {
        this.trends = [];
        this.opportunities = [];
        this.alerts = [];
        this.newsItems = [];
        
        this.charts = {};
        this.updateInterval = null;
        this.websocket = null;
        
        this.init();
    }

    async init() {
        this.setupEventListeners();
        this.initializeLucideIcons();
        this.setupTabNavigation();
        this.setupModals();
        
        // Load initial data
        await this.loadInitialData();
        
        // Start real-time updates
        this.startRealTimeUpdates();
        
        // Initialize charts
        this.initializeCharts();
        
        console.log('🎯 Trend Surfing Dashboard initialized');
    }

    setupEventListeners() {
        // Refresh buttons
        document.getElementById('refreshTrends')?.addEventListener('click', () => {
            this.refreshTrends();
        });

        // Filter buttons
        document.getElementById('platformFilter')?.addEventListener('change', (e) => {
            this.filterTrends('platform', e.target.value);
        });

        document.getElementById('categoryFilter')?.addEventListener('change', (e) => {
            this.filterTrends('category', e.target.value);
        });

        // Action buttons
        document.getElementById('createContentBtn')?.addEventListener('click', () => {
            this.openContentModal();
        });

        document.getElementById('generateContent')?.addEventListener('click', () => {
            this.generateContentCampaign();
        });

        // News controls
        document.getElementById('newsAutoRefresh')?.addEventListener('click', (e) => {
            this.toggleAutoRefresh(e.target);
        });

        // Modal close handlers
        document.querySelectorAll('.modal-close').forEach(btn => {
            btn.addEventListener('click', (e) => {
                this.closeModal(e.target.dataset.modal);
            });
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            this.handleKeyboardShortcuts(e);
        });

        // Click outside modal to close
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    this.closeModal(modal.id);
                }
            });
        });
    }

    initializeLucideIcons() {
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
    }

    setupTabNavigation() {
        const tabs = document.querySelectorAll('.nav-tab');
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                this.switchTab(tab.dataset.tab);
            });
        });
    }

    switchTab(tabName) {
        // Update active tab
        document.querySelectorAll('.nav-tab').forEach(tab => {
            tab.classList.remove('active');
        });
        document.querySelector(`[data-tab="${tabName}"]`)?.classList.add('active');

        // Update active content
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        document.getElementById(`${tabName}-tab`)?.classList.add('active');

        // Load tab-specific data
        this.loadTabData(tabName);
    }

    async loadTabData(tabName) {
        this.showLoading();

        try {
            switch (tabName) {
                case 'overview':
                    await this.loadOverviewData();
                    break;
                case 'trends':
                    await this.loadTrendsData();
                    break;
                case 'hijacking':
                    await this.loadHijackingData();
                    break;
                case 'news':
                    await this.loadNewsData();
                    break;
                case 'analytics':
                    await this.loadAnalyticsData();
                    break;
            }
        } catch (error) {
            console.error('Error loading tab data:', error);
            this.showNotification('Error loading data', 'error');
        } finally {
            this.hideLoading();
        }
    }

    async loadInitialData() {
        this.showLoading();

        try {
            // Simulate API calls with realistic data
            await Promise.all([
                this.loadTrends(),
                this.loadOpportunities(),
                this.loadAlerts(),
                this.loadNews()
            ]);

            this.renderOverview();
            this.updateHeaderStats();
        } catch (error) {
            console.error('Error loading initial data:', error);
            this.showNotification('Failed to load dashboard data', 'error');
        } finally {
            this.hideLoading();
        }
    }

    async loadTrends() {
        // Simulate trend data from our backend systems
        this.trends = [
            {
                id: 'trend_001',
                keyword: '#AIRevolution',
                platform: 'twitter',
                score: 0.92,
                velocity: 0.85,
                sentiment: 0.7,
                description: 'AI breakthrough changes everything - viral discussion across platforms',
                metrics: {
                    engagement: 250000,
                    reach: 1200000,
                    shares: 45000
                },
                category: 'technology',
                urgency: 'high',
                timeWindow: 120,
                competition: 'medium'
            },
            {
                id: 'trend_002',
                keyword: '#CreatorEconomy',
                platform: 'tiktok',
                score: 0.88,
                velocity: 0.92,
                sentiment: 0.5,
                description: 'New monetization strategies going viral on TikTok',
                metrics: {
                    engagement: 180000,
                    reach: 890000,
                    shares: 32000
                },
                category: 'business',
                urgency: 'critical',
                timeWindow: 45,
                competition: 'high'
            },
            {
                id: 'trend_003',
                keyword: 'Video Editing Hack',
                platform: 'youtube',
                score: 0.78,
                velocity: 0.67,
                sentiment: 0.8,
                description: 'Simple editing technique makes any video look professional',
                metrics: {
                    engagement: 95000,
                    reach: 450000,
                    shares: 18500
                },
                category: 'education',
                urgency: 'medium',
                timeWindow: 240,
                competition: 'low'
            },
            {
                id: 'trend_004',
                keyword: '#ViralDance',
                platform: 'instagram',
                score: 0.85,
                velocity: 0.89,
                sentiment: 0.9,
                description: 'New dance trend spreading rapidly across Instagram Reels',
                metrics: {
                    engagement: 320000,
                    reach: 1500000,
                    shares: 65000
                },
                category: 'entertainment',
                urgency: 'high',
                timeWindow: 90,
                competition: 'high'
            },
            {
                id: 'trend_005',
                keyword: 'Algorithm Update',
                platform: 'all',
                score: 0.73,
                velocity: 0.55,
                sentiment: -0.2,
                description: 'Major platform algorithm changes affecting creators',
                metrics: {
                    engagement: 125000,
                    reach: 650000,
                    shares: 28000
                },
                category: 'news',
                urgency: 'medium',
                timeWindow: 360,
                competition: 'medium'
            }
        ];
    }

    async loadOpportunities() {
        // Generate hijacking opportunities based on trends
        this.opportunities = this.trends.map(trend => {
            const strategies = ['early_rider', 'peak_surfer', 'contrarian_angle', 'educational_hijack', 'remix_hijack'];
            const strategy = strategies[Math.floor(Math.random() * strategies.length)];
            
            return {
                id: `opp_${trend.id}`,
                trend: trend,
                strategy: strategy,
                title: this.generateContentTitle(trend, strategy),
                description: this.generateOpportunityDescription(trend, strategy),
                successProbability: Math.random() * 0.4 + 0.6, // 60-100%
                estimatedReach: Math.floor(Math.random() * 500000) + 100000,
                effort: ['low', 'medium', 'high'][Math.floor(Math.random() * 3)],
                risk: ['low', 'medium', 'high'][Math.floor(Math.random() * 3)],
                timeWindow: Math.floor(Math.random() * 360) + 60,
                platforms: this.getRecommendedPlatforms(strategy),
                hashtags: this.generateHashtags(trend),
                competitiveAdvantage: this.generateCompetitiveAdvantage(strategy)
            };
        });
    }

    async loadAlerts() {
        this.alerts = [
            {
                id: 'alert_001',
                priority: 'critical',
                title: 'Viral Moment Detected: #AIRevolution',
                description: 'Explosive growth detected - 300% increase in mentions in last hour. Optimal hijacking window: 2 hours.',
                timestamp: new Date(Date.now() - 15 * 60 * 1000), // 15 minutes ago
                actions: ['Create Content', 'Set Alert', 'Analyze']
            },
            {
                id: 'alert_002',
                priority: 'high',
                title: 'Breaking News Opportunity',
                description: 'Major tech announcement creating content opportunities. Early adopter advantage available.',
                timestamp: new Date(Date.now() - 45 * 60 * 1000), // 45 minutes ago
                actions: ['View Details', 'Create Response']
            },
            {
                id: 'alert_003',
                priority: 'medium',
                title: 'Competitor Analysis Alert',
                description: '5 competitors jumping on #CreatorEconomy trend. Differentiation strategy recommended.',
                timestamp: new Date(Date.now() - 90 * 60 * 1000), // 90 minutes ago
                actions: ['Analyze Competition', 'Find Angle']
            }
        ];
    }

    async loadNews() {
        this.newsItems = [
            {
                id: 'news_001',
                headline: 'New AI Tool Revolutionizes Content Creation',
                summary: 'Revolutionary AI technology promises to transform how creators produce content, with early adopters seeing 300% engagement increase.',
                source: 'TechCrunch',
                category: 'technology',
                urgency: 'critical',
                timestamp: new Date(Date.now() - 30 * 60 * 1000),
                opportunities: [
                    'Create explainer video',
                    'Share first-hand experience',
                    'Predict industry impact'
                ]
            },
            {
                id: 'news_002',
                headline: 'Platform Algorithm Update Affects Millions',
                summary: 'Major social media platform announces significant algorithm changes, impacting creator visibility and engagement patterns.',
                source: 'Social Media Today',
                category: 'business',
                urgency: 'high',
                timestamp: new Date(Date.now() - 120 * 60 * 1000),
                opportunities: [
                    'Algorithm analysis video',
                    'Creator adaptation guide',
                    'Platform comparison content'
                ]
            },
            {
                id: 'news_003',
                headline: 'Viral Creator Reaches 100M Followers',
                summary: 'Rising star breaks follower milestone using innovative content strategy, inspiring new wave of creators.',
                source: 'Creator Economy Report',
                category: 'entertainment',
                urgency: 'medium',
                timestamp: new Date(Date.now() - 180 * 60 * 1000),
                opportunities: [
                    'Success story breakdown',
                    'Strategy analysis',
                    'Inspiration content'
                ]
            }
        ];
    }

    renderOverview() {
        this.renderAlerts();
        this.renderTrends();
        this.updateStats();
    }

    renderAlerts() {
        const alertList = document.getElementById('alertList');
        if (!alertList) return;

        alertList.innerHTML = this.alerts.map(alert => `
            <div class="alert-item" data-priority="${alert.priority}">
                <div class="alert-header">
                    <span class="alert-priority">${alert.priority}</span>
                    <span class="alert-time">${this.formatTimeAgo(alert.timestamp)}</span>
                </div>
                <div class="alert-title">${alert.title}</div>
                <div class="alert-description">${alert.description}</div>
                <div class="alert-actions">
                    ${alert.actions.map(action => `
                        <button class="alert-action" onclick="dashboard.handleAlertAction('${alert.id}', '${action}')">
                            ${action}
                        </button>
                    `).join('')}
                </div>
            </div>
        `).join('');
    }

    renderTrends() {
        const trendGrid = document.getElementById('trendGrid');
        if (!trendGrid) return;

        const visibleTrends = this.trends.slice(0, 6); // Show top 6 in overview

        trendGrid.innerHTML = visibleTrends.map(trend => `
            <div class="trend-card" onclick="dashboard.selectTrend('${trend.id}')">
                <div class="trend-header">
                    <span class="trend-platform">${trend.platform}</span>
                    <span class="trend-score">${Math.round(trend.score * 100)}%</span>
                </div>
                <div class="trend-keyword">${trend.keyword}</div>
                <div class="trend-description">${trend.description}</div>
                <div class="trend-metrics">
                    <div class="trend-metric">
                        <span class="trend-metric-value">${this.formatNumber(trend.metrics.engagement)}</span>
                        <span class="trend-metric-label">Engagement</span>
                    </div>
                    <div class="trend-metric">
                        <span class="trend-metric-value">${this.formatNumber(trend.metrics.reach)}</span>
                        <span class="trend-metric-label">Reach</span>
                    </div>
                    <div class="trend-metric">
                        <span class="trend-metric-value">${trend.timeWindow}m</span>
                        <span class="trend-metric-label">Window</span>
                    </div>
                </div>
            </div>
        `).join('');
    }

    async loadTrendsData() {
        const trendDetails = document.getElementById('trendDetails');
        if (!trendDetails) return;

        trendDetails.innerHTML = this.trends.map(trend => `
            <div class="trend-detail-card">
                <div class="trend-detail-header">
                    <div>
                        <h3>${trend.keyword}</h3>
                        <span class="trend-platform">${trend.platform}</span>
                    </div>
                    <div class="trend-stats">
                        <span class="trend-score">Score: ${Math.round(trend.score * 100)}%</span>
                        <span class="trend-velocity">Velocity: ${Math.round(trend.velocity * 100)}%</span>
                    </div>
                </div>
                <p class="trend-description">${trend.description}</p>
                <div class="trend-metrics-grid">
                    <div class="metric">
                        <span class="metric-value">${this.formatNumber(trend.metrics.engagement)}</span>
                        <span class="metric-label">Engagement</span>
                    </div>
                    <div class="metric">
                        <span class="metric-value">${this.formatNumber(trend.metrics.reach)}</span>
                        <span class="metric-label">Reach</span>
                    </div>
                    <div class="metric">
                        <span class="metric-value">${this.formatNumber(trend.metrics.shares)}</span>
                        <span class="metric-label">Shares</span>
                    </div>
                    <div class="metric">
                        <span class="metric-value">${trend.timeWindow}m</span>
                        <span class="metric-label">Time Window</span>
                    </div>
                </div>
                <div class="trend-actions">
                    <button class="btn primary" onclick="dashboard.createContentForTrend('${trend.id}')">
                        Create Content
                    </button>
                    <button class="btn secondary" onclick="dashboard.analyzeTrend('${trend.id}')">
                        Analyze
                    </button>
                </div>
            </div>
        `).join('');
    }

    async loadHijackingData() {
        this.renderOpportunities();
    }

    renderOpportunities() {
        const opportunityList = document.getElementById('opportunityList');
        if (!opportunityList) return;

        opportunityList.innerHTML = this.opportunities.map(opp => `
            <div class="opportunity-card" onclick="dashboard.selectOpportunity('${opp.id}')">
                <div class="opportunity-header">
                    <div>
                        <div class="opportunity-title">${opp.title}</div>
                        <span class="opportunity-strategy">${this.formatStrategy(opp.strategy)}</span>
                    </div>
                </div>
                <div class="opportunity-metrics">
                    <div class="opportunity-metric">
                        <span class="opportunity-metric-value">${Math.round(opp.successProbability * 100)}%</span>
                        <span class="opportunity-metric-label">Success Rate</span>
                    </div>
                    <div class="opportunity-metric">
                        <span class="opportunity-metric-value">${this.formatNumber(opp.estimatedReach)}</span>
                        <span class="opportunity-metric-label">Est. Reach</span>
                    </div>
                    <div class="opportunity-metric">
                        <span class="opportunity-metric-value">${opp.effort}</span>
                        <span class="opportunity-metric-label">Effort</span>
                    </div>
                    <div class="opportunity-metric">
                        <span class="opportunity-metric-value">${opp.timeWindow}m</span>
                        <span class="opportunity-metric-label">Window</span>
                    </div>
                </div>
                <div class="opportunity-description">${opp.description}</div>
                <div class="opportunity-actions">
                    <button class="opportunity-action" onclick="dashboard.buildCampaign('${opp.id}')">
                        Build Campaign
                    </button>
                    <button class="opportunity-action secondary" onclick="dashboard.viewDetails('${opp.id}')">
                        View Details
                    </button>
                </div>
            </div>
        `).join('');
    }

    async loadNewsData() {
        const newsList = document.getElementById('newsList');
        if (!newsList) return;

        newsList.innerHTML = this.newsItems.map(news => `
            <div class="news-item">
                <div class="news-header">
                    <span class="news-source">${news.source}</span>
                    <span class="news-urgency">${news.urgency}</span>
                </div>
                <div class="news-title">${news.headline}</div>
                <div class="news-summary">${news.summary}</div>
                <div class="news-actions">
                    <button class="btn primary" onclick="dashboard.createNewsContent('${news.id}')">
                        Create Content
                    </button>
                    <button class="btn secondary" onclick="dashboard.analyzeNews('${news.id}')">
                        Analyze
                    </button>
                </div>
            </div>
        `).join('');

        this.renderContentIdeas();
    }

    renderContentIdeas() {
        const contentIdeas = document.getElementById('contentIdeas');
        if (!contentIdeas) return;

        const ideas = this.generateContentIdeas();

        contentIdeas.innerHTML = ideas.map(idea => `
            <div class="idea-card">
                <div class="idea-title">${idea.title}</div>
                <div class="idea-description">${idea.description}</div>
                <div class="idea-platforms">
                    ${idea.platforms.map(platform => `<span class="platform-tag">${platform}</span>`).join('')}
                </div>
                <button class="btn primary" onclick="dashboard.useIdea('${idea.id}')">
                    Use This Idea
                </button>
            </div>
        `).join('');
    }

    generateContentIdeas() {
        return this.newsItems.flatMap(news => 
            news.opportunities.map((opp, index) => ({
                id: `${news.id}_${index}`,
                title: opp,
                description: `Create ${opp.toLowerCase()} based on: ${news.headline}`,
                platforms: this.getRecommendedPlatforms('educational_hijack'),
                newsId: news.id
            }))
        );
    }

    async loadAnalyticsData() {
        // Update metric cards with animated numbers
        this.updateMetricCards();
        
        // Update charts
        this.updateAnalyticsCharts();
    }

    updateMetricCards() {
        const metrics = [
            { id: 'trendSuccessRate', value: 87, change: 12 },
            { id: 'avgReachBoost', value: 245, change: 38 },
            { id: 'avgResponseTime', value: 23, change: -15 },
            { id: 'hijackSuccess', value: 73, change: 8 }
        ];

        metrics.forEach(metric => {
            this.animateMetric(metric.id, metric.value, metric.change);
        });
    }

    animateMetric(id, targetValue, change) {
        const element = document.querySelector(`[data-metric="${id}"]`);
        if (!element) return;

        let currentValue = 0;
        const increment = targetValue / 60; // 60 frames for smooth animation
        
        const animate = () => {
            currentValue += increment;
            if (currentValue >= targetValue) {
                currentValue = targetValue;
                element.textContent = this.formatMetricValue(id, targetValue);
                return;
            }
            element.textContent = this.formatMetricValue(id, Math.floor(currentValue));
            requestAnimationFrame(animate);
        };
        
        animate();
    }

    formatMetricValue(id, value) {
        switch (id) {
            case 'trendSuccessRate':
            case 'hijackSuccess':
                return `${value}%`;
            case 'avgReachBoost':
                return `${value}%`;
            case 'avgResponseTime':
                return `${value} min`;
            default:
                return value.toString();
        }
    }

    initializeCharts() {
        this.initializeTrendChart();
        this.initializePerformanceChart();
        this.initializePlatformChart();
    }

    initializeTrendChart() {
        const ctx = document.getElementById('trendChart');
        if (!ctx) return;

        const trendData = this.trends.slice(0, 5).map(trend => ({
            label: trend.keyword,
            data: this.generateTimeSeriesData(),
            borderColor: this.getChartColor(trend.platform),
            backgroundColor: this.getChartColor(trend.platform, 0.1),
            tension: 0.4
        }));

        this.charts.trendChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: this.generateTimeLabels(),
                datasets: trendData
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: '#A3A3A3'
                        }
                    }
                },
                scales: {
                    x: {
                        ticks: { color: '#A3A3A3' },
                        grid: { color: '#404040' }
                    },
                    y: {
                        ticks: { color: '#A3A3A3' },
                        grid: { color: '#404040' }
                    }
                }
            }
        });
    }

    initializePerformanceChart() {
        const ctx = document.getElementById('performanceChart');
        if (!ctx) return;

        this.charts.performanceChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                datasets: [{
                    label: 'Success Rate (%)',
                    data: [78, 82, 85, 79, 87, 91, 89],
                    borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                    backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                    tension: 0.4
                }, {
                    label: 'Reach Boost (%)',
                    data: [220, 235, 245, 228, 250, 267, 255],
                    borderColor: 'hsl(270, 95%, 75%)',
                    backgroundColor: 'hsla(270, 95%, 75%, 0.1)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: { color: '#A3A3A3' }
                    }
                },
                scales: {
                    x: {
                        ticks: { color: '#A3A3A3' },
                        grid: { color: '#404040' }
                    },
                    y: {
                        ticks: { color: '#A3A3A3' },
                        grid: { color: '#404040' }
                    }
                }
            }
        });
    }

    initializePlatformChart() {
        const ctx = document.getElementById('platformChart');
        if (!ctx) return;

        this.charts.platformChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['TikTok', 'Instagram', 'YouTube', 'Twitter', 'Other'],
                datasets: [{
                    data: [35, 28, 20, 12, 5],
                    backgroundColor: [
                        'hsl(262.1, 83.3%, 57.8%)',
                        'hsl(270, 95%, 75%)',
                        'hsl(252, 95%, 75%)',
                        'hsl(280, 95%, 75%)',
                        'hsl(242, 95%, 75%)'
                    ],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { color: '#A3A3A3' }
                    }
                }
            }
        });
    }

    updateAnalyticsCharts() {
        // Update charts with new data
        if (this.charts.performanceChart) {
            // Add new data point and remove old one
            const chart = this.charts.performanceChart;
            chart.data.datasets[0].data.push(Math.floor(Math.random() * 20) + 80);
            chart.data.datasets[1].data.push(Math.floor(Math.random() * 50) + 230);
            
            if (chart.data.datasets[0].data.length > 7) {
                chart.data.datasets[0].data.shift();
                chart.data.datasets[1].data.shift();
            }
            
            chart.update();
        }
    }

    generateTimeSeriesData() {
        return Array.from({ length: 24 }, () => Math.floor(Math.random() * 100));
    }

    generateTimeLabels() {
        const labels = [];
        for (let i = 23; i >= 0; i--) {
            const time = new Date();
            time.setHours(time.getHours() - i);
            labels.push(time.getHours().toString().padStart(2, '0') + ':00');
        }
        return labels;
    }

    getChartColor(platform, alpha = 1) {
        const colors = {
            tiktok: `hsla(262.1, 83.3%, 57.8%, ${alpha})`,
            instagram: `hsla(270, 95%, 75%, ${alpha})`,
            youtube: `hsla(252, 95%, 75%, ${alpha})`,
            twitter: `hsla(280, 95%, 75%, ${alpha})`,
            all: `hsla(242, 95%, 75%, ${alpha})`
        };
        return colors[platform] || colors.all;
    }

    // Modal Management
    setupModals() {
        // Modal setup is handled in event listeners
    }

    openContentModal() {
        const modal = document.getElementById('contentModal');
        modal?.classList.add('active');
        
        // Populate trend options
        this.populateTrendSelect();
    }

    closeModal(modalId) {
        const modal = document.getElementById(modalId);
        modal?.classList.remove('active');
    }

    populateTrendSelect() {
        const select = document.getElementById('trendSelect');
        if (!select) return;

        select.innerHTML = '<option value="">Choose a trending topic...</option>' +
            this.trends.map(trend => `
                <option value="${trend.id}">${trend.keyword} (${Math.round(trend.score * 100)}%)</option>
            `).join('');

        select.addEventListener('change', (e) => {
            if (e.target.value) {
                this.updateContentForm(e.target.value);
            }
        });
    }

    updateContentForm(trendId) {
        const trend = this.trends.find(t => t.id === trendId);
        if (!trend) return;

        const strategy = document.getElementById('strategySelect')?.value || 'early_rider';
        const contentIdea = this.generateContentTitle(trend, strategy);
        const hashtags = this.generateHashtags(trend).join(' ');

        document.getElementById('contentIdea').value = contentIdea;
        document.getElementById('hashtags').value = hashtags;
    }

    // Content Generation
    generateContentTitle(trend, strategy) {
        const templates = {
            early_rider: `Jumping on ${trend.keyword} before it explodes everywhere`,
            peak_surfer: `My take on ${trend.keyword} - everyone's talking about this`,
            contrarian_angle: `Unpopular opinion about ${trend.keyword} (controversial)`,
            educational_hijack: `${trend.keyword} explained - what you need to know`,
            remix_hijack: `My version of the ${trend.keyword} trend (with a twist)`
        };

        return templates[strategy] || `Creating content about ${trend.keyword}`;
    }

    generateOpportunityDescription(trend, strategy) {
        const descriptions = {
            early_rider: `Get ahead of the curve by creating content before ${trend.keyword} reaches peak virality. Low competition, high reward potential.`,
            peak_surfer: `Capitalize on maximum visibility during ${trend.keyword}'s peak moment. High engagement potential with increased competition.`,
            contrarian_angle: `Stand out from the crowd with a contrarian perspective on ${trend.keyword}. Moderate risk but high differentiation.`,
            educational_hijack: `Position yourself as an expert by explaining ${trend.keyword} to your audience. High value content with sustained performance.`,
            remix_hijack: `Put your creative spin on ${trend.keyword} while maintaining trend recognition. High creativity requirement with viral potential.`
        };

        return descriptions[strategy] || `Create content related to ${trend.keyword}`;
    }

    generateHashtags(trend) {
        const baseHashtags = [trend.keyword];
        const categoryHashtags = {
            technology: ['#Tech', '#Innovation', '#AI', '#Future'],
            business: ['#Business', '#Entrepreneur', '#Success', '#Growth'],
            education: ['#Education', '#Learning', '#Tips', '#HowTo'],
            entertainment: ['#Entertainment', '#Fun', '#Viral', '#Trending']
        };

        const category = trend.category || 'entertainment';
        return [...baseHashtags, ...categoryHashtags[category].slice(0, 3)];
    }

    getRecommendedPlatforms(strategy) {
        const platformMap = {
            early_rider: ['TikTok', 'Twitter', 'Instagram'],
            peak_surfer: ['TikTok', 'Instagram', 'Twitter'],
            contrarian_angle: ['Twitter', 'YouTube', 'TikTok'],
            educational_hijack: ['YouTube', 'Instagram', 'TikTok'],
            remix_hijack: ['TikTok', 'Instagram', 'YouTube']
        };

        return platformMap[strategy] || ['TikTok', 'Instagram', 'YouTube'];
    }

    generateCompetitiveAdvantage(strategy) {
        const advantages = {
            early_rider: 'First-mover advantage with minimal competition',
            peak_surfer: 'Maximum visibility during peak viral moment',
            contrarian_angle: 'Stand out from crowd with unique perspective',
            educational_hijack: 'Value-add positioning as expert/educator',
            remix_hijack: 'Creative differentiation with recognizable elements'
        };

        return advantages[strategy] || 'Strategic viral moment capitalization';
    }

    // Event Handlers
    handleAlertAction(alertId, action) {
        const alert = this.alerts.find(a => a.id === alertId);
        if (!alert) return;

        switch (action) {
            case 'Create Content':
                this.openContentModal();
                break;
            case 'Set Alert':
                this.showNotification('Alert set for trend monitoring', 'success');
                break;
            case 'Analyze':
                this.analyzeTrend(alertId);
                break;
            default:
                this.showNotification(`Action: ${action}`, 'info');
        }
    }

    selectTrend(trendId) {
        const trend = this.trends.find(t => t.id === trendId);
        if (!trend) return;

        this.showTrendDetails(trend);
    }

    selectOpportunity(oppId) {
        const opportunity = this.opportunities.find(o => o.id === oppId);
        if (!opportunity) return;

        this.showOpportunityDetails(opportunity);
    }

    buildCampaign(oppId) {
        this.showNotification('Building campaign...', 'info');
        
        setTimeout(() => {
            this.showNotification('Campaign created successfully!', 'success');
            this.openCampaignBuilder(oppId);
        }, 2000);
    }

    openCampaignBuilder(oppId) {
        const campaignBuilder = document.getElementById('campaignBuilder');
        if (!campaignBuilder) return;

        const opportunity = this.opportunities.find(o => o.id === oppId);
        if (!opportunity) return;

        campaignBuilder.innerHTML = `
            <div class="campaign-content">
                <h3>Campaign: ${opportunity.title}</h3>
                <div class="campaign-details">
                    <div class="campaign-metric">
                        <span class="metric-label">Strategy:</span>
                        <span class="metric-value">${this.formatStrategy(opportunity.strategy)}</span>
                    </div>
                    <div class="campaign-metric">
                        <span class="metric-label">Success Rate:</span>
                        <span class="metric-value">${Math.round(opportunity.successProbability * 100)}%</span>
                    </div>
                    <div class="campaign-metric">
                        <span class="metric-label">Estimated Reach:</span>
                        <span class="metric-value">${this.formatNumber(opportunity.estimatedReach)}</span>
                    </div>
                    <div class="campaign-metric">
                        <span class="metric-label">Time Window:</span>
                        <span class="metric-value">${opportunity.timeWindow} minutes</span>
                    </div>
                </div>
                <div class="campaign-platforms">
                    <strong>Recommended Platforms:</strong>
                    ${opportunity.platforms.map(platform => `<span class="platform-tag">${platform}</span>`).join('')}
                </div>
                <div class="campaign-hashtags">
                    <strong>Suggested Hashtags:</strong>
                    <div class="hashtag-list">${opportunity.hashtags.join(' ')}</div>
                </div>
                <div class="campaign-actions">
                    <button class="btn primary" onclick="dashboard.executeCampaign('${oppId}')">
                        Execute Campaign
                    </button>
                    <button class="btn secondary" onclick="dashboard.saveCampaign('${oppId}')">
                        Save for Later
                    </button>
                </div>
            </div>
        `;
    }

    executeCampaign(oppId) {
        this.showLoading();
        
        setTimeout(() => {
            this.hideLoading();
            this.showNotification('Campaign launched successfully! Monitor performance in analytics.', 'success');
        }, 3000);
    }

    generateContentCampaign() {
        const trendId = document.getElementById('trendSelect')?.value;
        const strategy = document.getElementById('strategySelect')?.value;
        const platform = document.getElementById('platformSelect')?.value;

        if (!trendId || !strategy || !platform) {
            this.showNotification('Please fill in all fields', 'error');
            return;
        }

        this.showLoading();

        setTimeout(() => {
            this.hideLoading();
            this.closeModal('contentModal');
            this.showNotification('Content campaign generated! Check your dashboard.', 'success');
        }, 2000);
    }

    // Utility Functions
    filterTrends(filterType, value) {
        let filteredTrends = this.trends;

        if (value !== 'all') {
            filteredTrends = this.trends.filter(trend => {
                if (filterType === 'platform') {
                    return trend.platform === value || trend.platform === 'all';
                } else if (filterType === 'category') {
                    return trend.category === value;
                }
                return true;
            });
        }

        // Re-render trends with filtered data
        this.renderFilteredTrends(filteredTrends);
    }

    renderFilteredTrends(trends) {
        const trendGrid = document.getElementById('trendGrid');
        if (!trendGrid) return;

        trendGrid.innerHTML = trends.slice(0, 6).map(trend => `
            <div class="trend-card" onclick="dashboard.selectTrend('${trend.id}')">
                <div class="trend-header">
                    <span class="trend-platform">${trend.platform}</span>
                    <span class="trend-score">${Math.round(trend.score * 100)}%</span>
                </div>
                <div class="trend-keyword">${trend.keyword}</div>
                <div class="trend-description">${trend.description}</div>
                <div class="trend-metrics">
                    <div class="trend-metric">
                        <span class="trend-metric-value">${this.formatNumber(trend.metrics.engagement)}</span>
                        <span class="trend-metric-label">Engagement</span>
                    </div>
                    <div class="trend-metric">
                        <span class="trend-metric-value">${this.formatNumber(trend.metrics.reach)}</span>
                        <span class="trend-metric-label">Reach</span>
                    </div>
                    <div class="trend-metric">
                        <span class="trend-metric-value">${trend.timeWindow}m</span>
                        <span class="trend-metric-label">Window</span>
                    </div>
                </div>
            </div>
        `).join('');
    }

    async refreshTrends() {
        const refreshBtn = document.getElementById('refreshTrends');
        if (!refreshBtn) return;

        const icon = refreshBtn.querySelector('i');
        icon?.classList.add('animate-spin');

        try {
            await this.loadTrends();
            this.renderTrends();
            this.showNotification('Trends updated successfully', 'success');
        } catch (error) {
            this.showNotification('Failed to refresh trends', 'error');
        } finally {
            setTimeout(() => {
                icon?.classList.remove('animate-spin');
            }, 1000);
        }
    }

    toggleAutoRefresh(button) {
        const isActive = button.classList.contains('active');
        
        if (isActive) {
            button.classList.remove('active');
            this.stopRealTimeUpdates();
            this.showNotification('Auto-refresh disabled', 'info');
        } else {
            button.classList.add('active');
            this.startRealTimeUpdates();
            this.showNotification('Auto-refresh enabled', 'success');
        }
    }

    startRealTimeUpdates() {
        if (this.updateInterval) {
            clearInterval(this.updateInterval);
        }

        this.updateInterval = setInterval(() => {
            this.updateRealTimeData();
        }, 30000); // Update every 30 seconds
    }

    stopRealTimeUpdates() {
        if (this.updateInterval) {
            clearInterval(this.updateInterval);
            this.updateInterval = null;
        }
    }

    async updateRealTimeData() {
        try {
            // Simulate real-time updates
            this.updateTrendScores();
            this.updateHeaderStats();
            this.updateAnalyticsCharts();
            
            console.log('📊 Real-time data updated');
        } catch (error) {
            console.error('Error updating real-time data:', error);
        }
    }

    updateTrendScores() {
        this.trends.forEach(trend => {
            // Simulate score fluctuations
            const change = (Math.random() - 0.5) * 0.1;
            trend.score = Math.max(0, Math.min(1, trend.score + change));
            trend.velocity = Math.max(0, Math.min(1, trend.velocity + change * 0.5));
        });

        // Re-sort trends by score
        this.trends.sort((a, b) => b.score - a.score);
    }

    updateHeaderStats() {
        const activeTrends = this.trends.filter(t => t.score > 0.5).length;
        const opportunities = this.opportunities.filter(o => o.successProbability > 0.6).length;
        const alerts = this.alerts.filter(a => a.priority === 'critical').length;

        document.getElementById('activeTrends').textContent = activeTrends;
        document.getElementById('opportunities').textContent = opportunities;
        document.getElementById('alerts').textContent = alerts;

        // Update alert count badge
        document.getElementById('alertCount').textContent = alerts;
    }

    updateStats() {
        this.updateHeaderStats();
    }

    handleKeyboardShortcuts(e) {
        // Ctrl/Cmd + K to open content creation
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            this.openContentModal();
        }

        // Escape to close modals
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal.active').forEach(modal => {
                this.closeModal(modal.id);
            });
        }

        // Number keys to switch tabs
        if (e.key >= '1' && e.key <= '5') {
            const tabs = ['overview', 'trends', 'hijacking', 'news', 'analytics'];
            const tabIndex = parseInt(e.key) - 1;
            if (tabs[tabIndex]) {
                this.switchTab(tabs[tabIndex]);
            }
        }
    }

    // Utility formatters
    formatTimeAgo(timestamp) {
        const now = new Date();
        const diff = now - timestamp;
        const minutes = Math.floor(diff / 60000);

        if (minutes < 1) return 'Just now';
        if (minutes < 60) return `${minutes}m ago`;
        
        const hours = Math.floor(minutes / 60);
        if (hours < 24) return `${hours}h ago`;
        
        const days = Math.floor(hours / 24);
        return `${days}d ago`;
    }

    formatNumber(num) {
        if (num >= 1000000) {
            return (num / 1000000).toFixed(1) + 'M';
        } else if (num >= 1000) {
            return (num / 1000).toFixed(1) + 'K';
        }
        return num.toString();
    }

    formatStrategy(strategy) {
        return strategy.split('_').map(word => 
            word.charAt(0).toUpperCase() + word.slice(1)
        ).join(' ');
    }

    // Notification System
    showNotification(message, type = 'info') {
        const container = document.getElementById('notifications');
        if (!container) return;

        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <div class="notification-message">${message}</div>
            </div>
        `;

        container.appendChild(notification);

        // Auto remove after 5 seconds
        setTimeout(() => {
            notification.style.opacity = '0';
            setTimeout(() => {
                container.removeChild(notification);
            }, 300);
        }, 5000);
    }

    // Loading States
    showLoading(message = 'Analyzing trends...') {
        const overlay = document.getElementById('loadingOverlay');
        if (overlay) {
            overlay.querySelector('p').textContent = message;
            overlay.classList.add('active');
        }
    }

    hideLoading() {
        const overlay = document.getElementById('loadingOverlay');
        if (overlay) {
            overlay.classList.remove('active');
        }
    }
}

// Initialize dashboard when DOM is ready
let dashboard;

document.addEventListener('DOMContentLoaded', () => {
    dashboard = new TrendSurfingDashboard();
});

// Add CSS animation class
const style = document.createElement('style');
style.textContent = `
    .animate-spin {
        animation: spin 1s linear infinite;
    }
    
    @keyframes spin {
        from { transform: rotate(0deg); }
        to { transform: rotate(360deg); }
    }
    
    .trend-detail-card {
        background: var(--neutral-850);
        border: 1px solid var(--neutral-700);
        border-radius: var(--border-radius-lg);
        padding: var(--spacing-6);
        margin-bottom: var(--spacing-4);
    }
    
    .trend-detail-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: var(--spacing-4);
    }
    
    .trend-stats {
        display: flex;
        gap: var(--spacing-4);
    }
    
    .trend-metrics-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: var(--spacing-4);
        margin: var(--spacing-4) 0;
        padding: var(--spacing-4) 0;
        border-top: 1px solid var(--neutral-700);
        border-bottom: 1px solid var(--neutral-700);
    }
    
    .idea-card {
        background: var(--neutral-850);
        border: 1px solid var(--neutral-700);
        border-radius: var(--border-radius);
        padding: var(--spacing-4);
        margin-bottom: var(--spacing-3);
    }
    
    .idea-title {
        font-weight: 600;
        color: var(--neutral-50);
        margin-bottom: var(--spacing-2);
    }
    
    .idea-platforms {
        display: flex;
        gap: var(--spacing-2);
        margin: var(--spacing-3) 0;
    }
    
    .platform-tag {
        background: var(--violet-600);
        color: var(--neutral-50);
        padding: 2px var(--spacing-2);
        border-radius: 12px;
        font-size: 0.625rem;
        font-weight: 500;
    }
    
    .hashtag-list {
        color: var(--violet-400);
        font-weight: 500;
        margin-top: var(--spacing-2);
    }
`;

document.head.appendChild(style);
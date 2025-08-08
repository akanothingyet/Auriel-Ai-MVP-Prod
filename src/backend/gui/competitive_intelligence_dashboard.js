/**
 * Auriel AI - Competitive Intelligence Dashboard
 * Interactive JavaScript for comprehensive competitive analysis
 */

// Global state management
const dashboardState = {
    currentTab: 'overview',
    competitorData: {},
    trendData: {},
    gapAnalysis: {},
    differentiationData: {},
    marketIntelligence: {},
    charts: {},
    refreshInterval: null
};

// Color scheme for charts (Auriel violet theme)
const chartColors = {
    primary: 'hsl(262.1, 83.3%, 57.8%)',
    secondary: 'hsl(270, 95%, 75%)',
    tertiary: 'hsl(252, 95%, 75%)',
    success: 'hsl(142, 76%, 36%)',
    warning: 'hsl(43, 96%, 56%)',
    danger: 'hsl(268, 100%, 70%)',
    neutral: 'hsl(215, 25%, 55%)',
    background: 'hsl(210, 12%, 8%)',
    text: 'hsl(215, 25%, 95%)'
};

// Chart.js default configuration
Chart.defaults.color = chartColors.text;
Chart.defaults.backgroundColor = chartColors.background;
Chart.defaults.borderColor = 'hsl(215, 25%, 25%)';
Chart.defaults.font.family = 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';

// Initialize dashboard on load
document.addEventListener('DOMContentLoaded', async function() {
    await initializeDashboard();
    startAutoRefresh();
});

/**
 * Initialize dashboard with mock data and charts
 */
async function initializeDashboard() {
    showLoading('Initializing competitive intelligence dashboard...');
    
    try {
        // Load mock data (in production, this would be API calls)
        await loadMockData();
        
        // Initialize all charts
        initializeCharts();
        
        // Populate data tables and lists
        populateDataTables();
        
        // Set up event listeners
        setupEventListeners();
        
        hideLoading();
        
        console.log('Dashboard initialized successfully');
    } catch (error) {
        console.error('Dashboard initialization failed:', error);
        hideLoading();
    }
}

/**
 * Load mock data for demonstration
 */
async function loadMockData() {
    // Simulate API call delay
    await new Promise(resolve => setTimeout(resolve, 1000));
    
    // Mock competitor data
    dashboardState.competitorData = {
        competitors: [
            {
                name: 'CreatorPro',
                performanceScore: 8.5,
                growthRate: 0.23,
                threatLevel: 'High',
                keyStrengths: ['Video Quality', 'Consistency', 'Engagement'],
                platforms: ['TikTok', 'Instagram', 'YouTube'],
                contentTypes: { video: 80, image: 15, carousel: 5 },
                engagementRate: 0.086,
                followerGrowth: 0.15
            },
            {
                name: 'ContentKing',
                performanceScore: 7.8,
                growthRate: 0.18,
                threatLevel: 'Medium',
                keyStrengths: ['Trending Topics', 'Community', 'Innovation'],
                platforms: ['Instagram', 'TikTok', 'Twitter'],
                contentTypes: { video: 60, image: 30, carousel: 10 },
                engagementRate: 0.072,
                followerGrowth: 0.12
            },
            {
                name: 'ViralMaster',
                performanceScore: 7.2,
                growthRate: 0.31,
                threatLevel: 'High',
                keyStrengths: ['Viral Content', 'Speed', 'Trends'],
                platforms: ['TikTok', 'YouTube Shorts'],
                contentTypes: { video: 95, image: 3, carousel: 2 },
                engagementRate: 0.094,
                followerGrowth: 0.28
            }
        ]
    };
    
    // Mock trend data
    dashboardState.trendData = {
        emergingTrends: [
            { name: 'AI-Generated Content', strength: 0.85, growth: 0.45, platforms: ['All'] },
            { name: 'Micro-Learning Videos', strength: 0.78, growth: 0.32, platforms: ['TikTok', 'Instagram'] },
            { name: 'Interactive Polls', strength: 0.72, growth: 0.28, platforms: ['Instagram', 'Twitter'] },
            { name: 'Behind-the-Scenes', strength: 0.69, growth: 0.24, platforms: ['All'] },
            { name: 'User-Generated Challenges', strength: 0.65, growth: 0.35, platforms: ['TikTok'] }
        ],
        decliningTrends: [
            { name: 'Long-Form Posts', strength: 0.45, growth: -0.18, platforms: ['Facebook', 'LinkedIn'] },
            { name: 'Static Infographics', strength: 0.38, growth: -0.25, platforms: ['Instagram', 'Pinterest'] },
            { name: 'Generic Stock Content', strength: 0.32, growth: -0.31, platforms: ['All'] }
        ],
        viralPatterns: [
            {
                pattern: 'Hook + Problem + Solution',
                successRate: 0.73,
                avgViews: 150000,
                platforms: ['TikTok', 'Instagram'],
                examples: 3
            },
            {
                pattern: 'Day in Life Format',
                successRate: 0.68,
                avgViews: 95000,
                platforms: ['TikTok', 'YouTube'],
                examples: 5
            },
            {
                pattern: 'Before/After Reveal',
                successRate: 0.71,
                avgViews: 120000,
                platforms: ['Instagram', 'TikTok'],
                examples: 4
            }
        ]
    };
    
    // Mock gap analysis data
    dashboardState.gapAnalysis = {
        quickWins: [
            { opportunity: 'Consistent Posting Schedule', impact: 'High', difficulty: 'Low', timeframe: 'Immediate' },
            { opportunity: 'Instagram Reels Optimization', impact: 'Medium', difficulty: 'Low', timeframe: 'Weeks' },
            { opportunity: 'Community Engagement', impact: 'High', difficulty: 'Medium', timeframe: 'Weeks' }
        ],
        strategicOpportunities: [
            { opportunity: 'AI Content Creation Tools', impact: 'Very High', difficulty: 'High', timeframe: 'Months' },
            { opportunity: 'Cross-Platform Automation', impact: 'High', difficulty: 'High', timeframe: 'Months' },
            { opportunity: 'Creator Collaboration Network', impact: 'Medium', difficulty: 'Medium', timeframe: 'Quarters' }
        ]
    };
    
    // Mock differentiation data
    dashboardState.differentiationData = {
        blueOceanOpportunities: [
            { opportunity: 'AI-Powered Personalization', uniqueness: 0.9, feasibility: 0.6 },
            { opportunity: 'Real-Time Trend Integration', uniqueness: 0.8, feasibility: 0.7 },
            { opportunity: 'Community-Driven Content', uniqueness: 0.7, feasibility: 0.8 }
        ],
        innovationPathways: [
            { pathway: 'Technology Integration', timeline: '6-12 months', investment: 'High' },
            { pathway: 'Community Building', timeline: '3-9 months', investment: 'Medium' },
            { pathway: 'Content Automation', timeline: '9-18 months', investment: 'High' }
        ],
        competitiveMoats: [
            { moat: 'AI-First Approach', defensibility: 'High', sustainability: 'Long-term' },
            { moat: 'Creator Network Effects', defensibility: 'Very High', sustainability: 'Long-term' },
            { moat: 'Data Advantage', defensibility: 'Medium', sustainability: 'Medium-term' }
        ]
    };
    
    // Mock market intelligence
    dashboardState.marketIntelligence = {
        marketAttractiveness: 0.87,
        opportunityValue: 2400000,
        highPriorityGaps: 6,
        successProbability: 0.72,
        threats: [
            { threat: 'Algorithm Changes', severity: 'High', probability: 0.8 },
            { threat: 'New Competitor Entry', severity: 'Medium', probability: 0.6 },
            { threat: 'Economic Downturn', severity: 'High', probability: 0.3 }
        ],
        alerts: [
            { type: 'Critical', message: 'CreatorPro launched AI features', action: 'Accelerate AI development', timestamp: '2 hours ago' },
            { type: 'Warning', message: 'Declining engagement on Instagram', action: 'Review content strategy', timestamp: '1 day ago' },
            { type: 'Info', message: 'New trend emerging: Micro-learning', action: 'Evaluate content opportunity', timestamp: '3 days ago' }
        ]
    };
}

/**
 * Initialize all charts
 */
function initializeCharts() {
    initializeTrendVelocityChart();
    initializeCompetitiveLandscapeChart();
    initializeContentStrategyChart();
    initializeTrendForecastChart();
    initializeSuccessFactorsChart();
    initializeGapAnalysisChart();
    initializeDifferentiationMatrixChart();
    initializeThreatAssessmentChart();
}

/**
 * Initialize trend velocity chart
 */
function initializeTrendVelocityChart() {
    const ctx = document.getElementById('trend-velocity-chart');
    if (!ctx) return;
    
    const data = {
        labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
        datasets: [{
            label: 'Trend Velocity',
            data: [65, 78, 85, 92],
            borderColor: chartColors.primary,
            backgroundColor: chartColors.primary + '20',
            tension: 0.4,
            fill: true
        }]
    };
    
    dashboardState.charts.trendVelocity = new Chart(ctx, {
        type: 'line',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100
                }
            }
        }
    });
}

/**
 * Initialize competitive landscape chart
 */
function initializeCompetitiveLandscapeChart() {
    const ctx = document.getElementById('competitive-landscape-chart');
    if (!ctx) return;
    
    const data = {
        datasets: [{
            label: 'Competitors',
            data: [
                { x: 8.5, y: 23, label: 'CreatorPro' },
                { x: 7.8, y: 18, label: 'ContentKing' },
                { x: 7.2, y: 31, label: 'ViralMaster' },
                { x: 6.5, y: 12, label: 'TrendFollower' },
                { x: 5.8, y: 8, label: 'BasicCreator' }
            ],
            backgroundColor: chartColors.primary,
            borderColor: chartColors.secondary,
            borderWidth: 2,
            pointRadius: 8
        }]
    };
    
    dashboardState.charts.competitiveLandscape = new Chart(ctx, {
        type: 'scatter',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.raw.label}: Performance ${context.raw.x}, Growth ${context.raw.y}%`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: 'Performance Score'
                    },
                    min: 5,
                    max: 10
                },
                y: {
                    title: {
                        display: true,
                        text: 'Growth Rate (%)'
                    },
                    min: 0,
                    max: 35
                }
            }
        }
    });
}

/**
 * Initialize content strategy comparison chart
 */
function initializeContentStrategyChart() {
    const ctx = document.getElementById('content-strategy-chart');
    if (!ctx) return;
    
    const data = {
        labels: ['Video', 'Image', 'Carousel', 'Story', 'Live'],
        datasets: [
            {
                label: 'CreatorPro',
                data: [80, 15, 5, 0, 0],
                backgroundColor: chartColors.primary + '80'
            },
            {
                label: 'ContentKing',
                data: [60, 30, 10, 0, 0],
                backgroundColor: chartColors.secondary + '80'
            },
            {
                label: 'ViralMaster',
                data: [95, 3, 2, 0, 0],
                backgroundColor: chartColors.tertiary + '80'
            }
        ]
    };
    
    dashboardState.charts.contentStrategy = new Chart(ctx, {
        type: 'bar',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    title: {
                        display: true,
                        text: 'Content Distribution (%)'
                    }
                }
            }
        }
    });
}

/**
 * Initialize trend forecast chart
 */
function initializeTrendForecastChart() {
    const ctx = document.getElementById('trend-forecast-chart');
    if (!ctx) return;
    
    const data = {
        labels: ['Current', '30 Days', '60 Days', '90 Days'],
        datasets: [
            {
                label: 'AI Content',
                data: [85, 92, 95, 88],
                borderColor: chartColors.primary,
                tension: 0.4
            },
            {
                label: 'Micro-Learning',
                data: [78, 85, 90, 85],
                borderColor: chartColors.secondary,
                tension: 0.4
            },
            {
                label: 'Interactive Content',
                data: [72, 80, 85, 82],
                borderColor: chartColors.tertiary,
                tension: 0.4
            }
        ]
    };
    
    dashboardState.charts.trendForecast = new Chart(ctx, {
        type: 'line',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    title: {
                        display: true,
                        text: 'Trend Strength'
                    }
                }
            }
        }
    });
}

/**
 * Initialize success factors chart
 */
function initializeSuccessFactorsChart() {
    const ctx = document.getElementById('success-factors-chart');
    if (!ctx) return;
    
    const data = {
        labels: ['Consistency', 'Engagement Rate', 'Trend Timing', 'Content Quality', 'Community Building', 'Platform Optimization'],
        datasets: [{
            label: 'Importance Score',
            data: [95, 88, 82, 79, 76, 73],
            backgroundColor: [
                chartColors.primary,
                chartColors.secondary,
                chartColors.tertiary,
                chartColors.primary + '80',
                chartColors.secondary + '80',
                chartColors.tertiary + '80'
            ]
        }]
    };
    
    dashboardState.charts.successFactors = new Chart(ctx, {
        type: 'doughnut',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right'
                }
            }
        }
    });
}

/**
 * Initialize gap analysis chart
 */
function initializeGapAnalysisChart() {
    const ctx = document.getElementById('gap-analysis-chart');
    if (!ctx) return;
    
    const data = {
        datasets: [{
            label: 'Market Opportunities',
            data: [
                { x: 85, y: 90, r: 15, label: 'AI Integration' },
                { x: 75, y: 80, r: 12, label: 'Community Building' },
                { x: 65, y: 95, r: 10, label: 'Trend Automation' },
                { x: 55, y: 70, r: 8, label: 'Cross-Platform' },
                { x: 45, y: 60, r: 6, label: 'Analytics' }
            ],
            backgroundColor: chartColors.primary + '60',
            borderColor: chartColors.primary,
            borderWidth: 2
        }]
    };
    
    dashboardState.charts.gapAnalysis = new Chart(ctx, {
        type: 'bubble',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.raw.label}: Impact ${context.raw.x}, Feasibility ${context.raw.y}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: 'Market Impact'
                    },
                    min: 30,
                    max: 100
                },
                y: {
                    title: {
                        display: true,
                        text: 'Feasibility'
                    },
                    min: 50,
                    max: 100
                }
            }
        }
    });
}

/**
 * Initialize differentiation matrix chart
 */
function initializeDifferentiationMatrixChart() {
    const ctx = document.getElementById('differentiation-matrix-chart');
    if (!ctx) return;
    
    const data = {
        datasets: [{
            label: 'Differentiation Opportunities',
            data: [
                { x: 90, y: 60, label: 'AI Personalization' },
                { x: 80, y: 70, label: 'Real-Time Trends' },
                { x: 70, y: 80, label: 'Community-Driven' },
                { x: 60, y: 50, label: 'Automation Tools' }
            ],
            backgroundColor: chartColors.primary,
            borderColor: chartColors.secondary,
            borderWidth: 2,
            pointRadius: 8
        }]
    };
    
    dashboardState.charts.differentiationMatrix = new Chart(ctx, {
        type: 'scatter',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.raw.label}: Uniqueness ${context.raw.x}%, Feasibility ${context.raw.y}%`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: 'Uniqueness Score'
                    },
                    min: 40,
                    max: 100
                },
                y: {
                    title: {
                        display: true,
                        text: 'Feasibility Score'
                    },
                    min: 40,
                    max: 100
                }
            }
        }
    });
}

/**
 * Initialize threat assessment chart
 */
function initializeThreatAssessmentChart() {
    const ctx = document.getElementById('threat-assessment-chart');
    if (!ctx) return;
    
    const data = {
        labels: ['Algorithm Changes', 'New Competitors', 'Economic Factors', 'Regulatory Changes', 'Technology Disruption'],
        datasets: [{
            label: 'Threat Level',
            data: [80, 60, 30, 25, 70],
            backgroundColor: [
                chartColors.danger,
                chartColors.warning,
                chartColors.success,
                chartColors.success,
                chartColors.warning
            ]
        }]
    };
    
    dashboardState.charts.threatAssessment = new Chart(ctx, {
        type: 'bar',
        data: data,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    title: {
                        display: true,
                        text: 'Threat Level (%)'
                    }
                }
            }
        }
    });
}

/**
 * Populate data tables and lists
 */
function populateDataTables() {
    populateCompetitorPerformanceTable();
    populateCompetitorCards();
    populateEmergingTrendsList();
    populateDecliningTrendsList();
    populateViralPatterns();
    populateContentSuccessPatterns();
    populateEngagementOptimization();
    populateQuickWinsList();
    populateStrategicOpportunitiesList();
    populateBlueOceanOpportunities();
    populateInnovationPathways();
    populateCompetitiveMoats();
    populateOpportunityPipeline();
    populateAlertsList();
    populateMonitoringPriorities();
    populateRecentReports();
    populateExecutiveSummary();
    populatePositioningRecommendations();
}

/**
 * Populate competitor performance table
 */
function populateCompetitorPerformanceTable() {
    const tbody = document.getElementById('competitor-performance-table');
    if (!tbody) return;
    
    tbody.innerHTML = dashboardState.competitorData.competitors.map(competitor => `
        <tr>
            <td>
                <strong style="color: hsl(var(--violet-400));">${competitor.name}</strong>
            </td>
            <td>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${competitor.performanceScore * 10}%"></div>
                </div>
                ${competitor.performanceScore}/10
            </td>
            <td>
                <span class="metric-change ${competitor.growthRate > 0 ? 'positive' : 'negative'}">
                    ${competitor.growthRate > 0 ? '+' : ''}${(competitor.growthRate * 100).toFixed(1)}%
                </span>
            </td>
            <td>
                <span class="badge ${competitor.threatLevel === 'High' ? 'danger' : competitor.threatLevel === 'Medium' ? 'warning' : 'success'}">
                    ${competitor.threatLevel}
                </span>
            </td>
            <td>${competitor.keyStrengths.join(', ')}</td>
        </tr>
    `).join('');
}

/**
 * Populate competitor cards
 */
function populateCompetitorCards() {
    const container = document.getElementById('competitor-cards');
    if (!container) return;
    
    container.innerHTML = dashboardState.competitorData.competitors.map(competitor => `
        <div class="card">
            <div class="card-header">
                <h3 class="card-title">${competitor.name}</h3>
                <span class="badge ${competitor.threatLevel === 'High' ? 'danger' : competitor.threatLevel === 'Medium' ? 'warning' : 'success'}">
                    ${competitor.threatLevel}
                </span>
            </div>
            <ul class="item-list">
                <li>
                    <span class="item-name">Performance</span>
                    <span class="item-value">${competitor.performanceScore}/10</span>
                </li>
                <li>
                    <span class="item-name">Growth</span>
                    <span class="item-value">${(competitor.growthRate * 100).toFixed(1)}%</span>
                </li>
                <li>
                    <span class="item-name">Engagement</span>
                    <span class="item-value">${(competitor.engagementRate * 100).toFixed(1)}%</span>
                </li>
                <li>
                    <span class="item-name">Platforms</span>
                    <span class="item-value">${competitor.platforms.length}</span>
                </li>
            </ul>
        </div>
    `).join('');
}

/**
 * Populate emerging trends list
 */
function populateEmergingTrendsList() {
    const list = document.getElementById('emerging-trends-list');
    if (!list) return;
    
    list.innerHTML = dashboardState.trendData.emergingTrends.map(trend => `
        <li>
            <div>
                <div class="item-name">${trend.name}</div>
                <small style="color: hsl(var(--neutral-400));">${trend.platforms.join(', ')}</small>
            </div>
            <div>
                <div class="item-value">+${(trend.growth * 100).toFixed(0)}%</div>
                <div class="progress-bar" style="width: 60px; height: 4px;">
                    <div class="progress-fill" style="width: ${trend.strength * 100}%"></div>
                </div>
            </div>
        </li>
    `).join('');
}

/**
 * Populate declining trends list
 */
function populateDecliningTrendsList() {
    const list = document.getElementById('declining-trends-list');
    if (!list) return;
    
    list.innerHTML = dashboardState.trendData.decliningTrends.map(trend => `
        <li>
            <div>
                <div class="item-name">${trend.name}</div>
                <small style="color: hsl(var(--neutral-400));">${trend.platforms.join(', ')}</small>
            </div>
            <div>
                <div class="item-value" style="color: hsl(var(--critical-purple));">${(trend.growth * 100).toFixed(0)}%</div>
                <div class="progress-bar" style="width: 60px; height: 4px;">
                    <div class="progress-fill" style="width: ${trend.strength * 100}%; background: hsl(var(--critical-purple));"></div>
                </div>
            </div>
        </li>
    `).join('');
}

/**
 * Populate viral patterns
 */
function populateViralPatterns() {
    const container = document.getElementById('viral-patterns');
    if (!container) return;
    
    container.innerHTML = dashboardState.trendData.viralPatterns.map(pattern => `
        <div class="card">
            <div class="card-header">
                <h4 class="card-title" style="font-size: 1rem;">${pattern.pattern}</h4>
            </div>
            <ul class="item-list">
                <li>
                    <span class="item-name">Success Rate</span>
                    <span class="item-value">${(pattern.successRate * 100).toFixed(0)}%</span>
                </li>
                <li>
                    <span class="item-name">Avg Views</span>
                    <span class="item-value">${(pattern.avgViews / 1000).toFixed(0)}K</span>
                </li>
                <li>
                    <span class="item-name">Examples</span>
                    <span class="item-value">${pattern.examples}</span>
                </li>
            </ul>
        </div>
    `).join('');
}

/**
 * Populate content success patterns
 */
function populateContentSuccessPatterns() {
    const list = document.getElementById('content-success-patterns');
    if (!list) return;
    
    const patterns = [
        { pattern: 'Strong hook in first 3 seconds', impact: '85%' },
        { pattern: 'Clear value proposition', impact: '78%' },
        { pattern: 'Consistent posting schedule', impact: '72%' },
        { pattern: 'Trending audio usage', impact: '69%' },
        { pattern: 'Call-to-action inclusion', impact: '65%' }
    ];
    
    list.innerHTML = patterns.map(pattern => `
        <li>
            <span class="item-name">${pattern.pattern}</span>
            <span class="item-value">${pattern.impact}</span>
        </li>
    `).join('');
}

/**
 * Populate engagement optimization
 */
function populateEngagementOptimization() {
    const list = document.getElementById('engagement-optimization');
    if (!list) return;
    
    const optimizations = [
        { tip: 'Post during peak hours (7-9 PM)', boost: '+23%' },
        { tip: 'Use interactive elements', boost: '+19%' },
        { tip: 'Respond to comments quickly', boost: '+15%' },
        { tip: 'Cross-promote on stories', boost: '+12%' },
        { tip: 'Collaborate with other creators', boost: '+28%' }
    ];
    
    list.innerHTML = optimizations.map(opt => `
        <li>
            <span class="item-name">${opt.tip}</span>
            <span class="item-value" style="color: hsl(var(--success-500));">${opt.boost}</span>
        </li>
    `).join('');
}

/**
 * Populate quick wins list
 */
function populateQuickWinsList() {
    const list = document.getElementById('quick-wins-list');
    if (!list) return;
    
    list.innerHTML = dashboardState.gapAnalysis.quickWins.map(win => `
        <li>
            <div>
                <div class="item-name">${win.opportunity}</div>
                <small style="color: hsl(var(--neutral-400));">Impact: ${win.impact} • Timeframe: ${win.timeframe}</small>
            </div>
            <span class="badge ${win.difficulty === 'Low' ? 'success' : win.difficulty === 'Medium' ? 'warning' : 'danger'}">
                ${win.difficulty}
            </span>
        </li>
    `).join('');
}

/**
 * Populate strategic opportunities list
 */
function populateStrategicOpportunitiesList() {
    const list = document.getElementById('strategic-opportunities-list');
    if (!list) return;
    
    list.innerHTML = dashboardState.gapAnalysis.strategicOpportunities.map(opp => `
        <li>
            <div>
                <div class="item-name">${opp.opportunity}</div>
                <small style="color: hsl(var(--neutral-400));">Impact: ${opp.impact} • Timeframe: ${opp.timeframe}</small>
            </div>
            <span class="badge ${opp.difficulty === 'Low' ? 'success' : opp.difficulty === 'Medium' ? 'warning' : 'danger'}">
                ${opp.difficulty}
            </span>
        </li>
    `).join('');
}

/**
 * Populate blue ocean opportunities
 */
function populateBlueOceanOpportunities() {
    const list = document.getElementById('blue-ocean-opportunities');
    if (!list) return;
    
    list.innerHTML = dashboardState.differentiationData.blueOceanOpportunities.map(opp => `
        <li>
            <span class="item-name">${opp.opportunity}</span>
            <div>
                <small style="color: hsl(var(--neutral-400));">Uniqueness: ${(opp.uniqueness * 100).toFixed(0)}%</small>
                <div class="progress-bar" style="width: 60px; height: 4px; margin-top: 2px;">
                    <div class="progress-fill" style="width: ${opp.feasibility * 100}%"></div>
                </div>
            </div>
        </li>
    `).join('');
}

/**
 * Populate innovation pathways
 */
function populateInnovationPathways() {
    const list = document.getElementById('innovation-pathways');
    if (!list) return;
    
    list.innerHTML = dashboardState.differentiationData.innovationPathways.map(pathway => `
        <li>
            <div>
                <div class="item-name">${pathway.pathway}</div>
                <small style="color: hsl(var(--neutral-400));">Timeline: ${pathway.timeline}</small>
            </div>
            <span class="badge ${pathway.investment === 'Low' ? 'success' : pathway.investment === 'Medium' ? 'warning' : 'danger'}">
                ${pathway.investment}
            </span>
        </li>
    `).join('');
}

/**
 * Populate competitive moats
 */
function populateCompetitiveMoats() {
    const list = document.getElementById('competitive-moats');
    if (!list) return;
    
    list.innerHTML = dashboardState.differentiationData.competitiveMoats.map(moat => `
        <li>
            <div>
                <div class="item-name">${moat.moat}</div>
                <small style="color: hsl(var(--neutral-400));">${moat.sustainability}</small>
            </div>
            <span class="badge ${moat.defensibility === 'Very High' ? 'success' : moat.defensibility === 'High' ? 'primary' : 'warning'}">
                ${moat.defensibility}
            </span>
        </li>
    `).join('');
}

/**
 * Populate opportunity pipeline table
 */
function populateOpportunityPipeline() {
    const tbody = document.getElementById('opportunity-pipeline-table');
    if (!tbody) return;
    
    const opportunities = [
        { opportunity: 'AI Content Generation', type: 'Technology', impact: 'Very High', feasibility: 'Medium', timeframe: '3-6 months', priority: 'High' },
        { opportunity: 'Community Platform', type: 'Platform', impact: 'High', feasibility: 'High', timeframe: '6-12 months', priority: 'High' },
        { opportunity: 'Cross-Platform Analytics', type: 'Analytics', impact: 'Medium', feasibility: 'High', timeframe: '1-3 months', priority: 'Medium' },
        { opportunity: 'Creator Collaboration Tools', type: 'Feature', impact: 'High', feasibility: 'Medium', timeframe: '6-9 months', priority: 'Medium' }
    ];
    
    tbody.innerHTML = opportunities.map(opp => `
        <tr>
            <td><strong style="color: hsl(var(--violet-400));">${opp.opportunity}</strong></td>
            <td><span class="badge primary">${opp.type}</span></td>
            <td><span class="badge ${opp.impact === 'Very High' ? 'success' : opp.impact === 'High' ? 'primary' : 'warning'}">${opp.impact}</span></td>
            <td><span class="badge ${opp.feasibility === 'High' ? 'success' : 'warning'}">${opp.feasibility}</span></td>
            <td>${opp.timeframe}</td>
            <td><span class="badge ${opp.priority === 'High' ? 'danger' : 'warning'}">${opp.priority}</span></td>
        </tr>
    `).join('');
}

/**
 * Populate alerts list
 */
function populateAlertsList() {
    const container = document.getElementById('alerts-list');
    if (!container) return;
    
    container.innerHTML = dashboardState.marketIntelligence.alerts.map(alert => `
        <div class="card" style="margin-bottom: 1rem;">
            <div style="display: flex; justify-content: space-between; align-items: start;">
                <div style="flex: 1;">
                    <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;">
                        <span class="badge ${alert.type === 'Critical' ? 'danger' : alert.type === 'Warning' ? 'warning' : 'primary'}">
                            ${alert.type}
                        </span>
                        <small style="color: hsl(var(--neutral-400));">${alert.timestamp}</small>
                    </div>
                    <div style="font-weight: 500; margin-bottom: 0.5rem;">${alert.message}</div>
                    <div style="color: hsl(var(--neutral-400)); font-size: 0.875rem;">${alert.action}</div>
                </div>
                <button class="btn btn-secondary" style="padding: 0.25rem 0.5rem; font-size: 0.75rem;">
                    View
                </button>
            </div>
        </div>
    `).join('');
}

/**
 * Populate monitoring priorities
 */
function populateMonitoringPriorities() {
    const list = document.getElementById('monitoring-priorities');
    if (!list) return;
    
    const priorities = [
        { priority: 'AI tool adoption rates', urgency: 'High' },
        { priority: 'Platform algorithm changes', urgency: 'High' },
        { priority: 'Emerging platform growth', urgency: 'Medium' },
        { priority: 'Creator economy evolution', urgency: 'Medium' },
        { priority: 'Regulatory developments', urgency: 'Low' }
    ];
    
    list.innerHTML = priorities.map(item => `
        <li>
            <span class="item-name">${item.priority}</span>
            <span class="badge ${item.urgency === 'High' ? 'danger' : item.urgency === 'Medium' ? 'warning' : 'success'}">
                ${item.urgency}
            </span>
        </li>
    `).join('');
}

/**
 * Populate recent reports
 */
function populateRecentReports() {
    const list = document.getElementById('recent-reports');
    if (!list) return;
    
    const reports = [
        { name: 'Q4 2024 Competitive Analysis', date: '2024-01-15', type: 'Comprehensive' },
        { name: 'TikTok Trend Analysis', date: '2024-01-10', type: 'Trends' },
        { name: 'Creator Economy Report', date: '2024-01-05', type: 'Market' },
        { name: 'Gap Analysis Summary', date: '2024-01-01', type: 'Opportunities' }
    ];
    
    list.innerHTML = reports.map(report => `
        <li>
            <div>
                <div class="item-name">${report.name}</div>
                <small style="color: hsl(var(--neutral-400));">${report.date}</small>
            </div>
            <div>
                <span class="badge primary">${report.type}</span>
                <button class="btn btn-secondary" style="padding: 0.25rem 0.5rem; font-size: 0.75rem; margin-left: 0.5rem;">
                    <i data-lucide="download" style="width: 12px; height: 12px;"></i>
                </button>
            </div>
        </li>
    `).join('');
}

/**
 * Populate executive summary
 */
function populateExecutiveSummary() {
    const container = document.getElementById('executive-summary');
    if (!container) return;
    
    container.innerHTML = `
        <div style="line-height: 1.6; color: hsl(var(--neutral-300));">
            <h4 style="color: hsl(var(--violet-400)); margin-bottom: 1rem;">Key Findings</h4>
            <ul style="list-style: none; padding: 0; margin-bottom: 1.5rem;">
                <li style="margin-bottom: 0.5rem;">• Market shows strong growth trajectory with 23% increase in creator engagement</li>
                <li style="margin-bottom: 0.5rem;">• AI-powered content creation emerging as dominant trend (85% adoption rate)</li>
                <li style="margin-bottom: 0.5rem;">• Significant gap in cross-platform automation tools presents major opportunity</li>
                <li style="margin-bottom: 0.5rem;">• CreatorPro poses highest competitive threat with strong AI integration</li>
            </ul>
            
            <h4 style="color: hsl(var(--violet-400)); margin-bottom: 1rem;">Strategic Recommendations</h4>
            <ol style="padding-left: 1.5rem; color: hsl(var(--neutral-300));">
                <li style="margin-bottom: 0.5rem;">Accelerate AI content creation tool development to maintain competitive parity</li>
                <li style="margin-bottom: 0.5rem;">Invest in community-building features to differentiate from competitors</li>
                <li style="margin-bottom: 0.5rem;">Develop cross-platform automation to capture identified market gap</li>
                <li style="margin-bottom: 0.5rem;">Monitor CreatorPro's AI rollout and prepare defensive strategies</li>
            </ol>
        </div>
    `;
}

/**
 * Populate positioning recommendations
 */
function populatePositioningRecommendations() {
    const container = document.getElementById('positioning-recommendations');
    if (!container) return;
    
    container.innerHTML = `
        <div style="background: hsl(var(--neutral-800)); padding: 1rem; border-radius: 8px; margin-bottom: 1rem;">
            <h4 style="color: hsl(var(--violet-400)); margin-bottom: 0.5rem;">Primary Positioning</h4>
            <p style="color: hsl(var(--neutral-200)); margin-bottom: 0.5rem; font-weight: 500;">
                "The AI-First Creator Platform"
            </p>
            <p style="color: hsl(var(--neutral-400)); font-size: 0.875rem;">
                Position as the most advanced AI-powered content creation and optimization platform
            </p>
        </div>
        
        <div style="background: hsl(var(--neutral-800)); padding: 1rem; border-radius: 8px; margin-bottom: 1rem;">
            <h4 style="color: hsl(var(--violet-400)); margin-bottom: 0.5rem;">Secondary Positioning</h4>
            <p style="color: hsl(var(--neutral-200)); margin-bottom: 0.5rem; font-weight: 500;">
                "The Creator Community Hub"
            </p>
            <p style="color: hsl(var(--neutral-400)); font-size: 0.875rem;">
                Emphasize community building and collaboration features unique to your platform
            </p>
        </div>
        
        <div style="background: hsl(var(--neutral-800)); padding: 1rem; border-radius: 8px;">
            <h4 style="color: hsl(var(--violet-400)); margin-bottom: 0.5rem;">Differentiation Strategy</h4>
            <ul style="list-style: none; padding: 0; color: hsl(var(--neutral-400)); font-size: 0.875rem;">
                <li style="margin-bottom: 0.25rem;">• Focus on privacy-first AI that learns from user behavior</li>
                <li style="margin-bottom: 0.25rem;">• Emphasize real-time trend integration capabilities</li>
                <li style="margin-bottom: 0.25rem;">• Highlight superior cross-platform optimization</li>
            </ul>
        </div>
    `;
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    // Tab navigation
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', function() {
            const tabName = this.textContent.trim().toLowerCase().replace(/\s+/g, '-');
            showTab(tabName);
        });
    });
    
    // Refresh button
    const refreshBtn = document.querySelector('.refresh-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', refreshData);
    }
}

/**
 * Show specific tab
 */
function showTab(tabName) {
    // Hide all tab contents
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Remove active class from all nav items
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
    });
    
    // Show selected tab
    const targetTab = document.getElementById(`${tabName}-tab`);
    if (targetTab) {
        targetTab.classList.add('active');
        dashboardState.currentTab = tabName;
    }
    
    // Add active class to corresponding nav item
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        const itemText = item.textContent.trim().toLowerCase().replace(/\s+/g, '-');
        if (itemText === tabName || 
            (tabName === 'overview' && itemText === 'overview') ||
            (tabName === 'competitors' && itemText === 'competitors') ||
            (tabName === 'trends' && itemText === 'market-trends') ||
            (tabName === 'success-factors' && itemText === 'success-factors') ||
            (tabName === 'gaps' && itemText === 'gap-analysis') ||
            (tabName === 'differentiation' && itemText === 'differentiation') ||
            (tabName === 'opportunities' && itemText === 'opportunities') ||
            (tabName === 'alerts' && itemText === 'alerts') ||
            (tabName === 'reports' && itemText === 'reports')) {
            item.classList.add('active');
        }
    });
}

/**
 * Refresh dashboard data
 */
async function refreshData() {
    showLoading('Refreshing competitive intelligence data...');
    
    try {
        // Simulate API refresh
        await new Promise(resolve => setTimeout(resolve, 2000));
        
        // Reload data
        await loadMockData();
        
        // Update charts
        updateCharts();
        
        // Refresh tables and lists
        populateDataTables();
        
        hideLoading();
        
        // Show success message
        showNotification('Data refreshed successfully', 'success');
        
    } catch (error) {
        console.error('Refresh failed:', error);
        hideLoading();
        showNotification('Refresh failed. Please try again.', 'error');
    }
}

/**
 * Update all charts with new data
 */
function updateCharts() {
    Object.values(dashboardState.charts).forEach(chart => {
        if (chart && typeof chart.update === 'function') {
            chart.update();
        }
    });
}

/**
 * Generate report
 */
async function generateReport() {
    const reportType = document.getElementById('report-type').value;
    const timeframe = document.getElementById('report-timeframe').value;
    
    showLoading(`Generating ${reportType} report for ${timeframe.replace('_', ' ')}...`);
    
    try {
        // Simulate report generation
        await new Promise(resolve => setTimeout(resolve, 3000));
        
        hideLoading();
        showNotification(`${reportType} report generated successfully`, 'success');
        
        // In production, this would trigger a download
        console.log(`Generated report: ${reportType} for ${timeframe}`);
        
    } catch (error) {
        console.error('Report generation failed:', error);
        hideLoading();
        showNotification('Report generation failed. Please try again.', 'error');
    }
}

/**
 * Analyze competitor
 */
async function analyzeCompetitor() {
    const competitorName = prompt('Enter competitor name or URL:');
    if (!competitorName) return;
    
    showLoading(`Analyzing competitor: ${competitorName}...`);
    
    try {
        // Simulate competitor analysis
        await new Promise(resolve => setTimeout(resolve, 4000));
        
        hideLoading();
        showNotification(`Analysis complete for ${competitorName}`, 'success');
        
        // Refresh competitor data
        populateCompetitorCards();
        
    } catch (error) {
        console.error('Competitor analysis failed:', error);
        hideLoading();
        showNotification('Competitor analysis failed. Please try again.', 'error');
    }
}

/**
 * Show loading modal
 */
function showLoading(message = 'Loading...') {
    const modal = document.getElementById('loading-modal');
    const messageEl = document.getElementById('loading-message');
    
    if (modal && messageEl) {
        messageEl.textContent = message;
        modal.style.display = 'flex';
    }
}

/**
 * Hide loading modal
 */
function hideLoading() {
    const modal = document.getElementById('loading-modal');
    if (modal) {
        modal.style.display = 'none';
    }
}

/**
 * Show notification
 */
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: hsl(var(--${type === 'success' ? 'success-500' : type === 'error' ? 'danger-500' : 'violet-600'}));
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
        z-index: 1001;
        max-width: 400px;
        animation: slideIn 300ms ease-out;
    `;
    notification.textContent = message;
    
    // Add animation styles
    const style = document.createElement('style');
    style.textContent = `
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
    `;
    document.head.appendChild(style);
    
    document.body.appendChild(notification);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        notification.remove();
        style.remove();
    }, 5000);
}

/**
 * Start auto refresh
 */
function startAutoRefresh() {
    // Refresh every 5 minutes (300000ms)
    dashboardState.refreshInterval = setInterval(() => {
        refreshData();
    }, 300000);
}

/**
 * Stop auto refresh
 */
function stopAutoRefresh() {
    if (dashboardState.refreshInterval) {
        clearInterval(dashboardState.refreshInterval);
        dashboardState.refreshInterval = null;
    }
}

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    stopAutoRefresh();
});

// Handle window resize for responsive charts
window.addEventListener('resize', () => {
    Object.values(dashboardState.charts).forEach(chart => {
        if (chart && typeof chart.resize === 'function') {
            chart.resize();
        }
    });
});

// Export functions for global access
window.showTab = showTab;
window.refreshData = refreshData;
window.generateReport = generateReport;
window.analyzeCompetitor = analyzeCompetitor;
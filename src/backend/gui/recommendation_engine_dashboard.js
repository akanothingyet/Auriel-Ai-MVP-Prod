/**
 * Auriel AI - Advanced Recommendation Engine Dashboard
 * Interactive JavaScript functionality with real-time updates
 */

class RecommendationDashboard {
    constructor() {
        this.charts = {};
        this.currentTab = 'overview';
        this.updateInterval = 30000; // 30 seconds
        this.autoUpdateEnabled = true;
        
        this.init();
    }
    
    init() {
        this.setupTabNavigation();
        this.initializeCharts();
        this.setupEventListeners();
        this.startAutoUpdate();
        this.initializeLucideIcons();
    }
    
    initializeLucideIcons() {
        // Initialize Lucide icons
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
    }
    
    setupTabNavigation() {
        const navItems = document.querySelectorAll('.nav-item');
        const tabContents = document.querySelectorAll('.tab-content');
        
        navItems.forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                
                const targetTab = item.getAttribute('data-tab');
                
                // Update active navigation
                navItems.forEach(nav => nav.classList.remove('active'));
                item.classList.add('active');
                
                // Update active tab content
                tabContents.forEach(tab => tab.classList.remove('active'));
                const targetContent = document.getElementById(targetTab);
                if (targetContent) {
                    targetContent.classList.add('active');
                    this.currentTab = targetTab;
                    
                    // Load tab-specific data
                    this.loadTabData(targetTab);
                }
            });
        });
    }
    
    setupEventListeners() {
        // User selection change
        const userSelect = document.getElementById('userSelect');
        if (userSelect) {
            userSelect.addEventListener('change', () => {
                this.updateUserProfile();
            });
        }
        
        // Strategy weight sliders
        const weightSliders = ['collaborativeWeight', 'contentWeight', 'popularityWeight'];
        weightSliders.forEach(sliderId => {
            const slider = document.getElementById(sliderId);
            if (slider) {
                slider.addEventListener('input', () => {
                    this.updateWeightVisualization();
                });
            }
        });
    }
    
    initializeCharts() {
        // Set Chart.js defaults for dark theme
        Chart.defaults.color = '#a1a1aa';
        Chart.defaults.backgroundColor = '#8b5cf6';
        Chart.defaults.borderColor = '#3f3f46';
        Chart.defaults.font.family = 'Inter';
        
        // Initialize all charts
        this.initOverviewCharts();
        this.initCollaborativeCharts();
        this.initContentBasedCharts();
        this.initHybridCharts();
        this.initBanditCharts();
        this.initBayesianCharts();
        this.initAnalyticsCharts();
    }
    
    initOverviewCharts() {
        // Performance Chart
        const performanceCtx = document.getElementById('performanceChart');
        if (performanceCtx) {
            this.charts.performance = new Chart(performanceCtx, {
                type: 'line',
                data: {
                    labels: this.generateTimeLabels(30),
                    datasets: [{
                        label: 'Precision@10',
                        data: this.generateTrendData(0.8, 30, 0.02),
                        borderColor: '#8b5cf6',
                        backgroundColor: 'rgba(139, 92, 246, 0.1)',
                        tension: 0.4
                    }, {
                        label: 'Recall@10',
                        data: this.generateTrendData(0.7, 30, 0.015),
                        borderColor: '#06b6d4',
                        backgroundColor: 'rgba(6, 182, 212, 0.1)',
                        tension: 0.4
                    }, {
                        label: 'MRR',
                        data: this.generateTrendData(0.65, 30, 0.018),
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                        tension: 0.4
                    }]
                },
                options: this.getChartOptions('Performance Metrics Over Time')
            });
        }
        
        // Strategy Distribution Chart
        const strategyCtx = document.getElementById('strategyChart');
        if (strategyCtx) {
            this.charts.strategy = new Chart(strategyCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Weighted Hybrid', 'Switching Hybrid', 'Collaborative', 'Content-Based', 'Popularity'],
                    datasets: [{
                        data: [35, 25, 20, 15, 5],
                        backgroundColor: [
                            '#8b5cf6',
                            '#06b6d4',
                            '#10b981',
                            '#f59e0b',
                            '#ef4444'
                        ]
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        },
                        title: {
                            display: true,
                            text: 'Strategy Usage Distribution'
                        }
                    }
                }
            });
        }
    }
    
    initCollaborativeCharts() {
        // User Similarity Heatmap (simplified)
        const userSimCtx = document.getElementById('userSimilarityChart');
        if (userSimCtx) {
            const similarityData = this.generateSimilarityMatrix(10);
            this.charts.userSimilarity = new Chart(userSimCtx, {
                type: 'scatter',
                data: {
                    datasets: [{
                        label: 'User Similarity',
                        data: similarityData,
                        backgroundColor: 'rgba(139, 92, 246, 0.6)',
                        borderColor: '#8b5cf6'
                    }]
                },
                options: this.getScatterOptions('User Similarity Matrix')
            });
        }
        
        // Collaborative Filtering Performance
        const cfPerfCtx = document.getElementById('cfPerformanceChart');
        if (cfPerfCtx) {
            this.charts.cfPerformance = new Chart(cfPerfCtx, {
                type: 'line',
                data: {
                    labels: this.generateTimeLabels(20),
                    datasets: [{
                        label: 'Training Loss',
                        data: this.generateDecayingData(0.5, 20, 0.95),
                        borderColor: '#ef4444',
                        tension: 0.4
                    }, {
                        label: 'Validation Accuracy',
                        data: this.generateTrendData(0.7, 20, 0.01),
                        borderColor: '#10b981',
                        tension: 0.4
                    }]
                },
                options: this.getChartOptions('Collaborative Filtering Training')
            });
        }
    }
    
    initContentBasedCharts() {
        // Content Features Distribution
        const contentFeatCtx = document.getElementById('contentFeaturesChart');
        if (contentFeatCtx) {
            this.charts.contentFeatures = new Chart(contentFeatCtx, {
                type: 'radar',
                data: {
                    labels: ['Textual', 'Visual', 'Audio', 'Metadata', 'Engagement'],
                    datasets: [{
                        label: 'Feature Importance',
                        data: [0.8, 0.6, 0.7, 0.5, 0.4],
                        borderColor: '#8b5cf6',
                        backgroundColor: 'rgba(139, 92, 246, 0.2)'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Content Feature Distribution'
                        }
                    },
                    scales: {
                        r: {
                            beginAtZero: true,
                            max: 1
                        }
                    }
                }
            });
        }
        
        // Feature Importance Bar Chart
        const featImpCtx = document.getElementById('featureImportanceChart');
        if (featImpCtx) {
            this.charts.featureImportance = new Chart(featImpCtx, {
                type: 'bar',
                data: {
                    labels: ['TF-IDF Keywords', 'Color Histogram', 'Audio Tempo', 'Duration', 'Engagement Rate'],
                    datasets: [{
                        label: 'Importance Score',
                        data: [0.85, 0.62, 0.58, 0.45, 0.73],
                        backgroundColor: '#8b5cf6'
                    }]
                },
                options: this.getBarChartOptions('Feature Importance Scores')
            });
        }
        
        // Content Similarity Network (simplified scatter plot)
        const contentSimCtx = document.getElementById('contentSimilarityChart');
        if (contentSimCtx) {
            this.charts.contentSimilarity = new Chart(contentSimCtx, {
                type: 'scatter',
                data: {
                    datasets: [{
                        label: 'Content Similarity',
                        data: this.generateNetworkData(50),
                        backgroundColor: 'rgba(139, 92, 246, 0.6)',
                        borderColor: '#8b5cf6'
                    }]
                },
                options: this.getScatterOptions('Content Similarity Network')
            });
        }
    }
    
    initHybridCharts() {
        // Hybrid Strategy Performance Comparison
        const hybridPerfCtx = document.getElementById('hybridPerformanceChart');
        if (hybridPerfCtx) {
            this.charts.hybridPerformance = new Chart(hybridPerfCtx, {
                type: 'bar',
                data: {
                    labels: ['Weighted', 'Switching', 'Mixed', 'Cascade', 'Ensemble'],
                    datasets: [{
                        label: 'Precision@10',
                        data: [0.84, 0.81, 0.78, 0.82, 0.87],
                        backgroundColor: '#8b5cf6'
                    }, {
                        label: 'Diversity Score',
                        data: [0.76, 0.82, 0.85, 0.79, 0.73],
                        backgroundColor: '#06b6d4'
                    }]
                },
                options: this.getBarChartOptions('Hybrid Strategy Comparison')
            });
        }
        
        // Ensemble Model Performance
        const ensembleCtx = document.getElementById('ensembleChart');
        if (ensembleCtx) {
            this.charts.ensemble = new Chart(ensembleCtx, {
                type: 'line',
                data: {
                    labels: this.generateTimeLabels(15),
                    datasets: [{
                        label: 'Random Forest',
                        data: this.generateTrendData(0.8, 15, 0.01),
                        borderColor: '#10b981',
                        tension: 0.4
                    }, {
                        label: 'Gradient Boosting',
                        data: this.generateTrendData(0.82, 15, 0.008),
                        borderColor: '#8b5cf6',
                        tension: 0.4
                    }, {
                        label: 'Linear Ridge',
                        data: this.generateTrendData(0.75, 15, 0.012),
                        borderColor: '#06b6d4',
                        tension: 0.4
                    }]
                },
                options: this.getChartOptions('Ensemble Model Performance')
            });
        }
    }
    
    initBanditCharts() {
        // Strategy Selection Over Time
        const banditSelCtx = document.getElementById('banditSelectionsChart');
        if (banditSelCtx) {
            this.charts.banditSelections = new Chart(banditSelCtx, {
                type: 'line',
                data: {
                    labels: this.generateTimeLabels(50),
                    datasets: [{
                        label: 'Weighted Hybrid',
                        data: this.generateBanditData(50, 0.4),
                        borderColor: '#8b5cf6',
                        tension: 0.4
                    }, {
                        label: 'Ensemble',
                        data: this.generateBanditData(50, 0.3),
                        borderColor: '#10b981',
                        tension: 0.4
                    }, {
                        label: 'Switching',
                        data: this.generateBanditData(50, 0.2),
                        borderColor: '#06b6d4',
                        tension: 0.4
                    }]
                },
                options: this.getChartOptions('Strategy Selection Frequency')
            });
        }
        
        // Regret Analysis
        const regretCtx = document.getElementById('regretChart');
        if (regretCtx) {
            this.charts.regret = new Chart(regretCtx, {
                type: 'line',
                data: {
                    labels: this.generateTimeLabels(100),
                    datasets: [{
                        label: 'Cumulative Regret',
                        data: this.generateCumulativeRegret(100),
                        borderColor: '#ef4444',
                        backgroundColor: 'rgba(239, 68, 68, 0.1)',
                        fill: true,
                        tension: 0.4
                    }]
                },
                options: this.getChartOptions('Regret Accumulation Over Time')
            });
        }
    }
    
    initBayesianCharts() {
        // Optimization Progress
        const optProgressCtx = document.getElementById('optimizationProgressChart');
        if (optProgressCtx) {
            this.charts.optimizationProgress = new Chart(optProgressCtx, {
                type: 'line',
                data: {
                    labels: Array.from({length: 50}, (_, i) => `Iteration ${i + 1}`),
                    datasets: [{
                        label: 'Best Objective Value',
                        data: this.generateOptimizationProgress(50),
                        borderColor: '#8b5cf6',
                        backgroundColor: 'rgba(139, 92, 246, 0.1)',
                        fill: true,
                        tension: 0.4
                    }, {
                        label: 'Current Objective',
                        data: this.generateNoisyOptimization(50),
                        borderColor: '#06b6d4',
                        tension: 0.4
                    }]
                },
                options: this.getChartOptions('Bayesian Optimization Progress')
            });
        }
        
        // Parameter Space Exploration
        const paramSpaceCtx = document.getElementById('parameterSpaceChart');
        if (paramSpaceCtx) {
            this.charts.parameterSpace = new Chart(paramSpaceCtx, {
                type: 'scatter',
                data: {
                    datasets: [{
                        label: 'Evaluated Points',
                        data: this.generateParameterSpace(100),
                        backgroundColor: 'rgba(139, 92, 246, 0.6)',
                        borderColor: '#8b5cf6'
                    }, {
                        label: 'Best Points',
                        data: this.generateParameterSpace(10, true),
                        backgroundColor: 'rgba(16, 185, 129, 0.8)',
                        borderColor: '#10b981'
                    }]
                },
                options: this.getScatterOptions('Parameter Space Exploration')
            });
        }
        
        // Pareto Frontier
        const paretoCtx = document.getElementById('paretoChart');
        if (paretoCtx) {
            this.charts.pareto = new Chart(paretoCtx, {
                type: 'scatter',
                data: {
                    datasets: [{
                        label: 'All Solutions',
                        data: this.generateParetoData(50, false),
                        backgroundColor: 'rgba(107, 114, 128, 0.4)',
                        borderColor: '#6b7280'
                    }, {
                        label: 'Pareto Frontier',
                        data: this.generateParetoData(15, true),
                        backgroundColor: 'rgba(139, 92, 246, 0.8)',
                        borderColor: '#8b5cf6'
                    }]
                },
                options: this.getScatterOptions('Multi-Objective Pareto Frontier', 'Precision@10', 'Diversity Score')
            });
        }
    }
    
    initAnalyticsCharts() {
        // Performance Comparison
        const perfCompCtx = document.getElementById('performanceComparisonChart');
        if (perfCompCtx) {
            this.charts.performanceComparison = new Chart(perfCompCtx, {
                type: 'radar',
                data: {
                    labels: ['Precision', 'Recall', 'MRR', 'Diversity', 'Coverage', 'Novelty'],
                    datasets: [{
                        label: 'Current System',
                        data: [0.85, 0.72, 0.69, 0.83, 0.76, 0.68],
                        borderColor: '#8b5cf6',
                        backgroundColor: 'rgba(139, 92, 246, 0.2)'
                    }, {
                        label: 'Baseline',
                        data: [0.78, 0.68, 0.64, 0.79, 0.71, 0.62],
                        borderColor: '#6b7280',
                        backgroundColor: 'rgba(107, 114, 128, 0.1)'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        title: {
                            display: true,
                            text: 'Performance vs Baseline'
                        }
                    },
                    scales: {
                        r: {
                            beginAtZero: true,
                            max: 1
                        }
                    }
                }
            });
        }
        
        // System Load
        const systemLoadCtx = document.getElementById('systemLoadChart');
        if (systemLoadCtx) {
            this.charts.systemLoad = new Chart(systemLoadCtx, {
                type: 'line',
                data: {
                    labels: this.generateTimeLabels(60, 'minutes'),
                    datasets: [{
                        label: 'CPU Usage',
                        data: this.generateSystemLoad(60, 0.65),
                        borderColor: '#ef4444',
                        tension: 0.4
                    }, {
                        label: 'Memory Usage',
                        data: this.generateSystemLoad(60, 0.45),
                        borderColor: '#f59e0b',
                        tension: 0.4
                    }, {
                        label: 'GPU Usage',
                        data: this.generateSystemLoad(60, 0.75),
                        borderColor: '#10b981',
                        tension: 0.4
                    }]
                },
                options: this.getChartOptions('System Resource Usage')
            });
        }
    }
    
    loadTabData(tabName) {
        switch (tabName) {
            case 'collaborative':
                this.loadSimilarUsersTable();
                break;
            case 'bandit':
                this.loadStrategyRankingsTable();
                break;
            case 'analytics':
                this.loadMetricsTable();
                break;
            case 'recommendations':
                this.updateUserProfile();
                break;
        }
    }
    
    loadSimilarUsersTable() {
        const tableBody = document.getElementById('similarUsersTable');
        if (!tableBody) return;
        
        const similarUsers = [
            { id: 'user_4521', similarity: 0.87, interactions: 23, pattern: 'Entertainment Focus' },
            { id: 'user_3298', similarity: 0.82, interactions: 18, pattern: 'Educational Content' },
            { id: 'user_7643', similarity: 0.79, interactions: 31, pattern: 'Tech Reviews' },
            { id: 'user_1829', similarity: 0.76, interactions: 15, pattern: 'Music Discovery' },
            { id: 'user_5467', similarity: 0.73, interactions: 27, pattern: 'Tutorial Videos' }
        ];
        
        tableBody.innerHTML = similarUsers.map(user => `
            <tr>
                <td>${user.id}</td>
                <td><span style="color: var(--violet-400)">${user.similarity.toFixed(3)}</span></td>
                <td>${user.interactions}</td>
                <td>${user.pattern}</td>
                <td>
                    <button class="btn btn-sm btn-secondary">View Profile</button>
                </td>
            </tr>
        `).join('');
    }
    
    loadStrategyRankingsTable() {
        const tableBody = document.getElementById('strategyRankingsTable');
        if (!tableBody) return;
        
        const rankings = [
            { rank: 1, strategy: 'Ensemble Hybrid', reward: 0.847, pulls: 1247, winRate: 0.73, confidence: 0.92 },
            { rank: 2, strategy: 'Weighted Hybrid', reward: 0.834, pulls: 1856, winRate: 0.71, confidence: 0.89 },
            { rank: 3, strategy: 'Switching Hybrid', reward: 0.821, pulls: 934, winRate: 0.68, confidence: 0.85 },
            { rank: 4, strategy: 'Collaborative Only', reward: 0.798, pulls: 723, winRate: 0.64, confidence: 0.82 },
            { rank: 5, strategy: 'Content-Based Only', reward: 0.776, pulls: 542, winRate: 0.61, confidence: 0.79 }
        ];
        
        tableBody.innerHTML = rankings.map(item => `
            <tr>
                <td><strong>${item.rank}</strong></td>
                <td>${item.strategy}</td>
                <td><span style="color: var(--violet-400)">${item.reward.toFixed(3)}</span></td>
                <td>${item.pulls}</td>
                <td>${(item.winRate * 100).toFixed(1)}%</td>
                <td>
                    <div class="progress" style="width: 60px;">
                        <div class="progress-bar" style="width: ${item.confidence * 100}%"></div>
                    </div>
                </td>
            </tr>
        `).join('');
    }
    
    loadMetricsTable() {
        const tableBody = document.getElementById('metricsTable');
        if (!tableBody) return;
        
        const metrics = [
            { metric: 'Precision@10', current: 0.847, previous: 0.829, target: 0.850 },
            { metric: 'Recall@10', current: 0.723, previous: 0.708, target: 0.750 },
            { metric: 'Mean Reciprocal Rank', current: 0.692, previous: 0.671, target: 0.700 },
            { metric: 'Diversity Score', current: 0.834, previous: 0.839, target: 0.800 },
            { metric: 'Coverage Score', current: 0.756, previous: 0.742, target: 0.800 },
            { metric: 'Novelty Score', current: 0.681, previous: 0.674, target: 0.650 }
        ];
        
        tableBody.innerHTML = metrics.map(item => {
            const change = ((item.current - item.previous) / item.previous * 100).toFixed(1);
            const changeClass = change > 0 ? 'positive' : 'negative';
            const trend = change > 0 ? '↗️' : '↘️';
            const targetStatus = item.current >= item.target ? '✅' : '❌';
            
            return `
                <tr>
                    <td><strong>${item.metric}</strong></td>
                    <td><span style="color: var(--violet-400)">${item.current.toFixed(3)}</span></td>
                    <td>${item.previous.toFixed(3)}</td>
                    <td><span class="metric-change ${changeClass}">${change}%</span></td>
                    <td>${trend}</td>
                    <td>${targetStatus} ${item.target.toFixed(3)}</td>
                </tr>
            `;
        }).join('');
    }
    
    updateUserProfile() {
        const userSelect = document.getElementById('userSelect');
        const userProfile = document.getElementById('userProfile');
        
        if (!userSelect || !userProfile) return;
        
        const selectedUser = userSelect.value;
        const profiles = {
            user1: { name: 'U1', interactions: 247, rating: 4.2, diversity: 0.73 },
            user2: { name: 'U2', interactions: 89, rating: 3.8, diversity: 0.85 },
            user3: { name: 'U3', interactions: 432, rating: 4.6, diversity: 0.67 },
            new_user: { name: 'NU', interactions: 0, rating: 0.0, diversity: 0.0 }
        };
        
        const profile = profiles[selectedUser] || profiles.user1;
        
        userProfile.innerHTML = `
            <div class="user-avatar">${profile.name}</div>
            <div class="user-stats">
                <div class="user-stat">
                    <div class="user-stat-value">${profile.interactions}</div>
                    <div class="user-stat-label">Interactions</div>
                </div>
                <div class="user-stat">
                    <div class="user-stat-value">${profile.rating.toFixed(1)}</div>
                    <div class="user-stat-label">Avg Rating</div>
                </div>
                <div class="user-stat">
                    <div class="user-stat-value">${profile.diversity.toFixed(2)}</div>
                    <div class="user-stat-label">Diversity</div>
                </div>
            </div>
        `;
    }
    
    updateWeightVisualization() {
        const collaborativeWeight = parseFloat(document.getElementById('collaborativeWeight')?.value || 0.4);
        const contentWeight = parseFloat(document.getElementById('contentWeight')?.value || 0.35);
        const popularityWeight = parseFloat(document.getElementById('popularityWeight')?.value || 0.15);
        
        // Normalize weights to sum to 1
        const total = collaborativeWeight + contentWeight + popularityWeight;
        if (total > 0) {
            const normalizedWeights = [
                collaborativeWeight / total,
                contentWeight / total,
                popularityWeight / total,
                (1 - total) > 0 ? (1 - total) : 0.1
            ];
            
            // Update strategy chart if it exists
            if (this.charts.strategy) {
                this.charts.strategy.data.datasets[0].data = [
                    ...normalizedWeights.slice(0, 3).map(w => w * 100),
                    normalizedWeights[3] * 100 * 0.5,
                    normalizedWeights[3] * 100 * 0.5
                ];
                this.charts.strategy.update();
            }
        }
    }
    
    startAutoUpdate() {
        if (!this.autoUpdateEnabled) return;
        
        setInterval(() => {
            this.updateRealTimeData();
        }, this.updateInterval);
    }
    
    updateRealTimeData() {
        // Update metrics
        this.updateMetrics();
        
        // Update active charts
        if (this.charts.performance) {
            this.updatePerformanceChart();
        }
        
        if (this.charts.systemLoad) {
            this.updateSystemLoadChart();
        }
    }
    
    updateMetrics() {
        const metrics = [
            { id: 'total-recommendations', value: this.randomInt(12000, 13000) },
            { id: 'avg-precision', value: (0.8 + Math.random() * 0.1).toFixed(3) },
            { id: 'user-satisfaction', value: (92 + Math.random() * 5).toFixed(1) + '%' },
            { id: 'system-uptime', value: (99.5 + Math.random() * 0.4).toFixed(1) + '%' }
        ];
        
        metrics.forEach(metric => {
            const element = document.getElementById(metric.id);
            if (element) {
                element.textContent = metric.value;
            }
        });
    }
    
    updatePerformanceChart() {
        if (!this.charts.performance) return;
        
        const chart = this.charts.performance;
        const newDataPoint = Date.now();
        
        chart.data.labels.push(this.formatTime(newDataPoint));
        chart.data.labels.shift(); // Remove oldest
        
        chart.data.datasets.forEach(dataset => {
            const lastValue = dataset.data[dataset.data.length - 1];
            const newValue = lastValue + (Math.random() - 0.5) * 0.02;
            dataset.data.push(Math.max(0, Math.min(1, newValue)));
            dataset.data.shift(); // Remove oldest
        });
        
        chart.update('none');
    }
    
    updateSystemLoadChart() {
        if (!this.charts.systemLoad) return;
        
        const chart = this.charts.systemLoad;
        const newDataPoint = Date.now();
        
        chart.data.labels.push(this.formatTime(newDataPoint));
        chart.data.labels.shift();
        
        chart.data.datasets.forEach(dataset => {
            const lastValue = dataset.data[dataset.data.length - 1];
            const newValue = lastValue + (Math.random() - 0.5) * 0.1;
            dataset.data.push(Math.max(0, Math.min(1, newValue)));
            dataset.data.shift();
        });
        
        chart.update('none');
    }
    
    // Chart configuration helpers
    getChartOptions(title, xLabel = 'Time', yLabel = 'Value') {
        return {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: title
                },
                legend: {
                    position: 'bottom'
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: xLabel
                    },
                    grid: {
                        color: '#374151'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: yLabel
                    },
                    grid: {
                        color: '#374151'
                    }
                }
            },
            interaction: {
                intersect: false
            }
        };
    }
    
    getBarChartOptions(title) {
        return {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: title
                },
                legend: {
                    position: 'bottom'
                }
            },
            scales: {
                x: {
                    grid: {
                        color: '#374151'
                    }
                },
                y: {
                    beginAtZero: true,
                    grid: {
                        color: '#374151'
                    }
                }
            }
        };
    }
    
    getScatterOptions(title, xLabel = 'X Axis', yLabel = 'Y Axis') {
        return {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: title
                },
                legend: {
                    position: 'bottom'
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: xLabel
                    },
                    grid: {
                        color: '#374151'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: yLabel
                    },
                    grid: {
                        color: '#374151'
                    }
                }
            }
        };
    }
    
    // Data generation helpers
    generateTimeLabels(count, unit = 'days') {
        const labels = [];
        const now = new Date();
        
        for (let i = count - 1; i >= 0; i--) {
            const date = new Date(now);
            if (unit === 'days') {
                date.setDate(date.getDate() - i);
                labels.push(date.toLocaleDateString());
            } else if (unit === 'minutes') {
                date.setMinutes(date.getMinutes() - i);
                labels.push(date.toLocaleTimeString());
            } else {
                date.setHours(date.getHours() - i);
                labels.push(date.toLocaleTimeString());
            }
        }
        
        return labels;
    }
    
    generateTrendData(base, count, variance = 0.05) {
        const data = [];
        let current = base;
        
        for (let i = 0; i < count; i++) {
            current += (Math.random() - 0.5) * variance * 2;
            current = Math.max(0, Math.min(1, current));
            data.push(parseFloat(current.toFixed(3)));
        }
        
        return data;
    }
    
    generateDecayingData(start, count, decay = 0.95) {
        const data = [];
        let current = start;
        
        for (let i = 0; i < count; i++) {
            data.push(parseFloat(current.toFixed(3)));
            current = current * decay + Math.random() * 0.1;
        }
        
        return data;
    }
    
    generateSimilarityMatrix(size) {
        const data = [];
        for (let i = 0; i < size * size; i++) {
            data.push({
                x: Math.floor(i / size),
                y: i % size,
                v: Math.random()
            });
        }
        return data;
    }
    
    generateNetworkData(count) {
        return Array.from({length: count}, () => ({
            x: Math.random() * 100,
            y: Math.random() * 100
        }));
    }
    
    generateBanditData(count, probability) {
        const data = [];
        for (let i = 0; i < count; i++) {
            data.push(Math.random() < probability ? 1 : 0);
        }
        return data;
    }
    
    generateCumulativeRegret(count) {
        const data = [];
        let cumulative = 0;
        
        for (let i = 0; i < count; i++) {
            const regret = Math.max(0, 0.1 - i * 0.001 + Math.random() * 0.05);
            cumulative += regret;
            data.push(cumulative);
        }
        
        return data;
    }
    
    generateOptimizationProgress(count) {
        const data = [];
        let best = 0.5;
        
        for (let i = 0; i < count; i++) {
            const improvement = Math.max(0, (Math.random() - 0.7) * 0.1);
            best = Math.min(1, best + improvement);
            data.push(best);
        }
        
        return data;
    }
    
    generateNoisyOptimization(count) {
        return Array.from({length: count}, () => 0.3 + Math.random() * 0.5);
    }
    
    generateParameterSpace(count, isBest = false) {
        const baseX = isBest ? 0.7 : 0.5;
        const baseY = isBest ? 0.8 : 0.5;
        const spread = isBest ? 0.1 : 0.3;
        
        return Array.from({length: count}, () => ({
            x: baseX + (Math.random() - 0.5) * spread,
            y: baseY + (Math.random() - 0.5) * spread
        }));
    }
    
    generateParetoData(count, isParetoOptimal = false) {
        if (isParetoOptimal) {
            // Generate Pareto-optimal points (high precision OR high diversity)
            return Array.from({length: count}, () => {
                const precision = Math.random();
                const diversity = Math.max(0.2, 1.2 - precision + Math.random() * 0.1);
                return { x: precision, y: Math.min(1, diversity) };
            });
        } else {
            // Generate dominated points
            return Array.from({length: count}, () => ({
                x: Math.random() * 0.8,
                y: Math.random() * 0.8
            }));
        }
    }
    
    generateSystemLoad(count, base) {
        const data = [];
        let current = base;
        
        for (let i = 0; i < count; i++) {
            current += (Math.random() - 0.5) * 0.2;
            current = Math.max(0.1, Math.min(0.95, current));
            data.push(current);
        }
        
        return data;
    }
    
    // Utility helpers
    formatTime(timestamp) {
        return new Date(timestamp).toLocaleTimeString();
    }
    
    randomInt(min, max) {
        return Math.floor(Math.random() * (max - min + 1)) + min;
    }
}

// Global functions for button interactions
function generateRecommendations() {
    const container = document.getElementById('recommendationsContainer');
    const userSelect = document.getElementById('userSelect');
    const strategySelect = document.getElementById('strategySelect');
    const numRecs = document.getElementById('numRecommendations');
    const contextSelect = document.getElementById('contextSelect');
    
    if (!container) return;
    
    // Show loading state
    container.innerHTML = '<div class="loading"><div class="spinner"></div>Generating recommendations...</div>';
    
    // Simulate API call delay
    setTimeout(() => {
        const selectedUser = userSelect?.value || 'user1';
        const selectedStrategy = strategySelect?.value || 'auto';
        const numRecommendations = parseInt(numRecs?.value || '10');
        const context = contextSelect?.value || 'default';
        
        // Generate mock recommendations
        const recommendations = generateMockRecommendations(numRecommendations, selectedStrategy, context);
        
        container.innerHTML = recommendations.map(rec => `
            <div class="recommendation-card">
                <div class="recommendation-header">
                    <div>
                        <div class="recommendation-title">${rec.title}</div>
                        <div class="recommendation-meta">
                            <span>Score: <strong>${rec.score}</strong></span>
                            <span>Method: ${rec.method}</span>
                            <span>Confidence: ${(rec.confidence * 100).toFixed(1)}%</span>
                        </div>
                    </div>
                    <div class="recommendation-score">${(rec.score * 100).toFixed(0)}</div>
                </div>
                <div class="recommendation-explanation">${rec.explanation}</div>
            </div>
        `).join('');
    }, 1500);
}

function generateMockRecommendations(count, strategy, context) {
    const titles = [
        'AI-Powered Video Creation Tutorial',
        'Content Strategy for Social Media Growth',
        'Advanced Video Editing Techniques',
        'Viral Content Analysis: What Works',
        'Creator Economy Trends 2024',
        'Monetization Strategies for Creators',
        'Building Your Brand on Multiple Platforms',
        'Analytics Deep Dive for Content Creators',
        'Copyright and Fair Use Guidelines',
        'Live Streaming Best Practices'
    ];
    
    const methods = {
        auto: ['bandit_optimized', 'weighted_hybrid', 'ensemble'],
        weighted_hybrid: ['weighted_hybrid'],
        switching_hybrid: ['switching_hybrid'],
        collaborative_only: ['collaborative'],
        content_based_only: ['content_based']
    };
    
    const explanations = [
        'Based on your viewing history of educational content',
        'Similar users with your interests also enjoyed this',
        'Matches your preferred content category and style',
        'Trending among creators in your niche',
        'High engagement rate for content like yours',
        'Recommended by our AI based on content similarity',
        'Popular choice for users with similar profiles',
        'Emerging trend in your content area',
        'Highly rated by users with similar preferences',
        'Strategic content for audience growth'
    ];
    
    const availableMethods = methods[strategy] || methods.auto;
    
    return Array.from({length: count}, (_, i) => ({
        title: titles[i % titles.length],
        score: 0.7 + Math.random() * 0.3,
        method: availableMethods[Math.floor(Math.random() * availableMethods.length)],
        confidence: 0.6 + Math.random() * 0.4,
        explanation: explanations[Math.floor(Math.random() * explanations.length)]
    }));
}

// Initialize dashboard when page loads
document.addEventListener('DOMContentLoaded', () => {
    new RecommendationDashboard();
});
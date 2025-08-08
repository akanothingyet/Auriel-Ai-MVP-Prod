/**
 * Cross-Platform Learning Dashboard JavaScript
 * Provides interactive functionality for the dashboard interface
 */

class CrossPlatformDashboard {
    constructor() {
        this.charts = {};
        this.dataUpdateInterval = null;
        this.isConnected = false;
        this.websocket = null;
        
        // Platform colors for consistency
        this.platformColors = {
            'TikTok': '#ff0050',
            'YouTube': '#ff0000',
            'Instagram': '#e1306c',
            'Twitter': '#1da1f2',
            'Facebook': '#1877f2',
            'LinkedIn': '#0a66c2',
            'Snapchat': '#fffc00',
            'Pinterest': '#bd081c'
        };
    }
    
    async init() {
        console.log('Initializing Cross-Platform Learning Dashboard...');
        
        // Initialize charts
        this.initializePlatformChart();
        this.initializeCorrelationChart();
        
        // Set up real-time data updates
        this.setupDataUpdates();
        
        // Initialize event listeners
        this.setupEventListeners();
        
        // Connect to backend
        await this.connectToBackend();
        
        // Load initial data
        await this.loadInitialData();
        
        console.log('Dashboard initialized successfully');
    }
    
    initializePlatformChart() {
        const ctx = document.getElementById('platformChart');
        if (!ctx) return;
        
        this.charts.platform = new Chart(ctx, {
            type: 'line',
            data: {
                labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                datasets: [
                    {
                        label: 'TikTok',
                        data: [85, 89, 92, 87, 94, 91, 96],
                        borderColor: this.platformColors.TikTok,
                        backgroundColor: this.platformColors.TikTok + '20',
                        tension: 0.4,
                        fill: false
                    },
                    {
                        label: 'Instagram',
                        data: [78, 82, 88, 85, 90, 89, 93],
                        borderColor: this.platformColors.Instagram,
                        backgroundColor: this.platformColors.Instagram + '20',
                        tension: 0.4,
                        fill: false
                    },
                    {
                        label: 'YouTube',
                        data: [88, 85, 90, 92, 89, 94, 91],
                        borderColor: this.platformColors.YouTube,
                        backgroundColor: this.platformColors.YouTube + '20',
                        tension: 0.4,
                        fill: false
                    },
                    {
                        label: 'Twitter',
                        data: [72, 75, 79, 81, 78, 83, 86],
                        borderColor: this.platformColors.Twitter,
                        backgroundColor: this.platformColors.Twitter + '20',
                        tension: 0.4,
                        fill: false
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: 'index'
                },
                plugins: {
                    legend: {
                        position: 'top'
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#fff',
                        bodyColor: '#fff',
                        borderColor: '#8B5CF6',
                        borderWidth: 1
                    }
                },
                scales: {
                    y: {
                        beginAtZero: false,
                        min: 60,
                        max: 100,
                        ticks: {
                            callback: function(value) {
                                return value + '%';
                            }
                        },
                        grid: {
                            color: 'rgba(139, 92, 246, 0.1)'
                        }
                    },
                    x: {
                        grid: {
                            color: 'rgba(139, 92, 246, 0.1)'
                        }
                    }
                }
            }
        });
    }
    
    initializeCorrelationChart() {
        const ctx = document.getElementById('correlationChart');
        if (!ctx) return;
        
        // Create correlation heatmap data
        const platforms = ['TikTok', 'Instagram', 'YouTube', 'Twitter'];
        const correlationData = [
            [1.0, 0.87, 0.65, 0.42],
            [0.87, 1.0, 0.73, 0.38],
            [0.65, 0.73, 1.0, 0.51],
            [0.42, 0.38, 0.51, 1.0]
        ];
        
        // Convert to Chart.js scatter format for heatmap effect
        const datasets = [];
        for (let i = 0; i < platforms.length; i++) {
            for (let j = 0; j < platforms.length; j++) {
                const correlation = correlationData[i][j];
                datasets.push({
                    label: `${platforms[i]} vs ${platforms[j]}`,
                    data: [{
                        x: j,
                        y: i,
                        v: correlation
                    }],
                    backgroundColor: this.getCorrelationColor(correlation),
                    borderColor: this.getCorrelationColor(correlation),
                    pointRadius: 20,
                    pointHoverRadius: 22
                });
            }
        }
        
        this.charts.correlation = new Chart(ctx, {
            type: 'scatter',
            data: {
                datasets: datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            title: function(context) {
                                const point = context[0];
                                return `${platforms[point.parsed.y]} ↔ ${platforms[point.parsed.x]}`;
                            },
                            label: function(context) {
                                return `Correlation: ${context.raw.v.toFixed(3)}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        type: 'linear',
                        position: 'bottom',
                        min: -0.5,
                        max: 3.5,
                        ticks: {
                            stepSize: 1,
                            callback: function(value) {
                                return platforms[value] || '';
                            }
                        },
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        min: -0.5,
                        max: 3.5,
                        ticks: {
                            stepSize: 1,
                            callback: function(value) {
                                return platforms[value] || '';
                            }
                        },
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }
    
    getCorrelationColor(correlation) {
        // Create color gradient based on correlation strength
        if (correlation >= 0.7) {
            return '#8B5CF6'; // Strong correlation - violet
        } else if (correlation >= 0.3) {
            return '#A78BFA'; // Moderate correlation - light violet
        } else {
            return '#D8B4FE'; // Weak correlation - very light violet
        }
    }
    
    setupDataUpdates() {
        // Update data every 30 seconds
        this.dataUpdateInterval = setInterval(() => {
            this.updateDashboardData();
        }, 30000);
    }
    
    setupEventListeners() {
        // Sync data button
        const syncButton = document.querySelector('button:has(i[data-lucide="refresh-cw"])');
        if (syncButton) {
            syncButton.addEventListener('click', () => {
                this.syncData();
            });
        }
        
        // Export insights button
        const exportButton = document.querySelector('button:has(i[data-lucide="download"])');
        if (exportButton) {
            exportButton.addEventListener('click', () => {
                this.exportInsights();
            });
        }
        
        // Navigation buttons
        document.querySelectorAll('nav button').forEach(button => {
            button.addEventListener('click', (e) => {
                // Remove active class from all buttons
                document.querySelectorAll('nav button').forEach(btn => {
                    btn.classList.remove('bg-violet-500', 'text-white');
                    btn.classList.add('hover:bg-sidebar-accent', 'text-sidebar-foreground');
                });
                
                // Add active class to clicked button
                e.currentTarget.classList.add('bg-violet-500', 'text-white');
                e.currentTarget.classList.remove('hover:bg-sidebar-accent', 'text-sidebar-foreground');
                
                // Handle navigation (placeholder)
                const buttonText = e.currentTarget.textContent.trim();
                this.handleNavigation(buttonText);
            });
        });
    }
    
    handleNavigation(section) {
        console.log(`Navigating to: ${section}`);
        // Placeholder for navigation logic
        // In a full implementation, this would switch between different views
    }
    
    async connectToBackend() {
        try {
            // Placeholder for WebSocket connection
            // In a full implementation, this would connect to the Python backend
            console.log('Connecting to backend...');
            
            // Simulate connection
            setTimeout(() => {
                this.isConnected = true;
                this.updateConnectionStatus(true);
                console.log('Connected to backend');
            }, 1000);
            
        } catch (error) {
            console.error('Failed to connect to backend:', error);
            this.updateConnectionStatus(false);
        }
    }
    
    updateConnectionStatus(connected) {
        const statusIndicator = document.getElementById('federatedStatus');
        const statusText = document.getElementById('federatedStatusText');
        
        if (statusIndicator && statusText) {
            if (connected) {
                statusIndicator.classList.add('active');
                statusIndicator.classList.remove('inactive');
                statusText.textContent = 'Connected (127 peers)';
            } else {
                statusIndicator.classList.remove('active');
                statusIndicator.classList.add('inactive');
                statusText.textContent = 'Disconnected';
            }
        }
    }
    
    async loadInitialData() {
        try {
            // Simulate loading data from backend
            console.log('Loading initial data...');
            
            // Update metrics with simulated data
            this.updateMetrics({
                patternsDiscovered: 1247,
                accuracy: 94.2,
                correlations: 341,
                privacyScore: 99.8
            });
            
            // Load insights
            this.updateInsights([
                {
                    title: 'TikTok-Instagram Correlation',
                    description: 'Strong positive correlation (0.87) detected between TikTok and Instagram performance',
                    priority: 'high',
                    platforms: ['TikTok', 'Instagram'],
                    correlation: 0.87
                },
                {
                    title: 'Universal Pattern Discovery',
                    description: 'New pattern shows 92% success rate across 6 platforms',
                    priority: 'medium',
                    platforms: [],
                    correlation: 0.92
                },
                {
                    title: 'YouTube Optimization',
                    description: 'YouTube-specific patterns show 15% performance improvement',
                    priority: 'low',
                    platforms: ['YouTube'],
                    correlation: 0.75
                }
            ]);
            
            // Load patterns
            this.updatePatterns([
                {
                    id: '2847',
                    name: 'Viral Hook Pattern #2847',
                    description: 'Question-based opening with emotional trigger',
                    platforms: ['TikTok', 'Instagram', 'YouTube'],
                    successRate: 96.4
                },
                {
                    id: '1923',
                    name: 'Visual Transition #1923',
                    description: 'Smooth zoom transition with beat sync',
                    platforms: ['TikTok', 'Instagram'],
                    successRate: 89.2
                },
                {
                    id: '3156',
                    name: 'Engagement Timing #3156',
                    description: 'Peak engagement at 3.2s mark',
                    platforms: ['YouTube', 'Twitter'],
                    successRate: 94.7
                }
            ]);
            
        } catch (error) {
            console.error('Failed to load initial data:', error);
        }
    }
    
    updateMetrics(metrics) {
        const elements = {
            patternsDiscovered: document.getElementById('patternsDiscovered'),
            accuracy: document.getElementById('accuracy'),
            correlations: document.getElementById('correlations'),
            privacyScore: document.getElementById('privacyScore')
        };
        
        Object.entries(metrics).forEach(([key, value]) => {
            if (elements[key]) {
                if (key === 'accuracy' || key === 'privacyScore') {
                    elements[key].textContent = value + '%';
                } else {
                    elements[key].textContent = value.toLocaleString();
                }
            }
        });
    }
    
    updateInsights(insights) {
        const insightsList = document.getElementById('insightsList');
        if (!insightsList) return;
        
        insightsList.innerHTML = insights.map(insight => `
            <div class="insight-priority-${insight.priority} p-3 bg-muted rounded-lg">
                <div class="flex items-start justify-between">
                    <div class="flex-1">
                        <h3 class="text-sm font-medium">${insight.title}</h3>
                        <p class="text-xs text-muted-foreground mt-1">${insight.description}</p>
                    </div>
                    <span class="text-xs ${this.getPriorityClass(insight.priority)} px-2 py-1 rounded">
                        ${insight.priority.charAt(0).toUpperCase() + insight.priority.slice(1)}
                    </span>
                </div>
                ${insight.platforms.length > 0 ? `
                    <div class="flex items-center gap-2 mt-2">
                        ${insight.platforms.map(platform => `
                            <span class="platform-indicator platform-${platform.toLowerCase()}">${platform}</span>
                        `).join('')}
                    </div>
                ` : ''}
                ${insight.correlation ? `
                    <div class="mt-2">
                        <div class="correlation-strength" style="width: ${insight.correlation * 100}%"></div>
                    </div>
                ` : ''}
            </div>
        `).join('');
    }
    
    updatePatterns(patterns) {
        const patternsList = document.getElementById('patternsList');
        if (!patternsList) return;
        
        patternsList.innerHTML = patterns.map(pattern => `
            <div class="flex items-center justify-between p-3 border rounded-lg">
                <div class="flex-1">
                    <h3 class="text-sm font-medium">${pattern.name}</h3>
                    <p class="text-xs text-muted-foreground">${pattern.description}</p>
                    <div class="flex items-center gap-2 mt-2">
                        ${pattern.platforms.map(platform => `
                            <span class="platform-indicator platform-${platform.toLowerCase()}">${platform}</span>
                        `).join('')}
                    </div>
                </div>
                <div class="text-right">
                    <p class="text-sm font-bold pattern-similarity">${pattern.successRate}%</p>
                    <p class="text-xs text-muted-foreground">Success Rate</p>
                </div>
            </div>
        `).join('');
    }
    
    getPriorityClass(priority) {
        const classes = {
            'high': 'bg-critical-purple text-white',
            'medium': 'bg-violet-500 text-white',
            'low': 'bg-violet-300 text-violet-700'
        };
        return classes[priority] || classes.low;
    }
    
    async updateDashboardData() {
        try {
            if (!this.isConnected) return;
            
            // Simulate data updates
            const randomVariation = () => (Math.random() - 0.5) * 0.1;
            
            // Update chart data
            if (this.charts.platform) {
                this.charts.platform.data.datasets.forEach(dataset => {
                    dataset.data = dataset.data.map(value => 
                        Math.max(60, Math.min(100, value + randomVariation() * 10))
                    );
                });
                this.charts.platform.update('none');
            }
            
            // Update metrics with small random changes
            const currentMetrics = {
                patternsDiscovered: Math.floor(1247 + Math.random() * 10),
                accuracy: Math.round((94.2 + randomVariation() * 2) * 10) / 10,
                correlations: Math.floor(341 + Math.random() * 5),
                privacyScore: Math.round((99.8 + randomVariation() * 0.2) * 10) / 10
            };
            
            this.updateMetrics(currentMetrics);
            
        } catch (error) {
            console.error('Failed to update dashboard data:', error);
        }
    }
    
    async syncData() {
        try {
            console.log('Syncing data...');
            
            // Show loading state
            const syncButton = document.querySelector('button:has(i[data-lucide="refresh-cw"])');
            if (syncButton) {
                const icon = syncButton.querySelector('i');
                if (icon) {
                    icon.classList.add('animate-spin');
                }
                syncButton.disabled = true;
            }
            
            // Simulate sync delay
            await new Promise(resolve => setTimeout(resolve, 2000));
            
            // Update with fresh data
            await this.loadInitialData();
            
            // Reset button state
            if (syncButton) {
                const icon = syncButton.querySelector('i');
                if (icon) {
                    icon.classList.remove('animate-spin');
                }
                syncButton.disabled = false;
            }
            
            console.log('Data sync completed');
            
        } catch (error) {
            console.error('Data sync failed:', error);
        }
    }
    
    async exportInsights() {
        try {
            console.log('Exporting insights...');
            
            const insights = {
                timestamp: new Date().toISOString(),
                metrics: {
                    patternsDiscovered: 1247,
                    accuracy: 94.2,
                    correlations: 341,
                    privacyScore: 99.8
                },
                topInsights: [
                    'TikTok-Instagram correlation shows strong positive relationship',
                    'Universal pattern discovered with 92% success rate',
                    'YouTube optimization shows 15% improvement potential'
                ],
                platformPerformance: {
                    TikTok: 96,
                    Instagram: 93,
                    YouTube: 91,
                    Twitter: 86
                }
            };
            
            // Create and download JSON file
            const blob = new Blob([JSON.stringify(insights, null, 2)], {
                type: 'application/json'
            });
            
            const url = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = `auriel-insights-${new Date().toISOString().split('T')[0]}.json`;
            link.click();
            
            URL.revokeObjectURL(url);
            
            console.log('Insights exported successfully');
            
        } catch (error) {
            console.error('Export failed:', error);
        }
    }
    
    destroy() {
        // Clean up resources
        if (this.dataUpdateInterval) {
            clearInterval(this.dataUpdateInterval);
        }
        
        if (this.websocket) {
            this.websocket.close();
        }
        
        // Destroy charts
        Object.values(this.charts).forEach(chart => {
            if (chart) {
                chart.destroy();
            }
        });
        
        console.log('Dashboard destroyed');
    }
}

// Global dashboard instance
let dashboard = null;

// Initialize dashboard when DOM is loaded
function initializeDashboard() {
    if (dashboard) {
        dashboard.destroy();
    }
    
    dashboard = new CrossPlatformDashboard();
    dashboard.init().catch(error => {
        console.error('Failed to initialize dashboard:', error);
    });
}

// Clean up when page is unloaded
window.addEventListener('beforeunload', () => {
    if (dashboard) {
        dashboard.destroy();
    }
});
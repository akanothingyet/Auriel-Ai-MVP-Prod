/**
 * Federated Learning & Edge Deployment Dashboard JavaScript
 * ========================================================
 * 
 * Interactive dashboard for monitoring federated learning networks,
 * edge device deployment, and model performance analytics.
 */

class FederatedLearningDashboard {
    constructor() {
        this.charts = {};
        this.refreshInterval = 30000; // 30 seconds
        this.refreshTimer = null;
        this.isLoading = false;
        
        // Real-time data simulation
        this.simulatedData = {
            federatedClients: 127,
            edgeDevices: 43,
            modelVariants: 18,
            totalInferences: 2400000,
            roundsCompleted: 847,
            globalPatterns: 1247,
            privacyBudget: 67
        };
        
        this.initializeDashboard();
    }

    initializeDashboard() {
        console.log('Initializing Federated Learning Dashboard...');
        
        // Initialize Lucide icons
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
        
        // Setup tab navigation
        this.setupTabNavigation();
        
        // Initialize all charts
        this.initializeCharts();
        
        // Setup real-time updates
        this.startRealTimeUpdates();
        
        // Setup export functionality
        this.setupExportControls();
        
        console.log('Dashboard initialized successfully');
    }

    setupTabNavigation() {
        const tabButtons = document.querySelectorAll('.tab-button');
        const tabContents = document.querySelectorAll('.tab-content');

        tabButtons.forEach(button => {
            button.addEventListener('click', () => {
                const targetTab = button.dataset.tab;
                
                // Remove active class from all buttons and contents
                tabButtons.forEach(btn => btn.classList.remove('active'));
                tabContents.forEach(content => content.classList.remove('active'));
                
                // Add active class to clicked button and corresponding content
                button.classList.add('active');
                document.getElementById(targetTab).classList.add('active');
                
                // Refresh charts when tab becomes active
                setTimeout(() => {
                    this.refreshChartsInActiveTab(targetTab);
                }, 100);
            });
        });
    }

    initializeCharts() {
        // Network Activity Chart
        this.initializeNetworkActivityChart();
        
        // Federation Performance Chart
        this.initializeFederationPerformanceChart();
        
        // Deployment Chart
        this.initializeDeploymentChart();
        
        // Performance Chart
        this.initializePerformanceChart();
    }

    initializeNetworkActivityChart() {
        const ctx = document.getElementById('networkActivityChart');
        if (!ctx) return;

        const hours = [];
        const clientUpdates = [];
        const modelTraining = [];
        const patternDiscovery = [];

        // Generate last 24 hours of data
        for (let i = 23; i >= 0; i--) {
            const hour = new Date();
            hour.setHours(hour.getHours() - i);
            hours.push(hour.toLocaleTimeString('en-US', { 
                hour: '2-digit', 
                minute: '2-digit',
                hour12: false 
            }));
            
            clientUpdates.push(Math.floor(Math.random() * 150) + 50);
            modelTraining.push(Math.floor(Math.random() * 80) + 20);
            patternDiscovery.push(Math.floor(Math.random() * 30) + 5);
        }

        this.charts.networkActivity = new Chart(ctx, {
            type: 'line',
            data: {
                labels: hours,
                datasets: [{
                    label: 'Client Updates',
                    data: clientUpdates,
                    borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                    backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                    tension: 0.4,
                    fill: true
                }, {
                    label: 'Model Training',
                    data: modelTraining,
                    borderColor: 'hsl(270, 95%, 75%)',
                    backgroundColor: 'hsla(270, 95%, 75%, 0.1)',
                    tension: 0.4,
                    fill: true
                }, {
                    label: 'Pattern Discovery',
                    data: patternDiscovery,
                    borderColor: 'hsl(252, 95%, 75%)',
                    backgroundColor: 'hsla(252, 95%, 75%, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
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
                        position: 'top',
                        labels: {
                            color: 'hsl(0, 0%, 80%)',
                            usePointStyle: true
                        }
                    },
                    tooltip: {
                        backgroundColor: 'hsl(0, 0%, 10%)',
                        titleColor: 'hsl(0, 0%, 90%)',
                        bodyColor: 'hsl(0, 0%, 80%)',
                        borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                        borderWidth: 1
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'hsl(0, 0%, 20%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        }
                    },
                    y: {
                        grid: {
                            color: 'hsl(0, 0%, 20%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        }
                    }
                }
            }
        });
    }

    initializeFederationPerformanceChart() {
        const ctx = document.getElementById('federationPerformanceChart');
        if (!ctx) return;

        const rounds = [];
        const accuracy = [];
        const privacySpent = [];

        // Generate data for last 20 rounds
        for (let i = 20; i >= 1; i--) {
            rounds.push(`Round ${828 + (20 - i)}`);
            accuracy.push(0.85 + Math.random() * 0.12);
            privacySpent.push(Math.random() * 0.15 + 0.02);
        }

        this.charts.federationPerformance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: rounds,
                datasets: [{
                    label: 'Model Accuracy',
                    data: accuracy,
                    borderColor: 'hsl(142, 76%, 36%)',
                    backgroundColor: 'hsla(142, 76%, 36%, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y'
                }, {
                    label: 'Privacy Budget Used',
                    data: privacySpent,
                    borderColor: 'hsl(48, 96%, 53%)',
                    backgroundColor: 'hsla(48, 96%, 53%, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y1'
                }]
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
                        position: 'top',
                        labels: {
                            color: 'hsl(0, 0%, 80%)',
                            usePointStyle: true
                        }
                    },
                    tooltip: {
                        backgroundColor: 'hsl(0, 0%, 10%)',
                        titleColor: 'hsl(0, 0%, 90%)',
                        bodyColor: 'hsl(0, 0%, 80%)',
                        borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                        borderWidth: 1,
                        callbacks: {
                            label: function(context) {
                                let label = context.dataset.label || '';
                                if (label) {
                                    label += ': ';
                                }
                                if (context.datasetIndex === 0) {
                                    label += (context.parsed.y * 100).toFixed(1) + '%';
                                } else {
                                    label += (context.parsed.y * 100).toFixed(2) + '% budget';
                                }
                                return label;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'hsl(0, 0%, 20%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)',
                            maxRotation: 45
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        grid: {
                            color: 'hsl(0, 0%, 20%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)',
                            callback: function(value) {
                                return (value * 100).toFixed(0) + '%';
                            }
                        },
                        min: 0.8,
                        max: 1.0
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        grid: {
                            drawOnChartArea: false,
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)',
                            callback: function(value) {
                                return (value * 100).toFixed(1) + '%';
                            }
                        },
                        min: 0,
                        max: 0.2
                    }
                }
            }
        });
    }

    initializeDeploymentChart() {
        const ctx = document.getElementById('deploymentChart');
        if (!ctx) return;

        this.charts.deployment = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Desktop Linux', 'Desktop Windows', 'Mobile Android', 'Jetson Nano', 'Raspberry Pi'],
                datasets: [{
                    data: [15, 12, 8, 5, 3],
                    backgroundColor: [
                        'hsl(262.1, 83.3%, 57.8%)',
                        'hsl(270, 95%, 75%)',
                        'hsl(252, 95%, 75%)',
                        'hsl(280, 95%, 75%)',
                        'hsl(242, 95%, 75%)'
                    ],
                    borderColor: 'hsl(0, 0%, 10%)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: {
                            color: 'hsl(0, 0%, 80%)',
                            usePointStyle: true,
                            padding: 20
                        }
                    },
                    tooltip: {
                        backgroundColor: 'hsl(0, 0%, 10%)',
                        titleColor: 'hsl(0, 0%, 90%)',
                        bodyColor: 'hsl(0, 0%, 80%)',
                        borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                        borderWidth: 1,
                        callbacks: {
                            label: function(context) {
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((context.parsed * 100) / total).toFixed(1);
                                return `${context.label}: ${context.parsed} devices (${percentage}%)`;
                            }
                        }
                    }
                }
            }
        });
    }

    initializePerformanceChart() {
        const ctx = document.getElementById('performanceChart');
        if (!ctx) return;

        const days = [];
        const avgInferenceTime = [];
        const accuracy = [];
        const memoryEfficiency = [];

        // Generate data for last 7 days
        const dayNames = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
        for (let i = 6; i >= 0; i--) {
            const date = new Date();
            date.setDate(date.getDate() - i);
            days.push(dayNames[date.getDay()]);
            
            avgInferenceTime.push(180 + Math.random() * 40 - 20);
            accuracy.push(0.92 + Math.random() * 0.06);
            memoryEfficiency.push(0.72 + Math.random() * 0.12);
        }

        this.charts.performance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: days,
                datasets: [{
                    label: 'Avg Inference Time (ms)',
                    data: avgInferenceTime,
                    borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                    backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y'
                }, {
                    label: 'Model Accuracy (%)',
                    data: accuracy.map(val => val * 100),
                    borderColor: 'hsl(142, 76%, 36%)',
                    backgroundColor: 'hsla(142, 76%, 36%, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y1'
                }, {
                    label: 'Memory Efficiency (%)',
                    data: memoryEfficiency.map(val => val * 100),
                    borderColor: 'hsl(280, 95%, 75%)',
                    backgroundColor: 'hsla(280, 95%, 75%, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y1'
                }]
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
                        position: 'top',
                        labels: {
                            color: 'hsl(0, 0%, 80%)',
                            usePointStyle: true
                        }
                    },
                    tooltip: {
                        backgroundColor: 'hsl(0, 0%, 10%)',
                        titleColor: 'hsl(0, 0%, 90%)',
                        bodyColor: 'hsl(0, 0%, 80%)',
                        borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                        borderWidth: 1
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'hsl(0, 0%, 20%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        grid: {
                            color: 'hsl(0, 0%, 20%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)',
                            callback: function(value) {
                                return value.toFixed(0) + 'ms';
                            }
                        },
                        title: {
                            display: true,
                            text: 'Inference Time (ms)',
                            color: 'hsl(0, 0%, 60%)'
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        grid: {
                            drawOnChartArea: false,
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)',
                            callback: function(value) {
                                return value.toFixed(0) + '%';
                            }
                        },
                        title: {
                            display: true,
                            text: 'Accuracy / Efficiency (%)',
                            color: 'hsl(0, 0%, 60%)'
                        },
                        min: 70,
                        max: 100
                    }
                }
            }
        });
    }

    refreshChartsInActiveTab(tabName) {
        switch(tabName) {
            case 'overview':
                if (this.charts.networkActivity) {
                    this.charts.networkActivity.resize();
                }
                break;
            case 'federation':
                if (this.charts.federationPerformance) {
                    this.charts.federationPerformance.resize();
                }
                break;
            case 'deployment':
                if (this.charts.deployment) {
                    this.charts.deployment.resize();
                }
                break;
            case 'performance':
                if (this.charts.performance) {
                    this.charts.performance.resize();
                }
                break;
        }
    }

    startRealTimeUpdates() {
        this.refreshTimer = setInterval(() => {
            this.updateMetrics();
            this.updateCharts();
        }, this.refreshInterval);
        
        console.log(`Real-time updates started (${this.refreshInterval}ms interval)`);
    }

    updateMetrics() {
        // Simulate real-time metric updates
        this.simulatedData.federatedClients += Math.floor(Math.random() * 3) - 1;
        this.simulatedData.edgeDevices += Math.floor(Math.random() * 2);
        this.simulatedData.totalInferences += Math.floor(Math.random() * 1000) + 500;
        this.simulatedData.roundsCompleted += Math.floor(Math.random() * 2);
        this.simulatedData.globalPatterns += Math.floor(Math.random() * 5);
        this.simulatedData.privacyBudget += Math.random() * 2 - 1;
        
        // Ensure reasonable bounds
        this.simulatedData.federatedClients = Math.max(120, Math.min(150, this.simulatedData.federatedClients));
        this.simulatedData.edgeDevices = Math.max(40, Math.min(60, this.simulatedData.edgeDevices));
        this.simulatedData.privacyBudget = Math.max(60, Math.min(75, this.simulatedData.privacyBudget));
        
        // Update DOM elements
        this.updateMetricElement('federatedClients', this.simulatedData.federatedClients);
        this.updateMetricElement('edgeDevices', this.simulatedData.edgeDevices);
        this.updateMetricElement('modelVariants', this.simulatedData.modelVariants);
        this.updateMetricElement('totalInferences', this.formatNumber(this.simulatedData.totalInferences));
        this.updateMetricElement('roundsCompleted', this.simulatedData.roundsCompleted);
        this.updateMetricElement('globalPatterns', this.simulatedData.globalPatterns);
        this.updateMetricElement('privacyBudget', Math.round(this.simulatedData.privacyBudget) + '%');
        
        // Update progress bar
        const progressBar = document.querySelector('.progress-fill');
        if (progressBar) {
            progressBar.style.width = `${this.simulatedData.privacyBudget}%`;
        }
    }

    updateMetricElement(elementId, value) {
        const element = document.getElementById(elementId);
        if (element) {
            element.textContent = value;
        }
    }

    formatNumber(num) {
        if (num >= 1000000) {
            return (num / 1000000).toFixed(1) + 'M';
        } else if (num >= 1000) {
            return (num / 1000).toFixed(1) + 'K';
        }
        return num.toString();
    }

    updateCharts() {
        // Add new data points to charts
        Object.values(this.charts).forEach(chart => {
            if (chart && chart.data && chart.data.datasets) {
                chart.data.datasets.forEach(dataset => {
                    if (dataset.data.length > 0) {
                        // Add new data point
                        const newValue = dataset.data[dataset.data.length - 1] + 
                                       (Math.random() - 0.5) * dataset.data[dataset.data.length - 1] * 0.1;
                        dataset.data.push(newValue);
                        
                        // Remove old data point if too many
                        if (dataset.data.length > 24) {
                            dataset.data.shift();
                        }
                    }
                });
                
                // Update labels for time-series charts
                if (chart.data.labels && chart.data.labels.length > 0) {
                    const now = new Date();
                    chart.data.labels.push(now.toLocaleTimeString('en-US', { 
                        hour: '2-digit', 
                        minute: '2-digit',
                        hour12: false 
                    }));
                    
                    if (chart.data.labels.length > 24) {
                        chart.data.labels.shift();
                    }
                }
                
                chart.update('none'); // Update without animation for performance
            }
        });
    }

    setupExportControls() {
        // Export functionality
        window.exportData = (dataType) => {
            this.exportData(dataType);
        };
    }

    exportData(dataType) {
        let data = {};
        const timestamp = new Date().toISOString();
        
        switch(dataType) {
            case 'network-activity':
                data = {
                    type: 'network_activity',
                    timestamp: timestamp,
                    metrics: this.simulatedData,
                    chart_data: this.charts.networkActivity ? this.charts.networkActivity.data : null
                };
                break;
            case 'federation-performance':
                data = {
                    type: 'federation_performance',
                    timestamp: timestamp,
                    metrics: this.simulatedData,
                    chart_data: this.charts.federationPerformance ? this.charts.federationPerformance.data : null
                };
                break;
            default:
                data = {
                    type: 'dashboard_export',
                    timestamp: timestamp,
                    all_metrics: this.simulatedData,
                    charts: Object.keys(this.charts)
                };
        }
        
        // Create and download JSON file
        const blob = new Blob([JSON.stringify(data, null, 2)], { 
            type: 'application/json' 
        });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `auriel_federated_${dataType}_${timestamp.split('T')[0]}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        console.log(`Exported ${dataType} data:`, data);
    }

    // API Methods for integration with backend
    async fetchFederationStats() {
        try {
            // In production, this would make actual API calls
            const response = await fetch('/api/federation/stats');
            const data = await response.json();
            return data;
        } catch (error) {
            console.warn('API not available, using simulated data');
            return this.simulatedData;
        }
    }

    async fetchDeviceMetrics() {
        try {
            const response = await fetch('/api/edge/devices');
            const data = await response.json();
            return data;
        } catch (error) {
            console.warn('API not available, using simulated data');
            return this.getSimulatedDeviceData();
        }
    }

    getSimulatedDeviceData() {
        return [
            {
                name: 'Desktop Linux #1',
                status: 'online',
                avgInference: 156,
                memory: '8.2GB',
                gpu: 'RTX 4080',
                inferences: 2300
            },
            {
                name: 'Mobile Android #7',
                status: 'online',
                avgInference: 420,
                memory: '6GB',
                gpu: 'Adreno',
                inferences: 1100
            },
            {
                name: 'Jetson Nano #3',
                status: 'online',
                avgInference: 680,
                memory: '4GB',
                gpu: 'Maxwell',
                inferences: 890
            },
            {
                name: 'Raspberry Pi #12',
                status: 'offline',
                avgInference: 0,
                memory: '1GB',
                gpu: 'CPU Only',
                inferences: 0
            }
        ];
    }

    // Cleanup methods
    destroy() {
        if (this.refreshTimer) {
            clearInterval(this.refreshTimer);
        }
        
        Object.values(this.charts).forEach(chart => {
            if (chart && typeof chart.destroy === 'function') {
                chart.destroy();
            }
        });
        
        console.log('Dashboard destroyed');
    }
}

// Initialize dashboard when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.dashboardInstance = new FederatedLearningDashboard();
});

// Handle page unload
window.addEventListener('beforeunload', () => {
    if (window.dashboardInstance) {
        window.dashboardInstance.destroy();
    }
});
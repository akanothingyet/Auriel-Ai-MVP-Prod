/**
 * Auriel AI - Infrastructure Monitoring Dashboard JavaScript
 * Enterprise Cloud Infrastructure (Checkpoint 8.3)
 */

class InfrastructureMonitoringDashboard {
    constructor() {
        this.charts = {};
        this.autoRefresh = true;
        this.refreshInterval = 5000; // 5 seconds
        this.refreshTimer = null;
        
        // Mock data for demonstration
        this.mockData = {
            nodes: [
                {
                    id: 'node-1',
                    name: 'GPU-Node-A100-01',
                    status: 'healthy',
                    cpu: 45.2,
                    memory: 67.8,
                    gpu: 78.5,
                    temperature: 68.2,
                    activeTasks: 12,
                    services: ['clip-selection', 'scene-detection']
                },
                {
                    id: 'node-2',
                    name: 'CPU-Node-Transcription-01',
                    status: 'healthy',
                    cpu: 52.1,
                    memory: 41.3,
                    gpu: 0,
                    temperature: 45.7,
                    activeTasks: 8,
                    services: ['transcription', 'audio-analysis']
                },
                {
                    id: 'node-3',
                    name: 'GPU-Node-V100-01',
                    status: 'degraded',
                    cpu: 89.4,
                    memory: 78.9,
                    gpu: 95.2,
                    temperature: 82.1,
                    activeTasks: 15,
                    services: ['thumbnail-generation', 'trend-analysis']
                }
            ],
            gpus: [
                {
                    id: 0,
                    model: 'A100-SXM4-40GB',
                    utilization: 78.5,
                    memoryUsage: 67.2,
                    temperature: 68.2,
                    activeTasks: 4,
                    status: 'healthy'
                },
                {
                    id: 1,
                    model: 'V100-SXM2-32GB',
                    utilization: 95.2,
                    memoryUsage: 89.1,
                    temperature: 82.1,
                    activeTasks: 6,
                    status: 'warning'
                },
                {
                    id: 2,
                    model: 'T4',
                    utilization: 23.7,
                    memoryUsage: 34.5,
                    temperature: 52.3,
                    activeTasks: 2,
                    status: 'healthy'
                }
            ],
            services: [
                {
                    name: 'clip-selection',
                    instances: 5,
                    targetMin: 2,
                    targetMax: 20,
                    lastScaling: '2 minutes ago',
                    status: 'healthy'
                },
                {
                    name: 'audio-analysis',
                    instances: 4,
                    targetMin: 2,
                    targetMax: 15,
                    lastScaling: '15 minutes ago',
                    status: 'healthy'
                },
                {
                    name: 'scene-detection',
                    instances: 6,
                    targetMin: 2,
                    targetMax: 12,
                    lastScaling: '5 minutes ago',
                    status: 'scaling'
                }
            ]
        };
        
        this.init();
    }
    
    init() {
        // Initialize Lucide icons
        lucide.createIcons();
        
        // Initialize charts
        this.initializeCharts();
        
        // Load initial data
        this.updateDashboard();
        
        // Start auto-refresh
        this.startAutoRefresh();
        
        console.log('Infrastructure Monitoring Dashboard initialized');
    }
    
    initializeCharts() {
        // System Resource Usage Chart
        const systemCtx = document.getElementById('systemChart').getContext('2d');
        this.charts.system = new Chart(systemCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'CPU %',
                        data: [],
                        borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                        backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                        tension: 0.4,
                        fill: true
                    },
                    {
                        label: 'Memory %',
                        data: [],
                        borderColor: 'hsl(142, 76%, 36%)',
                        backgroundColor: 'hsla(142, 76%, 36%, 0.1)',
                        tension: 0.4,
                        fill: true
                    },
                    {
                        label: 'GPU %',
                        data: [],
                        borderColor: 'hsl(38, 92%, 50%)',
                        backgroundColor: 'hsla(38, 92%, 50%, 0.1)',
                        tension: 0.4,
                        fill: true
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: 'hsl(0, 0%, 85%)'
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'hsl(0, 0%, 26%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        }
                    },
                    y: {
                        grid: {
                            color: 'hsl(0, 0%, 26%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        },
                        min: 0,
                        max: 100
                    }
                }
            }
        });
        
        // Request Throughput Chart
        const throughputCtx = document.getElementById('throughputChart').getContext('2d');
        this.charts.throughput = new Chart(throughputCtx, {
            type: 'bar',
            data: {
                labels: ['Clip Selection', 'Audio Analysis', 'Scene Detection', 'Transcription', 'Thumbnail Gen'],
                datasets: [
                    {
                        label: 'Requests/sec',
                        data: [],
                        backgroundColor: [
                            'hsla(262.1, 83.3%, 57.8%, 0.8)',
                            'hsla(270, 95%, 75%, 0.8)',
                            'hsla(252, 95%, 75%, 0.8)',
                            'hsla(280, 95%, 75%, 0.8)',
                            'hsla(242, 95%, 75%, 0.8)'
                        ],
                        borderColor: [
                            'hsl(262.1, 83.3%, 57.8%)',
                            'hsl(270, 95%, 75%)',
                            'hsl(252, 95%, 75%)',
                            'hsl(280, 95%, 75%)',
                            'hsl(242, 95%, 75%)'
                        ],
                        borderWidth: 2
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'hsl(0, 0%, 26%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        }
                    },
                    y: {
                        grid: {
                            color: 'hsl(0, 0%, 26%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        },
                        beginAtZero: true
                    }
                }
            }
        });
        
        // GPU Utilization Chart
        const gpuCtx = document.getElementById('gpuChart').getContext('2d');
        this.charts.gpu = new Chart(gpuCtx, {
            type: 'doughnut',
            data: {
                labels: [],
                datasets: [
                    {
                        data: [],
                        backgroundColor: [
                            'hsl(262.1, 83.3%, 57.8%)',
                            'hsl(270, 95%, 75%)',
                            'hsl(252, 95%, 75%)',
                            'hsl(280, 95%, 75%)'
                        ],
                        borderColor: 'hsl(0, 0%, 12%)',
                        borderWidth: 2
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            color: 'hsl(0, 0%, 85%)',
                            padding: 20
                        }
                    }
                }
            }
        });
        
        // Scaling Events Chart
        const scalingCtx = document.getElementById('scalingChart').getContext('2d');
        this.charts.scaling = new Chart(scalingCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Scale Up Events',
                        data: [],
                        borderColor: 'hsl(142, 76%, 36%)',
                        backgroundColor: 'hsla(142, 76%, 36%, 0.1)',
                        tension: 0.4,
                        fill: true
                    },
                    {
                        label: 'Scale Down Events',
                        data: [],
                        borderColor: 'hsl(268, 100%, 70%)',
                        backgroundColor: 'hsla(268, 100%, 70%, 0.1)',
                        tension: 0.4,
                        fill: true
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: 'hsl(0, 0%, 85%)'
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'hsl(0, 0%, 26%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        }
                    },
                    y: {
                        grid: {
                            color: 'hsl(0, 0%, 26%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        },
                        beginAtZero: true
                    }
                }
            }
        });
        
        // Load Balancer Chart
        const lbCtx = document.getElementById('loadBalancerChart').getContext('2d');
        this.charts.loadBalancer = new Chart(lbCtx, {
            type: 'radar',
            data: {
                labels: ['Response Time', 'Throughput', 'Success Rate', 'Load Distribution', 'Latency'],
                datasets: [
                    {
                        label: 'Current Performance',
                        data: [],
                        backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.2)',
                        borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                        pointBackgroundColor: 'hsl(262.1, 83.3%, 57.8%)',
                        pointBorderColor: '#fff',
                        pointHoverBackgroundColor: '#fff',
                        pointHoverBorderColor: 'hsl(262.1, 83.3%, 57.8%)'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: 'hsl(0, 0%, 85%)'
                        }
                    }
                },
                scales: {
                    r: {
                        grid: {
                            color: 'hsl(0, 0%, 26%)'
                        },
                        angleLines: {
                            color: 'hsl(0, 0%, 26%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)',
                            backdropColor: 'transparent'
                        },
                        pointLabels: {
                            color: 'hsl(0, 0%, 60%)'
                        },
                        min: 0,
                        max: 100
                    }
                }
            }
        });
        
        // Performance Chart
        const performanceCtx = document.getElementById('performanceChart').getContext('2d');
        this.charts.performance = new Chart(performanceCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Average Response Time (ms)',
                        data: [],
                        borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                        backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                        tension: 0.4,
                        fill: true,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Throughput (req/s)',
                        data: [],
                        borderColor: 'hsl(142, 76%, 36%)',
                        backgroundColor: 'hsla(142, 76%, 36%, 0.1)',
                        tension: 0.4,
                        fill: true,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    mode: 'index',
                    intersect: false
                },
                plugins: {
                    legend: {
                        labels: {
                            color: 'hsl(0, 0%, 85%)'
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'hsl(0, 0%, 26%)'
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
                            color: 'hsl(0, 0%, 26%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        grid: {
                            drawOnChartArea: false
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)'
                        }
                    }
                }
            }
        });
    }
    
    updateDashboard() {
        this.updateOverviewMetrics();
        this.updateCharts();
        this.updateNodesGrid();
        this.updateGPUTable();
        this.updateScalingTable();
        this.updateServicesGrid();
        this.updateLogs();
        this.updateAlerts();
    }
    
    updateOverviewMetrics() {
        // Calculate totals from mock data
        const totalNodes = this.mockData.nodes.length;
        const avgCpu = this.mockData.nodes.reduce((sum, node) => sum + node.cpu, 0) / totalNodes;
        const avgMemory = this.mockData.nodes.reduce((sum, node) => sum + node.memory, 0) / totalNodes;
        const avgGpu = this.mockData.gpus.reduce((sum, gpu) => sum + gpu.utilization, 0) / this.mockData.gpus.length;
        const totalRequests = this.mockData.nodes.reduce((sum, node) => sum + node.activeTasks, 0);
        const responseTime = Math.random() * 15 + 10; // Mock response time
        
        // Update metric values
        document.getElementById('totalNodes').textContent = totalNodes;
        document.getElementById('cpuUtilization').textContent = `${avgCpu.toFixed(1)}%`;
        document.getElementById('memoryUsage').textContent = `${avgMemory.toFixed(1)}%`;
        document.getElementById('gpuUtilization').textContent = `${avgGpu.toFixed(1)}%`;
        document.getElementById('activeRequests').textContent = totalRequests;
        document.getElementById('responseTime').textContent = `${responseTime.toFixed(1)}ms`;
        
        // Update system status
        const systemStatus = document.getElementById('systemStatus');
        const healthyNodes = this.mockData.nodes.filter(node => node.status === 'healthy').length;
        
        if (healthyNodes === totalNodes) {
            systemStatus.className = 'status-indicator healthy';
            systemStatus.innerHTML = '<i data-lucide="check-circle" class="icon"></i><span>System Healthy</span>';
        } else if (healthyNodes > totalNodes / 2) {
            systemStatus.className = 'status-indicator warning';
            systemStatus.innerHTML = '<i data-lucide="alert-triangle" class="icon"></i><span>System Degraded</span>';
        } else {
            systemStatus.className = 'status-indicator critical';
            systemStatus.innerHTML = '<i data-lucide="x-circle" class="icon"></i><span>System Critical</span>';
        }
        
        // Update trend indicators
        this.updateMetricChanges();
        
        lucide.createIcons();
    }
    
    updateMetricChanges() {
        // Mock trend data - in production this would be calculated from historical data
        const changes = [
            { id: 'cpuChange', value: 2.4, isPositive: false },
            { id: 'memoryChange', value: -1.2, isPositive: true },
            { id: 'gpuChange', value: 5.7, isPositive: false },
            { id: 'requestsChange', value: 12.3, isPositive: false },
            { id: 'responseTimeChange', value: -8.9, isPositive: true }
        ];
        
        changes.forEach(change => {
            const element = document.getElementById(change.id);
            if (element) {
                const className = change.isPositive ? 'metric-change positive' : 'metric-change negative';
                const icon = change.isPositive ? 'trending-up' : 'trending-down';
                const sign = change.value > 0 ? '+' : '';
                
                element.className = className;
                element.innerHTML = `
                    <i data-lucide="${icon}" class="icon"></i>
                    <span>${sign}${change.value}%</span>
                `;
            }
        });
    }
    
    updateCharts() {
        // Update system chart with time series data
        const now = new Date();
        const timeLabel = now.toLocaleTimeString();
        
        // System resource chart
        const systemChart = this.charts.system;
        systemChart.data.labels.push(timeLabel);
        
        // Add mock data points
        const cpuAvg = this.mockData.nodes.reduce((sum, node) => sum + node.cpu, 0) / this.mockData.nodes.length;
        const memAvg = this.mockData.nodes.reduce((sum, node) => sum + node.memory, 0) / this.mockData.nodes.length;
        const gpuAvg = this.mockData.gpus.reduce((sum, gpu) => sum + gpu.utilization, 0) / this.mockData.gpus.length;
        
        systemChart.data.datasets[0].data.push(cpuAvg + (Math.random() - 0.5) * 10);
        systemChart.data.datasets[1].data.push(memAvg + (Math.random() - 0.5) * 10);
        systemChart.data.datasets[2].data.push(gpuAvg + (Math.random() - 0.5) * 10);
        
        // Keep only last 20 data points
        if (systemChart.data.labels.length > 20) {
            systemChart.data.labels.shift();
            systemChart.data.datasets.forEach(dataset => dataset.data.shift());
        }
        
        systemChart.update('none');
        
        // Update throughput chart
        const throughputChart = this.charts.throughput;
        throughputChart.data.datasets[0].data = [
            Math.random() * 50 + 10,
            Math.random() * 40 + 5,
            Math.random() * 30 + 15,
            Math.random() * 45 + 20,
            Math.random() * 35 + 8
        ];
        throughputChart.update('none');
        
        // Update GPU chart
        const gpuChart = this.charts.gpu;
        gpuChart.data.labels = this.mockData.gpus.map(gpu => gpu.model);
        gpuChart.data.datasets[0].data = this.mockData.gpus.map(gpu => gpu.utilization);
        gpuChart.update('none');
        
        // Update scaling chart
        const scalingChart = this.charts.scaling;
        scalingChart.data.labels.push(timeLabel);
        scalingChart.data.datasets[0].data.push(Math.floor(Math.random() * 3)); // Scale up events
        scalingChart.data.datasets[1].data.push(Math.floor(Math.random() * 2)); // Scale down events
        
        if (scalingChart.data.labels.length > 20) {
            scalingChart.data.labels.shift();
            scalingChart.data.datasets.forEach(dataset => dataset.data.shift());
        }
        
        scalingChart.update('none');
        
        // Update load balancer radar chart
        const lbChart = this.charts.loadBalancer;
        lbChart.data.datasets[0].data = [
            85 + Math.random() * 10, // Response Time
            78 + Math.random() * 15, // Throughput
            95 + Math.random() * 5,  // Success Rate
            82 + Math.random() * 12, // Load Distribution
            88 + Math.random() * 8   // Latency
        ];
        lbChart.update('none');
        
        // Update performance chart
        const perfChart = this.charts.performance;
        perfChart.data.labels.push(timeLabel);
        perfChart.data.datasets[0].data.push(15 + Math.random() * 10); // Response time
        perfChart.data.datasets[1].data.push(45 + Math.random() * 20); // Throughput
        
        if (perfChart.data.labels.length > 20) {
            perfChart.data.labels.shift();
            perfChart.data.datasets.forEach(dataset => dataset.data.shift());
        }
        
        perfChart.update('none');
        
        // Update load balancer metrics
        document.getElementById('successRate').textContent = '98.7%';
        document.getElementById('lbStrategy').textContent = 'AI-Smart';
    }
    
    updateNodesGrid() {
        const nodesGrid = document.getElementById('nodesGrid');
        nodesGrid.innerHTML = '';
        
        this.mockData.nodes.forEach(node => {
            const nodeCard = document.createElement('div');
            nodeCard.className = 'node-card';
            nodeCard.innerHTML = `
                <div class="node-header">
                    <div class="node-name">${node.name}</div>
                    <div class="node-status ${node.status}">${node.status}</div>
                </div>
                <div class="node-metrics">
                    <div class="node-metric">CPU:</div>
                    <div class="node-metric-value">${node.cpu.toFixed(1)}%</div>
                    <div class="node-metric">Memory:</div>
                    <div class="node-metric-value">${node.memory.toFixed(1)}%</div>
                    <div class="node-metric">GPU:</div>
                    <div class="node-metric-value">${node.gpu ? node.gpu.toFixed(1) + '%' : 'N/A'}</div>
                    <div class="node-metric">Temp:</div>
                    <div class="node-metric-value">${node.temperature.toFixed(1)}°C</div>
                    <div class="node-metric">Tasks:</div>
                    <div class="node-metric-value">${node.activeTasks}</div>
                    <div class="node-metric">Services:</div>
                    <div class="node-metric-value">${node.services.length}</div>
                </div>
                <div style="margin-top: 12px;">
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: ${node.cpu}%"></div>
                    </div>
                </div>
            `;
            nodesGrid.appendChild(nodeCard);
        });
    }
    
    updateGPUTable() {
        const tableBody = document.getElementById('gpuTableBody');
        tableBody.innerHTML = '';
        
        this.mockData.gpus.forEach(gpu => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>GPU-${gpu.id}</td>
                <td>${gpu.model}</td>
                <td>${gpu.utilization.toFixed(1)}%</td>
                <td>${gpu.memoryUsage.toFixed(1)}%</td>
                <td>${gpu.temperature.toFixed(1)}°C</td>
                <td>${gpu.activeTasks}</td>
                <td><span class="node-status ${gpu.status}">${gpu.status}</span></td>
            `;
            tableBody.appendChild(row);
        });
    }
    
    updateScalingTable() {
        const tableBody = document.getElementById('scalingTableBody');
        tableBody.innerHTML = '';
        
        this.mockData.services.forEach(service => {
            const row = document.createElement('tr');
            const statusClass = service.status === 'scaling' ? 'warning' : 'healthy';
            row.innerHTML = `
                <td>${service.name}</td>
                <td>${service.instances}</td>
                <td>${service.targetMin} - ${service.targetMax}</td>
                <td>${service.lastScaling}</td>
                <td>CPU > 70%</td>
                <td><span class="node-status ${statusClass}">${service.status}</span></td>
            `;
            tableBody.appendChild(row);
        });
    }
    
    updateServicesGrid() {
        const servicesGrid = document.getElementById('servicesGrid');
        servicesGrid.innerHTML = '';
        
        const services = [
            { name: 'Kubernetes Orchestrator', status: 'healthy', uptime: '99.9%' },
            { name: 'GPU Coordinator', status: 'healthy', uptime: '99.7%' },
            { name: 'Auto Scaling Pipeline', status: 'healthy', uptime: '99.8%' },
            { name: 'GStreamer Integration', status: 'healthy', uptime: '99.5%' },
            { name: 'Load Balancer', status: 'healthy', uptime: '99.9%' },
            { name: 'Monitoring System', status: 'healthy', uptime: '100%' }
        ];
        
        services.forEach(service => {
            const serviceCard = document.createElement('div');
            serviceCard.className = 'node-card';
            serviceCard.innerHTML = `
                <div class="node-header">
                    <div class="node-name">${service.name}</div>
                    <div class="node-status ${service.status}">${service.status}</div>
                </div>
                <div class="node-metrics">
                    <div class="node-metric">Uptime:</div>
                    <div class="node-metric-value">${service.uptime}</div>
                    <div class="node-metric">Last Check:</div>
                    <div class="node-metric-value">< 1 min</div>
                </div>
            `;
            servicesGrid.appendChild(serviceCard);
        });
    }
    
    updateLogs() {
        const logsContainer = document.getElementById('logsContainer');
        const now = new Date().toLocaleTimeString();
        
        // Mock log entries
        const mockLogs = [
            `[${now}] [INFO] GPU Coordinator: Task allocation completed for clip-selection`,
            `[${now}] [INFO] Auto Scaling: Scaled scene-detection from 4 to 6 instances`,
            `[${now}] [WARN] Load Balancer: Node node-3 high utilization detected`,
            `[${now}] [INFO] Kubernetes: Pod clip-selection-7f8b9c5d4-xyz started`,
            `[${now}] [INFO] GStreamer: Video processing completed successfully`
        ];
        
        // Add new log entry
        const logEntry = document.createElement('div');
        logEntry.style.marginBottom = '4px';
        logEntry.style.color = mockLogs[0].includes('WARN') ? 'hsl(38, 92%, 50%)' : 'hsl(0, 0%, 85%)';
        logEntry.textContent = mockLogs[Math.floor(Math.random() * mockLogs.length)];
        
        // Insert at beginning
        logsContainer.insertBefore(logEntry, logsContainer.firstChild);
        
        // Keep only last 50 log entries
        while (logsContainer.children.length > 50) {
            logsContainer.removeChild(logsContainer.lastChild);
        }
    }
    
    updateAlerts() {
        const alertsContainer = document.getElementById('alertsContainer');
        
        // Mock alerts
        const alerts = [
            {
                type: 'warning',
                title: 'High GPU Temperature',
                message: 'GPU-1 (V100-SXM2-32GB) running at 82.1°C - consider scaling workload',
                timestamp: '2 minutes ago'
            },
            {
                type: 'info',
                title: 'Scaling Event',
                message: 'Auto-scaled scene-detection service from 4 to 6 instances due to high demand',
                timestamp: '5 minutes ago'
            }
        ];
        
        alertsContainer.innerHTML = '';
        
        alerts.forEach(alert => {
            const alertCard = document.createElement('div');
            alertCard.className = 'metric-card';
            alertCard.innerHTML = `
                <div class="metric-header">
                    <span class="metric-title">${alert.title}</span>
                    <i data-lucide="${alert.type === 'warning' ? 'alert-triangle' : 'info'}" class="metric-icon"></i>
                </div>
                <div style="color: var(--neutral-200); margin-bottom: 8px;">${alert.message}</div>
                <div class="metric-change neutral">
                    <i data-lucide="clock" class="icon"></i>
                    <span>${alert.timestamp}</span>
                </div>
            `;
            alertsContainer.appendChild(alertCard);
        });
        
        lucide.createIcons();
    }
    
    startAutoRefresh() {
        if (this.autoRefresh) {
            this.refreshTimer = setInterval(() => {
                this.updateDashboard();
            }, this.refreshInterval);
        }
    }
    
    stopAutoRefresh() {
        if (this.refreshTimer) {
            clearInterval(this.refreshTimer);
            this.refreshTimer = null;
        }
    }
    
    toggleAutoRefresh() {
        this.autoRefresh = !this.autoRefresh;
        
        if (this.autoRefresh) {
            this.startAutoRefresh();
            console.log('Auto-refresh enabled');
        } else {
            this.stopAutoRefresh();
            console.log('Auto-refresh disabled');
        }
    }
}

// Tab navigation functions
function showTab(tabName) {
    // Hide all tab contents
    const tabContents = document.querySelectorAll('.tab-content');
    tabContents.forEach(content => {
        content.classList.remove('active');
    });
    
    // Remove active class from all sidebar links
    const sidebarLinks = document.querySelectorAll('.sidebar-link');
    sidebarLinks.forEach(link => {
        link.classList.remove('active');
    });
    
    // Show selected tab
    const targetTab = document.getElementById(tabName);
    if (targetTab) {
        targetTab.classList.add('active');
    }
    
    // Add active class to clicked link
    const targetLink = document.querySelector(`a[href="#${tabName}"]`);
    if (targetLink) {
        targetLink.classList.add('active');
    }
    
    // Re-render charts when switching to chart tabs
    if (['overview', 'gpu', 'scaling', 'loadbalancer', 'performance'].includes(tabName)) {
        setTimeout(() => {
            Object.values(window.dashboard.charts).forEach(chart => {
                chart.resize();
            });
        }, 100);
    }
}

function toggleAutoRefresh() {
    if (window.dashboard) {
        window.dashboard.toggleAutoRefresh();
    }
}

// Initialize dashboard when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new InfrastructureMonitoringDashboard();
});

// Handle window resize for chart responsiveness
window.addEventListener('resize', () => {
    if (window.dashboard && window.dashboard.charts) {
        Object.values(window.dashboard.charts).forEach(chart => {
            chart.resize();
        });
    }
});
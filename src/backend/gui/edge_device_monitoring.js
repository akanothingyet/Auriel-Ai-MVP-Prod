/**
 * Edge Device Monitoring JavaScript
 * =================================
 * 
 * Real-time monitoring interface for edge devices running federated learning
 * models with performance tracking, diagnostics, and optimization controls.
 */

class EdgeDeviceMonitoring {
    constructor() {
        this.devices = [];
        this.charts = {};
        this.selectedDevice = null;
        this.refreshInterval = 15000; // 15 seconds
        this.refreshTimer = null;
        
        // Simulated data
        this.overviewStats = {
            totalDevices: 43,
            onlineDevices: 38,
            avgPerformance: 87,
            totalInferences: 15200
        };
        
        this.initializeMonitoring();
    }

    initializeMonitoring() {
        console.log('Initializing Edge Device Monitoring...');
        
        // Initialize Lucide icons
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
        
        // Generate sample devices
        this.generateSampleDevices();
        
        // Setup event listeners
        this.setupEventListeners();
        
        // Initialize charts
        this.initializeCharts();
        
        // Load devices
        this.loadDevices();
        
        // Update overview stats
        this.updateOverviewStats();
        
        // Start real-time updates
        this.startRealTimeUpdates();
        
        console.log('Edge Device Monitoring initialized successfully');
    }

    generateSampleDevices() {
        const deviceTypes = [
            { type: 'desktop', icon: 'monitor', platforms: ['Linux', 'Windows', 'macOS'] },
            { type: 'mobile', icon: 'smartphone', platforms: ['Android', 'iOS'] },
            { type: 'embedded', icon: 'cpu', platforms: ['Pi', 'Jetson', 'EdgeTPU'] }
        ];

        const statuses = ['online', 'offline', 'warning'];
        const locations = ['US-East', 'US-West', 'EU-Central', 'Asia-Pacific'];

        this.devices = [];

        for (let i = 1; i <= 43; i++) {
            const deviceType = deviceTypes[Math.floor(Math.random() * deviceTypes.length)];
            const platform = deviceType.platforms[Math.floor(Math.random() * deviceType.platforms.length)];
            const status = statuses[Math.floor(Math.random() * statuses.length)];
            
            // Bias towards online status
            const finalStatus = Math.random() < 0.85 ? 'online' : status;
            
            const device = {
                id: `device_${i}`,
                name: `${platform} Device #${i}`,
                type: deviceType.type,
                platform: platform,
                icon: deviceType.icon,
                status: finalStatus,
                location: locations[Math.floor(Math.random() * locations.length)],
                hardware: this.generateHardwareSpecs(deviceType.type, platform),
                performance: this.generatePerformanceMetrics(finalStatus),
                lastSeen: this.generateLastSeen(finalStatus),
                uptime: this.generateUptime(finalStatus),
                models: this.generateDeployedModels()
            };
            
            this.devices.push(device);
        }
    }

    generateHardwareSpecs(type, platform) {
        const specs = {
            desktop: {
                cpu: ['Intel i7-12700K', 'AMD Ryzen 7 5800X', 'Intel i5-11600K'][Math.floor(Math.random() * 3)],
                memory: ['8GB', '16GB', '32GB'][Math.floor(Math.random() * 3)],
                gpu: ['RTX 4080', 'RTX 3070', 'GTX 1660'][Math.floor(Math.random() * 3)],
                storage: ['512GB SSD', '1TB SSD', '2TB HDD'][Math.floor(Math.random() * 3)]
            },
            mobile: {
                cpu: ['Snapdragon 888', 'A15 Bionic', 'Exynos 2100'][Math.floor(Math.random() * 3)],
                memory: ['6GB', '8GB', '12GB'][Math.floor(Math.random() * 3)],
                gpu: ['Adreno 660', 'Apple GPU', 'Mali-G78'][Math.floor(Math.random() * 3)],
                storage: ['128GB', '256GB', '512GB'][Math.floor(Math.random() * 3)]
            },
            embedded: {
                cpu: ['ARM Cortex-A72', 'NVIDIA Xavier', 'Raspberry Pi 4'][Math.floor(Math.random() * 3)],
                memory: ['4GB', '8GB', '16GB'][Math.floor(Math.random() * 3)],
                gpu: ['Tegra X1', 'Mali-G72', 'VideoCore VI'][Math.floor(Math.random() * 3)],
                storage: ['64GB eMMC', '128GB SD', '256GB SSD'][Math.floor(Math.random() * 3)]
            }
        };
        
        return specs[type] || specs.desktop;
    }

    generatePerformanceMetrics(status) {
        if (status === 'offline') {
            return {
                cpuUsage: 0,
                memoryUsage: 0,
                gpuUsage: 0,
                networkUsage: 0,
                inferenceTime: 0,
                accuracy: 0,
                totalInferences: Math.floor(Math.random() * 1000),
                performance: 0
            };
        }
        
        const basePerformance = status === 'warning' ? 0.4 : 0.7;
        const performance = basePerformance + Math.random() * (1 - basePerformance);
        
        return {
            cpuUsage: Math.floor(20 + Math.random() * 60),
            memoryUsage: Math.floor(30 + Math.random() * 50),
            gpuUsage: Math.floor(10 + Math.random() * 70),
            networkUsage: Math.floor(5 + Math.random() * 30),
            inferenceTime: Math.floor(50 + Math.random() * 400),
            accuracy: 85 + Math.random() * 13,
            totalInferences: Math.floor(100 + Math.random() * 5000),
            performance: performance * 100
        };
    }

    generateLastSeen(status) {
        if (status === 'online') {
            return new Date();
        }
        
        const hoursAgo = Math.floor(Math.random() * 72) + 1;
        return new Date(Date.now() - hoursAgo * 60 * 60 * 1000);
    }

    generateUptime(status) {
        if (status === 'offline') return 0;
        
        return Math.floor(Math.random() * 168) + 1; // Hours
    }

    generateDeployedModels() {
        const modelTypes = [
            'story_arc_detector',
            'audio_analyzer', 
            'scene_detector',
            'object_tracker',
            'face_emotion'
        ];
        
        const count = Math.floor(Math.random() * 3) + 1;
        const selected = [];
        
        for (let i = 0; i < count; i++) {
            const model = modelTypes[Math.floor(Math.random() * modelTypes.length)];
            if (!selected.includes(model)) {
                selected.push(model);
            }
        }
        
        return selected;
    }

    setupEventListeners() {
        // Filter change listeners
        document.getElementById('deviceTypeFilter').addEventListener('change', () => {
            this.applyFilters();
        });
        
        document.getElementById('statusFilter').addEventListener('change', () => {
            this.applyFilters();
        });
        
        document.getElementById('performanceFilter').addEventListener('change', () => {
            this.applyFilters();
        });
        
        // Modal close on background click
        document.getElementById('deviceModal').addEventListener('click', (e) => {
            if (e.target.id === 'deviceModal') {
                this.closeDeviceModal();
            }
        });
    }

    initializeCharts() {
        this.initializePerformanceOverviewChart();
    }

    initializePerformanceOverviewChart() {
        const ctx = document.getElementById('performanceOverviewChart');
        if (!ctx) return;

        const hours = [];
        const cpuUsage = [];
        const memoryUsage = [];
        const gpuUsage = [];
        const inference = [];

        // Generate last 24 hours of data
        for (let i = 23; i >= 0; i--) {
            const hour = new Date();
            hour.setHours(hour.getHours() - i);
            hours.push(hour.toLocaleTimeString('en-US', { 
                hour: '2-digit', 
                minute: '2-digit',
                hour12: false 
            }));
            
            cpuUsage.push(30 + Math.random() * 40);
            memoryUsage.push(40 + Math.random() * 35);
            gpuUsage.push(20 + Math.random() * 60);
            inference.push(Math.floor(100 + Math.random() * 300));
        }

        this.charts.performanceOverview = new Chart(ctx, {
            type: 'line',
            data: {
                labels: hours,
                datasets: [{
                    label: 'CPU Usage (%)',
                    data: cpuUsage,
                    borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                    backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y'
                }, {
                    label: 'Memory Usage (%)',
                    data: memoryUsage,
                    borderColor: 'hsl(270, 95%, 75%)',
                    backgroundColor: 'hsla(270, 95%, 75%, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y'
                }, {
                    label: 'GPU Usage (%)',
                    data: gpuUsage,
                    borderColor: 'hsl(252, 95%, 75%)',
                    backgroundColor: 'hsla(252, 95%, 75%, 0.1)',
                    tension: 0.4,
                    yAxisID: 'y'
                }, {
                    label: 'Inferences/hr',
                    data: inference,
                    borderColor: 'hsl(142, 76%, 36%)',
                    backgroundColor: 'hsla(142, 76%, 36%, 0.1)',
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
                                return value.toFixed(0) + '%';
                            }
                        },
                        min: 0,
                        max: 100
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
                                return value.toFixed(0);
                            }
                        },
                        min: 0
                    }
                }
            }
        });
    }

    loadDevices() {
        const devicesGrid = document.getElementById('devicesGrid');
        devicesGrid.innerHTML = '';
        
        const filteredDevices = this.getFilteredDevices();
        
        filteredDevices.forEach(device => {
            const deviceElement = this.createDeviceElement(device);
            devicesGrid.appendChild(deviceElement);
        });
    }

    createDeviceElement(device) {
        const div = document.createElement('div');
        div.className = 'device-card';
        
        const statusClass = device.status;
        const statusText = device.status.charAt(0).toUpperCase() + device.status.slice(1);
        
        const performanceClass = device.performance.performance >= 80 ? 'good' : 
                                device.performance.performance >= 60 ? 'warning' : 'critical';
        
        const lastSeenText = device.status === 'online' ? 'Now' : 
                           this.getRelativeTime(device.lastSeen);
        
        div.innerHTML = `
            <div class="device-header">
                <div class="device-info">
                    <div class="device-icon">
                        <i data-lucide="${device.icon}" style="width: 20px; height: 20px;"></i>
                    </div>
                    <div class="device-details">
                        <h3>${device.name}</h3>
                        <div class="device-type">${device.platform} • ${device.location}</div>
                    </div>
                </div>
                <div class="device-status ${statusClass}">
                    <div class="status-dot"></div>
                    ${statusText}
                </div>
            </div>
            
            <div class="device-metrics">
                <div class="device-metric">
                    <div class="device-metric-label">CPU Usage</div>
                    <div class="device-metric-value">${device.performance.cpuUsage}%</div>
                </div>
                <div class="device-metric">
                    <div class="device-metric-label">Memory</div>
                    <div class="device-metric-value">${device.performance.memoryUsage}%</div>
                </div>
                <div class="device-metric">
                    <div class="device-metric-label">Inference Time</div>
                    <div class="device-metric-value">${device.performance.inferenceTime}ms</div>
                </div>
                <div class="device-metric">
                    <div class="device-metric-label">Last Seen</div>
                    <div class="device-metric-value">${lastSeenText}</div>
                </div>
            </div>
            
            <div class="device-performance">
                <div class="performance-bar">
                    <span class="performance-label">Overall Performance</span>
                    <span class="performance-value">${device.performance.performance.toFixed(0)}%</span>
                </div>
                <div class="progress-bar">
                    <div class="progress-fill ${performanceClass}" style="width: ${device.performance.performance}%;"></div>
                </div>
            </div>
            
            <div class="device-actions">
                <button class="btn btn-primary btn-small" onclick="viewDeviceDetails('${device.id}')">
                    <i data-lucide="eye"></i>
                    Details
                </button>
                <button class="btn btn-secondary btn-small" onclick="restartDevice('${device.id}')">
                    <i data-lucide="rotate-cw"></i>
                    Restart
                </button>
                ${device.status === 'online' ? 
                    `<button class="btn btn-success btn-small" onclick="optimizeDevice('${device.id}')">
                        <i data-lucide="zap"></i>
                        Optimize
                    </button>` : ''
                }
            </div>
        `;
        
        return div;
    }

    getFilteredDevices() {
        const typeFilter = document.getElementById('deviceTypeFilter').value;
        const statusFilter = document.getElementById('statusFilter').value;
        const performanceFilter = document.getElementById('performanceFilter').value;
        
        return this.devices.filter(device => {
            if (typeFilter !== 'all' && device.type !== typeFilter) return false;
            if (statusFilter !== 'all' && device.status !== statusFilter) return false;
            
            if (performanceFilter !== 'all') {
                const perf = device.performance.performance;
                switch (performanceFilter) {
                    case 'excellent':
                        if (perf < 90) return false;
                        break;
                    case 'good':
                        if (perf < 70 || perf >= 90) return false;
                        break;
                    case 'poor':
                        if (perf >= 70) return false;
                        break;
                }
            }
            
            return true;
        });
    }

    applyFilters() {
        this.loadDevices();
        lucide.createIcons();
        
        // Update overview stats based on filtered devices
        const filtered = this.getFilteredDevices();
        this.updateFilteredStats(filtered);
    }

    updateFilteredStats(filteredDevices) {
        const totalDevices = filteredDevices.length;
        const onlineDevices = filteredDevices.filter(d => d.status === 'online').length;
        const avgPerformance = totalDevices > 0 ? 
            filteredDevices.reduce((sum, d) => sum + d.performance.performance, 0) / totalDevices : 0;
        const totalInferences = filteredDevices.reduce((sum, d) => sum + d.performance.totalInferences, 0);
        
        document.getElementById('totalDevices').textContent = totalDevices;
        document.getElementById('onlineDevices').textContent = onlineDevices;
        document.getElementById('avgPerformance').textContent = avgPerformance.toFixed(0) + '%';
        document.getElementById('totalInferences').textContent = this.formatNumber(totalInferences);
    }

    updateOverviewStats() {
        document.getElementById('totalDevices').textContent = this.overviewStats.totalDevices;
        document.getElementById('onlineDevices').textContent = this.overviewStats.onlineDevices;
        document.getElementById('avgPerformance').textContent = this.overviewStats.avgPerformance + '%';
        document.getElementById('totalInferences').textContent = this.formatNumber(this.overviewStats.totalInferences);
    }

    viewDeviceDetails(deviceId) {
        const device = this.devices.find(d => d.id === deviceId);
        if (!device) return;
        
        this.selectedDevice = device;
        
        // Populate modal
        document.getElementById('modalDeviceName').textContent = device.name;
        document.getElementById('modalCpu').textContent = device.hardware.cpu;
        document.getElementById('modalMemory').textContent = device.hardware.memory;
        document.getElementById('modalGpu').textContent = device.hardware.gpu;
        document.getElementById('modalStorage').textContent = device.hardware.storage;
        
        document.getElementById('modalInferenceTime').textContent = device.performance.inferenceTime + 'ms';
        document.getElementById('modalTotalInferences').textContent = this.formatNumber(device.performance.totalInferences);
        document.getElementById('modalAccuracy').textContent = device.performance.accuracy.toFixed(1) + '%';
        document.getElementById('modalUptime').textContent = device.uptime + ' hours';
        
        // Show modal
        document.getElementById('deviceModal').style.display = 'flex';
        
        // Initialize device performance chart
        setTimeout(() => {
            this.initializeDevicePerformanceChart(device);
        }, 100);
    }

    initializeDevicePerformanceChart(device) {
        const ctx = document.getElementById('devicePerformanceChart');
        if (!ctx) return;
        
        // Destroy existing chart if it exists
        if (this.charts.devicePerformance) {
            this.charts.devicePerformance.destroy();
        }
        
        const minutes = [];
        const cpuData = [];
        const memoryData = [];
        const gpuData = [];
        
        // Generate last 30 minutes of data
        for (let i = 29; i >= 0; i--) {
            const time = new Date();
            time.setMinutes(time.getMinutes() - i);
            minutes.push(time.toLocaleTimeString('en-US', { 
                hour: '2-digit', 
                minute: '2-digit',
                hour12: false 
            }));
            
            // Simulate performance data around current levels
            cpuData.push(Math.max(0, Math.min(100, 
                device.performance.cpuUsage + (Math.random() - 0.5) * 20
            )));
            memoryData.push(Math.max(0, Math.min(100, 
                device.performance.memoryUsage + (Math.random() - 0.5) * 15
            )));
            gpuData.push(Math.max(0, Math.min(100, 
                device.performance.gpuUsage + (Math.random() - 0.5) * 25
            )));
        }
        
        this.charts.devicePerformance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: minutes,
                datasets: [{
                    label: 'CPU %',
                    data: cpuData,
                    borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                    backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                    tension: 0.4,
                    fill: true
                }, {
                    label: 'Memory %',
                    data: memoryData,
                    borderColor: 'hsl(270, 95%, 75%)',
                    backgroundColor: 'hsla(270, 95%, 75%, 0.1)',
                    tension: 0.4,
                    fill: true
                }, {
                    label: 'GPU %',
                    data: gpuData,
                    borderColor: 'hsl(252, 95%, 75%)',
                    backgroundColor: 'hsla(252, 95%, 75%, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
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
                            color: 'hsl(0, 0%, 60%)',
                            maxTicksLimit: 6
                        }
                    },
                    y: {
                        grid: {
                            color: 'hsl(0, 0%, 20%)'
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)',
                            callback: function(value) {
                                return value + '%';
                            }
                        },
                        min: 0,
                        max: 100
                    }
                }
            }
        });
    }

    closeDeviceModal() {
        document.getElementById('deviceModal').style.display = 'none';
        if (this.charts.devicePerformance) {
            this.charts.devicePerformance.destroy();
            this.charts.devicePerformance = null;
        }
    }

    startRealTimeUpdates() {
        this.refreshTimer = setInterval(() => {
            this.updateDeviceMetrics();
            this.updateCharts();
        }, this.refreshInterval);
        
        console.log(`Real-time updates started (${this.refreshInterval}ms interval)`);
    }

    updateDeviceMetrics() {
        // Simulate real-time metric updates
        this.devices.forEach(device => {
            if (device.status === 'online') {
                // Update performance metrics with small variations
                device.performance.cpuUsage = Math.max(0, Math.min(100, 
                    device.performance.cpuUsage + (Math.random() - 0.5) * 10
                ));
                device.performance.memoryUsage = Math.max(0, Math.min(100, 
                    device.performance.memoryUsage + (Math.random() - 0.5) * 8
                ));
                device.performance.gpuUsage = Math.max(0, Math.min(100, 
                    device.performance.gpuUsage + (Math.random() - 0.5) * 12
                ));
                device.performance.totalInferences += Math.floor(Math.random() * 5);
                device.uptime += 0.25; // 15 minutes
            }
        });
        
        // Reload devices if no filters are active
        const hasActiveFilters = document.getElementById('deviceTypeFilter').value !== 'all' ||
                                document.getElementById('statusFilter').value !== 'all' ||
                                document.getElementById('performanceFilter').value !== 'all';
        
        if (!hasActiveFilters) {
            this.loadDevices();
            lucide.createIcons();
        }
    }

    updateCharts() {
        // Update performance overview chart with new data
        if (this.charts.performanceOverview) {
            const chart = this.charts.performanceOverview;
            const datasets = chart.data.datasets;
            
            // Add new data points
            datasets.forEach((dataset, index) => {
                let newValue;
                switch (index) {
                    case 0: // CPU
                        newValue = 30 + Math.random() * 40;
                        break;
                    case 1: // Memory
                        newValue = 40 + Math.random() * 35;
                        break;
                    case 2: // GPU
                        newValue = 20 + Math.random() * 60;
                        break;
                    case 3: // Inferences
                        newValue = Math.floor(100 + Math.random() * 300);
                        break;
                }
                
                dataset.data.push(newValue);
                if (dataset.data.length > 24) {
                    dataset.data.shift();
                }
            });
            
            // Update labels
            const now = new Date();
            chart.data.labels.push(now.toLocaleTimeString('en-US', { 
                hour: '2-digit', 
                minute: '2-digit',
                hour12: false 
            }));
            
            if (chart.data.labels.length > 24) {
                chart.data.labels.shift();
            }
            
            chart.update('none');
        }
    }

    getRelativeTime(date) {
        const now = new Date();
        const diff = now - date;
        const hours = Math.floor(diff / (1000 * 60 * 60));
        const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
        
        if (hours > 0) {
            return `${hours}h ago`;
        } else if (minutes > 0) {
            return `${minutes}m ago`;
        } else {
            return 'Just now';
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

    // API integration methods
    async restartDevice(deviceId) {
        const device = this.devices.find(d => d.id === deviceId);
        if (!device) return;
        
        try {
            console.log(`Restarting device: ${device.name}`);
            
            // Update device status
            device.status = 'warning';
            device.uptime = 0;
            
            // Reload devices to show updated status
            this.loadDevices();
            lucide.createIcons();
            
            // Simulate restart completion
            setTimeout(() => {
                device.status = 'online';
                device.uptime = 0.1;
                this.loadDevices();
                lucide.createIcons();
                console.log(`Device ${device.name} restarted successfully`);
            }, 5000);
            
        } catch (error) {
            console.error(`Failed to restart device: ${error.message}`);
        }
    }

    async optimizeDevice(deviceId) {
        const device = this.devices.find(d => d.id === deviceId);
        if (!device) return;
        
        try {
            console.log(`Optimizing device: ${device.name}`);
            
            // Simulate optimization improvements
            device.performance.inferenceTime *= 0.8; // 20% faster
            device.performance.cpuUsage *= 0.9; // 10% less CPU
            device.performance.memoryUsage *= 0.95; // 5% less memory
            device.performance.performance = Math.min(100, device.performance.performance * 1.1); // 10% better
            
            // Reload devices to show improvements
            this.loadDevices();
            lucide.createIcons();
            
            console.log(`Device ${device.name} optimized successfully`);
            
        } catch (error) {
            console.error(`Failed to optimize device: ${error.message}`);
        }
    }

    async addDevice() {
        // Simulate adding a new device
        const newDevice = {
            id: `device_${this.devices.length + 1}`,
            name: `New Device #${this.devices.length + 1}`,
            type: 'desktop',
            platform: 'Linux',
            icon: 'monitor',
            status: 'online',
            location: 'US-East',
            hardware: this.generateHardwareSpecs('desktop', 'Linux'),
            performance: this.generatePerformanceMetrics('online'),
            lastSeen: new Date(),
            uptime: 0,
            models: []
        };
        
        this.devices.push(newDevice);
        this.overviewStats.totalDevices++;
        this.overviewStats.onlineDevices++;
        
        this.loadDevices();
        this.updateOverviewStats();
        lucide.createIcons();
        
        console.log(`Added new device: ${newDevice.name}`);
    }

    exportChart() {
        if (this.charts.performanceOverview) {
            const link = document.createElement('a');
            link.download = 'device_performance_chart.png';
            link.href = this.charts.performanceOverview.toBase64Image();
            link.click();
            console.log('Chart exported successfully');
        }
    }

    refreshDevices() {
        console.log('Refreshing device data...');
        
        // Simulate data refresh
        this.devices.forEach(device => {
            if (Math.random() < 0.1) {
                // 10% chance to change status
                const statuses = ['online', 'offline', 'warning'];
                device.status = statuses[Math.floor(Math.random() * statuses.length)];
                device.performance = this.generatePerformanceMetrics(device.status);
                device.lastSeen = device.status === 'online' ? new Date() : device.lastSeen;
            }
        });
        
        this.loadDevices();
        this.updateOverviewStats();
        lucide.createIcons();
        
        console.log('Device data refreshed');
    }

    // Cleanup
    destroy() {
        if (this.refreshTimer) {
            clearInterval(this.refreshTimer);
        }
        
        Object.values(this.charts).forEach(chart => {
            if (chart && typeof chart.destroy === 'function') {
                chart.destroy();
            }
        });
        
        console.log('Edge Device Monitoring destroyed');
    }
}

// Global functions for button handlers
window.refreshDevices = function() {
    if (window.deviceMonitoring) {
        window.deviceMonitoring.refreshDevices();
    }
};

window.addDevice = function() {
    if (window.deviceMonitoring) {
        window.deviceMonitoring.addDevice();
    }
};

window.applyFilters = function() {
    if (window.deviceMonitoring) {
        window.deviceMonitoring.applyFilters();
    }
};

window.viewDeviceDetails = function(deviceId) {
    if (window.deviceMonitoring) {
        window.deviceMonitoring.viewDeviceDetails(deviceId);
    }
};

window.closeDeviceModal = function() {
    if (window.deviceMonitoring) {
        window.deviceMonitoring.closeDeviceModal();
    }
};

window.restartDevice = function(deviceId) {
    if (window.deviceMonitoring) {
        window.deviceMonitoring.restartDevice(deviceId);
    }
};

window.optimizeDevice = function(deviceId) {
    if (window.deviceMonitoring) {
        window.deviceMonitoring.optimizeDevice(deviceId);
    }
};

window.exportChart = function() {
    if (window.deviceMonitoring) {
        window.deviceMonitoring.exportChart();
    }
};

// Initialize monitoring when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.deviceMonitoring = new EdgeDeviceMonitoring();
});

// Handle page unload
window.addEventListener('beforeunload', () => {
    if (window.deviceMonitoring) {
        window.deviceMonitoring.destroy();
    }
});
/**
 * Mobile Edge Dashboard JavaScript
 * ===============================
 * 
 * Mobile-optimized dashboard for edge device management, federated learning
 * monitoring, and model deployment with touch-friendly interface.
 */

class MobileEdgeDashboard {
    constructor() {
        this.activeTab = 'overview';
        this.devices = [];
        this.models = [];
        this.charts = {};
        this.isDeploying = false;
        this.searchVisible = false;
        
        // Touch handling
        this.touchStartY = 0;
        this.pullDistance = 0;
        this.refreshThreshold = 60;
        
        // Simulated data
        this.stats = {
            totalDevices: 43,
            onlineDevices: 38,
            modelVariants: 18,
            inferencesToday: 15200
        };
        
        this.initializeDashboard();
    }

    initializeDashboard() {
        console.log('Initializing Mobile Edge Dashboard...');
        
        // Initialize Lucide icons
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
        
        // Generate sample data
        this.generateSampleData();
        
        // Setup navigation
        this.setupNavigation();
        
        // Setup touch interactions
        this.setupTouchInteractions();
        
        // Setup search and filters
        this.setupSearchAndFilters();
        
        // Initialize charts
        this.initializeCharts();
        
        // Load content
        this.loadContent();
        
        // Start real-time updates
        this.startRealTimeUpdates();
        
        console.log('Mobile Edge Dashboard initialized successfully');
    }

    generateSampleData() {
        // Generate devices
        const deviceTypes = [
            { type: 'desktop', icon: 'monitor', platforms: ['Linux', 'Windows', 'macOS'] },
            { type: 'mobile', icon: 'smartphone', platforms: ['Android', 'iOS'] },
            { type: 'embedded', icon: 'cpu', platforms: ['Pi', 'Jetson', 'EdgeTPU'] }
        ];

        this.devices = [];
        for (let i = 1; i <= 43; i++) {
            const deviceType = deviceTypes[Math.floor(Math.random() * deviceTypes.length)];
            const platform = deviceType.platforms[Math.floor(Math.random() * deviceType.platforms.length)];
            const status = Math.random() < 0.85 ? 'online' : (Math.random() < 0.7 ? 'offline' : 'warning');
            
            this.devices.push({
                id: `device_${i}`,
                name: `${platform} Device #${i}`,
                type: deviceType.type,
                platform: platform,
                icon: deviceType.icon,
                status: status,
                performance: Math.floor(60 + Math.random() * 40),
                inferenceTime: Math.floor(50 + Math.random() * 300),
                lastSeen: status === 'online' ? 'Now' : `${Math.floor(Math.random() * 24)}h ago`
            });
        }

        // Generate models
        const modelNames = [
            'story_arc_detector',
            'audio_analyzer',
            'scene_detector',
            'object_tracker',
            'face_emotion'
        ];

        this.models = [];
        modelNames.forEach((name, index) => {
            ['basic', 'aggressive'].forEach(opt => {
                ['pytorch', 'onnx'].forEach(format => {
                    this.models.push({
                        id: `${name}_${opt}_${format}`,
                        name: `${name}_${opt}_${format}`,
                        type: name.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()),
                        optimization: opt,
                        format: format,
                        size: (20 + Math.random() * 80).toFixed(1),
                        accuracy: (85 + Math.random() * 13).toFixed(1),
                        devices: Math.floor(3 + Math.random() * 8),
                        status: Math.random() < 0.8 ? 'deployed' : 'ready'
                    });
                });
            });
        });
    }

    setupNavigation() {
        // Top navigation tabs
        const navTabs = document.querySelectorAll('.nav-tab');
        const bottomNavItems = document.querySelectorAll('.bottom-nav-item');
        
        const handleTabChange = (tabName) => {
            // Update active states
            navTabs.forEach(tab => {
                tab.classList.toggle('active', tab.dataset.tab === tabName);
            });
            bottomNavItems.forEach(item => {
                item.classList.toggle('active', item.dataset.tab === tabName);
            });
            
            // Show/hide content
            document.querySelectorAll('.tab-panel').forEach(panel => {
                panel.classList.toggle('active', panel.id === tabName);
            });
            
            this.activeTab = tabName;
            this.loadContent();
            
            // Scroll to top when switching tabs
            document.querySelector('.mobile-content').scrollTo({ top: 0, behavior: 'smooth' });
        };
        
        navTabs.forEach(tab => {
            tab.addEventListener('click', () => handleTabChange(tab.dataset.tab));
        });
        
        bottomNavItems.forEach(item => {
            item.addEventListener('click', () => handleTabChange(item.dataset.tab));
        });
    }

    setupTouchInteractions() {
        const content = document.querySelector('.mobile-content');
        const pullRefresh = document.getElementById('pullRefresh');
        
        // Pull to refresh
        content.addEventListener('touchstart', (e) => {
            if (content.scrollTop === 0) {
                this.touchStartY = e.touches[0].clientY;
            }
        });
        
        content.addEventListener('touchmove', (e) => {
            if (content.scrollTop === 0 && this.touchStartY > 0) {
                const currentY = e.touches[0].clientY;
                this.pullDistance = Math.max(0, currentY - this.touchStartY);
                
                if (this.pullDistance > 0) {
                    e.preventDefault();
                    const scale = Math.min(this.pullDistance / this.refreshThreshold, 1);
                    pullRefresh.style.transform = `translateY(${this.pullDistance}px) scale(${scale})`;
                    
                    if (this.pullDistance > this.refreshThreshold) {
                        pullRefresh.classList.add('active');
                        pullRefresh.querySelector('span').textContent = 'Release to refresh';
                    } else {
                        pullRefresh.classList.remove('active');
                        pullRefresh.querySelector('span').textContent = 'Pull to refresh';
                    }
                }
            }
        });
        
        content.addEventListener('touchend', () => {
            if (this.pullDistance > this.refreshThreshold) {
                this.triggerRefresh();
            }
            
            pullRefresh.style.transform = '';
            pullRefresh.classList.remove('active');
            pullRefresh.querySelector('span').textContent = 'Pull to refresh';
            this.touchStartY = 0;
            this.pullDistance = 0;
        });

        // Swipe gestures for navigation
        let swipeStartX = 0;
        let swipeStartY = 0;
        
        content.addEventListener('touchstart', (e) => {
            swipeStartX = e.touches[0].clientX;
            swipeStartY = e.touches[0].clientY;
        });
        
        content.addEventListener('touchend', (e) => {
            const swipeEndX = e.changedTouches[0].clientX;
            const swipeEndY = e.changedTouches[0].clientY;
            
            const swipeDistanceX = swipeEndX - swipeStartX;
            const swipeDistanceY = swipeEndY - swipeStartY;
            
            // Only trigger swipe if horizontal movement is greater than vertical
            if (Math.abs(swipeDistanceX) > Math.abs(swipeDistanceY) && Math.abs(swipeDistanceX) > 50) {
                const tabs = ['overview', 'devices', 'models', 'performance'];
                const currentIndex = tabs.indexOf(this.activeTab);
                
                if (swipeDistanceX > 0 && currentIndex > 0) {
                    // Swipe right - previous tab
                    this.switchTab(tabs[currentIndex - 1]);
                } else if (swipeDistanceX < 0 && currentIndex < tabs.length - 1) {
                    // Swipe left - next tab
                    this.switchTab(tabs[currentIndex + 1]);
                }
            }
        });
    }

    switchTab(tabName) {
        const tab = document.querySelector(`[data-tab="${tabName}"]`);
        if (tab) {
            tab.click();
        }
    }

    setupSearchAndFilters() {
        const searchInput = document.getElementById('deviceSearch');
        const filterChips = document.querySelectorAll('.filter-chip-mobile');
        
        // Search functionality
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                this.filterDevices(e.target.value);
            });
        }
        
        // Filter chips
        filterChips.forEach(chip => {
            chip.addEventListener('click', () => {
                filterChips.forEach(c => c.classList.remove('active'));
                chip.classList.add('active');
                this.applyDeviceFilter(chip.dataset.filter);
            });
        });
    }

    initializeCharts() {
        this.initializePerformanceChart();
    }

    initializePerformanceChart() {
        const ctx = document.getElementById('performanceChartMobile');
        if (!ctx) return;

        const hours = [];
        const cpuData = [];
        const memoryData = [];
        const inferences = [];

        // Generate last 12 hours of data (simplified for mobile)
        for (let i = 11; i >= 0; i--) {
            const hour = new Date();
            hour.setHours(hour.getHours() - i);
            hours.push(hour.toLocaleTimeString('en-US', { 
                hour: '2-digit',
                hour12: false 
            }));
            
            cpuData.push(30 + Math.random() * 40);
            memoryData.push(40 + Math.random() * 35);
            inferences.push(Math.floor(50 + Math.random() * 150));
        }

        this.charts.performance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: hours,
                datasets: [{
                    label: 'CPU %',
                    data: cpuData,
                    borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                    backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                    tension: 0.4,
                    fill: true,
                    pointRadius: 2
                }, {
                    label: 'Memory %',
                    data: memoryData,
                    borderColor: 'hsl(270, 95%, 75%)',
                    backgroundColor: 'hsla(270, 95%, 75%, 0.1)',
                    tension: 0.4,
                    fill: true,
                    pointRadius: 2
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
                        display: true,
                        position: 'bottom',
                        labels: {
                            color: 'hsl(0, 0%, 80%)',
                            usePointStyle: true,
                            padding: 15,
                            font: {
                                size: 11
                            }
                        }
                    },
                    tooltip: {
                        backgroundColor: 'hsl(0, 0%, 10%)',
                        titleColor: 'hsl(0, 0%, 90%)',
                        bodyColor: 'hsl(0, 0%, 80%)',
                        borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                        borderWidth: 1,
                        cornerRadius: 8,
                        titleFont: { size: 12 },
                        bodyFont: { size: 11 }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            color: 'hsl(0, 0%, 20%)',
                            lineWidth: 0.5
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)',
                            font: { size: 10 },
                            maxTicksLimit: 6
                        }
                    },
                    y: {
                        grid: {
                            color: 'hsl(0, 0%, 20%)',
                            lineWidth: 0.5
                        },
                        ticks: {
                            color: 'hsl(0, 0%, 60%)',
                            font: { size: 10 },
                            callback: function(value) {
                                return value.toFixed(0) + '%';
                            }
                        },
                        min: 0,
                        max: 100
                    }
                }
            }
        });
    }

    loadContent() {
        switch (this.activeTab) {
            case 'overview':
                this.updateOverviewMetrics();
                break;
            case 'devices':
                this.loadDevices();
                break;
            case 'models':
                this.loadModels();
                break;
            case 'performance':
                // Chart is already loaded
                break;
        }
    }

    updateOverviewMetrics() {
        document.getElementById('totalDevicesMobile').textContent = this.stats.totalDevices;
        document.getElementById('onlineDevicesMobile').textContent = this.stats.onlineDevices;
        document.getElementById('modelVariantsMobile').textContent = this.stats.modelVariants;
        document.getElementById('inferencesTodayMobile').textContent = this.formatNumber(this.stats.inferencesToday);
    }

    loadDevices() {
        const container = document.getElementById('deviceListMobile');
        if (!container) return;

        container.innerHTML = '';

        this.devices.slice(0, 20).forEach(device => { // Limit to 20 for performance
            const deviceElement = this.createDeviceElement(device);
            container.appendChild(deviceElement);
        });

        lucide.createIcons();
    }

    createDeviceElement(device) {
        const div = document.createElement('div');
        div.className = 'device-item-mobile swipe-item';
        div.onclick = () => this.showDeviceDetails(device.id);

        const performanceClass = device.performance >= 80 ? 'good' : 
                                device.performance >= 60 ? 'warning' : 'critical';

        div.innerHTML = `
            <div class="device-icon-mobile">
                <i data-lucide="${device.icon}" style="width: 16px; height: 16px;"></i>
            </div>
            <div class="device-info-mobile">
                <div class="device-name-mobile">${device.name}</div>
                <div class="device-details-mobile">
                    <span>${device.inferenceTime}ms</span>
                    <span>${device.performance}% perf</span>
                    <span>${device.lastSeen}</span>
                </div>
            </div>
            <div class="device-status-mobile ${device.status}">
                <div class="status-dot-mobile"></div>
                ${device.status}
            </div>
            <div class="swipe-actions">
                <i data-lucide="trash-2" style="width: 20px; height: 20px; color: white;"></i>
            </div>
        `;

        return div;
    }

    loadModels() {
        const container = document.getElementById('modelListMobile');
        if (!container) return;

        container.innerHTML = '';

        this.models.slice(0, 10).forEach(model => { // Limit to 10 for performance
            const modelElement = this.createModelElement(model);
            container.appendChild(modelElement);
        });

        lucide.createIcons();
    }

    createModelElement(model) {
        const div = document.createElement('div');
        div.className = 'device-item-mobile';
        div.onclick = () => this.showModelDetails(model.id);

        const statusIcon = model.status === 'deployed' ? 'check-circle' : 'circle';
        const statusColor = model.status === 'deployed' ? 'hsl(var(--success-500))' : 'hsl(var(--neutral-400))';

        div.innerHTML = `
            <div class="device-icon-mobile" style="background: ${statusColor};">
                <i data-lucide="layers" style="width: 16px; height: 16px;"></i>
            </div>
            <div class="device-info-mobile">
                <div class="device-name-mobile">${model.type}</div>
                <div class="device-details-mobile">
                    <span>${model.size}MB</span>
                    <span>${model.accuracy}% acc</span>
                    <span>${model.devices} devices</span>
                </div>
            </div>
            <div class="device-status-mobile ${model.status}">
                <i data-lucide="${statusIcon}" style="width: 12px; height: 12px;"></i>
                ${model.status}
            </div>
        `;

        return div;
    }

    filterDevices(searchTerm) {
        const filteredDevices = this.devices.filter(device => 
            device.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
            device.platform.toLowerCase().includes(searchTerm.toLowerCase())
        );

        const container = document.getElementById('deviceListMobile');
        if (!container) return;

        container.innerHTML = '';
        filteredDevices.slice(0, 20).forEach(device => {
            const deviceElement = this.createDeviceElement(device);
            container.appendChild(deviceElement);
        });

        lucide.createIcons();
    }

    applyDeviceFilter(filter) {
        let filteredDevices = this.devices;

        if (filter !== 'all') {
            filteredDevices = this.devices.filter(device => {
                switch (filter) {
                    case 'online':
                    case 'offline':
                    case 'warning':
                        return device.status === filter;
                    case 'desktop':
                    case 'mobile':
                    case 'embedded':
                        return device.type === filter;
                    default:
                        return true;
                }
            });
        }

        const container = document.getElementById('deviceListMobile');
        if (!container) return;

        container.innerHTML = '';
        filteredDevices.slice(0, 20).forEach(device => {
            const deviceElement = this.createDeviceElement(device);
            container.appendChild(deviceElement);
        });

        lucide.createIcons();
    }

    showToast(message, type = 'info', duration = 3000) {
        const container = document.getElementById('toastContainer');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        const iconName = {
            'success': 'check-circle',
            'error': 'x-circle',
            'warning': 'alert-triangle',
            'info': 'info'
        }[type] || 'info';
        
        toast.innerHTML = `
            <i data-lucide="${iconName}" style="width: 16px; height: 16px;"></i>
            <span>${message}</span>
        `;
        
        container.appendChild(toast);
        lucide.createIcons();
        
        setTimeout(() => {
            toast.remove();
        }, duration);
    }

    formatNumber(num) {
        if (num >= 1000000) {
            return (num / 1000000).toFixed(1) + 'M';
        } else if (num >= 1000) {
            return (num / 1000).toFixed(1) + 'K';
        }
        return num.toString();
    }

    triggerRefresh() {
        this.showToast('Refreshing data...', 'info');
        
        // Simulate data refresh
        setTimeout(() => {
            this.generateSampleData();
            this.loadContent();
            this.showToast('Data refreshed successfully', 'success');
        }, 1500);
    }

    startRealTimeUpdates() {
        setInterval(() => {
            // Update metrics with small variations
            this.stats.onlineDevices += Math.floor(Math.random() * 3) - 1;
            this.stats.onlineDevices = Math.max(35, Math.min(43, this.stats.onlineDevices));
            
            this.stats.inferencesToday += Math.floor(Math.random() * 100) + 50;
            
            // Update active tab if it's overview
            if (this.activeTab === 'overview') {
                this.updateOverviewMetrics();
            }
            
            // Update chart
            if (this.charts.performance) {
                this.updateChart();
            }
        }, 10000); // Update every 10 seconds
    }

    updateChart() {
        const chart = this.charts.performance;
        if (!chart) return;

        // Add new data point
        const now = new Date();
        chart.data.labels.push(now.toLocaleTimeString('en-US', { 
            hour: '2-digit',
            hour12: false 
        }));

        chart.data.datasets[0].data.push(30 + Math.random() * 40);
        chart.data.datasets[1].data.push(40 + Math.random() * 35);

        // Remove old data points
        if (chart.data.labels.length > 12) {
            chart.data.labels.shift();
            chart.data.datasets.forEach(dataset => {
                dataset.data.shift();
            });
        }

        chart.update('none');
    }

    // Event handlers for global functions
    showDeviceDetails(deviceId) {
        const device = this.devices.find(d => d.id === deviceId);
        if (device) {
            this.showToast(`Viewing ${device.name} details`, 'info');
        }
    }

    showModelDetails(modelId) {
        const model = this.models.find(m => m.id === modelId);
        if (model) {
            this.showToast(`Viewing ${model.type} details`, 'info');
        }
    }

    // Action handlers
    deployModel() {
        if (this.isDeploying) {
            this.showToast('Deployment already in progress', 'warning');
            return;
        }

        this.isDeploying = true;
        this.showToast('Starting model deployment...', 'info');
        
        // Switch to models tab and show deployment
        this.switchTab('models');
        
        const deploymentStatus = document.getElementById('deploymentStatus');
        const noDeploymentMessage = document.getElementById('noDeploymentMessage');
        
        deploymentStatus.style.display = 'block';
        noDeploymentMessage.style.display = 'none';
        
        // Simulate deployment steps
        this.simulateDeployment();
    }

    simulateDeployment() {
        const steps = [
            { id: 'step1IconMobile', duration: 2000 },
            { id: 'step2IconMobile', duration: 3000 },
            { id: 'step3IconMobile', duration: 2500 },
            { id: 'step4IconMobile', duration: 2000 }
        ];
        
        let currentStep = 0;
        
        const processStep = () => {
            if (currentStep < steps.length) {
                const stepElement = document.getElementById(steps[currentStep].id);
                stepElement.className = 'step-icon-mobile active';
                
                setTimeout(() => {
                    stepElement.className = 'step-icon-mobile completed';
                    stepElement.innerHTML = '<i data-lucide="check" style="width: 10px; height: 10px; color: white;"></i>';
                    lucide.createIcons();
                    
                    currentStep++;
                    if (currentStep < steps.length) {
                        processStep();
                    } else {
                        this.completeDeployment();
                    }
                }, steps[currentStep].duration);
            }
        };
        
        processStep();
    }

    completeDeployment() {
        this.isDeploying = false;
        this.showToast('Model deployed successfully!', 'success');
        
        setTimeout(() => {
            const deploymentStatus = document.getElementById('deploymentStatus');
            const noDeploymentMessage = document.getElementById('noDeploymentMessage');
            
            deploymentStatus.style.display = 'none';
            noDeploymentMessage.style.display = 'block';
            
            // Reset deployment status
            document.querySelectorAll('.step-icon-mobile').forEach((step, index) => {
                step.className = 'step-icon-mobile pending';
                step.innerHTML = '';
            });
        }, 3000);
    }

    addDevice() {
        this.showToast('Adding new device...', 'info');
        
        setTimeout(() => {
            const newDevice = {
                id: `device_${this.devices.length + 1}`,
                name: `New Device #${this.devices.length + 1}`,
                type: 'desktop',
                platform: 'Linux',
                icon: 'monitor',
                status: 'online',
                performance: Math.floor(70 + Math.random() * 30),
                inferenceTime: Math.floor(100 + Math.random() * 200),
                lastSeen: 'Now'
            };
            
            this.devices.push(newDevice);
            this.stats.totalDevices++;
            this.stats.onlineDevices++;
            
            if (this.activeTab === 'devices') {
                this.loadDevices();
            } else if (this.activeTab === 'overview') {
                this.updateOverviewMetrics();
            }
            
            this.showToast('Device added successfully', 'success');
        }, 1500);
    }

    optimizeAll() {
        this.showToast('Optimizing all devices...', 'info');
        
        setTimeout(() => {
            // Improve performance of all online devices
            this.devices.forEach(device => {
                if (device.status === 'online') {
                    device.performance = Math.min(100, device.performance + 5);
                    device.inferenceTime = Math.max(50, device.inferenceTime - 20);
                }
            });
            
            this.loadContent();
            this.showToast('All devices optimized!', 'success');
        }, 3000);
    }

    exportData() {
        this.showToast('Preparing data export...', 'info');
        
        setTimeout(() => {
            const exportData = {
                timestamp: new Date().toISOString(),
                stats: this.stats,
                devices: this.devices.slice(0, 10), // Limit for demo
                models: this.models.slice(0, 5),
                export_type: 'mobile_dashboard'
            };
            
            const blob = new Blob([JSON.stringify(exportData, null, 2)], {
                type: 'application/json'
            });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `mobile_edge_data_${Date.now()}.json`;
            a.click();
            URL.revokeObjectURL(url);
            
            this.showToast('Data exported successfully', 'success');
        }, 1000);
    }

    cancelDeployment() {
        if (this.isDeploying) {
            this.isDeploying = false;
            this.showToast('Deployment cancelled', 'warning');
            
            const deploymentStatus = document.getElementById('deploymentStatus');
            const noDeploymentMessage = document.getElementById('noDeploymentMessage');
            
            deploymentStatus.style.display = 'none';
            noDeploymentMessage.style.display = 'block';
        }
    }

    toggleSearch() {
        const searchFilter = document.getElementById('searchFilter');
        this.searchVisible = !this.searchVisible;
        searchFilter.style.display = this.searchVisible ? 'block' : 'none';
        
        if (this.searchVisible && this.activeTab !== 'devices') {
            this.switchTab('devices');
        }
    }

    showNotifications() {
        this.showToast('3 new notifications', 'info');
    }

    showSettings() {
        this.showToast('Settings panel coming soon', 'info');
    }

    refreshOverview() {
        this.triggerRefresh();
    }

    refreshModels() {
        this.showToast('Refreshing model data...', 'info');
        setTimeout(() => {
            this.loadModels();
            this.showToast('Models refreshed', 'success');
        }, 1000);
    }

    // Cleanup
    destroy() {
        Object.values(this.charts).forEach(chart => {
            if (chart && typeof chart.destroy === 'function') {
                chart.destroy();
            }
        });
        
        console.log('Mobile Edge Dashboard destroyed');
    }
}

// Global functions for HTML event handlers
window.deployModel = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.deployModel();
    }
};

window.addDevice = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.addDevice();
    }
};

window.optimizeAll = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.optimizeAll();
    }
};

window.exportData = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.exportData();
    }
};

window.cancelDeployment = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.cancelDeployment();
    }
};

window.toggleSearch = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.toggleSearch();
    }
};

window.showNotifications = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.showNotifications();
    }
};

window.showSettings = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.showSettings();
    }
};

window.refreshOverview = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.refreshOverview();
    }
};

window.refreshModels = function() {
    if (window.mobileDashboard) {
        window.mobileDashboard.refreshModels();
    }
};

// Initialize dashboard when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.mobileDashboard = new MobileEdgeDashboard();
});

// Handle page visibility changes for performance
document.addEventListener('visibilitychange', () => {
    if (window.mobileDashboard) {
        if (document.hidden) {
            // Pause updates when tab is not visible
            console.log('Dashboard paused (tab hidden)');
        } else {
            // Resume updates when tab becomes visible
            console.log('Dashboard resumed (tab visible)');
            window.mobileDashboard.loadContent();
        }
    }
});

// Handle page unload
window.addEventListener('beforeunload', () => {
    if (window.mobileDashboard) {
        window.mobileDashboard.destroy();
    }
});
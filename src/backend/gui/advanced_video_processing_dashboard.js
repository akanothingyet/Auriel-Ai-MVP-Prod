/**
 * Advanced Video Processing Dashboard JavaScript
 * =============================================
 * 
 * Interactive frontend for professional video processing suite
 * Features real-time processing, timeline editing, streaming optimization
 */

class AdvancedVideoProcessingDashboard {
    constructor() {
        this.currentVideo = null;
        this.timeline = [];
        this.processingChart = null;
        this.selectedPlatform = null;
        this.selectedEffects = [];
        
        this.init();
    }
    
    init() {
        this.initializeLucideIcons();
        this.setupEventListeners();
        this.initializeCharts();
        this.loadRecentActivity();
        this.setupDragAndDrop();
        this.updateStats();
        
        console.log('Advanced Video Processing Dashboard initialized');
    }
    
    initializeLucideIcons() {
        // Initialize Lucide icons
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
    }
    
    setupEventListeners() {
        // Navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                const tab = e.currentTarget.dataset.tab;
                if (tab) {
                    this.switchTab(tab);
                }
            });
        });
        
        // Format Converter
        const converterForm = document.getElementById('converter-form');
        if (converterForm) {
            converterForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.handleVideoConversion();
            });
        }
        
        const converterFileInput = document.getElementById('converter-file-input');
        if (converterFileInput) {
            converterFileInput.addEventListener('change', (e) => {
                this.handleFileSelection(e.target.files[0], 'converter');
            });
        }
        
        // Streaming Optimizer
        const streamingFileInput = document.getElementById('streaming-file-input');
        if (streamingFileInput) {
            streamingFileInput.addEventListener('change', (e) => {
                this.handleFileSelection(e.target.files[0], 'streaming');
            });
        }
        
        // Platform presets
        document.querySelectorAll('.platform-preset').forEach(preset => {
            preset.addEventListener('click', (e) => {
                this.selectPlatformPreset(e.currentTarget);
            });
        });
        
        // Effect buttons
        document.querySelectorAll('.effect-button').forEach(button => {
            button.addEventListener('click', (e) => {
                this.toggleEffect(e.currentTarget);
            });
        });
        
        // Timeline controls
        const addClipBtn = document.getElementById('add-clip-btn');
        if (addClipBtn) {
            addClipBtn.addEventListener('click', () => {
                this.addClipToTimeline();
            });
        }
        
        const clearTimelineBtn = document.getElementById('clear-timeline-btn');
        if (clearTimelineBtn) {
            clearTimelineBtn.addEventListener('click', () => {
                this.clearTimeline();
            });
        }
        
        // Text overlay
        const addTextBtn = document.getElementById('add-text-btn');
        if (addTextBtn) {
            addTextBtn.addEventListener('click', () => {
                this.addTextOverlay();
            });
        }
        
        // Render video
        const renderVideoBtn = document.getElementById('render-video-btn');
        if (renderVideoBtn) {
            renderVideoBtn.addEventListener('click', () => {
                this.renderTimeline();
            });
        }
        
        // Streaming optimization
        const optimizeStreamingBtn = document.getElementById('optimize-streaming-btn');
        if (optimizeStreamingBtn) {
            optimizeStreamingBtn.addEventListener('click', () => {
                this.optimizeForStreaming();
            });
        }
    }
    
    setupDragAndDrop() {
        const dropZones = document.querySelectorAll('.file-drop-zone');
        
        dropZones.forEach(zone => {
            zone.addEventListener('dragover', (e) => {
                e.preventDefault();
                zone.classList.add('dragover');
            });
            
            zone.addEventListener('dragleave', () => {
                zone.classList.remove('dragover');
            });
            
            zone.addEventListener('drop', (e) => {
                e.preventDefault();
                zone.classList.remove('dragover');
                
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    const context = zone.id.includes('converter') ? 'converter' : 'streaming';
                    this.handleFileSelection(files[0], context);
                }
            });
            
            zone.addEventListener('click', () => {
                const input = zone.querySelector('input[type="file"]') || 
                              zone.parentElement.querySelector('input[type="file"]');
                if (input) {
                    input.click();
                }
            });
        });
    }
    
    initializeCharts() {
        // Processing overview chart
        const ctx = document.getElementById('processingChart');
        if (ctx) {
            this.processingChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4', 'This Week'],
                    datasets: [{
                        label: 'Videos Processed',
                        data: [180, 245, 320, 287, 356],
                        borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                        backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                        tension: 0.4,
                        fill: true
                    }, {
                        label: 'Processing Time (seconds)',
                        data: [3.2, 2.8, 2.6, 2.5, 2.4],
                        borderColor: 'hsl(244, 100%, 71%)',
                        backgroundColor: 'hsla(244, 100%, 71%, 0.1)',
                        tension: 0.4,
                        fill: true,
                        yAxisID: 'y1'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            labels: {
                                color: '#B0B0B0'
                            }
                        }
                    },
                    scales: {
                        x: {
                            ticks: {
                                color: '#808080'
                            },
                            grid: {
                                color: '#333333'
                            }
                        },
                        y: {
                            type: 'linear',
                            display: true,
                            position: 'left',
                            ticks: {
                                color: '#808080'
                            },
                            grid: {
                                color: '#333333'
                            }
                        },
                        y1: {
                            type: 'linear',
                            display: true,
                            position: 'right',
                            ticks: {
                                color: '#808080'
                            },
                            grid: {
                                drawOnChartArea: false,
                            }
                        }
                    }
                }
            });
        }
    }
    
    switchTab(tabName) {
        // Update navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.remove('active');
        });
        document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
        
        // Update tab content
        document.querySelectorAll('.tab-pane').forEach(pane => {
            pane.classList.remove('show', 'active');
        });
        
        const targetPane = document.getElementById(tabName);
        if (targetPane) {
            targetPane.classList.add('show', 'active');
        }
        
        // Update main tabs as well
        document.querySelectorAll('.nav-tabs .nav-link').forEach(link => {
            link.classList.remove('active');
        });
        
        const tabButton = document.getElementById(`${tabName}-tab`);
        if (tabButton) {
            tabButton.classList.add('active');
        }
    }
    
    handleFileSelection(file, context) {
        if (!file || !file.type.startsWith('video/')) {
            this.showAlert('Please select a valid video file', 'warning');
            return;
        }
        
        this.currentVideo = {
            file: file,
            name: file.name,
            size: file.size,
            type: file.type
        };
        
        // Create preview
        const previewElement = document.getElementById(`${context}-preview`);
        if (previewElement) {
            const video = document.createElement('video');
            video.src = URL.createObjectURL(file);
            video.controls = true;
            video.style.maxWidth = '100%';
            video.style.maxHeight = '100%';
            
            previewElement.innerHTML = '';
            previewElement.appendChild(video);
        }
        
        console.log(`File selected for ${context}:`, file.name);
        this.showAlert(`Video file "${file.name}" loaded successfully`, 'success');
    }
    
    async handleVideoConversion() {
        if (!this.currentVideo) {
            this.showAlert('Please select a video file first', 'warning');
            return;
        }
        
        // Get form values
        const format = document.getElementById('output-format').value;
        const quality = document.getElementById('quality-preset').value;
        const resolution = document.getElementById('resolution').value;
        const framerate = document.getElementById('framerate').value;
        const gpuAcceleration = document.getElementById('gpu-acceleration').checked;
        
        const options = {
            format,
            quality,
            resolution: resolution || null,
            framerate: framerate || null,
            useGpu: gpuAcceleration
        };
        
        console.log('Starting video conversion with options:', options);
        
        // Show processing status
        this.showProcessingStatus('converter-status');
        
        try {
            // Simulate API call for video conversion
            const result = await this.simulateVideoProcessing('convert', options);
            
            this.hideProcessingStatus('converter-status');
            this.showAlert('Video conversion completed successfully!', 'success');
            this.updateStats();
            
        } catch (error) {
            console.error('Video conversion failed:', error);
            this.hideProcessingStatus('converter-status');
            this.showAlert('Video conversion failed. Please try again.', 'error');
        }
    }
    
    selectPlatformPreset(presetElement) {
        // Clear previous selection
        document.querySelectorAll('.platform-preset').forEach(preset => {
            preset.classList.remove('selected');
        });
        
        // Select new preset
        presetElement.classList.add('selected');
        this.selectedPlatform = presetElement.dataset.platform;
        
        console.log('Platform preset selected:', this.selectedPlatform);
    }
    
    toggleEffect(effectButton) {
        const effect = effectButton.dataset.effect;
        
        if (effectButton.classList.contains('selected')) {
            effectButton.classList.remove('selected');
            this.selectedEffects = this.selectedEffects.filter(e => e !== effect);
        } else {
            effectButton.classList.add('selected');
            this.selectedEffects.push(effect);
        }
        
        console.log('Selected effects:', this.selectedEffects);
    }
    
    addClipToTimeline() {
        if (!this.currentVideo) {
            this.showAlert('Please select a video file first', 'warning');
            return;
        }
        
        const clip = {
            id: `clip_${Date.now()}`,
            name: this.currentVideo.name,
            duration: 10, // Default duration
            startTime: this.timeline.length * 10,
            effects: [...this.selectedEffects]
        };
        
        this.timeline.push(clip);
        this.renderTimeline();
        
        console.log('Clip added to timeline:', clip);
    }
    
    clearTimeline() {
        this.timeline = [];
        this.renderTimelineVisual();
        console.log('Timeline cleared');
    }
    
    renderTimelineVisual() {
        const mainTimeline = document.getElementById('main-timeline');
        if (!mainTimeline) return;
        
        mainTimeline.innerHTML = '';
        
        this.timeline.forEach((clip, index) => {
            const clipElement = document.createElement('div');
            clipElement.className = 'timeline-clip';
            clipElement.style.left = `${(clip.startTime / 60) * 100}%`;
            clipElement.style.width = `${(clip.duration / 60) * 100}%`;
            clipElement.innerHTML = `
                <span>${clip.name}</span>
                <small class="ms-auto">${clip.duration}s</small>
            `;
            
            mainTimeline.appendChild(clipElement);
        });
    }
    
    addTextOverlay() {
        const textInput = document.getElementById('text-overlay-input');
        const positionSelect = document.getElementById('text-position');
        
        const text = textInput.value.trim();
        const position = positionSelect.value;
        
        if (!text) {
            this.showAlert('Please enter text for the overlay', 'warning');
            return;
        }
        
        const overlay = {
            text,
            position,
            timestamp: Date.now()
        };
        
        console.log('Text overlay added:', overlay);
        textInput.value = '';
        this.showAlert('Text overlay added to timeline', 'success');
    }
    
    async renderTimeline() {
        if (this.timeline.length === 0) {
            this.showAlert('Timeline is empty. Add some clips first.', 'warning');
            return;
        }
        
        console.log('Rendering timeline with clips:', this.timeline.length);
        
        try {
            // Simulate timeline rendering
            const result = await this.simulateVideoProcessing('render', {
                clips: this.timeline.length,
                effects: this.selectedEffects.length
            });
            
            this.showAlert('Video rendered successfully!', 'success');
            this.updateStats();
            
        } catch (error) {
            console.error('Timeline rendering failed:', error);
            this.showAlert('Video rendering failed. Please try again.', 'error');
        }
    }
    
    async optimizeForStreaming() {
        if (!this.currentVideo) {
            this.showAlert('Please select a video file first', 'warning');
            return;
        }
        
        if (!this.selectedPlatform) {
            this.showAlert('Please select a platform preset', 'warning');
            return;
        }
        
        const adaptiveStreaming = document.getElementById('adaptive-streaming').checked;
        const mobileOptimization = document.getElementById('mobile-optimization').checked;
        
        const options = {
            platform: this.selectedPlatform,
            adaptiveStreaming,
            mobileOptimization
        };
        
        console.log('Starting streaming optimization:', options);
        
        try {
            // Simulate streaming optimization
            const result = await this.simulateVideoProcessing('streaming', options);
            
            this.showAlert(`Video optimized for ${this.selectedPlatform} streaming!`, 'success');
            this.updateStats();
            
        } catch (error) {
            console.error('Streaming optimization failed:', error);
            this.showAlert('Streaming optimization failed. Please try again.', 'error');
        }
    }
    
    showProcessingStatus(statusId) {
        const statusElement = document.getElementById(statusId);
        if (statusElement) {
            statusElement.classList.add('active');
            
            // Simulate progress updates
            const progressBar = statusElement.querySelector('.progress-bar');
            let progress = 0;
            
            const interval = setInterval(() => {
                progress += Math.random() * 10;
                if (progress > 100) {
                    progress = 100;
                    clearInterval(interval);
                }
                
                if (progressBar) {
                    progressBar.style.width = `${progress}%`;
                }
            }, 500);
        }
    }
    
    hideProcessingStatus(statusId) {
        const statusElement = document.getElementById(statusId);
        if (statusElement) {
            statusElement.classList.remove('active');
        }
    }
    
    async simulateVideoProcessing(operation, options) {
        // Simulate API call with realistic delay
        const delay = Math.random() * 3000 + 2000; // 2-5 seconds
        
        return new Promise((resolve, reject) => {
            setTimeout(() => {
                // Simulate 95% success rate
                if (Math.random() > 0.05) {
                    resolve({
                        success: true,
                        operation,
                        options,
                        processingTime: delay / 1000,
                        outputSize: Math.floor(Math.random() * 50) + 10 // MB
                    });
                } else {
                    reject(new Error('Processing failed'));
                }
            }, delay);
        });
    }
    
    showAlert(message, type = 'info') {
        // Create alert element
        const alert = document.createElement('div');
        alert.className = `alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show`;
        alert.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        // Add to page
        const mainContent = document.querySelector('.main-content');
        if (mainContent) {
            mainContent.insertBefore(alert, mainContent.firstChild);
        }
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alert.parentNode) {
                alert.remove();
            }
        }, 5000);
    }
    
    loadRecentActivity() {
        const activities = [
            { action: 'Video converted', file: 'marketing_video.mp4', time: '2 min ago', type: 'success' },
            { action: 'Streaming optimized', file: 'tutorial_final.mov', time: '8 min ago', type: 'info' },
            { action: 'Timeline rendered', file: 'presentation.avi', time: '15 min ago', type: 'success' },
            { action: 'Effects applied', file: 'promo_video.mp4', time: '23 min ago', type: 'info' },
            { action: 'Batch processed', file: '12 files', time: '1 hr ago', type: 'success' }
        ];
        
        const activityContainer = document.getElementById('recent-activity');
        if (activityContainer) {
            activityContainer.innerHTML = activities.map(activity => `
                <div class="d-flex align-items-center mb-3">
                    <div class="flex-shrink-0">
                        <i data-lucide="${activity.type === 'success' ? 'check-circle' : 'info'}" 
                           style="width: 1rem; height: 1rem; color: ${activity.type === 'success' ? '#22C55E' : '#8B5CF6'};"></i>
                    </div>
                    <div class="flex-grow-1 ms-3">
                        <div class="fw-medium">${activity.action}</div>
                        <div class="text-muted small">${activity.file}</div>
                    </div>
                    <div class="text-muted small">${activity.time}</div>
                </div>
            `).join('');
            
            // Re-initialize icons for new content
            if (typeof lucide !== 'undefined') {
                lucide.createIcons();
            }
        }
    }
    
    updateStats() {
        // Update stats with realistic values
        const stats = {
            totalVideos: Math.floor(Math.random() * 100) + 1200,
            avgProcessingTime: (Math.random() * 2 + 1).toFixed(1),
            compressionRatio: Math.floor(Math.random() * 20) + 60,
            successRate: (Math.random() * 2 + 98).toFixed(1)
        };
        
        const elements = {
            'total-videos': stats.totalVideos.toLocaleString(),
            'avg-processing-time': `${stats.avgProcessingTime}s`,
            'compression-ratio': `${stats.compressionRatio}%`,
            'success-rate': `${stats.successRate}%`
        };
        
        Object.entries(elements).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) {
                element.textContent = value;
            }
        });
    }
}

// Initialize dashboard when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new AdvancedVideoProcessingDashboard();
});

// Handle window resize for responsive charts
window.addEventListener('resize', () => {
    const dashboard = window.dashboard;
    if (dashboard && dashboard.processingChart) {
        dashboard.processingChart.resize();
    }
});
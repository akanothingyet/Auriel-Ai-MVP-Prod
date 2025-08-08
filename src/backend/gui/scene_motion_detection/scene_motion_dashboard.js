/**
 * Scene & Motion Detection Dashboard JavaScript
 * Advanced Computer Vision Analysis Interface for Auriel AI
 * 
 * Features:
 * - Real-time video analysis display
 * - Object detection visualization
 * - Motion tracking overlay
 * - Scene change detection
 * - Saliency mapping
 * - Interactive controls and settings
 */

const sceneMotionDashboard = {
    // Core state management
    state: {
        isAnalyzing: false,
        currentVideo: null,
        analysisData: {},
        currentFrame: 0,
        totalFrames: 0,
        analysisResults: [],
        settings: {
            objectConfidenceThreshold: 0.5,
            motionSensitivity: 0.5,
            sceneChangeSensitivity: 0.3,
            saliencyThreshold: 0.7
        }
    },

    // DOM elements cache
    elements: {},

    // Chart instances
    charts: {
        timeline: null,
        objects: null,
        motion: null
    },

    // Initialize dashboard
    init() {
        this.cacheElements();
        this.setupEventListeners();
        this.initializeCharts();
        this.updateStatus('Ready', 'ready');
        console.log('Scene & Motion Detection Dashboard initialized');
    },

    // Cache DOM elements for performance
    cacheElements() {
        this.elements = {
            // Video elements
            videoPlayer: document.getElementById('videoPlayer'),
            detectionCanvas: document.getElementById('detectionCanvas'),
            analysisOverlay: document.getElementById('analysisOverlay'),
            
            // Controls
            uploadBtn: document.getElementById('uploadBtn'),
            analyzeBtn: document.getElementById('analyzeBtn'),
            playPauseBtn: document.getElementById('playPauseBtn'),
            progressSlider: document.getElementById('progressSlider'),
            videoFileInput: document.getElementById('videoFileInput'),
            
            // Status
            statusDot: document.getElementById('statusDot'),
            statusText: document.getElementById('statusText'),
            currentTime: document.getElementById('currentTime'),
            totalTime: document.getElementById('totalTime'),
            
            // Toggles
            objectDetectionToggle: document.getElementById('objectDetectionToggle'),
            motionToggle: document.getElementById('motionToggle'),
            saliencyToggle: document.getElementById('saliencyToggle'),
            
            // Tabs
            tabBtns: document.querySelectorAll('.tab-btn'),
            tabContents: document.querySelectorAll('.tab-content'),
            
            // Metrics
            objectCount: document.getElementById('objectCount'),
            motionIntensity: document.getElementById('motionIntensity'),
            sceneChanges: document.getElementById('sceneChanges'),
            visualInterest: document.getElementById('visualInterest'),
            
            // Lists and displays
            objectList: document.getElementById('objectList'),
            motionRegions: document.getElementById('motionRegions'),
            sceneTimeline: document.getElementById('sceneTimeline'),
            salientRegions: document.getElementById('salientRegions'),
            transitionList: document.getElementById('transitionList'),
            
            // Modal
            settingsModal: document.getElementById('settingsModal'),
            settingsBtn: document.getElementById('settingsBtn'),
            closeSettingsBtn: document.getElementById('closeSettingsBtn'),
            
            // Loading
            loadingOverlay: document.getElementById('loadingOverlay'),
            loadingMessage: document.getElementById('loadingMessage'),
            analysisProgress: document.getElementById('analysisProgress'),
            progressText: document.getElementById('progressText')
        };
    },

    // Setup event listeners
    setupEventListeners() {
        // Video upload
        this.elements.uploadBtn.addEventListener('click', () => {
            this.elements.videoFileInput.click();
        });

        this.elements.videoFileInput.addEventListener('change', (e) => {
            this.handleVideoUpload(e.target.files[0]);
        });

        // Analysis control
        this.elements.analyzeBtn.addEventListener('click', () => {
            this.toggleAnalysis();
        });

        // Video playback
        this.elements.playPauseBtn.addEventListener('click', () => {
            this.togglePlayback();
        });

        this.elements.videoPlayer.addEventListener('timeupdate', () => {
            this.updateVideoProgress();
        });

        this.elements.videoPlayer.addEventListener('loadedmetadata', () => {
            this.updateTotalTime();
        });

        this.elements.progressSlider.addEventListener('input', () => {
            this.seekVideo();
        });

        // Tab navigation
        this.elements.tabBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                this.switchTab(btn.dataset.tab);
            });
        });

        // Settings modal
        this.elements.settingsBtn.addEventListener('click', () => {
            this.openSettingsModal();
        });

        this.elements.closeSettingsBtn.addEventListener('click', () => {
            this.closeSettingsModal();
        });

        // Analysis toggles
        this.elements.objectDetectionToggle.addEventListener('change', () => {
            this.toggleOverlay('objects', this.elements.objectDetectionToggle.checked);
        });

        this.elements.motionToggle.addEventListener('change', () => {
            this.toggleOverlay('motion', this.elements.motionToggle.checked);
        });

        this.elements.saliencyToggle.addEventListener('change', () => {
            this.toggleOverlay('saliency', this.elements.saliencyToggle.checked);
        });

        // Export controls
        document.getElementById('exportDataBtn').addEventListener('click', () => {
            this.exportAnalysisData();
        });

        document.getElementById('exportVideoBtn').addEventListener('click', () => {
            this.exportAnnotatedVideo();
        });

        // Settings controls
        this.setupSettingsControls();
    },

    // Setup settings controls
    setupSettingsControls() {
        const settingInputs = [
            'objectConfidenceThreshold',
            'motionSensitivity', 
            'sceneChangeSensitivity',
            'saliencyThreshold'
        ];

        settingInputs.forEach(inputId => {
            const input = document.getElementById(inputId);
            const valueSpan = document.getElementById(inputId + 'Value');
            
            if (input && valueSpan) {
                input.addEventListener('input', () => {
                    valueSpan.textContent = input.value;
                    this.state.settings[inputId] = parseFloat(input.value);
                });
            }
        });

        // Apply settings button
        document.getElementById('applySettingsBtn').addEventListener('click', () => {
            this.applySettings();
            this.closeSettingsModal();
        });

        // Reset settings button
        document.getElementById('resetSettingsBtn').addEventListener('click', () => {
            this.resetSettings();
        });
    },

    // Initialize charts
    initializeCharts() {
        // Timeline chart
        const timelineCtx = document.getElementById('timelineChart').getContext('2d');
        this.charts.timeline = new Chart(timelineCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Motion Intensity',
                        data: [],
                        borderColor: 'hsl(var(--violet-500))',
                        backgroundColor: 'hsla(var(--violet-500), 0.1)',
                        tension: 0.4,
                        fill: true
                    },
                    {
                        label: 'Visual Interest',
                        data: [],
                        borderColor: 'hsl(var(--chart-2))',
                        backgroundColor: 'hsla(var(--chart-2), 0.1)',
                        tension: 0.4,
                        fill: false
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: 'hsl(var(--neutral-50))'
                        }
                    }
                },
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: 'Time (seconds)',
                            color: 'hsl(var(--neutral-400))'
                        },
                        ticks: {
                            color: 'hsl(var(--neutral-400))'
                        }
                    },
                    y: {
                        title: {
                            display: true,
                            text: 'Intensity',
                            color: 'hsl(var(--neutral-400))'
                        },
                        ticks: {
                            color: 'hsl(var(--neutral-400))'
                        },
                        min: 0,
                        max: 1
                    }
                }
            }
        });

        // Object detection chart
        const objectCtx = document.getElementById('objectChart').getContext('2d');
        this.charts.objects = new Chart(objectCtx, {
            type: 'doughnut',
            data: {
                labels: [],
                datasets: [{
                    data: [],
                    backgroundColor: [
                        'hsl(var(--chart-1))',
                        'hsl(var(--chart-2))',
                        'hsl(var(--chart-3))',
                        'hsl(var(--chart-4))',
                        'hsl(var(--chart-5))'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: 'hsl(var(--neutral-50))'
                        }
                    }
                }
            }
        });

        // Motion analysis chart
        const motionCtx = document.getElementById('motionChart').getContext('2d');
        this.charts.motion = new Chart(motionCtx, {
            type: 'radar',
            data: {
                labels: ['Motion Intensity', 'Camera Stability', 'Object Movement', 'Scene Activity', 'Temporal Consistency'],
                datasets: [{
                    label: 'Motion Metrics',
                    data: [0, 0, 0, 0, 0],
                    borderColor: 'hsl(var(--violet-500))',
                    backgroundColor: 'hsla(var(--violet-500), 0.2)',
                    pointBackgroundColor: 'hsl(var(--violet-500))',
                    pointBorderColor: 'hsl(var(--violet-600))'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: 'hsl(var(--neutral-50))'
                        }
                    }
                },
                scales: {
                    r: {
                        beginAtZero: true,
                        max: 1,
                        ticks: {
                            color: 'hsl(var(--neutral-400))'
                        },
                        pointLabels: {
                            color: 'hsl(var(--neutral-400))'
                        }
                    }
                }
            }
        });
    },

    // Handle video upload
    handleVideoUpload(file) {
        if (!file || !file.type.startsWith('video/')) {
            this.showNotification('Please select a valid video file', 'error');
            return;
        }

        const url = URL.createObjectURL(file);
        this.elements.videoPlayer.src = url;
        this.state.currentVideo = file;
        
        this.elements.analyzeBtn.disabled = false;
        this.updateStatus('Video loaded, ready to analyze', 'ready');
        
        this.showNotification('Video loaded successfully', 'success');
    },

    // Toggle analysis
    async toggleAnalysis() {
        if (this.state.isAnalyzing) {
            this.stopAnalysis();
        } else {
            await this.startAnalysis();
        }
    },

    // Start analysis
    async startAnalysis() {
        if (!this.state.currentVideo) {
            this.showNotification('Please upload a video first', 'error');
            return;
        }

        this.state.isAnalyzing = true;
        this.updateStatus('Analyzing video...', 'analyzing');
        this.showLoadingOverlay(true);
        
        this.elements.analyzeBtn.innerHTML = '<i data-lucide="square"></i>Stop Analysis';
        
        try {
            await this.performAnalysis();
        } catch (error) {
            console.error('Analysis failed:', error);
            this.showNotification('Analysis failed: ' + error.message, 'error');
            this.stopAnalysis();
        }
    },

    // Perform analysis (simulated)
    async performAnalysis() {
        const duration = this.elements.videoPlayer.duration;
        const frameRate = 30; // Assume 30 FPS
        this.state.totalFrames = Math.floor(duration * frameRate);
        
        // Simulate analysis progress
        for (let frame = 0; frame < this.state.totalFrames; frame++) {
            if (!this.state.isAnalyzing) break;
            
            const progress = (frame / this.state.totalFrames) * 100;
            this.updateAnalysisProgress(progress);
            
            // Simulate analysis for this frame
            const frameData = await this.analyzeFrame(frame, frame / frameRate);
            this.state.analysisResults.push(frameData);
            
            // Update UI with new data
            this.updateAnalysisDisplay(frameData);
            
            // Add delay to simulate processing time
            await this.delay(50);
        }
        
        this.completeAnalysis();
    },

    // Analyze single frame (simulated)
    async analyzeFrame(frameNumber, timestamp) {
        // Simulate analysis results
        const objectCount = Math.floor(Math.random() * 10) + 1;
        const motionIntensity = Math.random();
        const visualInterest = Math.random();
        
        // Simulate detected objects
        const objects = [];
        for (let i = 0; i < objectCount; i++) {
            objects.push({
                id: i,
                class: this.getRandomObjectClass(),
                confidence: 0.5 + Math.random() * 0.5,
                bbox: {
                    x: Math.random() * 800,
                    y: Math.random() * 600,
                    width: 50 + Math.random() * 100,
                    height: 50 + Math.random() * 100
                }
            });
        }
        
        // Simulate motion data
        const motionVectors = Math.floor(Math.random() * 50);
        const cameraMotion = this.getRandomCameraMotion();
        
        // Simulate scene data
        const sceneChange = Math.random() < 0.05; // 5% chance of scene change
        
        // Simulate saliency data
        const saliencyScore = Math.random();
        const attentionPattern = this.getRandomAttentionPattern();
        
        return {
            frameNumber,
            timestamp,
            objects,
            motion: {
                intensity: motionIntensity,
                vectors: motionVectors,
                cameraMotion,
                stability: Math.random()
            },
            scene: {
                change: sceneChange,
                type: this.getRandomSceneType(),
                confidence: Math.random()
            },
            saliency: {
                score: saliencyScore,
                pattern: attentionPattern,
                regions: this.generateSaliencyRegions()
            },
            importance: {
                visual: visualInterest,
                clipWorthiness: Math.random(),
                thumbnailQuality: Math.random()
            }
        };
    },

    // Update analysis display
    updateAnalysisDisplay(frameData) {
        // Update metrics
        this.elements.objectCount.textContent = frameData.objects.length;
        this.elements.motionIntensity.textContent = frameData.motion.intensity.toFixed(2);
        this.elements.visualInterest.textContent = frameData.importance.visual.toFixed(2);
        
        // Update object list
        this.updateObjectList(frameData.objects);
        
        // Update motion display
        this.updateMotionDisplay(frameData.motion);
        
        // Update charts
        this.updateCharts(frameData);
        
        // Update saliency display
        this.updateSaliencyDisplay(frameData.saliency);
        
        // Check for scene changes
        if (frameData.scene.change) {
            this.handleSceneChange(frameData);
        }
    },

    // Update object list display
    updateObjectList(objects) {
        const listElement = this.elements.objectList;
        listElement.innerHTML = '';
        
        // Group objects by class
        const objectCounts = {};
        objects.forEach(obj => {
            objectCounts[obj.class] = (objectCounts[obj.class] || 0) + 1;
        });
        
        Object.entries(objectCounts).forEach(([className, count]) => {
            const item = document.createElement('div');
            item.className = 'object-item';
            item.innerHTML = `
                <div class="object-icon">
                    <i data-lucide="${this.getObjectIcon(className)}"></i>
                </div>
                <div class="object-info">
                    <span class="object-name">${className}</span>
                    <span class="object-count">${count}</span>
                </div>
            `;
            listElement.appendChild(item);
        });
        
        // Update charts
        this.updateObjectChart(objectCounts);
        
        // Recreate icons
        lucide.createIcons();
    },

    // Update motion display
    updateMotionDisplay(motionData) {
        document.getElementById('cameraMotion').textContent = motionData.cameraMotion;
        document.getElementById('motionVectors').textContent = motionData.vectors;
        
        // Update motion chart
        this.charts.motion.data.datasets[0].data = [
            motionData.intensity,
            motionData.stability,
            motionData.intensity * 0.8, // Object movement (simulated)
            motionData.intensity * 1.2, // Scene activity (simulated)
            motionData.stability
        ];
        this.charts.motion.update('none');
    },

    // Update charts
    updateCharts(frameData) {
        // Update timeline chart
        const timeLabel = frameData.timestamp.toFixed(1) + 's';
        
        if (this.charts.timeline.data.labels.length > 100) {
            this.charts.timeline.data.labels.shift();
            this.charts.timeline.data.datasets[0].data.shift();
            this.charts.timeline.data.datasets[1].data.shift();
        }
        
        this.charts.timeline.data.labels.push(timeLabel);
        this.charts.timeline.data.datasets[0].data.push(frameData.motion.intensity);
        this.charts.timeline.data.datasets[1].data.push(frameData.importance.visual);
        
        this.charts.timeline.update('none');
    },

    // Update object chart
    updateObjectChart(objectCounts) {
        const labels = Object.keys(objectCounts);
        const data = Object.values(objectCounts);
        
        this.charts.objects.data.labels = labels;
        this.charts.objects.data.datasets[0].data = data;
        this.charts.objects.update('none');
    },

    // Update saliency display
    updateSaliencyDisplay(saliencyData) {
        // Update attention score
        const scoreElement = document.getElementById('attentionScoreFill');
        const scoreText = document.getElementById('attentionScore');
        
        if (scoreElement && scoreText) {
            const score = saliencyData.score * 100;
            scoreElement.style.width = score + '%';
            scoreText.textContent = saliencyData.score.toFixed(2);
        }
        
        // Update attention pattern
        const patternElement = document.getElementById('attentionPattern');
        if (patternElement) {
            patternElement.textContent = saliencyData.pattern;
        }
        
        // Update salient regions list
        this.updateSaliencyRegionsList(saliencyData.regions);
    },

    // Update saliency regions list
    updateSaliencyRegionsList(regions) {
        const listElement = this.elements.salientRegions;
        listElement.innerHTML = '';
        
        regions.forEach((region, index) => {
            const item = document.createElement('div');
            item.className = 'saliency-region-item';
            item.innerHTML = `
                <div class="region-info">
                    <span class="region-type">${region.type}</span>
                    <span class="region-score">${region.score.toFixed(2)}</span>
                </div>
                <div class="region-location">
                    ${region.x}, ${region.y}
                </div>
            `;
            listElement.appendChild(item);
        });
    },

    // Handle scene change
    handleSceneChange(frameData) {
        // Update scene change counter
        const currentCount = parseInt(this.elements.sceneChanges.textContent) || 0;
        this.elements.sceneChanges.textContent = currentCount + 1;
        
        // Add to transition log
        this.addTransitionToLog(frameData);
        
        // Update scene timeline
        this.updateSceneTimeline(frameData);
    },

    // Add transition to log
    addTransitionToLog(frameData) {
        const listElement = this.elements.transitionList;
        
        const item = document.createElement('div');
        item.className = 'transition-item';
        item.innerHTML = `
            <div class="transition-time">${frameData.timestamp.toFixed(1)}s</div>
            <div class="transition-type">Scene Change</div>
            <div class="transition-confidence">${(frameData.scene.confidence * 100).toFixed(0)}%</div>
        `;
        
        listElement.insertBefore(item, listElement.firstChild);
        
        // Keep only recent transitions
        const items = listElement.children;
        if (items.length > 10) {
            listElement.removeChild(items[items.length - 1]);
        }
    },

    // Update scene timeline
    updateSceneTimeline(frameData) {
        const timelineElement = this.elements.sceneTimeline;
        
        const segment = document.createElement('div');
        segment.className = 'scene-segment';
        segment.style.backgroundColor = this.getSceneTypeColor(frameData.scene.type);
        segment.title = `${frameData.scene.type} - ${frameData.timestamp.toFixed(1)}s`;
        
        timelineElement.appendChild(segment);
    },

    // Complete analysis
    completeAnalysis() {
        this.state.isAnalyzing = false;
        this.showLoadingOverlay(false);
        this.updateStatus('Analysis complete', 'complete');
        
        this.elements.analyzeBtn.innerHTML = '<i data-lucide="play"></i>Start Analysis';
        
        this.showNotification('Video analysis completed successfully', 'success');
        
        // Enable export buttons
        document.getElementById('exportDataBtn').disabled = false;
        document.getElementById('exportVideoBtn').disabled = false;
    },

    // Stop analysis
    stopAnalysis() {
        this.state.isAnalyzing = false;
        this.showLoadingOverlay(false);
        this.updateStatus('Analysis stopped', 'ready');
        
        this.elements.analyzeBtn.innerHTML = '<i data-lucide="play"></i>Start Analysis';
        
        this.showNotification('Analysis stopped', 'warning');
    },

    // Toggle playback
    togglePlayback() {
        const video = this.elements.videoPlayer;
        
        if (video.paused) {
            video.play();
            this.elements.playPauseBtn.innerHTML = '<i data-lucide="pause"></i>';
        } else {
            video.pause();
            this.elements.playPauseBtn.innerHTML = '<i data-lucide="play"></i>';
        }
    },

    // Update video progress
    updateVideoProgress() {
        const video = this.elements.videoPlayer;
        const progress = (video.currentTime / video.duration) * 100;
        
        this.elements.progressSlider.value = progress;
        this.elements.currentTime.textContent = this.formatTime(video.currentTime);
        
        // Update current frame
        this.state.currentFrame = Math.floor(video.currentTime * 30); // Assume 30 FPS
        
        // Update display with current frame data if available
        const currentFrameData = this.state.analysisResults[this.state.currentFrame];
        if (currentFrameData) {
            this.displayCurrentFrameData(currentFrameData);
        }
    },

    // Update total time display
    updateTotalTime() {
        const video = this.elements.videoPlayer;
        this.elements.totalTime.textContent = this.formatTime(video.duration);
    },

    // Seek video
    seekVideo() {
        const video = this.elements.videoPlayer;
        const seekTime = (this.elements.progressSlider.value / 100) * video.duration;
        video.currentTime = seekTime;
    },

    // Display current frame data
    displayCurrentFrameData(frameData) {
        this.updateAnalysisDisplay(frameData);
        
        // Update overlay visualizations
        this.updateDetectionOverlay(frameData);
    },

    // Update detection overlay
    updateDetectionOverlay(frameData) {
        const canvas = this.elements.detectionCanvas;
        const video = this.elements.videoPlayer;
        
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        
        const ctx = canvas.getContext('2d');
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        
        // Draw object detection boxes if enabled
        if (this.elements.objectDetectionToggle.checked) {
            this.drawObjectDetections(ctx, frameData.objects);
        }
        
        // Draw motion vectors if enabled
        if (this.elements.motionToggle.checked) {
            this.drawMotionVectors(ctx, frameData.motion);
        }
        
        // Draw saliency overlay if enabled
        if (this.elements.saliencyToggle.checked) {
            this.drawSaliencyOverlay(ctx, frameData.saliency);
        }
    },

    // Draw object detections
    drawObjectDetections(ctx, objects) {
        ctx.strokeStyle = 'hsl(var(--violet-500))';
        ctx.lineWidth = 2;
        ctx.fillStyle = 'hsla(var(--violet-500), 0.8)';
        ctx.font = '14px Inter';
        
        objects.forEach(obj => {
            const { x, y, width, height } = obj.bbox;
            
            // Draw bounding box
            ctx.strokeRect(x, y, width, height);
            
            // Draw label background
            const label = `${obj.class} ${(obj.confidence * 100).toFixed(0)}%`;
            const textMetrics = ctx.measureText(label);
            const textHeight = 16;
            
            ctx.fillRect(x, y - textHeight, textMetrics.width + 8, textHeight);
            
            // Draw label text
            ctx.fillStyle = 'white';
            ctx.fillText(label, x + 4, y - 4);
            ctx.fillStyle = 'hsla(var(--violet-500), 0.8)';
        });
    },

    // Draw motion vectors
    drawMotionVectors(ctx, motionData) {
        ctx.strokeStyle = 'hsl(var(--chart-2))';
        ctx.lineWidth = 1;
        
        // Simulate motion vectors based on intensity
        const vectorCount = Math.floor(motionData.intensity * 20);
        
        for (let i = 0; i < vectorCount; i++) {
            const startX = Math.random() * ctx.canvas.width;
            const startY = Math.random() * ctx.canvas.height;
            const endX = startX + (Math.random() - 0.5) * 50 * motionData.intensity;
            const endY = startY + (Math.random() - 0.5) * 50 * motionData.intensity;
            
            ctx.beginPath();
            ctx.moveTo(startX, startY);
            ctx.lineTo(endX, endY);
            ctx.stroke();
            
            // Draw arrowhead
            const angle = Math.atan2(endY - startY, endX - startX);
            ctx.beginPath();
            ctx.moveTo(endX, endY);
            ctx.lineTo(endX - 10 * Math.cos(angle - 0.2), endY - 10 * Math.sin(angle - 0.2));
            ctx.moveTo(endX, endY);
            ctx.lineTo(endX - 10 * Math.cos(angle + 0.2), endY - 10 * Math.sin(angle + 0.2));
            ctx.stroke();
        }
    },

    // Draw saliency overlay
    drawSaliencyOverlay(ctx, saliencyData) {
        // Draw saliency regions
        ctx.fillStyle = 'hsla(var(--chart-3), 0.3)';
        ctx.strokeStyle = 'hsl(var(--chart-3))';
        ctx.lineWidth = 2;
        
        saliencyData.regions.forEach(region => {
            ctx.beginPath();
            ctx.arc(region.x, region.y, 30 * region.score, 0, 2 * Math.PI);
            ctx.fill();
            ctx.stroke();
        });
    },

    // Switch tabs
    switchTab(tabName) {
        // Remove active class from all tabs
        this.elements.tabBtns.forEach(btn => btn.classList.remove('active'));
        this.elements.tabContents.forEach(content => content.classList.remove('active'));
        
        // Add active class to selected tab
        const activeBtn = document.querySelector(`[data-tab="${tabName}"]`);
        const activeContent = document.getElementById(`${tabName}-tab`);
        
        if (activeBtn && activeContent) {
            activeBtn.classList.add('active');
            activeContent.classList.add('active');
        }
    },

    // Toggle overlay display
    toggleOverlay(overlayType, enabled) {
        // Update overlay visibility
        const overlayElement = this.elements.analysisOverlay;
        
        if (enabled) {
            overlayElement.classList.add(`show-${overlayType}`);
        } else {
            overlayElement.classList.remove(`show-${overlayType}`);
        }
        
        // Redraw overlay if video is playing and analysis data is available
        const currentFrameData = this.state.analysisResults[this.state.currentFrame];
        if (currentFrameData) {
            this.updateDetectionOverlay(currentFrameData);
        }
    },

    // Open settings modal
    openSettingsModal() {
        this.elements.settingsModal.style.display = 'flex';
        
        // Update settings inputs with current values
        Object.entries(this.state.settings).forEach(([key, value]) => {
            const input = document.getElementById(key);
            const valueSpan = document.getElementById(key + 'Value');
            
            if (input && valueSpan) {
                input.value = value;
                valueSpan.textContent = value;
            }
        });
    },

    // Close settings modal
    closeSettingsModal() {
        this.elements.settingsModal.style.display = 'none';
    },

    // Apply settings
    applySettings() {
        this.showNotification('Settings applied successfully', 'success');
        
        // If analysis is running, settings will be applied to new frames
        // If analysis is complete, user can re-run analysis with new settings
    },

    // Reset settings
    resetSettings() {
        this.state.settings = {
            objectConfidenceThreshold: 0.5,
            motionSensitivity: 0.5,
            sceneChangeSensitivity: 0.3,
            saliencyThreshold: 0.7
        };
        
        // Update UI
        Object.entries(this.state.settings).forEach(([key, value]) => {
            const input = document.getElementById(key);
            const valueSpan = document.getElementById(key + 'Value');
            
            if (input && valueSpan) {
                input.value = value;
                valueSpan.textContent = value;
            }
        });
        
        this.showNotification('Settings reset to defaults', 'info');
    },

    // Show/hide loading overlay
    showLoadingOverlay(show) {
        this.elements.loadingOverlay.style.display = show ? 'flex' : 'none';
        
        if (show) {
            this.elements.analysisProgress.style.width = '0%';
            this.elements.progressText.textContent = '0%';
        }
    },

    // Update analysis progress
    updateAnalysisProgress(progress) {
        this.elements.analysisProgress.style.width = progress + '%';
        this.elements.progressText.textContent = Math.round(progress) + '%';
        
        // Update loading message based on progress
        if (progress < 25) {
            this.elements.loadingMessage.textContent = 'Initializing analysis systems...';
        } else if (progress < 50) {
            this.elements.loadingMessage.textContent = 'Processing object detection...';
        } else if (progress < 75) {
            this.elements.loadingMessage.textContent = 'Analyzing motion patterns...';
        } else {
            this.elements.loadingMessage.textContent = 'Finalizing analysis results...';
        }
    },

    // Update status
    updateStatus(message, type) {
        this.elements.statusText.textContent = message;
        this.elements.statusDot.className = `status-dot ${type}`;
    },

    // Show notification
    showNotification(message, type) {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <i data-lucide="${this.getNotificationIcon(type)}"></i>
            <span>${message}</span>
        `;
        
        document.body.appendChild(notification);
        
        // Show notification
        setTimeout(() => {
            notification.classList.add('show');
        }, 100);
        
        // Remove notification
        setTimeout(() => {
            notification.classList.remove('show');
            setTimeout(() => {
                document.body.removeChild(notification);
            }, 300);
        }, 3000);
        
        // Recreate icons
        lucide.createIcons();
    },

    // Export analysis data
    exportAnalysisData() {
        if (this.state.analysisResults.length === 0) {
            this.showNotification('No analysis data to export', 'warning');
            return;
        }
        
        const exportData = {
            video: {
                name: this.state.currentVideo ? this.state.currentVideo.name : 'unknown',
                duration: this.elements.videoPlayer.duration,
                frameCount: this.state.analysisResults.length
            },
            settings: this.state.settings,
            results: this.state.analysisResults,
            export_timestamp: new Date().toISOString()
        };
        
        const blob = new Blob([JSON.stringify(exportData, null, 2)], {
            type: 'application/json'
        });
        
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `scene_motion_analysis_${Date.now()}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        this.showNotification('Analysis data exported successfully', 'success');
    },

    // Export annotated video (placeholder)
    exportAnnotatedVideo() {
        this.showNotification('Annotated video export feature coming soon', 'info');
    },

    // Helper functions
    formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    },

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    },

    getRandomObjectClass() {
        const classes = ['person', 'car', 'bicycle', 'dog', 'cat', 'bird', 'chair', 'table', 'laptop', 'phone'];
        return classes[Math.floor(Math.random() * classes.length)];
    },

    getRandomCameraMotion() {
        const motions = ['static', 'pan', 'tilt', 'zoom', 'rotation', 'shake'];
        return motions[Math.floor(Math.random() * motions.length)];
    },

    getRandomSceneType() {
        const types = ['static', 'dynamic', 'dialogue', 'action', 'montage', 'establishing'];
        return types[Math.floor(Math.random() * types.length)];
    },

    getRandomAttentionPattern() {
        const patterns = ['focused', 'distributed', 'uniform', 'peripheral', 'central'];
        return patterns[Math.floor(Math.random() * patterns.length)];
    },

    generateSaliencyRegions() {
        const count = Math.floor(Math.random() * 5) + 1;
        const regions = [];
        
        for (let i = 0; i < count; i++) {
            regions.push({
                x: Math.random() * 800,
                y: Math.random() * 600,
                score: Math.random(),
                type: this.getRandomSaliencyType()
            });
        }
        
        return regions;
    },

    getRandomSaliencyType() {
        const types = ['face', 'object', 'text', 'motion', 'contrast'];
        return types[Math.floor(Math.random() * types.length)];
    },

    getObjectIcon(className) {
        const iconMap = {
            person: 'user',
            car: 'car',
            bicycle: 'bike',
            dog: 'dog',
            cat: 'cat',
            bird: 'bird',
            chair: 'chair',
            table: 'table',
            laptop: 'laptop',
            phone: 'smartphone',
            default: 'square'
        };
        return iconMap[className] || iconMap.default;
    },

    getNotificationIcon(type) {
        const iconMap = {
            success: 'check-circle',
            error: 'x-circle',
            warning: 'alert-triangle',
            info: 'info',
            default: 'bell'
        };
        return iconMap[type] || iconMap.default;
    },

    getSceneTypeColor(sceneType) {
        const colorMap = {
            static: 'hsl(var(--chart-1))',
            dynamic: 'hsl(var(--chart-2))',
            dialogue: 'hsl(var(--chart-3))',
            action: 'hsl(var(--chart-4))',
            montage: 'hsl(var(--chart-5))',
            establishing: 'hsl(var(--chart-6))',
            default: 'hsl(var(--neutral-500))'
        };
        return colorMap[sceneType] || colorMap.default;
    }
};

// Export for use in other modules
window.sceneMotionDashboard = sceneMotionDashboard;
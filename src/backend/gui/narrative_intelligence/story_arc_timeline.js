/**
 * Story Arc Visualization Timeline JavaScript
 * Narrative Intelligence Analysis Interface
 * Part of Auriel AI MVP
 */

// Initialize Lucide icons when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    lucide.createIcons();
    initializeStoryArcTimeline();
});

// Global variables
let videoFile = null;
let analysisData = null;
let tensionChart = null;
let videoElement = null;
let isAnalyzing = false;

// Story arc types for display
const STORY_ARC_TYPES = {
    'rags_to_riches': {
        name: 'Rags to Riches',
        description: 'A steady rise from humble beginnings to success',
        icon: 'trending-up'
    },
    'tragedy': {
        name: 'Tragedy',
        description: 'A fall from grace, ending in defeat or loss',
        icon: 'trending-down'
    },
    'man_in_hole': {
        name: 'Man in a Hole',
        description: 'Fall into trouble, then climb out stronger',
        icon: 'git-commit'
    },
    'icarus': {
        name: 'Icarus',
        description: 'Rise then fall due to hubris or overreach',
        icon: 'zap-off'
    },
    'cinderella': {
        name: 'Cinderella',
        description: 'Rise, fall, then rise again to happiness',
        icon: 'sparkles'
    },
    'oedipus': {
        name: 'Oedipus',
        description: 'Fall, rise, then fall again',
        icon: 'shuffle'
    },
    'comedy': {
        name: 'Comedy',
        description: 'Confusion resolved into happiness',
        icon: 'smile'
    },
    'rebirth': {
        name: 'Rebirth',
        description: 'Transformation and renewal after crisis',
        icon: 'refresh-cw'
    },
    'quest': {
        name: 'Quest',
        description: 'Journey to achieve a goal with obstacles',
        icon: 'compass'
    },
    'voyage_return': {
        name: 'Voyage and Return',
        description: 'Journey to strange land and return changed',
        icon: 'navigation'
    }
};

// Initialize the story arc timeline interface
function initializeStoryArcTimeline() {
    videoElement = document.getElementById('videoPlayer');
    
    // Set up event listeners
    document.getElementById('uploadBtn').addEventListener('click', handleUpload);
    document.getElementById('analyzeBtn').addEventListener('click', handleAnalysis);
    document.getElementById('exportBtn').addEventListener('click', handleExport);
    
    // Tab navigation
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            switchTab(e.target.closest('.tab-btn').dataset.tab);
        });
    });
    
    // Video controls
    videoElement.addEventListener('loadedmetadata', updateVideoInfo);
    videoElement.addEventListener('timeupdate', updateTimeline);
    
    // Timeline scrubber
    setupTimelineScrubber();
    
    // Initialize Chart.js chart
    initializeTensionChart();
}

// Handle file upload
function handleUpload() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'video/*';
    
    input.onchange = (e) => {
        const file = e.target.files[0];
        if (file) {
            videoFile = file;
            loadVideo(file);
            document.getElementById('analyzeBtn').disabled = false;
            updateStatus('ready', 'Video loaded');
        }
    };
    
    input.click();
}

// Load video into player
function loadVideo(file) {
    const url = URL.createObjectURL(file);
    videoElement.src = url;
    videoElement.load();
}

// Update video information
function updateVideoInfo() {
    const duration = videoElement.duration;
    document.getElementById('totalTime').textContent = formatTime(duration);
    
    // Reset scrubber
    const scrubberHandle = document.getElementById('scrubberHandle');
    scrubberHandle.style.left = '0%';
    document.getElementById('scrubberProgress').style.width = '0%';
}

// Update timeline during playback
function updateTimeline() {
    if (!videoElement.duration) return;
    
    const progress = (videoElement.currentTime / videoElement.duration) * 100;
    document.getElementById('currentTime').textContent = formatTime(videoElement.currentTime);
    document.getElementById('scrubberProgress').style.width = progress + '%';
    document.getElementById('scrubberHandle').style.left = progress + '%';
}

// Setup timeline scrubber interaction
function setupTimelineScrubber() {
    const scrubber = document.getElementById('timelineScrubber');
    const handle = document.getElementById('scrubberHandle');
    let isDragging = false;
    
    handle.addEventListener('mousedown', (e) => {
        isDragging = true;
        e.preventDefault();
    });
    
    document.addEventListener('mousemove', (e) => {
        if (!isDragging || !videoElement.duration) return;
        
        const rect = scrubber.getBoundingClientRect();
        const x = Math.max(0, Math.min(e.clientX - rect.left, rect.width));
        const progress = x / rect.width;
        
        videoElement.currentTime = progress * videoElement.duration;
    });
    
    document.addEventListener('mouseup', () => {
        isDragging = false;
    });
    
    scrubber.addEventListener('click', (e) => {
        if (!videoElement.duration || e.target === handle) return;
        
        const rect = scrubber.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const progress = x / rect.width;
        
        videoElement.currentTime = progress * videoElement.duration;
    });
}

// Handle story arc analysis
async function handleAnalysis() {
    if (!videoFile || isAnalyzing) return;
    
    isAnalyzing = true;
    document.getElementById('analyzeBtn').disabled = true;
    updateStatus('analyzing', 'Analyzing narrative structure...');
    showLoadingOverlay(true);
    
    try {
        // Simulate API call to narrative intelligence orchestrator
        analysisData = await analyzeStoryArc(videoFile);
        
        // Update UI with results
        displayAnalysisResults(analysisData);
        
        // Enable export
        document.getElementById('exportBtn').disabled = false;
        
        updateStatus('ready', 'Analysis complete');
        showNotification('Story arc analysis completed successfully', 'success');
    } catch (error) {
        console.error('Analysis error:', error);
        updateStatus('error', 'Analysis failed');
        showNotification('Failed to analyze story arc', 'error');
    } finally {
        isAnalyzing = false;
        document.getElementById('analyzeBtn').disabled = false;
        showLoadingOverlay(false);
    }
}

// Simulate story arc analysis (replace with actual API call)
async function analyzeStoryArc(file) {
    // Simulate processing with progress updates
    for (let i = 0; i <= 100; i += 10) {
        await new Promise(resolve => setTimeout(resolve, 200));
        updateLoadingProgress(i);
    }
    
    // Return mock analysis data (replace with actual API response)
    return {
        story_arc: {
            arc_type: 'man_in_hole',
            confidence: 0.85,
            narrative_coherence: 0.78,
            engagement_prediction: 0.82,
            resolution_score: 0.75,
            tension_curve: generateMockTensionCurve(),
            key_elements: [
                { type: 'setup', timestamp: 15, description: 'Introduction of protagonist' },
                { type: 'conflict', timestamp: 45, description: 'Main conflict introduced' },
                { type: 'climax', timestamp: 120, description: 'Peak tension moment' },
                { type: 'resolution', timestamp: 180, description: 'Conflict resolved' }
            ]
        },
        character_arcs: [
            { name: 'Protagonist', development_score: 0.8, transformation: 'positive' },
            { name: 'Mentor', development_score: 0.6, transformation: 'stable' }
        ],
        plot_structure: {
            structure_quality: 0.75,
            engagement_potential: 0.8,
            optimal_clip_points: [
                { start: 40, end: 70, description: 'Hook moment' },
                { start: 110, end: 140, description: 'Climax sequence' },
                { start: 170, end: 200, description: 'Resolution' }
            ]
        },
        emotional_journey: {
            emotional_complexity: 0.7,
            audience_resonance: 0.85,
            peak_moments: [
                { timestamp: 55, emotion: 'tension', intensity: 0.8 },
                { timestamp: 125, emotion: 'excitement', intensity: 0.9 },
                { timestamp: 185, emotion: 'satisfaction', intensity: 0.75 }
            ]
        },
        suggestions: [
            'Strengthen the setup phase for better audience connection',
            'Add more character development in the middle section',
            'Consider extending the resolution for greater satisfaction'
        ],
        competitive_advantages: [
            'Multi-layered narrative analysis vs OpusClip\'s basic scene detection',
            'Character development tracking not available in OpusClip',
            'Emotional journey mapping for optimal engagement'
        ]
    };
}

// Generate mock tension curve data
function generateMockTensionCurve() {
    const points = [];
    const duration = 200; // seconds
    
    for (let i = 0; i <= duration; i += 5) {
        let tension = 0.3; // Base tension
        
        // Create tension curve pattern (man in a hole)
        if (i < 40) {
            tension = 0.3 + (i / 40) * 0.2; // Setup
        } else if (i < 80) {
            tension = 0.5 - ((i - 40) / 40) * 0.3; // Fall
        } else if (i < 140) {
            tension = 0.2 + ((i - 80) / 60) * 0.7; // Rise
        } else {
            tension = 0.9 - ((i - 140) / 60) * 0.4; // Resolution
        }
        
        points.push({
            time: i,
            tension: tension + (Math.random() * 0.1 - 0.05) // Add noise
        });
    }
    
    return points;
}

// Display analysis results
function displayAnalysisResults(data) {
    // Update overview metrics
    const arcType = STORY_ARC_TYPES[data.story_arc.arc_type];
    document.getElementById('storyType').textContent = arcType.name;
    document.getElementById('coherenceScore').textContent = Math.round(data.story_arc.narrative_coherence * 100) + '%';
    document.getElementById('engagementScore').textContent = Math.round(data.story_arc.engagement_prediction * 100) + '%';
    document.getElementById('resolutionScore').textContent = Math.round(data.story_arc.resolution_score * 100) + '%';
    
    // Update tension chart
    updateTensionChart(data.story_arc.tension_curve);
    
    // Update story elements timeline
    updateElementsTimeline(data.story_arc.key_elements);
    
    // Update arc details
    updateArcDetails(data.story_arc, arcType);
    
    // Update key moments
    updateKeyMoments(data);
    
    // Update suggestions
    updateSuggestions(data.suggestions, data.competitive_advantages);
    
    // Add story markers to timeline
    addStoryMarkers(data.story_arc.key_elements);
    
    // Draw arc visualization on canvas
    drawArcVisualization(data.story_arc.tension_curve);
}

// Initialize tension chart
function initializeTensionChart() {
    const ctx = document.getElementById('tensionChart').getContext('2d');
    
    tensionChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Narrative Tension',
                data: [],
                borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4
            }]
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
                    title: {
                        display: true,
                        text: 'Time (seconds)',
                        color: 'hsl(0, 0%, 64%)'
                    },
                    grid: {
                        color: 'hsl(0, 0%, 25%)'
                    },
                    ticks: {
                        color: 'hsl(0, 0%, 64%)'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: 'Tension Level',
                        color: 'hsl(0, 0%, 64%)'
                    },
                    grid: {
                        color: 'hsl(0, 0%, 25%)'
                    },
                    ticks: {
                        color: 'hsl(0, 0%, 64%)',
                        callback: function(value) {
                            return Math.round(value * 100) + '%';
                        }
                    },
                    min: 0,
                    max: 1
                }
            }
        }
    });
}

// Update tension chart with data
function updateTensionChart(tensionData) {
    const labels = tensionData.map(point => point.time);
    const data = tensionData.map(point => point.tension);
    
    tensionChart.data.labels = labels;
    tensionChart.data.datasets[0].data = data;
    tensionChart.update();
}

// Update story elements timeline
function updateElementsTimeline(elements) {
    const container = document.getElementById('elementsTrack');
    container.innerHTML = '';
    
    elements.forEach(element => {
        const elementDiv = document.createElement('div');
        elementDiv.className = 'element-item';
        elementDiv.innerHTML = `
            <div class="element-marker ${element.type}"></div>
            <div class="element-info">
                <div class="element-name">${capitalizeFirst(element.type)}: ${element.description}</div>
                <div class="element-time">${formatTime(element.timestamp)}</div>
            </div>
        `;
        elementDiv.addEventListener('click', () => {
            videoElement.currentTime = element.timestamp;
        });
        container.appendChild(elementDiv);
    });
}

// Update arc details tab
function updateArcDetails(storyArc, arcType) {
    document.getElementById('arcTypeName').textContent = arcType.name;
    document.getElementById('arcDescription').textContent = arcType.description;
    
    // Update arc icon
    const arcIcon = document.querySelector('.arc-icon i');
    arcIcon.setAttribute('data-lucide', arcType.icon);
    lucide.createIcons();
    
    // Update quality metrics
    document.getElementById('setupQuality').style.width = '75%';
    document.getElementById('conflictQuality').style.width = '80%';
    document.getElementById('climaxQuality').style.width = '90%';
    document.getElementById('resolutionQuality').style.width = Math.round(storyArc.resolution_score * 100) + '%';
    
    // Update phases
    const phaseList = document.getElementById('phaseList');
    phaseList.innerHTML = '';
    
    const phases = [
        { name: 'Setup', duration: '0:00 - 0:40' },
        { name: 'Rising Action', duration: '0:40 - 1:20' },
        { name: 'Climax', duration: '1:20 - 2:20' },
        { name: 'Resolution', duration: '2:20 - 3:20' }
    ];
    
    phases.forEach((phase, index) => {
        const phaseDiv = document.createElement('div');
        phaseDiv.className = 'phase-item';
        phaseDiv.innerHTML = `
            <div class="phase-number">${index + 1}</div>
            <div class="phase-info">
                <div class="phase-name">${phase.name}</div>
                <div class="phase-duration">${phase.duration}</div>
            </div>
        `;
        phaseList.appendChild(phaseDiv);
    });
}

// Update key moments tab
function updateKeyMoments(data) {
    const momentsList = document.getElementById('momentsList');
    momentsList.innerHTML = '';
    
    // Combine all key moments from different analyses
    const allMoments = [
        ...data.story_arc.key_elements.map(e => ({
            type: e.type,
            time: e.timestamp,
            description: e.description
        })),
        ...data.emotional_journey.peak_moments.map(m => ({
            type: 'emotion',
            time: m.timestamp,
            description: `Peak ${m.emotion} (${Math.round(m.intensity * 100)}%)`
        }))
    ];
    
    // Sort by timestamp
    allMoments.sort((a, b) => a.time - b.time);
    
    allMoments.forEach(moment => {
        const momentCard = document.createElement('div');
        momentCard.className = 'moment-card';
        momentCard.innerHTML = `
            <div class="moment-header">
                <span class="moment-type">${moment.type}</span>
                <span class="moment-time">${formatTime(moment.time)}</span>
            </div>
            <p class="moment-description">${moment.description}</p>
        `;
        momentCard.addEventListener('click', () => {
            videoElement.currentTime = moment.time;
        });
        momentsList.appendChild(momentCard);
    });
    
    // Update clip suggestions
    const clipsGrid = document.getElementById('clipsGrid');
    clipsGrid.innerHTML = '';
    
    data.plot_structure.optimal_clip_points.forEach((clip, index) => {
        const clipCard = document.createElement('div');
        clipCard.className = 'clip-card';
        clipCard.innerHTML = `
            <div class="clip-icon">
                <i data-lucide="film"></i>
            </div>
            <div class="clip-details">
                <div class="clip-title">Clip ${index + 1}: ${clip.description}</div>
                <div class="clip-duration">${formatTime(clip.start)} - ${formatTime(clip.end)}</div>
            </div>
        `;
        clipCard.addEventListener('click', () => {
            videoElement.currentTime = clip.start;
            videoElement.play();
        });
        clipsGrid.appendChild(clipCard);
    });
    
    lucide.createIcons();
}

// Update suggestions tab
function updateSuggestions(suggestions, advantages) {
    const suggestionsList = document.getElementById('suggestionsList');
    suggestionsList.innerHTML = '';
    
    suggestions.forEach(suggestion => {
        const suggestionDiv = document.createElement('div');
        suggestionDiv.className = 'suggestion-item';
        suggestionDiv.innerHTML = `
            <i data-lucide="lightbulb" class="suggestion-icon"></i>
            <p class="suggestion-text">${suggestion}</p>
        `;
        suggestionsList.appendChild(suggestionDiv);
    });
    
    const advantagesList = document.getElementById('advantagesList');
    advantagesList.innerHTML = '';
    
    advantages.forEach(advantage => {
        const advantageDiv = document.createElement('div');
        advantageDiv.className = 'advantage-item';
        advantageDiv.innerHTML = `
            <i data-lucide="check-circle" class="advantage-icon"></i>
            <p class="advantage-text">${advantage}</p>
        `;
        advantagesList.appendChild(advantageDiv);
    });
    
    lucide.createIcons();
}

// Add story markers to timeline
function addStoryMarkers(elements) {
    const markersContainer = document.getElementById('storyMarkers');
    markersContainer.innerHTML = '';
    
    if (!videoElement.duration) return;
    
    elements.forEach(element => {
        const marker = document.createElement('div');
        marker.className = `story-marker ${element.type}`;
        marker.style.left = (element.timestamp / videoElement.duration * 100) + '%';
        marker.title = `${capitalizeFirst(element.type)}: ${element.description}`;
        markersContainer.appendChild(marker);
    });
}

// Draw arc visualization on canvas
function drawArcVisualization(tensionData) {
    const canvas = document.getElementById('arcVisualization');
    const ctx = canvas.getContext('2d');
    
    // Set canvas size
    canvas.width = canvas.offsetWidth;
    canvas.height = canvas.offsetHeight;
    
    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Draw tension curve
    ctx.strokeStyle = 'hsl(262.1, 83.3%, 57.8%)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    
    tensionData.forEach((point, index) => {
        const x = (point.time / tensionData[tensionData.length - 1].time) * canvas.width;
        const y = canvas.height - (point.tension * canvas.height * 0.8) - 10;
        
        if (index === 0) {
            ctx.moveTo(x, y);
        } else {
            ctx.lineTo(x, y);
        }
    });
    
    ctx.stroke();
    
    // Fill area under curve
    ctx.fillStyle = 'hsla(262.1, 83.3%, 57.8%, 0.1)';
    ctx.lineTo(canvas.width, canvas.height - 10);
    ctx.lineTo(0, canvas.height - 10);
    ctx.closePath();
    ctx.fill();
}

// Handle export
function handleExport() {
    if (!analysisData) return;
    
    const exportData = {
        timestamp: new Date().toISOString(),
        video_name: videoFile.name,
        analysis: analysisData,
        auriel_ai_version: '1.0.0'
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `story-arc-analysis-${Date.now()}.json`;
    a.click();
    
    showNotification('Analysis exported successfully', 'success');
}

// Switch tabs
function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.tab === tabName) {
            btn.classList.add('active');
        }
    });
    
    // Update tab panels
    document.querySelectorAll('.tab-panel').forEach(panel => {
        panel.classList.remove('active');
    });
    document.getElementById(`${tabName}-tab`).classList.add('active');
}

// Update status indicator
function updateStatus(status, text) {
    const statusDot = document.getElementById('statusDot');
    const statusText = document.getElementById('statusText');
    
    statusDot.className = 'status-dot';
    if (status === 'analyzing') {
        statusDot.classList.add('analyzing');
    } else if (status === 'error') {
        statusDot.classList.add('error');
    }
    
    statusText.textContent = text;
}

// Show/hide loading overlay
function showLoadingOverlay(show) {
    const overlay = document.getElementById('loadingOverlay');
    overlay.classList.toggle('active', show);
    
    if (show) {
        updateLoadingProgress(0);
    }
}

// Update loading progress
function updateLoadingProgress(progress) {
    document.getElementById('loadingBar').style.width = progress + '%';
}

// Show notification
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.style.cssText = `
        position: fixed;
        top: 100px;
        right: 20px;
        padding: 16px 24px;
        background-color: ${type === 'success' ? 'hsl(142, 76%, 36%)' : 'hsl(0, 72%, 51%)'};
        color: white;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
        z-index: 1001;
        animation: slideIn 300ms ease-out;
    `;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 300ms ease-out';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Utility functions
function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

function capitalizeFirst(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
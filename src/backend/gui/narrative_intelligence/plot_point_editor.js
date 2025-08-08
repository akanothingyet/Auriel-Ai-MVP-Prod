/**
 * Plot Point Editor JavaScript
 * Advanced Narrative Structure Editor Interface
 * Part of Auriel AI MVP
 */

// Initialize Lucide icons when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    lucide.createIcons();
    initializePlotEditor();
});

// Global variables
let videoFile = null;
let plotData = null;
let selectedPoint = null;
let videoElement = null;
let isAnalyzing = false;
let timelineZoom = 1;
let snapToGrid = true;
let isDragging = false;

// Chart instance
let pacingChart = null;

// Plot point types
const PLOT_POINT_TYPES = {
    'inciting_incident': { name: 'Inciting Incident', act: 1, color: 'setup-color' },
    'plot_turn_1': { name: 'Plot Turn 1', act: 1, color: 'setup-color' },
    'pinch_point_1': { name: 'Pinch Point 1', act: 2, color: 'rising-color' },
    'midpoint': { name: 'Midpoint', act: 2, color: 'climax-color' },
    'pinch_point_2': { name: 'Pinch Point 2', act: 2, color: 'rising-color' },
    'plot_turn_2': { name: 'Plot Turn 2', act: 3, color: 'falling-color' },
    'climax': { name: 'Climax', act: 3, color: 'climax-color' },
    'resolution': { name: 'Resolution', act: 3, color: 'resolution-color' },
    'custom': { name: 'Custom', act: 0, color: 'violet-500' }
};

// Initialize the plot editor interface
function initializePlotEditor() {
    videoElement = document.getElementById('videoPlayer');
    
    // Set up event listeners
    document.getElementById('uploadBtn').addEventListener('click', handleUpload);
    document.getElementById('analyzeBtn').addEventListener('click', handleAnalysis);
    document.getElementById('saveBtn').addEventListener('click', handleSave);
    document.getElementById('exportBtn').addEventListener('click', handleExport);
    
    // Tab navigation
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            switchTab(e.target.closest('.tab-btn').dataset.tab);
        });
    });
    
    // Timeline controls
    document.getElementById('addPointBtn').addEventListener('click', () => showAddPointModal());
    document.getElementById('zoomInBtn').addEventListener('click', () => adjustZoom(1.2));
    document.getElementById('zoomOutBtn').addEventListener('click', () => adjustZoom(0.8));
    document.getElementById('snapBtn').addEventListener('click', toggleSnap);
    
    // Video controls
    videoElement.addEventListener('loadedmetadata', updateVideoInfo);
    videoElement.addEventListener('timeupdate', updatePlayhead);
    
    // Modal controls
    document.getElementById('modalClose').addEventListener('click', closeModal);
    document.getElementById('cancelBtn').addEventListener('click', closeModal);
    document.getElementById('savePointBtn').addEventListener('click', savePointFromModal);
    document.getElementById('currentTimeBtn').addEventListener('click', setCurrentTime);
    document.getElementById('pointImpact').addEventListener('input', updateImpactValue);
    
    // Quick actions
    document.getElementById('addNewPoint').addEventListener('click', () => showAddPointModal());
    document.getElementById('autoBalance').addEventListener('click', autoBalanceActs);
    document.getElementById('detectMissing').addEventListener('click', detectMissingPoints);
    document.getElementById('optimizePacing').addEventListener('click', optimizePacing);
    
    // Initialize charts
    initializePacingChart();
    
    // Initialize timeline
    initializeTimeline();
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
    // Update timeline ruler
    updateTimeRuler();
    
    // Reset plot data
    plotData = {
        duration: videoElement.duration,
        plotPoints: [],
        acts: {
            act1: { start: 0, end: videoElement.duration * 0.25, quality: 0.5 },
            act2: { start: videoElement.duration * 0.25, end: videoElement.duration * 0.75, quality: 0.5 },
            act3: { start: videoElement.duration * 0.75, end: videoElement.duration, quality: 0.5 }
        },
        metrics: {
            balance: 0,
            coherence: 0,
            engagement: 0,
            completeness: 0
        }
    };
    
    // Clear existing plot points
    clearTimeline();
}

// Initialize timeline
function initializeTimeline() {
    const workspace = document.getElementById('timelineWorkspace');
    
    // Make plot points draggable
    workspace.addEventListener('mousedown', handleTimelineMouseDown);
    workspace.addEventListener('mousemove', handleTimelineMouseMove);
    workspace.addEventListener('mouseup', handleTimelineMouseUp);
    workspace.addEventListener('mouseleave', handleTimelineMouseUp);
    
    // Double-click to add point
    workspace.addEventListener('dblclick', handleTimelineDoubleClick);
}

// Handle plot analysis
async function handleAnalysis() {
    if (!videoFile || isAnalyzing) return;
    
    isAnalyzing = true;
    document.getElementById('analyzeBtn').disabled = true;
    updateStatus('analyzing', 'Analyzing plot structure...');
    
    try {
        // Simulate API call to plot point identifier
        plotData = await analyzePlotStructure(videoFile);
        
        // Display results
        displayPlotAnalysis(plotData);
        
        // Enable editing
        document.getElementById('saveBtn').disabled = false;
        document.getElementById('exportBtn').disabled = false;
        
        updateStatus('ready', 'Analysis complete');
        showNotification('Plot structure analysis completed', 'success');
    } catch (error) {
        console.error('Analysis error:', error);
        updateStatus('error', 'Analysis failed');
        showNotification('Failed to analyze plot structure', 'error');
    } finally {
        isAnalyzing = false;
        document.getElementById('analyzeBtn').disabled = false;
    }
}

// Simulate plot structure analysis (replace with actual API call)
async function analyzePlotStructure(file) {
    // Simulate processing
    await new Promise(resolve => setTimeout(resolve, 2000));
    
    const duration = videoElement.duration;
    
    // Return mock analysis data
    return {
        duration: duration,
        plotPoints: [
            {
                id: 'pp1',
                type: 'inciting_incident',
                timestamp: duration * 0.1,
                description: 'The call to adventure begins',
                impact: 8
            },
            {
                id: 'pp2',
                type: 'plot_turn_1',
                timestamp: duration * 0.25,
                description: 'Hero accepts the challenge',
                impact: 7
            },
            {
                id: 'pp3',
                type: 'pinch_point_1',
                timestamp: duration * 0.375,
                description: 'First major obstacle',
                impact: 6
            },
            {
                id: 'pp4',
                type: 'midpoint',
                timestamp: duration * 0.5,
                description: 'Major revelation changes everything',
                impact: 10
            },
            {
                id: 'pp5',
                type: 'pinch_point_2',
                timestamp: duration * 0.625,
                description: 'Stakes are raised',
                impact: 7
            },
            {
                id: 'pp6',
                type: 'plot_turn_2',
                timestamp: duration * 0.75,
                description: 'Final push begins',
                impact: 8
            },
            {
                id: 'pp7',
                type: 'climax',
                timestamp: duration * 0.85,
                description: 'Ultimate confrontation',
                impact: 10
            },
            {
                id: 'pp8',
                type: 'resolution',
                timestamp: duration * 0.95,
                description: 'New equilibrium established',
                impact: 6
            }
        ],
        acts: {
            act1: {
                start: 0,
                end: duration * 0.25,
                quality: 0.75,
                description: 'Strong setup with clear character introduction'
            },
            act2: {
                start: duration * 0.25,
                end: duration * 0.75,
                quality: 0.8,
                description: 'Well-developed conflict with rising tension'
            },
            act3: {
                start: duration * 0.75,
                end: duration,
                quality: 0.7,
                description: 'Satisfying resolution with emotional payoff'
            }
        },
        metrics: {
            balance: 0.85,
            coherence: 0.78,
            engagement: 0.82,
            completeness: 0.9
        },
        pacing: generatePacingData(duration),
        insights: [
            'Strong three-act structure with clear transitions',
            'Midpoint reversal effectively raises stakes',
            'Consider strengthening the first pinch point',
            'Resolution could be extended for greater satisfaction'
        ],
        clipRecommendations: [
            { start: duration * 0.08, end: duration * 0.12, description: 'Hook: Inciting incident' },
            { start: duration * 0.48, end: duration * 0.52, description: 'Midpoint revelation' },
            { start: duration * 0.83, end: duration * 0.87, description: 'Climax sequence' }
        ]
    };
}

// Generate pacing data
function generatePacingData(duration) {
    const points = 50;
    const data = [];
    
    for (let i = 0; i <= points; i++) {
        const time = (i / points) * duration;
        let intensity = 0.3;
        
        // Create pacing curve
        if (time < duration * 0.1) {
            intensity = 0.3 + (time / (duration * 0.1)) * 0.2;
        } else if (time < duration * 0.25) {
            intensity = 0.5 + Math.sin((time - duration * 0.1) / (duration * 0.15) * Math.PI) * 0.2;
        } else if (time < duration * 0.5) {
            intensity = 0.6 + (time - duration * 0.25) / (duration * 0.25) * 0.2;
        } else if (time < duration * 0.75) {
            intensity = 0.8 - (time - duration * 0.5) / (duration * 0.25) * 0.1;
        } else if (time < duration * 0.85) {
            intensity = 0.7 + (time - duration * 0.75) / (duration * 0.1) * 0.3;
        } else {
            intensity = 1.0 - (time - duration * 0.85) / (duration * 0.15) * 0.5;
        }
        
        data.push({
            time: time,
            intensity: intensity + (Math.random() * 0.1 - 0.05)
        });
    }
    
    return data;
}

// Display plot analysis results
function displayPlotAnalysis(data) {
    // Update structure metrics
    updateStructureMetrics(data);
    
    // Display plot points on timeline
    displayPlotPoints(data.plotPoints);
    
    // Update plot points list
    updatePlotPointsList(data.plotPoints);
    
    // Update pacing chart
    updatePacingChart(data.pacing);
    
    // Update insights
    updatePacingInsights(data.insights);
    
    // Update rhythm visualization
    updateRhythmVisualization(data.pacing);
    
    // Update AI suggestions
    updateAISuggestions(data.insights);
    
    // Update clip recommendations
    updateClipRecommendations(data.clipRecommendations);
}

// Update structure metrics
function updateStructureMetrics(data) {
    // Update act information
    const act1Duration = formatTime(data.acts.act1.end - data.acts.act1.start);
    const act2Duration = formatTime(data.acts.act2.end - data.acts.act2.start);
    const act3Duration = formatTime(data.acts.act3.end - data.acts.act3.start);
    
    document.getElementById('act1Duration').textContent = act1Duration;
    document.getElementById('act2Duration').textContent = act2Duration;
    document.getElementById('act3Duration').textContent = act3Duration;
    
    document.getElementById('act1Quality').style.width = (data.acts.act1.quality * 100) + '%';
    document.getElementById('act2Quality').style.width = (data.acts.act2.quality * 100) + '%';
    document.getElementById('act3Quality').style.width = (data.acts.act3.quality * 100) + '%';
    
    document.getElementById('act1Desc').textContent = data.acts.act1.description || 'Setup and exposition';
    document.getElementById('act2Desc').textContent = data.acts.act2.description || 'Conflict and development';
    document.getElementById('act3Desc').textContent = data.acts.act3.description || 'Climax and resolution';
    
    // Update metrics
    document.getElementById('balanceScore').textContent = Math.round(data.metrics.balance * 100) + '%';
    document.getElementById('coherenceScore').textContent = Math.round(data.metrics.coherence * 100) + '%';
    document.getElementById('engagementScore').textContent = Math.round(data.metrics.engagement * 100) + '%';
    document.getElementById('completenessScore').textContent = Math.round(data.metrics.completeness * 100) + '%';
}

// Display plot points on timeline
function displayPlotPoints(plotPoints) {
    clearTimeline();
    
    plotPoints.forEach(point => {
        addPlotPointToTimeline(point);
    });
}

// Add plot point to timeline
function addPlotPointToTimeline(point) {
    const pointType = PLOT_POINT_TYPES[point.type] || PLOT_POINT_TYPES.custom;
    const track = getTrackForPoint(point);
    
    if (!track) return;
    
    const pointEl = document.createElement('div');
    pointEl.className = 'plot-point';
    pointEl.dataset.pointId = point.id;
    pointEl.dataset.type = getTrackType(track);
    pointEl.style.left = (point.timestamp / plotData.duration * 100) + '%';
    pointEl.title = `${pointType.name}: ${point.description}`;
    
    // Add click handler
    pointEl.addEventListener('click', (e) => {
        e.stopPropagation();
        selectPlotPoint(point);
    });
    
    track.appendChild(pointEl);
}

// Get track for plot point based on type
function getTrackForPoint(point) {
    const pointType = PLOT_POINT_TYPES[point.type];
    if (!pointType) return document.getElementById('setupTrack');
    
    switch (pointType.act) {
        case 1:
            return document.getElementById('setupTrack');
        case 2:
            if (point.type === 'midpoint') {
                return document.getElementById('climaxTrack');
            }
            return document.getElementById('risingTrack');
        case 3:
            if (point.type === 'climax') {
                return document.getElementById('climaxTrack');
            } else if (point.type === 'resolution') {
                return document.getElementById('resolutionTrack');
            }
            return document.getElementById('fallingTrack');
        default:
            return document.getElementById('risingTrack');
    }
}

// Get track type from track element
function getTrackType(trackElement) {
    const track = trackElement.closest('.track');
    return track ? track.dataset.track : 'setup';
}

// Clear timeline
function clearTimeline() {
    document.querySelectorAll('.track-content').forEach(track => {
        track.innerHTML = '';
    });
}

// Update plot points list
function updatePlotPointsList(plotPoints) {
    const list = document.getElementById('pointsList');
    list.innerHTML = '';
    
    plotPoints.forEach(point => {
        const pointType = PLOT_POINT_TYPES[point.type] || PLOT_POINT_TYPES.custom;
        
        const pointItem = document.createElement('div');
        pointItem.className = 'point-item';
        pointItem.innerHTML = `
            <div class="point-marker" style="background-color: hsl(var(--${pointType.color}))"></div>
            <div class="point-details">
                <div class="point-header">
                    <span class="point-type">${pointType.name}</span>
                    <span class="point-time">${formatTime(point.timestamp)}</span>
                </div>
                <p class="point-description">${point.description}</p>
            </div>
            <div class="point-actions">
                <button class="point-action-btn" onclick="editPlotPoint('${point.id}')" title="Edit">
                    <i data-lucide="edit-2"></i>
                </button>
                <button class="point-action-btn" onclick="deletePlotPoint('${point.id}')" title="Delete">
                    <i data-lucide="trash-2"></i>
                </button>
            </div>
        `;
        
        pointItem.addEventListener('click', () => {
            videoElement.currentTime = point.timestamp;
            selectPlotPoint(point);
        });
        
        list.appendChild(pointItem);
    });
    
    lucide.createIcons();
}

// Initialize pacing chart
function initializePacingChart() {
    const ctx = document.getElementById('pacingChart').getContext('2d');
    
    pacingChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Story Intensity',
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
                        text: 'Time',
                        color: 'hsl(0, 0%, 64%)'
                    },
                    grid: {
                        color: 'hsl(0, 0%, 25%)'
                    },
                    ticks: {
                        color: 'hsl(0, 0%, 64%)',
                        callback: function(value, index) {
                            return formatTime(this.chart.data.labels[index]);
                        }
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: 'Intensity',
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

// Update pacing chart
function updatePacingChart(pacingData) {
    const labels = pacingData.map(point => point.time);
    const data = pacingData.map(point => point.intensity);
    
    pacingChart.data.labels = labels;
    pacingChart.data.datasets[0].data = data;
    pacingChart.update();
}

// Update pacing insights
function updatePacingInsights(insights) {
    const list = document.getElementById('pacingInsights');
    list.innerHTML = '';
    
    insights.forEach(insight => {
        const item = document.createElement('div');
        item.className = 'insight-item';
        item.innerHTML = `
            <i data-lucide="info" class="insight-icon"></i>
            <span>${insight}</span>
        `;
        list.appendChild(item);
    });
    
    lucide.createIcons();
}

// Update rhythm visualization
function updateRhythmVisualization(pacingData) {
    const viz = document.getElementById('rhythmViz');
    viz.innerHTML = '';
    
    // Sample pacing data for rhythm bars
    const samples = 40;
    const step = Math.floor(pacingData.length / samples);
    
    for (let i = 0; i < samples; i++) {
        const index = i * step;
        const intensity = pacingData[index] ? pacingData[index].intensity : 0.5;
        
        const bar = document.createElement('div');
        bar.className = 'rhythm-bar';
        bar.style.height = (intensity * 100) + '%';
        bar.style.opacity = 0.6 + intensity * 0.4;
        
        viz.appendChild(bar);
    }
}

// Update AI suggestions
function updateAISuggestions(suggestions) {
    const list = document.getElementById('aiSuggestions');
    list.innerHTML = '';
    
    suggestions.forEach(suggestion => {
        const item = document.createElement('div');
        item.className = 'suggestion-item';
        item.innerHTML = `
            <i data-lucide="lightbulb" class="suggestion-icon"></i>
            <span class="suggestion-text">${suggestion}</span>
        `;
        list.appendChild(item);
    });
    
    lucide.createIcons();
}

// Update clip recommendations
function updateClipRecommendations(recommendations) {
    const grid = document.getElementById('clipRecommendations');
    grid.innerHTML = '';
    
    recommendations.forEach((clip, index) => {
        const card = document.createElement('div');
        card.className = 'clip-card';
        card.innerHTML = `
            <div class="clip-icon">
                <i data-lucide="film"></i>
            </div>
            <div class="clip-details">
                <div class="clip-title">Clip ${index + 1}: ${clip.description}</div>
                <div class="clip-duration">${formatTime(clip.start)} - ${formatTime(clip.end)}</div>
            </div>
        `;
        
        card.addEventListener('click', () => {
            videoElement.currentTime = clip.start;
            videoElement.play();
        });
        
        grid.appendChild(card);
    });
    
    lucide.createIcons();
}

// Update time ruler
function updateTimeRuler() {
    const ruler = document.getElementById('timeRuler');
    ruler.innerHTML = '';
    
    if (!videoElement.duration) return;
    
    const duration = videoElement.duration;
    const step = calculateTimeStep(duration);
    
    for (let time = 0; time <= duration; time += step) {
        const marker = document.createElement('div');
        marker.className = 'time-marker';
        marker.style.left = (time / duration * 100) + '%';
        marker.textContent = formatTime(time);
        ruler.appendChild(marker);
    }
}

// Calculate appropriate time step for ruler
function calculateTimeStep(duration) {
    if (duration < 60) return 10;
    if (duration < 300) return 30;
    if (duration < 600) return 60;
    return 120;
}

// Update playhead position
function updatePlayhead() {
    if (!videoElement.duration) return;
    
    const playhead = document.getElementById('playhead');
    const progress = (videoElement.currentTime / videoElement.duration) * 100;
    playhead.style.left = progress + '%';
}

// Timeline interaction handlers
function handleTimelineMouseDown(e) {
    const target = e.target;
    if (target.classList.contains('plot-point')) {
        isDragging = true;
        selectedPoint = plotData.plotPoints.find(p => p.id === target.dataset.pointId);
        target.classList.add('selected');
    }
}

function handleTimelineMouseMove(e) {
    if (!isDragging || !selectedPoint) return;
    
    const workspace = document.getElementById('timelineWorkspace');
    const rect = workspace.getBoundingClientRect();
    const x = e.clientX - rect.left - 120; // Subtract track label width
    const progress = Math.max(0, Math.min(1, x / (rect.width - 120)));
    
    // Apply snap to grid if enabled
    let timestamp = progress * plotData.duration;
    if (snapToGrid) {
        const snapInterval = 1; // Snap to nearest second
        timestamp = Math.round(timestamp / snapInterval) * snapInterval;
    }
    
    // Update point position
    selectedPoint.timestamp = timestamp;
    const pointEl = document.querySelector(`[data-point-id="${selectedPoint.id}"]`);
    if (pointEl) {
        pointEl.style.left = (timestamp / plotData.duration * 100) + '%';
    }
}

function handleTimelineMouseUp(e) {
    if (isDragging && selectedPoint) {
        // Update plot points list
        updatePlotPointsList(plotData.plotPoints);
        
        // Remove selection
        document.querySelectorAll('.plot-point.selected').forEach(el => {
            el.classList.remove('selected');
        });
    }
    
    isDragging = false;
    selectedPoint = null;
}

function handleTimelineDoubleClick(e) {
    if (e.target.classList.contains('track-content')) {
        const rect = e.target.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const progress = x / rect.width;
        const timestamp = progress * plotData.duration;
        
        // Show add point modal with timestamp
        showAddPointModal(timestamp);
    }
}

// Select plot point
function selectPlotPoint(point) {
    selectedPoint = point;
    
    // Update selection in timeline
    document.querySelectorAll('.plot-point').forEach(el => {
        el.classList.toggle('selected', el.dataset.pointId === point.id);
    });
    
    // Jump to point in video
    videoElement.currentTime = point.timestamp;
}

// Edit plot point
window.editPlotPoint = function(pointId) {
    const point = plotData.plotPoints.find(p => p.id === pointId);
    if (point) {
        showEditPointModal(point);
    }
};

// Delete plot point
window.deletePlotPoint = function(pointId) {
    if (confirm('Delete this plot point?')) {
        plotData.plotPoints = plotData.plotPoints.filter(p => p.id !== pointId);
        displayPlotPoints(plotData.plotPoints);
        updatePlotPointsList(plotData.plotPoints);
        showNotification('Plot point deleted', 'success');
    }
};

// Show add point modal
function showAddPointModal(timestamp = null) {
    const modal = document.getElementById('plotPointModal');
    modal.classList.add('active');
    
    // Reset form
    document.getElementById('pointType').value = 'custom';
    document.getElementById('pointDescription').value = '';
    document.getElementById('pointTimestamp').value = timestamp ? formatTime(timestamp) : formatTime(videoElement.currentTime);
    document.getElementById('pointImpact').value = 5;
    document.getElementById('impactValue').textContent = '5';
    
    // Set mode
    modal.dataset.mode = 'add';
    modal.dataset.pointId = '';
}

// Show edit point modal
function showEditPointModal(point) {
    const modal = document.getElementById('plotPointModal');
    modal.classList.add('active');
    
    // Fill form with point data
    document.getElementById('pointType').value = point.type;
    document.getElementById('pointDescription').value = point.description;
    document.getElementById('pointTimestamp').value = formatTime(point.timestamp);
    document.getElementById('pointImpact').value = point.impact || 5;
    document.getElementById('impactValue').textContent = point.impact || 5;
    
    // Set mode
    modal.dataset.mode = 'edit';
    modal.dataset.pointId = point.id;
}

// Close modal
function closeModal() {
    const modal = document.getElementById('plotPointModal');
    modal.classList.remove('active');
}

// Save point from modal
function savePointFromModal() {
    const modal = document.getElementById('plotPointModal');
    const mode = modal.dataset.mode;
    
    const type = document.getElementById('pointType').value;
    const description = document.getElementById('pointDescription').value;
    const timestampStr = document.getElementById('pointTimestamp').value;
    const impact = parseInt(document.getElementById('pointImpact').value);
    
    // Parse timestamp
    const timestamp = parseTimestamp(timestampStr);
    if (timestamp === null || timestamp > plotData.duration) {
        showNotification('Invalid timestamp', 'error');
        return;
    }
    
    if (mode === 'add') {
        // Add new point
        const newPoint = {
            id: 'pp' + Date.now(),
            type: type,
            timestamp: timestamp,
            description: description,
            impact: impact
        };
        
        plotData.plotPoints.push(newPoint);
        plotData.plotPoints.sort((a, b) => a.timestamp - b.timestamp);
    } else {
        // Edit existing point
        const point = plotData.plotPoints.find(p => p.id === modal.dataset.pointId);
        if (point) {
            point.type = type;
            point.timestamp = timestamp;
            point.description = description;
            point.impact = impact;
        }
    }
    
    // Update displays
    displayPlotPoints(plotData.plotPoints);
    updatePlotPointsList(plotData.plotPoints);
    
    closeModal();
    showNotification(`Plot point ${mode === 'add' ? 'added' : 'updated'}`, 'success');
}

// Set current time in modal
function setCurrentTime() {
    document.getElementById('pointTimestamp').value = formatTime(videoElement.currentTime);
}

// Update impact value display
function updateImpactValue() {
    const value = document.getElementById('pointImpact').value;
    document.getElementById('impactValue').textContent = value;
}

// Parse timestamp string (MM:SS or M:SS)
function parseTimestamp(str) {
    const parts = str.split(':');
    if (parts.length !== 2) return null;
    
    const minutes = parseInt(parts[0]);
    const seconds = parseInt(parts[1]);
    
    if (isNaN(minutes) || isNaN(seconds)) return null;
    
    return minutes * 60 + seconds;
}

// Timeline zoom controls
function adjustZoom(factor) {
    timelineZoom *= factor;
    timelineZoom = Math.max(0.5, Math.min(3, timelineZoom));
    
    // Update timeline scale
    const workspace = document.getElementById('timelineWorkspace');
    workspace.style.transform = `scaleX(${timelineZoom})`;
    workspace.style.transformOrigin = 'left center';
}

// Toggle snap to grid
function toggleSnap() {
    snapToGrid = !snapToGrid;
    const snapBtn = document.getElementById('snapBtn');
    snapBtn.classList.toggle('active', snapToGrid);
}

// Quick actions
async function autoBalanceActs() {
    showNotification('Auto-balancing acts...', 'info');
    
    // Ideal act proportions
    const idealProportions = {
        act1: 0.25,
        act2: 0.5,
        act3: 0.25
    };
    
    // Reposition plot points to match ideal proportions
    const duration = plotData.duration;
    plotData.acts.act1.end = duration * idealProportions.act1;
    plotData.acts.act2.start = plotData.acts.act1.end;
    plotData.acts.act2.end = plotData.acts.act2.start + duration * idealProportions.act2;
    plotData.acts.act3.start = plotData.acts.act2.end;
    
    // Update display
    updateStructureMetrics(plotData);
    showNotification('Acts rebalanced to ideal proportions', 'success');
}

async function detectMissingPoints() {
    showNotification('Detecting missing plot points...', 'info');
    
    // Check for essential plot points
    const essentialTypes = ['inciting_incident', 'midpoint', 'climax', 'resolution'];
    const existingTypes = plotData.plotPoints.map(p => p.type);
    const missingTypes = essentialTypes.filter(type => !existingTypes.includes(type));
    
    if (missingTypes.length === 0) {
        showNotification('All essential plot points are present', 'success');
    } else {
        const suggestions = missingTypes.map(type => {
            const pointType = PLOT_POINT_TYPES[type];
            return `Missing: ${pointType.name}`;
        });
        
        updateAISuggestions([
            ...suggestions,
            'Consider adding these essential plot points for a complete narrative structure'
        ]);
        
        showNotification(`${missingTypes.length} essential plot points missing`, 'warning');
    }
}

async function optimizePacing() {
    showNotification('Optimizing story pacing...', 'info');
    
    // Analyze current pacing
    await new Promise(resolve => setTimeout(resolve, 1000));
    
    // Generate optimization suggestions
    const suggestions = [
        'Increase tension buildup before midpoint',
        'Add breathing room after climax',
        'Strengthen opening hook within first 10%',
        'Consider shorter resolution for better pacing'
    ];
    
    updateAISuggestions(suggestions);
    showNotification('Pacing optimization complete', 'success');
}

// Save edits
function handleSave() {
    // In a real app, this would save to backend
    showNotification('Plot structure saved successfully', 'success');
    
    // Update save button state
    document.getElementById('saveBtn').textContent = 'Saved';
    setTimeout(() => {
        document.getElementById('saveBtn').innerHTML = '<i data-lucide="save"></i> Save Edits';
        lucide.createIcons();
    }, 2000);
}

// Export plot data
function handleExport() {
    if (!plotData) return;
    
    const exportData = {
        timestamp: new Date().toISOString(),
        video_name: videoFile.name,
        plot_structure: plotData,
        auriel_ai_version: '1.0.0'
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `plot-structure-${Date.now()}.json`;
    a.click();
    
    showNotification('Plot structure exported successfully', 'success');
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

// Show notification
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.style.cssText = `
        position: fixed;
        top: 100px;
        right: 20px;
        padding: 16px 24px;
        background-color: ${
            type === 'success' ? 'hsl(142, 76%, 36%)' : 
            type === 'error' ? 'hsl(0, 72%, 51%)' :
            type === 'warning' ? 'hsl(38, 92%, 50%)' :
            'hsl(262.1, 83.3%, 57.8%)'
        };
        color: white;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
        z-index: 1001;
        animation: slideIn 300ms ease-out;
    `;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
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
    
    .time-marker {
        position: absolute;
        top: 0;
        font-size: 10px;
        color: hsl(0, 0%, 64%);
        transform: translateX(-50%);
        padding-top: 8px;
    }
    
    .time-marker::before {
        content: '';
        position: absolute;
        top: 0;
        left: 50%;
        transform: translateX(-50%);
        width: 1px;
        height: 6px;
        background-color: hsl(0, 0%, 45%);
    }
`;
document.head.appendChild(style);
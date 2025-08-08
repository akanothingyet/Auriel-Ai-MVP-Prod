/**
 * Mobile Narrative Analyzer JavaScript
 * Touch-Optimized Mobile Interface
 * Part of Auriel AI MVP
 */

// Initialize Lucide icons when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    lucide.createIcons();
    initializeMobileAnalyzer();
});

// Global variables
let videoFile = null;
let analysisData = null;
let videoElement = null;
let isAnalyzing = false;
let currentCard = 0;

// Chart instances
let arcChart = null;
let characterChart = null;
let emotionChart = null;

// Touch gesture handling
let hammertime = null;

// Initialize the mobile analyzer
function initializeMobileAnalyzer() {
    videoElement = document.getElementById('videoPlayer');
    
    // Set up event listeners
    setupEventListeners();
    
    // Initialize touch gestures
    initializeTouchGestures();
    
    // Initialize charts
    initializeCharts();
    
    // Check for PWA installation
    checkPWAStatus();
    
    // Request notification permission
    requestNotificationPermission();
}

// Set up event listeners
function setupEventListeners() {
    // Header actions
    document.getElementById('menuBtn').addEventListener('click', toggleDrawer);
    document.getElementById('uploadBtn').addEventListener('click', showUploadModal);
    
    // Navigation drawer
    document.querySelectorAll('.menu-item').forEach(item => {
        item.addEventListener('click', handleNavigation);
    });
    
    // Video controls
    document.getElementById('rewindBtn').addEventListener('click', () => rewind(10));
    document.getElementById('analyzeBtn').addEventListener('click', handleAnalysis);
    document.getElementById('forwardBtn').addEventListener('click', () => forward(10));
    
    // Tab pills
    document.querySelectorAll('.pill').forEach(pill => {
        pill.addEventListener('click', (e) => {
            const card = e.target.dataset.card;
            switchCard(card);
        });
    });
    
    // Quick actions
    document.getElementById('quickStory').addEventListener('click', () => showBottomSheet('story'));
    document.getElementById('quickCharacter').addEventListener('click', () => showBottomSheet('characters'));
    document.getElementById('quickEmotions').addEventListener('click', () => showBottomSheet('emotions'));
    document.getElementById('quickExport').addEventListener('click', handleExport);
    
    // Upload modal
    document.getElementById('modalClose').addEventListener('click', closeUploadModal);
    document.getElementById('uploadArea').addEventListener('click', selectFile);
    document.getElementById('cameraBtn').addEventListener('click', captureVideo);
    document.getElementById('galleryBtn').addEventListener('click', selectFromGallery);
    
    // Share actions
    document.getElementById('shareStory').addEventListener('click', () => shareAnalysis('story'));
    document.getElementById('shareCharacters').addEventListener('click', () => shareAnalysis('characters'));
    document.getElementById('shareEmotions').addEventListener('click', () => shareAnalysis('emotions'));
    document.getElementById('shareClips').addEventListener('click', () => shareAnalysis('clips'));
    
    // Generate clips
    document.getElementById('generateClips').addEventListener('click', generateAllClips);
    
    // Video events
    videoElement.addEventListener('loadedmetadata', onVideoLoaded);
    
    // Handle file drop
    setupFileDrop();
}

// Initialize touch gestures
function initializeTouchGestures() {
    const cardContainer = document.getElementById('cardContainer');
    hammertime = new Hammer(cardContainer);
    
    // Enable horizontal swiping
    hammertime.get('swipe').set({ direction: Hammer.DIRECTION_HORIZONTAL });
    
    // Handle swipe left
    hammertime.on('swipeleft', () => {
        if (currentCard < 3) {
            switchCard(currentCard + 1);
        }
    });
    
    // Handle swipe right
    hammertime.on('swiperight', () => {
        if (currentCard > 0) {
            switchCard(currentCard - 1);
        }
    });
    
    // Pull to refresh on main content
    setupPullToRefresh();
}

// Setup pull to refresh
function setupPullToRefresh() {
    let startY = 0;
    let currentY = 0;
    let pulling = false;
    
    const mainContent = document.getElementById('mainContent');
    
    mainContent.addEventListener('touchstart', (e) => {
        if (window.scrollY === 0) {
            startY = e.touches[0].clientY;
            pulling = true;
        }
    });
    
    mainContent.addEventListener('touchmove', (e) => {
        if (!pulling) return;
        
        currentY = e.touches[0].clientY;
        const diff = currentY - startY;
        
        if (diff > 0 && diff < 100) {
            e.preventDefault();
            mainContent.style.transform = `translateY(${diff}px)`;
        }
    });
    
    mainContent.addEventListener('touchend', () => {
        if (!pulling) return;
        
        const diff = currentY - startY;
        if (diff > 80) {
            refreshContent();
        }
        
        mainContent.style.transform = '';
        pulling = false;
    });
}

// Toggle navigation drawer
function toggleDrawer() {
    const drawer = document.getElementById('navDrawer');
    drawer.classList.toggle('open');
    
    // Add overlay
    if (drawer.classList.contains('open')) {
        const overlay = document.createElement('div');
        overlay.className = 'drawer-overlay';
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-color: rgba(0, 0, 0, 0.5);
            z-index: 190;
        `;
        overlay.addEventListener('click', toggleDrawer);
        document.body.appendChild(overlay);
    } else {
        const overlay = document.querySelector('.drawer-overlay');
        if (overlay) overlay.remove();
    }
}

// Handle navigation
function handleNavigation(e) {
    e.preventDefault();
    const view = e.currentTarget.dataset.view;
    
    // Update active state
    document.querySelectorAll('.menu-item').forEach(item => {
        item.classList.remove('active');
    });
    e.currentTarget.classList.add('active');
    
    // Close drawer
    toggleDrawer();
    
    // Navigate to view
    console.log('Navigating to:', view);
}

// Show upload modal
function showUploadModal() {
    document.getElementById('uploadModal').classList.add('active');
}

// Close upload modal
function closeUploadModal() {
    document.getElementById('uploadModal').classList.remove('active');
}

// Select file
function selectFile() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'video/*';
    
    input.onchange = (e) => {
        const file = e.target.files[0];
        if (file) {
            handleFileSelect(file);
        }
    };
    
    input.click();
}

// Capture video
function captureVideo() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'video/*';
    input.capture = 'environment';
    
    input.onchange = (e) => {
        const file = e.target.files[0];
        if (file) {
            handleFileSelect(file);
        }
    };
    
    input.click();
}

// Select from gallery
function selectFromGallery() {
    selectFile();
}

// Handle file selection
function handleFileSelect(file) {
    videoFile = file;
    loadVideo(file);
    closeUploadModal();
    document.getElementById('analyzeBtn').disabled = false;
    
    // Show quick analysis badges
    document.getElementById('quickAnalysis').style.display = 'flex';
}

// Setup file drop
function setupFileDrop() {
    const uploadArea = document.getElementById('uploadArea');
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = 'hsl(262.1, 83.3%, 57.8%)';
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.style.borderColor = '';
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.style.borderColor = '';
        
        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('video/')) {
            handleFileSelect(file);
        }
    });
}

// Load video
function loadVideo(file) {
    const url = URL.createObjectURL(file);
    videoElement.src = url;
    videoElement.load();
}

// On video loaded
function onVideoLoaded() {
    // Update quick analysis with placeholder
    document.getElementById('storyArcType').textContent = 'Ready';
    document.getElementById('characterCount').textContent = 'Ready';
    document.getElementById('engagementScore').textContent = 'Ready';
}

// Video control functions
function rewind(seconds) {
    videoElement.currentTime = Math.max(0, videoElement.currentTime - seconds);
}

function forward(seconds) {
    videoElement.currentTime = Math.min(videoElement.duration, videoElement.currentTime + seconds);
}

// Handle analysis
async function handleAnalysis() {
    if (!videoFile || isAnalyzing) return;
    
    isAnalyzing = true;
    document.getElementById('analyzeBtn').disabled = true;
    showLoadingOverlay(true);
    
    try {
        // Simulate API call
        analysisData = await analyzeNarrative(videoFile);
        
        // Display results
        displayAnalysisResults(analysisData);
        
        // Show results section
        document.getElementById('analysisResults').classList.add('show');
        
        // Update quick analysis
        updateQuickAnalysis(analysisData);
        
        showNotification('Analysis complete! 🎉', 'success');
    } catch (error) {
        console.error('Analysis error:', error);
        showNotification('Analysis failed. Please try again.', 'error');
    } finally {
        isAnalyzing = false;
        document.getElementById('analyzeBtn').disabled = false;
        showLoadingOverlay(false);
    }
}

// Simulate narrative analysis
async function analyzeNarrative(file) {
    // Update loading status
    const stages = [
        { progress: 20, status: 'Detecting story arc...' },
        { progress: 40, status: 'Analyzing characters...' },
        { progress: 60, status: 'Mapping emotions...' },
        { progress: 80, status: 'Finding key moments...' },
        { progress: 100, status: 'Generating insights...' }
    ];
    
    for (const stage of stages) {
        await new Promise(resolve => setTimeout(resolve, 600));
        updateLoadingProgress(stage.progress, stage.status);
    }
    
    // Return mock data
    return {
        storyArc: {
            type: 'man_in_hole',
            name: 'Man in a Hole',
            coherence: 0.82,
            tensionCurve: generateTensionCurve(),
            keyMoments: [
                { time: 15, label: 'Setup' },
                { time: 45, label: 'Conflict' },
                { time: 90, label: 'Turning Point' },
                { time: 120, label: 'Climax' },
                { time: 150, label: 'Resolution' }
            ]
        },
        characters: [
            { name: 'Alex', type: 'protagonist', development: 0.85, screenTime: 65 },
            { name: 'Dr. Morgan', type: 'mentor', development: 0.6, screenTime: 25 },
            { name: 'Riley', type: 'sidekick', development: 0.7, screenTime: 35 }
        ],
        emotions: {
            timeline: generateEmotionTimeline(),
            peaks: [
                { emotion: 'joy', time: 30, intensity: 0.8 },
                { emotion: 'tension', time: 75, intensity: 0.9 },
                { emotion: 'sadness', time: 100, intensity: 0.7 },
                { emotion: 'triumph', time: 140, intensity: 0.95 }
            ]
        },
        clips: [
            { title: 'Opening Hook', start: 10, end: 25, type: 'hook' },
            { title: 'Character Introduction', start: 30, end: 50, type: 'character' },
            { title: 'Conflict Peak', start: 85, end: 95, type: 'tension' },
            { title: 'Emotional Climax', start: 115, end: 125, type: 'climax' },
            { title: 'Resolution', start: 145, end: 160, type: 'resolution' }
        ],
        engagement: {
            score: 0.78,
            viral_potential: 0.72
        }
    };
}

// Generate tension curve data
function generateTensionCurve() {
    const points = [];
    for (let i = 0; i <= 20; i++) {
        const x = i * 5;
        let y = 0.3;
        
        if (x < 20) {
            y = 0.3 + (x / 20) * 0.2;
        } else if (x < 40) {
            y = 0.5 - ((x - 20) / 20) * 0.2;
        } else if (x < 70) {
            y = 0.3 + ((x - 40) / 30) * 0.5;
        } else if (x < 90) {
            y = 0.8 + Math.sin((x - 70) / 20 * Math.PI) * 0.1;
        } else {
            y = 0.9 - ((x - 90) / 10) * 0.4;
        }
        
        points.push({ x, y: y + (Math.random() * 0.1 - 0.05) });
    }
    return points;
}

// Generate emotion timeline
function generateEmotionTimeline() {
    const emotions = ['joy', 'sadness', 'fear', 'anger', 'surprise'];
    const timeline = [];
    
    for (let i = 0; i <= 20; i++) {
        const time = i * 5;
        const emotionData = {};
        
        emotions.forEach(emotion => {
            emotionData[emotion] = Math.random() * 0.8 + 0.1;
        });
        
        timeline.push({ time, ...emotionData });
    }
    
    return timeline;
}

// Display analysis results
function displayAnalysisResults(data) {
    // Update story arc card
    updateStoryArcCard(data.storyArc);
    
    // Update characters card
    updateCharactersCard(data.characters);
    
    // Update emotions card
    updateEmotionsCard(data.emotions);
    
    // Update clips card
    updateClipsCard(data.clips);
}

// Update quick analysis
function updateQuickAnalysis(data) {
    document.getElementById('storyArcType').textContent = data.storyArc.name;
    document.getElementById('characterCount').textContent = `${data.characters.length} chars`;
    document.getElementById('engagementScore').textContent = `${Math.round(data.engagement.score * 100)}%`;
}

// Update story arc card
function updateStoryArcCard(storyArc) {
    // Update arc type
    document.getElementById('arcTypeDetail').textContent = storyArc.name;
    
    // Update coherence bar
    document.getElementById('coherenceBar').style.width = (storyArc.coherence * 100) + '%';
    
    // Update key moments
    const momentsContainer = document.getElementById('keyMoments');
    momentsContainer.innerHTML = '';
    
    storyArc.keyMoments.forEach(moment => {
        const chip = document.createElement('div');
        chip.className = 'moment-chip';
        chip.textContent = `${moment.label} (${formatTime(moment.time)})`;
        chip.addEventListener('click', () => {
            videoElement.currentTime = moment.time;
        });
        momentsContainer.appendChild(chip);
    });
    
    // Update arc chart
    updateArcChart(storyArc.tensionCurve);
}

// Update characters card
function updateCharactersCard(characters) {
    // Update character list
    const list = document.getElementById('characterList');
    list.innerHTML = '';
    
    characters.forEach(character => {
        const item = document.createElement('div');
        item.className = 'character-item';
        item.innerHTML = `
            <div class="character-avatar-small">
                ${character.name.charAt(0)}
            </div>
            <div class="character-info">
                <div class="character-name">${character.name}</div>
                <div class="character-role">${character.type}</div>
            </div>
            <div class="character-score">${Math.round(character.development * 100)}%</div>
        `;
        list.appendChild(item);
    });
    
    // Update character chart
    updateCharacterChart(characters);
}

// Update emotions card
function updateEmotionsCard(emotions) {
    // Update emotion chart
    updateEmotionChart(emotions.timeline);
    
    // Update emotion peaks
    const peaksContainer = document.getElementById('emotionPeaks');
    peaksContainer.innerHTML = '';
    
    emotions.peaks.forEach(peak => {
        const peakEl = document.createElement('div');
        peakEl.className = 'emotion-peak';
        peakEl.innerHTML = `
            <div class="emotion-info">
                <div class="emotion-dot" style="background-color: ${getEmotionColor(peak.emotion)}"></div>
                <span class="emotion-label">${capitalizeFirst(peak.emotion)}</span>
            </div>
            <span class="emotion-time">${formatTime(peak.time)}</span>
        `;
        peakEl.addEventListener('click', () => {
            videoElement.currentTime = peak.time;
        });
        peaksContainer.appendChild(peakEl);
    });
}

// Update clips card
function updateClipsCard(clips) {
    const list = document.getElementById('clipsList');
    list.innerHTML = '';
    
    clips.forEach(clip => {
        const item = document.createElement('div');
        item.className = 'clip-item';
        item.innerHTML = `
            <div class="clip-thumbnail">
                <i data-lucide="film"></i>
            </div>
            <div class="clip-info">
                <div class="clip-title">${clip.title}</div>
                <div class="clip-duration">${formatTime(clip.start)} - ${formatTime(clip.end)}</div>
            </div>
        `;
        item.addEventListener('click', () => {
            videoElement.currentTime = clip.start;
            videoElement.play();
        });
        list.appendChild(item);
    });
    
    lucide.createIcons();
}

// Initialize charts
function initializeCharts() {
    // Arc chart
    const arcCtx = document.getElementById('arcChart').getContext('2d');
    arcChart = new Chart(arcCtx, {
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
                legend: { display: false }
            },
            scales: {
                x: { display: false },
                y: { display: false }
            }
        }
    });
    
    // Character chart
    const charCtx = document.getElementById('characterChart').getContext('2d');
    characterChart = new Chart(charCtx, {
        type: 'doughnut',
        data: {
            labels: [],
            datasets: [{
                data: [],
                backgroundColor: [
                    'hsl(262.1, 83.3%, 57.8%)',
                    'hsl(270, 95%, 75%)',
                    'hsl(252, 95%, 75%)'
                ]
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: 'hsl(0, 0%, 64%)',
                        padding: 10,
                        font: { size: 11 }
                    }
                }
            }
        }
    });
    
    // Emotion chart
    const emotionCtx = document.getElementById('emotionChart').getContext('2d');
    emotionChart = new Chart(emotionCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: []
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: 'hsl(0, 0%, 64%)',
                        padding: 10,
                        font: { size: 11 }
                    }
                }
            },
            scales: {
                x: { display: false },
                y: { display: false }
            }
        }
    });
}

// Update arc chart
function updateArcChart(tensionData) {
    arcChart.data.labels = tensionData.map(p => p.x);
    arcChart.data.datasets[0].data = tensionData.map(p => p.y);
    arcChart.update();
}

// Update character chart
function updateCharacterChart(characters) {
    characterChart.data.labels = characters.map(c => c.name);
    characterChart.data.datasets[0].data = characters.map(c => c.screenTime);
    characterChart.update();
}

// Update emotion chart
function updateEmotionChart(timeline) {
    const emotions = ['joy', 'sadness', 'fear', 'anger', 'surprise'];
    const colors = {
        joy: 'hsl(38, 92%, 50%)',
        sadness: 'hsl(200, 95%, 50%)',
        fear: 'hsl(280, 95%, 50%)',
        anger: 'hsl(0, 72%, 51%)',
        surprise: 'hsl(300, 95%, 50%)'
    };
    
    emotionChart.data.labels = timeline.map(t => t.time);
    emotionChart.data.datasets = emotions.map(emotion => ({
        label: capitalizeFirst(emotion),
        data: timeline.map(t => t[emotion]),
        borderColor: colors[emotion],
        backgroundColor: 'transparent',
        borderWidth: 2,
        tension: 0.4,
        pointRadius: 0
    }));
    
    emotionChart.update();
}

// Switch card
function switchCard(index) {
    if (typeof index === 'string') {
        const cards = ['story', 'characters', 'emotions', 'clips'];
        index = cards.indexOf(index);
    }
    
    currentCard = index;
    
    // Update cards
    document.querySelectorAll('.analysis-card').forEach((card, i) => {
        card.classList.toggle('active', i === index);
    });
    
    // Update pills
    document.querySelectorAll('.pill').forEach((pill, i) => {
        pill.classList.toggle('active', i === index);
    });
    
    // Update indicators
    document.querySelectorAll('.indicator').forEach((ind, i) => {
        ind.classList.toggle('active', i === index);
    });
}

// Show bottom sheet
function showBottomSheet(type) {
    const sheet = document.getElementById('bottomSheet');
    const content = document.getElementById('sheetContent');
    
    // Populate content based on type
    switch (type) {
        case 'story':
            content.innerHTML = `
                <h3>Story Arc Details</h3>
                <p>Your video follows a "${analysisData?.storyArc.name || 'Classic'}" narrative structure.</p>
                <div class="detail-item">
                    <label>Narrative Coherence</label>
                    <span>${Math.round((analysisData?.storyArc.coherence || 0.5) * 100)}%</span>
                </div>
            `;
            break;
            
        case 'characters':
            content.innerHTML = `
                <h3>Character Analysis</h3>
                <p>We detected ${analysisData?.characters.length || 0} main characters in your video.</p>
            `;
            break;
            
        case 'emotions':
            content.innerHTML = `
                <h3>Emotional Journey</h3>
                <p>Your video takes viewers through ${analysisData?.emotions.peaks.length || 0} emotional peaks.</p>
            `;
            break;
    }
    
    sheet.classList.add('open');
    
    // Add close handler
    const handle = sheet.querySelector('.sheet-handle');
    handle.onclick = () => sheet.classList.remove('open');
}

// Share analysis
async function shareAnalysis(type) {
    if (!analysisData) return;
    
    const shareData = {
        title: `Narrative Analysis - ${type}`,
        text: `Check out this ${type} analysis from Auriel AI!`,
        url: window.location.href
    };
    
    try {
        if (navigator.share) {
            await navigator.share(shareData);
        } else {
            // Fallback to clipboard
            await navigator.clipboard.writeText(shareData.url);
            showNotification('Link copied to clipboard!', 'success');
        }
    } catch (error) {
        console.error('Share failed:', error);
    }
}

// Generate all clips
async function generateAllClips() {
    showNotification('Generating clips...', 'info');
    
    // Simulate clip generation
    await new Promise(resolve => setTimeout(resolve, 2000));
    
    showNotification('5 clips generated successfully!', 'success');
}

// Handle export
function handleExport() {
    if (!analysisData) {
        showNotification('No analysis to export', 'error');
        return;
    }
    
    const exportData = {
        timestamp: new Date().toISOString(),
        video_name: videoFile?.name || 'Unknown',
        analysis: analysisData,
        auriel_ai_version: '1.0.0'
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `narrative-analysis-${Date.now()}.json`;
    a.click();
    
    showNotification('Analysis exported!', 'success');
}

// Refresh content
function refreshContent() {
    if (analysisData) {
        displayAnalysisResults(analysisData);
        showNotification('Content refreshed', 'success');
    }
}

// Show loading overlay
function showLoadingOverlay(show) {
    const overlay = document.getElementById('loadingOverlay');
    overlay.classList.toggle('active', show);
    
    if (show) {
        updateLoadingProgress(0, 'Starting analysis...');
    }
}

// Update loading progress
function updateLoadingProgress(progress, status) {
    document.getElementById('loadingBar').style.width = progress + '%';
    document.getElementById('loadingStatus').textContent = status;
}

// Show notification
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = 'mobile-notification';
    notification.style.cssText = `
        position: fixed;
        top: calc(56px + env(safe-area-inset-top) + 16px);
        left: 16px;
        right: 16px;
        padding: 16px;
        background-color: ${
            type === 'success' ? 'hsl(142, 76%, 36%)' :
            type === 'error' ? 'hsl(0, 72%, 51%)' :
            'hsl(262.1, 83.3%, 57.8%)'
        };
        color: white;
        border-radius: 12px;
        font-size: 14px;
        font-weight: 500;
        text-align: center;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        z-index: 1001;
        animation: slideDown 300ms ease-out;
    `;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    // Vibrate if supported
    if ('vibrate' in navigator && type === 'success') {
        navigator.vibrate(50);
    }
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideUp 300ms ease-out';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Check PWA status
function checkPWAStatus() {
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/sw.js').catch(err => {
            console.log('Service worker registration failed:', err);
        });
    }
    
    // Check if running as PWA
    if (window.matchMedia('(display-mode: standalone)').matches) {
        console.log('Running as PWA');
    }
}

// Request notification permission
function requestNotificationPermission() {
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission();
    }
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

function getEmotionColor(emotion) {
    const colors = {
        joy: 'hsl(38, 92%, 50%)',
        sadness: 'hsl(200, 95%, 50%)',
        fear: 'hsl(280, 95%, 50%)',
        anger: 'hsl(0, 72%, 51%)',
        surprise: 'hsl(300, 95%, 50%)',
        tension: 'hsl(262.1, 83.3%, 57.8%)',
        triumph: 'hsl(142, 76%, 36%)'
    };
    return colors[emotion] || 'hsl(0, 0%, 50%)';
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideDown {
        from {
            transform: translateY(-100%);
            opacity: 0;
        }
        to {
            transform: translateY(0);
            opacity: 1;
        }
    }
    
    @keyframes slideUp {
        from {
            transform: translateY(0);
            opacity: 1;
        }
        to {
            transform: translateY(-100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
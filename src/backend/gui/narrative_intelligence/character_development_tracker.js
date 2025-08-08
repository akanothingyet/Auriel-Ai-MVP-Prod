/**
 * Character Development Tracker JavaScript
 * Multi-Character Evolution Analysis Interface
 * Part of Auriel AI MVP
 */

// Initialize Lucide icons when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    lucide.createIcons();
    initializeCharacterTracker();
});

// Global variables
let videoFile = null;
let analysisData = null;
let selectedCharacter = null;
let videoElement = null;
let isAnalyzing = false;

// Chart instances
let evolutionChart = null;
let interactionsChart = null;
let personalityRadar = null;

// Character types for display
const CHARACTER_TYPES = {
    'protagonist': { name: 'Protagonist', color: 'violet' },
    'antagonist': { name: 'Antagonist', color: 'danger' },
    'mentor': { name: 'Mentor', color: 'success' },
    'sidekick': { name: 'Sidekick', color: 'warning' },
    'love_interest': { name: 'Love Interest', color: 'pink' },
    'comic_relief': { name: 'Comic Relief', color: 'orange' },
    'neutral': { name: 'Neutral', color: 'neutral' },
    'dynamic': { name: 'Dynamic', color: 'violet' }
};

// Personality dimensions
const PERSONALITY_DIMENSIONS = [
    'Openness',
    'Conscientiousness',
    'Extraversion',
    'Agreeableness',
    'Neuroticism',
    'Dominance',
    'Empathy',
    'Humor'
];

// Initialize the character tracker interface
function initializeCharacterTracker() {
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
    videoElement.addEventListener('timeupdate', updateVideoPlayback);
    
    // Initialize charts
    initializeCharts();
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
    // Clear any existing character tracks
    document.getElementById('timelineTracks').innerHTML = '';
    
    // Reset character grid
    document.getElementById('characterGrid').innerHTML = '';
    
    // Clear character overlay
    const canvas = document.getElementById('characterCanvas');
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
}

// Update video playback visualization
function updateVideoPlayback() {
    if (!analysisData || !analysisData.characters) return;
    
    // Update character timeline positions
    updateCharacterTimelinePositions();
    
    // Update character bounding boxes if available
    updateCharacterOverlay();
}

// Handle character analysis
async function handleAnalysis() {
    if (!videoFile || isAnalyzing) return;
    
    isAnalyzing = true;
    document.getElementById('analyzeBtn').disabled = true;
    updateStatus('analyzing', 'Detecting characters...');
    showDetectionModal(true);
    
    try {
        // Simulate API call to character development tracker
        analysisData = await analyzeCharacters(videoFile);
        
        // Display results
        displayCharacterResults(analysisData);
        
        // Enable export
        document.getElementById('exportBtn').disabled = false;
        
        updateStatus('ready', 'Analysis complete');
        showNotification('Character analysis completed successfully', 'success');
    } catch (error) {
        console.error('Analysis error:', error);
        updateStatus('error', 'Analysis failed');
        showNotification('Failed to analyze characters', 'error');
    } finally {
        isAnalyzing = false;
        document.getElementById('analyzeBtn').disabled = false;
        showDetectionModal(false);
    }
}

// Simulate character analysis (replace with actual API call)
async function analyzeCharacters(file) {
    // Simulate processing with progress updates
    const stages = [
        { progress: 20, status: 'Detecting faces...' },
        { progress: 40, status: 'Analyzing voices...' },
        { progress: 60, status: 'Tracking character arcs...' },
        { progress: 80, status: 'Mapping relationships...' },
        { progress: 100, status: 'Finalizing analysis...' }
    ];
    
    for (const stage of stages) {
        await new Promise(resolve => setTimeout(resolve, 800));
        updateDetectionProgress(stage.progress, stage.status);
    }
    
    // Return mock analysis data (replace with actual API response)
    return {
        characters: [
            {
                id: 'char1',
                name: 'Alex',
                type: 'protagonist',
                development_score: 0.85,
                engagement_impact: 0.9,
                screen_time: 45.2,
                transformation: 'positive',
                arc_description: 'Alex undergoes significant growth from a reluctant hero to a confident leader, showing remarkable character development through key challenges.',
                personality_before: [0.3, 0.4, 0.6, 0.7, 0.8, 0.5, 0.6, 0.4],
                personality_after: [0.8, 0.9, 0.7, 0.8, 0.4, 0.8, 0.9, 0.6],
                key_moments: [
                    { timestamp: 30, description: 'First challenge faced' },
                    { timestamp: 90, description: 'Mentor meeting' },
                    { timestamp: 150, description: 'Major transformation' }
                ],
                timeline_segments: [
                    { start: 0, end: 60 },
                    { start: 80, end: 140 },
                    { start: 160, end: 200 }
                ]
            },
            {
                id: 'char2',
                name: 'Dr. Morgan',
                type: 'mentor',
                development_score: 0.6,
                engagement_impact: 0.7,
                screen_time: 23.5,
                transformation: 'stable',
                arc_description: 'Dr. Morgan serves as a wise guide, maintaining consistent wisdom while revealing deeper layers of experience.',
                personality_before: [0.8, 0.9, 0.4, 0.8, 0.3, 0.7, 0.9, 0.5],
                personality_after: [0.8, 0.9, 0.5, 0.9, 0.3, 0.7, 0.9, 0.6],
                key_moments: [
                    { timestamp: 45, description: 'Wisdom sharing' },
                    { timestamp: 110, description: 'Backstory reveal' }
                ],
                timeline_segments: [
                    { start: 40, end: 70 },
                    { start: 100, end: 130 },
                    { start: 170, end: 190 }
                ]
            },
            {
                id: 'char3',
                name: 'Riley',
                type: 'sidekick',
                development_score: 0.7,
                engagement_impact: 0.75,
                screen_time: 18.3,
                transformation: 'positive',
                arc_description: 'Riley evolves from comic relief to a crucial team member, showing unexpected courage.',
                personality_before: [0.7, 0.5, 0.9, 0.8, 0.6, 0.3, 0.7, 0.9],
                personality_after: [0.8, 0.7, 0.8, 0.8, 0.4, 0.6, 0.8, 0.8],
                key_moments: [
                    { timestamp: 60, description: 'Comic introduction' },
                    { timestamp: 120, description: 'Moment of courage' }
                ],
                timeline_segments: [
                    { start: 20, end: 50 },
                    { start: 90, end: 120 },
                    { start: 140, end: 160 }
                ]
            }
        ],
        relationships: [
            { from: 'char1', to: 'char2', type: 'mentorship', strength: 0.8 },
            { from: 'char1', to: 'char3', type: 'friendship', strength: 0.9 },
            { from: 'char2', to: 'char3', type: 'guidance', strength: 0.6 }
        ],
        overall_complexity: 0.78,
        character_diversity: 0.85,
        relationship_depth: 0.75
    };
}

// Display character analysis results
function displayCharacterResults(data) {
    // Populate character grid
    populateCharacterGrid(data.characters);
    
    // Create character timeline tracks
    createCharacterTimeline(data.characters);
    
    // Select first character by default
    if (data.characters.length > 0) {
        selectCharacter(data.characters[0]);
    }
    
    // Draw relationship network
    drawRelationshipNetwork(data.characters, data.relationships);
}

// Populate character grid
function populateCharacterGrid(characters) {
    const grid = document.getElementById('characterGrid');
    grid.innerHTML = '';
    
    characters.forEach((character, index) => {
        const card = document.createElement('div');
        card.className = 'character-card';
        card.dataset.characterId = character.id;
        
        const typeInfo = CHARACTER_TYPES[character.type] || CHARACTER_TYPES.neutral;
        
        card.innerHTML = `
            <div class="character-avatar-small" style="background-color: hsl(var(--${getCharacterColor(index)}))">
                ${character.name.charAt(0).toUpperCase()}
            </div>
            <div class="character-name-small">${character.name}</div>
        `;
        
        card.addEventListener('click', () => selectCharacter(character));
        
        grid.appendChild(card);
    });
}

// Create character timeline tracks
function createCharacterTimeline(characters) {
    const tracks = document.getElementById('timelineTracks');
    tracks.innerHTML = '';
    
    characters.forEach((character, index) => {
        const track = document.createElement('div');
        track.className = 'character-track';
        
        const label = document.createElement('div');
        label.className = 'track-label';
        label.innerHTML = `
            <div class="track-avatar" style="background-color: hsl(var(--${getCharacterColor(index)}))">
                ${character.name.charAt(0)}
            </div>
            <span>${character.name}</span>
        `;
        
        const timeline = document.createElement('div');
        timeline.className = 'track-timeline';
        timeline.id = `track-${character.id}`;
        
        // Add segments
        character.timeline_segments.forEach(segment => {
            const segmentEl = document.createElement('div');
            segmentEl.className = 'track-segment';
            segmentEl.style.left = `${(segment.start / 200) * 100}%`;
            segmentEl.style.width = `${((segment.end - segment.start) / 200) * 100}%`;
            segmentEl.style.backgroundColor = `hsl(var(--${getCharacterColor(index)}))`;
            segmentEl.title = `${character.name}: ${formatTime(segment.start)} - ${formatTime(segment.end)}`;
            
            segmentEl.addEventListener('click', () => {
                videoElement.currentTime = segment.start;
            });
            
            timeline.appendChild(segmentEl);
        });
        
        track.appendChild(label);
        track.appendChild(timeline);
        tracks.appendChild(track);
    });
}

// Select a character
function selectCharacter(character) {
    selectedCharacter = character;
    
    // Update active state in grid
    document.querySelectorAll('.character-card').forEach(card => {
        card.classList.toggle('active', card.dataset.characterId === character.id);
    });
    
    // Update overview tab
    updateCharacterOverview(character);
    
    // Update evolution tab
    updateCharacterEvolution(character);
    
    // Update relationships tab
    updateCharacterRelationships(character);
    
    // Update traits tab
    updateCharacterTraits(character);
}

// Update character overview
function updateCharacterOverview(character) {
    const typeInfo = CHARACTER_TYPES[character.type] || CHARACTER_TYPES.neutral;
    
    // Update header
    document.getElementById('characterName').textContent = character.name;
    document.getElementById('characterType').textContent = typeInfo.name;
    
    // Update metrics
    document.getElementById('developmentScore').textContent = Math.round(character.development_score * 100) + '%';
    document.getElementById('impactScore').textContent = Math.round(character.engagement_impact * 100) + '%';
    document.getElementById('screenTime').textContent = character.screen_time.toFixed(1);
    document.getElementById('transformType').textContent = capitalizeFirst(character.transformation);
    
    // Update arc description
    document.getElementById('arcDescription').textContent = character.arc_description;
}

// Update character evolution
function updateCharacterEvolution(character) {
    // Update evolution chart
    updateEvolutionChart(character);
    
    // Update transformation moments
    const momentsList = document.getElementById('transformationMoments');
    momentsList.innerHTML = '';
    
    character.key_moments.forEach(moment => {
        const momentEl = document.createElement('div');
        momentEl.className = 'transform-moment';
        momentEl.innerHTML = `
            <i data-lucide="zap" class="moment-icon"></i>
            <div class="moment-details">
                <div class="moment-time">${formatTime(moment.timestamp)}</div>
                <div class="moment-description">${moment.description}</div>
            </div>
        `;
        momentEl.addEventListener('click', () => {
            videoElement.currentTime = moment.timestamp;
        });
        momentsList.appendChild(momentEl);
    });
    
    // Update trait evolution bars
    updateTraitEvolution(character);
    
    lucide.createIcons();
}

// Update evolution chart
function updateEvolutionChart(character) {
    const ctx = document.getElementById('evolutionChart').getContext('2d');
    
    if (evolutionChart) {
        evolutionChart.destroy();
    }
    
    // Generate timeline data
    const timelineData = generateEvolutionTimeline(character);
    
    evolutionChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: timelineData.labels,
            datasets: [{
                label: 'Character Development',
                data: timelineData.development,
                borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.4
            }, {
                label: 'Engagement Impact',
                data: timelineData.engagement,
                borderColor: 'hsl(270, 95%, 75%)',
                backgroundColor: 'hsla(270, 95%, 75%, 0.1)',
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
                    labels: {
                        color: 'hsl(0, 0%, 64%)'
                    }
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
                        color: 'hsl(0, 0%, 64%)'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: 'Score',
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

// Generate evolution timeline data
function generateEvolutionTimeline(character) {
    const points = 20;
    const labels = [];
    const development = [];
    const engagement = [];
    
    for (let i = 0; i <= points; i++) {
        const progress = i / points;
        labels.push(`${Math.round(progress * 100)}%`);
        
        // Simulate evolution curves
        const devScore = character.development_score * (0.3 + progress * 0.7);
        const engScore = character.engagement_impact * (0.4 + progress * 0.6);
        
        development.push(devScore + (Math.random() * 0.1 - 0.05));
        engagement.push(engScore + (Math.random() * 0.1 - 0.05));
    }
    
    return { labels, development, engagement };
}

// Update trait evolution
function updateTraitEvolution(character) {
    const container = document.getElementById('traitBars');
    container.innerHTML = '';
    
    PERSONALITY_DIMENSIONS.forEach((dimension, index) => {
        const before = character.personality_before[index];
        const after = character.personality_after[index];
        const change = after - before;
        
        const traitEl = document.createElement('div');
        traitEl.className = 'trait-item';
        traitEl.innerHTML = `
            <div class="trait-name">${dimension}</div>
            <div class="trait-bar-container">
                <div class="trait-bar-before" style="width: ${before * 100}%"></div>
                <div class="trait-bar-after" style="width: ${after * 100}%"></div>
            </div>
            <div class="trait-change ${change < 0 ? 'negative' : ''}">
                ${change > 0 ? '+' : ''}${Math.round(change * 100)}%
            </div>
        `;
        container.appendChild(traitEl);
    });
}

// Update character relationships
function updateCharacterRelationships(character) {
    if (!analysisData) return;
    
    // Update relationship list
    const relationshipsList = document.getElementById('relationshipsList');
    relationshipsList.innerHTML = '';
    
    const relationships = analysisData.relationships.filter(
        rel => rel.from === character.id || rel.to === character.id
    );
    
    relationships.forEach(rel => {
        const otherCharId = rel.from === character.id ? rel.to : rel.from;
        const otherChar = analysisData.characters.find(c => c.id === otherCharId);
        
        const relEl = document.createElement('div');
        relEl.className = 'relationship-item';
        relEl.innerHTML = `
            <div class="relationship-chars">
                <span class="rel-char">${character.name}</span>
                <span class="rel-arrow">↔</span>
                <span class="rel-char">${otherChar.name}</span>
            </div>
            <div class="relationship-type">${rel.type}</div>
        `;
        relationshipsList.appendChild(relEl);
    });
    
    // Update interactions chart
    updateInteractionsChart(character);
}

// Update interactions chart
function updateInteractionsChart(character) {
    const ctx = document.getElementById('interactionsChart').getContext('2d');
    
    if (interactionsChart) {
        interactionsChart.destroy();
    }
    
    // Mock interaction data
    const otherCharacters = analysisData.characters.filter(c => c.id !== character.id);
    const labels = otherCharacters.map(c => c.name);
    const data = otherCharacters.map(() => Math.random() * 20 + 5);
    
    interactionsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Interaction Count',
                data: data,
                backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.8)',
                borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                borderWidth: 1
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
                        text: 'Interactions',
                        color: 'hsl(0, 0%, 64%)'
                    },
                    grid: {
                        color: 'hsl(0, 0%, 25%)'
                    },
                    ticks: {
                        color: 'hsl(0, 0%, 64%)'
                    }
                }
            }
        }
    });
}

// Update character traits
function updateCharacterTraits(character) {
    // Update personality radar
    updatePersonalityRadar(character);
    
    // Update trait details
    const traitsGrid = document.getElementById('traitsGrid');
    traitsGrid.innerHTML = '';
    
    PERSONALITY_DIMENSIONS.forEach((dimension, index) => {
        const value = character.personality_after[index];
        
        const traitCard = document.createElement('div');
        traitCard.className = 'trait-card';
        traitCard.innerHTML = `
            <div class="trait-label">${dimension}</div>
            <div class="trait-value">${Math.round(value * 100)}%</div>
        `;
        traitsGrid.appendChild(traitCard);
    });
    
    // Update behavioral patterns
    const patternsList = document.getElementById('patternsList');
    patternsList.innerHTML = '';
    
    const patterns = generateBehavioralPatterns(character);
    patterns.forEach(pattern => {
        const patternEl = document.createElement('div');
        patternEl.className = 'pattern-item';
        patternEl.innerHTML = `
            <i data-lucide="${pattern.icon}" class="pattern-icon"></i>
            <span>${pattern.text}</span>
        `;
        patternsList.appendChild(patternEl);
    });
    
    lucide.createIcons();
}

// Update personality radar chart
function updatePersonalityRadar(character) {
    const ctx = document.getElementById('personalityRadar').getContext('2d');
    
    if (personalityRadar) {
        personalityRadar.destroy();
    }
    
    personalityRadar = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: PERSONALITY_DIMENSIONS,
            datasets: [{
                label: 'Before',
                data: character.personality_before.map(v => v * 100),
                borderColor: 'hsla(262.1, 83.3%, 57.8%, 0.5)',
                backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.1)',
                borderWidth: 2
            }, {
                label: 'After',
                data: character.personality_after.map(v => v * 100),
                borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.3)',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: {
                        color: 'hsl(0, 0%, 64%)'
                    }
                }
            },
            scales: {
                r: {
                    angleLines: {
                        color: 'hsl(0, 0%, 25%)'
                    },
                    grid: {
                        color: 'hsl(0, 0%, 25%)'
                    },
                    pointLabels: {
                        color: 'hsl(0, 0%, 64%)',
                        font: {
                            size: 11
                        }
                    },
                    ticks: {
                        color: 'hsl(0, 0%, 45%)',
                        backdropColor: 'transparent'
                    },
                    min: 0,
                    max: 100
                }
            }
        }
    });
}

// Generate behavioral patterns based on personality
function generateBehavioralPatterns(character) {
    const patterns = [];
    const personality = character.personality_after;
    
    if (personality[2] > 0.7) { // High extraversion
        patterns.push({ icon: 'users', text: 'Socially outgoing and energetic' });
    }
    if (personality[6] > 0.8) { // High empathy
        patterns.push({ icon: 'heart', text: 'Deeply empathetic and caring' });
    }
    if (personality[1] > 0.8) { // High conscientiousness
        patterns.push({ icon: 'check-circle', text: 'Highly organized and responsible' });
    }
    if (personality[7] > 0.7) { // High humor
        patterns.push({ icon: 'smile', text: 'Uses humor to connect with others' });
    }
    if (personality[5] > 0.7) { // High dominance
        patterns.push({ icon: 'crown', text: 'Natural leadership qualities' });
    }
    
    return patterns;
}

// Draw relationship network
function drawRelationshipNetwork(characters, relationships) {
    const canvas = document.getElementById('relationshipNetwork');
    const ctx = canvas.getContext('2d');
    
    // Set canvas size
    canvas.width = canvas.offsetWidth;
    canvas.height = canvas.offsetHeight;
    
    const centerX = canvas.width / 2;
    const centerY = canvas.height / 2;
    const radius = Math.min(canvas.width, canvas.height) * 0.3;
    
    // Position characters in a circle
    const positions = {};
    characters.forEach((char, index) => {
        const angle = (index / characters.length) * Math.PI * 2;
        positions[char.id] = {
            x: centerX + Math.cos(angle) * radius,
            y: centerY + Math.sin(angle) * radius
        };
    });
    
    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Draw relationships
    relationships.forEach(rel => {
        const from = positions[rel.from];
        const to = positions[rel.to];
        
        ctx.strokeStyle = `hsla(262.1, 83.3%, 57.8%, ${rel.strength})`;
        ctx.lineWidth = rel.strength * 3;
        ctx.beginPath();
        ctx.moveTo(from.x, from.y);
        ctx.lineTo(to.x, to.y);
        ctx.stroke();
    });
    
    // Draw characters
    characters.forEach((char, index) => {
        const pos = positions[char.id];
        
        // Draw circle
        ctx.fillStyle = `hsl(var(--${getCharacterColor(index)}))`;
        ctx.beginPath();
        ctx.arc(pos.x, pos.y, 25, 0, Math.PI * 2);
        ctx.fill();
        
        // Draw initial
        ctx.fillStyle = 'white';
        ctx.font = '16px Inter';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(char.name.charAt(0), pos.x, pos.y);
        
        // Draw name
        ctx.fillStyle = 'hsl(0, 0%, 64%)';
        ctx.font = '12px Inter';
        ctx.fillText(char.name, pos.x, pos.y + 35);
    });
}

// Update character timeline positions
function updateCharacterTimelinePositions() {
    // This would update timeline indicators based on current video time
    // For now, just a placeholder
}

// Update character overlay on video
function updateCharacterOverlay() {
    const canvas = document.getElementById('characterCanvas');
    const ctx = canvas.getContext('2d');
    
    // Set canvas size to match video
    canvas.width = videoElement.videoWidth;
    canvas.height = videoElement.videoHeight;
    
    // Clear previous overlay
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // In a real implementation, this would draw bounding boxes
    // around detected characters at the current timestamp
}

// Initialize charts
function initializeCharts() {
    // Charts are initialized when needed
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

// Show/hide detection modal
function showDetectionModal(show) {
    const modal = document.getElementById('detectionModal');
    modal.classList.toggle('active', show);
    
    if (show) {
        updateDetectionProgress(0, 'Starting analysis...');
    }
}

// Update detection progress
function updateDetectionProgress(progress, status) {
    document.getElementById('detectionProgress').style.width = progress + '%';
    document.getElementById('progressText').textContent = progress + '%';
    document.getElementById('detectionStatus').textContent = status;
}

// Handle export
function handleExport() {
    if (!analysisData) return;
    
    const exportData = {
        timestamp: new Date().toISOString(),
        video_name: videoFile.name,
        analysis: analysisData,
        selected_character: selectedCharacter,
        auriel_ai_version: '1.0.0'
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `character-analysis-${Date.now()}.json`;
    a.click();
    
    showNotification('Character analysis exported successfully', 'success');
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
        background-color: ${type === 'success' ? 'hsl(142, 76%, 36%)' : 'hsl(0, 72%, 51%)'};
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

function capitalizeFirst(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

function getCharacterColor(index) {
    const colors = ['violet-500', 'chart-2', 'chart-3', 'chart-4', 'chart-5', 'chart-6'];
    return colors[index % colors.length];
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
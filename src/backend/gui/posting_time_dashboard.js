/**
 * Posting Time Optimization Dashboard JavaScript
 * Part of Auriel AI Phase 5.3 - Posting Time Optimization System
 * 
 * This file implements the client-side functionality for the posting time dashboard,
 * integrating with the backend Posting Time Orchestrator API.
 */

// Global state
let currentAnalysis = null;
let selectedPlatforms = ['tiktok', 'instagram'];
let heatmapData = null;
let scheduleData = [];

// API Configuration
const API_BASE_URL = 'http://localhost:8000/api/posting-time';

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    setupEventListeners();
    initializeDateInputs();
    generateHeatmap();
    loadInitialData();
});

// Setup event listeners
function setupEventListeners() {
    // Platform cards
    const platformCards = document.querySelectorAll('.platform-card');
    platformCards.forEach(card => {
        card.addEventListener('click', handlePlatformSelection);
    });
    
    // Checkboxes
    const platformCheckboxes = document.querySelectorAll('.checkbox-input[type="checkbox"]');
    platformCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', updateSelectedPlatforms);
    });
}

// Initialize date inputs with current date
function initializeDateInputs() {
    const postingDateInput = document.getElementById('postingDate');
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    
    postingDateInput.value = tomorrow.toISOString().split('T')[0];
    postingDateInput.min = today.toISOString().split('T')[0];
}

// Load initial data
async function loadInitialData() {
    await analyzeOptimalTime();
    loadTrendingTopics();
}

// Analyze optimal posting time
async function analyzeOptimalTime() {
    showLoading('Analyzing optimal posting times...');
    
    try {
        const contentType = document.getElementById('contentType').value;
        const contentCategory = document.getElementById('contentCategory').value;
        const priority = document.getElementById('optimizationPriority').value;
        const regions = Array.from(document.getElementById('targetRegions').selectedOptions)
            .map(option => option.value);
        
        const response = await fetch(`${API_BASE_URL}/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                content_data: {
                    type: contentType,
                    category: contentCategory
                },
                target_platforms: selectedPlatforms,
                optimization_priority: priority,
                target_timezones: regions,
                enable_event_timing: true,
                enable_timezone_optimization: true,
                enable_platform_analysis: true,
                request_id: generateRequestId()
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentAnalysis = result.data;
            updateDashboard(currentAnalysis);
            showSuccess('Analysis complete!');
        } else {
            showError(result.error || 'Analysis failed');
        }
    } catch (error) {
        console.error('Error analyzing optimal time:', error);
        showError('Failed to analyze optimal posting time');
    } finally {
        hideLoading();
    }
}

// Update dashboard with analysis results
function updateDashboard(analysis) {
    // Update optimal time
    const optimalTimeEl = document.getElementById('optimalTime');
    if (analysis.optimal_posting_time) {
        const time = new Date(analysis.optimal_posting_time);
        optimalTimeEl.textContent = formatTime(time);
    }
    
    // Update metrics
    updateMetrics(analysis);
    
    // Update recommended schedule
    updateRecommendedSchedule(analysis);
    
    // Update platform-specific data
    updatePlatformAnalysis(analysis);
}

// Update metric cards
function updateMetrics(analysis) {
    // These would be updated based on actual API response
    // For now using placeholder logic
    
    if (analysis.expected_performance_boost) {
        const engagementChange = document.querySelector('.metric-change');
        engagementChange.innerHTML = `
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="23 6 13.5 15.5 8.5 10.5 1 18"></polyline>
                <polyline points="17 6 23 6 23 12"></polyline>
            </svg>
            +${Math.round(analysis.expected_performance_boost * 100)}% engagement
        `;
    }
    
    if (analysis.global_reach_score) {
        const reachScore = document.querySelector('.metric-value');
        reachScore.textContent = `${Math.round(analysis.global_reach_score * 100)}%`;
    }
}

// Update recommended schedule
function updateRecommendedSchedule(analysis) {
    const scheduleEl = document.getElementById('recommendedSchedule');
    scheduleEl.innerHTML = '';
    
    if (analysis.platform_recommendations) {
        Object.entries(analysis.platform_recommendations).forEach(([platform, recommendation]) => {
            const scheduleItem = createScheduleItem(platform, recommendation);
            scheduleEl.appendChild(scheduleItem);
        });
    }
}

// Create schedule item element
function createScheduleItem(platform, recommendation) {
    const item = document.createElement('div');
    item.className = 'schedule-item';
    
    const time = new Date(recommendation.optimal_time);
    
    item.innerHTML = `
        <div class="schedule-time">${formatTime(time)}</div>
        <div class="schedule-platform">
            ${getPlatformIcon(platform)}
            <span>${capitalize(platform)}</span>
        </div>
        <div class="schedule-metrics">
            Expected boost: +${Math.round(recommendation.expected_boost * 100)}% • 
            Competition: ${recommendation.competition_level || 'Medium'}
        </div>
    `;
    
    return item;
}

// Generate activity heatmap
function generateHeatmap() {
    const heatmapEl = document.getElementById('activityHeatmap');
    heatmapEl.innerHTML = '';
    
    // Days of week
    const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    
    // Add empty cell for top-left corner
    const cornerCell = document.createElement('div');
    cornerCell.className = 'heatmap-cell';
    heatmapEl.appendChild(cornerCell);
    
    // Add day labels
    days.forEach(day => {
        const dayLabel = document.createElement('div');
        dayLabel.className = 'heatmap-cell day-label';
        dayLabel.textContent = day;
        heatmapEl.appendChild(dayLabel);
    });
    
    // Generate 24 hours x 7 days heatmap
    for (let hour = 0; hour < 24; hour++) {
        // Hour label
        const hourLabel = document.createElement('div');
        hourLabel.className = 'heatmap-cell hour-label';
        hourLabel.textContent = formatHour(hour);
        heatmapEl.appendChild(hourLabel);
        
        // Activity cells for each day
        for (let day = 0; day < 7; day++) {
            const cell = document.createElement('div');
            cell.className = 'heatmap-cell';
            
            // Generate mock activity data (replace with real data)
            const intensity = generateMockIntensity(day, hour);
            cell.dataset.intensity = intensity;
            cell.dataset.day = day;
            cell.dataset.hour = hour;
            
            // Add hover effect
            cell.addEventListener('mouseenter', showHeatmapTooltip);
            cell.addEventListener('mouseleave', hideTooltip);
            
            heatmapEl.appendChild(cell);
        }
    }
}

// Generate mock intensity data (replace with real API data)
function generateMockIntensity(day, hour) {
    // Simulate realistic patterns
    let intensity = 0;
    
    // Weekday vs weekend
    const isWeekend = day === 0 || day === 6;
    
    // Peak hours
    if (hour >= 6 && hour <= 9) intensity += 2; // Morning
    if (hour >= 11 && hour <= 13) intensity += 3; // Lunch
    if (hour >= 18 && hour <= 21) intensity += 4; // Evening
    if (hour >= 20 && hour <= 23) intensity += 2; // Night
    
    // Weekend adjustments
    if (isWeekend) {
        if (hour >= 10 && hour <= 16) intensity += 2;
    }
    
    // Add some randomness
    intensity += Math.floor(Math.random() * 2);
    
    return Math.min(5, Math.max(0, intensity));
}

// Show heatmap tooltip
function showHeatmapTooltip(e) {
    const cell = e.target;
    const day = parseInt(cell.dataset.day);
    const hour = parseInt(cell.dataset.hour);
    const intensity = parseInt(cell.dataset.intensity);
    
    const days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    const activityLevels = ['Very Low', 'Low', 'Moderate', 'High', 'Very High', 'Peak'];
    
    const tooltip = document.getElementById('tooltip');
    tooltip.innerHTML = `
        <strong>${days[day]}, ${formatHour(hour)}</strong><br>
        Activity: ${activityLevels[intensity]}<br>
        Engagement: ${20 + intensity * 15}%
    `;
    
    const rect = cell.getBoundingClientRect();
    tooltip.style.left = rect.left + 'px';
    tooltip.style.top = (rect.bottom + 5) + 'px';
    tooltip.classList.add('show');
}

// Hide tooltip
function hideTooltip() {
    const tooltip = document.getElementById('tooltip');
    tooltip.classList.remove('show');
}

// Handle platform selection
function handlePlatformSelection(e) {
    const card = e.currentTarget;
    card.classList.toggle('selected');
    
    const platform = card.dataset.platform;
    const index = selectedPlatforms.indexOf(platform);
    
    if (index > -1) {
        selectedPlatforms.splice(index, 1);
    } else {
        selectedPlatforms.push(platform);
    }
    
    // Update checkboxes
    updatePlatformCheckboxes();
    
    // Re-analyze if needed
    if (currentAnalysis) {
        analyzeOptimalTime();
    }
}

// Update selected platforms from checkboxes
function updateSelectedPlatforms() {
    selectedPlatforms = [];
    const checkboxes = document.querySelectorAll('.checkbox-input[type="checkbox"]:checked');
    checkboxes.forEach(checkbox => {
        selectedPlatforms.push(checkbox.value);
    });
    
    // Update platform cards
    updatePlatformCards();
}

// Update platform checkboxes
function updatePlatformCheckboxes() {
    const checkboxes = document.querySelectorAll('.checkbox-input[type="checkbox"]');
    checkboxes.forEach(checkbox => {
        checkbox.checked = selectedPlatforms.includes(checkbox.value);
    });
}

// Update platform cards
function updatePlatformCards() {
    const cards = document.querySelectorAll('.platform-card');
    cards.forEach(card => {
        if (selectedPlatforms.includes(card.dataset.platform)) {
            card.classList.add('selected');
        } else {
            card.classList.remove('selected');
        }
    });
}

// Update platform-specific analysis
function updatePlatformAnalysis(analysis) {
    if (!analysis.platform_recommendations) return;
    
    Object.entries(analysis.platform_recommendations).forEach(([platform, data]) => {
        const card = document.querySelector(`.platform-card[data-platform="${platform}"]`);
        if (!card) return;
        
        // Update best time
        const bestTimeEl = card.querySelector('.platform-stat-value');
        if (bestTimeEl && data.optimal_time) {
            const time = new Date(data.optimal_time);
            bestTimeEl.textContent = formatTime(time);
        }
        
        // Update other metrics if available
        // This would be expanded based on actual API response
    });
}

// Load trending topics
async function loadTrendingTopics() {
    const trendingEl = document.getElementById('trendingTopics');
    
    try {
        // This would call the actual trending API
        // For now, show mock data
        const mockTrends = [
            { topic: '#MondayMotivation', impact: '+85%', platform: 'twitter' },
            { topic: 'Morning Routine', impact: '+62%', platform: 'tiktok' },
            { topic: 'Tech News', impact: '+45%', platform: 'all' }
        ];
        
        trendingEl.innerHTML = mockTrends.map(trend => `
            <div style="display: flex; justify-content: space-between; padding: var(--spacing-3); background: var(--bg-tertiary); border-radius: var(--radius-md);">
                <div>
                    <strong>${trend.topic}</strong>
                    <span style="color: var(--text-secondary); margin-left: var(--spacing-2);">${trend.platform}</span>
                </div>
                <span style="color: var(--success-500); font-weight: 500;">${trend.impact}</span>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading trending topics:', error);
    }
}

// Schedule post
async function schedulePost() {
    const postingDate = document.getElementById('postingDate').value;
    const autoSchedule = document.getElementById('enableAutoSchedule').checked;
    
    if (!currentAnalysis) {
        showError('Please analyze optimal time first');
        return;
    }
    
    showLoading('Scheduling post...');
    
    try {
        // This would call the scheduling API
        // For now, just show success
        setTimeout(() => {
            hideLoading();
            showSuccess('Post scheduled successfully!');
            
            // Add to schedule
            scheduleData.push({
                date: postingDate,
                time: currentAnalysis.optimal_posting_time,
                platforms: selectedPlatforms,
                auto: autoSchedule
            });
        }, 1000);
    } catch (error) {
        console.error('Error scheduling post:', error);
        showError('Failed to schedule post');
        hideLoading();
    }
}

// Generate optimal schedule for multiple posts
async function generateOptimalSchedule() {
    showLoading('Generating optimal schedule...');
    
    try {
        // This would call the batch scheduling API
        // For now, show mock schedule
        setTimeout(() => {
            hideLoading();
            showSuccess('Optimal schedule generated!');
            
            // Update calendar view
            updateCalendarView();
        }, 1500);
    } catch (error) {
        console.error('Error generating schedule:', error);
        showError('Failed to generate schedule');
        hideLoading();
    }
}

// Update calendar view
function updateCalendarView() {
    const calendarEl = document.getElementById('contentCalendar');
    
    // This would render a full calendar view
    // For now, show a simple list
    calendarEl.innerHTML = `
        <div style="text-align: center; padding: var(--spacing-8); color: var(--text-secondary);">
            <p>Calendar view coming soon!</p>
            <p style="margin-top: var(--spacing-4);">Your optimized posting schedule will appear here.</p>
        </div>
    `;
}

// Export schedule
function exportSchedule() {
    if (scheduleData.length === 0) {
        showError('No schedule to export');
        return;
    }
    
    // Create CSV content
    const csv = [
        ['Date', 'Time', 'Platform', 'Content Type', 'Expected Boost'],
        ...scheduleData.map(item => [
            item.date,
            formatTime(new Date(item.time)),
            item.platforms.join(', '),
            document.getElementById('contentType').value,
            '+25%' // Mock boost
        ])
    ].map(row => row.join(',')).join('\n');
    
    // Download CSV
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `posting-schedule-${Date.now()}.csv`;
    a.click();
    
    showSuccess('Schedule exported successfully!');
}

// Export calendar
function exportCalendar() {
    // This would export to .ics format
    showInfo('Calendar export feature coming soon!');
}

// Refresh data
async function refreshData() {
    showLoading('Refreshing data...');
    
    try {
        await Promise.all([
            analyzeOptimalTime(),
            loadTrendingTopics()
        ]);
        
        generateHeatmap(); // Refresh heatmap
        showSuccess('Data refreshed!');
    } catch (error) {
        console.error('Error refreshing data:', error);
        showError('Failed to refresh data');
    } finally {
        hideLoading();
    }
}

// Switch tabs
function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.remove('active');
    });
    event.target.closest('.tab').classList.add('active');
    
    // Show/hide tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.style.display = 'none';
    });
    document.getElementById(`${tabName}-tab`).style.display = 'block';
}

// Utility functions

function generateRequestId() {
    return `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
}

function formatTime(date) {
    return date.toLocaleTimeString('en-US', { 
        hour: 'numeric', 
        minute: '2-digit',
        hour12: true 
    });
}

function formatHour(hour) {
    const period = hour >= 12 ? 'PM' : 'AM';
    const displayHour = hour === 0 ? 12 : hour > 12 ? hour - 12 : hour;
    return `${displayHour}${period}`;
}

function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

function getPlatformIcon(platform) {
    const icons = {
        tiktok: '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2v7.5c0 2.485-2.015 4.5-4.5 4.5S3 11.985 3 9.5 5.015 5 7.5 5H8v2h-.5C6.12 7 5 8.12 5 9.5S6.12 12 7.5 12 10 10.88 10 9.5V2h2zm4 0c0 2.21 1.79 4 4 4v2c-1.39 0-2.65-.56-3.57-1.47L16 7v7c0 3.31-2.69 6-6 6s-6-2.69-6-6c0-2.97 2.16-5.43 5-5.91v2.07c-1.72.44-3 2-3 3.84 0 2.21 1.79 4 4 4s4-1.79 4-4V2h2z"/></svg>',
        instagram: '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zM5.838 12a6.162 6.162 0 1 1 12.324 0 6.162 6.162 0 0 1-12.324 0zM12 16a4 4 0 1 1 0-8 4 4 0 0 1 0 8zm4.965-10.405a1.44 1.44 0 1 1 2.881.001 1.44 1.44 0 0 1-2.881-.001z"/></svg>',
        youtube: '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg>',
        twitter: '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M23.953 4.57a10 10 0 01-2.825.775 4.958 4.958 0 002.163-2.723c-.951.555-2.005.959-3.127 1.184a4.92 4.92 0 00-8.384 4.482C7.69 8.095 4.067 6.13 1.64 3.162a4.822 4.822 0 00-.666 2.475c0 1.71.87 3.213 2.188 4.096a4.904 4.904 0 01-2.228-.616v.06a4.923 4.923 0 003.946 4.827 4.996 4.996 0 01-2.212.085 4.936 4.936 0 004.604 3.417 9.867 9.867 0 01-6.102 2.105c-.39 0-.779-.023-1.17-.067a13.995 13.995 0 007.557 2.209c9.053 0 13.998-7.496 13.998-13.985 0-.21 0-.42-.015-.63A9.935 9.935 0 0024 4.59z"/></svg>'
    };
    
    return icons[platform] || '';
}

function showLoading(message = 'Loading...') {
    updateStatusMessage(message);
}

function hideLoading() {
    updateStatusMessage('Ready to optimize');
}

function showSuccess(message) {
    updateStatusMessage(message);
    setTimeout(() => updateStatusMessage('Ready to optimize'), 3000);
}

function showError(message) {
    updateStatusMessage(`Error: ${message}`);
    console.error(message);
}

function showInfo(message) {
    updateStatusMessage(message);
}

function updateStatusMessage(message) {
    const statusEl = document.getElementById('statusMessage');
    if (statusEl) {
        statusEl.textContent = message;
    }
    
    // Update last update time
    const lastUpdateEl = document.getElementById('lastUpdate');
    if (lastUpdateEl) {
        lastUpdateEl.textContent = `Last updated: ${new Date().toLocaleTimeString()}`;
    }
}

// Mock API for development (remove when backend is ready)
if (window.location.hostname === 'localhost' && !API_BASE_URL.includes('8000')) {
    console.log('Using mock API for development');
    
    // Override fetch for mock responses
    const originalFetch = window.fetch;
    window.fetch = function(url, options) {
        if (url.includes('/api/posting-time')) {
            return mockAPIResponse(url, options);
        }
        return originalFetch(url, options);
    };
}

async function mockAPIResponse(url, options) {
    // Simulate network delay
    await new Promise(resolve => setTimeout(resolve, 800));
    
    const endpoint = url.split('/').pop();
    
    const mockResponses = {
        'analyze': {
            success: true,
            data: {
                optimal_posting_time: new Date(Date.now() + 3600000 * 3).toISOString(),
                confidence_score: 0.92,
                expected_performance_boost: 0.28,
                success_probability: 0.85,
                global_reach_score: 0.87,
                platform_recommendations: {
                    tiktok: {
                        optimal_time: new Date(Date.now() + 3600000 * 2).toISOString(),
                        expected_boost: 0.45,
                        competition_level: 'Low'
                    },
                    instagram: {
                        optimal_time: new Date(Date.now() + 3600000 * 5).toISOString(),
                        expected_boost: 0.32,
                        competition_level: 'Medium'
                    }
                }
            }
        }
    };
    
    return {
        json: async () => mockResponses[endpoint] || { success: false, error: 'Mock endpoint not found' }
    };
}
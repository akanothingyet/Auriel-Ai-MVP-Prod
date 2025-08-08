/**
 * Color Grading Dashboard JavaScript
 * Part of Auriel AI Phase 5.2 - Color Grading Intelligence System
 * 
 * This file implements the client-side functionality for the color grading dashboard,
 * integrating with the backend Color Grading API system.
 */

// Global state
let currentImage = null;
let originalImage = null;
let selectedLUT = null;
let selectedMood = null;
let selectedPlatform = null;
let adjustments = {
    exposure: 0,
    brightness: 0,
    contrast: 0,
    saturation: 0,
    temperature: 0,
    tint: 0,
    highlights: 0,
    shadows: 0
};

// API Configuration
const API_BASE_URL = 'http://localhost:8000/api/color-grading';

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    setupEventListeners();
    loadAvailableLUTs();
    initializeRangeSliders();
});

// Setup event listeners
function setupEventListeners() {
    // Image upload
    const imageInput = document.getElementById('imageInput');
    imageInput.addEventListener('change', handleImageUpload);
    
    // Range sliders
    const rangeInputs = document.querySelectorAll('.range-input');
    rangeInputs.forEach(input => {
        input.addEventListener('input', handleRangeChange);
        input.addEventListener('change', applyAdjustments);
    });
    
    // Mood options
    const moodOptions = document.querySelectorAll('.mood-option');
    moodOptions.forEach(option => {
        option.addEventListener('click', handleMoodSelection);
    });
    
    // Platform options
    const platformOptions = document.querySelectorAll('.platform-option');
    platformOptions.forEach(option => {
        option.addEventListener('click', handlePlatformSelection);
    });
    
    // LUT category filter
    const lutCategory = document.getElementById('lutCategory');
    lutCategory.addEventListener('change', filterLUTs);
}

// Initialize range sliders
function initializeRangeSliders() {
    const rangeInputs = document.querySelectorAll('.range-input');
    rangeInputs.forEach(input => {
        const valueDisplay = input.nextElementSibling;
        updateRangeValue(input, valueDisplay);
    });
}

// Handle range slider changes
function handleRangeChange(e) {
    const input = e.target;
    const valueDisplay = input.nextElementSibling;
    updateRangeValue(input, valueDisplay);
    
    // Update adjustments object
    adjustments[input.id] = parseFloat(input.value);
}

// Update range value display
function updateRangeValue(input, valueDisplay) {
    let value = input.value;
    if (input.id === 'moodIntensity' || input.id === 'lutStrength') {
        value += '%';
    }
    valueDisplay.textContent = value;
}

// Handle image upload
async function handleImageUpload(e) {
    const file = e.target.files[0];
    if (!file) return;
    
    // Show loading state
    showLoading();
    
    try {
        // Read image file
        const reader = new FileReader();
        reader.onload = async function(event) {
            const imageData = event.target.result;
            
            // Display image
            displayImage(imageData);
            
            // Store original image
            originalImage = imageData;
            currentImage = imageData;
            
            // Auto analyze image
            await analyzeImage();
            
            hideLoading();
        };
        reader.readAsDataURL(file);
    } catch (error) {
        console.error('Error uploading image:', error);
        showError('Failed to upload image');
        hideLoading();
    }
}

// Display image in preview area
function displayImage(imageData) {
    const previewArea = document.getElementById('previewArea');
    previewArea.innerHTML = `<img src="${imageData}" alt="Preview" class="preview-image">`;
}

// Auto color correct
async function autoColorCorrect() {
    if (!currentImage) {
        showError('Please upload an image first');
        return;
    }
    
    showLoading();
    const startTime = performance.now();
    
    try {
        const response = await fetch(`${API_BASE_URL}/auto-correct`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                image: currentImage.split(',')[1], // Remove data URL prefix
                request_id: generateRequestId()
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentImage = result.data.corrected_image;
            displayImage(currentImage);
            
            // Update adjustments based on auto correction
            const autoAdjustments = result.data.auto_correction.adjustments;
            updateAdjustmentsFromAPI(autoAdjustments);
            
            showSuccess('Auto color correction applied');
        } else {
            showError(result.error || 'Auto correction failed');
        }
        
        updateProcessingTime(performance.now() - startTime);
    } catch (error) {
        console.error('Error in auto color correct:', error);
        showError('Failed to apply auto correction');
    } finally {
        hideLoading();
    }
}

// Analyze image colors
async function analyzeImage() {
    if (!currentImage) return;
    
    const startTime = performance.now();
    
    try {
        const response = await fetch(`${API_BASE_URL}/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                image: currentImage.split(',')[1],
                request_id: generateRequestId()
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            const analysis = result.data.color_analysis;
            console.log('Color analysis:', analysis);
            
            // Could display analysis results in UI
            updateStatusMessage(`Analysis complete - Dominant mood: ${Object.keys(analysis.mood_scores)[0]}`);
        }
        
        updateProcessingTime(performance.now() - startTime);
    } catch (error) {
        console.error('Error analyzing image:', error);
    }
}

// Apply manual adjustments
async function applyAdjustments() {
    if (!originalImage) return;
    
    showLoading();
    const startTime = performance.now();
    
    try {
        const response = await fetch(`${API_BASE_URL}/apply-correction`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                image: originalImage.split(',')[1],
                corrections: {
                    exposure_adjustment: adjustments.exposure,
                    brightness_adjustment: adjustments.brightness,
                    contrast_adjustment: adjustments.contrast,
                    saturation_adjustment: adjustments.saturation,
                    temperature_adjustment: adjustments.temperature,
                    tint_adjustment: adjustments.tint,
                    highlights_adjustment: adjustments.highlights,
                    shadows_adjustment: adjustments.shadows
                },
                request_id: generateRequestId()
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentImage = result.data.corrected_image;
            displayImage(currentImage);
        } else {
            showError(result.error || 'Failed to apply adjustments');
        }
        
        updateProcessingTime(performance.now() - startTime);
    } catch (error) {
        console.error('Error applying adjustments:', error);
        showError('Failed to apply adjustments');
    } finally {
        hideLoading();
    }
}

// Reset all adjustments
function resetAdjustments() {
    // Reset adjustment values
    Object.keys(adjustments).forEach(key => {
        adjustments[key] = 0;
        const input = document.getElementById(key);
        if (input) {
            input.value = 0;
            const valueDisplay = input.nextElementSibling;
            updateRangeValue(input, valueDisplay);
        }
    });
    
    // Reset image to original
    if (originalImage) {
        currentImage = originalImage;
        displayImage(currentImage);
    }
    
    // Clear selections
    selectedLUT = null;
    selectedMood = null;
    selectedPlatform = null;
    
    // Update UI
    document.querySelectorAll('.selected').forEach(el => {
        el.classList.remove('selected');
    });
    
    showSuccess('All adjustments reset');
}

// Handle mood selection
function handleMoodSelection(e) {
    const option = e.currentTarget;
    
    // Update selection
    document.querySelectorAll('.mood-option').forEach(el => {
        el.classList.remove('selected');
    });
    option.classList.add('selected');
    
    selectedMood = option.dataset.mood;
}

// Apply mood-based grading
async function applyMoodGrading() {
    if (!currentImage) {
        showError('Please upload an image first');
        return;
    }
    
    if (!selectedMood) {
        showError('Please select a mood');
        return;
    }
    
    showLoading();
    const startTime = performance.now();
    
    try {
        const intensity = document.getElementById('moodIntensity').value / 100;
        
        const response = await fetch(`${API_BASE_URL}/mood-grading`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                image: originalImage.split(',')[1],
                target_mood: selectedMood,
                intensity: intensity,
                request_id: generateRequestId()
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentImage = result.data.graded_image;
            displayImage(currentImage);
            
            const gradingResult = result.data.mood_grading_result;
            showSuccess(`Mood grading applied - Impact: +${Math.round(gradingResult.emotional_impact_increase)}%`);
        } else {
            showError(result.error || 'Failed to apply mood grading');
        }
        
        updateProcessingTime(performance.now() - startTime);
    } catch (error) {
        console.error('Error applying mood grading:', error);
        showError('Failed to apply mood grading');
    } finally {
        hideLoading();
    }
}

// Load available LUTs
async function loadAvailableLUTs() {
    try {
        const response = await fetch(`${API_BASE_URL}/luts`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                request_id: generateRequestId()
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            displayLUTs(result.data.available_luts);
        }
    } catch (error) {
        console.error('Error loading LUTs:', error);
    }
}

// Display LUTs in grid
function displayLUTs(luts) {
    const lutGrid = document.getElementById('lutGrid');
    lutGrid.innerHTML = '';
    
    luts.forEach(lut => {
        const lutItem = document.createElement('div');
        lutItem.className = 'lut-item';
        lutItem.dataset.lutName = lut.name;
        lutItem.onclick = () => selectLUT(lutItem);
        
        lutItem.innerHTML = `
            <div class="lut-preview" style="background: ${getLUTPreviewColor(lut)}"></div>
            <div class="lut-name">${lut.name}</div>
        `;
        
        lutGrid.appendChild(lutItem);
    });
}

// Get LUT preview color based on style
function getLUTPreviewColor(lut) {
    const styleColors = {
        cinematic: 'linear-gradient(45deg, #1a2f4b 0%, #8b5cf6 100%)',
        vintage: 'linear-gradient(45deg, #8b6f47 0%, #d4a574 100%)',
        modern: 'linear-gradient(45deg, #8b5cf6 0%, #ec4899 100%)',
        cool: 'linear-gradient(45deg, #3b82f6 0%, #06b6d4 100%)',
        warm: 'linear-gradient(45deg, #f59e0b 0%, #ef4444 100%)'
    };
    
    return styleColors[lut.style] || styleColors.modern;
}

// Select LUT
function selectLUT(lutItem) {
    // Update selection
    document.querySelectorAll('.lut-item').forEach(el => {
        el.classList.remove('selected');
    });
    lutItem.classList.add('selected');
    
    selectedLUT = lutItem.dataset.lutName;
}

// Filter LUTs by category
async function filterLUTs() {
    const category = document.getElementById('lutCategory').value;
    
    try {
        const response = await fetch(`${API_BASE_URL}/luts`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                category: category === 'all' ? null : category,
                request_id: generateRequestId()
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            displayLUTs(result.data.available_luts);
        }
    } catch (error) {
        console.error('Error filtering LUTs:', error);
    }
}

// Apply selected LUT
async function applySelectedLUT() {
    if (!currentImage) {
        showError('Please upload an image first');
        return;
    }
    
    if (!selectedLUT) {
        showError('Please select a LUT');
        return;
    }
    
    showLoading();
    const startTime = performance.now();
    
    try {
        const strength = document.getElementById('lutStrength').value / 100;
        
        const response = await fetch(`${API_BASE_URL}/apply-lut`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                image: originalImage.split(',')[1],
                lut_name: selectedLUT,
                strength: strength,
                request_id: generateRequestId()
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentImage = result.data.processed_image;
            displayImage(currentImage);
            showSuccess(`LUT "${selectedLUT}" applied`);
        } else {
            showError(result.error || 'Failed to apply LUT');
        }
        
        updateProcessingTime(performance.now() - startTime);
    } catch (error) {
        console.error('Error applying LUT:', error);
        showError('Failed to apply LUT');
    } finally {
        hideLoading();
    }
}

// Handle platform selection
function handlePlatformSelection(e) {
    const option = e.currentTarget;
    
    // Update selection
    document.querySelectorAll('.platform-option').forEach(el => {
        el.classList.remove('selected');
    });
    option.classList.add('selected');
    
    selectedPlatform = option.dataset.platform;
}

// Optimize for selected platform
async function optimizeForPlatform() {
    if (!currentImage) {
        showError('Please upload an image first');
        return;
    }
    
    if (!selectedPlatform) {
        showError('Please select a platform');
        return;
    }
    
    showLoading();
    const startTime = performance.now();
    
    try {
        const contentType = document.getElementById('contentType').value;
        
        const response = await fetch(`${API_BASE_URL}/optimize-platform`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                image: originalImage.split(',')[1],
                platform: selectedPlatform,
                content_format: contentType,
                request_id: generateRequestId()
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentImage = result.data.optimized_image;
            displayImage(currentImage);
            
            const optimization = result.data.platform_optimization;
            showSuccess(`Optimized for ${selectedPlatform} - Engagement boost: +${Math.round(optimization.engagement_boost_prediction)}%`);
        } else {
            showError(result.error || 'Failed to optimize for platform');
        }
        
        updateProcessingTime(performance.now() - startTime);
    } catch (error) {
        console.error('Error optimizing for platform:', error);
        showError('Failed to optimize for platform');
    } finally {
        hideLoading();
    }
}

// Check brand consistency
async function checkBrandConsistency() {
    if (!currentImage) {
        showError('Please upload an image first');
        return;
    }
    
    // This would typically check against brand guidelines
    showInfo('Brand consistency check - Feature coming soon');
}

// Export image
function exportImage() {
    if (!currentImage) {
        showError('No image to export');
        return;
    }
    
    const format = document.getElementById('exportFormat').value;
    
    // Create download link
    const link = document.createElement('a');
    link.download = `auriel-ai-graded-${Date.now()}.${format}`;
    link.href = currentImage;
    link.click();
    
    showSuccess('Image exported successfully');
}

// Switch tabs
function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.remove('active');
    });
    event.target.classList.add('active');
    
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

function showLoading() {
    // Could implement a loading overlay
    updateStatusMessage('Processing...');
}

function hideLoading() {
    updateStatusMessage('Ready');
}

function showSuccess(message) {
    updateStatusMessage(message);
    // Could also show a toast notification
}

function showError(message) {
    updateStatusMessage(`Error: ${message}`);
    console.error(message);
}

function showInfo(message) {
    updateStatusMessage(message);
}

function updateStatusMessage(message) {
    const statusBar = document.querySelector('.status-bar .status-item span');
    if (statusBar) {
        statusBar.textContent = message;
    }
}

function updateProcessingTime(time) {
    const processingTimeEl = document.getElementById('processingTime');
    if (processingTimeEl) {
        processingTimeEl.textContent = `Processing time: ${Math.round(time)}ms`;
    }
}

function updateAdjustmentsFromAPI(apiAdjustments) {
    // Map API adjustments to UI controls
    const mappings = {
        exposure: 'exposure_adjustment',
        brightness: 'brightness_adjustment',
        contrast: 'contrast_adjustment',
        saturation: 'saturation_adjustment',
        temperature: 'temperature_adjustment'
    };
    
    Object.entries(mappings).forEach(([uiKey, apiKey]) => {
        if (apiAdjustments[apiKey] !== undefined) {
            adjustments[uiKey] = apiAdjustments[apiKey];
            const input = document.getElementById(uiKey);
            if (input) {
                input.value = apiAdjustments[apiKey];
                const valueDisplay = input.nextElementSibling;
                updateRangeValue(input, valueDisplay);
            }
        }
    });
}

// Mock API for development (remove when backend is ready)
if (window.location.hostname === 'localhost' && !API_BASE_URL.includes('8000')) {
    console.log('Using mock API for development');
    
    // Override fetch for mock responses
    const originalFetch = window.fetch;
    window.fetch = function(url, options) {
        if (url.includes('/api/color-grading')) {
            return mockAPIResponse(url, options);
        }
        return originalFetch(url, options);
    };
}

async function mockAPIResponse(url, options) {
    // Simulate network delay
    await new Promise(resolve => setTimeout(resolve, 500));
    
    const endpoint = url.split('/').pop();
    
    const mockResponses = {
        'analyze': {
            success: true,
            data: {
                color_analysis: {
                    dominant_colors: [[139, 92, 246], [34, 197, 94]],
                    brightness: 0.5,
                    contrast: 0.7,
                    saturation: 0.6,
                    mood_scores: { happy: 0.8, energetic: 0.6 }
                }
            }
        },
        'auto-correct': {
            success: true,
            data: {
                corrected_image: 'data:image/jpeg;base64,/9j/4AAQSkZJRg...',
                auto_correction: {
                    adjustments: {
                        exposure: 0.2,
                        brightness: 10,
                        contrast: 5,
                        saturation: 15
                    }
                }
            }
        },
        'luts': {
            success: true,
            data: {
                available_luts: [
                    { name: 'Cinematic Blue', category: 'cinematic', style: 'cinematic' },
                    { name: 'Vintage Film', category: 'vintage', style: 'vintage' },
                    { name: 'Modern Pop', category: 'modern', style: 'modern' },
                    { name: 'TikTok Vibrant', category: 'platform_optimized', style: 'modern' },
                    { name: 'Instagram Warm', category: 'platform_optimized', style: 'warm' }
                ]
            }
        }
    };
    
    return {
        json: async () => mockResponses[endpoint] || { success: false, error: 'Mock endpoint not found' }
    };
}
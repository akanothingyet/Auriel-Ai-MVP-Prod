/**
 * Video Quality Assessment Dashboard JavaScript
 * Advanced interactive dashboard for comprehensive video quality analysis
 */

// Global state
let currentAnalysis = null;
let charts = {};

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
});

function initializeDashboard() {
    // Initialize Lucide icons
    lucide.createIcons();
    
    // Setup tab navigation
    setupTabNavigation();
    
    // Setup sidebar navigation
    setupSidebarNavigation();
    
    // Initialize charts
    initializeCharts();
    
    console.log('Video Quality Assessment Dashboard initialized');
}

function setupTabNavigation() {
    const tabButtons = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    
    tabButtons.forEach(button => {
        button.addEventListener('click', function() {
            const targetTab = this.dataset.tab;
            
            // Update button states
            tabButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            
            // Update content visibility
            tabContents.forEach(content => {
                content.classList.remove('active');
                if (content.id === targetTab) {
                    content.classList.add('active');
                }
            });
            
            // Update chart on tab change
            if (charts[targetTab]) {
                setTimeout(() => charts[targetTab].resize(), 100);
            }
        });
    });
}

function setupSidebarNavigation() {
    const navLinks = document.querySelectorAll('.nav-link');
    
    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            
            const targetTab = this.dataset.tab;
            
            // Update nav states
            navLinks.forEach(nav => nav.classList.remove('active'));
            this.classList.add('active');
            
            // Trigger tab change
            const tabButton = document.querySelector(`[data-tab="${targetTab}"].tab-btn`);
            if (tabButton) {
                tabButton.click();
            }
        });
    });
}

function handleFileUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    // Validate file type
    if (!file.type.startsWith('video/')) {
        alert('Please select a valid video file');
        return;
    }
    
    // Show loading state
    showLoading();
    
    // Hide upload section and show tabs
    document.getElementById('uploadSection').style.display = 'none';
    document.getElementById('tabNav').style.display = 'flex';
    
    // Simulate video analysis (in real implementation, this would call the Python backend)
    setTimeout(() => {
        analyzeVideo(file);
    }, 1000);
}

function analyzeVideo(file) {
    // Simulate comprehensive video analysis
    const analysisResults = generateMockAnalysisResults(file);
    
    // Update dashboard with results
    updateDashboard(analysisResults);
    
    // Hide loading
    hideLoading();
    
    console.log('Video analysis completed:', analysisResults);
}

function generateMockAnalysisResults(file) {
    // Generate realistic mock data for demonstration
    const baseQuality = 0.7 + Math.random() * 0.25; // 0.7-0.95
    const vmafBase = 60 + Math.random() * 35; // 60-95
    
    return {
        overview: {
            overallScore: baseQuality,
            vmafScore: vmafBase,
            psnrScore: 25 + Math.random() * 15, // 25-40 dB
            fileSize: Math.round(file.size / (1024 * 1024) * 100) / 100 // MB
        },
        vmaf: {
            mean: vmafBase,
            harmonicMean: vmafBase * 0.95,
            classification: getQualityClassification(vmafBase),
            timeline: generateTimelineData(50, vmafBase, 10),
            percentiles: {
                p1: vmafBase * 0.8,
                p5: vmafBase * 0.85,
                p25: vmafBase * 0.92,
                p50: vmafBase,
                p75: vmafBase * 1.05,
                p95: vmafBase * 1.1,
                p99: vmafBase * 1.15
            }
        },
        psnr: {
            overall: 25 + Math.random() * 15,
            channels: {
                R: 25 + Math.random() * 15,
                G: 25 + Math.random() * 15,
                B: 25 + Math.random() * 15
            },
            timeline: generateTimelineData(50, 30, 5),
            temporalConsistency: 0.8 + Math.random() * 0.15
        },
        perceptual: {
            ssim: baseQuality,
            msssim: baseQuality * 0.95,
            vif: baseQuality * 0.9,
            phash: baseQuality * 0.98,
            humanVisionScores: {
                luminancePerception: baseQuality,
                colorPerception: baseQuality * 0.92,
                spatialFrequencyResponse: baseQuality * 0.88,
                contrastSensitivity: baseQuality * 0.95,
                overallHvsScore: baseQuality * 0.94
            }
        },
        artifacts: {
            total: Math.floor(Math.random() * 15),
            density: Math.random() * 5,
            qualityImpact: Math.random() * 0.3,
            distribution: {
                blocking: Math.floor(Math.random() * 5),
                ringing: Math.floor(Math.random() * 3),
                blur: Math.floor(Math.random() * 2),
                noise: Math.floor(Math.random() * 4),
                mosquitoNoise: Math.floor(Math.random() * 2),
                colorBleeding: Math.floor(Math.random() * 2),
                banding: Math.floor(Math.random() * 1),
                aliasing: Math.floor(Math.random() * 1)
            },
            list: generateArtifactList()
        },
        compression: {
            ratio: 5 + Math.random() * 20, // 5:1 to 25:1
            bitrate: Math.round((file.size * 8) / (60 * 1000)), // Estimate bitrate in kbps
            efficiency: baseQuality / (file.size / (1024 * 1024)),
            optimalSetting: Math.round(18 + Math.random() * 10),
            rateDistortion: generateRateDistortionCurve()
        },
        recommendations: generateRecommendations(baseQuality)
    };
}

function generateTimelineData(points, base, variance) {
    const data = [];
    for (let i = 0; i < points; i++) {
        const value = base + (Math.random() - 0.5) * variance;
        data.push({
            x: i,
            y: Math.max(0, value)
        });
    }
    return data;
}

function generateArtifactList() {
    const artifacts = [
        { type: 'Blocking', severity: 'Low', description: 'Minor DCT blocking in high motion scenes' },
        { type: 'Blur', severity: 'Medium', description: 'Slight blur detected in background regions' },
        { type: 'Noise', severity: 'Low', description: 'Low-level noise in dark areas' }
    ];
    
    return artifacts.slice(0, Math.floor(Math.random() * artifacts.length) + 1);
}

function generateRateDistortionCurve() {
    const points = [];
    for (let bitrate = 1000; bitrate <= 10000; bitrate += 1000) {
        const quality = Math.min(100, 20 + Math.log(bitrate / 1000) * 25 + Math.random() * 10);
        points.push({ bitrate, quality });
    }
    return points;
}

function generateRecommendations(baseQuality) {
    const recommendations = [
        'Current video quality is acceptable for most viewing scenarios',
        'Consider slight bitrate increase for improved detail preservation',
        'Compression settings appear well-optimized for file size constraints',
        'No critical quality issues detected'
    ];
    
    if (baseQuality < 0.7) {
        recommendations.unshift('Quality below recommended threshold - consider reprocessing with higher bitrate');
    }
    
    return recommendations;
}

function getQualityClassification(vmafScore) {
    if (vmafScore >= 95) return 'Excellent';
    if (vmafScore >= 85) return 'Very Good';
    if (vmafScore >= 70) return 'Good';
    if (vmafScore >= 50) return 'Fair';
    return 'Poor';
}

function updateDashboard(results) {
    currentAnalysis = results;
    
    // Update overview metrics
    updateOverviewMetrics(results);
    
    // Update VMAF analysis
    updateVMAFAnalysis(results);
    
    // Update PSNR analysis
    updatePSNRAnalysis(results);
    
    // Update perceptual analysis
    updatePerceptualAnalysis(results);
    
    // Update artifact analysis
    updateArtifactAnalysis(results);
    
    // Update compression analysis
    updateCompressionAnalysis(results);
    
    // Update recommendations
    updateRecommendations(results);
    
    // Update charts
    updateCharts(results);
}

function updateOverviewMetrics(results) {
    // Update metric values
    document.getElementById('overallScore').textContent = (results.overview.overallScore * 100).toFixed(1) + '%';
    document.getElementById('vmafScore').textContent = results.overview.vmafScore.toFixed(1);
    document.getElementById('psnrScore').textContent = results.overview.psnrScore.toFixed(1) + ' dB';
    document.getElementById('fileSize').textContent = results.overview.fileSize.toFixed(1) + ' MB';
    
    // Update quality status
    const qualityStatus = document.getElementById('qualityStatus');
    const score = results.overview.overallScore;
    
    qualityStatus.style.display = 'inline-flex';
    
    if (score >= 0.9) {
        qualityStatus.className = 'quality-status quality-excellent';
        qualityStatus.innerHTML = '<i data-lucide="check-circle"></i>Excellent Quality';
    } else if (score >= 0.7) {
        qualityStatus.className = 'quality-status quality-good';
        qualityStatus.innerHTML = '<i data-lucide="check"></i>Good Quality';
    } else if (score >= 0.5) {
        qualityStatus.className = 'quality-status quality-fair';
        qualityStatus.innerHTML = '<i data-lucide="alert-circle"></i>Fair Quality';
    } else {
        qualityStatus.className = 'quality-status quality-poor';
        qualityStatus.innerHTML = '<i data-lucide="x-circle"></i>Poor Quality';
    }
    
    // Recreate icons
    lucide.createIcons();
}

function updateVMAFAnalysis(results) {
    document.getElementById('vmafMean').textContent = results.vmaf.mean.toFixed(1);
    document.getElementById('vmafHarmonic').textContent = results.vmaf.harmonicMean.toFixed(1);
    document.getElementById('vmafClassification').textContent = results.vmaf.classification;
}

function updatePSNRAnalysis(results) {
    document.getElementById('psnrOverall').textContent = results.psnr.overall.toFixed(1);
    document.getElementById('psnrRed').textContent = results.psnr.channels.R.toFixed(1);
    document.getElementById('psnrGreen').textContent = results.psnr.channels.G.toFixed(1);
    document.getElementById('psnrBlue').textContent = results.psnr.channels.B.toFixed(1);
}

function updatePerceptualAnalysis(results) {
    document.getElementById('ssimScore').textContent = results.perceptual.ssim.toFixed(3);
    document.getElementById('msssimScore').textContent = results.perceptual.msssim.toFixed(3);
    document.getElementById('vifScore').textContent = results.perceptual.vif.toFixed(3);
    document.getElementById('phashScore').textContent = results.perceptual.phash.toFixed(3);
}

function updateArtifactAnalysis(results) {
    document.getElementById('totalArtifacts').textContent = results.artifacts.total;
    document.getElementById('artifactDensity').textContent = results.artifacts.density.toFixed(2);
    document.getElementById('qualityImpact').textContent = (results.artifacts.qualityImpact * 100).toFixed(1) + '%';
    
    // Update artifact list
    const artifactList = document.getElementById('artifactList');
    artifactList.innerHTML = '';
    
    results.artifacts.list.forEach(artifact => {
        const item = document.createElement('div');
        item.className = 'artifact-item';
        
        const severityClass = `severity-${artifact.severity.toLowerCase()}`;
        
        item.innerHTML = `
            <div class="artifact-info">
                <div class="severity-indicator ${severityClass}"></div>
                <div>
                    <div class="artifact-type">${artifact.type}</div>
                    <div class="artifact-description">${artifact.description}</div>
                </div>
            </div>
            <div class="quality-status quality-${artifact.severity.toLowerCase()}">
                ${artifact.severity}
            </div>
        `;
        
        artifactList.appendChild(item);
    });
}

function updateCompressionAnalysis(results) {
    document.getElementById('compressionRatio').textContent = results.compression.ratio.toFixed(1) + ':1';
    document.getElementById('bitrate').textContent = results.compression.bitrate.toFixed(0);
    document.getElementById('efficiencyScore').textContent = results.compression.efficiency.toFixed(2);
    document.getElementById('optimalSetting').textContent = results.compression.optimalSetting;
}

function updateRecommendations(results) {
    const recommendationsList = document.getElementById('recommendationsList');
    recommendationsList.innerHTML = '';
    
    results.recommendations.forEach(recommendation => {
        const item = document.createElement('div');
        item.className = 'recommendation-item';
        
        item.innerHTML = `
            <i data-lucide="arrow-right" class="recommendation-icon"></i>
            <div>${recommendation}</div>
        `;
        
        recommendationsList.appendChild(item);
    });
    
    // Recreate icons
    lucide.createIcons();
}

function initializeCharts() {
    // Chart.js default configuration
    Chart.defaults.color = '#B0B0B0';
    Chart.defaults.borderColor = '#333333';
    Chart.defaults.backgroundColor = 'rgba(139, 92, 246, 0.1)';
    
    const chartOptions = {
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
                grid: {
                    color: '#333333'
                },
                ticks: {
                    color: '#B0B0B0'
                }
            },
            y: {
                grid: {
                    color: '#333333'
                },
                ticks: {
                    color: '#B0B0B0'
                }
            }
        }
    };
    
    // Initialize overview chart
    const overviewCtx = document.getElementById('overviewChart').getContext('2d');
    charts.overview = new Chart(overviewCtx, {
        type: 'radar',
        data: {
            labels: ['VMAF', 'PSNR', 'SSIM', 'VIF', 'Efficiency'],
            datasets: [{
                label: 'Quality Metrics',
                data: [0, 0, 0, 0, 0],
                borderColor: 'rgba(139, 92, 246, 1)',
                backgroundColor: 'rgba(139, 92, 246, 0.1)',
                borderWidth: 2
            }]
        },
        options: {
            ...chartOptions,
            scales: {
                r: {
                    beginAtZero: true,
                    max: 100,
                    grid: {
                        color: '#333333'
                    },
                    ticks: {
                        color: '#B0B0B0'
                    }
                }
            }
        }
    });
    
    // Initialize VMAF timeline chart
    const vmafCtx = document.getElementById('vmafChart').getContext('2d');
    charts.vmaf = new Chart(vmafCtx, {
        type: 'line',
        data: {
            datasets: [{
                label: 'VMAF Score',
                data: [],
                borderColor: 'rgba(139, 92, 246, 1)',
                backgroundColor: 'rgba(139, 92, 246, 0.1)',
                borderWidth: 2,
                fill: true
            }]
        },
        options: {
            ...chartOptions,
            scales: {
                ...chartOptions.scales,
                y: {
                    ...chartOptions.scales.y,
                    min: 0,
                    max: 100
                }
            }
        }
    });
    
    // Initialize PSNR chart
    const psnrCtx = document.getElementById('psnrChart').getContext('2d');
    charts.psnr = new Chart(psnrCtx, {
        type: 'line',
        data: {
            datasets: [{
                label: 'PSNR',
                data: [],
                borderColor: 'rgba(34, 197, 94, 1)',
                backgroundColor: 'rgba(34, 197, 94, 0.1)',
                borderWidth: 2,
                fill: true
            }]
        },
        options: chartOptions
    });
    
    // Initialize perceptual chart
    const perceptualCtx = document.getElementById('perceptualChart').getContext('2d');
    charts.perceptual = new Chart(perceptualCtx, {
        type: 'bar',
        data: {
            labels: ['Luminance', 'Color', 'Spatial Freq', 'Contrast'],
            datasets: [{
                label: 'Human Vision Scores',
                data: [0, 0, 0, 0],
                backgroundColor: [
                    'rgba(139, 92, 246, 0.8)',
                    'rgba(34, 197, 94, 0.8)',
                    'rgba(245, 158, 11, 0.8)',
                    'rgba(239, 68, 68, 0.8)'
                ]
            }]
        },
        options: {
            ...chartOptions,
            scales: {
                ...chartOptions.scales,
                y: {
                    ...chartOptions.scales.y,
                    min: 0,
                    max: 1
                }
            }
        }
    });
    
    // Initialize artifact distribution chart
    const artifactCtx = document.getElementById('artifactChart').getContext('2d');
    charts.artifacts = new Chart(artifactCtx, {
        type: 'doughnut',
        data: {
            labels: ['Blocking', 'Ringing', 'Blur', 'Noise', 'Other'],
            datasets: [{
                data: [0, 0, 0, 0, 0],
                backgroundColor: [
                    'rgba(239, 68, 68, 0.8)',
                    'rgba(245, 158, 11, 0.8)',
                    'rgba(59, 130, 246, 0.8)',
                    'rgba(34, 197, 94, 0.8)',
                    'rgba(139, 92, 246, 0.8)'
                ]
            }]
        },
        options: {
            ...chartOptions,
            plugins: {
                legend: {
                    position: 'right',
                    labels: {
                        color: '#B0B0B0'
                    }
                }
            }
        }
    });
    
    // Initialize compression chart
    const compressionCtx = document.getElementById('compressionChart').getContext('2d');
    charts.compression = new Chart(compressionCtx, {
        type: 'scatter',
        data: {
            datasets: [{
                label: 'Rate-Distortion',
                data: [],
                borderColor: 'rgba(139, 92, 246, 1)',
                backgroundColor: 'rgba(139, 92, 246, 0.6)',
                pointRadius: 5
            }]
        },
        options: {
            ...chartOptions,
            scales: {
                x: {
                    ...chartOptions.scales.x,
                    title: {
                        display: true,
                        text: 'Bitrate (kbps)',
                        color: '#B0B0B0'
                    }
                },
                y: {
                    ...chartOptions.scales.y,
                    title: {
                        display: true,
                        text: 'Quality Score',
                        color: '#B0B0B0'
                    }
                }
            }
        }
    });
}

function updateCharts(results) {
    // Update overview radar chart
    charts.overview.data.datasets[0].data = [
        results.vmaf.mean,
        results.psnr.overall * 2.5, // Scale for radar visibility
        results.perceptual.ssim * 100,
        results.perceptual.vif * 100,
        Math.min(100, results.compression.efficiency * 20)
    ];
    charts.overview.update();
    
    // Update VMAF timeline
    charts.vmaf.data.datasets[0].data = results.vmaf.timeline;
    charts.vmaf.update();
    
    // Update PSNR timeline
    charts.psnr.data.datasets[0].data = results.psnr.timeline;
    charts.psnr.update();
    
    // Update perceptual scores
    const hvs = results.perceptual.humanVisionScores;
    charts.perceptual.data.datasets[0].data = [
        hvs.luminancePerception,
        hvs.colorPerception,
        hvs.spatialFrequencyResponse,
        hvs.contrastSensitivity
    ];
    charts.perceptual.update();
    
    // Update artifact distribution
    const artifacts = results.artifacts.distribution;
    charts.artifacts.data.datasets[0].data = [
        artifacts.blocking,
        artifacts.ringing,
        artifacts.blur,
        artifacts.noise,
        artifacts.mosquitoNoise + artifacts.colorBleeding + artifacts.banding + artifacts.aliasing
    ];
    charts.artifacts.update();
    
    // Update rate-distortion curve
    charts.compression.data.datasets[0].data = results.compression.rateDistortion.map(point => ({
        x: point.bitrate,
        y: point.quality
    }));
    charts.compression.update();
}

function showLoading() {
    document.getElementById('loadingOverlay').style.display = 'flex';
}

function hideLoading() {
    document.getElementById('loadingOverlay').style.display = 'none';
}

// Export analysis results
function exportResults() {
    if (!currentAnalysis) {
        alert('No analysis results to export');
        return;
    }
    
    const dataStr = JSON.stringify(currentAnalysis, null, 2);
    const dataBlob = new Blob([dataStr], {type: 'application/json'});
    
    const link = document.createElement('a');
    link.href = URL.createObjectURL(dataBlob);
    link.download = 'video_quality_analysis.json';
    link.click();
}

// Keyboard shortcuts
document.addEventListener('keydown', function(e) {
    if (e.ctrlKey || e.metaKey) {
        switch (e.key) {
            case 'o':
                e.preventDefault();
                document.getElementById('fileInput').click();
                break;
            case 's':
                e.preventDefault();
                exportResults();
                break;
        }
    }
});
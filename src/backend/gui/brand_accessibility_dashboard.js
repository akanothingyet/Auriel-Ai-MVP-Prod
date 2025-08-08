/**
 * Brand Consistency & Accessibility Dashboard
 * Claude #5 - Checkpoint 8.4: Interactive dashboard for brand and accessibility management
 */

class BrandAccessibilityDashboard {
    constructor() {
        this.currentTab = 'overview';
        this.analysisData = null;
        this.charts = {};
        this.isLoading = false;
        
        // Mock data for demonstration
        this.mockData = this.generateMockData();
        
        this.bindEvents();
        this.initializeCharts();
    }

    static init() {
        return new BrandAccessibilityDashboard();
    }

    bindEvents() {
        // Tab switching
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                this.switchTab(e.target.getAttribute('data-tab'));
            });
        });

        // Refresh button
        document.getElementById('refreshBtn')?.addEventListener('click', () => {
            this.refreshAnalysis();
        });

        // Export button
        document.getElementById('exportBtn')?.addEventListener('click', () => {
            this.exportReport();
        });

        // Responsive handling
        window.addEventListener('resize', () => {
            this.handleResize();
        });
    }

    switchTab(tabName) {
        // Update active tab button
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.classList.remove('tab-active');
            btn.classList.add('tab-inactive');
        });
        
        document.querySelector(`[data-tab="${tabName}"]`).classList.remove('tab-inactive');
        document.querySelector(`[data-tab="${tabName}"]`).classList.add('tab-active');

        // Show/hide tab content
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.add('hidden');
        });
        
        document.getElementById(tabName)?.classList.remove('hidden');
        
        this.currentTab = tabName;
        
        // Load tab-specific content
        this.loadTabContent(tabName);
    }

    async loadTabContent(tabName) {
        switch (tabName) {
            case 'overview':
                this.loadOverviewData();
                break;
            case 'brand-compliance':
                this.loadBrandComplianceData();
                break;
            case 'accessibility':
                this.loadAccessibilityData();
                break;
            case 'sign-language':
                this.loadSignLanguageData();
                break;
            case 'visual-consistency':
                this.loadVisualConsistencyData();
                break;
        }
    }

    generateMockData() {
        return {
            overall: {
                compliance_score: 87,
                brand_score: 92,
                accessibility_score: 78,
                sign_language_score: 65
            },
            brand_compliance: {
                guideline_score: 94,
                visual_consistency: 89,
                brand_voice: 91,
                color_analysis: {
                    brand_colors_used: 85,
                    prohibited_colors: 2,
                    color_harmony: 92
                },
                issues: [
                    {
                        type: 'color_violation',
                        severity: 'medium',
                        description: 'Prohibited red color detected in frame 150',
                        recommendation: 'Replace with approved brand colors'
                    },
                    {
                        type: 'logo_size',
                        severity: 'low',
                        description: 'Logo appears too small in some frames',
                        recommendation: 'Increase logo size to meet minimum requirements'
                    }
                ]
            },
            accessibility: {
                wcag_levels: {
                    a: { score: 95, status: 'pass' },
                    aa: { score: 82, status: 'partial' },
                    aaa: { score: 45, status: 'fail' }
                },
                overall_level: 'AA',
                principles: {
                    perceivable: 85,
                    operable: 78,
                    understandable: 90,
                    robust: 72
                },
                features: {
                    captions: { available: true, quality: 88 },
                    audio_description: { available: false, quality: 0 },
                    color_contrast: { passing: 78, total: 100 },
                    sign_language: { detected: true, quality: 65 }
                }
            },
            sign_language: {
                detection_rate: 68,
                quality_score: 75,
                hoh_optimization: 62,
                segments: [
                    {
                        start_time: 0,
                        end_time: 30,
                        confidence: 0.85,
                        sign_type: 'ASL',
                        quality: 'high'
                    },
                    {
                        start_time: 45,
                        end_time: 90,
                        confidence: 0.72,
                        sign_type: 'ASL',
                        quality: 'medium'
                    }
                ]
            },
            visual_consistency: {
                color_consistency: 91,
                logo_consistency: 87,
                font_consistency: 84,
                layout_consistency: 89,
                issues: [
                    {
                        type: 'color_variation',
                        frame: 75,
                        description: 'Sudden color palette change detected'
                    }
                ]
            },
            critical_issues: [
                {
                    type: 'accessibility',
                    severity: 'critical',
                    title: 'Missing audio descriptions',
                    description: 'Video content lacks audio descriptions for visual elements',
                    recommendation: 'Add comprehensive audio descriptions'
                },
                {
                    type: 'brand',
                    severity: 'high',
                    title: 'Prohibited color usage',
                    description: 'Red color detected which is not in approved brand palette',
                    recommendation: 'Replace with approved violet theme colors'
                }
            ],
            recommendations: [
                'Add audio descriptions for all visual content',
                'Improve color contrast ratios to meet AAA standards',
                'Enhance sign language visibility and consistency',
                'Standardize font usage across all content',
                'Replace prohibited colors with brand-approved alternatives'
            ]
        };
    }

    loadOverviewData() {
        const data = this.mockData;
        
        // Update overview cards
        this.updateCard('overallScore', data.overall.compliance_score + '%');
        this.updateProgressBar('overallProgress', data.overall.compliance_score);
        
        this.updateCard('brandScore', data.overall.brand_score + '%');
        this.updateProgressBar('brandProgress', data.overall.brand_score);
        
        this.updateCard('accessibilityScore', data.overall.accessibility_score + '%');
        this.updateProgressBar('accessibilityProgress', data.overall.accessibility_score);
        
        this.updateCard('signLanguageScore', data.overall.sign_language_score + '%');
        this.updateProgressBar('signLanguageProgress', data.overall.sign_language_score);

        // Update compliance summary chart
        this.updateComplianceChart(data);
        
        // Update issues chart
        this.updateIssuesChart(data);
        
        // Update critical issues list
        this.updateCriticalIssues(data.critical_issues);
        
        // Update recommendations
        this.updateRecommendations(data.recommendations);
    }

    loadBrandComplianceData() {
        const data = this.mockData.brand_compliance;
        
        // Update brand compliance scores
        this.updateCard('brandGuidelineScore', data.guideline_score + '%');
        this.updateProgressBar('brandGuidelineProgress', data.guideline_score);
        
        this.updateCard('visualConsistencyScore', data.visual_consistency + '%');
        this.updateProgressBar('visualConsistencyProgress', data.visual_consistency);
        
        this.updateCard('brandVoiceScore', data.brand_voice + '%');
        this.updateProgressBar('brandVoiceProgress', data.brand_voice);

        // Update color analysis
        this.updateColorAnalysis(data.color_analysis);
        
        // Update brand issues
        this.updateBrandIssues(data.issues);
    }

    loadAccessibilityData() {
        const data = this.mockData.accessibility;
        
        // Update WCAG levels
        this.updateCard('wcagLevelA', data.wcag_levels.a.score + '%');
        this.updateProgressBar('wcagLevelAProgress', data.wcag_levels.a.score);
        
        this.updateCard('wcagLevelAA', data.wcag_levels.aa.score + '%');
        this.updateProgressBar('wcagLevelAAProgress', data.wcag_levels.aa.score);
        
        this.updateCard('wcagLevelAAA', data.wcag_levels.aaa.score + '%');
        this.updateProgressBar('wcagLevelAAAProgress', data.wcag_levels.aaa.score);
        
        this.updateCard('wcagOverallLevel', data.overall_level);

        // Update WCAG principles chart
        this.updateWCAGPrinciplesChart(data.principles);
        
        // Update accessibility features
        this.updateAccessibilityFeatures(data.features);
    }

    loadSignLanguageData() {
        const data = this.mockData.sign_language;
        
        // Update sign language scores
        this.updateCard('signDetectionRate', data.detection_rate + '%');
        this.updateProgressBar('signDetectionProgress', data.detection_rate);
        
        this.updateCard('signQualityScore', data.quality_score + '%');
        this.updateProgressBar('signQualityProgress', data.quality_score);
        
        this.updateCard('hohOptimizationScore', data.hoh_optimization + '%');
        this.updateProgressBar('hohOptimizationProgress', data.hoh_optimization);

        // Update sign language timeline chart
        this.updateSignLanguageTimelineChart(data);
        
        // Update sign language segments
        this.updateSignLanguageSegments(data.segments);
    }

    loadVisualConsistencyData() {
        const data = this.mockData.visual_consistency;
        
        // Update consistency scores
        this.updateCard('colorConsistency', data.color_consistency + '%');
        this.updateProgressBar('colorConsistencyProgress', data.color_consistency);
        
        this.updateCard('logoConsistency', data.logo_consistency + '%');
        this.updateProgressBar('logoConsistencyProgress', data.logo_consistency);
        
        this.updateCard('fontConsistency', data.font_consistency + '%');
        this.updateProgressBar('fontConsistencyProgress', data.font_consistency);
        
        this.updateCard('layoutConsistency', data.layout_consistency + '%');
        this.updateProgressBar('layoutConsistencyProgress', data.layout_consistency);

        // Update visual elements chart
        this.updateVisualElementsChart(data);
        
        // Update consistency issues
        this.updateConsistencyIssues(data.issues);
    }

    updateCard(elementId, value) {
        const element = document.getElementById(elementId);
        if (element) {
            element.textContent = value;
            element.classList.add('fade-in');
        }
    }

    updateProgressBar(elementId, percentage) {
        const element = document.getElementById(elementId);
        if (element) {
            element.style.width = percentage + '%';
            
            // Add color coding based on score
            element.classList.remove('progress-critical');
            if (percentage < 60) {
                element.classList.add('progress-critical');
            }
        }
    }

    initializeCharts() {
        // Set default Chart.js configuration for dark theme
        Chart.defaults.color = '#B0B0B0';
        Chart.defaults.backgroundColor = 'hsl(262.1, 83.3%, 57.8%)';
    }

    updateComplianceChart(data) {
        const ctx = document.getElementById('complianceChart');
        if (!ctx) return;

        if (this.charts.compliance) {
            this.charts.compliance.destroy();
        }

        this.charts.compliance = new Chart(ctx, {
            type: 'radar',
            data: {
                labels: ['Brand Guidelines', 'Visual Consistency', 'Accessibility', 'Sign Language', 'Overall Quality'],
                datasets: [{
                    label: 'Current Score',
                    data: [
                        data.brand_compliance?.guideline_score || 85,
                        data.visual_consistency?.color_consistency || 87,
                        data.overall.accessibility_score,
                        data.overall.sign_language_score,
                        data.overall.compliance_score
                    ],
                    backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.2)',
                    borderColor: 'hsl(262.1, 83.3%, 57.8%)',
                    borderWidth: 2,
                    pointBackgroundColor: 'hsl(262.1, 83.3%, 57.8%)',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2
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
                    r: {
                        min: 0,
                        max: 100,
                        ticks: {
                            stepSize: 20
                        },
                        grid: {
                            color: '#404040'
                        },
                        angleLines: {
                            color: '#404040'
                        }
                    }
                }
            }
        });
    }

    updateIssuesChart(data) {
        const ctx = document.getElementById('issuesChart');
        if (!ctx) return;

        if (this.charts.issues) {
            this.charts.issues.destroy();
        }

        // Count issues by severity
        const issuesCounts = {
            critical: 1,
            high: 2,
            medium: 5,
            low: 3
        };

        this.charts.issues = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Critical', 'High', 'Medium', 'Low'],
                datasets: [{
                    data: [issuesCounts.critical, issuesCounts.high, issuesCounts.medium, issuesCounts.low],
                    backgroundColor: [
                        'hsl(268, 100%, 70%)',
                        'hsl(0, 84%, 60%)',
                        'hsl(45, 93%, 58%)',
                        'hsl(262.1, 83.3%, 57.8%)'
                    ],
                    borderWidth: 2,
                    borderColor: '#1F1F1F'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    }
                }
            }
        });
    }

    updateWCAGPrinciplesChart(principles) {
        const ctx = document.getElementById('wcagPrinciplesChart');
        if (!ctx) return;

        if (this.charts.wcagPrinciples) {
            this.charts.wcagPrinciples.destroy();
        }

        this.charts.wcagPrinciples = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['Perceivable', 'Operable', 'Understandable', 'Robust'],
                datasets: [{
                    label: 'Score',
                    data: [
                        principles.perceivable,
                        principles.operable,
                        principles.understandable,
                        principles.robust
                    ],
                    backgroundColor: 'hsl(262.1, 83.3%, 57.8%)',
                    borderColor: 'hsl(262.1, 83.3%, 47.8%)',
                    borderWidth: 1,
                    borderRadius: 4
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
                    y: {
                        beginAtZero: true,
                        max: 100,
                        grid: {
                            color: '#404040'
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }

    updateSignLanguageTimelineChart(data) {
        const ctx = document.getElementById('signLanguageTimelineChart');
        if (!ctx) return;

        if (this.charts.signLanguageTimeline) {
            this.charts.signLanguageTimeline.destroy();
        }

        // Create timeline data based on segments
        const timelineData = [];
        let currentTime = 0;
        
        for (let i = 0; i < 120; i += 5) { // 2-minute video, 5-second intervals
            const hasSignLanguage = data.segments.some(segment => 
                i >= segment.start_time && i <= segment.end_time
            );
            timelineData.push(hasSignLanguage ? 1 : 0);
        }

        this.charts.signLanguageTimeline = new Chart(ctx, {
            type: 'line',
            data: {
                labels: Array.from({length: 24}, (_, i) => `${i * 5}s`),
                datasets: [{
                    label: 'Sign Language Detected',
                    data: timelineData,
                    backgroundColor: 'hsla(262.1, 83.3%, 57.8%, 0.2)',
                    borderColor: 'hsl(262.1, 83.3%, 57.8%)',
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
                    y: {
                        beginAtZero: true,
                        max: 1,
                        ticks: {
                            stepSize: 1,
                            callback: function(value) {
                                return value === 1 ? 'Detected' : 'Not Detected';
                            }
                        },
                        grid: {
                            color: '#404040'
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }

    updateVisualElementsChart(data) {
        const ctx = document.getElementById('visualElementsChart');
        if (!ctx) return;

        if (this.charts.visualElements) {
            this.charts.visualElements.destroy();
        }

        this.charts.visualElements = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['Colors', 'Logos', 'Fonts', 'Layouts'],
                datasets: [{
                    label: 'Consistency Score',
                    data: [
                        data.color_consistency,
                        data.logo_consistency,
                        data.font_consistency,
                        data.layout_consistency
                    ],
                    backgroundColor: [
                        'hsl(262.1, 83.3%, 57.8%)',
                        'hsl(270, 95%, 75%)',
                        'hsl(252, 95%, 75%)',
                        'hsl(280, 95%, 75%)'
                    ],
                    borderWidth: 1,
                    borderRadius: 4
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
                    y: {
                        beginAtZero: true,
                        max: 100,
                        grid: {
                            color: '#404040'
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }

    updateCriticalIssues(issues) {
        const container = document.getElementById('criticalIssuesList');
        if (!container) return;

        container.innerHTML = '';

        issues.forEach((issue, index) => {
            const issueElement = document.createElement('div');
            issueElement.className = `p-4 border-l-4 ${this.getSeverityClasses(issue.severity)} bg-opacity-10 rounded fade-in`;
            issueElement.style.animationDelay = `${index * 0.1}s`;
            
            issueElement.innerHTML = `
                <div class="flex items-start space-x-3">
                    <div class="flex-shrink-0">
                        <i data-lucide="${this.getSeverityIcon(issue.severity)}" class="w-5 h-5"></i>
                    </div>
                    <div class="flex-1">
                        <h4 class="font-semibold text-sm">${issue.title}</h4>
                        <p class="text-gray-400 text-xs mt-1">${issue.description}</p>
                        <p class="text-violet text-xs mt-2">${issue.recommendation}</p>
                    </div>
                    <span class="text-xs px-2 py-1 rounded ${this.getSeverityClasses(issue.severity)}">${issue.severity}</span>
                </div>
            `;
            
            container.appendChild(issueElement);
        });

        // Re-initialize Lucide icons
        lucide.createIcons();
    }

    updateRecommendations(recommendations) {
        const container = document.getElementById('recommendationsList');
        if (!container) return;

        container.innerHTML = '';

        recommendations.forEach((recommendation, index) => {
            const recElement = document.createElement('div');
            recElement.className = 'p-3 bg-violet bg-opacity-10 border border-violet border-opacity-30 rounded fade-in';
            recElement.style.animationDelay = `${index * 0.1}s`;
            
            recElement.innerHTML = `
                <div class="flex items-start space-x-3">
                    <div class="flex-shrink-0 text-violet">
                        <i data-lucide="lightbulb" class="w-4 h-4"></i>
                    </div>
                    <p class="text-sm flex-1">${recommendation}</p>
                </div>
            `;
            
            container.appendChild(recElement);
        });

        // Re-initialize Lucide icons
        lucide.createIcons();
    }

    updateColorAnalysis(colorData) {
        const container = document.getElementById('colorAnalysis');
        if (!container) return;

        container.innerHTML = `
            <div class="space-y-3">
                <div class="flex justify-between items-center">
                    <span class="text-sm">Brand Colors Used</span>
                    <span class="text-violet font-semibold">${colorData.brand_colors_used}%</span>
                </div>
                <div class="progress-bar h-2">
                    <div class="progress-fill" style="width: ${colorData.brand_colors_used}%"></div>
                </div>
                
                <div class="flex justify-between items-center">
                    <span class="text-sm">Color Harmony Score</span>
                    <span class="text-violet font-semibold">${colorData.color_harmony}%</span>
                </div>
                <div class="progress-bar h-2">
                    <div class="progress-fill" style="width: ${colorData.color_harmony}%"></div>
                </div>
                
                <div class="flex justify-between items-center">
                    <span class="text-sm">Prohibited Colors</span>
                    <span class="text-critical font-semibold">${colorData.prohibited_colors}</span>
                </div>
            </div>
        `;
    }

    updateBrandIssues(issues) {
        const container = document.getElementById('brandIssuesList');
        if (!container) return;

        container.innerHTML = '';

        issues.forEach((issue, index) => {
            const issueElement = document.createElement('div');
            issueElement.className = `p-3 border-l-4 ${this.getSeverityClasses(issue.severity)} bg-opacity-10 rounded fade-in`;
            issueElement.style.animationDelay = `${index * 0.1}s`;
            
            issueElement.innerHTML = `
                <div class="flex items-start space-x-3">
                    <div class="flex-shrink-0">
                        <i data-lucide="${this.getSeverityIcon(issue.severity)}" class="w-4 h-4"></i>
                    </div>
                    <div class="flex-1">
                        <p class="text-sm">${issue.description}</p>
                        <p class="text-violet text-xs mt-1">${issue.recommendation}</p>
                    </div>
                    <span class="text-xs px-2 py-1 rounded ${this.getSeverityClasses(issue.severity)}">${issue.severity}</span>
                </div>
            `;
            
            container.appendChild(issueElement);
        });

        // Re-initialize Lucide icons
        lucide.createIcons();
    }

    updateAccessibilityFeatures(features) {
        const container = document.getElementById('accessibilityFeatures');
        if (!container) return;

        const featureItems = [
            {
                name: 'Captions',
                available: features.captions.available,
                quality: features.captions.quality,
                icon: 'closed-captioning'
            },
            {
                name: 'Audio Description',
                available: features.audio_description.available,
                quality: features.audio_description.quality,
                icon: 'volume-2'
            },
            {
                name: 'Color Contrast',
                available: features.color_contrast.passing > 70,
                quality: features.color_contrast.passing,
                icon: 'contrast'
            },
            {
                name: 'Sign Language',
                available: features.sign_language.detected,
                quality: features.sign_language.quality,
                icon: 'hand'
            }
        ];

        container.innerHTML = '';

        featureItems.forEach((feature, index) => {
            const featureElement = document.createElement('div');
            featureElement.className = 'flex items-center justify-between p-3 bg-secondary rounded fade-in';
            featureElement.style.animationDelay = `${index * 0.1}s`;
            
            const statusClass = feature.available ? 'status-pass' : 'status-fail';
            const statusText = feature.available ? 'Available' : 'Missing';
            
            featureElement.innerHTML = `
                <div class="flex items-center space-x-3">
                    <i data-lucide="${feature.icon}" class="w-5 h-5 text-violet"></i>
                    <div>
                        <p class="font-medium">${feature.name}</p>
                        <p class="text-xs text-gray-400">Quality: ${feature.quality}%</p>
                    </div>
                </div>
                <span class="text-xs px-2 py-1 rounded ${statusClass}">${statusText}</span>
            `;
            
            container.appendChild(featureElement);
        });

        // Re-initialize Lucide icons
        lucide.createIcons();
    }

    updateSignLanguageSegments(segments) {
        const container = document.getElementById('signLanguageSegments');
        if (!container) return;

        container.innerHTML = '';

        segments.forEach((segment, index) => {
            const segmentElement = document.createElement('div');
            segmentElement.className = 'p-3 bg-secondary border border-gray-600 rounded fade-in';
            segmentElement.style.animationDelay = `${index * 0.1}s`;
            
            const qualityClass = this.getQualityClass(segment.quality);
            
            segmentElement.innerHTML = `
                <div class="flex items-center justify-between mb-2">
                    <span class="font-medium">${this.formatTime(segment.start_time)} - ${this.formatTime(segment.end_time)}</span>
                    <span class="text-xs px-2 py-1 rounded ${qualityClass}">${segment.quality}</span>
                </div>
                <div class="flex items-center justify-between text-sm text-gray-400">
                    <span>Type: ${segment.sign_type}</span>
                    <span>Confidence: ${Math.round(segment.confidence * 100)}%</span>
                </div>
            `;
            
            container.appendChild(segmentElement);
        });
    }

    updateConsistencyIssues(issues) {
        const container = document.getElementById('consistencyIssues');
        if (!container) return;

        container.innerHTML = '';

        if (issues.length === 0) {
            container.innerHTML = '<p class="text-gray-400 text-center py-4">No consistency issues found</p>';
            return;
        }

        issues.forEach((issue, index) => {
            const issueElement = document.createElement('div');
            issueElement.className = 'p-3 border-l-4 border-warning bg-warning bg-opacity-10 rounded fade-in';
            issueElement.style.animationDelay = `${index * 0.1}s`;
            
            issueElement.innerHTML = `
                <div class="flex items-start space-x-3">
                    <div class="flex-shrink-0 text-warning">
                        <i data-lucide="alert-triangle" class="w-4 h-4"></i>
                    </div>
                    <div class="flex-1">
                        <p class="text-sm font-medium">${issue.type.replace('_', ' ').toUpperCase()}</p>
                        <p class="text-xs text-gray-400">${issue.description}</p>
                        ${issue.frame ? `<p class="text-xs text-violet mt-1">Frame: ${issue.frame}</p>` : ''}
                    </div>
                </div>
            `;
            
            container.appendChild(issueElement);
        });

        // Re-initialize Lucide icons
        lucide.createIcons();
    }

    getSeverityClasses(severity) {
        switch (severity) {
            case 'critical':
                return 'border-critical text-critical bg-critical';
            case 'high':
                return 'border-red-500 text-red-400 bg-red-500';
            case 'medium':
                return 'border-yellow-500 text-yellow-400 bg-yellow-500';
            case 'low':
                return 'border-violet text-violet bg-violet';
            default:
                return 'border-gray-500 text-gray-400 bg-gray-500';
        }
    }

    getSeverityIcon(severity) {
        switch (severity) {
            case 'critical':
                return 'alert-circle';
            case 'high':
                return 'alert-triangle';
            case 'medium':
                return 'info';
            case 'low':
                return 'check-circle';
            default:
                return 'help-circle';
        }
    }

    getQualityClass(quality) {
        switch (quality.toLowerCase()) {
            case 'high':
                return 'status-pass';
            case 'medium':
                return 'status-warning';
            case 'low':
                return 'status-fail';
            default:
                return 'text-gray-400 bg-gray-600';
        }
    }

    formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${mins}:${secs.toString().padStart(2, '0')}`;
    }

    async refreshAnalysis() {
        if (this.isLoading) return;

        this.isLoading = true;
        this.showLoadingOverlay();

        try {
            // Simulate API call delay
            await new Promise(resolve => setTimeout(resolve, 2000));
            
            // Generate new mock data (in real implementation, this would be an API call)
            this.mockData = this.generateMockData();
            
            // Reload current tab content
            this.loadTabContent(this.currentTab);
            
        } catch (error) {
            console.error('Failed to refresh analysis:', error);
            this.showError('Failed to refresh analysis. Please try again.');
        } finally {
            this.isLoading = false;
            this.hideLoadingOverlay();
        }
    }

    exportReport() {
        try {
            // Generate report data
            const reportData = {
                generated_at: new Date().toISOString(),
                analysis_data: this.mockData,
                export_type: 'comprehensive_report'
            };

            // Create and download JSON report
            const dataStr = JSON.stringify(reportData, null, 2);
            const dataBlob = new Blob([dataStr], { type: 'application/json' });

            const link = document.createElement('a');
            link.href = URL.createObjectURL(dataBlob);
            link.download = `brand_accessibility_report_${new Date().toISOString().split('T')[0]}.json`;
            
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);

            this.showSuccess('Report exported successfully');

        } catch (error) {
            console.error('Export failed:', error);
            this.showError('Failed to export report. Please try again.');
        }
    }

    showLoadingOverlay() {
        const overlay = document.getElementById('loadingOverlay');
        if (overlay) {
            overlay.classList.remove('hidden');
        }
    }

    hideLoadingOverlay() {
        const overlay = document.getElementById('loadingOverlay');
        if (overlay) {
            overlay.classList.add('hidden');
        }
    }

    showSuccess(message) {
        // In a real implementation, you might use a toast library
        console.log('Success:', message);
    }

    showError(message) {
        // In a real implementation, you might use a toast library
        console.error('Error:', message);
    }

    handleResize() {
        // Redraw charts on resize
        Object.values(this.charts).forEach(chart => {
            if (chart && typeof chart.resize === 'function') {
                chart.resize();
            }
        });
    }
}

// Initialize when DOM is ready
if (typeof module !== 'undefined' && module.exports) {
    module.exports = BrandAccessibilityDashboard;
}
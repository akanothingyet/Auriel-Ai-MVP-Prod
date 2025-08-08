/**
 * Content Creation Dashboard JavaScript
 * Advanced AI-powered content creation interface for Auriel AI
 */

class ContentCreationDashboard {
    constructor() {
        this.currentTab = 'script-generator';
        this.generationInProgress = false;
        this.apiEndpoint = '/api/content-creation';
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.setupTabs();
        this.setupMobileNavigation();
        this.initializeAnalytics();
        this.loadLucideIcons();
    }
    
    setupEventListeners() {
        // Tab navigation
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                this.switchTab(link.dataset.tab);
            });
        });
        
        // Form submissions
        document.getElementById('scriptGeneratorForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.generateScript();
        });
        
        document.getElementById('brollForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.generateBrollSuggestions();
        });
        
        document.getElementById('transitionForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.generateTransitions();
        });
        
        document.getElementById('voiceoverForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.optimizeVoiceover();
        });
        
        document.getElementById('gapFillingForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.fillContentGaps();
        });
        
        // Button actions
        document.getElementById('useScript')?.addEventListener('click', () => {
            this.useGeneratedScript();
        });
        
        document.getElementById('regenerateScript')?.addEventListener('click', () => {
            this.regenerateScript();
        });
        
        // Mobile navigation
        document.getElementById('mobileNavToggle')?.addEventListener('click', () => {
            this.toggleMobileNav();
        });
    }
    
    setupTabs() {
        // Hide all tab contents except the first one
        document.querySelectorAll('.tab-content').forEach((content, index) => {
            if (index === 0) {
                content.classList.add('active');
            } else {
                content.classList.remove('active');
            }
        });
    }
    
    setupMobileNavigation() {
        const mobileToggle = document.getElementById('mobileNavToggle');
        if (window.innerWidth <= 1024) {
            mobileToggle.style.display = 'block';
        }
        
        window.addEventListener('resize', () => {
            if (window.innerWidth <= 1024) {
                mobileToggle.style.display = 'block';
            } else {
                mobileToggle.style.display = 'none';
                document.getElementById('sidebar').classList.remove('open');
            }
        });
    }
    
    switchTab(tabId) {
        // Update active nav link
        document.querySelectorAll('.nav-link').forEach(link => {
            if (link.dataset.tab === tabId) {
                link.classList.add('active');
            } else {
                link.classList.remove('active');
            }
        });
        
        // Update active tab content
        document.querySelectorAll('.tab-content').forEach(content => {
            if (content.id === tabId) {
                content.classList.add('active');
            } else {
                content.classList.remove('active');
            }
        });
        
        this.currentTab = tabId;
        
        // Close mobile nav if open
        document.getElementById('sidebar').classList.remove('open');
    }
    
    toggleMobileNav() {
        document.getElementById('sidebar').classList.toggle('open');
    }
    
    showLoading(message = 'Generating content...') {
        document.getElementById('loadingText').textContent = message;
        document.getElementById('loadingOverlay').style.display = 'flex';
        this.generationInProgress = true;
    }
    
    hideLoading() {
        document.getElementById('loadingOverlay').style.display = 'none';
        this.generationInProgress = false;
    }
    
    async generateScript() {
        if (this.generationInProgress) return;
        
        try {
            this.showLoading('Generating AI script...');
            
            const formData = {
                topic: document.getElementById('scriptTopic').value,
                context: document.getElementById('scriptContext').value,
                platform: document.getElementById('scriptPlatform').value,
                contentType: document.getElementById('scriptContentType').value,
                tone: document.getElementById('scriptTone').value,
                duration: parseInt(document.getElementById('scriptDuration').value)
            };
            
            // Simulate API call with mock data for demonstration
            const response = await this.mockScriptGeneration(formData);
            
            this.displayScriptResults(response);
            
        } catch (error) {
            console.error('Script generation error:', error);
            this.showError('Failed to generate script. Please try again.');
        } finally {
            this.hideLoading();
        }
    }
    
    async mockScriptGeneration(formData) {
        // Simulate API delay
        await new Promise(resolve => setTimeout(resolve, 2000));
        
        // Generate mock script based on inputs
        const scriptTemplates = {
            educational: `Did you know that ${formData.topic} can completely transform your approach? Here's the secret that most people miss: it's all about understanding the fundamentals first. Let me break this down for you in a way that actually makes sense. The key insight is that ${formData.topic} works best when you focus on consistent, small improvements rather than trying to master everything at once. Try this approach and let me know how it works for you!`,
            
            entertainment: `You won't believe what happened when I tried ${formData.topic} for the first time! So there I was, thinking I had everything figured out, when suddenly... everything went completely wrong! 😂 But wait for it... that's when the magic happened. The plot twist? ${formData.topic} actually taught me the most important lesson of my life. Double tap if this made you smile!`,
            
            storytelling: `Let me tell you a story about ${formData.topic} that changed my entire perspective. It was just another ordinary day when I discovered something that would transform everything I thought I knew. The journey wasn't easy - there were obstacles, setbacks, and moments when I wanted to give up. But that's when I learned the most valuable lesson: ${formData.topic} isn't just about the technique, it's about the mindset. What's your story? Share it below!`,
            
            promotional: `Struggling with ${formData.topic}? Here's your solution. This breakthrough approach has helped thousands of people master ${formData.topic} in record time. The best part? It's simpler than you think. Don't just take my word for it - the results speak for themselves. Limited time offer - link in bio to get started!`
        };
        
        const script = scriptTemplates[formData.contentType] || scriptTemplates.educational;
        const wordCount = script.split(' ').length;
        const estimatedDuration = Math.round(wordCount / 2.5); // 2.5 words per second
        
        return {
            content: script,
            wordCount,
            estimatedDuration,
            readabilityScore: 0.85,
            engagementScore: 0.78,
            platformOptimizationScore: 0.92,
            hooksCount: 3,
            suggestions: [
                "Consider adding more questions to increase engagement",
                "The script length is optimal for " + formData.platform,
                "Strong hook detected in the first sentence"
            ],
            alternatives: [
                "Alternative version focusing on storytelling approach with more emotional connection...",
                "Alternative version with different tone emphasizing practical tips and actionable advice...",
                "Shorter version optimized for maximum retention and immediate impact..."
            ]
        };
    }
    
    displayScriptResults(data) {
        // Show results section
        document.getElementById('scriptResults').style.display = 'block';
        
        // Update platform indicator
        const platform = document.getElementById('scriptPlatform').value;
        const platformIndicator = document.getElementById('resultPlatform');
        platformIndicator.textContent = platform.toUpperCase();
        platformIndicator.className = `platform-indicator platform-${platform}`;
        
        // Update script content
        document.getElementById('scriptContent').textContent = data.content;
        
        // Update metrics
        document.getElementById('wordCount').textContent = data.wordCount;
        document.getElementById('estimatedDuration').textContent = data.estimatedDuration + 's';
        document.getElementById('readabilityScore').textContent = (data.readabilityScore * 100).toFixed(1) + '%';
        document.getElementById('engagementScore').textContent = (data.engagementScore * 100).toFixed(1) + '%';
        
        // Update suggestions
        const suggestionsList = document.getElementById('suggestionsList');
        suggestionsList.innerHTML = '';
        data.suggestions.forEach(suggestion => {
            const li = document.createElement('li');
            li.className = 'suggestion-item';
            li.innerHTML = `
                <i data-lucide="lightbulb" class="suggestion-icon" style="width: 16px; height: 16px;"></i>
                <span class="suggestion-text">${suggestion}</span>
            `;
            suggestionsList.appendChild(li);
        });
        
        // Update alternatives
        if (data.alternatives && data.alternatives.length > 0) {
            document.getElementById('alternativeVersions').style.display = 'block';
            const alternativesList = document.getElementById('alternativesList');
            alternativesList.innerHTML = '';
            
            data.alternatives.forEach((alternative, index) => {
                const div = document.createElement('div');
                div.className = 'alternative-item';
                div.innerHTML = `
                    <div class="alternative-header">
                        <span class="alternative-title">Version ${index + 2}</span>
                        <button class="btn btn-secondary use-alternative" style="font-size: 12px; padding: 6px 12px;" onclick="window.contentDashboard.useAlternative('${alternative}')">
                            Use This
                        </button>
                    </div>
                    <div style="color: hsl(var(--neutral-300)); font-size: 14px; line-height: 1.5;">${alternative}</div>
                `;
                alternativesList.appendChild(div);
            });
        }
        
        // Re-initialize Lucide icons
        this.loadLucideIcons();
        
        // Scroll to results
        document.getElementById('scriptResults').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    
    async generateBrollSuggestions() {
        if (this.generationInProgress) return;
        
        try {
            this.showLoading('Generating B-roll suggestions...');
            
            const formData = {
                context: document.getElementById('brollContext').value,
                style: document.getElementById('brollStyle').value,
                duration: parseInt(document.getElementById('brollDuration').value)
            };
            
            // Simulate API call
            await new Promise(resolve => setTimeout(resolve, 1500));
            
            const brollPlan = this.generateMockBrollPlan(formData);
            this.displayBrollResults(brollPlan);
            
        } catch (error) {
            console.error('B-roll generation error:', error);
            this.showError('Failed to generate B-roll suggestions. Please try again.');
        } finally {
            this.hideLoading();
        }
    }
    
    generateMockBrollPlan(formData) {
        const brollCategories = {
            establishing_shots: [
                "Wide exterior establishing shot of location",
                "Overview of environment and setting",
                "Aerial or elevated perspective of area"
            ],
            cutaway_visuals: [
                "Close-up of hands performing key actions",
                "Detail shots of important objects or tools",
                "Reaction shots and facial expressions"
            ],
            action_sequences: [
                "Dynamic movement and activity sequences",
                "Process demonstration steps",
                "Before and after comparison shots"
            ],
            transition_elements: [
                "Natural transition shots between segments",
                "Environmental elements for smooth cuts",
                "Abstract shots for creative transitions"
            ]
        };
        
        let planHTML = '<div style="display: grid; gap: 16px;">';
        
        Object.entries(brollCategories).forEach(([category, shots]) => {
            planHTML += `
                <div class="card" style="margin-bottom: 16px;">
                    <h5 style="color: hsl(var(--violet-400)); margin-bottom: 12px; text-transform: capitalize;">
                        ${category.replace('_', ' ')}
                    </h5>
                    <ul style="list-style: none; padding: 0;">
            `;
            
            shots.forEach(shot => {
                planHTML += `
                    <li style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px; color: hsl(var(--neutral-200));">
                        <i data-lucide="camera" style="width: 16px; height: 16px; color: hsl(var(--violet-500));"></i>
                        ${shot}
                    </li>
                `;
            });
            
            planHTML += '</ul></div>';
        });
        
        planHTML += '</div>';
        
        planHTML += `
            <div class="content-metrics">
                <div class="metric">
                    <span class="metric-value">12</span>
                    <span class="metric-label">Total Shots</span>
                </div>
                <div class="metric">
                    <span class="metric-value">45min</span>
                    <span class="metric-label">Est. Shoot Time</span>
                </div>
                <div class="metric">
                    <span class="metric-value">${formData.style}</span>
                    <span class="metric-label">Style</span>
                </div>
                <div class="metric">
                    <span class="metric-value">High</span>
                    <span class="metric-label">Impact Score</span>
                </div>
            </div>
        `;
        
        return planHTML;
    }
    
    displayBrollResults(planHTML) {
        document.getElementById('brollResults').style.display = 'block';
        document.getElementById('brollPlan').innerHTML = planHTML;
        this.loadLucideIcons();
        document.getElementById('brollResults').scrollIntoView({ behavior: 'smooth' });
    }
    
    async generateTransitions() {
        if (this.generationInProgress) return;
        
        try {
            this.showLoading('Creating creative transitions...');
            
            const formData = {
                contentBefore: document.getElementById('contentBefore').value,
                contentAfter: document.getElementById('contentAfter').value,
                style: document.getElementById('transitionStyle').value
            };
            
            await new Promise(resolve => setTimeout(resolve, 1000));
            
            const transitions = this.generateMockTransitions(formData);
            this.displayTransitionResults(transitions);
            
        } catch (error) {
            console.error('Transition generation error:', error);
            this.showError('Failed to generate transitions. Please try again.');
        } finally {
            this.hideLoading();
        }
    }
    
    generateMockTransitions(formData) {
        const transitionTemplates = {
            narrative_bridge: [
                "But here's what happened next...",
                "That's when everything changed...",
                "Little did I know at the time..."
            ],
            visual_metaphor: [
                "Think of it like this...",
                "Imagine if you will...",
                "Picture this scenario..."
            ],
            question_hook: [
                "You might be wondering...",
                "But what if I told you...",
                "Here's the question everyone asks..."
            ],
            callback_reference: [
                "Remember when I mentioned...",
                "Going back to what we discussed...",
                "This connects to the earlier point about..."
            ],
            emotional_pivot: [
                "That moment hit me hard...",
                "Suddenly, everything felt different...",
                "The emotional weight of it all..."
            ],
            time_jump: [
                "Fast forward three months...",
                "Looking back now...",
                "Years later, I realized..."
            ],
            perspective_shift: [
                "From a different angle...",
                "Flipping the script...",
                "But what about the other side..."
            ],
            tension_builder: [
                "The stakes couldn't be higher...",
                "Everything was on the line...",
                "This was the moment of truth..."
            ]
        };
        
        const selectedTransitions = transitionTemplates[formData.style] || transitionTemplates.narrative_bridge;
        
        let transitionsHTML = '<div style="display: grid; gap: 16px;">';
        
        selectedTransitions.forEach((transition, index) => {
            transitionsHTML += `
                <div class="generated-content">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                        <h5 style="color: hsl(var(--violet-400));">Transition ${index + 1}</h5>
                        <button class="btn btn-secondary" style="font-size: 12px; padding: 6px 12px;" onclick="window.contentDashboard.useTransition('${transition}')">
                            <i data-lucide="copy" style="width: 14px; height: 14px;"></i>
                            Use This
                        </button>
                    </div>
                    <div style="font-size: 16px; color: hsl(var(--neutral-200)); font-style: italic;">
                        "${transition}"
                    </div>
                    <div style="margin-top: 8px; font-size: 14px; color: hsl(var(--neutral-400));">
                        Type: ${formData.style.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                    </div>
                </div>
            `;
        });
        
        transitionsHTML += '</div>';
        
        return transitionsHTML;
    }
    
    displayTransitionResults(transitionsHTML) {
        document.getElementById('transitionResults').style.display = 'block';
        document.getElementById('transitionList').innerHTML = transitionsHTML;
        this.loadLucideIcons();
        document.getElementById('transitionResults').scrollIntoView({ behavior: 'smooth' });
    }
    
    async optimizeVoiceover() {
        if (this.generationInProgress) return;
        
        try {
            this.showLoading('Optimizing for voice-over...');
            
            const formData = {
                script: document.getElementById('voiceoverScript').value,
                pace: document.getElementById('speakingPace').value,
                style: document.getElementById('voiceStyle').value
            };
            
            await new Promise(resolve => setTimeout(resolve, 1200));
            
            const optimizedScript = this.generateOptimizedVoiceover(formData);
            this.displayVoiceoverResults(optimizedScript);
            
        } catch (error) {
            console.error('Voiceover optimization error:', error);
            this.showError('Failed to optimize voiceover. Please try again.');
        } finally {
            this.hideLoading();
        }
    }
    
    generateOptimizedVoiceover(formData) {
        // Add speech marks and optimize the script
        let optimizedScript = formData.script;
        
        // Add emphasis marks for important words
        optimizedScript = optimizedScript.replace(/\b(important|key|crucial|essential|vital)\b/gi, '<strong>$1</strong>');
        
        // Add pause indicators
        optimizedScript = optimizedScript.replace(/\./g, '. [PAUSE]');
        optimizedScript = optimizedScript.replace(/\?/g, '? [PAUSE]');
        optimizedScript = optimizedScript.replace(/!/g, '! [PAUSE]');
        
        // Calculate metrics
        const wordCount = formData.script.split(' ').length;
        const wpmRates = { slow: 120, medium: 150, fast: 180 };
        const readingTime = Math.round((wordCount / wpmRates[formData.pace]) * 60); // in seconds
        const pausePoints = (optimizedScript.match(/\[PAUSE\]/g) || []).length;
        const emphasisPoints = (optimizedScript.match(/<strong>/g) || []).length;
        
        return {
            optimizedScript,
            readingTime,
            pausePoints,
            emphasisPoints
        };
    }
    
    displayVoiceoverResults(data) {
        document.getElementById('voiceoverResults').style.display = 'block';
        document.getElementById('optimizedScript').innerHTML = data.optimizedScript;
        document.getElementById('voReadingTime').textContent = data.readingTime + 's';
        document.getElementById('voPausePoints').textContent = data.pausePoints;
        document.getElementById('voEmphasisPoints').textContent = data.emphasisPoints;
        document.getElementById('voiceoverResults').scrollIntoView({ behavior: 'smooth' });
    }
    
    async fillContentGaps() {
        if (this.generationInProgress) return;
        
        try {
            this.showLoading('Filling content gaps...');
            
            const formData = {
                existingContent: document.getElementById('existingContent').value,
                missingSegments: document.getElementById('missingSegments').value,
                strategy: document.getElementById('gapStrategy').value
            };
            
            await new Promise(resolve => setTimeout(resolve, 1800));
            
            const gapSolutions = this.generateGapFillingSolutions(formData);
            this.displayGapFillingResults(gapSolutions);
            
        } catch (error) {
            console.error('Gap filling error:', error);
            this.showError('Failed to fill content gaps. Please try again.');
        } finally {
            this.hideLoading();
        }
    }
    
    generateGapFillingSolutions(formData) {
        const strategies = {
            narrative_bridge: [
                "Create smooth narrative transitions that connect your existing content",
                "Add storytelling elements that bridge the gap between segments",
                "Introduce connecting themes that tie everything together"
            ],
            explanatory_content: [
                "Provide additional context and background information",
                "Include detailed explanations to clarify complex concepts",
                "Add supporting facts and evidence to strengthen your points"
            ],
            transitional_elements: [
                "Insert smooth transitions between different topics",
                "Create logical flow with connecting phrases and ideas",
                "Add summarizing statements that link to the next section"
            ],
            supporting_examples: [
                "Include relevant examples and case studies",
                "Add real-world applications of your concepts",
                "Provide specific scenarios that illustrate your points"
            ],
            emotional_connection: [
                "Create emotional resonance with your audience",
                "Add personal anecdotes and relatable experiences",
                "Include elements that evoke empathy and connection"
            ]
        };
        
        const selectedSolutions = strategies[formData.strategy] || strategies.narrative_bridge;
        
        let solutionsHTML = '<div style="display: grid; gap: 16px;">';
        
        selectedSolutions.forEach((solution, index) => {
            solutionsHTML += `
                <div class="generated-content">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                        <h5 style="color: hsl(var(--violet-400));">Solution ${index + 1}</h5>
                        <span class="platform-indicator" style="background-color: hsl(var(--success-500) / 0.2); color: hsl(var(--success-500));">
                            ${formData.strategy.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                        </span>
                    </div>
                    <div style="font-size: 16px; color: hsl(var(--neutral-200)); line-height: 1.6;">
                        ${solution}
                    </div>
                    <div style="margin-top: 12px;">
                        <button class="btn btn-secondary" style="font-size: 12px; padding: 6px 12px;" onclick="window.contentDashboard.useGapSolution('${solution}')">
                            <i data-lucide="plus" style="width: 14px; height: 14px;"></i>
                            Apply Solution
                        </button>
                    </div>
                </div>
            `;
        });
        
        solutionsHTML += '</div>';
        
        return solutionsHTML;
    }
    
    displayGapFillingResults(solutionsHTML) {
        document.getElementById('gapFillingResults').style.display = 'block';
        document.getElementById('gapSolutions').innerHTML = solutionsHTML;
        this.loadLucideIcons();
        document.getElementById('gapFillingResults').scrollIntoView({ behavior: 'smooth' });
    }
    
    // Action methods for user interactions
    useGeneratedScript() {
        const scriptContent = document.getElementById('scriptContent').textContent;
        this.copyToClipboard(scriptContent);
        this.showNotification('Script copied to clipboard!', 'success');
    }
    
    regenerateScript() {
        document.getElementById('scriptResults').style.display = 'none';
        this.generateScript();
    }
    
    useAlternative(alternativeContent) {
        document.getElementById('scriptContent').textContent = alternativeContent;
        this.showNotification('Alternative version loaded!', 'success');
    }
    
    useTransition(transitionContent) {
        this.copyToClipboard(transitionContent);
        this.showNotification('Transition copied to clipboard!', 'success');
    }
    
    useGapSolution(solutionContent) {
        this.copyToClipboard(solutionContent);
        this.showNotification('Solution copied to clipboard!', 'success');
    }
    
    copyToClipboard(text) {
        navigator.clipboard.writeText(text).catch(err => {
            console.error('Failed to copy to clipboard:', err);
            // Fallback for older browsers
            const textArea = document.createElement('textarea');
            textArea.value = text;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
        });
    }
    
    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 16px 24px;
            border-radius: 8px;
            color: white;
            font-weight: 500;
            z-index: 1001;
            opacity: 0;
            transform: translateY(-20px);
            transition: all 300ms ease-out;
        `;
        
        const colors = {
            success: 'hsl(var(--success-500))',
            error: 'hsl(var(--danger-500))',
            info: 'hsl(var(--violet-500))'
        };
        
        notification.style.backgroundColor = colors[type] || colors.info;
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        // Animate in
        setTimeout(() => {
            notification.style.opacity = '1';
            notification.style.transform = 'translateY(0)';
        }, 100);
        
        // Remove after 3 seconds
        setTimeout(() => {
            notification.style.opacity = '0';
            notification.style.transform = 'translateY(-20px)';
            setTimeout(() => {
                document.body.removeChild(notification);
            }, 300);
        }, 3000);
    }
    
    showError(message) {
        this.showNotification(message, 'error');
    }
    
    initializeAnalytics() {
        // Initialize charts when analytics tab is loaded
        setTimeout(() => {
            this.createContentTypeChart();
            this.createPlatformChart();
        }, 1000);
    }
    
    createContentTypeChart() {
        const ctx = document.getElementById('contentTypeChart');
        if (!ctx) return;
        
        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Educational', 'Entertainment', 'Storytelling', 'Promotional'],
                datasets: [{
                    data: [45, 25, 20, 10],
                    backgroundColor: [
                        'hsl(262.1, 83.3%, 57.8%)',
                        'hsl(270, 95%, 75%)',
                        'hsl(252, 95%, 75%)',
                        'hsl(280, 95%, 75%)'
                    ],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            color: 'hsl(0, 0%, 84%)',
                            padding: 20
                        }
                    }
                }
            }
        });
    }
    
    createPlatformChart() {
        const ctx = document.getElementById('platformChart');
        if (!ctx) return;
        
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['TikTok', 'Instagram', 'YouTube', 'Twitter'],
                datasets: [{
                    label: 'Scripts Generated',
                    data: [89, 67, 52, 39],
                    backgroundColor: [
                        'hsl(270, 95%, 75%)',
                        'hsl(252, 95%, 75%)',
                        'hsl(280, 95%, 75%)',
                        'hsl(242, 95%, 75%)'
                    ],
                    borderWidth: 0,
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
                        ticks: {
                            color: 'hsl(0, 0%, 64%)'
                        },
                        grid: {
                            color: 'hsl(0, 0%, 26%)'
                        }
                    },
                    x: {
                        ticks: {
                            color: 'hsl(0, 0%, 64%)'
                        },
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }
    
    loadLucideIcons() {
        // Re-initialize Lucide icons after dynamic content updates
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.contentDashboard = new ContentCreationDashboard();
    
    // Initialize Lucide icons
    if (typeof lucide !== 'undefined') {
        lucide.createIcons();
    }
});

// Handle page visibility for real-time features
document.addEventListener('visibilitychange', () => {
    if (!document.hidden && window.contentDashboard) {
        // Refresh data when page becomes visible
        setTimeout(() => {
            window.contentDashboard.loadLucideIcons();
        }, 100);
    }
});
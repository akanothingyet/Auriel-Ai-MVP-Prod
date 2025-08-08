/**
 * Model Deployment Interface JavaScript
 * ====================================
 * 
 * Interactive interface for deploying AI models to edge devices with
 * optimization, quantization, and cross-platform compatibility.
 */

class ModelDeploymentInterface {
    constructor() {
        this.currentDeployment = null;
        this.deploymentSteps = [
            'Model Analysis',
            'Model Quantization', 
            'ONNX Conversion',
            'TensorRT Optimization',
            'Edge Deployment'
        ];
        this.deploymentProgress = 0;
        
        // Simulated data
        this.stats = {
            activeDeployments: 12,
            successRate: 98.7,
            avgDeployTime: 47,
            totalVariants: 18
        };
        
        this.modelVariants = [
            {
                id: 'story_arc_detector_aggressive_onnx',
                name: 'story_arc_detector_aggressive_onnx',
                type: 'Story Arc Detection',
                optimization: 'aggressive',
                format: 'onnx',
                size: 42.3,
                inferenceTime: 128,
                accuracy: 94.2,
                devices: ['Linux', 'Windows', 'Android']
            },
            {
                id: 'audio_analyzer_basic_pytorch',
                name: 'audio_analyzer_basic_pytorch', 
                type: 'Audio Analysis',
                optimization: 'basic',
                format: 'pytorch',
                size: 67.8,
                inferenceTime: 203,
                accuracy: 96.7,
                devices: ['Linux', 'Windows', 'macOS']
            },
            {
                id: 'scene_detector_extreme_tensorrt',
                name: 'scene_detector_extreme_tensorrt',
                type: 'Scene Detection', 
                optimization: 'extreme',
                format: 'tensorrt',
                size: 23.1,
                inferenceTime: 67,
                accuracy: 89.4,
                devices: ['Linux', 'Jetson']
            }
        ];
        
        this.initializeInterface();
    }

    initializeInterface() {
        console.log('Initializing Model Deployment Interface...');
        
        // Initialize Lucide icons
        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
        
        // Setup file upload
        this.setupFileUpload();
        
        // Setup optimization options
        this.setupOptimizationOptions();
        
        // Setup event listeners
        this.setupEventListeners();
        
        // Load initial data
        this.loadModelVariants();
        this.updateStats();
        
        this.addLogEntry('info', 'Model deployment interface initialized');
        this.addLogEntry('success', 'Edge deployment system connected');
        this.addLogEntry('info', `Found ${this.modelVariants.length} existing model variants`);
        this.addLogEntry('info', 'Device profiler detected: Desktop Linux with RTX 4080');
        this.addLogEntry('success', 'Ready for model deployment');
        
        console.log('Interface initialized successfully');
    }

    setupFileUpload() {
        const fileInput = document.getElementById('modelFile');
        const fileUpload = document.getElementById('modelFileUpload');
        const uploadButton = fileUpload.querySelector('.file-upload-button span');

        fileInput.addEventListener('change', (event) => {
            const file = event.target.files[0];
            if (file) {
                fileUpload.classList.add('has-file');
                uploadButton.textContent = `Selected: ${file.name}`;
                this.addLogEntry('info', `Model file selected: ${file.name} (${(file.size / 1024 / 1024).toFixed(1)} MB)`);
                
                // Auto-populate model name if empty
                const modelNameInput = document.getElementById('modelName');
                if (!modelNameInput.value) {
                    const baseName = file.name.split('.')[0];
                    modelNameInput.value = baseName;
                }
            } else {
                fileUpload.classList.remove('has-file');
                uploadButton.textContent = 'Upload Model File (.pth, .onnx, .pb)';
            }
        });
    }

    setupOptimizationOptions() {
        const optimizationOptions = document.querySelectorAll('.optimization-option');
        
        optimizationOptions.forEach(option => {
            const checkbox = option.querySelector('input[type="checkbox"]');
            
            option.addEventListener('click', (e) => {
                if (e.target === option || e.target === option.querySelector('span')) {
                    checkbox.checked = !checkbox.checked;
                }
                
                if (checkbox.checked) {
                    option.classList.add('selected');
                } else {
                    option.classList.remove('selected');
                }
                
                this.addLogEntry('info', `Optimization ${checkbox.value} ${checkbox.checked ? 'enabled' : 'disabled'}`);
            });
            
            checkbox.addEventListener('change', () => {
                if (checkbox.checked) {
                    option.classList.add('selected');
                } else {
                    option.classList.remove('selected');
                }
            });
        });
    }

    setupEventListeners() {
        // Deploy button
        const deployButton = document.getElementById('deployButton');
        deployButton.addEventListener('click', () => this.startDeployment());
        
        // Form inputs
        const modelName = document.getElementById('modelName');
        const modelDescription = document.getElementById('modelDescription');
        const inputShape = document.getElementById('inputShape');
        
        modelName.addEventListener('input', () => {
            if (modelName.value.trim()) {
                this.addLogEntry('info', `Model name set: ${modelName.value}`);
            }
        });
        
        // Target platforms
        const targetPlatforms = document.getElementById('targetPlatforms');
        targetPlatforms.addEventListener('change', () => {
            const selected = Array.from(targetPlatforms.selectedOptions).map(opt => opt.text);
            this.addLogEntry('info', `Target platforms: ${selected.join(', ')}`);
        });
    }

    async startDeployment() {
        const modelName = document.getElementById('modelName').value;
        const modelFile = document.getElementById('modelFile').files[0];
        
        if (!modelName || !modelFile) {
            this.addLogEntry('error', 'Please provide model name and file');
            return;
        }
        
        const selectedOptimizations = Array.from(document.querySelectorAll('.optimization-option.selected input'))
            .map(input => input.value);
        
        if (selectedOptimizations.length === 0) {
            this.addLogEntry('error', 'Please select at least one optimization level');
            return;
        }
        
        // Start deployment process
        this.addLogEntry('info', `Starting deployment for model: ${modelName}`);
        this.addLogEntry('info', `Optimizations: ${selectedOptimizations.join(', ')}`);
        
        // Show progress panel
        document.getElementById('deploymentProgress').style.display = 'block';
        
        // Disable deploy button
        const deployButton = document.getElementById('deployButton');
        deployButton.disabled = true;
        deployButton.innerHTML = '<div class="loading-spinner"></div> Deploying...';
        
        try {
            // Simulate deployment steps
            await this.executeDeploymentSteps(selectedOptimizations);
            
            this.addLogEntry('success', 'Model deployment completed successfully');
            
            // Add new variants to the list
            this.addNewVariants(modelName, selectedOptimizations);
            
        } catch (error) {
            this.addLogEntry('error', `Deployment failed: ${error.message}`);
        } finally {
            // Re-enable deploy button
            deployButton.disabled = false;
            deployButton.innerHTML = '<i data-lucide="play"></i> Deploy Model';
            lucide.createIcons();
            
            // Hide progress panel after delay
            setTimeout(() => {
                document.getElementById('deploymentProgress').style.display = 'none';
                this.resetDeploymentProgress();
            }, 3000);
        }
    }

    async executeDeploymentSteps(optimizations) {
        const steps = [
            { id: 1, name: 'Model Analysis', duration: 2000 },
            { id: 2, name: 'Model Quantization', duration: 3000 },
            { id: 3, name: 'ONNX Conversion', duration: 4000 },
            { id: 4, name: 'TensorRT Optimization', duration: 5000 },
            { id: 5, name: 'Edge Deployment', duration: 3000 }
        ];
        
        for (const step of steps) {
            await this.executeDeploymentStep(step, optimizations);
        }
    }

    async executeDeploymentStep(step, optimizations) {
        const stepIcon = document.getElementById(`step${step.id}Icon`);
        const stepStatus = document.getElementById(`step${step.id}Status`);
        
        // Set step to active
        stepIcon.className = 'progress-step-icon active';
        stepStatus.textContent = 'In Progress...';
        
        this.addLogEntry('info', `${step.name} started`);
        
        // Simulate processing time
        await this.delay(step.duration);
        
        // Simulate potential errors (5% chance)
        if (Math.random() < 0.05) {
            stepIcon.className = 'progress-step-icon error';
            stepStatus.textContent = 'Failed';
            throw new Error(`${step.name} failed`);
        }
        
        // Set step to completed
        stepIcon.className = 'progress-step-icon completed';
        stepStatus.textContent = 'Completed';
        
        this.addLogEntry('success', `${step.name} completed`);
    }

    resetDeploymentProgress() {
        for (let i = 1; i <= 5; i++) {
            const stepIcon = document.getElementById(`step${i}Icon`);
            const stepStatus = document.getElementById(`step${i}Status`);
            
            stepIcon.className = 'progress-step-icon pending';
            stepStatus.textContent = 'Pending';
        }
    }

    addNewVariants(modelName, optimizations) {
        const formats = ['pytorch', 'onnx'];
        if (optimizations.includes('extreme')) {
            formats.push('tensorrt');
        }
        
        optimizations.forEach(opt => {
            formats.forEach(format => {
                const variant = {
                    id: `${modelName}_${opt}_${format}`,
                    name: `${modelName}_${opt}_${format}`,
                    type: 'Custom Model',
                    optimization: opt,
                    format: format,
                    size: this.randomBetween(20, 100),
                    inferenceTime: this.randomBetween(50, 300),
                    accuracy: this.randomBetween(85, 98),
                    devices: this.getDevicesForFormat(format)
                };
                
                this.modelVariants.push(variant);
            });
        });
        
        this.loadModelVariants();
        this.updateStats();
    }

    getDevicesForFormat(format) {
        switch (format) {
            case 'pytorch':
                return ['Linux', 'Windows', 'macOS'];
            case 'onnx':
                return ['Linux', 'Windows', 'Android', 'Pi'];
            case 'tensorrt':
                return ['Linux', 'Jetson'];
            default:
                return ['Linux'];
        }
    }

    randomBetween(min, max) {
        return +(min + Math.random() * (max - min)).toFixed(1);
    }

    loadModelVariants() {
        const variantsList = document.getElementById('modelVariantsList');
        variantsList.innerHTML = '';
        
        this.modelVariants.forEach(variant => {
            const variantElement = this.createVariantElement(variant);
            variantsList.appendChild(variantElement);
        });
    }

    createVariantElement(variant) {
        const div = document.createElement('div');
        div.className = 'model-variant-item';
        
        const deviceTags = variant.devices.map(device => 
            `<span class="device-tag">${device}</span>`
        ).join('');
        
        div.innerHTML = `
            <div class="variant-info">
                <div class="variant-name">${variant.name}</div>
                <div class="variant-details">
                    <span>Size: ${variant.size} MB</span>
                    <span>Time: ${variant.inferenceTime}ms</span>
                    <span>Accuracy: ${variant.accuracy}%</span>
                </div>
                <div class="optimization-badge ${variant.optimization}">${variant.optimization}</div>
                <div class="device-compatibility">
                    ${deviceTags}
                </div>
            </div>
            <div class="variant-actions">
                <button class="btn btn-success btn-small" onclick="deployVariant('${variant.id}')">
                    <i data-lucide="play"></i>
                    Deploy
                </button>
                <button class="btn btn-secondary btn-small" onclick="exportVariant('${variant.id}')">
                    <i data-lucide="download"></i>
                    Export
                </button>
            </div>
        `;
        
        return div;
    }

    updateStats() {
        document.getElementById('activeDeployments').textContent = this.stats.activeDeployments;
        document.getElementById('successRate').textContent = `${this.stats.successRate}%`;
        document.getElementById('avgDeployTime').textContent = `${this.stats.avgDeployTime}s`;
        document.getElementById('totalVariants').textContent = this.modelVariants.length;
    }

    addLogEntry(level, message) {
        const log = document.getElementById('deploymentLog');
        const timestamp = new Date().toLocaleTimeString('en-US', { hour12: false });
        
        const logEntry = document.createElement('div');
        logEntry.className = 'log-entry';
        logEntry.innerHTML = `
            <span class="log-timestamp">${timestamp}</span>
            <span class="log-level ${level}">${level.toUpperCase()}</span>
            <span class="log-message">${message}</span>
        `;
        
        log.appendChild(logEntry);
        log.scrollTop = log.scrollHeight;
        
        // Limit log entries to prevent memory issues
        const maxEntries = 100;
        while (log.children.length > maxEntries) {
            log.removeChild(log.firstChild);
        }
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    // API methods for backend integration
    async deployToEdge(variantId) {
        try {
            this.addLogEntry('info', `Deploying variant ${variantId} to edge devices`);
            
            // In production, this would make actual API calls
            const response = await this.simulateApiCall('/api/edge/deploy', {
                variant_id: variantId,
                target_devices: ['all']
            });
            
            if (response.success) {
                this.addLogEntry('success', `Variant ${variantId} deployed successfully`);
                this.stats.activeDeployments += 1;
                this.updateStats();
            } else {
                this.addLogEntry('error', `Deployment failed: ${response.error}`);
            }
            
            return response;
            
        } catch (error) {
            this.addLogEntry('error', `Deployment error: ${error.message}`);
            throw error;
        }
    }

    async exportVariant(variantId) {
        try {
            const variant = this.modelVariants.find(v => v.id === variantId);
            if (!variant) {
                throw new Error('Variant not found');
            }
            
            this.addLogEntry('info', `Exporting variant ${variantId}`);
            
            // Create export data
            const exportData = {
                variant_info: variant,
                export_timestamp: new Date().toISOString(),
                export_format: 'auriel_model_package'
            };
            
            // Download as JSON
            const blob = new Blob([JSON.stringify(exportData, null, 2)], {
                type: 'application/json'
            });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `${variantId}_export.json`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
            
            this.addLogEntry('success', `Variant ${variantId} exported successfully`);
            
        } catch (error) {
            this.addLogEntry('error', `Export failed: ${error.message}`);
        }
    }

    async simulateApiCall(endpoint, data) {
        // Simulate network delay
        await this.delay(1000 + Math.random() * 2000);
        
        // Simulate success/failure
        if (Math.random() < 0.1) {
            return { success: false, error: 'Network timeout' };
        }
        
        return {
            success: true,
            data: {
                deployment_id: `dep_${Date.now()}`,
                status: 'deployed',
                timestamp: new Date().toISOString()
            }
        };
    }

    // Device monitoring integration
    async getDeviceStatus() {
        try {
            const response = await this.simulateApiCall('/api/edge/devices/status');
            return response.data || {};
        } catch (error) {
            this.addLogEntry('warning', 'Failed to get device status');
            return {};
        }
    }

    // Federated learning integration
    async getFederatedLearningStats() {
        try {
            const response = await this.simulateApiCall('/api/federation/stats');
            return response.data || {};
        } catch (error) {
            this.addLogEntry('warning', 'Failed to get federated learning stats');
            return {};
        }
    }

    // Cleanup
    destroy() {
        console.log('Destroying Model Deployment Interface...');
        // Clean up any timers, event listeners, etc.
    }
}

// Global functions for button handlers
window.loadExistingModel = function() {
    document.getElementById('modelFile').click();
};

window.startDeployment = function() {
    if (window.deploymentInterface) {
        window.deploymentInterface.startDeployment();
    }
};

window.deployVariant = function(variantId) {
    if (window.deploymentInterface) {
        window.deploymentInterface.deployToEdge(variantId);
    }
};

window.exportVariant = function(variantId) {
    if (window.deploymentInterface) {
        window.deploymentInterface.exportVariant(variantId);
    }
};

window.refreshVariants = function() {
    if (window.deploymentInterface) {
        window.deploymentInterface.loadModelVariants();
        window.deploymentInterface.addLogEntry('info', 'Model variants refreshed');
    }
};

window.clearLog = function() {
    const log = document.getElementById('deploymentLog');
    log.innerHTML = '';
    if (window.deploymentInterface) {
        window.deploymentInterface.addLogEntry('info', 'Log cleared');
    }
};

// Initialize interface when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.deploymentInterface = new ModelDeploymentInterface();
});

// Handle page unload
window.addEventListener('beforeunload', () => {
    if (window.deploymentInterface) {
        window.deploymentInterface.destroy();
    }
});
<template>
	<div class="system-health-dashboard">
		<!-- Header with System Status Overview -->
		<div class="dashboard-header">
			<div class="system-status-indicator" :class="systemStatus.status">
				<v-icon :name="getStatusIcon(systemStatus.status)" />
				<span class="status-text">{{ systemStatus.message }}</span>
				<span class="last-updated">Last updated: {{ formatTime(lastUpdate) }}</span>
			</div>
			
			<div class="dashboard-controls">
				<v-button
					v-tooltip="autoRefresh ? 'Disable Auto-refresh' : 'Enable Auto-refresh'"
					:icon="autoRefresh ? 'pause' : 'play_arrow'"
					@click="toggleAutoRefresh"
					small
					secondary
				/>
				<v-button
					v-tooltip="'Refresh Now'"
					icon="refresh"
					@click="refreshData"
					small
					secondary
					:loading="isLoading"
				/>
				<v-button
					v-tooltip="'Export Health Report'"
					icon="download"
					@click="exportHealthReport"
					small
					secondary
				/>
			</div>
		</div>

		<!-- System Overview Cards -->
		<div class="overview-cards">
			<div class="metric-card cpu-card" :class="getAlertClass(systemMetrics.cpu_percent)">
				<div class="card-header">
					<v-icon name="memory" />
					<span class="card-title">CPU</span>
					<span class="metric-value">{{ systemMetrics.cpu_percent?.toFixed(1) }}%</span>
				</div>
				<div class="card-content">
					<div class="progress-bar">
						<div 
							class="progress-fill" 
							:style="{ width: `${Math.min(systemMetrics.cpu_percent || 0, 100)}%` }"
						></div>
					</div>
					<div class="metric-details">
						<span>Load: {{ systemMetrics.load_average?.[0]?.toFixed(2) }}</span>
						<span>Cores: {{ systemMetrics.cpu_cores || 'N/A' }}</span>
					</div>
				</div>
			</div>

			<div class="metric-card memory-card" :class="getAlertClass(systemMetrics.memory_percent)">
				<div class="card-header">
					<v-icon name="storage" />
					<span class="card-title">Memory</span>
					<span class="metric-value">{{ systemMetrics.memory_percent?.toFixed(1) }}%</span>
				</div>
				<div class="card-content">
					<div class="progress-bar">
						<div 
							class="progress-fill" 
							:style="{ width: `${Math.min(systemMetrics.memory_percent || 0, 100)}%` }"
						></div>
					</div>
					<div class="metric-details">
						<span>Used: {{ formatBytes(systemMetrics.memory_used) }}</span>
						<span>Total: {{ formatBytes(systemMetrics.memory_total) }}</span>
					</div>
				</div>
			</div>

			<div class="metric-card gpu-card" :class="getAlertClass(getMaxGPUUtilization())">
				<div class="card-header">
					<v-icon name="graphic_eq" />
					<span class="card-title">GPU</span>
					<span class="metric-value">{{ getMaxGPUUtilization()?.toFixed(1) }}%</span>
				</div>
				<div class="card-content">
					<div class="progress-bar">
						<div 
							class="progress-fill" 
							:style="{ width: `${Math.min(getMaxGPUUtilization() || 0, 100)}%` }"
						></div>
					</div>
					<div class="metric-details">
						<span>GPUs: {{ (systemMetrics.gpu_utilization || []).length }}</span>
						<span>Memory: {{ getMaxGPUMemory()?.toFixed(1) }}%</span>
					</div>
				</div>
			</div>

			<div class="metric-card disk-card" :class="getAlertClass(systemMetrics.disk_usage_percent)">
				<div class="card-header">
					<v-icon name="folder" />
					<span class="card-title">Disk</span>
					<span class="metric-value">{{ systemMetrics.disk_usage_percent?.toFixed(1) }}%</span>
				</div>
				<div class="card-content">
					<div class="progress-bar">
						<div 
							class="progress-fill" 
							:style="{ width: `${Math.min(systemMetrics.disk_usage_percent || 0, 100)}%` }"
						></div>
					</div>
					<div class="metric-details">
						<span>Free: {{ formatBytes(systemMetrics.disk_free) }}</span>
						<span>Total: {{ formatBytes(systemMetrics.disk_total) }}</span>
					</div>
				</div>
			</div>
		</div>

		<!-- Batch Processing Status -->
		<div class="section-card">
			<div class="section-header">
				<h3>Batch Processing Status</h3>
				<v-button 
					icon="visibility" 
					@click="showBatchDetails = !showBatchDetails"
					small
					secondary
				>
					{{ showBatchDetails ? 'Hide' : 'Show' }} Details
				</v-button>
			</div>
			
			<div class="batch-overview">
				<div class="batch-metric">
					<span class="metric-label">Active Batches</span>
					<span class="metric-value large">{{ batchStatus.active_batches || 0 }}</span>
				</div>
				<div class="batch-metric">
					<span class="metric-label">Queued</span>
					<span class="metric-value">{{ batchStatus.queued_batches || 0 }}</span>
				</div>
				<div class="batch-metric">
					<span class="metric-label">Completed Today</span>
					<span class="metric-value">{{ batchStatus.completed_today || 0 }}</span>
				</div>
				<div class="batch-metric">
					<span class="metric-label">Failed</span>
					<span class="metric-value error">{{ batchStatus.failed_batches || 0 }}</span>
				</div>
				<div class="batch-metric">
					<span class="metric-label">Success Rate</span>
					<span class="metric-value">{{ batchStatus.success_rate?.toFixed(1) }}%</span>
				</div>
			</div>

			<div class="batch-throughput" v-if="showBatchDetails">
				<h4>Processing Throughput</h4>
				<div class="throughput-chart">
					<canvas ref="throughputChart" width="400" height="200"></canvas>
				</div>
			</div>
		</div>

		<!-- AI Systems Status -->
		<div class="section-card">
			<div class="section-header">
				<h3>AI Systems Health</h3>
				<v-button 
					icon="visibility" 
					@click="showAIDetails = !showAIDetails"
					small
					secondary
				>
					{{ showAIDetails ? 'Hide' : 'Show' }} Details
				</v-button>
			</div>
			
			<div class="ai-systems-grid">
				<div 
					v-for="system in aiSystemsStatus" 
					:key="system.name"
					class="ai-system-card"
					:class="system.status"
				>
					<div class="system-header">
						<v-icon :name="getSystemIcon(system.status)" />
						<span class="system-name">{{ system.name }}</span>
						<span class="system-status">{{ system.status }}</span>
					</div>
					
					<div class="system-metrics" v-if="showAIDetails">
						<div class="system-metric">
							<span>Response Time</span>
							<span>{{ system.response_time_ms }}ms</span>
						</div>
						<div class="system-metric">
							<span>Success Rate</span>
							<span>{{ system.success_rate?.toFixed(1) }}%</span>
						</div>
						<div class="system-metric">
							<span>Queue Length</span>
							<span>{{ system.queue_length || 0 }}</span>
						</div>
					</div>
				</div>
			</div>
		</div>

		<!-- System Alerts -->
		<div class="section-card alerts-section" v-if="alerts.length > 0">
			<div class="section-header">
				<h3>System Alerts</h3>
				<v-button 
					icon="clear_all" 
					@click="clearAllAlerts"
					small
					secondary
				>
					Clear All
				</v-button>
			</div>
			
			<div class="alerts-list">
				<div 
					v-for="alert in alerts" 
					:key="alert.id"
					class="alert-item"
					:class="alert.severity"
				>
					<div class="alert-header">
						<v-icon :name="getAlertIcon(alert.severity)" />
						<span class="alert-title">{{ alert.title }}</span>
						<span class="alert-time">{{ formatTime(alert.timestamp) }}</span>
						<v-button 
							icon="close" 
							@click="dismissAlert(alert.id)"
							small
							secondary
						/>
					</div>
					<div class="alert-message">{{ alert.message }}</div>
					<div class="alert-actions" v-if="alert.actions">
						<v-button 
							v-for="action in alert.actions"
							:key="action.id"
							@click="executeAlertAction(action)"
							small
							:kind="action.type === 'primary' ? 'primary' : 'secondary'"
						>
							{{ action.label }}
						</v-button>
					</div>
				</div>
			</div>
		</div>

		<!-- Performance History -->
		<div class="section-card" v-if="showDetailedMetrics">
			<div class="section-header">
				<h3>Performance History</h3>
				<div class="time-range-selector">
					<v-select
						v-model="selectedTimeRange"
						:items="timeRangeOptions"
						@change="updatePerformanceHistory"
						small
					/>
				</div>
			</div>
			
			<div class="performance-charts">
				<div class="chart-container">
					<h4>Resource Utilization</h4>
					<canvas ref="resourceChart" width="600" height="300"></canvas>
				</div>
				
				<div class="chart-container">
					<h4>Batch Processing Performance</h4>
					<canvas ref="performanceChart" width="600" height="300"></canvas>
				</div>
			</div>
		</div>

		<!-- System Information -->
		<div class="section-card system-info" v-if="showDetailedMetrics">
			<div class="section-header">
				<h3>System Information</h3>
			</div>
			
			<div class="info-grid">
				<div class="info-section">
					<h4>Hardware</h4>
					<div class="info-item">
						<span>CPU Model</span>
						<span>{{ systemInfo.cpu_model || 'N/A' }}</span>
					</div>
					<div class="info-item">
						<span>Total Memory</span>
						<span>{{ formatBytes(systemInfo.total_memory) }}</span>
					</div>
					<div class="info-item">
						<span>GPU Count</span>
						<span>{{ systemInfo.gpu_count || 0 }}</span>
					</div>
					<div class="info-item">
						<span>Disk Space</span>
						<span>{{ formatBytes(systemInfo.disk_space) }}</span>
					</div>
				</div>
				
				<div class="info-section">
					<h4>Software</h4>
					<div class="info-item">
						<span>OS Version</span>
						<span>{{ systemInfo.os_version || 'N/A' }}</span>
					</div>
					<div class="info-item">
						<span>Python Version</span>
						<span>{{ systemInfo.python_version || 'N/A' }}</span>
					</div>
					<div class="info-item">
						<span>Docker Version</span>
						<span>{{ systemInfo.docker_version || 'N/A' }}</span>
					</div>
					<div class="info-item">
						<span>Uptime</span>
						<span>{{ formatUptime(systemInfo.uptime_seconds) }}</span>
					</div>
				</div>
				
				<div class="info-section">
					<h4>Database</h4>
					<div class="info-item">
						<span>Connection Status</span>
						<span :class="systemInfo.db_status === 'connected' ? 'success' : 'error'">
							{{ systemInfo.db_status || 'Unknown' }}
						</span>
					</div>
					<div class="info-item">
						<span>Active Connections</span>
						<span>{{ systemInfo.db_connections || 0 }}</span>
					</div>
					<div class="info-item">
						<span>Query Performance</span>
						<span>{{ systemInfo.avg_query_time_ms }}ms avg</span>
					</div>
				</div>
				
				<div class="info-section">
					<h4>Cache (Redis)</h4>
					<div class="info-item">
						<span>Connection Status</span>
						<span :class="systemInfo.redis_status === 'connected' ? 'success' : 'error'">
							{{ systemInfo.redis_status || 'Unknown' }}
						</span>
					</div>
					<div class="info-item">
						<span>Memory Usage</span>
						<span>{{ formatBytes(systemInfo.redis_memory_usage) }}</span>
					</div>
					<div class="info-item">
						<span>Hit Rate</span>
						<span>{{ systemInfo.redis_hit_rate?.toFixed(1) }}%</span>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>

<script>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue';
import { useApi } from '@directus/extensions-sdk';
import Chart from 'chart.js/auto';

export default {
	props: {
		value: {
			type: Object,
			default: () => ({})
		},
		disabled: {
			type: Boolean,
			default: false
		},
		update_interval: {
			type: Number,
			default: 30
		},
		show_detailed_metrics: {
			type: Boolean,
			default: true
		},
		enable_alerts: {
			type: Boolean,
			default: true
		},
		alert_thresholds: {
			type: Object,
			default: () => ({
				cpu_warning: 70,
				cpu_critical: 85,
				memory_warning: 75,
				memory_critical: 85,
				gpu_warning: 80,
				gpu_critical: 90,
				disk_warning: 80,
				disk_critical: 90
			})
		}
	},
	setup(props, { emit }) {
		const api = useApi();
		
		// Reactive data
		const isLoading = ref(false);
		const lastUpdate = ref(new Date());
		const autoRefresh = ref(true);
		const refreshInterval = ref(null);
		
		// Display options
		const showBatchDetails = ref(false);
		const showAIDetails = ref(false);
		const showDetailedMetrics = computed(() => props.show_detailed_metrics);
		const selectedTimeRange = ref('1h');
		
		// System data
		const systemMetrics = ref({});
		const systemInfo = ref({});
		const batchStatus = ref({});
		const aiSystemsStatus = ref([]);
		const alerts = ref([]);
		const performanceHistory = ref([]);
		
		// System status computation
		const systemStatus = computed(() => {
			const cpu = systemMetrics.value.cpu_percent || 0;
			const memory = systemMetrics.value.memory_percent || 0;
			const gpu = getMaxGPUUtilization() || 0;
			const disk = systemMetrics.value.disk_usage_percent || 0;
			
			const criticalThreshold = 90;
			const warningThreshold = 75;
			
			if (cpu > criticalThreshold || memory > criticalThreshold || 
				gpu > criticalThreshold || disk > criticalThreshold) {
				return {
					status: 'critical',
					message: 'System Critical - Immediate attention required'
				};
			} else if (cpu > warningThreshold || memory > warningThreshold || 
					   gpu > warningThreshold || disk > warningThreshold) {
				return {
					status: 'warning',
					message: 'System Warning - Monitor closely'
				};
			} else {
				return {
					status: 'healthy',
					message: 'System Healthy - All systems operational'
				};
			}
		});
		
		// Chart references
		const throughputChart = ref(null);
		const resourceChart = ref(null);
		const performanceChart = ref(null);
		
		// Chart instances
		let throughputChartInstance = null;
		let resourceChartInstance = null;
		let performanceChartInstance = null;
		
		// Time range options
		const timeRangeOptions = [
			{ text: 'Last Hour', value: '1h' },
			{ text: 'Last 6 Hours', value: '6h' },
			{ text: 'Last 24 Hours', value: '24h' },
			{ text: 'Last 7 Days', value: '7d' }
		];
		
		// Methods
		const refreshData = async () => {
			if (isLoading.value) return;
			
			isLoading.value = true;
			try {
				await Promise.all([
					fetchSystemMetrics(),
					fetchBatchStatus(),
					fetchAISystemsStatus(),
					fetchSystemInfo(),
					fetchAlerts()
				]);
				lastUpdate.value = new Date();
			} catch (error) {
				console.error('Error refreshing dashboard data:', error);
				addAlert({
					title: 'Data Refresh Failed',
					message: 'Failed to refresh dashboard data. Please try again.',
					severity: 'error',
					timestamp: new Date()
				});
			} finally {
				isLoading.value = false;
			}
		};
		
		const fetchSystemMetrics = async () => {
			try {
				const response = await api.get('/system-health/metrics');
				systemMetrics.value = response.data || {};
			} catch (error) {
				console.error('Error fetching system metrics:', error);
			}
		};
		
		const fetchBatchStatus = async () => {
			try {
				const response = await api.get('/system-health/batch-status');
				batchStatus.value = response.data || {};
			} catch (error) {
				console.error('Error fetching batch status:', error);
			}
		};
		
		const fetchAISystemsStatus = async () => {
			try {
				const response = await api.get('/system-health/ai-systems');
				aiSystemsStatus.value = response.data || [];
			} catch (error) {
				console.error('Error fetching AI systems status:', error);
			}
		};
		
		const fetchSystemInfo = async () => {
			try {
				const response = await api.get('/system-health/info');
				systemInfo.value = response.data || {};
			} catch (error) {
				console.error('Error fetching system info:', error);
			}
		};
		
		const fetchAlerts = async () => {
			try {
				if (!props.enable_alerts) return;
				
				const response = await api.get('/system-health/alerts');
				const newAlerts = response.data || [];
				
				// Check for new critical alerts
				newAlerts.forEach(alert => {
					if (alert.severity === 'critical' && !alerts.value.find(a => a.id === alert.id)) {
						showNotification(alert);
					}
				});
				
				alerts.value = newAlerts;
			} catch (error) {
				console.error('Error fetching alerts:', error);
			}
		};
		
		const toggleAutoRefresh = () => {
			autoRefresh.value = !autoRefresh.value;
			if (autoRefresh.value) {
				startAutoRefresh();
			} else {
				stopAutoRefresh();
			}
		};
		
		const startAutoRefresh = () => {
			if (refreshInterval.value) {
				clearInterval(refreshInterval.value);
			}
			
			refreshInterval.value = setInterval(() => {
				refreshData();
			}, props.update_interval * 1000);
		};
		
		const stopAutoRefresh = () => {
			if (refreshInterval.value) {
				clearInterval(refreshInterval.value);
				refreshInterval.value = null;
			}
		};
		
		const exportHealthReport = async () => {
			try {
				const reportData = {
					timestamp: new Date().toISOString(),
					system_status: systemStatus.value,
					system_metrics: systemMetrics.value,
					batch_status: batchStatus.value,
					ai_systems_status: aiSystemsStatus.value,
					alerts: alerts.value,
					system_info: systemInfo.value
				};
				
				const blob = new Blob([JSON.stringify(reportData, null, 2)], {
					type: 'application/json'
				});
				
				const url = URL.createObjectURL(blob);
				const a = document.createElement('a');
				a.href = url;
				a.download = `system-health-report-${new Date().toISOString().split('T')[0]}.json`;
				document.body.appendChild(a);
				a.click();
				document.body.removeChild(a);
				URL.revokeObjectURL(url);
			} catch (error) {
				console.error('Error exporting health report:', error);
			}
		};
		
		const getMaxGPUUtilization = () => {
			const gpuUtils = systemMetrics.value.gpu_utilization || [];
			return gpuUtils.length > 0 ? Math.max(...gpuUtils) : 0;
		};
		
		const getMaxGPUMemory = () => {
			const gpuMemory = systemMetrics.value.gpu_memory_usage || [];
			return gpuMemory.length > 0 ? Math.max(...gpuMemory) : 0;
		};
		
		const getAlertClass = (value) => {
			if (!value || !props.alert_thresholds) return '';
			
			if (value >= props.alert_thresholds.cpu_critical ||
				value >= props.alert_thresholds.memory_critical ||
				value >= props.alert_thresholds.gpu_critical ||
				value >= props.alert_thresholds.disk_critical) {
				return 'critical';
			} else if (value >= props.alert_thresholds.cpu_warning ||
					   value >= props.alert_thresholds.memory_warning ||
					   value >= props.alert_thresholds.gpu_warning ||
					   value >= props.alert_thresholds.disk_warning) {
				return 'warning';
			}
			return 'normal';
		};
		
		const getStatusIcon = (status) => {
			switch (status) {
				case 'healthy': return 'check_circle';
				case 'warning': return 'warning';
				case 'critical': return 'error';
				default: return 'help';
			}
		};
		
		const getSystemIcon = (status) => {
			switch (status) {
				case 'online': return 'check_circle';
				case 'warning': return 'warning';
				case 'offline': return 'error';
				case 'maintenance': return 'build';
				default: return 'help';
			}
		};
		
		const getAlertIcon = (severity) => {
			switch (severity) {
				case 'info': return 'info';
				case 'warning': return 'warning';
				case 'error': return 'error';
				case 'critical': return 'emergency';
				default: return 'notification_important';
			}
		};
		
		const formatTime = (date) => {
			if (!date) return 'N/A';
			const d = new Date(date);
			return d.toLocaleTimeString();
		};
		
		const formatBytes = (bytes) => {
			if (!bytes || bytes === 0) return '0 B';
			const k = 1024;
			const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
			const i = Math.floor(Math.log(bytes) / Math.log(k));
			return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
		};
		
		const formatUptime = (seconds) => {
			if (!seconds) return 'N/A';
			const days = Math.floor(seconds / 86400);
			const hours = Math.floor((seconds % 86400) / 3600);
			const minutes = Math.floor((seconds % 3600) / 60);
			return `${days}d ${hours}h ${minutes}m`;
		};
		
		const addAlert = (alert) => {
			const newAlert = {
				id: Date.now() + Math.random(),
				...alert
			};
			alerts.value.unshift(newAlert);
		};
		
		const dismissAlert = (alertId) => {
			alerts.value = alerts.value.filter(alert => alert.id !== alertId);
		};
		
		const clearAllAlerts = () => {
			alerts.value = [];
		};
		
		const executeAlertAction = async (action) => {
			try {
				await api.post(`/system-health/alert-actions/${action.id}`);
				addAlert({
					title: 'Action Executed',
					message: `Successfully executed: ${action.label}`,
					severity: 'info',
					timestamp: new Date()
				});
			} catch (error) {
				addAlert({
					title: 'Action Failed',
					message: `Failed to execute: ${action.label}`,
					severity: 'error',
					timestamp: new Date()
				});
			}
		};
		
		const showNotification = (alert) => {
			if ('Notification' in window && Notification.permission === 'granted') {
				new Notification(`System Alert: ${alert.title}`, {
					body: alert.message,
					icon: '/admin/favicon.ico'
				});
			}
		};
		
		const updatePerformanceHistory = async () => {
			try {
				const response = await api.get(`/system-health/history?range=${selectedTimeRange.value}`);
				performanceHistory.value = response.data || [];
				updateCharts();
			} catch (error) {
				console.error('Error fetching performance history:', error);
			}
		};
		
		const initializeCharts = () => {
			// Initialize throughput chart
			if (throughputChart.value) {
				throughputChartInstance = new Chart(throughputChart.value, {
					type: 'line',
					data: {
						labels: [],
						datasets: [{
							label: 'Batches/Hour',
							data: [],
							borderColor: 'rgb(75, 192, 192)',
							tension: 0.1
						}]
					},
					options: {
						responsive: true,
						maintainAspectRatio: false,
						scales: {
							y: {
								beginAtZero: true
							}
						}
					}
				});
			}
			
			// Initialize resource chart
			if (resourceChart.value) {
				resourceChartInstance = new Chart(resourceChart.value, {
					type: 'line',
					data: {
						labels: [],
						datasets: [
							{
								label: 'CPU %',
								data: [],
								borderColor: 'rgb(255, 99, 132)',
								tension: 0.1
							},
							{
								label: 'Memory %',
								data: [],
								borderColor: 'rgb(54, 162, 235)',
								tension: 0.1
							},
							{
								label: 'GPU %',
								data: [],
								borderColor: 'rgb(255, 205, 86)',
								tension: 0.1
							}
						]
					},
					options: {
						responsive: true,
						maintainAspectRatio: false,
						scales: {
							y: {
								beginAtZero: true,
								max: 100
							}
						}
					}
				});
			}
			
			// Initialize performance chart
			if (performanceChart.value) {
				performanceChartInstance = new Chart(performanceChart.value, {
					type: 'bar',
					data: {
						labels: [],
						datasets: [{
							label: 'Avg Response Time (ms)',
							data: [],
							backgroundColor: 'rgba(153, 102, 255, 0.2)',
							borderColor: 'rgb(153, 102, 255)',
							borderWidth: 1
						}]
					},
					options: {
						responsive: true,
						maintainAspectRatio: false,
						scales: {
							y: {
								beginAtZero: true
							}
						}
					}
				});
			}
		};
		
		const updateCharts = () => {
			// Update charts with performance history data
			if (performanceHistory.value.length > 0) {
				const labels = performanceHistory.value.map(point => 
					new Date(point.timestamp).toLocaleTimeString()
				);
				
				// Update throughput chart
				if (throughputChartInstance) {
					throughputChartInstance.data.labels = labels;
					throughputChartInstance.data.datasets[0].data = performanceHistory.value.map(point => 
						point.batches_per_hour || 0
					);
					throughputChartInstance.update();
				}
				
				// Update resource chart
				if (resourceChartInstance) {
					resourceChartInstance.data.labels = labels;
					resourceChartInstance.data.datasets[0].data = performanceHistory.value.map(point => 
						point.cpu_percent || 0
					);
					resourceChartInstance.data.datasets[1].data = performanceHistory.value.map(point => 
						point.memory_percent || 0
					);
					resourceChartInstance.data.datasets[2].data = performanceHistory.value.map(point => 
						point.gpu_utilization || 0
					);
					resourceChartInstance.update();
				}
				
				// Update performance chart
				if (performanceChartInstance) {
					performanceChartInstance.data.labels = labels;
					performanceChartInstance.data.datasets[0].data = performanceHistory.value.map(point => 
						point.avg_response_time_ms || 0
					);
					performanceChartInstance.update();
				}
			}
		};
		
		// Lifecycle
		onMounted(async () => {
			// Request notification permission
			if ('Notification' in window && Notification.permission === 'default') {
				Notification.requestPermission();
			}
			
			// Initial data load
			await refreshData();
			
			// Start auto-refresh
			if (autoRefresh.value) {
				startAutoRefresh();
			}
			
			// Initialize charts
			setTimeout(() => {
				initializeCharts();
				updatePerformanceHistory();
			}, 100);
		});
		
		onUnmounted(() => {
			stopAutoRefresh();
			
			// Cleanup charts
			if (throughputChartInstance) throughputChartInstance.destroy();
			if (resourceChartInstance) resourceChartInstance.destroy();
			if (performanceChartInstance) performanceChartInstance.destroy();
		});
		
		// Watch for prop changes
		watch(() => props.update_interval, (newInterval) => {
			if (autoRefresh.value) {
				stopAutoRefresh();
				startAutoRefresh();
			}
		});
		
		return {
			// Reactive data
			isLoading,
			lastUpdate,
			autoRefresh,
			showBatchDetails,
			showAIDetails,
			showDetailedMetrics,
			selectedTimeRange,
			systemMetrics,
			systemInfo,
			batchStatus,
			aiSystemsStatus,
			alerts,
			systemStatus,
			timeRangeOptions,
			
			// Chart refs
			throughputChart,
			resourceChart,
			performanceChart,
			
			// Methods
			refreshData,
			toggleAutoRefresh,
			exportHealthReport,
			getMaxGPUUtilization,
			getMaxGPUMemory,
			getAlertClass,
			getStatusIcon,
			getSystemIcon,
			getAlertIcon,
			formatTime,
			formatBytes,
			formatUptime,
			dismissAlert,
			clearAllAlerts,
			executeAlertAction,
			updatePerformanceHistory
		};
	}
}
</script>

<style scoped>
.system-health-dashboard {
	padding: 20px;
	background: var(--background-page);
	min-height: 100vh;
}

.dashboard-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 24px;
	padding: 16px 24px;
	background: var(--background-normal);
	border-radius: 8px;
	box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.system-status-indicator {
	display: flex;
	align-items: center;
	gap: 12px;
	font-size: 16px;
	font-weight: 600;
}

.system-status-indicator.healthy {
	color: var(--success);
}

.system-status-indicator.warning {
	color: var(--warning);
}

.system-status-indicator.critical {
	color: var(--danger);
}

.last-updated {
	font-size: 12px;
	color: var(--foreground-subdued);
	font-weight: normal;
}

.dashboard-controls {
	display: flex;
	gap: 8px;
}

.overview-cards {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
	gap: 20px;
	margin-bottom: 24px;
}

.metric-card {
	background: var(--background-normal);
	border-radius: 8px;
	padding: 20px;
	box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
	border-left: 4px solid var(--primary);
}

.metric-card.warning {
	border-left-color: var(--warning);
}

.metric-card.critical {
	border-left-color: var(--danger);
}

.card-header {
	display: flex;
	align-items: center;
	gap: 12px;
	margin-bottom: 16px;
}

.card-title {
	font-weight: 600;
	font-size: 14px;
	flex: 1;
}

.metric-value {
	font-size: 24px;
	font-weight: 700;
	color: var(--primary);
}

.progress-bar {
	width: 100%;
	height: 8px;
	background: var(--background-subdued);
	border-radius: 4px;
	overflow: hidden;
	margin-bottom: 12px;
}

.progress-fill {
	height: 100%;
	background: var(--primary);
	transition: width 0.3s ease;
}

.metric-card.warning .progress-fill {
	background: var(--warning);
}

.metric-card.critical .progress-fill {
	background: var(--danger);
}

.metric-details {
	display: flex;
	justify-content: space-between;
	font-size: 12px;
	color: var(--foreground-subdued);
}

.section-card {
	background: var(--background-normal);
	border-radius: 8px;
	padding: 24px;
	box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
	margin-bottom: 24px;
}

.section-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 20px;
	padding-bottom: 12px;
	border-bottom: 1px solid var(--border-subdued);
}

.section-header h3 {
	margin: 0;
	font-size: 18px;
	font-weight: 600;
}

.batch-overview {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
	gap: 20px;
	margin-bottom: 20px;
}

.batch-metric {
	text-align: center;
}

.metric-label {
	display: block;
	font-size: 12px;
	color: var(--foreground-subdued);
	margin-bottom: 8px;
}

.metric-value {
	display: block;
	font-size: 24px;
	font-weight: 700;
	color: var(--primary);
}

.metric-value.large {
	font-size: 32px;
}

.metric-value.error {
	color: var(--danger);
}

.throughput-chart {
	margin-top: 16px;
}

.ai-systems-grid {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
	gap: 16px;
}

.ai-system-card {
	background: var(--background-subdued);
	border-radius: 6px;
	padding: 16px;
	border-left: 4px solid var(--success);
}

.ai-system-card.warning {
	border-left-color: var(--warning);
}

.ai-system-card.offline {
	border-left-color: var(--danger);
}

.system-header {
	display: flex;
	align-items: center;
	gap: 8px;
	margin-bottom: 12px;
}

.system-name {
	font-weight: 600;
	flex: 1;
}

.system-status {
	font-size: 12px;
	padding: 2px 8px;
	border-radius: 12px;
	background: var(--success);
	color: white;
	text-transform: uppercase;
}

.ai-system-card.warning .system-status {
	background: var(--warning);
}

.ai-system-card.offline .system-status {
	background: var(--danger);
}

.system-metrics {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
	gap: 8px;
}

.system-metric {
	display: flex;
	flex-direction: column;
	font-size: 12px;
}

.system-metric span:first-child {
	color: var(--foreground-subdued);
	margin-bottom: 4px;
}

.system-metric span:last-child {
	font-weight: 600;
}

.alerts-section {
	border-left: 4px solid var(--warning);
}

.alerts-list {
	display: flex;
	flex-direction: column;
	gap: 12px;
}

.alert-item {
	padding: 16px;
	border-radius: 6px;
	background: var(--background-subdued);
}

.alert-item.warning {
	background: rgba(var(--warning-rgb), 0.1);
	border: 1px solid var(--warning);
}

.alert-item.error,
.alert-item.critical {
	background: rgba(var(--danger-rgb), 0.1);
	border: 1px solid var(--danger);
}

.alert-header {
	display: flex;
	align-items: center;
	gap: 8px;
	margin-bottom: 8px;
}

.alert-title {
	font-weight: 600;
	flex: 1;
}

.alert-time {
	font-size: 12px;
	color: var(--foreground-subdued);
}

.alert-message {
	font-size: 14px;
	margin-bottom: 12px;
	color: var(--foreground-normal);
}

.alert-actions {
	display: flex;
	gap: 8px;
}

.performance-charts {
	display: grid;
	grid-template-columns: 1fr 1fr;
	gap: 24px;
}

.chart-container {
	position: relative;
}

.chart-container h4 {
	margin: 0 0 16px 0;
	font-size: 14px;
	font-weight: 600;
}

.chart-container canvas {
	max-height: 300px;
}

.time-range-selector {
	min-width: 120px;
}

.info-grid {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
	gap: 24px;
}

.info-section h4 {
	margin: 0 0 16px 0;
	font-size: 14px;
	font-weight: 600;
	color: var(--primary);
	border-bottom: 1px solid var(--border-subdued);
	padding-bottom: 8px;
}

.info-item {
	display: flex;
	justify-content: space-between;
	padding: 8px 0;
	border-bottom: 1px solid var(--border-subdued);
	font-size: 13px;
}

.info-item:last-child {
	border-bottom: none;
}

.info-item span:first-child {
	color: var(--foreground-subdued);
}

.info-item span:last-child {
	font-weight: 500;
}

.info-item .success {
	color: var(--success);
}

.info-item .error {
	color: var(--danger);
}

@media (max-width: 768px) {
	.system-health-dashboard {
		padding: 12px;
	}
	
	.dashboard-header {
		flex-direction: column;
		gap: 16px;
		text-align: center;
	}
	
	.overview-cards {
		grid-template-columns: 1fr;
	}
	
	.performance-charts {
		grid-template-columns: 1fr;
	}
	
	.info-grid {
		grid-template-columns: 1fr;
	}
}
</style>
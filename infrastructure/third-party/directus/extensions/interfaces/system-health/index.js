/**
 * System Health Dashboard Interface
 * Comprehensive system health monitoring and alerting dashboard
 */

import { defineInterface } from '@directus/extensions-sdk';
import InterfaceComponent from './system-health-dashboard.vue';

export default defineInterface({
	id: 'system-health-dashboard',
	name: 'System Health Dashboard',
	description: 'Comprehensive system health monitoring with real-time metrics and alerting',
	icon: 'monitor_heart',
	component: InterfaceComponent,
	types: ['json'],
	localTypes: ['standard'],
	group: 'other',
	options: [
		{
			field: 'update_interval',
			name: 'Update Interval (seconds)',
			type: 'integer',
			meta: {
				width: 'half',
				interface: 'input',
				default_value: 30
			}
		},
		{
			field: 'show_detailed_metrics',
			name: 'Show Detailed Metrics',
			type: 'boolean',
			meta: {
				width: 'half',
				interface: 'boolean',
				default_value: true
			}
		},
		{
			field: 'enable_alerts',
			name: 'Enable Alerts',
			type: 'boolean',
			meta: {
				width: 'half',
				interface: 'boolean',
				default_value: true
			}
		},
		{
			field: 'alert_thresholds',
			name: 'Alert Thresholds',
			type: 'json',
			meta: {
				width: 'full',
				interface: 'input-code',
				options: {
					language: 'json'
				},
				default_value: JSON.stringify({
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
		}
	]
});
/**
 * Batch Monitor Dashboard Module for Directus
 * Real-time batch processing progress monitoring with WebSocket integration
 */

export default {
	id: 'batch-monitor-dashboard',
	name: 'Batch Monitor',
	icon: 'batch_prediction',
	routes: [
		{
			name: 'batch-monitor',
			path: '',
			component: () => import('./batch-monitor-view.vue'),
		},
	],
	preRegisterCheck(user, permissions) {
		// Allow access for authenticated users (simplified check)
		return true;
	},
};
/**
 * Batch Video Upload Module for Directus
 * Drag-and-drop interface for batch video processing workflow
 */

export default {
	id: 'batch-video-upload',
	name: 'Batch Video Upload',
	icon: 'video_library',
	routes: [
		{
			name: 'batch-video-upload',
			path: '',
			component: () => import('./batch-video-upload.vue'),
		},
	],
	preRegisterCheck(user, permissions) {
		// Allow access for authenticated users (simplified check)
		return true;
	},
};
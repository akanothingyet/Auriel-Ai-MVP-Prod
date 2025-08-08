/**
 * Video Clips Viewer Interface
 * Displays generated video clips with preview and download functionality
 */

export default {
	id: 'video-clips-viewer',
	name: 'Video Clips Viewer',
	description: 'View and manage AI-generated video clips with preview functionality',
	icon: 'movie',
	component: () => import('./video-clips-viewer.vue'),
	types: ['json'],
	options: [
		{
			field: 'showPreview',
			name: 'Show Video Preview',
			type: 'boolean',
			meta: {
				width: 'half',
				interface: 'boolean',
			},
			schema: {
				default_value: true,
			},
		},
		{
			field: 'showDownloadButton',
			name: 'Show Download Button',
			type: 'boolean',
			meta: {
				width: 'half',
				interface: 'boolean',
			},
			schema: {
				default_value: true,
			},
		},
		{
			field: 'maxClipsToShow',
			name: 'Max Clips to Display',
			type: 'integer',
			meta: {
				width: 'half',
				interface: 'input',
			},
			schema: {
				default_value: 10,
			},
		},
	],
};
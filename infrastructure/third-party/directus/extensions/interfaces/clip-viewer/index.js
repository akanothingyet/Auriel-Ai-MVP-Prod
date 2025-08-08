import { defineInterface } from '@directus/extensions-sdk';
import InterfaceClipViewer from './clip-viewer.vue';

export default defineInterface({
    id: 'clip-viewer',
    name: 'Clip Viewer',
    description: 'View and export video clips with playback controls',
    icon: 'play_circle',
    component: InterfaceClipViewer,
    options: null,
    types: ['json'],
    localTypes: ['object'],
    group: 'presentation',
    recommendedDisplays: ['raw']
});
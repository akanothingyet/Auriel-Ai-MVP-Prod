import { defineModule } from '@directus/extensions-sdk';
import ModuleComponent from './video-workflow-dashboard.vue';

export default defineModule({
    id: 'video-workflow-dashboard',
    name: 'Video Workflow',
    icon: 'video_library',
    routes: [
        {
            name: 'video-workflow-dashboard',
            path: '',
            component: ModuleComponent,
        },
    ],
    preRegisterCheck(user, permissions) {
        return permissions.some(permission => permission.collection === 'videos' && permission.action === 'read');
    },
});
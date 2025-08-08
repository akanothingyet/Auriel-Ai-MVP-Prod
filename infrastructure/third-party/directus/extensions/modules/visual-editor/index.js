import { defineModule } from '@directus/extensions-sdk';
import ModuleComponent from './module.vue';

export default defineModule({
    id: 'visual-editor',
    name: 'Visual Editor',
    icon: 'brush',
    routes: [
        {
            path: '',
            component: ModuleComponent
        }
    ],
    preRegisterCheck(user, permissions) {
        return user.role.admin_access === true;
    }
});
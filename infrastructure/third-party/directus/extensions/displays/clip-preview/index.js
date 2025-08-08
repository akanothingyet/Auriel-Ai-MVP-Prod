import { defineDisplay } from '@directus/extensions-sdk';
import DisplayComponent from './clip-preview.vue';

export default defineDisplay({
    id: 'clip-preview',
    name: 'Clip Preview',
    icon: 'movie',
    description: 'Preview video clips with playback controls',
    component: DisplayComponent,
    options: [
        {
            field: 'width',
            name: 'Width',
            type: 'integer',
            meta: {
                width: 'half',
                interface: 'input',
                options: {
                    placeholder: '320'
                }
            },
            schema: {
                default_value: 320
            }
        },
        {
            field: 'height', 
            name: 'Height',
            type: 'integer',
            meta: {
                width: 'half',
                interface: 'input',
                options: {
                    placeholder: '180'
                }
            },
            schema: {
                default_value: 180
            }
        },
        {
            field: 'show_controls',
            name: 'Show Video Controls',
            type: 'boolean',
            meta: {
                width: 'half',
                interface: 'boolean',
                options: {
                    label: 'Show playback controls'
                }
            },
            schema: {
                default_value: true
            }
        },
        {
            field: 'show_timeline',
            name: 'Show Clip Timeline',
            type: 'boolean', 
            meta: {
                width: 'half',
                interface: 'boolean',
                options: {
                    label: 'Show clip region on timeline'
                }
            },
            schema: {
                default_value: true
            }
        },
        {
            field: 'autoplay',
            name: 'Autoplay',
            type: 'boolean',
            meta: {
                width: 'half',
                interface: 'boolean',
                options: {
                    label: 'Start playing automatically'
                }
            },
            schema: {
                default_value: false
            }
        }
    ],
    types: ['json', 'uuid']
});
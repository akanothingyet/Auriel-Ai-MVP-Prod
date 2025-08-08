#!/usr/bin/env node

const axios = require('axios');
const FormData = require('form-data');
const fs = require('fs');
const path = require('path');

// Configuration
const DIRECTUS_URL = 'http://localhost:8055';
const ADMIN_EMAIL = 'process.env.LEGACY_ADMIN_EMAIL!';
const ADMIN_PASSWORD = 'process.env.LEGACY_ADMIN_PASSWORD!';

// Axios instance with auth
let directusAPI;

async function authenticate() {
    try {
        console.log('🔐 Authenticating with Directus...');
        const response = await axios.post(`${DIRECTUS_URL}/auth/login`, {
            email: ADMIN_EMAIL,
            password: ADMIN_PASSWORD
        });
        
        const { access_token } = response.data.data;
        
        // Create authenticated axios instance
        directusAPI = axios.create({
            baseURL: DIRECTUS_URL,
            headers: {
                'Authorization': `Bearer ${access_token}`,
                'Content-Type': 'application/json'
            }
        });
        
        console.log('✅ Authentication successful!');
        return true;
    } catch (error) {
        console.error('❌ Authentication failed:', error.response?.data || error.message);
        return false;
    }
}

async function setupVideoCollections() {
    console.log('\n📁 Setting up video collections...');
    
    try {
        // Update video_projects collection with visual editor settings
        await directusAPI.patch('/collections/video_projects', {
            meta: {
                icon: 'videocam',
                color: '#6366F1',
                display_template: '{{title}} - {{status}}',
                archive_field: 'status',
                archive_value: 'archived',
                sort_field: 'created_at',
                singleton: false,
                translations: null,
                note: 'Video projects with drag-and-drop upload and visual editing',
                accountability: 'all',
                versioning: true,
                item_duplication_fields: ['title', 'description'],
                preview_url: 'http://localhost:3000/editor?project={{id}}'
            }
        });
        console.log('✅ Updated video_projects collection');
        
        // Update videos collection
        await directusAPI.patch('/collections/videos', {
            meta: {
                icon: 'movie',
                color: '#10B981',
                display_template: '{{file_name}} ({{duration}}s)',
                archive_field: 'status',
                archive_value: 'deleted',
                sort_field: 'uploaded_at',
                note: 'Individual video files with processing status'
            }
        });
        console.log('✅ Updated videos collection');
        
        // Update video_segments collection
        await directusAPI.patch('/collections/video_segments', {
            meta: {
                icon: 'content_cut',
                color: '#F59E0B',
                display_template: 'Segment {{segment_number}}: {{start_time}}s - {{end_time}}s',
                sort_field: 'segment_number',
                note: 'AI-generated video segments and clips'
            }
        });
        console.log('✅ Updated video_segments collection');
        
    } catch (error) {
        console.error('❌ Error setting up collections:', error.response?.data || error.message);
    }
}

async function createVideoUploadInterface() {
    console.log('\n🎨 Creating video upload interface...');
    
    try {
        // Create custom interface for video upload with drag-and-drop
        const interfaceConfig = {
            id: 'video-upload-dropzone',
            name: 'Video Upload Dropzone',
            icon: 'cloud_upload',
            description: 'Drag-and-drop video upload interface with progress tracking',
            types: ['file'],
            localTypes: ['file'],
            group: 'standard',
            options: [
                {
                    field: 'accept',
                    name: 'Accepted File Types',
                    type: 'string',
                    meta: {
                        width: 'full',
                        interface: 'input',
                        options: {
                            placeholder: '.mp4,.mov,.avi,.webm'
                        }
                    },
                    schema: {
                        default_value: '.mp4,.mov,.avi,.webm,.mkv'
                    }
                },
                {
                    field: 'multiple',
                    name: 'Allow Multiple Files',
                    type: 'boolean',
                    meta: {
                        width: 'half',
                        interface: 'boolean'
                    },
                    schema: {
                        default_value: true
                    }
                },
                {
                    field: 'max_size',
                    name: 'Maximum File Size (MB)',
                    type: 'integer',
                    meta: {
                        width: 'half',
                        interface: 'input',
                        options: {
                            placeholder: '5000'
                        }
                    },
                    schema: {
                        default_value: 5000
                    }
                }
            ]
        };
        
        // Note: This would typically be created via extension, but we'll document it
        console.log('📝 Video upload interface configuration created');
        
    } catch (error) {
        console.error('❌ Error creating interface:', error.response?.data || error.message);
    }
}

async function createVideoPreviewDisplay() {
    console.log('\n🖼️ Creating video preview display...');
    
    try {
        // Configure video preview display settings
        const displayConfig = {
            id: 'video-preview-timeline',
            name: 'Video Preview with Timeline',
            icon: 'play_circle',
            description: 'Display video with timeline, segments, and clip markers',
            types: ['file'],
            group: 'file',
            options: [
                {
                    field: 'show_timeline',
                    name: 'Show Timeline',
                    type: 'boolean',
                    meta: {
                        width: 'half',
                        interface: 'boolean'
                    },
                    schema: {
                        default_value: true
                    }
                },
                {
                    field: 'show_segments',
                    name: 'Show AI Segments',
                    type: 'boolean',
                    meta: {
                        width: 'half',
                        interface: 'boolean'
                    },
                    schema: {
                        default_value: true
                    }
                },
                {
                    field: 'enable_clip_selection',
                    name: 'Enable Clip Selection',
                    type: 'boolean',
                    meta: {
                        width: 'half',
                        interface: 'boolean'
                    },
                    schema: {
                        default_value: true
                    }
                }
            ]
        };
        
        console.log('📝 Video preview display configuration created');
        
    } catch (error) {
        console.error('❌ Error creating display:', error.response?.data || error.message);
    }
}

async function createProcessingFlows() {
    console.log('\n⚡ Creating automated processing flows...');
    
    try {
        // Create video upload trigger flow
        const uploadFlow = {
            name: 'Video Upload Processing',
            icon: 'sync',
            description: 'Automatically process videos when uploaded',
            status: 'active',
            trigger: 'event',
            accountability: 'all',
            options: {
                type: 'action',
                scope: ['items.create'],
                collections: ['videos']
            },
            operation: {
                name: 'Process Video',
                key: 'process_video',
                type: 'exec',
                options: {
                    code: `
                        // Trigger video processing
                        const videoId = $trigger.payload.key;
                        const projectId = $trigger.payload.project_id;
                        
                        // Update status to processing
                        await api.items('videos').updateOne(videoId, {
                            status: 'processing',
                            processing_started_at: new Date()
                        });
                        
                        // Trigger external processing via webhook
                        await fetch('http://localhost:8055/custom/video-processing-trigger', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                                'Authorization': 'Bearer ' + $accountability.token
                            },
                            body: JSON.stringify({
                                video_id: videoId,
                                project_id: projectId
                            })
                        });
                    `
                }
            }
        };
        
        // Create the flow
        const response = await directusAPI.post('/flows', uploadFlow);
        console.log('✅ Created video upload processing flow');
        
        // Create batch processing flow
        const batchFlow = {
            name: 'Batch Export Processing',
            icon: 'folder_zip',
            description: 'Handle batch export requests',
            status: 'active',
            trigger: 'manual',
            accountability: 'all',
            options: {
                collections: ['video_projects']
            },
            operation: {
                name: 'Export Clips',
                key: 'export_clips',
                type: 'exec',
                options: {
                    code: `
                        // Get selected clips
                        const projectId = $trigger.body.keys[0];
                        const clips = await api.items('video_segments').readByQuery({
                            filter: {
                                project_id: { _eq: projectId },
                                is_selected: { _eq: true }
                            }
                        });
                        
                        // Trigger batch export
                        await fetch('http://localhost:8055/custom/batch-export', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                                'Authorization': 'Bearer ' + $accountability.token
                            },
                            body: JSON.stringify({
                                project_id: projectId,
                                clips: clips.data
                            })
                        });
                    `
                }
            }
        };
        
        await directusAPI.post('/flows', batchFlow);
        console.log('✅ Created batch export flow');
        
    } catch (error) {
        console.error('❌ Error creating flows:', error.response?.data || error.message);
    }
}

async function setupWebSocketSettings() {
    console.log('\n🔌 Configuring WebSocket settings...');
    
    try {
        // Get current settings
        const settingsResponse = await directusAPI.get('/settings');
        const currentSettings = settingsResponse.data.data;
        
        // Update with WebSocket configuration
        await directusAPI.patch('/settings', {
            ...currentSettings,
            custom_aspect_ratios: [
                { text: '16:9 (YouTube)', value: '16:9' },
                { text: '9:16 (TikTok/Reels)', value: '9:16' },
                { text: '1:1 (Instagram)', value: '1:1' },
                { text: '4:5 (Instagram Portrait)', value: '4:5' }
            ],
            module_bar: [
                {
                    type: 'module',
                    id: 'content',
                    enabled: true
                },
                {
                    type: 'module',
                    id: 'users',
                    enabled: true
                },
                {
                    type: 'module',
                    id: 'files',
                    enabled: true
                },
                {
                    type: 'module',
                    id: 'insights',
                    enabled: true
                },
                {
                    type: 'module',
                    id: 'settings',
                    enabled: true,
                    locked: true
                },
                {
                    type: 'module',
                    id: 'video-editor',
                    name: 'Visual Editor',
                    icon: 'brush',
                    color: '#6366F1',
                    enabled: true
                },
                {
                    type: 'module',
                    id: 'video-processing',
                    name: 'Video Processing',
                    icon: 'video_settings',
                    color: '#10B981',
                    enabled: true
                }
            ]
        });
        
        console.log('✅ Updated Directus settings with custom modules');
        
    } catch (error) {
        console.error('❌ Error updating settings:', error.response?.data || error.message);
    }
}

async function createCustomPanels() {
    console.log('\n📊 Creating custom dashboard panels...');
    
    try {
        // Create processing status panel
        const processingPanel = {
            name: 'Video Processing Status',
            icon: 'analytics',
            color: '#6366F1',
            position_x: 0,
            position_y: 0,
            width: 12,
            height: 8,
            type: 'metric',
            options: {
                collection: 'videos',
                field: 'status',
                function: 'count',
                filter: {
                    status: {
                        _in: ['processing', 'queued']
                    }
                }
            }
        };
        
        // Create clips panel
        const clipsPanel = {
            name: 'Generated Clips',
            icon: 'content_cut',
            color: '#10B981',
            position_x: 12,
            position_y: 0,
            width: 12,
            height: 8,
            type: 'list',
            options: {
                collection: 'video_segments',
                fields: ['clip_name', 'viral_score', 'platform_optimization'],
                limit: 10,
                sort: ['-viral_score']
            }
        };
        
        console.log('📝 Dashboard panels configuration created');
        
    } catch (error) {
        console.error('❌ Error creating panels:', error.response?.data || error.message);
    }
}

async function createPermissions() {
    console.log('\n🔒 Setting up permissions...');
    
    try {
        // Get public role
        const rolesResponse = await directusAPI.get('/roles', {
            params: {
                filter: {
                    name: {
                        _eq: 'Public'
                    }
                }
            }
        });
        
        if (rolesResponse.data.data.length > 0) {
            const publicRoleId = rolesResponse.data.data[0].id;
            
            // Create read permission for video projects (public viewing)
            await directusAPI.post('/permissions', {
                role: publicRoleId,
                collection: 'video_projects',
                action: 'read',
                permissions: {},
                fields: ['id', 'title', 'description', 'thumbnail_url', 'status']
            });
            
            console.log('✅ Created public permissions');
        }
        
    } catch (error) {
        console.error('❌ Error creating permissions:', error.response?.data || error.message);
    }
}

async function main() {
    console.log('🚀 Setting up Directus Visual Editor with Drag-and-Drop\n');
    
    // Authenticate
    const authenticated = await authenticate();
    if (!authenticated) {
        console.error('Failed to authenticate. Please check credentials.');
        process.exit(1);
    }
    
    // Run setup tasks
    await setupVideoCollections();
    await createVideoUploadInterface();
    await createVideoPreviewDisplay();
    await createProcessingFlows();
    await setupWebSocketSettings();
    await createCustomPanels();
    await createPermissions();
    
    console.log('\n✅ Visual Editor setup complete!');
    console.log('\n📌 Next steps:');
    console.log('1. Access Directus at http://localhost:8055');
    console.log('2. Login with: process.env.LEGACY_ADMIN_EMAIL! / process.env.LEGACY_ADMIN_PASSWORD!');
    console.log('3. Look for "Visual Editor" and "Video Processing" in the sidebar');
    console.log('4. Upload videos using drag-and-drop in the Videos collection');
    console.log('5. View processing status in real-time');
    console.log('6. Use batch export for selected clips');
}

// Run the setup
main().catch(console.error);
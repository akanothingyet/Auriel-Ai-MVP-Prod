#!/usr/bin/env node

const axios = require('axios');

// Determine if running in Docker environment
const isDocker = process.env.DOCKER_CONTAINER === 'true' || process.env.NODE_ENV === 'production';

// Directus configuration
const DIRECTUS_URL = process.env.DIRECTUS_URL || (isDocker ? 'http://directus:8055' : 'http://localhost:8055');
const ACCESS_TOKEN = process.env.DIRECTUS_TOKEN || 'process.env.JWT_SECRET!';

// Your Next.js dashboard URL
const FRONTEND_URL = process.env.FRONTEND_URL || process.env.PUBLIC_URL || 'http://localhost:3000';

async function setupDirectusVisualEditor() {
  console.log('🎯 Setting up Directus Visual Editor...\n');

  try {
    // Step 1: Enable Visual Editor module in Directus
    console.log('📦 Step 1: Enabling Visual Editor module...');
    
    await axios.patch(
      `${DIRECTUS_URL}/settings`,
      {
        // Enable Visual Editor module
        module_bar: [
          'content',
          'users',
          'files',
          'insights',
          'settings',
          'visual-editor'  // Add Visual Editor to module bar
        ],
        // Configure Visual Editor settings
        visual_editor_enabled: true,
        visual_editor_urls: [FRONTEND_URL],
        // CORS settings for Visual Editor
        cors_enabled: true,
        cors_origin: [FRONTEND_URL, 'http://localhost:3000', 'http://127.0.0.1:3000'],
        cors_methods: ['GET', 'POST', 'PATCH', 'PUT', 'DELETE', 'OPTIONS'],
        cors_allowed_headers: ['Content-Type', 'Authorization', 'X-Requested-With'],
        cors_exposed_headers: ['Content-Range', 'X-Content-Range'],
        cors_credentials: true,
        cors_max_age: 86400,
        // Cache settings for Visual Editor
        cache_auto_purge: true,
        cache_control_s_maxage: 0,
        cache_enabled: true
      },
      {
        headers: {
          'Authorization': `Bearer ${ACCESS_TOKEN}`,
          'Content-Type': 'application/json'
        }
      }
    );
    console.log('✅ Visual Editor module enabled in Directus');

    // Step 2: Configure Visual Editor URLs
    console.log('\n🌐 Step 2: Configuring Visual Editor URLs...');
    
    const visualEditorConfig = {
      urls: [
        {
          url: `${FRONTEND_URL}/editor`,
          name: 'Video Editor',
          icon: 'videocam'
        },
        {
          url: `${FRONTEND_URL}/projects`,
          name: 'Project Dashboard', 
          icon: 'dashboard'
        },
        {
          url: `${FRONTEND_URL}/upload`,
          name: 'Upload Center',
          icon: 'upload'
        }
      ]
    };

    await axios.patch(
      `${DIRECTUS_URL}/settings`,
      {
        visual_editor_config: visualEditorConfig
      },
      {
        headers: {
          'Authorization': `Bearer ${ACCESS_TOKEN}`,
          'Content-Type': 'application/json'
        }
      }
    );
    console.log('✅ Visual Editor URLs configured');

    // Step 3: Update video collections to use Visual Editor
    console.log('\n🎥 Step 3: Updating video collections for Visual Editor...');
    
    const collectionsToUpdate = [
      {
        collection: 'video_projects',
        meta: {
          visual_editor_enabled: true,
          visual_editor_url: `${FRONTEND_URL}/editor`,
          visual_editor_fields: ['title', 'description', 'platform', 'tags', 'status']
        }
      },
      {
        collection: 'generated_clips',
        meta: {
          visual_editor_enabled: true,
          visual_editor_url: `${FRONTEND_URL}/editor`,
          visual_editor_fields: ['clip_name', 'viral_score', 'start_time', 'end_time']
        }
      },
      {
        collection: 'ai_analysis',
        meta: {
          visual_editor_enabled: true,
          visual_editor_url: `${FRONTEND_URL}/editor`,
          visual_editor_fields: ['analysis_type', 'confidence_score', 'results']
        }
      }
    ];

    for (const config of collectionsToUpdate) {
      try {
        await axios.patch(
          `${DIRECTUS_URL}/collections/${config.collection}`,
          { meta: config.meta },
          {
            headers: {
              'Authorization': `Bearer ${ACCESS_TOKEN}`,
              'Content-Type': 'application/json'
            }
          }
        );
        console.log(`✅ Updated ${config.collection} for Visual Editor`);
      } catch (error) {
        console.log(`⚠️  Could not update ${config.collection}:`, error.response?.data?.errors?.[0]?.message || error.message);
      }
    }

    // Step 4: Set up Visual Editor interface for video fields
    console.log('\n🎨 Step 4: Configuring Visual Editor interfaces...');
    
    const fieldConfigs = [
      {
        collection: 'video_projects',
        field: 'title',
        meta: {
          interface: 'visual-editor-input',
          display: 'formatted-value',
          options: {
            visual_editor_enabled: true,
            placeholder: 'Enter video title...'
          }
        }
      },
      {
        collection: 'video_projects', 
        field: 'description',
        meta: {
          interface: 'visual-editor-textarea',
          display: 'formatted-value',
          options: {
            visual_editor_enabled: true,
            placeholder: 'Enter video description...'
          }
        }
      },
      {
        collection: 'generated_clips',
        field: 'clip_name',
        meta: {
          interface: 'visual-editor-input',
          display: 'formatted-value',
          options: {
            visual_editor_enabled: true,
            placeholder: 'Enter clip name...'
          }
        }
      }
    ];

    for (const fieldConfig of fieldConfigs) {
      try {
        await axios.patch(
          `${DIRECTUS_URL}/fields/${fieldConfig.collection}/${fieldConfig.field}`,
          fieldConfig,
          {
            headers: {
              'Authorization': `Bearer ${ACCESS_TOKEN}`,
              'Content-Type': 'application/json'
            }
          }
        );
        console.log(`✅ Configured Visual Editor interface for ${fieldConfig.collection}.${fieldConfig.field}`);
      } catch (error) {
        console.log(`⚠️  Could not configure field ${fieldConfig.collection}.${fieldConfig.field}:`, error.response?.data?.errors?.[0]?.message || error.message);
      }
    }

    // Step 5: Test Visual Editor connection
    console.log('\n🔍 Step 5: Testing Visual Editor connection...');
    
    try {
      const testResponse = await axios.get(`${FRONTEND_URL}/editor`, {
        timeout: 5000,
        validateStatus: () => true // Accept any status code
      });
      
      if (testResponse.status === 200) {
        console.log('✅ Frontend is accessible for Visual Editor');
      } else {
        console.log(`⚠️  Frontend returned status ${testResponse.status} - Visual Editor may have issues`);
      }
    } catch (error) {
      console.log('⚠️  Could not connect to frontend - make sure Next.js is running');
    }

    console.log('\n🎉 Directus Visual Editor setup complete!');
    console.log('\n📋 Next Steps:');
    console.log('1. 🌐 Access Directus admin: http://localhost:8055/admin');
    console.log('2. 🎯 Look for "Visual Editor" in the left sidebar');
    console.log('3. 🎥 Open any video project and click the "Visual Editor" button');
    console.log('4. 🚀 Start editing your content visually!');
    
    console.log('\n✨ Visual Editor URLs configured:');
    visualEditorConfig.urls.forEach(url => {
      console.log(`   📍 ${url.name}: ${url.url}`);
    });

  } catch (error) {
    console.error('❌ Setup failed:', error.response?.data?.errors || error.message);
    
    console.log('\n🔧 Troubleshooting Tips:');
    console.log('1. Make sure Directus is running on the correct URL');
    console.log('2. Verify the access token is correct');
    console.log('3. Check that you have admin permissions in Directus');
    console.log('4. Ensure Next.js frontend is running');
    
    process.exit(1);
  }
}

// Run the setup
setupDirectusVisualEditor().catch(error => {
  console.error('Fatal error:', error);
  process.exit(1);
});
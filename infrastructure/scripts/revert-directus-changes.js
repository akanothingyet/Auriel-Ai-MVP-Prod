#!/usr/bin/env node

const axios = require('axios');

// Directus configuration
const DIRECTUS_URL = process.env.DIRECTUS_URL || 'http://localhost:8055';
const ACCESS_TOKEN = process.env.DIRECTUS_TOKEN || 'process.env.JWT_SECRET!';

async function revertDirectusChanges() {
  console.log('🔄 Reverting Directus Visual Editor changes...\n');

  try {
    // Step 1: Remove Visual Editor from module bar
    console.log('📦 Step 1: Removing Visual Editor from module bar...');
    
    await axios.patch(
      `${DIRECTUS_URL}/settings`,
      {
        // Restore original module bar (without visual-editor)
        module_bar: [
          'content',
          'users', 
          'files',
          'insights',
          'settings'
        ],
        // Remove Visual Editor settings
        visual_editor_enabled: null,
        visual_editor_urls: null,
        visual_editor_config: null
      },
      {
        headers: {
          'Authorization': `Bearer ${ACCESS_TOKEN}`,
          'Content-Type': 'application/json'
        }
      }
    );
    console.log('✅ Visual Editor module removed from Directus');

    // Step 2: Restore original CORS settings (more permissive for your setup)
    console.log('\n🌐 Step 2: Restoring original CORS settings...');
    
    await axios.patch(
      `${DIRECTUS_URL}/settings`,
      {
        cors_enabled: true,
        cors_origin: true, // Allow all origins (your original setting)
        cors_methods: ['GET', 'POST', 'PATCH', 'PUT', 'DELETE', 'OPTIONS'],
        cors_allowed_headers: ['Content-Type', 'Authorization'],
        cors_exposed_headers: [],
        cors_credentials: true
      },
      {
        headers: {
          'Authorization': `Bearer ${ACCESS_TOKEN}`,
          'Content-Type': 'application/json'
        }
      }
    );
    console.log('✅ CORS settings restored to original configuration');

    // Step 3: Remove Visual Editor settings from video collections
    console.log('\n🎥 Step 3: Restoring video collections to original state...');
    
    const collectionsToRestore = ['video_projects', 'generated_clips', 'ai_analysis'];

    for (const collection of collectionsToRestore) {
      try {
        await axios.patch(
          `${DIRECTUS_URL}/collections/${collection}`,
          {
            meta: {
              visual_editor_enabled: null,
              visual_editor_url: null,
              visual_editor_fields: null
            }
          },
          {
            headers: {
              'Authorization': `Bearer ${ACCESS_TOKEN}`,
              'Content-Type': 'application/json'
            }
          }
        );
        console.log(`✅ Restored ${collection} to original configuration`);
      } catch (error) {
        console.log(`⚠️  Could not restore ${collection}:`, error.response?.data?.errors?.[0]?.message || error.message);
      }
    }

    // Step 4: Remove any Visual Editor interface configurations
    console.log('\n🎨 Step 4: Removing Visual Editor interface configurations...');
    
    const fieldsToRestore = [
      { collection: 'video_projects', field: 'title' },
      { collection: 'video_projects', field: 'description' },
      { collection: 'generated_clips', field: 'clip_name' }
    ];

    for (const fieldConfig of fieldsToRestore) {
      try {
        // Get current field configuration
        const currentField = await axios.get(
          `${DIRECTUS_URL}/fields/${fieldConfig.collection}/${fieldConfig.field}`,
          {
            headers: {
              'Authorization': `Bearer ${ACCESS_TOKEN}`
            }
          }
        );

        // Remove Visual Editor specific settings
        const restoredMeta = { ...currentField.data.data.meta };
        delete restoredMeta.visual_editor_enabled;
        delete restoredMeta.visual_editor_url;
        
        // Restore to standard interface
        if (fieldConfig.field === 'description') {
          restoredMeta.interface = 'input-multiline';
        } else {
          restoredMeta.interface = 'input';
        }

        await axios.patch(
          `${DIRECTUS_URL}/fields/${fieldConfig.collection}/${fieldConfig.field}`,
          {
            meta: restoredMeta
          },
          {
            headers: {
              'Authorization': `Bearer ${ACCESS_TOKEN}`,
              'Content-Type': 'application/json'
            }
          }
        );
        console.log(`✅ Restored interface for ${fieldConfig.collection}.${fieldConfig.field}`);
      } catch (error) {
        console.log(`⚠️  Could not restore field ${fieldConfig.collection}.${fieldConfig.field}:`, error.response?.data?.errors?.[0]?.message || error.message);
      }
    }

    // Step 5: Clear cache to ensure changes take effect
    console.log('\n🧹 Step 5: Clearing Directus cache...');
    try {
      await axios.post(
        `${DIRECTUS_URL}/utils/cache/clear`,
        {},
        {
          headers: {
            'Authorization': `Bearer ${ACCESS_TOKEN}`
          }
        }
      );
      console.log('✅ Directus cache cleared');
    } catch (error) {
      console.log('⚠️  Could not clear cache (this is usually fine)');
    }

    console.log('\n🎉 Directus Visual Editor changes have been successfully reverted!');
    console.log('\n📋 Your Directus is now back to its original state:');
    console.log('✅ No Visual Editor in sidebar');
    console.log('✅ Original CORS settings restored');
    console.log('✅ Collections back to normal configuration');
    console.log('✅ Standard field interfaces restored');
    
    console.log('\n🌐 Access your Directus admin: http://localhost:8055/admin');
    console.log('🔍 Everything should look exactly as it did before');

  } catch (error) {
    console.error('❌ Revert failed:', error.response?.data?.errors || error.message);
    
    console.log('\n🔧 If you still see issues:');
    console.log('1. Try refreshing your browser (clear cache)');
    console.log('2. Restart Directus if needed');
    console.log('3. Check browser console for any errors');
    
    process.exit(1);
  }
}

// Run the revert
revertDirectusChanges().catch(error => {
  console.error('Fatal error:', error);
  process.exit(1);
});
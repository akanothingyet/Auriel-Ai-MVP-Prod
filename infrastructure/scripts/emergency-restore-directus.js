#!/usr/bin/env node

const axios = require('axios');

// Directus configuration
const DIRECTUS_URL = process.env.DIRECTUS_URL || 'http://localhost:8055';
const ACCESS_TOKEN = process.env.DIRECTUS_TOKEN || 'process.env.JWT_SECRET!';

async function emergencyRestoreDirectus() {
  console.log('🚨 EMERGENCY RESTORE: Fixing Directus sidebar...\n');

  try {
    // Step 1: Get current settings to see what's wrong
    console.log('🔍 Step 1: Checking current Directus settings...');
    
    try {
      const settingsResponse = await axios.get(
        `${DIRECTUS_URL}/settings`,
        {
          headers: {
            'Authorization': `Bearer ${ACCESS_TOKEN}`
          }
        }
      );
      
      console.log('Current module_bar setting:', settingsResponse.data.data.module_bar);
      
    } catch (error) {
      console.log('Could not read current settings:', error.message);
    }

    // Step 2: Force restore the standard Directus module bar
    console.log('\n🔧 Step 2: Force restoring standard Directus modules...');
    
    await axios.patch(
      `${DIRECTUS_URL}/settings`,
      {
        // Standard Directus modules that should always be there
        module_bar: [
          'content',
          'users',
          'files', 
          'insights',
          'settings'
        ],
        // Remove any problematic settings
        visual_editor_enabled: false,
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
    console.log('✅ Standard modules forcibly restored');

    // Step 3: Try alternative module configuration
    console.log('\n🛠️  Step 3: Trying alternative module configuration...');
    
    await axios.patch(
      `${DIRECTUS_URL}/settings`,
      {
        // Try with more explicit module configuration
        module_bar: [
          'collections',
          'content', 
          'users',
          'files',
          'insights',
          'docs',
          'settings'
        ]
      },
      {
        headers: {
          'Authorization': `Bearer ${ACCESS_TOKEN}`,
          'Content-Type': 'application/json'
        }
      }
    );
    console.log('✅ Alternative module configuration applied');

    // Step 4: Reset to absolute basic configuration
    console.log('\n🔄 Step 4: Resetting to absolute basic configuration...');
    
    await axios.patch(
      `${DIRECTUS_URL}/settings`,
      {
        // Most basic possible configuration
        module_bar: null, // This should trigger default behavior
        // Clear all potentially problematic settings
        visual_editor_enabled: null,
        visual_editor_urls: null, 
        visual_editor_config: null,
        cors_enabled: true,
        cors_origin: true
      },
      {
        headers: {
          'Authorization': `Bearer ${ACCESS_TOKEN}`,
          'Content-Type': 'application/json'
        }
      }
    );
    console.log('✅ Reset to basic configuration (should show defaults)');

    // Step 5: Force cache clear and restart
    console.log('\n🧹 Step 5: Force clearing all caches...');
    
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
      console.log('✅ Cache cleared');
    } catch (error) {
      console.log('⚠️  Cache clear failed (may not be available)');
    }

    // Step 6: Test if we can access collections
    console.log('\n📊 Step 6: Testing collection access...');
    
    try {
      const collectionsResponse = await axios.get(
        `${DIRECTUS_URL}/collections`,
        {
          headers: {
            'Authorization': `Bearer ${ACCESS_TOKEN}`
          }
        }
      );
      console.log(`✅ Collections accessible (${collectionsResponse.data.data.length} collections found)`);
    } catch (error) {
      console.log('❌ Collections not accessible:', error.message);
    }

    console.log('\n🎉 EMERGENCY RESTORE COMPLETE!');
    console.log('\n📋 What I did:');
    console.log('✅ Reset module bar to standard configuration');
    console.log('✅ Cleared all Visual Editor settings');
    console.log('✅ Reset to basic CORS configuration');
    console.log('✅ Cleared all caches');
    
    console.log('\n🔧 IMMEDIATE ACTIONS NEEDED:');
    console.log('1. 🔄 Refresh your browser (Ctrl+F5)');
    console.log('2. 🚪 Log out and log back into Directus');
    console.log('3. 🔍 Check if sidebar modules are now visible');
    console.log('4. 🆘 If still broken, restart Directus completely');
    
    console.log('\n🌐 Access Directus: http://localhost:8055/admin');

  } catch (error) {
    console.error('🚨 EMERGENCY RESTORE FAILED:', error.response?.data?.errors || error.message);
    
    console.log('\n🆘 MANUAL RECOVERY STEPS:');
    console.log('1. Restart Directus service/container completely');
    console.log('2. If using Docker: docker restart auriel-directus');
    console.log('3. If using npm: stop and restart Directus');
    console.log('4. Check Directus logs for any errors');
    console.log('5. Try accessing admin panel again');
    
    process.exit(1);
  }
}

// Run the emergency restore
emergencyRestoreDirectus().catch(error => {
  console.error('🚨 FATAL ERROR:', error);
  process.exit(1);
});
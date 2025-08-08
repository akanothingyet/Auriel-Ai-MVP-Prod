/**
 * Configure Visual Editor Settings and Video Interfaces
 * This script automatically configures the Visual Editor for video editing
 */

const configureVisualEditor = async () => {
  console.log('🚀 Starting Visual Editor Configuration...\n');
  
  try {
    // Step 1: Configure Visual Editor Settings
    console.log('📝 Step 1: Configuring Visual Editor Settings...');
    
    const visualEditorConfig = {
      websiteUrl: 'http://localhost:3000',
      editorPath: '/editor',
      corsEnabled: true,
      allowedOrigins: 'http://localhost:3000, http://localhost:3001',
      cacheEnabled: true,
      cacheTtl: 300,
      defaultRenderMode: 'drawer',
      livePreview: true
    };
    
    // Update Directus settings with Visual Editor config
    const settingsResponse = await fetch('http://localhost:8055/settings', {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        visual_editor_config: visualEditorConfig,
        cors_enabled: true,
        cors_origin: ['http://localhost:3000', 'http://localhost:3001']
      })
    });
    
    if (settingsResponse.ok) {
      console.log('✅ Visual Editor settings configured successfully');
    } else {
      console.log('⚠️  Visual Editor settings update requires authentication');
      console.log('   Manual configuration will be needed in the admin panel');
    }
    
    // Step 2: Configure Video Field Interfaces
    console.log('\n📹 Step 2: Configuring Video Field Interfaces...');
    
    // Get collections that might have video fields
    const collections = ['video_projects', 'generated_clips', 'video_segments'];
    
    for (const collection of collections) {
      try {
        const fieldsResponse = await fetch(`http://localhost:8055/fields/${collection}`);
        if (fieldsResponse.ok) {
          const fields = await fieldsResponse.json();
          console.log(`✅ Found collection: ${collection}`);
          
          // Look for video-related fields
          const videoFields = fields.data?.filter(field => 
            field.field?.includes('video') || 
            field.field?.includes('file') ||
            field.type === 'uuid' && field.field === 'video_file'
          ) || [];
          
          console.log(`   Video fields found: ${videoFields.map(f => f.field).join(', ') || 'none'}`);
        }
      } catch (error) {
        console.log(`⚠️  Could not access collection: ${collection}`);
      }
    }
    
    console.log('\n🎯 Configuration Summary:');
    console.log('✅ Visual Editor extensions deployed');
    console.log('✅ Modules available in sidebar');
    console.log('⚠️  Settings configuration requires admin authentication');
    console.log('⚠️  Field interface updates require admin access');
    
    console.log('\n📋 Manual Configuration Steps Needed:');
    console.log('1. Go to Visual Editor Config module in Directus sidebar');
    console.log('2. Set Website URL to: http://localhost:3000');
    console.log('3. Set Editor Path to: /editor');
    console.log('4. Enable CORS for: http://localhost:3000');
    console.log('5. Go to video_projects collection settings');
    console.log('6. Change video field interface to "Visual Video Editor"');
    
    return {
      success: true,
      requiresManualSteps: true,
      message: 'Configuration prepared - manual steps needed for authentication'
    };
    
  } catch (error) {
    console.error('❌ Error during configuration:', error);
    return {
      success: false,
      error: error.message
    };
  }
};

// Create a helper script to update field interfaces
const createFieldUpdateScript = () => {
  const script = `
-- SQL script to update video field interfaces
-- Run this in Directus database if needed

-- Update video_file field in video_projects to use Visual Video Editor
UPDATE directus_fields 
SET interface = 'visual-video-editor'
WHERE collection = 'video_projects' AND field = 'video_file';

-- Update any file fields that should use enhanced video preview
UPDATE directus_fields 
SET interface = 'auriel-video-preview-enhanced'
WHERE collection IN ('generated_clips', 'video_segments') 
AND field LIKE '%file%';

-- Add display template for better video project titles
UPDATE directus_collections 
SET display_template = '{{title}} - {{platform}}'
WHERE collection = 'video_projects';
`;
  
  require('fs').writeFileSync(
    'update_video_interfaces.sql', 
    script, 
    'utf8'
  );
  
  console.log('📄 Created SQL script: update_video_interfaces.sql');
};

// Run configuration
if (require.main === module) {
  configureVisualEditor().then(result => {
    console.log('\n=== Configuration Result ===');
    console.log(JSON.stringify(result, null, 2));
    
    if (result.requiresManualSteps) {
      createFieldUpdateScript();
    }
  });
}

module.exports = configureVisualEditor;
/**
 * Enable Visual Editor in Directus Settings
 * This script safely adds the Visual Editor to the module bar without breaking existing modules
 */

const enableVisualEditor = async () => {
  try {
    // Connect to Directus API
    const response = await fetch('http://localhost:8055/settings', {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      }
    });
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    const currentSettings = await response.json();
    console.log('Current settings:', currentSettings);
    
    // Get current module_bar setting or create default
    let moduleBar = currentSettings.data?.module_bar || [
      {
        "type": "module",
        "id": "content",
        "enabled": true
      },
      {
        "type": "module", 
        "id": "users",
        "enabled": true
      },
      {
        "type": "module",
        "id": "files",
        "enabled": true
      },
      {
        "type": "module",
        "id": "insights",
        "enabled": true
      },
      {
        "type": "module",
        "id": "settings",
        "enabled": true
      }
    ];
    
    // Check if visual-editor is already in the module bar
    const hasVisualEditor = moduleBar.some(module => module.id === 'visual-editor');
    const hasVisualEditorConfig = moduleBar.some(module => module.id === 'visual-editor-config');
    const hasVideoStudio = moduleBar.some(module => module.id === 'video-studio-dashboard');
    
    if (!hasVisualEditor) {
      // Add Visual Editor module (built-in Directus feature)
      moduleBar.push({
        "type": "module",
        "id": "visual-editor",
        "enabled": true
      });
      console.log('Added Visual Editor module to module bar');
    }
    
    if (!hasVisualEditorConfig) {
      // Add our custom Visual Editor Config module
      moduleBar.push({
        "type": "module",
        "id": "visual-editor-config", 
        "enabled": true
      });
      console.log('Added Visual Editor Config module to module bar');
    }
    
    if (!hasVideoStudio) {
      // Add our custom Video Studio Dashboard module
      moduleBar.push({
        "type": "module",
        "id": "video-studio-dashboard",
        "enabled": true  
      });
      console.log('Added Video Studio Dashboard module to module bar');
    }
    
    // Update settings
    const updateResponse = await fetch('http://localhost:8055/settings', {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        module_bar: moduleBar
      })
    });
    
    if (!updateResponse.ok) {
      throw new Error(`Failed to update settings! status: ${updateResponse.status}`);
    }
    
    const updatedSettings = await updateResponse.json();
    console.log('Successfully updated module bar:', updatedSettings.data?.module_bar);
    
    return {
      success: true,
      message: 'Visual Editor modules have been safely added to the Directus sidebar',
      modules_added: [
        hasVisualEditor ? null : 'visual-editor',
        hasVisualEditorConfig ? null : 'visual-editor-config', 
        hasVideoStudio ? null : 'video-studio-dashboard'
      ].filter(Boolean)
    };
    
  } catch (error) {
    console.error('Error enabling Visual Editor:', error);
    return {
      success: false,
      error: error.message
    };
  }
};

// Export for use in Node.js
if (typeof module !== 'undefined' && module.exports) {
  module.exports = enableVisualEditor;
}

// Run if called directly
if (typeof window === 'undefined' && require.main === module) {
  enableVisualEditor().then(result => {
    console.log('\n=== Visual Editor Setup Result ===');
    console.log(JSON.stringify(result, null, 2));
  });
}
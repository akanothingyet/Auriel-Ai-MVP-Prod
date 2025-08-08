#!/usr/bin/env node

const axios = require('axios');
const fs = require('fs');
const path = require('path');

// Directus configuration
const DIRECTUS_URL = process.env.DIRECTUS_URL || 'http://localhost:8055';
const ACCESS_TOKEN = process.env.DIRECTUS_TOKEN || 'process.env.JWT_SECRET!';

// Collection configurations
const collectionConfigs = [
  {
    collection: 'ai_analysis',
    meta: {
      icon: 'psychology',
      color: '#8B5CF6',
      note: 'AI analysis results for processed videos',
      display_template: '{{analysis_type}} - {{confidence_score}}%'
    }
  },
  {
    collection: 'generated_clips', 
    meta: {
      icon: 'movie_creation',
      color: '#9333EA',
      note: 'AI-generated video clips optimized for viral potential',
      display_template: '{{clip_name}} - Score: {{viral_score}}'
    }
  },
  {
    collection: 'processing_jobs',
    meta: {
      icon: 'engineering',
      color: '#7C3AED',
      note: 'Video processing job queue and status tracking',
      display_template: 'Job {{id}} - {{status}}'
    }
  },
  {
    collection: 'video_projects',
    meta: {
      icon: 'video_library',
      color: '#6D28D9',
      note: 'Master video projects and source content',
      display_template: '{{title}} - {{platform}}'
    }
  },
  {
    collection: 'viral_patterns',
    meta: {
      icon: 'trending_up',
      color: '#5B21B6',
      note: 'Machine learning patterns for viral content',
      display_template: '{{pattern_name}} - Success: {{success_rate}}%'
    }
  },
  {
    collection: 'system_metrics',
    meta: {
      icon: 'analytics',
      color: '#4C1D95',
      note: 'System performance and health metrics',
      display_template: '{{metric_name}}: {{value}}'
    }
  },
  {
    collection: 'user_feedback',
    meta: {
      icon: 'rate_review',
      color: '#312E81',
      note: 'User feedback for improving AI models',
      display_template: '{{user_id.email}} - {{rating}}/5'
    }
  }
];

// Collections to create
const newCollections = [
  {
    collection: 'training_videos',
    meta: {
      collection: 'training_videos',
      icon: 'model_training',
      color: '#6366F1',
      note: 'Videos used for training AI models',
      display_template: '{{title}} - {{platform}}',
      accountability: 'all',
      hidden: false,
      singleton: false
    },
    schema: {
      name: 'training_videos'
    }
  },
  {
    collection: 'ai_models',
    meta: {
      collection: 'ai_models',
      icon: 'psychology',
      color: '#4F46E5',
      note: 'Registry of AI models and versions',
      display_template: '{{model_name}} v{{version}}',
      accountability: 'all',
      hidden: false,
      singleton: false
    },
    schema: {
      name: 'ai_models'
    }
  },
  {
    collection: 'platform_profiles',
    meta: {
      collection: 'platform_profiles',
      icon: 'apps',
      color: '#7E22CE',
      note: 'Platform-specific user profiles and settings',
      display_template: '{{user_id.email}} - {{platform}}',
      accountability: 'all',
      hidden: false,
      singleton: false
    },
    schema: {
      name: 'platform_profiles'
    }
  },
  {
    collection: 'content_library',
    meta: {
      collection: 'content_library',
      icon: 'photo_library',
      color: '#6B21A8',
      note: 'Media asset library for content creation',
      display_template: '{{title}} - {{asset_type}}',
      accountability: 'all',
      hidden: false,
      singleton: false
    },
    schema: {
      name: 'content_library'
    }
  },
  {
    collection: 'performance_analytics',
    meta: {
      collection: 'performance_analytics',
      icon: 'insights',
      color: '#581C87',
      note: 'Detailed performance tracking and analytics',
      display_template: '{{content_id}} - {{platform}}',
      accountability: 'all',
      hidden: false,
      singleton: false
    },
    schema: {
      name: 'performance_analytics'
    }
  },
  {
    collection: 'export_templates',
    meta: {
      collection: 'export_templates',
      icon: 'description',
      color: '#4C0677',
      note: 'Export configurations and templates',
      display_template: '{{template_name}} - {{platform}}',
      accountability: 'all',
      hidden: false,
      singleton: false
    },
    schema: {
      name: 'export_templates'
    }
  }
];

// Field configurations for each collection
const fieldConfigs = {
  'generated_clips': [
    {
      field: 'clip_name',
      type: 'string',
      meta: {
        interface: 'input',
        required: true,
        width: 'half',
        note: 'Auto-generated or custom clip name'
      }
    },
    {
      field: 'viral_score',
      type: 'float',
      meta: {
        interface: 'slider',
        display: 'rating',
        options: {
          min: 0,
          max: 100,
          step: 0.1
        },
        width: 'quarter'
      }
    }
  ],
  'ai_analysis': [
    {
      field: 'analysis_type',
      type: 'string',
      meta: {
        interface: 'select-dropdown',
        options: {
          choices: [
            { text: 'Scene Detection', value: 'scene_detection' },
            { text: 'Object Recognition', value: 'object_recognition' },
            { text: 'Face Emotion', value: 'face_emotion' },
            { text: 'Audio Analysis', value: 'audio_analysis' },
            { text: 'Text Extraction', value: 'text_extraction' },
            { text: 'Motion Analysis', value: 'motion_analysis' },
            { text: 'Color Grading', value: 'color_grading' },
            { text: 'Viral Scoring', value: 'viral_scoring' }
          ]
        },
        required: true,
        width: 'half'
      }
    },
    {
      field: 'confidence_score',
      type: 'float',
      meta: {
        interface: 'slider',
        display: 'formatted-value',
        display_options: {
          format: true,
          suffix: '%'
        },
        options: {
          min: 0,
          max: 100,
          step: 0.1
        },
        width: 'half'
      }
    }
  ]
};

async function applyConfigurations() {
  console.log('🚀 Starting Directus configuration...\n');

  // Step 1: Update existing collection metadata
  for (const config of collectionConfigs) {
    try {
      const response = await axios.patch(
        `${DIRECTUS_URL}/collections/${config.collection}`,
        { meta: config.meta },
        {
          headers: {
            'Authorization': `Bearer ${ACCESS_TOKEN}`,
            'Content-Type': 'application/json'
          }
        }
      );
      console.log(`✅ Updated ${config.collection} metadata`);
    } catch (error) {
      console.error(`❌ Failed to update ${config.collection}:`, error.response?.data?.errors || error.message);
    }
  }

  console.log('\n📦 Creating new collections...\n');

  // Step 2: Create new collections
  for (const collection of newCollections) {
    try {
      const response = await axios.post(
        `${DIRECTUS_URL}/collections`,
        collection,
        {
          headers: {
            'Authorization': `Bearer ${ACCESS_TOKEN}`,
            'Content-Type': 'application/json'
          }
        }
      );
      console.log(`✅ Created collection: ${collection.collection}`);
    } catch (error) {
      if (error.response?.status === 400 && error.response?.data?.errors?.[0]?.message?.includes('already exists')) {
        console.log(`⚠️  Collection ${collection.collection} already exists`);
      } else {
        console.error(`❌ Failed to create ${collection.collection}:`, error.response?.data?.errors || error.message);
      }
    }
  }

  console.log('\n🔧 Configuring fields...\n');

  // Step 3: Configure fields for collections
  for (const [collection, fields] of Object.entries(fieldConfigs)) {
    for (const field of fields) {
      try {
        // Check if field exists
        try {
          await axios.get(
            `${DIRECTUS_URL}/fields/${collection}/${field.field}`,
            {
              headers: {
                'Authorization': `Bearer ${ACCESS_TOKEN}`
              }
            }
          );
          
          // Field exists, update it
          await axios.patch(
            `${DIRECTUS_URL}/fields/${collection}/${field.field}`,
            field,
            {
              headers: {
                'Authorization': `Bearer ${ACCESS_TOKEN}`,
                'Content-Type': 'application/json'
              }
            }
          );
          console.log(`✅ Updated field ${collection}.${field.field}`);
        } catch (getError) {
          // Field doesn't exist, create it
          await axios.post(
            `${DIRECTUS_URL}/fields/${collection}`,
            {
              ...field,
              collection: collection
            },
            {
              headers: {
                'Authorization': `Bearer ${ACCESS_TOKEN}`,
                'Content-Type': 'application/json'
              }
            }
          );
          console.log(`✅ Created field ${collection}.${field.field}`);
        }
      } catch (error) {
        console.error(`❌ Failed to configure field ${collection}.${field.field}:`, error.response?.data?.errors || error.message);
      }
    }
  }

  console.log('\n🎨 Creating sample data...\n');

  // Step 4: Create sample data for testing
  const sampleData = {
    'ai_analysis': {
      analysis_type: 'viral_scoring',
      confidence_score: 92.5,
      video_id: null,
      results: {
        viral_score: 0.925,
        key_factors: ['strong_hook', 'trending_audio', 'perfect_timing'],
        recommendations: ['Add captions', 'Optimize thumbnail']
      },
      status: 'completed',
      created_at: new Date().toISOString()
    }
  };

  for (const [collection, data] of Object.entries(sampleData)) {
    try {
      await axios.post(
        `${DIRECTUS_URL}/items/${collection}`,
        data,
        {
          headers: {
            'Authorization': `Bearer ${ACCESS_TOKEN}`,
            'Content-Type': 'application/json'
          }
        }
      );
      console.log(`✅ Created sample data in ${collection}`);
    } catch (error) {
      console.error(`❌ Failed to create sample data in ${collection}:`, error.response?.data?.errors || error.message);
    }
  }

  console.log('\n✨ Directus configuration complete!');
  
  // Generate summary report
  console.log('\n📊 Configuration Summary:');
  console.log(`- Updated ${collectionConfigs.length} existing collections`);
  console.log(`- Created ${newCollections.length} new collections`);
  console.log(`- Configured fields for ${Object.keys(fieldConfigs).length} collections`);
  console.log(`\n🌐 Access Directus at: ${DIRECTUS_URL}`);
}

// Run the configuration
applyConfigurations().catch(error => {
  console.error('Fatal error:', error);
  process.exit(1);
});
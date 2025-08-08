#!/usr/bin/env node

/**
 * Sync Phase 2 Collections to Directus
 * This script configures Directus to recognize the Phase 2 database tables
 */

import fetch from 'node-fetch';
import fs from 'fs/promises';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Configuration
const DIRECTUS_URL = process.env.DIRECTUS_URL || 'http://localhost:8055';
const DIRECTUS_TOKEN = process.env.DIRECTUS_ACCESS_TOKEN;

if (!DIRECTUS_TOKEN) {
    console.error('Error: DIRECTUS_ACCESS_TOKEN environment variable not set');
    console.error('Please set DIRECTUS_ACCESS_TOKEN before running this script');
    process.exit(1);
}

// Phase 2 collections to sync
const phase2Collections = [
  // Video Analysis
  { 
    collection: 'video_segments',
    icon: 'movie_filter',
    note: 'Temporal segmentation of videos for granular analysis',
    color: '#8B5CF6',
    display_template: '{{segment_number}} - {{segment_type}}'
  },
  {
    collection: 'scene_analysis',
    icon: 'image_search',
    note: 'Deep scene-level analysis for each video segment',
    color: '#7C3AED',
    display_template: 'Scene {{scene_number}} - {{scene_type}}'
  },
  {
    collection: 'audio_analysis',
    icon: 'graphic_eq',
    note: 'Comprehensive audio analysis for video content',
    color: '#6D28D9',
    display_template: '{{analysis_type}} - {{language_detected}}'
  },
  {
    collection: 'motion_analysis',
    icon: 'motion_photos_on',
    note: 'Track motion patterns and dynamics in videos',
    color: '#5B21B6',
    display_template: '{{motion_type}} - Intensity: {{motion_intensity}}'
  },
  {
    collection: 'content_moderation',
    icon: 'security',
    note: 'Ensure content safety and platform compliance',
    color: '#4C1D95',
    display_template: '{{platform}} - {{moderation_status}}'
  },
  
  // Pattern Recognition
  {
    collection: 'pattern_library',
    icon: 'pattern',
    note: 'Master library of all discovered viral content patterns',
    color: '#9333EA',
    display_template: '{{pattern_code}} - {{pattern_name}}'
  },
  {
    collection: 'pattern_detections',
    icon: 'radar',
    note: 'Records of patterns detected in video content',
    color: '#A855F7',
    display_template: 'Pattern: {{pattern_id.pattern_name}}'
  },
  {
    collection: 'pattern_combinations',
    icon: 'hub',
    note: 'Effective combinations of multiple patterns',
    color: '#A78BFA',
    display_template: '{{combination_code}} - {{combination_name}}'
  },
  {
    collection: 'pattern_learning',
    icon: 'model_training',
    note: 'Machine learning feedback loop for pattern improvement',
    color: '#C4B5FD',
    display_template: '{{learning_type}} - {{improvement_percentage}}%'
  },
  
  // ML Model Management
  {
    collection: 'ml_models',
    icon: 'psychology',
    note: 'Registry of all ML models in the Auriel AI system',
    color: '#6366F1',
    display_template: '{{model_code}} - {{model_name}} v{{version}}'
  },
  {
    collection: 'model_versions',
    icon: 'history',
    note: 'Track all versions of each model',
    color: '#4F46E5',
    display_template: 'v{{version_number}} - {{version_tag}}'
  },
  {
    collection: 'model_deployments',
    icon: 'cloud_upload',
    note: 'Track model deployments across environments',
    color: '#4338CA',
    display_template: '{{deployment_name}} - {{environment}}'
  },
  {
    collection: 'model_experiments',
    icon: 'science',
    note: 'Track ML experiments and hyperparameter tuning',
    color: '#3730A3',
    display_template: '{{experiment_name}} - {{experiment_status}}'
  },
  
  // User Analytics
  {
    collection: 'user_analytics',
    icon: 'analytics',
    note: 'Comprehensive user behavior analytics',
    color: '#EC4899',
    display_template: '{{event_type}} - {{event_category}}'
  },
  {
    collection: 'content_performance',
    icon: 'trending_up',
    note: 'Track performance metrics across platforms',
    color: '#DB2777',
    display_template: '{{platform}} - {{views_count}} views'
  },
  {
    collection: 'user_preferences',
    icon: 'settings',
    note: 'Store user preferences and settings',
    color: '#BE185D',
    display_template: '{{user_id.email}} - {{theme}}'
  },
  {
    collection: 'feedback_surveys',
    icon: 'rate_review',
    note: 'Structured feedback collection',
    color: '#9F1239',
    display_template: '{{survey_type}} - NPS: {{nps_score}}'
  },
  
  // Platform Optimization
  {
    collection: 'resource_optimization',
    icon: 'speed',
    note: 'Track and optimize resource usage',
    color: '#059669',
    display_template: '{{optimization_type}} - {{resource_category}}'
  },
  {
    collection: 'platform_health_metrics',
    icon: 'monitor_heart',
    note: 'Real-time platform health monitoring',
    color: '#047857',
    display_template: '{{metric_name}} - {{health_status}}'
  },
  {
    collection: 'performance_benchmarks',
    icon: 'speed',
    note: 'Track performance benchmarks',
    color: '#065F46',
    display_template: '{{benchmark_name}} v{{benchmark_version}}'
  }
];

async function syncCollections() {
  console.log('Starting Phase 2 collections sync to Directus...\n');
  
  // Get existing collections
  const existingResponse = await fetch(`${DIRECTUS_URL}/collections`, {
    headers: {
      'Authorization': `Bearer ${DIRECTUS_TOKEN}`
    }
  });
  
  const existing = await existingResponse.json();
  const existingNames = existing.data.map(c => c.collection);
  
  let created = 0;
  let updated = 0;
  let errors = 0;
  
  for (const collection of phase2Collections) {
    try {
      if (existingNames.includes(collection.collection)) {
        // Update existing collection metadata
        const response = await fetch(`${DIRECTUS_URL}/collections/${collection.collection}`, {
          method: 'PATCH',
          headers: {
            'Authorization': `Bearer ${DIRECTUS_TOKEN}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            meta: {
              icon: collection.icon,
              note: collection.note,
              color: collection.color,
              display_template: collection.display_template
            }
          })
        });
        
        if (response.ok) {
          console.log(`✓ Updated: ${collection.collection}`);
          updated++;
        } else {
          console.log(`✗ Failed to update: ${collection.collection}`);
          errors++;
        }
      } else {
        // Create new collection
        const response = await fetch(`${DIRECTUS_URL}/collections`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${DIRECTUS_TOKEN}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            collection: collection.collection,
            meta: {
              icon: collection.icon,
              note: collection.note,
              color: collection.color,
              display_template: collection.display_template
            }
          })
        });
        
        if (response.ok) {
          console.log(`✓ Created: ${collection.collection}`);
          created++;
        } else {
          const error = await response.text();
          console.log(`✗ Failed to create: ${collection.collection} - ${error}`);
          errors++;
        }
      }
    } catch (error) {
      console.error(`✗ Error processing ${collection.collection}:`, error.message);
      errors++;
    }
  }
  
  console.log('\n=== Summary ===');
  console.log(`Created: ${created}`);
  console.log(`Updated: ${updated}`);
  console.log(`Errors: ${errors}`);
  console.log(`Total processed: ${phase2Collections.length}`);
}

// Run sync
syncCollections().catch(console.error);
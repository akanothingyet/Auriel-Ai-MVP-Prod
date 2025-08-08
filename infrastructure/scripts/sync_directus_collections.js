#!/usr/bin/env node

/**
 * Sync all 44 collections to Directus
 * Authenticates and syncs database tables as Directus collections
 */

const http = require('http');
const { URL } = require('url');

// Configuration
const DIRECTUS_URL = process.env.DIRECTUS_URL || 'http://localhost:8055';
const ADMIN_EMAIL = process.env.ADMIN_EMAIL || 'admin@aurielai.com';
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || 'AurielAdmin2025!';

// All 44 collections
const allCollections = [
  // Core AI/ML Collections (11)
  { collection: 'ai_analysis', icon: 'psychology', color: '#8B5CF6' },
  { collection: 'ai_models', icon: 'model_training', color: '#7C3AED' },
  { collection: 'analysis_results', icon: 'analytics', color: '#6D28D9' },
  { collection: 'intelligence_system_models', icon: 'hub', color: '#5B21B6' },
  { collection: 'ml_models', icon: 'science', color: '#4C1D95' },
  { collection: 'model_deployments', icon: 'cloud_upload', color: '#4338CA' },
  { collection: 'model_experiments', icon: 'experiment', color: '#3730A3' },
  { collection: 'model_feedback', icon: 'feedback', color: '#312E81' },
  { collection: 'model_inference_logs', icon: 'history', color: '#4F46E5' },
  { collection: 'model_performance_summary', icon: 'insights', color: '#6366F1' },
  { collection: 'model_versions', icon: 'update', color: '#818CF8' },
  
  // Pattern Learning Collections (6)
  { collection: 'learned_patterns', icon: 'pattern', color: '#9333EA' },
  { collection: 'pattern_combinations', icon: 'hub', color: '#A855F7' },
  { collection: 'pattern_learning', icon: 'school', color: '#A78BFA' },
  { collection: 'pattern_library', icon: 'library_books', color: '#C4B5FD' },
  { collection: 'pattern_relationships', icon: 'device_hub', color: '#DDD6FE' },
  { collection: 'viral_patterns', icon: 'trending_up', color: '#E9D5FF' },
  
  // Video & Content Collections (8)
  { collection: 'clips', icon: 'movie', color: '#10B981' },
  { collection: 'clip_performance', icon: 'show_chart', color: '#059669' },
  { collection: 'content_library', icon: 'perm_media', color: '#047857' },
  { collection: 'content_performance', icon: 'analytics', color: '#065F46' },
  { collection: 'generated_clips', icon: 'auto_awesome', color: '#064E3B' },
  { collection: 'training_videos', icon: 'model_training', color: '#14532D' },
  { collection: 'video_projects', icon: 'video_library', color: '#166534' },
  { collection: 'videos', icon: 'videocam', color: '#15803D' },
  
  // Processing & Performance Collections (6)
  { collection: 'processing_jobs', icon: 'schedule', color: '#F59E0B' },
  { collection: 'processing_queue', icon: 'queue', color: '#D97706' },
  { collection: 'performance_analytics', icon: 'analytics', color: '#B45309' },
  { collection: 'performance_benchmarks', icon: 'speed', color: '#92400E' },
  { collection: 'optimization_history', icon: 'history', color: '#78350F' },
  { collection: 'resource_optimization', icon: 'tune', color: '#451A03' },
  
  // Platform & System Collections (5)
  { collection: 'platform_health_metrics', icon: 'monitor_heart', color: '#EF4444' },
  { collection: 'platform_profiles', icon: 'person', color: '#DC2626' },
  { collection: 'platform_sla_tracking', icon: 'handshake', color: '#B91C1C' },
  { collection: 'system_metrics', icon: 'monitoring', color: '#991B1B' },
  { collection: 'export_templates', icon: 'file_download', color: '#7F1D1D' },
  
  // User Management Collections (8)
  { collection: 'users', icon: 'person', color: '#3B82F6' },
  { collection: 'user_analytics', icon: 'analytics', color: '#2563EB' },
  { collection: 'user_feedback', icon: 'feedback', color: '#1D4ED8' },
  { collection: 'user_preferences', icon: 'settings', color: '#1E40AF' },
  { collection: 'user_settings', icon: 'manage_accounts', color: '#1E3A8A' },
  { collection: 'user_team_members', icon: 'group', color: '#172554' },
  { collection: 'user_teams', icon: 'groups', color: '#1F2937' },
  { collection: 'feedback_surveys', icon: 'rate_review', color: '#111827' },
  
  // Additional Phase 2 Collections
  { collection: 'video_segments', icon: 'movie_filter', color: '#8B5CF6' },
  { collection: 'scene_analysis', icon: 'image_search', color: '#7C3AED' },
  { collection: 'audio_analysis', icon: 'graphic_eq', color: '#6D28D9' },
  { collection: 'motion_analysis', icon: 'motion_photos_on', color: '#5B21B6' },
  { collection: 'content_moderation', icon: 'security', color: '#4C1D95' },
  { collection: 'pattern_detections', icon: 'radar', color: '#A855F7' },
  
  // Storage/broadcast tables
  { collection: 'storage_buckets', icon: 'storage', color: '#6B7280' },
  { collection: 'storage_objects', icon: 'folder', color: '#4B5563' },
  { collection: 'storage_policies', icon: 'policy', color: '#374151' },
  { collection: 'broadcast_messages', icon: 'broadcast', color: '#1F2937' },
  { collection: 'user_presence', icon: 'person_pin', color: '#111827' }
];

async function authenticate() {
  const response = await fetch(`${DIRECTUS_URL}/auth/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      email: ADMIN_EMAIL,
      password: ADMIN_PASSWORD
    })
  });

  if (!response.ok) {
    throw new Error('Failed to authenticate with Directus');
  }

  const data = await response.json();
  return data.data.access_token;
}

async function syncCollections(token) {
  console.log('Starting collections sync to Directus...\n');
  
  // Get existing collections
  const existingResponse = await fetch(`${DIRECTUS_URL}/collections`, {
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });
  
  const existing = await existingResponse.json();
  const existingNames = existing.data.map(c => c.collection);
  
  let synced = 0;
  let errors = 0;
  
  for (const collection of allCollections) {
    try {
      if (!existingNames.includes(collection.collection)) {
        // Create new collection reference (table already exists in DB)
        const response = await fetch(`${DIRECTUS_URL}/collections`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            collection: collection.collection,
            meta: {
              icon: collection.icon,
              color: collection.color,
              singleton: false,
              hidden: false,
              accountability: 'all'
            }
          })
        });
        
        if (response.ok) {
          console.log(`✓ Synced: ${collection.collection}`);
          synced++;
        } else {
          const error = await response.text();
          if (error.includes('already exists')) {
            console.log(`• Already synced: ${collection.collection}`);
          } else {
            console.log(`✗ Failed: ${collection.collection} - ${error}`);
            errors++;
          }
        }
      } else {
        console.log(`• Already exists: ${collection.collection}`);
      }
    } catch (error) {
      console.error(`✗ Error processing ${collection.collection}:`, error.message);
      errors++;
    }
  }
  
  console.log('\n=== Summary ===');
  console.log(`Synced: ${synced}`);
  console.log(`Errors: ${errors}`);
  console.log(`Total collections: ${allCollections.length}`);
}

// Run sync
async function main() {
  try {
    console.log('Authenticating with Directus...');
    const token = await authenticate();
    console.log('Authentication successful!\n');
    
    await syncCollections(token);
  } catch (error) {
    console.error('Error:', error.message);
    process.exit(1);
  }
}

main();
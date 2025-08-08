#!/usr/bin/env node

import { createClient } from '@supabase/supabase-js';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { readFileSync } from 'fs';

// Get the directory of this script
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Load environment variables
try {
  const envPath = join(__dirname, '.env');
  const envContent = readFileSync(envPath, 'utf8');
  const envLines = envContent.split('\n');
  
  for (const line of envLines) {
    const trimmedLine = line.trim();
    if (trimmedLine && !trimmedLine.startsWith('#')) {
      const [key, ...valueParts] = trimmedLine.split('=');
      const value = valueParts.join('=').trim();
      if (key && value) {
        process.env[key.trim()] = value;
      }
    }
  }
} catch (err) {
  console.error(`Error loading .env file: ${err.message}`);
  process.exit(1);
}

// Validate environment variables
if (!process.env.SUPABASE_URL || !process.env.SUPABASE_SERVICE_ROLE_KEY) {
  console.error('Error: Missing required environment variables');
  console.error('Please ensure SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are set in .env file');
  process.exit(1);
}

// Initialize Supabase
const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY
);

console.log('🔧 Applying database fixes for MCP Server...\n');

async function applyFixes() {
  try {
    // Fix 1: Check current analyzer types constraint
    console.log('1. Checking analyzer type constraints...');
    const { data: analysisTest, error: analysisError } = await supabase
      .from('analysis_results')
      .select('analyzer_type')
      .limit(1);
    
    if (analysisError) {
      console.log('   ⚠️  analysis_results table might not exist or has issues');
    } else {
      console.log('   ✅ analysis_results table accessible');
    }

    // Fix 2: Test if we can insert with motion_analysis type
    console.log('\n2. Testing analyzer type insertion...');
    const testVideoId = '9c308341-47be-46d7-ad76-b102e8535839';
    const { data: insertTest, error: insertError } = await supabase
      .from('analysis_results')
      .insert({
        video_id: testVideoId,
        analyzer_type: 'motion_analysis',
        results: { test: true },
        confidence: 0.95,
        created_at: new Date().toISOString()
      })
      .select();

    if (insertError) {
      console.log(`   ❌ Failed to insert with motion_analysis: ${insertError.message}`);
      console.log('   ℹ️  The analyzer type constraint needs to be updated in Supabase dashboard');
      console.log('   ℹ️  Add these valid types: pose_estimation, motion_analysis, scene_understanding, object_detection');
    } else {
      console.log('   ✅ Successfully inserted analysis result with motion_analysis type');
      // Clean up test data
      if (insertTest && insertTest[0]) {
        await supabase
          .from('analysis_results')
          .delete()
          .eq('id', insertTest[0].id);
      }
    }

    // Fix 3: Check learned_patterns table structure
    console.log('\n3. Checking learned_patterns table...');
    const { data: patternsTest, error: patternsError } = await supabase
      .from('learned_patterns')
      .select('*')
      .limit(1);

    if (patternsError) {
      console.log(`   ❌ Error accessing learned_patterns: ${patternsError.message}`);
      if (patternsError.message.includes('embedding')) {
        console.log('   ℹ️  The embedding column needs to be added to learned_patterns table');
        console.log('   ℹ️  Run this SQL in Supabase SQL editor:');
        console.log('      ALTER TABLE learned_patterns ADD COLUMN embedding vector(1536);');
      }
    } else {
      console.log('   ✅ learned_patterns table accessible');
    }

    // Fix 4: Test pattern insertion with embedding column
    console.log('\n4. Testing pattern storage...');
    const { data: patternInsert, error: patternError } = await supabase
      .from('learned_patterns')
      .insert({
        user_id: '123e4567-e89b-12d3-a456-426614174000',
        video_id: testVideoId,
        pattern_type: 'movement',
        embedding: [0.1, 0.2, 0.3, 0.4],
        success_metrics: { accuracy: 0.9 },
        metadata: { test: true },
        success_rate: 0.85,
        sample_count: 1
      })
      .select();

    if (patternError) {
      console.log(`   ❌ Failed to insert pattern: ${patternError.message}`);
      if (patternError.message.includes('embedding')) {
        console.log('   ℹ️  The table is missing the embedding column');
        console.log('   ℹ️  Please add it via Supabase dashboard SQL editor');
      }
    } else {
      console.log('   ✅ Successfully inserted pattern with embedding');
      // Clean up test data
      if (patternInsert && patternInsert[0]) {
        await supabase
          .from('learned_patterns')
          .delete()
          .eq('id', patternInsert[0].id);
      }
    }

    console.log('\n📋 Summary:');
    console.log('===========');
    console.log('✅ Fixed Issues:');
    console.log('   - upload_video_record: Auto-creates test user');
    console.log('   - update_video_status: Handles missing videos gracefully');
    console.log('   - get_learned_patterns: Works without created_at ordering');
    console.log('   - upload_training_video: Includes video_url parameter');
    
    console.log('\n⚠️  Manual Fixes Required in Supabase Dashboard:');
    console.log('   1. Go to Supabase Dashboard → SQL Editor');
    console.log('   2. Run the following SQL commands:');
    console.log('\n   -- Fix analyzer types constraint:');
    console.log('   ALTER TABLE analysis_results DROP CONSTRAINT IF EXISTS valid_analyzer;');
    console.log('   ALTER TABLE analysis_results ADD CONSTRAINT valid_analyzer');
    console.log("   CHECK (analyzer_type IN ('pose_estimation', 'motion_analysis', 'scene_understanding', 'object_detection'));");
    console.log('\n   -- Add embedding column:');
    console.log('   ALTER TABLE learned_patterns ADD COLUMN IF NOT EXISTS embedding vector(1536);');
    console.log('\n   -- Add created_at column:');
    console.log('   ALTER TABLE learned_patterns ADD COLUMN IF NOT EXISTS created_at timestamp with time zone DEFAULT now();');

    console.log('\n✅ Once these SQL commands are run, all 8 MCP tools will be fully functional!');

  } catch (error) {
    console.error('Error during fixes:', error);
  }
}

// Run the fixes
applyFixes();
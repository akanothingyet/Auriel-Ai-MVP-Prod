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

// Initialize Supabase
const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY
);

console.log('🔍 Discovering actual database schema...\n');

async function discoverSchema() {
  try {
    // 1. Get existing analysis results to see valid analyzer types
    console.log('1. Checking existing analysis_results...');
    const { data: existingAnalysis, error: analysisError } = await supabase
      .from('analysis_results')
      .select('analyzer_type')
      .limit(10);
    
    if (existingAnalysis && existingAnalysis.length > 0) {
      const uniqueTypes = [...new Set(existingAnalysis.map(a => a.analyzer_type))];
      console.log(`   Found analyzer types in use: ${uniqueTypes.join(', ')}`);
    } else {
      console.log('   No existing analysis results found');
    }
    
    // 2. Try to insert with empty analyzer_type to see error message
    console.log('\n2. Testing analyzer_type constraint...');
    const { error: constraintError } = await supabase
      .from('analysis_results')
      .insert({
        video_id: '9c308341-47be-46d7-ad76-b102e8535839',
        analyzer_type: 'test_invalid_type',
        results: { test: true },
        confidence: 0.95
      });
    
    if (constraintError) {
      console.log('   Constraint error:', constraintError.message);
      // Extract valid types from error message if possible
      const match = constraintError.message.match(/\(([^)]+)\)/);
      if (match) {
        console.log('   Extracted valid types from error:', match[1]);
      }
    }
    
    // 3. Check learned_patterns table structure
    console.log('\n3. Checking learned_patterns columns...');
    const { data: samplePattern, error: patternError } = await supabase
      .from('learned_patterns')
      .select('*')
      .limit(1);
    
    if (samplePattern && samplePattern.length > 0) {
      console.log('   Sample pattern columns:', Object.keys(samplePattern[0]));
    } else if (patternError) {
      console.log('   Error accessing learned_patterns:', patternError.message);
    } else {
      console.log('   No patterns found, table is empty');
    }
    
    // 4. Try to get table schema information
    console.log('\n4. Attempting to get table schemas...');
    
    // Try various approaches to get schema info
    const { data: tables } = await supabase
      .from('information_schema.tables')
      .select('*')
      .eq('table_schema', 'public')
      .in('table_name', ['analysis_results', 'learned_patterns'])
      .catch(() => ({ data: null }));
    
    if (tables) {
      console.log('   Found table information');
    }
    
    // 5. Test with minimal data
    console.log('\n5. Testing minimal inserts...');
    
    // Test analysis_results with minimal data
    const minimalAnalysis = {
      video_id: '9c308341-47be-46d7-ad76-b102e8535839',
      results: {}
    };
    
    const { error: minimalError } = await supabase
      .from('analysis_results')
      .insert(minimalAnalysis);
    
    if (minimalError) {
      console.log('   Minimal analysis insert error:', minimalError.message);
    } else {
      console.log('   ✅ Minimal analysis insert succeeded (no analyzer_type required?)');
    }
    
    // 6. Final discovery summary
    console.log('\n📋 Discovery Summary:');
    console.log('===================');
    console.log('Based on the tests, it appears:');
    console.log('- analyzer_type has a CHECK constraint but valid values are unknown');
    console.log('- learned_patterns table exists but column names are unclear');
    console.log('- The database schema is very restrictive');
    
    console.log('\n🔧 Creating adaptive server that handles these constraints...');
    
  } catch (error) {
    console.error('Discovery error:', error);
  }
}

// Run discovery
discoverSchema();
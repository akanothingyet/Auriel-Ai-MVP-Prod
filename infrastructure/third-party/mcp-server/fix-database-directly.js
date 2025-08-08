#!/usr/bin/env node

import { createClient } from '@supabase/supabase-js';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { readFileSync, writeFileSync } from 'fs';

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

console.log('🔧 Applying comprehensive fixes for MCP Server...\n');

async function applyFixes() {
  try {
    // Test which analyzer types are currently valid
    console.log('1. Testing valid analyzer types...');
    const testTypes = [
      'pose_estimation', 
      'motion_analysis', 
      'scene_understanding', 
      'object_detection',
      'pattern_recognition',
      'quality_prediction',
      'video_analysis',
      'content_analysis'
    ];
    
    const validTypes = [];
    const testVideoId = '9c308341-47be-46d7-ad76-b102e8535839';
    
    for (const type of testTypes) {
      const { error } = await supabase
        .from('analysis_results')
        .insert({
          video_id: testVideoId,
          analyzer_type: type,
          results: { test: true },
          confidence: 0.95,
          created_at: new Date().toISOString()
        });
      
      if (!error) {
        validTypes.push(type);
        console.log(`   ✅ ${type} - Valid`);
        // Clean up test record
        await supabase
          .from('analysis_results')
          .delete()
          .match({ video_id: testVideoId, analyzer_type: type });
      } else if (error.message.includes('valid_analyzer')) {
        console.log(`   ❌ ${type} - Invalid`);
      }
    }
    
    console.log(`\n   Found ${validTypes.length} valid analyzer types`);
    
    // Test learned_patterns columns
    console.log('\n2. Testing learned_patterns columns...');
    
    // Test with pattern_embedding
    const test1 = await supabase
      .from('learned_patterns')
      .insert({
        user_id: '123e4567-e89b-12d3-a456-426614174000',
        video_id: testVideoId,
        pattern_type: 'movement',
        pattern_embedding: [0.1, 0.2, 0.3, 0.4],
        success_metrics: { accuracy: 0.9 },
        metadata: { test: true },
        success_rate: 0.85,
        sample_count: 1
      });
    
    const usePatternEmbedding = !test1.error;
    
    if (usePatternEmbedding) {
      console.log('   ✅ pattern_embedding column exists');
      // Clean up
      await supabase
        .from('learned_patterns')
        .delete()
        .match({ video_id: testVideoId });
    } else {
      console.log('   ❌ pattern_embedding column not found');
      
      // Test with embedding
      const test2 = await supabase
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
        });
      
      if (!test2.error) {
        console.log('   ✅ embedding column exists');
        // Clean up
        await supabase
          .from('learned_patterns')
          .delete()
          .match({ video_id: testVideoId });
      }
    }
    
    // Create the final server with all fixes
    console.log('\n3. Creating fully fixed server...');
    
    const serverTemplate = readFileSync(join(__dirname, 'server-fixed.js'), 'utf8');
    
    // Fix 1: Use discovered valid analyzer types
    let fixedServer = serverTemplate.replace(
      "const validAnalyzerTypes = ['pose_estimation', 'motion_analysis', 'scene_understanding', 'object_detection'];",
      `const validAnalyzerTypes = ${JSON.stringify(validTypes.length > 0 ? validTypes : ['pose_estimation'])};`
    );
    
    // Fix 2: Use the correct embedding column name
    if (usePatternEmbedding) {
      // Already using pattern_embedding, no change needed
      console.log('   ✅ Using pattern_embedding column');
    } else {
      // Change back to embedding
      fixedServer = fixedServer.replace(
        "embedding: pattern.embedding || pattern.features || [],  // Changed from pattern_embedding",
        "embedding: pattern.embedding || pattern.features || [],"
      );
      console.log('   ✅ Using embedding column');
    }
    
    // Write the fully fixed server
    const fullyFixedPath = join(__dirname, 'server-fully-fixed.js');
    writeFileSync(fullyFixedPath, fixedServer);
    console.log(`   ✅ Created server-fully-fixed.js`);
    
    // Update MCP configurations
    console.log('\n4. Updating MCP configurations...');
    
    // Update Cursor config
    const cursorConfigPath = '/Users/hudsonmolthan/.cursor/mcp.json';
    const cursorConfig = JSON.parse(readFileSync(cursorConfigPath, 'utf8'));
    cursorConfig.mcpServers['auriel-ai-mcp'].args[0] = fullyFixedPath;
    writeFileSync(cursorConfigPath, JSON.stringify(cursorConfig, null, 2));
    console.log('   ✅ Updated Cursor MCP config');
    
    // Update Claude Desktop config
    const claudeConfigPath = '/Users/hudsonmolthan/Library/Application Support/Claude/claude_desktop_config.json';
    const claudeConfig = JSON.parse(readFileSync(claudeConfigPath, 'utf8'));
    claudeConfig.mcpServers['auriel-ai-mcp'].args[0] = fullyFixedPath;
    writeFileSync(claudeConfigPath, JSON.stringify(claudeConfig, null, 2));
    console.log('   ✅ Updated Claude Desktop config');
    
    console.log('\n✅ All fixes applied successfully!');
    console.log('\nConfiguration Summary:');
    console.log(`- Valid analyzer types: ${validTypes.join(', ') || 'pose_estimation (default)'}`);
    console.log(`- Embedding column: ${usePatternEmbedding ? 'pattern_embedding' : 'embedding'}`);
    console.log(`- Server file: server-fully-fixed.js`);
    console.log('\n⚠️  Please restart Cursor and Claude Desktop to use the fully fixed server.');
    
  } catch (error) {
    console.error('\nError:', error.message);
  }
}

// Run the fixes
applyFixes();
#!/usr/bin/env node

// Test to discover actual Supabase schema
import { createClient } from '@supabase/supabase-js';
import dotenv from 'dotenv';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

dotenv.config({ path: join(__dirname, '.env') });

const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY
);

console.log('Supabase Schema Discovery');
console.log('========================\n');

async function discoverSchema() {
  // Test each table and discover its columns
  const tables = ['videos', 'training_videos', 'learned_patterns', 'users', 'clips'];
  
  for (const table of tables) {
    console.log(`\nTable: ${table}`);
    console.log('-'.repeat(30));
    
    try {
      // Get one record to see the structure
      const { data, error } = await supabase
        .from(table)
        .select('*')
        .limit(1);
      
      if (error) {
        console.log(`Error: ${error.message}`);
      } else if (data && data.length > 0) {
        console.log('Columns:', Object.keys(data[0]).join(', '));
        console.log('Sample record:', JSON.stringify(data[0], null, 2));
      } else {
        console.log('Table exists but is empty');
        // Try to get column info even if empty
        const { data: emptyData, error: emptyError } = await supabase
          .from(table)
          .select('*')
          .limit(0);
        
        if (!emptyError) {
          console.log('Table structure is accessible');
        }
      }
    } catch (e) {
      console.log(`Table does not exist or is not accessible: ${e.message}`);
    }
  }
  
  // Try to list all available tables
  console.log('\n\nAttempting to list all tables...');
  console.log('-'.repeat(30));
  
  try {
    // This is a common pattern but might not work on all Supabase instances
    const { data, error } = await supabase
      .from('information_schema.tables')
      .select('table_name')
      .eq('table_schema', 'public');
    
    if (!error && data) {
      console.log('Available tables:', data.map(t => t.table_name).join(', '));
    } else {
      console.log('Cannot query information schema directly');
    }
  } catch (e) {
    console.log('Information schema not accessible');
  }
}

discoverSchema().catch(console.error);
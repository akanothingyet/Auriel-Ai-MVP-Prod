import dotenv from 'dotenv';
dotenv.config();

console.log('SUPABASE_URL:', process.env.SUPABASE_URL || 'NOT FOUND');
console.log('SUPABASE_SERVICE_KEY:', process.env.SUPABASE_SERVICE_KEY ? 'FOUND (hidden)' : 'NOT FOUND');
console.log('All env vars:', Object.keys(process.env).filter(key => key.includes('SUPABASE')));
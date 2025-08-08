-- Verify Supabase Schema State
-- Run this to check which tables and columns exist

SELECT '=== CHECKING REQUIRED TABLES ===' as check_status;

-- Check user_settings table
SELECT 
    CASE 
        WHEN EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'user_settings')
        THEN '✅ user_settings table exists'
        ELSE '❌ user_settings table MISSING'
    END as user_settings_status;

-- Check user_roles table
SELECT 
    CASE 
        WHEN EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'user_roles')
        THEN '✅ user_roles table exists'
        ELSE '❌ user_roles table MISSING'
    END as user_roles_status;

-- Check is_banned column
SELECT 
    CASE 
        WHEN EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name = 'user_roles' AND column_name = 'is_banned'
        )
        THEN '✅ user_roles.is_banned column exists'
        ELSE '❌ user_roles.is_banned column MISSING'
    END as is_banned_status;

-- Check other critical tables
SELECT '=== CHECKING OTHER TABLES ===' as check_status;

SELECT table_name, '✅ exists' as status
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_name IN (
    'videos', 'clips', 'analysis_results', 'processing_queue',
    'training_videos', 'learned_patterns', 'clip_performance'
)
ORDER BY table_name;

-- Check auth schema
SELECT '=== CHECKING AUTH SCHEMA ===' as check_status;

SELECT 
    CASE 
        WHEN EXISTS (SELECT 1 FROM information_schema.schemata WHERE schema_name = 'auth')
        THEN '✅ auth schema exists'
        ELSE '❌ auth schema MISSING'
    END as auth_schema_status;

-- Check auth.users table
SELECT 
    CASE 
        WHEN EXISTS (
            SELECT 1 FROM information_schema.tables 
            WHERE table_schema = 'auth' AND table_name = 'users'
        )
        THEN '✅ auth.users table exists'
        ELSE '❌ auth.users table MISSING'
    END as auth_users_status;

-- Count records in key tables
SELECT '=== RECORD COUNTS ===' as check_status;

SELECT 'user_settings' as table_name, COUNT(*) as record_count 
FROM user_settings
WHERE EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'user_settings')
UNION ALL
SELECT 'user_roles' as table_name, COUNT(*) as record_count 
FROM user_roles
WHERE EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'user_roles')
UNION ALL
SELECT 'videos' as table_name, COUNT(*) as record_count 
FROM videos
WHERE EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'videos');
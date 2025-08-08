-- Fix Supabase Auth provider_id constraint issue
-- This migration fixes the issue where auth.identities table requires a non-null provider_id
-- but GoTrue service attempts to insert NULL values during email/password signup

-- First, check if auth schema exists
CREATE SCHEMA IF NOT EXISTS auth;

-- Remove NOT NULL constraint from provider_id if it exists
DO $$ 
BEGIN
    -- Check if the constraint exists before trying to modify it
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_schema = 'auth' 
        AND table_name = 'identities' 
        AND column_name = 'provider_id'
        AND is_nullable = 'NO'
    ) THEN
        ALTER TABLE auth.identities ALTER COLUMN provider_id DROP NOT NULL;
        RAISE NOTICE 'Removed NOT NULL constraint from auth.identities.provider_id';
    END IF;
END $$;

-- Create function to automatically populate provider_id
CREATE OR REPLACE FUNCTION auth.set_provider_id_if_null()
RETURNS TRIGGER AS $$
BEGIN
    -- For email provider, use email as provider_id
    IF NEW.provider_id IS NULL AND NEW.provider = 'email' THEN
        NEW.provider_id := NEW.identity_data->>'email';
    END IF;
    
    -- For any other case where provider_id is still NULL, generate a UUID
    IF NEW.provider_id IS NULL THEN
        NEW.provider_id := gen_random_uuid()::text;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Drop trigger if it exists to avoid conflicts
DROP TRIGGER IF EXISTS set_provider_id_trigger ON auth.identities;

-- Create trigger to automatically set provider_id on insert
CREATE TRIGGER set_provider_id_trigger
    BEFORE INSERT ON auth.identities
    FOR EACH ROW
    EXECUTE FUNCTION auth.set_provider_id_if_null();

-- Add comment for documentation
COMMENT ON FUNCTION auth.set_provider_id_if_null() IS 'Automatically populates provider_id for auth.identities table to prevent NULL constraint violations';
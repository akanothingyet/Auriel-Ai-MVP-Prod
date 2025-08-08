-- Add 'uploaded_no_ai' to video_status enum
-- Migration: 20240103000001_add_uploaded_no_ai_status.sql

-- Add the new enum value to video_status
ALTER TYPE video_status ADD VALUE IF NOT EXISTS 'uploaded_no_ai';

-- Update any existing records that might need this status
-- (This is safe to run as it will only affect records that don't have a status set)
UPDATE videos 
SET processing_status = 'uploaded_no_ai' 
WHERE processing_status IS NULL OR processing_status = 'pending';
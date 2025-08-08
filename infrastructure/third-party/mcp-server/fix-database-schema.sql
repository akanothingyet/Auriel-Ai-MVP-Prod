-- Fix database schema issues for MCP Server

-- Fix Issue #2: Update analyzer type constraints
-- First, check and potentially update the constraint
ALTER TABLE analysis_results 
DROP CONSTRAINT IF EXISTS valid_analyzer;

ALTER TABLE analysis_results 
ADD CONSTRAINT valid_analyzer 
CHECK (analyzer_type IN ('pose_estimation', 'motion_analysis', 'scene_understanding', 'object_detection', 'pattern_recognition', 'quality_prediction'));

-- Fix Issue #5: Add embedding column to learned_patterns table
-- First check if column exists, if not add it
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='learned_patterns' AND column_name='embedding') THEN
        ALTER TABLE learned_patterns ADD COLUMN embedding vector(1536);
    END IF;
END $$;

-- Also ensure the pattern_embedding column exists (for backward compatibility)
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='learned_patterns' AND column_name='pattern_embedding') THEN
        ALTER TABLE learned_patterns ADD COLUMN pattern_embedding vector(1536);
    END IF;
END $$;

-- Create a trigger to sync embedding and pattern_embedding columns
CREATE OR REPLACE FUNCTION sync_embedding_columns()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.embedding IS NOT NULL AND NEW.pattern_embedding IS NULL THEN
        NEW.pattern_embedding := NEW.embedding;
    ELSIF NEW.pattern_embedding IS NOT NULL AND NEW.embedding IS NULL THEN
        NEW.embedding := NEW.pattern_embedding;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS sync_embeddings_trigger ON learned_patterns;
CREATE TRIGGER sync_embeddings_trigger
BEFORE INSERT OR UPDATE ON learned_patterns
FOR EACH ROW EXECUTE FUNCTION sync_embedding_columns();

-- Add created_at column to learned_patterns if it doesn't exist
DO $$ 
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                   WHERE table_name='learned_patterns' AND column_name='created_at') THEN
        ALTER TABLE learned_patterns ADD COLUMN created_at timestamp with time zone DEFAULT now();
    END IF;
END $$;

-- Update any existing records to have created_at if NULL
UPDATE learned_patterns SET created_at = now() WHERE created_at IS NULL;

-- Verify the changes
SELECT 
    'analysis_results constraints' as check_item,
    conname as constraint_name,
    pg_get_constraintdef(oid) as definition
FROM pg_constraint 
WHERE conrelid = 'analysis_results'::regclass AND contype = 'c';

SELECT 
    'learned_patterns columns' as check_item,
    column_name,
    data_type,
    is_nullable
FROM information_schema.columns
WHERE table_name = 'learned_patterns' 
AND column_name IN ('embedding', 'pattern_embedding', 'created_at')
ORDER BY column_name;
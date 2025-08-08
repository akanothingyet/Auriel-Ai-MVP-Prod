-- Full-Text Search Configuration for Auriel AI
-- Advanced search capabilities for videos, patterns, and content discovery

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS fuzzystrmatch;

-- 1. CREATE CUSTOM TEXT SEARCH CONFIGURATION

-- Create custom dictionary for video content
CREATE TEXT SEARCH DICTIONARY video_synonyms (
    TEMPLATE = synonym,
    SYNONYMS = video_synonyms
);

-- Create synonym file content (to be placed in PostgreSQL data directory)
-- File: video_synonyms.syn
/*
viral, trending, popular, hot
clip, segment, cut, excerpt
engagement, interaction, activity
creator, author, producer
performance, metrics, analytics
pattern, trend, template
*/

-- Create custom configuration for video search
CREATE TEXT SEARCH CONFIGURATION video_search (COPY = english);

ALTER TEXT SEARCH CONFIGURATION video_search
    ALTER MAPPING FOR word WITH video_synonyms, english_stem;

-- 2. SEARCH COLUMNS AND INDEXES

-- Add tsvector columns for optimized searching
ALTER TABLE videos ADD COLUMN IF NOT EXISTS search_vector tsvector;
ALTER TABLE pattern_library ADD COLUMN IF NOT EXISTS search_vector tsvector;
ALTER TABLE video_clips ADD COLUMN IF NOT EXISTS search_vector tsvector;
ALTER TABLE users ADD COLUMN IF NOT EXISTS search_vector tsvector;

-- Create function to update video search vectors
CREATE OR REPLACE FUNCTION update_video_search_vector() RETURNS trigger AS $$
BEGIN
    NEW.search_vector := 
        setweight(to_tsvector('video_search', COALESCE(NEW.title, '')), 'A') ||
        setweight(to_tsvector('video_search', COALESCE(NEW.description, '')), 'B') ||
        setweight(to_tsvector('video_search', COALESCE(NEW.tags::text, '')), 'C') ||
        setweight(to_tsvector('video_search', COALESCE(NEW.transcript, '')), 'D');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create function to update pattern search vectors
CREATE OR REPLACE FUNCTION update_pattern_search_vector() RETURNS trigger AS $$
BEGIN
    NEW.search_vector := 
        setweight(to_tsvector('video_search', COALESCE(NEW.pattern_name, '')), 'A') ||
        setweight(to_tsvector('video_search', COALESCE(NEW.description, '')), 'B') ||
        setweight(to_tsvector('video_search', COALESCE(NEW.category, '')), 'C') ||
        setweight(to_tsvector('video_search', COALESCE(NEW.tags::text, '')), 'C');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create function to update clip search vectors
CREATE OR REPLACE FUNCTION update_clip_search_vector() RETURNS trigger AS $$
BEGIN
    NEW.search_vector := 
        setweight(to_tsvector('video_search', COALESCE(NEW.title, '')), 'A') ||
        setweight(to_tsvector('video_search', COALESCE(NEW.description, '')), 'B') ||
        setweight(to_tsvector('video_search', COALESCE(NEW.tags::text, '')), 'C');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create function to update user search vectors
CREATE OR REPLACE FUNCTION update_user_search_vector() RETURNS trigger AS $$
BEGIN
    NEW.search_vector := 
        setweight(to_tsvector('english', COALESCE(NEW.username, '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(NEW.first_name || ' ' || NEW.last_name, '')), 'B') ||
        setweight(to_tsvector('english', COALESCE(NEW.bio, '')), 'C');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create triggers for automatic search vector updates
CREATE TRIGGER update_video_search_vector_trigger
    BEFORE INSERT OR UPDATE OF title, description, tags, transcript
    ON videos
    FOR EACH ROW
    EXECUTE FUNCTION update_video_search_vector();

CREATE TRIGGER update_pattern_search_vector_trigger
    BEFORE INSERT OR UPDATE OF pattern_name, description, category, tags
    ON pattern_library
    FOR EACH ROW
    EXECUTE FUNCTION update_pattern_search_vector();

CREATE TRIGGER update_clip_search_vector_trigger
    BEFORE INSERT OR UPDATE OF title, description, tags
    ON video_clips
    FOR EACH ROW
    EXECUTE FUNCTION update_clip_search_vector();

CREATE TRIGGER update_user_search_vector_trigger
    BEFORE INSERT OR UPDATE OF username, first_name, last_name, bio
    ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_user_search_vector();

-- Create GIN indexes for search vectors
CREATE INDEX CONCURRENTLY idx_videos_search_vector_gin 
ON videos USING GIN (search_vector);

CREATE INDEX CONCURRENTLY idx_pattern_search_vector_gin 
ON pattern_library USING GIN (search_vector);

CREATE INDEX CONCURRENTLY idx_clips_search_vector_gin 
ON video_clips USING GIN (search_vector);

CREATE INDEX CONCURRENTLY idx_users_search_vector_gin 
ON users USING GIN (search_vector);

-- 3. ADVANCED SEARCH FUNCTIONS

-- Multi-table search function
CREATE OR REPLACE FUNCTION search_all_content(
    search_query text,
    limit_results integer DEFAULT 20,
    offset_results integer DEFAULT 0
) RETURNS TABLE (
    result_type text,
    result_id uuid,
    title text,
    description text,
    relevance float,
    created_at timestamptz
) AS $$
DECLARE
    tsquery_value tsquery;
BEGIN
    -- Convert search query to tsquery
    tsquery_value := plainto_tsquery('video_search', search_query);
    
    RETURN QUERY
    -- Search videos
    SELECT 
        'video'::text as result_type,
        v.id as result_id,
        v.title,
        v.description,
        ts_rank_cd(v.search_vector, tsquery_value, 32) as relevance,
        v.created_at
    FROM videos v
    WHERE v.search_vector @@ tsquery_value
    AND v.deleted_at IS NULL
    
    UNION ALL
    
    -- Search patterns
    SELECT 
        'pattern'::text as result_type,
        p.id as result_id,
        p.pattern_name as title,
        p.description,
        ts_rank_cd(p.search_vector, tsquery_value, 32) as relevance,
        p.created_at
    FROM pattern_library p
    WHERE p.search_vector @@ tsquery_value
    AND p.is_active = true
    
    UNION ALL
    
    -- Search clips
    SELECT 
        'clip'::text as result_type,
        c.id as result_id,
        c.title,
        c.description,
        ts_rank_cd(c.search_vector, tsquery_value, 32) as relevance,
        c.created_at
    FROM video_clips c
    WHERE c.search_vector @@ tsquery_value
    
    ORDER BY relevance DESC, created_at DESC
    LIMIT limit_results
    OFFSET offset_results;
END;
$$ LANGUAGE plpgsql;

-- Fuzzy search function with trigram matching
CREATE OR REPLACE FUNCTION fuzzy_search_videos(
    search_term text,
    similarity_threshold float DEFAULT 0.3
) RETURNS TABLE (
    video_id uuid,
    title text,
    similarity float
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        v.id as video_id,
        v.title,
        similarity(v.title, search_term) as similarity
    FROM videos v
    WHERE v.title % search_term
    AND similarity(v.title, search_term) > similarity_threshold
    ORDER BY similarity DESC;
END;
$$ LANGUAGE plpgsql;

-- Auto-complete suggestions function
CREATE OR REPLACE FUNCTION search_suggestions(
    partial_query text,
    max_suggestions integer DEFAULT 10
) RETURNS TABLE (
    suggestion text,
    suggestion_type text,
    frequency integer
) AS $$
BEGIN
    RETURN QUERY
    WITH all_terms AS (
        -- Extract terms from video titles
        SELECT 
            unnest(string_to_array(lower(title), ' ')) as term,
            'title' as source
        FROM videos
        WHERE deleted_at IS NULL
        
        UNION ALL
        
        -- Extract terms from tags
        SELECT 
            jsonb_array_elements_text(tags) as term,
            'tag' as source
        FROM videos
        WHERE tags IS NOT NULL AND deleted_at IS NULL
        
        UNION ALL
        
        -- Extract terms from pattern names
        SELECT 
            unnest(string_to_array(lower(pattern_name), ' ')) as term,
            'pattern' as source
        FROM pattern_library
        WHERE is_active = true
    ),
    term_counts AS (
        SELECT 
            term,
            source,
            COUNT(*) as freq
        FROM all_terms
        WHERE length(term) > 2
        AND term ILIKE partial_query || '%'
        GROUP BY term, source
    )
    SELECT 
        term as suggestion,
        source as suggestion_type,
        freq::integer as frequency
    FROM term_counts
    ORDER BY 
        CASE WHEN term = lower(partial_query) THEN 1 ELSE 2 END,
        freq DESC
    LIMIT max_suggestions;
END;
$$ LANGUAGE plpgsql;

-- 4. SEARCH ANALYTICS

-- Create table for search query logging
CREATE TABLE IF NOT EXISTS search_queries (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID,
    query_text TEXT NOT NULL,
    results_count INTEGER,
    clicked_result_id UUID,
    clicked_result_type TEXT,
    search_duration_ms INTEGER,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_search_queries_created ON search_queries(created_at DESC);
CREATE INDEX idx_search_queries_user ON search_queries(user_id, created_at DESC);

-- Function to log search queries
CREATE OR REPLACE FUNCTION log_search_query(
    p_user_id UUID,
    p_query_text TEXT,
    p_results_count INTEGER,
    p_search_duration_ms INTEGER
) RETURNS BIGINT AS $$
DECLARE
    query_id BIGINT;
BEGIN
    INSERT INTO search_queries (user_id, query_text, results_count, search_duration_ms)
    VALUES (p_user_id, p_query_text, p_results_count, p_search_duration_ms)
    RETURNING id INTO query_id;
    
    RETURN query_id;
END;
$$ LANGUAGE plpgsql;

-- Popular searches view
CREATE OR REPLACE VIEW popular_searches AS
SELECT 
    query_text,
    COUNT(*) as search_count,
    AVG(results_count) as avg_results,
    COUNT(DISTINCT user_id) as unique_users
FROM search_queries
WHERE created_at > CURRENT_TIMESTAMP - INTERVAL '7 days'
GROUP BY query_text
HAVING COUNT(*) > 5
ORDER BY search_count DESC
LIMIT 100;

-- 5. SEARCH OPTIMIZATION HELPERS

-- Function to analyze search performance
CREATE OR REPLACE FUNCTION analyze_search_performance()
RETURNS TABLE (
    table_name text,
    avg_search_time_ms numeric,
    searches_per_day numeric,
    index_size text
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        'videos'::text as table_name,
        ROUND(AVG(search_duration_ms), 2) as avg_search_time_ms,
        COUNT(*)::numeric / 7 as searches_per_day,
        pg_size_pretty(pg_relation_size('idx_videos_search_vector_gin')) as index_size
    FROM search_queries
    WHERE created_at > CURRENT_TIMESTAMP - INTERVAL '7 days'
    AND clicked_result_type = 'video'
    
    UNION ALL
    
    SELECT 
        'patterns'::text,
        ROUND(AVG(search_duration_ms), 2),
        COUNT(*)::numeric / 7,
        pg_size_pretty(pg_relation_size('idx_pattern_search_vector_gin'))
    FROM search_queries
    WHERE created_at > CURRENT_TIMESTAMP - INTERVAL '7 days'
    AND clicked_result_type = 'pattern';
END;
$$ LANGUAGE plpgsql;

-- 6. MAINTENANCE AND UPDATES

-- Update all existing search vectors
UPDATE videos SET search_vector = search_vector WHERE search_vector IS NULL;
UPDATE pattern_library SET search_vector = search_vector WHERE search_vector IS NULL;
UPDATE video_clips SET search_vector = search_vector WHERE search_vector IS NULL;
UPDATE users SET search_vector = search_vector WHERE search_vector IS NULL;

-- Create maintenance function
CREATE OR REPLACE FUNCTION maintain_search_indexes() RETURNS void AS $$
BEGIN
    -- Reindex search indexes if needed
    REINDEX INDEX CONCURRENTLY idx_videos_search_vector_gin;
    REINDEX INDEX CONCURRENTLY idx_pattern_search_vector_gin;
    REINDEX INDEX CONCURRENTLY idx_clips_search_vector_gin;
    REINDEX INDEX CONCURRENTLY idx_users_search_vector_gin;
    
    -- Update statistics
    ANALYZE videos(search_vector);
    ANALYZE pattern_library(search_vector);
    ANALYZE video_clips(search_vector);
    ANALYZE users(search_vector);
END;
$$ LANGUAGE plpgsql;
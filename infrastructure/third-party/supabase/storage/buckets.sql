-- Storage bucket configuration for Auriel AI Platform
-- This file sets up secure video storage with progressive upload and streaming

-- Create storage buckets
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES 
  ('videos', 'videos', false, 10737418240, ARRAY['video/mp4', 'video/avi', 'video/mov', 'video/mkv', 'video/webm', 'video/quicktime']),
  ('thumbnails', 'thumbnails', true, 52428800, ARRAY['image/jpeg', 'image/png', 'image/webp', 'image/gif']),
  ('clips', 'clips', false, 5368709120, ARRAY['video/mp4', 'video/webm', 'video/quicktime']),
  ('temp-uploads', 'temp-uploads', false, 10737418240, ARRAY['video/*', 'application/octet-stream']),
  ('exports', 'exports', false, 5368709120, ARRAY['video/mp4', 'video/webm', 'video/quicktime'])
ON CONFLICT (id) DO UPDATE SET
  public = EXCLUDED.public,
  file_size_limit = EXCLUDED.file_size_limit,
  allowed_mime_types = EXCLUDED.allowed_mime_types;

-- Enable RLS on storage objects
ALTER TABLE storage.objects ENABLE ROW LEVEL SECURITY;

-- Create storage policies for videos bucket
CREATE POLICY "Team members can upload videos" ON storage.objects
  FOR INSERT WITH CHECK (
    bucket_id = 'videos' AND
    EXISTS (
      SELECT 1 FROM public.team_members tm
      JOIN public.videos v ON v.team_id = tm.team_id
      WHERE tm.user_id = auth.uid()
      AND v.file_path = name
    )
  );

CREATE POLICY "Team members can view team videos" ON storage.objects
  FOR SELECT USING (
    bucket_id = 'videos' AND
    EXISTS (
      SELECT 1 FROM public.team_members tm
      JOIN public.videos v ON v.team_id = tm.team_id
      WHERE tm.user_id = auth.uid()
      AND v.file_path = name
    )
  );

CREATE POLICY "Team members can update team videos" ON storage.objects
  FOR UPDATE USING (
    bucket_id = 'videos' AND
    EXISTS (
      SELECT 1 FROM public.team_members tm
      JOIN public.videos v ON v.team_id = tm.team_id
      WHERE tm.user_id = auth.uid()
      AND v.file_path = name
      AND (tm.role IN ('admin', 'owner') OR v.uploaded_by = auth.uid())
    )
  );

CREATE POLICY "Team members can delete team videos" ON storage.objects
  FOR DELETE USING (
    bucket_id = 'videos' AND
    EXISTS (
      SELECT 1 FROM public.team_members tm
      JOIN public.videos v ON v.team_id = tm.team_id
      WHERE tm.user_id = auth.uid()
      AND v.file_path = name
      AND (tm.role IN ('admin', 'owner') OR v.uploaded_by = auth.uid())
    )
  );

-- Create storage policies for thumbnails bucket (public read, team write)
CREATE POLICY "Anyone can view thumbnails" ON storage.objects
  FOR SELECT USING (bucket_id = 'thumbnails');

CREATE POLICY "Team members can upload thumbnails" ON storage.objects
  FOR INSERT WITH CHECK (
    bucket_id = 'thumbnails' AND
    auth.role() = 'authenticated'
  );

CREATE POLICY "Team members can update thumbnails" ON storage.objects
  FOR UPDATE USING (
    bucket_id = 'thumbnails' AND
    auth.role() = 'authenticated'
  );

CREATE POLICY "Team members can delete thumbnails" ON storage.objects
  FOR DELETE USING (
    bucket_id = 'thumbnails' AND
    auth.role() = 'authenticated'
  );

-- Create storage policies for clips bucket
CREATE POLICY "Team members can upload clips" ON storage.objects
  FOR INSERT WITH CHECK (
    bucket_id = 'clips' AND
    EXISTS (
      SELECT 1 FROM public.team_members tm
      JOIN public.video_clips vc ON vc.team_id = tm.team_id
      WHERE tm.user_id = auth.uid()
      AND vc.id::text = split_part(name, '/', 3)
    )
  );

CREATE POLICY "Team members can view team clips" ON storage.objects
  FOR SELECT USING (
    bucket_id = 'clips' AND
    EXISTS (
      SELECT 1 FROM public.team_members tm
      JOIN public.video_clips vc ON vc.team_id = tm.team_id
      WHERE tm.user_id = auth.uid()
      AND vc.id::text = split_part(name, '/', 3)
    )
  );

CREATE POLICY "Team members can update team clips" ON storage.objects
  FOR UPDATE USING (
    bucket_id = 'clips' AND
    EXISTS (
      SELECT 1 FROM public.team_members tm
      JOIN public.video_clips vc ON vc.team_id = tm.team_id
      WHERE tm.user_id = auth.uid()
      AND vc.id::text = split_part(name, '/', 3)
      AND (tm.role IN ('admin', 'owner') OR vc.created_by = auth.uid())
    )
  );

CREATE POLICY "Team members can delete team clips" ON storage.objects
  FOR DELETE USING (
    bucket_id = 'clips' AND
    EXISTS (
      SELECT 1 FROM public.team_members tm
      JOIN public.video_clips vc ON vc.team_id = tm.team_id
      WHERE tm.user_id = auth.uid()
      AND vc.id::text = split_part(name, '/', 3)
      AND (tm.role IN ('admin', 'owner') OR vc.created_by = auth.uid())
    )
  );

-- Create storage policies for temp-uploads bucket (temporary access)
CREATE POLICY "Users can upload temp files" ON storage.objects
  FOR INSERT WITH CHECK (
    bucket_id = 'temp-uploads' AND
    auth.role() = 'authenticated' AND
    starts_with(name, auth.uid()::text || '/')
  );

CREATE POLICY "Users can access their temp files" ON storage.objects
  FOR SELECT USING (
    bucket_id = 'temp-uploads' AND
    auth.role() = 'authenticated' AND
    starts_with(name, auth.uid()::text || '/')
  );

CREATE POLICY "Users can update their temp files" ON storage.objects
  FOR UPDATE USING (
    bucket_id = 'temp-uploads' AND
    auth.role() = 'authenticated' AND
    starts_with(name, auth.uid()::text || '/')
  );

CREATE POLICY "Users can delete their temp files" ON storage.objects
  FOR DELETE USING (
    bucket_id = 'temp-uploads' AND
    auth.role() = 'authenticated' AND
    starts_with(name, auth.uid()::text || '/')
  );

-- Create storage policies for exports bucket
CREATE POLICY "Team members can access team exports" ON storage.objects
  FOR SELECT USING (
    bucket_id = 'exports' AND
    EXISTS (
      SELECT 1 FROM public.team_members tm
      JOIN public.export_jobs ej ON ej.created_by = tm.user_id
      WHERE tm.user_id = auth.uid()
      AND ej.output_path = name
    )
  );

CREATE POLICY "Service role can manage exports" ON storage.objects
  FOR ALL USING (
    bucket_id = 'exports' AND
    auth.jwt() ->> 'role' = 'service_role'
  );

-- Create function to clean up expired temp uploads
CREATE OR REPLACE FUNCTION cleanup_expired_temp_uploads()
RETURNS void AS $$
BEGIN
  DELETE FROM storage.objects
  WHERE bucket_id = 'temp-uploads'
    AND created_at < NOW() - INTERVAL '24 hours';
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create function to get video streaming URL with access control
CREATE OR REPLACE FUNCTION get_video_streaming_url(
  video_id UUID,
  quality VARCHAR DEFAULT 'original'
)
RETURNS TEXT AS $$
DECLARE
  video_record RECORD;
  file_path TEXT;
  team_access BOOLEAN;
BEGIN
  -- Get video information
  SELECT * INTO video_record
  FROM videos
  WHERE id = video_id;
  
  IF NOT FOUND THEN
    RAISE EXCEPTION 'Video not found';
  END IF;
  
  -- Check team access
  SELECT EXISTS(
    SELECT 1 FROM team_members
    WHERE team_id = video_record.team_id
    AND user_id = auth.uid()
  ) INTO team_access;
  
  IF NOT team_access THEN
    RAISE EXCEPTION 'Access denied';
  END IF;
  
  -- Determine file path based on quality
  CASE quality
    WHEN 'original' THEN
      file_path := video_record.file_path;
    WHEN 'high' THEN
      file_path := regexp_replace(video_record.file_path, '\.[^.]+$', '_high.mp4');
    WHEN 'medium' THEN
      file_path := regexp_replace(video_record.file_path, '\.[^.]+$', '_medium.mp4');
    WHEN 'low' THEN
      file_path := regexp_replace(video_record.file_path, '\.[^.]+$', '_low.mp4');
    ELSE
      file_path := video_record.file_path;
  END CASE;
  
  -- Return signed URL (this would typically use Supabase storage API)
  RETURN format('https://your-supabase-url/storage/v1/object/sign/videos/%s', file_path);
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create function to generate progressive upload URLs
CREATE OR REPLACE FUNCTION create_progressive_upload_session(
  team_id UUID,
  file_name TEXT,
  file_size BIGINT,
  chunk_size BIGINT DEFAULT 5242880 -- 5MB chunks
)
RETURNS JSONB AS $$
DECLARE
  session_id UUID;
  total_chunks INTEGER;
  chunk_urls JSONB;
  i INTEGER;
  chunk_path TEXT;
BEGIN
  -- Verify team membership
  IF NOT EXISTS(
    SELECT 1 FROM team_members
    WHERE team_members.team_id = create_progressive_upload_session.team_id
    AND user_id = auth.uid()
  ) THEN
    RAISE EXCEPTION 'Access denied';
  END IF;
  
  session_id := gen_random_uuid();
  total_chunks := CEIL(file_size::FLOAT / chunk_size::FLOAT);
  chunk_urls := '[]'::jsonb;
  
  -- Generate chunk upload URLs
  FOR i IN 0..total_chunks-1 LOOP
    chunk_path := format('temp-uploads/%s/%s/chunk_%s', auth.uid(), session_id, i);
    chunk_urls := chunk_urls || jsonb_build_object(
      'chunk_index', i,
      'upload_path', chunk_path,
      'signed_url', format('https://your-supabase-url/storage/v1/object/sign/temp-uploads/%s', chunk_path)
    );
  END LOOP;
  
  RETURN jsonb_build_object(
    'session_id', session_id,
    'total_chunks', total_chunks,
    'chunk_size', chunk_size,
    'chunk_urls', chunk_urls,
    'expires_at', (NOW() + INTERVAL '24 hours')::timestamp
  );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Grant necessary permissions
GRANT EXECUTE ON FUNCTION cleanup_expired_temp_uploads() TO service_role;
GRANT EXECUTE ON FUNCTION get_video_streaming_url(UUID, VARCHAR) TO authenticated;
GRANT EXECUTE ON FUNCTION create_progressive_upload_session(UUID, TEXT, BIGINT, BIGINT) TO authenticated;
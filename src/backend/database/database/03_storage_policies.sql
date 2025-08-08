-- Storage Policies for Auriel AI MVP
-- Run this after creating the storage buckets

-- Videos bucket policies (private - users can only access their own)
CREATE POLICY "Users can upload their own videos"
ON storage.objects FOR INSERT
WITH CHECK (bucket_id = 'videos' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can view their own videos"
ON storage.objects FOR SELECT
USING (bucket_id = 'videos' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can update their own videos"
ON storage.objects FOR UPDATE
USING (bucket_id = 'videos' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can delete their own videos"
ON storage.objects FOR DELETE
USING (bucket_id = 'videos' AND auth.uid()::text = (storage.foldername(name))[1]);

-- Clips bucket policies (public read, user-specific write)
CREATE POLICY "Anyone can view clips"
ON storage.objects FOR SELECT
USING (bucket_id = 'clips');

CREATE POLICY "Users can upload their own clips"
ON storage.objects FOR INSERT
WITH CHECK (bucket_id = 'clips' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can update their own clips"
ON storage.objects FOR UPDATE
USING (bucket_id = 'clips' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can delete their own clips"
ON storage.objects FOR DELETE
USING (bucket_id = 'clips' AND auth.uid()::text = (storage.foldername(name))[1]);

-- Thumbnails bucket policies (public read, user-specific write)
CREATE POLICY "Anyone can view thumbnails"
ON storage.objects FOR SELECT
USING (bucket_id = 'thumbnails');

CREATE POLICY "Users can upload their own thumbnails"
ON storage.objects FOR INSERT
WITH CHECK (bucket_id = 'thumbnails' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can update their own thumbnails"
ON storage.objects FOR UPDATE
USING (bucket_id = 'thumbnails' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can delete their own thumbnails"
ON storage.objects FOR DELETE
USING (bucket_id = 'thumbnails' AND auth.uid()::text = (storage.foldername(name))[1]);

-- Training videos bucket policies (private - users can only access their own)
CREATE POLICY "Users can upload their own training videos"
ON storage.objects FOR INSERT
WITH CHECK (bucket_id = 'training-videos' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can view their own training videos"
ON storage.objects FOR SELECT
USING (bucket_id = 'training-videos' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can update their own training videos"
ON storage.objects FOR UPDATE
USING (bucket_id = 'training-videos' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can delete their own training videos"
ON storage.objects FOR DELETE
USING (bucket_id = 'training-videos' AND auth.uid()::text = (storage.foldername(name))[1]);

-- Temp bucket policies (private - users can only access their own)
CREATE POLICY "Users can upload their own temp files"
ON storage.objects FOR INSERT
WITH CHECK (bucket_id = 'temp' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can view their own temp files"
ON storage.objects FOR SELECT
USING (bucket_id = 'temp' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can update their own temp files"
ON storage.objects FOR UPDATE
USING (bucket_id = 'temp' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "Users can delete their own temp files"
ON storage.objects FOR DELETE
USING (bucket_id = 'temp' AND auth.uid()::text = (storage.foldername(name))[1]);

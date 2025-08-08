-- Row Level Security (RLS) Policies for Auriel AI MVP
-- Run this after creating the schema

-- Enable RLS on all tables
ALTER TABLE videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE analysis_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE clips ENABLE ROW LEVEL SECURITY;
ALTER TABLE training_videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE learned_patterns ENABLE ROW LEVEL SECURITY;
ALTER TABLE processing_queue ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE clip_performance ENABLE ROW LEVEL SECURITY;

-- Videos policies
CREATE POLICY "Users can view own videos"
ON videos FOR SELECT
USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own videos"
ON videos FOR INSERT
WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own videos"
ON videos FOR UPDATE
USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own videos"
ON videos FOR DELETE
USING (auth.uid() = user_id);

-- Analysis results policies
CREATE POLICY "Users can view analysis for their videos"
ON analysis_results FOR SELECT
USING (EXISTS (
    SELECT 1 FROM videos 
    WHERE videos.id = analysis_results.video_id 
    AND videos.user_id = auth.uid()
));

CREATE POLICY "Users can insert analysis for their videos"
ON analysis_results FOR INSERT
WITH CHECK (EXISTS (
    SELECT 1 FROM videos 
    WHERE videos.id = analysis_results.video_id 
    AND videos.user_id = auth.uid()
));

-- Clips policies
CREATE POLICY "Users can view clips for their videos"
ON clips FOR SELECT
USING (EXISTS (
    SELECT 1 FROM videos 
    WHERE videos.id = clips.video_id 
    AND videos.user_id = auth.uid()
));

CREATE POLICY "Users can insert clips for their videos"
ON clips FOR INSERT
WITH CHECK (EXISTS (
    SELECT 1 FROM videos 
    WHERE videos.id = clips.video_id 
    AND videos.user_id = auth.uid()
));

CREATE POLICY "Users can update clips for their videos"
ON clips FOR UPDATE
USING (EXISTS (
    SELECT 1 FROM videos 
    WHERE videos.id = clips.video_id 
    AND videos.user_id = auth.uid()
));

CREATE POLICY "Users can delete clips for their videos"
ON clips FOR DELETE
USING (EXISTS (
    SELECT 1 FROM videos 
    WHERE videos.id = clips.video_id 
    AND videos.user_id = auth.uid()
));

-- Training videos policies
CREATE POLICY "Users can view own training videos"
ON training_videos FOR SELECT
USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own training videos"
ON training_videos FOR INSERT
WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own training videos"
ON training_videos FOR UPDATE
USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own training videos"
ON training_videos FOR DELETE
USING (auth.uid() = user_id);

-- Learned patterns policies
CREATE POLICY "Users can view own patterns"
ON learned_patterns FOR SELECT
USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own patterns"
ON learned_patterns FOR INSERT
WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own patterns"
ON learned_patterns FOR UPDATE
USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own patterns"
ON learned_patterns FOR DELETE
USING (auth.uid() = user_id);

-- Processing queue policies
CREATE POLICY "Users can view queue for their videos"
ON processing_queue FOR SELECT
USING (EXISTS (
    SELECT 1 FROM videos 
    WHERE videos.id = processing_queue.video_id 
    AND videos.user_id = auth.uid()
));

CREATE POLICY "Users can insert queue for their videos"
ON processing_queue FOR INSERT
WITH CHECK (EXISTS (
    SELECT 1 FROM videos 
    WHERE videos.id = processing_queue.video_id 
    AND videos.user_id = auth.uid()
));

-- User settings policies
CREATE POLICY "Users can view own settings"
ON user_settings FOR SELECT
USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own settings"
ON user_settings FOR INSERT
WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own settings"
ON user_settings FOR UPDATE
USING (auth.uid() = user_id);

-- Clip performance policies
CREATE POLICY "Users can view performance for their clips"
ON clip_performance FOR SELECT
USING (EXISTS (
    SELECT 1 FROM clips 
    JOIN videos ON videos.id = clips.video_id
    WHERE clips.id = clip_performance.clip_id 
    AND videos.user_id = auth.uid()
));

CREATE POLICY "Users can insert performance for their clips"
ON clip_performance FOR INSERT
WITH CHECK (EXISTS (
    SELECT 1 FROM clips 
    JOIN videos ON videos.id = clips.video_id
    WHERE clips.id = clip_performance.clip_id 
    AND videos.user_id = auth.uid()
));

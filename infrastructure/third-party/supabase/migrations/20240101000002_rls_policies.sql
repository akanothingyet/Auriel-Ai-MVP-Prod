-- Row Level Security Policies for Auriel AI Platform
-- Migration: 20240101000002_rls_policies.sql

-- Enable RLS on all tables
ALTER TABLE teams ENABLE ROW LEVEL SECURITY;
ALTER TABLE team_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE processing_queue ENABLE ROW LEVEL SECURITY;
ALTER TABLE analysis_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE video_clips ENABLE ROW LEVEL SECURITY;
ALTER TABLE export_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE video_comments ENABLE ROW LEVEL SECURITY;
ALTER TABLE system_metrics ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_models ENABLE ROW LEVEL SECURITY;
ALTER TABLE webhook_configs ENABLE ROW LEVEL SECURITY;

-- Helper function to get user's team IDs
CREATE OR REPLACE FUNCTION get_user_team_ids(user_uuid UUID)
RETURNS UUID[] AS $$
BEGIN
    RETURN ARRAY(
        SELECT team_id 
        FROM team_members 
        WHERE user_id = user_uuid
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Helper function to check if user is team member
CREATE OR REPLACE FUNCTION is_team_member(team_uuid UUID, user_uuid UUID)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS(
        SELECT 1 
        FROM team_members 
        WHERE team_id = team_uuid AND user_id = user_uuid
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Helper function to check if user is team admin
CREATE OR REPLACE FUNCTION is_team_admin(team_uuid UUID, user_uuid UUID)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS(
        SELECT 1 
        FROM team_members 
        WHERE team_id = team_uuid 
        AND user_id = user_uuid 
        AND role IN ('admin', 'owner')
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Teams policies
CREATE POLICY "Users can view teams they belong to" ON teams
    FOR SELECT USING (
        id = ANY(get_user_team_ids(auth.uid()))
    );

CREATE POLICY "Team admins can update their teams" ON teams
    FOR UPDATE USING (
        is_team_admin(id, auth.uid())
    );

CREATE POLICY "Users can create teams" ON teams
    FOR INSERT WITH CHECK (true);

CREATE POLICY "Team owners can delete teams" ON teams
    FOR DELETE USING (
        EXISTS(
            SELECT 1 FROM team_members 
            WHERE team_id = teams.id 
            AND user_id = auth.uid() 
            AND role = 'owner'
        )
    );

-- Team members policies
CREATE POLICY "Users can view team members of their teams" ON team_members
    FOR SELECT USING (
        team_id = ANY(get_user_team_ids(auth.uid()))
    );

CREATE POLICY "Team admins can manage team members" ON team_members
    FOR ALL USING (
        is_team_admin(team_id, auth.uid())
    );

CREATE POLICY "Users can view their own membership" ON team_members
    FOR SELECT USING (user_id = auth.uid());

-- Videos policies
CREATE POLICY "Team members can view team videos" ON videos
    FOR SELECT USING (
        is_team_member(team_id, auth.uid())
    );

CREATE POLICY "Team members can upload videos" ON videos
    FOR INSERT WITH CHECK (
        is_team_member(team_id, auth.uid())
    );

CREATE POLICY "Video uploaders and team admins can update videos" ON videos
    FOR UPDATE USING (
        uploaded_by = auth.uid() OR is_team_admin(team_id, auth.uid())
    );

CREATE POLICY "Video uploaders and team admins can delete videos" ON videos
    FOR DELETE USING (
        uploaded_by = auth.uid() OR is_team_admin(team_id, auth.uid())
    );

-- Processing queue policies
CREATE POLICY "Team members can view processing status for team videos" ON processing_queue
    FOR SELECT USING (
        EXISTS(
            SELECT 1 FROM videos v 
            WHERE v.id = processing_queue.video_id 
            AND is_team_member(v.team_id, auth.uid())
        )
    );

CREATE POLICY "Service role can manage processing queue" ON processing_queue
    FOR ALL USING (auth.jwt() ->> 'role' = 'service_role');

-- Analysis results policies
CREATE POLICY "Team members can view analysis results for team videos" ON analysis_results
    FOR SELECT USING (
        EXISTS(
            SELECT 1 FROM videos v 
            WHERE v.id = analysis_results.video_id 
            AND is_team_member(v.team_id, auth.uid())
        )
    );

CREATE POLICY "Service role can insert analysis results" ON analysis_results
    FOR INSERT WITH CHECK (auth.jwt() ->> 'role' = 'service_role');

-- Video clips policies
CREATE POLICY "Team members can view clips for team videos" ON video_clips
    FOR SELECT USING (
        is_team_member(team_id, auth.uid())
    );

CREATE POLICY "Team members can create clips" ON video_clips
    FOR INSERT WITH CHECK (
        is_team_member(team_id, auth.uid())
    );

CREATE POLICY "Clip creators and team admins can update clips" ON video_clips
    FOR UPDATE USING (
        created_by = auth.uid() OR is_team_admin(team_id, auth.uid())
    );

CREATE POLICY "Clip creators and team admins can delete clips" ON video_clips
    FOR DELETE USING (
        created_by = auth.uid() OR is_team_admin(team_id, auth.uid())
    );

-- Export jobs policies
CREATE POLICY "Team members can view export jobs for team videos" ON export_jobs
    FOR SELECT USING (
        EXISTS(
            SELECT 1 FROM videos v 
            WHERE v.id = export_jobs.video_id 
            AND is_team_member(v.team_id, auth.uid())
        )
    );

CREATE POLICY "Team members can create export jobs" ON export_jobs
    FOR INSERT WITH CHECK (
        EXISTS(
            SELECT 1 FROM videos v 
            WHERE v.id = export_jobs.video_id 
            AND is_team_member(v.team_id, auth.uid())
        )
    );

CREATE POLICY "Export job creators can update their jobs" ON export_jobs
    FOR UPDATE USING (created_by = auth.uid());

-- Video comments policies
CREATE POLICY "Team members can view comments for team videos" ON video_comments
    FOR SELECT USING (
        is_team_member(team_id, auth.uid())
    );

CREATE POLICY "Team members can create comments" ON video_comments
    FOR INSERT WITH CHECK (
        is_team_member(team_id, auth.uid())
    );

CREATE POLICY "Comment authors can update their comments" ON video_comments
    FOR UPDATE USING (created_by = auth.uid());

CREATE POLICY "Comment authors and team admins can delete comments" ON video_comments
    FOR DELETE USING (
        created_by = auth.uid() OR is_team_admin(team_id, auth.uid())
    );

-- System metrics policies (admin only)
CREATE POLICY "Service role can manage system metrics" ON system_metrics
    FOR ALL USING (auth.jwt() ->> 'role' = 'service_role');

CREATE POLICY "Authenticated users can view system metrics" ON system_metrics
    FOR SELECT USING (auth.role() = 'authenticated');

-- AI models policies
CREATE POLICY "Service role can manage AI models" ON ai_models
    FOR ALL USING (auth.jwt() ->> 'role' = 'service_role');

CREATE POLICY "Authenticated users can view AI models" ON ai_models
    FOR SELECT USING (auth.role() = 'authenticated');

-- Webhook configs policies
CREATE POLICY "Team admins can manage webhook configs" ON webhook_configs
    FOR ALL USING (
        is_team_admin(team_id, auth.uid())
    );

CREATE POLICY "Team members can view webhook configs" ON webhook_configs
    FOR SELECT USING (
        is_team_member(team_id, auth.uid())
    );

-- Grant necessary permissions to authenticated users
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO authenticated;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO authenticated;

-- Grant service role full access
GRANT USAGE ON SCHEMA public TO service_role;
GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO service_role;
GRANT ALL ON ALL FUNCTIONS IN SCHEMA public TO service_role;
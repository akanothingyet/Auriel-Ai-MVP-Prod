-- Apply Visual Editor Configuration to Directus Database
-- This script configures the Visual Editor settings and video field interfaces

-- Step 1: Update Directus settings for Visual Editor
INSERT INTO directus_settings (id, project_name, project_url, project_color, project_logo, public_foreground, public_background, public_note, auth_login_attempts, auth_password_policy, storage_default_folder, basemaps, mapbox_key, module_bar, project_descriptor, translation_strings, default_language, custom_aspect_ratios, public_favicon, default_appearance, default_theme_light, default_theme_dark, report_error_url, report_bug_url, report_feature_url, public_registration, public_registration_verify_email, public_registration_role, public_registration_email_filter, cors_enabled, cors_origin, cors_methods, cors_allowed_headers, cors_exposed_headers, cors_credentials, cors_max_age, visual_editor_config)
VALUES (
  1,
  'Auriel AI Video Platform',
  'http://localhost:8055',
  '#6366F1',
  NULL,
  NULL,
  NULL,
  NULL,
  25,
  NULL,
  NULL,
  NULL,
  NULL,
  '[
    {"type": "module", "id": "content", "enabled": true},
    {"type": "module", "id": "users", "enabled": true},
    {"type": "module", "id": "files", "enabled": true},
    {"type": "module", "id": "visual-editor", "enabled": true},
    {"type": "module", "id": "visual-editor-config", "enabled": true},
    {"type": "module", "id": "video-studio-dashboard", "enabled": true},
    {"type": "module", "id": "insights", "enabled": true},
    {"type": "module", "id": "settings", "enabled": true}
  ]',
  'Auriel AI Video Platform',
  '{}',
  'en-US',
  '[]',
  NULL,
  'auto',
  NULL,
  NULL,
  NULL,
  NULL,
  NULL,
  false,
  false,
  NULL,
  NULL,
  true,
  '["http://localhost:3000", "http://localhost:3001"]',
  '["GET", "POST", "PATCH", "DELETE"]',
  '["Content-Type", "Authorization"]',
  '[]',
  true,
  86400,
  '{
    "websiteUrl": "http://localhost:3000",
    "editorPath": "/editor",
    "corsEnabled": true,
    "allowedOrigins": "http://localhost:3000, http://localhost:3001",
    "cacheEnabled": true,
    "cacheTtl": 300,
    "defaultRenderMode": "drawer",
    "livePreview": true
  }'
)
ON CONFLICT (id) DO UPDATE SET
  module_bar = EXCLUDED.module_bar,
  cors_enabled = EXCLUDED.cors_enabled,
  cors_origin = EXCLUDED.cors_origin,
  visual_editor_config = EXCLUDED.visual_editor_config;

-- Step 2: Update video field interfaces for enhanced editing

-- Update video_file field in video_projects to use Visual Video Editor
UPDATE directus_fields 
SET interface = 'visual-video-editor',
    options = '{
      "external_editor_url": "http://localhost:3000/editor",
      "enable_timeline": true,
      "enable_live_editing": true,
      "enable_clip_generation": true
    }'
WHERE collection = 'video_projects' AND field = 'video_file';

-- Update file fields in generated_clips to use enhanced preview
UPDATE directus_fields 
SET interface = 'auriel-video-preview-enhanced',
    options = '{
      "enable_preview": true,
      "show_metadata": true,
      "enable_timeline": true
    }'
WHERE collection = 'generated_clips' AND field LIKE '%file%';

-- Update any other video-related file fields
UPDATE directus_fields 
SET interface = 'auriel-video-preview-enhanced'
WHERE collection IN ('video_segments', 'ai_analysis') 
AND field LIKE '%file%'
AND type = 'uuid';

-- Step 3: Add display templates for better collection views

-- Update video_projects collection display
UPDATE directus_collections 
SET display_template = '{{title}} - {{platform}} ({{status}})',
    note = 'Enhanced with Visual Editor for video content management'
WHERE collection = 'video_projects';

-- Update generated_clips collection display  
UPDATE directus_collections
SET display_template = '{{clip_name}} - {{viral_score}}%',
    note = 'Video clips with visual editing capabilities'
WHERE collection = 'generated_clips';

-- Update video_segments collection display
UPDATE directus_collections
SET display_template = 'Segment {{segment_number}}: {{segment_type}}',
    note = 'Video timeline segments with visual editing'
WHERE collection = 'video_segments';

-- Step 4: Create helpful views for video management

-- Ensure the visual editor has access to necessary fields
UPDATE directus_fields 
SET meta = jsonb_set(
  COALESCE(meta, '{}'),
  '{interface}',
  '"visual-video-editor"'
)
WHERE collection = 'video_projects' 
AND field = 'video_file';

-- Set up proper field groups for video editing
UPDATE directus_fields
SET meta = jsonb_set(
  COALESCE(meta, '{}'),
  '{group}',
  '"video_content"'
)
WHERE collection = 'video_projects'
AND field IN ('title', 'description', 'video_file', 'platform');

COMMIT;
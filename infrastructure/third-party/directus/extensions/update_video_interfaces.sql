
-- SQL script to update video field interfaces
-- Run this in Directus database if needed

-- Update video_file field in video_projects to use Visual Video Editor
UPDATE directus_fields 
SET interface = 'visual-video-editor'
WHERE collection = 'video_projects' AND field = 'video_file';

-- Update any file fields that should use enhanced video preview
UPDATE directus_fields 
SET interface = 'auriel-video-preview-enhanced'
WHERE collection IN ('generated_clips', 'video_segments') 
AND field LIKE '%file%';

-- Add display template for better video project titles
UPDATE directus_collections 
SET display_template = '{{title}} - {{platform}}'
WHERE collection = 'video_projects';

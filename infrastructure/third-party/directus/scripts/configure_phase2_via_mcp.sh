#!/bin/bash

# Configure Phase 2 Collections via MCP
# This script uses the MCP server to configure Directus collections

echo "=== Configuring Phase 2 Collections in Directus ==="
echo ""

# Start MCP session
SESSION_ID=$(curl -s -X POST http://localhost:8765/session/start | jq -r '.sessionId')
echo "MCP Session: $SESSION_ID"
echo ""

# Function to create/update collection metadata
configure_collection() {
    local collection=$1
    local icon=$2
    local note=$3
    local color=$4
    local display_template=$5
    
    echo "Configuring $collection..."
    
    # Try to update collection metadata through SQL
    curl -s -X POST "http://localhost:8765/session/$SESSION_ID/tools/call" \
        -H "Content-Type: application/json" \
        -d "{
            \"name\": \"execute_sql\",
            \"arguments\": {
                \"query\": \"INSERT INTO directus_collections (collection, icon, note, color, display_template) VALUES (\$1, \$2, \$3, \$4, \$5) ON CONFLICT (collection) DO UPDATE SET icon = EXCLUDED.icon, note = EXCLUDED.note, color = EXCLUDED.color, display_template = EXCLUDED.display_template\",
                \"params\": [\"$collection\", \"$icon\", \"$note\", \"$color\", \"$display_template\"]
            }
        }" > /dev/null
    
    if [ $? -eq 0 ]; then
        echo "  ✓ Configured $collection"
    else
        echo "  ✗ Failed to configure $collection"
    fi
}

# Configure Video Analysis Collections
echo "=== Video Analysis Collections ==="
configure_collection "video_segments" "movie_filter" "Temporal segmentation of videos for granular analysis" "#8B5CF6" "{{segment_number}} - {{segment_type}}"
configure_collection "scene_analysis" "image_search" "Deep scene-level analysis for each video segment" "#7C3AED" "Scene {{scene_number}} - {{scene_type}}"
configure_collection "audio_analysis" "graphic_eq" "Comprehensive audio analysis for video content" "#6D28D9" "{{analysis_type}} - {{language_detected}}"
configure_collection "motion_analysis" "motion_photos_on" "Track motion patterns and dynamics in videos" "#5B21B6" "{{motion_type}} - Intensity: {{motion_intensity}}"
configure_collection "content_moderation" "security" "Ensure content safety and platform compliance" "#4C1D95" "{{platform}} - {{moderation_status}}"

echo ""
echo "=== Pattern Recognition Collections ==="
configure_collection "pattern_library" "pattern" "Master library of all discovered viral content patterns" "#9333EA" "{{pattern_code}} - {{pattern_name}}"
configure_collection "pattern_detections" "radar" "Records of patterns detected in video content" "#A855F7" "Pattern Detection"
configure_collection "pattern_combinations" "hub" "Effective combinations of multiple patterns" "#A78BFA" "{{combination_code}} - {{combination_name}}"
configure_collection "pattern_learning" "model_training" "Machine learning feedback loop" "#C4B5FD" "{{learning_type}}"

echo ""
echo "=== ML Model Management Collections ==="
configure_collection "ml_models" "psychology" "Registry of all ML models" "#6366F1" "{{model_code}} - {{model_name}}"
configure_collection "model_versions" "history" "Track all versions of each model" "#4F46E5" "v{{version_number}}"
configure_collection "model_deployments" "cloud_upload" "Track model deployments" "#4338CA" "{{deployment_name}}"
configure_collection "model_experiments" "science" "Track ML experiments" "#3730A3" "{{experiment_name}}"
configure_collection "model_feedback" "feedback" "Model feedback collection" "#3730A3" "Feedback"
configure_collection "model_inference_logs" "description" "Inference logging" "#3730A3" "Log Entry"
configure_collection "model_performance_summary" "analytics" "Performance metrics" "#3730A3" "Summary"

echo ""
echo "=== User Analytics Collections ==="
configure_collection "user_analytics" "analytics" "User behavior analytics" "#EC4899" "{{event_type}}"
configure_collection "content_performance" "trending_up" "Content performance metrics" "#DB2777" "{{platform}}"
configure_collection "user_preferences" "settings" "User preferences" "#BE185D" "Preferences"
configure_collection "feedback_surveys" "rate_review" "Feedback collection" "#9F1239" "{{survey_type}}"

echo ""
echo "=== Platform Optimization Collections ==="
configure_collection "resource_optimization" "speed" "Resource optimization" "#059669" "{{optimization_type}}"
configure_collection "platform_health_metrics" "monitor_heart" "Health monitoring" "#047857" "{{metric_name}}"
configure_collection "performance_benchmarks" "speed" "Performance benchmarks" "#065F46" "{{benchmark_name}}"
configure_collection "optimization_history" "history" "Optimization tracking" "#065F46" "History"
configure_collection "platform_sla_tracking" "assignment_turned_in" "SLA compliance" "#065F46" "SLA Tracking"

# End session
echo ""
echo "Ending MCP session..."
curl -s -X POST "http://localhost:8765/session/$SESSION_ID/end" > /dev/null

echo ""
echo "=== Configuration Complete ==="
echo "Phase 2 collections have been configured in Directus."
echo "You may need to refresh your Directus admin panel to see the changes."
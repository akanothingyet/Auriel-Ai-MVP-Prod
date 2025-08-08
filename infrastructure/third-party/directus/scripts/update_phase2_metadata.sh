#!/bin/bash

# Update Phase 2 Collections Metadata in Directus
# Uses the Directus API with admin token

DIRECTUS_URL="http://localhost:8055"
DIRECTUS_TOKEN="${DIRECTUS_ACCESS_TOKEN}"

# Validate that the token is provided
if [ -z "$DIRECTUS_TOKEN" ]; then
    echo "Error: DIRECTUS_ACCESS_TOKEN environment variable not set"
    echo "Please set DIRECTUS_ACCESS_TOKEN before running this script"
    exit 1
fi

echo "=== Updating Phase 2 Collections Metadata ==="
echo ""

# Function to update collection metadata
update_collection() {
    local collection=$1
    local icon=$2
    local note=$3
    local color=$4
    local display_template=$5
    
    echo -n "Updating $collection... "
    
    response=$(curl -s -w "\n%{http_code}" -X PATCH "$DIRECTUS_URL/collections/$collection" \
        -H "Authorization: Bearer $DIRECTUS_TOKEN" \
        -H "Content-Type: application/json" \
        -d "{
            \"meta\": {
                \"icon\": \"$icon\",
                \"note\": \"$note\",
                \"color\": \"$color\",
                \"display_template\": \"$display_template\",
                \"hidden\": false,
                \"singleton\": false,
                \"archive_field\": null,
                \"archive_value\": null,
                \"unarchive_value\": null
            }
        }")
    
    http_code=$(echo "$response" | tail -n1)
    
    if [ "$http_code" = "200" ]; then
        echo "✓"
    else
        echo "✗ (HTTP $http_code)"
    fi
}

# Video Analysis Collections
echo "Video Analysis Collections:"
update_collection "video_segments" "movie_filter" "Temporal segmentation of videos for granular analysis" "#8B5CF6" "{{segment_number}} - {{segment_type}}"
update_collection "scene_analysis" "image_search" "Deep scene-level analysis for each video segment" "#7C3AED" "Scene {{scene_number}} - {{scene_type}}"
update_collection "audio_analysis" "graphic_eq" "Comprehensive audio analysis for video content" "#6D28D9" "{{analysis_type}} - {{language_detected}}"
update_collection "motion_analysis" "motion_photos_on" "Track motion patterns and dynamics in videos" "#5B21B6" "{{motion_type}} - Intensity: {{motion_intensity}}"
update_collection "content_moderation" "security" "Ensure content safety and platform compliance" "#4C1D95" "{{platform}} - {{moderation_status}}"

echo ""
echo "Pattern Recognition Collections:"
update_collection "pattern_library" "pattern" "Master library of all discovered viral content patterns" "#9333EA" "{{pattern_code}} - {{pattern_name}}"
update_collection "pattern_detections" "radar" "Records of patterns detected in video content" "#A855F7" "Pattern Detection #{{id}}"
update_collection "pattern_combinations" "hub" "Effective combinations of multiple patterns" "#A78BFA" "{{combination_code}} - {{combination_name}}"
update_collection "pattern_learning" "model_training" "Machine learning feedback loop for pattern improvement" "#C4B5FD" "{{learning_type}} - {{improvement_percentage}}% improvement"

echo ""
echo "ML Model Management Collections:"
update_collection "ml_models" "psychology" "Registry of all ML models in the Auriel AI system" "#6366F1" "{{model_code}} - {{model_name}} v{{version}}"
update_collection "model_versions" "history" "Track all versions of each model with performance metrics" "#4F46E5" "v{{version_number}} - {{version_tag}}"
update_collection "model_deployments" "cloud_upload" "Track model deployments across different environments" "#4338CA" "{{deployment_name}} - {{environment}}"
update_collection "model_experiments" "science" "Track ML experiments and hyperparameter tuning results" "#3730A3" "{{experiment_name}} - {{experiment_status}}"

echo ""
echo "User Analytics Collections:"
update_collection "user_analytics" "analytics" "Comprehensive user behavior analytics and event tracking" "#EC4899" "{{event_type}} - {{event_category}}"
update_collection "content_performance" "trending_up" "Track performance metrics of content across platforms" "#DB2777" "{{platform}} - {{views_count}} views"
update_collection "user_preferences" "settings" "Store user preferences and personalized settings" "#BE185D" "User Preferences"
update_collection "feedback_surveys" "rate_review" "Structured feedback collection from users" "#9F1239" "{{survey_type}} - NPS: {{nps_score}}"

echo ""
echo "Platform Optimization Collections:"
update_collection "resource_optimization" "speed" "Track and optimize platform resource usage and costs" "#059669" "{{optimization_type}} - {{resource_category}}"
update_collection "platform_health_metrics" "monitor_heart" "Real-time platform health and performance monitoring" "#047857" "{{metric_name}} - {{health_status}}"
update_collection "performance_benchmarks" "speed" "Track and compare performance benchmarks across versions" "#065F46" "{{benchmark_name}} v{{benchmark_version}}"

echo ""
echo "=== Metadata Update Complete ==="
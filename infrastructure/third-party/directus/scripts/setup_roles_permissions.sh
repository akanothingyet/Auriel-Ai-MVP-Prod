#!/bin/bash

# Set up Roles and Permissions for Phase 2
# This script creates custom roles and configures permissions

DIRECTUS_URL="http://localhost:8055"
DIRECTUS_TOKEN="${DIRECTUS_ACCESS_TOKEN}"

# Validate that the token is provided
if [ -z "$DIRECTUS_TOKEN" ]; then
    echo "Error: DIRECTUS_ACCESS_TOKEN environment variable not set"
    echo "Please set DIRECTUS_ACCESS_TOKEN before running this script"
    exit 1
fi

echo "=== Setting up Roles and Permissions ==="
echo ""

# Function to create role
create_role() {
    local name=$1
    local icon=$2
    local description=$3
    
    echo -n "Creating role: $name... "
    
    response=$(curl -s -w "\n%{http_code}" -X POST "$DIRECTUS_URL/roles" \
        -H "Authorization: Bearer $DIRECTUS_TOKEN" \
        -H "Content-Type: application/json" \
        -d "{
            \"name\": \"$name\",
            \"icon\": \"$icon\",
            \"description\": \"$description\",
            \"ip_access\": null,
            \"enforce_tfa\": false,
            \"admin_access\": false,
            \"app_access\": true
        }")
    
    http_code=$(echo "$response" | tail -n1)
    
    if [ "$http_code" = "200" ] || [ "$http_code" = "204" ]; then
        role_id=$(echo "$response" | head -n-1 | jq -r '.data.id')
        echo "✓ (ID: $role_id)"
        echo "$role_id"
    else
        # Check if role already exists
        existing_role=$(curl -s -X GET "$DIRECTUS_URL/roles?filter[name][_eq]=$name" \
            -H "Authorization: Bearer $DIRECTUS_TOKEN" | jq -r '.data[0].id')
        
        if [ "$existing_role" != "null" ] && [ -n "$existing_role" ]; then
            echo "✓ (exists, ID: $existing_role)"
            echo "$existing_role"
        else
            echo "✗ (HTTP $http_code)"
            echo ""
        fi
    fi
}

# Create custom roles
echo "Creating custom roles..."
VIEWER_ROLE=$(create_role "Viewer" "visibility" "Can view content but not modify")
CREATOR_ROLE=$(create_role "Creator" "create" "Can create and modify own content")
PATTERN_MANAGER_ROLE=$(create_role "Pattern Manager" "pattern" "Can manage viral patterns")
ML_ENGINEER_ROLE=$(create_role "ML Engineer" "psychology" "Can manage ML models")
DEVOPS_ROLE=$(create_role "DevOps" "settings_system_daydream" "Can view system metrics")
SUPPORT_ROLE=$(create_role "Support" "support_agent" "Can view user feedback and help users")

echo ""
echo "Setting up permissions..."

# Function to set permissions for a collection
set_permissions() {
    local role_id=$1
    local collection=$2
    local permissions=$3
    
    # Check if permission already exists
    existing=$(curl -s -X GET "$DIRECTUS_URL/permissions?filter[role][_eq]=$role_id&filter[collection][_eq]=$collection" \
        -H "Authorization: Bearer $DIRECTUS_TOKEN" | jq -r '.data[0].id')
    
    if [ "$existing" != "null" ] && [ -n "$existing" ]; then
        # Update existing permission
        curl -s -X PATCH "$DIRECTUS_URL/permissions/$existing" \
            -H "Authorization: Bearer $DIRECTUS_TOKEN" \
            -H "Content-Type: application/json" \
            -d "$permissions" > /dev/null
    else
        # Create new permission
        curl -s -X POST "$DIRECTUS_URL/permissions" \
            -H "Authorization: Bearer $DIRECTUS_TOKEN" \
            -H "Content-Type: application/json" \
            -d "{
                \"role\": \"$role_id\",
                \"collection\": \"$collection\",
                $permissions
            }" > /dev/null
    fi
}

# Viewer permissions (read-only for most collections)
if [ -n "$VIEWER_ROLE" ]; then
    echo ""
    echo "Configuring Viewer permissions..."
    for collection in video_segments scene_analysis audio_analysis motion_analysis pattern_library ml_models model_versions; do
        echo -n "  - $collection: "
        set_permissions "$VIEWER_ROLE" "$collection" '"action": "read", "permissions": {}, "fields": "*"'
        echo "✓"
    done
fi

# Creator permissions (full access to own content)
if [ -n "$CREATOR_ROLE" ]; then
    echo ""
    echo "Configuring Creator permissions..."
    
    # Collections where creators have full access to their own content
    for collection in video_segments scene_analysis audio_analysis motion_analysis content_moderation pattern_detections user_analytics content_performance user_preferences; do
        echo -n "  - $collection: "
        set_permissions "$CREATOR_ROLE" "$collection" '"action": "create", "permissions": {}, "fields": "*"'
        set_permissions "$CREATOR_ROLE" "$collection" '"action": "read", "permissions": {"_or": [{"user_created": {"_eq": "$CURRENT_USER"}}, {"video_project_id": {"user_created": {"_eq": "$CURRENT_USER"}}}]}, "fields": "*"'
        set_permissions "$CREATOR_ROLE" "$collection" '"action": "update", "permissions": {"_or": [{"user_created": {"_eq": "$CURRENT_USER"}}, {"video_project_id": {"user_created": {"_eq": "$CURRENT_USER"}}}]}, "fields": "*"'
        set_permissions "$CREATOR_ROLE" "$collection" '"action": "delete", "permissions": {"_or": [{"user_created": {"_eq": "$CURRENT_USER"}}, {"video_project_id": {"user_created": {"_eq": "$CURRENT_USER"}}}]}, "fields": "*"'
        echo "✓"
    done
fi

# Pattern Manager permissions
if [ -n "$PATTERN_MANAGER_ROLE" ]; then
    echo ""
    echo "Configuring Pattern Manager permissions..."
    for collection in pattern_library pattern_detections pattern_combinations pattern_learning; do
        echo -n "  - $collection: "
        set_permissions "$PATTERN_MANAGER_ROLE" "$collection" '"action": "create", "permissions": {}, "fields": "*"'
        set_permissions "$PATTERN_MANAGER_ROLE" "$collection" '"action": "read", "permissions": {}, "fields": "*"'
        set_permissions "$PATTERN_MANAGER_ROLE" "$collection" '"action": "update", "permissions": {}, "fields": "*"'
        set_permissions "$PATTERN_MANAGER_ROLE" "$collection" '"action": "delete", "permissions": {}, "fields": "*"'
        echo "✓"
    done
fi

# ML Engineer permissions
if [ -n "$ML_ENGINEER_ROLE" ]; then
    echo ""
    echo "Configuring ML Engineer permissions..."
    for collection in ml_models model_versions model_deployments model_experiments model_feedback model_inference_logs model_performance_summary; do
        echo -n "  - $collection: "
        set_permissions "$ML_ENGINEER_ROLE" "$collection" '"action": "create", "permissions": {}, "fields": "*"'
        set_permissions "$ML_ENGINEER_ROLE" "$collection" '"action": "read", "permissions": {}, "fields": "*"'
        set_permissions "$ML_ENGINEER_ROLE" "$collection" '"action": "update", "permissions": {}, "fields": "*"'
        set_permissions "$ML_ENGINEER_ROLE" "$collection" '"action": "delete", "permissions": {}, "fields": "*"'
        echo "✓"
    done
fi

# DevOps permissions (read-only for monitoring)
if [ -n "$DEVOPS_ROLE" ]; then
    echo ""
    echo "Configuring DevOps permissions..."
    for collection in resource_optimization platform_health_metrics performance_benchmarks optimization_history platform_sla_tracking; do
        echo -n "  - $collection: "
        set_permissions "$DEVOPS_ROLE" "$collection" '"action": "read", "permissions": {}, "fields": "*"'
        echo "✓"
    done
fi

# Support permissions
if [ -n "$SUPPORT_ROLE" ]; then
    echo ""
    echo "Configuring Support permissions..."
    for collection in user_analytics content_performance user_preferences feedback_surveys; do
        echo -n "  - $collection: "
        set_permissions "$SUPPORT_ROLE" "$collection" '"action": "read", "permissions": {}, "fields": "*"'
        echo "✓"
    done
    # Support can also update feedback surveys
    set_permissions "$SUPPORT_ROLE" "feedback_surveys" '"action": "update", "permissions": {}, "fields": "*"'
fi

echo ""
echo "=== Roles and Permissions Setup Complete ==="
echo ""
echo "Created roles:"
echo "- Viewer: View-only access to public collections"
echo "- Creator: Create and manage own content"
echo "- Pattern Manager: Manage viral patterns"
echo "- ML Engineer: Manage ML models and experiments"
echo "- DevOps: Monitor system performance"
echo "- Support: View user data and manage feedback"
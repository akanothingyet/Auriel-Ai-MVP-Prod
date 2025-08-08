#!/bin/bash

# Auriel AI - MinIO Bucket Setup Script
# Creates all necessary buckets and policies for the platform

set -e

echo "🚀 Setting up MinIO buckets and policies..."

# Wait for MinIO to be ready
echo "⏳ Waiting for MinIO to be ready..."
sleep 10

# Configure MinIO client aliases
echo "🔧 Configuring MinIO client..."
mc alias set minio1 http://minio-1:9000 ${MINIO_ROOT_USER} ${MINIO_ROOT_PASSWORD}
mc alias set minio2 http://minio-2:9000 ${MINIO_ROOT_USER} ${MINIO_ROOT_PASSWORD}

# Create buckets on primary node
echo "📁 Creating buckets..."

# Auriel AI application buckets
mc mb minio1/auriel-videos --ignore-existing
mc mb minio1/auriel-processed --ignore-existing
mc mb minio1/auriel-thumbnails --ignore-existing
mc mb minio1/auriel-exports --ignore-existing
mc mb minio1/auriel-temp --ignore-existing

# Directus CMS buckets
mc mb minio1/directus-uploads --ignore-existing
mc mb minio1/directus-assets --ignore-existing

# Supabase storage buckets
mc mb minio1/supabase-storage --ignore-existing
mc mb minio1/supabase-backups --ignore-existing

# ML/AI model storage buckets
mc mb minio1/auriel-models --ignore-existing
mc mb minio1/auriel-datasets --ignore-existing
mc mb minio1/auriel-experiments --ignore-existing
mc mb minio1/auriel-features --ignore-existing

# System buckets
mc mb minio1/auriel-logs --ignore-existing
mc mb minio1/auriel-config --ignore-existing
mc mb minio1/auriel-backups --ignore-existing

# Mirror buckets to secondary node for redundancy
echo "🔄 Setting up bucket mirroring..."
mc mirror minio1/auriel-videos minio2/auriel-videos --overwrite &
mc mirror minio1/auriel-processed minio2/auriel-processed --overwrite &
mc mirror minio1/auriel-thumbnails minio2/auriel-thumbnails --overwrite &
mc mirror minio1/directus-uploads minio2/directus-uploads --overwrite &
mc mirror minio1/supabase-storage minio2/supabase-storage --overwrite &
mc mirror minio1/auriel-models minio2/auriel-models --overwrite &

# Wait for mirroring to complete
wait

# Set bucket policies
echo "🔐 Setting bucket policies..."

# Public read policy for thumbnails and processed videos
cat > /tmp/public-read-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": ["*"]
      },
      "Action": ["s3:GetObject"],
      "Resource": ["arn:aws:s3:::auriel-thumbnails/*", "arn:aws:s3:::auriel-processed/*"]
    }
  ]
}
EOF

mc policy set-json /tmp/public-read-policy.json minio1/auriel-thumbnails
mc policy set-json /tmp/public-read-policy.json minio1/auriel-processed

# Private policy for sensitive data
mc policy set private minio1/auriel-videos
mc policy set private minio1/auriel-models
mc policy set private minio1/auriel-datasets
mc policy set private minio1/auriel-experiments
mc policy set private minio1/auriel-backups
mc policy set private minio1/supabase-backups

# Set lifecycle policies
echo "♻️ Setting lifecycle policies..."

# Auto-delete temp files after 7 days
cat > /tmp/temp-lifecycle.json <<EOF
{
  "Rules": [
    {
      "ID": "TempFileCleanup",
      "Status": "Enabled",
      "Filter": {
        "Prefix": ""
      },
      "Expiration": {
        "Days": 7
      }
    }
  ]
}
EOF

mc ilm import minio1/auriel-temp < /tmp/temp-lifecycle.json

# Archive old logs after 30 days, delete after 90 days
cat > /tmp/logs-lifecycle.json <<EOF
{
  "Rules": [
    {
      "ID": "LogsArchival",
      "Status": "Enabled",
      "Filter": {
        "Prefix": ""
      },
      "Transitions": [
        {
          "Days": 30,
          "StorageClass": "GLACIER"
        }
      ],
      "Expiration": {
        "Days": 90
      }
    }
  ]
}
EOF

mc ilm import minio1/auriel-logs < /tmp/logs-lifecycle.json

# Create service accounts
echo "👤 Creating service accounts..."

# Auriel AI application service account
mc admin user add minio1 auriel-app ${MINIO_ROOT_PASSWORD}
cat > /tmp/auriel-app-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::auriel-*",
        "arn:aws:s3:::auriel-*/*"
      ]
    }
  ]
}
EOF

mc admin policy add minio1 auriel-app-policy /tmp/auriel-app-policy.json
mc admin policy set minio1 auriel-app-policy user=auriel-app

# Directus service account
mc admin user add minio1 directus-service ${MINIO_ROOT_PASSWORD}
cat > /tmp/directus-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::directus-*",
        "arn:aws:s3:::directus-*/*"
      ]
    }
  ]
}
EOF

mc admin policy add minio1 directus-policy /tmp/directus-policy.json
mc admin policy set minio1 directus-policy user=directus-service

# Supabase service account
mc admin user add minio1 supabase-service ${MINIO_ROOT_PASSWORD}
cat > /tmp/supabase-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::supabase-*",
        "arn:aws:s3:::supabase-*/*"
      ]
    }
  ]
}
EOF

mc admin policy add minio1 supabase-policy /tmp/supabase-policy.json
mc admin policy set minio1 supabase-policy user=supabase-service

# Enable bucket notifications (for real-time features)
echo "📢 Setting up bucket notifications..."
mc event add minio1/auriel-videos arn:minio:sqs::_:webhook --event put,delete --prefix "" --suffix ""
mc event add minio1/auriel-processed arn:minio:sqs::_:webhook --event put,delete --prefix "" --suffix ""

# Set up bucket replication between nodes
echo "🔄 Setting up real-time replication..."
mc replicate add minio1/auriel-videos --remote-bucket minio2/auriel-videos --replicate delete,delete-marker,replica-metadata-sync
mc replicate add minio1/auriel-models --remote-bucket minio2/auriel-models --replicate delete,delete-marker,replica-metadata-sync

# Test bucket access
echo "🧪 Testing bucket access..."
echo "Test file" | mc pipe minio1/auriel-temp/test.txt
mc cat minio1/auriel-temp/test.txt
mc rm minio1/auriel-temp/test.txt

# Generate access keys for applications
echo "🔑 Generating access keys..."
mc admin user svcacct add minio1 auriel-app --access-key AURIELAPP123456789 --secret-key auriel-app-secret-key-2025
mc admin user svcacct add minio1 directus-service --access-key DIRECTUS123456789 --secret-key directus-secret-key-2025
mc admin user svcacct add minio1 supabase-service --access-key SUPABASE123456789 --secret-key supabase-secret-key-2025

echo "✅ MinIO setup completed successfully!"
echo ""
echo "📊 MinIO Status:"
mc admin info minio1
echo ""
echo "📁 Created Buckets:"
mc ls minio1
echo ""
echo "🔑 Service Account Keys:"
echo "  Auriel AI App: AURIELAPP123456789 / auriel-app-secret-key-2025"
echo "  Directus: DIRECTUS123456789 / directus-secret-key-2025"
echo "  Supabase: SUPABASE123456789 / supabase-secret-key-2025"
echo ""
echo "🌐 MinIO Console URLs:"
echo "  Primary: http://localhost:9001"
echo "  Secondary: http://localhost:9003"
echo "  Gateway: http://localhost:9100"
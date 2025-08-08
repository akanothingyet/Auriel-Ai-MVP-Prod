# Critical Files Containing Hardcoded Credentials

## Immediate Action Required

### 1. Source Code Files (HIGHEST PRIORITY)

#### TypeScript Files
- `auriel-ai-platform/src/worker.ts` (Line 29)
- `auriel-ai-platform/src/services/AurielAIClient.ts` (Lines 381-382)
- `auriel-ai-platform/src/test-auth-direct.ts` (Lines 9-10, 49-50)
- `auriel-ai-platform/src/test-connection.ts` (Lines 39-40)
- `auriel-ai-platform/src/test-simple.ts` (Lines 10-11)
- `auriel-ai-platform/src/test-upload.ts` (Lines 12-13)
- `auriel-ai-platform/src/test-upload-local.ts`
- `auriel-ai-platform/src/example-usage.ts`
- `auriel-ai-platform/sync-service/index.js`

#### Batch/Script Files
- `deploy_functions.bat` (Line 6 - Supabase access token)

#### Environment Files (Should be in .gitignore)
- `development/config/.env.auriel-ai` (Contains actual credentials)
- `development/config/.env`
- `mcp-server/.env`
- `auriel-ai-dashboard-v0-ui-dev/.env.local`

### 2. Docker Configuration Files

- `deployment/docker/ml/docker-compose.ml-infrastructure.yml` (Lines 136-137)
- `deployment/docker/ml/docker-compose.cloud-free.yml` (Lines 55-56, 109-110)
- `deployment/docker/core/docker-compose.auriel-ai.yml`

### 3. Documentation Files (Lower Priority but Still Important)

- `INTEGRATION_CONFIGURATION_REPORT.md` (Line 61)
- `auriel-ai-platform/QUICK_START_CLAUDE_CODE.md` (Line 33)
- `docs/01-getting-started/quick-setup.md`
- `docs/01-getting-started/unified-setup-guide.md`
- `docs/01-getting-started/docker-setup.md`
- `docs/01-getting-started/macos-setup.md`

### 4. Shell Scripts

- `scripts/minio-setup.sh` (Lines 16-17, 144, 170, 196)
- `deployment/scripts/startup/setup_auriel_ai_macos.sh`
- `deployment/scripts/maintenance/sync_directus_collections.sh`

### 5. Python Scripts

- `scripts/processing/video-pipeline/process_video_simple.py`
- `scripts/processing/video-pipeline/process_uploaded_video.py`
- `scripts/processing/clip-generation/generate_actual_clips.py`
- `scripts/processing/clip-generation/generate_clips_consistent.py`
- `scripts/processing/clip-generation/generate_clips_simple.py`

## Quick Fix Commands

To quickly identify all files with specific credentials:

```bash
# Find ${ADMIN_EMAIL}
grep -r "${ADMIN_EMAIL}" . --include="*.ts" --include="*.js" --include="*.py" --exclude-dir=node_modules

# Find Supabase keys
grep -r "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" . --include="*.ts" --include="*.js" --exclude-dir=node_modules

# Find MinIO credentials
grep -r "${MINIO_ROOT_USER}\|${MINIO_ROOT_PASSWORD}" . --include="*.yml" --include="*.yaml"
```

## Automated Removal

Run these scripts in order:

1. `./scripts/security/remove-hardcoded-credentials.sh` - Identifies files
2. `./scripts/security/apply-credential-replacements.sh` - Applies replacements

## Manual Review Required

Some files may need manual intervention:
- Complex connection strings
- Credentials in comments or documentation
- Test fixtures that intentionally use fake credentials
- Configuration examples that should remain as placeholders
EOF < /dev/null
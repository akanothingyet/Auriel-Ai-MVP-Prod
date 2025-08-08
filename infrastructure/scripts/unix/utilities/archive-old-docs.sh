#!/bin/bash
set -e

# Archive old documentation files during consolidation
# Phase 3.2 - Documentation Consolidation

echo "📚 Starting documentation archival process..."

# Create archive directories
mkdir -p docs/archive/test-reports
mkdir -p docs/archive/development-history
mkdir -p docs/archive/security-reports
mkdir -p docs/archive/integration-reports
mkdir -p docs/archive/performance-reports
mkdir -p docs/archive/setup-guides

# Archive checkpoint files
echo "📦 Archiving checkpoint files..."
find . -name "checkpoint*.md" -not -path "./docs/archive/*" -exec mv {} docs/archive/development-history/ \; 2>/dev/null
find . -name "phase*_*.md" -not -path "./docs/archive/*" -exec mv {} docs/archive/development-history/ \; 2>/dev/null

# Archive test reports
echo "📦 Archiving test reports..."
mv COMPREHENSIVE_TEST_VALIDATION_REPORT.md docs/archive/test-reports/ 2>/dev/null
mv INTEGRATION_TEST_VALIDATION.json docs/archive/test-reports/ 2>/dev/null
mv test_results_*.json docs/archive/test-reports/ 2>/dev/null
mv *_TEST_REPORT.md docs/archive/test-reports/ 2>/dev/null

# Archive security reports (keeping sensitive ones)
echo "📦 Archiving security reports..."
mv SECURITY_ASSESSMENT_DOCUMENTATION_REORG.md docs/archive/security-reports/ 2>/dev/null
mv SECURITY_ACCESS_AUDIT_*.md docs/archive/security-reports/ 2>/dev/null
mv CREDENTIAL_*.md docs/archive/security-reports/ 2>/dev/null
mv CRITICAL_FILES_WITH_CREDENTIALS.md docs/archive/security-reports/ 2>/dev/null

# Archive integration reports
echo "📦 Archiving integration reports..."
mv INTEGRATION_TEST_SUMMARY.md docs/archive/integration-reports/ 2>/dev/null
mv INTEGRATION_FIX_REPORT.md docs/archive/integration-reports/ 2>/dev/null

# Archive old setup guides
echo "📦 Archiving old setup guides..."
mv README_NEXTJS.md docs/archive/setup-guides/ 2>/dev/null
mv SETUP_GUIDE.md docs/archive/setup-guides/ 2>/dev/null
mv DOCKER_SETUP_GUIDE.md docs/archive/setup-guides/ 2>/dev/null

# Archive deployment reports
echo "📦 Archiving deployment reports..."
mv DEPLOYMENT_PROGRESS_DASHBOARD.md docs/archive/development-history/ 2>/dev/null
mv auriel-ai-deployment.md docs/archive/development-history/ 2>/dev/null

# Archive migration reports
echo "📦 Archiving migration reports..."
mv MIGRATION_STATUS_REPORT.md docs/archive/development-history/ 2>/dev/null

# Archive individual component docs that were consolidated
echo "📦 Archiving consolidated component docs..."
mv AI-SYSTEMS-SUMMARY.md docs/archive/development-history/ 2>/dev/null
mv ai-52-system-requirements.md docs/archive/development-history/ 2>/dev/null
mv ai-systems-requirements.md docs/archive/development-history/ 2>/dev/null

# Clean up project plan files (keep only active ones)
echo "📦 Organizing project plans..."
mkdir -p docs/archive/project-plans
find . -name "projectplan-*.md" -mtime +30 -exec mv {} docs/archive/project-plans/ \; 2>/dev/null

# Remove truly redundant files from credential-removal-backup
echo "🗑️  Removing redundant backup files..."
rm -rf credential-removal-backup/docs/archive/ 2>/dev/null
rm -rf credential-removal-backup/SECURITY_*.md 2>/dev/null
rm -rf credential-removal-backup/INTEGRATION_*.md 2>/dev/null

# Create archive index
echo "📝 Creating archive index..."
cat > docs/archive/INDEX.md << 'EOF'
# Documentation Archive Index

This directory contains archived documentation from the consolidation effort on January 27, 2025.

## Archive Structure

### development-history/
- Checkpoint documentation (checkpoint-*.md)
- Phase completion reports (phase*_*.md)
- Migration status reports
- Old deployment dashboards

### test-reports/
- Comprehensive test validation reports
- Integration test results
- Performance test results
- Test JSON outputs

### security-reports/
- Security assessment reports
- Credential audit reports
- Access audit logs
- **Note**: Contains sensitive information - restricted access

### integration-reports/
- Integration test summaries
- Integration fix reports
- Service integration documentation

### performance-reports/
- Performance baseline reports
- Optimization reports
- Benchmark results

### setup-guides/
- Old setup guides
- Framework-specific READMEs
- Deprecated installation instructions

### project-plans/
- Older project plan documents
- Archived feature specifications
- Historical roadmaps

## Accessing Archived Content

These files are kept for historical reference. For current documentation, please refer to:

- [Main Documentation](../../README.md)
- [Security Documentation](../../06-security/SECURITY.md)
- [Integration Guide](../../03-development/INTEGRATION.md)
- [Performance Guide](../../05-operations/PERFORMANCE.md)

## Retention Policy

- Development history: 1 year
- Test reports: 6 months
- Security reports: 2 years (compliance requirement)
- Integration reports: 6 months
- Performance reports: 1 year
- Setup guides: 6 months
- Project plans: 1 year

Files will be permanently deleted after their retention period unless marked for permanent retention.
EOF

# Count files moved
ARCHIVED_COUNT=$(find docs/archive -type f -name "*.md" -o -name "*.json" | wc -l)

echo "✅ Documentation archival complete!"
echo "📊 Archived $ARCHIVED_COUNT files"
echo "📁 Archive location: docs/archive/"
echo ""
echo "Next steps:"
echo "1. Review archived files for any needed content"
echo "2. Update any broken links in remaining documentation"
echo "3. Commit the consolidated documentation structure"
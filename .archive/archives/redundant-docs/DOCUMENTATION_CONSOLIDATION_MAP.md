# Documentation Consolidation Mapping

This document maps the consolidation of 200+ documentation files into an organized structure of ~50 files.

## Phase 3.2 Consolidation Plan

### 1. Security Documentation Consolidation

**Target File**: `docs/06-security/SECURITY.md`

**Files to Consolidate**:
- COMPREHENSIVE_SECURITY_AUDIT_REPORT.md → Section: "Security Audit Results"
- FINAL_SECURITY_ASSESSMENT_PRODUCTION_READY.md → Section: "Production Security"
- FINAL_SECURITY_ASSESSMENT_REPORT.md → Section: "Assessment Summary"
- SECURITY_ACCESS_AUDIT_20250727_102612.md → Section: "Access Control"
- SECURITY_ASSESSMENT_DOCUMENTATION_REORG.md → Archive
- SECURITY_CREDENTIALS_AUDIT.md → Section: "Credentials Management"
- SECURITY_CHECKLIST.md → Section: "Security Checklist"
- SECURITY_REVIEW_VIDEO_PROCESSING.md → Section: "Video Processing Security"
- SECURITY_VALIDATION_REPORT.md → Section: "Validation Results"
- CREDENTIAL_REMOVAL_REPORT.md → Archive (sensitive)
- CREDENTIAL_SCAN_REPORT.md → Archive (sensitive)

### 2. Integration Documentation Consolidation

**Target File**: `docs/03-development/INTEGRATION.md`

**Files to Consolidate**:
- INTEGRATION_ANALYSIS_REPORT.md → Section: "Integration Analysis"
- INTEGRATION_CONFIGURATION_REPORT.md → Section: "Configuration Guide"
- INTEGRATION_FIX_REPORT.md → Section: "Common Issues"
- INTEGRATION_TEST_REPORT.md → Section: "Testing Guidelines"
- INTEGRATION_TEST_SUMMARY.md → Archive
- SERVICE_INTEGRATION_VALIDATION_REPORT.md → Section: "Service Integration"
- COMPREHENSIVE_INTEGRATION_TEST_REPORT.md → Section: "Test Results"

### 3. Performance Documentation Consolidation

**Target File**: `docs/05-operations/PERFORMANCE.md`

**Files to Consolidate**:
- PERFORMANCE_OPTIMIZATION_IMPLEMENTATION_GUIDE.md → Section: "Optimization Guide"
- PERFORMANCE_VALIDATION_REPORT.md → Section: "Validation Results"
- AURIEL_AI_PERFORMANCE_BASELINE_REPORT.md → Section: "Performance Baselines"
- docs/POSTGRESQL_OPTIMIZATIONS.md → Section: "Database Performance"

### 4. Architecture Documentation Consolidation

**Target File**: `docs/02-architecture/ARCHITECTURE.md`

**Files to Consolidate**:
- auriel-ai-platform/ARCHITECTURE_CLAUDE_CODE.md → Section: "Platform Architecture"
- COMPLETE_SYSTEM_BREAKDOWN.md → Section: "System Components"
- MCP_SUPABASE_ARCHITECTURE.md → Section: "MCP Integration"
- docs/ARCHITECTURE_INTEGRATION_ANALYSIS.md → Section: "Integration Points"

### 5. Setup & Deployment Consolidation

**Target File**: `docs/01-getting-started/SETUP.md`

**Files to Consolidate**:
- SETUP_GUIDE.md → Main content
- DOCKER_SETUP_GUIDE.md → Section: "Docker Setup"
- QUICK_START.md → Section: "Quick Start"
- auriel-ai-platform/QUICK_START_CLAUDE_CODE.md → Section: "Claude Code Setup"

**Target File**: `docs/04-deployment/DEPLOYMENT.md`

**Files to Consolidate**:
- DEPLOYMENT_SOP.md → Main content
- auriel-ai-deployment.md → Section: "Deployment Steps"
- DEPLOYMENT_PROGRESS_DASHBOARD.md → Archive
- docs/PHASE1_DEPLOYMENT.md → Archive

### 6. AI Systems Documentation

**Target File**: `docs/02-architecture/ai-systems/AI_SYSTEMS.md`

**Files to Consolidate**:
- AI_SYSTEMS_STATUS_REPORT.md → Section: "System Status"
- AI-SYSTEMS-SUMMARY.md → Section: "Systems Overview"
- ai-52-system-requirements.md → Section: "Requirements"
- ai-systems-requirements.md → Merge with above

### 7. Test Reports Archive

**Archive Directory**: `docs/archive/test-reports/`

**Files to Archive**:
- COMPREHENSIVE_TEST_VALIDATION_REPORT.md
- INTEGRATION_TEST_VALIDATION.json
- test_results_*.json
- All checkpoint_*.md files
- All phase*_*.md files

### 8. Checkpoint & Phase Reports Archive

**Archive Directory**: `docs/archive/development-history/`

**Files to Archive**:
- checkpoint-0.08-summary.md
- checkpoint-1.2-completion.md
- checkpoint-1.3-completion.md
- checkpoint-1.5-completion.md
- checkpoint_*.md (all variations)
- phase*_*.md (all variations)
- MIGRATION_STATUS_REPORT.md

### 9. Project Plans Consolidation

**Target File**: `docs/07-reference/PROJECT_PLANS.md`

**Files to Consolidate**:
- projectplan-*.md files → Organized by category
- Keep only active/relevant plans

### 10. Video Processing Documentation

**Target File**: `docs/05-operations/VIDEO_PROCESSING.md`

**Files to Consolidate**:
- VIDEO_UPLOAD_GUIDE.md → Section: "Upload Process"
- SECURITY_REVIEW_VIDEO_PROCESSING.md → Section: "Security Considerations"

### 11. API Documentation

**Target File**: `docs/03-development/api/API_REFERENCE.md`

**Files to Consolidate**:
- All API-related documentation from various files
- MCP_SERVER_TOOLS_GUIDE.md → Section: "MCP Tools"

### 12. Operational Documentation

**Target File**: `docs/05-operations/OPERATIONS.md`

**Files to Consolidate**:
- OPERATIONAL_GUIDE.md → Main content
- TERMINAL_QUICK_REFERENCE.md → Section: "Terminal Commands"
- COMMAND_REFERENCE.md → Merge with above

### 13. Documentation Management

**Target File**: `docs/DOCUMENTATION_INDEX.md`

**Files to Consolidate**:
- DOCUMENTATION_INDEX.md → Update with new structure
- _DOCUMENTATION_SUMMARY.md → Archive
- docs/DOCUMENTATION_MAINTENANCE_GUIDE.md → Section: "Maintenance"

## Files to Delete After Consolidation

### Redundant Files
- Multiple versions of same content in credential-removal-backup/
- Duplicate test reports
- Old checkpoint summaries
- Temporary fix reports

### Obsolete Files
- README_NEXTJS.md (merged into main docs)
- Individual UI component guides (consolidated)
- Old migration scripts documentation

## Implementation Steps

1. **Create Target Structure** (30 min)
   - Create new consolidated files
   - Set up proper sections

2. **Content Migration** (2-3 hours)
   - Copy relevant content to new files
   - Remove duplicates
   - Update cross-references

3. **Archive Old Files** (30 min)
   - Move to archive directories
   - Keep for historical reference

4. **Update References** (1 hour)
   - Update all links in code
   - Update README files
   - Update configuration files

5. **Validation** (30 min)
   - Check all links work
   - Verify no content lost
   - Test documentation navigation

## Success Metrics

- ✅ Reduced from 200+ to ~50 documentation files
- ✅ Clear navigation structure
- ✅ No duplicate content
- ✅ All links functional
- ✅ Improved findability
- ✅ Maintained version history in archives

## Next Steps

After consolidation:
1. Set up automated documentation generation
2. Create documentation templates
3. Implement documentation CI/CD
4. Add search functionality
5. Create documentation style guide
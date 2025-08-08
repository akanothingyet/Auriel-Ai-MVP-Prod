# Documentation Reorganization Manifest

This file tracks all documentation changes made during the reorganization process.

## Files to Move to docs/

### To docs/01-getting-started/ ✅
- ~~START_HERE.md → docs/01-getting-started/README.md~~ (Existing README kept, content incorporated)
- ~~QUICK_SETUP_CHECKLIST.md → docs/01-getting-started/quick-setup.md~~ ✅
- ~~FRIEND_HANDOFF_GUIDE.md → docs/01-getting-started/team-onboarding.md~~ ✅
- ~~CLAUDE_MACOS_SETUP.md → docs/01-getting-started/macos-setup.md~~ ✅ (Note: Original was env vars doc)
- ~~DOCKER-SETUP-GUIDE.md → docs/01-getting-started/docker-setup.md~~ ✅
- ~~COMPLETE_SETUP_GUIDE.md → docs/01-getting-started/complete-setup.md~~ ✅ (Note: Original was visual editor doc)
- **Created**: docs/01-getting-started/executive-summary.md ✅

### To docs/02-architecture/ ✅
- ~~COMPLETE_SYSTEM_BREAKDOWN.md → docs/02-architecture/system-overview.md~~ ✅
- ~~DIRECTUS_COMPLETE_SYSTEM_BREAKDOWN.md → docs/02-architecture/directus-architecture.md~~ ✅
- ~~Complete Database Schema for Auriel AI MVP Migration.md → docs/02-architecture/database-schema.md~~ ✅ (SQL → Documentation)
- ~~DATABASE_INTEGRATION_ANALYSIS.md → docs/02-architecture/database-integration.md~~ ✅
- ~~SYSTEM_INTEGRATION_SUMMARY.md → docs/02-architecture/integration-summary.md~~ ✅
- ~~ai-52-system-requirements.md → docs/02-architecture/ai-systems.md~~ ✅
- ~~missing-ai-systems-implementation.md → docs/02-architecture/ai-systems-details.md~~ ✅
- ~~MCP_SUPABASE_ARCHITECTURE.md → docs/02-architecture/mcp-architecture.md~~ ✅

### To docs/03-development/ ✅
- ~~DIRECTUS_DATA_MODEL_CONFIGURATION.md → docs/03-development/directus-data-model.md~~ ✅
- ~~DIRECTUS_FLOWS_DOCUMENTATION.md → docs/03-development/directus-flows.md~~ ✅
- ~~DIRECTUS_VISUAL_EDITOR_SETUP.md → docs/03-development/visual-editor.md~~ ✅
- ~~BATCH_PROCESSING_SCHEMA_COMPLETE.md → docs/03-development/batch-processing.md~~ ✅
- ~~INTEGRATION_DOCS.md → docs/03-development/integration-guide.md~~ ✅
- ~~DESIGN-SYSTEM.md → docs/03-development/design-system.md~~ ✅
- ~~MCP_SETUP_GUIDE.md → docs/03-development/mcp-setup.md~~ ✅
- ~~MCP_SERVER_TOOLS_GUIDE.md → docs/03-development/mcp-tools.md~~ ✅
- **Created**: docs/03-development/README.md ✅

### To docs/04-deployment/ (IN PROGRESS)
- ~~COMPLETE_DEPLOYMENT_GUIDE.md → docs/04-deployment/README.md~~ ✅
- ~~CONTAINERIZATION_DEPLOYMENT_GUIDE.md → docs/04-deployment/containerization.md~~ ✅
- OPTION_1_DEPLOYMENT.md → docs/04-deployment/deployment-options.md
- PRODUCTION_DEPLOYMENT_REPORT.md → docs/04-deployment/production-deployment.md
- PRODUCTION_READINESS_SOLUTIONS.md → docs/04-deployment/production-readiness.md
- DEPLOYMENT_TEST_PLAN.md → docs/04-deployment/deployment-testing.md
- DEPLOY_VIDEO_WORKFLOW.md → docs/04-deployment/video-workflow-deployment.md
- ROLLBACK_PROCEDURES.md → docs/04-deployment/rollback.md
- MONITORING_SETUP_COMPLETE.md → docs/04-deployment/monitoring.md

### To docs/05-operations/
- OPERATIONAL_GUIDE.md → docs/05-operations/README.md
- TEAM_VIDEO_UPLOAD_SOP.md → docs/05-operations/video-upload-sop.md
- WORKING_CLIP_PREVIEW.md → docs/05-operations/clip-preview.md
- CLIP_VIEWING_AND_EXPORT_GUIDE.md → docs/05-operations/clip-export.md
- WORKFLOW_GAP_ANALYSIS.md → docs/05-operations/workflow-analysis.md
- DRAG_DROP_SETUP.md → docs/05-operations/drag-drop-upload.md
- DIRECTUS_VIDEO_PLAYBACK_SETUP.md → docs/05-operations/video-playback.md
- COMPREHENSIVE_DEBUG_PROTOCOLS.md → docs/05-operations/debugging.md
- DOCKER_ERROR_DEBUG_PROTOCOL.md → docs/05-operations/docker-debugging.md

### To docs/06-security/
- SECURITY_CHECKLIST.md → docs/06-security/checklist.md
- SECURITY_VALIDATION_REPORT.md → docs/06-security/validation-report.md
- SECURITY_REVIEW_VIDEO_PROCESSING.md → docs/06-security/video-processing-security.md

### To docs/07-reference/
- COMMAND_REFERENCE.md → docs/07-reference/commands.md
- DIRECTUS_COLLECTIONS_SUMMARY.md → docs/07-reference/directus-collections.md
- SUPABASE_CONFIG_SUMMARY.md → docs/07-reference/supabase-config.md
- auriel-ai-deployment.md → docs/07-reference/deployment-reference.md

### To project-plans/
- projectplan.md (keep in root)
- All projectplan-*.md files → project-plans/

### To claude-coordination/ (already exists)
- CLAUDE_HANDOFF_INSTRUCTIONS.md → claude-coordination/handoff-instructions.md
- CLAUDE.md (keep in root - active deployment workflow)

## Files to Delete (Outdated/Temporary)

### Checkpoint Files
- checkpoint-0.08-summary.md
- checkpoint-1.2-completion.md
- checkpoint-1.3-completion.md
- checkpoint-1.5-completion.md
- checkpoint_1.1_completion_summary.md
- checkpoint_1.2_completion_summary.md
- checkpoint_1.2_test_report.md
- checkpoint_1_17_verification_report.md
- checkpoint_1_17_verification_summary.md
- checkpoint_1_5_completion_summary.md
- enhanced-checkpoint-workflow.md

### Test Reports
- IMPLEMENTATION_TEST_REPORT.md
- MCP_SERVER_TEST_REPORT.md
- COMPREHENSIVE_TEST_RESULTS.json
- checkpoint_3_test_results.json
- phase3_test_report.json
- phase3_test_report_fixed.json

### Temporary/Outdated Docs
- UI_IMPLEMENTATION_GUIDE.md
- VIDEO_UPLOAD_GUIDE.md
- VIRAL_METRICS_CUSTOMIZATION.md
- QUICK_REFERENCE.md
- Auriel AI Team Integration Guide- Complete Onboarding & Usage Manual.md
- DIRECTUS_VISUAL_EDITOR_COMPLETE.md
- AURIEL_CONSISTENT_PROCESSING_SOLUTION.md
- AURIEL_DEPLOYMENT_MASTER_PLAN.md
- NEXT_SESSION_TODO.md
- NEXT_STEPS_SUMMARY.md
- LAUNCH_STATUS_REPORT.md
- FLOW_IMPLEMENTATION_REPORT.md
- FINAL_IMPLEMENTATION_STATUS.md
- FINAL_INTEGRATION_REVIEW.md
- HANDOFF_FILE_MANIFEST.md
- VISUAL_EDITOR_DEPLOYMENT_LOG.md
- DIRECTUS_ROLLBACK_STATE.md
- phase1_optimization_report_20250723_055522.md
- optimization_report.md
- final_deployment_guide.md
- QUICK_START_TOMORROW.md
- _DOCUMENTATION_SUMMARY.md
- DOCUMENTATION_UPDATE_SUMMARY.md
- DOCUMENTATION_REORGANIZATION_PLAN.md
- DOCUMENTATION_INDEX.md
- NEW_DOCUMENTATION_LIST.md
- PHASE_1_COMPLETION_REPORT.md

### Design System Prompts (temporary)
- design-system-implementation-prompt.md
- design-system-checkpoint-prompts.md
- design-system-checkpoint-prompt-simplified.md
- design-system-changes.md
- database-collection-forms.md
- library-analysis-report.md

### MCP Temporary Files
- MCP_FIXED_SOLUTION.md
- MCP_FINAL_SOLUTION.md
- MCP_QUICK_START.md
- MCP_CURSOR_SETUP.md
- CURSOR_MCP_SETUP.md

### V0 Dev Setup
- v0dev-setup-instructions.md

### README Files to Update
- README_NEXTJS.md (merge into docs if needed)

## New Files to Create

### Section README Files
- docs/README.md (main documentation index)
- docs/01-getting-started/README.md
- docs/02-architecture/README.md
- docs/03-development/README.md
- docs/04-deployment/README.md
- docs/05-operations/README.md
- docs/06-security/README.md
- docs/07-reference/README.md

### Missing Documentation
- docs/03-development/api-reference.md (consolidate all API docs)
- docs/03-development/testing-guide.md
- docs/03-development/ci-cd.md
- docs/01-getting-started/executive-summary.md
- docs/07-reference/glossary.md
- docs/07-reference/environment-variables.md
- docs/07-reference/configuration.md

## Summary

- **Total files to move**: ~70
- **Total files to delete**: ~50
- **New files to create**: ~20
- **Final root directory docs**: <20 (target achieved)
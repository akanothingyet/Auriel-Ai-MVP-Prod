# Documentation Migration Map

This file tracks the reorganization of Auriel AI documentation during the master cleanup project.

## Migration Summary
- **Start Date**: 2025-01-27
- **Status**: In Progress
- **Total Files**: 162 MD files
- **Target Root Files**: ≤6 essential documents

## Critical Security Findings
⚠️ **IMMEDIATE ACTION REQUIRED**: 
- Multiple files contain exposed credentials (admin passwords, database passwords)
- These must be sanitized before archival
- See security report for full details

## File Movements

### Root Directory Changes
**Keep (6 files):**
- `README.md` - Main project documentation
- `CLAUDE.md` - Active deployment workflow
- `LICENSE` - Legal requirement
- `projectplan.md` - Main project roadmap
- `OPERATIONAL_GUIDE.md` - Critical operations guide
- `AURIEL_AI_EXECUTION_PROMPTS.md` - Active agent prompts

**Move to Archive:**
```
DOCUMENTATION_CLEANUP_SUMMARY.md → docs/archive/legacy/
DOCUMENTATION_REORGANIZATION_STATUS.md → docs/archive/legacy/
DOCUMENTATION_REORGANIZATION_PLAN.md → docs/archive/legacy/
INTEGRATION_DOCUMENTATION_UPDATE_REPORT.md → docs/archive/legacy/
DOCUMENTATION_MANIFEST.md → docs/archive/legacy/
ai-systems-requirements.md → docs/archive/legacy/ (duplicated in docs/02-architecture/)
```

**Move to Appropriate Locations:**
```
README_NEXTJS.md → docs/03-development/nextjs-guide.md
AURIEL_AI_V0DEV_PRD.md → docs/07-reference/product-requirements.md
projectplan-switch-component-migration.md → project-plans/
projectplan-supabase-directus.md → project-plans/
OPTION_1_DEPLOYMENT.md → docs/archive/legacy/ (empty file, real content in docs/04-deployment/)
```

### Consolidation Targets

**Setup Documentation (5 files → 1):**
```
docs/01-getting-started/setup-guide.md ──┐
docs/01-getting-started/quick-setup.md ───├─→ docs/01-getting-started/unified-setup-guide.md
docs/01-getting-started/complete-setup.md ┤
docs/01-getting-started/docker-setup.md ──┤
docs/01-getting-started/macos-setup.md ───┘
```

**AI Systems Documentation (4 files → 1):**
```
docs/02-architecture/ai-systems.md ─────────┐
docs/02-architecture/ai-systems-summary.md ├─→ docs/02-architecture/ai-systems-complete.md
docs/02-architecture/ai-systems-details.md ┤
ai-systems-requirements.md (root) ─────────┘
```

**Deployment Documentation (5 files → 3):**
```
docs/04-deployment/deployment-guide.md ──┐
docs/04-deployment/deployment-options.md ├─→ Consolidated deployment structure
OPTION_1_DEPLOYMENT.md (root) ───────────┘
```

## Archive Categories

### `docs/archive/checkpoints/`
- All `checkpoint-*.md` files
- Old completion reports
- Historical test reports

### `docs/archive/legacy/`
- Superseded documentation management files
- Outdated project requirements
- Historical architectural decisions

### `docs/archive/reports/`
- Old deployment reports
- Historical test results
- Performance analysis reports

### `docs/archive/project-plans/`
- Outdated project plans
- Superseded planning documents
- Historical roadmaps

## Code References to Update

### Critical Scripts:
- `reorganize_docs.py` - Contains hardcoded file lists (MUST UPDATE)
- `tests/documentation/*.py` - Tests expect specific structure

### Deployment Scripts:
- `setup_auriel_ai_macos.sh` - Creates README files
- `deploy_phase3_complete.sh` - Creates reports
- Various scripts that reference documentation paths

### Configuration Files:
- `config/update-manager.yml` - References README.md
- Desktop app batch files - Reference instruction files

## Quality Issues Addressed

### Security:
- ✅ Identified exposed credentials in multiple files
- ✅ Security scan completed for all documentation
- 🔄 Sanitization required before archival

### Technical Accuracy:
- ✅ Database schema mismatches identified
- ✅ API documentation inconsistencies found
- ✅ Infrastructure documentation gaps noted

### Broken Links:
- `../05-operations/video-processing.md` - Missing file
- `../07-reference/faq.md` - Missing file
- Multiple relative path issues to be fixed

## Post-Migration Validation

### Tests to Run:
- All documentation tests in `tests/documentation/`
- Link validation across all remaining docs
- Code reference validation
- Deployment script validation

### Success Criteria:
- ✅ Root directory has ≤6 files
- ✅ No exposed credentials anywhere
- ✅ All internal links functional
- ✅ All code references updated
- ✅ Tests passing with new structure

## Rollback Plan
If issues arise, this mapping allows restoration of original structure.
All files moved to archive can be restored to original locations using this map.

---
*Generated during Auriel AI Documentation Reorganization - 2025-01-27*
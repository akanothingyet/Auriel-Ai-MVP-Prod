# Documentation Archive

This directory contains historical documentation files that have been superseded by the new organized documentation structure.

## Archive Date
**Created:** 2025-01-08  
**Reason:** Phase 7 documentation restructuring and consolidation

## Archived Content

### Historical Platform Documentation (`auriel-ai-platform/`)
**Location:** `archive/auriel-ai-platform/` (32+ files)  
**Date Range:** 2024-07-28 to 2025-01-08  
**Content:** Legacy platform documentation, deployment guides, and technical reports

#### Key Archived Files:
- `AURIEL_DEPLOYMENT_MASTER_PLAN.md` - Original deployment strategy
- `PRODUCTION_READINESS_ASSESSMENT_FINAL.md` - Legacy readiness assessment
- `CLAUDE_CODE_HANDOVER.md` - Development handover documentation  
- `OPERATIONAL_RUNBOOK.md` - Legacy operations guide
- `PHASE_6_MONITORING_DOCUMENTATION.md` - Monitoring setup guide
- `AI_SYSTEMS_DEPLOYMENT_COMPLETE.md` - AI systems deployment record

### Legacy Project Plans (`project-plans/`)
**Location:** `archive/project-plans/` (25+ files)  
**Date Range:** 2024-06-15 to 2025-01-05  
**Content:** Feature development plans, roadmaps, and implementation guides

#### Key Archived Files:
- `projectplan-main-roadmap.md` - Original project roadmap
- `projectplan-video-processing-workflow.md` - Video processing design
- `projectplan-security.md` - Security implementation plan
- `projectplan-learn.md` - Learning system design
- `projectplan-integration.md` - System integration plan

### Legacy Documentation (`docs/` - outdated files)
**Location:** `archive/legacy-docs/` (20+ files)  
**Date Range:** 2024-08-01 to 2025-01-07  
**Content:** Superseded guides, reports, and technical documentation

#### Key Archived Files:
- `PHASE1_DEPLOYMENT.md` - Phase 1 deployment guide
- `INTEGRATION_PROGRESS_REPORT.md` - Legacy integration status
- `CONSOLIDATION_SUMMARY.md` - Previous consolidation attempt
- `DOCUMENTATION_MAINTENANCE_GUIDE.md` - Outdated maintenance guide

## Migration Guide

### Where to Find Updated Information

| Archived File | New Location |
|---|---|
| `auriel-ai-platform/README.md` | `docs/01-getting-started/README.md` |
| `auriel-ai-platform/QUICK_START_CLAUDE_CODE.md` | `docs/01-getting-started/quick-start.md` |
| `auriel-ai-platform/OPERATIONAL_RUNBOOK.md` | `docs/05-operations/README.md` |
| `project-plans/projectplan-main-roadmap.md` | `docs/04-architecture/system-design.md` |
| `docs/DEVELOPMENT_GUIDE.md` | `docs/02-guides/development.md` |
| `docs/API_REFERENCE.md` | `docs/03-api/reference.md` |
| `docs/TROUBLESHOOTING.md` | `docs/02-guides/troubleshooting.md` |

### Content Updates

Most archived content has been:
1. **Updated** - Information revised for current system state
2. **Consolidated** - Multiple files merged into comprehensive guides
3. **Reorganized** - Content moved to appropriate new categories
4. **Simplified** - Complex multi-file workflows streamlined

## New Documentation Structure

### Current Structure (Post-Archive)
```
docs/
├── 01-getting-started/     # User onboarding
├── 02-guides/             # Usage and deployment guides  
├── 03-api/                # API documentation
├── 04-architecture/       # System architecture
├── 05-operations/         # Production operations
└── archive/               # This archive
```

### Key Improvements
- **Logical Organization** - Content grouped by user journey
- **Single Source of Truth** - Eliminated duplicate information
- **Progressive Disclosure** - Basic → Advanced information flow
- **Cross-Referenced** - Links between related sections
- **Maintained** - Clear ownership and update schedule

## Archive Access

### When to Use Archived Documentation
- **Historical Reference** - Understanding past decisions
- **Migration Context** - Why changes were made
- **Feature History** - Evolution of specific features
- **Debugging Legacy Issues** - Understanding old implementations

### Archive Search
To find specific archived content:
```bash
# Search all archived files
grep -r "search term" docs/archive/

# Search specific archive section
grep -r "search term" docs/archive/auriel-ai-platform/

# List all archived files
find docs/archive/ -name "*.md" | sort
```

## Maintenance

### Archive Policy
- **Retention Period**: 2 years from archive date
- **Review Schedule**: Every 6 months
- **Cleanup Criteria**: No references in new docs, superseded information
- **Access Level**: Read-only, preserved for historical reference

### Archive Updates
This archive is **frozen** - no updates will be made to archived content. All new documentation should reference the current structure.

For questions about archived content or migration issues:
- **GitHub Issues**: Tag with `documentation` and `archive`
- **Team Contact**: Documentation maintainers
- **Migration Help**: See [Documentation Maintenance Guide](../05-operations/maintenance.md)

---

**Last Updated:** 2025-01-08  
**Archive Size:** ~80 files, 2.5MB  
**Status:** Complete and frozen
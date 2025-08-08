# Quick Reference - 3 Terminal Execution

## 🚀 START HERE

### Terminal 1 - Documentation Lead
```bash
# Copy and paste these commands in order:

# Phase 1 - Archive & Organize (PARALLEL)
/task documentation-expert "Archive all validation reports from root to docs/archive/reports/. Files: COMPREHENSIVE_TEST_VALIDATION_REPORT.md, SERVICE_INTEGRATION_VALIDATION_REPORT.md, PERFORMANCE_VALIDATION_REPORT.md, FINAL_SECURITY_ASSESSMENT_REPORT.md, INTEGRATION_CONFIGURATION_REPORT.md. Create index of archived reports."

/task documentation-expert "Archive legacy project plans to docs/archive/legacy/. Move any remaining checkpoint completion files. Update references throughout the codebase."

/task documentation-expert "Create PROJECT_STATUS.md merging validation reports. Include: 95% operational status, 52 AI systems, critical issues, next steps."

# Wait for Phase 1 completion across all terminals

# Phase 3 - Documentation Suite
/task documentation-expert "Complete API documentation in docs/07-reference/api/ using OpenAPI format. Document all endpoints."

/task documentation-expert "Create guide for 52 AI systems in docs/02-architecture/ai-systems/. Document each system."

# Phase 5 - Final Documentation
/task documentation-expert "Create training materials in docs/05-operations/training/."

/task documentation-expert "Final documentation review. Check links, formatting, examples. Generate coverage report."
```

### Terminal 2 - Technical Lead
```bash
# Copy and paste these commands in order:

# Phase 1 - Code Updates (PARALLEL)
/task code-reviewer "Update file paths: scripts/documentation/generate_docs.py:33, tests/documentation/test_manifest_validation.py:16, scripts/utilities/maintenance/reorganize_docs.py:12-31"

/task ui-ux-design-expert "Create QUICK_START.md with 5-minute setup guide. Include prerequisites, commands, verification."

# Wait for Phase 1 completion

# Phase 2 - Technical Debt (SEQUENTIAL)
/task video-processor "Fix video processing in src/core/video_processor.py. Implement real processing <5min."

/task integration-specialist "Fix all hardcoded localhost URLs. Use environment variables."

/task ai-ml-engineer "Activate all 52 AI systems. Verify health checks."

# Phase 3 - Diagrams
/task ui-ux-design-expert "Create architecture diagrams in docs/02-architecture/diagrams/"

# Phase 4 - Load Testing
/task test-qa-specialist "Load test AI systems. 100 users, 1000 jobs."

# Phase 5 - Optimization
/task performance-optimizer "Implement optimizations: caching, CDN, lazy loading."
```

### Terminal 3 - Infrastructure Lead
```bash
# Copy and paste these commands in order:

# Phase 1 - Validation
# Wait for Terminal 1 & 2 to complete Phase 1, then:
/task test-qa-specialist "Update documentation tests after moves. Ensure 100% pass rate."

# Phase 2 - Infrastructure (PARALLEL)
/task devops-engineer "Install FastAPI, faiss-cpu, sentence-transformers. Update requirements.txt."

/task devops-engineer "Complete all database migrations. Verify schema integrity."

# Phase 3 - Deployment Docs
/task devops-engineer "Create deployment runbook in docs/04-deployment/runbook.md"

# Phase 4 - Testing Suite (SEQUENTIAL)
/task test-qa-specialist "Run integration tests: video upload→processing→clips, collaboration, batch, review."

/task performance-optimizer "Benchmark: UI <100ms, video <5min, API <500ms, DB <100ms."

/task security-officer "Security audit: credentials, OWASP, access controls, encryption, logging."

# Phase 5 - Production Ready
/task devops-engineer "Validate production: containers, env vars, secrets, monitoring, backups."

/task security-officer "Final security: credentials rotated, headers, rate limiting, DDoS, compliance."
```

## 📊 Progress Tracking

Run in any terminal to see live progress:
```bash
/task test-qa-specialist "Show progress dashboard: tasks done/total, tests, performance, security, docs coverage"
```

## ⚠️ If Issues Arise

1. **STOP** all terminals
2. Run: `/task security-officer "Emergency state audit"`
3. Assess and rollback if needed
4. Resume with adjusted plan

## ✅ Success Criteria
- Root ≤8 files
- Zero broken refs
- 100% tests pass
- 52 AI systems up
- Video <5 min
- UI <100ms
- Security compliant
- Docs complete
- Production ready
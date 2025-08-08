# Auriel AI Deployment Workflow

## Core Principles
- **Simplicity First**: Every change should be minimal and focused
- **Phased Approach**: Complete each phase before moving to the next
- **User-Centric**: Prioritize seamless video processing & clip export experience
- **Parallel Efficiency**: Execute independent tasks simultaneously when possible

## Standard Deployment Process

### 1. Analysis & Planning
- Read relevant codebase files and understand current state
- Create deployment plan in AURIEL_DEPLOYMENT_MASTER_PLAN.md with:
  - Clear phases (Infrastructure → User Experience → AI Systems → Production)
  - Todo items marked as 🔄 Parallel or ⏩ Sequential
  - Success metrics for each phase
- Get user verification before proceeding

### 2. Phased Execution
Execute phases using specialized sub-agents:
- **devops-engineer**: Infrastructure, Docker, monitoring
- **directus-specialist**: Control plane, collections, visual editor
- **edge-functions-dev**: Supabase, real-time features, webhooks
- **ai-ml-engineer**: AI systems, model integration, intelligence
- **video-processor**: Upload/export workflows, clip selection
- **performance-optimizer**: Caching, optimization, scaling
- **security-officer**: Security validation, compliance
- **test-qa-specialist**: Testing, validation, quality assurance
- **ui-ux-design-expert**: Front-end development, UI components, design systems

### 3. Task Management
- Mark todos as: `⬜ Pending` → `🟨 In Progress` → `✅ Complete`
- Provide high-level summary after each completed task
- Keep all changes minimal and isolated
- Test immediately after each change

### 4. User Journey Validation
Ensure these workflows are seamless:
- **Upload**: Drag-drop → Progress → Processing → Ready notification
- **Clips**: AI suggestions → Preview → Adjust → Batch select
- **Export**: Platform presets → Customize → Queue → Download/Publish
- **Team**: Share → Real-time collaboration → Review → Approve

### 5. Success Metrics
System is ready when:
- ✅ All services healthy (Docker, PostgreSQL, Redis, Directus)
- ✅ 52 AI systems active and responding
- ✅ Video processing <5 min from upload to clips
- ✅ UI responses <100ms
- ✅ Real-time updates working
- ✅ Team can collaborate smoothly

### 6. Review & Documentation
Add review section to AURIEL_DEPLOYMENT_MASTER_PLAN.md with:
- Summary of completed phases
- Any deviations from plan
- Performance metrics achieved
- Remaining optimization opportunities
- Operational notes for team
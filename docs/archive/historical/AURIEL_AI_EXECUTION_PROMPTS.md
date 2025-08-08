# 🚀 Auriel AI Execution Prompts - Strategic Deployment Guide

Execute these prompts in Claude Code following the parallel/sequential markers for optimal deployment efficiency.

---

## PHASE 0: Prerequisites & Technical Debt Resolution (CRITICAL)

⏩ **Sequential Execution - Must complete before other phases**

### 0.1 System Health & Gap Analysis
```
Use the debugging-specialist agent to perform a comprehensive system analysis. Check all Docker services, identify mock vs real implementations, document all hardcoded URLs, and list missing core functionalities. Generate a technical debt report with priority fixes.
```

### 0.2 Core Video Processing Fix
```
Use the video-processor and integration-specialist agents together to implement real video processing. Replace the mock VideoProcessor in src/core/video_processor.py with FFmpeg-based processing. Ensure actual video file handling, metadata extraction, and clip generation work. Test with multiple video formats.
```

### 0.3 Service Communication Architecture
```
Use the integration-specialist agent to fix all service communication issues. Replace every instance of hardcoded URLs (especially host.docker.internal:8001) with environment-based configuration. Create a central service registry and update all services to use it.
```

---

## PHASE 1: Infrastructure Foundation

🔄 **Parallel Execution - All tasks can run simultaneously**

### 1.1 Core Infrastructure
```
Use the devops-engineer agent to establish infrastructure: verify Docker services (PostgreSQL, Redis, Directus, MCP), validate environment variables, ensure health checks pass, and create missing containers. Set up monitoring with Grafana dashboards.
```

### 1.2 Control Plane Setup
```
Use the directus-specialist agent to complete Directus configuration: apply all database migrations from sql/ directory, verify 30+ collections accessibility, set up visual editor with drag-drop, configure automated flows, and implement custom interfaces for video preview.
```

### 1.3 Caching Optimization
```
Use the performance-optimizer agent to optimize caching: verify Redis cluster operation, connect all cache layers, implement cache warming strategies, and set up real-time monitoring. Target >80% cache hit ratio.
```

---

## PHASE 2: Video Processing User Experience

⏩ **Sequential Execution - Each step builds on the previous**

### 2.1 Upload Experience Implementation
```
Use the ui-ux-design-expert and video-processor agents together to create the upload experience. Implement drag-drop with progress indicators, batch upload with queue visualization, real-time validation with friendly errors, processing time estimates, and resume capability for large files.
```

### 2.2 Video Dashboard Creation
```
Use the ui-ux-design-expert and directus-specialist agents to build the video dashboard. Create "My Videos" view with thumbnails, status filtering (processing/ready/exported), search by name/tags/date, visual pipeline status, and completion notifications.
```

### 2.3 Real-time Updates Integration
```
Use the edge-functions-dev and integration-specialist agents to enable real-time updates. Implement WebSocket connections for progress updates, create status broadcasts for each stage, add preview generation during processing, and enable team collaboration features.
```

---

## PHASE 3: Clip Selection & Export Experience

⏩ **Sequential Execution - Interface → Intelligence → Export**

### 3.1 Clip Selection Interface
```
Use the video-processor and ui-ux-design-expert agents to build clip selection. Create interactive timeline with AI-identified moments, hover previews, confidence scores, frame-precise editing, and side-by-side comparison views.
```

### 3.2 AI Clip Intelligence
```
Use the ai-ml-engineer and ui-ux-design-expert agents to enhance clip insights. Display AI analysis (patterns, emotions, trends), platform recommendations, "Why this clip?" explanations, similar content references, and customizable viral scoring.
```

### 3.3 Export Workflow Implementation
```
Use the directus-specialist, video-processor, and integration-specialist agents together to create the export system. Build one-click platform presets, batch export capability, custom settings options, priority queue management, direct publishing integration, and version tracking.
```

---

## PHASE 4: Supabase & Edge Functions Deployment

⏩ **Sequential Execution - Foundation → Endpoints → Integration**

### 4.1 Data Engine Setup
```
Use the edge-functions-dev agent to establish Supabase: deploy instance with proper configuration, apply all migrations, create storage buckets with policies, and deploy the video processing orchestrator function.
```

### 4.2 AI Endpoint Implementation
```
Use the edge-functions-dev and ai-ml-engineer agents together to implement AI endpoints. Deploy all Edge Functions (/recognize-patterns, /moderate-content, /predict-viral-score, /ml-inference, /batch-process) and implement webhook handlers with real AI connections.
```

### 4.3 AI System Bridge
```
Use the integration-specialist and ai-ml-engineer agents to connect AI systems. Create HTTP bridge for Python models, implement async job queue, set up model caching, and connect all 52 AI systems to Edge Functions with proper error handling.
```

---

## PHASE 5: AI Systems Activation & Integration

🔄 **Parallel Execution - Systems can be activated simultaneously**

### 5.1 Intelligence Systems Activation
```
Use the ai-ml-engineer agent to activate all AI systems. Start the AI Orchestration Engine, initialize priority systems (face emotion, scene detection, viral prediction, pattern recognition), verify GPU allocation, test with sample data, and implement failover mechanisms.
```

### 5.2 Workflow Validation
```
Use the video-processor and test-qa-specialist agents together to validate workflows. Test complete upload→processing→clips flow, verify thumbnail generation, validate scene detection, ensure export functionality, and test batch processing with multiple videos.
```

### 5.3 Quality Assurance
```
Use the test-qa-specialist and debugging-specialist agents to ensure quality. Run integration tests, validate user journeys, test various formats/sizes, verify real-time updates, and generate comprehensive test reports with performance metrics.
```

---

## PHASE 6: Security & Performance Validation

🔄 **Parallel Execution - Security and performance can be optimized together**

### 6.1 Security Implementation
```
Use the security-officer and code-reviewer agents together to ensure protection. Validate all security implementations, test input validation, verify GDPR/CCPA compliance, confirm audit trails, and run penetration tests. Fix any vulnerabilities found.
```

### 6.2 Performance Optimization
```
Use the performance-optimizer and database-architect agents to optimize the system. Implement auto-scaling policies, optimize critical queries, configure GPU pooling, ensure <100ms UI responses, and validate video processing throughput meets targets.
```

---

## PHASE 7: Production Readiness & Team Onboarding

⏩ **Sequential Execution - Deploy → Test → Enable Team**

### 7.1 Production Deployment
```
Use the devops-engineer and integration-specialist agents to finalize deployment. Create production configurations, set up monitoring/alerting, implement backup/recovery, configure SSL/security, and document all procedures in runbooks.
```

### 7.2 Final Validation
```
Use the test-qa-specialist, performance-optimizer, and security-officer agents together for final validation. Execute end-to-end tests, validate concurrent user support, confirm performance targets, test disaster recovery, and create deployment checklist.
```

### 7.3 Team Enablement
```
Use the directus-specialist and documentation-expert agents to enable the team. Create onboarding flow, set up demo projects, configure roles/permissions, build in-app help, and prepare quick-start guides. Ensure the team can use the system immediately.
```

---

## ✅ Success Validation Prompts

### User Journey Test
```
Use the test-qa-specialist agent to validate all user journeys work seamlessly: upload video → see progress → get AI clips → export to platforms → collaborate with team. Ensure <5min processing and <100ms UI responses.
```

### System Integration Test
```
Use the debugging-specialist and integration-specialist agents together to verify all systems integrate properly. Check that all 52 AI systems respond, Edge Functions connect correctly, real-time updates work, and monitoring shows healthy status.
```

### Production Readiness Check
```
Use the devops-engineer, security-officer, and performance-optimizer agents together to certify production readiness. Verify all security measures, performance targets met, documentation complete, team onboarded, and support procedures in place.
```

---

## 🚨 Critical Success Factors

1. **Phase 0 MUST be completed first** - Technical debt will block all other progress
2. **Test after each phase** - Don't proceed until current phase validates successfully  
3. **Use agent chaining** - Complex tasks benefit from multiple specialized agents
4. **Monitor resource usage** - GPU and memory constraints may require optimization
5. **Document everything** - Future maintenance depends on clear documentation

---

## 📊 Phase Completion Checklist

- [ ] Phase 0: Core functionality working (no mocks)
- [ ] Phase 1: All infrastructure healthy and monitored
- [ ] Phase 2: Seamless upload and processing experience
- [ ] Phase 3: Intuitive clip selection and export
- [ ] Phase 4: Edge Functions connected to real AI
- [ ] Phase 5: AI systems producing real results
- [ ] Phase 6: Security validated, performance optimized
- [ ] Phase 7: Production deployed, team onboarded

Execute prompts within each phase according to parallel/sequential markers. The system is ready when all success metrics are met and the team can effortlessly create viral content.
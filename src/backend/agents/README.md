# Autonomous Agents Directory

This directory contains the 9 autonomous agents that work together to build and maintain the Auriel AI Pro Agency Tool.

## Agent Structure

- **security/** - Security & Infrastructure Agent: Manages credentials, security scans, and infrastructure
- **architecture/** - Feature Planning & Architecture Agent: System design and optimization
- **research/** - Research & Integration Agent: API monitoring and technology scouting
- **video_processing/** - Video Processing Agent: Core video processing pipeline
- **ai_ml/** - AI/ML Optimization Agent: Model management and learning systems
- **testing/** - Testing & QA Agent: Automated testing and quality assurance
- **monitoring/** - Performance & Monitoring Agent: System health and performance tracking
- **documentation/** - Documentation & Training Agent: Auto-generates docs and training materials
- **ui_ux/** - UI/UX Design & Development Agent: Interface generation and optimization

## Inter-Agent Communication

Agents communicate through a shared event bus using the message queue system configured in the infrastructure layer.
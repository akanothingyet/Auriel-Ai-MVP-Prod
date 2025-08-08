# Development Documentation

This directory contains all development-related documentation for the Auriel AI platform.

## 📁 Contents

### Core Development Guides
- **[API Reference](./api-reference.md)** - Complete API documentation for all endpoints
- **[Integration Guide](./integration-guide.md)** - How to integrate components and services
- **[Design System](./design-system.md)** - UI/UX standards, components, and patterns

### Directus Configuration
- **[Directus Data Model](./directus-data-model.md)** - Database schema and collection configurations
- **[Directus Flows](./directus-flows.md)** - Workflow automation documentation
- **[Visual Editor](./visual-editor.md)** - Directus visual editor setup and usage

### Advanced Features
- **[Batch Processing](./batch-processing.md)** - Multi-video processing system
- **[MCP Setup](./mcp-setup.md)** - Model Context Protocol server configuration
- **[MCP Tools](./mcp-tools.md)** - Available MCP tools and development guide

## 🚀 Quick Start for Developers

### 1. Setting Up Development Environment
```bash
# Clone the repository
git clone https://github.com/auriel-ai/auriel-ai-mvp.git
cd auriel-ai-mvp

# Install dependencies
npm install

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Start development servers
docker-compose up -d
npm run dev
```

### 2. Key Development Areas

#### Frontend Development
- Next.js 15 with App Router
- Tailwind CSS for styling
- shadcn/ui component library
- See [Design System](./design-system.md) for UI guidelines

#### Backend Services
- Directus for content management
- Supabase for real-time features
- Custom AI orchestration service
- See [API Reference](./api-reference.md) for endpoints

#### AI Integration
- 52 AI intelligence systems
- Video processing pipeline
- Pattern recognition
- See [Integration Guide](./integration-guide.md)

### 3. Common Development Tasks

#### Adding a New Feature
1. Design the data model in Directus
2. Create API endpoints
3. Build frontend components
4. Add to navigation
5. Write tests
6. Update documentation

#### Modifying AI Systems
1. Review current AI configuration
2. Update orchestration logic
3. Test with sample videos
4. Monitor performance
5. Deploy changes

#### Database Changes
1. Use Directus Data Studio
2. Apply migrations
3. Update TypeScript types
4. Test data flows
5. Document changes

## 📚 Development Workflow

### Git Workflow
```bash
# Create feature branch
git checkout -b feature/your-feature-name

# Make changes and commit
git add .
git commit -m "feat: add new feature"

# Push and create PR
git push origin feature/your-feature-name
```

### Testing
```bash
# Run unit tests
npm test

# Run integration tests
npm run test:integration

# Run E2E tests
npm run test:e2e

# Check code quality
npm run lint
npm run type-check
```

### Deployment
```bash
# Build for production
npm run build

# Deploy to staging
npm run deploy:staging

# Deploy to production
npm run deploy:production
```

## 🛠️ Development Tools

### Required Tools
- Node.js 18+
- Docker & Docker Compose
- Git
- VS Code (recommended)

### Recommended VS Code Extensions
- ESLint
- Prettier
- Tailwind CSS IntelliSense
- Prisma
- Docker
- GitLens

### Debugging
- Chrome DevTools for frontend
- Directus Insights for data
- Docker logs for services
- Supabase dashboard for real-time

## 📖 Additional Resources

### Internal Documentation
- [Architecture Overview](../02-architecture/system-overview.md)
- [Deployment Guide](../04-deployment/README.md)
- [Operations Manual](../05-operations/README.md)

### External Resources
- [Next.js Documentation](https://nextjs.org/docs)
- [Directus Documentation](https://docs.directus.io)
- [Supabase Documentation](https://supabase.com/docs)
- [Tailwind CSS](https://tailwindcss.com/docs)

## 🤝 Contributing

### Code Style
- Follow ESLint configuration
- Use Prettier for formatting
- Write meaningful commit messages
- Add JSDoc comments

### Documentation
- Update docs with code changes
- Include examples
- Keep README files current
- Add diagrams where helpful

### Code Review
- All changes require review
- Include tests with features
- Check performance impact
- Verify security implications

## 🆘 Getting Help

### Development Support
- Check existing documentation
- Search GitHub issues
- Ask in development Slack channel
- Contact tech lead for complex issues

### Common Issues
- **Docker not starting**: Check Docker daemon and ports
- **Type errors**: Run `npm run type-check`
- **API failures**: Verify environment variables
- **Build errors**: Clear cache with `npm run clean`

---

For specific development topics, explore the documentation files in this directory. Each guide contains detailed information, examples, and best practices for its respective area.
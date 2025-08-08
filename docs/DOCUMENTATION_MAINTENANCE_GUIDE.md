# Documentation Maintenance Guide

## Overview

This guide covers the maintenance of Auriel AI's documentation structure following the comprehensive reorganization completed on 2025-01-27.

## Current Structure

### Root Directory (5 essential files)
```
auriel-ai-mvp-mvp/
├── README.md                           # Main project documentation
├── CLAUDE.md                          # Deployment workflow
├── LICENSE                            # Legal
├── projectplan.md                     # Main roadmap
├── OPERATIONAL_GUIDE.md               # Operations guide
└── AURIEL_AI_EXECUTION_PROMPTS.md     # Agent prompts
```

### Organized Documentation
```
docs/
├── README.md                          # Documentation index
├── 01-getting-started/                # Setup and onboarding
│   ├── unified-setup-guide.md         # Consolidated setup guide
│   └── ...
├── 02-architecture/                   # System architecture
│   ├── ai-systems-complete.md         # Consolidated AI systems
│   └── ...
├── 03-development/                    # Development guides
├── 04-deployment/                     # Deployment guides
├── 05-operations/                     # Operations guides
├── 06-security/                       # Security documentation
├── 07-reference/                      # Reference & API docs
├── archive/                           # Historical documentation
│   ├── checkpoints/                   # Old checkpoint files
│   ├── legacy/                        # Superseded documentation
│   ├── reports/                       # Historical reports
│   └── project-plans/                 # Outdated project plans
└── MIGRATION_MAP.md                   # Reorganization tracking
```

## Maintenance Responsibilities

### Documentation Team
- **Primary**: Update content accuracy and completeness
- **Secondary**: Monitor for duplicate content
- **Ongoing**: Link validation and cross-reference updates

### Development Team
- **Primary**: Update technical documentation when code changes
- **Secondary**: Review API documentation accuracy
- **Ongoing**: Update integration examples

### DevOps Team
- **Primary**: Maintain deployment and infrastructure docs
- **Secondary**: Update environment variable documentation
- **Ongoing**: Monitor deployment guide accuracy

## Quality Standards

### Content Standards
- **Accuracy**: All technical information must match implementation
- **Completeness**: No broken links or missing references
- **Consistency**: Follow naming conventions and formatting
- **Security**: No exposed credentials or sensitive information

### Structural Standards
- **Organization**: Logical grouping by function and audience
- **Navigation**: Clear cross-references and table of contents
- **Archival**: Historical documents preserved in archive
- **Versioning**: Track major changes and updates

## Regular Maintenance Tasks

### Weekly Tasks
- [ ] Check for broken internal links
- [ ] Validate that new features have documentation
- [ ] Review and archive outdated temporary files
- [ ] Update README files with new information

### Monthly Tasks
- [ ] Review API documentation accuracy
- [ ] Update deployment guides with infrastructure changes
- [ ] Consolidate any duplicate content that has emerged
- [ ] Validate all example code and configurations

### Quarterly Tasks
- [ ] Complete security review of documentation
- [ ] Audit archive for documents that can be permanently deleted
- [ ] Review and update documentation templates
- [ ] Performance review of documentation structure

## Adding New Documentation

### Process
1. **Determine Category**: Choose appropriate docs/ subdirectory
2. **Follow Template**: Use existing files as templates
3. **Update Index**: Add entry to relevant README.md files
4. **Cross-Reference**: Link from related documentation
5. **Review**: Ensure no duplicate content exists

### Naming Conventions
- Use kebab-case for all files: `my-new-guide.md`
- README.md files should be uppercase
- Be descriptive but concise in naming
- Group related files with common prefixes

### Content Guidelines
- Start with clear overview and purpose
- Include table of contents for long documents
- Use code examples and practical examples
- Link to related documentation
- Include troubleshooting sections where appropriate

## Archival Process

### When to Archive
- Documents superseded by newer versions
- Temporary project files no longer needed
- Historical reports and checkpoints
- Duplicate content after consolidation

### Archive Categories
- **docs/archive/legacy/**: Superseded documentation
- **docs/archive/checkpoints/**: Historical project milestones
- **docs/archive/reports/**: Old test and deployment reports
- **docs/archive/project-plans/**: Outdated planning documents

### Archive Procedure
1. Move file to appropriate archive subdirectory
2. Update MIGRATION_MAP.md with the move
3. Add redirect notice in original location if needed
4. Update any cross-references in active documentation

## Link Management

### Link Validation
- Use relative paths for internal links
- Test all links after major reorganizations
- Include anchors for long documents
- Maintain backward compatibility where possible

### Update Process
1. Identify affected documentation
2. Update all cross-references
3. Test link functionality
4. Update any redirect notices
5. Validate with automated tools if available

## Code Reference Updates

### Critical Files to Monitor
- `reorganize_docs.py` - Documentation organization script
- Test files in `tests/documentation/` - Structure validation
- Deployment scripts - Documentation creation
- Configuration files - Documentation references

### Update Process
1. Identify code that references documentation paths
2. Update hardcoded paths to new locations
3. Test that scripts still function correctly
4. Update environment variables if needed

## Security Considerations

### Sensitive Information
- **Never commit**: Passwords, API keys, tokens
- **Use placeholders**: `your-api-key-here` for examples
- **Regular audits**: Scan for accidentally committed secrets
- **Clean history**: Remove sensitive data from git history

### Review Process
1. Scan new documentation for sensitive data
2. Use placeholder values in examples
3. Ensure security documentation doesn't expose vulnerabilities
4. Review before making documentation public

## Tools and Automation

### Recommended Tools
- **Link checkers**: Validate internal and external links
- **Markdown linters**: Ensure consistent formatting
- **Git hooks**: Automatic validation on commits
- **CI/CD integration**: Automated documentation builds

### Automation Opportunities
- Link validation in CI/CD pipeline
- Automatic generation of API documentation
- Periodic security scans of documentation
- Automatic archival of old files

## Success Metrics

### Quality Indicators
- Zero broken internal links
- All new features documented within 1 week
- No exposed credentials in documentation
- 95%+ accuracy of technical information

### Structure Indicators
- Root directory maintains ≤6 essential files
- No duplicate content across documentation
- Clear navigation structure
- Archive grows but doesn't overflow

### Usage Indicators
- Reduced support requests for documented features
- Faster onboarding for new team members
- Improved deployment success rates
- Higher team satisfaction with documentation

## Troubleshooting

### Common Issues
- **Broken links**: Check MIGRATION_MAP.md for moved files
- **Missing documentation**: Create using templates and add to index
- **Duplicate content**: Consolidate and archive duplicates
- **Outdated information**: Update or archive as appropriate

### Emergency Procedures
- **Major errors**: Use git to revert problematic changes
- **Missing critical docs**: Restore from archive if needed
- **Security exposure**: Immediately remove and clean git history
- **Structure corruption**: Use MIGRATION_MAP.md to restore

## Contact and Support

### Documentation Issues
- Create GitHub issue for documentation bugs
- Follow security reporting for sensitive matters
- Use discussion forums for improvement suggestions

### Process Questions
- Refer to this maintenance guide first
- Contact documentation team leads
- Review MIGRATION_MAP.md for historical context

---

*This guide ensures the long-term success of Auriel AI's documentation structure. Regular adherence to these practices will maintain the quality and organization achieved through the master reorganization.*
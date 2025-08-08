# GitHub Actions Setup Guide for Auriel AI

## Problem Analysis

The `/install-github-app` command failed with: `Failed to access repository hudsonmolthan/auriel-ai-mvp-huddy`

**Root Cause**: GitHub CLI (`gh`) is not authenticated, preventing Claude Code from accessing your repository.

## Solution: Complete Setup Process

### Step 1: Authenticate GitHub CLI

First, authenticate with GitHub to enable repository access:

```bash
# Login to GitHub (will open browser for authentication)
gh auth login

# Select the following options:
# 1. GitHub.com
# 2. HTTPS
# 3. Y (authenticate with browser)
# 4. Login with a web browser
```

After authentication, verify:
```bash
gh auth status
# Should show: "Logged in to github.com as hudsonmolthan"
```

### Step 2: Manual GitHub Actions Setup

Since the automatic installer failed, follow these manual steps:

#### 2.1 Install the Claude GitHub App

1. Visit: https://github.com/apps/claude
2. Click "Install" or "Configure"
3. Select your personal account or organization
4. Choose "Only select repositories"
5. Select `auriel-ai-mvp-huddy`
6. Click "Install & Authorize"

#### 2.2 Add Anthropic API Key to Repository Secrets

1. Go to: https://github.com/hudsonmolthan/auriel-ai-mvp-huddy/settings/secrets/actions
2. Click "New repository secret"
3. Add the following secret:
   - **Name**: `ANTHROPIC_API_KEY`
   - **Value**: Your Anthropic API key from https://console.anthropic.com
4. Click "Add secret"

#### 2.3 Create the GitHub Actions Workflow

Create the workflow directory and file:

```bash
# Create workflow directory
mkdir -p .github/workflows

# Create the Claude workflow file
touch .github/workflows/claude.yml
```

Add this content to `.github/workflows/claude.yml`:

```yaml
name: Claude PR Assistant

permissions:
  contents: write
  pull-requests: write
  issues: write

on:
  issue_comment:
    types: [created]
  pull_request_review_comment:
    types: [created]
  issues:
    types: [opened, assigned]

jobs:
  claude-pr:
    # Only run if @claude is mentioned
    if: |
      (github.event_name == 'issue_comment' && contains(github.event.comment.body, '@claude')) ||
      (github.event_name == 'pull_request_review_comment' && contains(github.event.comment.body, '@claude')) ||
      (github.event_name == 'issues' && contains(github.event.issue.body, '@claude'))
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Claude Code Action
        uses: anthropics/claude-code-action@v1
        with:
          trigger_phrase: "@claude"
          timeout_minutes: "60"
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          github_token: ${{ secrets.GITHUB_TOKEN }}
          max_turns: "10"
```

### Step 3: Add CLAUDE.md Configuration

Create a `CLAUDE.md` file in your repository root to guide Claude's behavior:

```markdown
# Claude Code Guidelines for Auriel AI

## Project Context
Auriel AI is a comprehensive video intelligence platform with 52 AI systems (4 currently operational).

## Code Standards
- Follow existing patterns in the codebase
- Maintain TypeScript/Python type safety
- Include error handling for all AI system interactions
- Use async/await patterns consistently
- Follow the monorepo structure (apps/, packages/, infrastructure/)

## When Reviewing Code
- Check for GPU optimization opportunities
- Ensure proper resource management
- Validate AI system integration patterns
- Look for security vulnerabilities
- Suggest performance improvements

## When Writing Code
- Implement comprehensive error handling
- Add proper logging for debugging
- Include unit tests when possible
- Document complex AI system interactions
- Follow the existing file organization

## AI Systems Priority
1. Focus on the 4 working systems first (Whisper, Subtitle, Clips, Video)
2. Maintain backward compatibility
3. Ensure cross-platform support (Windows/macOS)
```

### Step 4: Alternative - Retry Automatic Installation

After authenticating with GitHub CLI, you can retry the automatic installation:

```bash
# In Claude Code terminal
/install-github-app
```

This should now work since GitHub CLI is authenticated.

### Step 5: Test the Setup

1. Create a test issue in your repository:
   ```bash
   gh issue create --title "Test Claude Integration" --body "@claude can you see this?"
   ```

2. Or create a pull request:
   ```bash
   # Create a test branch
   git checkout -b test-claude-integration
   
   # Make a small change
   echo "# Test" >> test.md
   git add test.md
   git commit -m "Test Claude integration"
   git push origin test-claude-integration
   
   # Create PR
   gh pr create --title "Test PR" --body "@claude please review this PR"
   ```

3. Claude should respond within a minute if everything is configured correctly.

## Troubleshooting Common Issues

### Issue 1: Claude Not Responding

**Check:**
- GitHub App is installed on the repository
- API key is correctly set in secrets
- Workflow file is in `.github/workflows/`
- @claude is mentioned (not /claude)

### Issue 2: Permission Errors

**Solution:**
Ensure the GitHub App has these permissions:
- Repository Contents: Read & Write
- Issues: Read & Write  
- Pull Requests: Read & Write

### Issue 3: API Key Issues

**Verify:**
```bash
# Check if secret exists (won't show value)
gh secret list

# Update secret if needed
gh secret set ANTHROPIC_API_KEY
```

### Issue 4: Workflow Not Triggering

**Debug:**
```bash
# Check workflow runs
gh run list

# View workflow details
gh workflow view claude.yml
```

## Advanced Configuration

### Custom Agent Behavior

Modify the workflow to create specialized agents:

```yaml
- name: Security Review Agent
  uses: anthropics/claude-code-action@v1
  with:
    trigger_phrase: "@security"
    anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
    github_token: ${{ secrets.GITHUB_TOKEN }}
    system_prompt: |
      You are a security expert. Review code for:
      - SQL injection vulnerabilities
      - XSS attacks
      - Authentication bypasses
      - Sensitive data exposure
```

### Using with Third-Party Providers

For AWS Bedrock or Google Vertex AI, see the advanced setup sections in the documentation.

## Next Steps

1. **Verify Setup**: Run the test commands above
2. **Customize CLAUDE.md**: Add project-specific guidelines
3. **Create Templates**: Add issue/PR templates that mention @claude
4. **Team Training**: Show team how to use @claude commands

## Useful Commands

```bash
# Check Claude's recent activity
gh run list --workflow=claude.yml

# View Claude's responses
gh issue view <issue-number>

# Monitor real-time
gh run watch

# Debug workflow issues
gh workflow view claude.yml --yaml
```

## Resources

- [Claude Code Action Repository](https://github.com/anthropics/claude-code-action)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Anthropic Console](https://console.anthropic.com)
- [Claude Code SDK Documentation](https://docs.anthropic.com/en/docs/claude-code/sdk)

## Support

If issues persist after following this guide:
1. Check [GitHub Actions Status](https://www.githubstatus.com/)
2. Review [Claude Code Issues](https://github.com/anthropics/claude-code-action/issues)
3. Contact Anthropic support with error logs
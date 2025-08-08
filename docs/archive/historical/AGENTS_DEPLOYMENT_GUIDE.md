# Claude Agents Deployment Guide

## For You (Tony) - Pushing Only Agents

### Quick Method
1. Run the batch file: `push-agents-only.bat`
2. Review the output carefully
3. If it shows ONLY `.claude/agents/` files, run:
   ```bash
   git commit -m "feat: add claude agent configurations only"
   git push origin feature/claude-agents-final
   ```

### Manual Method (if needed)
```bash
# 1. Ensure you're at the safe commit
git checkout 9344d2e5

# 2. Create new branch
git checkout -b feature/claude-agents-final

# 3. Add ONLY agents folder
git add .claude/agents/

# 4. Verify (should show ONLY .claude/agents files)
git status

# 5. Commit
git commit -m "feat: add claude agent configurations only"

# 6. Push
git push origin feature/claude-agents-final
```

## For Your Friend - Pulling Only Agents

### Method 1: Sparse Checkout (Recommended)
```bash
# Clone without files
git clone --no-checkout https://github.com/akanothingyet/auriel-ai-mvp.git
cd auriel-ai-mvp

# Enable sparse checkout
git sparse-checkout init --cone

# Specify only agents folder
git sparse-checkout set .claude/agents

# Checkout the branch
git checkout feature/claude-agents-final
```

### Method 2: Direct Checkout (Simpler)
```bash
# In their existing project directory
git fetch origin
git checkout origin/feature/claude-agents-final -- .claude/agents/
```

### Method 3: Download via GitHub UI
1. Go to: `https://github.com/akanothingyet/auriel-ai-mvp/tree/feature/claude-agents-final`
2. Navigate to `.claude/agents/`
3. Use GitHub's download feature or copy files

## What Your Friend Gets
- All agent configuration files (.md files)
- `registry.json` - Agent registry
- `executive-assistant/` folder
- `terminal-coordinator/` folder
- Supporting files like `AGENT_HIERARCHY.md`, `INTEGRATION_GUIDELINES.md`

## Important Notes
- This branch contains ONLY the `.claude/agents/` folder
- Your friend won't need to download the entire repository
- The agents can be integrated into their own project structure
- Make sure your friend has access to your private repository

## Verification
After your friend pulls the agents, they should see:
```
.claude/
└── agents/
    ├── AGENT_HIERARCHY.md
    ├── ai-ml-engineer.md
    ├── backend-specialist.md
    ├── ... (all other agent files)
    ├── executive-assistant/
    ├── terminal-coordinator/
    └── registry.json
```

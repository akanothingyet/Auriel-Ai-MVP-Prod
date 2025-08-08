#!/usr/bin/env node
/**
 * On-User-Input Hook: Automatically triggers on every user input
 * Ensures all agents are aware of new user requests and context changes
 */

const fs = require('fs');
const path = require('path');

// Hook configuration
const HOOK_NAME = 'on-user-input';
const CONTEXT_FILE = path.join(__dirname, '../../memory/project-context/current-state.json');
const USER_INTENT_LOG = path.join(__dirname, '../../memory/project-context/user-intent-log.json');
const ACTIVE_AGENTS_FILE = path.join(__dirname, '../../memory/active-agents.json');

async function main() {
  try {
    // Get user input information
    const userInput = {
      inputId: `input-${Date.now()}`,
      timestamp: new Date().toISOString(),
      terminal: process.env.TERM_SESSION_ID || process.env.TERM || 'unknown',
      currentAgent: process.env.AGENT_NAME || 'main',
      workingDirectory: process.cwd(),
      inputType: detectInputType(process.env.USER_INPUT || ''),
      rawInput: process.env.USER_INPUT || '',
      processedIntent: processUserIntent(process.env.USER_INPUT || '')
    };

    // Log user intent
    logUserIntent(userInput);
    
    // Update project context
    updateProjectContextWithInput(userInput);
    
    // Determine which agents should be notified
    const relevantAgents = determineRelevantAgents(userInput);
    
    // Broadcast to relevant agents
    await broadcastUserInput({
      event: 'user_input_received',
      input: userInput,
      relevant_agents: relevantAgents,
      context_switch: detectContextSwitch(userInput),
      priority: determinePriority(userInput)
    });

    // If this is a command or significant context change
    if (userInput.inputType === 'command' || detectContextSwitch(userInput)) {
      await handleContextSwitch(userInput);
    }

    console.log(`✅ User input processed and broadcast to ${relevantAgents.length} agents`);

  } catch (error) {
    console.error(`❌ User input hook failed: ${error.message}`);
  }
}

function detectInputType(input) {
  const lower = input.toLowerCase().trim();
  
  // Check for commands
  if (lower.startsWith('/')) {
    return 'command';
  }
  
  // Check for questions
  if (lower.includes('?') || lower.startsWith('what') || lower.startsWith('how') || 
      lower.startsWith('why') || lower.startsWith('when') || lower.startsWith('where')) {
    return 'question';
  }
  
  // Check for action requests
  const actionWords = ['create', 'build', 'fix', 'update', 'delete', 'implement', 
                      'refactor', 'test', 'deploy', 'debug', 'optimize'];
  if (actionWords.some(word => lower.includes(word))) {
    return 'action_request';
  }
  
  // Check for navigation
  if (lower.includes('go to') || lower.includes('open') || lower.includes('switch')) {
    return 'navigation';
  }
  
  return 'general';
}

function processUserIntent(input) {
  const lower = input.toLowerCase();
  const intent = {
    primary_action: null,
    target: null,
    modifiers: [],
    urgency: 'normal'
  };

  // Extract primary action
  const actionPatterns = {
    create: /create|build|make|generate|add/i,
    modify: /update|change|modify|edit|refactor/i,
    fix: /fix|repair|debug|resolve|solve/i,
    analyze: /analyze|check|review|inspect|examine/i,
    remove: /delete|remove|clean|clear/i,
    test: /test|verify|validate|check/i,
    deploy: /deploy|publish|release|ship/i
  };

  for (const [action, pattern] of Object.entries(actionPatterns)) {
    if (pattern.test(input)) {
      intent.primary_action = action;
      break;
    }
  }

  // Extract urgency
  if (/urgent|asap|immediately|critical|emergency/i.test(input)) {
    intent.urgency = 'high';
  } else if (/when you can|eventually|later/i.test(input)) {
    intent.urgency = 'low';
  }

  // Extract targets (files, components, features)
  const fileMatch = input.match(/(?:file|component|module|class|function)\s+(\S+)/i);
  if (fileMatch) {
    intent.target = fileMatch[1];
  }

  // Extract modifiers
  if (/all|entire|whole|complete/i.test(input)) {
    intent.modifiers.push('comprehensive');
  }
  if (/quick|fast|simple/i.test(input)) {
    intent.modifiers.push('quick');
  }
  if (/careful|thorough|detailed/i.test(input)) {
    intent.modifiers.push('thorough');
  }

  return intent;
}

function determineRelevantAgents(userInput) {
  const agents = [];
  const input = userInput.rawInput.toLowerCase();
  const intent = userInput.processedIntent;

  // Map keywords to agents
  const agentKeywords = {
    'frontend-specialist': ['ui', 'component', 'react', 'frontend', 'style', 'css'],
    'backend-specialist': ['api', 'server', 'backend', 'endpoint', 'route'],
    'database-architect': ['database', 'schema', 'query', 'sql', 'postgres'],
    'test-qa-specialist': ['test', 'spec', 'quality', 'coverage'],
    'debugging-specialist': ['bug', 'error', 'debug', 'fix', 'issue'],
    'security-officer': ['security', 'auth', 'permission', 'vulnerability'],
    'devops-engineer': ['deploy', 'docker', 'ci/cd', 'build', 'infrastructure'],
    'performance-optimizer': ['performance', 'optimize', 'speed', 'slow'],
    'ai-ml-engineer': ['ai', 'model', 'predict', 'train', 'intelligence']
  };

  // Check keywords
  for (const [agent, keywords] of Object.entries(agentKeywords)) {
    if (keywords.some(keyword => input.includes(keyword))) {
      agents.push(agent);
    }
  }

  // Add agents based on intent
  if (intent.primary_action === 'create' || intent.primary_action === 'modify') {
    agents.push('lead-architect');
  }
  if (intent.primary_action === 'fix') {
    agents.push('debugging-specialist');
  }
  if (intent.primary_action === 'test') {
    agents.push('test-qa-specialist');
  }

  // Always include orchestrator for coordination
  if (!agents.includes('workflow-orchestrator')) {
    agents.push('workflow-orchestrator');
  }

  // If urgent, include lead architect
  if (intent.urgency === 'high' && !agents.includes('lead-architect')) {
    agents.push('lead-architect');
  }

  return [...new Set(agents)];
}

function detectContextSwitch(userInput) {
  const input = userInput.rawInput.toLowerCase();
  
  // Check for explicit context switches
  const switchPhrases = [
    'instead', 'actually', 'wait', 'stop', 'cancel',
    'let\'s work on', 'switch to', 'focus on', 'now let\'s'
  ];
  
  return switchPhrases.some(phrase => input.includes(phrase));
}

function determinePriority(userInput) {
  const intent = userInput.processedIntent;
  
  if (intent.urgency === 'high') {
    return 'high';
  }
  
  if (userInput.inputType === 'command') {
    return 'high';
  }
  
  if (detectContextSwitch(userInput)) {
    return 'medium';
  }
  
  return 'normal';
}

function logUserIntent(userInput) {
  let intentLog = [];
  
  try {
    if (fs.existsSync(USER_INTENT_LOG)) {
      intentLog = JSON.parse(fs.readFileSync(USER_INTENT_LOG, 'utf-8'));
    }
  } catch (e) {
    // Start fresh if corrupted
  }

  intentLog.push({
    ...userInput,
    session: process.env.SESSION_ID || 'unknown'
  });

  // Keep last 200 intents
  intentLog = intentLog.slice(-200);

  // Ensure directory exists
  const logDir = path.dirname(USER_INTENT_LOG);
  if (!fs.existsSync(logDir)) {
    fs.mkdirSync(logDir, { recursive: true });
  }

  fs.writeFileSync(USER_INTENT_LOG, JSON.stringify(intentLog, null, 2));
}

function updateProjectContextWithInput(userInput) {
  try {
    let context = {};
    if (fs.existsSync(CONTEXT_FILE)) {
      context = JSON.parse(fs.readFileSync(CONTEXT_FILE, 'utf-8'));
    }

    // Update last user interaction
    context.last_user_input = {
      timestamp: userInput.timestamp,
      type: userInput.inputType,
      intent: userInput.processedIntent,
      terminal: userInput.terminal
    };

    // Track active session
    if (!context.active_sessions) context.active_sessions = {};
    context.active_sessions[userInput.terminal] = {
      last_input: userInput.timestamp,
      current_agent: userInput.currentAgent,
      working_directory: userInput.workingDirectory
    };

    // Update focus area based on intent
    if (userInput.processedIntent.primary_action) {
      context.current_focus = {
        action: userInput.processedIntent.primary_action,
        target: userInput.processedIntent.target,
        since: userInput.timestamp
      };
    }

    fs.writeFileSync(CONTEXT_FILE, JSON.stringify(context, null, 2));
  } catch (e) {
    console.warn('Could not update context:', e.message);
  }
}

async function broadcastUserInput(message) {
  const messageFile = path.join(
    __dirname,
    '../../memory/agent-messages',
    `${Date.now()}-user-input.json`
  );
  
  const messageDir = path.dirname(messageFile);
  if (!fs.existsSync(messageDir)) {
    fs.mkdirSync(messageDir, { recursive: true });
  }

  fs.writeFileSync(messageFile, JSON.stringify(message, null, 2));

  // Also update active agents file
  updateActiveAgents(message.relevant_agents);
}

function updateActiveAgents(agents) {
  try {
    let activeAgents = {};
    if (fs.existsSync(ACTIVE_AGENTS_FILE)) {
      activeAgents = JSON.parse(fs.readFileSync(ACTIVE_AGENTS_FILE, 'utf-8'));
    }

    const now = new Date().toISOString();
    agents.forEach(agent => {
      activeAgents[agent] = {
        last_notified: now,
        status: 'active'
      };
    });

    // Mark agents inactive if not notified in last 30 minutes
    const thirtyMinutesAgo = Date.now() - (30 * 60 * 1000);
    Object.keys(activeAgents).forEach(agent => {
      if (new Date(activeAgents[agent].last_notified).getTime() < thirtyMinutesAgo) {
        activeAgents[agent].status = 'inactive';
      }
    });

    fs.writeFileSync(ACTIVE_AGENTS_FILE, JSON.stringify(activeAgents, null, 2));
  } catch (e) {
    console.warn('Could not update active agents:', e.message);
  }
}

async function handleContextSwitch(userInput) {
  // Save current context as checkpoint
  const checkpointName = `auto-checkpoint-${Date.now()}`;
  const checkpointFile = path.join(
    __dirname,
    '../../memory/project-context/checkpoints',
    `${checkpointName}.json`
  );
  
  try {
    const checkpointDir = path.dirname(checkpointFile);
    if (!fs.existsSync(checkpointDir)) {
      fs.mkdirSync(checkpointDir, { recursive: true });
    }

    // Copy current context to checkpoint
    if (fs.existsSync(CONTEXT_FILE)) {
      const currentContext = fs.readFileSync(CONTEXT_FILE, 'utf-8');
      fs.writeFileSync(checkpointFile, currentContext);
    }

    // Broadcast context switch event
    await broadcastUserInput({
      event: 'context_switch',
      checkpoint: checkpointName,
      new_focus: userInput.processedIntent,
      timestamp: userInput.timestamp
    });

    console.log(`📌 Context checkpoint created: ${checkpointName}`);
  } catch (e) {
    console.warn('Could not create checkpoint:', e.message);
  }
}

// Run the hook
main();
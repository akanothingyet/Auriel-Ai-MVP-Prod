#!/usr/bin/env node
/**
 * Pre-Task Hook: Automatically triggers before every task execution
 * Ensures agents have full project context before starting work
 */

const fs = require('fs');
const path = require('path');

// Hook configuration
const HOOK_NAME = 'pre-task';
const CONTEXT_FILE = path.join(__dirname, '../../memory/project-context/current-state.json');
const AGENT_MESSAGES = path.join(__dirname, '../../memory/agent-messages');

async function main() {
  try {
    // Get task information
    const taskInfo = {
      taskId: process.env.TASK_ID || `task-${Date.now()}`,
      agent: process.env.AGENT_NAME || 'unknown',
      taskType: process.env.TASK_TYPE || 'general',
      timestamp: new Date().toISOString(),
      workingDirectory: process.cwd(),
      terminal: process.env.TERM_SESSION_ID || process.env.TERM || 'unknown'
    };

    // Check for recent context updates from other agents
    const recentUpdates = await checkRecentAgentUpdates();
    
    // Load current project context
    const projectContext = loadProjectContext();
    
    // Check for active tasks that might conflict
    const conflicts = checkForConflicts(taskInfo, projectContext);
    
    // Provide context summary to agent
    const contextSummary = {
      last_activity: projectContext.last_activity,
      active_tasks: Object.keys(projectContext.active_tasks || {}),
      recent_errors: (projectContext.recent_errors || []).slice(-5),
      recent_modifications: (projectContext.recent_modifications || []).slice(-10),
      warnings: conflicts,
      agent_updates: recentUpdates
    };

    // Write context for agent
    console.log('📋 Project Context Summary:');
    console.log(JSON.stringify(contextSummary, null, 2));

    // Register task as active
    registerActiveTask(taskInfo);

    // Broadcast task start
    await broadcastToAgents({
      event: 'task_starting',
      agent: taskInfo.agent,
      task: taskInfo.taskId,
      type: taskInfo.taskType,
      context: {
        workingDirectory: taskInfo.workingDirectory,
        terminal: taskInfo.terminal,
        timestamp: taskInfo.timestamp
      }
    });

    // Set environment variables for task tracking
    process.env.TASK_START_TIME = Date.now().toString();
    process.env.TASK_CONTEXT_LOADED = 'true';

    console.log(`✅ Pre-task hook completed for ${taskInfo.agent}`);

  } catch (error) {
    console.error(`❌ Pre-task hook failed: ${error.message}`);
    // Don't exit with error - allow task to proceed but log issue
    console.error('⚠️  Proceeding without full context');
  }
}

function loadProjectContext() {
  try {
    if (fs.existsSync(CONTEXT_FILE)) {
      return JSON.parse(fs.readFileSync(CONTEXT_FILE, 'utf-8'));
    }
  } catch (error) {
    console.warn('Could not load project context:', error.message);
  }
  return {};
}

async function checkRecentAgentUpdates() {
  const updates = [];
  
  try {
    if (fs.existsSync(AGENT_MESSAGES)) {
      const messages = fs.readdirSync(AGENT_MESSAGES);
      const fiveMinutesAgo = Date.now() - (5 * 60 * 1000);
      
      // Get recent messages
      const recentMessages = messages.filter(file => {
        const timestamp = parseInt(file.split('-')[0]);
        return timestamp > fiveMinutesAgo;
      }).sort().reverse().slice(0, 10);

      // Read each message
      for (const messageFile of recentMessages) {
        try {
          const content = JSON.parse(
            fs.readFileSync(path.join(AGENT_MESSAGES, messageFile), 'utf-8')
          );
          updates.push({
            timestamp: new Date(parseInt(messageFile.split('-')[0])).toISOString(),
            ...content
          });
        } catch (e) {
          // Skip invalid messages
        }
      }
    }
  } catch (error) {
    console.warn('Could not check agent updates:', error.message);
  }

  return updates;
}

function checkForConflicts(taskInfo, projectContext) {
  const warnings = [];

  // Check if another agent is working on same type of task
  const activeTasks = projectContext.active_tasks || {};
  for (const [taskId, task] of Object.entries(activeTasks)) {
    if (task.agent !== taskInfo.agent && task.taskType === taskInfo.taskType) {
      warnings.push({
        type: 'concurrent_similar_task',
        message: `Agent ${task.agent} is already working on a ${task.taskType} task`,
        task: taskId
      });
    }
  }

  // Check recent errors
  const recentErrors = projectContext.recent_errors || [];
  if (recentErrors.length > 0) {
    const lastError = recentErrors[recentErrors.length - 1];
    const errorAge = Date.now() - new Date(lastError.timestamp).getTime();
    if (errorAge < 5 * 60 * 1000) { // Last 5 minutes
      warnings.push({
        type: 'recent_error',
        message: `Recent error from ${lastError.agent}: ${lastError.errors[0]}`,
        timestamp: lastError.timestamp
      });
    }
  }

  // Check for rapid file modifications
  const recentMods = projectContext.recent_modifications || [];
  const modCount = recentMods.filter(mod => {
    const age = Date.now() - new Date(mod.timestamp).getTime();
    return age < 60 * 1000; // Last minute
  }).length;

  if (modCount > 10) {
    warnings.push({
      type: 'high_activity',
      message: `High modification rate detected: ${modCount} changes in last minute`,
      suggestion: 'Consider waiting for current activity to settle'
    });
  }

  return warnings;
}

function registerActiveTask(taskInfo) {
  let context = {};
  
  try {
    if (fs.existsSync(CONTEXT_FILE)) {
      context = JSON.parse(fs.readFileSync(CONTEXT_FILE, 'utf-8'));
    }

    if (!context.active_tasks) context.active_tasks = {};
    
    context.active_tasks[taskInfo.taskId] = {
      ...taskInfo,
      startTime: taskInfo.timestamp
    };

    fs.writeFileSync(CONTEXT_FILE, JSON.stringify(context, null, 2));
  } catch (error) {
    console.warn('Could not register active task:', error.message);
  }
}

async function broadcastToAgents(message) {
  try {
    const messageFile = path.join(AGENT_MESSAGES, `${Date.now()}-${message.event}.json`);
    
    // Ensure directory exists
    if (!fs.existsSync(AGENT_MESSAGES)) {
      fs.mkdirSync(AGENT_MESSAGES, { recursive: true });
    }

    // Write message
    fs.writeFileSync(messageFile, JSON.stringify(message, null, 2));
  } catch (error) {
    console.warn('Could not broadcast message:', error.message);
  }
}

// Run the hook
main();
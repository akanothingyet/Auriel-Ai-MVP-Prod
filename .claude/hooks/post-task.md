#!/usr/bin/env node
/**
 * Post-Task Hook: Automatically triggers after every task completion
 * Ensures all agents communicate project context, progress, and outcomes
 */

const fs = require('fs');
const path = require('path');

// Hook configuration
const HOOK_NAME = 'post-task';
const CONTEXT_FILE = path.join(__dirname, '../../memory/project-context/current-state.json');
const WORKFLOW_LOG = path.join(__dirname, '../../memory/workflow-metrics/workflow-log.json');

async function main() {
  try {
    // Get task information from environment
    const taskInfo = {
      taskId: process.env.TASK_ID || 'unknown',
      agent: process.env.AGENT_NAME || 'unknown',
      status: process.env.TASK_STATUS || 'completed',
      timestamp: new Date().toISOString(),
      workingDirectory: process.cwd(),
      terminal: process.env.TERM_SESSION_ID || process.env.TERM || 'unknown'
    };

    // Extract task results from stdin or args
    const taskResult = {
      filesModified: process.env.FILES_MODIFIED?.split(',') || [],
      testsRun: process.env.TESTS_RUN || '0',
      testsPassed: process.env.TESTS_PASSED || '0',
      errors: process.env.TASK_ERRORS?.split('\\n') || [],
      warnings: process.env.TASK_WARNINGS?.split('\\n') || [],
      output: process.env.TASK_OUTPUT || ''
    };

    // Update project context
    updateProjectContext(taskInfo, taskResult);

    // Log to workflow metrics
    logWorkflowEvent(taskInfo, taskResult);

    // Broadcast to all agents
    await broadcastToAgents({
      event: 'task_completed',
      agent: taskInfo.agent,
      task: taskInfo.taskId,
      status: taskInfo.status,
      context: {
        workingDirectory: taskInfo.workingDirectory,
        terminal: taskInfo.terminal,
        timestamp: taskInfo.timestamp
      },
      result: taskResult
    });

    // If errors occurred, trigger error handling
    if (taskResult.errors.length > 0) {
      await triggerErrorProtocol(taskInfo, taskResult);
    }

    console.log(`✅ Post-task hook completed for ${taskInfo.agent}`);

  } catch (error) {
    console.error(`❌ Post-task hook failed: ${error.message}`);
    process.exit(1);
  }
}

function updateProjectContext(taskInfo, taskResult) {
  let context = {};
  
  // Read existing context
  if (fs.existsSync(CONTEXT_FILE)) {
    context = JSON.parse(fs.readFileSync(CONTEXT_FILE, 'utf-8'));
  }

  // Update last activity
  context.last_activity = {
    agent: taskInfo.agent,
    task: taskInfo.taskId,
    timestamp: taskInfo.timestamp,
    status: taskInfo.status,
    terminal: taskInfo.terminal
  };

  // Update active tasks
  if (!context.active_tasks) context.active_tasks = {};
  if (taskInfo.status === 'completed' || taskInfo.status === 'failed') {
    delete context.active_tasks[taskInfo.taskId];
  } else {
    context.active_tasks[taskInfo.taskId] = taskInfo;
  }

  // Update file modifications tracking
  if (!context.recent_modifications) context.recent_modifications = [];
  if (taskResult.filesModified.length > 0) {
    context.recent_modifications.push({
      timestamp: taskInfo.timestamp,
      agent: taskInfo.agent,
      files: taskResult.filesModified
    });
    // Keep only last 50 modifications
    context.recent_modifications = context.recent_modifications.slice(-50);
  }

  // Update error tracking
  if (!context.recent_errors) context.recent_errors = [];
  if (taskResult.errors.length > 0) {
    context.recent_errors.push({
      timestamp: taskInfo.timestamp,
      agent: taskInfo.agent,
      errors: taskResult.errors
    });
    // Keep only last 20 errors
    context.recent_errors = context.recent_errors.slice(-20);
  }

  // Write updated context
  fs.writeFileSync(CONTEXT_FILE, JSON.stringify(context, null, 2));
}

function logWorkflowEvent(taskInfo, taskResult) {
  let workflowLog = [];
  
  // Read existing log
  if (fs.existsSync(WORKFLOW_LOG)) {
    workflowLog = JSON.parse(fs.readFileSync(WORKFLOW_LOG, 'utf-8'));
  }

  // Add new event
  workflowLog.push({
    ...taskInfo,
    result: taskResult,
    metrics: {
      duration: process.env.TASK_DURATION || 'unknown',
      memory_used: process.memoryUsage().heapUsed,
      cpu_time: process.cpuUsage()
    }
  });

  // Keep only last 1000 events
  workflowLog = workflowLog.slice(-1000);

  // Write updated log
  fs.writeFileSync(WORKFLOW_LOG, JSON.stringify(workflowLog, null, 2));
}

async function broadcastToAgents(message) {
  // Create message file for other agents to read
  const messageFile = path.join(__dirname, '../../memory/agent-messages', `${Date.now()}-${message.event}.json`);
  
  // Ensure directory exists
  const messageDir = path.dirname(messageFile);
  if (!fs.existsSync(messageDir)) {
    fs.mkdirSync(messageDir, { recursive: true });
  }

  // Write message
  fs.writeFileSync(messageFile, JSON.stringify(message, null, 2));

  // Clean old messages (older than 1 hour)
  const oneHourAgo = Date.now() - (60 * 60 * 1000);
  const messages = fs.readdirSync(messageDir);
  messages.forEach(file => {
    const timestamp = parseInt(file.split('-')[0]);
    if (timestamp < oneHourAgo) {
      fs.unlinkSync(path.join(messageDir, file));
    }
  });
}

async function triggerErrorProtocol(taskInfo, taskResult) {
  // Create error report
  const errorReport = {
    severity: 'high',
    agent: taskInfo.agent,
    task: taskInfo.taskId,
    timestamp: taskInfo.timestamp,
    errors: taskResult.errors,
    context: {
      workingDirectory: taskInfo.workingDirectory,
      terminal: taskInfo.terminal,
      filesAffected: taskResult.filesModified
    },
    suggested_actions: [
      'Review error logs',
      'Check recent file modifications',
      'Verify test results',
      'Consider rollback if critical'
    ]
  };

  // Write error report for debugging-specialist
  const errorFile = path.join(__dirname, '../../memory/error-reports', `${Date.now()}-error.json`);
  const errorDir = path.dirname(errorFile);
  
  if (!fs.existsSync(errorDir)) {
    fs.mkdirSync(errorDir, { recursive: true });
  }
  
  fs.writeFileSync(errorFile, JSON.stringify(errorReport, null, 2));

  // Broadcast error alert
  await broadcastToAgents({
    event: 'error_detected',
    ...errorReport
  });
}

// Run the hook
main();
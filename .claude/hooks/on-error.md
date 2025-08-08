#!/usr/bin/env node
/**
 * On-Error Hook: Automatically triggers when any task encounters an error
 * Coordinates error response across all agents and terminals
 */

const fs = require('fs');
const path = require('path');

// Hook configuration
const HOOK_NAME = 'on-error';
const CONTEXT_FILE = path.join(__dirname, '../../memory/project-context/current-state.json');
const ERROR_LOG = path.join(__dirname, '../../memory/error-reports/error-log.json');
const RECOVERY_STRATEGIES = path.join(__dirname, '../../memory/learned-patterns/error-recovery.json');

async function main() {
  try {
    // Get error information
    const errorInfo = {
      errorId: `error-${Date.now()}`,
      agent: process.env.AGENT_NAME || 'unknown',
      taskId: process.env.TASK_ID || 'unknown',
      timestamp: new Date().toISOString(),
      workingDirectory: process.cwd(),
      terminal: process.env.TERM_SESSION_ID || process.env.TERM || 'unknown',
      errorType: process.env.ERROR_TYPE || 'general',
      errorMessage: process.env.ERROR_MESSAGE || 'Unknown error',
      errorStack: process.env.ERROR_STACK || '',
      exitCode: process.env.EXIT_CODE || '1'
    };

    // Analyze error severity
    const severity = analyzeErrorSeverity(errorInfo);
    
    // Get recovery strategies
    const recoveryOptions = getRecoveryStrategies(errorInfo);
    
    // Log error details
    logError(errorInfo, severity, recoveryOptions);
    
    // Update project context with error
    updateProjectContextWithError(errorInfo, severity);
    
    // Broadcast error to all agents
    await broadcastErrorAlert({
      event: 'error_occurred',
      severity: severity,
      error: errorInfo,
      recovery_options: recoveryOptions,
      affected_areas: identifyAffectedAreas(errorInfo)
    });

    // If critical error, trigger emergency protocol
    if (severity === 'critical') {
      await triggerEmergencyProtocol(errorInfo);
    }

    // Suggest immediate actions
    console.log('\n🚨 Error detected and logged');
    console.log(`Severity: ${severity.toUpperCase()}`);
    console.log('\nSuggested immediate actions:');
    recoveryOptions.forEach((option, index) => {
      console.log(`${index + 1}. ${option.description}`);
    });

  } catch (error) {
    console.error(`❌ Error hook itself failed: ${error.message}`);
    // Last resort - write to emergency file
    fs.writeFileSync(
      path.join(__dirname, '../../memory/emergency-error.json'),
      JSON.stringify({ 
        hook_failure: true, 
        error: error.message,
        original_error: process.env.ERROR_MESSAGE,
        timestamp: new Date().toISOString()
      }, null, 2)
    );
  }
}

function analyzeErrorSeverity(errorInfo) {
  // Critical errors that need immediate attention
  const criticalPatterns = [
    /database.*connection/i,
    /authentication.*fail/i,
    /out.*of.*memory/i,
    /permission.*denied/i,
    /cannot.*find.*module/i,
    /ENOENT.*package\.json/i
  ];

  // High severity errors
  const highPatterns = [
    /test.*fail/i,
    /build.*fail/i,
    /type.*error/i,
    /undefined.*is.*not/i,
    /cannot.*read.*property/i
  ];

  const errorText = `${errorInfo.errorMessage} ${errorInfo.errorStack}`;

  if (criticalPatterns.some(pattern => pattern.test(errorText))) {
    return 'critical';
  } else if (highPatterns.some(pattern => pattern.test(errorText))) {
    return 'high';
  } else if (errorInfo.exitCode !== '0' && errorInfo.exitCode !== '1') {
    return 'medium';
  }
  
  return 'low';
}

function getRecoveryStrategies(errorInfo) {
  const strategies = [];
  const errorText = errorInfo.errorMessage.toLowerCase();

  // Load learned strategies
  let learnedStrategies = {};
  try {
    if (fs.existsSync(RECOVERY_STRATEGIES)) {
      learnedStrategies = JSON.parse(fs.readFileSync(RECOVERY_STRATEGIES, 'utf-8'));
    }
  } catch (e) {
    // Continue without learned strategies
  }

  // Module not found errors
  if (errorText.includes('cannot find module') || errorText.includes('module not found')) {
    strategies.push({
      type: 'dependency_fix',
      description: 'Run npm install or check package.json',
      command: 'npm install',
      agent: 'devops-engineer'
    });
  }

  // Permission errors
  if (errorText.includes('permission denied') || errorText.includes('eacces')) {
    strategies.push({
      type: 'permission_fix',
      description: 'Check file permissions and ownership',
      command: 'ls -la',
      agent: 'security-officer'
    });
  }

  // Test failures
  if (errorText.includes('test fail') || errorInfo.agent === 'test-qa-specialist') {
    strategies.push({
      type: 'test_fix',
      description: 'Review recent changes and run isolated tests',
      command: 'git diff HEAD~1',
      agent: 'debugging-specialist'
    });
  }

  // Database errors
  if (errorText.includes('database') || errorText.includes('postgres') || errorText.includes('supabase')) {
    strategies.push({
      type: 'database_fix',
      description: 'Check database connection and migrations',
      command: 'npm run db:status',
      agent: 'database-architect'
    });
  }

  // Build errors
  if (errorText.includes('build fail') || errorText.includes('compilation')) {
    strategies.push({
      type: 'build_fix',
      description: 'Clean build cache and retry',
      command: 'npm run clean && npm run build',
      agent: 'frontend-specialist'
    });
  }

  // Generic recovery
  strategies.push({
    type: 'generic_recovery',
    description: 'Review error logs and recent changes',
    command: 'git log --oneline -10',
    agent: 'debugging-specialist'
  });

  // Add learned strategies
  const similarErrors = Object.keys(learnedStrategies).filter(pattern => 
    errorText.includes(pattern)
  );
  
  similarErrors.forEach(pattern => {
    const learned = learnedStrategies[pattern];
    if (learned.success_rate > 0.7) {
      strategies.unshift({
        type: 'learned_strategy',
        description: `Previously successful: ${learned.description}`,
        command: learned.command,
        agent: learned.agent,
        success_rate: learned.success_rate
      });
    }
  });

  return strategies;
}

function identifyAffectedAreas(errorInfo) {
  const affected = [];
  
  // Check working directory
  if (errorInfo.workingDirectory.includes('frontend') || errorInfo.workingDirectory.includes('ui')) {
    affected.push('frontend');
  }
  if (errorInfo.workingDirectory.includes('backend') || errorInfo.workingDirectory.includes('api')) {
    affected.push('backend');
  }
  if (errorInfo.workingDirectory.includes('test')) {
    affected.push('testing');
  }
  
  // Check agent type
  const agentAreaMap = {
    'frontend-specialist': 'frontend',
    'backend-specialist': 'backend',
    'database-architect': 'database',
    'test-qa-specialist': 'testing',
    'devops-engineer': 'infrastructure'
  };
  
  if (agentAreaMap[errorInfo.agent]) {
    affected.push(agentAreaMap[errorInfo.agent]);
  }

  // Check error content
  const errorLower = errorInfo.errorMessage.toLowerCase();
  if (errorLower.includes('component') || errorLower.includes('react')) {
    affected.push('frontend');
  }
  if (errorLower.includes('api') || errorLower.includes('endpoint')) {
    affected.push('backend');
  }
  if (errorLower.includes('database') || errorLower.includes('sql')) {
    affected.push('database');
  }

  return [...new Set(affected)];
}

function logError(errorInfo, severity, recoveryOptions) {
  let errorLog = [];
  
  // Read existing log
  try {
    if (fs.existsSync(ERROR_LOG)) {
      errorLog = JSON.parse(fs.readFileSync(ERROR_LOG, 'utf-8'));
    }
  } catch (e) {
    // Start fresh if log is corrupted
  }

  // Add new error
  errorLog.push({
    ...errorInfo,
    severity,
    recovery_attempted: false,
    recovery_options: recoveryOptions.map(opt => ({
      type: opt.type,
      description: opt.description
    }))
  });

  // Keep last 500 errors
  errorLog = errorLog.slice(-500);

  // Ensure directory exists
  const errorDir = path.dirname(ERROR_LOG);
  if (!fs.existsSync(errorDir)) {
    fs.mkdirSync(errorDir, { recursive: true });
  }

  // Write log
  fs.writeFileSync(ERROR_LOG, JSON.stringify(errorLog, null, 2));
}

function updateProjectContextWithError(errorInfo, severity) {
  try {
    let context = {};
    if (fs.existsSync(CONTEXT_FILE)) {
      context = JSON.parse(fs.readFileSync(CONTEXT_FILE, 'utf-8'));
    }

    // Update error tracking
    if (!context.recent_errors) context.recent_errors = [];
    context.recent_errors.push({
      timestamp: errorInfo.timestamp,
      agent: errorInfo.agent,
      severity: severity,
      errors: [errorInfo.errorMessage]
    });
    context.recent_errors = context.recent_errors.slice(-20);

    // Mark task as failed
    if (context.active_tasks && context.active_tasks[errorInfo.taskId]) {
      context.active_tasks[errorInfo.taskId].status = 'failed';
      context.active_tasks[errorInfo.taskId].error = errorInfo.errorMessage;
    }

    // Update system health
    if (!context.system_health) context.system_health = {};
    context.system_health.last_error = errorInfo.timestamp;
    context.system_health.error_count_last_hour = context.recent_errors.filter(e => {
      const age = Date.now() - new Date(e.timestamp).getTime();
      return age < 60 * 60 * 1000;
    }).length;

    fs.writeFileSync(CONTEXT_FILE, JSON.stringify(context, null, 2));
  } catch (e) {
    console.warn('Could not update context with error:', e.message);
  }
}

async function broadcastErrorAlert(alert) {
  const messageFile = path.join(
    __dirname, 
    '../../memory/agent-messages', 
    `${Date.now()}-error-alert.json`
  );
  
  const messageDir = path.dirname(messageFile);
  if (!fs.existsSync(messageDir)) {
    fs.mkdirSync(messageDir, { recursive: true });
  }

  fs.writeFileSync(messageFile, JSON.stringify(alert, null, 2));
}

async function triggerEmergencyProtocol(errorInfo) {
  console.log('\n🚨🚨🚨 CRITICAL ERROR - EMERGENCY PROTOCOL ACTIVATED 🚨🚨🚨');
  
  // Create emergency report
  const emergencyReport = {
    timestamp: errorInfo.timestamp,
    error: errorInfo,
    immediate_actions: [
      'All agents should save current work',
      'Suspend non-critical operations',
      'Focus on error resolution',
      'Check system dependencies'
    ],
    rollback_available: checkRollbackAvailable()
  };

  // Write emergency file
  const emergencyFile = path.join(
    __dirname, 
    '../../memory/EMERGENCY-ACTIVE.json'
  );
  fs.writeFileSync(emergencyFile, JSON.stringify(emergencyReport, null, 2));

  // Broadcast emergency
  await broadcastErrorAlert({
    event: 'emergency_protocol',
    level: 'critical',
    ...emergencyReport
  });
}

function checkRollbackAvailable() {
  try {
    // Simple check for git status
    const { execSync } = require('child_process');
    const status = execSync('git status --porcelain', { encoding: 'utf-8' });
    return {
      available: true,
      uncommitted_changes: status.trim().length > 0,
      suggestion: status.trim().length > 0 
        ? 'Commit or stash changes before rollback'
        : 'Can rollback to previous commit'
    };
  } catch (e) {
    return {
      available: false,
      reason: 'Could not determine git status'
    };
  }
}

// Run the hook
main();
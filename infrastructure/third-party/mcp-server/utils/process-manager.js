import { exec } from 'child_process';
import { promisify } from 'util';

const execAsync = promisify(exec);

/**
 * Cross-platform process termination utility
 * Handles process termination without relying on pgrep
 */
export async function terminateProcess(proc) {
  if (!proc || !proc.pid) {
    return;
  }

  const pid = proc.pid;
  
  try {
    // First, try to gracefully terminate the process
    if (process.platform === 'win32') {
      // Windows: Use taskkill
      try {
        await execAsync(`taskkill /pid ${pid} /T /F`);
      } catch (error) {
        // Process might already be dead
        console.debug(`Process ${pid} may already be terminated`);
      }
    } else {
      // Unix-like systems (macOS, Linux): Use kill command
      try {
        // Send SIGTERM for graceful shutdown
        process.kill(pid, 'SIGTERM');
        
        // Give process time to clean up
        await new Promise(resolve => setTimeout(resolve, 1000));
        
        // Check if process is still alive
        try {
          process.kill(pid, 0); // This throws if process doesn't exist
          // Process still alive, force kill
          process.kill(pid, 'SIGKILL');
        } catch {
          // Process is already dead, which is what we want
        }
      } catch (error) {
        // Process might already be dead
        console.debug(`Process ${pid} may already be terminated`);
      }
    }
  } catch (error) {
    console.error(`Error terminating process ${pid}:`, error.message);
  }
}

/**
 * Terminate all child processes of a parent process
 * Uses platform-specific commands without relying on pgrep
 */
export async function terminateProcessTree(parentPid) {
  try {
    if (process.platform === 'win32') {
      // Windows: taskkill can handle process trees
      await execAsync(`taskkill /pid ${parentPid} /T /F`);
    } else if (process.platform === 'darwin') {
      // macOS: Use ps to find children instead of pgrep
      try {
        const { stdout } = await execAsync(`ps -o pid,ppid -ax | awk '$2 == ${parentPid} {print $1}'`);
        const childPids = stdout.trim().split('\n').filter(pid => pid);
        
        // Kill children first
        for (const childPid of childPids) {
          try {
            process.kill(parseInt(childPid), 'SIGTERM');
          } catch {
            // Ignore errors for already dead processes
          }
        }
        
        // Then kill parent
        process.kill(parentPid, 'SIGTERM');
      } catch (error) {
        // Fallback to just killing the parent
        process.kill(parentPid, 'SIGTERM');
      }
    } else {
      // Linux: Try pkill first, fallback to ps
      try {
        await execAsync(`pkill -P ${parentPid}`);
        process.kill(parentPid, 'SIGTERM');
      } catch {
        // Fallback to ps-based approach
        try {
          const { stdout } = await execAsync(`ps --ppid ${parentPid} -o pid --no-headers`);
          const childPids = stdout.trim().split('\n').filter(pid => pid);
          
          for (const childPid of childPids) {
            try {
              process.kill(parseInt(childPid.trim()), 'SIGTERM');
            } catch {
              // Ignore
            }
          }
          
          process.kill(parentPid, 'SIGTERM');
        } catch {
          // Last resort: just kill parent
          process.kill(parentPid, 'SIGTERM');
        }
      }
    }
  } catch (error) {
    console.error(`Error terminating process tree for PID ${parentPid}:`, error.message);
  }
}
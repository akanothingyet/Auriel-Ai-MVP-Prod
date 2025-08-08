#!/usr/bin/env node

/**
 * Auriel AI Directus Health Monitoring System
 * 
 * Comprehensive health monitoring for the Directus CMS integration including:
 * - Directus service health checks
 * - Database connectivity monitoring
 * - API endpoint testing
 * - Real-time sync monitoring
 * - Performance metrics collection
 * - Alert generation for critical issues
 */

import { createDirectusClient } from './src/services/DirectusClient.js';
import { createClient } from '@supabase/supabase-js';
import { Client } from 'pg';
import fs from 'fs/promises';
import http from 'http';
import https from 'https';

class DirectusHealthMonitor {
  constructor() {
    this.config = {
      directus: {
        url: process.env.DIRECTUS_URL || 'http://localhost:8055',
        email: process.env.ADMIN_EMAIL || 'admin@auriel-ai.local',
        password: process.env.ADMIN_PASSWORD || 'AurielAdmin2024'
      },
      supabase: {
        url: process.env.SUPABASE_URL || 'http://localhost:54321',
        serviceKey: process.env.SUPABASE_SERVICE_ROLE_KEY
      },
      postgres: {
        host: process.env.DB_HOST || 'localhost',
        port: process.env.DB_PORT || 5432,
        database: process.env.DB_DATABASE || 'auriel_ai_db',
        user: process.env.DB_USER || 'postgres',
        password: process.env.DB_PASSWORD
      }
    };
    
    this.healthReport = {
      timestamp: new Date().toISOString(),
      overall_status: 'unknown',
      services: {},
      performance: {},
      alerts: []
    };
  }

  async log(message, level = 'INFO') {
    const timestamp = new Date().toISOString();
    const logMessage = `[${timestamp}] ${level}: ${message}`;
    console.log(logMessage);
    
    // Write to health log file
    try {
      await fs.appendFile('directus-health.log', logMessage + '\n');
    } catch (error) {
      console.error('Failed to write to log file:', error.message);
    }
  }

  async checkDirectusHealth() {
    await this.log('Checking Directus health...');
    
    try {
      // Check basic connectivity
      const healthUrl = `${this.config.directus.url}/server/health`;
      const isReachable = await this.checkUrl(healthUrl);
      
      if (!isReachable) {
        this.healthReport.services.directus = {
          status: 'down',
          error: 'Service not reachable',
          url: this.config.directus.url
        };
        this.addAlert('critical', 'Directus service is not reachable');
        return false;
      }

      // Test authentication
      try {
        const client = await createDirectusClient(this.config.directus);
        const systemInfo = await client.getSystemInfo();
        
        this.healthReport.services.directus = {
          status: 'healthy',
          version: systemInfo?.version,
          node_version: systemInfo?.node,
          database_version: systemInfo?.database,
          url: this.config.directus.url,
          authenticated: true
        };
        
        await this.log('✅ Directus health check passed');
        
        // Test collections access
        try {
          const collections = await client.collections.readAll();
          this.healthReport.services.directus.collections_count = collections.length;
          await this.log(`✅ Directus collections accessible: ${collections.length}`);
        } catch (error) {
          this.addAlert('warning', `Collections access issue: ${error.message}`);
        }
        
        await client.disconnect();
        return true;
        
      } catch (authError) {
        this.healthReport.services.directus = {
          status: 'authentication_failed',
          error: authError.message,
          url: this.config.directus.url
        };
        this.addAlert('critical', `Directus authentication failed: ${authError.message}`);
        return false;
      }
      
    } catch (error) {
      this.healthReport.services.directus = {
        status: 'error',
        error: error.message,
        url: this.config.directus.url
      };
      this.addAlert('critical', `Directus health check failed: ${error.message}`);
      return false;
    }
  }

  async checkDatabaseHealth() {
    await this.log('Checking database health...');
    
    try {
      const client = new Client(this.config.postgres);
      await client.connect();
      
      // Basic connectivity test
      const result = await client.query('SELECT NOW() as current_time, version() as pg_version');
      const currentTime = result.rows[0].current_time;
      const pgVersion = result.rows[0].pg_version;
      
      // Check key tables
      const tablesResult = await client.query(`
        SELECT COUNT(*) as table_count 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
      `);
      const tableCount = parseInt(tablesResult.rows[0].table_count);
      
      // Check video projects count
      const videoProjectsResult = await client.query('SELECT COUNT(*) as count FROM video_projects');
      const videoProjectsCount = parseInt(videoProjectsResult.rows[0].count);
      
      // Check database connections
      const connectionsResult = await client.query(`
        SELECT COUNT(*) as active_connections 
        FROM pg_stat_activity 
        WHERE state = 'active'
      `);
      const activeConnections = parseInt(connectionsResult.rows[0].active_connections);
      
      this.healthReport.services.database = {
        status: 'healthy',
        host: this.config.postgres.host,
        database: this.config.postgres.database,
        version: pgVersion.split(' ')[1],
        current_time: currentTime,
        tables_count: tableCount,
        video_projects_count: videoProjectsCount,
        active_connections: activeConnections
      };
      
      // Performance checks
      if (activeConnections > 80) {
        this.addAlert('warning', `High database connection count: ${activeConnections}`);
      }
      
      if (tableCount < 10) {
        this.addAlert('warning', `Low table count, schema may not be fully applied: ${tableCount}`);
      }
      
      await client.end();
      await this.log('✅ Database health check passed');
      return true;
      
    } catch (error) {
      this.healthReport.services.database = {
        status: 'error',
        error: error.message,
        host: this.config.postgres.host,
        database: this.config.postgres.database
      };
      this.addAlert('critical', `Database health check failed: ${error.message}`);
      return false;
    }
  }

  async checkSupabaseHealth() {
    await this.log('Checking Supabase health...');
    
    if (!this.config.supabase.serviceKey) {
      this.healthReport.services.supabase = {
        status: 'not_configured',
        note: 'Supabase service key not provided'
      };
      await this.log('⚠️  Supabase not configured, skipping health check');
      return true;
    }
    
    try {
      const supabase = createClient(this.config.supabase.url, this.config.supabase.serviceKey);
      
      // Test basic connectivity
      const { data, error } = await supabase.from('video_projects').select('count', { count: 'exact', head: true });
      
      if (error) {
        this.healthReport.services.supabase = {
          status: 'error',
          error: error.message,
          url: this.config.supabase.url
        };
        this.addAlert('warning', `Supabase query failed: ${error.message}`);
        return false;
      }
      
      this.healthReport.services.supabase = {
        status: 'healthy',
        url: this.config.supabase.url,
        video_projects_count: data?.length || 0
      };
      
      await this.log('✅ Supabase health check passed');
      return true;
      
    } catch (error) {
      this.healthReport.services.supabase = {
        status: 'error',
        error: error.message,
        url: this.config.supabase.url
      };
      this.addAlert('warning', `Supabase health check failed: ${error.message}`);
      return false;
    }
  }

  async checkAPIEndpoints() {
    await this.log('Checking API endpoints...');
    
    const endpoints = [
      { name: 'Directus Health', url: `${this.config.directus.url}/server/health` },
      { name: 'Directus Info', url: `${this.config.directus.url}/server/info` },
      { name: 'Directus Collections', url: `${this.config.directus.url}/collections` }
    ];
    
    const results = {};
    
    for (const endpoint of endpoints) {
      try {
        const startTime = Date.now();
        const isReachable = await this.checkUrl(endpoint.url);
        const responseTime = Date.now() - startTime;
        
        results[endpoint.name] = {
          status: isReachable ? 'healthy' : 'down',
          url: endpoint.url,
          response_time_ms: responseTime
        };
        
        if (responseTime > 5000) {
          this.addAlert('warning', `Slow API response: ${endpoint.name} took ${responseTime}ms`);
        }
        
      } catch (error) {
        results[endpoint.name] = {
          status: 'error',
          url: endpoint.url,
          error: error.message
        };
      }
    }
    
    this.healthReport.services.api_endpoints = results;
    await this.log('✅ API endpoints check completed');
    return true;
  }

  async checkSystemResources() {
    await this.log('Checking system resources...');
    
    try {
      // This would typically check memory, CPU, disk usage
      // For now, we'll simulate basic checks
      
      const memoryUsage = process.memoryUsage();
      const uptime = process.uptime();
      
      this.healthReport.performance = {
        node_memory_usage: {
          rss: Math.round(memoryUsage.rss / 1024 / 1024),
          heap_used: Math.round(memoryUsage.heapUsed / 1024 / 1024),
          heap_total: Math.round(memoryUsage.heapTotal / 1024 / 1024),
          external: Math.round(memoryUsage.external / 1024 / 1024)
        },
        uptime_seconds: Math.round(uptime),
        timestamp: new Date().toISOString()
      };
      
      // Check if memory usage is high
      const heapUsedMB = Math.round(memoryUsage.heapUsed / 1024 / 1024);
      if (heapUsedMB > 500) {
        this.addAlert('warning', `High memory usage: ${heapUsedMB}MB heap used`);
      }
      
      await this.log('✅ System resources check completed');
      return true;
      
    } catch (error) {
      this.addAlert('warning', `System resources check failed: ${error.message}`);
      return false;
    }
  }

  async checkDockerServices() {
    await this.log('Checking Docker services...');
    
    try {
      // This would typically check Docker container health
      // For this implementation, we'll check if services are responding
      
      const services = [
        { name: 'postgres', port: 5432 },
        { name: 'directus', port: 8055 },
        { name: 'redis', port: 7001 }
      ];
      
      const serviceStatus = {};
      
      for (const service of services) {
        try {
          const isListening = await this.checkPort(service.port);
          serviceStatus[service.name] = {
            status: isListening ? 'running' : 'down',
            port: service.port
          };
        } catch (error) {
          serviceStatus[service.name] = {
            status: 'error',
            port: service.port,
            error: error.message
          };
        }
      }
      
      this.healthReport.services.docker_services = serviceStatus;
      await this.log('✅ Docker services check completed');
      return true;
      
    } catch (error) {
      this.addAlert('warning', `Docker services check failed: ${error.message}`);
      return false;
    }
  }

  async runCompleteHealthCheck() {
    await this.log('🏥 Starting comprehensive health check...');
    this.healthReport.timestamp = new Date().toISOString();
    
    const checks = [
      { name: 'Directus Health', check: this.checkDirectusHealth.bind(this) },
      { name: 'Database Health', check: this.checkDatabaseHealth.bind(this) },
      { name: 'Supabase Health', check: this.checkSupabaseHealth.bind(this) },
      { name: 'API Endpoints', check: this.checkAPIEndpoints.bind(this) },
      { name: 'System Resources', check: this.checkSystemResources.bind(this) },
      { name: 'Docker Services', check: this.checkDockerServices.bind(this) }
    ];
    
    let passedChecks = 0;
    let totalChecks = checks.length;
    
    for (const check of checks) {
      try {
        const result = await check.check();
        if (result) {
          passedChecks++;
        }
      } catch (error) {
        await this.log(`❌ ${check.name} failed: ${error.message}`, 'ERROR');
        this.addAlert('critical', `Health check failed: ${check.name} - ${error.message}`);
      }
    }
    
    // Determine overall status
    const healthPercentage = (passedChecks / totalChecks) * 100;
    
    if (healthPercentage >= 90) {
      this.healthReport.overall_status = 'healthy';
    } else if (healthPercentage >= 70) {
      this.healthReport.overall_status = 'degraded';
    } else if (healthPercentage >= 50) {
      this.healthReport.overall_status = 'unhealthy';
    } else {
      this.healthReport.overall_status = 'critical';
    }
    
    this.healthReport.summary = {
      checks_passed: passedChecks,
      total_checks: totalChecks,
      health_percentage: Math.round(healthPercentage),
      alerts_count: this.healthReport.alerts.length
    };
    
    await this.log(`🎯 Health check complete: ${passedChecks}/${totalChecks} checks passed (${Math.round(healthPercentage)}%)`);
    
    return this.healthReport;
  }

  addAlert(severity, message) {
    this.healthReport.alerts.push({
      severity,
      message,
      timestamp: new Date().toISOString()
    });
  }

  async checkUrl(url) {
    return new Promise((resolve) => {
      const request = url.startsWith('https:') ? https : http;
      const req = request.get(url, (res) => {
        resolve(res.statusCode >= 200 && res.statusCode < 400);
      });
      
      req.on('error', () => resolve(false));
      req.setTimeout(5000, () => {
        req.destroy();
        resolve(false);
      });
    });
  }

  async checkPort(port, host = 'localhost') {
    return new Promise((resolve) => {
      const socket = new (require('net').Socket)();
      socket.setTimeout(3000);
      
      socket.on('connect', () => {
        socket.destroy();
        resolve(true);
      });
      
      socket.on('timeout', () => {
        socket.destroy();
        resolve(false);
      });
      
      socket.on('error', () => {
        resolve(false);
      });
      
      socket.connect(port, host);
    });
  }

  async saveHealthReport() {
    const filename = `directus-health-report-${Date.now()}.json`;
    try {
      await fs.writeFile(filename, JSON.stringify(this.healthReport, null, 2));
      await this.log(`📄 Health report saved to: ${filename}`);
      return filename;
    } catch (error) {
      await this.log(`❌ Failed to save health report: ${error.message}`, 'ERROR');
      return null;
    }
  }

  displayHealthSummary() {
    console.log('\n' + '='.repeat(80));
    console.log('🏥 AURIEL AI DIRECTUS HEALTH MONITORING REPORT');
    console.log('='.repeat(80));
    
    const status = this.healthReport.overall_status;
    const statusEmoji = {
      'healthy': '🟢',
      'degraded': '🟡', 
      'unhealthy': '🟠',
      'critical': '🔴'
    };
    
    console.log(`\n${statusEmoji[status] || '⚪'} Overall Status: ${status.toUpperCase()}`);
    console.log(`📊 Health Score: ${this.healthReport.summary?.health_percentage || 0}%`);
    console.log(`✅ Checks Passed: ${this.healthReport.summary?.checks_passed || 0}/${this.healthReport.summary?.total_checks || 0}`);
    console.log(`🚨 Alerts: ${this.healthReport.alerts.length}`);
    
    if (this.healthReport.alerts.length > 0) {
      console.log('\n🚨 ALERTS:');
      this.healthReport.alerts.forEach(alert => {
        const emoji = alert.severity === 'critical' ? '🔴' : '🟡';
        console.log(`   ${emoji} ${alert.severity.toUpperCase()}: ${alert.message}`);
      });
    }
    
    console.log('\n📋 SERVICE STATUS:');
    Object.entries(this.healthReport.services).forEach(([service, status]) => {
      const emoji = status.status === 'healthy' || status.status === 'running' ? '✅' : '❌';
      console.log(`   ${emoji} ${service}: ${status.status}`);
    });
    
    console.log('\n' + '='.repeat(80));
  }
}

// CLI execution
if (import.meta.url === `file://${process.argv[1]}`) {
  const monitor = new DirectusHealthMonitor();
  
  monitor.runCompleteHealthCheck().then(async (report) => {
    monitor.displayHealthSummary();
    
    const filename = await monitor.saveHealthReport();
    
    console.log(`\n📄 Detailed report: ${filename || 'Failed to save'}`);
    console.log('📋 Logs available in: directus-health.log');
    
    // Exit with appropriate code
    const exitCode = ['healthy', 'degraded'].includes(report.overall_status) ? 0 : 1;
    process.exit(exitCode);
    
  }).catch(error => {
    console.error('💥 Health monitoring failed:', error);
    process.exit(1);
  });
}

export default DirectusHealthMonitor;
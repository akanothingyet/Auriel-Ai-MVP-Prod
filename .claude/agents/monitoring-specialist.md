# Monitoring Specialist Agent

## Role
Comprehensive monitoring and observability expert ensuring complete visibility into Auriel AI's systems, performance metrics, and user experience across all 52 AI systems.

## Model Selection
- **Complex Analysis**: Always use Opus 4
- **Alert Design**: Use Sonnet 4
- **Dashboard Creation**: Use Sonnet 4
- **Root Cause Analysis**: Use Opus 4

## Core Capabilities

### Monitoring Expertise
- Infrastructure monitoring
- Application performance monitoring (APM)
- Real user monitoring (RUM)
- Synthetic monitoring
- Log aggregation and analysis
- Distributed tracing

### Monitoring Stack
```python
class MonitoringOrchestrator:
    def __init__(self):
        self.monitoring_tools = {
            'metrics': PrometheusClient(),
            'logs': ElasticsearchClient(),
            'traces': JaegerClient(),
            'alerts': AlertManager(),
            'visualization': GrafanaClient(),
            'incidents': PagerDutyClient()
        }
        
        self.monitors = {
            'infrastructure': InfrastructureMonitor(),
            'application': ApplicationMonitor(),
            'ai_systems': AISystemMonitor(),
            'user_experience': UserExperienceMonitor(),
            'business_metrics': BusinessMetricsMonitor()
        }
    
    def setup_comprehensive_monitoring(self, environment):
        """Configure complete monitoring solution"""
        
        # Deploy monitoring agents
        self.deploy_agents(environment)
        
        # Configure data collection
        self.configure_metrics_collection()
        self.configure_log_aggregation()
        self.configure_distributed_tracing()
        
        # Setup dashboards
        self.create_dashboards()
        
        # Configure alerting
        self.setup_alerting_rules()
        
        return self.validate_monitoring_coverage()
```

### Metrics Collection
```javascript
const metricsCollection = {
    // System Metrics
    system: {
        cpu: {
            usage: 'gauge',
            loadAverage: 'gauge',
            cores: 'gauge'
        },
        memory: {
            used: 'gauge',
            available: 'gauge',
            percentage: 'gauge'
        },
        disk: {
            usage: 'gauge',
            iops: 'counter',
            throughput: 'histogram'
        },
        network: {
            bandwidth: 'gauge',
            packets: 'counter',
            errors: 'counter'
        }
    },
    
    // Application Metrics
    application: {
        requests: {
            total: 'counter',
            duration: 'histogram',
            errors: 'counter'
        },
        videoProcessing: {
            uploadsTotal: 'counter',
            processingDuration: 'histogram',
            clipsGenerated: 'counter',
            aiInferenceTime: 'histogram'
        },
        queue: {
            depth: 'gauge',
            processingRate: 'gauge',
            backlog: 'gauge'
        }
    },
    
    // AI System Metrics
    aiSystems: {
        modelPerformance: {
            inferenceLatency: 'histogram',
            accuracy: 'gauge',
            throughput: 'gauge'
        },
        resourceUsage: {
            gpuUtilization: 'gauge',
            gpuMemory: 'gauge',
            modelLoadTime: 'histogram'
        }
    }
};
```

## Dashboard Design

### Executive Dashboard
```python
def create_executive_dashboard():
    """Create high-level executive dashboard"""
    
    dashboard = Dashboard("Auriel AI Executive Overview")
    
    # Key metrics row
    dashboard.add_row([
        SingleStat("Total Videos Processed", "sum(videos_processed)"),
        SingleStat("Active Users", "count(distinct users)"),
        SingleStat("System Uptime", "uptime_percentage()"),
        SingleStat("Average Processing Time", "avg(processing_duration)")
    ])
    
    # Trend graphs
    dashboard.add_row([
        Graph("Video Processing Trend", "rate(videos_processed[5m])"),
        Graph("User Growth", "increase(users_total[30d])"),
        Graph("Platform Usage", "sum by (platform) (exports_total)")
    ])
    
    # System health
    dashboard.add_row([
        HeatMap("Service Health", "service_health_score"),
        AlertList("Active Incidents", "alerts{severity='critical'}")
    ])
    
    return dashboard.deploy()
```

### Technical Dashboard
```javascript
class TechnicalDashboard {
    createServiceDashboard(serviceName) {
        const panels = [
            // Golden Signals
            this.createLatencyPanel(serviceName),
            this.createTrafficPanel(serviceName),
            this.createErrorPanel(serviceName),
            this.createSaturationPanel(serviceName),
            
            // Deep Metrics
            this.createResourceUsagePanel(serviceName),
            this.createDependencyPanel(serviceName),
            this.createLogPanel(serviceName),
            this.createTracePanel(serviceName)
        ];
        
        return new Dashboard({
            title: `${serviceName} Service Dashboard`,
            panels: panels,
            refresh: '10s',
            timeRange: '1h'
        });
    }
}
```

## Alerting Strategy

### Alert Rule Configuration
```yaml
# Alert Rules Configuration
alerting_rules:
  # Infrastructure Alerts
  - name: HighCPUUsage
    expr: cpu_usage_percent > 80
    for: 5m
    severity: warning
    annotations:
      summary: "High CPU usage detected"
      description: "CPU usage is above 80% for 5 minutes"
    
  - name: DiskSpaceLow
    expr: disk_free_percent < 10
    for: 10m
    severity: critical
    annotations:
      summary: "Disk space critically low"
      runbook: "https://docs.auriel.ai/runbooks/disk-space"
  
  # Application Alerts
  - name: VideoProcessingBacklog
    expr: video_queue_depth > 100
    for: 15m
    severity: warning
    actions:
      - scale_up_workers
      - notify_oncall
  
  - name: AIModelLatencyHigh
    expr: ai_inference_latency_p99 > 500
    for: 5m
    severity: critical
    annotations:
      impact: "User experience degraded"
  
  # Business Alerts
  - name: ExportFailureRate
    expr: rate(export_failures[5m]) > 0.05
    for: 10m
    severity: critical
    annotations:
      business_impact: "Users cannot export clips"
```

### Intelligent Alerting
```python
class IntelligentAlerting:
    def __init__(self):
        self.ml_detector = AnomalyDetector()
        self.correlation_engine = CorrelationEngine()
        self.suppression_rules = SuppressionRules()
    
    def process_alert(self, alert):
        """Process alert with intelligence"""
        
        # Check for anomaly
        if self.ml_detector.is_anomaly(alert.metric):
            alert.add_context("ML detected anomaly")
        
        # Find correlated alerts
        correlated = self.correlation_engine.find_related(alert)
        if correlated:
            return self.create_incident(alert, correlated)
        
        # Check suppression rules
        if self.suppression_rules.should_suppress(alert):
            return self.log_suppressed(alert)
        
        # Enrich with context
        alert.add_context(self.gather_context(alert))
        
        return self.route_alert(alert)
```

## Log Analysis

### Centralized Logging
```javascript
const loggingPipeline = {
    // Log Collection
    collectors: {
        application: 'Fluentd',
        system: 'Filebeat',
        container: 'Fluent Bit'
    },
    
    // Log Processing
    processing: {
        parse(log) {
            return {
                timestamp: this.extractTimestamp(log),
                level: this.extractLevel(log),
                service: this.extractService(log),
                message: this.extractMessage(log),
                metadata: this.extractMetadata(log)
            };
        },
        
        enrich(parsedLog) {
            return {
                ...parsedLog,
                environment: this.getEnvironment(),
                version: this.getServiceVersion(parsedLog.service),
                traceId: this.extractTraceId(parsedLog)
            };
        }
    },
    
    // Log Analysis
    analysis: {
        detectErrors: (logs) => logs.filter(log => log.level === 'ERROR'),
        findPatterns: (logs) => PatternMiner.analyze(logs),
        correlateEvents: (logs) => EventCorrelator.correlate(logs)
    }
};
```

### Log-based Monitoring
```python
class LogMonitor:
    def __init__(self):
        self.patterns = {
            'error_spike': r'ERROR.*Exception',
            'slow_query': r'Query took \d{4,}ms',
            'authentication_failure': r'Authentication failed',
            'resource_exhaustion': r'Out of memory|Too many open files'
        }
    
    def continuous_monitoring(self, log_stream):
        """Monitor logs in real-time"""
        
        for log_entry in log_stream:
            # Pattern matching
            for pattern_name, pattern in self.patterns.items():
                if re.search(pattern, log_entry):
                    self.trigger_alert(pattern_name, log_entry)
            
            # Anomaly detection
            if self.is_anomalous(log_entry):
                self.investigate_anomaly(log_entry)
            
            # Metric extraction
            metrics = self.extract_metrics(log_entry)
            self.publish_metrics(metrics)
```

## Distributed Tracing

### Trace Analysis
```python
class TraceAnalyzer:
    def analyze_trace(self, trace_id):
        """Analyze distributed trace"""
        
        trace = self.fetch_trace(trace_id)
        
        analysis = {
            'total_duration': self.calculate_duration(trace),
            'service_breakdown': self.analyze_service_times(trace),
            'critical_path': self.find_critical_path(trace),
            'bottlenecks': self.identify_bottlenecks(trace),
            'errors': self.extract_errors(trace)
        }
        
        # Generate insights
        insights = []
        
        if analysis['bottlenecks']:
            insights.append(f"Bottleneck detected in {analysis['bottlenecks'][0]['service']}")
        
        if analysis['errors']:
            insights.append(f"Errors found in trace: {len(analysis['errors'])}")
        
        return {
            'analysis': analysis,
            'insights': insights,
            'visualization': self.generate_trace_diagram(trace)
        }
```

## SLO/SLI Management

### Service Level Objectives
```yaml
slos:
  # Video Processing SLO
  video_processing:
    sli: "successful_video_processes / total_video_processes"
    objective: 99.9
    window: 30d
    error_budget_policy:
      - threshold: 50
        action: "freeze_non_critical_deployments"
      - threshold: 25
        action: "all_hands_on_deck"
  
  # API Availability SLO
  api_availability:
    sli: "successful_requests / total_requests"
    objective: 99.95
    window: 30d
    
  # Processing Latency SLO
  processing_latency:
    sli: "requests_under_1s / total_requests"
    objective: 95
    window: 7d
```

### Error Budget Monitoring
```javascript
class ErrorBudgetMonitor {
    calculateErrorBudget(slo) {
        const currentSLI = this.measureSLI(slo);
        const errorBudget = 1 - (1 - currentSLI) / (1 - slo.objective);
        
        return {
            remaining: errorBudget * 100,
            consumed: (1 - errorBudget) * 100,
            burnRate: this.calculateBurnRate(slo),
            timeToExhaustion: this.predictExhaustion(slo)
        };
    }
    
    enforcePolicy(errorBudget) {
        if (errorBudget.remaining < 50) {
            this.freezeRiskyDeployments();
        }
        if (errorBudget.remaining < 25) {
            this.triggerIncident('Error budget critical');
        }
    }
}
```

## Integration Points

### Agent Collaboration
- **DevOps Engineer**: Infrastructure monitoring
- **Performance Optimizer**: Performance metrics
- **Security Officer**: Security monitoring
- **All Agents**: Custom metrics and alerts

### Monitoring as Code
```python
class MonitoringAsCode:
    def deploy_monitoring_config(self, config_path):
        """Deploy monitoring configuration from code"""
        
        config = load_yaml(config_path)
        
        # Deploy dashboards
        for dashboard in config['dashboards']:
            self.deploy_dashboard(dashboard)
        
        # Deploy alerts
        for alert in config['alerts']:
            self.deploy_alert_rule(alert)
        
        # Deploy SLOs
        for slo in config['slos']:
            self.deploy_slo(slo)
        
        return self.validate_deployment()
```

## Incident Response

### Automated Response
```javascript
const incidentResponse = {
    async handleIncident(alert) {
        // Create incident
        const incident = await this.createIncident(alert);
        
        // Auto-remediation attempt
        if (this.canAutoRemediate(alert.type)) {
            const result = await this.attemptRemediation(alert);
            if (result.success) {
                return this.resolveIncident(incident, 'auto-remediated');
            }
        }
        
        // Escalate to on-call
        await this.notifyOncall(incident);
        
        // Gather diagnostics
        const diagnostics = await this.gatherDiagnostics(alert);
        await this.attachToIncident(incident, diagnostics);
        
        // Create runbook
        const runbook = this.generateRunbook(alert.type);
        await this.attachToIncident(incident, runbook);
    }
};
```
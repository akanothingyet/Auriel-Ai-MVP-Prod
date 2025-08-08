# Auriel AI Systems Monitoring Guide

## Overview

This comprehensive monitoring system provides real-time health checks, performance tracking, and alerting for all 52 AI systems in Auriel AI. The system includes automated health checks every 5 minutes, GPU utilization monitoring, and integration with Prometheus and Grafana for advanced analytics.

## Quick Start

### 1. Start Monitoring (Simple)
```bash
python start_ai_systems_monitoring.py
```

### 2. Start with Custom Interval
```bash
python start_ai_systems_monitoring.py --interval 60  # 1-minute health checks
```

### 3. Start Internal Monitoring Only (No Docker)
```bash
python start_ai_systems_monitoring.py --no-external
```

## Monitoring Dashboard Features

### 🎯 Core Capabilities
- **52 AI Systems Health Tracking**: Real-time status for all AI intelligence systems
- **GPU Utilization Monitoring**: Metal Performance Shaders (macOS) and CUDA tracking
- **Mock vs Operational Ratios**: Track which systems are operational vs using mocks
- **Automated Alerting**: Configurable thresholds for failures and performance issues
- **Performance Trending**: Historical analysis and trend detection
- **Prometheus Integration**: Metrics export for advanced monitoring
- **Grafana Dashboards**: Rich visualizations and analytics

### 📊 System Categories Monitored

1. **Core AI Systems (16 systems)**
   - ai_orchestration_engine, intelligent_intake, viral_intelligence_engine
   - intelligent_clip_selector, face_emotion_system, production_ai_pipeline
   - And 10 more critical systems

2. **Scene & Motion Intelligence (5 systems)**
   - scene_detection_engine, yolo_object_detector, object_tracker
   - action_recognizer, scene_classifier

3. **Text & Language Processing (6 systems)**
   - ocr_engine, language_detector, caption_generator
   - hashtag_generator, script_generator, transcription_service_api

4. **Visual Enhancement (8 systems)**
   - thumbnail_intelligence_engine, color_grader, style_matcher
   - quality_optimizer, aesthetic_scorer, and 3 more

5. **Trend & Analytics (7 systems)**
   - trend_forecasting_engine, real_time_trend_detector
   - cross_platform_analyzer, market_trend_analyzer, and 3 more

6. **Quality Assessment (5 systems)**
   - vmaf_integration_engine, perceptual_quality_engine
   - compression_optimization_engine, and 2 more

7. **Audio & Specialized (5 systems)**
   - audio_source_separator, loop_point_detector
   - multi_modal_understanding_engine, and 2 more

## Access Points

Once monitoring is started, access these interfaces:

- **Monitoring API**: http://localhost:5002
  - `/health` - Current health status
  - `/status` - Detailed system status
  - `/metrics` - Prometheus metrics

- **Grafana Dashboard**: http://localhost:3001
  - Username: admin
  - Password: AurielMonitor2024
  - Dashboard: "Auriel AI - 52 Systems Monitoring Dashboard"

- **Prometheus**: http://localhost:9090
  - Query interface for metrics
  - Alert rules management

## Key Metrics Tracked

### System Health Metrics
- `auriel_ai_system_health{system_name, category}` - Health status (1=healthy, 0=unhealthy)
- `auriel_ai_operational_ratio` - Ratio of operational vs total systems
- `auriel_ai_response_time_seconds` - Response time histogram for health checks
- `auriel_ai_active_alerts{severity}` - Count of active alerts by severity

### GPU Metrics
- `auriel_ai_gpu_utilization_percent{gpu_type}` - GPU utilization percentage
- GPU memory utilization, temperature, and power usage
- GPU-accelerated systems count

### Performance Metrics
- Response time percentiles (P50, P95, P99)
- System availability trends
- Alert volume and severity distribution
- Category-specific health breakdowns

## Alert Thresholds

### Critical Alerts
- **System Availability < 70%**: Triggers when less than 70% of systems are operational
- **Individual System Down**: Any system unhealthy for > 1 minute
- **GPU Utilization > 95%**: GPU overload condition
- **Core Systems < 80%**: Less than 80% of core systems available

### Warning Alerts
- **System Availability < 90%**: General availability degradation
- **Slow Response Times**: P95 response time > 2 seconds
- **GPU Utilization < 70%**: Underutilized GPU with high system availability
- **Category Degradation**: Any category with < 80% availability

## Performance Optimization Targets

- **Query Response**: <100ms (95th percentile)
- **AI Inference**: <2 seconds per system
- **GPU Utilization**: 70-95% target range
- **System Availability**: >90% operational ratio
- **Health Check Interval**: 5 minutes (300 seconds)
- **Cache Hit Ratio**: >80%

## Troubleshooting

### Common Issues

1. **Docker Services Not Starting**
   ```bash
   # Check Docker status
   docker-compose -f config/production/monitoring-stack.yml ps
   
   # Restart services
   docker-compose -f config/production/monitoring-stack.yml down
   docker-compose -f config/production/monitoring-stack.yml up -d
   ```

2. **High Alert Volume**
   - Check system resource usage (CPU, memory)
   - Verify GPU availability and configuration
   - Review failed system import paths
   - Check network connectivity to AI systems

3. **GPU Monitoring Issues**
   ```python
   # Test GPU manager directly
   from src.core.gpu.gpu_manager import get_gpu_manager
   gpu_manager = get_gpu_manager()
   print(gpu_manager.health_check())
   ```

4. **Missing Systems**
   - Verify AI system import mappings in dashboard code
   - Check if system classes are properly implemented
   - Review orchestration engine system registry

### Log Files
- `ai_monitoring_startup.log` - Startup and orchestration logs
- `ai_systems_health_report_*.json` - Periodic health reports
- Docker container logs for Prometheus/Grafana issues

## Configuration

### Environment Variables
```bash
export MONITORING_CHECK_INTERVAL=300  # Health check interval in seconds
export MONITORING_GPU_ENABLED=true    # Enable GPU monitoring
export MONITORING_ALERTS_ENABLED=true # Enable alerting
```

### Custom Configuration
```python
config = {
    'health_check_interval_seconds': 300,
    'enable_prometheus_metrics': True,
    'enable_grafana_dashboard': True,
    'enable_alerting': True,
    'alert_thresholds': {
        'operational_ratio_critical': 0.7,
        'operational_ratio_warning': 0.9,
        'response_time_warning_ms': 2000,
        'gpu_utilization_critical': 95.0
    }
}
```

## API Endpoints

### Health Status
```bash
curl http://localhost:5002/health
```

### Detailed System Status
```bash
curl http://localhost:5002/status
```

### Prometheus Metrics
```bash
curl http://localhost:5002/metrics
```

## Integration with CI/CD

### Health Check in Pipeline
```yaml
- name: Check AI Systems Health
  run: |
    python -c "
    import asyncio
    from src.core.monitoring.ai_systems_dashboard import get_monitoring_dashboard
    dashboard = get_monitoring_dashboard()
    summary = dashboard.get_dashboard_summary()
    if summary['system_overview']['operational_ratio'] < 0.8:
        exit(1)
    print('✅ AI systems health check passed')
    "
```

## Best Practices

### 1. Monitoring Strategy
- Start monitoring early in development process
- Set up alerts before production deployment
- Monitor trends, not just current status
- Use mock systems for graceful degradation

### 2. Performance Optimization
- Monitor GPU utilization to optimize acceleration
- Track response times to identify bottlenecks
- Use operational ratios to plan system improvements
- Analyze category breakdowns for focused improvements

### 3. Alert Management
- Acknowledge alerts to avoid spam
- Set up notification channels (Slack, email)
- Review alert thresholds regularly
- Use alert trends to identify systemic issues

### 4. Maintenance
- Regular health report reviews
- Periodic alert rule updates
- GPU utilization optimization
- System import mapping updates as code evolves

## GPU-Specific Monitoring

### Metal Performance Shaders (macOS)
- Unified memory utilization tracking
- MPS availability and functionality tests
- M4 Max optimization metrics (128GB unified memory)
- Apple Silicon thermal management

### CUDA (NVIDIA)
- Discrete GPU memory management
- CUDA device capability tracking
- Multi-GPU distribution monitoring
- Temperature and power usage alerts

## Support

For issues with the monitoring system:

1. Check log files for detailed error information
2. Verify all dependencies are installed
3. Test individual components (GPU manager, orchestration engine)
4. Review Grafana dashboards for trend analysis
5. Use Prometheus queries for detailed metrics investigation

The monitoring system is designed for 24/7 operation and provides comprehensive visibility into the health and performance of all 52 AI systems in Auriel AI.
"""
Video Processing Dashboard Monitor
==================================

Real-time monitoring dashboard for video processing pipeline.
Provides comprehensive system status, job monitoring, and performance metrics.
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from typing import Dict, Any, List
from datetime import datetime, timedelta
import json

from ..auth import require_auth, require_admin
from ...agents.ai_ml.video_processing.video_processing_pipeline import get_video_processing_pipeline
from ...agents.ai_ml.video_processing.chunked_upload_system import get_chunked_upload_system
from ...core.websocket.batch_progress_broadcaster import get_progress_broadcaster
from ...python.core.logging.logger import get_logger

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])
logger = get_logger(__name__)

# Initialize components
video_pipeline = get_video_processing_pipeline()
upload_system = get_chunked_upload_system()
progress_broadcaster = get_progress_broadcaster()


@router.get("/status")
async def get_dashboard_status(
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get comprehensive dashboard status for monitoring"""
    try:
        # Get system status
        pipeline_status = video_pipeline.get_pipeline_status()
        upload_metrics = upload_system.get_system_metrics()
        broadcaster_stats = progress_broadcaster.get_stats()
        
        # Calculate uptime
        uptime_hours = broadcaster_stats['uptime_seconds'] / 3600
        
        # System health assessment
        health_score = calculate_system_health(pipeline_status, upload_metrics)
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'system_overview': {
                    'status': 'operational' if health_score > 0.8 else 'degraded' if health_score > 0.5 else 'critical',
                    'health_score': health_score,
                    'uptime_hours': round(uptime_hours, 1),
                    'last_updated': datetime.now().isoformat()
                },
                'video_processing': {
                    'pipeline_status': pipeline_status['pipeline_status'],
                    'active_jobs': pipeline_status['active_jobs'],
                    'queued_jobs': pipeline_status['queued_jobs'],
                    'max_concurrent': pipeline_status['max_concurrent_jobs'],
                    'gpu_available': pipeline_status['gpu_available'],
                    'supported_platforms': pipeline_status['supported_platforms'],
                    'performance_metrics': pipeline_status['performance_metrics']
                },
                'upload_system': {
                    'active_uploads': upload_metrics['active_sessions'],
                    'total_uploaded_gb': upload_metrics['performance_metrics']['total_bytes_uploaded'] / (1024**3),
                    'success_rate': upload_metrics['performance_metrics'].get('success_rate', 0.95),
                    'storage_root': upload_metrics['storage_root']
                },
                'websocket_broadcasting': {
                    'active_connections': broadcaster_stats['active_connections'],
                    'active_sessions': broadcaster_stats['active_sessions'],
                    'messages_sent': broadcaster_stats['messages_sent'],
                    'total_connections': broadcaster_stats['total_connections']
                },
                'ai_systems': {
                    'total_systems': 52,
                    'systems_operational': pipeline_status['ai_systems_status'],
                    'intelligent_intake': True,
                    'clip_selection': True,
                    'platform_optimization': True
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting dashboard status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get dashboard status")


@router.get("/jobs/overview")
async def get_jobs_overview(
    limit: int = 50,
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """Get overview of recent and active jobs"""
    try:
        jobs_overview = []
        
        # Get all jobs from pipeline
        for job_id, job in list(video_pipeline.active_jobs.items()):
            job_status = video_pipeline.get_job_status(job_id)
            if job_status:
                jobs_overview.append({
                    'job_id': job_id,
                    'user_id': job_status['user_id'],
                    'stage': job_status['stage'],
                    'progress': job_status['progress'],
                    'created_at': job_status['created_at'],
                    'target_platforms': job_status['target_platforms'],
                    'video_metadata': job_status['video_metadata'],
                    'performance_metrics': job_status['performance_metrics'],
                    'error_message': job_status['error_message']
                })
        
        # Sort by creation time, most recent first
        jobs_overview.sort(key=lambda x: x['created_at'], reverse=True)
        
        # Limit results
        jobs_overview = jobs_overview[:limit]
        
        # Calculate statistics
        total_jobs = len(jobs_overview)
        active_jobs = len([j for j in jobs_overview if j['stage'] not in ['completed', 'failed']])
        completed_jobs = len([j for j in jobs_overview if j['stage'] == 'completed'])
        failed_jobs = len([j for j in jobs_overview if j['stage'] == 'failed'])
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'jobs': jobs_overview,
                'statistics': {
                    'total_jobs': total_jobs,
                    'active_jobs': active_jobs,
                    'completed_jobs': completed_jobs,
                    'failed_jobs': failed_jobs,
                    'success_rate': (completed_jobs / total_jobs) if total_jobs > 0 else 0.0
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting jobs overview: {e}")
        raise HTTPException(status_code=500, detail="Failed to get jobs overview")


@router.get("/performance/metrics")
async def get_performance_metrics(
    hours: int = 24,
    current_user: Dict[str, Any] = Depends(require_admin)
):
    """Get detailed performance metrics for system monitoring"""
    try:
        pipeline_status = video_pipeline.get_pipeline_status()
        upload_metrics = upload_system.get_system_metrics()
        
        # Calculate performance indicators
        avg_processing_time = pipeline_status['performance_metrics']['average_processing_time']
        success_rate = pipeline_status['performance_metrics']['success_rate']
        total_processed = pipeline_status['performance_metrics']['total_processed']
        gpu_utilization = pipeline_status['performance_metrics']['gpu_utilization']
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'processing_performance': {
                    'average_processing_time_seconds': avg_processing_time,
                    'videos_processed_per_hour': calculate_throughput(total_processed, hours),
                    'success_rate': success_rate,
                    'gpu_utilization': gpu_utilization,
                    'total_processed': total_processed
                },
                'upload_performance': {
                    'total_uploads': upload_metrics['performance_metrics']['total_uploads'],
                    'successful_uploads': upload_metrics['performance_metrics']['successful_uploads'],
                    'failed_uploads': upload_metrics['performance_metrics']['failed_uploads'],
                    'average_upload_speed_mbps': upload_metrics['performance_metrics']['average_upload_speed'],
                    'total_data_uploaded_gb': upload_metrics['performance_metrics']['total_bytes_uploaded'] / (1024**3)
                },
                'system_resources': {
                    'concurrent_job_utilization': pipeline_status['active_jobs'] / pipeline_status['max_concurrent_jobs'],
                    'storage_usage_estimate': estimate_storage_usage(),
                    'memory_efficiency': 0.85,  # Placeholder
                    'cpu_efficiency': 0.78     # Placeholder
                },
                'platform_distribution': calculate_platform_distribution(),
                'time_range_hours': hours,
                'generated_at': datetime.now().isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get performance metrics")


@router.get("/alerts")
async def get_system_alerts(
    current_user: Dict[str, Any] = Depends(require_admin)
):
    """Get system alerts and warnings"""
    try:
        alerts = []
        
        # Check system health
        pipeline_status = video_pipeline.get_pipeline_status()
        upload_metrics = upload_system.get_system_metrics()
        
        # Performance alerts
        if pipeline_status['performance_metrics']['success_rate'] < 0.9:
            alerts.append({
                'level': 'warning',
                'type': 'performance',
                'message': f"Processing success rate is {pipeline_status['performance_metrics']['success_rate']:.1%}",
                'timestamp': datetime.now().isoformat()
            })
        
        # Capacity alerts
        utilization = pipeline_status['active_jobs'] / pipeline_status['max_concurrent_jobs']
        if utilization > 0.8:
            alerts.append({
                'level': 'warning',
                'type': 'capacity',
                'message': f"High job queue utilization: {utilization:.1%}",
                'timestamp': datetime.now().isoformat()
            })
        
        # GPU alerts
        if not pipeline_status['gpu_available']:
            alerts.append({
                'level': 'info',
                'type': 'hardware',
                'message': "GPU acceleration not available, using CPU fallback",
                'timestamp': datetime.now().isoformat()
            })
        
        # Upload system alerts
        upload_success_rate = (upload_metrics['performance_metrics']['successful_uploads'] / 
                             max(upload_metrics['performance_metrics']['total_uploads'], 1))
        if upload_success_rate < 0.95:
            alerts.append({
                'level': 'warning',
                'type': 'upload',
                'message': f"Upload success rate is {upload_success_rate:.1%}",
                'timestamp': datetime.now().isoformat()
            })
        
        return JSONResponse(content={
            'success': True,
            'data': {
                'alerts': alerts,
                'total_alerts': len(alerts),
                'critical_alerts': len([a for a in alerts if a['level'] == 'critical']),
                'warning_alerts': len([a for a in alerts if a['level'] == 'warning']),
                'info_alerts': len([a for a in alerts if a['level'] == 'info'])
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting system alerts: {e}")
        raise HTTPException(status_code=500, detail="Failed to get system alerts")


@router.get("/monitor", response_class=HTMLResponse)
async def get_monitoring_dashboard(
    current_user: Dict[str, Any] = Depends(require_admin)
):
    """Serve HTML monitoring dashboard"""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Auriel AI - Video Processing Monitor</title>
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
            .container { max-width: 1200px; margin: 0 auto; }
            .header { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
            .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
            .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
            .metric { display: flex; justify-content: space-between; align-items: center; margin: 10px 0; }
            .metric-value { font-weight: bold; color: #2563eb; }
            .status-operational { color: #16a34a; }
            .status-warning { color: #ea580c; }
            .status-critical { color: #dc2626; }
            .progress-bar { width: 100%; height: 8px; background: #e5e7eb; border-radius: 4px; overflow: hidden; }
            .progress-fill { height: 100%; background: #2563eb; transition: width 0.3s ease; }
            #refresh-time { color: #6b7280; font-size: 12px; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Auriel AI Video Processing Monitor</h1>
                <p>Real-time system monitoring and performance dashboard</p>
                <div id="refresh-time"></div>
            </div>
            
            <div class="grid">
                <div class="card">
                    <h3>System Overview</h3>
                    <div id="system-overview">Loading...</div>
                </div>
                
                <div class="card">
                    <h3>Video Processing</h3>
                    <div id="video-processing">Loading...</div>
                </div>
                
                <div class="card">
                    <h3>Upload System</h3>
                    <div id="upload-system">Loading...</div>
                </div>
                
                <div class="card">
                    <h3>Performance Metrics</h3>
                    <div id="performance-metrics">Loading...</div>
                </div>
                
                <div class="card">
                    <h3>Active Jobs</h3>
                    <div id="active-jobs">Loading...</div>
                </div>
                
                <div class="card">
                    <h3>System Alerts</h3>
                    <div id="system-alerts">Loading...</div>
                </div>
            </div>
        </div>
        
        <script>
            async function fetchDashboardData() {
                try {
                    const [statusRes, jobsRes, alertsRes] = await Promise.all([
                        fetch('/api/v1/dashboard/status'),
                        fetch('/api/v1/dashboard/jobs/overview'),
                        fetch('/api/v1/dashboard/alerts')
                    ]);
                    
                    const statusData = await statusRes.json();
                    const jobsData = await jobsRes.json();
                    const alertsData = await alertsRes.json();
                    
                    updateDashboard(statusData.data, jobsData.data, alertsData.data);
                    
                } catch (error) {
                    console.error('Error fetching dashboard data:', error);
                }
            }
            
            function updateDashboard(status, jobs, alerts) {
                // System Overview
                const systemOverview = document.getElementById('system-overview');
                const healthClass = status.system_overview.status === 'operational' ? 'status-operational' : 
                                  status.system_overview.status === 'degraded' ? 'status-warning' : 'status-critical';
                systemOverview.innerHTML = `
                    <div class="metric">
                        <span>Status</span>
                        <span class="metric-value ${healthClass}">${status.system_overview.status.toUpperCase()}</span>
                    </div>
                    <div class="metric">
                        <span>Health Score</span>
                        <span class="metric-value">${(status.system_overview.health_score * 100).toFixed(1)}%</span>
                    </div>
                    <div class="metric">
                        <span>Uptime</span>
                        <span class="metric-value">${status.system_overview.uptime_hours}h</span>
                    </div>
                `;
                
                // Video Processing
                const videoProcessing = document.getElementById('video-processing');
                videoProcessing.innerHTML = `
                    <div class="metric">
                        <span>Active Jobs</span>
                        <span class="metric-value">${status.video_processing.active_jobs}</span>
                    </div>
                    <div class="metric">
                        <span>Queued Jobs</span>
                        <span class="metric-value">${status.video_processing.queued_jobs}</span>
                    </div>
                    <div class="metric">
                        <span>GPU Available</span>
                        <span class="metric-value ${status.video_processing.gpu_available ? 'status-operational' : 'status-warning'}">
                            ${status.video_processing.gpu_available ? 'YES' : 'NO'}
                        </span>
                    </div>
                    <div class="metric">
                        <span>Success Rate</span>
                        <span class="metric-value">${(status.video_processing.performance_metrics.success_rate * 100).toFixed(1)}%</span>
                    </div>
                `;
                
                // Upload System
                const uploadSystem = document.getElementById('upload-system');
                uploadSystem.innerHTML = `
                    <div class="metric">
                        <span>Active Uploads</span>
                        <span class="metric-value">${status.upload_system.active_uploads}</span>
                    </div>
                    <div class="metric">
                        <span>Total Uploaded</span>
                        <span class="metric-value">${status.upload_system.total_uploaded_gb.toFixed(2)} GB</span>
                    </div>
                    <div class="metric">
                        <span>Success Rate</span>
                        <span class="metric-value">${(status.upload_system.success_rate * 100).toFixed(1)}%</span>
                    </div>
                `;
                
                // Performance Metrics
                const performanceMetrics = document.getElementById('performance-metrics');
                performanceMetrics.innerHTML = `
                    <div class="metric">
                        <span>Avg Processing Time</span>
                        <span class="metric-value">${status.video_processing.performance_metrics.average_processing_time.toFixed(1)}s</span>
                    </div>
                    <div class="metric">
                        <span>Total Processed</span>
                        <span class="metric-value">${status.video_processing.performance_metrics.total_processed}</span>
                    </div>
                    <div class="metric">
                        <span>WebSocket Connections</span>
                        <span class="metric-value">${status.websocket_broadcasting.active_connections}</span>
                    </div>
                `;
                
                // Active Jobs
                const activeJobs = document.getElementById('active-jobs');
                if (jobs.jobs.length > 0) {
                    activeJobs.innerHTML = jobs.jobs.slice(0, 5).map(job => `
                        <div class="metric">
                            <span>${job.job_id.substring(0, 12)}...</span>
                            <span class="metric-value">${job.stage} (${job.progress.toFixed(1)}%)</span>
                        </div>
                    `).join('');
                } else {
                    activeJobs.innerHTML = '<p>No active jobs</p>';
                }
                
                // System Alerts
                const systemAlerts = document.getElementById('system-alerts');
                if (alerts.alerts.length > 0) {
                    systemAlerts.innerHTML = alerts.alerts.map(alert => `
                        <div class="metric">
                            <span>${alert.type.toUpperCase()}</span>
                            <span class="metric-value status-${alert.level}">${alert.level.toUpperCase()}</span>
                        </div>
                    `).join('') + `<p style="font-size: 12px; color: #6b7280; margin-top: 10px;">${alerts.total_alerts} total alerts</p>`;
                } else {
                    systemAlerts.innerHTML = '<p style="color: #16a34a;">All systems operational</p>';
                }
                
                // Update refresh time
                document.getElementById('refresh-time').textContent = `Last updated: ${new Date().toLocaleTimeString()}`;
            }
            
            // Initial load
            fetchDashboardData();
            
            // Auto-refresh every 30 seconds
            setInterval(fetchDashboardData, 30000);
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


# Helper functions
def calculate_system_health(pipeline_status: Dict[str, Any], upload_metrics: Dict[str, Any]) -> float:
    """Calculate overall system health score (0.0 to 1.0)"""
    factors = []
    
    # Processing success rate (weight: 0.3)
    factors.append(pipeline_status['performance_metrics']['success_rate'] * 0.3)
    
    # Upload success rate (weight: 0.2)
    upload_success = (upload_metrics['performance_metrics']['successful_uploads'] / 
                     max(upload_metrics['performance_metrics']['total_uploads'], 1))
    factors.append(upload_success * 0.2)
    
    # System availability (weight: 0.2)
    availability = 1.0 if pipeline_status['pipeline_status'] == 'operational' else 0.5
    factors.append(availability * 0.2)
    
    # Resource utilization (weight: 0.15)
    utilization = pipeline_status['active_jobs'] / pipeline_status['max_concurrent_jobs']
    utilization_score = 1.0 - min(utilization, 1.0)  # Lower utilization = better
    factors.append(utilization_score * 0.15)
    
    # GPU availability (weight: 0.15)
    gpu_score = 1.0 if pipeline_status['gpu_available'] else 0.7
    factors.append(gpu_score * 0.15)
    
    return sum(factors)


def calculate_throughput(total_processed: int, hours: int) -> float:
    """Calculate processing throughput (videos per hour)"""
    if hours <= 0:
        return 0.0
    return total_processed / hours


def estimate_storage_usage() -> str:
    """Estimate storage usage (placeholder implementation)"""
    return "2.3 GB"  # Placeholder


def calculate_platform_distribution() -> Dict[str, int]:
    """Calculate platform distribution (placeholder implementation)"""
    return {
        'tiktok': 45,
        'youtube_shorts': 30,
        'instagram_reels': 20,
        'instagram_stories': 5
    }
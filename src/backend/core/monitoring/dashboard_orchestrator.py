#!/usr/bin/env python3
"""
Auriel AI Dashboard Orchestrator
Coordinates all operational dashboard components and provides unified API
"""

import asyncio
import json
import uvicorn
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from operational_dashboard import dashboard as operational_dashboard
from trend_analyzer import trend_analyzer
from capacity_planner import capacity_planner
from sla_monitor import sla_monitor

logger = logging.getLogger(__name__)

class DashboardOrchestrator:
    """Orchestrates all dashboard components"""
    
    def __init__(self):
        self.operational_dashboard = operational_dashboard
        self.trend_analyzer = trend_analyzer
        self.capacity_planner = capacity_planner
        self.sla_monitor = sla_monitor
        
        self.monitoring_tasks: List[asyncio.Task] = []
        self.is_running = False
    
    async def initialize(self):
        """Initialize all dashboard components"""
        try:
            logger.info("Initializing dashboard orchestrator...")
            
            # Initialize all components
            await self.operational_dashboard.initialize()
            await self.trend_analyzer.initialize()
            await self.capacity_planner.initialize()
            await self.sla_monitor.initialize()
            
            logger.info("All dashboard components initialized successfully")
            self.is_running = True
            
            # Start background monitoring tasks
            self.start_background_tasks()
            
        except Exception as e:
            logger.error(f"Failed to initialize dashboard orchestrator: {e}")
            raise
    
    async def cleanup(self):
        """Cleanup all resources"""
        try:
            self.is_running = False
            
            # Cancel background tasks
            for task in self.monitoring_tasks:
                task.cancel()
            
            # Wait for tasks to complete
            if self.monitoring_tasks:
                await asyncio.gather(*self.monitoring_tasks, return_exceptions=True)
            
            # Cleanup components
            await self.operational_dashboard.cleanup()
            await self.trend_analyzer.cleanup()
            await self.capacity_planner.cleanup()
            await self.sla_monitor.cleanup()
            
            logger.info("Dashboard orchestrator cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def start_background_tasks(self):
        """Start background monitoring tasks"""
        try:
            # SLA monitoring task (every 5 minutes)
            sla_task = asyncio.create_task(self._sla_monitoring_loop())
            self.monitoring_tasks.append(sla_task)
            
            # Trend analysis task (every 15 minutes)
            trend_task = asyncio.create_task(self._trend_analysis_loop())
            self.monitoring_tasks.append(trend_task)
            
            # Capacity planning task (every 30 minutes)
            capacity_task = asyncio.create_task(self._capacity_planning_loop())
            self.monitoring_tasks.append(capacity_task)
            
            logger.info("Background monitoring tasks started")
            
        except Exception as e:
            logger.error(f"Error starting background tasks: {e}")
    
    async def _sla_monitoring_loop(self):
        """Background SLA monitoring loop"""
        while self.is_running:
            try:
                await self.sla_monitor.check_all_slas()
                await asyncio.sleep(300)  # 5 minutes
            except Exception as e:
                logger.error(f"Error in SLA monitoring loop: {e}")
                await asyncio.sleep(60)  # Retry after 1 minute on error
    
    async def _trend_analysis_loop(self):
        """Background trend analysis loop"""
        while self.is_running:
            try:
                await self.trend_analyzer.analyze_system_trends(24)
                await asyncio.sleep(900)  # 15 minutes
            except Exception as e:
                logger.error(f"Error in trend analysis loop: {e}")
                await asyncio.sleep(300)  # Retry after 5 minutes on error
    
    async def _capacity_planning_loop(self):
        """Background capacity planning loop"""
        while self.is_running:
            try:
                await self.capacity_planner.generate_capacity_report()
                await asyncio.sleep(1800)  # 30 minutes
            except Exception as e:
                logger.error(f"Error in capacity planning loop: {e}")
                await asyncio.sleep(600)  # Retry after 10 minutes on error

# Create orchestrator instance
orchestrator = DashboardOrchestrator()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await orchestrator.initialize()
    yield
    # Shutdown
    await orchestrator.cleanup()

# Create unified FastAPI app
app = FastAPI(
    title="Auriel AI Operational Dashboard",
    description="Comprehensive operational monitoring and analytics dashboard",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "operational_dashboard": orchestrator.is_running,
            "trend_analyzer": orchestrator.is_running,
            "capacity_planner": orchestrator.is_running,
            "sla_monitor": orchestrator.is_running
        }
    }

# Dashboard routes
@app.get("/")
async def get_dashboard():
    """Get the main dashboard"""
    return await orchestrator.operational_dashboard.app.routes[0].endpoint()

@app.get("/api/dashboard/overview")
async def get_dashboard_overview():
    """Get comprehensive dashboard overview"""
    try:
        # Get current metrics
        current_metrics = await orchestrator.operational_dashboard.get_current_metrics()
        
        # Get SLA status
        sla_measurements = await orchestrator.sla_monitor.check_all_slas()
        overall_compliance = sum(m.compliance_percentage for m in sla_measurements.values()) / len(sla_measurements) if sla_measurements else 0
        
        # Get system health from trend analyzer
        trends = await orchestrator.trend_analyzer.analyze_system_trends(1)  # Last hour
        health_score = orchestrator.trend_analyzer.calculate_system_health_score(trends)
        
        return {
            "status": "success",
            "data": {
                "current_metrics": current_metrics.__dict__,
                "sla_compliance": {
                    "overall_percentage": overall_compliance,
                    "sla_count": len(sla_measurements),
                    "compliant_slas": len([m for m in sla_measurements.values() if m.compliance_percentage >= 95])
                },
                "system_health": {
                    "overall_score": health_score.overall_score,
                    "performance_score": health_score.performance_score,
                    "stability_score": health_score.stability_score,
                    "recommendations_count": len(health_score.recommendations)
                },
                "last_updated": datetime.now().isoformat()
            }
        }
    except Exception as e:
        logger.error(f"Error getting dashboard overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Metrics endpoints
@app.get("/api/metrics/current")
async def get_current_metrics():
    """Get current system metrics"""
    try:
        metrics = await orchestrator.operational_dashboard.get_current_metrics()
        return {"status": "success", "data": metrics.__dict__}
    except Exception as e:
        logger.error(f"Error getting current metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/metrics/historical")
async def get_historical_metrics(hours: int = 24):
    """Get historical metrics for trend analysis"""
    try:
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        metrics = await orchestrator.operational_dashboard.get_historical_metrics(start_time, end_time)
        return {"status": "success", "data": metrics}
    except Exception as e:
        logger.error(f"Error getting historical metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Trend analysis endpoints
@app.get("/api/trends/analysis")
async def get_trend_analysis(hours: int = 24):
    """Get comprehensive trend analysis"""
    try:
        trends = await orchestrator.trend_analyzer.analyze_system_trends(hours)
        return {
            "status": "success",
            "data": {name: trend.__dict__ for name, trend in trends.items()}
        }
    except Exception as e:
        logger.error(f"Error getting trend analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/trends/health-score")
async def get_health_score():
    """Get system health score"""
    try:
        trends = await orchestrator.trend_analyzer.analyze_system_trends(24)
        health_score = orchestrator.trend_analyzer.calculate_system_health_score(trends)
        return {"status": "success", "data": health_score.__dict__}
    except Exception as e:
        logger.error(f"Error getting health score: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/trends/anomalies")
async def get_anomaly_detection():
    """Get real-time anomaly detection"""
    try:
        # Get current metrics for anomaly detection
        current_metrics_obj = await orchestrator.operational_dashboard.get_current_metrics()
        current_metrics = {
            "cpu_utilization": current_metrics_obj.cpu_utilization,
            "memory_utilization": current_metrics_obj.memory_utilization,
            "response_time_p95": current_metrics_obj.response_time_p95,
            "error_rate": current_metrics_obj.error_rate,
            "video_processing_rate": current_metrics_obj.video_processing_rate
        }
        
        anomalies = await orchestrator.trend_analyzer.detect_anomalies_realtime(current_metrics)
        return {
            "status": "success",
            "data": [anomaly.__dict__ for anomaly in anomalies]
        }
    except Exception as e:
        logger.error(f"Error detecting anomalies: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Capacity planning endpoints
@app.get("/api/capacity/forecasts")
async def get_capacity_forecasts():
    """Get resource capacity forecasts"""
    try:
        forecasts = await orchestrator.capacity_planner.generate_resource_forecasts()
        return {
            "status": "success",
            "data": {name: forecast.__dict__ for name, forecast in forecasts.items()}
        }
    except Exception as e:
        logger.error(f"Error getting capacity forecasts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/capacity/report")
async def get_capacity_report():
    """Get comprehensive capacity planning report"""
    try:
        report = await orchestrator.capacity_planner.generate_capacity_report()
        return {"status": "success", "data": report.__dict__}
    except Exception as e:
        logger.error(f"Error getting capacity report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/capacity/recommendations")
async def get_scaling_recommendations():
    """Get scaling recommendations"""
    try:
        forecasts = await orchestrator.capacity_planner.generate_resource_forecasts()
        recommendations = orchestrator.capacity_planner.generate_scaling_recommendations(forecasts)
        return {
            "status": "success",
            "data": [rec.__dict__ for rec in recommendations]
        }
    except Exception as e:
        logger.error(f"Error getting scaling recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# SLA monitoring endpoints
@app.get("/api/sla/status")
async def get_sla_status():
    """Get current SLA compliance status"""
    try:
        measurements = await orchestrator.sla_monitor.check_all_slas()
        return {
            "status": "success",
            "data": {name: measurement.__dict__ for name, measurement in measurements.items()}
        }
    except Exception as e:
        logger.error(f"Error getting SLA status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/sla/report")
async def get_sla_report(hours: int = 24):
    """Get comprehensive SLA report"""
    try:
        report = await orchestrator.sla_monitor.generate_sla_report(hours)
        return {"status": "success", "data": report.__dict__}
    except Exception as e:
        logger.error(f"Error getting SLA report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/sla/breaches")
async def get_sla_breaches():
    """Get recent SLA breaches"""
    try:
        # Get breach alerts from Redis
        breach_alerts = []
        for sla_name, alerts in orchestrator.sla_monitor.breach_history.items():
            # Get alerts from last 24 hours
            recent_alerts = [
                alert for alert in alerts
                if alert.timestamp >= datetime.now() - timedelta(hours=24)
            ]
            breach_alerts.extend([alert.__dict__ for alert in recent_alerts])
        
        # Sort by timestamp (most recent first)
        breach_alerts.sort(key=lambda x: x['timestamp'], reverse=True)
        
        return {"status": "success", "data": breach_alerts}
    except Exception as e:
        logger.error(f"Error getting SLA breaches: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# WebSocket for real-time updates
@app.websocket("/ws/metrics")
async def websocket_metrics(websocket):
    """WebSocket endpoint for real-time metrics"""
    await orchestrator.operational_dashboard.app.routes[-1].endpoint(websocket)

# Alerting endpoints
@app.get("/api/alerts/active")
async def get_active_alerts():
    """Get all active alerts"""
    try:
        alerts = []
        
        # Get SLA breach alerts
        for sla_name, sla_alerts in orchestrator.sla_monitor.breach_history.items():
            recent_alerts = [
                {
                    "type": "sla_breach",
                    "severity": alert.severity,
                    "message": alert.description,
                    "timestamp": alert.timestamp.isoformat(),
                    "source": sla_name
                }
                for alert in sla_alerts
                if alert.timestamp >= datetime.now() - timedelta(hours=1)
            ]
            alerts.extend(recent_alerts)
        
        # Get anomaly alerts
        current_metrics_obj = await orchestrator.operational_dashboard.get_current_metrics()
        current_metrics = {
            "cpu_utilization": current_metrics_obj.cpu_utilization,
            "memory_utilization": current_metrics_obj.memory_utilization,
            "response_time_p95": current_metrics_obj.response_time_p95,
            "error_rate": current_metrics_obj.error_rate
        }
        
        anomalies = await orchestrator.trend_analyzer.detect_anomalies_realtime(current_metrics)
        anomaly_alerts = [
            {
                "type": "anomaly",
                "severity": anomaly.severity,
                "message": anomaly.description,
                "timestamp": anomaly.timestamp.isoformat(),
                "source": anomaly.metric_name
            }
            for anomaly in anomalies
        ]
        alerts.extend(anomaly_alerts)
        
        # Sort by timestamp (most recent first)
        alerts.sort(key=lambda x: x['timestamp'], reverse=True)
        
        return {"status": "success", "data": alerts}
    except Exception as e:
        logger.error(f"Error getting active alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# System status endpoint
@app.get("/api/system/status")
async def get_system_status():
    """Get overall system status summary"""
    try:
        # Get current metrics
        current_metrics = await orchestrator.operational_dashboard.get_current_metrics()
        
        # Get SLA compliance
        sla_measurements = await orchestrator.sla_monitor.check_all_slas()
        sla_compliance = sum(m.compliance_percentage for m in sla_measurements.values()) / len(sla_measurements) if sla_measurements else 0
        
        # Get system health
        trends = await orchestrator.trend_analyzer.analyze_system_trends(1)
        health_score = orchestrator.trend_analyzer.calculate_system_health_score(trends)
        
        # Determine overall status
        if health_score.overall_score >= 90 and sla_compliance >= 95:
            overall_status = "healthy"
        elif health_score.overall_score >= 70 and sla_compliance >= 90:
            overall_status = "warning"
        else:
            overall_status = "critical"
        
        return {
            "status": "success",
            "data": {
                "overall_status": overall_status,
                "health_score": health_score.overall_score,
                "sla_compliance": sla_compliance,
                "active_services": sum(1 for status in current_metrics.service_availability.values() if status),
                "total_services": len(current_metrics.service_availability),
                "last_updated": datetime.now().isoformat()
            }
        }
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run the orchestrator
    uvicorn.run(
        "dashboard_orchestrator:app",
        host="0.0.0.0",
        port=8080,
        reload=False,
        log_level="info"
    )
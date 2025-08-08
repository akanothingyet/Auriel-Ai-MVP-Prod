#!/usr/bin/env python3
"""
Auriel AI Operational Dashboard
Real-time metrics dashboard for comprehensive system monitoring
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging
from dataclasses import dataclass, asdict
from prometheus_client.parser import text_string_to_metric_families
import aiohttp
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import redis.asyncio as redis

logger = logging.getLogger(__name__)

@dataclass
class MetricSnapshot:
    """Snapshot of system metrics at a point in time"""
    timestamp: datetime
    cpu_utilization: float
    memory_utilization: float
    disk_utilization: float
    request_rate: float
    error_rate: float
    response_time_p95: float
    database_connections: int
    cache_hit_ratio: float
    active_users: int
    video_processing_rate: float
    ml_inference_latency: float
    service_availability: Dict[str, bool]

@dataclass 
class SLAMetrics:
    """SLA compliance metrics"""
    availability_24h: float
    response_time_24h: float
    error_rate_24h: float
    availability_compliance: bool
    response_time_compliance: bool
    error_rate_compliance: bool
    overall_compliance: float

@dataclass
class CapacityMetrics:
    """Capacity planning metrics"""
    cpu_trend_1h: float
    memory_trend_1h: float
    disk_trend_1h: float
    request_trend_1h: float
    cpu_exhaustion_hours: Optional[float]
    memory_exhaustion_hours: Optional[float]
    disk_exhaustion_hours: Optional[float]

class PrometheusClient:
    """Client for querying Prometheus metrics"""
    
    def __init__(self, prometheus_url: str = "http://prometheus:9090"):
        self.prometheus_url = prometheus_url
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def query(self, query: str) -> Dict[str, Any]:
        """Execute a Prometheus query"""
        if not self.session:
            raise RuntimeError("PrometheusClient not initialized")
        
        try:
            async with self.session.get(
                f"{self.prometheus_url}/api/v1/query",
                params={"query": query}
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data
                else:
                    logger.error(f"Prometheus query failed: {response.status}")
                    return {"status": "error", "data": {"result": []}}
        except Exception as e:
            logger.error(f"Error querying Prometheus: {e}")
            return {"status": "error", "data": {"result": []}}
    
    async def query_range(self, query: str, start: datetime, end: datetime, step: str = "1m") -> Dict[str, Any]:
        """Execute a Prometheus range query"""
        if not self.session:
            raise RuntimeError("PrometheusClient not initialized")
        
        try:
            async with self.session.get(
                f"{self.prometheus_url}/api/v1/query_range",
                params={
                    "query": query,
                    "start": start.timestamp(),
                    "end": end.timestamp(),
                    "step": step
                }
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data
                else:
                    logger.error(f"Prometheus range query failed: {response.status}")
                    return {"status": "error", "data": {"result": []}}
        except Exception as e:
            logger.error(f"Error querying Prometheus: {e}")
            return {"status": "error", "data": {"result": []}}

class OperationalDashboard:
    """Main operational dashboard class"""
    
    def __init__(self):
        self.app = FastAPI(title="Auriel AI Operational Dashboard")
        self.redis_client: Optional[redis.Redis] = None
        self.prometheus_client: Optional[PrometheusClient] = None
        self.websocket_connections: List[WebSocket] = []
        self.metrics_cache: Dict[str, Any] = {}
        self.setup_routes()
    
    async def initialize(self):
        """Initialize dashboard components"""
        try:
            # Initialize Redis connection
            self.redis_client = redis.Redis(
                host='redis-node-1',
                port=6379,
                decode_responses=True
            )
            await self.redis_client.ping()
            
            # Initialize Prometheus client
            self.prometheus_client = PrometheusClient()
            await self.prometheus_client.__aenter__()
            
            logger.info("Operational dashboard initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize dashboard: {e}")
            raise
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.prometheus_client:
            await self.prometheus_client.__aexit__(None, None, None)
        if self.redis_client:
            await self.redis_client.close()
    
    def setup_routes(self):
        """Setup FastAPI routes"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def get_dashboard():
            return self.get_dashboard_html()
        
        @self.app.get("/api/metrics/current")
        async def get_current_metrics():
            """Get current system metrics"""
            try:
                metrics = await self.get_current_metrics()
                return {"status": "success", "data": asdict(metrics)}
            except Exception as e:
                logger.error(f"Error getting current metrics: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/metrics/historical")
        async def get_historical_metrics(hours: int = 24):
            """Get historical metrics for trend analysis"""
            try:
                end_time = datetime.now()
                start_time = end_time - timedelta(hours=hours)
                metrics = await self.get_historical_metrics(start_time, end_time)
                return {"status": "success", "data": metrics}
            except Exception as e:
                logger.error(f"Error getting historical metrics: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/sla/status")
        async def get_sla_status():
            """Get SLA compliance status"""
            try:
                sla_metrics = await self.get_sla_metrics()
                return {"status": "success", "data": asdict(sla_metrics)}
            except Exception as e:
                logger.error(f"Error getting SLA status: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/capacity/planning")
        async def get_capacity_planning():
            """Get capacity planning metrics"""
            try:
                capacity_metrics = await self.get_capacity_metrics()
                return {"status": "success", "data": asdict(capacity_metrics)}
            except Exception as e:
                logger.error(f"Error getting capacity metrics: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.websocket("/ws/metrics")
        async def websocket_metrics(websocket: WebSocket):
            """WebSocket endpoint for real-time metrics"""
            await websocket.accept()
            self.websocket_connections.append(websocket)
            
            try:
                while True:
                    await asyncio.sleep(5)  # Send updates every 5 seconds
                    metrics = await self.get_current_metrics()
                    await websocket.send_json(asdict(metrics))
            except WebSocketDisconnect:
                self.websocket_connections.remove(websocket)
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                if websocket in self.websocket_connections:
                    self.websocket_connections.remove(websocket)
    
    async def get_current_metrics(self) -> MetricSnapshot:
        """Get current system metrics snapshot"""
        if not self.prometheus_client:
            raise RuntimeError("Prometheus client not initialized")
        
        # Collect all metrics in parallel
        queries = {
            "cpu_utilization": "instance:cpu_utilization:rate5m",
            "memory_utilization": "instance:memory_utilization:percent",
            "disk_utilization": "instance:disk_utilization:percent",
            "request_rate": "nginx:request_rate:5m",
            "error_rate": "error:error_ratio:5m",
            "response_time_p95": "nginx:response_time:p95",
            "database_connections": "postgres:connections_utilization:percent",
            "cache_hit_ratio": "redis:hit_ratio:percent",
            "active_users": "auriel:active_users:5m",
            "video_processing_rate": "auriel:video_processing_rate:5m",
            "ml_inference_latency": "auriel:ml_inference_latency:p95",
            "postgres_up": "up{job=\"postgres\"}",
            "redis_up": "up{job=\"redis\"}",
            "directus_up": "up{job=\"directus\"}",
            "auriel_up": "up{job=\"auriel-ai\"}"
        }
        
        results = {}
        for metric_name, query in queries.items():
            result = await self.prometheus_client.query(query)
            if result.get("status") == "success" and result["data"]["result"]:
                value = float(result["data"]["result"][0]["value"][1])
                results[metric_name] = value
            else:
                results[metric_name] = 0.0
        
        # Build service availability map
        service_availability = {
            "postgres": results.get("postgres_up", 0) == 1.0,
            "redis": results.get("redis_up", 0) == 1.0,
            "directus": results.get("directus_up", 0) == 1.0,
            "auriel-ai": results.get("auriel_up", 0) == 1.0
        }
        
        return MetricSnapshot(
            timestamp=datetime.now(),
            cpu_utilization=results.get("cpu_utilization", 0.0),
            memory_utilization=results.get("memory_utilization", 0.0),
            disk_utilization=results.get("disk_utilization", 0.0),
            request_rate=results.get("request_rate", 0.0),
            error_rate=results.get("error_rate", 0.0),
            response_time_p95=results.get("response_time_p95", 0.0),
            database_connections=int(results.get("database_connections", 0)),
            cache_hit_ratio=results.get("cache_hit_ratio", 0.0),
            active_users=int(results.get("active_users", 0)),
            video_processing_rate=results.get("video_processing_rate", 0.0),
            ml_inference_latency=results.get("ml_inference_latency", 0.0),
            service_availability=service_availability
        )
    
    async def get_historical_metrics(self, start_time: datetime, end_time: datetime) -> Dict[str, List[Dict[str, Any]]]:
        """Get historical metrics for trend analysis"""
        if not self.prometheus_client:
            raise RuntimeError("Prometheus client not initialized")
        
        queries = {
            "cpu_utilization": "instance:cpu_utilization:rate5m",
            "memory_utilization": "instance:memory_utilization:percent",
            "disk_utilization": "instance:disk_utilization:percent",
            "request_rate": "nginx:request_rate:5m",
            "error_rate": "error:error_ratio:5m",
            "response_time_p95": "nginx:response_time:p95",
            "video_processing_rate": "auriel:video_processing_rate:5m"
        }
        
        historical_data = {}
        
        for metric_name, query in queries.items():
            result = await self.prometheus_client.query_range(query, start_time, end_time, "5m")
            
            if result.get("status") == "success" and result["data"]["result"]:
                values = []
                for datapoint in result["data"]["result"][0]["values"]:
                    timestamp = datetime.fromtimestamp(float(datapoint[0]))
                    value = float(datapoint[1])
                    values.append({"timestamp": timestamp.isoformat(), "value": value})
                
                historical_data[metric_name] = values
            else:
                historical_data[metric_name] = []
        
        return historical_data
    
    async def get_sla_metrics(self) -> SLAMetrics:
        """Get SLA compliance metrics"""
        if not self.prometheus_client:
            raise RuntimeError("Prometheus client not initialized")
        
        queries = {
            "availability_24h": "sla:availability:24h",
            "response_time_24h": "sla:response_time:24h_p95",
            "error_rate_24h": "sla:error_rate:24h",
            "availability_compliance": "sla:availability_compliance",
            "response_time_compliance": "sla:response_time_compliance",
            "error_rate_compliance": "sla:error_rate_compliance",
            "overall_compliance": "sla:overall_compliance"
        }
        
        results = {}
        for metric_name, query in queries.items():
            result = await self.prometheus_client.query(query)
            if result.get("status") == "success" and result["data"]["result"]:
                value = float(result["data"]["result"][0]["value"][1])
                results[metric_name] = value
            else:
                results[metric_name] = 0.0
        
        return SLAMetrics(
            availability_24h=results.get("availability_24h", 0.0),
            response_time_24h=results.get("response_time_24h", 0.0),
            error_rate_24h=results.get("error_rate_24h", 0.0),
            availability_compliance=results.get("availability_compliance", 0.0) == 1.0,
            response_time_compliance=results.get("response_time_compliance", 0.0) == 1.0,
            error_rate_compliance=results.get("error_rate_compliance", 0.0) == 1.0,
            overall_compliance=results.get("overall_compliance", 0.0)
        )
    
    async def get_capacity_metrics(self) -> CapacityMetrics:
        """Get capacity planning metrics"""
        if not self.prometheus_client:
            raise RuntimeError("Prometheus client not initialized")
        
        queries = {
            "cpu_trend_1h": "capacity:cpu_trend:1h",
            "memory_trend_1h": "capacity:memory_trend:1h",
            "disk_trend_1h": "capacity:disk_trend:1h",
            "request_trend_1h": "capacity:request_trend:1h",
            "cpu_exhaustion_hours": "capacity:cpu_exhaustion_hours",
            "memory_exhaustion_hours": "capacity:memory_exhaustion_hours",
            "disk_exhaustion_hours": "capacity:disk_exhaustion_hours"
        }
        
        results = {}
        for metric_name, query in queries.items():
            result = await self.prometheus_client.query(query)
            if result.get("status") == "success" and result["data"]["result"]:
                value = float(result["data"]["result"][0]["value"][1])
                # Handle negative or invalid exhaustion hours
                if "exhaustion_hours" in metric_name and (value <= 0 or value > 8760):  # More than 1 year
                    results[metric_name] = None
                else:
                    results[metric_name] = value
            else:
                results[metric_name] = None if "exhaustion_hours" in metric_name else 0.0
        
        return CapacityMetrics(
            cpu_trend_1h=results.get("cpu_trend_1h", 0.0),
            memory_trend_1h=results.get("memory_trend_1h", 0.0),
            disk_trend_1h=results.get("disk_trend_1h", 0.0),
            request_trend_1h=results.get("request_trend_1h", 0.0),
            cpu_exhaustion_hours=results.get("cpu_exhaustion_hours"),
            memory_exhaustion_hours=results.get("memory_exhaustion_hours"),
            disk_exhaustion_hours=results.get("disk_exhaustion_hours")
        )
    
    def get_dashboard_html(self) -> str:
        """Generate the dashboard HTML"""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Auriel AI Operational Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .dashboard-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            text-align: center;
        }
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .metric-card {
            background: white;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .metric-title {
            font-size: 14px;
            color: #666;
            margin-bottom: 10px;
            text-transform: uppercase;
            font-weight: 600;
        }
        .metric-value {
            font-size: 32px;
            font-weight: 700;
            margin-bottom: 10px;
        }
        .metric-unit {
            font-size: 14px;
            color: #888;
        }
        .status-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }
        .status-up { background-color: #4CAF50; }
        .status-down { background-color: #f44336; }
        .chart-container {
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .sla-compliance {
            display: flex;
            justify-content: space-around;
            margin-top: 20px;
        }
        .sla-item {
            text-align: center;
        }
        .compliance-indicator {
            width: 60px;
            height: 60px;
            border-radius: 50%;
            margin: 0 auto 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: bold;
        }
        .compliant { background-color: #4CAF50; }
        .non-compliant { background-color: #f44336; }
    </style>
</head>
<body>
    <div class="dashboard-header">
        <h1>🚀 Auriel AI Operational Dashboard</h1>
        <p>Real-time System Monitoring & Performance Analytics</p>
        <div id="lastUpdate">Last updated: Loading...</div>
    </div>

    <div class="metrics-grid" id="metricsGrid">
        <!-- Metrics cards will be populated here -->
    </div>

    <div class="chart-container">
        <h3>System Performance Trends (24 Hours)</h3>
        <canvas id="trendsChart" width="400" height="100"></canvas>
    </div>

    <div class="chart-container">
        <h3>SLA Compliance Status</h3>
        <div class="sla-compliance" id="slaStatus">
            <!-- SLA status will be populated here -->
        </div>
    </div>

    <div class="chart-container">
        <h3>Capacity Planning</h3>
        <canvas id="capacityChart" width="400" height="100"></canvas>
    </div>

    <script>
        let trendsChart, capacityChart;
        let ws;

        function initWebSocket() {
            ws = new WebSocket(`ws://${window.location.host}/ws/metrics`);
            
            ws.onmessage = function(event) {
                const metrics = JSON.parse(event.data);
                updateMetricsDisplay(metrics);
                document.getElementById('lastUpdate').textContent = 
                    `Last updated: ${new Date(metrics.timestamp).toLocaleString()}`;
            };
            
            ws.onclose = function() {
                console.log('WebSocket closed. Attempting to reconnect...');
                setTimeout(initWebSocket, 5000);
            };
        }

        function updateMetricsDisplay(metrics) {
            const grid = document.getElementById('metricsGrid');
            grid.innerHTML = `
                <div class="metric-card">
                    <div class="metric-title">CPU Utilization</div>
                    <div class="metric-value" style="color: ${metrics.cpu_utilization > 80 ? '#f44336' : '#4CAF50'}">
                        ${metrics.cpu_utilization.toFixed(1)}
                    </div>
                    <div class="metric-unit">%</div>
                </div>
                <div class="metric-card">
                    <div class="metric-title">Memory Utilization</div>
                    <div class="metric-value" style="color: ${metrics.memory_utilization > 85 ? '#f44336' : '#4CAF50'}">
                        ${metrics.memory_utilization.toFixed(1)}
                    </div>
                    <div class="metric-unit">%</div>
                </div>
                <div class="metric-card">
                    <div class="metric-title">Request Rate</div>
                    <div class="metric-value" style="color: #2196F3">
                        ${metrics.request_rate.toFixed(1)}
                    </div>
                    <div class="metric-unit">req/sec</div>
                </div>
                <div class="metric-card">
                    <div class="metric-title">Error Rate</div>
                    <div class="metric-value" style="color: ${metrics.error_rate > 0.01 ? '#f44336' : '#4CAF50'}">
                        ${(metrics.error_rate * 100).toFixed(2)}
                    </div>
                    <div class="metric-unit">%</div>
                </div>
                <div class="metric-card">
                    <div class="metric-title">Response Time (P95)</div>
                    <div class="metric-value" style="color: ${metrics.response_time_p95 > 2 ? '#f44336' : '#4CAF50'}">
                        ${(metrics.response_time_p95 * 1000).toFixed(0)}
                    </div>
                    <div class="metric-unit">ms</div>
                </div>
                <div class="metric-card">
                    <div class="metric-title">Active Users</div>
                    <div class="metric-value" style="color: #FF9800">
                        ${metrics.active_users}
                    </div>
                    <div class="metric-unit">users</div>
                </div>
                <div class="metric-card">
                    <div class="metric-title">Video Processing Rate</div>
                    <div class="metric-value" style="color: #9C27B0">
                        ${metrics.video_processing_rate.toFixed(1)}
                    </div>
                    <div class="metric-unit">videos/min</div>
                </div>
                <div class="metric-card">
                    <div class="metric-title">Service Status</div>
                    <div style="margin-top: 10px;">
                        ${Object.entries(metrics.service_availability).map(([service, status]) => 
                            `<div><span class="status-indicator ${status ? 'status-up' : 'status-down'}"></span>${service}</div>`
                        ).join('')}
                    </div>
                </div>
            `;
        }

        async function loadHistoricalData() {
            try {
                const response = await fetch('/api/metrics/historical?hours=24');
                const data = await response.json();
                
                if (data.status === 'success') {
                    updateTrendsChart(data.data);
                }
            } catch (error) {
                console.error('Error loading historical data:', error);
            }
        }

        async function loadSLAStatus() {
            try {
                const response = await fetch('/api/sla/status');
                const data = await response.json();
                
                if (data.status === 'success') {
                    updateSLADisplay(data.data);
                }
            } catch (error) {
                console.error('Error loading SLA status:', error);
            }
        }

        async function loadCapacityData() {
            try {
                const response = await fetch('/api/capacity/planning');
                const data = await response.json();
                
                if (data.status === 'success') {
                    updateCapacityChart(data.data);
                }
            } catch (error) {
                console.error('Error loading capacity data:', error);
            }
        }

        function updateTrendsChart(data) {
            const ctx = document.getElementById('trendsChart').getContext('2d');
            
            if (trendsChart) trendsChart.destroy();
            
            const labels = data.cpu_utilization?.map(d => new Date(d.timestamp).toLocaleTimeString()) || [];
            
            trendsChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'CPU %',
                            data: data.cpu_utilization?.map(d => d.value) || [],
                            borderColor: '#f44336',
                            tension: 0.1
                        },
                        {
                            label: 'Memory %',
                            data: data.memory_utilization?.map(d => d.value) || [],
                            borderColor: '#2196F3',
                            tension: 0.1
                        },
                        {
                            label: 'Request Rate',
                            data: data.request_rate?.map(d => d.value) || [],
                            borderColor: '#4CAF50',
                            tension: 0.1,
                            yAxisID: 'y1'
                        }
                    ]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100
                        },
                        y1: {
                            type: 'linear',
                            display: true,
                            position: 'right',
                            beginAtZero: true
                        }
                    }
                }
            });
        }

        function updateSLADisplay(slaData) {
            const container = document.getElementById('slaStatus');
            container.innerHTML = `
                <div class="sla-item">
                    <div class="compliance-indicator ${slaData.availability_compliance ? 'compliant' : 'non-compliant'}">
                        ${slaData.availability_compliance ? '✓' : '✗'}
                    </div>
                    <div>Availability</div>
                    <div>${(slaData.availability_24h * 100).toFixed(2)}%</div>
                </div>
                <div class="sla-item">
                    <div class="compliance-indicator ${slaData.response_time_compliance ? 'compliant' : 'non-compliant'}">
                        ${slaData.response_time_compliance ? '✓' : '✗'}
                    </div>
                    <div>Response Time</div>
                    <div>${(slaData.response_time_24h * 1000).toFixed(0)}ms</div>
                </div>
                <div class="sla-item">
                    <div class="compliance-indicator ${slaData.error_rate_compliance ? 'compliant' : 'non-compliant'}">
                        ${slaData.error_rate_compliance ? '✓' : '✗'}
                    </div>
                    <div>Error Rate</div>
                    <div>${(slaData.error_rate_24h * 100).toFixed(2)}%</div>
                </div>
                <div class="sla-item">
                    <div class="compliance-indicator ${slaData.overall_compliance > 0.9 ? 'compliant' : 'non-compliant'}">
                        ${(slaData.overall_compliance * 100).toFixed(0)}%
                    </div>
                    <div>Overall</div>
                    <div>Compliance</div>
                </div>
            `;
        }

        function updateCapacityChart(data) {
            const ctx = document.getElementById('capacityChart').getContext('2d');
            
            if (capacityChart) capacityChart.destroy();
            
            capacityChart = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: ['CPU Trend', 'Memory Trend', 'Disk Trend', 'Request Trend'],
                    datasets: [{
                        label: 'Hourly Growth Rate (%)',
                        data: [
                            data.cpu_trend_1h * 100,
                            data.memory_trend_1h * 100,
                            data.disk_trend_1h * 100,
                            data.request_trend_1h * 100
                        ],
                        backgroundColor: ['#f44336', '#2196F3', '#FF9800', '#4CAF50']
                    }]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }

        // Initialize dashboard
        document.addEventListener('DOMContentLoaded', function() {
            initWebSocket();
            loadHistoricalData();
            loadSLAStatus();
            loadCapacityData();
            
            // Refresh data periodically
            setInterval(loadHistoricalData, 300000); // Every 5 minutes
            setInterval(loadSLAStatus, 60000); // Every minute
            setInterval(loadCapacityData, 300000); // Every 5 minutes
        });
    </script>
</body>
</html>
        """

# Main application instance
dashboard = OperationalDashboard()

@dashboard.app.on_event("startup")
async def startup_event():
    await dashboard.initialize()

@dashboard.app.on_event("shutdown")
async def shutdown_event():
    await dashboard.cleanup()

if __name__ == "__main__":
    uvicorn.run(
        "operational_dashboard:dashboard.app",
        host="0.0.0.0",
        port=8080,
        reload=False
    )
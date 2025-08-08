"""
Log Search REST API
===================

RESTful API for searching and analyzing logs through the centralized logging system.
Provides endpoints for log search, analysis, and dashboard data.
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn
import logging

from .log_analyzer import (
    LogAnalyzer, LogSearchQuery, LogLevel, SearchTimeRange,
    LogAnalysisResult, get_log_analyzer
)

logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="Auriel AI Log Search API",
    description="Advanced log search and analysis API for centralized logging",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Pydantic models for request/response
class LogSearchRequest(BaseModel):
    """Request model for log search"""
    query: str = Field(default="*", description="Search query string")
    time_range: str = Field(default="24h", description="Time range (15m, 1h, 4h, 24h, 7d, 30d)")
    log_levels: Optional[List[str]] = Field(default=None, description="Log levels to filter")
    components: Optional[List[str]] = Field(default=None, description="Components to filter")
    event_types: Optional[List[str]] = Field(default=None, description="Event types to filter")
    user_ids: Optional[List[str]] = Field(default=None, description="User IDs to filter")
    ip_addresses: Optional[List[str]] = Field(default=None, description="IP addresses to filter")
    size: int = Field(default=100, ge=1, le=1000, description="Number of results to return")
    from_: int = Field(default=0, ge=0, description="Offset for pagination", alias="from")
    sort_field: str = Field(default="@timestamp", description="Field to sort by")
    sort_order: str = Field(default="desc", description="Sort order (asc/desc)")
    include_aggregations: bool = Field(default=True, description="Include aggregation data")

class LogSearchResponse(BaseModel):
    """Response model for log search"""
    total_hits: int
    logs: List[Dict[str, Any]]
    aggregations: Optional[Dict[str, Any]] = None
    patterns: Optional[List[Dict[str, Any]]] = None
    anomalies: Optional[List[Dict[str, Any]]] = None
    trends: Optional[Dict[str, Any]] = None
    statistics: Optional[Dict[str, Any]] = None
    query_time_ms: int
    timestamp: str

class SecurityAnalysisResponse(BaseModel):
    """Response model for security analysis"""
    total_security_events: int
    failed_login_attempts: Dict[str, Any]
    suspicious_ip_addresses: List[str]
    privilege_escalation_attempts: List[Dict[str, Any]]
    potential_data_exfiltration: List[Dict[str, Any]]
    security_patterns: List[Dict[str, Any]]
    security_trends: Dict[str, Any]
    analysis_timestamp: str

class PerformanceAnalysisResponse(BaseModel):
    """Response model for performance analysis"""
    total_performance_events: int
    slow_queries: Dict[str, Any]
    resource_utilization_issues: Dict[str, Any]
    sla_violations: Dict[str, Any]
    identified_bottlenecks: List[Dict[str, Any]]
    performance_trends: Dict[str, Any]
    recommendations: List[str]
    analysis_timestamp: str

class ErrorAnalysisResponse(BaseModel):
    """Response model for error analysis"""
    total_errors: int
    error_categories: Dict[str, Any]
    error_frequency_analysis: Dict[str, Any]
    root_cause_analysis: List[Dict[str, Any]]
    impact_analysis: Dict[str, Any]
    error_trends: Dict[str, Any]
    mitigation_suggestions: List[str]
    analysis_timestamp: str

class DashboardResponse(BaseModel):
    """Response model for dashboard data"""
    overview: Dict[str, Any]
    critical_events: Dict[str, Any]
    performance: Dict[str, Any]
    security: Dict[str, Any]
    timestamp: str

# Dependency functions
async def get_log_analyzer_dependency() -> LogAnalyzer:
    """Dependency to get log analyzer instance"""
    return get_log_analyzer()

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """Verify authentication token"""
    # In production, implement proper token verification
    token = credentials.credentials
    if not token or token == "invalid":
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    return token

def parse_time_range(time_range_str: str) -> SearchTimeRange:
    """Parse time range string to SearchTimeRange enum"""
    time_map = {
        "15m": SearchTimeRange.LAST_15_MINUTES,
        "1h": SearchTimeRange.LAST_HOUR,
        "4h": SearchTimeRange.LAST_4_HOURS,
        "24h": SearchTimeRange.LAST_24_HOURS,
        "7d": SearchTimeRange.LAST_7_DAYS,
        "30d": SearchTimeRange.LAST_30_DAYS
    }
    return time_map.get(time_range_str, SearchTimeRange.LAST_24_HOURS)

def parse_log_levels(log_levels: Optional[List[str]]) -> Optional[List[LogLevel]]:
    """Parse log level strings to LogLevel enums"""
    if not log_levels:
        return None
    
    level_map = {
        "DEBUG": LogLevel.DEBUG,
        "INFO": LogLevel.INFO,
        "WARNING": LogLevel.WARNING,
        "ERROR": LogLevel.ERROR,
        "CRITICAL": LogLevel.CRITICAL
    }
    
    return [level_map[level] for level in log_levels if level in level_map]

# API Endpoints

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

@app.post("/search", response_model=LogSearchResponse)
async def search_logs(
    request: LogSearchRequest,
    analyzer: LogAnalyzer = Depends(get_log_analyzer_dependency),
    token: str = Depends(verify_token)
):
    """
    Search logs with advanced filtering and analysis.
    
    Returns log search results with optional pattern detection,
    anomaly detection, trend analysis, and statistics.
    """
    try:
        start_time = datetime.utcnow()
        
        # Convert request to search query
        search_query = LogSearchQuery(
            query=request.query,
            time_range=parse_time_range(request.time_range),
            log_levels=parse_log_levels(request.log_levels),
            components=request.components,
            event_types=request.event_types,
            user_ids=request.user_ids,
            ip_addresses=request.ip_addresses,
            size=request.size,
            from_=request.from_,
            sort_field=request.sort_field,
            sort_order=request.sort_order,
            aggregations=["level", "component", "event_type"] if request.include_aggregations else None
        )
        
        # Execute search
        results = await analyzer.search_logs(search_query)
        
        # Calculate query time
        query_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        
        return LogSearchResponse(
            total_hits=results.total_hits,
            logs=results.logs,
            aggregations=results.aggregations if request.include_aggregations else None,
            patterns=results.patterns if request.include_aggregations else None,
            anomalies=results.anomalies if request.include_aggregations else None,
            trends=results.trends if request.include_aggregations else None,
            statistics=results.statistics if request.include_aggregations else None,
            query_time_ms=query_time_ms,
            timestamp=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error searching logs: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@app.get("/search/security", response_model=SecurityAnalysisResponse)
async def analyze_security_events(
    time_range: str = Query(default="24h", description="Time range for analysis"),
    analyzer: LogAnalyzer = Depends(get_log_analyzer_dependency),
    token: str = Depends(verify_token)
):
    """
    Analyze security events and detect threats.
    
    Provides comprehensive security analysis including failed login attempts,
    suspicious IP addresses, privilege escalation attempts, and data exfiltration.
    """
    try:
        time_range_enum = parse_time_range(time_range)
        results = await analyzer.analyze_security_events(time_range_enum)
        
        return SecurityAnalysisResponse(
            **results,
            analysis_timestamp=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error analyzing security events: {e}")
        raise HTTPException(status_code=500, detail=f"Security analysis failed: {str(e)}")

@app.get("/search/performance", response_model=PerformanceAnalysisResponse)
async def analyze_performance_issues(
    time_range: str = Query(default="4h", description="Time range for analysis"),
    analyzer: LogAnalyzer = Depends(get_log_analyzer_dependency),
    token: str = Depends(verify_token)
):
    """
    Analyze performance issues and bottlenecks.
    
    Provides performance analysis including slow queries, resource utilization,
    SLA violations, and performance recommendations.
    """
    try:
        time_range_enum = parse_time_range(time_range)
        results = await analyzer.analyze_performance_issues(time_range_enum)
        
        return PerformanceAnalysisResponse(
            **results,
            analysis_timestamp=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error analyzing performance: {e}")
        raise HTTPException(status_code=500, detail=f"Performance analysis failed: {str(e)}")

@app.get("/search/errors", response_model=ErrorAnalysisResponse)
async def analyze_error_patterns(
    time_range: str = Query(default="24h", description="Time range for analysis"),
    analyzer: LogAnalyzer = Depends(get_log_analyzer_dependency),
    token: str = Depends(verify_token)
):
    """
    Analyze error patterns and root causes.
    
    Provides error analysis including error categorization, frequency analysis,
    root cause identification, and mitigation suggestions.
    """
    try:
        time_range_enum = parse_time_range(time_range)
        results = await analyzer.analyze_error_patterns(time_range_enum)
        
        return ErrorAnalysisResponse(
            **results,
            analysis_timestamp=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error analyzing errors: {e}")
        raise HTTPException(status_code=500, detail=f"Error analysis failed: {str(e)}")

@app.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard_data(
    time_range: str = Query(default="24h", description="Time range for dashboard data"),
    analyzer: LogAnalyzer = Depends(get_log_analyzer_dependency),
    token: str = Depends(verify_token)
):
    """
    Get comprehensive dashboard data.
    
    Provides overview statistics, critical events, performance metrics,
    and security analysis for dashboard visualization.
    """
    try:
        time_range_enum = parse_time_range(time_range)
        results = await analyzer.create_dashboard_data(time_range_enum)
        
        return DashboardResponse(**results)
        
    except Exception as e:
        logger.error(f"Error getting dashboard data: {e}")
        raise HTTPException(status_code=500, detail=f"Dashboard data failed: {str(e)}")

@app.get("/statistics")
async def get_log_statistics(
    time_range: str = Query(default="24h", description="Time range for statistics"),
    analyzer: LogAnalyzer = Depends(get_log_analyzer_dependency),
    token: str = Depends(verify_token)
):
    """
    Get log statistics and aggregations.
    
    Provides summary statistics about log volume, distribution by level,
    component, event type, and other key metrics.
    """
    try:
        search_query = LogSearchQuery(
            query="*",
            time_range=parse_time_range(time_range),
            size=0,  # Only aggregations, no individual logs
            aggregations=["level", "component", "event_type", "user_id"]
        )
        
        results = await analyzer.search_logs(search_query)
        
        return {
            "total_events": results.total_hits,
            "aggregations": results.aggregations,
            "statistics": results.statistics,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=f"Statistics failed: {str(e)}")

@app.get("/indices")
async def get_available_indices(
    analyzer: LogAnalyzer = Depends(get_log_analyzer_dependency),
    token: str = Depends(verify_token)
):
    """
    Get available log indices and their information.
    
    Returns information about available indices, their document counts,
    size, and health status.
    """
    try:
        # This would query Elasticsearch for index information
        indices_info = {
            "indices": [
                {
                    "name": "auriel-audit-logs-*",
                    "type": "audit",
                    "description": "Security audit logs"
                },
                {
                    "name": "auriel-application-logs-*",
                    "type": "application",
                    "description": "Application logs"
                },
                {
                    "name": "auriel-performance-metrics-*",
                    "type": "performance",
                    "description": "Performance metrics"
                },
                {
                    "name": "auriel-error-logs-*",
                    "type": "error",
                    "description": "Error logs"
                },
                {
                    "name": "auriel-security-alerts-*",
                    "type": "security",
                    "description": "Security alerts"
                }
            ],
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return indices_info
        
    except Exception as e:
        logger.error(f"Error getting indices: {e}")
        raise HTTPException(status_code=500, detail=f"Indices query failed: {str(e)}")

@app.get("/fields/{index_pattern}")
async def get_available_fields(
    index_pattern: str,
    analyzer: LogAnalyzer = Depends(get_log_analyzer_dependency),
    token: str = Depends(verify_token)
):
    """
    Get available fields for a given index pattern.
    
    Returns field names, types, and whether they are searchable/aggregatable.
    """
    try:
        # This would query Elasticsearch for field mappings
        common_fields = {
            "fields": [
                {"name": "@timestamp", "type": "date", "searchable": True, "aggregatable": True},
                {"name": "level", "type": "keyword", "searchable": True, "aggregatable": True},
                {"name": "message", "type": "text", "searchable": True, "aggregatable": False},
                {"name": "component", "type": "keyword", "searchable": True, "aggregatable": True},
                {"name": "event_type", "type": "keyword", "searchable": True, "aggregatable": True},
                {"name": "user_id", "type": "keyword", "searchable": True, "aggregatable": True},
                {"name": "ip_address", "type": "ip", "searchable": True, "aggregatable": True},
                {"name": "response_time", "type": "float", "searchable": True, "aggregatable": True},
                {"name": "severity", "type": "keyword", "searchable": True, "aggregatable": True}
            ],
            "index_pattern": index_pattern,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return common_fields
        
    except Exception as e:
        logger.error(f"Error getting fields: {e}")
        raise HTTPException(status_code=500, detail=f"Fields query failed: {str(e)}")

# Background tasks
@app.post("/background/analyze")
async def trigger_background_analysis(
    background_tasks: BackgroundTasks,
    time_range: str = Query(default="24h"),
    analysis_types: List[str] = Query(default=["security", "performance", "errors"]),
    token: str = Depends(verify_token)
):
    """
    Trigger background analysis tasks.
    
    Schedules comprehensive analysis tasks to run in the background
    and generate reports for specified time ranges and analysis types.
    """
    def run_background_analysis(time_range: str, analysis_types: List[str]):
        """Background analysis task"""
        logger.info(f"Starting background analysis for {time_range} with types: {analysis_types}")
        # Implementation would run comprehensive analysis and store results
        logger.info("Background analysis completed")
    
    background_tasks.add_task(run_background_analysis, time_range, analysis_types)
    
    return {
        "message": "Background analysis scheduled",
        "time_range": time_range,
        "analysis_types": analysis_types,
        "timestamp": datetime.utcnow().isoformat()
    }

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return {
        "error": exc.detail,
        "status_code": exc.status_code,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}")
    return {
        "error": "Internal server error",
        "status_code": 500,
        "timestamp": datetime.utcnow().isoformat()
    }

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting Log Search API")
    # Initialize log analyzer
    analyzer = get_log_analyzer()
    logger.info("Log Search API started successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Log Search API")

# Development server
def run_server():
    """Run the API server"""
    uvicorn.run(
        "src.core.logging.log_search_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    run_server()
"""
Data Quality Framework - Integration Module
Claude #4 - Data Quality Framework (Phase 9.2)

Comprehensive data quality framework providing validation rules, consistency checks,
referential integrity monitoring, and quality dashboards for the Auriel AI MVP.
"""

from .validation_rules import (
    get_validation_registry,
    get_validation_rules_for_table,
    get_critical_validation_rules,
    validate_schema_definition_completeness,
    ValidationSeverity,
    ValidationType,
    ValidationRule,
    ValidationSchema
)

from .consistency_checks import (
    get_consistency_orchestrator,
    run_consistency_checks,
    run_critical_consistency_checks,
    get_consistency_violation_summary,
    ConsistencyLevel,
    ConsistencyCheckType,
    ConsistencyViolation,
    ConsistencyCheckResult
)

from .referential_integrity import (
    get_integrity_registry,
    get_integrity_orchestrator,
    check_referential_integrity,
    check_table_integrity,
    get_table_dependency_order,
    get_integrity_violation_summary,
    IntegrityLevel,
    IntegrityViolationType,
    ReferenceDefinition,
    IntegrityViolation
)

from .monitoring_dashboard import (
    get_data_quality_dashboard,
    refresh_quality_dashboard,
    profile_dataset,
    get_quality_dashboard_summary,
    DataProfile,
    DataQualityMetric,
    DataQualityAlert,
    MetricType,
    AlertLevel
)

__version__ = "1.0.0"
__author__ = "Claude #4 - Quality & Deployment"

# Framework components
__all__ = [
    # Validation Rules
    "get_validation_registry",
    "get_validation_rules_for_table", 
    "get_critical_validation_rules",
    "validate_schema_definition_completeness",
    "ValidationSeverity",
    "ValidationType",
    "ValidationRule",
    "ValidationSchema",
    
    # Consistency Checks
    "get_consistency_orchestrator",
    "run_consistency_checks",
    "run_critical_consistency_checks", 
    "get_consistency_violation_summary",
    "ConsistencyLevel",
    "ConsistencyCheckType",
    "ConsistencyViolation",
    "ConsistencyCheckResult",
    
    # Referential Integrity
    "get_integrity_registry",
    "get_integrity_orchestrator",
    "check_referential_integrity",
    "check_table_integrity",
    "get_table_dependency_order",
    "get_integrity_violation_summary",
    "IntegrityLevel", 
    "IntegrityViolationType",
    "ReferenceDefinition",
    "IntegrityViolation",
    
    # Monitoring Dashboard
    "get_data_quality_dashboard",
    "refresh_quality_dashboard",
    "profile_dataset",
    "get_quality_dashboard_summary",
    "DataProfile",
    "DataQualityMetric", 
    "DataQualityAlert",
    "MetricType",
    "AlertLevel",
    
    # Integration Functions
    "initialize_data_quality_framework",
    "run_comprehensive_data_quality_check",
    "get_data_quality_health_report"
]


async def initialize_data_quality_framework():
    """
    Initialize the complete data quality framework.
    
    This function sets up all components of the data quality framework:
    - Validation rule registry
    - Consistency check orchestrator  
    - Referential integrity monitoring
    - Quality monitoring dashboard
    
    Returns:
        Dict[str, Any]: Initialization status and component information
    """
    try:
        # Initialize validation registry
        validation_registry = get_validation_registry()
        validation_completeness = validate_schema_definition_completeness()
        
        # Initialize consistency orchestrator
        consistency_orchestrator = get_consistency_orchestrator()
        
        # Initialize integrity orchestrator  
        integrity_orchestrator = get_integrity_orchestrator()
        table_dependency_order = get_table_dependency_order()
        
        # Initialize monitoring dashboard
        dashboard = get_data_quality_dashboard()
        dashboard_summary = get_quality_dashboard_summary()
        
        return {
            "status": "success",
            "timestamp": dashboard_summary["last_updated"],
            "components": {
                "validation_registry": {
                    "total_schemas": validation_completeness["total_schemas"],
                    "schema_coverage": validation_completeness["schema_coverage"],
                    "validation_completeness": validation_completeness["validation_completeness"]
                },
                "consistency_orchestrator": {
                    "total_checks": len(consistency_orchestrator.checks),
                    "check_types": list(set(check.check_type.value for check in consistency_orchestrator.checks))
                },
                "integrity_orchestrator": {
                    "total_references": len(integrity_orchestrator.registry.references),
                    "monitored_tables": len(table_dependency_order),
                    "dependency_order": table_dependency_order
                },
                "monitoring_dashboard": {
                    "total_metrics": dashboard_summary["total_metrics"],
                    "monitored_entities": dashboard_summary["monitored_entities"],
                    "active_alerts": dashboard_summary["active_alerts"]
                }
            },
            "framework_version": __version__,
            "ready": True
        }
        
    except Exception as e:
        return {
            "status": "error", 
            "error_message": str(e),
            "timestamp": None,
            "ready": False
        }


async def run_comprehensive_data_quality_check(data_context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run comprehensive data quality assessment across all framework components.
    
    Args:
        data_context: Dictionary containing all dataset tables as lists of dictionaries
        
    Returns:
        Dict[str, Any]: Comprehensive quality assessment results
    """
    try:
        import asyncio
        start_time = asyncio.get_event_loop().time()
        
        # Run all quality checks in parallel
        tasks = [
            run_consistency_checks(data_context),
            check_referential_integrity(data_context),
            refresh_quality_dashboard(data_context)
        ]
        
        consistency_results, integrity_results, dashboard_results = await asyncio.gather(*tasks)
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        # Calculate overall scores
        consistency_score = max(0, 100 - (consistency_results["total_violations"] * 5))
        integrity_score = max(0, 100 - (integrity_results["total_violations"] * 5))  
        
        # Extract dashboard quality scores
        overall_health = dashboard_results.get("overall_health", {})
        dashboard_score = overall_health.get("score", 0)
        
        # Calculate weighted overall score
        overall_score = (
            consistency_score * 0.3 +  
            integrity_score * 0.3 +
            dashboard_score * 0.4
        )
        
        # Determine overall status
        if overall_score >= 90:
            status = "excellent"
        elif overall_score >= 80:
            status = "good"  
        elif overall_score >= 70:
            status = "fair"
        elif overall_score >= 50:
            status = "poor"
        else:
            status = "critical"
        
        return {
            "overall_score": round(overall_score, 2),
            "overall_status": status,
            "execution_time_ms": execution_time,
            "timestamp": dashboard_results["refresh_timestamp"],
            "component_scores": {
                "consistency_score": consistency_score,
                "integrity_score": integrity_score, 
                "dashboard_score": dashboard_score
            },
            "detailed_results": {
                "consistency_results": consistency_results,
                "integrity_results": integrity_results,
                "dashboard_results": dashboard_results
            },
            "summary": {
                "total_entities_checked": len(data_context),
                "total_violations": consistency_results["total_violations"] + integrity_results["total_violations"],
                "critical_violations": len([
                    v for v in consistency_results.get("violations", []) if v.get("severity") == "critical"
                ]) + len([
                    v for v in integrity_results.get("violations", []) if v.get("severity") == "critical"  
                ]),
                "active_alerts": dashboard_results.get("overall_health", {}).get("active_alerts", 0)
            },
            "recommendations": dashboard_results.get("recommendations", [])
        }
        
    except Exception as e:
        return {
            "overall_score": 0,
            "overall_status": "error",
            "error_message": str(e),
            "timestamp": None,
            "execution_time_ms": 0
        }


def get_data_quality_health_report() -> Dict[str, Any]:
    """
    Get current data quality health status across all framework components.
    
    Returns:
        Dict[str, Any]: Health report with key metrics and status
    """
    try:
        # Get component summaries
        consistency_summary = get_consistency_violation_summary()
        integrity_summary = get_integrity_violation_summary()
        dashboard_summary = get_quality_dashboard_summary()
        
        # Calculate health indicators
        health_indicators = []
        
        # Consistency health
        consistency_violations = consistency_summary.get("total_violations", 0) if "message" not in consistency_summary else 0
        health_indicators.append({
            "component": "Consistency Checks",
            "status": "good" if consistency_violations == 0 else "warning" if consistency_violations < 10 else "critical",
            "violations": consistency_violations,
            "description": f"{consistency_violations} consistency violations detected"
        })
        
        # Integrity health  
        integrity_violations = integrity_summary.get("total_violations", 0) if "message" not in integrity_summary else 0
        health_indicators.append({
            "component": "Referential Integrity", 
            "status": "good" if integrity_violations == 0 else "warning" if integrity_violations < 5 else "critical",
            "violations": integrity_violations,
            "description": f"{integrity_violations} integrity violations detected"
        })
        
        # Dashboard health
        active_alerts = dashboard_summary.get("active_alerts", 0)
        critical_alerts = dashboard_summary.get("critical_alerts", 0)
        health_indicators.append({
            "component": "Quality Monitoring",
            "status": "good" if critical_alerts == 0 else "warning" if critical_alerts < 3 else "critical", 
            "violations": active_alerts,
            "description": f"{active_alerts} active alerts ({critical_alerts} critical)"
        })
        
        # Calculate overall health
        critical_components = len([h for h in health_indicators if h["status"] == "critical"])
        warning_components = len([h for h in health_indicators if h["status"] == "warning"])
        
        if critical_components > 0:
            overall_health = "critical"
        elif warning_components > 1:
            overall_health = "warning" 
        elif warning_components == 1:
            overall_health = "fair"
        else:
            overall_health = "excellent"
        
        return {
            "overall_health": overall_health,
            "timestamp": dashboard_summary["last_updated"],
            "framework_version": __version__,
            "health_indicators": health_indicators,
            "component_summaries": {
                "consistency": consistency_summary,
                "integrity": integrity_summary, 
                "dashboard": dashboard_summary
            },
            "quick_stats": {
                "monitored_entities": dashboard_summary.get("monitored_entities", 0),
                "total_violations": consistency_violations + integrity_violations,
                "active_alerts": active_alerts,
                "critical_alerts": critical_alerts,
                "average_quality_score": dashboard_summary.get("average_quality_score", 0)
            }
        }
        
    except Exception as e:
        return {
            "overall_health": "error",
            "error_message": str(e),
            "timestamp": None,
            "framework_version": __version__
        }
"""
Referential Integrity Framework (Phase 9.2.3)
Claude #4 - Data Quality Framework

Ensures referential integrity across all database relationships,
maintaining data consistency and preventing orphaned records.
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import json
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class IntegrityViolationType(Enum):
    """Types of referential integrity violations"""
    ORPHANED_RECORD = "orphaned_record"
    MISSING_REFERENCE = "missing_reference"
    CIRCULAR_REFERENCE = "circular_reference"
    CASCADE_VIOLATION = "cascade_violation"
    CONSTRAINT_VIOLATION = "constraint_violation"
    DEPENDENCY_VIOLATION = "dependency_violation"


class IntegrityLevel(Enum):
    """Integrity violation severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ReferenceDefinition:
    """Defines a foreign key relationship"""
    source_table: str
    source_column: str
    target_table: str
    target_column: str
    constraint_name: str
    cascade_on_delete: bool = False
    cascade_on_update: bool = False
    nullable: bool = False
    description: str = ""
    
    def __hash__(self):
        return hash((self.source_table, self.source_column, self.target_table, self.target_column))


@dataclass
class IntegrityViolation:
    """Represents a referential integrity violation"""
    violation_id: str
    violation_type: IntegrityViolationType
    severity: IntegrityLevel
    source_table: str
    source_record_id: str
    source_column: str
    target_table: str
    target_record_id: Optional[str]
    target_column: str
    constraint_name: str
    violation_details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    error_message: str = ""
    resolution_suggestion: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "violation_id": self.violation_id,
            "violation_type": self.violation_type.value,
            "severity": self.severity.value,
            "source_table": self.source_table,
            "source_record_id": self.source_record_id,
            "source_column": self.source_column,
            "target_table": self.target_table,
            "target_record_id": self.target_record_id,
            "target_column": self.target_column,
            "constraint_name": self.constraint_name,
            "violation_details": self.violation_details,
            "timestamp": self.timestamp.isoformat(),
            "error_message": self.error_message,
            "resolution_suggestion": self.resolution_suggestion
        }


@dataclass
class IntegrityCheckResult:
    """Result of referential integrity check"""
    check_name: str
    total_relationships_checked: int
    total_records_checked: int
    violations_found: int
    violations: List[IntegrityViolation] = field(default_factory=list)
    execution_time_ms: float = 0.0
    success: bool = True
    error_message: str = ""


class ReferentialIntegrityRegistry:
    """Registry of all foreign key relationships in the system"""
    
    def __init__(self):
        self.references: Set[ReferenceDefinition] = set()
        self._initialize_system_references()
    
    def _initialize_system_references(self):
        """Initialize all known foreign key relationships"""
        
        # Video Analysis Collections References
        self._add_video_analysis_references()
        
        # Pattern Recognition References
        self._add_pattern_recognition_references()
        
        # ML Model Management References
        self._add_ml_model_references()
        
        # User Feedback and Analytics References
        self._add_user_analytics_references()
        
        # Platform Optimization References
        self._add_platform_optimization_references()
        
        # Cross-system References
        self._add_cross_system_references()
    
    def _add_video_analysis_references(self):
        """Add video analysis foreign key relationships"""
        
        # video_segments -> videos
        self.add_reference(ReferenceDefinition(
            source_table="video_segments",
            source_column="video_id",
            target_table="videos",
            target_column="id",
            constraint_name="fk_video_segments_video_id",
            cascade_on_delete=True,
            description="Video segments belong to videos"
        ))
        
        # scene_analysis -> video_segments
        self.add_reference(ReferenceDefinition(
            source_table="scene_analysis",
            source_column="segment_id",
            target_table="video_segments",
            target_column="id",
            constraint_name="fk_scene_analysis_segment_id",
            cascade_on_delete=True,
            description="Scene analysis belongs to video segments"
        ))
        
        # audio_analysis -> videos
        self.add_reference(ReferenceDefinition(
            source_table="audio_analysis",
            source_column="video_id",
            target_table="videos",
            target_column="id",
            constraint_name="fk_audio_analysis_video_id",
            cascade_on_delete=True,
            description="Audio analysis belongs to videos"
        ))
        
        # audio_analysis -> video_segments (optional)
        self.add_reference(ReferenceDefinition(
            source_table="audio_analysis",
            source_column="segment_id",
            target_table="video_segments",
            target_column="id",
            constraint_name="fk_audio_analysis_segment_id",
            cascade_on_delete=True,
            nullable=True,
            description="Audio analysis can be segment-specific"
        ))
        
        # motion_analysis -> videos
        self.add_reference(ReferenceDefinition(
            source_table="motion_analysis",
            source_column="video_id",
            target_table="videos",
            target_column="id",
            constraint_name="fk_motion_analysis_video_id",
            cascade_on_delete=True,
            description="Motion analysis belongs to videos"
        ))
        
        # motion_analysis -> video_segments (optional)
        self.add_reference(ReferenceDefinition(
            source_table="motion_analysis",
            source_column="segment_id",
            target_table="video_segments",
            target_column="id",
            constraint_name="fk_motion_analysis_segment_id",
            cascade_on_delete=True,
            nullable=True,
            description="Motion analysis can be segment-specific"
        ))
        
        # content_moderation -> videos
        self.add_reference(ReferenceDefinition(
            source_table="content_moderation",
            source_column="video_id",
            target_table="videos",
            target_column="id",
            constraint_name="fk_content_moderation_video_id",
            cascade_on_delete=True,
            description="Content moderation belongs to videos"
        ))
    
    def _add_pattern_recognition_references(self):
        """Add pattern recognition foreign key relationships"""
        
        # pattern_detections -> videos
        self.add_reference(ReferenceDefinition(
            source_table="pattern_detections",
            source_column="video_id",
            target_table="videos",
            target_column="id",
            constraint_name="fk_pattern_detections_video_id",
            cascade_on_delete=True,
            description="Pattern detections belong to videos"
        ))
        
        # pattern_detections -> pattern_library
        self.add_reference(ReferenceDefinition(
            source_table="pattern_detections",
            source_column="pattern_id",
            target_table="pattern_library",
            target_column="id",
            constraint_name="fk_pattern_detections_pattern_id",
            cascade_on_delete=False,  # Keep detection history even if pattern is deleted
            description="Pattern detections reference pattern library"
        ))
        
        # pattern_learning -> pattern_library
        self.add_reference(ReferenceDefinition(
            source_table="pattern_learning",
            source_column="pattern_id",
            target_table="pattern_library",
            target_column="id",
            constraint_name="fk_pattern_learning_pattern_id",
            cascade_on_delete=True,
            description="Pattern learning belongs to patterns"
        ))
        
        # video_project_patterns -> video_projects
        self.add_reference(ReferenceDefinition(
            source_table="video_project_patterns",
            source_column="video_project_id",
            target_table="video_projects",
            target_column="id",
            constraint_name="fk_video_project_patterns_video_project_id",
            cascade_on_delete=True,
            description="Video project patterns belong to video projects"
        ))
        
        # video_project_patterns -> pattern_library
        self.add_reference(ReferenceDefinition(
            source_table="video_project_patterns",
            source_column="pattern_id",
            target_table="pattern_library",
            target_column="id",
            constraint_name="fk_video_project_patterns_pattern_id",
            cascade_on_delete=True,
            description="Video project patterns reference pattern library"
        ))
    
    def _add_ml_model_references(self):
        """Add ML model management foreign key relationships"""
        
        # model_versions -> ml_models
        self.add_reference(ReferenceDefinition(
            source_table="model_versions",
            source_column="model_id",
            target_table="ml_models",
            target_column="id",
            constraint_name="fk_model_versions_model_id",
            cascade_on_delete=True,
            description="Model versions belong to models"
        ))
        
        # model_deployments -> model_versions
        self.add_reference(ReferenceDefinition(
            source_table="model_deployments",
            source_column="version_id",
            target_table="model_versions",
            target_column="id",
            constraint_name="fk_model_deployments_version_id",
            cascade_on_delete=False,  # Keep deployment history
            description="Model deployments reference model versions"
        ))
        
        # model_experiments -> ml_models
        self.add_reference(ReferenceDefinition(
            source_table="model_experiments",
            source_column="model_id",
            target_table="ml_models",
            target_column="id",
            constraint_name="fk_model_experiments_model_id",
            cascade_on_delete=True,
            description="Model experiments belong to models"
        ))
        
        # model_inference_logs -> ml_models
        self.add_reference(ReferenceDefinition(
            source_table="model_inference_logs",
            source_column="model_id",
            target_table="ml_models",
            target_column="id",
            constraint_name="fk_model_inference_logs_model_id",
            cascade_on_delete=False,  # Keep inference history
            description="Model inference logs reference models"
        ))
        
        # model_feedback -> ml_models
        self.add_reference(ReferenceDefinition(
            source_table="model_feedback",
            source_column="model_id",
            target_table="ml_models",
            target_column="id",
            constraint_name="fk_model_feedback_model_id",
            cascade_on_delete=False,  # Keep feedback history
            description="Model feedback references models"
        ))
        
        # intelligence_system_models -> ml_models
        self.add_reference(ReferenceDefinition(
            source_table="intelligence_system_models",
            source_column="model_id",
            target_table="ml_models",
            target_column="id",
            constraint_name="fk_intelligence_system_models_model_id",
            cascade_on_delete=True,
            description="Intelligence system models reference ml_models"
        ))
    
    def _add_user_analytics_references(self):
        """Add user analytics foreign key relationships"""
        
        # user_analytics -> users
        self.add_reference(ReferenceDefinition(
            source_table="user_analytics",
            source_column="user_id",
            target_table="users",
            target_column="id",
            constraint_name="fk_user_analytics_user_id",
            cascade_on_delete=True,
            description="User analytics belong to users"
        ))
        
        # content_performance -> videos
        self.add_reference(ReferenceDefinition(
            source_table="content_performance",
            source_column="video_id",
            target_table="videos",
            target_column="id",
            constraint_name="fk_content_performance_video_id",
            cascade_on_delete=True,
            description="Content performance belongs to videos"
        ))
        
        # user_preferences -> users
        self.add_reference(ReferenceDefinition(
            source_table="user_preferences",
            source_column="user_id",
            target_table="users",
            target_column="id",
            constraint_name="fk_user_preferences_user_id",
            cascade_on_delete=True,
            description="User preferences belong to users"
        ))
        
        # user_teams -> users (created_by)
        self.add_reference(ReferenceDefinition(
            source_table="user_teams",
            source_column="created_by",
            target_table="users",
            target_column="id",
            constraint_name="fk_user_teams_created_by",
            cascade_on_delete=False,  # Keep team even if creator is deleted
            description="User teams have creators"
        ))
        
        # user_team_members -> user_teams
        self.add_reference(ReferenceDefinition(
            source_table="user_team_members",
            source_column="team_id",
            target_table="user_teams",
            target_column="id",
            constraint_name="fk_user_team_members_team_id",
            cascade_on_delete=True,
            description="User team members belong to teams"
        ))
        
        # user_team_members -> users
        self.add_reference(ReferenceDefinition(
            source_table="user_team_members",
            source_column="user_id",
            target_table="users",
            target_column="id",
            constraint_name="fk_user_team_members_user_id",
            cascade_on_delete=True,
            description="User team members reference users"
        ))
    
    def _add_platform_optimization_references(self):
        """Add platform optimization foreign key relationships"""
        
        # No direct foreign key references in these tables as they are more operational
        # But we can add logical references for data consistency
        pass
    
    def _add_cross_system_references(self):
        """Add cross-system references"""
        
        # videos -> users (if user_id exists)
        self.add_reference(ReferenceDefinition(
            source_table="videos",
            source_column="user_id",
            target_table="users",
            target_column="id",
            constraint_name="fk_videos_user_id",
            cascade_on_delete=False,  # Keep video even if user is deleted
            nullable=True,
            description="Videos can belong to users"
        ))
        
        # video_projects -> users
        self.add_reference(ReferenceDefinition(
            source_table="video_projects",
            source_column="user_id",
            target_table="users",
            target_column="id",
            constraint_name="fk_video_projects_user_id",
            cascade_on_delete=True,
            description="Video projects belong to users"
        ))
    
    def add_reference(self, reference: ReferenceDefinition):
        """Add a reference definition to the registry"""
        self.references.add(reference)
    
    def remove_reference(self, source_table: str, source_column: str, 
                        target_table: str, target_column: str):
        """Remove a reference definition"""
        to_remove = None
        for ref in self.references:
            if (ref.source_table == source_table and ref.source_column == source_column and
                ref.target_table == target_table and ref.target_column == target_column):
                to_remove = ref
                break
        
        if to_remove:
            self.references.remove(to_remove)
    
    def get_references_for_table(self, table_name: str) -> List[ReferenceDefinition]:
        """Get all references where table is the source"""
        return [ref for ref in self.references if ref.source_table == table_name]
    
    def get_references_to_table(self, table_name: str) -> List[ReferenceDefinition]:
        """Get all references where table is the target"""
        return [ref for ref in self.references if ref.target_table == table_name]
    
    def get_all_references(self) -> List[ReferenceDefinition]:
        """Get all reference definitions"""
        return list(self.references)
    
    def get_dependency_order(self) -> List[str]:
        """Get tables in dependency order (parents before children)"""
        # Build dependency graph
        graph = defaultdict(set)
        in_degree = defaultdict(int)
        all_tables = set()
        
        for ref in self.references:
            all_tables.add(ref.source_table)
            all_tables.add(ref.target_table)
            
            # Target depends on source (source must exist first)
            if ref.target_table != ref.source_table:  # Avoid self-references
                graph[ref.target_table].add(ref.source_table)
                in_degree[ref.source_table] += 1
        
        # Initialize in_degree for all tables
        for table in all_tables:
            if table not in in_degree:
                in_degree[table] = 0
        
        # Topological sort
        queue = deque([table for table in all_tables if in_degree[table] == 0])
        result = []
        
        while queue:
            table = queue.popleft()
            result.append(table)
            
            for dependent in graph[table]:
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)
        
        return result


class ReferentialIntegrityChecker:
    """Checks referential integrity across all defined relationships"""
    
    def __init__(self, registry: ReferentialIntegrityRegistry):
        self.registry = registry
        self.violation_history: List[IntegrityViolation] = []
    
    async def check_all_integrity(self, data_context: Dict[str, Any]) -> IntegrityCheckResult:
        """Check referential integrity for all registered relationships"""
        start_time = asyncio.get_event_loop().time()
        violations = []
        total_relationships = len(self.registry.references)
        total_records = 0
        
        for reference in self.registry.references:
            try:
                ref_violations, records_checked = await self._check_reference_integrity(
                    reference, data_context
                )
                violations.extend(ref_violations)
                total_records += records_checked
                
            except Exception as e:
                logger.error(f"Error checking reference {reference.constraint_name}: {e}")
                # Create error violation
                violations.append(IntegrityViolation(
                    violation_id=f"error_{reference.constraint_name}",
                    violation_type=IntegrityViolationType.CONSTRAINT_VIOLATION,
                    severity=IntegrityLevel.ERROR,
                    source_table=reference.source_table,
                    source_record_id="unknown",
                    source_column=reference.source_column,
                    target_table=reference.target_table,
                    target_record_id=None,
                    target_column=reference.target_column,
                    constraint_name=reference.constraint_name,
                    error_message=f"Error checking reference: {e}"
                ))
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        # Store violations in history
        self.violation_history.extend(violations)
        
        return IntegrityCheckResult(
            check_name="All Referential Integrity",
            total_relationships_checked=total_relationships,
            total_records_checked=total_records,
            violations_found=len(violations),
            violations=violations,
            execution_time_ms=execution_time
        )
    
    async def check_table_integrity(self, table_name: str, 
                                   data_context: Dict[str, Any]) -> IntegrityCheckResult:
        """Check referential integrity for a specific table"""
        start_time = asyncio.get_event_loop().time()
        violations = []
        total_records = 0
        
        # Get all references for this table
        references = self.registry.get_references_for_table(table_name)
        
        for reference in references:
            try:
                ref_violations, records_checked = await self._check_reference_integrity(
                    reference, data_context
                )
                violations.extend(ref_violations)
                total_records += records_checked
                
            except Exception as e:
                logger.error(f"Error checking reference {reference.constraint_name}: {e}")
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        return IntegrityCheckResult(
            check_name=f"{table_name} Referential Integrity",
            total_relationships_checked=len(references),
            total_records_checked=total_records,
            violations_found=len(violations),
            violations=violations,
            execution_time_ms=execution_time
        )
    
    async def _check_reference_integrity(self, reference: ReferenceDefinition,
                                       data_context: Dict[str, Any]) -> Tuple[List[IntegrityViolation], int]:
        """Check integrity for a specific reference"""
        violations = []
        
        source_data = data_context.get(reference.source_table, [])
        target_data = data_context.get(reference.target_table, [])
        
        # Build target lookup for efficiency
        target_lookup = {}
        for target_record in target_data:
            target_id = target_record.get(reference.target_column)
            if target_id:
                target_lookup[target_id] = target_record
        
        records_checked = len(source_data)
        
        for source_record in source_data:
            source_id = source_record.get("id", "unknown")
            foreign_key_value = source_record.get(reference.source_column)
            
            # Skip null values if nullable
            if foreign_key_value is None:
                if reference.nullable:
                    continue
                else:
                    violations.append(IntegrityViolation(
                        violation_id=f"{reference.constraint_name}_{source_id}_null",
                        violation_type=IntegrityViolationType.MISSING_REFERENCE,
                        severity=IntegrityLevel.ERROR,
                        source_table=reference.source_table,
                        source_record_id=source_id,
                        source_column=reference.source_column,
                        target_table=reference.target_table,
                        target_record_id=None,
                        target_column=reference.target_column,
                        constraint_name=reference.constraint_name,
                        error_message=f"Non-nullable foreign key {reference.source_column} is null",
                        resolution_suggestion=f"Set a valid {reference.target_table}.{reference.target_column} value or make the column nullable"
                    ))
                continue
            
            # Check if referenced record exists
            if foreign_key_value not in target_lookup:
                violations.append(IntegrityViolation(
                    violation_id=f"{reference.constraint_name}_{source_id}_orphan",
                    violation_type=IntegrityViolationType.ORPHANED_RECORD,
                    severity=IntegrityLevel.CRITICAL,
                    source_table=reference.source_table,
                    source_record_id=source_id,
                    source_column=reference.source_column,
                    target_table=reference.target_table,
                    target_record_id=foreign_key_value,
                    target_column=reference.target_column,
                    constraint_name=reference.constraint_name,
                    violation_details={
                        "missing_target_id": foreign_key_value,
                        "available_targets": len(target_lookup)
                    },
                    error_message=f"Referenced {reference.target_table}.{reference.target_column} '{foreign_key_value}' does not exist",
                    resolution_suggestion=f"Create the missing {reference.target_table} record or update the foreign key to a valid value"
                ))
        
        return violations, records_checked
    
    async def check_orphaned_records(self, data_context: Dict[str, Any]) -> List[IntegrityViolation]:
        """Find records that should be deleted due to cascade constraints"""
        violations = []
        
        for reference in self.registry.references:
            if not reference.cascade_on_delete:
                continue
                
            source_data = data_context.get(reference.source_table, [])
            target_data = data_context.get(reference.target_table, [])
            
            # Build target lookup
            target_lookup = {
                target_record.get(reference.target_column): target_record
                for target_record in target_data
                if target_record.get(reference.target_column) is not None
            }
            
            for source_record in source_data:
                foreign_key_value = source_record.get(reference.source_column)
                
                if foreign_key_value and foreign_key_value not in target_lookup:
                    violations.append(IntegrityViolation(
                        violation_id=f"{reference.constraint_name}_cascade_{source_record.get('id', 'unknown')}",
                        violation_type=IntegrityViolationType.CASCADE_VIOLATION,
                        severity=IntegrityLevel.WARNING,
                        source_table=reference.source_table,
                        source_record_id=source_record.get("id", "unknown"),
                        source_column=reference.source_column,
                        target_table=reference.target_table,
                        target_record_id=foreign_key_value,
                        target_column=reference.target_column,
                        constraint_name=reference.constraint_name,
                        error_message=f"Record should be cascade deleted due to missing parent",
                        resolution_suggestion=f"Delete this {reference.source_table} record or restore the missing {reference.target_table} record"
                    ))
        
        return violations
    
    async def detect_circular_references(self, data_context: Dict[str, Any]) -> List[IntegrityViolation]:
        """Detect circular reference patterns"""
        violations = []
        
        # Build dependency graph
        dependency_graph = defaultdict(set)
        
        for reference in self.registry.references:
            source_data = data_context.get(reference.source_table, [])
            
            for record in source_data:
                source_id = record.get("id")
                foreign_key_value = record.get(reference.source_column)
                
                if source_id and foreign_key_value:
                    # If source table = target table, this could be circular
                    if reference.source_table == reference.target_table:
                        dependency_graph[source_id].add(foreign_key_value)
        
        # Detect cycles using DFS
        for table_name, records in data_context.items():
            if any(ref.source_table == table_name and ref.target_table == table_name 
                   for ref in self.registry.references):
                
                visited = set()
                rec_stack = set()
                
                for record in records:
                    record_id = record.get("id")
                    if record_id and record_id not in visited:
                        cycle_path = self._dfs_detect_cycle(
                            record_id, dependency_graph, visited, rec_stack, []
                        )
                        
                        if cycle_path:
                            violations.append(IntegrityViolation(
                                violation_id=f"circular_ref_{table_name}_{record_id}",
                                violation_type=IntegrityViolationType.CIRCULAR_REFERENCE,
                                severity=IntegrityLevel.WARNING,
                                source_table=table_name,
                                source_record_id=record_id,
                                source_column="id",
                                target_table=table_name,
                                target_record_id=record_id,
                                target_column="id",
                                constraint_name=f"circular_ref_{table_name}",
                                violation_details={"cycle_path": cycle_path},
                                error_message=f"Circular reference detected in {table_name}",
                                resolution_suggestion="Break the circular reference by updating one of the foreign keys"
                            ))
        
        return violations
    
    def _dfs_detect_cycle(self, node: str, graph: Dict[str, Set[str]], 
                         visited: Set[str], rec_stack: Set[str], 
                         path: List[str]) -> Optional[List[str]]:
        """DFS to detect cycles in dependency graph"""
        visited.add(node)
        rec_stack.add(node)
        path.append(node)
        
        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                cycle_path = self._dfs_detect_cycle(neighbor, graph, visited, rec_stack, path.copy())
                if cycle_path:
                    return cycle_path
            elif neighbor in rec_stack:
                # Found cycle
                cycle_start = path.index(neighbor)
                return path[cycle_start:] + [neighbor]
        
        rec_stack.remove(node)
        return None
    
    def get_violation_summary(self) -> Dict[str, Any]:
        """Get summary of recent violations"""
        if not self.violation_history:
            return {"message": "No violations recorded"}
        
        recent_violations = self.violation_history[-1000:]  # Last 1000 violations
        
        # Group by type
        by_type = defaultdict(int)
        by_severity = defaultdict(int)
        by_table = defaultdict(int)
        
        for violation in recent_violations:
            by_type[violation.violation_type.value] += 1
            by_severity[violation.severity.value] += 1
            by_table[violation.source_table] += 1
        
        return {
            "total_violations": len(recent_violations),
            "by_type": dict(by_type),
            "by_severity": dict(by_severity),
            "by_table": dict(by_table),
            "most_recent": recent_violations[-5:] if recent_violations else []
        }


class IntegrityMaintenanceOrchestrator:
    """Orchestrates referential integrity maintenance operations"""
    
    def __init__(self):
        self.registry = ReferentialIntegrityRegistry()
        self.checker = ReferentialIntegrityChecker(self.registry)
        self.maintenance_history: List[Dict[str, Any]] = []
    
    async def perform_full_integrity_check(self, data_context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform comprehensive referential integrity check"""
        start_time = asyncio.get_event_loop().time()
        
        # Standard integrity check
        integrity_result = await self.checker.check_all_integrity(data_context)
        
        # Check for orphaned records
        orphaned_violations = await self.checker.check_orphaned_records(data_context)
        
        # Check for circular references
        circular_violations = await self.checker.detect_circular_references(data_context)
        
        # Combine all violations
        all_violations = (integrity_result.violations + 
                         orphaned_violations + 
                         circular_violations)
        
        execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        # Analyze violations
        violation_analysis = self._analyze_violations(all_violations)
        
        result = {
            "check_timestamp": datetime.now().isoformat(),
            "execution_time_ms": execution_time,
            "total_relationships_checked": integrity_result.total_relationships_checked,
            "total_records_checked": integrity_result.total_records_checked,
            "total_violations": len(all_violations),
            "standard_violations": len(integrity_result.violations),
            "orphaned_violations": len(orphaned_violations),
            "circular_violations": len(circular_violations),
            "violation_analysis": violation_analysis,
            "violations": [violation.to_dict() for violation in all_violations],
            "success": len(all_violations) == 0
        }
        
        # Store in history
        self.maintenance_history.append(result)
        
        return result
    
    async def check_table_dependencies(self, table_name: str, 
                                     data_context: Dict[str, Any]) -> Dict[str, Any]:
        """Check dependencies for a specific table"""
        
        # Get references from this table
        outbound_refs = self.registry.get_references_for_table(table_name)
        
        # Get references to this table
        inbound_refs = self.registry.get_references_to_table(table_name)
        
        # Check outbound integrity
        outbound_result = await self.checker.check_table_integrity(table_name, data_context)
        
        # Check inbound dependencies
        inbound_violations = []
        for ref in inbound_refs:
            ref_violations, _ = await self.checker._check_reference_integrity(ref, data_context)
            inbound_violations.extend(ref_violations)
        
        return {
            "table_name": table_name,
            "outbound_references": len(outbound_refs),
            "inbound_references": len(inbound_refs),
            "outbound_violations": len(outbound_result.violations),
            "inbound_violations": len(inbound_violations),
            "outbound_result": {
                "total_records_checked": outbound_result.total_records_checked,
                "violations": [v.to_dict() for v in outbound_result.violations]
            },
            "inbound_result": {
                "violations": [v.to_dict() for v in inbound_violations]
            },
            "dependency_info": {
                "depends_on": [ref.target_table for ref in outbound_refs],
                "depended_by": [ref.source_table for ref in inbound_refs]
            }
        }
    
    def get_table_dependency_order(self) -> List[str]:
        """Get recommended order for table operations based on dependencies"""
        return self.registry.get_dependency_order()
    
    def _analyze_violations(self, violations: List[IntegrityViolation]) -> Dict[str, Any]:
        """Analyze violations and provide insights"""
        if not violations:
            return {"message": "No violations to analyze"}
        
        by_type = defaultdict(int)
        by_severity = defaultdict(int)
        by_table = defaultdict(int)
        by_constraint = defaultdict(int)
        
        for violation in violations:
            by_type[violation.violation_type.value] += 1
            by_severity[violation.severity.value] += 1
            by_table[violation.source_table] += 1
            by_constraint[violation.constraint_name] += 1
        
        # Identify most problematic areas
        most_problematic_table = max(by_table.items(), key=lambda x: x[1])[0]
        most_problematic_constraint = max(by_constraint.items(), key=lambda x: x[1])[0]
        
        return {
            "by_type": dict(by_type),
            "by_severity": dict(by_severity),
            "by_table": dict(by_table),
            "by_constraint": dict(by_constraint),
            "most_problematic_table": most_problematic_table,
            "most_problematic_constraint": most_problematic_constraint,
            "critical_violations": len([v for v in violations if v.severity == IntegrityLevel.CRITICAL]),
            "recommendations": self._generate_recommendations(violations)
        }
    
    def _generate_recommendations(self, violations: List[IntegrityViolation]) -> List[str]:
        """Generate recommendations based on violations"""
        recommendations = []
        
        # Count by type
        type_counts = defaultdict(int)
        for violation in violations:
            type_counts[violation.violation_type] += 1
        
        if type_counts[IntegrityViolationType.ORPHANED_RECORD] > 0:
            recommendations.append(
                f"Found {type_counts[IntegrityViolationType.ORPHANED_RECORD]} orphaned records. "
                "Consider implementing cascade deletes or cleaning up orphaned data."
            )
        
        if type_counts[IntegrityViolationType.MISSING_REFERENCE] > 0:
            recommendations.append(
                f"Found {type_counts[IntegrityViolationType.MISSING_REFERENCE]} missing references. "
                "Ensure parent records exist before creating child records."
            )
        
        if type_counts[IntegrityViolationType.CIRCULAR_REFERENCE] > 0:
            recommendations.append(
                f"Found {type_counts[IntegrityViolationType.CIRCULAR_REFERENCE]} circular references. "
                "Review data model to eliminate circular dependencies."
            )
        
        if type_counts[IntegrityViolationType.CASCADE_VIOLATION] > 0:
            recommendations.append(
                f"Found {type_counts[IntegrityViolationType.CASCADE_VIOLATION]} cascade violations. "
                "Review cascade delete settings and clean up dependent records."
            )
        
        return recommendations
    
    def get_maintenance_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent maintenance history"""
        return self.maintenance_history[-limit:]


# Global instances
_integrity_registry = None
_integrity_orchestrator = None

def get_integrity_registry() -> ReferentialIntegrityRegistry:
    """Get global referential integrity registry"""
    global _integrity_registry
    if _integrity_registry is None:
        _integrity_registry = ReferentialIntegrityRegistry()
    return _integrity_registry

def get_integrity_orchestrator() -> IntegrityMaintenanceOrchestrator:
    """Get global integrity maintenance orchestrator"""
    global _integrity_orchestrator
    if _integrity_orchestrator is None:
        _integrity_orchestrator = IntegrityMaintenanceOrchestrator()
    return _integrity_orchestrator

# Convenience functions
async def check_referential_integrity(data_context: Dict[str, Any]) -> Dict[str, Any]:
    """Check referential integrity across all relationships"""
    orchestrator = get_integrity_orchestrator()
    return await orchestrator.perform_full_integrity_check(data_context)

async def check_table_integrity(table_name: str, data_context: Dict[str, Any]) -> Dict[str, Any]:
    """Check referential integrity for a specific table"""
    orchestrator = get_integrity_orchestrator()
    return await orchestrator.check_table_dependencies(table_name, data_context)

def get_table_dependency_order() -> List[str]:
    """Get recommended table operation order"""
    registry = get_integrity_registry()
    return registry.get_dependency_order()

def get_integrity_violation_summary() -> Dict[str, Any]:
    """Get summary of integrity violations"""
    orchestrator = get_integrity_orchestrator()
    return orchestrator.checker.get_violation_summary()
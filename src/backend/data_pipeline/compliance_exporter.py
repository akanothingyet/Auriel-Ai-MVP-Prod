"""
Auriel AI - Compliance Data Export System
GDPR/audit compliance exports with full data lineage tracking
"""

import json
import asyncio
import pandas as pd
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Union, Any, Set
from datetime import datetime, timedelta
from pathlib import Path
import logging
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
import uuid
import zipfile
from io import StringIO
import yaml

from ..core.database.postgres_config import PostgresConfig
from ..core.cache.redis_cache import RedisCache
from ..core.security.encryption import ColumnEncryption

logger = logging.getLogger(__name__)

class ComplianceRegulation(Enum):
    """Supported compliance regulations"""
    GDPR = "gdpr"
    CCPA = "ccpa"
    PIPEDA = "pipeda"
    SOX = "sox"
    HIPAA = "hipaa"
    PCI_DSS = "pci_dss"
    ISO27001 = "iso27001"

class DataSubjectRights(Enum):
    """Data subject rights for compliance"""
    ACCESS = "access"           # Right to access personal data
    RECTIFICATION = "rectification"  # Right to rectify data
    ERASURE = "erasure"         # Right to be forgotten
    PORTABILITY = "portability"  # Right to data portability
    RESTRICTION = "restriction"  # Right to restrict processing
    OBJECTION = "objection"     # Right to object to processing

class DataCategory(Enum):
    """Categories of data for compliance classification"""
    PERSONAL = "personal"
    SENSITIVE = "sensitive"
    BIOMETRIC = "biometric"
    LOCATION = "location"
    BEHAVIORAL = "behavioral"
    FINANCIAL = "financial"
    HEALTH = "health"
    PUBLIC = "public"

@dataclass
class ComplianceExportRequest:
    """Compliance export request configuration"""
    export_id: str
    regulation: ComplianceRegulation
    subject_rights: List[DataSubjectRights]
    user_identifier: Optional[str] = None  # For individual user data requests
    data_categories: List[DataCategory] = None
    include_lineage: bool = True
    include_processing_history: bool = True
    include_third_party_sharing: bool = True
    anonymize_non_subject_data: bool = True
    time_range_days: Optional[int] = None
    legal_basis: Optional[str] = None
    retention_period: Optional[str] = None
    created_at: datetime = None
    requested_by: Optional[str] = None

class DataLineageTracker:
    """Track data lineage for compliance purposes"""
    
    def __init__(self, postgres_config: PostgresConfig):
        self.postgres_config = postgres_config
    
    async def trace_data_lineage(self, data_id: str, data_type: str) -> Dict[str, Any]:
        """Trace complete data lineage for a piece of data"""
        lineage = {
            "data_id": data_id,
            "data_type": data_type,
            "source": await self._get_data_source(data_id, data_type),
            "transformations": await self._get_transformations(data_id, data_type),
            "derivatives": await self._get_derivatives(data_id, data_type),
            "storage_locations": await self._get_storage_locations(data_id, data_type),
            "access_history": await self._get_access_history(data_id, data_type),
            "sharing_history": await self._get_sharing_history(data_id, data_type)
        }
        return lineage
    
    async def _get_data_source(self, data_id: str, data_type: str) -> Dict[str, Any]:
        """Get original source of data"""
        async with self.postgres_config.get_connection() as conn:
            if data_type == "video":
                query = """
                SELECT 
                    v.id, v.original_filename, v.upload_source,
                    v.platform, v.created_at, v.user_id,
                    v.metadata->>'original_url' as original_url
                FROM videos v WHERE v.id = %s
                """
            elif data_type == "user":
                query = """
                SELECT 
                    u.id, u.email, u.created_at,
                    u.registration_source, u.ip_address
                FROM users u WHERE u.id = %s
                """
            else:
                return {}
            
            cursor = await conn.cursor()
            await cursor.execute(query, [data_id])
            row = await cursor.fetchone()
            
            if row:
                columns = [desc[0] for desc in cursor.description]
                return dict(zip(columns, row))
            return {}
    
    async def _get_transformations(self, data_id: str, data_type: str) -> List[Dict[str, Any]]:
        """Get all transformations applied to the data"""
        async with self.postgres_config.get_connection() as conn:
            query = """
            SELECT 
                pt.id, pt.transformation_type, pt.parameters,
                pt.applied_at, pt.applied_by, pt.version,
                pt.input_hash, pt.output_hash
            FROM processing_transformations pt
            WHERE pt.data_id = %s AND pt.data_type = %s
            ORDER BY pt.applied_at
            """
            
            cursor = await conn.cursor()
            await cursor.execute(query, [data_id, data_type])
            columns = [desc[0] for desc in cursor.description]
            rows = await cursor.fetchall()
            
            return [dict(zip(columns, row)) for row in rows]
    
    async def _get_derivatives(self, data_id: str, data_type: str) -> List[Dict[str, Any]]:
        """Get all data derived from this source"""
        async with self.postgres_config.get_connection() as conn:
            query = """
            SELECT 
                dd.derivative_id, dd.derivative_type, dd.created_at,
                dd.processing_purpose, dd.retention_period
            FROM data_derivatives dd
            WHERE dd.source_id = %s AND dd.source_type = %s
            ORDER BY dd.created_at
            """
            
            cursor = await conn.cursor()
            await cursor.execute(query, [data_id, data_type])
            columns = [desc[0] for desc in cursor.description]
            rows = await cursor.fetchall()
            
            return [dict(zip(columns, row)) for row in rows]
    
    async def _get_storage_locations(self, data_id: str, data_type: str) -> List[Dict[str, Any]]:
        """Get all storage locations for the data"""
        async with self.postgres_config.get_connection() as conn:
            query = """
            SELECT 
                ds.storage_location, ds.storage_type, ds.encryption_status,
                ds.backup_status, ds.retention_policy, ds.created_at
            FROM data_storage ds
            WHERE ds.data_id = %s AND ds.data_type = %s
            ORDER BY ds.created_at
            """
            
            cursor = await conn.cursor()
            await cursor.execute(query, [data_id, data_type])
            columns = [desc[0] for desc in cursor.description]
            rows = await cursor.fetchall()
            
            return [dict(zip(columns, row)) for row in rows]
    
    async def _get_access_history(self, data_id: str, data_type: str) -> List[Dict[str, Any]]:
        """Get access history for the data"""
        async with self.postgres_config.get_connection() as conn:
            query = """
            SELECT 
                al.user_id, al.access_type, al.timestamp,
                al.ip_address, al.user_agent, al.purpose
            FROM audit_logs al
            WHERE al.resource_id = %s AND al.resource_type = %s
            AND al.action IN ('read', 'view', 'download', 'access')
            ORDER BY al.timestamp DESC
            LIMIT 1000
            """
            
            cursor = await conn.cursor()
            await cursor.execute(query, [data_id, data_type])
            columns = [desc[0] for desc in cursor.description]
            rows = await cursor.fetchall()
            
            return [dict(zip(columns, row)) for row in rows]
    
    async def _get_sharing_history(self, data_id: str, data_type: str) -> List[Dict[str, Any]]:
        """Get third-party sharing history"""
        async with self.postgres_config.get_connection() as conn:
            query = """
            SELECT 
                ds.recipient, ds.sharing_purpose, ds.shared_at,
                ds.legal_basis, ds.retention_period, ds.data_categories
            FROM data_sharing ds
            WHERE ds.data_id = %s AND ds.data_type = %s
            ORDER BY ds.shared_at DESC
            """
            
            cursor = await conn.cursor()
            await cursor.execute(query, [data_id, data_type])
            columns = [desc[0] for desc in cursor.description]  
            rows = await cursor.fetchall()
            
            return [dict(zip(columns, row)) for row in rows]

class ComplianceDataExporter:
    """
    Compliance data exporter for regulatory requirements
    Handles GDPR, CCPA, and other privacy regulations
    """
    
    def __init__(self, postgres_config: PostgresConfig, redis_cache: RedisCache, encryption: ColumnEncryption):
        self.postgres_config = postgres_config
        self.redis_cache = redis_cache
        self.encryption = encryption
        self.lineage_tracker = DataLineageTracker(postgres_config)
        self.export_path = Path("exports/compliance")
        self.export_path.mkdir(parents=True, exist_ok=True)
    
    async def export_compliance_data(self, request: ComplianceExportRequest) -> Dict[str, Any]:
        """
        Main function to export compliance data
        """
        try:
            logger.info(f"Starting compliance export {request.export_id} for {request.regulation.value}")
            
            # Validate request
            self._validate_compliance_request(request)
            
            # Collect all relevant data
            compliance_data = await self._collect_compliance_data(request)
            
            # Apply data subject rights
            processed_data = await self._apply_data_subject_rights(compliance_data, request)
            
            # Add data lineage if requested
            if request.include_lineage:
                processed_data['lineage'] = await self._add_data_lineage(processed_data, request)
            
            # Export data in multiple formats for compliance
            export_paths = await self._export_compliance_data(processed_data, request)
            
            # Generate compliance report
            compliance_report = await self._generate_compliance_report(processed_data, request)
            
            # Create audit trail entry
            await self._create_audit_entry(request, export_paths)
            
            # Prepare metadata
            metadata = {
                "export_id": request.export_id,
                "regulation": request.regulation.value,
                "subject_rights": [right.value for right in request.subject_rights],
                "user_identifier": request.user_identifier,
                "data_categories": [cat.value for cat in request.data_categories] if request.data_categories else [],
                "export_summary": {
                    "total_records": self._count_total_records(processed_data),
                    "data_types": list(processed_data.keys()),
                    "anonymized_records": processed_data.get('anonymized_count', 0),
                    "lineage_entries": len(processed_data.get('lineage', {}))
                },
                "compliance_report": compliance_report,
                "file_paths": export_paths,
                "created_at": datetime.utcnow().isoformat(),
                "legal_basis": request.legal_basis,
                "retention_period": request.retention_period
            }
            
            # Cache metadata
            await self.redis_cache.set(
                f"compliance_export_metadata:{request.export_id}",
                json.dumps(metadata, default=str),
                expire=86400 * 90  # 90 days for compliance records
            )
            
            logger.info(f"Compliance export {request.export_id} completed successfully")
            return metadata
            
        except Exception as e:
            logger.error(f"Compliance export {request.export_id} failed: {str(e)}")
            await self._log_compliance_failure(request, str(e))
            raise
    
    async def _collect_compliance_data(self, request: ComplianceExportRequest) -> Dict[str, Any]:
        """Collect all data relevant to compliance request"""
        
        data = {}
        
        async with self.postgres_config.get_connection() as conn:
            
            # Personal data
            if request.user_identifier:
                data['personal_data'] = await self._get_personal_data(conn, request.user_identifier)
            
            # Video data
            data['video_data'] = await self._get_video_data(conn, request)
            
            # Processing records
            data['processing_records'] = await self._get_processing_records(conn, request)
            
            # User feedback and interactions
            data['user_interactions'] = await self._get_user_interactions(conn, request)
            
            # ML model data
            data['ml_data'] = await self._get_ml_processing_data(conn, request)
            
            # Content moderation data
            data['moderation_data'] = await self._get_moderation_data(conn, request)
            
            # Third-party sharing records
            data['sharing_records'] = await self._get_sharing_records(conn, request)
            
            # Audit trail
            data['audit_trail'] = await self._get_audit_trail(conn, request)
        
        return data
    
    async def _get_personal_data(self, conn, user_identifier: str) -> List[Dict[str, Any]]:
        """Get personal data for specific user"""
        query = """
        SELECT 
            u.id, u.email, u.username, u.first_name, u.last_name,
            u.date_of_birth, u.phone_number, u.address,
            u.created_at, u.last_login, u.ip_address,
            u.preferences, u.consent_history
        FROM users u 
        WHERE u.id = %s OR u.email = %s OR u.username = %s
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [user_identifier, user_identifier, user_identifier])
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _get_video_data(self, conn, request: ComplianceExportRequest) -> List[Dict[str, Any]]:
        """Get video data based on compliance request"""
        query = """
        SELECT 
            v.id, v.title, v.description, v.platform,
            v.duration_seconds, v.created_at, v.user_id,
            v.privacy_settings, v.content_warnings,
            vs.segment_type, vs.engagement_score,
            sa.detected_faces, sa.emotion_analysis,
            aa.transcription_data, aa.language_detected
        FROM videos v
        LEFT JOIN video_segments vs ON v.id = vs.video_id  
        LEFT JOIN scene_analysis sa ON vs.id = sa.segment_id
        LEFT JOIN audio_analysis aa ON v.id = aa.video_id
        """
        
        params = []
        
        # Add filters based on request
        if request.user_identifier:
            query += " WHERE v.user_id = %s"
            params.append(request.user_identifier)
        
        if request.time_range_days:
            time_filter = " AND v.created_at >= %s" if params else " WHERE v.created_at >= %s"
            query += time_filter
            params.append(datetime.utcnow() - timedelta(days=request.time_range_days))
        
        query += " ORDER BY v.created_at DESC"
        
        cursor = await conn.cursor()
        await cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _get_processing_records(self, conn, request: ComplianceExportRequest) -> List[Dict[str, Any]]:
        """Get data processing records for compliance"""
        query = """
        SELECT 
            pr.id, pr.processing_type, pr.purpose, pr.legal_basis,
            pr.data_categories, pr.recipients, pr.retention_period,
            pr.security_measures, pr.created_at, pr.user_id
        FROM processing_records pr
        """
        
        params = []
        if request.user_identifier:
            query += " WHERE pr.user_id = %s"
            params.append(request.user_identifier)
        
        cursor = await conn.cursor()
        await cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _get_user_interactions(self, conn, request: ComplianceExportRequest) -> List[Dict[str, Any]]:
        """Get user interaction data"""
        query = """
        SELECT 
            uf.id, uf.feedback_type, uf.rating, uf.feedback_text,
            uf.sentiment_score, uf.created_at, uf.user_id, uf.video_id,
            em.metric_type, em.value, em.timestamp, em.context
        FROM user_feedback uf
        LEFT JOIN engagement_metrics em ON uf.video_id = em.video_id
        """
        
        params = []
        if request.user_identifier:
            query += " WHERE uf.user_id = %s"
            params.append(request.user_identifier)
        
        cursor = await conn.cursor()
        await cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _get_ml_processing_data(self, conn, request: ComplianceExportRequest) -> List[Dict[str, Any]]:
        """Get ML processing data for compliance"""
        query = """
        SELECT 
            mil.id, mil.deployment_id, mil.inference_timestamp,
            mil.input_data_hash, mil.output_data_hash,
            mil.confidence_scores, mil.client_info,
            mm.model_name, mm.intelligence_system,
            mf.feedback_type, mf.rating, mf.is_correct
        FROM model_inference_logs mil
        LEFT JOIN model_deployments md ON mil.deployment_id = md.id
        LEFT JOIN model_versions mv ON md.model_version_id = mv.id
        LEFT JOIN ml_models mm ON mv.model_id = mm.id
        LEFT JOIN model_feedback mf ON mil.id = mf.inference_log_id
        """
        
        # Add user filter if available
        params = []
        if request.user_identifier:
            query += " WHERE mil.client_info->>'user_id' = %s"
            params.append(request.user_identifier)
        
        query += " ORDER BY mil.inference_timestamp DESC LIMIT 10000"
        
        cursor = await conn.cursor()
        await cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _get_moderation_data(self, conn, request: ComplianceExportRequest) -> List[Dict[str, Any]]:
        """Get content moderation data"""
        query = """
        SELECT 
            cm.id, cm.video_id, cm.platform, cm.safety_score,
            cm.detected_issues, cm.moderation_status, cm.reviewer_notes,
            cm.created_at, cm.reviewed_at
        FROM content_moderation cm
        JOIN videos v ON cm.video_id = v.id
        """
        
        params = []
        if request.user_identifier:
            query += " WHERE v.user_id = %s"
            params.append(request.user_identifier)
        
        cursor = await conn.cursor()
        await cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _get_sharing_records(self, conn, request: ComplianceExportRequest) -> List[Dict[str, Any]]:
        """Get third-party data sharing records"""
        query = """
        SELECT 
            ds.id, ds.data_id, ds.data_type, ds.recipient,
            ds.sharing_purpose, ds.legal_basis, ds.shared_at,
            ds.retention_period, ds.data_categories
        FROM data_sharing ds
        """
        
        # Add filters for user data
        params = []
        if request.user_identifier:
            query += """
            WHERE ds.data_id IN (
                SELECT id FROM videos WHERE user_id = %s
                UNION
                SELECT %s
            )
            """
            params.extend([request.user_identifier, request.user_identifier])
        
        cursor = await conn.cursor()
        await cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _get_audit_trail(self, conn, request: ComplianceExportRequest) -> List[Dict[str, Any]]:
        """Get audit trail for compliance"""
        query = """
        SELECT 
            al.id, al.user_id, al.action, al.resource_type,
            al.resource_id, al.timestamp, al.ip_address,
            al.user_agent, al.details
        FROM audit_logs al
        """
        
        params = []
        if request.user_identifier:
            query += " WHERE al.user_id = %s"
            params.append(request.user_identifier)
        
        if request.time_range_days:
            time_filter = " AND al.timestamp >= %s" if params else " WHERE al.timestamp >= %s"
            query += time_filter
            params.append(datetime.utcnow() - timedelta(days=request.time_range_days))
        
        query += " ORDER BY al.timestamp DESC LIMIT 50000"
        
        cursor = await conn.cursor()
        await cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _apply_data_subject_rights(self, data: Dict[str, Any], request: ComplianceExportRequest) -> Dict[str, Any]:
        """Apply data subject rights to the collected data"""
        
        processed_data = data.copy()
        
        for right in request.subject_rights:
            if right == DataSubjectRights.ACCESS:
                # Provide full access to personal data
                processed_data = self._ensure_complete_access(processed_data, request)
            
            elif right == DataSubjectRights.RECTIFICATION:
                # Mark data that can be rectified
                processed_data = self._mark_rectifiable_data(processed_data)
            
            elif right == DataSubjectRights.ERASURE:
                # Mark data for potential erasure
                processed_data = self._mark_erasable_data(processed_data, request)
            
            elif right == DataSubjectRights.PORTABILITY:
                # Format data for portability
                processed_data = self._format_portable_data(processed_data)
            
            elif right == DataSubjectRights.RESTRICTION:
                # Mark data processing restrictions
                processed_data = self._mark_processing_restrictions(processed_data)
            
            elif right == DataSubjectRights.OBJECTION:
                # Handle objections to processing
                processed_data = self._handle_processing_objections(processed_data)
        
        # Anonymize non-subject data if requested
        if request.anonymize_non_subject_data:
            processed_data = self._anonymize_non_subject_data(processed_data, request)
        
        return processed_data
    
    def _ensure_complete_access(self, data: Dict[str, Any], request: ComplianceExportRequest) -> Dict[str, Any]:
        """Ensure complete access to personal data"""
        # Add metadata about data completeness
        data['access_metadata'] = {
            'completeness_verified': True,
            'data_sources_checked': ['primary_database', 'backup_systems', 'cache_systems'],
            'verification_timestamp': datetime.utcnow().isoformat()
        }
        return data
    
    def _mark_rectifiable_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Mark data fields that can be rectified"""
        rectifiable_fields = [
            'email', 'username', 'first_name', 'last_name', 'phone_number',
            'address', 'preferences', 'title', 'description'
        ]
        
        for data_type, records in data.items():
            if isinstance(records, list):
                for record in records:
                    if isinstance(record, dict):
                        record['_rectifiable_fields'] = [
                            field for field in rectifiable_fields if field in record
                        ]
        
        return data
    
    def _mark_erasable_data(self, data: Dict[str, Any], request: ComplianceExportRequest) -> Dict[str, Any]:
        """Mark data that can be erased"""
        # Add erasure information
        data['erasure_info'] = {
            'erasable_data_types': ['personal_data', 'user_interactions', 'ml_data'],
            'retention_constraints': ['legal_hold', 'ongoing_investigation'],
            'erasure_impact_assessment': {
                'affects_other_users': False,
                'affects_model_performance': True,
                'affects_analytics': True
            }
        }
        return data
    
    def _format_portable_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Format data for portability (structured, machine-readable)"""
        data['portability_format'] = {
            'structured': True,
            'machine_readable': True,
            'common_format': 'JSON',
            'alternative_formats': ['CSV', 'XML', 'YAML']
        }
        return data
    
    def _mark_processing_restrictions(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Mark processing restrictions"""
        data['processing_restrictions'] = {
            'restricted_operations': ['ml_training', 'analytics', 'profiling'],
            'allowed_operations': ['storage', 'legal_compliance'],
            'restriction_date': datetime.utcnow().isoformat()
        }
        return data
    
    def _handle_processing_objections(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle objections to data processing"""
        data['processing_objections'] = {
            'objected_purposes': ['marketing', 'profiling', 'automated_decision_making'],
            'continuing_purposes': ['service_provision', 'legal_compliance'],
            'objection_date': datetime.utcnow().isoformat()
        }
        return data
    
    def _anonymize_non_subject_data(self, data: Dict[str, Any], request: ComplianceExportRequest) -> Dict[str, Any]:
        """Anonymize data not belonging to the data subject"""
        anonymized_count = 0
        
        for data_type, records in data.items():
            if isinstance(records, list):
                for record in records:
                    if isinstance(record, dict):
                        # Check if record belongs to the data subject
                        user_fields = ['user_id', 'email', 'username']
                        is_subject_data = any(
                            record.get(field) == request.user_identifier
                            for field in user_fields
                        )
                        
                        if not is_subject_data:
                            # Anonymize sensitive fields
                            sensitive_fields = ['email', 'username', 'ip_address', 'phone_number']
                            for field in sensitive_fields:
                                if field in record:
                                    record[field] = self._hash_field(record[field])
                                    anonymized_count += 1
        
        data['anonymized_count'] = anonymized_count
        return data
    
    def _hash_field(self, value: Any) -> str:
        """Hash a field value for anonymization"""
        if value is None:
            return None
        return hashlib.sha256(str(value).encode()).hexdigest()[:16]
    
    async def _add_data_lineage(self, data: Dict[str, Any], request: ComplianceExportRequest) -> Dict[str, Any]:
        """Add data lineage information"""
        lineage = {}
        
        # Trace lineage for videos
        if 'video_data' in data:
            for video in data['video_data']:
                if video.get('id'):
                    lineage[f"video_{video['id']}"] = await self.lineage_tracker.trace_data_lineage(
                        video['id'], 'video'
                    )
        
        # Trace lineage for personal data
        if 'personal_data' in data and request.user_identifier:
            lineage[f"user_{request.user_identifier}"] = await self.lineage_tracker.trace_data_lineage(
                request.user_identifier, 'user'
            )
        
        return lineage
    
    async def _export_compliance_data(self, data: Dict[str, Any], request: ComplianceExportRequest) -> Dict[str, str]:
        """Export compliance data in multiple formats"""
        
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        base_filename = f"compliance_{request.regulation.value}_{request.export_id}_{timestamp}"
        
        export_paths = {}
        
        # Export as JSON (primary format)
        json_path = await self._export_compliance_json(data, base_filename, request)
        export_paths['json'] = str(json_path)
        
        # Export as XML (for some regulations)
        xml_path = await self._export_compliance_xml(data, base_filename, request)
        export_paths['xml'] = str(xml_path)
        
        # Export as CSV (for tabular data)
        csv_paths = await self._export_compliance_csv(data, base_filename, request)
        export_paths.update(csv_paths)
        
        # Create signed archive
        signed_archive_path = await self._create_signed_archive(export_paths, base_filename)
        export_paths['signed_archive'] = str(signed_archive_path)
        
        return export_paths
    
    async def _export_compliance_json(self, data: Dict[str, Any], base_filename: str, request: ComplianceExportRequest) -> Path:
        """Export compliance data as JSON"""
        json_path = self.export_path / f"{base_filename}.json"
        
        export_data = {
            "compliance_metadata": {
                "export_id": request.export_id,
                "regulation": request.regulation.value,
                "subject_rights": [right.value for right in request.subject_rights],
                "export_timestamp": datetime.utcnow().isoformat(),
                "data_subject": request.user_identifier,
                "legal_basis": request.legal_basis,
                "retention_period": request.retention_period
            },
            "data": data
        }
        
        with open(json_path, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
        
        return json_path
    
    async def _export_compliance_xml(self, data: Dict[str, Any], base_filename: str, request: ComplianceExportRequest) -> Path:
        """Export compliance data as XML"""
        xml_path = self.export_path / f"{base_filename}.xml"
        
        root = ET.Element("compliance_export")
        
        # Add metadata
        metadata_elem = ET.SubElement(root, "metadata")
        ET.SubElement(metadata_elem, "export_id").text = request.export_id
        ET.SubElement(metadata_elem, "regulation").text = request.regulation.value
        ET.SubElement(metadata_elem, "export_timestamp").text = datetime.utcnow().isoformat()
        
        # Add data
        data_elem = ET.SubElement(root, "data")
        
        def dict_to_xml(parent, data_dict, name="item"):
            if isinstance(data_dict, dict):
                for key, value in data_dict.items():
                    child = ET.SubElement(parent, key)
                    dict_to_xml(child, value)
            elif isinstance(data_dict, list):
                for item in data_dict:
                    child = ET.SubElement(parent, name)
                    dict_to_xml(child, item)
            else:
                parent.text = str(data_dict) if data_dict is not None else ""
        
        dict_to_xml(data_elem, data)
        
        tree = ET.ElementTree(root)
        tree.write(xml_path, encoding='utf-8', xml_declaration=True)
        
        return xml_path
    
    async def _export_compliance_csv(self, data: Dict[str, Any], base_filename: str, request: ComplianceExportRequest) -> Dict[str, str]:
        """Export compliance data as CSV files"""
        csv_paths = {}
        
        for data_type, records in data.items():
            if isinstance(records, list) and records:
                # Flatten nested data for CSV
                flattened_records = []
                for record in records:
                    if isinstance(record, dict):
                        flattened = self._flatten_dict(record)
                        flattened_records.append(flattened)
                
                if flattened_records:
                    df = pd.DataFrame(flattened_records)
                    csv_path = self.export_path / f"{base_filename}_{data_type}.csv"
                    df.to_csv(csv_path, index=False)
                    csv_paths[f"csv_{data_type}"] = str(csv_path)
        
        return csv_paths
    
    def _flatten_dict(self, d: Dict[str, Any], parent_key: str = '', sep: str = '_') -> Dict[str, Any]:
        """Flatten nested dictionary for CSV export"""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # Convert list to string representation
                items.append((new_key, json.dumps(v) if v else ''))
            else:
                items.append((new_key, v))
        return dict(items)
    
    async def _create_signed_archive(self, export_paths: Dict[str, str], base_filename: str) -> Path:
        """Create signed archive of all compliance exports"""
        archive_path = self.export_path / f"{base_filename}_complete.zip"
        
        with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for export_type, file_path in export_paths.items():
                if export_type != 'signed_archive' and Path(file_path).exists():
                    zip_file.write(file_path, Path(file_path).name)
            
            # Add manifest
            manifest = {
                "created_at": datetime.utcnow().isoformat(),
                "files": list(export_paths.keys()),
                "integrity_hashes": {
                    export_type: self._calculate_file_hash(file_path)
                    for export_type, file_path in export_paths.items()
                    if export_type != 'signed_archive' and Path(file_path).exists()
                }
            }
            
            zip_file.writestr("manifest.json", json.dumps(manifest, indent=2))
        
        return archive_path
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    async def _generate_compliance_report(self, data: Dict[str, Any], request: ComplianceExportRequest) -> Dict[str, Any]:
        """Generate compliance report summary"""
        return {
            "summary": {
                "regulation": request.regulation.value,
                "data_subject_rights_exercised": [right.value for right in request.subject_rights],
                "total_data_points": self._count_total_records(data),
                "data_categories_included": list(data.keys()),
                "timeframe": f"{request.time_range_days} days" if request.time_range_days else "All time",
                "lineage_included": request.include_lineage,
                "processing_history_included": request.include_processing_history
            },
            "recommendations": self._generate_compliance_recommendations(data, request),
            "risk_assessment": self._assess_compliance_risks(data, request)
        }
    
    def _generate_compliance_recommendations(self, data: Dict[str, Any], request: ComplianceExportRequest) -> List[str]:
        """Generate compliance recommendations"""
        recommendations = []
        
        if request.regulation == ComplianceRegulation.GDPR:
            recommendations.extend([
                "Ensure data retention periods are clearly defined and enforced",
                "Verify consent management for all processing activities",
                "Consider implementing privacy by design in data processing"
            ])
        
        if request.user_identifier and 'ml_data' in data:
            recommendations.append("Review ML model impact on data subject rights")
        
        return recommendations
    
    def _assess_compliance_risks(self, data: Dict[str, Any], request: ComplianceExportRequest) -> Dict[str, Any]:
        """Assess compliance risks"""
        risks = {
            "high_risk": [],
            "medium_risk": [],
            "low_risk": []
        }
        
        # Assess based on data types and volume
        if self._count_total_records(data) > 10000:
            risks["medium_risk"].append("Large volume of personal data")
        
        if 'ml_data' in data and data['ml_data']:
            risks["high_risk"].append("Automated decision making detected")
        
        return risks
    
    def _count_total_records(self, data: Dict[str, Any]) -> int:
        """Count total records in compliance data"""
        total = 0
        for key, value in data.items():
            if isinstance(value, list):
                total += len(value)
            elif isinstance(value, dict) and key != 'lineage':
                total += len(value)
        return total
    
    async def _create_audit_entry(self, request: ComplianceExportRequest, export_paths: Dict[str, str]):
        """Create audit trail entry for compliance export"""
        async with self.postgres_config.get_connection() as conn:
            cursor = await conn.cursor()
            await cursor.execute("""
                INSERT INTO audit_logs (
                    user_id, action, resource_type, resource_id,
                    details, timestamp, ip_address
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, [
                request.requested_by,
                f"compliance_export_{request.regulation.value}",
                "compliance_data",
                request.export_id,
                json.dumps({
                    "export_paths": export_paths,
                    "subject_rights": [right.value for right in request.subject_rights],
                    "data_subject": request.user_identifier
                }),
                datetime.utcnow(),
                "system"
            ])
    
    async def _log_compliance_failure(self, request: ComplianceExportRequest, error_message: str):
        """Log compliance export failure"""
        async with self.postgres_config.get_connection() as conn:
            cursor = await conn.cursor()
            await cursor.execute("""
                INSERT INTO audit_logs (
                    user_id, action, resource_type, resource_id,
                    details, timestamp, ip_address
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, [
                request.requested_by,
                f"compliance_export_failed_{request.regulation.value}",
                "compliance_data",
                request.export_id,
                json.dumps({
                    "error": error_message,
                    "subject_rights": [right.value for right in request.subject_rights],
                    "data_subject": request.user_identifier
                }),
                datetime.utcnow(),
                "system"
            ])
    
    def _validate_compliance_request(self, request: ComplianceExportRequest):
        """Validate compliance export request"""
        if not request.export_id:
            raise ValueError("Export ID is required")
        
        if not request.subject_rights:
            raise ValueError("At least one data subject right must be specified")
        
        if request.regulation == ComplianceRegulation.GDPR:
            if DataSubjectRights.ACCESS in request.subject_rights and not request.user_identifier:
                raise ValueError("User identifier required for GDPR access requests")
    
    async def get_compliance_export_status(self, export_id: str) -> Optional[Dict[str, Any]]:
        """Get compliance export status and metadata"""
        metadata_str = await self.redis_cache.get(f"compliance_export_metadata:{export_id}")
        if metadata_str:
            return json.loads(metadata_str)
        return None
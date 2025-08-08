"""
Auriel AI - Analytics Export System
Comprehensive analytics data export with multiple format support
"""

import json
import csv
import asyncio
import pandas as pd
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Union, Any
from datetime import datetime, timedelta
from pathlib import Path
import logging
from dataclasses import dataclass, asdict
from enum import Enum
import sqlite3
import psycopg2
from io import StringIO, BytesIO
import zipfile
import yaml

from ..core.database.postgres_config import PostgresConfig
from ..core.cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)

class ExportFormat(Enum):
    """Supported export formats"""
    JSON = "json"
    CSV = "csv"
    EXCEL = "excel"
    XML = "xml"
    PARQUET = "parquet"
    SQLITE = "sqlite"
    YAML = "yaml"
    TSV = "tsv"

class TimeRange(Enum):
    """Time range presets for analytics exports"""
    LAST_24H = "24h"
    LAST_7D = "7d" 
    LAST_30D = "30d"
    LAST_90D = "90d"
    LAST_YEAR = "1y"
    ALL_TIME = "all"
    CUSTOM = "custom"

@dataclass
class ExportRequest:
    """Analytics export request configuration"""
    export_id: str
    format: ExportFormat
    data_types: List[str]  # video_analytics, engagement_metrics, performance_data, etc.
    time_range: TimeRange
    custom_start: Optional[datetime] = None
    custom_end: Optional[datetime] = None
    filters: Dict[str, Any] = None
    aggregation_level: str = "raw"  # raw, hourly, daily, weekly, monthly
    include_metadata: bool = True
    compression: bool = False
    created_at: datetime = None
    user_id: Optional[str] = None

class AnalyticsExporter:
    """
    Comprehensive analytics data exporter for Auriel AI
    Supports multiple formats and aggregation levels
    """
    
    def __init__(self, postgres_config: PostgresConfig, redis_cache: RedisCache):
        self.postgres_config = postgres_config
        self.redis_cache = redis_cache
        self.export_path = Path("exports/analytics")
        self.export_path.mkdir(parents=True, exist_ok=True)
        
    async def export_analytics(self, request: ExportRequest) -> Dict[str, Any]:
        """
        Main export function that orchestrates the entire export process
        """
        try:
            logger.info(f"Starting analytics export {request.export_id}")
            
            # Validate request
            self._validate_export_request(request)
            
            # Get time range
            start_time, end_time = self._get_time_range(request)
            
            # Fetch data based on request
            raw_data = await self._fetch_analytics_data(
                request.data_types, start_time, end_time, request.filters
            )
            
            # Apply aggregation
            processed_data = self._apply_aggregation(raw_data, request.aggregation_level)
            
            # Format and export data
            export_path = await self._export_data(processed_data, request)
            
            # Update export metadata
            metadata = {
                "export_id": request.export_id,
                "format": request.format.value,
                "data_types": request.data_types,
                "record_count": len(processed_data) if isinstance(processed_data, list) else sum(len(v) for v in processed_data.values()),
                "file_path": str(export_path),
                "created_at": datetime.utcnow().isoformat(),
                "time_range": {
                    "start": start_time.isoformat(),
                    "end": end_time.isoformat()
                }
            }
            
            # Cache export metadata
            await self.redis_cache.set(
                f"export_metadata:{request.export_id}",
                json.dumps(metadata),
                expire=86400 * 7  # 7 days
            )
            
            logger.info(f"Analytics export {request.export_id} completed successfully")
            return metadata
            
        except Exception as e:
            logger.error(f"Analytics export {request.export_id} failed: {str(e)}")
            raise
    
    async def _fetch_analytics_data(
        self, 
        data_types: List[str], 
        start_time: datetime, 
        end_time: datetime,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, List[Dict]]:
        """Fetch analytics data from database"""
        
        data = {}
        
        async with self.postgres_config.get_connection() as conn:
            for data_type in data_types:
                if data_type == "video_analytics":
                    data[data_type] = await self._fetch_video_analytics(conn, start_time, end_time, filters)
                elif data_type == "engagement_metrics":
                    data[data_type] = await self._fetch_engagement_metrics(conn, start_time, end_time, filters)
                elif data_type == "performance_data":
                    data[data_type] = await self._fetch_performance_data(conn, start_time, end_time, filters)
                elif data_type == "user_feedback":
                    data[data_type] = await self._fetch_user_feedback(conn, start_time, end_time, filters)
                elif data_type == "model_metrics":
                    data[data_type] = await self._fetch_model_metrics(conn, start_time, end_time, filters)
                elif data_type == "content_moderation":
                    data[data_type] = await self._fetch_content_moderation(conn, start_time, end_time, filters)
                elif data_type == "platform_analytics":
                    data[data_type] = await self._fetch_platform_analytics(conn, start_time, end_time, filters)
                else:
                    logger.warning(f"Unknown data type: {data_type}")
        
        return data
    
    async def _fetch_video_analytics(self, conn, start_time: datetime, end_time: datetime, filters: Dict) -> List[Dict]:
        """Fetch video analytics data"""
        query = """
        SELECT 
            v.id, v.title, v.platform, v.duration_seconds,
            v.resolution, v.fps, v.filesize, v.format,
            vs.segment_number, vs.start_time_ms, vs.end_time_ms,
            vs.segment_type, vs.engagement_score,
            sa.scene_type, sa.viral_potential_score,
            aa.audio_quality_score, aa.speech_clarity_score,
            ma.motion_intensity, ma.camera_shake_score,
            cm.safety_score, cm.age_rating
        FROM videos v
        LEFT JOIN video_segments vs ON v.id = vs.video_id
        LEFT JOIN scene_analysis sa ON vs.id = sa.segment_id
        LEFT JOIN audio_analysis aa ON v.id = aa.video_id
        LEFT JOIN motion_analysis ma ON v.id = ma.video_id
        LEFT JOIN content_moderation cm ON v.id = cm.video_id
        WHERE v.created_at BETWEEN %s AND %s
        """
        
        params = [start_time, end_time]
        
        if filters:
            if 'platform' in filters:
                query += " AND v.platform = %s"
                params.append(filters['platform'])
            if 'min_duration' in filters:
                query += " AND v.duration_seconds >= %s"
                params.append(filters['min_duration'])
        
        query += " ORDER BY v.created_at DESC"
        
        cursor = await conn.cursor()
        await cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _fetch_engagement_metrics(self, conn, start_time: datetime, end_time: datetime, filters: Dict) -> List[Dict]:
        """Fetch engagement metrics"""
        query = """
        SELECT 
            em.video_id, em.platform, em.metric_type,
            em.value, em.timestamp, em.context,
            v.title, v.duration_seconds
        FROM engagement_metrics em
        JOIN videos v ON em.video_id = v.id
        WHERE em.timestamp BETWEEN %s AND %s
        ORDER BY em.timestamp DESC
        """
        
        params = [start_time, end_time]
        
        if filters and 'platform' in filters:
            query = query.replace("ORDER BY", "AND em.platform = %s ORDER BY")
            params.append(filters['platform'])
        
        cursor = await conn.cursor()
        await cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _fetch_performance_data(self, conn, start_time: datetime, end_time: datetime, filters: Dict) -> List[Dict]:
        """Fetch model performance data"""
        query = """
        SELECT 
            mps.model_id, mps.summary_date,
            mps.total_inferences, mps.successful_inferences,
            mps.average_latency_ms, mps.error_rate,
            mps.accuracy_score, mps.daily_cost_usd,
            mm.model_name, mm.intelligence_system
        FROM model_performance_summary mps
        JOIN ml_models mm ON mps.model_id = mm.id
        WHERE mps.summary_date BETWEEN %s AND %s
        ORDER BY mps.summary_date DESC
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [start_time.date(), end_time.date()])
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _fetch_user_feedback(self, conn, start_time: datetime, end_time: datetime, filters: Dict) -> List[Dict]:
        """Fetch user feedback data"""
        query = """
        SELECT 
            uf.id, uf.video_id, uf.user_id, uf.feedback_type,
            uf.rating, uf.feedback_text, uf.sentiment_score,
            uf.engagement_level, uf.platform_context, uf.created_at,
            v.title, v.platform
        FROM user_feedback uf
        JOIN videos v ON uf.video_id = v.id
        WHERE uf.created_at BETWEEN %s AND %s
        ORDER BY uf.created_at DESC
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [start_time, end_time])
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _fetch_model_metrics(self, conn, start_time: datetime, end_time: datetime, filters: Dict) -> List[Dict]:
        """Fetch ML model metrics"""
        query = """
        SELECT 
            mil.deployment_id, mil.inference_timestamp,
            mil.inference_time_ms, mil.confidence_scores,
            mil.status, mil.gpu_utilization_percent,
            mm.model_name, mm.intelligence_system,
            md.environment, md.health_status
        FROM model_inference_logs mil
        JOIN model_deployments md ON mil.deployment_id = md.id
        JOIN model_versions mv ON md.model_version_id = mv.id
        JOIN ml_models mm ON mv.model_id = mm.id
        WHERE mil.inference_timestamp BETWEEN %s AND %s
        ORDER BY mil.inference_timestamp DESC
        LIMIT 100000
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [start_time, end_time])
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _fetch_content_moderation(self, conn, start_time: datetime, end_time: datetime, filters: Dict) -> List[Dict]:
        """Fetch content moderation data"""
        query = """
        SELECT 
            cm.video_id, cm.platform, cm.safety_score,
            cm.age_rating, cm.detected_issues, cm.moderation_status,
            cm.violence_score, cm.adult_content_score,
            cm.hate_speech_score, cm.created_at,
            v.title, v.duration_seconds
        FROM content_moderation cm
        JOIN videos v ON cm.video_id = v.id
        WHERE cm.created_at BETWEEN %s AND %s
        ORDER BY cm.created_at DESC
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [start_time, end_time])
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    async def _fetch_platform_analytics(self, conn, start_time: datetime, end_time: datetime, filters: Dict) -> List[Dict]:
        """Fetch platform-specific analytics"""
        query = """
        SELECT 
            pa.platform, pa.metric_name, pa.value,
            pa.timestamp, pa.metadata, pa.trend_direction,
            COUNT(*) OVER (PARTITION BY pa.platform, pa.metric_name) as total_points
        FROM platform_analytics pa
        WHERE pa.timestamp BETWEEN %s AND %s
        ORDER BY pa.timestamp DESC
        """
        
        cursor = await conn.cursor()
        await cursor.execute(query, [start_time, end_time])
        columns = [desc[0] for desc in cursor.description]
        rows = await cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    def _apply_aggregation(self, data: Dict[str, List[Dict]], level: str) -> Dict[str, List[Dict]]:
        """Apply aggregation to raw data"""
        if level == "raw":
            return data
        
        aggregated = {}
        
        for data_type, records in data.items():
            if not records:
                aggregated[data_type] = []
                continue
                
            df = pd.DataFrame(records)
            
            # Convert datetime columns
            datetime_cols = [col for col in df.columns if 'timestamp' in col or 'created_at' in col or 'date' in col]
            for col in datetime_cols:
                df[col] = pd.to_datetime(df[col])
            
            # Group by time period
            if level == "hourly":
                time_col = datetime_cols[0] if datetime_cols else 'created_at'
                df['period'] = df[time_col].dt.floor('H')
            elif level == "daily":
                time_col = datetime_cols[0] if datetime_cols else 'created_at'
                df['period'] = df[time_col].dt.date
            elif level == "weekly":
                time_col = datetime_cols[0] if datetime_cols else 'created_at'
                df['period'] = df[time_col].dt.to_period('W').start_time
            elif level == "monthly":
                time_col = datetime_cols[0] if datetime_cols else 'created_at'
                df['period'] = df[time_col].dt.to_period('M').start_time
            
            # Aggregate numeric columns
            numeric_cols = df.select_dtypes(include=['number']).columns
            
            if 'period' in df.columns:
                agg_data = df.groupby('period').agg({
                    **{col: ['mean', 'sum', 'count', 'min', 'max'] for col in numeric_cols if col != 'period'},
                    **{col: 'first' for col in df.columns if col not in numeric_cols and col != 'period'}
                }).reset_index()
                
                # Flatten column names
                agg_data.columns = ['_'.join(col).strip() if col[1] else col[0] for col in agg_data.columns.values]
                aggregated[data_type] = agg_data.to_dict('records')
            else:
                aggregated[data_type] = records
        
        return aggregated
    
    async def _export_data(self, data: Dict[str, List[Dict]], request: ExportRequest) -> Path:
        """Export data in requested format"""
        
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"{request.export_id}_{timestamp}"
        
        if request.format == ExportFormat.JSON:
            return await self._export_json(data, filename, request)
        elif request.format == ExportFormat.CSV:
            return await self._export_csv(data, filename, request)
        elif request.format == ExportFormat.EXCEL:
            return await self._export_excel(data, filename, request)
        elif request.format == ExportFormat.XML:
            return await self._export_xml(data, filename, request)
        elif request.format == ExportFormat.PARQUET:
            return await self._export_parquet(data, filename, request)
        elif request.format == ExportFormat.SQLITE:
            return await self._export_sqlite(data, filename, request)
        elif request.format == ExportFormat.YAML:
            return await self._export_yaml(data, filename, request)
        elif request.format == ExportFormat.TSV:
            return await self._export_tsv(data, filename, request)
        else:
            raise ValueError(f"Unsupported export format: {request.format}")
    
    async def _export_json(self, data: Dict, filename: str, request: ExportRequest) -> Path:
        """Export data as JSON"""
        filepath = self.export_path / f"{filename}.json"
        
        export_data = {
            "metadata": {
                "export_id": request.export_id,
                "format": request.format.value,
                "created_at": datetime.utcnow().isoformat(),
                "data_types": request.data_types
            },
            "data": data
        } if request.include_metadata else data
        
        # Handle datetime serialization
        def json_serializer(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
        
        with open(filepath, 'w') as f:
            json.dump(export_data, f, indent=2, default=json_serializer)
        
        if request.compression:
            return self._compress_file(filepath)
        
        return filepath
    
    async def _export_csv(self, data: Dict, filename: str, request: ExportRequest) -> Path:
        """Export data as CSV (multiple files if multiple data types)"""
        if len(data) == 1:
            # Single CSV file
            data_type, records = next(iter(data.items()))
            filepath = self.export_path / f"{filename}_{data_type}.csv"
            
            if records:
                df = pd.DataFrame(records)
                df.to_csv(filepath, index=False)
            else:
                # Create empty CSV with headers
                pd.DataFrame().to_csv(filepath, index=False)
            
            if request.compression:
                return self._compress_file(filepath)
            return filepath
        else:
            # Multiple CSV files in ZIP
            zip_path = self.export_path / f"{filename}.zip"
            with zipfile.ZipFile(zip_path, 'w') as zip_file:
                for data_type, records in data.items():
                    csv_content = StringIO()
                    if records:
                        df = pd.DataFrame(records)
                        df.to_csv(csv_content, index=False)
                    else:
                        pd.DataFrame().to_csv(csv_content, index=False)
                    
                    zip_file.writestr(f"{data_type}.csv", csv_content.getvalue())
            
            return zip_path
    
    async def _export_excel(self, data: Dict, filename: str, request: ExportRequest) -> Path:
        """Export data as Excel with multiple sheets"""
        filepath = self.export_path / f"{filename}.xlsx"
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            for data_type, records in data.items():
                if records:
                    df = pd.DataFrame(records)
                    sheet_name = data_type[:31]  # Excel sheet name limit
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                else:
                    # Create empty sheet
                    pd.DataFrame().to_excel(writer, sheet_name=data_type[:31], index=False)
        
        if request.compression:
            return self._compress_file(filepath)
        
        return filepath
    
    async def _export_xml(self, data: Dict, filename: str, request: ExportRequest) -> Path:
        """Export data as XML"""
        filepath = self.export_path / f"{filename}.xml"
        
        root = ET.Element("analytics_export")
        
        if request.include_metadata:
            metadata_elem = ET.SubElement(root, "metadata")
            ET.SubElement(metadata_elem, "export_id").text = request.export_id
            ET.SubElement(metadata_elem, "format").text = request.format.value
            ET.SubElement(metadata_elem, "created_at").text = datetime.utcnow().isoformat()
        
        data_elem = ET.SubElement(root, "data")
        
        for data_type, records in data.items():
            type_elem = ET.SubElement(data_elem, data_type)
            for record in records:
                record_elem = ET.SubElement(type_elem, "record")
                for key, value in record.items():
                    elem = ET.SubElement(record_elem, key)
                    elem.text = str(value) if value is not None else ""
        
        tree = ET.ElementTree(root)
        tree.write(filepath, encoding='utf-8', xml_declaration=True)
        
        if request.compression:
            return self._compress_file(filepath)
        
        return filepath
    
    async def _export_parquet(self, data: Dict, filename: str, request: ExportRequest) -> Path:
        """Export data as Parquet"""
        if len(data) == 1:
            # Single Parquet file
            data_type, records = next(iter(data.items()))
            filepath = self.export_path / f"{filename}_{data_type}.parquet"
            
            if records:
                df = pd.DataFrame(records)
                df.to_parquet(filepath, index=False)
            else:
                pd.DataFrame().to_parquet(filepath, index=False)
            
            return filepath
        else:
            # Multiple Parquet files in ZIP
            zip_path = self.export_path / f"{filename}.zip"
            with zipfile.ZipFile(zip_path, 'w') as zip_file:
                for data_type, records in data.items():
                    if records:
                        df = pd.DataFrame(records)
                        parquet_buffer = BytesIO()
                        df.to_parquet(parquet_buffer, index=False)
                        zip_file.writestr(f"{data_type}.parquet", parquet_buffer.getvalue())
            
            return zip_path
    
    async def _export_sqlite(self, data: Dict, filename: str, request: ExportRequest) -> Path:
        """Export data as SQLite database"""
        filepath = self.export_path / f"{filename}.db"
        
        conn = sqlite3.connect(filepath)
        
        for data_type, records in data.items():
            if records:
                df = pd.DataFrame(records)
                df.to_sql(data_type, conn, if_exists='replace', index=False)
        
        conn.close()
        
        if request.compression:
            return self._compress_file(filepath)
        
        return filepath
    
    async def _export_yaml(self, data: Dict, filename: str, request: ExportRequest) -> Path:
        """Export data as YAML"""
        filepath = self.export_path / f"{filename}.yaml"
        
        export_data = {
            "metadata": {
                "export_id": request.export_id,
                "format": request.format.value,
                "created_at": datetime.utcnow().isoformat(),
                "data_types": request.data_types
            },
            "data": data
        } if request.include_metadata else data
        
        with open(filepath, 'w') as f:
            yaml.dump(export_data, f, default_flow_style=False)
        
        if request.compression:
            return self._compress_file(filepath)
        
        return filepath
    
    async def _export_tsv(self, data: Dict, filename: str, request: ExportRequest) -> Path:
        """Export data as TSV"""
        if len(data) == 1:
            data_type, records = next(iter(data.items()))
            filepath = self.export_path / f"{filename}_{data_type}.tsv"
            
            if records:
                df = pd.DataFrame(records)
                df.to_csv(filepath, sep='\t', index=False)
            else:
                pd.DataFrame().to_csv(filepath, sep='\t', index=False)
            
            if request.compression:
                return self._compress_file(filepath)
            return filepath
        else:
            # Multiple TSV files in ZIP
            zip_path = self.export_path / f"{filename}.zip"
            with zipfile.ZipFile(zip_path, 'w') as zip_file:
                for data_type, records in data.items():
                    tsv_content = StringIO()
                    if records:
                        df = pd.DataFrame(records)
                        df.to_csv(tsv_content, sep='\t', index=False)
                    else:
                        pd.DataFrame().to_csv(tsv_content, sep='\t', index=False)
                    
                    zip_file.writestr(f"{data_type}.tsv", tsv_content.getvalue())
            
            return zip_path
    
    def _compress_file(self, filepath: Path) -> Path:
        """Compress file using ZIP"""
        zip_path = filepath.with_suffix(filepath.suffix + '.zip')
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            zip_file.write(filepath, filepath.name)
        
        # Remove original file
        filepath.unlink()
        return zip_path
    
    def _validate_export_request(self, request: ExportRequest):
        """Validate export request parameters"""
        if not request.export_id:
            raise ValueError("Export ID is required")
        
        if not request.data_types:
            raise ValueError("At least one data type must be specified")
        
        valid_data_types = [
            "video_analytics", "engagement_metrics", "performance_data",
            "user_feedback", "model_metrics", "content_moderation", "platform_analytics"
        ]
        
        for data_type in request.data_types:
            if data_type not in valid_data_types:
                raise ValueError(f"Invalid data type: {data_type}")
        
        if request.time_range == TimeRange.CUSTOM:
            if not request.custom_start or not request.custom_end:
                raise ValueError("Custom time range requires start and end dates")
            if request.custom_start >= request.custom_end:
                raise ValueError("Start date must be before end date")
    
    def _get_time_range(self, request: ExportRequest) -> tuple[datetime, datetime]:
        """Get start and end times based on request"""
        now = datetime.utcnow()
        
        if request.time_range == TimeRange.CUSTOM:
            return request.custom_start, request.custom_end
        elif request.time_range == TimeRange.LAST_24H:
            return now - timedelta(hours=24), now
        elif request.time_range == TimeRange.LAST_7D:
            return now - timedelta(days=7), now
        elif request.time_range == TimeRange.LAST_30D:
            return now - timedelta(days=30), now
        elif request.time_range == TimeRange.LAST_90D:
            return now - timedelta(days=90), now
        elif request.time_range == TimeRange.LAST_YEAR:
            return now - timedelta(days=365), now
        elif request.time_range == TimeRange.ALL_TIME:
            return datetime(2020, 1, 1), now
        else:
            raise ValueError(f"Invalid time range: {request.time_range}")
    
    async def get_export_status(self, export_id: str) -> Optional[Dict[str, Any]]:
        """Get export status and metadata"""
        metadata_str = await self.redis_cache.get(f"export_metadata:{export_id}")
        if metadata_str:
            return json.loads(metadata_str)
        return None
    
    async def list_exports(self, user_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """List recent exports"""
        pattern = "export_metadata:*"
        keys = await self.redis_cache.redis_client.keys(pattern)
        
        exports = []
        for key in keys[:limit]:
            metadata_str = await self.redis_cache.get(key.decode())
            if metadata_str:
                metadata = json.loads(metadata_str)
                if not user_id or metadata.get('user_id') == user_id:
                    exports.append(metadata)
        
        return sorted(exports, key=lambda x: x['created_at'], reverse=True)
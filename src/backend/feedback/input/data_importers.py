"""
Data importers for CSV, JSON, and historical data.
"""

import csv
import json
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from pathlib import Path
import logging
from uuid import uuid4

from ..storage.database import get_session
from ..storage.schema import ImportJob, VideoClip, PerformanceMetric
from ..core.validation import (
    validate_csv_data, validate_json_schema, validate_video_clip_id,
    validate_platform, sanitize_input
)
from ..processing.platform_mapping import PlatformMetricMapper
from .bulk_import import BulkPerformanceImporter

logger = logging.getLogger(__name__)


class CSVImporter:
    """Import performance data from CSV files."""
    
    def __init__(self):
        """Initialize CSV importer."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.bulk_importer = BulkPerformanceImporter()
        self.platform_mapper = PlatformMetricMapper()
    
    def import_csv(
        self,
        file_path: Union[str, Path],
        platform: Optional[str] = None,
        date_format: str = '%Y-%m-%d %H:%M:%S',
        encoding: str = 'utf-8'
    ) -> Dict[str, Any]:
        """Import performance data from CSV file.
        
        Expected CSV format:
        video_clip_id,platform,metric_type,value,recorded_at
        
        Args:
            file_path: Path to CSV file
            platform: Override platform for all records
            date_format: Date format string
            encoding: File encoding
            
        Returns:
            Import results
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {file_path}")
        
        try:
            # Read CSV data
            data = []
            with open(file_path, 'r', encoding=encoding) as f:
                reader = csv.DictReader(f)
                
                # Validate headers
                required_headers = {'video_clip_id', 'metric_type', 'value'}
                if platform is None:
                    required_headers.add('platform')
                
                if not required_headers.issubset(set(reader.fieldnames or [])):
                    missing = required_headers - set(reader.fieldnames or [])
                    raise ValueError(f"Missing required CSV headers: {missing}")
                
                # Process rows
                for row_num, row in enumerate(reader, start=2):
                    try:
                        # Parse row data
                        record = self._parse_csv_row(
                            row, platform, date_format, row_num
                        )
                        data.append(record)
                        
                    except Exception as e:
                        self.logger.warning(f"Skipping row {row_num}: {e}")
            
            if not data:
                raise ValueError("No valid data found in CSV file")
            
            # Validate all data
            validate_csv_data(data, ['video_clip_id', 'platform', 'metrics'])
            
            # Import using bulk importer
            self.logger.info(f"Importing {len(data)} records from CSV")
            return self.bulk_importer.import_performance_data(
                data, job_type='csv_import'
            )
            
        except Exception as e:
            self.logger.error(f"CSV import failed: {e}")
            raise
    
    def _parse_csv_row(
        self,
        row: Dict[str, str],
        platform_override: Optional[str],
        date_format: str,
        row_num: int
    ) -> Dict[str, Any]:
        """Parse a CSV row into performance record."""
        # Get required fields
        video_clip_id = row.get('video_clip_id', '').strip()
        if not video_clip_id:
            raise ValueError("Missing video_clip_id")
        
        platform = platform_override or row.get('platform', '').strip()
        if not platform:
            raise ValueError("Missing platform")
        
        metric_type = row.get('metric_type', '').strip()
        if not metric_type:
            raise ValueError("Missing metric_type")
        
        try:
            value = float(row.get('value', 0))
        except ValueError:
            raise ValueError(f"Invalid value: {row.get('value')}")
        
        # Parse optional recorded_at
        recorded_at = None
        if 'recorded_at' in row and row['recorded_at'].strip():
            try:
                recorded_at = datetime.strptime(row['recorded_at'].strip(), date_format)
            except ValueError:
                self.logger.warning(
                    f"Row {row_num}: Invalid date format, using current time"
                )
        
        return {
            'video_clip_id': video_clip_id,
            'platform': platform,
            'metrics': {metric_type: value},
            'recorded_at': recorded_at
        }
    
    def export_csv(
        self,
        output_path: Union[str, Path],
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        platforms: Optional[List[str]] = None
    ) -> int:
        """Export performance data to CSV.
        
        Args:
            output_path: Output CSV file path
            start_date: Start date filter
            end_date: End date filter
            platforms: Platform filter
            
        Returns:
            Number of records exported
        """
        output_path = Path(output_path)
        
        with get_session() as session:
            query = session.query(PerformanceMetric)
            
            # Apply filters
            if start_date:
                query = query.filter(PerformanceMetric.recorded_at >= start_date)
            if end_date:
                query = query.filter(PerformanceMetric.recorded_at <= end_date)
            if platforms:
                query = query.filter(PerformanceMetric.platform.in_(platforms))
            
            # Write to CSV
            count = 0
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'video_clip_id', 'platform', 'metric_type',
                    'value', 'normalized_value', 'recorded_at'
                ])
                
                for metric in query:
                    writer.writerow([
                        metric.video_clip_id,
                        metric.platform,
                        metric.metric_type,
                        metric.value,
                        metric.normalized_value,
                        metric.recorded_at.isoformat()
                    ])
                    count += 1
            
            self.logger.info(f"Exported {count} records to {output_path}")
            return count


class JSONImporter:
    """Import performance data from JSON files."""
    
    # JSON schema for validation
    PERFORMANCE_SCHEMA = {
        'type': 'object',
        'required': ['video_clip_id', 'platform', 'metrics'],
        'properties': {
            'video_clip_id': {'type': 'string'},
            'platform': {'type': 'string'},
            'metrics': {'type': 'object'},
            'recorded_at': {'type': 'string'}
        }
    }
    
    BULK_SCHEMA = {
        'type': 'array',
        'items': PERFORMANCE_SCHEMA
    }
    
    def __init__(self):
        """Initialize JSON importer."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.bulk_importer = BulkPerformanceImporter()
    
    def import_json(
        self,
        file_path: Union[str, Path],
        validate_schema: bool = True
    ) -> Dict[str, Any]:
        """Import performance data from JSON file.
        
        Expected JSON format:
        [
            {
                "video_clip_id": "uuid",
                "platform": "youtube",
                "metrics": {
                    "views": 1000,
                    "likes": 50
                },
                "recorded_at": "2024-01-07T12:00:00"
            }
        ]
        
        Args:
            file_path: Path to JSON file
            validate_schema: Whether to validate JSON schema
            
        Returns:
            Import results
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"JSON file not found: {file_path}")
        
        try:
            # Read JSON data
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Validate schema
            if validate_schema:
                validate_json_schema(data, self.BULK_SCHEMA)
            
            # Process records
            processed_data = []
            for i, record in enumerate(data):
                try:
                    processed = self._process_json_record(record)
                    processed_data.append(processed)
                except Exception as e:
                    self.logger.warning(f"Skipping record {i}: {e}")
            
            if not processed_data:
                raise ValueError("No valid data found in JSON file")
            
            # Import using bulk importer
            self.logger.info(f"Importing {len(processed_data)} records from JSON")
            return self.bulk_importer.import_performance_data(
                processed_data, job_type='json_import'
            )
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON file: {e}")
            raise ValueError(f"Invalid JSON file: {e}")
        except Exception as e:
            self.logger.error(f"JSON import failed: {e}")
            raise
    
    def _process_json_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Process a JSON record."""
        # Validate required fields
        for field in ['video_clip_id', 'platform', 'metrics']:
            if field not in record:
                raise ValueError(f"Missing required field: {field}")
        
        # Parse recorded_at if present
        recorded_at = None
        if 'recorded_at' in record:
            try:
                recorded_at = datetime.fromisoformat(
                    record['recorded_at'].replace('Z', '+00:00')
                )
            except ValueError:
                self.logger.warning("Invalid recorded_at format, using current time")
        
        return {
            'video_clip_id': record['video_clip_id'],
            'platform': record['platform'],
            'metrics': record['metrics'],
            'recorded_at': recorded_at
        }
    
    def export_json(
        self,
        output_path: Union[str, Path],
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        platforms: Optional[List[str]] = None,
        pretty: bool = True
    ) -> int:
        """Export performance data to JSON.
        
        Args:
            output_path: Output JSON file path
            start_date: Start date filter
            end_date: End date filter
            platforms: Platform filter
            pretty: Whether to pretty-print JSON
            
        Returns:
            Number of records exported
        """
        output_path = Path(output_path)
        
        with get_session() as session:
            # Get all metrics grouped by clip and platform
            query = session.query(PerformanceMetric)
            
            # Apply filters
            if start_date:
                query = query.filter(PerformanceMetric.recorded_at >= start_date)
            if end_date:
                query = query.filter(PerformanceMetric.recorded_at <= end_date)
            if platforms:
                query = query.filter(PerformanceMetric.platform.in_(platforms))
            
            # Group metrics
            grouped = {}
            for metric in query:
                key = (metric.video_clip_id, metric.platform, metric.recorded_at)
                if key not in grouped:
                    grouped[key] = {
                        'video_clip_id': metric.video_clip_id,
                        'platform': metric.platform,
                        'recorded_at': metric.recorded_at.isoformat(),
                        'metrics': {}
                    }
                grouped[key]['metrics'][metric.metric_type] = metric.value
            
            # Convert to list
            data = list(grouped.values())
            
            # Write to JSON
            with open(output_path, 'w', encoding='utf-8') as f:
                if pretty:
                    json.dump(data, f, indent=2, default=str)
                else:
                    json.dump(data, f, default=str)
            
            self.logger.info(f"Exported {len(data)} records to {output_path}")
            return len(data)


class HistoricalDataImporter:
    """Import historical performance data with special handling."""
    
    def __init__(self):
        """Initialize historical data importer."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.csv_importer = CSVImporter()
        self.json_importer = JSONImporter()
        self.platform_mapper = PlatformMetricMapper()
    
    def import_historical_data(
        self,
        file_path: Union[str, Path],
        data_format: str = 'auto',
        backfill_gaps: bool = True,
        interpolate_missing: bool = False
    ) -> Dict[str, Any]:
        """Import historical data with preprocessing.
        
        Args:
            file_path: Path to data file
            data_format: 'csv', 'json', or 'auto'
            backfill_gaps: Whether to fill gaps in time series
            interpolate_missing: Whether to interpolate missing values
            
        Returns:
            Import results
        """
        file_path = Path(file_path)
        
        # Detect format if auto
        if data_format == 'auto':
            if file_path.suffix.lower() == '.csv':
                data_format = 'csv'
            elif file_path.suffix.lower() == '.json':
                data_format = 'json'
            else:
                raise ValueError(f"Cannot auto-detect format for {file_path.suffix}")
        
        # Import based on format
        if data_format == 'csv':
            results = self.csv_importer.import_csv(file_path)
        elif data_format == 'json':
            results = self.json_importer.import_json(file_path)
        else:
            raise ValueError(f"Unsupported format: {data_format}")
        
        # Post-process if requested
        if backfill_gaps or interpolate_missing:
            self._post_process_historical_data(
                results['job_id'],
                backfill_gaps,
                interpolate_missing
            )
        
        return results
    
    def _post_process_historical_data(
        self,
        job_id: str,
        backfill_gaps: bool,
        interpolate_missing: bool
    ):
        """Post-process imported historical data."""
        # This is a placeholder for more sophisticated processing
        # In production, implement time series gap filling and interpolation
        self.logger.info(
            f"Post-processing historical data for job {job_id} "
            f"(backfill={backfill_gaps}, interpolate={interpolate_missing})"
        )
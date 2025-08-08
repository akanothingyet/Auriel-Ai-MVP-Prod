"""
Data Transformation Layer Orchestrator for Auriel AI MVP
Coordinates data normalization, feature extraction, aggregation, and enrichment
"""

import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
import uuid

from .data_normalizer import DataNormalizer, DataQualityReport
from .feature_extractor import FeatureExtractor, FeatureSet
from .data_aggregator import DataAggregator, AggregationResult
from .data_enricher import DataEnricher, EnrichmentResult

class TransformationStage(Enum):
    NORMALIZATION = "normalization"
    FEATURE_EXTRACTION = "feature_extraction"
    AGGREGATION = "aggregation"
    ENRICHMENT = "enrichment"
    VALIDATION = "validation"
    FINALIZATION = "finalization"

class TransformationMode(Enum):
    BATCH = "batch"
    STREAMING = "streaming"
    REAL_TIME = "real_time"

@dataclass
class TransformationJob:
    """Data transformation job configuration"""
    job_id: str
    source_data: List[Dict[str, Any]]
    transformation_mode: TransformationMode
    stages: List[TransformationStage]
    job_config: Dict[str, Any]
    created_at: datetime
    status: str = "pending"
    current_stage: Optional[TransformationStage] = None
    progress: float = 0.0
    results: Dict[str, Any] = field(default_factory=dict)
    quality_metrics: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None

@dataclass
class TransformationResult:
    """Complete transformation result"""
    job_id: str
    original_data_count: int
    transformed_data: List[Dict[str, Any]]
    quality_report: Dict[str, Any]
    feature_sets: List[FeatureSet]
    aggregation_results: List[AggregationResult]
    enrichment_metadata: Dict[str, Any]
    processing_time: float
    transformation_timestamp: datetime
    success_rate: float

class DataTransformationOrchestrator:
    """
    Master orchestrator for the complete data transformation pipeline
    Coordinates normalization, feature extraction, aggregation, and enrichment
    """
    
    def __init__(self, database_client=None, cache_client=None, config: Optional[Dict] = None):
        """
        Initialize the transformation orchestrator
        
        Args:
            database_client: Database client for storage operations
            cache_client: Redis cache for caching intermediate results
            config: Transformation configuration
        """
        self.db = database_client
        self.cache = cache_client
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Initialize transformation components
        self.normalizer = DataNormalizer(database_client, cache_client, 
                                       config.get('normalization', {}))
        self.feature_extractor = FeatureExtractor(database_client, cache_client,
                                                config.get('feature_extraction', {}))
        self.aggregator = DataAggregator(database_client, cache_client,
                                       config.get('aggregation', {}))
        self.enricher = DataEnricher(database_client, cache_client,
                                   config.get('enrichment', {}))
        
        # Active transformation jobs
        self.active_jobs: Dict[str, TransformationJob] = {}
        
        # Transformation statistics
        self.transformation_stats = {
            'total_jobs': 0,
            'successful_jobs': 0,
            'failed_jobs': 0,
            'total_records_processed': 0,
            'processing_times': [],
            'quality_scores': [],
            'stage_performance': {},
            'error_counts': {}
        }
        
        # Pipeline configuration
        self.pipeline_config = {
            'max_concurrent_jobs': config.get('max_concurrent_jobs', 3),
            'default_batch_size': config.get('default_batch_size', 100),
            'quality_threshold': config.get('quality_threshold', 0.7),
            'enable_parallel_stages': config.get('enable_parallel_stages', True),
            'retry_failed_records': config.get('retry_failed_records', True),
            'save_intermediate_results': config.get('save_intermediate_results', False)
        }
    
    async def transform_data(self, source_data: List[Dict[str, Any]], 
                           transformation_config: Optional[Dict[str, Any]] = None) -> TransformationResult:
        """
        Transform data through the complete pipeline
        
        Args:
            source_data: Raw data to transform
            transformation_config: Custom transformation configuration
            
        Returns:
            Complete transformation result
        """
        start_time = datetime.now()
        job_id = str(uuid.uuid4())
        
        try:
            # Create transformation job
            config = transformation_config or {}
            transformation_mode = TransformationMode(config.get('mode', 'batch'))
            
            # Default transformation stages
            default_stages = [
                TransformationStage.NORMALIZATION,
                TransformationStage.FEATURE_EXTRACTION,
                TransformationStage.ENRICHMENT,
                TransformationStage.VALIDATION,
                TransformationStage.FINALIZATION
            ]
            
            stages = [TransformationStage(s) for s in config.get('stages', 
                     [s.value for s in default_stages])]
            
            transformation_job = TransformationJob(
                job_id=job_id,
                source_data=source_data,
                transformation_mode=transformation_mode,
                stages=stages,
                job_config=config,
                created_at=datetime.now()
            )
            
            self.active_jobs[job_id] = transformation_job
            
            # Execute transformation pipeline
            result = await self._execute_transformation_pipeline(transformation_job)
            
            # Update statistics
            processing_time = (datetime.now() - start_time).total_seconds()
            self._update_transformation_stats(len(source_data), processing_time, 
                                           result.success_rate, True)
            
            self.logger.info(f"Completed transformation job {job_id} with {result.success_rate:.2%} success rate")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error in data transformation: {e}")
            self._update_transformation_stats(len(source_data), 0, 0.0, False)
            
            # Return failed transformation result
            return TransformationResult(
                job_id=job_id,
                original_data_count=len(source_data),
                transformed_data=[],
                quality_report={'overall_quality': 0.0, 'error': str(e)},
                feature_sets=[],
                aggregation_results=[],
                enrichment_metadata={},
                processing_time=0.0,
                transformation_timestamp=datetime.now(),
                success_rate=0.0
            )
        finally:
            # Clean up active job
            if job_id in self.active_jobs:
                del self.active_jobs[job_id]
    
    async def transform_data_streaming(self, data_stream: List[Dict[str, Any]], 
                                     chunk_size: int = None) -> List[TransformationResult]:
        """
        Transform data in streaming mode
        
        Args:
            data_stream: Stream of data records
            chunk_size: Size of processing chunks
            
        Returns:
            List of transformation results for each chunk
        """
        if chunk_size is None:
            chunk_size = self.pipeline_config['default_batch_size']
        
        results = []
        
        # Process data in chunks
        for i in range(0, len(data_stream), chunk_size):
            chunk = data_stream[i:i + chunk_size]
            
            transformation_config = {
                'mode': 'streaming',
                'chunk_index': i // chunk_size,
                'total_chunks': (len(data_stream) + chunk_size - 1) // chunk_size
            }
            
            result = await self.transform_data(chunk, transformation_config)
            results.append(result)
            
            self.logger.info(f"Processed streaming chunk {i // chunk_size + 1} "
                           f"of {transformation_config['total_chunks']}")
        
        return results
    
    async def _execute_transformation_pipeline(self, job: TransformationJob) -> TransformationResult:
        """Execute the complete transformation pipeline"""
        start_time = datetime.now()
        
        try:
            job.status = "in_progress"
            transformed_data = job.source_data.copy()
            
            # Results tracking
            quality_reports = []
            feature_sets = []
            aggregation_results = []
            enrichment_metadata = {}
            stage_results = {}
            
            total_stages = len(job.stages)
            
            # Execute each transformation stage
            for i, stage in enumerate(job.stages):
                job.current_stage = stage
                job.progress = (i / total_stages) * 100
                
                self.logger.info(f"Executing stage {stage.value} for job {job.job_id}")
                
                stage_start_time = datetime.now()
                
                try:
                    if stage == TransformationStage.NORMALIZATION:
                        transformed_data, stage_quality_reports = await self._execute_normalization_stage(
                            transformed_data, job.job_config
                        )
                        quality_reports.extend(stage_quality_reports)
                    
                    elif stage == TransformationStage.FEATURE_EXTRACTION:
                        stage_feature_sets = await self._execute_feature_extraction_stage(
                            transformed_data, job.job_config
                        )
                        feature_sets.extend(stage_feature_sets)
                    
                    elif stage == TransformationStage.AGGREGATION:
                        stage_aggregation_results = await self._execute_aggregation_stage(
                            transformed_data, job.job_config
                        )
                        aggregation_results.extend(stage_aggregation_results)
                    
                    elif stage == TransformationStage.ENRICHMENT:
                        transformed_data, stage_enrichment_metadata = await self._execute_enrichment_stage(
                            transformed_data, job.job_config
                        )
                        enrichment_metadata.update(stage_enrichment_metadata)
                    
                    elif stage == TransformationStage.VALIDATION:
                        transformed_data = await self._execute_validation_stage(
                            transformed_data, job.job_config
                        )
                    
                    elif stage == TransformationStage.FINALIZATION:
                        transformed_data = await self._execute_finalization_stage(
                            transformed_data, job.job_config
                        )
                    
                    # Record stage performance
                    stage_time = (datetime.now() - stage_start_time).total_seconds()
                    stage_results[stage.value] = {
                        'processing_time': stage_time,
                        'records_processed': len(transformed_data),
                        'success': True
                    }
                    
                    self.logger.info(f"Completed stage {stage.value} in {stage_time:.2f}s")
                    
                except Exception as e:
                    self.logger.error(f"Error in stage {stage.value}: {e}")
                    stage_results[stage.value] = {
                        'processing_time': (datetime.now() - stage_start_time).total_seconds(),
                        'records_processed': 0,
                        'success': False,
                        'error': str(e)
                    }
                    
                    # Continue with remaining stages if possible
                    continue
                
                # Update progress
                job.progress = ((i + 1) / total_stages) * 100
            
            # Calculate overall quality metrics
            overall_quality_report = self._calculate_overall_quality(
                quality_reports, len(job.source_data), len(transformed_data)
            )
            
            # Calculate success rate
            successful_records = len([d for d in transformed_data if d.get('_transformation_success', True)])
            success_rate = successful_records / len(job.source_data) if job.source_data else 0.0
            
            # Complete job
            job.status = "completed"
            job.current_stage = None
            job.results = stage_results
            job.quality_metrics = overall_quality_report
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Create transformation result
            result = TransformationResult(
                job_id=job.job_id,
                original_data_count=len(job.source_data),
                transformed_data=transformed_data,
                quality_report=overall_quality_report,
                feature_sets=feature_sets,
                aggregation_results=aggregation_results,
                enrichment_metadata=enrichment_metadata,
                processing_time=processing_time,
                transformation_timestamp=datetime.now(),
                success_rate=success_rate
            )
            
            return result
            
        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            self.logger.error(f"Pipeline execution failed for job {job.job_id}: {e}")
            raise
    
    async def _execute_normalization_stage(self, data: List[Dict[str, Any]], 
                                         config: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[DataQualityReport]]:
        """Execute data normalization stage"""
        normalized_data = []
        quality_reports = []
        
        # Determine platform context for normalization
        platform_groups = {}
        for record in data:
            platform = record.get('platform', 'unknown')
            if platform not in platform_groups:
                platform_groups[platform] = []
            platform_groups[platform].append(record)
        
        # Normalize each platform group
        for platform, records in platform_groups.items():
            for record in records:
                try:
                    normalized_record, quality_report = await self.normalizer.normalize_video_metadata(
                        record, platform
                    )
                    
                    # Add transformation metadata
                    normalized_record['_transformation_success'] = True
                    normalized_record['_transformation_stages'] = ['normalization']
                    
                    normalized_data.append(normalized_record)
                    quality_reports.append(quality_report)
                    
                except Exception as e:
                    self.logger.warning(f"Failed to normalize record: {e}")
                    # Keep original record but mark as failed
                    record['_transformation_success'] = False
                    record['_transformation_error'] = str(e)
                    normalized_data.append(record)
        
        return normalized_data, quality_reports
    
    async def _execute_feature_extraction_stage(self, data: List[Dict[str, Any]], 
                                              config: Dict[str, Any]) -> List[FeatureSet]:
        """Execute feature extraction stage"""
        feature_sets = []
        
        # Extract features from each record
        for record in data:
            try:
                feature_set = await self.feature_extractor.extract_features(
                    record, source_type="video_metadata"
                )
                
                # Add extracted features to the record
                for feature in feature_set.features:
                    record[f"feature_{feature.name}"] = feature.value
                
                # Mark stage completion
                if '_transformation_stages' in record:
                    record['_transformation_stages'].append('feature_extraction')
                
                feature_sets.append(feature_set)
                
            except Exception as e:
                self.logger.warning(f"Failed to extract features from record: {e}")
                record['_transformation_success'] = False
                record['_transformation_error'] = str(e)
        
        return feature_sets
    
    async def _execute_aggregation_stage(self, data: List[Dict[str, Any]], 
                                       config: Dict[str, Any]) -> List[AggregationResult]:
        """Execute data aggregation stage"""
        aggregation_results = []
        
        try:
            # Apply aggregation rules to the dataset
            results = await self.aggregator.aggregate_data(data)
            aggregation_results.extend(results)
            
            # Add aggregation metadata to records
            for record in data:
                if '_transformation_stages' in record:
                    record['_transformation_stages'].append('aggregation')
            
            self.logger.info(f"Generated {len(aggregation_results)} aggregation results")
            
        except Exception as e:
            self.logger.error(f"Aggregation stage failed: {e}")
        
        return aggregation_results
    
    async def _execute_enrichment_stage(self, data: List[Dict[str, Any]], 
                                      config: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Execute data enrichment stage"""
        enriched_data = []
        enrichment_metadata = {
            'total_records_enriched': 0,
            'enrichment_rules_applied': {},
            'enrichment_success_rate': 0.0
        }
        
        # Use enricher context manager for HTTP sessions
        async with self.enricher:
            # Enrich each record
            for record in data:
                try:
                    enriched_record = await self.enricher.enrich_data(record)
                    
                    # Track enrichment metadata
                    if '_enrichment_metadata' in enriched_record:
                        metadata = enriched_record['_enrichment_metadata']
                        enrichment_metadata['total_records_enriched'] += 1
                        
                        for enrichment in metadata.get('enrichments_applied', []):
                            rule_id = enrichment['rule_id']
                            if rule_id not in enrichment_metadata['enrichment_rules_applied']:
                                enrichment_metadata['enrichment_rules_applied'][rule_id] = 0
                            enrichment_metadata['enrichment_rules_applied'][rule_id] += 1
                    
                    # Mark stage completion
                    if '_transformation_stages' in enriched_record:
                        enriched_record['_transformation_stages'].append('enrichment')
                    
                    enriched_data.append(enriched_record)
                    
                except Exception as e:
                    self.logger.warning(f"Failed to enrich record: {e}")
                    record['_transformation_success'] = False
                    record['_transformation_error'] = str(e)
                    enriched_data.append(record)
        
        # Calculate enrichment success rate
        if data:
            enrichment_metadata['enrichment_success_rate'] = (
                enrichment_metadata['total_records_enriched'] / len(data)
            )
        
        return enriched_data, enrichment_metadata
    
    async def _execute_validation_stage(self, data: List[Dict[str, Any]], 
                                      config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute data validation stage"""
        validated_data = []
        quality_threshold = config.get('quality_threshold', self.pipeline_config['quality_threshold'])
        
        # Validate each record
        for record in data:
            try:
                # Check transformation success
                if not record.get('_transformation_success', True):
                    self.logger.debug(f"Skipping failed record in validation")
                    validated_data.append(record)
                    continue
                
                # Validate required fields
                required_fields = ['id', 'title', 'platform']
                missing_fields = [field for field in required_fields if not record.get(field)]
                
                if missing_fields:
                    record['_validation_errors'] = f"Missing required fields: {', '.join(missing_fields)}"
                    record['_transformation_success'] = False
                else:
                    # Validate data quality
                    data_quality_score = self._calculate_record_quality_score(record)
                    record['_data_quality_score'] = data_quality_score
                    
                    if data_quality_score < quality_threshold:
                        record['_validation_warnings'] = f"Low data quality score: {data_quality_score:.2f}"
                    
                    # Mark stage completion
                    if '_transformation_stages' in record:
                        record['_transformation_stages'].append('validation')
                
                validated_data.append(record)
                
            except Exception as e:
                self.logger.warning(f"Validation failed for record: {e}")
                record['_validation_errors'] = str(e)
                record['_transformation_success'] = False
                validated_data.append(record)
        
        return validated_data
    
    async def _execute_finalization_stage(self, data: List[Dict[str, Any]], 
                                        config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute finalization stage"""
        finalized_data = []
        
        for record in data:
            try:
                # Add final transformation metadata
                record['_transformation_completed_at'] = datetime.now().isoformat()
                record['_transformation_version'] = '1.0'
                
                # Clean up internal fields if requested
                if config.get('remove_internal_fields', False):
                    internal_fields = [key for key in record.keys() if key.startswith('_')]
                    for field in internal_fields:
                        if field not in ['_transformation_success', '_data_quality_score']:
                            del record[field]
                
                # Mark stage completion
                if '_transformation_stages' in record:
                    record['_transformation_stages'].append('finalization')
                
                finalized_data.append(record)
                
            except Exception as e:
                self.logger.warning(f"Finalization failed for record: {e}")
                finalized_data.append(record)
        
        return finalized_data
    
    def _calculate_record_quality_score(self, record: Dict[str, Any]) -> float:
        """Calculate quality score for a single record"""
        quality_factors = []
        
        # Data completeness
        essential_fields = ['id', 'title', 'platform', 'view_count', 'upload_date']
        present_fields = sum(1 for field in essential_fields if record.get(field) is not None)
        completeness_score = present_fields / len(essential_fields)
        quality_factors.append(completeness_score)
        
        # Data validity
        validity_score = 1.0
        if record.get('view_count', 0) < 0:
            validity_score -= 0.2
        if record.get('like_count', 0) < 0:
            validity_score -= 0.2
        
        quality_factors.append(max(0.0, validity_score))
        
        # Enrichment quality
        enrichment_score = 0.5  # Default neutral
        if '_enrichment_metadata' in record:
            metadata = record['_enrichment_metadata']
            enrichments_applied = len(metadata.get('enrichments_applied', []))
            enrichment_score = min(1.0, enrichments_applied / 5)  # Scale based on enrichments
        
        quality_factors.append(enrichment_score)
        
        return sum(quality_factors) / len(quality_factors)
    
    def _calculate_overall_quality(self, quality_reports: List[DataQualityReport], 
                                 original_count: int, final_count: int) -> Dict[str, Any]:
        """Calculate overall quality metrics for the transformation"""
        if not quality_reports:
            return {
                'overall_quality': 0.0,
                'data_retention_rate': final_count / original_count if original_count > 0 else 0.0,
                'quality_distribution': {}
            }
        
        # Calculate average quality scores
        overall_scores = [report.overall_score for report in quality_reports]
        completeness_scores = [report.completeness_score for report in quality_reports]
        accuracy_scores = [report.accuracy_score for report in quality_reports]
        
        # Quality distribution
        quality_levels = [report.quality_level.value for report in quality_reports]
        quality_distribution = {}
        for level in quality_levels:
            quality_distribution[level] = quality_distribution.get(level, 0) + 1
        
        return {
            'overall_quality': sum(overall_scores) / len(overall_scores),
            'completeness_score': sum(completeness_scores) / len(completeness_scores),
            'accuracy_score': sum(accuracy_scores) / len(accuracy_scores),
            'data_retention_rate': final_count / original_count if original_count > 0 else 0.0,
            'quality_distribution': quality_distribution,
            'total_quality_assessments': len(quality_reports),
            'average_issues_per_record': sum(len(report.issues) for report in quality_reports) / len(quality_reports)
        }
    
    def _update_transformation_stats(self, record_count: int, processing_time: float, 
                                   success_rate: float, success: bool) -> None:
        """Update transformation statistics"""
        self.transformation_stats['total_jobs'] += 1
        self.transformation_stats['total_records_processed'] += record_count
        
        if success:
            self.transformation_stats['successful_jobs'] += 1
        else:
            self.transformation_stats['failed_jobs'] += 1
        
        if processing_time > 0:
            self.transformation_stats['processing_times'].append(processing_time)
        
        if success_rate > 0:
            self.transformation_stats['quality_scores'].append(success_rate)
    
    # Public API methods
    def get_transformation_stats(self) -> Dict[str, Any]:
        """Get comprehensive transformation statistics"""
        stats = self.transformation_stats.copy()
        
        # Calculate additional metrics
        if stats['processing_times']:
            stats['average_processing_time'] = sum(stats['processing_times']) / len(stats['processing_times'])
            stats['total_processing_time'] = sum(stats['processing_times'])
        else:
            stats['average_processing_time'] = 0
            stats['total_processing_time'] = 0
        
        if stats['quality_scores']:
            stats['average_success_rate'] = sum(stats['quality_scores']) / len(stats['quality_scores'])
        else:
            stats['average_success_rate'] = 0
        
        total_jobs = stats['total_jobs']
        if total_jobs > 0:
            stats['job_success_rate'] = (stats['successful_jobs'] / total_jobs) * 100
        else:
            stats['job_success_rate'] = 0
        
        # Add component statistics
        stats['component_stats'] = {
            'normalizer': self.normalizer.get_normalization_stats(),
            'feature_extractor': self.feature_extractor.get_extraction_stats(),
            'aggregator': self.aggregator.get_aggregation_stats(),
            'enricher': self.enricher.get_enrichment_stats()
        }
        
        return stats
    
    def get_active_jobs(self) -> Dict[str, Dict[str, Any]]:
        """Get information about active transformation jobs"""
        active_jobs_info = {}
        
        for job_id, job in self.active_jobs.items():
            active_jobs_info[job_id] = {
                'job_id': job.job_id,
                'status': job.status,
                'current_stage': job.current_stage.value if job.current_stage else None,
                'progress': job.progress,
                'created_at': job.created_at.isoformat(),
                'transformation_mode': job.transformation_mode.value,
                'record_count': len(job.source_data),
                'stages': [stage.value for stage in job.stages]
            }
        
        return active_jobs_info
    
    async def cancel_job(self, job_id: str) -> bool:
        """Cancel an active transformation job"""
        if job_id in self.active_jobs:
            job = self.active_jobs[job_id]
            job.status = "cancelled"
            self.logger.info(f"Cancelled transformation job {job_id}")
            return True
        else:
            self.logger.warning(f"Job {job_id} not found or already completed")
            return False
    
    async def cleanup_completed_jobs(self, older_than_hours: int = 24) -> int:
        """Clean up completed jobs older than specified hours"""
        cutoff_time = datetime.now() - timedelta(hours=older_than_hours)
        jobs_to_remove = []
        
        for job_id, job in self.active_jobs.items():
            if (job.status in ['completed', 'failed', 'cancelled'] and 
                job.created_at < cutoff_time):
                jobs_to_remove.append(job_id)
        
        for job_id in jobs_to_remove:
            del self.active_jobs[job_id]
        
        if jobs_to_remove:
            self.logger.info(f"Cleaned up {len(jobs_to_remove)} completed transformation jobs")
        
        return len(jobs_to_remove)
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on all transformation components"""
        health_status = {
            'overall_healthy': True,
            'timestamp': datetime.now().isoformat(),
            'components': {}
        }
        
        # Check each component
        components = {
            'normalizer': self.normalizer,
            'feature_extractor': self.feature_extractor,
            'aggregator': self.aggregator,
            'enricher': self.enricher
        }
        
        for name, component in components.items():
            try:
                # Basic health check - verify component has stats
                if hasattr(component, 'get_normalization_stats'):
                    stats = component.get_normalization_stats()
                elif hasattr(component, 'get_extraction_stats'):
                    stats = component.get_extraction_stats()
                elif hasattr(component, 'get_aggregation_stats'):
                    stats = component.get_aggregation_stats()
                elif hasattr(component, 'get_enrichment_stats'):
                    stats = component.get_enrichment_stats()
                else:
                    stats = {}
                
                health_status['components'][name] = {
                    'healthy': True,
                    'message': 'Component operational',
                    'last_activity': stats.get('total_operations', 0) if stats else 0
                }
                
            except Exception as e:
                health_status['components'][name] = {
                    'healthy': False,
                    'message': f'Component error: {e}'
                }
                health_status['overall_healthy'] = False
        
        # Check active jobs
        health_status['active_jobs'] = len(self.active_jobs)
        health_status['system_load'] = 'normal' if len(self.active_jobs) < 5 else 'high'
        
        return health_status
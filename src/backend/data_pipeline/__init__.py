"""
Data Pipeline & ETL Package for Auriel AI MVP
Handles data ingestion, transformation, and export systems
"""

# Core ingestion components
from .video_metadata_extractor import VideoMetadataExtractor
from .platform_api_integrator import PlatformAPIIntegrator, PlatformType
from .webhook_processor import WebhookProcessor, WebhookEventType, PlatformWebhookType
from .batch_importer import BatchImporter, ImportSourceType
from .pipeline_orchestrator import DataPipelineOrchestrator

# Data transformation components
from .data_normalizer import DataNormalizer, DataQualityReport, DataQualityLevel, NormalizationRule
from .feature_extractor import FeatureExtractor, FeatureSet, Feature, FeatureType, FeatureCategory
from .data_aggregator import DataAggregator, AggregationResult, AggregationType, TimeWindow, AggregationDimension
from .data_enricher import DataEnricher, EnrichmentResult, EnrichmentType, EnrichmentPriority

# Master transformation orchestrator
from .transformation_orchestrator import DataTransformationOrchestrator, TransformationResult, TransformationStage, TransformationMode

__all__ = [
    # Core ingestion
    'VideoMetadataExtractor',
    'PlatformAPIIntegrator',
    'PlatformType',
    'WebhookProcessor',
    'WebhookEventType',
    'PlatformWebhookType',
    'BatchImporter',
    'ImportSourceType',
    'DataPipelineOrchestrator',
    
    # Data transformation
    'DataNormalizer',
    'DataQualityReport',
    'DataQualityLevel',
    'NormalizationRule',
    'FeatureExtractor',
    'FeatureSet',
    'Feature',
    'FeatureType',
    'FeatureCategory',
    'DataAggregator',
    'AggregationResult',
    'AggregationType',
    'TimeWindow',
    'AggregationDimension',
    'DataEnricher',
    'EnrichmentResult',
    'EnrichmentType',
    'EnrichmentPriority',
    
    # Master orchestrator
    'DataTransformationOrchestrator',
    'TransformationResult',
    'TransformationStage',
    'TransformationMode'
]
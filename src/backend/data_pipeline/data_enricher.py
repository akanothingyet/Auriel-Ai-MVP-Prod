"""
Data Enrichment Pipeline for Auriel AI MVP
Enriches data with additional insights, external data, and computed features
"""

import json
import logging
import asyncio
import aiohttp
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Any, Union, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import re
import hashlib
from urllib.parse import urlparse
import math

class EnrichmentType(Enum):
    EXTERNAL_API = "external_api"
    COMPUTED_FIELD = "computed_field"
    LOOKUP_TABLE = "lookup_table"
    ML_INFERENCE = "ml_inference"
    CROSS_REFERENCE = "cross_reference"
    HISTORICAL_ANALYSIS = "historical_analysis"
    SENTIMENT_ANALYSIS = "sentiment_analysis"
    CONTENT_CLASSIFICATION = "content_classification"

class EnrichmentPriority(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    OPTIONAL = "optional"

@dataclass
class EnrichmentRule:
    """Configuration for data enrichment rules"""
    rule_id: str
    name: str
    enrichment_type: EnrichmentType
    source_fields: List[str]
    target_fields: List[str]
    priority: EnrichmentPriority
    enrichment_function: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    conditions: Dict[str, Any] = field(default_factory=dict)
    cache_ttl: int = 3600  # Cache time-to-live in seconds
    retry_attempts: int = 3
    timeout_seconds: int = 30
    enabled: bool = True

@dataclass
class EnrichmentResult:
    """Result of data enrichment"""
    rule_id: str
    enriched_fields: Dict[str, Any]
    confidence_score: float
    processing_time: float
    data_source: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)

class DataEnricher:
    """
    Comprehensive data enrichment engine that adds value to existing data
    through external APIs, computed fields, ML inference, and cross-referencing
    """
    
    def __init__(self, database_client=None, cache_client=None, config: Optional[Dict] = None):
        """
        Initialize the data enricher
        
        Args:
            database_client: Database client for storing enriched data
            cache_client: Redis cache for caching enrichment results
            config: Enrichment configuration
        """
        self.db = database_client
        self.cache = cache_client
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # HTTP session for external API calls
        self.http_session = None
        
        # Enrichment rules registry
        self.enrichment_rules: Dict[str, EnrichmentRule] = {}
        
        # Lookup tables for quick enrichment
        self.lookup_tables = {
            'platform_metadata': {},
            'content_categories': {},
            'creator_profiles': {},
            'viral_patterns': {},
            'geographic_data': {}
        }
        
        # Statistics tracking
        self.enrichment_stats = {
            'total_enrichments': 0,
            'successful_enrichments': 0,
            'failed_enrichments': 0,
            'processing_times': [],
            'rules_executed': {},
            'cache_hits': 0,
            'cache_misses': 0,
            'api_calls_made': 0,
            'enrichment_types': {}
        }
        
        # Load default enrichment rules and lookup tables
        self._load_default_enrichment_rules()
        self._initialize_lookup_tables()
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.http_session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.config.get('http_timeout', 30))
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.http_session:
            await self.http_session.close()
    
    async def enrich_data(self, data_record: Dict[str, Any], 
                         rule_ids: Optional[List[str]] = None,
                         priority_filter: Optional[EnrichmentPriority] = None) -> Dict[str, Any]:
        """
        Enrich a single data record
        
        Args:
            data_record: Data record to enrich
            rule_ids: Specific rules to apply (None for all enabled rules)
            priority_filter: Only apply rules of this priority or higher
            
        Returns:
            Enriched data record
        """
        start_time = datetime.now()
        
        try:
            enriched_record = data_record.copy()
            enrichment_metadata = {
                'enrichments_applied': [],
                'enrichment_timestamp': datetime.now().isoformat(),
                'enrichment_confidence': {}
            }
            
            # Determine rules to apply
            rules_to_apply = self._get_applicable_rules(rule_ids, priority_filter)
            
            # Apply enrichment rules in priority order
            for rule in rules_to_apply:
                try:
                    # Check if rule conditions are met
                    if not self._check_rule_conditions(data_record, rule.conditions):
                        continue
                    
                    # Apply enrichment
                    enrichment_result = await self._apply_enrichment_rule(enriched_record, rule)
                    
                    if enrichment_result and enrichment_result.enriched_fields:
                        # Add enriched fields to record
                        enriched_record.update(enrichment_result.enriched_fields)
                        
                        # Track enrichment metadata
                        enrichment_metadata['enrichments_applied'].append({
                            'rule_id': rule.rule_id,
                            'rule_name': rule.name,
                            'enrichment_type': rule.enrichment_type.value,
                            'fields_added': list(enrichment_result.enriched_fields.keys()),
                            'confidence': enrichment_result.confidence_score,
                            'processing_time': enrichment_result.processing_time
                        })
                        
                        enrichment_metadata['enrichment_confidence'][rule.rule_id] = enrichment_result.confidence_score
                    
                    # Track rule execution
                    if rule.rule_id not in self.enrichment_stats['rules_executed']:
                        self.enrichment_stats['rules_executed'][rule.rule_id] = 0
                    self.enrichment_stats['rules_executed'][rule.rule_id] += 1
                    
                except Exception as e:
                    self.logger.error(f"Error applying enrichment rule {rule.rule_id}: {e}")
                    self.enrichment_stats['failed_enrichments'] += 1
            
            # Add enrichment metadata to record
            enriched_record['_enrichment_metadata'] = enrichment_metadata
            
            # Update statistics
            processing_time = (datetime.now() - start_time).total_seconds()
            self.enrichment_stats['total_enrichments'] += 1
            self.enrichment_stats['successful_enrichments'] += 1
            self.enrichment_stats['processing_times'].append(processing_time)
            
            self.logger.info(f"Enriched record with {len(enrichment_metadata['enrichments_applied'])} enrichments")
            
            return enriched_record
            
        except Exception as e:
            self.logger.error(f"Error enriching data record: {e}")
            self.enrichment_stats['failed_enrichments'] += 1
            return data_record
    
    async def enrich_data_batch(self, data_records: List[Dict[str, Any]], 
                              parallel_processing: bool = True,
                              batch_size: int = None) -> List[Dict[str, Any]]:
        """
        Enrich multiple data records
        
        Args:
            data_records: List of data records to enrich
            parallel_processing: Whether to use parallel processing
            batch_size: Size of batches for processing
            
        Returns:
            List of enriched data records
        """
        if not batch_size:
            batch_size = self.config.get('enrichment_batch_size', 10)
        
        enriched_records = []
        
        if parallel_processing and len(data_records) > 1:
            # Process in batches with concurrency limit
            semaphore = asyncio.Semaphore(self.config.get('max_concurrent_enrichments', 5))
            
            async def enrich_single(record):
                async with semaphore:
                    return await self.enrich_data(record)
            
            # Process in batches
            for i in range(0, len(data_records), batch_size):
                batch = data_records[i:i + batch_size]
                
                results = await asyncio.gather(
                    *[enrich_single(record) for record in batch],
                    return_exceptions=True
                )
                
                # Handle exceptions
                for j, result in enumerate(results):
                    if isinstance(result, Exception):
                        self.logger.error(f"Error enriching batch record {i + j}: {result}")
                        enriched_records.append(batch[j])  # Return original record
                    else:
                        enriched_records.append(result)
        else:
            # Sequential processing
            for record in data_records:
                enriched_record = await self.enrich_data(record)
                enriched_records.append(enriched_record)
        
        return enriched_records
    
    async def _apply_enrichment_rule(self, data_record: Dict[str, Any], 
                                   rule: EnrichmentRule) -> Optional[EnrichmentResult]:
        """Apply a single enrichment rule"""
        start_time = datetime.now()
        
        try:
            # Check cache first
            cache_key = self._generate_cache_key(data_record, rule)
            if self.cache and rule.cache_ttl > 0:
                # In real implementation, check cache here
                pass
            
            enriched_fields = {}
            confidence_score = 1.0
            data_source = "computed"
            errors = []
            
            # Apply enrichment based on type
            if rule.enrichment_type == EnrichmentType.EXTERNAL_API:
                enriched_fields, confidence_score, data_source = await self._enrich_with_external_api(
                    data_record, rule
                )
            
            elif rule.enrichment_type == EnrichmentType.COMPUTED_FIELD:
                enriched_fields, confidence_score = await self._enrich_with_computed_fields(
                    data_record, rule
                )
            
            elif rule.enrichment_type == EnrichmentType.LOOKUP_TABLE:
                enriched_fields, confidence_score = await self._enrich_with_lookup_table(
                    data_record, rule
                )
            
            elif rule.enrichment_type == EnrichmentType.ML_INFERENCE:
                enriched_fields, confidence_score = await self._enrich_with_ml_inference(
                    data_record, rule
                )
            
            elif rule.enrichment_type == EnrichmentType.CROSS_REFERENCE:
                enriched_fields, confidence_score = await self._enrich_with_cross_reference(
                    data_record, rule
                )
            
            elif rule.enrichment_type == EnrichmentType.HISTORICAL_ANALYSIS:
                enriched_fields, confidence_score = await self._enrich_with_historical_analysis(
                    data_record, rule
                )
            
            elif rule.enrichment_type == EnrichmentType.SENTIMENT_ANALYSIS:
                enriched_fields, confidence_score = await self._enrich_with_sentiment_analysis(
                    data_record, rule
                )
            
            elif rule.enrichment_type == EnrichmentType.CONTENT_CLASSIFICATION:
                enriched_fields, confidence_score = await self._enrich_with_content_classification(
                    data_record, rule
                )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Create enrichment result
            result = EnrichmentResult(
                rule_id=rule.rule_id,
                enriched_fields=enriched_fields,
                confidence_score=confidence_score,
                processing_time=processing_time,
                data_source=data_source,
                timestamp=datetime.now(),
                metadata={
                    'enrichment_type': rule.enrichment_type.value,
                    'source_fields': rule.source_fields,
                    'target_fields': rule.target_fields
                },
                errors=errors
            )
            
            # Cache result if applicable
            if self.cache and rule.cache_ttl > 0 and enriched_fields:
                # In real implementation, cache the result here
                pass
            
            # Update type statistics
            enrichment_type = rule.enrichment_type.value
            if enrichment_type not in self.enrichment_stats['enrichment_types']:
                self.enrichment_stats['enrichment_types'][enrichment_type] = 0
            self.enrichment_stats['enrichment_types'][enrichment_type] += 1
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error applying enrichment rule {rule.rule_id}: {e}")
            return None
    
    async def _enrich_with_external_api(self, data_record: Dict[str, Any], 
                                      rule: EnrichmentRule) -> Tuple[Dict[str, Any], float, str]:
        """Enrich data using external APIs"""
        enriched_fields = {}
        confidence_score = 1.0
        data_source = "external_api"
        
        try:
            if not self.http_session:
                await self.__aenter__()
            
            api_config = rule.parameters.get('api_config', {})
            api_url = api_config.get('url', '')
            api_key = api_config.get('api_key', '')
            
            if rule.enrichment_function == 'youtube_api_enrichment':
                enriched_fields = await self._call_youtube_api(data_record, api_config)
            
            elif rule.enrichment_function == 'social_media_metrics':
                enriched_fields = await self._call_social_media_api(data_record, api_config)
            
            elif rule.enrichment_function == 'content_moderation_api':
                enriched_fields = await self._call_content_moderation_api(data_record, api_config)
            
            elif rule.enrichment_function == 'trend_analysis_api':
                enriched_fields = await self._call_trend_analysis_api(data_record, api_config)
            
            else:
                # Generic API call
                enriched_fields = await self._make_generic_api_call(data_record, rule)
            
            self.enrichment_stats['api_calls_made'] += 1
            
        except Exception as e:
            self.logger.error(f"Error with external API enrichment: {e}")
            confidence_score = 0.0
        
        return enriched_fields, confidence_score, data_source
    
    async def _enrich_with_computed_fields(self, data_record: Dict[str, Any], 
                                         rule: EnrichmentRule) -> Tuple[Dict[str, Any], float]:
        """Enrich data with computed fields"""
        enriched_fields = {}
        confidence_score = 1.0
        
        try:
            if rule.enrichment_function == 'engagement_metrics':
                enriched_fields = self._compute_engagement_metrics(data_record)
            
            elif rule.enrichment_function == 'viral_potential_score':
                enriched_fields = self._compute_viral_potential_score(data_record)
            
            elif rule.enrichment_function == 'content_quality_score':
                enriched_fields = self._compute_content_quality_score(data_record)
            
            elif rule.enrichment_function == 'trending_score':
                enriched_fields = self._compute_trending_score(data_record)
            
            elif rule.enrichment_function == 'optimization_recommendations':
                enriched_fields = self._compute_optimization_recommendations(data_record)
            
            elif rule.enrichment_function == 'performance_category':
                enriched_fields = self._compute_performance_category(data_record)
            
            elif rule.enrichment_function == 'audience_insights':
                enriched_fields = self._compute_audience_insights(data_record)
            
            elif rule.enrichment_function == 'temporal_insights':
                enriched_fields = self._compute_temporal_insights(data_record)
            
            else:
                # Generic computation
                enriched_fields = self._perform_generic_computation(data_record, rule)
            
        except Exception as e:
            self.logger.error(f"Error with computed field enrichment: {e}")
            confidence_score = 0.0
        
        return enriched_fields, confidence_score
    
    async def _enrich_with_lookup_table(self, data_record: Dict[str, Any], 
                                      rule: EnrichmentRule) -> Tuple[Dict[str, Any], float]:
        """Enrich data using lookup tables"""
        enriched_fields = {}
        confidence_score = 1.0
        
        try:
            lookup_table_name = rule.parameters.get('lookup_table', '')
            lookup_key_field = rule.parameters.get('lookup_key_field', '')
            
            if lookup_table_name in self.lookup_tables and lookup_key_field in data_record:
                lookup_key = data_record[lookup_key_field]
                lookup_table = self.lookup_tables[lookup_table_name]
                
                if lookup_key in lookup_table:
                    lookup_data = lookup_table[lookup_key]
                    
                    # Map lookup data to target fields
                    for target_field in rule.target_fields:
                        if target_field in lookup_data:
                            enriched_fields[target_field] = lookup_data[target_field]
                else:
                    confidence_score = 0.5  # Lower confidence if lookup key not found
            
        except Exception as e:
            self.logger.error(f"Error with lookup table enrichment: {e}")
            confidence_score = 0.0
        
        return enriched_fields, confidence_score
    
    async def _enrich_with_ml_inference(self, data_record: Dict[str, Any], 
                                      rule: EnrichmentRule) -> Tuple[Dict[str, Any], float]:
        """Enrich data using ML model inference"""
        enriched_fields = {}
        confidence_score = 1.0
        
        try:
            model_name = rule.parameters.get('model_name', '')
            
            if rule.enrichment_function == 'content_category_prediction':
                enriched_fields = await self._predict_content_category(data_record)
            
            elif rule.enrichment_function == 'viral_probability':
                enriched_fields = await self._predict_viral_probability(data_record)
            
            elif rule.enrichment_function == 'engagement_prediction':
                enriched_fields = await self._predict_engagement_metrics(data_record)
            
            elif rule.enrichment_function == 'audience_demographics':
                enriched_fields = await self._predict_audience_demographics(data_record)
            
            elif rule.enrichment_function == 'optimal_timing':
                enriched_fields = await self._predict_optimal_timing(data_record)
            
            else:
                # Generic ML inference
                enriched_fields = await self._perform_generic_ml_inference(data_record, rule)
            
        except Exception as e:
            self.logger.error(f"Error with ML inference enrichment: {e}")
            confidence_score = 0.0
        
        return enriched_fields, confidence_score
    
    async def _enrich_with_cross_reference(self, data_record: Dict[str, Any], 
                                         rule: EnrichmentRule) -> Tuple[Dict[str, Any], float]:
        """Enrich data by cross-referencing with other data sources"""
        enriched_fields = {}
        confidence_score = 1.0
        
        try:
            if rule.enrichment_function == 'creator_history_analysis':
                enriched_fields = await self._analyze_creator_history(data_record)
            
            elif rule.enrichment_function == 'similar_content_analysis':
                enriched_fields = await self._analyze_similar_content(data_record)
            
            elif rule.enrichment_function == 'platform_benchmarking':
                enriched_fields = await self._perform_platform_benchmarking(data_record)
            
            elif rule.enrichment_function == 'competitive_analysis':
                enriched_fields = await self._perform_competitive_analysis(data_record)
            
            else:
                # Generic cross-reference
                enriched_fields = await self._perform_generic_cross_reference(data_record, rule)
            
        except Exception as e:
            self.logger.error(f"Error with cross-reference enrichment: {e}")
            confidence_score = 0.0
        
        return enriched_fields, confidence_score
    
    async def _enrich_with_historical_analysis(self, data_record: Dict[str, Any], 
                                             rule: EnrichmentRule) -> Tuple[Dict[str, Any], float]:
        """Enrich data with historical trend analysis"""
        enriched_fields = {}
        confidence_score = 1.0
        
        try:
            if rule.enrichment_function == 'performance_trend':
                enriched_fields = await self._analyze_performance_trend(data_record)
            
            elif rule.enrichment_function == 'seasonal_patterns':
                enriched_fields = await self._analyze_seasonal_patterns(data_record)
            
            elif rule.enrichment_function == 'growth_trajectory':
                enriched_fields = await self._analyze_growth_trajectory(data_record)
            
            elif rule.enrichment_function == 'market_position':
                enriched_fields = await self._analyze_market_position(data_record)
            
            else:
                # Generic historical analysis
                enriched_fields = await self._perform_generic_historical_analysis(data_record, rule)
            
        except Exception as e:
            self.logger.error(f"Error with historical analysis enrichment: {e}")
            confidence_score = 0.0
        
        return enriched_fields, confidence_score
    
    async def _enrich_with_sentiment_analysis(self, data_record: Dict[str, Any], 
                                            rule: EnrichmentRule) -> Tuple[Dict[str, Any], float]:
        """Enrich data with sentiment analysis"""
        enriched_fields = {}
        confidence_score = 1.0
        
        try:
            # Analyze title sentiment
            title = data_record.get('title', '')
            if title:
                title_sentiment = self._analyze_text_sentiment(title)
                enriched_fields['title_sentiment'] = title_sentiment['sentiment']
                enriched_fields['title_sentiment_score'] = title_sentiment['score']
                enriched_fields['title_sentiment_confidence'] = title_sentiment['confidence']
            
            # Analyze description sentiment
            description = data_record.get('description', '')
            if description:
                desc_sentiment = self._analyze_text_sentiment(description)
                enriched_fields['description_sentiment'] = desc_sentiment['sentiment']
                enriched_fields['description_sentiment_score'] = desc_sentiment['score']
                enriched_fields['description_sentiment_confidence'] = desc_sentiment['confidence']
            
            # Overall content sentiment
            if title or description:
                combined_text = f"{title} {description}"
                overall_sentiment = self._analyze_text_sentiment(combined_text)
                enriched_fields['overall_sentiment'] = overall_sentiment['sentiment']
                enriched_fields['overall_sentiment_score'] = overall_sentiment['score']
                
                confidence_score = overall_sentiment['confidence']
            
        except Exception as e:
            self.logger.error(f"Error with sentiment analysis enrichment: {e}")
            confidence_score = 0.0
        
        return enriched_fields, confidence_score
    
    async def _enrich_with_content_classification(self, data_record: Dict[str, Any], 
                                                rule: EnrichmentRule) -> Tuple[Dict[str, Any], float]:
        """Enrich data with content classification"""
        enriched_fields = {}
        confidence_score = 1.0
        
        try:
            title = data_record.get('title', '')
            description = data_record.get('description', '')
            tags = data_record.get('tags', [])
            
            # Content category classification
            content_category = self._classify_content_category(title, description, tags)
            enriched_fields['ai_content_category'] = content_category['category']
            enriched_fields['content_category_confidence'] = content_category['confidence']
            
            # Content type classification
            content_type = self._classify_content_type(title, description)
            enriched_fields['ai_content_type'] = content_type['type']
            enriched_fields['content_type_confidence'] = content_type['confidence']
            
            # Topic extraction
            topics = self._extract_topics(title, description)
            enriched_fields['extracted_topics'] = topics['topics']
            enriched_fields['topic_extraction_confidence'] = topics['confidence']
            
            # Language detection
            language = self._detect_content_language(title, description)
            enriched_fields['detected_language'] = language['language']
            enriched_fields['language_confidence'] = language['confidence']
            
            # Content maturity rating
            maturity_rating = self._assess_content_maturity(title, description)
            enriched_fields['maturity_rating'] = maturity_rating['rating']
            enriched_fields['maturity_confidence'] = maturity_rating['confidence']
            
            confidence_score = (
                content_category['confidence'] + 
                content_type['confidence'] + 
                topics['confidence'] + 
                language['confidence'] + 
                maturity_rating['confidence']
            ) / 5
            
        except Exception as e:
            self.logger.error(f"Error with content classification enrichment: {e}")
            confidence_score = 0.0
        
        return enriched_fields, confidence_score
    
    # Computation methods for enrichment
    def _compute_engagement_metrics(self, data_record: Dict[str, Any]) -> Dict[str, Any]:
        """Compute advanced engagement metrics"""
        metrics = {}
        
        view_count = data_record.get('view_count', 0)
        like_count = data_record.get('like_count', 0)
        comment_count = data_record.get('comment_count', 0)
        share_count = data_record.get('share_count', 0)
        
        if view_count > 0:
            # Basic engagement rates
            metrics['like_rate'] = round((like_count / view_count) * 100, 2)
            metrics['comment_rate'] = round((comment_count / view_count) * 100, 2)
            
            if share_count > 0:
                metrics['share_rate'] = round((share_count / view_count) * 100, 2)
            
            # Composite engagement score
            total_engagement = like_count + comment_count + share_count
            metrics['engagement_rate'] = round((total_engagement / view_count) * 100, 2)
            
            # Engagement velocity (engagement per hour since upload)
            upload_date = data_record.get('upload_date')
            if upload_date:
                try:
                    from dateutil.parser import parse
                    upload_dt = parse(upload_date)
                    hours_since_upload = max(1, (datetime.now(upload_dt.tzinfo) - upload_dt).total_seconds() / 3600)
                    metrics['engagement_velocity'] = round(total_engagement / hours_since_upload, 2)
                except:
                    pass
            
            # Engagement distribution
            if total_engagement > 0:
                metrics['like_share_of_engagement'] = round((like_count / total_engagement) * 100, 2)
                metrics['comment_share_of_engagement'] = round((comment_count / total_engagement) * 100, 2)
                if share_count > 0:
                    metrics['share_share_of_engagement'] = round((share_count / total_engagement) * 100, 2)
        
        return metrics
    
    def _compute_viral_potential_score(self, data_record: Dict[str, Any]) -> Dict[str, Any]:
        """Compute viral potential score"""
        score = 0.0
        factors = {}
        
        # Engagement factor (40% weight)
        view_count = data_record.get('view_count', 0)
        like_count = data_record.get('like_count', 0)
        share_count = data_record.get('share_count', 0)
        comment_count = data_record.get('comment_count', 0)
        
        if view_count > 0:
            engagement_rate = (like_count + share_count + comment_count) / view_count
            engagement_factor = min(1.0, engagement_rate * 10)  # Scale to 0-1
            score += engagement_factor * 0.4
            factors['engagement_factor'] = engagement_factor
        
        # Content quality factor (30% weight)
        title = data_record.get('title', '')
        description = data_record.get('description', '')
        
        quality_score = 0
        if title:
            # Optimal title length
            if 30 <= len(title) <= 100:
                quality_score += 0.3
            # Emotional triggers
            emotional_words = ['amazing', 'incredible', 'shocking', 'unbelievable', 'epic']
            if any(word in title.lower() for word in emotional_words):
                quality_score += 0.3
            # Questions or numbers
            if '?' in title or re.search(r'\d+', title):
                quality_score += 0.2
            # Not all caps
            if not title.isupper():
                quality_score += 0.2
        
        content_factor = min(1.0, quality_score)
        score += content_factor * 0.3
        factors['content_quality_factor'] = content_factor
        
        # Timing factor (20% weight)
        timing_factor = 0.5  # Default neutral
        upload_date = data_record.get('upload_date')
        if upload_date:
            try:
                from dateutil.parser import parse
                upload_dt = parse(upload_date)
                hour = upload_dt.hour
                weekday = upload_dt.weekday()
                
                # Prime time posting
                if 18 <= hour <= 22:
                    timing_factor = 1.0
                elif 12 <= hour <= 17 or 7 <= hour <= 11:
                    timing_factor = 0.8
                
                # Weekend bonus
                if weekday >= 5:
                    timing_factor = min(1.0, timing_factor + 0.2)
                
            except:
                pass
        
        score += timing_factor * 0.2
        factors['timing_factor'] = timing_factor
        
        # Platform factor (10% weight)
        platform = data_record.get('platform', '').lower()
        platform_factor = {
            'tiktok': 1.0,
            'youtube': 0.8,
            'instagram': 0.7,
            'facebook': 0.6
        }.get(platform, 0.5)
        
        score += platform_factor * 0.1
        factors['platform_factor'] = platform_factor
        
        return {
            'viral_potential_score': round(score, 3),
            'viral_potential_factors': factors,
            'viral_potential_category': 'high' if score > 0.7 else 'medium' if score > 0.4 else 'low'
        }
    
    def _compute_content_quality_score(self, data_record: Dict[str, Any]) -> Dict[str, Any]:
        """Compute content quality score"""
        quality_factors = []
        
        # Title quality
        title = data_record.get('title', '')
        if title:
            title_score = 0
            # Length optimization
            if 20 <= len(title) <= 120:
                title_score += 0.25
            # Proper capitalization
            if title[0].isupper() and not title.isupper():
                title_score += 0.25
            # No excessive punctuation
            if title.count('!') <= 2 and title.count('?') <= 2:
                title_score += 0.25
            # Readability
            if len(title.split()) >= 3:
                title_score += 0.25
            
            quality_factors.append(title_score)
        
        # Description quality
        description = data_record.get('description', '')
        if description:
            desc_score = 0
            # Good length
            if 50 <= len(description) <= 2000:
                desc_score += 0.3
            # Structure (line breaks)
            if '\n' in description:
                desc_score += 0.2
            # Multiple sentences
            if len(description.split('.')) > 1:
                desc_score += 0.2
            # Not all caps
            if not description.isupper():
                desc_score += 0.2
            # Contains useful information
            if any(word in description.lower() for word in ['how', 'what', 'when', 'where', 'why']):
                desc_score += 0.1
            
            quality_factors.append(desc_score)
        
        # Technical quality
        tech_score = 0
        if data_record.get('thumbnail_url'):
            tech_score += 0.3
        if data_record.get('duration_seconds', 0) > 0:
            tech_score += 0.3
        if data_record.get('tags'):
            tech_score += 0.2
        if data_record.get('creator_name'):
            tech_score += 0.2
        
        quality_factors.append(tech_score)
        
        overall_score = sum(quality_factors) / len(quality_factors) if quality_factors else 0
        
        return {
            'content_quality_score': round(overall_score, 3),
            'quality_grade': 'A' if overall_score > 0.8 else 'B' if overall_score > 0.6 else 'C' if overall_score > 0.4 else 'D',
            'quality_factors': {
                'title_quality': quality_factors[0] if len(quality_factors) > 0 else 0,
                'description_quality': quality_factors[1] if len(quality_factors) > 1 else 0,
                'technical_quality': quality_factors[2] if len(quality_factors) > 2 else 0
            }
        }
    
    def _compute_trending_score(self, data_record: Dict[str, Any]) -> Dict[str, Any]:
        """Compute trending score based on growth velocity"""
        trending_factors = {}
        
        # Growth velocity (views per time since upload)
        view_count = data_record.get('view_count', 0)
        upload_date = data_record.get('upload_date')
        
        if upload_date and view_count > 0:
            try:
                from dateutil.parser import parse
                upload_dt = parse(upload_date)
                hours_since_upload = max(1, (datetime.now(upload_dt.tzinfo) - upload_dt).total_seconds() / 3600)
                
                views_per_hour = view_count / hours_since_upload
                trending_factors['views_per_hour'] = round(views_per_hour, 2)
                
                # Engagement velocity
                like_count = data_record.get('like_count', 0)
                comment_count = data_record.get('comment_count', 0)
                share_count = data_record.get('share_count', 0)
                
                total_engagement = like_count + comment_count + share_count
                engagement_per_hour = total_engagement / hours_since_upload
                trending_factors['engagement_per_hour'] = round(engagement_per_hour, 2)
                
                # Trending score calculation
                if hours_since_upload <= 24:  # Recent content
                    # High velocity in first 24 hours indicates trending
                    trending_score = min(1.0, (views_per_hour / 1000) + (engagement_per_hour / 100))
                else:
                    # Sustained performance over time
                    trending_score = min(1.0, (views_per_hour / 500) + (engagement_per_hour / 50))
                
                trending_factors['trending_score'] = round(trending_score, 3)
                trending_factors['trending_category'] = (
                    'viral' if trending_score > 0.8 else
                    'trending' if trending_score > 0.5 else
                    'growing' if trending_score > 0.2 else
                    'stable'
                )
                
            except Exception as e:
                trending_factors['error'] = str(e)
        
        return trending_factors
    
    def _compute_optimization_recommendations(self, data_record: Dict[str, Any]) -> Dict[str, Any]:
        """Generate optimization recommendations"""
        recommendations = []
        priority_scores = {}
        
        # Title optimization
        title = data_record.get('title', '')
        if title:
            if len(title) < 20:
                recommendations.append({
                    'type': 'title_length',
                    'message': 'Consider making your title longer (20-60 characters optimal)',
                    'priority': 'medium'
                })
                priority_scores['title_length'] = 0.6
            elif len(title) > 120:
                recommendations.append({
                    'type': 'title_length',
                    'message': 'Consider shortening your title (under 120 characters)',
                    'priority': 'low'
                })
                priority_scores['title_length'] = 0.3
            
            if title.isupper():
                recommendations.append({
                    'type': 'title_formatting',
                    'message': 'Avoid using all caps in titles',
                    'priority': 'medium'
                })
                priority_scores['title_formatting'] = 0.5
        
        # Description optimization
        description = data_record.get('description', '')
        if not description:
            recommendations.append({
                'type': 'description_missing',
                'message': 'Add a description to improve discoverability',
                'priority': 'high'
            })
            priority_scores['description_missing'] = 0.8
        elif len(description) < 50:
            recommendations.append({
                'type': 'description_length',
                'message': 'Consider adding more detail to your description',
                'priority': 'medium'
            })
            priority_scores['description_length'] = 0.5
        
        # Engagement optimization
        view_count = data_record.get('view_count', 0)
        like_count = data_record.get('like_count', 0)
        comment_count = data_record.get('comment_count', 0)
        
        if view_count > 0:
            engagement_rate = (like_count + comment_count) / view_count
            if engagement_rate < 0.02:  # Less than 2% engagement
                recommendations.append({
                    'type': 'low_engagement',
                    'message': 'Try asking questions or adding calls-to-action to increase engagement',
                    'priority': 'high'
                })
                priority_scores['low_engagement'] = 0.9
        
        # Timing optimization
        upload_date = data_record.get('upload_date')
        if upload_date:
            try:
                from dateutil.parser import parse
                upload_dt = parse(upload_date)
                hour = upload_dt.hour
                
                if hour < 7 or hour > 23:
                    recommendations.append({
                        'type': 'posting_time',
                        'message': 'Consider posting during peak hours (7 AM - 11 PM) for better reach',
                        'priority': 'low'
                    })
                    priority_scores['posting_time'] = 0.3
            except:
                pass
        
        # Tag optimization
        tags = data_record.get('tags', [])
        if not tags:
            recommendations.append({
                'type': 'tags_missing',
                'message': 'Add relevant tags to improve discoverability',
                'priority': 'medium'
            })
            priority_scores['tags_missing'] = 0.6
        elif len(tags) < 3:
            recommendations.append({
                'type': 'more_tags',
                'message': 'Consider adding more relevant tags (3-10 is optimal)',
                'priority': 'low'
            })
            priority_scores['more_tags'] = 0.4
        
        # Calculate overall optimization score
        total_score = sum(priority_scores.values())
        max_possible = len(priority_scores)
        optimization_score = 1.0 - (total_score / max_possible) if max_possible > 0 else 1.0
        
        return {
            'optimization_recommendations': recommendations,
            'optimization_score': round(optimization_score, 3),
            'total_recommendations': len(recommendations),
            'high_priority_count': len([r for r in recommendations if r['priority'] == 'high'])
        }
    
    # Sentiment and classification methods
    def _analyze_text_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of text (simplified implementation)"""
        if not text:
            return {'sentiment': 'neutral', 'score': 0.0, 'confidence': 0.0}
        
        positive_words = [
            'amazing', 'awesome', 'great', 'excellent', 'fantastic', 'wonderful',
            'incredible', 'outstanding', 'perfect', 'brilliant', 'love', 'best',
            'beautiful', 'good', 'happy', 'exciting', 'fun', 'cool'
        ]
        
        negative_words = [
            'terrible', 'awful', 'horrible', 'bad', 'worst', 'disappointing',
            'frustrating', 'annoying', 'useless', 'pathetic', 'hate', 'boring',
            'stupid', 'ugly', 'sad', 'angry', 'disgusting'
        ]
        
        text_lower = text.lower()
        words = text_lower.split()
        
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            sentiment = 'positive'
            score = min(1.0, positive_count / len(words) * 10)
        elif negative_count > positive_count:
            sentiment = 'negative'
            score = max(-1.0, -negative_count / len(words) * 10)
        else:
            sentiment = 'neutral'
            score = 0.0
        
        # Calculate confidence based on the strength of sentiment indicators
        confidence = min(1.0, (positive_count + negative_count) / len(words) * 5) if words else 0.0
        
        return {
            'sentiment': sentiment,
            'score': round(score, 3),
            'confidence': round(confidence, 3)
        }
    
    def _classify_content_category(self, title: str, description: str, tags: List[str]) -> Dict[str, Any]:
        """Classify content category"""
        text = f"{title} {description} {' '.join(tags)}".lower()
        
        categories = {
            'gaming': ['game', 'gaming', 'play', 'player', 'level', 'boss', 'fps', 'rpg', 'xbox', 'playstation'],
            'music': ['music', 'song', 'album', 'artist', 'band', 'concert', 'lyrics', 'guitar', 'piano'],
            'education': ['tutorial', 'learn', 'how to', 'guide', 'tips', 'explain', 'lesson', 'course', 'teach'],
            'entertainment': ['comedy', 'funny', 'humor', 'laugh', 'joke', 'entertainment', 'movie', 'show'],
            'news': ['news', 'breaking', 'report', 'update', 'current', 'today', 'politics', 'world'],
            'sports': ['sports', 'football', 'basketball', 'soccer', 'game', 'match', 'team', 'athlete'],
            'technology': ['tech', 'technology', 'computer', 'software', 'app', 'gadget', 'ai', 'coding'],
            'lifestyle': ['lifestyle', 'vlog', 'daily', 'routine', 'life', 'personal', 'fashion', 'beauty'],
            'food': ['food', 'cooking', 'recipe', 'restaurant', 'chef', 'kitchen', 'meal', 'eat'],
            'travel': ['travel', 'trip', 'vacation', 'destination', 'hotel', 'flight', 'explore', 'adventure']
        }
        
        category_scores = {}
        for category, keywords in categories.items():
            score = sum(1 for keyword in keywords if keyword in text)
            if score > 0:
                category_scores[category] = score
        
        if category_scores:
            best_category = max(category_scores, key=category_scores.get)
            max_score = category_scores[best_category]
            total_keywords = sum(len(keywords) for keywords in categories.values())
            confidence = min(1.0, max_score / 5)  # Normalize confidence
            
            return {
                'category': best_category,
                'confidence': round(confidence, 3),
                'all_scores': category_scores
            }
        else:
            return {
                'category': 'general',
                'confidence': 0.5,
                'all_scores': {}
            }
    
    # Utility methods
    def _get_applicable_rules(self, rule_ids: Optional[List[str]], 
                            priority_filter: Optional[EnrichmentPriority]) -> List[EnrichmentRule]:
        """Get applicable enrichment rules"""
        if rule_ids:
            rules = [self.enrichment_rules[rid] for rid in rule_ids 
                    if rid in self.enrichment_rules and self.enrichment_rules[rid].enabled]
        else:
            rules = [rule for rule in self.enrichment_rules.values() if rule.enabled]
        
        # Filter by priority if specified
        if priority_filter:
            priority_order = [
                EnrichmentPriority.CRITICAL,
                EnrichmentPriority.HIGH,
                EnrichmentPriority.MEDIUM,
                EnrichmentPriority.LOW,
                EnrichmentPriority.OPTIONAL
            ]
            
            min_priority_index = priority_order.index(priority_filter)
            rules = [rule for rule in rules 
                    if priority_order.index(rule.priority) <= min_priority_index]
        
        # Sort by priority
        priority_order = {
            EnrichmentPriority.CRITICAL: 1,
            EnrichmentPriority.HIGH: 2,
            EnrichmentPriority.MEDIUM: 3,
            EnrichmentPriority.LOW: 4,
            EnrichmentPriority.OPTIONAL: 5
        }
        
        return sorted(rules, key=lambda x: priority_order[x.priority])
    
    def _check_rule_conditions(self, data_record: Dict[str, Any], conditions: Dict[str, Any]) -> bool:
        """Check if rule conditions are met"""
        if not conditions:
            return True
        
        for field, condition in conditions.items():
            if field not in data_record:
                return False
            
            record_value = data_record[field]
            
            if isinstance(condition, dict):
                if 'min' in condition and record_value < condition['min']:
                    return False
                if 'max' in condition and record_value > condition['max']:
                    return False
                if 'equals' in condition and record_value != condition['equals']:
                    return False
                if 'not_equals' in condition and record_value == condition['not_equals']:
                    return False
                if 'in' in condition and record_value not in condition['in']:
                    return False
                if 'not_in' in condition and record_value in condition['not_in']:
                    return False
            else:
                if record_value != condition:
                    return False
        
        return True
    
    def _generate_cache_key(self, data_record: Dict[str, Any], rule: EnrichmentRule) -> str:
        """Generate cache key for enrichment result"""
        # Create hash from relevant data fields
        relevant_data = {field: data_record.get(field) for field in rule.source_fields}
        data_hash = hashlib.md5(json.dumps(relevant_data, sort_keys=True).encode()).hexdigest()
        
        return f"enrich:{rule.rule_id}:{data_hash}"
    
    def _load_default_enrichment_rules(self) -> None:
        """Load default enrichment rules"""
        default_rules = [
            # Computed field enrichments
            EnrichmentRule(
                rule_id="engagement_metrics",
                name="Advanced Engagement Metrics",
                enrichment_type=EnrichmentType.COMPUTED_FIELD,
                source_fields=["view_count", "like_count", "comment_count", "share_count"],
                target_fields=["like_rate", "comment_rate", "engagement_rate", "engagement_velocity"],
                priority=EnrichmentPriority.HIGH,
                enrichment_function="engagement_metrics"
            ),
            
            EnrichmentRule(
                rule_id="viral_potential",
                name="Viral Potential Analysis",
                enrichment_type=EnrichmentType.COMPUTED_FIELD,
                source_fields=["view_count", "like_count", "share_count", "title", "upload_date"],
                target_fields=["viral_potential_score", "viral_potential_category"],
                priority=EnrichmentPriority.HIGH,
                enrichment_function="viral_potential_score"
            ),
            
            EnrichmentRule(
                rule_id="content_quality",
                name="Content Quality Assessment",
                enrichment_type=EnrichmentType.COMPUTED_FIELD,
                source_fields=["title", "description", "thumbnail_url", "duration_seconds"],
                target_fields=["content_quality_score", "quality_grade"],
                priority=EnrichmentPriority.MEDIUM,
                enrichment_function="content_quality_score"
            ),
            
            # Sentiment analysis enrichments
            EnrichmentRule(
                rule_id="sentiment_analysis",
                name="Content Sentiment Analysis",
                enrichment_type=EnrichmentType.SENTIMENT_ANALYSIS,
                source_fields=["title", "description"],
                target_fields=["title_sentiment", "description_sentiment", "overall_sentiment"],
                priority=EnrichmentPriority.MEDIUM,
                enrichment_function="sentiment_analysis"
            ),
            
            # Content classification enrichments
            EnrichmentRule(
                rule_id="content_classification",
                name="AI Content Classification",
                enrichment_type=EnrichmentType.CONTENT_CLASSIFICATION,
                source_fields=["title", "description", "tags"],
                target_fields=["ai_content_category", "ai_content_type", "extracted_topics"],
                priority=EnrichmentPriority.MEDIUM,
                enrichment_function="content_classification"
            ),
            
            # Optimization recommendations
            EnrichmentRule(
                rule_id="optimization_recommendations",
                name="Content Optimization Recommendations",
                enrichment_type=EnrichmentType.COMPUTED_FIELD,
                source_fields=["title", "description", "tags", "view_count", "engagement_rate"],
                target_fields=["optimization_recommendations", "optimization_score"],
                priority=EnrichmentPriority.LOW,
                enrichment_function="optimization_recommendations"
            )
        ]
        
        for rule in default_rules:
            self.enrichment_rules[rule.rule_id] = rule
    
    def _initialize_lookup_tables(self) -> None:
        """Initialize lookup tables with sample data"""
        # Platform metadata
        self.lookup_tables['platform_metadata'] = {
            'youtube': {
                'optimal_title_length': 60,
                'optimal_description_length': 200,
                'peak_hours': [19, 20, 21],
                'audience_age_primary': '18-34'
            },
            'tiktok': {
                'optimal_title_length': 100,
                'optimal_description_length': 300,
                'peak_hours': [18, 19, 20, 21],
                'audience_age_primary': '16-24'
            },
            'instagram': {
                'optimal_title_length': 125,
                'optimal_description_length': 300,
                'peak_hours': [11, 12, 19, 20],
                'audience_age_primary': '18-29'
            }
        }
        
        # Content categories with benchmarks
        self.lookup_tables['content_categories'] = {
            'gaming': {
                'avg_engagement_rate': 0.045,
                'optimal_duration': 600,
                'viral_threshold': 50000
            },
            'music': {
                'avg_engagement_rate': 0.052,
                'optimal_duration': 240,
                'viral_threshold': 100000
            },
            'education': {
                'avg_engagement_rate': 0.038,
                'optimal_duration': 480,
                'viral_threshold': 25000
            }
        }
    
    def get_enrichment_stats(self) -> Dict[str, Any]:
        """Get enrichment statistics"""
        stats = self.enrichment_stats.copy()
        
        # Calculate additional metrics
        if stats['processing_times']:
            stats['average_processing_time'] = sum(stats['processing_times']) / len(stats['processing_times'])
        else:
            stats['average_processing_time'] = 0
        
        total_enrichments = stats['total_enrichments']
        if total_enrichments > 0:
            stats['success_rate'] = (stats['successful_enrichments'] / total_enrichments) * 100
        else:
            stats['success_rate'] = 0
        
        return stats
    
    async def add_enrichment_rule(self, rule: EnrichmentRule) -> bool:
        """Add a new enrichment rule"""
        try:
            self.enrichment_rules[rule.rule_id] = rule
            self.logger.info(f"Added enrichment rule: {rule.rule_id}")
            return True
        except Exception as e:
            self.logger.error(f"Error adding enrichment rule: {e}")
            return False
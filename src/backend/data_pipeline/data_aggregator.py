"""
Data Aggregation Pipeline for Auriel AI MVP
Aggregates and analyzes data across multiple dimensions for insights and analytics
"""

import json
import logging
import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Any, Union, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, Counter
import statistics
import math

class AggregationType(Enum):
    SUM = "sum"
    AVERAGE = "average"
    COUNT = "count"
    MAX = "max"
    MIN = "min"
    MEDIAN = "median"
    PERCENTILE = "percentile"
    STANDARD_DEVIATION = "std_dev"
    VARIANCE = "variance"
    UNIQUE_COUNT = "unique_count"
    MODE = "mode"
    TREND = "trend"
    GROWTH_RATE = "growth_rate"
    DISTRIBUTION = "distribution"

class TimeWindow(Enum):
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"
    REAL_TIME = "real_time"
    CUSTOM = "custom"

class AggregationDimension(Enum):
    PLATFORM = "platform"
    CREATOR = "creator"
    CONTENT_CATEGORY = "content_category"
    TIME_PERIOD = "time_period"
    ENGAGEMENT_TIER = "engagement_tier"
    VIRAL_POTENTIAL = "viral_potential"
    GEOGRAPHIC = "geographic"
    DEVICE_TYPE = "device_type"

@dataclass
class AggregationRule:
    """Configuration for data aggregation rules"""
    rule_id: str
    name: str
    source_fields: List[str]
    target_field: str
    aggregation_type: AggregationType
    dimensions: List[AggregationDimension]
    time_window: TimeWindow
    filters: Dict[str, Any] = field(default_factory=dict)
    parameters: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    priority: int = 1

@dataclass
class AggregationResult:
    """Result of data aggregation"""
    rule_id: str
    aggregation_key: str
    aggregated_value: Any
    dimension_values: Dict[str, Any]
    record_count: int
    computation_timestamp: datetime
    time_range: Tuple[datetime, datetime]
    confidence_score: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)

class DataAggregator:
    """
    Comprehensive data aggregation engine that processes and summarizes data
    across multiple dimensions for analytics, reporting, and ML feature engineering
    """
    
    def __init__(self, database_client=None, cache_client=None, config: Optional[Dict] = None):
        """
        Initialize the data aggregator
        
        Args:
            database_client: Database client for storing aggregated data
            cache_client: Redis cache for caching aggregations
            config: Aggregation configuration
        """
        self.db = database_client
        self.cache = cache_client
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Aggregation rules registry
        self.aggregation_rules: Dict[str, AggregationRule] = {}
        
        # Statistics tracking
        self.aggregation_stats = {
            'total_aggregations': 0,
            'successful_aggregations': 0,
            'failed_aggregations': 0,
            'processing_times': [],
            'rules_executed': {},
            'cache_hits': 0,
            'cache_misses': 0,
            'data_points_processed': 0
        }
        
        # Real-time aggregation buffers
        self.real_time_buffers: Dict[str, List[Dict]] = defaultdict(list)
        self.buffer_size_limit = self.config.get('buffer_size_limit', 1000)
        self.buffer_flush_interval = self.config.get('buffer_flush_interval', 300)  # 5 minutes
        
        # Load default aggregation rules
        self._load_default_aggregation_rules()
        
        # Start background processing
        asyncio.create_task(self._start_background_processing())
    
    async def aggregate_data(self, data_records: List[Dict[str, Any]], 
                           rule_ids: Optional[List[str]] = None,
                           force_recalculation: bool = False) -> List[AggregationResult]:
        """
        Aggregate data using specified or all rules
        
        Args:
            data_records: List of data records to aggregate
            rule_ids: Specific rules to apply (None for all enabled rules)
            force_recalculation: Skip cache and force recalculation
            
        Returns:
            List of aggregation results
        """
        start_time = datetime.now()
        
        try:
            # Determine rules to apply
            if rule_ids:
                rules_to_apply = [self.aggregation_rules[rid] for rid in rule_ids 
                                if rid in self.aggregation_rules and self.aggregation_rules[rid].enabled]
            else:
                rules_to_apply = [rule for rule in self.aggregation_rules.values() if rule.enabled]
            
            results = []
            
            # Apply each aggregation rule
            for rule in sorted(rules_to_apply, key=lambda x: x.priority):
                try:
                    # Filter data based on rule filters
                    filtered_data = self._apply_filters(data_records, rule.filters)
                    
                    if not filtered_data:
                        continue
                    
                    # Group data by dimensions
                    grouped_data = self._group_by_dimensions(filtered_data, rule.dimensions)
                    
                    # Apply aggregation to each group
                    for group_key, group_data in grouped_data.items():
                        aggregation_result = await self._apply_aggregation(
                            rule, group_key, group_data, force_recalculation
                        )
                        
                        if aggregation_result:
                            results.append(aggregation_result)
                    
                    # Track rule execution
                    if rule.rule_id not in self.aggregation_stats['rules_executed']:
                        self.aggregation_stats['rules_executed'][rule.rule_id] = 0
                    self.aggregation_stats['rules_executed'][rule.rule_id] += 1
                    
                except Exception as e:
                    self.logger.error(f"Error applying aggregation rule {rule.rule_id}: {e}")
                    self.aggregation_stats['failed_aggregations'] += 1
            
            # Update statistics
            processing_time = (datetime.now() - start_time).total_seconds()
            self.aggregation_stats['total_aggregations'] += 1
            self.aggregation_stats['successful_aggregations'] += 1
            self.aggregation_stats['processing_times'].append(processing_time)
            self.aggregation_stats['data_points_processed'] += len(data_records)
            
            self.logger.info(f"Completed aggregation of {len(data_records)} records with {len(results)} results")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error in data aggregation: {e}")
            self.aggregation_stats['failed_aggregations'] += 1
            return []
    
    async def aggregate_time_series(self, data_records: List[Dict[str, Any]], 
                                  time_field: str, value_field: str,
                                  time_window: TimeWindow,
                                  aggregation_type: AggregationType = AggregationType.SUM) -> Dict[str, List[Dict]]:
        """
        Create time series aggregations
        
        Args:
            data_records: List of data records
            time_field: Field containing timestamp
            value_field: Field to aggregate
            time_window: Time window for aggregation
            aggregation_type: Type of aggregation
            
        Returns:
            Dictionary with time series data
        """
        try:
            # Parse timestamps and create time buckets
            time_buckets = defaultdict(list)
            
            for record in data_records:
                timestamp_str = record.get(time_field)
                value = record.get(value_field)
                
                if not timestamp_str or value is None:
                    continue
                
                try:
                    # Parse timestamp
                    if isinstance(timestamp_str, str):
                        from dateutil.parser import parse
                        timestamp = parse(timestamp_str)
                    else:
                        timestamp = timestamp_str
                    
                    # Create time bucket key
                    bucket_key = self._create_time_bucket_key(timestamp, time_window)
                    time_buckets[bucket_key].append(value)
                    
                except Exception as e:
                    self.logger.warning(f"Error parsing timestamp {timestamp_str}: {e}")
                    continue
            
            # Aggregate values in each bucket
            aggregated_series = {}
            for bucket_key, values in time_buckets.items():
                aggregated_value = self._calculate_aggregation(values, aggregation_type)
                
                aggregated_series[bucket_key] = {
                    'timestamp': bucket_key,
                    'value': aggregated_value,
                    'count': len(values),
                    'aggregation_type': aggregation_type.value
                }
            
            # Sort by timestamp
            sorted_series = dict(sorted(aggregated_series.items()))
            
            return {
                'time_series': list(sorted_series.values()),
                'summary': {
                    'total_buckets': len(sorted_series),
                    'time_window': time_window.value,
                    'value_field': value_field,
                    'aggregation_type': aggregation_type.value
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error creating time series aggregation: {e}")
            return {'time_series': [], 'summary': {}}
    
    async def create_engagement_analytics(self, data_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Create comprehensive engagement analytics
        
        Args:
            data_records: List of video/content records
            
        Returns:
            Dictionary with engagement analytics
        """
        try:
            analytics = {
                'overview': {},
                'platform_breakdown': {},
                'creator_performance': {},
                'content_category_analysis': {},
                'temporal_patterns': {},
                'viral_analysis': {},
                'trends': {}
            }
            
            # Overview metrics
            total_records = len(data_records)
            total_views = sum(record.get('view_count', 0) for record in data_records)
            total_likes = sum(record.get('like_count', 0) for record in data_records)
            total_comments = sum(record.get('comment_count', 0) for record in data_records)
            total_shares = sum(record.get('share_count', 0) for record in data_records)
            
            analytics['overview'] = {
                'total_content': total_records,
                'total_views': total_views,
                'total_likes': total_likes,
                'total_comments': total_comments,
                'total_shares': total_shares,
                'average_views_per_content': total_views / total_records if total_records > 0 else 0,
                'overall_engagement_rate': (total_likes + total_comments + total_shares) / total_views if total_views > 0 else 0
            }
            
            # Platform breakdown
            platform_stats = defaultdict(lambda: {
                'count': 0, 'views': 0, 'likes': 0, 'comments': 0, 'shares': 0
            })
            
            for record in data_records:
                platform = record.get('platform', 'unknown')
                platform_stats[platform]['count'] += 1
                platform_stats[platform]['views'] += record.get('view_count', 0)
                platform_stats[platform]['likes'] += record.get('like_count', 0)
                platform_stats[platform]['comments'] += record.get('comment_count', 0)
                platform_stats[platform]['shares'] += record.get('share_count', 0)
            
            # Calculate platform metrics
            for platform, stats in platform_stats.items():
                stats['avg_views'] = stats['views'] / stats['count'] if stats['count'] > 0 else 0
                stats['engagement_rate'] = ((stats['likes'] + stats['comments'] + stats['shares']) / 
                                          stats['views']) if stats['views'] > 0 else 0
            
            analytics['platform_breakdown'] = dict(platform_stats)
            
            # Creator performance analysis
            creator_stats = defaultdict(lambda: {
                'content_count': 0, 'total_views': 0, 'total_likes': 0, 
                'total_comments': 0, 'total_shares': 0, 'platforms': set()
            })
            
            for record in data_records:
                creator = record.get('creator_name', 'unknown')
                creator_stats[creator]['content_count'] += 1
                creator_stats[creator]['total_views'] += record.get('view_count', 0)
                creator_stats[creator]['total_likes'] += record.get('like_count', 0)
                creator_stats[creator]['total_comments'] += record.get('comment_count', 0)
                creator_stats[creator]['total_shares'] += record.get('share_count', 0)
                creator_stats[creator]['platforms'].add(record.get('platform', 'unknown'))
            
            # Calculate creator metrics and get top performers
            creator_performance = []
            for creator, stats in creator_stats.items():
                avg_views = stats['total_views'] / stats['content_count'] if stats['content_count'] > 0 else 0
                engagement_rate = ((stats['total_likes'] + stats['total_comments'] + stats['total_shares']) / 
                                 stats['total_views']) if stats['total_views'] > 0 else 0
                
                creator_performance.append({
                    'creator': creator,
                    'content_count': stats['content_count'],
                    'avg_views': avg_views,
                    'engagement_rate': engagement_rate,
                    'total_engagement': stats['total_likes'] + stats['total_comments'] + stats['total_shares'],
                    'platforms': list(stats['platforms']),
                    'platform_count': len(stats['platforms'])
                })
            
            # Sort by total engagement and get top 10
            analytics['creator_performance'] = sorted(
                creator_performance, key=lambda x: x['total_engagement'], reverse=True
            )[:10]
            
            # Content category analysis
            category_stats = defaultdict(lambda: {
                'count': 0, 'views': 0, 'likes': 0, 'avg_duration': 0, 'durations': []
            })
            
            for record in data_records:
                category = record.get('content_category', 'general')
                category_stats[category]['count'] += 1
                category_stats[category]['views'] += record.get('view_count', 0)
                category_stats[category]['likes'] += record.get('like_count', 0)
                
                duration = record.get('duration_seconds', 0)
                if duration > 0:
                    category_stats[category]['durations'].append(duration)
            
            # Calculate category averages
            for category, stats in category_stats.items():
                stats['avg_views'] = stats['views'] / stats['count'] if stats['count'] > 0 else 0
                stats['avg_likes'] = stats['likes'] / stats['count'] if stats['count'] > 0 else 0
                if stats['durations']:
                    stats['avg_duration'] = sum(stats['durations']) / len(stats['durations'])
                del stats['durations']  # Remove raw data
            
            analytics['content_category_analysis'] = dict(category_stats)
            
            # Temporal patterns
            hourly_distribution = defaultdict(int)
            daily_distribution = defaultdict(int)
            
            for record in data_records:
                upload_date_str = record.get('upload_date')
                if upload_date_str:
                    try:
                        from dateutil.parser import parse
                        upload_date = parse(upload_date_str)
                        hourly_distribution[upload_date.hour] += 1
                        daily_distribution[upload_date.strftime('%A')] += 1
                    except:
                        continue
            
            analytics['temporal_patterns'] = {
                'hourly_distribution': dict(hourly_distribution),
                'daily_distribution': dict(daily_distribution),
                'peak_hour': max(hourly_distribution, key=hourly_distribution.get) if hourly_distribution else None,
                'peak_day': max(daily_distribution, key=daily_distribution.get) if daily_distribution else None
            }
            
            # Viral analysis
            viral_threshold = self.config.get('viral_view_threshold', 100000)
            viral_content = [record for record in data_records 
                           if record.get('view_count', 0) >= viral_threshold]
            
            analytics['viral_analysis'] = {
                'viral_content_count': len(viral_content),
                'viral_percentage': (len(viral_content) / total_records) * 100 if total_records > 0 else 0,
                'avg_viral_views': sum(record.get('view_count', 0) for record in viral_content) / len(viral_content) if viral_content else 0,
                'viral_platforms': Counter(record.get('platform') for record in viral_content),
                'viral_categories': Counter(record.get('content_category', 'general') for record in viral_content)
            }
            
            # Growth trends (requires historical data - simplified version)
            if len(data_records) > 1:
                # Sort by upload date
                dated_records = []
                for record in data_records:
                    upload_date_str = record.get('upload_date')
                    if upload_date_str:
                        try:
                            from dateutil.parser import parse
                            upload_date = parse(upload_date_str)
                            dated_records.append((upload_date, record))
                        except:
                            continue
                
                dated_records.sort(key=lambda x: x[0])
                
                if len(dated_records) >= 2:
                    # Calculate growth metrics
                    early_period = dated_records[:len(dated_records)//2]
                    late_period = dated_records[len(dated_records)//2:]
                    
                    early_avg_views = sum(record[1].get('view_count', 0) for record in early_period) / len(early_period)
                    late_avg_views = sum(record[1].get('view_count', 0) for record in late_period) / len(late_period)
                    
                    growth_rate = ((late_avg_views - early_avg_views) / early_avg_views) * 100 if early_avg_views > 0 else 0
                    
                    analytics['trends'] = {
                        'view_growth_rate': growth_rate,
                        'content_volume_trend': len(late_period) - len(early_period),
                        'engagement_trend': 'improving' if growth_rate > 5 else 'stable' if growth_rate > -5 else 'declining'
                    }
            
            return analytics
            
        except Exception as e:
            self.logger.error(f"Error creating engagement analytics: {e}")
            return {}
    
    async def create_viral_prediction_dataset(self, data_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Create aggregated dataset for viral prediction ML models
        
        Args:
            data_records: List of content records
            
        Returns:
            Aggregated dataset with features for ML training
        """
        try:
            # Define viral threshold (configurable)
            viral_threshold = self.config.get('viral_view_threshold', 100000)
            
            # Aggregate features by different dimensions
            aggregated_features = {
                'platform_features': {},
                'creator_features': {},
                'temporal_features': {},
                'content_features': {},
                'engagement_patterns': {},
                'viral_indicators': {}
            }
            
            # Platform-level aggregations
            platform_groups = defaultdict(list)
            for record in data_records:
                platform = record.get('platform', 'unknown')
                platform_groups[platform].append(record)
            
            for platform, records in platform_groups.items():
                viral_count = sum(1 for r in records if r.get('view_count', 0) >= viral_threshold)
                
                aggregated_features['platform_features'][platform] = {
                    'total_content': len(records),
                    'viral_content_count': viral_count,
                    'viral_rate': viral_count / len(records) if records else 0,
                    'avg_views': sum(r.get('view_count', 0) for r in records) / len(records) if records else 0,
                    'avg_engagement_rate': sum(r.get('engagement_rate', 0) for r in records) / len(records) if records else 0,
                    'avg_duration': sum(r.get('duration_seconds', 0) for r in records) / len(records) if records else 0,
                    'optimal_upload_hours': self._find_optimal_hours(records),
                    'top_categories': Counter(r.get('content_category', 'general') for r in records).most_common(3)
                }
            
            # Creator-level aggregations
            creator_groups = defaultdict(list)
            for record in data_records:
                creator = record.get('creator_name', 'unknown')
                creator_groups[creator].append(record)
            
            # Top creators by viral success
            creator_viral_success = []
            for creator, records in creator_groups.items():
                if len(records) >= 3:  # Only creators with significant content
                    viral_count = sum(1 for r in records if r.get('view_count', 0) >= viral_threshold)
                    viral_rate = viral_count / len(records)
                    avg_views = sum(r.get('view_count', 0) for r in records) / len(records)
                    
                    creator_viral_success.append({
                        'creator': creator,
                        'content_count': len(records),
                        'viral_rate': viral_rate,
                        'avg_views': avg_views,
                        'consistency_score': self._calculate_creator_consistency(records),
                        'platforms': list(set(r.get('platform') for r in records))
                    })
            
            aggregated_features['creator_features'] = sorted(
                creator_viral_success, key=lambda x: x['viral_rate'], reverse=True
            )[:20]  # Top 20 creators
            
            # Temporal pattern aggregations
            hour_viral_rates = defaultdict(lambda: {'total': 0, 'viral': 0})
            day_viral_rates = defaultdict(lambda: {'total': 0, 'viral': 0})
            
            for record in data_records:
                upload_date_str = record.get('upload_date')
                if upload_date_str:
                    try:
                        from dateutil.parser import parse
                        upload_date = parse(upload_date_str)
                        hour = upload_date.hour
                        day = upload_date.strftime('%A')
                        
                        hour_viral_rates[hour]['total'] += 1
                        day_viral_rates[day]['total'] += 1
                        
                        if record.get('view_count', 0) >= viral_threshold:
                            hour_viral_rates[hour]['viral'] += 1
                            day_viral_rates[day]['viral'] += 1
                    except:
                        continue
            
            # Calculate viral rates by time
            hour_rates = {hour: stats['viral'] / stats['total'] if stats['total'] > 0 else 0 
                         for hour, stats in hour_viral_rates.items()}
            day_rates = {day: stats['viral'] / stats['total'] if stats['total'] > 0 else 0 
                        for day, stats in day_viral_rates.items()}
            
            aggregated_features['temporal_features'] = {
                'optimal_hours': sorted(hour_rates.items(), key=lambda x: x[1], reverse=True)[:3],
                'optimal_days': sorted(day_rates.items(), key=lambda x: x[1], reverse=True)[:3],
                'hour_viral_rates': hour_rates,
                'day_viral_rates': day_rates
            }
            
            # Content feature aggregations
            category_viral_rates = defaultdict(lambda: {'total': 0, 'viral': 0})
            duration_bins = {'short': [], 'medium': [], 'long': [], 'very_long': []}
            
            for record in data_records:
                category = record.get('content_category', 'general')
                duration = record.get('duration_seconds', 0)
                views = record.get('view_count', 0)
                
                category_viral_rates[category]['total'] += 1
                if views >= viral_threshold:
                    category_viral_rates[category]['viral'] += 1
                
                # Categorize by duration
                if duration <= 30:
                    duration_bins['short'].append(views)
                elif duration <= 300:
                    duration_bins['medium'].append(views)
                elif duration <= 1800:
                    duration_bins['long'].append(views)
                else:
                    duration_bins['very_long'].append(views)
            
            category_rates = {cat: stats['viral'] / stats['total'] if stats['total'] > 0 else 0 
                            for cat, stats in category_viral_rates.items()}
            
            duration_viral_rates = {}
            for duration_type, views_list in duration_bins.items():
                if views_list:
                    viral_in_bin = sum(1 for v in views_list if v >= viral_threshold)
                    duration_viral_rates[duration_type] = viral_in_bin / len(views_list)
                else:
                    duration_viral_rates[duration_type] = 0
            
            aggregated_features['content_features'] = {
                'category_viral_rates': category_rates,
                'duration_viral_rates': duration_viral_rates,
                'optimal_categories': sorted(category_rates.items(), key=lambda x: x[1], reverse=True)[:5],
                'optimal_duration': max(duration_viral_rates.items(), key=lambda x: x[1])[0] if duration_viral_rates else None
            }
            
            # Engagement pattern analysis
            engagement_bins = {
                'low': [],      # < 1% engagement rate
                'medium': [],   # 1-5% engagement rate
                'high': [],     # 5-15% engagement rate
                'viral': []     # > 15% engagement rate
            }
            
            for record in data_records:
                engagement_rate = record.get('engagement_rate', 0)
                views = record.get('view_count', 0)
                
                if engagement_rate < 0.01:
                    engagement_bins['low'].append(views)
                elif engagement_rate < 0.05:
                    engagement_bins['medium'].append(views)
                elif engagement_rate < 0.15:
                    engagement_bins['high'].append(views)
                else:
                    engagement_bins['viral'].append(views)
            
            engagement_viral_rates = {}
            for bin_type, views_list in engagement_bins.items():
                if views_list:
                    viral_in_bin = sum(1 for v in views_list if v >= viral_threshold)
                    engagement_viral_rates[bin_type] = viral_in_bin / len(views_list)
                    avg_views = sum(views_list) / len(views_list)
                else:
                    engagement_viral_rates[bin_type] = 0
                    avg_views = 0
                
                aggregated_features['engagement_patterns'][bin_type] = {
                    'viral_rate': engagement_viral_rates[bin_type],
                    'avg_views': avg_views,
                    'sample_size': len(views_list)
                }
            
            # Viral indicator aggregations
            title_keyword_analysis = defaultdict(lambda: {'total': 0, 'viral': 0})
            viral_keywords = ['viral', 'amazing', 'incredible', 'shocking', 'unbelievable', 'epic']
            
            for record in data_records:
                title = record.get('title', '').lower()
                views = record.get('view_count', 0)
                is_viral = views >= viral_threshold
                
                for keyword in viral_keywords:
                    if keyword in title:
                        title_keyword_analysis[keyword]['total'] += 1
                        if is_viral:
                            title_keyword_analysis[keyword]['viral'] += 1
            
            keyword_effectiveness = {}
            for keyword, stats in title_keyword_analysis.items():
                if stats['total'] > 0:
                    keyword_effectiveness[keyword] = stats['viral'] / stats['total']
                else:
                    keyword_effectiveness[keyword] = 0
            
            aggregated_features['viral_indicators'] = {
                'effective_keywords': sorted(keyword_effectiveness.items(), key=lambda x: x[1], reverse=True),
                'keyword_usage_rates': title_keyword_analysis
            }
            
            # Create ML training dataset summary
            ml_dataset_summary = {
                'total_samples': len(data_records),
                'viral_samples': sum(1 for r in data_records if r.get('view_count', 0) >= viral_threshold),
                'viral_rate': sum(1 for r in data_records if r.get('view_count', 0) >= viral_threshold) / len(data_records) if data_records else 0,
                'feature_coverage': {
                    'platforms': len(aggregated_features['platform_features']),
                    'creators': len(aggregated_features['creator_features']),
                    'categories': len(aggregated_features['content_features']['category_viral_rates']),
                    'temporal_patterns': len(aggregated_features['temporal_features']['hour_viral_rates'])
                },
                'data_quality_score': self._calculate_dataset_quality_score(data_records)
            }
            
            return {
                'aggregated_features': aggregated_features,
                'ml_dataset_summary': ml_dataset_summary,
                'metadata': {
                    'aggregation_timestamp': datetime.now().isoformat(),
                    'viral_threshold': viral_threshold,
                    'aggregation_method': 'comprehensive_viral_analysis'
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error creating viral prediction dataset: {e}")
            return {}
    
    # Real-time aggregation methods
    async def add_to_real_time_buffer(self, data_record: Dict[str, Any], buffer_name: str = "default") -> None:
        """Add data record to real-time aggregation buffer"""
        try:
            self.real_time_buffers[buffer_name].append(data_record)
            
            # Check if buffer needs flushing
            if len(self.real_time_buffers[buffer_name]) >= self.buffer_size_limit:
                await self._flush_real_time_buffer(buffer_name)
                
        except Exception as e:
            self.logger.error(f"Error adding to real-time buffer: {e}")
    
    async def _flush_real_time_buffer(self, buffer_name: str) -> None:
        """Flush real-time aggregation buffer"""
        try:
            buffer_data = self.real_time_buffers[buffer_name]
            if not buffer_data:
                return
            
            # Process buffer data
            await self.aggregate_data(buffer_data)
            
            # Clear buffer
            self.real_time_buffers[buffer_name] = []
            
            self.logger.info(f"Flushed real-time buffer {buffer_name} with {len(buffer_data)} records")
            
        except Exception as e:
            self.logger.error(f"Error flushing real-time buffer {buffer_name}: {e}")
    
    # Utility methods
    def _apply_filters(self, data_records: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply filters to data records"""
        if not filters:
            return data_records
        
        filtered_records = []
        for record in data_records:
            include_record = True
            
            for field, filter_value in filters.items():
                record_value = record.get(field)
                
                if isinstance(filter_value, dict):
                    # Range or comparison filters
                    if 'min' in filter_value and record_value is not None:
                        if float(record_value) < filter_value['min']:
                            include_record = False
                            break
                    if 'max' in filter_value and record_value is not None:
                        if float(record_value) > filter_value['max']:
                            include_record = False
                            break
                    if 'equals' in filter_value:
                        if record_value != filter_value['equals']:
                            include_record = False
                            break
                elif isinstance(filter_value, list):
                    # Include only if value is in list
                    if record_value not in filter_value:
                        include_record = False
                        break
                else:
                    # Exact match
                    if record_value != filter_value:
                        include_record = False
                        break
            
            if include_record:
                filtered_records.append(record)
        
        return filtered_records
    
    def _group_by_dimensions(self, data_records: List[Dict[str, Any]], 
                           dimensions: List[AggregationDimension]) -> Dict[str, List[Dict[str, Any]]]:
        """Group data records by specified dimensions"""
        groups = defaultdict(list)
        
        for record in data_records:
            # Create group key from dimension values
            key_parts = []
            for dimension in dimensions:
                if dimension == AggregationDimension.PLATFORM:
                    key_parts.append(record.get('platform', 'unknown'))
                elif dimension == AggregationDimension.CREATOR:
                    key_parts.append(record.get('creator_name', 'unknown'))
                elif dimension == AggregationDimension.CONTENT_CATEGORY:
                    key_parts.append(record.get('content_category', 'general'))
                elif dimension == AggregationDimension.TIME_PERIOD:
                    # Use upload date for time grouping
                    upload_date = record.get('upload_date')
                    if upload_date:
                        try:
                            from dateutil.parser import parse
                            dt = parse(upload_date)
                            key_parts.append(dt.strftime('%Y-%m-%d'))
                        except:
                            key_parts.append('unknown_date')
                    else:
                        key_parts.append('unknown_date')
                elif dimension == AggregationDimension.ENGAGEMENT_TIER:
                    engagement_rate = record.get('engagement_rate', 0)
                    if engagement_rate > 0.1:
                        tier = 'high'
                    elif engagement_rate > 0.05:
                        tier = 'medium'
                    else:
                        tier = 'low'
                    key_parts.append(tier)
                elif dimension == AggregationDimension.VIRAL_POTENTIAL:
                    viral_score = record.get('viral_potential_score', 0)
                    if viral_score > 0.8:
                        potential = 'high'
                    elif viral_score > 0.5:
                        potential = 'medium'
                    else:
                        potential = 'low'
                    key_parts.append(potential)
                else:
                    key_parts.append('unknown')
            
            group_key = '|'.join(key_parts)
            groups[group_key].append(record)
        
        return dict(groups)
    
    async def _apply_aggregation(self, rule: AggregationRule, group_key: str, 
                               group_data: List[Dict[str, Any]], 
                               force_recalculation: bool = False) -> Optional[AggregationResult]:
        """Apply aggregation rule to grouped data"""
        try:
            # Check cache first (if not forcing recalculation)
            cache_key = f"agg:{rule.rule_id}:{hash(group_key)}"
            if not force_recalculation and self.cache:
                # In real implementation, check cache here
                pass
            
            # Extract values from source fields
            values = []
            for record in group_data:
                record_values = []
                for field in rule.source_fields:
                    value = record.get(field)
                    if value is not None:
                        record_values.append(value)
                
                if record_values:
                    if len(rule.source_fields) == 1:
                        values.append(record_values[0])
                    else:
                        values.append(record_values)
            
            if not values:
                return None
            
            # Calculate aggregated value
            aggregated_value = self._calculate_aggregation(values, rule.aggregation_type, rule.parameters)
            
            # Determine time range
            time_range = self._calculate_time_range(group_data, rule.time_window)
            
            # Parse dimension values from group key
            dimension_values = {}
            key_parts = group_key.split('|')
            for i, dimension in enumerate(rule.dimensions):
                if i < len(key_parts):
                    dimension_values[dimension.value] = key_parts[i]
            
            # Create aggregation result
            result = AggregationResult(
                rule_id=rule.rule_id,
                aggregation_key=group_key,
                aggregated_value=aggregated_value,
                dimension_values=dimension_values,
                record_count=len(group_data),
                computation_timestamp=datetime.now(),
                time_range=time_range,
                confidence_score=self._calculate_confidence_score(values, rule.aggregation_type),
                metadata={
                    'rule_name': rule.name,
                    'aggregation_type': rule.aggregation_type.value,
                    'source_fields': rule.source_fields
                }
            )
            
            # Cache result (if cache available)
            if self.cache:
                # In real implementation, cache the result here
                pass
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error applying aggregation rule {rule.rule_id}: {e}")
            return None
    
    def _calculate_aggregation(self, values: List[Any], aggregation_type: AggregationType, 
                             parameters: Dict[str, Any] = None) -> Any:
        """Calculate aggregation based on type"""
        if not values:
            return None
        
        parameters = parameters or {}
        
        try:
            if aggregation_type == AggregationType.SUM:
                return sum(float(v) for v in values if v is not None)
            
            elif aggregation_type == AggregationType.AVERAGE:
                numeric_values = [float(v) for v in values if v is not None]
                return sum(numeric_values) / len(numeric_values) if numeric_values else 0
            
            elif aggregation_type == AggregationType.COUNT:
                return len(values)
            
            elif aggregation_type == AggregationType.MAX:
                return max(float(v) for v in values if v is not None)
            
            elif aggregation_type == AggregationType.MIN:
                return min(float(v) for v in values if v is not None)
            
            elif aggregation_type == AggregationType.MEDIAN:
                numeric_values = sorted([float(v) for v in values if v is not None])
                return statistics.median(numeric_values) if numeric_values else 0
            
            elif aggregation_type == AggregationType.PERCENTILE:
                percentile = parameters.get('percentile', 95)
                numeric_values = sorted([float(v) for v in values if v is not None])
                if numeric_values:
                    index = int((percentile / 100) * len(numeric_values))
                    return numeric_values[min(index, len(numeric_values) - 1)]
                return 0
            
            elif aggregation_type == AggregationType.STANDARD_DEVIATION:
                numeric_values = [float(v) for v in values if v is not None]
                return statistics.stdev(numeric_values) if len(numeric_values) > 1 else 0
            
            elif aggregation_type == AggregationType.VARIANCE:
                numeric_values = [float(v) for v in values if v is not None]
                return statistics.variance(numeric_values) if len(numeric_values) > 1 else 0
            
            elif aggregation_type == AggregationType.UNIQUE_COUNT:
                return len(set(values))
            
            elif aggregation_type == AggregationType.MODE:
                return statistics.mode(values) if values else None
            
            elif aggregation_type == AggregationType.DISTRIBUTION:
                return Counter(values)
            
            elif aggregation_type == AggregationType.TREND:
                # Calculate trend (simplified linear regression slope)
                if len(values) < 2:
                    return 0
                numeric_values = [float(v) for v in values if v is not None]
                if len(numeric_values) < 2:
                    return 0
                
                x_values = list(range(len(numeric_values)))
                n = len(numeric_values)
                x_mean = sum(x_values) / n
                y_mean = sum(numeric_values) / n
                
                numerator = sum((x_values[i] - x_mean) * (numeric_values[i] - y_mean) for i in range(n))
                denominator = sum((x_values[i] - x_mean) ** 2 for i in range(n))
                
                return numerator / denominator if denominator != 0 else 0
            
            elif aggregation_type == AggregationType.GROWTH_RATE:
                numeric_values = [float(v) for v in values if v is not None]
                if len(numeric_values) < 2:
                    return 0
                
                first_value = numeric_values[0]
                last_value = numeric_values[-1]
                
                if first_value == 0:
                    return float('inf') if last_value > 0 else 0
                
                return ((last_value - first_value) / first_value) * 100
            
            else:
                return None
                
        except Exception as e:
            self.logger.error(f"Error calculating aggregation {aggregation_type.value}: {e}")
            return None
    
    def _create_time_bucket_key(self, timestamp: datetime, time_window: TimeWindow) -> str:
        """Create time bucket key for time series aggregation"""
        if time_window == TimeWindow.HOURLY:
            return timestamp.strftime('%Y-%m-%d %H:00:00')
        elif time_window == TimeWindow.DAILY:
            return timestamp.strftime('%Y-%m-%d')
        elif time_window == TimeWindow.WEEKLY:
            # Get Monday of the week
            monday = timestamp - timedelta(days=timestamp.weekday())
            return monday.strftime('%Y-%m-%d')
        elif time_window == TimeWindow.MONTHLY:
            return timestamp.strftime('%Y-%m')
        elif time_window == TimeWindow.YEARLY:
            return timestamp.strftime('%Y')
        else:
            return timestamp.isoformat()
    
    def _calculate_time_range(self, group_data: List[Dict[str, Any]], 
                            time_window: TimeWindow) -> Tuple[datetime, datetime]:
        """Calculate time range for aggregation result"""
        timestamps = []
        for record in group_data:
            upload_date = record.get('upload_date')
            if upload_date:
                try:
                    from dateutil.parser import parse
                    timestamps.append(parse(upload_date))
                except:
                    continue
        
        if timestamps:
            min_time = min(timestamps)
            max_time = max(timestamps)
            return (min_time, max_time)
        else:
            now = datetime.now(timezone.utc)
            return (now, now)
    
    def _calculate_confidence_score(self, values: List[Any], aggregation_type: AggregationType) -> float:
        """Calculate confidence score for aggregation result"""
        if not values:
            return 0.0
        
        # Base confidence on sample size
        sample_size = len(values)
        base_confidence = min(1.0, sample_size / 100)  # Full confidence at 100+ samples
        
        # Adjust based on aggregation type
        if aggregation_type in [AggregationType.STANDARD_DEVIATION, AggregationType.VARIANCE]:
            # These require more samples for reliable results
            base_confidence = min(1.0, sample_size / 200)
        elif aggregation_type in [AggregationType.COUNT, AggregationType.SUM]:
            # These are always reliable
            base_confidence = 1.0
        
        return base_confidence
    
    def _find_optimal_hours(self, records: List[Dict[str, Any]]) -> List[int]:
        """Find optimal upload hours based on performance"""
        hour_performance = defaultdict(list)
        
        for record in records:
            upload_date_str = record.get('upload_date')
            view_count = record.get('view_count', 0)
            
            if upload_date_str and view_count > 0:
                try:
                    from dateutil.parser import parse
                    upload_date = parse(upload_date_str)
                    hour_performance[upload_date.hour].append(view_count)
                except:
                    continue
        
        # Calculate average performance per hour
        hour_averages = {}
        for hour, views in hour_performance.items():
            if len(views) >= 3:  # Need at least 3 samples
                hour_averages[hour] = sum(views) / len(views)
        
        # Return top 3 hours
        return sorted(hour_averages.keys(), key=lambda h: hour_averages[h], reverse=True)[:3]
    
    def _calculate_creator_consistency(self, records: List[Dict[str, Any]]) -> float:
        """Calculate creator consistency score"""
        if len(records) < 2:
            return 0.5
        
        view_counts = [r.get('view_count', 0) for r in records]
        
        if not view_counts:
            return 0.0
        
        # Calculate coefficient of variation (lower = more consistent)
        mean_views = sum(view_counts) / len(view_counts)
        if mean_views == 0:
            return 0.0
        
        variance = sum((v - mean_views) ** 2 for v in view_counts) / len(view_counts)
        std_dev = math.sqrt(variance)
        coefficient_of_variation = std_dev / mean_views
        
        # Convert to consistency score (0-1, higher = more consistent)
        consistency_score = max(0.0, min(1.0, 1.0 - coefficient_of_variation))
        
        return consistency_score
    
    def _calculate_dataset_quality_score(self, data_records: List[Dict[str, Any]]) -> float:
        """Calculate overall quality score for the dataset"""
        if not data_records:
            return 0.0
        
        quality_factors = []
        
        # Completeness factor
        essential_fields = ['id', 'title', 'platform', 'view_count', 'upload_date']
        completeness_scores = []
        
        for record in data_records:
            present_fields = sum(1 for field in essential_fields if record.get(field) is not None)
            completeness_scores.append(present_fields / len(essential_fields))
        
        avg_completeness = sum(completeness_scores) / len(completeness_scores)
        quality_factors.append(avg_completeness)
        
        # Diversity factor
        platforms = set(record.get('platform') for record in data_records if record.get('platform'))
        creators = set(record.get('creator_name') for record in data_records if record.get('creator_name'))
        categories = set(record.get('content_category') for record in data_records if record.get('content_category'))
        
        diversity_score = min(1.0, (len(platforms) + len(creators) + len(categories)) / 100)
        quality_factors.append(diversity_score)
        
        # Volume factor
        volume_score = min(1.0, len(data_records) / 1000)  # Full score at 1000+ records
        quality_factors.append(volume_score)
        
        # Recency factor
        recent_count = 0
        for record in data_records:
            upload_date_str = record.get('upload_date')
            if upload_date_str:
                try:
                    from dateutil.parser import parse
                    upload_date = parse(upload_date_str)
                    if (datetime.now(upload_date.tzinfo) - upload_date).days <= 30:
                        recent_count += 1
                except:
                    continue
        
        recency_score = recent_count / len(data_records)
        quality_factors.append(recency_score)
        
        return sum(quality_factors) / len(quality_factors)
    
    def _load_default_aggregation_rules(self) -> None:
        """Load default aggregation rules"""
        default_rules = [
            # Platform performance aggregations
            AggregationRule(
                rule_id="platform_view_stats",
                name="Platform View Statistics",
                source_fields=["view_count"],
                target_field="platform_avg_views",
                aggregation_type=AggregationType.AVERAGE,
                dimensions=[AggregationDimension.PLATFORM],
                time_window=TimeWindow.DAILY
            ),
            
            # Creator performance aggregations
            AggregationRule(
                rule_id="creator_engagement_rate",
                name="Creator Engagement Rate",
                source_fields=["engagement_rate"],
                target_field="creator_avg_engagement",
                aggregation_type=AggregationType.AVERAGE,
                dimensions=[AggregationDimension.CREATOR],
                time_window=TimeWindow.WEEKLY
            ),
            
            # Content category analysis
            AggregationRule(
                rule_id="category_viral_rate",
                name="Category Viral Rate",
                source_fields=["view_count"],
                target_field="category_viral_percentage",
                aggregation_type=AggregationType.COUNT,
                dimensions=[AggregationDimension.CONTENT_CATEGORY, AggregationDimension.VIRAL_POTENTIAL],
                time_window=TimeWindow.MONTHLY,
                filters={"view_count": {"min": 100000}}
            ),
            
            # Temporal pattern analysis
            AggregationRule(
                rule_id="hourly_performance",
                name="Hourly Performance Patterns",
                source_fields=["view_count", "like_count"],
                target_field="hourly_avg_engagement",
                aggregation_type=AggregationType.AVERAGE,
                dimensions=[AggregationDimension.TIME_PERIOD],
                time_window=TimeWindow.HOURLY
            )
        ]
        
        for rule in default_rules:
            self.aggregation_rules[rule.rule_id] = rule
    
    async def _start_background_processing(self) -> None:
        """Start background processing tasks"""
        # Periodic buffer flushing
        async def flush_buffers_periodically():
            while True:
                try:
                    await asyncio.sleep(self.buffer_flush_interval)
                    for buffer_name in list(self.real_time_buffers.keys()):
                        await self._flush_real_time_buffer(buffer_name)
                except Exception as e:
                    self.logger.error(f"Error in periodic buffer flush: {e}")
        
        asyncio.create_task(flush_buffers_periodically())
    
    def get_aggregation_stats(self) -> Dict[str, Any]:
        """Get aggregation statistics"""
        stats = self.aggregation_stats.copy()
        
        # Calculate additional metrics
        if stats['processing_times']:
            stats['average_processing_time'] = sum(stats['processing_times']) / len(stats['processing_times'])
        else:
            stats['average_processing_time'] = 0
        
        total_aggregations = stats['total_aggregations']
        if total_aggregations > 0:
            stats['success_rate'] = (stats['successful_aggregations'] / total_aggregations) * 100
        else:
            stats['success_rate'] = 0
        
        # Add cache statistics
        total_cache_requests = stats['cache_hits'] + stats['cache_misses']
        if total_cache_requests > 0:
            stats['cache_hit_rate'] = (stats['cache_hits'] / total_cache_requests) * 100
        else:
            stats['cache_hit_rate'] = 0
        
        return stats
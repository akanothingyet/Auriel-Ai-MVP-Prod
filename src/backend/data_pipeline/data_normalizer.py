"""
Data Normalization Pipeline for Auriel AI MVP
Handles data standardization, cleaning, and format harmonization across all platforms
"""

import json
import logging
import asyncio
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import re
import uuid
from urllib.parse import urlparse
import hashlib

class DataQualityLevel(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    POOR = "poor"

class NormalizationRuleType(Enum):
    FIELD_MAPPING = "field_mapping"
    VALUE_TRANSFORMATION = "value_transformation"
    DATA_ENRICHMENT = "data_enrichment"
    VALIDATION = "validation"
    CLEANING = "cleaning"

@dataclass
class NormalizationRule:
    """Configuration for data normalization rules"""
    rule_id: str
    rule_type: NormalizationRuleType
    source_field: str
    target_field: str
    transformation_function: str
    parameters: Dict[str, Any]
    priority: int = 1
    enabled: bool = True

@dataclass
class DataQualityReport:
    """Data quality assessment report"""
    overall_score: float
    quality_level: DataQualityLevel
    completeness_score: float
    accuracy_score: float
    consistency_score: float
    validity_score: float
    issues: List[str]
    recommendations: List[str]
    processed_fields: int
    failed_validations: int

class DataNormalizer:
    """
    Comprehensive data normalization engine that standardizes data from multiple platforms
    and formats into consistent, high-quality datasets for ML and analytics
    """
    
    def __init__(self, database_client=None, cache_client=None, config: Optional[Dict] = None):
        """
        Initialize the data normalizer
        
        Args:
            database_client: Database client for storing normalization rules
            cache_client: Redis cache for caching normalized data
            config: Normalization configuration
        """
        self.db = database_client
        self.cache = cache_client
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Normalization rules registry
        self.normalization_rules: Dict[str, List[NormalizationRule]] = {
            'video_metadata': [],
            'platform_data': [],
            'user_data': [],
            'engagement_data': [],
            'content_data': []
        }
        
        # Statistics tracking
        self.normalization_stats = {
            'total_records_processed': 0,
            'successful_normalizations': 0,
            'failed_normalizations': 0,
            'data_quality_scores': [],
            'processing_times': [],
            'rules_applied': {},
            'field_coverage': {}
        }
        
        # Load default normalization rules
        self._load_default_rules()
    
    async def normalize_video_metadata(self, raw_metadata: Dict[str, Any], 
                                     platform: str = None) -> Tuple[Dict[str, Any], DataQualityReport]:
        """
        Normalize video metadata from any platform into standardized format
        
        Args:
            raw_metadata: Raw metadata from platform
            platform: Source platform identifier
            
        Returns:
            Tuple of (normalized_data, quality_report)
        """
        start_time = datetime.now()
        
        try:
            # Apply normalization rules for video metadata
            normalized_data = await self._apply_normalization_rules(
                raw_metadata, 'video_metadata', platform
            )
            
            # Perform data quality assessment
            quality_report = await self._assess_data_quality(normalized_data, 'video_metadata')
            
            # Track statistics
            processing_time = (datetime.now() - start_time).total_seconds()
            self.normalization_stats['total_records_processed'] += 1
            self.normalization_stats['processing_times'].append(processing_time)
            self.normalization_stats['data_quality_scores'].append(quality_report.overall_score)
            
            if quality_report.quality_level != DataQualityLevel.POOR:
                self.normalization_stats['successful_normalizations'] += 1
            else:
                self.normalization_stats['failed_normalizations'] += 1
            
            self.logger.info(f"Normalized video metadata with quality score: {quality_report.overall_score:.2f}")
            
            return normalized_data, quality_report
            
        except Exception as e:
            self.normalization_stats['failed_normalizations'] += 1
            self.logger.error(f"Error normalizing video metadata: {e}")
            
            # Return original data with poor quality report
            poor_quality = DataQualityReport(
                overall_score=0.0,
                quality_level=DataQualityLevel.POOR,
                completeness_score=0.0,
                accuracy_score=0.0,
                consistency_score=0.0,
                validity_score=0.0,
                issues=[f"Normalization failed: {str(e)}"],
                recommendations=["Review input data format and normalization rules"],
                processed_fields=0,
                failed_validations=1
            )
            
            return raw_metadata, poor_quality
    
    async def normalize_platform_data(self, raw_data: Dict[str, Any], 
                                    platform: str) -> Tuple[Dict[str, Any], DataQualityReport]:
        """
        Normalize platform-specific data structures
        
        Args:
            raw_data: Raw platform data
            platform: Platform identifier
            
        Returns:
            Tuple of (normalized_data, quality_report)
        """
        try:
            # Platform-specific normalization
            if platform.lower() == 'youtube':
                normalized_data = await self._normalize_youtube_data(raw_data)
            elif platform.lower() == 'tiktok':
                normalized_data = await self._normalize_tiktok_data(raw_data)
            elif platform.lower() == 'instagram':
                normalized_data = await self._normalize_instagram_data(raw_data)
            else:
                # Generic normalization
                normalized_data = await self._apply_normalization_rules(
                    raw_data, 'platform_data', platform
                )
            
            # Assess quality
            quality_report = await self._assess_data_quality(normalized_data, 'platform_data')
            
            return normalized_data, quality_report
            
        except Exception as e:
            self.logger.error(f"Error normalizing platform data: {e}")
            raise
    
    async def normalize_batch_data(self, data_batch: List[Dict[str, Any]], 
                                 data_type: str, platform: str = None,
                                 parallel_processing: bool = True) -> List[Tuple[Dict[str, Any], DataQualityReport]]:
        """
        Normalize a batch of data records with parallel processing
        
        Args:
            data_batch: List of raw data records
            data_type: Type of data ('video_metadata', 'platform_data', etc.)
            platform: Source platform
            parallel_processing: Whether to use parallel processing
            
        Returns:
            List of (normalized_data, quality_report) tuples
        """
        results = []
        
        if parallel_processing and len(data_batch) > 1:
            # Process in parallel with concurrency limit
            semaphore = asyncio.Semaphore(self.config.get('max_concurrent_normalizations', 10))
            
            async def normalize_single(data_item):
                async with semaphore:
                    if data_type == 'video_metadata':
                        return await self.normalize_video_metadata(data_item, platform)
                    elif data_type == 'platform_data':
                        return await self.normalize_platform_data(data_item, platform)
                    else:
                        # Generic normalization
                        normalized = await self._apply_normalization_rules(
                            data_item, data_type, platform
                        )
                        quality = await self._assess_data_quality(normalized, data_type)
                        return normalized, quality
            
            # Execute all normalizations in parallel
            results = await asyncio.gather(
                *[normalize_single(item) for item in data_batch],
                return_exceptions=True
            )
            
            # Handle exceptions
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    self.logger.error(f"Error normalizing batch item {i}: {result}")
                    poor_quality = DataQualityReport(
                        overall_score=0.0,
                        quality_level=DataQualityLevel.POOR,
                        completeness_score=0.0,
                        accuracy_score=0.0,
                        consistency_score=0.0,
                        validity_score=0.0,
                        issues=[f"Normalization failed: {str(result)}"],
                        recommendations=["Review input data format"],
                        processed_fields=0,
                        failed_validations=1
                    )
                    processed_results.append((data_batch[i], poor_quality))
                else:
                    processed_results.append(result)
            
            results = processed_results
        else:
            # Sequential processing
            for data_item in data_batch:
                try:
                    if data_type == 'video_metadata':
                        result = await self.normalize_video_metadata(data_item, platform)
                    elif data_type == 'platform_data':
                        result = await self.normalize_platform_data(data_item, platform)
                    else:
                        normalized = await self._apply_normalization_rules(
                            data_item, data_type, platform
                        )
                        quality = await self._assess_data_quality(normalized, data_type)
                        result = (normalized, quality)
                    
                    results.append(result)
                    
                except Exception as e:
                    self.logger.error(f"Error normalizing batch item: {e}")
                    poor_quality = DataQualityReport(
                        overall_score=0.0,
                        quality_level=DataQualityLevel.POOR,
                        completeness_score=0.0,
                        accuracy_score=0.0,
                        consistency_score=0.0,
                        validity_score=0.0,
                        issues=[f"Normalization failed: {str(e)}"],
                        recommendations=["Review input data format"],
                        processed_fields=0,
                        failed_validations=1
                    )
                    results.append((data_item, poor_quality))
        
        return results
    
    async def _apply_normalization_rules(self, raw_data: Dict[str, Any], 
                                       data_type: str, platform: str = None) -> Dict[str, Any]:
        """Apply normalization rules to raw data"""
        normalized_data = raw_data.copy()
        
        # Get applicable rules
        rules = self.normalization_rules.get(data_type, [])
        if platform:
            # Add platform-specific rules
            platform_rules = self.normalization_rules.get(f'{data_type}_{platform}', [])
            rules.extend(platform_rules)
        
        # Sort rules by priority
        rules = sorted([r for r in rules if r.enabled], key=lambda x: x.priority)
        
        # Apply each rule
        for rule in rules:
            try:
                normalized_data = await self._apply_single_rule(normalized_data, rule)
                
                # Track rule usage
                rule_key = f"{data_type}_{rule.rule_id}"
                if rule_key not in self.normalization_stats['rules_applied']:
                    self.normalization_stats['rules_applied'][rule_key] = 0
                self.normalization_stats['rules_applied'][rule_key] += 1
                
            except Exception as e:
                self.logger.warning(f"Failed to apply rule {rule.rule_id}: {e}")
        
        return normalized_data
    
    async def _apply_single_rule(self, data: Dict[str, Any], rule: NormalizationRule) -> Dict[str, Any]:
        """Apply a single normalization rule"""
        result_data = data.copy()
        
        if rule.rule_type == NormalizationRuleType.FIELD_MAPPING:
            # Map field names
            if rule.source_field in data:
                result_data[rule.target_field] = data[rule.source_field]
                if rule.parameters.get('remove_source', False):
                    del result_data[rule.source_field]
        
        elif rule.rule_type == NormalizationRuleType.VALUE_TRANSFORMATION:
            # Transform field values
            if rule.source_field in data:
                original_value = data[rule.source_field]
                transformed_value = await self._transform_value(
                    original_value, rule.transformation_function, rule.parameters
                )
                result_data[rule.target_field] = transformed_value
        
        elif rule.rule_type == NormalizationRuleType.DATA_ENRICHMENT:
            # Enrich data with additional fields
            enriched_value = await self._enrich_data(
                data, rule.transformation_function, rule.parameters
            )
            result_data[rule.target_field] = enriched_value
        
        elif rule.rule_type == NormalizationRuleType.VALIDATION:
            # Validate field values
            if rule.source_field in data:
                is_valid = await self._validate_field(
                    data[rule.source_field], rule.transformation_function, rule.parameters
                )
                if not is_valid and rule.parameters.get('remove_invalid', False):
                    del result_data[rule.source_field]
        
        elif rule.rule_type == NormalizationRuleType.CLEANING:
            # Clean field values
            if rule.source_field in data:
                cleaned_value = await self._clean_field_value(
                    data[rule.source_field], rule.transformation_function, rule.parameters
                )
                result_data[rule.target_field] = cleaned_value
        
        return result_data
    
    async def _transform_value(self, value: Any, function_name: str, parameters: Dict) -> Any:
        """Transform a value using specified function"""
        if function_name == 'to_lowercase':
            return str(value).lower() if value else value
        elif function_name == 'to_uppercase':
            return str(value).upper() if value else value
        elif function_name == 'normalize_url':
            return self._normalize_url(str(value)) if value else value
        elif function_name == 'parse_duration':
            return self._parse_duration(value)
        elif function_name == 'normalize_date':
            return self._normalize_date(value)
        elif function_name == 'extract_hashtags':
            return self._extract_hashtags(str(value)) if value else []
        elif function_name == 'clean_text':
            return self._clean_text(str(value)) if value else value
        elif function_name == 'format_number':
            return self._format_number(value, parameters)
        else:
            return value
    
    async def _enrich_data(self, data: Dict[str, Any], function_name: str, parameters: Dict) -> Any:
        """Enrich data with additional computed fields"""
        if function_name == 'generate_id':
            return str(uuid.uuid4())
        elif function_name == 'compute_hash':
            source_fields = parameters.get('source_fields', [])
            hash_input = ''.join([str(data.get(field, '')) for field in source_fields])
            return hashlib.md5(hash_input.encode()).hexdigest()
        elif function_name == 'extract_platform':
            url = data.get('url', '')
            return self._extract_platform_from_url(url)
        elif function_name == 'compute_engagement_rate':
            likes = data.get('like_count', 0)
            views = data.get('view_count', 1)
            return round((likes / views) * 100, 2) if views > 0 else 0
        elif function_name == 'classify_content_type':
            return self._classify_content_type(data)
        else:
            return None
    
    async def _validate_field(self, value: Any, validation_type: str, parameters: Dict) -> bool:
        """Validate field value"""
        if validation_type == 'not_empty':
            return bool(value and str(value).strip())
        elif validation_type == 'url_format':
            return self._is_valid_url(str(value)) if value else False
        elif validation_type == 'number_range':
            try:
                num_value = float(value)
                min_val = parameters.get('min', float('-inf'))
                max_val = parameters.get('max', float('inf'))
                return min_val <= num_value <= max_val
            except (ValueError, TypeError):
                return False
        elif validation_type == 'regex_match':
            pattern = parameters.get('pattern', '')
            return bool(re.match(pattern, str(value))) if value and pattern else False
        else:
            return True
    
    async def _clean_field_value(self, value: Any, cleaning_type: str, parameters: Dict) -> Any:
        """Clean field value"""
        if cleaning_type == 'remove_html':
            return re.sub(r'<[^>]+>', '', str(value)) if value else value
        elif cleaning_type == 'trim_whitespace':
            return str(value).strip() if value else value
        elif cleaning_type == 'remove_special_chars':
            return re.sub(r'[^\w\s]', '', str(value)) if value else value
        elif cleaning_type == 'normalize_spaces':
            return ' '.join(str(value).split()) if value else value
        else:
            return value
    
    async def _assess_data_quality(self, data: Dict[str, Any], data_type: str) -> DataQualityReport:
        """Assess the quality of normalized data"""
        issues = []
        recommendations = []
        
        # Define expected fields for each data type
        expected_fields = {
            'video_metadata': ['id', 'title', 'url', 'platform', 'upload_date'],
            'platform_data': ['platform', 'content_id', 'metrics'],
            'user_data': ['user_id', 'username'],
            'engagement_data': ['likes', 'views', 'engagement_rate'],
            'content_data': ['content_type', 'content_text']
        }
        
        required_fields = expected_fields.get(data_type, [])
        
        # Completeness assessment
        present_fields = [field for field in required_fields if data.get(field) is not None]
        completeness_score = len(present_fields) / len(required_fields) if required_fields else 1.0
        
        if completeness_score < 0.8:
            missing_fields = [field for field in required_fields if data.get(field) is None]
            issues.append(f"Missing required fields: {', '.join(missing_fields)}")
            recommendations.append("Enhance data extraction to capture missing fields")
        
        # Accuracy assessment (based on validation rules)
        accuracy_score = 1.0
        validation_failures = 0
        
        for field in present_fields:
            value = data[field]
            if field == 'url' and not self._is_valid_url(str(value)):
                accuracy_score -= 0.1
                validation_failures += 1
                issues.append(f"Invalid URL format in field: {field}")
            elif field == 'upload_date' and not self._is_valid_date(value):
                accuracy_score -= 0.1
                validation_failures += 1
                issues.append(f"Invalid date format in field: {field}")
        
        accuracy_score = max(0.0, accuracy_score)
        
        # Consistency assessment
        consistency_score = 1.0
        if data.get('platform') and data.get('url'):
            platform_from_url = self._extract_platform_from_url(data['url'])
            if platform_from_url != 'unknown' and platform_from_url != data['platform'].lower():
                consistency_score -= 0.2
                issues.append("Platform field inconsistent with URL")
        
        # Validity assessment
        validity_score = 1.0
        if data.get('view_count', 0) < 0:
            validity_score -= 0.2
            issues.append("Negative view count")
        if data.get('like_count', 0) < 0:
            validity_score -= 0.2
            issues.append("Negative like count")
        
        # Calculate overall score
        overall_score = (completeness_score + accuracy_score + consistency_score + validity_score) / 4
        
        # Determine quality level
        if overall_score >= 0.9:
            quality_level = DataQualityLevel.HIGH
        elif overall_score >= 0.7:
            quality_level = DataQualityLevel.MEDIUM
        elif overall_score >= 0.5:
            quality_level = DataQualityLevel.LOW
        else:
            quality_level = DataQualityLevel.POOR
            recommendations.append("Consider rejecting this record or applying additional cleaning")
        
        return DataQualityReport(
            overall_score=overall_score,
            quality_level=quality_level,
            completeness_score=completeness_score,
            accuracy_score=accuracy_score,
            consistency_score=consistency_score,
            validity_score=validity_score,
            issues=issues,
            recommendations=recommendations,
            processed_fields=len(data),
            failed_validations=validation_failures
        )
    
    # Platform-specific normalization methods
    async def _normalize_youtube_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize YouTube-specific data"""
        normalized = {
            'id': raw_data.get('id', {}).get('videoId') or raw_data.get('videoId'),
            'title': raw_data.get('snippet', {}).get('title', ''),
            'description': raw_data.get('snippet', {}).get('description', ''),
            'url': f"https://www.youtube.com/watch?v={raw_data.get('id', {}).get('videoId') or raw_data.get('videoId')}",
            'thumbnail_url': raw_data.get('snippet', {}).get('thumbnails', {}).get('high', {}).get('url', ''),
            'upload_date': self._normalize_date(raw_data.get('snippet', {}).get('publishedAt')),
            'creator_name': raw_data.get('snippet', {}).get('channelTitle', ''),
            'creator_id': raw_data.get('snippet', {}).get('channelId', ''),
            'view_count': int(raw_data.get('statistics', {}).get('viewCount', 0)),
            'like_count': int(raw_data.get('statistics', {}).get('likeCount', 0)),
            'comment_count': int(raw_data.get('statistics', {}).get('commentCount', 0)),
            'duration_seconds': self._parse_duration(raw_data.get('contentDetails', {}).get('duration', 'PT0S')),
            'platform': 'youtube',
            'category_id': raw_data.get('snippet', {}).get('categoryId'),
            'tags': raw_data.get('snippet', {}).get('tags', []),
            'language': raw_data.get('snippet', {}).get('defaultLanguage', ''),
            'raw_metadata': raw_data
        }
        
        # Calculate engagement rate
        if normalized['view_count'] > 0:
            normalized['engagement_rate'] = round(
                (normalized['like_count'] / normalized['view_count']) * 100, 2
            )
        else:
            normalized['engagement_rate'] = 0
        
        return normalized
    
    async def _normalize_tiktok_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize TikTok-specific data"""
        normalized = {
            'id': raw_data.get('id', ''),
            'title': raw_data.get('desc', ''),
            'description': raw_data.get('desc', ''),
            'url': raw_data.get('webVideoUrl', ''),
            'thumbnail_url': raw_data.get('video', {}).get('cover', ''),
            'upload_date': self._normalize_date(raw_data.get('createTime')),
            'creator_name': raw_data.get('author', {}).get('nickname', ''),
            'creator_id': raw_data.get('author', {}).get('id', ''),
            'view_count': int(raw_data.get('stats', {}).get('playCount', 0)),
            'like_count': int(raw_data.get('stats', {}).get('diggCount', 0)),
            'share_count': int(raw_data.get('stats', {}).get('shareCount', 0)),
            'comment_count': int(raw_data.get('stats', {}).get('commentCount', 0)),
            'duration_seconds': int(raw_data.get('video', {}).get('duration', 0)),
            'platform': 'tiktok',
            'hashtags': self._extract_hashtags(raw_data.get('desc', '')),
            'music': raw_data.get('music', {}),
            'raw_metadata': raw_data
        }
        
        # Calculate engagement rate
        if normalized['view_count'] > 0:
            total_engagement = normalized['like_count'] + normalized['share_count'] + normalized['comment_count']
            normalized['engagement_rate'] = round(
                (total_engagement / normalized['view_count']) * 100, 2
            )
        else:
            normalized['engagement_rate'] = 0
        
        return normalized
    
    async def _normalize_instagram_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize Instagram-specific data"""
        normalized = {
            'id': raw_data.get('id', ''),
            'title': raw_data.get('caption', {}).get('text', ''),
            'description': raw_data.get('caption', {}).get('text', ''),
            'url': raw_data.get('permalink', ''),
            'thumbnail_url': raw_data.get('thumbnail_url', ''),
            'upload_date': self._normalize_date(raw_data.get('timestamp')),
            'creator_name': raw_data.get('username', ''),
            'creator_id': raw_data.get('owner', {}).get('id', ''),
            'like_count': int(raw_data.get('like_count', 0)),
            'comment_count': int(raw_data.get('comments_count', 0)),
            'platform': 'instagram',
            'media_type': raw_data.get('media_type', ''),
            'hashtags': self._extract_hashtags(raw_data.get('caption', {}).get('text', '')),
            'raw_metadata': raw_data
        }
        
        return normalized
    
    # Utility methods
    def _normalize_url(self, url: str) -> str:
        """Normalize URL format"""
        if not url:
            return url
        
        # Ensure URL has protocol
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # Parse and reconstruct URL to normalize format
        try:
            parsed = urlparse(url)
            return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        except:
            return url
    
    def _parse_duration(self, duration_str: str) -> int:
        """Parse duration string to seconds"""
        if not duration_str:
            return 0
        
        # YouTube ISO 8601 duration format (PT1M30S)
        if duration_str.startswith('PT'):
            import re
            pattern = r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?'
            match = re.match(pattern, duration_str)
            if match:
                hours = int(match.group(1) or 0)
                minutes = int(match.group(2) or 0)
                seconds = int(match.group(3) or 0)
                return hours * 3600 + minutes * 60 + seconds
        
        # Try to parse as number
        try:
            return int(float(duration_str))
        except:
            return 0
    
    def _normalize_date(self, date_value: Any) -> Optional[str]:
        """Normalize date to ISO format"""
        if not date_value:
            return None
        
        try:
            if isinstance(date_value, (int, float)):
                # Unix timestamp
                dt = datetime.fromtimestamp(date_value, tz=timezone.utc)
            elif isinstance(date_value, str):
                # Try to parse various date formats
                from dateutil.parser import parse
                dt = parse(date_value)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
            else:
                return None
            
            return dt.isoformat()
            
        except:
            return str(date_value) if date_value else None
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        if not text:
            return []
        
        # Find hashtags using regex
        hashtag_pattern = r'#(\w+)'
        hashtags = re.findall(hashtag_pattern, text.lower())
        return list(set(hashtags))  # Remove duplicates
    
    def _clean_text(self, text: str) -> str:
        """Clean text content"""
        if not text:
            return text
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        # Remove or normalize special characters
        text = text.replace('\n', ' ').replace('\r', ' ')
        
        return text.strip()
    
    def _format_number(self, value: Any, parameters: Dict) -> Union[int, float]:
        """Format number according to parameters"""
        try:
            num_value = float(value)
            
            if parameters.get('integer', False):
                return int(num_value)
            
            decimal_places = parameters.get('decimal_places')
            if decimal_places is not None:
                return round(num_value, decimal_places)
            
            return num_value
            
        except (ValueError, TypeError):
            return 0
    
    def _extract_platform_from_url(self, url: str) -> str:
        """Extract platform from URL"""
        if not url:
            return 'unknown'
        
        url_lower = url.lower()
        if 'youtube.com' in url_lower or 'youtu.be' in url_lower:
            return 'youtube'
        elif 'tiktok.com' in url_lower:
            return 'tiktok'
        elif 'instagram.com' in url_lower:
            return 'instagram'
        elif 'facebook.com' in url_lower:
            return 'facebook'
        elif 'twitter.com' in url_lower or 'x.com' in url_lower:
            return 'twitter'
        else:
            return 'unknown'
    
    def _classify_content_type(self, data: Dict[str, Any]) -> str:
        """Classify content type based on data"""
        title = data.get('title', '').lower()
        description = data.get('description', '').lower()
        
        # Simple keyword-based classification
        if any(word in title + ' ' + description for word in ['tutorial', 'how to', 'guide']):
            return 'educational'
        elif any(word in title + ' ' + description for word in ['music', 'song', 'album']):
            return 'music'
        elif any(word in title + ' ' + description for word in ['game', 'gaming', 'play']):
            return 'gaming'
        elif any(word in title + ' ' + description for word in ['news', 'breaking', 'report']):
            return 'news'
        elif any(word in title + ' ' + description for word in ['comedy', 'funny', 'humor']):
            return 'entertainment'
        else:
            return 'general'
    
    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    def _is_valid_date(self, date_value: Any) -> bool:
        """Check if date value is valid"""
        try:
            if isinstance(date_value, str):
                from dateutil.parser import parse
                parse(date_value)
                return True
            elif isinstance(date_value, (int, float)):
                datetime.fromtimestamp(date_value)
                return True
            return False
        except:
            return False
    
    def _load_default_rules(self) -> None:
        """Load default normalization rules"""
        # Video metadata rules
        video_rules = [
            NormalizationRule(
                rule_id="video_id_generation",
                rule_type=NormalizationRuleType.DATA_ENRICHMENT,
                source_field="",
                target_field="normalized_id",
                transformation_function="generate_id",
                parameters={},
                priority=1
            ),
            NormalizationRule(
                rule_id="url_normalization",
                rule_type=NormalizationRuleType.VALUE_TRANSFORMATION,
                source_field="url",
                target_field="url",
                transformation_function="normalize_url",
                parameters={},
                priority=2
            ),
            NormalizationRule(
                rule_id="date_normalization",
                rule_type=NormalizationRuleType.VALUE_TRANSFORMATION,
                source_field="upload_date",
                target_field="upload_date",
                transformation_function="normalize_date",
                parameters={},
                priority=2
            ),
            NormalizationRule(
                rule_id="text_cleaning",
                rule_type=NormalizationRuleType.CLEANING,
                source_field="title",
                target_field="title",
                transformation_function="clean_text",
                parameters={},
                priority=3
            ),
            NormalizationRule(
                rule_id="engagement_rate_calculation",
                rule_type=NormalizationRuleType.DATA_ENRICHMENT,
                source_field="",
                target_field="engagement_rate",
                transformation_function="compute_engagement_rate",
                parameters={},
                priority=4
            )
        ]
        
        self.normalization_rules['video_metadata'] = video_rules
    
    def get_normalization_stats(self) -> Dict[str, Any]:
        """Get normalization statistics"""
        stats = self.normalization_stats.copy()
        
        # Calculate additional metrics
        if stats['processing_times']:
            stats['average_processing_time'] = sum(stats['processing_times']) / len(stats['processing_times'])
        else:
            stats['average_processing_time'] = 0
        
        if stats['data_quality_scores']:
            stats['average_quality_score'] = sum(stats['data_quality_scores']) / len(stats['data_quality_scores'])
        else:
            stats['average_quality_score'] = 0
        
        total_processed = stats['total_records_processed']
        if total_processed > 0:
            stats['success_rate'] = (stats['successful_normalizations'] / total_processed) * 100
        else:
            stats['success_rate'] = 0
        
        return stats
    
    async def add_normalization_rule(self, data_type: str, rule: NormalizationRule) -> bool:
        """Add a new normalization rule"""
        try:
            if data_type not in self.normalization_rules:
                self.normalization_rules[data_type] = []
            
            self.normalization_rules[data_type].append(rule)
            self.logger.info(f"Added normalization rule {rule.rule_id} for {data_type}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding normalization rule: {e}")
            return False
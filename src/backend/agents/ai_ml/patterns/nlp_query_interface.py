"""
Natural Language Query Interface for Pattern Database
====================================================

Enables natural language queries for pattern search and analysis using
NLP techniques and query translation.
"""

from typing import List, Dict, Any, Optional, Tuple, Set
import re
import spacy
from transformers import pipeline, AutoTokenizer, AutoModel
import torch
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from .pattern_types import PatternCategory, PatternTypeRegistry
from .query_optimizer import QueryOptimizer
from .enhanced_pattern_database import EnhancedPatternDatabase
import logging

logger = logging.getLogger(__name__)


class QueryIntent(Enum):
    """Types of query intents."""
    SEARCH = "search"
    TRENDING = "trending"
    COMPARISON = "comparison"
    RECOMMENDATION = "recommendation"
    ANALYTICS = "analytics"
    PERFORMANCE = "performance"
    CORRELATION = "correlation"


@dataclass
class ParsedQuery:
    """Parsed natural language query."""
    intent: QueryIntent
    categories: List[PatternCategory]
    filters: Dict[str, Any]
    sort_by: Optional[str]
    limit: int
    time_range: Optional[Dict[str, Any]]
    entities: Dict[str, List[str]]
    confidence: float


class NLPQueryInterface:
    """Natural language interface for pattern database queries."""
    
    def __init__(self, pattern_db: EnhancedPatternDatabase, query_optimizer: QueryOptimizer):
        """
        Initialize NLP query interface.
        
        Args:
            pattern_db: Pattern database instance
            query_optimizer: Query optimizer instance
        """
        self.pattern_db = pattern_db
        self.query_optimizer = query_optimizer
        
        # Load NLP models
        try:
            # Load spaCy for entity recognition
            self.nlp = spacy.load("en_core_web_sm")
        except:
            logger.warning("spaCy model not found, installing...")
            import subprocess
            subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"])
            self.nlp = spacy.load("en_core_web_sm")
        
        # Load transformer for intent classification
        self.intent_classifier = pipeline(
            "zero-shot-classification",
            model="facebook/bart-large-mnli"
        )
        
        # Intent templates
        self.intent_labels = [
            "search for patterns",
            "find trending patterns",
            "compare patterns",
            "recommend patterns",
            "analyze pattern performance",
            "show pattern analytics",
            "find pattern correlations"
        ]
        
        # Query patterns
        self.query_patterns = self._compile_query_patterns()
        
        # Entity mappings
        self.entity_mappings = self._create_entity_mappings()
    
    def process_query(self, query: str) -> List[Dict[str, Any]]:
        """
        Process natural language query and return results.
        
        Args:
            query: Natural language query string
            
        Returns:
            Query results
        """
        # Parse the query
        parsed_query = self.parse_query(query)
        
        # Log parsed query for debugging
        logger.info(f"Parsed query: {parsed_query}")
        
        # Execute based on intent
        if parsed_query.intent == QueryIntent.SEARCH:
            return self._execute_search_query(parsed_query)
        
        elif parsed_query.intent == QueryIntent.TRENDING:
            return self._execute_trending_query(parsed_query)
        
        elif parsed_query.intent == QueryIntent.COMPARISON:
            return self._execute_comparison_query(parsed_query)
        
        elif parsed_query.intent == QueryIntent.RECOMMENDATION:
            return self._execute_recommendation_query(parsed_query)
        
        elif parsed_query.intent == QueryIntent.ANALYTICS:
            return self._execute_analytics_query(parsed_query)
        
        elif parsed_query.intent == QueryIntent.PERFORMANCE:
            return self._execute_performance_query(parsed_query)
        
        elif parsed_query.intent == QueryIntent.CORRELATION:
            return self._execute_correlation_query(parsed_query)
        
        return []
    
    def parse_query(self, query: str) -> ParsedQuery:
        """
        Parse natural language query into structured format.
        
        Args:
            query: Natural language query
            
        Returns:
            Parsed query object
        """
        # Lowercase and clean query
        query_clean = query.lower().strip()
        
        # Classify intent
        intent, confidence = self._classify_intent(query_clean)
        
        # Extract entities
        entities = self._extract_entities(query_clean)
        
        # Extract filters and parameters
        filters = self._extract_filters(query_clean, entities)
        
        # Extract categories
        categories = self._extract_categories(query_clean, entities)
        
        # Extract time range
        time_range = self._extract_time_range(query_clean)
        
        # Extract sorting preference
        sort_by = self._extract_sort_preference(query_clean)
        
        # Extract limit
        limit = self._extract_limit(query_clean)
        
        return ParsedQuery(
            intent=intent,
            categories=categories,
            filters=filters,
            sort_by=sort_by,
            limit=limit,
            time_range=time_range,
            entities=entities,
            confidence=confidence
        )
    
    def _classify_intent(self, query: str) -> Tuple[QueryIntent, float]:
        """Classify query intent."""
        # Use zero-shot classification
        result = self.intent_classifier(query, self.intent_labels)
        
        # Map to QueryIntent
        intent_map = {
            "search for patterns": QueryIntent.SEARCH,
            "find trending patterns": QueryIntent.TRENDING,
            "compare patterns": QueryIntent.COMPARISON,
            "recommend patterns": QueryIntent.RECOMMENDATION,
            "analyze pattern performance": QueryIntent.PERFORMANCE,
            "show pattern analytics": QueryIntent.ANALYTICS,
            "find pattern correlations": QueryIntent.CORRELATION
        }
        
        top_label = result['labels'][0]
        confidence = result['scores'][0]
        
        intent = intent_map.get(top_label, QueryIntent.SEARCH)
        
        return intent, confidence
    
    def _extract_entities(self, query: str) -> Dict[str, List[str]]:
        """Extract named entities from query."""
        doc = self.nlp(query)
        
        entities = {
            'platforms': [],
            'categories': [],
            'metrics': [],
            'time_expressions': [],
            'numbers': []
        }
        
        # Extract platforms
        platform_keywords = ['tiktok', 'youtube', 'instagram', 'twitter', 'facebook']
        for platform in platform_keywords:
            if platform in query:
                entities['platforms'].append(platform)
        
        # Extract categories
        for category in PatternCategory:
            if category.value in query:
                entities['categories'].append(category.value)
        
        # Extract metrics
        metric_keywords = ['engagement', 'viral', 'success', 'performance', 'retention']
        for metric in metric_keywords:
            if metric in query:
                entities['metrics'].append(metric)
        
        # Extract time expressions
        time_patterns = [
            r'last (\d+) (days?|weeks?|months?)',
            r'past (\d+) (days?|weeks?|months?)',
            r'recent',
            r'today',
            r'this week',
            r'this month'
        ]
        
        for pattern in time_patterns:
            matches = re.findall(pattern, query)
            for match in matches:
                if isinstance(match, tuple):
                    entities['time_expressions'].append(' '.join(match))
                else:
                    entities['time_expressions'].append(match)
        
        # Extract numbers
        for token in doc:
            if token.like_num:
                entities['numbers'].append(token.text)
        
        return entities
    
    def _extract_categories(self, query: str, entities: Dict[str, List[str]]) -> List[PatternCategory]:
        """Extract pattern categories from query."""
        categories = []
        
        # Check explicit category mentions
        for category_name in entities['categories']:
            try:
                categories.append(PatternCategory(category_name))
            except ValueError:
                pass
        
        # Check for category keywords
        category_keywords = {
            'visual': ['visual', 'video', 'image', 'color', 'style'],
            'audio': ['audio', 'sound', 'music', 'voice'],
            'temporal': ['timing', 'duration', 'pacing', 'tempo'],
            'emotional': ['emotion', 'mood', 'feeling', 'sentiment'],
            'engagement': ['engagement', 'viral', 'share', 'like']
        }
        
        for category, keywords in category_keywords.items():
            if any(keyword in query for keyword in keywords):
                try:
                    categories.append(PatternCategory(category))
                except ValueError:
                    pass
        
        # Remove duplicates
        return list(set(categories))
    
    def _extract_filters(self, query: str, entities: Dict[str, List[str]]) -> Dict[str, Any]:
        """Extract query filters."""
        filters = {}
        
        # Platform filter
        if entities['platforms']:
            if len(entities['platforms']) == 1:
                filters['platform'] = entities['platforms'][0]
            else:
                filters['platforms'] = entities['platforms']
        
        # Success score filter
        success_patterns = [
            (r'(?:at least|minimum|min) (\d+)%? success', 'min_success_score'),
            (r'(?:above|over|greater than) (\d+)%? success', 'min_success_score'),
            (r'highly successful', 'min_success_score', 0.8),
            (r'very successful', 'min_success_score', 0.7),
            (r'successful', 'min_success_score', 0.6)
        ]
        
        for pattern in success_patterns:
            if len(pattern) == 3:
                regex, filter_name, value = pattern
                if re.search(regex, query):
                    filters[filter_name] = value
            else:
                regex, filter_name = pattern
                match = re.search(regex, query)
                if match:
                    value = float(match.group(1)) / 100 if float(match.group(1)) > 1 else float(match.group(1))
                    filters[filter_name] = value
        
        # Viral score filter
        if 'viral' in query:
            if 'highly viral' in query:
                filters['min_viral_score'] = 0.8
            elif 'very viral' in query:
                filters['min_viral_score'] = 0.7
            else:
                filters['min_viral_score'] = 0.5
        
        return filters
    
    def _extract_time_range(self, query: str) -> Optional[Dict[str, Any]]:
        """Extract time range from query."""
        # Pattern matching for time expressions
        time_patterns = [
            (r'last (\d+) days?', 'days'),
            (r'past (\d+) days?', 'days'),
            (r'last (\d+) weeks?', 'weeks'),
            (r'past (\d+) weeks?', 'weeks'),
            (r'last (\d+) months?', 'months'),
            (r'past (\d+) months?', 'months'),
        ]
        
        for pattern, unit in time_patterns:
            match = re.search(pattern, query)
            if match:
                value = int(match.group(1))
                
                # Convert to days
                if unit == 'weeks':
                    value *= 7
                elif unit == 'months':
                    value *= 30
                
                return {'days': value}
        
        # Check for specific time keywords
        if 'today' in query:
            return {'days': 1}
        elif 'this week' in query:
            return {'days': 7}
        elif 'this month' in query:
            return {'days': 30}
        elif 'recent' in query:
            return {'days': 7}  # Default to last week
        
        return None
    
    def _extract_sort_preference(self, query: str) -> Optional[str]:
        """Extract sorting preference from query."""
        sort_patterns = {
            'most successful': 'success_score',
            'highest success': 'success_score',
            'most viral': 'viral_score',
            'highest viral': 'viral_score',
            'most engaging': 'engagement_score',
            'highest engagement': 'engagement_score',
            'most recent': 'created_at',
            'newest': 'created_at',
            'most used': 'usage_count',
            'most popular': 'usage_count'
        }
        
        for pattern, sort_field in sort_patterns.items():
            if pattern in query:
                return sort_field
        
        return None
    
    def _extract_limit(self, query: str) -> int:
        """Extract result limit from query."""
        # Look for explicit limit
        limit_patterns = [
            r'top (\d+)',
            r'first (\d+)',
            r'(\d+) results?',
            r'show (\d+)',
            r'limit (\d+)'
        ]
        
        for pattern in limit_patterns:
            match = re.search(pattern, query)
            if match:
                return int(match.group(1))
        
        # Default limits based on query type
        if 'all' in query:
            return 100
        elif 'top' in query or 'best' in query:
            return 10
        else:
            return 20
    
    def _execute_search_query(self, parsed_query: ParsedQuery) -> List[Dict[str, Any]]:
        """Execute pattern search query."""
        results = []
        
        if parsed_query.categories:
            # Search in specific categories
            for category in parsed_query.categories:
                # Create dummy embedding for search (in real implementation, 
                # this would be based on query semantics)
                query_embedding = np.random.randn(
                    self.pattern_db.dimensions.get(category, 128)
                )
                
                category_results = self.query_optimizer.search_patterns_optimized(
                    query_embedding=query_embedding,
                    category=category,
                    k=parsed_query.limit,
                    filters=parsed_query.filters
                )
                
                results.extend(category_results)
        else:
            # Search across all categories
            for category in PatternCategory:
                query_embedding = np.random.randn(
                    self.pattern_db.dimensions.get(category, 128)
                )
                
                category_results = self.query_optimizer.search_patterns_optimized(
                    query_embedding=query_embedding,
                    category=category,
                    k=parsed_query.limit // len(PatternCategory),
                    filters=parsed_query.filters
                )
                
                results.extend(category_results)
        
        # Sort if specified
        if parsed_query.sort_by:
            results.sort(key=lambda x: x.get(parsed_query.sort_by, 0), reverse=True)
        
        return results[:parsed_query.limit]
    
    def _execute_trending_query(self, parsed_query: ParsedQuery) -> List[Dict[str, Any]]:
        """Execute trending patterns query."""
        time_window = 7  # Default
        if parsed_query.time_range:
            time_window = parsed_query.time_range.get('days', 7)
        
        platform = parsed_query.filters.get('platform')
        category = parsed_query.categories[0] if parsed_query.categories else None
        
        trending = self.pattern_db.get_trending_patterns_by_category(
            category=category,
            platform=platform,
            time_window=time_window,
            limit=parsed_query.limit
        )
        
        # Flatten results
        results = []
        for category_patterns in trending.values():
            results.extend(category_patterns)
        
        return results[:parsed_query.limit]
    
    def _execute_comparison_query(self, parsed_query: ParsedQuery) -> List[Dict[str, Any]]:
        """Execute pattern comparison query."""
        # This would require specific pattern IDs to compare
        # For now, return top patterns from each category
        results = []
        
        for category in parsed_query.categories[:2]:  # Compare max 2 categories
            query_embedding = np.random.randn(
                self.pattern_db.dimensions.get(category, 128)
            )
            
            category_results = self.query_optimizer.search_patterns_optimized(
                query_embedding=query_embedding,
                category=category,
                k=5,
                filters=parsed_query.filters
            )
            
            for pattern in category_results:
                pattern['comparison_category'] = category.value
            
            results.extend(category_results)
        
        return results
    
    def _execute_recommendation_query(self, parsed_query: ParsedQuery) -> List[Dict[str, Any]]:
        """Execute pattern recommendation query."""
        # Get top performing patterns as seeds
        seed_patterns = []
        
        for category in parsed_query.categories or [PatternCategory.ENGAGEMENT]:
            trending = self.pattern_db.get_trending_patterns_by_category(
                category=category,
                limit=1
            )
            
            for patterns in trending.values():
                seed_patterns.extend(patterns)
        
        # Get recommendations based on seeds
        results = []
        for seed in seed_patterns[:3]:  # Use top 3 as seeds
            recommendations = self.query_optimizer.get_query_recommendations(
                pattern_id=seed['pattern_id'],
                recommendation_type='similar',
                limit=parsed_query.limit // 3
            )
            results.extend(recommendations)
        
        return results[:parsed_query.limit]
    
    def _execute_analytics_query(self, parsed_query: ParsedQuery) -> List[Dict[str, Any]]:
        """Execute analytics query."""
        # Return statistics and aggregated data
        stats = self.pattern_db.get_statistics()
        
        # Format as results
        results = [{
            'type': 'analytics',
            'data': stats,
            'filters': parsed_query.filters,
            'time_range': parsed_query.time_range
        }]
        
        return results
    
    def _execute_performance_query(self, parsed_query: ParsedQuery) -> List[Dict[str, Any]]:
        """Execute performance analysis query."""
        # Get patterns and analyze their performance
        results = []
        
        # Get patterns to analyze
        patterns = self._execute_search_query(parsed_query)
        
        # Add performance analysis to each
        for pattern in patterns[:10]:  # Analyze top 10
            pattern['performance_analysis'] = {
                'trend': 'improving' if pattern.get('viral_score', 0) > 0.7 else 'stable',
                'platform_optimization': 'recommended' if pattern.get('usage_count', 0) > 100 else 'optional',
                'success_factors': self._analyze_success_factors(pattern)
            }
            results.append(pattern)
        
        return results
    
    def _execute_correlation_query(self, parsed_query: ParsedQuery) -> List[Dict[str, Any]]:
        """Execute correlation analysis query."""
        # Find correlated patterns
        results = []
        
        # Get seed patterns
        seed_patterns = self._execute_search_query(parsed_query)[:5]
        
        for seed in seed_patterns:
            correlations = self.pattern_db.find_correlated_patterns(
                pattern_id=seed['pattern_id'],
                min_correlation=0.6,
                limit=5
            )
            
            for corr in correlations:
                corr['seed_pattern'] = seed['name']
                results.append(corr)
        
        return results[:parsed_query.limit]
    
    def _analyze_success_factors(self, pattern: Dict[str, Any]) -> List[str]:
        """Analyze success factors for a pattern."""
        factors = []
        
        if pattern.get('success_score', 0) > 0.8:
            factors.append('High success rate')
        
        if pattern.get('viral_score', 0) > 0.7:
            factors.append('Strong viral potential')
        
        if pattern.get('usage_count', 0) > 500:
            factors.append('Proven track record')
        
        if pattern.get('engagement_score', 0) > 0.8:
            factors.append('High engagement')
        
        return factors
    
    def _compile_query_patterns(self) -> Dict[str, re.Pattern]:
        """Compile regex patterns for query parsing."""
        return {
            'comparison': re.compile(r'compare|versus|vs|between|difference'),
            'trending': re.compile(r'trending|popular|hot|rising'),
            'recommendation': re.compile(r'recommend|suggest|similar|like'),
            'analytics': re.compile(r'analytics|statistics|stats|overview'),
            'performance': re.compile(r'performance|performing|effective'),
            'correlation': re.compile(r'correlat|related|associated|together')
        }
    
    def _create_entity_mappings(self) -> Dict[str, Dict[str, str]]:
        """Create entity name mappings."""
        return {
            'platforms': {
                'tiktok': 'tiktok',
                'tik tok': 'tiktok',
                'youtube': 'youtube',
                'yt': 'youtube',
                'instagram': 'instagram',
                'insta': 'instagram',
                'ig': 'instagram'
            },
            'metrics': {
                'viral': 'viral_score',
                'virality': 'viral_score',
                'engagement': 'engagement_score',
                'success': 'success_score',
                'performance': 'success_score'
            }
        }
    
    def generate_query_suggestions(self, partial_query: str) -> List[str]:
        """Generate query suggestions based on partial input."""
        suggestions = []
        
        # Common query templates
        templates = [
            "Show me trending {category} patterns",
            "Find highly viral patterns for {platform}",
            "Compare {category1} and {category2} patterns",
            "What are the most successful patterns in the last {time}",
            "Recommend patterns similar to {pattern}",
            "Analyze performance of {category} patterns",
            "Find patterns with high engagement on {platform}"
        ]
        
        # Generate suggestions based on partial query
        partial_lower = partial_query.lower()
        
        for template in templates:
            if any(word in template.lower() for word in partial_lower.split()):
                # Fill in template placeholders
                suggestion = template
                
                if '{category}' in suggestion:
                    suggestion = suggestion.replace('{category}', 'visual')
                if '{platform}' in suggestion:
                    suggestion = suggestion.replace('{platform}', 'tiktok')
                if '{time}' in suggestion:
                    suggestion = suggestion.replace('{time}', '7 days')
                if '{category1}' in suggestion:
                    suggestion = suggestion.replace('{category1}', 'visual')
                if '{category2}' in suggestion:
                    suggestion = suggestion.replace('{category2}', 'audio')
                
                suggestions.append(suggestion)
        
        return suggestions[:5]
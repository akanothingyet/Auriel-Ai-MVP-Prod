"""
GraphQL Schema for Pattern Database
===================================

Provides flexible GraphQL API for pattern queries with real-time subscriptions.
"""

import graphene
from graphene import relay
from graphene_sqlalchemy import SQLAlchemyObjectType, SQLAlchemyConnectionField
from graphql import GraphQLError
import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from ...agents.ai_ml.patterns.enhanced_pattern_database import EnhancedPatternDatabase
from ...agents.ai_ml.patterns.pattern_types import PatternCategory
from ...agents.ai_ml.patterns.query_optimizer import QueryOptimizer
from ...agents.ai_ml.patterns.nlp_query_interface import NLPQueryInterface
import numpy as np


# GraphQL Types
class PatternType(graphene.ObjectType):
    """Pattern GraphQL type."""
    pattern_id = graphene.String(required=True)
    category = graphene.String(required=True)
    subcategory = graphene.String(required=True)
    name = graphene.String(required=True)
    description = graphene.String()
    success_score = graphene.Float()
    engagement_score = graphene.Float()
    viral_score = graphene.Float()
    usage_count = graphene.Int()
    confidence_score = graphene.Float()
    platforms = graphene.List(graphene.String)
    content_types = graphene.List(graphene.String)
    tags = graphene.List(graphene.String)
    created_at = graphene.DateTime()
    updated_at = graphene.DateTime()
    metadata = graphene.JSONString()
    similarity_score = graphene.Float()
    relevance_score = graphene.Float()


class PatternStatisticsType(graphene.ObjectType):
    """Pattern statistics GraphQL type."""
    total_patterns = graphene.Int()
    category_distribution = graphene.JSONString()
    performance_metrics = graphene.JSONString()
    total_pattern_uses = graphene.Int()
    recent_patterns_7d = graphene.Int()
    cache_stats = graphene.JSONString()


class PatternPerformanceType(graphene.ObjectType):
    """Pattern performance GraphQL type."""
    pattern_id = graphene.String()
    platform = graphene.String()
    engagement = graphene.Float()
    virality = graphene.Float()
    retention = graphene.Float()
    timestamp = graphene.DateTime()


class TrendingPatternType(graphene.ObjectType):
    """Trending pattern GraphQL type."""
    pattern = graphene.Field(PatternType)
    trend_score = graphene.Float()
    recent_usage = graphene.Int()
    avg_recent_performance = graphene.Float()
    rank = graphene.Int()


class PatternCorrelationType(graphene.ObjectType):
    """Pattern correlation GraphQL type."""
    pattern_id = graphene.String()
    correlation_score = graphene.Float()
    synergy_score = graphene.Float()
    co_occurrence_count = graphene.Int()
    category = graphene.String()
    name = graphene.String()


class SearchResultType(graphene.ObjectType):
    """Search result GraphQL type."""
    patterns = graphene.List(PatternType)
    total_count = graphene.Int()
    query_time = graphene.Float()
    filters_applied = graphene.JSONString()


# Input Types
class PatternFilterInput(graphene.InputObjectType):
    """Filter input for pattern queries."""
    categories = graphene.List(graphene.String)
    platforms = graphene.List(graphene.String)
    content_types = graphene.List(graphene.String)
    min_success_score = graphene.Float()
    min_viral_score = graphene.Float()
    min_engagement_score = graphene.Float()
    min_usage_count = graphene.Int()
    created_after = graphene.DateTime()
    created_before = graphene.DateTime()
    tags = graphene.List(graphene.String)


class SortOrderInput(graphene.InputObjectType):
    """Sort order input."""
    field = graphene.String(required=True)
    direction = graphene.String(default_value="DESC")


# Queries
class Query(graphene.ObjectType):
    """Root query type."""
    
    # Pattern queries
    pattern = graphene.Field(
        PatternType,
        pattern_id=graphene.String(required=True),
        description="Get a specific pattern by ID"
    )
    
    patterns = graphene.Field(
        SearchResultType,
        filters=graphene.Argument(PatternFilterInput),
        sort_by=graphene.Argument(SortOrderInput),
        limit=graphene.Int(default_value=20),
        offset=graphene.Int(default_value=0),
        description="Search patterns with filters"
    )
    
    similar_patterns = graphene.List(
        PatternType,
        pattern_id=graphene.String(required=True),
        limit=graphene.Int(default_value=10),
        description="Find patterns similar to a given pattern"
    )
    
    trending_patterns = graphene.List(
        TrendingPatternType,
        category=graphene.String(),
        platform=graphene.String(),
        days=graphene.Int(default_value=7),
        limit=graphene.Int(default_value=20),
        description="Get trending patterns"
    )
    
    pattern_correlations = graphene.List(
        PatternCorrelationType,
        pattern_id=graphene.String(required=True),
        min_correlation=graphene.Float(default_value=0.6),
        limit=graphene.Int(default_value=10),
        description="Find correlated patterns"
    )
    
    # Natural language query
    nlp_query = graphene.Field(
        SearchResultType,
        query=graphene.String(required=True),
        description="Natural language pattern search"
    )
    
    # Statistics
    statistics = graphene.Field(
        PatternStatisticsType,
        description="Get pattern database statistics"
    )
    
    # Performance analytics
    pattern_performance = graphene.List(
        PatternPerformanceType,
        pattern_id=graphene.String(required=True),
        platform=graphene.String(),
        days=graphene.Int(default_value=30),
        description="Get pattern performance history"
    )
    
    def resolve_pattern(self, info, pattern_id):
        """Resolve single pattern."""
        db = info.context['pattern_db']
        pattern_data = db.get_pattern(pattern_id)
        
        if not pattern_data:
            raise GraphQLError(f"Pattern not found: {pattern_id}")
        
        return _convert_to_pattern_type(pattern_data)
    
    def resolve_patterns(self, info, filters=None, sort_by=None, limit=20, offset=0):
        """Resolve pattern search."""
        db = info.context['pattern_db']
        optimizer = info.context['query_optimizer']
        
        start_time = datetime.now()
        
        # Convert filters
        query_filters = _convert_filters(filters) if filters else {}
        
        # Perform search
        # For demo, create dummy embedding
        query_embedding = np.random.randn(128)
        
        results = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,  # Default category
            k=limit,
            filters=query_filters
        )
        
        query_time = (datetime.now() - start_time).total_seconds()
        
        return SearchResultType(
            patterns=[_convert_to_pattern_type(p) for p in results],
            total_count=len(results),
            query_time=query_time,
            filters_applied=query_filters
        )
    
    def resolve_similar_patterns(self, info, pattern_id, limit=10):
        """Resolve similar patterns."""
        optimizer = info.context['query_optimizer']
        
        recommendations = optimizer.get_query_recommendations(
            pattern_id=pattern_id,
            recommendation_type='similar',
            limit=limit
        )
        
        return [_convert_to_pattern_type(p) for p in recommendations]
    
    def resolve_trending_patterns(self, info, category=None, platform=None, days=7, limit=20):
        """Resolve trending patterns."""
        db = info.context['pattern_db']
        
        # Convert category string to enum if provided
        category_enum = PatternCategory(category) if category else None
        
        trending = db.get_trending_patterns_by_category(
            category=category_enum,
            platform=platform,
            time_window=days,
            limit=limit
        )
        
        # Flatten and rank results
        results = []
        rank = 1
        
        for cat_patterns in trending.values():
            for pattern in cat_patterns:
                results.append(TrendingPatternType(
                    pattern=_convert_to_pattern_type(pattern),
                    trend_score=pattern.get('trend_score', 0),
                    recent_usage=pattern.get('recent_usage', 0),
                    avg_recent_performance=pattern.get('avg_recent_performance', 0),
                    rank=rank
                ))
                rank += 1
        
        return results[:limit]
    
    def resolve_pattern_correlations(self, info, pattern_id, min_correlation=0.6, limit=10):
        """Resolve pattern correlations."""
        db = info.context['pattern_db']
        
        correlations = db.find_correlated_patterns(
            pattern_id=pattern_id,
            min_correlation=min_correlation,
            limit=limit
        )
        
        return [
            PatternCorrelationType(
                pattern_id=c['pattern_id'],
                correlation_score=c['correlation_score'],
                synergy_score=c['synergy_score'],
                co_occurrence_count=c['co_occurrence_count'],
                category=c['category'],
                name=c['name']
            )
            for c in correlations
        ]
    
    def resolve_nlp_query(self, info, query):
        """Resolve natural language query."""
        nlp_interface = info.context['nlp_interface']
        
        start_time = datetime.now()
        results = nlp_interface.process_query(query)
        query_time = (datetime.now() - start_time).total_seconds()
        
        return SearchResultType(
            patterns=[_convert_to_pattern_type(p) for p in results],
            total_count=len(results),
            query_time=query_time,
            filters_applied={'nlp_query': query}
        )
    
    def resolve_statistics(self, info):
        """Resolve statistics."""
        db = info.context['pattern_db']
        stats = db.get_statistics()
        
        return PatternStatisticsType(
            total_patterns=stats['total_patterns'],
            category_distribution=stats['category_distribution'],
            performance_metrics=stats['performance_metrics'],
            total_pattern_uses=stats.get('total_pattern_usage', 0),
            recent_patterns_7d=stats.get('recent_patterns_7d', 0),
            cache_stats=stats.get('cache_stats', {})
        )
    
    def resolve_pattern_performance(self, info, pattern_id, platform=None, days=30):
        """Resolve pattern performance history."""
        # In real implementation, this would fetch from performance database
        # For demo, return mock data
        results = []
        
        for i in range(days):
            timestamp = datetime.now() - timedelta(days=i)
            results.append(PatternPerformanceType(
                pattern_id=pattern_id,
                platform=platform or 'all',
                engagement=0.1 + np.random.random() * 0.3,
                virality=0.05 + np.random.random() * 0.2,
                retention=0.4 + np.random.random() * 0.3,
                timestamp=timestamp
            ))
        
        return results


# Mutations
class CreatePatternInput(graphene.InputObjectType):
    """Input for creating a pattern."""
    category = graphene.String(required=True)
    subcategory = graphene.String(required=True)
    name = graphene.String(required=True)
    description = graphene.String()
    platforms = graphene.List(graphene.String)
    content_types = graphene.List(graphene.String)
    tags = graphene.List(graphene.String)
    metadata = graphene.JSONString()


class UpdatePatternPerformanceInput(graphene.InputObjectType):
    """Input for updating pattern performance."""
    pattern_id = graphene.String(required=True)
    platform = graphene.String(required=True)
    engagement = graphene.Float()
    virality = graphene.Float()
    retention = graphene.Float()
    success = graphene.Float()


class CreatePattern(graphene.Mutation):
    """Create a new pattern."""
    class Arguments:
        input = CreatePatternInput(required=True)
    
    pattern = graphene.Field(PatternType)
    success = graphene.Boolean()
    message = graphene.String()
    
    def mutate(self, info, input):
        db = info.context['pattern_db']
        
        try:
            # Create pattern metadata
            from ...agents.ai_ml.patterns.pattern_types import PatternMetadata
            
            pattern_id = f"{input.category}_{input.subcategory}_{datetime.now().timestamp()}"
            
            metadata = PatternMetadata(
                pattern_id=pattern_id,
                category=PatternCategory(input.category),
                subcategory=input.subcategory,
                name=input.name,
                description=input.description or "",
                platforms=input.platforms or [],
                content_types=input.content_types or [],
                success_metrics={},
                tags=input.tags
            )
            
            # Create embedding (in real implementation, this would be generated)
            embedding = np.random.randn(db.dimensions[metadata.category])
            
            # Add to database
            success = db.add_pattern(metadata, embedding)
            
            if success:
                pattern_data = db.get_pattern(pattern_id)
                return CreatePattern(
                    pattern=_convert_to_pattern_type(pattern_data),
                    success=True,
                    message="Pattern created successfully"
                )
            else:
                return CreatePattern(
                    pattern=None,
                    success=False,
                    message="Failed to create pattern"
                )
                
        except Exception as e:
            return CreatePattern(
                pattern=None,
                success=False,
                message=str(e)
            )


class UpdatePatternPerformance(graphene.Mutation):
    """Update pattern performance metrics."""
    class Arguments:
        input = UpdatePatternPerformanceInput(required=True)
    
    success = graphene.Boolean()
    message = graphene.String()
    
    def mutate(self, info, input):
        db = info.context['pattern_db']
        
        try:
            performance_metrics = {}
            if input.engagement is not None:
                performance_metrics['engagement'] = input.engagement
            if input.virality is not None:
                performance_metrics['virality'] = input.virality
            if input.retention is not None:
                performance_metrics['retention'] = input.retention
            if input.success is not None:
                performance_metrics['success'] = input.success
            
            db.update_pattern_performance(
                pattern_id=input.pattern_id,
                platform=input.platform,
                performance_metrics=performance_metrics
            )
            
            return UpdatePatternPerformance(
                success=True,
                message="Performance updated successfully"
            )
            
        except Exception as e:
            return UpdatePatternPerformance(
                success=False,
                message=str(e)
            )


class Mutation(graphene.ObjectType):
    """Root mutation type."""
    create_pattern = CreatePattern.Field()
    update_pattern_performance = UpdatePatternPerformance.Field()


# Subscriptions
class PatternUpdate(graphene.ObjectType):
    """Pattern update subscription type."""
    pattern = graphene.Field(PatternType)
    update_type = graphene.String()
    timestamp = graphene.DateTime()


class Subscription(graphene.ObjectType):
    """Root subscription type."""
    
    pattern_updates = graphene.Field(
        PatternUpdate,
        category=graphene.String(),
        description="Subscribe to pattern updates"
    )
    
    trending_updates = graphene.Field(
        TrendingPatternType,
        platform=graphene.String(),
        description="Subscribe to trending pattern updates"
    )
    
    async def resolve_pattern_updates(self, info, category=None):
        """Resolve pattern update subscription."""
        # This would connect to a real-time event system
        # For demo, yield mock updates
        import asyncio
        
        while True:
            await asyncio.sleep(5)  # Update every 5 seconds
            
            yield PatternUpdate(
                pattern=_convert_to_pattern_type({
                    'pattern_id': f'update_{datetime.now().timestamp()}',
                    'category': category or 'visual',
                    'subcategory': 'color_scheme',
                    'name': 'New Pattern Update',
                    'success_score': np.random.random(),
                    'engagement_score': np.random.random(),
                    'viral_score': np.random.random(),
                    'usage_count': 0,
                    'platforms': ['tiktok'],
                    'content_types': ['video'],
                    'tags': ['new', 'trending']
                }),
                update_type='created',
                timestamp=datetime.now()
            )
    
    async def resolve_trending_updates(self, info, platform=None):
        """Resolve trending update subscription."""
        import asyncio
        
        while True:
            await asyncio.sleep(10)  # Update every 10 seconds
            
            yield TrendingPatternType(
                pattern=_convert_to_pattern_type({
                    'pattern_id': f'trending_{datetime.now().timestamp()}',
                    'category': 'visual',
                    'subcategory': 'transition',
                    'name': 'Trending Pattern',
                    'success_score': 0.8 + np.random.random() * 0.2,
                    'engagement_score': 0.7 + np.random.random() * 0.3,
                    'viral_score': 0.8 + np.random.random() * 0.2,
                    'usage_count': int(np.random.random() * 1000),
                    'platforms': [platform] if platform else ['tiktok'],
                    'content_types': ['video'],
                    'tags': ['trending', 'hot']
                }),
                trend_score=0.9 + np.random.random() * 0.1,
                recent_usage=int(np.random.random() * 500),
                avg_recent_performance=0.8 + np.random.random() * 0.2,
                rank=1
            )


# Helper functions
def _convert_to_pattern_type(data: Dict[str, Any]) -> PatternType:
    """Convert pattern data to GraphQL type."""
    return PatternType(
        pattern_id=data.get('pattern_id', ''),
        category=data.get('category', ''),
        subcategory=data.get('subcategory', ''),
        name=data.get('name', ''),
        description=data.get('description', ''),
        success_score=data.get('success_score', 0.0),
        engagement_score=data.get('engagement_score', 0.0),
        viral_score=data.get('viral_score', 0.0),
        usage_count=data.get('usage_count', 0),
        confidence_score=data.get('confidence_score', 0.0),
        platforms=data.get('platforms', []),
        content_types=data.get('content_types', []),
        tags=data.get('tags', []),
        created_at=datetime.fromisoformat(data['created_at']) if isinstance(data.get('created_at'), str) else data.get('created_at'),
        updated_at=datetime.fromisoformat(data['updated_at']) if isinstance(data.get('updated_at'), str) else data.get('updated_at'),
        metadata=data.get('metadata', {}),
        similarity_score=data.get('similarity_score'),
        relevance_score=data.get('relevance_score')
    )


def _convert_filters(filters: PatternFilterInput) -> Dict[str, Any]:
    """Convert GraphQL filters to query filters."""
    query_filters = {}
    
    if filters.min_success_score is not None:
        query_filters['min_success_score'] = filters.min_success_score
    
    if filters.min_viral_score is not None:
        query_filters['min_viral_score'] = filters.min_viral_score
    
    if filters.min_engagement_score is not None:
        query_filters['min_engagement_score'] = filters.min_engagement_score
    
    if filters.min_usage_count is not None:
        query_filters['min_usage_count'] = filters.min_usage_count
    
    if filters.platforms:
        query_filters['platforms'] = filters.platforms
    
    if filters.content_types:
        query_filters['content_types'] = filters.content_types
    
    if filters.tags:
        query_filters['tags'] = filters.tags
    
    if filters.created_after:
        query_filters['created_after'] = filters.created_after
    
    if filters.created_before:
        query_filters['created_before'] = filters.created_before
    
    return query_filters


# Create schema
schema = graphene.Schema(
    query=Query,
    mutation=Mutation,
    subscription=Subscription
)